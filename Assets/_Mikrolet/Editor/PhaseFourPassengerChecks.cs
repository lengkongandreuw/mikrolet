using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Mikrolet.Editor
{
    public static class PhaseFourPassengerChecks
    {
        private static int assertions;
        private static void Require(bool value, string message) { assertions++; if (!value) throw new Exception("Passenger integration: " + message); }
        [MenuItem("MIKROLET/Passengers/Run Integration Checks")]
        public static void Run()
        {
            assertions = 0;
            var session = new PassengerSession { BoardingDuration = _ => 2, ExitingDuration = _ => 3, WaitForExitsBeforeBoarding = true };
            session.Add(new PassengerTrip("a", "terminal", "school", 3000));
            session.Interact("terminal", 0); session.Tick(.5f);
            Require(session.Trips[0].state == PassengerState.Boarding, "A walker must not jump into its seat after .45 seconds.");
            Require(session.OccupiedSeats == 1, "Walking passenger reserves its seat.");
            session.Interact("school", 0); Require(session.CompletedCount == 0, "An approaching passenger cannot earn a fare.");
            session.Tick(1.5f); Require(session.Trips[0].state == PassengerState.Onboard, "Boarding finishes at its route duration.");
            session.Add(new PassengerTrip("b", "school", "market", 4000));
            session.ExitingDuration = _ => -1; session.Interact("school", 0);
            Require(session.CompletedCount == 0 && session.Trips[0].state == PassengerState.Onboard, "Blocked exit must not pay.");
            session.ExitingDuration = _ => 3; session.Interact("school", 0);
            for (int i = 0; i < 10; i++) session.Interact("school", 0);
            Require(session.CompletedCount == 1 && session.Economy.Balance == 13000, "Repeated drop-off while walking pays once.");
            Require(session.Trips[1].state == PassengerState.Waiting, "New boarding waits for exiting passengers.");
            session.Tick(3); session.Interact("school", 0); Require(session.Trips[1].state == PassengerState.Boarding, "Door becomes available after exit.");
            var blocked = new PassengerSession { BoardingDuration = _ => float.NaN };
            blocked.Add(new PassengerTrip("c", "a", "b", 100)); blocked.Interact("a", 0);
            Require(blocked.OccupiedSeats == 0, "An invalid route cannot reserve a seat or freeze the vehicle.");
            Require(PassengerPath.TryBuild(new Vector3(3, 0, 0), new Vector3(-1.5f, 0, 0), p => Mathf.Abs(p.x) < 1.36f && Mathf.Abs(p.z) < 2.04f, out var route), "Route must go around the van.");
            Require(route.Any(p => Mathf.Abs(p.z) >= 2.04f), "Route cannot cross the body.");
            Require(!PassengerPath.TryBuild(Vector3.zero, Vector3.right, _ => true, out _), "A fully blocked area must fail safely.");

            var game = Object.FindAnyObjectByType<PrototypeGame>();
            Require(game != null && game.passengerPresentation != null, "Main scene must use the new presentation.");
            Require(game.passengerVisuals.Length == 21 && game.passengerVisuals.All(p => p.GetComponent<PassengerActor>() != null), "All 21 placeholders must be replaced.");
            Require(game.passengerVisuals.Select(p => p.GetComponent<PassengerActor>().archetypeId).Distinct().Count() == 4, "Four archetypes must be present.");
            Require(game.passengerVisuals.All(p => p.localScale == Vector3.one), "No capsule scaling on character roots.");
            Require((game.vehicle.obstacleMask & (1 << 10)) != 0, "Vehicle must detect pedestrians.");
            Require(game.passengerSeats.Length == 8 && game.passengerSeats.Distinct().Count() == 8, "Eight distinct cabin anchors.");
            CheckCabin(game);
            Directory.CreateDirectory("Documentation/Passengers-Gameplay");
            File.WriteAllText("Documentation/Passengers-Gameplay/editor-checks.json", "{\"result\":\"passed\",\"assertions\":" + assertions + ",\"actors\":21,\"archetypes\":4,\"cabinPoses\":32}");
            Debug.Log("MIKROLET_PASSENGER_CHECKS_PASSED " + assertions);
        }
        private static void CheckCabin(PrototypeGame game)
        {
            var preview = EditorSceneManager.NewPreviewScene();
            try
            {
                var sit = AssetDatabase.LoadAllAssetsAtPath(PassengerGameplaySetup.Art + "CHR_Casual_01.fbx").OfType<AnimationClip>().First(c => c.name == "Sit");
                foreach (string variant in PassengerGameplaySetup.Variants)
                {
                    var root = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(PassengerGameplaySetup.Art + variant + ".prefab"), preview);
                    var visual = root.transform.Find("Visual").gameObject; visual.GetComponent<Animator>().enabled = false; sit.SampleAnimation(visual, 0);
                    var mesh = new Mesh();
                    foreach (var seat in game.passengerSeats)
                    {
                        root.transform.SetPositionAndRotation(seat.position, seat.rotation);
                        foreach (var renderer in root.GetComponentsInChildren<SkinnedMeshRenderer>())
                        {
                            renderer.BakeMesh(mesh, true);
                            var points = mesh.vertices.Select(v => game.vehicle.transform.InverseTransformPoint(renderer.transform.TransformPoint(v))).ToArray();
                            Require(points.Min(p => p.y) >= .74f && points.Max(p => p.y) < 1.94f, variant + " floor/roof clearance.");
                            Require(points.Max(p => Mathf.Abs(p.x)) < .82f && points.Min(p => p.z) > -1.65f && points.Max(p => p.z) < 1.03f, variant + " cabin side/front/rear clearance.");
                        }
                    }
                    Object.DestroyImmediate(mesh); Object.DestroyImmediate(root);
                }
            }
            finally
            {
                // InstantiatePrefab already targets the explicit preview scene. Never pin
                // GetTargetSceneForNewGameObjects() as a global override: its default is
                // the active scene, which BuildPlayer will unload and replace.
                var clear = typeof(EditorSceneManager).GetMethod("ClearTargetSceneForNewGameObjects", BindingFlags.NonPublic | BindingFlags.Static);
                clear?.Invoke(null, null);
                EditorSceneManager.ClosePreviewScene(preview);
            }
        }
    }
}
