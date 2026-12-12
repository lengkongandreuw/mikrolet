// Execute in memory with Unity MCP. Samples actual imported skin every frame.
var folder="Assets/_Mikrolet/Art/Characters/";
var doc=System.IO.Path.Combine(System.IO.Directory.GetParent(UnityEngine.Application.dataPath).FullName,"Documentation/Phase4-Assets/Characters/Variants/__ASSET__");
var st=typeof(UnityEditor.SceneManagement.EditorSceneManager);var flags=System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Static;
var set=st.GetMethod("SetTargetSceneForNewGameObjects",flags,null,new[]{typeof(UnityEngine.SceneManagement.Scene)},null);var clear=st.GetMethod("ClearTargetSceneForNewGameObjects",flags);var get=st.GetMethod("GetTargetSceneForNewGameObjects",flags);
var old=(UnityEngine.SceneManagement.Scene)get.Invoke(null,null);var staging=UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
var report=new Newtonsoft.Json.Linq.JObject();
try{
 set.Invoke(null,new object[]{staging});
 var group=new UnityEngine.GameObject("Review Only");
 var prefab=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(folder+"__ASSET__.prefab");
 var character=(UnityEngine.GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(prefab,staging);character.transform.SetParent(group.transform,false);
 var visual=character.transform.Find("Visual").gameObject;var animator=visual.GetComponent<UnityEngine.Animator>();animator.enabled=false;
 var body=character.GetComponentsInChildren<UnityEngine.SkinnedMeshRenderer>().First(r=>r.name=="__ASSET___Body");
 var clips=UnityEditor.AssetDatabase.LoadAllAssetsAtPath(folder+"CHR_Casual_01.fbx").OfType<UnityEngine.AnimationClip>().Where(c=>!c.name.StartsWith("__preview__")).ToArray();
 var idle=clips.First(c=>c.name=="Idle");idle.SampleAnimation(visual,0);
 var baked=new UnityEngine.Mesh();body.BakeMesh(baked,true);
 var initial=baked.vertices;var sole=new System.Collections.Generic.Dictionary<string,int[]>();
 var weights=body.sharedMesh.boneWeights;
 foreach(var side in new[]{"L","R"}){
  var bi=System.Array.FindIndex(body.bones,t=>t.name=="Foot_"+side);
  sole[side]=Enumerable.Range(0,initial.Length).Where(i=>weights[i].boneIndex0==bi && weights[i].weight0>.99f && System.Math.Abs(body.transform.TransformPoint(initial[i]).y)<.0008f).ToArray();
  if(sole[side].Length==0)throw new System.Exception("No imported sole vertices "+side);
 }
 var detail=character.GetComponentsInChildren<UnityEngine.SkinnedMeshRenderer>().First(r=>r!=body);var detailMesh=new UnityEngine.Mesh();float maxError=0;float maxSwingLift=0;bool boundsCoverAll=true;var rows=new Newtonsoft.Json.Linq.JArray();
 foreach(var clip in clips){
  for(int frame=0;frame<=60;frame++){
   clip.SampleAnimation(visual,frame/30f);body.BakeMesh(baked,true);detail.BakeMesh(detailMesh,true);if(detailMesh.vertices.Any(v=>!detail.localBounds.Contains(v)))boundsCoverAll=false;var vertices=baked.vertices;if(vertices.Any(v=>!body.localBounds.Contains(v)))boundsCoverAll=false;
   foreach(var side in new[]{"L","R"}){
    float phase=(frame/60f+(side=="L"?0:.5f))%1;bool stance=clip.name!="Walk"||phase<.6f;
    var heights=sole[side].Select(i=>body.transform.TransformPoint(vertices[i]).y).ToArray();var err=heights.Max(v=>UnityEngine.Mathf.Abs(v));if(stance)maxError=UnityEngine.Mathf.Max(maxError,err);if(clip.name=="Walk"&&!stance)maxSwingLift=UnityEngine.Mathf.Max(maxSwingLift,heights.Average());
    rows.Add(Newtonsoft.Json.Linq.JObject.FromObject(new{clip=clip.name,frame=frame+1,side=side,stance=stance,soleMin=heights.Min(),soleMax=heights.Max()}));
   }
  }
 }
 UnityEngine.Object.DestroyImmediate(baked);UnityEngine.Object.DestroyImmediate(detailMesh);
 idle.SampleAnimation(visual,0);
 var renderers=character.GetComponentsInChildren<UnityEngine.SkinnedMeshRenderer>();
 var materials=renderers.SelectMany(r=>r.sharedMaterials).Distinct().ToArray();
 int tris=renderers.Sum(r=>r.sharedMesh.triangles.Length/3);
 var boneCount=body.bones.Length;
 var texture=(UnityEngine.Texture2D)materials[0].GetTexture("_BaseMap");
 var accepted=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(folder+"CHR_Casual_01.prefab");
 var shared=accepted.GetComponentInChildren<UnityEngine.Animator>();
 var acceptedBody=accepted.GetComponentsInChildren<UnityEngine.SkinnedMeshRenderer>().First(r=>r.name=="Passenger_Body");
 var acceptedVisual=accepted.transform.Find("Visual");
 bool pathsMatch=body.bones.All(b=>acceptedBody.bones.Any(a=>UnityEditor.AnimationUtility.CalculateTransformPath(a,acceptedVisual)==UnityEditor.AnimationUtility.CalculateTransformPath(b,visual.transform)));
 bool sharedAvatar=animator.avatar==shared.avatar;bool sharedController=animator.runtimeAnimatorController==shared.runtimeAnimatorController;
 var avatarValid=animator.avatar!=null&&animator.avatar.isValid&&sharedAvatar&&sharedController&&pathsMatch;
 var loops=clips.ToDictionary(c=>c.name,c=>UnityEditor.AnimationUtility.GetAnimationClipSettings(c).loopTime);
 var sourceScene=UnityEngine.SceneManagement.SceneManager.GetActiveScene();
 bool passed=boundsCoverAll&&maxSwingLift>.04&&maxSwingLift<.09&&tris<=3000&&boneCount<=25&&materials.Length==1&&texture.width==512&&texture.height==512&&maxError<=.01&&clips.Length==3&&clips.All(c=>System.Math.Abs(c.length-2)<.001)&&loops["Idle"]&&loops["Walk"]&&!loops["Sit"]&&avatarValid&&!sourceScene.isDirty;
 report=Newtonsoft.Json.Linq.JObject.FromObject(new{asset="__ASSET__",boundsCoverAllPoses=boundsCoverAll,sharedAvatar=sharedAvatar,sharedController=sharedController,skeletonPathsMatch=pathsMatch,maxWalkSwingLiftMetres=maxSwingLift,passed=passed,triangles=tris,bones=boneCount,materials=materials.Length,texture=new[]{texture.width,texture.height},avatarValid=avatarValid,maxStanceSoleErrorMetres=maxError,soleVertices=sole.ToDictionary(p=>p.Key,p=>p.Value.Length),clips=clips.Select(c=>new{c.name,c.length,c.frameRate,loop=loops[c.name]}).ToArray(),scene=sourceScene.path,sceneDirty=sourceScene.isDirty});
 System.IO.File.WriteAllText(System.IO.Path.Combine(doc,"unity-foot-frames.json"),rows.ToString());System.IO.File.WriteAllText(System.IO.Path.Combine(doc,"unity-validation.json"),report.ToString());
 // Actual player prefab is instantiated only in an isolated PreviewScene.
 var playerAsset=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>("Assets/_Mikrolet/Prefabs/Vehicles/Mikrolet_VEH01.prefab");
 var player=(UnityEngine.GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(playerAsset,staging);player.transform.SetParent(group.transform,false);
 foreach(var mb in player.GetComponentsInChildren<UnityEngine.MonoBehaviour>(true))UnityEngine.Object.DestroyImmediate(mb);
 player.transform.position=new UnityEngine.Vector3(-.70f,0,0);character.transform.position=new UnityEngine.Vector3(1.0f,0,.45f);
 var ground=UnityEngine.GameObject.CreatePrimitive(UnityEngine.PrimitiveType.Plane);ground.transform.SetParent(group.transform,false);ground.transform.localScale=new UnityEngine.Vector3(3,1,3);ground.transform.position=new UnityEngine.Vector3(0,-.006f,0);
 var groundMat=new UnityEngine.Material(UnityEngine.Shader.Find("Universal Render Pipeline/Lit"));groundMat.SetColor("_BaseColor",new UnityEngine.Color(.56f,.64f,.62f));groundMat.SetFloat("_Smoothness",0);ground.GetComponent<UnityEngine.Renderer>().sharedMaterial=groundMat;
 var preview=new UnityEditor.PreviewRenderUtility();preview.AddSingleGO(group);preview.camera.orthographic=true;preview.camera.orthographicSize=2.05f;preview.camera.nearClipPlane=.1f;preview.camera.farClipPlane=100;
 preview.camera.transform.position=new UnityEngine.Vector3(5,3.3f,7);preview.camera.transform.LookAt(new UnityEngine.Vector3(0,.70f,0));preview.camera.clearFlags=UnityEngine.CameraClearFlags.Color;preview.camera.backgroundColor=new UnityEngine.Color(.72f,.77f,.76f);preview.ambientColor=new UnityEngine.Color(.65f,.65f,.65f);
 preview.lights[0].intensity=1.2f;preview.lights[0].transform.rotation=UnityEngine.Quaternion.Euler(40,35,0);preview.lights[1].intensity=.6f;
 preview.BeginStaticPreview(new UnityEngine.Rect(0,0,1600,1000));preview.Render(true,false);var image=preview.EndStaticPreview();System.IO.File.WriteAllBytes(System.IO.Path.Combine(doc,"character-unity-comparison.png"),image.EncodeToPNG());UnityEngine.Object.DestroyImmediate(image);preview.Cleanup();UnityEngine.Object.DestroyImmediate(groundMat);
 if(!passed)throw new System.Exception(report.ToString());
}finally{if(old.IsValid())set.Invoke(null,new object[]{old});else clear.Invoke(null,null);UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(staging);}
return report;
