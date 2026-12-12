using UnityEngine;

namespace Mikrolet
{
    /// <summary>The approved style B sprites (Angkot Window Decals). Filled in by PhaseFourHudSetup.</summary>
    public sealed class HudSkin : ScriptableObject
    {
        public Sprite panel, card, buttonNormal, buttonSelected, buttonDisabled, keycap, gaugeFrame, gaugeFill, minimapFrame, bigmapFrame;
        public Sprite player, stop, destination, garage, workshop, fuel, recovery, money, passenger, fuelLevel, condition, warning;
    }
}
