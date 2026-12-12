using UnityEngine;

namespace Mikrolet
{
    /// <summary>Passive view; PassengerPresentation owns movement and the session owns money/state.</summary>
    public sealed class PassengerActor : MonoBehaviour
    {
        public string archetypeId;
        private Animator animator;
        private Renderer[] renderers;
        private CapsuleCollider pedestrian;
        public string Animation { get; private set; } = "Idle";
        public bool Visible { get; private set; } = true;
        public float GroundHeight { get; set; }
        public Animator Animator { get { Cache(); return animator; } }
        public void Cache()
        {
            if (animator != null) return;
            animator = GetComponentInChildren<Animator>(true);
            renderers = GetComponentsInChildren<Renderer>(true);
            pedestrian = GetComponent<CapsuleCollider>();
            animator.applyRootMotion = false;
            animator.cullingMode = AnimatorCullingMode.CullUpdateTransforms;
        }
        public void Pose(Vector3 position, Quaternion rotation, string clip, float speed, bool frozen, bool visible, bool collidable)
        {
            Cache();
            if (!gameObject.activeSelf) gameObject.SetActive(true);
            transform.SetPositionAndRotation(position, rotation);
            transform.localScale = Vector3.one;
            if (Animation != clip) { animator.Play(clip, 0, 0); Animation = clip; }
            animator.speed = frozen ? 0 : speed;
            if (Visible != visible)
            {
                Visible = visible;
                foreach (var renderer in renderers) renderer.enabled = visible;
            }
            if (pedestrian != null) pedestrian.enabled = collidable && visible;
        }
        public void Hide()
        {
            Visible = false;
            if (pedestrian != null) pedestrian.enabled = false;
            gameObject.SetActive(false);
        }
    }
}
