// In-memory Unity MCP execute_code body. This is not a project Editor script.
var folder="Assets/_Mikrolet/Art/Characters/";
var modelPath=folder+"CHR_Casual_01.fbx";
var texPath=folder+"Passenger_Casual_512.png";
var ti=(UnityEditor.TextureImporter)UnityEditor.AssetImporter.GetAtPath(texPath);
ti.textureType=UnityEditor.TextureImporterType.Default;ti.sRGBTexture=true;ti.maxTextureSize=512;ti.npotScale=UnityEditor.TextureImporterNPOTScale.None;ti.textureCompression=UnityEditor.TextureImporterCompression.Uncompressed;ti.mipmapEnabled=true;ti.wrapMode=UnityEngine.TextureWrapMode.Clamp;ti.filterMode=UnityEngine.FilterMode.Bilinear;ti.SaveAndReimport();
var matPath=folder+"Passenger_Casual.mat";
var mat=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Material>(matPath);
if(mat==null){mat=new UnityEngine.Material(UnityEngine.Shader.Find("Universal Render Pipeline/Lit"));UnityEditor.AssetDatabase.CreateAsset(mat,matPath);}
mat.SetTexture("_BaseMap",UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Texture2D>(texPath));mat.SetColor("_BaseColor",UnityEngine.Color.white);mat.SetFloat("_Smoothness",.12f);UnityEditor.EditorUtility.SetDirty(mat);
var imp=(UnityEditor.ModelImporter)UnityEditor.AssetImporter.GetAtPath(modelPath);
imp.animationType=UnityEditor.ModelImporterAnimationType.Generic;imp.avatarSetup=UnityEditor.ModelImporterAvatarSetup.CreateFromThisModel;imp.optimizeGameObjects=false;imp.isReadable=true;imp.importAnimation=true;imp.animationCompression=UnityEditor.ModelImporterAnimationCompression.Off;
imp.materialImportMode=UnityEditor.ModelImporterMaterialImportMode.ImportStandard;
imp.AddRemap(new UnityEditor.AssetImporter.SourceAssetIdentifier(typeof(UnityEngine.Material),"Passenger_Casual"),mat);
var clips=imp.defaultClipAnimations;
foreach(var c in clips){c.name=c.name.Split('|').Last();c.loopTime=c.name!="Sit";c.loopPose=false;c.keepOriginalPositionXZ=true;c.keepOriginalPositionY=true;c.keepOriginalOrientation=true;c.lockRootRotation=true;c.lockRootPositionXZ=true;c.lockRootHeightY=true;}
imp.clipAnimations=clips;imp.SaveAndReimport();
var controllerPath=folder+"Passenger_Review.controller";
var controller=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.Animations.AnimatorController>(controllerPath);
if(controller==null){controller=UnityEditor.Animations.AnimatorController.CreateAnimatorControllerAtPath(controllerPath);foreach(var name in new[]{"Idle","Walk","Sit"}){var clip=UnityEditor.AssetDatabase.LoadAllAssetsAtPath(modelPath).OfType<UnityEngine.AnimationClip>().First(c=>c.name==name);controller.AddMotion(clip);}}
var sceneType=typeof(UnityEditor.SceneManagement.EditorSceneManager);var flags=System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Static;
var set=sceneType.GetMethod("SetTargetSceneForNewGameObjects",flags,null,new[]{typeof(UnityEngine.SceneManagement.Scene)},null);var clear=sceneType.GetMethod("ClearTargetSceneForNewGameObjects",flags);var get=sceneType.GetMethod("GetTargetSceneForNewGameObjects",flags);
var old=(UnityEngine.SceneManagement.Scene)get.Invoke(null,null);var staging=UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
try{
 set.Invoke(null,new object[]{staging});
 var root=new UnityEngine.GameObject("CHR_Casual_01");var model=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(modelPath);
 var visual=(UnityEngine.GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(model,staging);visual.name="Visual";visual.transform.SetParent(root.transform,false);
 foreach(var renderer in visual.GetComponentsInChildren<UnityEngine.SkinnedMeshRenderer>())renderer.sharedMaterials=new[]{mat};
 var animator=visual.GetComponent<UnityEngine.Animator>();if(animator==null)animator=visual.AddComponent<UnityEngine.Animator>();animator.runtimeAnimatorController=controller;animator.applyRootMotion=false;animator.cullingMode=UnityEngine.AnimatorCullingMode.AlwaysAnimate;
 UnityEditor.PrefabUtility.SaveAsPrefabAsset(root,folder+"CHR_Casual_01.prefab");UnityEngine.Object.DestroyImmediate(root);
}finally{if(old.IsValid())set.Invoke(null,new object[]{old});else clear.Invoke(null,null);UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(staging);}
UnityEditor.AssetDatabase.SaveAssets();
var active=UnityEngine.SceneManagement.SceneManager.GetActiveScene();
return new{prefab=folder+"CHR_Casual_01.prefab",scene=active.path,dirty=active.isDirty,clips=clips.Select(c=>new{c.name,c.loopTime}).ToArray()};
