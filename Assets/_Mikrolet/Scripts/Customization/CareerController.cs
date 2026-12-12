using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;
using UnityEngine.UI;

namespace Mikrolet
{
    /// <summary>
    /// Phase 3 career layer for the main map: config-driven fares, the garage (preview, buy, equip),
    /// and the browser save with a recovery prompt for damaged data.
    /// </summary>
    public sealed class CareerController : MonoBehaviour
    {
        [Serializable] public sealed class GarageSpot
        {
            public string id, title;
            public Vector3 position;
        }
        public GarageSpot[] garages = new GarageSpot[0];
        public float garageRadius = 6;

        public EconomyConfig Config { get; private set; }
        public CustomizationState Customization { get; private set; }
        public SaveService Save { get; private set; }
        public bool GarageOpen { get; private set; }
        public bool RecoveryPromptOpen { get; private set; }
        /// <summary>True while a career screen is open, and for the frame one closes, so its keys (Esc, E) never reach the game.</summary>
        public bool BlocksInput => GarageOpen || RecoveryPromptOpen || closedFrame == Time.frameCount;
        private int closedFrame = -1;
        public int Condition { get; private set; }
        public int Fuel { get; private set; }
        public string NearGarage { get; private set; } = "";
        public string GarageSlot => EconomyConfig.Slots[slotIndex];
        public string GarageSelection { get; private set; } = "";
        public string GarageMessage { get; private set; } = "";
        public string Notice { get; private set; } = "";

        private PrototypeGame game;
        private PassengerSession session;
        private VehiclePaint paint;
        private int completedBefore, completedTotal, slotIndex, itemIndex;
        public int CompletedTotal => completedTotal;
        private float orbitYaw = 35;
        private Font font;
        private GameObject garageRoot, promptRoot;
        private Text garageTitle, garageBalance, garageDetail, garageMessage, actionLabel, promptBody;
        private readonly List<Image> tabImages = new List<Image>();
        private readonly List<Text> rowNames = new List<Text>(), rowStatus = new List<Text>();
        private readonly List<Image> rowImages = new List<Image>();
        private Button restoreButton;
        private Image actionImage;
        private Text restoreLabel;

        private HudSkin skin;

        /// <summary>Called by PrototypeGame once its passenger session exists.</summary>
        public void Bind(PrototypeGame owner, PassengerSession passengerSession)
        {
            game = owner;
            session = passengerSession;
            Config = EconomyConfig.Load();
            Customization = new CustomizationState(Config);
            Save = new SaveService(new BrowserSaveStore());
            paint = game.vehicle.GetComponent<VehiclePaint>();
            if (game.parts != null) game.parts.debugKeys = false;
            font = game.status.font;
            skin = game.hud != null ? game.hud.skin : null;
            if (skin == null) throw new InvalidOperationException("The career screens need the HUD skin. Run MIKROLET/Phase 4/Apply HUD Setup.");
            Condition = Config.startCondition;
            Fuel = Config.startFuel;

            session.FareAtBoarding = PriceTrip;
            session.RespawnSeconds = Config.respawnSeconds;
            session.NextDestination = NextDestination;

            BuildUi();
            var data = Save.Load();
            if (Save.Status == SaveStatus.Loaded) Apply(data);
            else if (Save.Status == SaveStatus.Corrupt) OpenRecoveryPrompt();
            else StartNewGame(false);
            ApplyVisuals();
        }

        private int PriceTrip(PassengerTrip trip)
        {
            var from = game.ZonePosition(trip.pickup);
            var to = game.ZonePosition(trip.destination);
            float meters = Vector2.Distance(new Vector2(from.x, from.z), new Vector2(to.x, to.z));
            return Config.Fare(Config.BaseFare(trip.destination), meters, Condition, Customization.ComfortBonus());
        }

        /// <summary>Deterministic rotation through the other stops, so every respawned trip goes somewhere new.</summary>
        private string NextDestination(PassengerTrip trip, int generation)
        {
            var ids = game.ZoneIds();
            ids.Remove(trip.pickup);
            if (ids.Count == 0) return null;
            int seed = 0;
            foreach (char c in trip.baseId) seed = seed * 31 + c;
            return ids[Mathf.Abs(seed + generation * 7) % ids.Count];
        }

