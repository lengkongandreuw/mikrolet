using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.UI;

namespace Mikrolet.Editor
{
    public static class PhaseOneBuild
    {
        private const string ScenePath = "Assets/_Mikrolet/Scenes/CityPrototype.unity";
        [MenuItem("MIKROLET/Phase 1/Create Prototype")]
        public static void CreateScene()
        {
            CreatePrototypeBase(true);
        }

        internal static void CreatePrototypeBase(bool savePhaseOne)
        {
            PhaseZeroBuild.CreateBaseScene(false);
            UnityEngine.Object.DestroyImmediate(GameObject.Find("Web Spike Runtime"));
            UnityEngine.Object.DestroyImmediate(GameObject.Find("Keyboard test cube"));
            UnityEngine.Object.DestroyImmediate(GameObject.Find("Diagnostics - text only"));
            GameObject.Find("Test ground").transform.localScale = new Vector3(82, 0.6f, 82);
            GameObject.Find("East west test road").transform.localScale = new Vector3(78, 0.03f, 9);
            GameObject.Find("North south test road").transform.localScale = new Vector3(9, 0.04f, 78);
            var obstacleMat = PhaseZeroBuild.Material("PrototypeObstacle", new Color(0.68f, 0.39f, 0.28f));
            foreach (var obj in UnityEngine.Object.FindObjectsByType<GameObject>())
                if (obj.name == "Scale reference block")
                {
                    obj.transform.position = new Vector3(Mathf.Sign(obj.transform.position.x) * 19, 2, Mathf.Sign(obj.transform.position.z) * 19);
                    obj.transform.localScale = new Vector3(9, 4, 9);
                    obj.layer = 8;
                }
            var tagManager = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/TagManager.asset")[0]);
            tagManager.FindProperty("layers").GetArrayElementAtIndex(8).stringValue = "PrototypeObstacles";
            tagManager.ApplyModifiedPropertiesWithoutUndo();
            var blue = PhaseZeroBuild.Material("TestBlue", new Color(0.13f, 0.58f, 0.76f));
            var cream = PhaseZeroBuild.Material("Cream", new Color(0.96f, 0.86f, 0.65f));
            var glass = PhaseZeroBuild.Material("PrototypeGlass", new Color(0.16f, 0.29f, 0.34f));
            var tire = PhaseZeroBuild.Material("PrototypeTire", new Color(0.15f, 0.17f, 0.16f));
            var passengerMat = PhaseZeroBuild.Material("PrototypePassenger", new Color(0.94f, 0.63f, 0.28f));
            var stopMat = PhaseZeroBuild.Material("PrototypeStop", new Color(0.45f, 0.73f, 0.63f));
            var root = new GameObject("Placeholder Mikrolet");
            root.transform.position = new Vector3(0, 0.05f, 0);
            var collider = root.AddComponent<BoxCollider>();
            collider.center = new Vector3(0, 1.1f, 0);
            collider.size = new Vector3(1.9f, 1.8f, 3.6f);
            var rigidbody = root.AddComponent<Rigidbody>();
            rigidbody.isKinematic = true;
            rigidbody.useGravity = false;
            rigidbody.interpolation = RigidbodyInterpolation.Interpolate;
            rigidbody.constraints = RigidbodyConstraints.FreezePositionY | RigidbodyConstraints.FreezeRotationX | RigidbodyConstraints.FreezeRotationZ;
            var vehicle = root.AddComponent<ArcadeVehicle>();
            Part(root.transform, "Body placeholder", new Vector3(0, 0.85f, 0), new Vector3(1.9f, 1.1f, 3.6f), blue);
            Part(root.transform, "Cabin placeholder", new Vector3(0, 1.6f, -0.1f), new Vector3(1.75f, 0.7f, 3.1f), glass);
            Part(root.transform, "Roof placeholder", new Vector3(0, 2, -0.1f), new Vector3(1.9f, 0.17f, 3.3f), blue);
            Part(root.transform, "Front identification", new Vector3(0, 0.85f, 1.82f), new Vector3(1.5f, 0.25f, 0.08f), cream);
            Part(root.transform, "Rear bumper", new Vector3(0, 0.4f, -1.85f), new Vector3(2, 0.18f, 0.2f), tire);
            Part(root.transform, "Front bumper", new Vector3(0, 0.4f, 1.85f), new Vector3(2, 0.18f, 0.2f), tire);
            vehicle.wheels = new Transform[4];
            for (int i = 0; i < 4; i++)
            {
                var wheel = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                wheel.name = "Placeholder wheel " + i;
                UnityEngine.Object.DestroyImmediate(wheel.GetComponent<Collider>());
                wheel.transform.SetParent(root.transform, false);
                wheel.transform.localPosition = new Vector3(i % 2 == 0 ? -1 : 1, 0.42f, i < 2 ? 1.12f : -1.12f);
                wheel.transform.localScale = new Vector3(0.8f, 0.16f, 0.8f);
                wheel.transform.localRotation = Quaternion.Euler(0, 0, 90);
                wheel.GetComponent<Renderer>().sharedMaterial = tire;
                vehicle.wheels[i] = wheel.transform;
            }
            var game = new GameObject("Prototype Game Session").AddComponent<PrototypeGame>();
            game.vehicle = vehicle;
            game.followCamera = Camera.main;
            game.followCamera.fieldOfView = 48;
            game.zones = new PrototypeZone[3];
            string[] ids = { "terminal", "school", "market" };
            string[] titles = { "TERMINAL", "SCHOOL", "MARKET" };
            float[] zoneZ = { 0, 24, -24 };
            for (int i = 0; i < 3; i++)
            {
                var pos = new Vector3(0, 0.08f, zoneZ[i]);
                var marker = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                marker.name = titles[i] + " interaction zone";
                marker.transform.position = pos;
                marker.transform.localScale = new Vector3(8.8f, 0.025f, 8.8f);
                UnityEngine.Object.DestroyImmediate(marker.GetComponent<Collider>());
                marker.GetComponent<Renderer>().sharedMaterial = stopMat;
                game.zones[i] = new PrototypeZone { id = ids[i], title = titles[i], position = new Vector3(0, 0, zoneZ[i]), marker = marker.GetComponent<Renderer>() };
                var sign = new GameObject(titles[i] + " world label", typeof(TextMesh));
                sign.transform.position = new Vector3(-4.8f, 1, zoneZ[i]);
                sign.transform.rotation = Quaternion.Euler(25, -35, 0);
                var text = sign.GetComponent<TextMesh>();
                text.text = titles[i]; text.characterSize = 0.28f; text.fontSize = 48;
                text.anchor = TextAnchor.MiddleCenter;
                text.color = new Color(0.12f, 0.22f, 0.2f);
            }
            game.passengerSeats = new Transform[8];
            for (int i = 0; i < 8; i++)
            {
                var seat = new GameObject("Passenger seat " + (i + 1)).transform;
                seat.SetParent(root.transform, false);
                seat.localPosition = new Vector3(i % 2 == 0 ? -0.48f : 0.48f, 2.25f, 1.1f - (i / 2) * 0.65f);
                game.passengerSeats[i] = seat;
            }
            game.passengerVisuals = new Transform[11];
            for (int i = 0; i < 11; i++)
            {
                var npc = GameObject.CreatePrimitive(PrimitiveType.Capsule);
                npc.name = "Passenger placeholder " + (i + 1);
                UnityEngine.Object.DestroyImmediate(npc.GetComponent<Collider>());
                npc.GetComponent<Renderer>().sharedMaterial = passengerMat;
                game.passengerVisuals[i] = npc.transform;
            }
            var canvas = new GameObject("Prototype diagnostic text", typeof(Canvas), typeof(CanvasScaler));
            canvas.GetComponent<Canvas>().renderMode = RenderMode.ScreenSpaceOverlay;
            var scaler = canvas.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1280, 720);
            scaler.matchWidthOrHeight = 0.5f;
            game.status = PhaseZeroBuild.Label(canvas.transform, "Balance and seats", new Vector2(24, -22), new Vector2(700, 160), 22, TextAnchor.UpperLeft);
            game.objective = PhaseZeroBuild.Label(canvas.transform, "Passenger destinations", new Vector2(-24, -22), new Vector2(470, 175), 22, TextAnchor.UpperRight);
            var destRect = game.objective.rectTransform;
            destRect.anchorMin = destRect.anchorMax = destRect.pivot = new Vector2(1, 1);
            game.feedback = PhaseZeroBuild.Label(canvas.transform, "Interaction feedback", new Vector2(24, 110), new Vector2(1210, 65), 21, TextAnchor.LowerLeft);
            Bottom(game.feedback, new Vector2(24, 110));
            game.controls = PhaseZeroBuild.Label(canvas.transform, "Controls", new Vector2(24, 20), new Vector2(1210, 70), 20, TextAnchor.LowerLeft);
            Bottom(game.controls, new Vector2(24, 20));
            game.followCamera.transform.position = root.transform.position + new Vector3(12, 19, -20);
            game.followCamera.transform.LookAt(root.transform.position + Vector3.forward * 3);
            PlayerSettings.bundleVersion = "0.0.2";
            if (savePhaseOne)
            {
                EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene(), ScenePath);
                EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            }
            AssetDatabase.SaveAssets();
            Debug.Log("MIKROLET_PHASE1_SCENE_READY");
        }
        private static void Bottom(Text text, Vector2 pos)
        {
            text.rectTransform.anchorMin = text.rectTransform.anchorMax = text.rectTransform.pivot = Vector2.zero;
            text.rectTransform.anchoredPosition = pos;
        }
        private static void Part(Transform parent, string name, Vector3 position, Vector3 scale, Material material)
        {
            var obj = PhaseZeroBuild.Box(name, Vector3.zero, scale, material);
            UnityEngine.Object.DestroyImmediate(obj.GetComponent<Collider>());
            obj.transform.SetParent(parent, false);
            obj.transform.localPosition = position;
        }
        [MenuItem("MIKROLET/Phase 1/Build Web")]
        public static void BuildWeb()
        {
            PhaseOneChecks.Run();
            CreateScene();
            var output = Path.GetFullPath(Path.Combine(Application.dataPath, "../../MIKROLET-Web-Phase1"));
            var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { ScenePath },
                locationPathName = output, target = BuildTarget.WebGL, options = BuildOptions.None });
            File.WriteAllText("Documentation/phase1-build-result.json", JsonUtility.ToJson(new Result {
                unity = Application.unityVersion, result = report.summary.result.ToString(), outputPath = output,
                sizeBytes = report.summary.totalSize.ToString(), seconds = report.summary.totalTime.TotalSeconds,
                errors = report.summary.totalErrors, warnings = report.summary.totalWarnings }, true));
            if (report.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded)
                throw new Exception("Phase 1 Web build failed: " + report.summary.result);
            Debug.Log("MIKROLET_PHASE1_BUILD_SUCCEEDED " + output);
        }
        [Serializable] private sealed class Result
        {
            public string unity, result, outputPath, sizeBytes;
            public double seconds;
            public int errors, warnings;
        }
    }
}
