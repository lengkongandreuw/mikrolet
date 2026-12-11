using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace Mikrolet.Editor
{
    /// <summary>
    /// Sticks the fictional brand logos (SourceAssets/Brands, made by Tools/Generate-Brand-Logos.py)
    /// onto the VEH-01 prefab as small alpha-clipped quads. Each decal is found by casting a ray
    /// at the real mesh, so it sits on the surface. Decals on parts are parented to the part,
    /// so they swap together with it. Safe to run repeatedly.
    /// </summary>
    public static class BrandDecals
    {
        private const string PrefabPath = "Assets/_Mikrolet/Prefabs/Vehicles/Mikrolet_VEH01.prefab";
        private const string Folder = "Assets/_Mikrolet/Art/Brands";
        private const string DecalName = "BrandDecal_";

        private struct Spot
        {
            public string brand, target, label;
            public Vector3 origin, direction; // vehicle-root local space; +Z is the front
            public float size;
        }

        private static readonly Spot[] Spots =
        {
            new Spot { label = "Front", brand = "SUZOOKI", target = "Body_Atlas", origin = new Vector3(0, 1.10f, 4), direction = Vector3.back, size = .17f },
            new Spot { label = "Rear", brand = "SUZOOKI", target = "Body_Atlas", origin = new Vector3(0, 1.02f, -4), direction = Vector3.forward, size = .30f },
            new Spot { label = "SideL", brand = "SUZOOKI", target = "Body_Atlas", origin = new Vector3(-4, .74f, -.55f), direction = Vector3.right, size = .34f },
            new Spot { label = "SideR", brand = "SUZOOKI", target = "Body_Atlas", origin = new Vector3(4, .74f, -.55f), direction = Vector3.left, size = .34f },
            new Spot { label = "BumperSport", brand = "MUGENG", target = "Part_FrontBumper_Sport", origin = new Vector3(.45f, .64f, 4), direction = Vector3.back, size = .15f },
            new Spot { label = "BumperClassic", brand = "MUGENG", target = "Part_FrontBumper_Classic", origin = new Vector3(-.40f, .60f, 4), direction = Vector3.back, size = .06f },
        };

        [MenuItem("MIKROLET/Phase 2/Apply Brand Decals")]
        public static void ApplyToPrefab()
        {
            var root = PrefabUtility.LoadPrefabContents(PrefabPath);
            try
            {
                Apply(root);
                PrefabUtility.SaveAsPrefabAsset(root, PrefabPath);
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }
            AssetDatabase.SaveAssets();
            Debug.Log("MIKROLET_BRAND_DECALS_APPLIED");
        }

        public static int Apply(GameObject root)
        {
            foreach (var old in root.GetComponentsInChildren<Transform>(true).Where(t => t.name.StartsWith(DecalName)).ToArray())
                UnityEngine.Object.DestroyImmediate(old.gameObject);
            var materials = new Dictionary<string, Material>();
            var all = root.GetComponentsInChildren<MeshFilter>(true);
            int placed = 0;
            foreach (var spot in Spots)
            {
                var target = all.FirstOrDefault(f => f.name == spot.target) ?? throw new Exception("Decal target missing: " + spot.target);
                if (!materials.TryGetValue(spot.brand, out var material)) materials[spot.brand] = material = MaterialFor(spot.brand);
                var origin = root.transform.TransformPoint(spot.origin);
                var direction = root.transform.TransformDirection(spot.direction);
                if (!Raycast(target, origin, direction, out var point, out var normal))
                    throw new Exception("Decal ray missed " + spot.target + " for " + spot.label);
                Place(spot.brand + "_" + spot.label, target, material, point, normal, root.transform.up, spot.size);
                placed++;
            }
            // Wheel hubs: one decal per wheel, on the outer face, for both aftermarket wheel sets.
            foreach (var wheel in all.Where(f => f.name.StartsWith("Part_Wheel_")))
            {
                if (!materials.TryGetValue("ENKAY", out var material)) materials["ENKAY"] = material = MaterialFor("ENKAY");
                var center = wheel.GetComponent<Renderer>().bounds.center;
                var outward = Mathf.Sign(root.transform.InverseTransformPoint(center).x) * root.transform.right;
                if (!Raycast(wheel, center + outward * 2, -outward, out var point, out var normal))
                    throw new Exception("Decal ray missed " + wheel.name);
                Place("ENKAY_Hub", wheel, material, point, normal, root.transform.up, wheel.name.Contains("Retro") ? .13f : .10f);
                placed++;
            }
            return placed;
        }

        private static void Place(string id, MeshFilter surface, Material material, Vector3 point, Vector3 normal, Vector3 up, float size)
        {
            var parent = surface.transform;
            var quad = GameObject.CreatePrimitive(PrimitiveType.Quad);
            UnityEngine.Object.DestroyImmediate(quad.GetComponent<Collider>());
            quad.name = DecalName + id;
            // A Unity quad shows its face towards -Z, so point +Z into the surface.
            var right = Vector3.Cross(up, normal);
            var faceUp = right.sqrMagnitude < 1e-4f ? Vector3.Cross(normal, Vector3.forward) : up;
            quad.transform.rotation = Quaternion.LookRotation(-normal, faceUp);
            // Lift the decal just above the highest point of the surface under it, so curved panels never cut it.
            float lift = 0;
            for (int ix = -2; ix <= 2; ix++)
                for (int iy = -2; iy <= 2; iy++)
                {
                    var sample = point + quad.transform.right * (ix * size / 4) + quad.transform.up * (iy * size / 4);
                    if (Raycast(surface, sample + normal * .5f, -normal, out var hit, out _))
                        lift = Mathf.Max(lift, Vector3.Dot(hit - point, normal));
                }
            quad.transform.position = point + normal * (lift + .004f);
            quad.transform.SetParent(parent, true);
            var scale = parent.lossyScale;
            quad.transform.localScale = new Vector3(size / scale.x, size / scale.y, size / scale.z);
            var renderer = quad.GetComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }

        private static Material MaterialFor(string brand)
        {
            var source = "SourceAssets/Brands/" + brand + ".png";
            var texturePath = Folder + "/" + brand + ".png";
            if (!System.IO.File.Exists(source)) throw new Exception("Logo missing: " + source + " (run Tools/Generate-Brand-Logos.py)");
            System.IO.Directory.CreateDirectory(Folder);
            System.IO.File.Copy(source, texturePath, true);
            AssetDatabase.ImportAsset(texturePath, ImportAssetOptions.ForceUpdate);
            var importer = (TextureImporter)AssetImporter.GetAtPath(texturePath);
            importer.textureType = TextureImporterType.Default;
            importer.alphaIsTransparency = true;
            importer.sRGBTexture = true;
            importer.maxTextureSize = 512;
            importer.mipmapEnabled = true;
            importer.wrapMode = TextureWrapMode.Clamp;
            importer.SaveAndReimport();
            var materialPath = Folder + "/Decal_" + brand + ".mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(materialPath);
            if (material == null)
            {
                material = new Material(Shader.Find("Universal Render Pipeline/Lit"));
                AssetDatabase.CreateAsset(material, materialPath);
            }
            material.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(texturePath));
            material.SetColor("_BaseColor", Color.white);
            material.SetFloat("_Smoothness", .25f);
            material.SetFloat("_AlphaClip", 1);
            material.SetFloat("_Cutoff", .5f);
            material.EnableKeyword("_ALPHATEST_ON");
            material.renderQueue = (int)UnityEngine.Rendering.RenderQueue.AlphaTest;
            EditorUtility.SetDirty(material);
            return material;
        }

        /// <summary>Nearest hit of a world-space ray on a mesh (Möller–Trumbore, both faces).</summary>
        private static bool Raycast(MeshFilter filter, Vector3 origin, Vector3 direction, out Vector3 point, out Vector3 normal)
        {
            point = normal = default;
            var mesh = filter.sharedMesh;
            var matrix = filter.transform.localToWorldMatrix;
            var vertices = mesh.vertices.Select(v => matrix.MultiplyPoint3x4(v)).ToArray();
            var triangles = mesh.triangles;
            float best = float.MaxValue;
            for (int i = 0; i < triangles.Length; i += 3)
            {
                Vector3 a = vertices[triangles[i]], b = vertices[triangles[i + 1]], c = vertices[triangles[i + 2]];
                Vector3 e1 = b - a, e2 = c - a, p = Vector3.Cross(direction, e2);
                float det = Vector3.Dot(e1, p);
                if (Mathf.Abs(det) < 1e-9f) continue;
                float inv = 1 / det;
                Vector3 s = origin - a;
                float u = Vector3.Dot(s, p) * inv;
                if (u < 0 || u > 1) continue;
                Vector3 q = Vector3.Cross(s, e1);
                float v = Vector3.Dot(direction, q) * inv;
                if (v < 0 || u + v > 1) continue;
                float t = Vector3.Dot(e2, q) * inv;
                if (t <= 0 || t >= best) continue;
                best = t;
                normal = Vector3.Cross(e1, e2).normalized;
            }
            if (best == float.MaxValue) return false;
            if (Vector3.Dot(normal, direction) > 0) normal = -normal;
            point = origin + direction * best;
            return true;
        }
    }
}
