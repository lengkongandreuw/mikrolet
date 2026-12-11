using System;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Mikrolet
{
    /// <summary>
    /// Swaps visual parts that already sit on their anchors. Only renderers are toggled,
    /// so the collider, driving rules and wheel pivots are unaffected.
    /// </summary>
    public sealed class VehiclePartSwapper : MonoBehaviour
    {
        [Serializable] public sealed class Variant
        {
            public string id;
            public GameObject[] objects;
        }
        public Variant[] wheels;
        public Variant[] frontBumpers;
        public int WheelIndex { get; private set; }
        public int FrontBumperIndex { get; private set; }
        public string WheelId => IdOf(wheels, WheelIndex);
        public string FrontBumperId => IdOf(frontBumpers, FrontBumperIndex);

        private void Awake()
        {
            SetWheels(0);
            SetFrontBumper(0);
        }
        private void Update()
        {
            var key = Keyboard.current;
            if (key == null) return;
            if (key.digit1Key.wasPressedThisFrame) SetWheels(WheelIndex + 1);
            if (key.digit2Key.wasPressedThisFrame) SetFrontBumper(FrontBumperIndex + 1);
        }
        public void SetWheels(int index) { WheelIndex = Show(wheels, index); }
        public void SetFrontBumper(int index) { FrontBumperIndex = Show(frontBumpers, index); }

        private static int Show(Variant[] slot, int index)
        {
            if (slot == null || slot.Length == 0) return 0;
            index = ((index % slot.Length) + slot.Length) % slot.Length;
            for (int i = 0; i < slot.Length; i++)
                foreach (var part in slot[i].objects)
                    part.SetActive(i == index);
            return index;
        }
        private static string IdOf(Variant[] slot, int index) =>
            slot == null || slot.Length == 0 ? "" : slot[index].id;
    }
}