        private void Apply(SaveData data)
        {
            session.Economy.Restore(data.balance);
            Condition = data.condition;
            Fuel = data.fuel;
            Customization.Load(data);
            completedTotal = data.completedTotal;
        }

        private void StartNewGame(bool writeNow)
        {
            session.Economy.Restore(Config.startBalance);
            if (writeNow) WriteSave();
        }

        public void WriteSave()
        {
            var data = new SaveData { balance = session.Economy.Balance, condition = Condition, fuel = Fuel, completedTotal = completedTotal };
            Customization.WriteTo(data);
            Notice = Save.Write(data) ? "" : "Progress could not be saved in this browser.";
        }

        private void ApplyVisuals()
        {
            Preview("paint", Customization.Equipped("paint"));
            Preview("wheels", Customization.Equipped("wheels"));
            Preview("bumper", Customization.Equipped("bumper"));
        }
        private void Preview(string slot, string id)
        {
            if (slot == "paint" && paint != null) paint.Set(id);
            if (slot == "wheels" && game.parts != null) game.parts.SetWheelsById(id);
            if (slot == "bumper" && game.parts != null) game.parts.SetFrontBumperById(id);
        }
        public string PaintId => paint != null ? paint.PaintId : "";

        private void Update()
        {
            if (session == null) return;
            if (session.CompletedCount != completedBefore)
            {
                completedTotal += session.CompletedCount - completedBefore;
                completedBefore = session.CompletedCount;
                WriteSave();
            }
            var key = Keyboard.current;
            if (RecoveryPromptOpen)
            {
                if (key != null && key.bKey.wasPressedThisFrame) RestoreBackup();
                else if (key != null && key.nKey.wasPressedThisFrame) NewGameFromPrompt();
                return;
            }
            NearGarage = "";
            foreach (var spot in garages)
                if (Vector2.Distance(new Vector2(spot.position.x, spot.position.z),
                        new Vector2(game.vehicle.transform.position.x, game.vehicle.transform.position.z)) <= garageRadius) NearGarage = spot.id;
            if (key == null) return;
            if (!GarageOpen)
            {
                if (key.gKey.wasPressedThisFrame && !game.Paused && !game.InputBlocked)
                {
                    if (NearGarage == "") game.ShowMessage("Drive to a garage marker to customise the mikrolet.");
                    else if (game.vehicle.SpeedKmh >= PassengerSession.StopThresholdKmh) game.ShowMessage("Stop below 3 km/h to enter the garage.");
                    else if (session.OccupiedSeats > 0) game.ShowMessage("Drop off your passengers before entering the garage.");
                    else OpenGarage();
                }
                return;
            }
            if (key.escapeKey.wasPressedThisFrame || key.gKey.wasPressedThisFrame || key.backspaceKey.wasPressedThisFrame) { CloseGarage(); return; }
            if (key.qKey.wasPressedThisFrame) SelectSlot(slotIndex - 1);
            else if (key.eKey.wasPressedThisFrame) SelectSlot(slotIndex + 1);
            else if (key.digit1Key.wasPressedThisFrame) SelectSlot(0);
            else if (key.digit2Key.wasPressedThisFrame) SelectSlot(1);
            else if (key.digit3Key.wasPressedThisFrame) SelectSlot(2);
            if (key.wKey.wasPressedThisFrame || key.upArrowKey.wasPressedThisFrame) SelectItem(itemIndex - 1);
            if (key.sKey.wasPressedThisFrame || key.downArrowKey.wasPressedThisFrame) SelectItem(itemIndex + 1);
            if (key.enterKey.wasPressedThisFrame || key.numpadEnterKey.wasPressedThisFrame || key.spaceKey.wasPressedThisFrame) Confirm();
            float turn = (key.dKey.isPressed || key.rightArrowKey.isPressed ? 1 : 0) - (key.aKey.isPressed || key.leftArrowKey.isPressed ? 1 : 0);
            orbitYaw += turn * 90 * Time.unscaledDeltaTime;
            var mouse = Mouse.current;
            if (mouse != null && mouse.leftButton.isPressed && !PointerOverUi()) orbitYaw += mouse.delta.ReadValue().x * .25f;
        }

