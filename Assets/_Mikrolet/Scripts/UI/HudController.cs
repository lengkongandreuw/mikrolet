using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Mikrolet
{
    /// <summary>
    /// Phase 4A driving HUD for the main map: money, seats, fuel, condition, speed, prompts, the round minimap and the
    /// full-screen city map. It only shows state; it never changes money, passengers or the vehicle.
    /// </summary>
    public sealed class HudController : MonoBehaviour
    {
        [Serializable] public sealed class Marker { public string id, kind; public float x, y; public bool visible, rim; }
        /// <summary>What is really on screen, for the read-only browser telemetry.</summary>
        [Serializable] public sealed class View
        {
            public bool visible, mapOpen, pausedShown, warningFuel, warningCondition;
            public string balance, seats, fuel, condition, speed, prompt, message;
            public float mapYaw, minimapRadiusMetres;
            public List<string> destinations = new List<string>();
            public List<Marker> minimap = new List<Marker>(), bigmap = new List<Marker>();
        }
        private sealed class Pin
        {
            public string id, kind, title;
            public Vector2 world;
            public Image mini, big;
            public Text label;
            public bool target;
        }

        public HudSkin skin;
        [Tooltip("Metres from the player to the rim of the minimap.")] public float minimapMetres = 75;
        [Tooltip("Fuel or condition at or below this shows the warning icon.")] public int warningPercent = 25;

        public bool MapOpen { get; private set; }
        /// <summary>True while the city map is open and for the frame it closes, so M and Esc never reach the game.</summary>
        public bool BlocksInput => MapOpen || closedFrame == Time.frameCount;
        public View Current { get; } = new View();

        private const float MiniSize = 196, BigSize = 548;
        private static readonly Vector2 TopLeft = new Vector2(0, 1), TopRight = new Vector2(1, 1), Centre = new Vector2(.5f, .5f),
            Bottom = new Vector2(.5f, 0), Left = new Vector2(0, .5f);
        private PrototypeGame game;
        private PassengerSession session;
        private CareerController career;
        private MapData map;
        private Font font;
        private RectTransform root, miniMap, miniPins, bigPins, messageBar, promptBar, promptKey, mapScreen;
        private GameObject pausePanel, targetPanel, fuelWarning, conditionWarning;
        private Text balance, seats, fuel, condition, speed, message, prompt, promptLetter, targets, mapTargets;
        private Image fuelGauge, conditionGauge, miniPlayer, bigPlayer, messageIcon;
        private readonly List<Pin> pins = new List<Pin>();
        private float mapYaw, messageUntil;
        private string lastMessage = "";
        private int closedFrame = -1, lastStamp = -1;
        private bool hudVisible = true;
        private float MiniScale => MiniSize * .46f / minimapMetres;

        public void Bind(PrototypeGame owner, PassengerSession passengerSession, float cameraYaw)
        {
            game = owner; session = passengerSession; career = owner.career; font = owner.status.font; mapYaw = cameraYaw;
            map = MapData.Load();
            if (map.mapId != owner.mapId) throw new InvalidOperationException("Map data belongs to " + map.mapId + ", not " + owner.mapId);
            foreach (var text in new[] { owner.status, owner.controls, owner.objective, owner.feedback }) if (text != null) text.enabled = false;
            root = UiKit.Screen("Driving HUD", 10, new Vector2(1280, 720), false);
            BuildStatus();
            BuildMinimap();
            BuildPrompts();
            BuildCityMap();
            BuildPins();
            SetMap(false);
        }

        // ---------- Construction ----------
        private RectTransform Chip(float y, float width, Sprite icon, out Text value, float textX = 54)
        {
            var chip = UiKit.Place(root, "Chip", TopLeft, 16, y, width, 48);
            UiKit.Picture(chip, skin.buttonNormal);
            UiKit.Picture(UiKit.Place(chip, "Icon", Left, 17, 0, 30, 30), icon).preserveAspect = true;
            value = UiKit.Label(chip, font, "", 21, UiKit.Navy, TextAnchor.MiddleLeft, Left, textX, 0, width - textX - 30, 48, true);
            return chip;
        }
        private Image Gauge(RectTransform chip, float x, float width)
        {
            var frame = UiKit.Place(chip, "Gauge", Left, x, 0, width, 20);
            UiKit.Picture(frame, skin.gaugeFrame);
            var fill = UiKit.Place(frame, "Fill", Centre, 0, 0, width - 6, 14).gameObject.AddComponent<Image>();
            fill.sprite = skin.gaugeFill; fill.raycastTarget = false;
            fill.type = Image.Type.Filled; fill.fillMethod = Image.FillMethod.Horizontal; fill.fillOrigin = (int)Image.OriginHorizontal.Left;
            return fill;
        }
        private GameObject Warning(RectTransform chip, float width)
        {
            var icon = UiKit.Place(chip, "Warning", Left, width + 6, 0, 32, 32);
            UiKit.Picture(icon, skin.warning).preserveAspect = true;
            icon.gameObject.SetActive(false);
            return icon.gameObject;
        }
        private void BuildStatus()
        {
            Chip(14, 196, skin.money, out balance);
            Chip(66, 138, skin.passenger, out seats);
            var fuelChip = Chip(118, 244, skin.fuelLevel, out fuel, 148);
            fuelGauge = Gauge(fuelChip, 54, 86); fuelWarning = Warning(fuelChip, 244);
            var conditionChip = Chip(170, 244, skin.condition, out condition, 148);
            conditionGauge = Gauge(conditionChip, 54, 86); conditionWarning = Warning(conditionChip, 244);
        }
        private void BuildMinimap()
        {
            var holder = UiKit.Place(root, "Minimap", TopRight, 16, 12, MiniSize, MiniSize);
            // Own canvas: the map moves every frame and must not rebuild the rest of the HUD.
            holder.gameObject.AddComponent<Canvas>();
            var mask = UiKit.Place(holder, "Mask", Centre, 0, 0, MiniSize * .95f, MiniSize * .95f);
            var disc = mask.gameObject.AddComponent<DiscGraphic>();
            disc.color = RoadMapGraphic.Water; disc.raycastTarget = false;
            mask.gameObject.AddComponent<Mask>().showMaskGraphic = true;
            miniMap = UiKit.Place(mask, "Roads", Centre, 0, 0, map.sizeMetres * MiniScale, map.sizeMetres * MiniScale);
            var roads = miniMap.gameObject.AddComponent<RoadMapGraphic>();
            roads.raycastTarget = false; roads.Show(map);
            miniMap.localRotation = Quaternion.Euler(0, 0, mapYaw);
            UiKit.Picture(UiKit.Place(holder, "Frame", Centre, 0, 0, MiniSize, MiniSize), skin.minimapFrame);
            miniPins = UiKit.Place(holder, "Pins", Centre, 0, 0, 0, 0);
            miniPlayer = UiKit.Picture(UiKit.Place(holder, "Player", Centre, 0, 0, 28, 28), skin.player);

            var speedChip = UiKit.Place(root, "Speed", TopRight, 16 + (MiniSize - 132) / 2, 16 + MiniSize, 132, 38);
            UiKit.Picture(speedChip, skin.buttonNormal);
            speed = UiKit.Label(speedChip, font, "", 18, UiKit.Navy, TextAnchor.MiddleCenter, Centre, 0, 0, 132, 38, true);
            var panel = UiKit.Place(root, "Destinations", TopRight, 16, 62 + MiniSize, 270, 64);
            UiKit.Picture(panel, skin.card).pixelsPerUnitMultiplier = 3.4f;
            targetPanel = panel.gameObject;
            UiKit.Picture(UiKit.Place(panel, "Icon", TopLeft, 16, 15, 28, 28), skin.destination);
            targets = UiKit.Label(panel, font, "", 15, UiKit.Navy, TextAnchor.UpperLeft, TopLeft, 52, 13, 206, 44);
            targets.lineSpacing = 1.1f;
        }
        private void BuildPrompts()
        {
            var bar = UiKit.Place(root, "Controls", Bottom, 0, 12, 100, 40);
            UiKit.Picture(bar, skin.buttonNormal);
            float x = 20;
            void Add(string label, params string[] keys)
            {
                foreach (var key in keys) x += UiKit.Key(bar, font, skin, key, x, 26) + 3;
                var text = UiKit.Label(bar, font, label, 15, UiKit.Navy, TextAnchor.MiddleLeft, Left, x + 3, 0, 60, 40, true);
                x += 3 + text.preferredWidth + 16;
            }
            Add("Drive", "W", "A", "S", "D"); Add("Brake", "SPACE"); Add("Passengers", "E"); Add("Map", "M");
            Add("Garage", "G"); Add("Recover", "R"); Add("Pause", "P");
            bar.sizeDelta = new Vector2(x + 18, 40);

            messageBar = UiKit.Place(root, "Message", Bottom, 0, 60, 100, 40);
            UiKit.Picture(messageBar, skin.buttonNormal);
            messageIcon = UiKit.Picture(UiKit.Place(messageBar, "Warning", Left, 16, 0, 24, 24), skin.warning);
            messageIcon.preserveAspect = true;
            message = UiKit.Label(messageBar, font, "", 17, UiKit.Navy, TextAnchor.MiddleLeft, Left, 24, 0, 100, 40);

            promptBar = UiKit.Place(root, "Prompt", Bottom, 0, 108, 100, 46);
            UiKit.Picture(promptBar, skin.buttonSelected);
            promptKey = UiKit.Place(promptBar, "Key", Left, 26, 0, 30, 30);
            UiKit.Picture(promptKey, skin.keycap);
            promptLetter = UiKit.Label(promptKey, font, "E", 16, UiKit.Cream, TextAnchor.MiddleCenter, Centre, 0, 0, 30, 30, true);
            prompt = UiKit.Label(promptBar, font, "", 19, UiKit.Navy, TextAnchor.MiddleLeft, Left, 66, 0, 100, 46, true);

            var pause = UiKit.Place(root, "Paused", Centre, 0, 30, 380, 120);
            UiKit.Picture(pause, skin.card).pixelsPerUnitMultiplier = 2.2f;
            UiKit.Label(pause, font, "PAUSED", 36, UiKit.Navy, TextAnchor.MiddleCenter, Centre, 0, 18, 380, 50, true);
            UiKit.Label(pause, font, "Press P to continue", 18, UiKit.Navy, TextAnchor.MiddleCenter, Centre, 0, -24, 380, 30);
            pausePanel = pause.gameObject;
        }
        private void BuildCityMap()
        {
            mapScreen = UiKit.Screen("City map", 15, new Vector2(1280, 720), false);
            var shade = UiKit.Place(mapScreen, "Shade", Centre, 0, 0, 0, 0).gameObject.AddComponent<Image>();
            shade.rectTransform.anchorMin = Vector2.zero; shade.rectTransform.anchorMax = Vector2.one;
            shade.color = UiKit.Hex("21304A", .6f); shade.raycastTarget = false;
            const float width = 1010, height = 620, left = 34 + BigSize + 28;
            var panel = UiKit.Place(mapScreen, "Map panel", Centre, 0, 0, width, height);
            var back = UiKit.Place(panel, "Back", Centre, 0, 0, width - 24, height - 24).gameObject.AddComponent<Image>();
            back.color = UiKit.Navy; back.raycastTarget = false;
            var area = UiKit.Place(panel, "Map area", Left, 34, 0, BigSize, BigSize);
            var roads = area.gameObject.AddComponent<RoadMapGraphic>();
            roads.raycastTarget = false; roads.Show(map);
            foreach (var district in map.districts)
            {
                var at = (map.Normalize((district.rect[0] + district.rect[2]) / 2, (district.rect[1] + district.rect[3]) / 2) - Centre) * BigSize;
                var name = UiKit.Label(area, font, district.title.Replace(" and ", " & ").ToUpperInvariant(), 11, UiKit.Navy, TextAnchor.MiddleCenter,
                    Centre, at.x, ClearOfPins(at), Mathf.Max(84, (district.rect[2] - district.rect[0]) / map.sizeMetres * BigSize - 10), 40, true);
                name.horizontalOverflow = HorizontalWrapMode.Wrap;
                UiKit.Halo(name, 1.2f);
            }
            bigPins = UiKit.Place(area, "Pins", Centre, 0, 0, 0, 0);
            bigPlayer = UiKit.Picture(UiKit.Place(area, "Player", Centre, 0, 0, 32, 32), skin.player);
            UiKit.Picture(UiKit.Place(panel, "Frame", Centre, 0, 0, width, height), skin.bigmapFrame);

            UiKit.Label(panel, font, "CITY MAP", 30, UiKit.Cream, TextAnchor.UpperLeft, TopLeft, left, 38, 300, 40, true);
            var legend = new (Sprite icon, string text)[]
            {
                (skin.player, "You"), (skin.destination, "Passenger destination"), (skin.stop, "Passenger stop"), (skin.garage, "Your garage"),
                (skin.workshop, "Upgrade workshop"), (skin.fuel, "Fuel station"), (skin.recovery, "Recovery point"),
            };
            for (int i = 0; i < legend.Length; i++)
            {
                UiKit.Picture(UiKit.Place(panel, "Legend", TopLeft, left, 90 + i * 34, 26, 26), legend[i].icon).preserveAspect = true;
                UiKit.Label(panel, font, legend[i].text, 17, UiKit.Cream, TextAnchor.MiddleLeft, TopLeft, left + 38, 90 + i * 34, 280, 26);
            }
            UiKit.Label(panel, font, "ON BOARD", 17, UiKit.Yellow, TextAnchor.UpperLeft, TopLeft, left, 344, 300, 24, true);
            mapTargets = UiKit.Label(panel, font, "", 15, UiKit.Cream, TextAnchor.UpperLeft, TopLeft, left, 370, 350, 160);
            mapTargets.lineSpacing = 1.2f;
            var close = UiKit.Place(panel, "Close", TopLeft, left, height - 76, 300, 32);
            float x = UiKit.Key(close, font, skin, "M", 0, 30);
            UiKit.Label(close, font, "Back to the road", 17, UiKit.Cream, TextAnchor.MiddleLeft, Left, x + 10, 0, 250, 32, true);
        }
        /// <summary>Moves a district name up or down when a map icon would cover it.</summary>
        private float ClearOfPins(Vector2 at)
        {
            var places = new List<Vector2>();
            foreach (var zone in game.zones) places.Add(new Vector2(zone.position.x, zone.position.z));
            foreach (var poi in map.pois) places.Add(new Vector2(poi.x, poi.z));
            if (career != null) foreach (var spot in career.garages) places.Add(new Vector2(spot.position.x, spot.position.z));
            foreach (float shift in new[] { 0f, -16f, 16f, -32f, 32f })
            {
                bool clear = true;
                foreach (var place in places)
                {
                    var pin = (map.Normalize(place.x, place.y) - Centre) * BigSize;
                    if (Mathf.Abs(pin.x - at.x) < 48 && Mathf.Abs(pin.y - at.y - shift) < 24) clear = false;
                }
                if (clear) return at.y + shift;
            }
            return at.y;
        }
        private void BuildPins()
        {
            foreach (var poi in map.pois) AddPin(poi.id, poi.kind, poi.title, new Vector2(poi.x, poi.z), poi.kind == "fuel" ? skin.fuel : skin.recovery);
            if (career != null)
                foreach (var spot in career.garages)
                {
                    bool workshop = spot.id == "workshop";
                    AddPin(spot.id, workshop ? "workshop" : "garage", spot.title, new Vector2(spot.position.x, spot.position.z), workshop ? skin.workshop : skin.garage);
                }
            foreach (var zone in game.zones)
                // The workshop district has both a garage and a passenger stop with the same id.
                AddPin("stop:" + zone.id, "stop", zone.title, new Vector2(zone.position.x, zone.position.z), skin.stop);
        }
        private void AddPin(string id, string kind, string title, Vector2 world, Sprite sprite)
        {
            var pin = new Pin { id = id, kind = kind, title = title, world = world };
            pin.mini = UiKit.Picture(UiKit.Place(miniPins, id, Centre, 0, 0, 22, 22), sprite);
            var at = (map.Normalize(world.x, world.y) - Centre) * BigSize;
            pin.big = UiKit.Picture(UiKit.Place(bigPins, id, Centre, at.x, at.y, 24, 24), sprite);
            pin.label = UiKit.Label(pin.big.transform, font, title, 12, UiKit.Navy, TextAnchor.MiddleCenter, Centre, 0, -25, 160, 18, true);
            UiKit.Halo(pin.label, 1.4f);
            pin.label.gameObject.SetActive(false);
            pins.Add(pin);
            Current.minimap.Add(new Marker { id = id }); Current.bigmap.Add(new Marker { id = id });
        }

        // ---------- Input ----------
        private void Update()
        {
            var key = Keyboard.current;
            if (root == null || key == null) return;
            if (MapOpen)
            {
                if (key.mKey.wasPressedThisFrame || key.escapeKey.wasPressedThisFrame) { SetMap(false); closedFrame = Time.frameCount; }
            }
            else if (key.mKey.wasPressedThisFrame && !game.Paused && (career == null || !career.BlocksInput)) SetMap(true);
        }
        private void SetMap(bool open)
        {
            MapOpen = open;
            mapScreen.gameObject.SetActive(open);
            root.gameObject.SetActive(hudVisible && !open);
        }
        public void SetVisible(bool visible)
        {
            hudVisible = visible;
            if (root != null) root.gameObject.SetActive(visible && !MapOpen);
        }

        // ---------- State, called ten times a second by PrototypeGame ----------
        public void Refresh(string currentZone, string latestMessage, int messageStamp)
        {
            Current.visible = root.gameObject.activeSelf; Current.mapOpen = MapOpen;
            Current.mapYaw = mapYaw; Current.minimapRadiusMetres = minimapMetres;
            int fuelValue = career != null ? career.Fuel : 100, conditionValue = career != null ? career.Condition : 100;
            Set(balance, "Rp" + session.Economy.Balance.ToString("N0"));
            Set(seats, session.OccupiedSeats + "/" + PassengerSession.Capacity);
            Set(fuel, fuelValue + "%");
            Set(condition, conditionValue + "%");
            Set(speed, Mathf.RoundToInt(game.vehicle.SpeedKmh) + " km/h");
            Current.balance = balance.text; Current.seats = seats.text; Current.fuel = fuel.text; Current.condition = condition.text; Current.speed = speed.text;
            fuelGauge.fillAmount = fuelValue / 100f; conditionGauge.fillAmount = conditionValue / 100f;
            fuelWarning.SetActive(Current.warningFuel = fuelValue <= warningPercent);
            conditionWarning.SetActive(Current.warningCondition = conditionValue <= warningPercent);
            pausePanel.SetActive(Current.pausedShown = game.Paused);
            RefreshTargets();
            RefreshPrompt(currentZone);
            RefreshMessage(latestMessage, messageStamp);
        }
        private static void Set(Text label, string value) { if (label.text != value) label.text = value; }

        private void RefreshTargets()
        {
            var counts = new Dictionary<string, int>();
            var waiting = new HashSet<string>();
            foreach (var trip in session.Trips)
            {
                if (trip.state == PassengerState.Waiting) waiting.Add("stop:" + trip.pickup);
                if (trip.state != PassengerState.Boarding && trip.state != PassengerState.Onboard) continue;
                counts.TryGetValue("stop:" + trip.destination, out int n);
                counts["stop:" + trip.destination] = n + 1;
            }
            var here = Here();
            var active = new List<Pin>();
            foreach (var pin in pins)
            {
                if (pin.kind != "stop") continue;
                bool target = counts.ContainsKey(pin.id);
                if (target) active.Add(pin);
                if (target != pin.target)
                {
                    pin.target = target;
                    pin.mini.sprite = pin.big.sprite = target ? skin.destination : skin.stop;
                    pin.mini.rectTransform.sizeDelta = Vector2.one * (target ? 30 : 22);
                    pin.big.rectTransform.sizeDelta = Vector2.one * (target ? 34 : 24);
                    pin.label.gameObject.SetActive(target);
                    if (target) { pin.mini.transform.SetAsLastSibling(); pin.big.transform.SetAsLastSibling(); }
                }
                // Stops with nobody waiting fade back so the next pickup is easy to find.
                pin.mini.color = pin.big.color = new Color(1, 1, 1, target || waiting.Contains(pin.id) ? 1 : .45f);
            }
            active.Sort((a, b) => (a.world - here).sqrMagnitude.CompareTo((b.world - here).sqrMagnitude));
            Current.destinations.Clear();
            string small = "", large = "";
            for (int i = 0; i < active.Count; i++)
            {
                int metres = Mathf.RoundToInt((active[i].world - here).magnitude), people = counts[active[i].id];
                string detail = people + (people == 1 ? " passenger, " : " passengers, ") + metres + " m";
                Current.destinations.Add(active[i].id.Substring(5));
                if (i < 2) small += (i > 0 ? "\n" : "") + "<b>" + active[i].title + "</b>\n" + detail;
                if (i < 4) large += (i > 0 ? "\n" : "") + "<b>" + active[i].title + "</b>\n" + detail;
            }
            if (active.Count > 2) small += "\n+" + (active.Count - 2) + " more on the map";
            targetPanel.SetActive(active.Count > 0);
            if (active.Count > 0)
            {
                Set(targets, small);
                ((RectTransform)targetPanel.transform).sizeDelta = new Vector2(270, 26 + small.Split('\n').Length * 19);
            }
            Set(mapTargets, active.Count > 0 ? large : "No passengers yet. Stop at a bright\npassenger stop to pick someone up.");
        }
        private void RefreshPrompt(string currentZone)
        {
            string letter = "", text = "";
            bool stopped = game.vehicle.SpeedKmh < PassengerSession.StopThresholdKmh;
            if (game.Transferring) text = "Please wait, passengers are moving";
            else if (career != null && career.NearGarage != "") { text = stopped ? "Open garage" : "Stop here to open the garage"; letter = stopped ? "G" : ""; }
            else if (currentZone != "") { text = stopped ? "Pick up / drop off" : "Stop here for passengers"; letter = stopped ? "E" : ""; }
            bool show = text != "" && !game.Paused;
            Current.prompt = show ? (letter != "" ? "[" + letter + "] " : "") + text : "";
            promptBar.gameObject.SetActive(show);
            if (!show) return;
            promptKey.gameObject.SetActive(letter != "");
            Set(promptLetter, letter); Set(prompt, text);
            float x = letter != "" ? 66 : 32;
            prompt.rectTransform.anchoredPosition = new Vector2(x, 0);
            promptBar.sizeDelta = new Vector2(x + prompt.preferredWidth + 46, 46);
        }
        private void RefreshMessage(string latest, int stamp)
        {
            string notice = career != null ? career.Notice : "";
            if (stamp != lastStamp) { lastStamp = stamp; lastMessage = latest; messageUntil = Time.unscaledTime + 5; }
            bool warning = notice != "";
            string text = warning ? notice : Time.unscaledTime < messageUntil ? lastMessage : "";
            Current.message = text;
            messageBar.gameObject.SetActive(text != "");
            if (text == "") return;
            messageIcon.gameObject.SetActive(warning);
            Set(message, text);
            float x = warning ? 48 : 24;
            message.rectTransform.anchoredPosition = new Vector2(x, 0);
            messageBar.sizeDelta = new Vector2(x + message.preferredWidth + 40, 40);
        }

        // ---------- Maps ----------
        private Vector2 Here() => new Vector2(game.vehicle.transform.position.x, game.vehicle.transform.position.z);
        private void LateUpdate()
        {
            if (root == null) return;
            var here = Here();
            float heading = game.vehicle.transform.eulerAngles.y;
            if (MapOpen)
            {
                bigPlayer.rectTransform.anchoredPosition = (map.Normalize(here.x, here.y) - Centre) * BigSize;
                bigPlayer.rectTransform.localRotation = Quaternion.Euler(0, 0, -heading);
            }
            else if (root.gameObject.activeSelf)
            {
                miniMap.anchoredPosition = -MapData.ToView(here, mapYaw) * MiniScale;
                miniPlayer.rectTransform.localRotation = Quaternion.Euler(0, 0, mapYaw - heading);
            }
            for (int i = 0; i < pins.Count; i++)
            {
                var pin = pins[i];
                var view = MapData.ToView(pin.world - here, mapYaw);
                bool rim = MapData.ClampToRim(ref view, minimapMetres * .94f);
                // Only passenger destinations stay pinned to the rim, as a direction pointer.
                bool show = !rim || pin.target;
                if (pin.mini.enabled != show) pin.mini.enabled = show;
                if (show) pin.mini.rectTransform.anchoredPosition = view * MiniScale;
                var small = Current.minimap[i]; var large = Current.bigmap[i];
                small.kind = large.kind = pin.target ? "destination" : pin.kind;
                var p = pin.mini.rectTransform.anchoredPosition / MiniScale;
                small.x = p.x; small.y = p.y; small.visible = show && root.gameObject.activeSelf; small.rim = rim;
                var b = pin.big.rectTransform.anchoredPosition / BigSize;
                large.x = b.x + .5f; large.y = b.y + .5f; large.visible = MapOpen;
            }
        }
    }
}
