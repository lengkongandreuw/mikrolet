using System.Collections.Generic;

namespace Mikrolet
{
    public enum PurchaseResult { Bought, AlreadyOwned, NotEnoughMoney, UnknownItem }

    /// <summary>What the player owns and has fitted. Stock items are always owned. No Unity dependencies, so editor checks can run it.</summary>
    public sealed class CustomizationState
    {
        private readonly EconomyConfig config;
        private readonly HashSet<string> owned = new HashSet<string>();
        private readonly Dictionary<string, string> equipped = new Dictionary<string, string>();

        public CustomizationState(EconomyConfig config)
        {
            this.config = config;
            foreach (var slot in EconomyConfig.Slots)
            {
                var stock = config.Stock(slot);
                owned.Add(stock.id);
                equipped[slot] = stock.id;
            }
        }

        public bool Owns(string id) => owned.Contains(id);
        public string Equipped(string slot) => equipped[slot];
        public List<string> Owned() => new List<string>(owned);

        public PurchaseResult Buy(EconomyLedger ledger, string id)
        {
            var item = config.ItemById(id);
            if (item == null) return PurchaseResult.UnknownItem;
            if (owned.Contains(id)) return PurchaseResult.AlreadyOwned;
            if (!ledger.TrySpend("buy:" + id, item.price)) return PurchaseResult.NotEnoughMoney;
            owned.Add(id);
            return PurchaseResult.Bought;
        }

        public bool Equip(string id)
        {
            var item = config.ItemById(id);
            if (item == null || !owned.Contains(id)) return false;
            equipped[item.slot] = id;
            return true;
        }

        public float ComfortBonus()
        {
            float bonus = 0;
            foreach (var id in equipped.Values) bonus += config.ItemById(id).comfortBonus;
            return bonus;
        }

        /// <summary>Applies saved data; unknown or unowned ids fall back to stock so an old save never breaks the game.</summary>
        public void Load(SaveData data)
        {
            foreach (var id in data.owned)
                if (config.ItemById(id) != null) owned.Add(id);
            foreach (var id in new[] { data.paint, data.wheels, data.bumper }) Equip(id);
        }

        public void WriteTo(SaveData data)
        {
            data.owned = Owned();
            data.paint = equipped["paint"];
            data.wheels = equipped["wheels"];
            data.bumper = equipped["bumper"];
        }
    }
}
