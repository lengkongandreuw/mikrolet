using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace Mikrolet.Editor
{
    /// <summary>Idempotent main-map setup. Does not change earlier phase scenes or the vehicle prefab.</summary>
    public static class PassengerGameplaySetup
    {
        public const string Art = "Assets/_Mikrolet/Art/Characters/";
        public static readonly string[] Variants = { "CHR_Casual_01", "CHR_Student_01", "CHR_Office_01", "CHR_Market_01" };
        [MenuItem("MIKROLET/Passengers/Integrate Characters")]
        public static void Apply()
        {
            var scene = EditorSceneManager.GetActiveScene();
            if (scene.path != MasterMapBuild.ScenePath) scene = EditorSceneManager.OpenScene(MasterMapBuild.ScenePath);
            var game = Object.FindAnyObjectByType<PrototypeGame>();
            if (game == null || game.tripSeeds.Length != 21) throw new InvalidOperationException("Main-map passenger seeds missing.");
            var tags = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/TagManager.asset")[0]);
            tags.FindProperty("layers").GetArrayElementAtIndex(10).stringValue = "Passengers"; tags.ApplyModifiedPropertiesWithoutUndo();
            var presentation = game.GetComponent<PassengerPresentation>() ?? game.gameObject.AddComponent<PassengerPresentation>();
            game.passengerPresentation = presentation;
            game.vehicle.obstacleMask = (1 << 8) | (1 << 10);
            var seatsRoot = game.vehicle.transform.Find("Passenger cabin anchors");
            if (seatsRoot == null) { seatsRoot = new GameObject("Passenger cabin anchors").transform; seatsRoot.SetParent(game.vehicle.transform, false); }
            game.passengerSeats = new Transform[PassengerSession.Capacity];
            for (int i = 0; i < game.passengerSeats.Length; i++)
            {
                var seat = seatsRoot.Find("Floor anchor " + i);
                if (seat == null) { seat = new GameObject("Floor anchor " + i).transform; seat.SetParent(seatsRoot, false); }
                seat.localPosition = new Vector3(i % 2 == 0 ? -.34f : .34f, .76f, .42f - i / 2 * .55f);
                seat.localRotation = Quaternion.identity; game.passengerSeats[i] = seat;
            }
            Physics.SyncTransforms();
            for (int i = 0; i < game.passengerVisuals.Length; i++)
            {
                var old = game.passengerVisuals[i]; var existing = old != null ? old.GetComponent<PassengerActor>() : null;
                string variant = Variants[i % Variants.Length];
                if (existing == null || existing.archetypeId != variant)
                {
                    if (old != null) Object.DestroyImmediate(old.gameObject);
                    var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(Art + variant + ".prefab");
                    if (prefab == null) throw new InvalidOperationException("Missing passenger prefab " + variant);
                    var root = (GameObject)PrefabUtility.InstantiatePrefab(prefab, scene);
                    root.name = "Passenger " + game.tripSeeds[i].id + " / " + variant;
                    existing = root.AddComponent<PassengerActor>(); existing.archetypeId = variant;
                    var capsule = root.AddComponent<CapsuleCollider>(); capsule.radius = .23f; capsule.height = 1.28f; capsule.center = Vector3.up * .65f;
                    root.layer = 10; game.passengerVisuals[i] = root.transform;
                }
                existing.transform.position = PassengerPresentation.QueuePoint(game, i); existing.transform.localScale = Vector3.one;
                var normal = -Array.Find(game.zones, z => z.id == game.tripSeeds[i].pickup).queueNormal;
                existing.transform.rotation = Quaternion.LookRotation(normal.sqrMagnitude > .01f ? normal : Vector3.forward);
                var animator = existing.GetComponentInChildren<Animator>(); animator.cullingMode = AnimatorCullingMode.CullUpdateTransforms;
                foreach (var r in existing.GetComponentsInChildren<SkinnedMeshRenderer>())
                {
                    r.updateWhenOffscreen = false;
                    if (r.name.EndsWith("Details") || r.name == "Casual_Satchel") r.shadowCastingMode = ShadowCastingMode.Off;
                    PrefabUtility.RecordPrefabInstancePropertyModifications(r);
                }
                PrefabUtility.RecordPrefabInstancePropertyModifications(existing.transform);
                PrefabUtility.RecordPrefabInstancePropertyModifications(animator);
            }
            PrefabUtility.RecordPrefabInstancePropertyModifications(game.vehicle);
            EditorUtility.SetDirty(game); EditorUtility.SetDirty(presentation);
            EditorSceneManager.MarkSceneDirty(scene); EditorSceneManager.SaveScene(scene); AssetDatabase.SaveAssets();
            Debug.Log("MIKROLET_PASSENGER_GAMEPLAY_READY 21 actors / 4 archetypes / 8 cabin anchors");
        }
    }
}
