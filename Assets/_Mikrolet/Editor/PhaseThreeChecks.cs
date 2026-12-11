using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Mikrolet.Editor
{
    /// <summary>Phase 3 rules checked before every main build: fares, purchases, save and recovery.</summary>
    public static class PhaseThreeChecks
    {
        private static readonly List<string> cases = new List<string>();

        public static void Run()
        {
            cases.Clear();
            var config = EconomyConfig.Parse(File.ReadAllText("Assets/_Mikrolet/Resources/MikroletEconomy.json"));
            Check(config.Fare(5000, 150, 80, .2f) == 5700, "PRD example: base 5000, medium, 80%, +20% comfort = Rp5,700");
            Check(EconomyConfig.RoundTo100(2280) == 2300 && EconomyConfig.RoundTo100(2249) == 2200, "fares round to Rp100");
            Check(config.DistanceFactor(60) == .8f && config.DistanceFactor(150) == 1f && config.DistanceFactor(300) == 1.5f, "distance bands near/medium/far");
            Check(config.Fare(5000, 150, 80, 2f) == config.Fare(5000, 150, 80, .3f), "comfort bonus capped at 30%");
            Check(config.BaseFare("hotel") == 15000 && config.BaseFare("school") == 3000, "stop categories map to PRD base fares");

            int price = 3000;
            var session = new PassengerSession { FareAtBoarding = _ => price };
            session.Add(new PassengerTrip("lock-1", "terminal", "school", 1000));
            session.Interact("terminal", 0);
            session.Tick(.5f);
            price = 9000;
            session.Interact("school", 0);
            Check(session.Economy.Balance == 13000, "fare is locked at boarding, not at drop-off");

            session.RespawnSeconds = 1;
            session.NextDestination = (trip, generation) => "market";
            session.Tick(.5f);
            session.Tick(1.1f);
            var respawned = session.Trips[0];
            Check(respawned.state == PassengerState.Waiting && respawned.id == "lock-1~1" && respawned.destination == "market", "delivered passenger respawns as a new trip");
            session.Interact("terminal", 0); session.Tick(.5f); session.Interact("market", 0);
            Check(session.Economy.Balance == 22000 && session.CompletedCount == 2, "respawned trip pays once under its new id");

            var ledger = new EconomyLedger();
            ledger.Restore(20000);
            var state = new CustomizationState(config);
            Check(state.Owns("paint-stock") && state.Equipped("wheels") == "wheel-stock", "stock parts owned and fitted at start");
            Check(state.Buy(ledger, "paint-mint") == PurchaseResult.Bought && ledger.Balance == 10000, "valid purchase charges the price once");
            Check(state.Buy(ledger, "paint-mint") == PurchaseResult.AlreadyOwned && ledger.Balance == 10000, "second purchase of an owned item is free and refused");
            Check(state.Buy(ledger, "wheel-sport") == PurchaseResult.NotEnoughMoney && ledger.Balance == 10000 && !state.Owns("wheel-sport"), "unaffordable purchase leaves balance and inventory unchanged");
            Check(!state.Equip("wheel-sport") && state.Equipped("wheels") == "wheel-stock", "unowned part cannot be fitted");
            Check(state.Equip("paint-mint") && state.Equipped("paint") == "paint-mint", "owned part can be fitted");

            var store = new MemorySaveStore();
            var save = new SaveService(store);
            Check(save.Load() == null && save.Status == SaveStatus.New, "empty storage starts a new game");
            var data = new SaveData { balance = 10000, condition = 80, fuel = 100, completedTotal = 3 };
            state.WriteTo(data);
            Check(save.Write(data), "save write succeeds");
            data.balance = 4321;
            Check(save.Write(data), "second save write succeeds");
            var loaded = new SaveService(store).Load();
            Check(loaded != null && loaded.balance == 4321 && loaded.paint == "paint-mint" && loaded.owned.Contains("paint-mint") && loaded.completedTotal == 3, "save round-trips balance, parts and inventory");
            var restoredState = new CustomizationState(config);
            restoredState.Load(loaded);
            Check(restoredState.Equipped("paint") == "paint-mint" && restoredState.Owns("paint-mint"), "loaded save restores fitted parts");

            store.Values[SaveService.Key] = store.Values[SaveService.Key].Replace("4321", "99999");
            var tampered = new SaveService(store);
            Check(tampered.Load() == null && tampered.Status == SaveStatus.Corrupt, "edited save fails its checksum");
            var backup = tampered.RestoreBackup();
            Check(backup != null && backup.balance == 10000 && tampered.Status == SaveStatus.Restored, "backup restores the previous good save");
            Check(new SaveService(store).Load()?.balance == 10000, "restored backup becomes the main save");

            store.Values[SaveService.Key] = "{not json";
            var garbage = new SaveService(store);
            Check(garbage.Load() == null && garbage.Status == SaveStatus.Corrupt, "unreadable save is reported, not thrown");
            garbage.Reset();
            Check(store.Get(SaveService.Key) == null && store.Get(SaveService.BackupKey) != null, "new game clears the damaged save but keeps the backup");

            var stale = new SaveData { balance = 500, condition = 80, fuel = 100, paint = "paint-gone", wheels = "wheel-gone", bumper = "bumper-stock", owned = new List<string> { "paint-gone" } };
            var staleState = new CustomizationState(config);
            staleState.Load(stale);
            Check(staleState.Equipped("paint") == "paint-stock" && !staleState.Owns("paint-gone"), "unknown ids in an old save fall back to stock");

            store.Fail = true;
            Check(!new SaveService(store).Write(data), "blocked storage reports failure without throwing");

            Directory.CreateDirectory("Documentation");
            File.WriteAllText("Documentation/phase3-domain-checks.json",
                "{\"result\":\"passed\",\"assertions\":" + cases.Count + ",\"cases\":[" + string.Join(",", cases.ConvertAll(c => "\"" + c.Replace("\"", "'") + "\"")) + "]}");
            Debug.Log("MIKROLET_PHASE3_DOMAIN_CHECKS_PASSED " + cases.Count);
        }

        private static void Check(bool condition, string name)
        {
            if (!condition) throw new Exception("Phase 3 check failed: " + name);
            cases.Add(name);
        }
    }
}
