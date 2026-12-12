using UnityEngine;
using UnityEngine.UI;

namespace Mikrolet
{
    /// <summary>Small builders shared by the HUD, the city map and the garage.</summary>
    public static class UiKit
    {
        public static readonly Color Navy = Hex("21304A"), Blue = Hex("2567A0"), Cream = Hex("F5E9C8"), Yellow = Hex("E8B04A"),
            Green = Hex("24664F"), Red = Hex("A8342C"), Muted = Hex("6B6F78");

        public static Color Hex(string hex, float alpha = 1)
        {
            ColorUtility.TryParseHtmlString("#" + hex, out var color);
            color.a = alpha;
            return color;
        }
        public static RectTransform Screen(string name, int order, Vector2 reference, bool clickable)
        {
            var root = new GameObject(name, typeof(Canvas), typeof(CanvasScaler));
            var canvas = root.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = order;
            var scaler = root.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = reference;
            scaler.matchWidthOrHeight = .5f;
            if (clickable) root.AddComponent<GraphicRaycaster>();
            return (RectTransform)root.transform;
        }
        /// <summary>Anchor and pivot share one corner; x and y are distances from that corner into the parent.</summary>
        public static RectTransform Place(Transform parent, string name, Vector2 corner, float x, float y, float w, float h)
        {
            var rect = new GameObject(name, typeof(RectTransform)).GetComponent<RectTransform>();
            rect.SetParent(parent, false);
            rect.anchorMin = rect.anchorMax = rect.pivot = corner;
            rect.anchoredPosition = new Vector2(corner.x > .9f ? -x : x, corner.y > .9f ? -y : y);
            rect.sizeDelta = new Vector2(w, h);
            return rect;
        }
        public static Image Picture(RectTransform rect, Sprite sprite)
        {
            var image = rect.gameObject.AddComponent<Image>();
            image.raycastTarget = false;
            SetSprite(image, sprite, rect.sizeDelta.y);
            return image;
        }
        /// <summary>Sliced sprites keep their drawn proportions: the source height is scaled to the given height.</summary>
        public static void SetSprite(Image image, Sprite sprite, float height)
        {
            image.sprite = sprite;
            bool sliced = sprite != null && sprite.border.sqrMagnitude > 0;
            image.type = sliced ? Image.Type.Sliced : Image.Type.Simple;
            if (sliced && height > 0) image.pixelsPerUnitMultiplier = sprite.rect.height / height;
        }
        public static Text Label(Transform parent, Font font, string text, int size, Color color, TextAnchor align, Vector2 corner,
            float x, float y, float w, float h, bool bold = false)
        {
            var label = Place(parent, "Text", corner, x, y, w, h).gameObject.AddComponent<Text>();
            label.font = font; label.fontSize = size; label.color = color; label.alignment = align; label.text = text;
            label.fontStyle = bold ? FontStyle.Bold : FontStyle.Normal;
            label.supportRichText = true; label.raycastTarget = false;
            label.horizontalOverflow = HorizontalWrapMode.Overflow; label.verticalOverflow = VerticalWrapMode.Overflow;
            return label;
        }
        /// <summary>Keyboard key cap with its letter. Returns the width used.</summary>
        public static float Key(Transform parent, Font font, HudSkin skin, string letter, float x, float size)
        {
            float width = letter.Length > 1 ? size * .62f + letter.Length * size * .36f : size;
            var cap = Place(parent, "Key " + letter, new Vector2(0, .5f), x, 0, width, size);
            Picture(cap, skin.keycap);
            Label(cap, font, letter, Mathf.RoundToInt(size * .5f), Cream, TextAnchor.MiddleCenter, new Vector2(.5f, .5f), 0, 0, width, size, true);
            return width;
        }
        public static void Halo(Text label, float distance)
        {
            var outline = label.gameObject.AddComponent<Outline>();
            outline.effectColor = Cream; outline.effectDistance = new Vector2(distance, distance);
        }
    }
}
