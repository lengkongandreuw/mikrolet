using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Mikrolet.Editor
{
    public static class PhaseTwoBuild
    {
        private const string Folder = "Assets/_Mikrolet/Art/Vehicles/VEH01";
        private const string ModelPath = Folder + "/Mikrolet_VEH01.fbx";
        private const string ScenePath = "Assets/_Mikrolet/Scenes/CityVehicle.unity";

        [MenuItem("MIKROLET/Phase 2/Import Vehicle and Create Scene")]
        public static void CreateScene()
        {
            PhaseOneChecks.Run();
            AssetDatabase.Refresh();
            var importer = AssetImporter.GetAtPath(ModelPath) as ModelImporter;
            if (importer == null) throw new Exception("Prepared VEH-01 FBX is missing.");
            importer.importAnimation = false;
            importer.importBlendShapes = false;
            importer.addCollider = false;
            importer.globalScale = 1;
            importer.materialImportMode = ModelImporterMaterialImportMode.None;
            importer.meshCompression = ModelImporterMeshCompression.Off;
            importer.SaveAndReimport();
            var textureImporter = AssetImporter.GetAtPath(Folder + "/VEH01_BaseColor.jpg") as TextureImporter;
            if (textureImporter == null) throw new Exception("Vehicle base-color texture is missing.");
            textureImporter.textureType = TextureImporterType.Default;
            textureImporter.sRGBTexture = true;
            textureImporter.maxTextureSize = 1024;
            textureImporter.mipmapEnabled = true;
            textureImporter.alphaSource = TextureImporterAlphaSource.None;
            textureImporter.textureCompression = TextureImporterCompression.Compressed;
            textureImporter.SaveAndReimport();
            var materialPath = Folder + "/VEH01_Atlas.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(materialPath);
            if (material == null)
            {
                var shader = Shader.Find("Universal Render Pipeline/Lit");
                if (shader == null) throw new Exception("URP Lit shader unavailable.");
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, materialPath);
            }
            material.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(Folder + "/VEH01_BaseColor.jpg"));
            material.SetColor("_BaseColor", Color.white);
            material.SetFloat("_Smoothness", 0.17f);
            material.SetFloat("_Metallic", 0);
            PhaseOneBuild.CreatePrototypeBase(false);
            var game = UnityEngine.Object.FindAnyObjectByType<PrototypeGame>();
            var vehicle = game.vehicle;
            var root = vehicle.gameObject;
            root.name = "Mikrolet VEH-01";
            foreach (var child in root.transform.Cast<Transform>().ToArray())
                if (child.GetComponent<Renderer>() != null) UnityEngine.Object.DestroyImmediate(child.gameObject);
            vehicle.wheels = Array.Empty<Transform>();
            var visual = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(ModelPath));
            visual.name = "VEH01_Visual";
            visual.transform.SetParent(root.transform, false);
            PrefabUtility.UnpackPrefabInstance(visual, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            var transforms = visual.GetComponentsInChildren<Transform>();
            Transform Find(string name) => transforms.First(t => t.name == name);
            var forward = (Find("FrontReference").position - Find("RearReference").position).normalized;
            var up = Vector3.ProjectOnPlane(Find("Roof_Anchor").position - visual.transform.position, forward).normalized;
            visual.transform.rotation = Quaternion.Inverse(Quaternion.LookRotation(forward, up)) * visual.transform.rotation;
            foreach (var renderer in visual.GetComponentsInChildren<Renderer>())
                renderer.sharedMaterials = Enumerable.Repeat(material, renderer.sharedMaterials.Length).ToArray();
            var bounds = BoundsOf(visual);
            visual.transform.localScale *= 3.6f / bounds.size.z;
            bounds = BoundsOf(visual);
            visual.transform.position += root.transform.position - new Vector3(bounds.center.x, bounds.min.y, bounds.center.z);
            bounds = BoundsOf(visual);
            if (Mathf.Abs(bounds.size.z - 3.6f) > 0.01f || bounds.size.y < 1.5f || bounds.size.y > 2.5f)
                throw new Exception("Imported vehicle orientation or scale is invalid: " + bounds.size);
            var wheels = visual.GetComponentsInChildren<Transform>().Where(t => t.name.StartsWith("Wheel_")).ToArray();
            if (wheels.Length != 4) throw new Exception("Imported vehicle must have exactly 4 separated wheels.");
            wheels = wheels.OrderByDescending(t => t.position.z).Take(2).OrderBy(t => t.position.x)
                .Concat(wheels.OrderBy(t => t.position.z).Take(2).OrderBy(t => t.position.x)).ToArray();
            var animator = root.AddComponent<ImportedWheelAnimator>();
            animator.vehicle = vehicle;
            animator.steeringPivots = new Transform[4];
            animator.rollingPivots = new Transform[4];
            string[] wheelNames = { "FL", "FR", "RL", "RR" };
            for (int i = 0; i < wheels.Length; i++)
            {
                var center = wheels[i].GetComponent<Renderer>().bounds.center;
                var steer = new GameObject("Wheel_" + wheelNames[i] + "_Steer").transform;
                steer.SetParent(root.transform, false);
                steer.position = center;
                var roll = new GameObject("Wheel_" + wheelNames[i] + "_Roll").transform;
                roll.SetParent(steer, false);
                wheels[i].SetParent(roll, true);
                wheels[i].name = "Wheel_" + wheelNames[i] + "_Mesh";
                animator.steeringPivots[i] = steer;
                animator.rollingPivots[i] = roll;
                animator.wheelRadius = wheels[i].GetComponent<Renderer>().bounds.size.y / 2;
            }
            for (int i = 0; i < game.passengerSeats.Length; i++)
            {
                var p = game.passengerSeats[i].localPosition;
                game.passengerSeats[i].localPosition = new Vector3(p.x, 1.25f, p.z);
            }
            int triangles = 0;
            foreach (var filter in root.GetComponentsInChildren<MeshFilter>())
                for (int i = 0; i < filter.sharedMesh.subMeshCount; i++) triangles += (int)filter.sharedMesh.GetIndexCount(i) / 3;
            if (triangles != 10057) throw new Exception("Unexpected imported triangle count: " + triangles);
            // After the stock triangle count: spare parts are inactive and must not be counted.
            VehiclePartsSetup.Attach(root, visual, animator);
            game.parts = root.GetComponent<VehiclePartSwapper>();
            BrandDecals.Apply(root);
            game.developmentPhase = "2";
            game.vehicleAssetId = "VEH-01";
            game.vehicleTriangleCount = triangles;
            PlayerSettings.bundleVersion = "0.0.3";
            Directory.CreateDirectory("Assets/_Mikrolet/Prefabs/Vehicles");
            PrefabUtility.SaveAsPrefabAssetAndConnect(root, "Assets/_Mikrolet/Prefabs/Vehicles/Mikrolet_VEH01.prefab", InteractionMode.AutomatedAction);
            EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene(), ScenePath);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            AssetDatabase.SaveAssets();
            File.WriteAllText("Documentation/phase2-unity-validation.json", JsonUtility.ToJson(new ImportResult {
                vehicleId = "VEH-01", triangles = triangles, meshRenderers = root.GetComponentsInChildren<Renderer>().Length,
                wheels = wheels.Length, materials = 1, length = bounds.size.z, width = bounds.size.x, height = bounds.size.y,
                textureMaxSize = 1024, forwardDot = Vector3.Dot((Find("FrontReference").position - Find("RearReference").position).normalized, Vector3.forward),
                colliderCount = root.GetComponentsInChildren<Collider>().Length, passengerSeats = game.passengerSeats.Length
            }, true));
            Debug.Log("MIKROLET_PHASE2_SCENE_READY");
        }
        private static Bounds BoundsOf(GameObject obj)
        {
            var renderers = obj.GetComponentsInChildren<Renderer>();
            var bounds = renderers[0].bounds;
            foreach (var renderer in renderers) bounds.Encapsulate(renderer.bounds);
            return bounds;
        }
        [MenuItem("MIKROLET/Phase 2/Build Web")]
        public static void BuildWeb()
        {
            CreateScene();
            var output = Path.GetFullPath(Path.Combine(Application.dataPath, "../../MIKROLET-Web-Phase2"));
            var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { ScenePath },
                locationPathName = output, target = BuildTarget.WebGL, options = BuildOptions.None });
            File.WriteAllText("Documentation/phase2-build-result.json", JsonUtility.ToJson(new BuildSummary {
                unity = Application.unityVersion, result = report.summary.result.ToString(), outputPath = output,
                sizeBytes = report.summary.totalSize.ToString(), seconds = report.summary.totalTime.TotalSeconds,
                errors = report.summary.totalErrors, warnings = report.summary.totalWarnings }, true));
            if (report.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded)
                throw new Exception("Phase 2 Web build failed: " + report.summary.result);
            Debug.Log("MIKROLET_PHASE2_BUILD_SUCCEEDED " + output);
        }
        [Serializable] private sealed class ImportResult
        {
            public string vehicleId;
            public int triangles, meshRenderers, wheels, materials, textureMaxSize, colliderCount, passengerSeats;
            public float length, width, height, forwardDot;
        }
        [Serializable] private sealed class BuildSummary
        {
            public string unity, result, outputPath, sizeBytes;
            public double seconds;
            public int errors, warnings;
        }
    }
}
