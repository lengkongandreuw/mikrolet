using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Mikrolet.Editor
{
    /// <summary>
    /// Phase 3 wiring, safe to run repeatedly: paint materials + VehiclePaint on the VEH-01 prefab,
    /// and the CareerController with two garage markers in the MasterMap scene.
    /// </summary>
    public static class PhaseThreeSetup
    {
        private const string PrefabPath = "Assets/_Mikrolet/Prefabs/Vehicles/Mikrolet_VEH01.prefab";
        private const string VehicleFolder = "Assets/_Mikrolet/Art/Vehicles/VEH01";
        private const string ScenePath = "Assets/_Mikrolet/Scenes/MasterMap.unity";
        private const string WorldJson = "Assets/_Mikrolet/Art/Environment/MasterMap/UnityWorld.json";
        private static readonly (string id, string hex)[] Paints = { ("mint", "7FCFB4"), ("tomato", "E0563F"), ("mustard", "E8B04A") };

        [Serializable] private sealed class AnchorData { public string id; public float[] position; }
        [Serializable] private sealed class WorldData { public AnchorData[] anchors; }

        [MenuItem("MIKROLET/Phase 3/Apply Setup")]
        public static void Apply()
        {
            SetupPrefab();
            SetupScene();
            Debug.Log("MIKROLET_PHASE3_SETUP_APPLIED");
        }

        public static void SetupPrefab()
        {
            var stockAtlas = AssetDatabase.LoadAssetAtPath<Material>(VehicleFolder + "/VEH01_Atlas.mat");
            var stockAccent = AssetDatabase.LoadAssetAtPath<Material>(VehicleFolder + "/MK_Blue.mat");
            if (stockAtlas == null || stockAccent == null) throw new InvalidOperationException("VEH-01 materials missing");
            var variants = new System.Collections.Generic.List<VehiclePaint.Variant> { new VehiclePaint.Variant { id = "paint-stock", atlas = stockAtlas, accent = stockAccent } };
            foreach (var (id, hex) in Paints)
            {
                var texturePath = VehicleFolder + "/Paint/VEH01_Paint_" + id + ".png";
                if (!File.Exists(texturePath)) throw new InvalidOperationException("Run Tools/Make-Paint-Atlases.py: missing " + texturePath);
                var importer = (TextureImporter)AssetImporter.GetAtPath(texturePath);
                if (importer.maxTextureSize != 1024 || !importer.sRGBTexture)
                {
                    importer.maxTextureSize = 1024; importer.sRGBTexture = true; importer.mipmapEnabled = true;
                    importer.SaveAndReimport();
                }
                var atlasPath = VehicleFolder + "/Paint/VEH01_Atlas_" + id + ".mat";
                var atlas = AssetDatabase.LoadAssetAtPath<Material>(atlasPath);
                if (atlas == null) { atlas = new Material(stockAtlas); AssetDatabase.CreateAsset(atlas, atlasPath); }
                atlas.CopyPropertiesFromMaterial(stockAtlas);
                atlas.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(texturePath));
                EditorUtility.SetDirty(atlas);
                var accentPath = VehicleFolder + "/Paint/MK_Paint_" + id + ".mat";
                var accent = AssetDatabase.LoadAssetAtPath<Material>(accentPath);
                if (accent == null) { accent = new Material(stockAccent); AssetDatabase.CreateAsset(accent, accentPath); }
                accent.CopyPropertiesFromMaterial(stockAccent);
                ColorUtility.TryParseHtmlString("#" + hex, out var colour);
                accent.SetColor("_BaseColor", colour);
                EditorUtility.SetDirty(accent);
                variants.Add(new VehiclePaint.Variant { id = "paint-" + id, atlas = atlas, accent = accent });
            }
            AssetDatabase.SaveAssets();

            var root = PrefabUtility.LoadPrefabContents(PrefabPath);
            try
            {
                foreach (var old in root.GetComponents<VehiclePaint>()) UnityEngine.Object.DestroyImmediate(old);
                var paint = root.AddComponent<VehiclePaint>();
                var renderers = root.GetComponentsInChildren<Renderer>(true);
                paint.atlasRenderers = renderers.Where(r => r.sharedMaterial == stockAtlas).ToArray();
                paint.accents = renderers.SelectMany(r => r.sharedMaterials.Select((m, i) => (r, m, i)))
                    .Where(x => x.m == stockAccent).Select(x => new VehiclePaint.AccentSlot { renderer = x.r, materialIndex = x.i }).ToArray();
                paint.variants = variants.ToArray();
                if (paint.atlasRenderers.Length < 5 || paint.accents.Length < 1) throw new InvalidOperationException("Paint targets not found on VEH-01");
                PrefabUtility.SaveAsPrefabAsset(root, PrefabPath);
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }
        }

        public static void SetupScene()
        {
            if (EditorSceneManager.GetActiveScene().path != ScenePath) EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var game = UnityEngine.Object.FindAnyObjectByType<PrototypeGame>() ?? throw new InvalidOperationException("PrototypeGame missing in MasterMap");
            var career = game.GetComponent<CareerController>() ?? game.gameObject.AddComponent<CareerController>();
            var data = JsonUtility.FromJson<WorldData>(File.ReadAllText(WorldJson));
            Vector3 Anchor(string id)
            {
                var p = data.anchors.First(a => a.id == id).position;
                return new Vector3(-p[0], .06f, -p[1]);
            }
            career.garages = new[]
            {
                new CareerController.GarageSpot { id = "private-garage", title = "PLAYER HOME", position = Anchor("INTERACT_PrivateGarage") },
                new CareerController.GarageSpot { id = "workshop", title = "UPGRADE WORKSHOP", position = Anchor("INTERACT_Workshop") },
            };
            game.career = career;
            var parent = GameObject.Find("MasterMap garage markers") ?? new GameObject("MasterMap garage markers");
            foreach (Transform child in parent.transform.Cast<Transform>().ToArray()) UnityEngine.Object.DestroyImmediate(child.gameObject);
            var material = PhaseZeroBuild.Material("MainGarage", new Color(.91f, .69f, .29f));
            foreach (var spot in career.garages)
            {
                var marker = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                marker.name = "Garage marker / " + spot.id;
                UnityEngine.Object.DestroyImmediate(marker.GetComponent<Collider>());
                marker.transform.SetParent(parent.transform, false);
                marker.transform.position = spot.position + Vector3.up * .006f;
                marker.transform.localScale = new Vector3(4.2f, .006f, 4.2f);
                marker.GetComponent<Renderer>().sharedMaterial = material;
            }
            EditorUtility.SetDirty(game);
            EditorUtility.SetDirty(career);
            EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());
            EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene(), ScenePath);
        }
    }
}
