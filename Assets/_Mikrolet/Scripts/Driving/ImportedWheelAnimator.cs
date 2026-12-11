using UnityEngine;

namespace Mikrolet
{
    public sealed class ImportedWheelAnimator : MonoBehaviour
    {
        public ArcadeVehicle vehicle;
        public Transform[] steeringPivots;
        public Transform[] rollingPivots;
        public float wheelRadius = 0.33f;
        private float angle;
        private void LateUpdate()
        {
            if (vehicle == null || vehicle.Paused) return;
            angle = Mathf.Repeat(angle + vehicle.Speed * Time.deltaTime / Mathf.Max(0.1f, wheelRadius) * Mathf.Rad2Deg, 360);
            for (int i = 0; i < rollingPivots.Length; i++)
            {
                steeringPivots[i].localRotation = Quaternion.AngleAxis(i < 2 ? vehicle.SteeringInput * 22 : 0, Vector3.up);
                rollingPivots[i].localRotation = Quaternion.AngleAxis(angle, Vector3.right);
            }
        }
    }
}