        private static bool PointerOverUi() => EventSystem.current != null && EventSystem.current.IsPointerOverGameObject();

        // ---------- Garage ----------
        public void OpenGarage()
        {
            GarageOpen = true;
            var spot = Array.Find(garages, g => g.id == NearGarage);
            garageTitle.text = "GARAGE\n<size=19>" + (spot != null ? spot.title : "") + "</size>";
            GarageMessage = "Preview anything for free. You only pay when you buy.";
            orbitYaw = game.vehicle.transform.eulerAngles.y + 145;
            SelectSlot(0);
            garageRoot.SetActive(true);
            game.SetHudVisible(false);
        }

        public void CloseGarage()
        {
            GarageOpen = false;
            closedFrame = Time.frameCount;
            ApplyVisuals();
            garageRoot.SetActive(false);
            game.SetHudVisible(true);
            WriteSave();
            game.ShowMessage("Back on the road.");
        }

        private List<EconomyConfig.Item> SlotItems => Config.ItemsIn(GarageSlot);

        private void SelectSlot(int index)
        {
            ApplyVisuals();
            slotIndex = (index % EconomyConfig.Slots.Length + EconomyConfig.Slots.Length) % EconomyConfig.Slots.Length;
            itemIndex = Mathf.Max(0, SlotItems.FindIndex(i => i.id == Customization.Equipped(GarageSlot)));
            SelectItem(itemIndex);
        }

        private void SelectItem(int index)
        {
            var items = SlotItems;
            itemIndex = Mathf.Clamp(index, 0, items.Count - 1);
            GarageSelection = items[itemIndex].id;
            Preview(GarageSlot, GarageSelection);
            RefreshGarage();
        }

        private void Confirm()
        {
            var item = Config.ItemById(GarageSelection);
            if (Customization.Equipped(item.slot) == item.id) { GarageMessage = item.name + " is already fitted."; RefreshGarage(); return; }
            if (!Customization.Owns(item.id))
            {
                var result = Customization.Buy(session.Economy, item.id);
                if (result == PurchaseResult.NotEnoughMoney)
                {
                    GarageMessage = "Not enough money. You need Rp" + (item.price - session.Economy.Balance).ToString("N0") + " more.";
                    RefreshGarage();
                    return;
                }
                if (result != PurchaseResult.Bought) { GarageMessage = "This item cannot be bought."; RefreshGarage(); return; }
                GarageMessage = "Bought " + item.brand + " " + item.name + " for Rp" + item.price.ToString("N0") + ".";
            }
            else GarageMessage = "Fitted " + item.brand + " " + item.name + ".";
            Customization.Equip(item.id);
            WriteSave();
            RefreshGarage();
        }

        private void RefreshGarage()
        {
            if (garageRoot == null) return;
            garageBalance.text = "Rp" + session.Economy.Balance.ToString("N0");
            for (int i = 0; i < tabImages.Count; i++) Skin(tabImages[i], i == slotIndex ? skin.buttonSelected : skin.buttonNormal);
            var items = SlotItems;
            for (int i = 0; i < rowNames.Count; i++)
            {
                bool used = i < items.Count;
                rowImages[i].gameObject.SetActive(used);
                if (!used) continue;
                var item = items[i];
                rowNames[i].text = item.name + "  <color=#2567A0>" + item.brand + "</color>";
                rowStatus[i].text = Customization.Equipped(item.slot) == item.id ? "FITTED" : Customization.Owns(item.id) ? "OWNED" : "Rp" + item.price.ToString("N0");
                Skin(rowImages[i], i == itemIndex ? skin.buttonSelected : skin.buttonNormal);
            }
            var selected = Config.ItemById(GarageSelection);
            garageDetail.text = selected.description + (Customization.Owns(selected.id) ? "" : "\nPreviewing: not charged yet.");
            actionLabel.text = Customization.Equipped(selected.slot) == selected.id ? "FITTED" :
                Customization.Owns(selected.id) ? "EQUIP" : "BUY & EQUIP  Rp" + selected.price.ToString("N0");
            Skin(actionImage, Customization.Equipped(selected.slot) == selected.id ? skin.buttonDisabled : skin.buttonSelected);
            garageMessage.text = GarageMessage;
        }

