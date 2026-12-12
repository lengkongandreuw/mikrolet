using System;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Mikrolet.Editor
{
    /// <summary>Phase 4A wiring, safe to run repeatedly: the style B skin asset and the HudController in the MasterMap scene.</summary>
    public static class PhaseFourHudSetup
    {
        public const string Art = "Assets/_Mikrolet/Art/UI/Phase4/", SkinPath = Art + "HudSkin.asset";

        [MenuItem("MIKROLET/Phase 4/Apply HUD Setup")]
        public static void Apply()
        {
            var skin = AssetDatabase.LoadAssetAtPath<HudSkin>(SkinPath);
            if (skin == null) { skin = ScriptableObject.CreateInstance<HudSkin>(); AssetDatabase.CreateAsset(skin, SkinPath); }
            skin.panel = Load("ui_panel"); skin.card = Load("ui_card");
            skin.buttonNormal = Load("ui_button_normal"); skin.buttonSelected = Load("ui_button_selected"); skin.buttonDisabled = Load("ui_button_disabled");
            skin.keycap = Load("ui_keycap"); skin.gaugeFrame = Load("ui_gauge_frame"); skin.gaugeFill = Load("ui_gauge_fill");
            skin.minimapFrame = Load("ui_minimap_frame"); skin.bigmapFrame = Load("ui_bigmap_frame");
            skin.player = Load("icon_player"); skin.stop = Load("icon_stop"); skin.destination = Load("icon_destination");
            skin.garage = Load("icon_garage"); skin.workshop = Load("icon_workshop"); skin.fuel = Load("icon_fuel"); skin.recovery = Load("icon_recovery");
            skin.money = Load("icon_money"); skin.passenger = Load("icon_passenger"); skin.fuelLevel = Load("icon_fuel_level");
            skin.condition = Load("icon_condition"); skin.warning = Load("icon_warning");
            EditorUtility.SetDirty(skin);

            // Full-window page: the default Unity page has a fixed 1280x720 canvas that cuts the HUD off in smaller windows.
            PlayerSettings.WebGL.template = "PROJECT:Mikrolet";

            var scene = EditorSceneManager.GetActiveScene();
            if (scene.path != MasterMapBuild.ScenePath) scene = EditorSceneManager.OpenScene(MasterMapBuild.ScenePath);
            var game = UnityEngine.Object.FindAnyObjectByType<PrototypeGame>();
            if (game == null) throw new InvalidOperationException("PrototypeGame missing in MasterMap");
            var hud = game.GetComponent<HudController>();
            if (hud == null) hud = game.gameObject.AddComponent<HudController>();
            hud.skin = skin;
            game.hud = hud;
            EditorUtility.SetDirty(game); EditorUtility.SetDirty(hud);
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();
            Debug.Log("MIKROLET_PHASE4_HUD_READY");
        }

        private static Sprite Load(string id)
        {
            var sprite = AssetDatabase.LoadAssetAtPath<Sprite>(Art + id + ".png");
            if (sprite == null) throw new InvalidOperationException("Missing HUD sprite " + id + ". Run git lfs pull and reimport.");
            return sprite;
        }
    }
}
