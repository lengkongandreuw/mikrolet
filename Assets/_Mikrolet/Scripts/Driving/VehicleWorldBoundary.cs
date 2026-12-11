using UnityEngine;

namespace Mikrolet
{
    /// <summary>Authoring land outline: prevents a kinematic vehicle driving into water.</summary>
    public sealed class VehicleWorldBoundary : MonoBehaviour
    {
        public Vector2[] polygon;

        public bool Allows(Vector3 position, Quaternion rotation, Vector3 halfExtents)
        {
            if (polygon == null || polygon.Length < 3) return false;
            for (int x = -1; x <= 1; x += 2)
            for (int z = -1; z <= 1; z += 2)
            {
                var p = position + rotation * new Vector3(x * (halfExtents.x + .15f), 0, z * (halfExtents.z + .15f));
                if (!Contains(new Vector2(p.x, p.z))) return false;
            }
            return true;
        }

        private bool Contains(Vector2 point)
        {
            bool inside = false;
            for (int i = 0, j = polygon.Length - 1; i < polygon.Length; j = i++)
            {
                var a = polygon[i]; var b = polygon[j];
                if ((a.y > point.y) != (b.y > point.y) &&
                    point.x < (b.x - a.x) * (point.y - a.y) / (b.y - a.y) + a.x)
                    inside = !inside;
            }
            return inside;
        }
    }
}