        private void LateUpdate()
        {
            if (!GarageOpen) return;
            var cam = game.followCamera.transform;
            var center = game.vehicle.transform.position + Vector3.up * .9f;
            var target = center + Quaternion.Euler(16, orbitYaw, 0) * new Vector3(0, 0, -7.2f);
            cam.position = target;
            cam.LookAt(center + game.followCamera.transform.right * 1.2f);
        }

        // ---------- Damaged save ----------
        private void OpenRecoveryPrompt()
        {
            RecoveryPromptOpen = true;
            var backup = Save.Backup();
            restoreButton.gameObject.SetActive(backup != null);
            restoreLabel.text = backup != null ? "[B]  RESTORE LAST BACKUP  Rp" + backup.balance.ToString("N0") : "";
            promptBody.text = "Your saved progress could not be read. It may have been damaged or edited.\n" +
                (backup != null ? "A backup from your previous save is available." : "No backup is available.");
            promptRoot.SetActive(true);
            game.SetHudVisible(false);
        }

        private void RestoreBackup()
        {
            var data = Save.RestoreBackup();
            if (data == null) return;
            Apply(data);
            ClosePrompt("Backup restored.");
        }

        private void NewGameFromPrompt()
        {
            Save.Reset();
            StartNewGame(true);
            ClosePrompt("New game started.");
        }

        private void ClosePrompt(string message)
        {
            RecoveryPromptOpen = false;
            closedFrame = Time.frameCount;
            promptRoot.SetActive(false);
            game.SetHudVisible(true);
            ApplyVisuals();
            game.ShowMessage(message);
        }

        // ---------- UI (layout in code, artwork from the approved style B sprites) ----------
        private void BuildUi()
        {
            if (EventSystem.current == null)
                new GameObject("EventSystem", typeof(EventSystem), typeof(InputSystemUIInputModule));
            var canvasObject = new GameObject("Career UI", typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
            var canvas = canvasObject.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 20;
            var scaler = canvasObject.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1440, 1000);
            scaler.matchWidthOrHeight = .5f;

            var panel = Box(canvasObject.transform, skin.panel, 1.7f, new Vector2(1, .5f), new Vector2(1, .5f), new Vector2(-500, -380), new Vector2(-40, 380));
            garageRoot = panel.gameObject;
            garageTitle = Label(panel, "GARAGE", 38, UiKit.Navy, TextAnchor.UpperLeft, 34, 28, 300, 80);
            garageBalance = Label(panel, "", 30, UiKit.Navy, TextAnchor.UpperRight, 226, 32, 200, 40);
            for (int i = 0; i < EconomyConfig.Slots.Length; i++)
            {
                int slot = i;
                var tab = ButtonBox(panel, 26 + i * 137, 124, 134, 48, () => SelectSlot(slot), out var tabText);
                tabText.fontSize = 19;
                tabText.text = (i + 1) + "  " + EconomyConfig.Slots[i].ToUpperInvariant();
                tabImages.Add(tab);
            }
            for (int i = 0; i < 4; i++)
            {
                int row = i;
                var image = ButtonBox(panel, 26, 186 + i * 62, 408, 56, () => SelectItem(row), out var name);
                name.alignment = TextAnchor.MiddleLeft;
                name.rectTransform.offsetMin = new Vector2(30, 0);
                var status = Label(image.rectTransform, "", 20, UiKit.Navy, TextAnchor.MiddleRight, 0, 0, 362, 56);
                rowImages.Add(image); rowNames.Add(name); rowStatus.Add(status);
            }
            garageDetail = Label(panel, "", 20, UiKit.Navy, TextAnchor.UpperLeft, 34, 442, 392, 52);
            actionImage = ButtonBox(panel, 26, 500, 408, 60, Confirm, out actionLabel);
            ButtonBox(panel, 26, 566, 408, 50, CloseGarage, out var backLabel);
            backLabel.text = "BACK TO ROAD";
            garageMessage = Label(panel, "", 20, UiKit.Blue, TextAnchor.UpperLeft, 34, 626, 392, 50);
            Label(panel, "Q / E  tabs    W / S  choose    ENTER  buy / fit\nA / D or drag  rotate    ESC  back to road", 16, UiKit.Muted, TextAnchor.UpperLeft, 34, 684, 360, 48);
            garageRoot.SetActive(false);

            var prompt = Box(canvasObject.transform, skin.panel, 1.9f, new Vector2(.5f, .5f), new Vector2(.5f, .5f), new Vector2(-340, -170), new Vector2(340, 170));
            promptRoot = prompt.gameObject;
            Label(prompt, "SAVE DATA DAMAGED", 36, UiKit.Red, TextAnchor.UpperLeft, 36, 30, 608, 50);
            promptBody = Label(prompt, "", 22, UiKit.Navy, TextAnchor.UpperLeft, 36, 88, 608, 90);
            restoreButton = ButtonBox(prompt, 32, 186, 616, 54, RestoreBackup, out restoreLabel).GetComponent<Button>();
            Skin(restoreButton.GetComponent<Image>(), skin.buttonSelected);
            ButtonBox(prompt, 32, 252, 616, 54, NewGameFromPrompt, out var newLabel);
            newLabel.text = "[N]  START A NEW GAME";
            promptRoot.SetActive(false);
        }

