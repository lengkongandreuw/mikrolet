using System;
using System.Collections.Generic;
using UnityEngine;

namespace Mikrolet
{
    /// <summary>Small, bounded local pedestrian grid. No NavMesh or map-wide runtime bake.</summary>
    public static class PassengerPath
    {
        public const float Cell = .5f;
        public static bool TryBuild(Vector3 from, Vector3 to, Func<Vector3, bool> blocked, out List<Vector3> path)
        {
            path = null;
            float minX = Mathf.Min(from.x, to.x) - 3, minZ = Mathf.Min(from.z, to.z) - 3;
            int width = Mathf.CeilToInt(Mathf.Abs(from.x - to.x) / Cell) + 13;
            int depth = Mathf.CeilToInt(Mathf.Abs(from.z - to.z) / Cell) + 13;
            if (width * depth > 5000) return false;
            int count = width * depth;
            var occupied = new sbyte[count]; var cost = new float[count]; var parent = new int[count]; var closed = new bool[count];
            for (int i = 0; i < count; i++) { cost[i] = float.PositiveInfinity; parent[i] = -1; }
            Func<int, Vector3> point = i => new Vector3(minX + i % width * Cell, from.y, minZ + i / width * Cell);
            Func<int, bool> wall = i => { if (occupied[i] == 0) occupied[i] = (sbyte)(blocked(point(i)) ? 1 : -1); return occupied[i] == 1; };
            Func<Vector3, int> nearest = p =>
            {
                int answer = -1; float best = float.PositiveInfinity;
                for (int i = 0; i < count; i++)
                {
                    float distance = (point(i) - p).sqrMagnitude;
                    if (distance < best && distance < 1.1f && !wall(i) && Clear(p, point(i), blocked)) { best = distance; answer = i; }
                }
                return answer;
            };
            int start = nearest(from), goal = nearest(to);
            if (start < 0 || goal < 0) return false;
            var open = new List<int> { start }; cost[start] = 0;
            while (open.Count > 0)
            {
                int bestAt = 0; float best = float.PositiveInfinity;
                for (int i = 0; i < open.Count; i++)
                {
                    float estimate = cost[open[i]] + Vector3.Distance(point(open[i]), point(goal));
                    if (estimate < best) { best = estimate; bestAt = i; }
                }
                int current = open[bestAt]; open.RemoveAt(bestAt);
                if (current == goal)
                {
                    var reverse = new List<Vector3> { to };
                    for (int i = goal; i >= 0; i = parent[i]) reverse.Add(point(i));
                    reverse.Add(from); reverse.Reverse(); path = new List<Vector3> { from };
                    for (int i = 0; i < reverse.Count - 1;)
                    {
                        int next = reverse.Count - 1;
                        while (next > i + 1 && !Clear(reverse[i], reverse[next], blocked)) next--;
                        if (Vector3.Distance(path[path.Count - 1], reverse[next]) > .01f) path.Add(reverse[next]);
                        i = next;
                    }
                    return path.Count > 1;
                }
                closed[current] = true; int x = current % width, z = current / width;
                for (int dx = -1; dx <= 1; dx++) for (int dz = -1; dz <= 1; dz++)
                {
                    if (dx == 0 && dz == 0) continue;
                    int nx = x + dx, nz = z + dz;
                    if (nx < 0 || nz < 0 || nx >= width || nz >= depth) continue;
                    int n = nz * width + nx;
                    if (closed[n] || wall(n) || (dx != 0 && dz != 0 && (wall(z * width + nx) || wall(nz * width + x)))) continue;
                    float value = cost[current] + Cell * (dx != 0 && dz != 0 ? 1.414214f : 1);
                    if (value >= cost[n]) continue;
                    cost[n] = value; parent[n] = current; if (!open.Contains(n)) open.Add(n);
                }
            }
            return false;
        }
        private static bool Clear(Vector3 a, Vector3 b, Func<Vector3, bool> blocked)
        {
            int steps = Mathf.Max(1, Mathf.CeilToInt(Vector3.Distance(a, b) / .2f));
            for (int i = 1; i <= steps; i++) if (blocked(Vector3.Lerp(a, b, (float)i / steps))) return false;
            return true;
        }
    }
}
