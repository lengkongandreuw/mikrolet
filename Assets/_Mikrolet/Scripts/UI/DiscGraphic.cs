using UnityEngine;
using UnityEngine.UI;

namespace Mikrolet
{
    /// <summary>Plain filled circle, used as the round mask behind the minimap frame.</summary>
    [RequireComponent(typeof(CanvasRenderer))]
    public sealed class DiscGraphic : MaskableGraphic
    {
        protected override void OnPopulateMesh(VertexHelper vh)
        {
            vh.Clear();
            RoadMapGraphic.Disc(vh, rectTransform.rect.center, rectTransform.rect.width * .5f, 64, color);
        }
    }
}
