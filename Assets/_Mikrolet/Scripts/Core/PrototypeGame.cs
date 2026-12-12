using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Mikrolet
{
    [Serializable] public sealed class PrototypeZone
    {
        public string id, title;
        public Vector3 position;
        public Renderer marker;
        public bool customQueue;
        public Vector3 waitingPoint, queueDirection, queueNormal;
    }
    [Serializable] public sealed class PassengerSeed
    {
        public string id, pickup, destination;
        public int fare;
    }
    public sealed class PrototypeGame : MonoBehaviour
    {
        public ArcadeVehicle vehicle;
        public Camera followCamera;
        public Text status, controls, objective, feedback;
        public PrototypeZone[] zones;
        public Transform[] passengerVisuals;
        public Transform[] passengerSeats;
        public string developmentPhase = "1";
        public string vehicleAssetId = "placeholder";
        public int vehicleTriangleCount;
        public VehiclePartSwapper parts;
        public PassengerSeed[] tripSeeds;
        public string mapId = "prototype";
        [Tooltip("Phase 3 career layer: config fares, garage and save. Empty in the phase scenes.")]
        public CareerController career;
        public PassengerPresentation passengerPresentation;
        [Tooltip("Phase 4 HUD with the minimap and city map. Empty in the phase scenes, which keep the diagnostic text.")]
        public HudController hud;
        private PassengerSession session;
        private int messageStamp;
        private string message = "Welcome to the terminal. Stop and press E to board a passenger.";
        private bool paused;
        private float clock, telemetryClock, smoothDelta = 1f / 60;
        private string sessionId;
        private readonly Vector3 cameraOffset = new Vector3(12, 19, -20);
        [DllImport("__Internal")] private static extern void MikroletPhaseOneReport(string json);
        [Serializable] private sealed class State
        {
            public string phase, sessionId, zone, message, vehicleAssetId, wheelId, frontBumperId, scene, mapId;
            public string paintId, saveStatus, nearGarage, garageSlot, garageSelection, garageMessage, notice;
            public bool garageOpen, recoveryPrompt, lastSaveOk;
            public bool passengerTransfer;
            public HudController.View hud;
            public string passengerVisualVersion;
            public int condition, fuel, saveWrites, completedTotal;
            public List<string> owned = new List<string>();
            public List<GarageView> garages = new List<GarageView>();
            public int zoneCount;
            public int vehicleTriangleCount;
            public float x, z, speed, heading, fps;
            public bool paused;
            public int balance, occupied, completed, resets, collisionStops;
            public List<TripView> passengers = new List<TripView>();
            public List<FareReceipt> receipts = new List<FareReceipt>();
            public List<ZoneView> zones = new List<ZoneView>();
        }
        [Serializable] private sealed class ZoneView { public string id, title; public float x, z; }
        [Serializable] private sealed class GarageView { public string id, title; public float x, z; }
        [Serializable] private sealed class TripView
        {
            public string id, pickup, destination, state;
            public int fare, seat;
            public string archetype, animation;
            public bool visible;
            public float visualX, visualY, visualZ, scaleY, localX, localY, localZ;
        }
        private void Start()
        {
            Application.targetFrameRate = 60;
            sessionId = Guid.NewGuid().ToString("N");
            session = new PassengerSession();
            if (tripSeeds != null && tripSeeds.Length > 0)
                foreach (var seed in tripSeeds) session.Add(new PassengerTrip(seed.id, seed.pickup, seed.destination, seed.fare));
            else
            {
                for (int i = 0; i < 9; i++) session.Add(new PassengerTrip("terminal-school-" + (i + 1), "terminal", "school", 3000));
                session.Add(new PassengerTrip("school-market-1", "school", "market", 4000));
                session.Add(new PassengerTrip("market-terminal-1", "market", "terminal", 5000));
            }
            if (passengerVisuals.Length != session.Trips.Count) throw new InvalidOperationException("Passenger visual count does not match trip seeds.");
            controls.text = "W / S  Accelerate, brake & reverse     A / D  Steer     SPACE  Handbrake\nE  Pick up / drop off     R  Recover to terminal     P / ESC  Pause";
            if (career != null) career.Bind(this, session);
            if (passengerPresentation != null) passengerPresentation.Bind(this, session);
            if (career != null) controls.text += "     G  Garage";
            else if (parts != null) controls.text += "     1  Wheels     2  Bumper";
            // Same view direction as the follow camera, so up on the minimap is up on screen.
            if (hud != null) hud.Bind(this, session, Mathf.Atan2(-cameraOffset.x, 3 - cameraOffset.z) * Mathf.Rad2Deg);
            followCamera.transform.position = vehicle.transform.position + cameraOffset;
            followCamera.transform.LookAt(vehicle.transform.position + Vector3.forward * 3);
            Report();
        }
        private void Update()
        {
            if (session == null) return;
            var key = Keyboard.current;
            bool blocked = InputBlocked;
            if (!blocked && key != null && (key.pKey.wasPressedThisFrame || key.escapeKey.wasPressedThisFrame)) paused = !paused;
            if (!paused && !blocked)
            {
                clock += Time.deltaTime;
                session.Tick(Time.deltaTime);
                if (!blocked && key != null && key.eKey.wasPressedThisFrame)
                    ShowMessage(session.Interact(CurrentZone(), vehicle.SpeedKmh));
            }
            bool transferring = Transferring;
            if (transferring) vehicle.StopForPassengers();
            vehicle.Paused = paused || blocked || transferring;
            UpdateVisuals();
            smoothDelta = Mathf.Lerp(smoothDelta, Time.unscaledDeltaTime, 0.04f);
            telemetryClock += Time.unscaledDeltaTime;
            if (telemetryClock > 0.1f) { telemetryClock = 0; Report(); }
        }
        private string CurrentZone()
        {
            foreach (var zone in zones)
                if (Vector2.Distance(new Vector2(vehicle.transform.position.x, vehicle.transform.position.z),
                        new Vector2(zone.position.x, zone.position.z)) <= 4.5f) return zone.id;
            return "";
        }
        public bool Paused => paused;
        /// <summary>A career screen or the city map is open, so driving and passenger keys are ignored.</summary>
        public bool InputBlocked => (career != null && career.BlocksInput) || (hud != null && hud.BlocksInput);
        public bool Transferring => passengerPresentation != null && passengerPresentation.IsTransferring;
        public void ShowMessage(string text) { message = text; messageStamp++; }
        public Vector3 ZonePosition(string id) => Zone(id).position;
        public List<string> ZoneIds()
        {
            var ids = new List<string>();
            foreach (var zone in zones) ids.Add(zone.id);
            return ids;
        }
        public void SetHudVisible(bool visible)
        {
            if (hud != null) { hud.SetVisible(visible); return; }
            foreach (var text in new[] { status, controls, objective, feedback }) if (text != null) text.enabled = visible;
        }
        private PrototypeZone Zone(string id)
        {
            foreach (var zone in zones) if (zone.id == id) return zone;
            return zones[0];
        }
        private void UpdateVisuals()
        {
            if (passengerPresentation != null)
            {
                passengerPresentation.Render(paused || InputBlocked);
                return;
            }
            for (int i = 0; i < session.Trips.Count; i++)
            {
                var trip = session.Trips[i];
                var visual = passengerVisuals[i];
                var pickup = Zone(trip.pickup);
                int rank = 0;
                for (int j = 0; j < i; j++) if (session.Trips[j].pickup == trip.pickup) rank++;
                var spawn = pickup.customQueue ? pickup.waitingPoint + pickup.queueDirection * ((rank % 5 - 2) * 1.25f) + pickup.queueNormal * (rank / 5 * .55f) :
                    pickup.position + new Vector3(5.2f + (i % 3) * 0.8f, 0.9f, (i % 9 / 3 - 1) * 1.2f);
                var door = vehicle.transform.position + vehicle.transform.right * 1.5f + Vector3.up * 0.9f;
                if (trip.state == PassengerState.Waiting) visual.position = spawn;
                else if (trip.state == PassengerState.Boarding) visual.position = Vector3.Lerp(spawn, door, trip.timer / 0.45f);
                else if (trip.state == PassengerState.Onboard) visual.position = passengerSeats[trip.seat].position;
                else if (trip.state == PassengerState.Exiting)
                    visual.position = Vector3.Lerp(door, Zone(trip.destination).customQueue ? Zone(trip.destination).waitingPoint :
                        Zone(trip.destination).position + new Vector3(5.2f, 0.9f, -2), trip.timer / 0.45f);
                visual.gameObject.SetActive(trip.state != PassengerState.Despawned);
                visual.localScale = trip.state == PassengerState.Onboard ? new Vector3(0.24f, 0.3f, 0.24f) : new Vector3(0.5f, 0.8f, 0.5f);
            }
        }
        private void ShowDiagnosticText(string destination, string currentZone)
        {
            status.text = "MIKROLET / " + (mapId == "prototype" ? "DRIVING PROTOTYPE" : "MASTER MAP V2") + "\nRp" + session.Economy.Balance.ToString("N0") + "    SEATS " + session.OccupiedSeats + "/8" +
                (career != null ? "    CONDITION " + career.Condition + "%" : "") + "\n" +
                Mathf.RoundToInt(vehicle.SpeedKmh) + " km/h    " + (paused ? "PAUSED" : Mathf.RoundToInt(1 / Mathf.Max(0.001f, smoothDelta)) + " FPS") +
                "\nCOMPLETED " + session.CompletedCount + "    " + (currentZone == "" ? "ON THE ROAD" : Zone(currentZone).title);
            objective.text = destination;
            string hint = currentZone != "" && vehicle.SpeedKmh < 3 ? "[ E ]  PICK UP / DROP OFF" : "Stop inside a marked zone below 3 km/h.";
            if (passengerPresentation != null && passengerPresentation.IsTransferring) hint = "Passengers are boarding / getting off. Please wait before driving.";
            if (career != null && career.NearGarage != "" && !career.GarageOpen) hint = vehicle.SpeedKmh < 3 ? "[ G ]  OPEN GARAGE" : "Stop at the garage marker to customise.";
            feedback.text = message + "\n" + hint + (career != null && career.Notice != "" ? "\n" + career.Notice : "");
        }
        private void Report()
        {
            var currentZone = CurrentZone();
            var targets = new Dictionary<string, int>();
            foreach (var trip in session.Trips)
                if (trip.state == PassengerState.Boarding || trip.state == PassengerState.Onboard)
                {
                    if (!targets.ContainsKey(trip.destination)) targets.Add(trip.destination, 0);
                    targets[trip.destination]++;
                }
            string destination = "No passengers onboard. Find a marked stop.";
            if (targets.Count > 0)
            {
                destination = "DESTINATIONS";
                foreach (var target in targets)
                {
                    float distance = Vector3.Distance(vehicle.transform.position, Zone(target.Key).position);
                    destination += "\n" + Zone(target.Key).title + "  /  " + target.Value + " pax  /  " + Mathf.RoundToInt(distance) + " m";
                }
            }
            foreach (var zone in zones)
            {
                bool active = targets.ContainsKey(zone.id);
                zone.marker.material.SetColor("_BaseColor", active ? new Color(1, 0.77f, 0.22f) : new Color(0.45f, 0.73f, 0.63f));
            }
            if (hud != null) hud.Refresh(currentZone, message, messageStamp);
            else ShowDiagnosticText(destination, currentZone);
            var state = new State { phase = developmentPhase, vehicleAssetId = vehicleAssetId, vehicleTriangleCount = vehicleTriangleCount,
                sessionId = sessionId, zone = currentZone, message = message,
                x = vehicle.transform.position.x, z = vehicle.transform.position.z, speed = vehicle.Speed,
                heading = vehicle.transform.eulerAngles.y, fps = 1 / Mathf.Max(0.001f, smoothDelta), paused = paused,
                balance = session.Economy.Balance, occupied = session.OccupiedSeats, completed = session.CompletedCount,
                resets = vehicle.ResetCount, collisionStops = vehicle.CollisionStops,
                mapId = mapId, scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene().name, zoneCount = zones.Length,
                wheelId = parts != null ? parts.WheelId : "", frontBumperId = parts != null ? parts.FrontBumperId : "" };
            if (career != null && career.Save != null)
            {
                state.paintId = career.PaintId; state.saveStatus = career.Save.Status.ToString(); state.saveWrites = career.Save.Writes;
                state.lastSaveOk = career.Save.LastWriteOk; state.nearGarage = career.NearGarage; state.garageOpen = career.GarageOpen;
                state.garageSlot = career.GarageSlot; state.garageSelection = career.GarageSelection; state.garageMessage = career.GarageMessage;
                state.recoveryPrompt = career.RecoveryPromptOpen; state.condition = career.Condition; state.fuel = career.Fuel;
                state.completedTotal = career.CompletedTotal; state.notice = career.Notice; state.owned = career.Customization.Owned();
                foreach (var spot in career.garages) state.garages.Add(new GarageView { id = spot.id, title = spot.title, x = spot.position.x, z = spot.position.z });
            }
            if (hud != null) state.hud = hud.Current;
            state.passengerVisualVersion = passengerPresentation != null ? "characters-v1" : "capsules";
            state.passengerTransfer = passengerPresentation != null && passengerPresentation.IsTransferring;
            for (int i = 0; i < session.Trips.Count; i++)
            {
                var trip = session.Trips[i];
                var view = new TripView { id = trip.id, pickup = trip.pickup, destination = trip.destination,
                    state = trip.state.ToString(), fare = trip.fare, seat = trip.seat };
                if (passengerPresentation != null)
                {
                    var actor = passengerPresentation.Actor(i); var p = actor.transform.position;
                    var local = vehicle.transform.InverseTransformPoint(p);
                    view.archetype = actor.archetypeId; view.animation = actor.Animation; view.visible = actor.Visible;
                    view.visualX = p.x; view.visualY = p.y; view.visualZ = p.z; view.scaleY = actor.transform.localScale.y;
                    view.localX = local.x; view.localY = local.y; view.localZ = local.z;
                }
                state.passengers.Add(view);
            }
            foreach (var receipt in session.Economy.Receipts) state.receipts.Add(receipt);
            foreach (var zone in zones) state.zones.Add(new ZoneView { id = zone.id, title = zone.title, x = zone.position.x, z = zone.position.z });
#if UNITY_WEBGL && !UNITY_EDITOR
            MikroletPhaseOneReport(JsonUtility.ToJson(state));
#endif
        }
        private void LateUpdate()
        {
            if (career != null && career.GarageOpen) return;
            followCamera.transform.position = Vector3.Lerp(followCamera.transform.position, vehicle.transform.position + cameraOffset,
                1 - Mathf.Exp(-5 * Time.deltaTime));
            followCamera.transform.LookAt(vehicle.transform.position + Vector3.forward * 3);
        }
    }
}
