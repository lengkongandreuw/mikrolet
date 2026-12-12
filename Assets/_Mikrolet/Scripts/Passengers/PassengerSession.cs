using System;
using System.Collections.Generic;

namespace Mikrolet
{
    public enum PassengerState { Waiting, Boarding, Onboard, Exiting, Despawned }

    [Serializable]
    public sealed class PassengerTrip
    {
        public string id, baseId, pickup, destination;
        public int fare, seat = -1, generation;
        public PassengerState state;
        public float timer;
        public float transitionSeconds = .45f;
        public PassengerTrip(string id, string pickup, string destination, int fare)
        {
            this.id = id; baseId = id; this.pickup = pickup; this.destination = destination; this.fare = fare;
        }
    }

    [Serializable]
    public sealed class FareReceipt
    {
        public string tripId;
        public int amount;
        public FareReceipt(string id, int amount) { tripId = id; this.amount = amount; }
    }

    public sealed class EconomyLedger
    {
        private readonly HashSet<string> paid = new HashSet<string>();
        private readonly List<FareReceipt> receipts = new List<FareReceipt>();
        private readonly HashSet<string> purchases = new HashSet<string>();
        public int Balance { get; private set; } = 10000;
        public IReadOnlyList<FareReceipt> Receipts => receipts;
        /// <summary>Sets the opening balance from config or a save. Only valid before any money moved.</summary>
        public void Restore(int balance)
        {
            if (balance < 0 || receipts.Count > 0 || purchases.Count > 0) throw new InvalidOperationException("Balance can only be restored on a fresh ledger.");
            Balance = balance;
        }
        /// <summary>Charges once per purchase ID; never lets the balance go negative.</summary>
        public bool TrySpend(string purchaseId, int amount)
        {
            if (string.IsNullOrEmpty(purchaseId) || amount < 0 || amount > Balance || purchases.Contains(purchaseId)) return false;
            purchases.Add(purchaseId);
            Balance -= amount;
            return true;
        }
        public bool CreditOnce(string tripId, int amount)
        {
            if (string.IsNullOrEmpty(tripId) || amount <= 0 || !paid.Add(tripId)) return false;
            Balance += amount;
            receipts.Add(new FareReceipt(tripId, amount));
            return true;
        }
    }

