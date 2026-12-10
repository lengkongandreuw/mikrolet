using System;
using System.IO;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UI;

namespace Mikrolet.Editor
{
    public static class PhaseZeroBuild
    {
        private const string ScenePath = "Assets/_Mikrolet/Scenes/WebSpike.unity";
        [MenuItem("MIKROLET/Phase 0/Create Test Scene")]
        public static void CreateScene()
        {
            CreateBaseScene(true);
        }

        internal static void CreateBaseScene(bool savePhaseZero)
        {
            Directory.CreateDirectory("Assets/_Mikrolet/Scenes");
            Directory.CreateDirectory("Assets/_Mikrolet/Art/Materials");
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            PlayerSettings.companyName = "Big Dade Studio";
            PlayerSettings.productName = "MIKROLET";
            PlayerSettings.bundleVersion = "0.0.1";
            PlayerSettings.defaultWebScreenWidth = 1280;
            PlayerSettings.defaultWebScreenHeight = 720;
            PlayerSettings.runInBackground = false;
            PlayerSettings.WebGL.compressionFormat = WebGLCompressionFormat.Disabled;
            PlayerSettings.WebGL.dataCaching = false;
            PlayerSettings.WebGL.exceptionSupport = WebGLExceptionSupport.ExplicitlyThrownExceptionsOnly;
            var rp = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>("Assets/Settings/Mobile_RPAsset.asset");
            if (rp == null) throw new InvalidOperationException("Template lightweight URP asset missing.");
            rp.renderScale = 1;
            rp.msaaSampleCount = 2;
            rp.shadowDistance = 40;
            rp.supportsCameraDepthTexture = false;
            rp.supportsCameraOpaqueTexture = false;
            GraphicsSettings.defaultRenderPipeline = rp;
            for (int i = 0; i < QualitySettings.names.Length; i++)
            {
                QualitySettings.SetQualityLevel(i);
                QualitySettings.renderPipeline = rp;
            }
            QualitySettings.vSyncCount = 0;
            var ground = Material("Sage", new Color(0.57f, 0.68f, 0.52f));
            var road = Material("Asphalt", new Color(0.29f, 0.33f, 0.32f));
            var cream = Material("Cream", new Color(0.96f, 0.86f, 0.65f));
            var blue = Material("TestBlue", new Color(0.13f, 0.58f, 0.76f));
            var orange = Material("Terracotta", new Color(0.78f, 0.38f, 0.24f));
            Box("Test ground", new Vector3(0, -0.3f, 0), new Vector3(44, 0.6f, 44), ground);
            Box("East west test road", new Vector3(0, 0.015f, 0), new Vector3(40, 0.03f, 8), road);
            Box("North south test road", new Vector3(0, 0.02f, 0), new Vector3(8, 0.04f, 40), road);
            for (int i = -18; i <= 18; i += 4)
            {
                if (Mathf.Abs(i) < 5) continue;
                Box("Lane marker", new Vector3(i, 0.05f, 0), new Vector3(1.8f, 0.02f, 0.12f), cream);
                Box("Lane marker", new Vector3(0, 0.05f, i), new Vector3(0.12f, 0.02f, 1.8f), cream);
            }
            for (int x = -1; x <= 1; x += 2)
            for (int z = -1; z <= 1; z += 2)
                Box("Scale reference block", new Vector3(x * 12, 1.5f, z * 12), new Vector3(6, 3, 6), orange);
            var cube = Box("Keyboard test cube", new Vector3(0, 0.7f, 0), new Vector3(1.4f, 1.3f, 1.4f), blue);
            var marker = Box("Forward marker", Vector3.zero, new Vector3(0.7f, 0.15f, 0.35f), cream);
            marker.transform.SetParent(cube.transform, false);
            marker.transform.localPosition = new Vector3(0, 0.55f, 0.4f);
            var cam = new GameObject("Main Camera", typeof(Camera), typeof(AudioListener)).GetComponent<Camera>();
            cam.tag = "MainCamera";
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.76f, 0.85f, 0.85f);
            cam.fieldOfView = 45;
            cam.farClipPlane = 120;
            var light = new GameObject("Sun", typeof(Light)).GetComponent<Light>();
            light.type = LightType.Directional;
            light.intensity = 1.6f;
            light.shadows = LightShadows.Soft;
            light.transform.rotation = Quaternion.Euler(45, -35, 0);
            RenderSettings.ambientMode = AmbientMode.Flat;
            RenderSettings.ambientLight = new Color(0.68f, 0.72f, 0.75f);
            var canvas = new GameObject("Diagnostics - text only", typeof(Canvas), typeof(CanvasScaler));
            canvas.GetComponent<Canvas>().renderMode = RenderMode.ScreenSpaceOverlay;
            var scaler = canvas.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1280, 720);
            scaler.matchWidthOrHeight = 0.5f;
            var status = Label(canvas.transform, "Runtime status", new Vector2(28, -24), new Vector2(610, 145), 23, TextAnchor.UpperLeft);
            var controls = Label(canvas.transform, "Keyboard instructions", new Vector2(28, 24), new Vector2(1190, 75), 21, TextAnchor.LowerLeft);
            var rect = controls.rectTransform;
            rect.anchorMin = rect.anchorMax = new Vector2(0, 0);
            rect.pivot = new Vector2(0, 0);
            rect.anchoredPosition = new Vector2(28, 24);
            var controller = new GameObject("Web Spike Runtime").AddComponent<WebSpikeController>();
            controller.testCube = cube.transform;
            controller.followCamera = cam;
            controller.status = status;
            controller.controls = controls;
            cam.transform.position = cube.transform.position + new Vector3(10, 14, -16);
            cam.transform.LookAt(cube.transform.position);
            if (savePhaseZero)
            {
                EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene(), ScenePath);
                EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            }
            AssetDatabase.SaveAssets();
            Debug.Log("MIKROLET_PHASE0_SCENE_READY");
        }

        internal static Material Material(string name, Color color)
        {
            var path = "Assets/_Mikrolet/Art/Materials/" + name + ".mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null)
            {
                var shader = Shader.Find("Universal Render Pipeline/Lit");
                if (shader == null) throw new InvalidOperationException("URP Lit shader missing.");
                mat = new Material(shader);
                AssetDatabase.CreateAsset(mat, path);
            }
            mat.SetColor("_BaseColor", color);
            mat.SetFloat("_Smoothness", 0.15f);
            return mat;
        }

        internal static GameObject Box(string name, Vector3 position, Vector3 scale, Material material)
        {
            var obj = GameObject.CreatePrimitive(PrimitiveType.Cube);
            obj.name = name;
            obj.transform.position = position;
            obj.transform.localScale = scale;
            obj.GetComponent<Renderer>().sharedMaterial = material;
            return obj;
        }

        internal static Text Label(Transform parent, string name, Vector2 position, Vector2 size, int fontSize, TextAnchor alignment)
        {
            var obj = new GameObject(name, typeof(RectTransform), typeof(Text), typeof(Shadow));
            obj.transform.SetParent(parent, false);
            var text = obj.GetComponent<Text>();
            text.font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            text.fontSize = fontSize;
            text.color = Color.white;
            text.alignment = alignment;
            text.raycastTarget = false;
            text.text = "MIKROLET / WEB SPIKE";
            var rect = text.rectTransform;
            rect.anchorMin = rect.anchorMax = new Vector2(0, 1);
            rect.pivot = new Vector2(0, 1);
            rect.anchoredPosition = position;
            rect.sizeDelta = size;
            return text;
        }

        [MenuItem("MIKROLET/Phase 0/Build Web")]
        public static void BuildWeb()
        {
            CreateScene();
            var output = Path.GetFullPath(Path.Combine(Application.dataPath, "../../MIKROLET-Web-Phase0"));
            var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions {
                scenes = new[] { ScenePath }, locationPathName = output, target = BuildTarget.WebGL,
                options = BuildOptions.None
            });
            Directory.CreateDirectory("Documentation");
            File.WriteAllText("Documentation/build-result.json", JsonUtility.ToJson(new BuildResult {
                unity = Application.unityVersion, result = report.summary.result.ToString(),
                sizeBytes = report.summary.totalSize.ToString(), seconds = report.summary.totalTime.TotalSeconds,
                errors = report.summary.totalErrors, warnings = report.summary.totalWarnings,
                outputPath = output
            }, true));
            if (report.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded)
                throw new Exception("Phase 0 Web build failed: " + report.summary.result);
            Debug.Log("MIKROLET_PHASE0_BUILD_SUCCEEDED " + output);
        }
        [Serializable] private class BuildResult
        {
            public string unity, result, sizeBytes, outputPath;
            public double seconds;
            public int errors, warnings;
        }
    }
}
