using System;
using System.Collections.Generic;
using UnityEngine;

namespace Mikrolet
{
    public sealed class PassengerPresentation : MonoBehaviour
    {
        public float walkSpeed = .8f;
        public float clipTravelSpeed = .2f;
        public float doorDwell = .18f;
        public Vector3 doorLocal = new Vector3(-1.48f, 0, -.35f);
        private sealed class Travel
        {
            public List<Vector3> points; public float length, delay;
        }
        private PassengerActor[] actors;
        private Vector3[] waiting;
        private string[] generations;
        private Travel[] travel;
        private PrototypeGame game;
        private PassengerSession session;
        public bool IsTransferring
        {
            get
            {
                if (session != null) foreach (var trip in session.Trips)
                    if (trip.state == PassengerState.Boarding || trip.state == PassengerState.Exiting) return true;
                return false;
            }
        }
        public PassengerActor Actor(int index) => actors != null ? actors[index] : null;
        public void Bind(PrototypeGame owner, PassengerSession passengerSession)
        {
            game = owner; session = passengerSession;
            actors = new PassengerActor[session.Trips.Count]; waiting = new Vector3[actors.Length];
            generations = new string[actors.Length]; travel = new Travel[actors.Length];
            for (int i = 0; i < actors.Length; i++) { actors[i] = game.passengerVisuals[i].GetComponent<PassengerActor>(); actors[i].Cache(); }
            session.BoardingDuration = trip => Plan(trip, false);
            session.ExitingDuration = trip => Plan(trip, true);
            session.WaitForExitsBeforeBoarding = true;
            Render(false);
        }
        public static Vector3 QueuePoint(PrototypeGame owner, int index)
        {
            var seed = owner.tripSeeds[index]; PrototypeZone zone = Array.Find(owner.zones, z => z.id == seed.pickup);
            int rank = 0; for (int i = 0; i < index; i++) if (owner.tripSeeds[i].pickup == seed.pickup) rank++;
            var position = zone.customQueue ? zone.waitingPoint + zone.queueDirection * ((rank % 5 - 2) * 1.25f) + zone.queueNormal * (rank / 5 * .85f) :
                zone.position + new Vector3(5.2f + index % 3 * .8f, 0, (index % 9 / 3 - 1) * 1.2f);
            return Ground(position, owner.vehicle.groundMask);
        }
        public static Vector3 Ground(Vector3 position, LayerMask surfaces)
        {
            if (Physics.Raycast(position + Vector3.up * 4, Vector3.down, out var hit, 12, surfaces, QueryTriggerInteraction.Ignore))
                position.y = hit.point.y + .004f;
            else position.y = .054f;
            return position;
        }
        private bool Blocked(Vector3 point, int own)
        {
            var local = game.vehicle.transform.InverseTransformPoint(point);
            if (Mathf.Abs(local.x) < 1.36f && Mathf.Abs(local.z) < 2.04f) return true;
            if (Physics.CheckCapsule(point + Vector3.up * .25f, point + Vector3.up * 1.05f, .22f, 1 << 8, QueryTriggerInteraction.Ignore)) return true;
            for (int i = 0; i < actors.Length; i++)
            {
                if (i == own || !actors[i].Visible || session.Trips[i].state == PassengerState.Onboard || session.Trips[i].state == PassengerState.Despawned) continue;
                var d = actors[i].transform.position - point; d.y = 0;
                if (d.sqrMagnitude < .48f * .48f) return true;
            }
            return false;
        }
        private float Plan(PassengerTrip trip, bool exit)
        {
            int index = -1; for (int i = 0; i < session.Trips.Count; i++) if (session.Trips[i] == trip) { index = i; break; }
            if (generations[index] != trip.id) ResetWaiting(index);
            Physics.SyncTransforms();
            var door = Ground(game.vehicle.transform.TransformPoint(doorLocal), game.vehicle.groundMask);
            var target = waiting[index];
            if (exit)
            {
                var zone = Array.Find(game.zones, z => z.id == trip.destination);
                target = Ground(zone.waitingPoint - zone.queueNormal * .85f + zone.queueDirection * ((trip.seat % 4 - 1.5f) * .7f), game.vehicle.groundMask);
            }
            Vector3 from = exit ? door : actors[index].transform.position, to = exit ? target : door;
            // Keep an exit target accessible even if the van is parked across its ideal spot.
            if (Blocked(to, index))
            {
                bool found = false;
                for (int r = 1; r <= 4 && !found; r++) for (int a = 0; a < 8 && !found; a++)
                {
                    var candidate = Ground(to + new Vector3(Mathf.Cos(a * Mathf.PI / 4), 0, Mathf.Sin(a * Mathf.PI / 4)) * (.5f * r), game.vehicle.groundMask);
                    if (!Blocked(candidate, index)) { to = candidate; found = true; }
                }
                if (!found) return -1;
            }
            if (!PassengerPath.TryBuild(from, to, p => Blocked(p, index), out var points)) return -1;
            var plan = new Travel { points = points };
            for (int i = 1; i < points.Count; i++) plan.length += Vector3.Distance(points[i - 1], points[i]);
            float walkTime = plan.length / walkSpeed;
            for (int i = 0; i < travel.Length; i++)
            {
                if (i == index || travel[i] == null) continue;
                var other = session.Trips[i];
                if (exit && other.state == PassengerState.Exiting)
                    plan.delay = Mathf.Max(plan.delay, travel[i].delay - other.timer + .75f);
                if (!exit && other.state == PassengerState.Boarding)
                    plan.delay = Mathf.Max(plan.delay, other.transitionSeconds - other.timer + .75f - walkTime);
            }
            travel[index] = plan;
            return plan.delay + walkTime + doorDwell;
        }
        private void ResetWaiting(int index)
        {
            var trip = session.Trips[index];
            generations[index] = trip.id; travel[index] = null; waiting[index] = QueuePoint(game, index);
            if (Blocked(waiting[index], index))
            {
                var origin = waiting[index]; bool found = false;
                for (int r = 1; r <= 5 && !found; r++) for (int a = 0; a < 8 && !found; a++)
                {
                    var p = Ground(origin + new Vector3(Mathf.Cos(a * Mathf.PI / 4), 0, Mathf.Sin(a * Mathf.PI / 4)) * (r * .5f), game.vehicle.groundMask);
                    if (!Blocked(p, index)) { waiting[index] = p; found = true; }
                }
            }
            actors[index].Pose(waiting[index], Quaternion.identity, "Idle", 1, false, true, true);
        }
        private Vector3 Along(Travel plan, float distance, out Vector3 forward)
        {
            forward = Vector3.forward;
            for (int i = 1; i < plan.points.Count; i++)
            {
                var d = plan.points[i] - plan.points[i - 1]; float length = d.magnitude;
                if (length < .001f) continue;
                forward = d / length;
                if (distance <= length) return Vector3.Lerp(plan.points[i - 1], plan.points[i], Mathf.Clamp01(distance / length));
                distance -= length;
            }
            return plan.points[plan.points.Count - 1];
        }
        public void Render(bool frozen)
        {
            if (actors == null) return;
            for (int i = 0; i < actors.Length; i++)
            {
                var trip = session.Trips[i]; var actor = actors[i];
                if (trip.state == PassengerState.Despawned) { actor.Hide(); continue; }
                if (generations[i] != trip.id)
                {
                    ResetWaiting(i);
                }
                var facing = -Array.Find(game.zones, z => z.id == trip.pickup).queueNormal;
                Vector3 point = waiting[i]; Quaternion rotation = Quaternion.LookRotation(facing.sqrMagnitude < .01f ? Vector3.forward : facing);
                string clip = "Idle"; bool visible = true, collision = true; float rate = 1;
                if (trip.state == PassengerState.Onboard || trip.state == PassengerState.Exiting)
                {
                    point = game.passengerSeats[trip.seat].position; rotation = game.passengerSeats[trip.seat].rotation; clip = "Sit"; collision = false;
                }
                if (trip.state == PassengerState.Boarding || trip.state == PassengerState.Exiting)
                {
                    var plan = travel[i];
                    if (plan != null)
                    {
                        float elapsed = trip.timer - plan.delay;
                        if (trip.state == PassengerState.Exiting) elapsed -= doorDwell;
                        float walkTime = plan.length / walkSpeed;
                        if (elapsed >= 0 && elapsed < walkTime)
                        {
                            point = Ground(Along(plan, elapsed * walkSpeed, out var direction), game.vehicle.groundMask);
                            direction.y = 0; if (direction.sqrMagnitude > .001f) rotation = Quaternion.LookRotation(direction);
                            clip = "Walk"; rate = walkSpeed / clipTravelSpeed; collision = true;
                        }
                        else if (trip.state == PassengerState.Boarding && elapsed >= walkTime) { point = plan.points[plan.points.Count - 1]; visible = false; collision = false; }
                        else if (trip.state == PassengerState.Exiting && elapsed >= walkTime) point = plan.points[plan.points.Count - 1];
                        else if (trip.state == PassengerState.Exiting && trip.timer >= plan.delay) { visible = false; collision = false; }
                    }
                }
                actor.GroundHeight = point.y;
                actor.Pose(point, rotation, clip, rate, frozen, visible, collision);
            }
        }
    }
}