    public sealed class PassengerSession
    {
        public const int Capacity = 8;
        public const float StopThresholdKmh = 3;
        private readonly List<PassengerTrip> trips = new List<PassengerTrip>();
        private readonly HashSet<string> ids = new HashSet<string>();
        public readonly EconomyLedger Economy = new EconomyLedger();
        /// <summary>Optional: prices a trip when it boards. The fare is then locked until drop-off.</summary>
        public Func<PassengerTrip, int> FareAtBoarding;
        /// <summary>Optional: after this many seconds a delivered passenger is replaced by a new trip at the same stop.</summary>
        public float RespawnSeconds;
        public Func<PassengerTrip, int, string> NextDestination;
        // Presentation may supply real walking times; legacy prototype scenes retain .45 s.
        // A negative/non-finite result means the pedestrian route is blocked.
        public Func<PassengerTrip, float> BoardingDuration, ExitingDuration;
        public bool WaitForExitsBeforeBoarding;
        public IReadOnlyList<PassengerTrip> Trips => trips;
        public int CompletedCount => Economy.Receipts.Count;
        public int OccupiedSeats
        {
            get
            {
                int count = 0;
                foreach (var trip in trips)
                    if (trip.state == PassengerState.Boarding || trip.state == PassengerState.Onboard || trip.state == PassengerState.Exiting) count++;
                return count;
            }
        }
        public void Add(PassengerTrip trip)
        {
            if (trip == null || string.IsNullOrEmpty(trip.id) || trip.pickup == trip.destination ||
                string.IsNullOrEmpty(trip.pickup) || string.IsNullOrEmpty(trip.destination) || trip.fare < 0 ||
                (trip.fare == 0 && FareAtBoarding == null) || !ids.Add(trip.id))
                throw new ArgumentException("Invalid or duplicate passenger trip.");
            trips.Add(trip);
        }
        public string Interact(string zone, float speedKmh)
        {
            if (float.IsNaN(speedKmh) || float.IsInfinity(speedKmh) || Math.Abs(speedKmh) >= StopThresholdKmh)
                return "Stop below 3 km/h to pick up or drop off.";
            if (string.IsNullOrEmpty(zone)) return "Stop inside a marked pickup / drop-off zone.";
            int count = 0, earned = 0; bool exitBlocked = false;
            foreach (var trip in trips)
            {
                if (trip.state != PassengerState.Onboard || trip.destination != zone) continue;
                float duration = ExitingDuration != null ? ExitingDuration(trip) : .45f;
                if (!ValidDuration(duration)) { exitBlocked = true; continue; }
                // Transition before crediting: repeated E cannot settle this trip again.
                trip.state = PassengerState.Exiting;
                trip.timer = 0;
                trip.transitionSeconds = duration;
                count++;
                if (Economy.CreditOnce(trip.id, trip.fare)) earned += trip.fare;
            }
            if (count > 0) return "DROPPED OFF " + count + "  /  +Rp" + earned.ToString("N0");
            if (exitBlocked) return "Leave room beside the passenger door, then press E again.";
            if (WaitForExitsBeforeBoarding)
                foreach (var trip in trips)
                    if (trip.state == PassengerState.Exiting) return "Please wait for passengers to finish getting off.";
            if (OccupiedSeats >= Capacity) return "All 8 seats are occupied.";
            foreach (var trip in trips)
            {
                if (trip.state != PassengerState.Waiting || trip.pickup != zone) continue;
                float duration = BoardingDuration != null ? BoardingDuration(trip) : .45f;
                if (!ValidDuration(duration)) return "Leave a clear walking route to the passenger door, then press E again.";
                if (FareAtBoarding != null)
                {
                    int fare = FareAtBoarding(trip);
                    if (fare <= 0) return "This passenger has no valid fare.";
                    trip.fare = fare;
                }
                trip.seat = FindFreeSeat();
                trip.state = PassengerState.Boarding;
                trip.timer = 0;
                trip.transitionSeconds = duration;
                return "BOARDING  /  Destination: " + trip.destination.ToUpperInvariant() + "  /  Fare Rp" + trip.fare.ToString("N0");
            }
            return "No matching drop-off or waiting passenger here.";
        }
        private static bool ValidDuration(float value) => !float.IsNaN(value) && !float.IsInfinity(value) && value > 0 && value <= 120;
        private int FindFreeSeat()
        {
            for (int seat = 0; seat < Capacity; seat++)
            {
                bool used = false;
                foreach (var trip in trips)
                    if (trip.state != PassengerState.Waiting && trip.state != PassengerState.Despawned && trip.seat == seat) used = true;
                if (!used) return seat;
            }
            throw new InvalidOperationException("Seat reservation failed.");
        }
        private void Respawn(PassengerTrip trip)
        {
            int generation = trip.generation + 1;
            string destination = NextDestination(trip, generation);
            string id = trip.baseId + "~" + generation;
            if (string.IsNullOrEmpty(destination) || destination == trip.pickup || !ids.Add(id)) { trip.timer = 0; return; }
            trip.generation = generation;
            trip.id = id;
            trip.destination = destination;
            trip.fare = FareAtBoarding != null ? 0 : trip.fare;
            trip.seat = -1;
            trip.timer = 0;
            trip.state = PassengerState.Waiting;
        }
        public void Tick(float delta)
        {
            foreach (var trip in trips)
            {
                if (trip.state == PassengerState.Despawned && RespawnSeconds > 0 && NextDestination != null)
                {
                    trip.timer += delta;
                    if (trip.timer >= RespawnSeconds) Respawn(trip);
                    continue;
                }
                if (trip.state != PassengerState.Boarding && trip.state != PassengerState.Exiting) continue;
                trip.timer += delta;
                if (trip.timer < trip.transitionSeconds) continue;
                if (trip.state == PassengerState.Boarding) trip.state = PassengerState.Onboard;
                else { trip.state = PassengerState.Despawned; trip.seat = -1; }
                trip.timer = 0;
            }
        }
    }
}
