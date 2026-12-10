using System;
using System.IO;
using UnityEngine;

namespace Mikrolet.Editor
{
    public static class PhaseOneChecks
    {
        public static void Run()
        {
            var session = new PassengerSession();
            for (int i = 0; i < 9; i++) session.Add(new PassengerTrip("test-" + i, "terminal", "school", 3000));
            session.Interact("terminal", 3);
            Require(session.OccupiedSeats == 0, "3 km/h must block boarding");
            session.Interact("terminal", float.NaN);
            Require(session.OccupiedSeats == 0, "Invalid speed must block boarding");
            for (int i = 0; i < 8; i++) session.Interact("terminal", 0);
            session.Interact("terminal", 0);
            Require(session.OccupiedSeats == 8, "Capacity must include boarding reservations");
            session.Interact("school", 0);
            Require(session.CompletedCount == 0, "Boarding cannot be paid before onboard");
            session.Tick(0.5f);
            session.Interact("market", 0);
            Require(session.Economy.Balance == 10000, "Wrong destination must not pay");
            session.Interact("school", 3);
            Require(session.CompletedCount == 0, "Moving drop-off must not pay");
            session.Interact("school", 0);
            Require(session.CompletedCount == 8 && session.Economy.Balance == 34000, "One payout for each of 8 passengers");
            for (int i = 0; i < 20; i++) session.Interact("school", 0);
            Require(session.Economy.Balance == 34000, "Repeated E while exiting must not pay");
            session.Tick(0.5f);
            session.Interact("school", 0);
            Require(session.OccupiedSeats == 0 && session.Economy.Balance == 34000, "Despawn must free seats without paying twice");
            Require(!session.Economy.CreditOnce("test-0", 3000), "Ledger must reject an already-paid trip ID");
            Require(!session.Economy.CreditOnce("invalid", -3000), "Negative credit must be rejected");
            bool duplicateRejected = false;
            try { session.Add(new PassengerTrip("test-0", "terminal", "school", 3000)); }
            catch (ArgumentException) { duplicateRejected = true; }
            Require(duplicateRejected, "Duplicate passenger ID must be rejected");
            var reloaded = new PassengerSession();
            Require(reloaded.Economy.Balance == 10000 && reloaded.CompletedCount == 0, "New scene session must reset cleanly");
            Directory.CreateDirectory("Documentation");
            File.WriteAllText("Documentation/phase1-domain-checks.json", "{\"result\":\"passed\",\"assertions\":13,\"cases\":[\"speed gate\",\"invalid speed\",\"capacity reservations\",\"boarding gate\",\"wrong destination\",\"moving dropoff\",\"batch settlement\",\"repeat interaction\",\"seat release\",\"duplicate receipt\",\"negative credit\",\"duplicate passenger\",\"session reset\"]}");
            Debug.Log("MIKROLET_PHASE1_DOMAIN_CHECKS_PASSED");
        }
        private static void Require(bool condition, string message)
        {
            if (!condition) throw new Exception("Phase 1 acceptance check failed: " + message);
        }
    }
}
