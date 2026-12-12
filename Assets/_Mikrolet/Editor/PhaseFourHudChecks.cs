using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;

namespace Mikrolet.Editor
{
    /// <summary>Phase 4A checks before every main build: map data matches the scene, and the minimap maths points the right way.</summary>
    public static class PhaseFourHudChecks
    {
        private static readonly List<string> cases = new List<string>();
        [Serializable] private sealed class CompletionCounts { public int total_buildings; }
        [Serializable] private sealed class CompletionManifest { public CompletionCounts checks; }

        [UnityEditor.MenuItem("MIKROLET/Phase 4/Run HUD Checks")]
        public static void Run()
        {
            cases.Clear();
            var game = UnityEngine.Object.FindAnyObjectByType<PrototypeGame>();
            Check(game != null && game.hud != null && game.hud.skin != null, "MasterMap has a HUD with a skin");
            foreach (var field in typeof(HudSkin).GetFields())
                Check(field.GetValue(game.hud.skin) as Sprite != null, "skin sprite " + field.Name);

            var map = MapData.Load();
            Check(map.mapId == game.mapId, "map data belongs to the main map");
            int buildings = map.mapId == "MasterMap-v3" ? JsonUtility.FromJson<CompletionManifest>(
                File.ReadAllText("Assets/_Mikrolet/Art/Environment/WorldCompletion/WorldCompletion.json")).checks.total_buildings : 52;
            if(map.mapId=="MasterMap-v3" && File.Exists("Documentation/RemainingAssets/placements.json"))
                buildings+=JsonUtility.FromJson<RemainingAssetPlacement.Report>(File.ReadAllText("Documentation/RemainingAssets/placements.json")).structures;
            Check(map.roads.Length == 30 && map.districts.Length == 10 && map.buildings.Length == buildings,
                "30 roads, 10 districts and building count matching the authoring manifest");
            foreach (var zone in game.zones)
                Check(RoadGap(map, zone.position) < 4.5f, "stop " + zone.id + " lies beside a drawn road");
            foreach (var spot in game.career.garages)
                Check(RoadGap(map, spot.position) < 16, "garage " + spot.id + " is near a drawn road");
            foreach (var poi in map.pois)
                Check(RoadGap(map, new Vector3(poi.x, 0, poi.z)) < 16, "point " + poi.id + " is near a drawn road");
            var recovery = map.pois.First(p => p.id == "recovery");
            Check(Vector2.Distance(new Vector2(recovery.x, recovery.z), new Vector2(game.vehicle.respawnPosition.x, game.vehicle.respawnPosition.z)) < .5f,
                "recovery icon matches the vehicle respawn point");

            Check(map.Normalize(0, 0) == new Vector2(.5f, .5f), "world centre is the map centre");
            Check(map.Normalize(200, 200) == Vector2.one && map.Normalize(-200, -200) == Vector2.zero, "world corners are the map corners");
            Check(Near(MapData.ToView(new Vector2(3, 4), 0), new Vector2(3, 4)), "no turn keeps +Z up and +X right");
            Check(Near(MapData.ToView(new Vector2(1, 0), 90), new Vector2(0, 1)), "camera facing +X puts +X up");
            float yaw = -27.55f * Mathf.Deg2Rad;
            Check(Near(MapData.ToView(new Vector2(Mathf.Sin(yaw), Mathf.Cos(yaw)), -27.55f), Vector2.up), "camera forward is always up on the minimap");
            var far = new Vector2(300, 0);
            Check(MapData.ClampToRim(ref far, 70) && Near(far, new Vector2(70, 0)), "far destination keeps its direction on the rim");
            var close = new Vector2(10, -5);
            Check(!MapData.ClampToRim(ref close, 70) && Near(close, new Vector2(10, -5)), "near marker stays where it is");

            File.WriteAllText("Documentation/phase4-hud-checks.json", "{\"result\":\"passed\",\"assertions\":" + cases.Count + "}");
            Debug.Log("MIKROLET_PHASE4_HUD_CHECKS_PASSED " + cases.Count);
        }

        /// <summary>Metres from a point to the nearest road edge (0 when it is on the road).</summary>
        private static float RoadGap(MapData map, Vector3 position)
        {
            var p = new Vector2(position.x, position.z);
            float best = float.MaxValue;
            foreach (var road in map.roads)
            {
                int n = road.points.Length / 2;
                for (int i = 0; i < (road.closed ? n : n - 1); i++)
                {
                    int j = (i + 1) % n;
                    Vector2 a = new Vector2(road.points[i * 2], road.points[i * 2 + 1]), b = new Vector2(road.points[j * 2], road.points[j * 2 + 1]);
                    float t = Mathf.Clamp01(Vector2.Dot(p - a, b - a) / Mathf.Max(.0001f, (b - a).sqrMagnitude));
                    best = Mathf.Min(best, Vector2.Distance(p, a + (b - a) * t) - road.width / 2);
                }
            }
            return Mathf.Max(0, best);
        }
        private static bool Near(Vector2 a, Vector2 b) => (a - b).magnitude < .001f;
        private static void Check(bool condition, string name)
        {
            if (!condition) throw new Exception("Phase 4 HUD check failed: " + name);
            cases.Add(name);
        }
    }
}
