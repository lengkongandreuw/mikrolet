using UnityEngine;
using UnityEngine.UI;

namespace Mikrolet
{
    /// <summary>Draws the city map as one flat UI mesh from MapData. The rect width covers the whole world.</summary>
    [RequireComponent(typeof(CanvasRenderer))]
    public sealed class RoadMapGraphic : MaskableGraphic
    {
        public static readonly Color32 Water = new Color32(126, 190, 214, 255), Land = new Color32(191, 211, 162, 255),
            District = new Color32(236, 224, 189, 255), Building = new Color32(205, 181, 139, 255), Road = new Color32(84, 102, 122, 255);
        private MapData data;
        private float scale;
        private Vector2 centre;
        public void Show(MapData map) { data = map; SetVerticesDirty(); }

        protected override void OnPopulateMesh(VertexHelper vh)
        {
            vh.Clear();
            if (data == null) return;
            scale = rectTransform.rect.width / data.sizeMetres;
            centre = rectTransform.rect.center;
            float half = data.sizeMetres * .5f;
            Box(vh, new[] { -half, -half, half, half }, Water);
            // The coast outline is star-shaped around its last corner, the far inland one.
            int count = data.land.Length / 2, start = vh.currentVertCount;
            for (int i = 0; i < count; i++) vh.AddVert(At(data.land[i * 2], data.land[i * 2 + 1]), Land, Vector2.zero);
            for (int i = 0; i < count - 2; i++) vh.AddTriangle(start + count - 1, start + i, start + i + 1);
            foreach (var district in data.districts) Box(vh, district.rect, District);
            foreach (var road in data.roads)
            {
                int points = road.points.Length / 2;
                float radius = road.width * .5f * scale;
                for (int i = 0; i < points; i++)
                {
                    var a = At(road.points[i * 2], road.points[i * 2 + 1]);
                    Disc(vh, a, radius, 8, Road);
                    if (i == points - 1 && !road.closed) break;
                    int next = (i + 1) % points;
                    var b = At(road.points[next * 2], road.points[next * 2 + 1]);
                    var along = (b - a).normalized;
                    var side = new Vector2(-along.y, along.x) * radius;
                    Quad(vh, a - side, a + side, b + side, b - side, Road);
                }
            }
            foreach (var building in data.buildings) Box(vh, building.rect, Building);
        }

        private Vector2 At(float x, float z) => centre + new Vector2(x, z) * scale;
        private void Box(VertexHelper vh, float[] r, Color32 fill) => Quad(vh, At(r[0], r[1]), At(r[0], r[3]), At(r[2], r[3]), At(r[2], r[1]), fill);
        private static void Quad(VertexHelper vh, Vector2 a, Vector2 b, Vector2 c, Vector2 d, Color32 fill)
        {
            int i = vh.currentVertCount;
            vh.AddVert(a, fill, Vector2.zero); vh.AddVert(b, fill, Vector2.zero); vh.AddVert(c, fill, Vector2.zero); vh.AddVert(d, fill, Vector2.zero);
            vh.AddTriangle(i, i + 1, i + 2); vh.AddTriangle(i, i + 2, i + 3);
        }
        public static void Disc(VertexHelper vh, Vector2 middle, float radius, int sides, Color32 fill)
        {
            int i = vh.currentVertCount;
            vh.AddVert(middle, fill, Vector2.zero);
            for (int s = 0; s < sides; s++)
            {
                float angle = s * Mathf.PI * 2 / sides;
                vh.AddVert(middle + new Vector2(Mathf.Cos(angle), Mathf.Sin(angle)) * radius, fill, Vector2.zero);
            }
            for (int s = 0; s < sides; s++) vh.AddTriangle(i, i + 1 + (s + 1) % sides, i + 1 + s);
        }
    }
}