        private static RectTransform Box(Transform parent, Sprite sprite, float borderScale, Vector2 anchorMin, Vector2 anchorMax, Vector2 offsetMin, Vector2 offsetMax)
        {
            var rect = new GameObject("Panel", typeof(RectTransform), typeof(Image)).GetComponent<RectTransform>();
            rect.SetParent(parent, false);
            rect.anchorMin = anchorMin; rect.anchorMax = anchorMax; rect.offsetMin = offsetMin; rect.offsetMax = offsetMax;
            var image = rect.GetComponent<Image>();
            image.sprite = sprite; image.type = Image.Type.Sliced; image.pixelsPerUnitMultiplier = borderScale;
            return rect;
        }

        private static RectTransform Place(RectTransform rect, RectTransform parent, float x, float y, float w, float h)
        {
            rect.SetParent(parent, false);
            rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(0, 1);
            rect.anchoredPosition = new Vector2(x, -y);
            rect.sizeDelta = new Vector2(w, h);
            return rect;
        }

        private Text Label(RectTransform parent, string text, int size, Color color, TextAnchor align, float x, float y, float w, float h)
        {
            var label = new GameObject("Text", typeof(RectTransform), typeof(Text)).GetComponent<Text>();
            Place(label.rectTransform, parent, x, y, w, h);
            label.font = font; label.fontSize = size; label.color = color; label.alignment = align; label.text = text;
            label.supportRichText = true; label.raycastTarget = false;
            label.horizontalOverflow = HorizontalWrapMode.Wrap; label.verticalOverflow = VerticalWrapMode.Overflow;
            return label;
        }

        private Image ButtonBox(RectTransform parent, float x, float y, float w, float h, Action onClick, out Text label)
        {
            var image = new GameObject("Button", typeof(RectTransform), typeof(Image), typeof(Button)).GetComponent<Image>();
            Place(image.rectTransform, parent, x, y, w, h);
            UiKit.SetSprite(image, skin.buttonNormal, h);
            image.GetComponent<Button>().onClick.AddListener(() => onClick());
            label = Label(image.rectTransform, "", 21, UiKit.Navy, TextAnchor.MiddleCenter, 0, 0, w, h);
            label.rectTransform.anchorMin = Vector2.zero; label.rectTransform.anchorMax = Vector2.one;
            label.rectTransform.offsetMin = label.rectTransform.offsetMax = Vector2.zero;
            return image;
        }

        private static void Skin(Image image, Sprite sprite)
        {
            if (image.sprite != sprite) UiKit.SetSprite(image, sprite, image.rectTransform.sizeDelta.y);
        }
    }
}
