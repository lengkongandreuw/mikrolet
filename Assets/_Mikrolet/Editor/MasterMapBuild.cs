using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build.Profile;
using UnityEditor.SceneManagement;
using UnityEditorInternal;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace Mikrolet.Editor
{
    public static class MasterMapBuild
    {
        public const string ScenePath = "Assets/_Mikrolet/Scenes/MasterMap.unity";
        private const string Folder = "Assets/_Mikrolet/Art/Environment/MasterMap";
        private const string ModelPath = Folder + "/MasterMap.fbx";
        private const string Generated = Folder + "/Generated";
        private const int ObstacleLayer = 8, SurfaceLayer = 9;
        private const float ChunkSize = 40;

        [Serializable] private sealed class MaterialData { public string name; public float[] color; public bool vehicleTexture; }
        [Serializable] private sealed class BoxData { public string name; public float[] center, size; public float rotation; }
        [Serializable] private sealed class PointData { public float[] point; }
        [Serializable] private sealed class AnchorData { public string id; public float[] position; public float rotation_radians; }
        [Serializable] private sealed class StopData { public string id, bayId, title; public float[] position, waiting, tangent, normal; }
        [Serializable] private sealed class WorldData
        {
            public string mapId;
            public MaterialData[] materials;
            public BoxData[] colliders, surfaceBoxes;
            public PointData[] boundary;
            public StopData[] stops;
            public AnchorData[] anchors;
            public string[] surfaceMeshNames;
            public int districts, buildings;
        }
        [Serializable] private sealed class Validation
        {
            public string result, mapId, scene, firstBuildScene;
            public int districts, buildings, stops, passengerTrips, sourceRenderers, combinedRenderers, solidColliders, surfaceColliders, triangles, vertices;
            public float width, depth, anchorError;
            public Vector3 spawn;
            public bool spawnUnblocked, allBayCentersUnblocked, coastBlocked, urpMaterials, legacyBoundsRemoved, defaultPlayScene;
            public bool recoveryUnblocked, surfaceRayHit, garageEntryOpen, garageWallBlocks, serializedConfigurationValid;
        }
        [Serializable] private sealed class BuildResult
        {
            public string result, scene, outputPath, sizeBytes, error;
            public double seconds;
            public int errors, warnings;
        }
        private sealed class Group
        {
            public string id;
            public Vector3 origin;
            public Material material;
            public readonly List<CombineInstance> instances = new List<CombineInstance>();
            public Mesh temporary;
            public string path;
        }

        // Unity's installed FBX importer maps this Blender export to -X/+Y/-Z.
        // This was checked against three named authoring anchors before import.
        private static Vector3 Position(float[] p) => new Vector3(-p[0], p[2], -p[1]);
        private static Vector3 Size(float[] p) => new Vector3(p[0], p[2], p[1]);
        private static string Safe(string s) => System.Text.RegularExpressions.Regex.Replace(s, "[^a-zA-Z0-9_-]", "_");
        private static WorldData Data() => JsonUtility.FromJson<WorldData>(File.ReadAllText(Folder + "/UnityWorld.json"));

        [MenuItem("MIKROLET/Main Map/Import and Set as Main Scene")]
        public static void CreateMainScene()
        {
            if (EditorApplication.isPlaying) throw new InvalidOperationException("Stop Play mode before rebuilding the main map.");
            PhaseOneChecks.Run();
            var data = Data();
            if (data.stops.Length != 13 || data.buildings != 52 || data.boundary.Length < 3)
                throw new InvalidDataException("Incomplete main-world metadata.");
            Directory.CreateDirectory(Generated);
            Directory.CreateDirectory(Folder + "/Materials");
            AssetDatabase.Refresh();
            var importer = AssetImporter.GetAtPath(ModelPath) as ModelImporter;
            if (importer == null) throw new InvalidDataException("MasterMap FBX missing.");
            bool importChanged = importer.importAnimation || importer.importCameras || importer.importLights || importer.importBlendShapes || importer.addCollider ||
                !importer.isReadable || importer.globalScale != 1 || !importer.preserveHierarchy || importer.materialImportMode != ModelImporterMaterialImportMode.ImportStandard;
            importer.importAnimation = false; importer.importCameras = false; importer.importLights = false;
            importer.importBlendShapes = false; importer.addCollider = false; importer.isReadable = true;
            importer.globalScale = 1; importer.preserveHierarchy = true;
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
            if (importChanged) importer.SaveAndReimport();
            var palette = CreateMaterials(data);
            var previousMappings = importer.GetExternalObjectMap(); bool remapChanged = false;
            foreach (var m in data.materials)
            {
                var id = new AssetImporter.SourceAssetIdentifier(typeof(Material), m.name);
                if (!previousMappings.TryGetValue(id, out var previous) || previous != palette[m.name])
                { importer.AddRemap(id, palette[m.name]); remapChanged = true; }
            }
            if (remapChanged) importer.SaveAndReimport();

            EditorSceneManager.OpenScene("Assets/_Mikrolet/Scenes/CityVehicle.unity", OpenSceneMode.Single);
            EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene(), ScenePath);
            var game = Object.FindAnyObjectByType<PrototypeGame>();
            if (game == null || game.vehicle == null) throw new InvalidOperationException("VEH-01 gameplay scene is missing.");
            var keep = new HashSet<GameObject> { game.gameObject, game.vehicle.gameObject, game.followCamera.gameObject,
                game.status.canvas.gameObject, GameObject.Find("Sun") };
            foreach (var p in game.passengerVisuals) keep.Add(p.gameObject);
            foreach (var root in EditorSceneManager.GetActiveScene().GetRootGameObjects())
                if (!keep.Contains(root)) Object.DestroyImmediate(root);

            var model = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(ModelPath));
            model.name = "Map import staging";
            PrefabUtility.UnpackPrefabInstance(model, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            var transforms = model.GetComponentsInChildren<Transform>(true);
            Transform Find(string id) => transforms.First(t => t.name == id);
            var s = Position(data.anchors.First(a => a.id == "SPAWN_Terminal").position);
            var r = Position(data.anchors.First(a => a.id == "RECOVERY_Terminal").position);
            var w = Position(data.anchors.First(a => a.id == "INTERACT_Workshop").position);
            var sourceS = Find("SPAWN_Terminal").position;
            var sourceR = Find("RECOVERY_Terminal").position;
            var sourceW = Find("INTERACT_Workshop").position;
            Quaternion Frame(Vector3 east, Vector3 forward)
            {
                east.Normalize(); forward = Vector3.ProjectOnPlane(forward, east).normalized;
                return Quaternion.LookRotation(forward, Vector3.Cross(forward, east).normalized);
            }
            var rotation = Frame(r - s, w - s) * Quaternion.Inverse(Frame(sourceR - sourceS, sourceW - sourceS));
            model.transform.rotation = rotation * model.transform.rotation;
            model.transform.localScale *= (r - s).magnitude / (sourceR - sourceS).magnitude;
            model.transform.position += s - Find("SPAWN_Terminal").position;
            float anchorError = Mathf.Max(Vector3.Distance(Find("RECOVERY_Terminal").position, r), Vector3.Distance(Find("INTERACT_Workshop").position, w));
            if (anchorError > .02f) throw new InvalidOperationException("Map axis/scale calibration failed: " + anchorError);

            var graphics = new GameObject("MasterMap v2 / Render Chunks");
            int sourceRenderers = model.GetComponentsInChildren<MeshRenderer>().Length;
            var allFilters = model.GetComponentsInChildren<MeshFilter>();
            var groups = new Dictionary<string, Group>();
            var trimmed = new Dictionary<(Mesh, int), Mesh>();
            foreach (var filter in allFilters)
            {
                if (InSpawnDisplay(filter.transform)) continue; // The real driven VEH-01 occupies this anchor.
                var renderer = filter.GetComponent<MeshRenderer>();
                if (renderer == null || filter.sharedMesh == null) continue;
                int cx = Mathf.FloorToInt(renderer.bounds.center.x / ChunkSize), cz = Mathf.FloorToInt(renderer.bounds.center.z / ChunkSize);
                for (int sub = 0; sub < filter.sharedMesh.subMeshCount; sub++)
                {
                    var material = renderer.sharedMaterials[Mathf.Min(sub, renderer.sharedMaterials.Length - 1)];
                    if (material == null || material.shader.name != "Universal Render Pipeline/Lit")
                        throw new InvalidOperationException("A map material was not converted to URP: " + renderer.name);
                    string id = cx + "_" + cz + "_" + Safe(material.name);
                    if (!groups.TryGetValue(id, out var group))
                    {
                        group = new Group { id = id, origin = new Vector3(cx * ChunkSize, 0, cz * ChunkSize), material = material };
                        groups.Add(id, group);
                    }
                    var meshKey = (filter.sharedMesh, sub);
                    if (!trimmed.TryGetValue(meshKey, out var part))
                    {
                        part = ExtractSubmesh(filter.sharedMesh, sub); trimmed.Add(meshKey, part);
                    }
                    group.instances.Add(new CombineInstance { mesh = part, subMeshIndex = 0,
                        transform = Matrix4x4.Translate(-group.origin) * filter.transform.localToWorldMatrix });
                }
            }
            var physicsRoot = new GameObject("MasterMap v2 / Collision");
            var surfaceRecords = new List<(string path, string name)>();
            AssetDatabase.StartAssetEditing();
            try
            {
                foreach (var group in groups.Values)
                {
                    var mesh = new Mesh { name = group.id, indexFormat = IndexFormat.UInt32 };
                    mesh.CombineMeshes(group.instances.ToArray(), true, true);
                    mesh.RecalculateBounds();
                    group.temporary = mesh; group.path = Generated + "/Chunk_" + group.id + ".asset";
                    SaveBinaryMesh(mesh, group.path);
                }
                foreach (var name in data.surfaceMeshNames)
                {
                    var filter = allFilters.FirstOrDefault(f => f.name == name);
                    if (filter == null) throw new InvalidOperationException("Missing map surface: " + name);
                    var mesh = new Mesh { name = "Surface_" + Safe(name), indexFormat = IndexFormat.UInt32 };
                    mesh.CombineMeshes(new[] { new CombineInstance { mesh = filter.sharedMesh, transform = filter.transform.localToWorldMatrix } }, true, true);
                    var path = Generated + "/Physics_" + Safe(name) + ".asset";
                    SaveBinaryMesh(mesh, path); Object.DestroyImmediate(mesh);
                    surfaceRecords.Add((path, name));
                }
            }
            finally { AssetDatabase.StopAssetEditing(); }
            AssetDatabase.Refresh();
            foreach (var mesh in trimmed.Values) Object.DestroyImmediate(mesh);
            int triangles = 0, vertices = 0;
            foreach (var group in groups.Values)
            {
                var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(group.path);
                if (mesh == null) throw new InvalidOperationException("Failed to serialize map mesh: " + group.path);
                triangles += mesh.triangles.Length / 3;
                vertices += mesh.vertexCount;
                var chunk = new GameObject(group.id, typeof(MeshFilter), typeof(MeshRenderer));
                chunk.transform.SetParent(graphics.transform, false); chunk.transform.position = group.origin;
                chunk.GetComponent<MeshFilter>().sharedMesh = mesh;
                chunk.GetComponent<MeshRenderer>().sharedMaterial = group.material;
                Object.DestroyImmediate(group.temporary);
            }
            foreach (var rec in surfaceRecords)
            {
                var obj = new GameObject(rec.name + " surface", typeof(MeshCollider));
                obj.transform.SetParent(physicsRoot.transform, false); obj.layer = SurfaceLayer;
                obj.GetComponent<MeshCollider>().sharedMesh = AssetDatabase.LoadAssetAtPath<Mesh>(rec.path);
            }
            foreach (var box in data.colliders) MakeBox(box, physicsRoot.transform, ObstacleLayer);
            foreach (var box in data.surfaceBoxes) MakeBox(box, physicsRoot.transform, SurfaceLayer);
            Object.DestroyImmediate(model);

            var boundary = new GameObject("MasterMap land boundary").AddComponent<VehicleWorldBoundary>();
            boundary.polygon = data.boundary.Select(p => { var v = Position(p.point); return new Vector2(v.x, v.z); }).ToArray();
            var vehicle = game.vehicle;
            vehicle.movementLimits = new Vector2(199, 199); vehicle.worldBoundary = boundary;
            vehicle.groundMask = 1 << SurfaceLayer; vehicle.rideHeight = .015f;
            vehicle.respawnPosition = r; vehicle.respawnEulerAngles = new Vector3(0, -data.anchors.First(a => a.id == "RECOVERY_Terminal").rotation_radians * Mathf.Rad2Deg, 0);
            vehicle.transform.SetPositionAndRotation(s, Quaternion.Euler(0, -data.anchors.First(a => a.id == "SPAWN_Terminal").rotation_radians * Mathf.Rad2Deg, 0));
            vehicle.GetComponent<Rigidbody>().constraints = RigidbodyConstraints.FreezeRotationX | RigidbodyConstraints.FreezeRotationZ;
            PrefabUtility.RecordPrefabInstancePropertyModifications(vehicle);
            PrefabUtility.RecordPrefabInstancePropertyModifications(vehicle.transform);
            PrefabUtility.RecordPrefabInstancePropertyModifications(vehicle.GetComponent<Rigidbody>());
            SetLayers();
            ConfigurePassengers(game, data);
            game.mapId = data.mapId; game.developmentPhase = "world";
            game.followCamera.farClipPlane = 170;
            game.followCamera.transform.position = s + new Vector3(12, 19, -20);
            game.followCamera.transform.LookAt(s + Vector3.forward * 3);
            PlayerSettings.bundleVersion = "0.1.0";
            var scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            EditorBuildSettings.scenes = scenes;
            var profile = BuildProfile.GetActiveBuildProfile();
            if (profile != null) { profile.overrideGlobalScenes = false; EditorUtility.SetDirty(profile); }
            EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene(), ScenePath);
            EditorSceneManager.playModeStartScene = AssetDatabase.LoadAssetAtPath<SceneAsset>(ScenePath);
            AssetDatabase.SaveAssets();
            // Check the serialized scene that a fresh editor session and Web build load.
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            game = Object.FindAnyObjectByType<PrototypeGame>();
            vehicle = game.vehicle;
            boundary = Object.FindAnyObjectByType<VehicleWorldBoundary>();
            graphics = GameObject.Find("MasterMap v2 / Render Chunks");
            bool serializedConfigurationValid = vehicle.movementLimits == new Vector2(199, 199) &&
                vehicle.worldBoundary == boundary && boundary != null && vehicle.groundMask.value == (1 << SurfaceLayer) &&
                Vector3.Distance(vehicle.respawnPosition, r) < .001f && Vector3.Distance(vehicle.transform.position, s) < .001f &&
                vehicle.GetComponent<Rigidbody>().constraints == (RigidbodyConstraints.FreezeRotationX | RigidbodyConstraints.FreezeRotationZ);
            Physics.SyncTransforms();
            var vehicleHalf = new Vector3(.9f, .78f, 1.65f);
            bool spawnClear = !Physics.CheckBox(s + Vector3.up * 1.1f, vehicleHalf, vehicle.transform.rotation, 1 << ObstacleLayer);
            bool recoveryClear = !Physics.CheckBox(r + Vector3.up * 1.1f, vehicleHalf, Quaternion.Euler(vehicle.respawnEulerAngles), 1 << ObstacleLayer);
            bool baysClear = game.zones.All(z => !Physics.CheckBox(z.position + Vector3.up * 1.1f, vehicleHalf,
                Quaternion.Euler(0, Mathf.Atan2(z.queueDirection.x, z.queueDirection.z) * Mathf.Rad2Deg, 0), 1 << ObstacleLayer));
            var rendererBounds = graphics.GetComponentsInChildren<Renderer>()[0].bounds;
            foreach (var renderer in graphics.GetComponentsInChildren<Renderer>()) rendererBounds.Encapsulate(renderer.bounds);
            var garage = data.surfaceBoxes.First(b => b.name == "Player private garage");
            float frontY = garage.center[1] - garage.size[1] / 2;
            var garageApproach = Position(new[] { garage.center[0] - garage.size[0] / 2 + 2, frontY - 6, 1.3f });
            bool entryOpen = !Physics.BoxCast(garageApproach, vehicleHalf, Vector3.back, out _, Quaternion.identity, 8, 1 << ObstacleLayer);
            var wallApproach = Position(new[] { garage.center[0] - garage.size[0] / 2 - 3, garage.center[1], 1.3f });
            bool wallBlocks = Physics.BoxCast(wallApproach, vehicleHalf, Vector3.left, out _, Quaternion.identity, 5, 1 << ObstacleLayer);
            bool surfaceHit = Physics.Raycast(s + Vector3.up * 8, Vector3.down, out var surface, 16, 1 << SurfaceLayer) && Mathf.Abs(surface.point.y - .045f) < .01f;
            var report = new Validation { result = "passed", mapId = data.mapId, scene = ScenePath, firstBuildScene = EditorBuildSettings.scenes[0].path,
                districts = data.districts, buildings = data.buildings, stops = game.zones.Length, passengerTrips = game.tripSeeds.Length,
                sourceRenderers = sourceRenderers, combinedRenderers = groups.Count, solidColliders = data.colliders.Length,
                surfaceColliders = surfaceRecords.Count + data.surfaceBoxes.Length, triangles = triangles, vertices = vertices,
                width = rendererBounds.size.x, depth = rendererBounds.size.z, spawn = s, anchorError = anchorError,
                spawnUnblocked = spawnClear, allBayCentersUnblocked = baysClear,
                recoveryUnblocked = recoveryClear, garageEntryOpen = entryOpen, garageWallBlocks = wallBlocks, surfaceRayHit = surfaceHit,
                coastBlocked = !boundary.Allows(new Vector3(-190, .06f, 190), Quaternion.identity, vehicleHalf),
                serializedConfigurationValid = serializedConfigurationValid,
                urpMaterials = true, legacyBoundsRemoved = vehicle.movementLimits.x > 190, defaultPlayScene = EditorSceneManager.playModeStartScene != null };
            report.result = serializedConfigurationValid && spawnClear && recoveryClear && baysClear && report.coastBlocked && surfaceHit && entryOpen && wallBlocks &&
                Mathf.Abs(report.width - 400) < .1f && Mathf.Abs(report.depth - 400) < .1f ? "passed" : "failed";
            File.WriteAllText("Documentation/main-map-unity-validation.json", JsonUtility.ToJson(report, true));
            if (report.result != "passed")
                throw new InvalidOperationException("Main map scene validation failed. See Documentation/main-map-unity-validation.json.");
            Debug.Log("MIKROLET_MAIN_MAP_READY " + groups.Count + " render chunks / 13 passenger bays");
            PassengerGameplaySetup.Apply();
            WorldCompletionSetup.Apply();
            RemainingAssetPlacement.Apply();
        }

        private static bool InSpawnDisplay(Transform t)
        {
            while (t != null) { if (t.name == "VEH01_ScaleReference_at_Spawn") return true; t = t.parent; }
            return false;
        }
        private static void SaveBinaryMesh(Mesh mesh, string path)
        {
            // Binary Unity assets avoid huge YAML vertex arrays and keep stable .meta GUIDs on rebuild.
            InternalEditorUtility.SaveToSerializedFileAndForget(new Object[] { mesh }, path, false);
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
        }
        private static Mesh ExtractSubmesh(Mesh source, int submesh)
        {
            // CombineMeshes otherwise duplicates the entire vertex buffer for EACH material slot.
            // Keep only referenced vertices; this map's flat-color Lit shader needs no tangent channel.
            var sourceVertices = source.vertices; var sourceNormals = source.normals; var sourceUv = source.uv;
            var indices = source.GetIndices(submesh); var remap = new Dictionary<int, int>();
            var vertices = new List<Vector3>(); var normals = new List<Vector3>(); var uv = new List<Vector2>();
            for (int i = 0; i < indices.Length; i++)
            {
                int old = indices[i];
                if (!remap.TryGetValue(old, out int next))
                {
                    next = vertices.Count; remap.Add(old, next); vertices.Add(sourceVertices[old]);
                    normals.Add(sourceNormals.Length > old ? sourceNormals[old] : Vector3.up);
                    uv.Add(sourceUv.Length > old ? sourceUv[old] : Vector2.zero);
                }
                indices[i] = next;
            }
            var mesh = new Mesh { name = source.name + "_" + submesh, indexFormat = IndexFormat.UInt32 };
            mesh.SetVertices(vertices); mesh.SetNormals(normals); mesh.SetUVs(0, uv); mesh.SetTriangles(indices, 0);
            return mesh;
        }
        private static Dictionary<string, Material> CreateMaterials(WorldData data)
        {
            var shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null) throw new InvalidOperationException("URP Lit shader unavailable.");
            var textureImporter = AssetImporter.GetAtPath(Folder + "/VehicleAtlas.png") as TextureImporter;
            textureImporter.maxTextureSize = 1024; textureImporter.mipmapEnabled = true;
            textureImporter.textureCompression = TextureImporterCompression.Compressed; textureImporter.SaveAndReimport();
            var atlas = AssetDatabase.LoadAssetAtPath<Texture2D>(Folder + "/VehicleAtlas.png");
            var result = new Dictionary<string, Material>();
            foreach (var entry in data.materials)
            {
                string path = Folder + "/Materials/" + Safe(entry.name) + ".mat";
                var material = AssetDatabase.LoadAssetAtPath<Material>(path);
                if (material == null) { material = new Material(shader) { name = entry.name }; AssetDatabase.CreateAsset(material, path); }
                material.name = entry.name;
                material.shader = shader; material.enableInstancing = true;
                material.SetColor("_BaseColor", entry.vehicleTexture ? Color.white : new Color(entry.color[0], entry.color[1], entry.color[2], 1));
                material.SetFloat("_Smoothness", .17f); material.SetFloat("_Metallic", 0);
                material.SetFloat("_Cull", 0); // Flag cloth and canopy details are deliberately double-sided.
                material.SetTexture("_BaseMap", entry.vehicleTexture ? atlas : null);
                EditorUtility.SetDirty(material); result.Add(entry.name, material);
            }
            return result;
        }
        private static void MakeBox(BoxData data, Transform parent, int layer)
        {
            var obj = new GameObject(data.name, typeof(BoxCollider)); obj.layer = layer;
            obj.transform.SetParent(parent, false); obj.transform.position = Position(data.center);
            obj.transform.rotation = Quaternion.Euler(0, -data.rotation * Mathf.Rad2Deg, 0);
            obj.GetComponent<BoxCollider>().size = Size(data.size);
        }
        private static void SetLayers()
        {
            var settings = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/TagManager.asset")[0]);
            settings.FindProperty("layers").GetArrayElementAtIndex(ObstacleLayer).stringValue = "WorldObstacles";
            settings.FindProperty("layers").GetArrayElementAtIndex(SurfaceLayer).stringValue = "WorldSurfaces";
            settings.ApplyModifiedPropertiesWithoutUndo();
        }
        private static void ConfigurePassengers(PrototypeGame game, WorldData data)
        {
            game.zones = new PrototypeZone[data.stops.Length];
            var stopsRoot = new GameObject("MasterMap passenger stops");
            for (int i = 0; i < data.stops.Length; i++)
            {
                var stop = data.stops[i]; var p = Position(stop.position);
                // Diagnostic stop disc; final workshop UI artwork remains a later art task.
                var marker = GameObject.CreatePrimitive(PrimitiveType.Cylinder); marker.name = stop.bayId + " / " + stop.title;
                Object.DestroyImmediate(marker.GetComponent<Collider>());
                marker.transform.SetParent(stopsRoot.transform, false); marker.transform.position = p + Vector3.up * .005f;
                marker.transform.localScale = new Vector3(2.8f, .006f, 2.8f);
                var material = PhaseZeroBuild.Material("MainStop_" + stop.id, new Color(.45f, .73f, .63f));
                marker.GetComponent<Renderer>().sharedMaterial = material;
                game.zones[i] = new PrototypeZone { id = stop.id, title = stop.title, position = p, marker = marker.GetComponent<Renderer>(),
                    customQueue = true, waitingPoint = Position(stop.waiting), queueDirection = Position(stop.tangent), queueNormal = Position(stop.normal) };
            }
            var seeds = new List<PassengerSeed>();
            for (int i = 1; i <= 9; i++) seeds.Add(new PassengerSeed { id = "terminal-school-" + i, pickup = "terminal", destination = "school", fare = 3000 });
            seeds.Add(new PassengerSeed { id = "school-market-1", pickup = "school", destination = "market", fare = 4000 });
            seeds.Add(new PassengerSeed { id = "market-terminal-1", pickup = "market", destination = "terminal", fare = 5000 });
            foreach (var stop in data.stops.Where(s => s.id != "terminal" && s.id != "school" && s.id != "market"))
                seeds.Add(new PassengerSeed { id = stop.id + "-terminal-1", pickup = stop.id, destination = "terminal", fare = 4000 });
            game.tripSeeds = seeds.ToArray();
            var materialRef = game.passengerVisuals[0].GetComponent<Renderer>().sharedMaterial;
            foreach (var old in game.passengerVisuals) Object.DestroyImmediate(old.gameObject);
            game.passengerVisuals = new Transform[seeds.Count];
            for (int i = 0; i < seeds.Count; i++)
            {
                var npc = GameObject.CreatePrimitive(PrimitiveType.Capsule); npc.name = "Passenger " + seeds[i].id;
                Object.DestroyImmediate(npc.GetComponent<Collider>()); npc.GetComponent<Renderer>().sharedMaterial = materialRef;
                npc.transform.position = game.zones.First(z => z.id == seeds[i].pickup).waitingPoint;
                game.passengerVisuals[i] = npc.transform;
            }
        }

        [MenuItem("MIKROLET/Main Map/Build Main Web")]
        public static void QueueWebBuild()
        {
            File.WriteAllText("Documentation/main-map-build-result.json", "{\"result\":\"queued\"}");
            EditorApplication.delayCall += BuildWeb;
        }
        public static void BuildWeb()
        {
            // A preview utility may have pinned a scene which BuildPlayer replaces.
            typeof(EditorSceneManager).GetMethod("ClearTargetSceneForNewGameObjects",
                System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Static)?.Invoke(null, null);
            var output = Path.GetFullPath(Path.Combine(Application.dataPath, "../../MIKROLET-Web-Main"));
            try
            {
                PhaseOneChecks.Run();
                PhaseThreeChecks.Run();
                if (!File.Exists(ScenePath)) CreateMainScene();
                EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
                PhaseThreeSetup.Apply();
                PassengerGameplaySetup.Apply();
                PhaseFourPassengerChecks.Run();
                WorldCompletionSetup.Apply();
                RemainingAssetPlacement.Apply();
                RemainingAssetChecks.Run();
                PhaseFourHudSetup.Apply();
                PhaseFourHudChecks.Run();
                EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
                EditorSceneManager.playModeStartScene = AssetDatabase.LoadAssetAtPath<SceneAsset>(ScenePath);
                File.WriteAllText("Documentation/main-map-build-result.json", "{\"result\":\"building\"}");
                var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { ScenePath }, locationPathName = output,
                    target = BuildTarget.WebGL, options = BuildOptions.None });
                File.WriteAllText("Documentation/main-map-build-result.json", JsonUtility.ToJson(new BuildResult {
                    result = report.summary.result.ToString(), scene = ScenePath, outputPath = output, sizeBytes = report.summary.totalSize.ToString(),
                    seconds = report.summary.totalTime.TotalSeconds, errors = (int)report.summary.totalErrors, warnings = (int)report.summary.totalWarnings }, true));
                if (report.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded) throw new InvalidOperationException("Main-map Web build failed.");
                AssetDatabase.SaveAssets(); Debug.Log("MIKROLET_MAIN_WEB_BUILD_SUCCEEDED");
            }
            catch (Exception error)
            {
                File.WriteAllText("Documentation/main-map-build-result.json", JsonUtility.ToJson(new BuildResult { result = "failed", error = error.ToString(), scene = ScenePath, outputPath = output }, true));
                Debug.LogException(error);
                throw;
            }
        }
    }
}
