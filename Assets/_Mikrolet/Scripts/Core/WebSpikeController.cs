using System.Runtime.InteropServices;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Mikrolet
{
    public sealed class WebSpikeController : MonoBehaviour
    {
        public Transform testCube;
        public Camera followCamera;
        public Text status;
        public Text controls;
        private Vector3 cameraOffset = new Vector3(10, 14, -16);
        private float elapsed;
        private float telemetryTimer;
        private float smoothDelta = 1f / 60;
        private int inputFrames;
        private int resetCount;
        private bool paused;

        [DllImport("__Internal")] private static extern void MikroletReport(string json);

        [System.Serializable]
        private struct SpikeState
        {
            public float x, z, fps, elapsed;
            public int inputFrames, resetCount;
            public bool paused;
        }

        private void Start()
        {
            Application.targetFrameRate = 60;
            controls.text = "WASD / ARROWS  Move test cube     R  Reset     P / ESC  Pause\nPHASE 0  •  Keyboard, follow camera & WebGL validation";
            followCamera.transform.position = testCube.position + cameraOffset;
            followCamera.transform.LookAt(testCube.position);
        }

        private void Update()
        {
            var keyboard = Keyboard.current;
            if (keyboard != null)
            {
                if (keyboard.pKey.wasPressedThisFrame || keyboard.escapeKey.wasPressedThisFrame)
                    paused = !paused;
                if (keyboard.rKey.wasPressedThisFrame)
                {
                    testCube.position = new Vector3(0, 0.7f, 0);
                    resetCount++;
                }
                if (!paused)
                {
                    var move = Vector3.zero;
                    if (keyboard.wKey.isPressed || keyboard.upArrowKey.isPressed) move.z += 1;
                    if (keyboard.sKey.isPressed || keyboard.downArrowKey.isPressed) move.z -= 1;
                    if (keyboard.aKey.isPressed || keyboard.leftArrowKey.isPressed) move.x -= 1;
                    if (keyboard.dKey.isPressed || keyboard.rightArrowKey.isPressed) move.x += 1;
                    if (move.sqrMagnitude > 0)
                    {
                        inputFrames++;
                        var pos = testCube.position + move.normalized * (7 * Time.deltaTime);
                        testCube.position = new Vector3(Mathf.Clamp(pos.x, -19, 19), 0.7f, Mathf.Clamp(pos.z, -19, 19));
                    }
                }
            }
            if (!paused) elapsed += Time.deltaTime;
            smoothDelta = Mathf.Lerp(smoothDelta, Time.unscaledDeltaTime, 0.04f);
            telemetryTimer += Time.unscaledDeltaTime;
            if (telemetryTimer >= 0.25f)
            {
                telemetryTimer = 0;
                var state = new SpikeState { x = testCube.position.x, z = testCube.position.z,
                    fps = 1 / Mathf.Max(0.001f, smoothDelta), elapsed = elapsed,
                    inputFrames = inputFrames, resetCount = resetCount, paused = paused };
                status.text = "MIKROLET / WEB SPIKE\n" + (paused ? "PAUSED" : "RUNNING") + "   •   " + Mathf.RoundToInt(state.fps) + " FPS\n" +
                    "INPUT FRAMES  " + inputFrames + "    RESET  " + resetCount + "\n" +
                    "POSITION  " + state.x.ToString("F1") + " / " + state.z.ToString("F1");
#if UNITY_WEBGL && !UNITY_EDITOR
                MikroletReport(JsonUtility.ToJson(state));
#endif
            }
        }

        private void LateUpdate()
        {
            followCamera.transform.position = Vector3.Lerp(followCamera.transform.position,
                testCube.position + cameraOffset, 1 - Mathf.Exp(-7 * Time.deltaTime));
            followCamera.transform.LookAt(testCube.position);
        }
    }
}
