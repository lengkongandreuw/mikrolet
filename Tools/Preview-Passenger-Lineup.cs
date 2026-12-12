// Unity MCP execute_code body: actual prefab assets, temporary PreviewScene only.
var folder="Assets/_Mikrolet/Art/Characters/";
var st=typeof(UnityEditor.SceneManagement.EditorSceneManager);var flags=System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Static;
var set=st.GetMethod("SetTargetSceneForNewGameObjects",flags,null,new[]{typeof(UnityEngine.SceneManagement.Scene)},null);var clear=st.GetMethod("ClearTargetSceneForNewGameObjects",flags);var get=st.GetMethod("GetTargetSceneForNewGameObjects",flags);
var old=(UnityEngine.SceneManagement.Scene)get.Invoke(null,null);var scene=UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
try{
 set.Invoke(null,new object[]{scene});var group=new UnityEngine.GameObject("Passenger Lineup Review Only");
 var names=new[]{"CHR_Casual_01","CHR_Student_01","CHR_Office_01","CHR_Market_01"};
 var idle=UnityEditor.AssetDatabase.LoadAllAssetsAtPath(folder+"CHR_Casual_01.fbx").OfType<UnityEngine.AnimationClip>().First(c=>c.name=="Idle");
 for(int i=0;i<names.Length;i++){
  var asset=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(folder+names[i]+".prefab");var obj=(UnityEngine.GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(asset,scene);obj.transform.SetParent(group.transform,false);
  var visual=obj.transform.Find("Visual").gameObject;visual.GetComponent<UnityEngine.Animator>().enabled=false;idle.SampleAnimation(visual,0);obj.transform.position=new UnityEngine.Vector3((i-1.5f)*.88f,0,1.5f);
 }
 var playerAsset=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>("Assets/_Mikrolet/Prefabs/Vehicles/Mikrolet_VEH01.prefab");var player=(UnityEngine.GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(playerAsset,scene);player.transform.SetParent(group.transform,false);player.transform.position=new UnityEngine.Vector3(0,0,-1.1f);
 foreach(var mb in player.GetComponentsInChildren<UnityEngine.MonoBehaviour>(true))UnityEngine.Object.DestroyImmediate(mb);
 var ground=UnityEngine.GameObject.CreatePrimitive(UnityEngine.PrimitiveType.Plane);ground.transform.SetParent(group.transform,false);ground.transform.localScale=new UnityEngine.Vector3(3,1,3);ground.transform.position=new UnityEngine.Vector3(0,-.006f,0);
 var mat=new UnityEngine.Material(UnityEngine.Shader.Find("Universal Render Pipeline/Lit"));mat.SetColor("_BaseColor",new UnityEngine.Color(.56f,.64f,.62f));mat.SetFloat("_Smoothness",0);ground.GetComponent<UnityEngine.Renderer>().sharedMaterial=mat;
 var preview=new UnityEditor.PreviewRenderUtility();preview.AddSingleGO(group);preview.camera.orthographic=true;preview.camera.orthographicSize=2.05f;preview.camera.nearClipPlane=.1f;preview.camera.farClipPlane=100;
 preview.camera.transform.position=new UnityEngine.Vector3(3.5f,3.1f,8);preview.camera.transform.LookAt(new UnityEngine.Vector3(0,.80f,.3f));preview.camera.clearFlags=UnityEngine.CameraClearFlags.Color;preview.camera.backgroundColor=new UnityEngine.Color(.72f,.77f,.76f);preview.ambientColor=new UnityEngine.Color(.65f,.65f,.65f);
 preview.lights[0].intensity=1.2f;preview.lights[0].transform.rotation=UnityEngine.Quaternion.Euler(40,35,0);preview.lights[1].intensity=.6f;
 preview.BeginStaticPreview(new UnityEngine.Rect(0,0,1800,1000));preview.Render(true,false);var image=preview.EndStaticPreview();
 var path=System.IO.Path.Combine(System.IO.Directory.GetParent(UnityEngine.Application.dataPath).FullName,"Documentation/Phase4-Assets/Characters/Variants/lineup-unity.png");System.IO.File.WriteAllBytes(path,image.EncodeToPNG());UnityEngine.Object.DestroyImmediate(image);preview.Cleanup();UnityEngine.Object.DestroyImmediate(mat);
 return new{image=path};
}finally{if(old.IsValid())set.Invoke(null,new object[]{old});else clear.Invoke(null,null);UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(scene);}
