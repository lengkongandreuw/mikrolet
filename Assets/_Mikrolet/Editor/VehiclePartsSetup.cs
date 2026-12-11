using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace Mikrolet.Editor
{
    /// <summary>Imports Mikrolet_VEH01_Parts.fbx (made by Tools/Make-Parts-VEH01.py) and wires the part slots.</summary>
    internal static class VehiclePartsSetup
    {
        private const string Folder = "Assets/_Mikrolet/Art/Vehicles/VEH01";
        private const string PartsPath = Folder + "/Mikrolet_VEH01_Parts.fbx";
        private static readonly Dictionary<string, (Color32 color, float smoothness, float metallic)> Palette =
            new Dictionary<string, (Color32, float, float)>
            {
                { "MK_Rubber", (new Color32(38, 40, 44, 255), 0.10f, 0f) },
                { "MK_Silver", (new Color32(190, 196, 202, 255), 0.45f, 0.35f) },
                { "MK_Cream", (new Color32(232, 221, 188, 255), 0.20f, 0f) },
                { "MK_Dark", (new Color32(58, 62, 68, 255), 0.15f, 0f) },
                { "MK_Blue", (new Color32(52, 94, 134, 255), 0.17f, 0f) },
                { "MK_Amber", (new Color32(236, 164, 62, 255), 0.30f, 0f) },
            };

        /// <param name="root">Vehicle root with the wheel roll pivots already built.</param>
        /// <param name="visual">The aligned vehicle model; the parts file shares its coordinate space.</param>
        public static void Attach(GameObject root, GameObject visual, ImportedWheelAnimator animator)
        {
            var importer = AssetImporter.GetAtPath(PartsPath) as ModelImporter;
            if (importer == null) throw new Exception("Parts FBX is missing. Run Tools/Make-Parts-VEH01.py in Blender.");
            importer.importAnimation = false;
            importer.importBlendShapes = false;
            importer.addCollider = false;
            importer.globalScale = 1;
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
            importer.meshCompression = ModelImporterMeshCompression.Off;
            importer.SaveAndReimport();

            var parts = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(PartsPath));
            PrefabUtility.UnpackPrefabInstance(parts, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            parts.transform.SetParent(root.transform, false);
            parts.transform.localPosition = visual.transform.localPosition;
            parts.transform.localRotation = visual.transform.localRotation;
            parts.transform.localScale = visual.transform.localScale;

            var materials = Palette.ToDictionary(p => p.Key, p => MaterialFor(p.Key));
            foreach (var renderer in parts.GetComponentsInChildren<Renderer>())
                renderer.sharedMaterials = renderer.sharedMaterials.Select(m =>
                {
                    if (m == null || !materials.TryGetValue(m.name, out var replacement))
                        throw new Exception("Unknown part material on " + renderer.name);
                    return replacement;
                }).ToArray();

            var all = parts.GetComponentsInChildren<Transform>();
            Transform Part(string name) => all.First(t => t.name == name);
            var swapper = root.AddComponent<VehiclePartSwapper>();

            var stockWheels = animator.rollingPivots.Select(p => p.GetChild(0).gameObject).ToArray();
            var wheelSlots = new List<VehiclePartSwapper.Variant> { new VehiclePartSwapper.Variant { id = "wheel-stock", objects = stockWheels } };
            foreach (var style in new[] { "Sport", "Retro" })
            {
                var attached = new List<GameObject>();
                var used = new HashSet<Transform>();
                foreach (var suffix in new[] { "FL", "FR", "RL", "RR" })
                {
                    var wheel = Part("Part_Wheel_" + style + "_" + suffix);
                    var center = wheel.GetComponent<Renderer>().bounds.center;
                    // Match by position: left/right labels depend on the FBX axis conversion.
                    var pivot = animator.rollingPivots.OrderBy(p => Vector3.Distance(p.position, center)).First();
                    if (!used.Add(pivot) || Vector3.Distance(pivot.position, center) > 0.08f)
                        throw new Exception("Wheel part does not fit its axle: " + wheel.name);
                    wheel.SetParent(pivot, true);
                    attached.Add(wheel.gameObject);
                }
                wheelSlots.Add(new VehiclePartSwapper.Variant { id = "wheel-" + style.ToLowerInvariant(), objects = attached.ToArray() });
            }
            swapper.wheels = wheelSlots.ToArray();

            var stockBumper = visual.GetComponentsInChildren<Transform>().First(t => t.name == "FrontBumper_Stock").gameObject;
            var bumperSlots = new List<VehiclePartSwapper.Variant>
                { new VehiclePartSwapper.Variant { id = "bumper-stock", objects = new[] { stockBumper } } };
            foreach (var style in new[] { "Classic", "Sport" })
            {
                var bumper = Part("Part_FrontBumper_" + style);
                var offset = bumper.GetComponent<Renderer>().bounds.center - stockBumper.GetComponent<Renderer>().bounds.center;
                if (offset.magnitude > 0.25f) throw new Exception("Bumper part is away from its anchor: " + bumper.name);
                bumperSlots.Add(new VehiclePartSwapper.Variant { id = "bumper-" + style.ToLowerInvariant(), objects = new[] { bumper.gameObject } });
            }
            swapper.frontBumpers = bumperSlots.ToArray();

            foreach (var slot in swapper.wheels.Skip(1).Concat(swapper.frontBumpers.Skip(1)))
                foreach (var part in slot.objects) part.SetActive(false);
        }

        private static Material MaterialFor(string name)
        {
            var path = Folder + "/" + name + ".mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(Shader.Find("Universal Render Pipeline/Lit"));
                AssetDatabase.CreateAsset(material, path);
            }
            var look = Palette[name];
            material.SetColor("_BaseColor", look.color);
            material.SetFloat("_Smoothness", look.smoothness);
            material.SetFloat("_Metallic", look.metallic);
            EditorUtility.SetDirty(material);
            return material;
        }
    }
}
