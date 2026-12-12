using UnityEngine;
using UnityEngine.InputSystem;

namespace Mikrolet
{
    [RequireComponent(typeof(Rigidbody))]
    public sealed class ArcadeVehicle : MonoBehaviour
    {
        public float Speed { get; private set; }
        public float SpeedKmh => Mathf.Abs(Speed) * 3.6f;
        public float SteeringInput => steering;
        public bool Paused { get; set; }
        public int ResetCount { get; private set; }
        public int CollisionStops { get; private set; }
        public Transform[] wheels;
        public Vector2 movementLimits = new Vector2(37, 37);
        public Vector3 respawnPosition = new Vector3(0, .05f, 0);
        public Vector3 respawnEulerAngles;
        public VehicleWorldBoundary worldBoundary;
        public LayerMask groundMask;
        public LayerMask obstacleMask = 1 << 8;
        public float rideHeight = .015f;
        private Rigidbody body;
        private float throttle, steering;
        private bool handbrake;
        private float wheelAngle;
        private readonly Vector3 halfExtents = new Vector3(0.9f, 0.78f, 1.65f);

        private void Awake() { body = GetComponent<Rigidbody>(); }
        private void Update()
        {
            var key = Keyboard.current;
            throttle = steering = 0;
            handbrake = false;
            if (key == null || Paused) return;
            throttle = (key.wKey.isPressed || key.upArrowKey.isPressed ? 1 : 0) - (key.sKey.isPressed || key.downArrowKey.isPressed ? 1 : 0);
            steering = (key.dKey.isPressed || key.rightArrowKey.isPressed ? 1 : 0) - (key.aKey.isPressed || key.leftArrowKey.isPressed ? 1 : 0);
            handbrake = key.spaceKey.isPressed;
            if (key.rKey.wasPressedThisFrame) ResetVehicle();
        }
        private void FixedUpdate()
        {
            if (Paused) return;
            float dt = Time.fixedDeltaTime;
            if (handbrake) Speed = Mathf.MoveTowards(Speed, 0, 22 * dt);
            else if (Mathf.Abs(throttle) < 0.1f) Speed = Mathf.MoveTowards(Speed, 0, 3 * dt);
            else
            {
                float acceleration = Speed * throttle < 0 ? 14 : 6;
                Speed = Mathf.MoveTowards(Speed, throttle > 0 ? 11 : -5, acceleration * dt);
            }
            float turn = steering * Mathf.Sign(Speed) * Mathf.Clamp01(Mathf.Abs(Speed) / 2) * 65 * dt;
            var rotation = body.rotation * Quaternion.Euler(0, turn, 0);
            var center = body.position + Vector3.up * 1.1f;
            // Main-map pedestrians opt into this mask; legacy scenes retain layer 8 only.
            if (Physics.CheckBox(center, halfExtents, rotation, obstacleMask, QueryTriggerInteraction.Ignore))
                rotation = body.rotation;
            var delta = rotation * Vector3.forward * (Speed * dt);
            float distance = delta.magnitude;
            if (distance > 0.00001f && Physics.BoxCast(center, halfExtents, delta.normalized, out var hit,
                    rotation, distance + 0.05f, obstacleMask, QueryTriggerInteraction.Ignore))
            {
                delta = delta.normalized * Mathf.Max(0, hit.distance - 0.05f);
                Speed = 0;
                CollisionStops++;
            }
            var target = body.position + delta;
            if (Mathf.Abs(target.x) > movementLimits.x || Mathf.Abs(target.z) > movementLimits.y ||
                (worldBoundary != null && !worldBoundary.Allows(target, rotation, halfExtents)))
            { target = body.position; Speed = 0; }
            if (groundMask.value != 0)
            {
                if (Physics.Raycast(target + Vector3.up * 8, Vector3.down, out var ground, 16,
                        groundMask, QueryTriggerInteraction.Ignore) && Mathf.Abs(ground.point.y + rideHeight - body.position.y) < .4f)
                    target.y = ground.point.y + rideHeight;
                else { target = body.position; Speed = 0; }
            }
            body.MovePosition(target);
            body.MoveRotation(rotation);
            wheelAngle += Speed * dt * 180;
            if (wheels != null)
                for (int i = 0; i < wheels.Length; i++)
                    wheels[i].localRotation = Quaternion.Euler(0, i < 2 ? steering * 20 : 0, 90)
                        * Quaternion.AngleAxis(wheelAngle, Vector3.up);
        }
        public void StopForPassengers()
        {
            Speed = 0; throttle = steering = 0; handbrake = true;
        }
        public void ResetVehicle()
        {
            Speed = 0;
            throttle = steering = 0;
            body.position = respawnPosition;
            body.rotation = Quaternion.Euler(respawnEulerAngles);
            ResetCount++;
        }
    }
}
