using System;
using System.Collections.Generic;

namespace Mikrolet
{
    public enum PassengerState { Waiting, Boarding, Onboard, Exiting, Despawned }

    [Serializable]
    public sealed class PassengerTrip
    {
        public string id, pickup, destination;
        public int fare, seat = -1;
        public PassengerState state;
        public float timer;
        public PassengerTrip(string id, string pickup, string destination, int fare)
        {
            this.id = id; this.pickup = pickup; this.destination = destination; this.fare = fare;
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
        public int Balance { get; private set; } = 10000;
        public IReadOnlyList<FareReceipt> Receipts => receipts;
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
                string.IsNullOrEmpty(trip.pickup) || string.IsNullOrEmpty(trip.destination) || trip.fare <= 0 || !ids.Add(trip.id))
                throw new ArgumentException("Invalid or duplicate passenger trip.");
            trips.Add(trip);
        }
        public string Interact(string zone, float speedKmh)
        {
            if (float.IsNaN(speedKmh) || float.IsInfinity(speedKmh) || Math.Abs(speedKmh) >= StopThresholdKmh)
                return "Stop below 3 km/h to pick up or drop off.";
            if (string.IsNullOrEmpty(zone)) return "Stop inside a marked pickup / drop-off zone.";
            int count = 0, earned = 0;
            foreach (var trip in trips)
            {
                if (trip.state != PassengerState.Onboard || trip.destination != zone) continue;
                // Transition before crediting: repeated E cannot settle this trip again.
                trip.state = PassengerState.Exiting;
                trip.timer = 0;
                count++;
                if (Economy.CreditOnce(trip.id, trip.fare)) earned += trip.fare;
            }
            if (count > 0) return "DROPPED OFF " + count + "  /  +Rp" + earned.ToString("N0");
            if (OccupiedSeats >= Capacity) return "All 8 seats are occupied.";
            foreach (var trip in trips)
            {
                if (trip.state != PassengerState.Waiting || trip.pickup != zone) continue;
                trip.seat = FindFreeSeat();
                trip.state = PassengerState.Boarding;
                trip.timer = 0;
                return "BOARDING  /  Destination: " + trip.destination.ToUpperInvariant();
            }
            return "No matching drop-off or waiting passenger here.";
        }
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
        public void Tick(float delta)
        {
            foreach (var trip in trips)
            {
                if (trip.state != PassengerState.Boarding && trip.state != PassengerState.Exiting) continue;
                trip.timer += delta;
                if (trip.timer < 0.45f) continue;
                if (trip.state == PassengerState.Boarding) trip.state = PassengerState.Onboard;
                else { trip.state = PassengerState.Despawned; trip.seat = -1; }
                trip.timer = 0;
            }
        }
    }
}
