using System;
using System.Collections.Generic;
using UnityEngine;

namespace Mikrolet
{
    /// <summary>
    /// Fares, prices and catalogue, read from Resources/MikroletEconomy.json so balancing never needs code changes.
    /// fare = roundTo100(baseFare × distanceFactor × (0.75 + condition/400) × (1 + comfortBonus))
    /// </summary>
    [Serializable]
    public sealed class EconomyConfig
    {
        [Serializable] public sealed class DistanceBands { public float nearMaxMeters = 100, farMinMeters = 220, near = .8f, medium = 1, far = 1.5f; }
        [Serializable] public sealed class Category { public string id, title; public int baseFare; }
        [Serializable] public sealed class StopCategory { public string stop, category; }
        [Serializable] public sealed class Item { public string id, slot, name, brand, description; public int price; public float comfortBonus; }

        public int version, startBalance = 10000, startCondition = 80, startFuel = 100;
        public string currency = "Rp";
        public float maxComfortBonus = .3f, respawnSeconds = 90;
        public DistanceBands distance = new DistanceBands();
        public Category[] categories = new Category[0];
        public StopCategory[] stops = new StopCategory[0];
        public Item[] items = new Item[0];

        public const string ResourceName = "MikroletEconomy";
        public static readonly string[] Slots = { "paint", "wheels", "bumper" };

        public static EconomyConfig Load()
        {
            var asset = Resources.Load<TextAsset>(ResourceName);
            if (asset == null) throw new InvalidOperationException("Missing Resources/" + ResourceName + ".json");
            return Parse(asset.text);
        }
        public static EconomyConfig Parse(string json)
        {
            var config = JsonUtility.FromJson<EconomyConfig>(json);
            config.Validate();
            return config;
        }
        public void Validate()
        {
            if (version != 1) throw new InvalidOperationException("Unsupported economy config version " + version);
            var ids = new HashSet<string>();
            foreach (var item in items)
            {
                if (string.IsNullOrEmpty(item.id) || !ids.Add(item.id)) throw new InvalidOperationException("Duplicate or empty item id " + item.id);
                if (Array.IndexOf(Slots, item.slot) < 0) throw new InvalidOperationException("Unknown slot " + item.slot);
                if (item.price < 0) throw new InvalidOperationException("Negative price " + item.id);
            }
            foreach (var slot in Slots)
                if (Stock(slot) == null) throw new InvalidOperationException("Slot " + slot + " needs a free stock item");
            foreach (var stop in stops)
                if (CategoryOf(stop.stop) == null) throw new InvalidOperationException("Stop " + stop.stop + " has an unknown category");
        }

        public Category CategoryOf(string stopId)
        {
            foreach (var stop in stops)
                if (stop.stop == stopId)
                    foreach (var category in categories)
                        if (category.id == stop.category) return category;
            return null;
        }
        public int BaseFare(string stopId) => CategoryOf(stopId)?.baseFare ?? 4000;

        public float DistanceFactor(float meters) =>
            meters <= distance.nearMaxMeters ? distance.near : meters >= distance.farMinMeters ? distance.far : distance.medium;

        public static int RoundTo100(float value) => Mathf.RoundToInt(value / 100f) * 100;

        public int Fare(int baseFare, float meters, float condition, float comfortBonus)
        {
            condition = Mathf.Clamp(condition, 0, 100);
            comfortBonus = Mathf.Clamp(comfortBonus, 0, maxComfortBonus);
            return Mathf.Max(100, RoundTo100(baseFare * DistanceFactor(meters) * (.75f + condition / 400f) * (1 + comfortBonus)));
        }

        public Item ItemById(string id)
        {
            foreach (var item in items) if (item.id == id) return item;
            return null;
        }
        public Item Stock(string slot)
        {
            foreach (var item in items) if (item.slot == slot && item.price == 0) return item;
            return null;
        }
        public List<Item> ItemsIn(string slot)
        {
            var list = new List<Item>();
            foreach (var item in items) if (item.slot == slot) list.Add(item);
            return list;
        }
    }
}
