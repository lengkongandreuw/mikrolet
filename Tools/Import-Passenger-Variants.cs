// Unity MCP execute_code method body. Shared Avatar and controller; no scene edits.
var folder="Assets/_Mikrolet/Art/Characters/";
var names=new[]{"CHR_Student_01","CHR_Office_01","CHR_Market_01"};
var sharedAvatar=UnityEditor.AssetDatabase.LoadAllAssetsAtPath(folder+"CHR_Casual_01.fbx").OfType<UnityEngine.Avatar>().First();
var controller=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.Animations.AnimatorController>(folder+"Passenger_Review.controller");
if(controller==null||sharedAvatar==null)throw new System.Exception("Accepted passenger assets missing");
var st=typeof(UnityEditor.SceneManagement.EditorSceneManager);var flags=System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Static;
var set=st.GetMethod("SetTargetSceneForNewGameObjects",flags,null,new[]{typeof(UnityEngine.SceneManagement.Scene)},null);var clear=st.GetMethod("ClearTargetSceneForNewGameObjects",flags);var get=st.GetMethod("GetTargetSceneForNewGameObjects",flags);
var previous=(UnityEngine.SceneManagement.Scene)get.Invoke(null,null);
foreach(var name in names){
 var texPath=folder+name+"_512.png";var ti=(UnityEditor.TextureImporter)UnityEditor.AssetImporter.GetAtPath(texPath);
 ti.textureType=UnityEditor.TextureImporterType.Default;ti.sRGBTexture=true;ti.maxTextureSize=512;ti.npotScale=UnityEditor.TextureImporterNPOTScale.None;ti.textureCompression=UnityEditor.TextureImporterCompression.Uncompressed;ti.mipmapEnabled=true;ti.wrapMode=UnityEngine.TextureWrapMode.Clamp;ti.filterMode=UnityEngine.FilterMode.Bilinear;ti.SaveAndReimport();
 var matPath=folder+name+".mat";var mat=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Material>(matPath);
 if(mat==null){mat=new UnityEngine.Material(UnityEngine.Shader.Find("Universal Render Pipeline/Lit"));UnityEditor.AssetDatabase.CreateAsset(mat,matPath);}
 mat.SetTexture("_BaseMap",UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Texture2D>(texPath));mat.SetColor("_BaseColor",UnityEngine.Color.white);mat.SetFloat("_Smoothness",.10f);UnityEditor.EditorUtility.SetDirty(mat);
 var modelPath=folder+name+".fbx";var imp=(UnityEditor.ModelImporter)UnityEditor.AssetImporter.GetAtPath(modelPath);
 imp.animationType=UnityEditor.ModelImporterAnimationType.Generic;imp.avatarSetup=UnityEditor.ModelImporterAvatarSetup.CopyFromOther;imp.sourceAvatar=sharedAvatar;imp.importAnimation=false;imp.optimizeGameObjects=false;imp.isReadable=true;imp.materialImportMode=UnityEditor.ModelImporterMaterialImportMode.ImportStandard;
 imp.AddRemap(new UnityEditor.AssetImporter.SourceAssetIdentifier(typeof(UnityEngine.Material),name+"_Material"),mat);imp.SaveAndReimport();
 var staging=UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
 try{
  set.Invoke(null,new object[]{staging});var root=new UnityEngine.GameObject(name);
  var model=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(modelPath);var visual=(UnityEngine.GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(model,staging);visual.name="Visual";visual.transform.SetParent(root.transform,false);
  foreach(var r in visual.GetComponentsInChildren<UnityEngine.SkinnedMeshRenderer>())r.sharedMaterials=new[]{mat};
  var animator=visual.GetComponent<UnityEngine.Animator>();if(animator==null)animator=visual.AddComponent<UnityEngine.Animator>();animator.avatar=sharedAvatar;animator.runtimeAnimatorController=controller;animator.applyRootMotion=false;animator.cullingMode=UnityEngine.AnimatorCullingMode.AlwaysAnimate;
  // These FBXs reuse external clips, so compute their culling bounds over all
  // shared poses instead of relying on the static FBX import bounds.
  animator.enabled=false;var skinned=visual.GetComponentsInChildren<UnityEngine.SkinnedMeshRenderer>();
  var limits=skinned.ToDictionary(r=>r,r=>new UnityEngine.Bounds());var initialized=new System.Collections.Generic.HashSet<UnityEngine.SkinnedMeshRenderer>();var baked=new UnityEngine.Mesh();
  var sharedClips=UnityEditor.AssetDatabase.LoadAllAssetsAtPath(folder+"CHR_Casual_01.fbx").OfType<UnityEngine.AnimationClip>().Where(c=>!c.name.StartsWith("__preview__")).ToArray();
  foreach(var clip in sharedClips){for(int frame=0;frame<=60;frame++){clip.SampleAnimation(visual,frame/30f);foreach(var r in skinned){r.BakeMesh(baked,true);var b=limits[r];if(initialized.Contains(r))b.Encapsulate(baked.bounds);else{b=baked.bounds;initialized.Add(r);}limits[r]=b;}}}
  foreach(var r in skinned){var b=limits[r];b.Expand(.0004f);r.localBounds=b;}
  UnityEngine.Object.DestroyImmediate(baked);sharedClips.First(c=>c.name=="Idle").SampleAnimation(visual,0);animator.enabled=true;
  UnityEditor.PrefabUtility.SaveAsPrefabAsset(root,folder+name+".prefab");UnityEngine.Object.DestroyImmediate(root);
 }finally{if(previous.IsValid())set.Invoke(null,new object[]{previous});else clear.Invoke(null,null);UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(staging);}
}
UnityEditor.AssetDatabase.SaveAssets();
var scene=UnityEngine.SceneManagement.SceneManager.GetActiveScene();return new{prefabs=names,avatar=sharedAvatar.name,controller=controller.name,scene=scene.path,dirty=scene.isDirty};
