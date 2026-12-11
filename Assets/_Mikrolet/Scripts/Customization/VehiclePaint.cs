using System;
using UnityEngine;

namespace Mikrolet
{
    /// <summary>
    /// Paint swaps by material only: the body atlas gets a recoloured copy (Tools/Make-Paint-Atlases.py)
    /// and body-colour parts get a matching flat colour. Geometry and colliders are untouched.
    /// </summary>
    public sealed class VehiclePaint : MonoBehaviour
    {
        [Serializable] public sealed class Variant
        {
            public string id;
            public Material atlas, accent;
        }
        [Serializable] public sealed class AccentSlot
        {
            public Renderer renderer;
            public int materialIndex;
        }
        public Renderer[] atlasRenderers;
        public AccentSlot[] accents;
        public Variant[] variants;
        public string PaintId { get; private set; } = "";

        private void Awake() { if (variants != null && variants.Length > 0) Set(variants[0].id); }

        public bool Set(string id)
        {
            foreach (var variant in variants)
            {
                if (variant.id != id) continue;
                foreach (var body in atlasRenderers) body.sharedMaterial = variant.atlas;
                foreach (var slot in accents)
                {
                    var materials = slot.renderer.sharedMaterials;
                    materials[slot.materialIndex] = variant.accent;
                    slot.renderer.sharedMaterials = materials;
                }
                PaintId = id;
                return true;
            }
            return false;
        }
    }
}
