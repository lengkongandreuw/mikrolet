// Physical driving on the main map: Chrome keyboard input + read-only telemetry.
// No runtime teleport, injected controller or economy mutation is used.
const fs = require('node:fs');
const path = require('node:path');
const { spawn } = require('node:child_process');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '..');
const characterTest = process.env.MIKROLET_CHARACTER_TEST === '1';
const worldCompletionTest = process.env.MIKROLET_WORLD_COMPLETION_TEST === '1';
const remainingAssetsTest = process.env.MIKROLET_REMAINING_ASSETS_TEST === '1';
const expectedMapId = worldCompletionTest ? 'MasterMap-v3' : process.env.MIKROLET_EXPECTED_MAP_ID ||
  (fs.existsSync(path.join(root, 'Assets/_Mikrolet/Art/Environment/WorldCompletion/WorldCompletion.json')) ? 'MasterMap-v3' : 'MasterMap-v2');
const out = remainingAssetsTest ? path.join(root, 'Documentation/RemainingAssets/Browser') : worldCompletionTest ? path.join(root, 'Documentation/MasterMap-v3/Browser') : characterTest ? path.join(root, 'Documentation/Passengers-Gameplay') : path.join(root, 'Documentation');
fs.mkdirSync(out, { recursive: true });
const layout = JSON.parse(fs.readFileSync(path.join(root, 'Documentation/MasterMap-v2/layout.json')));
const economy = JSON.parse(fs.readFileSync(path.join(root, 'Assets/_Mikrolet/Resources/MikroletEconomy.json')));
const roundHalfEven = v => { const f = Math.floor(v), d = v - f; return d > .5 ? f + 1 : d < .5 ? f : (f % 2 === 0 ? f : f + 1); };
// Independent copy of the PRD formula, used to check the fares the game locks at boarding.
function expectedFare(zones, pickup, destination, condition = 80, comfort = 0) {
  const a = zones.find(z => z.id === pickup), b = zones.find(z => z.id === destination);
  const meters = Math.hypot(a.x - b.x, a.z - b.z), d = economy.distance;
  const factor = meters <= d.nearMaxMeters ? d.near : meters >= d.farMinMeters ? d.far : d.medium;
  const category = economy.stops.find(s => s.stop === destination).category;
  const base = economy.categories.find(c => c.id === category).baseFare;
  return Math.max(100, roundHalfEven(base * factor * (.75 + condition / 400) * (1 + Math.min(comfort, economy.maxComfortBonus)) / 100) * 100);
}
const hudOut = worldCompletionTest ? path.join(out, 'HUD') : path.join(root, 'Documentation/Phase4-HUD');
fs.mkdirSync(hudOut, { recursive: true });
const SAVE_KEY = 'mikrolet.save.v1';
const wait = ms => new Promise(r => setTimeout(r, ms));
const browser = spawn('C:/Program Files/Google/Chrome/Application/chrome.exe', [
  '--headless=new', '--remote-debugging-port=9237', '--user-data-dir=' + path.join(root, 'Logs/chrome-main-map-profile'),
  '--no-first-run', '--no-default-browser-check', '--window-size=1440,1000',
  '--disable-background-timer-throttling', '--disable-renderer-backgrounding', 'about:blank'
], { windowsHide: true, stdio: 'ignore' });
let socket, call, evaluate;
const pressed = new Set();
const errors = [], journeys = [], checkpoints = [], fps = [];
const checks = {};
const dist = (a,b) => Math.hypot(a[0]-b[0],a[1]-b[1]);
const sub = (a,b) => [a[0]-b[0],a[1]-b[1]];
const cross = (a,b) => a[0]*b[1]-a[1]*b[0];
function project(p,a,b) {
  const d=sub(b,a), l=d[0]*d[0]+d[1]*d[1];
  const t=Math.max(0,Math.min(1,((p[0]-a[0])*d[0]+(p[1]-a[1])*d[1])/l));
  const q=[a[0]+d[0]*t,a[1]+d[1]*t];
  return { t, q, distance:dist(p,q) };
}
const segments=[];
for (const r of layout.roads) {
  const p=r.points.map(v=>[-v[0],-v[1]]);
  for(let i=0;i<p.length-1;i++)segments.push([p[i],p[i+1]]);
  if(r.closed)segments.push([p.at(-1),p[0]]);
}
function route(start,end) {
  const splits=segments.map(()=>[0,1]);
  for(let i=0;i<segments.length;i++) {
    const [a,b]=segments[i],r=sub(b,a);
    for(let j=i+1;j<segments.length;j++) {
      const [c,d]=segments[j],s=sub(d,c),den=cross(r,s);
      if(Math.abs(den)>1e-8) {
        const ca=sub(c,a),t=cross(ca,s)/den,u=cross(ca,r)/den;
        if(t>=-1e-7&&t<=1+1e-7&&u>=-1e-7&&u<=1+1e-7) {
          splits[i].push(Math.max(0,Math.min(1,t)));splits[j].push(Math.max(0,Math.min(1,u)));
        }
      } else {
        for(const p of [c,d]){const x=project(p,a,b);if(x.distance<.001)splits[i].push(x.t);}
        for(const p of [a,b]){const x=project(p,c,d);if(x.distance<.001)splits[j].push(x.t);}
      }
    }
  }
  const nearest=p=>segments.map(([a,b],i)=>({...project(p,a,b),i})).sort((a,b)=>a.distance-b.distance)[0];
  const first=nearest(start),last=nearest(end);
  splits[first.i].push(first.t);splits[last.i].push(last.t);
  const graph=new Map(),points=new Map();
  const key=p=>p.map(v=>Math.round(v*1000)/1000).join(',');
  function edge(a,b) {
    const ka=key(a),kb=key(b);if(ka===kb)return;
    points.set(ka,a);points.set(kb,b);
    if(!graph.has(ka))graph.set(ka,new Map());if(!graph.has(kb))graph.set(kb,new Map());
    graph.get(ka).set(kb,dist(a,b));graph.get(kb).set(ka,dist(a,b));
  }
  segments.forEach(([a,b],i)=>{
    const ts=[...new Set(splits[i].map(t=>Math.round(t*1e8)/1e8))].sort((a,b)=>a-b);
    for(let j=0;j<ts.length-1;j++)edge([a[0]+(b[0]-a[0])*ts[j],a[1]+(b[1]-a[1])*ts[j]],
      [a[0]+(b[0]-a[0])*ts[j+1],a[1]+(b[1]-a[1])*ts[j+1]]);
  });
  // Split parameters are quantized before edges are built. At half-millimetre
  // boundaries the unquantized projection may round to a neighbouring key.
  const anchor=q=>{
    const exact=key(q);if(points.has(exact))return exact;
    const nearest=[...points].sort((a,b)=>dist(a[1],q)-dist(b[1],q))[0];
    assert(nearest&&dist(nearest[1],q)<.002,'Projected route anchor must remain within 2 mm');
    return nearest[0];
  };
  const begin=anchor(first.q),finish=anchor(last.q),cost=new Map([[begin,0]]),prev=new Map(),seen=new Set();
  while(true) {
    let next=null,best=Infinity;
    for(const [node,value] of cost)if(!seen.has(node)&&value<best){next=node;best=value;}
    assert(next,'Disconnected route graph');if(next===finish)break;seen.add(next);
    for(const [n,w] of graph.get(next))if(best+w<(cost.get(n)??Infinity)){cost.set(n,best+w);prev.set(n,next);}
  }
  const nodes=[finish];while(nodes[0]!==begin)nodes.unshift(prev.get(nodes[0]));
  const pathPoints=[start,...nodes.map(n=>points.get(n)),end];
  return pathPoints.filter((p,i)=>!i||dist(p,pathPoints[i-1])>.15);
}

async function main() {
  let target;
  for(let i=0;i<60;i++) {
    try { const list=await(await fetch('http://127.0.0.1:9237/json')).json();target=list.find(t=>t.type==='page');if(target)break; }
    catch{} await wait(500);
  }
  assert(target,'Headless Chrome did not start');
  socket=new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve,reject)=>{socket.onopen=resolve;socket.onerror=reject;});
  let id=0;const pending=new Map();
  socket.onmessage=e=>{
    const m=JSON.parse(e.data);
    if(m.id){const p=pending.get(m.id);pending.delete(m.id);if(p)m.error?p.reject(new Error(JSON.stringify(m.error))):p.resolve(m.result);}
    if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails);
    if(m.method==='Runtime.consoleAPICalled'&&m.params.type==='error')errors.push(m.params.args.map(a=>a.value||a.description).join(' '));
  };
  call=(method,params={})=>new Promise((resolve,reject)=>{const n=++id;pending.set(n,{resolve,reject});socket.send(JSON.stringify({id:n,method,params}));});
  evaluate=async expression=>{const r=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw new Error(JSON.stringify(r.exceptionDetails));return r.result.value;};
  const state=()=>evaluate('window.mikroletPhaseOne || null');
  const keyboard=async(key,down)=>{
    if(pressed.has(key)===down)return;
    const named={Enter:['Enter',13],Escape:['Escape',27]};
    const code=named[key]?named[key][0]:key===' '?'Space':key>='0'&&key<='9'?'Digit'+key:'Key'+key.toUpperCase();
    const vk=named[key]?named[key][1]:key===' '?32:key.toUpperCase().charCodeAt(0);
    await call('Input.dispatchKeyEvent',{type:down?'keyDown':'keyUp',key,code,windowsVirtualKeyCode:vk,nativeVirtualKeyCode:vk});
    down?pressed.add(key):pressed.delete(key);
  };
  const keys=async list=>{for(const key of ['w','a','s','d',' '])await keyboard(key,list.includes(key));};
  const press=async(key,settle=180)=>{await keyboard(key,true);await wait(60);await keyboard(key,false);await wait(settle);};
  const until=async(predicate,label,timeout=20000)=>{
    const start=Date.now();while(Date.now()-start<timeout){const s=await state();if(s&&predicate(s))return s;await wait(100);}
    throw new Error('Timeout '+label+': '+JSON.stringify(await state()));
  };
  const stop=async()=>{await keys([' ']);await until(s=>Math.abs(s.speed)<.02,'handbrake');await keys([]);await wait(160);};
  await call('Page.enable');await call('Runtime.enable');await call('Network.enable');
  await call('Emulation.setDeviceMetricsOverride',{width:characterTest?1280:1440,height:characterTest?720:1000,deviceScaleFactor:1,mobile:false});
  const version=await call('Browser.getVersion');const startTime=Date.now();
  await call('Page.navigate',{url:require('./preview-config.cjs').URL});
  const first=await until(s=>s.mapId===expectedMapId&&s.scene==='MasterMap','main map loaded',180000);
  const loadMs=Date.now()-startTime;
  // Start from empty browser storage so the run is repeatable.
  await evaluate('localStorage.clear()');await call('Page.reload',{ignoreCache:false});
  const initial=await until(s=>s.sessionId!==first.sessionId&&s.mapId===expectedMapId,'clean session',120000);
  assert.equal(initial.saveStatus,'New');assert.equal(initial.garages.length,2);assert.equal(initial.paintId,'paint-stock');
  assert.equal(initial.zoneCount,13);assert.equal(initial.vehicleAssetId,'VEH-01');assert.equal(initial.balance,10000);
  assert.equal(initial.passengers.length,21);assert(Math.abs(initial.x-103)<.1&&Math.abs(initial.z-10)<.1);
  checks.mainSceneAnd13Bays=true;
  if(characterTest){
    assert.equal(initial.passengerVisualVersion,'characters-v1');
    assert.equal(new Set(initial.passengers.map(p=>p.archetype)).size,4);
    assert(initial.passengers.every(p=>p.animation==='Idle'&&p.visible&&Math.abs(p.scaleY-1)<.001));
    assert(initial.passengers.every(p=>p.visualY>-.05&&p.visualY<.3),'all waiting roots must stand on the ground');
    checks.charactersReplaceAll21Capsules=true;
  }
  await evaluate('document.querySelector("canvas").focus()');
  await call('Input.dispatchMouseEvent',{type:'mousePressed',x:720,y:500,button:'left',clickCount:1});
  await call('Input.dispatchMouseEvent',{type:'mouseReleased',x:720,y:500,button:'left',clickCount:1});
  await press('1');await press('2');
  assert.equal((await state()).wheelId,'wheel-stock');assert.equal((await state()).frontBumperId,'bumper-stock');checks.noFreePartsOutsideGarage=true;
  await keyboard('w',true);await wait(600);await stop();
  const moved=await state();assert(dist([initial.x,initial.z],[moved.x,moved.z])>.3,'Vehicle must move beyond the legacy ±37m bounds');
  checks.drivingBeyondLegacyBounds=true;

  // ---------- Phase 4A: HUD, minimap and city map, checked against positions computed here ----------
  const snap=async name=>{const shot=await call('Page.captureScreenshot',{format:'png'});fs.writeFileSync(path.join(hudOut,name),Buffer.from(shot.data,'base64'));};
  // Telemetry cannot see a HUD that the page itself cuts off, so the canvas must fill the window exactly.
  async function checkPage(width,height) {
    const box=await evaluate(`(()=>{const r=document.querySelector('#unity-canvas').getBoundingClientRect(),d=document.documentElement;return {x:r.x,y:r.y,w:r.width,h:r.height,iw:innerWidth,ih:innerHeight,cw:d.clientWidth,ch:d.clientHeight};})()`);
    assert.deepEqual(box,{x:0,y:0,w:width,h:height,iw:width,ih:height,cw:width,ch:height},'the game fills the window without scrollbars');
  }
  const hudSettled=async()=>{await wait(350);return state();};
  // Camera offset (12, 19, -20) looking 3 m ahead of the van gives the minimap's fixed turn.
  const yaw=Math.atan2(-12,23);
  function checkHud(s) {
    assert(s.hud.visible&&!s.hud.mapOpen,'driving HUD is shown');
    assert.equal(s.hud.balance,'Rp'+s.balance.toLocaleString('en-US'));assert.equal(s.hud.seats,s.occupied+'/8');
    assert.equal(s.hud.fuel,s.fuel+'%');assert.equal(s.hud.condition,s.condition+'%');
    assert.equal(s.hud.speed,Math.round(Math.abs(s.speed)*3.6)+' km/h');
    const due=new Set(s.passengers.filter(p=>p.state==='Onboard'||p.state==='Boarding').map(p=>p.destination));
    assert.deepEqual([...s.hud.destinations].sort(),[...due].sort(),'destination panel lists exactly the passengers on board');
    const places=[...s.zones.map(z=>({...z,id:'stop:'+z.id})),...s.garages,{id:'fuel',x:164,z:122},{id:'recovery',x:58,z:10}];
    assert.equal(s.hud.minimap.length,places.length);
    const reach=s.hud.minimapRadiusMetres*.94;
    for(const place of places){
      const m=s.hud.minimap.find(v=>v.id===place.id);assert(m,'minimap marker '+place.id);
      const target=due.has(place.id.replace('stop:',''))&&place.id.startsWith('stop:');
      assert.equal(m.kind==='destination',target,'destination icon for '+place.id);
      const dx=place.x-s.x,dz=place.z-s.z,far=Math.hypot(dx,dz)>reach;
      assert.equal(m.rim,far,'rim state of '+place.id);assert.equal(m.visible,!far||target,'visibility of '+place.id);
      if(!m.visible)continue;
      let x=dx*Math.cos(yaw)-dz*Math.sin(yaw),y=dx*Math.sin(yaw)+dz*Math.cos(yaw);
      if(far){const k=reach/Math.hypot(x,y);x*=k;y*=k;}
      assert(Math.hypot(m.x-x,m.y-y)<1,`minimap position of ${place.id}: ${m.x},${m.y} expected ${x},${y}`);
    }
    return places;
  }
  async function checkCityMap(name) {
    const before=await hudSettled();const places=checkHud(before);
    await press('m',350);let s=await state();assert(s.hud.mapOpen&&!s.hud.visible,'M opens the city map');
    for(const place of places){
      const m=s.hud.bigmap.find(v=>v.id===place.id);
      assert(m.visible&&Math.abs(m.x-(place.x+200)/400)<.002&&Math.abs(m.y-(place.z+200)/400)<.002,'city map position of '+place.id);
    }
    await snap(name);
    await keyboard('w',true);await wait(500);await keyboard('w',false);s=await state();
    assert(dist([before.x,before.z],[s.x,s.z])<.05,'van stands still while the city map is open');
    await press('e',200);await press('g',200);s=await state();
    assert.equal(s.occupied,before.occupied);assert.equal(s.garageOpen,false,'game keys are ignored on the city map');
    await press('Escape',350);s=await state();
    assert(!s.hud.mapOpen&&!s.paused&&s.hud.visible,'Esc closes the city map without pausing');
    await press('m',250);await press('m',350);s=await state();assert(!s.hud.mapOpen&&!s.paused,'M also closes the city map');
  }

  async function driveTo(id) {
    let s=await state();const zone=s.zones.find(z=>z.id===id)||s.garages.find(g=>g.id===id);assert(zone,id);
    const arrived=v=>v.zone===id||v.nearGarage===id;
    const end=[zone.x,zone.z],p=route([s.x,s.z],end);let segment=0;
    const begun=Date.now(),beforeCollisions=s.collisionStops;
    console.log('DRIVE',id,'waypoints',p.length,'from',s.x.toFixed(1),s.z.toFixed(1));
    while(Date.now()-begun<180000) {
      s=await state();const here=[s.x,s.z],distance=dist(here,end);fps.push(s.fps);
      if(distance<2.8&&Math.abs(s.speed)<6){await stop();s=await state();if(arrived(s)){checkpoints.push({id,x:s.x,z:s.z,seconds:(Date.now()-begun)/1000,collisionStops:s.collisionStops-beforeCollisions});return s;}}
      let best={distance:Infinity};
      for(let i=Math.max(0,segment-1);i<Math.min(p.length-1,segment+7);i++){
        const q=project(here,p[i],p[i+1]);if(q.distance<best.distance)best={...q,index:i};
      }
      if(best.index>=segment)segment=best.index;
      let target=best.q,remaining=Math.max(4,Math.min(9,Math.abs(s.speed)*.7+3));
      for(let i=segment;i<p.length-1;i++){
        const a=i===segment?best.q:p[i],b=p[i+1],length=dist(a,b);
        if(length>=remaining){target=[a[0]+(b[0]-a[0])*remaining/length,a[1]+(b[1]-a[1])*remaining/length];break;}
        remaining-=length;target=b;
      }
      const heading=Math.atan2(target[0]-here[0],target[1]-here[1])*180/Math.PI;
      const error=((heading-s.heading+540)%360)-180;
      const desired=distance<9?3.5:Math.abs(error)>65?3:Math.abs(error)>25?4.5:8;
      const control=[];
      if(s.speed>desired+.7)control.push(' ');else if(s.speed<desired-.25)control.push('w');
      if(error>4)control.push('d');else if(error< -4)control.push('a');
      await keys(control);await wait(95);
      if(s.collisionStops>beforeCollisions+25)throw new Error('Route blocked near '+id+': '+JSON.stringify(s));
    }
    throw new Error('Driving timeout '+id+': '+JSON.stringify(await state()));
  }

  await checkPage(characterTest?1280:1440,characterTest?720:1000);checkHud(await hudSettled());checks.hudShowsRealState=true;
  await checkCityMap('city-map-empty.png');checks.cityMapPositionsAndInput=true;
  await driveTo('terminal');
  assert.equal((await hudSettled()).hud.prompt,'[E] Pick up / drop off');await snap('hud-at-stop.png');checks.promptAtStop=true;
  await keys(['w']);await until(s=>s.speed*3.6>3.5,'moving pickup speed gate');await press('e');await stop();
  assert.equal((await state()).occupied,0);checks.movingPickupRejected=true;
  if((await state()).zone!=='terminal')await driveTo('terminal');
  for(let i=0;i<8;i++){
    await press('e',550);assert.equal((await state()).occupied,i+1);
    if(characterTest&&i===0){
      const walking=await until(s=>s.passengers.some(p=>p.state==='Boarding'&&p.animation==='Walk'&&p.visible),'walking to door');
      const shot=await call('Page.captureScreenshot',{format:'png'});fs.writeFileSync(path.join(out,'boarding.png'),Buffer.from(shot.data,'base64'));
      await press('p');const frozen=await state();await wait(400);const still=await state();
      const first=frozen.passengers.find(p=>p.state==='Boarding');const next=still.passengers.find(p=>p.id===first.id);
      assert(dist([first.visualX,first.visualZ],[next.visualX,next.visualZ])<.03,'pause must freeze the pedestrian');
      await press('p');checks.walkingPausesWithGame=true;
      const held=await state();await keys(['w']);await wait(400);await keys([]);
      assert(dist([held.x,held.z],[(await state()).x,(await state()).z])<.03,'van must wait for passengers');
      checks.vehicleHeldDuringTransfer=true;checks.boardingUsesWalk=true;
    }
  }
  await press('e',250);assert.equal((await state()).occupied,8);checks.capacity=true;
  if(characterTest){
    const seated=await until(s=>s.passengers.filter(p=>p.state==='Onboard').length===8,'all eight seated',60000);
    assert(seated.passengers.filter(p=>p.state==='Onboard').every(p=>p.animation==='Sit'&&Math.abs(p.localY-.76)<.015&&Math.abs(Math.abs(p.localX)-.34)<.015&&Math.abs(p.scaleY-1)<.001));
    checks.eightCharactersSitInCabin=true;
    const shot=await call('Page.captureScreenshot',{format:'png'});fs.writeFileSync(path.join(out,'onboard.png'),Buffer.from(shot.data,'base64'));
  }
  const fareCheck=s=>{for(const t of s.passengers.filter(t=>t.state==='Onboard'||t.state==='Boarding'))
    assert.equal(t.fare,expectedFare(s.zones,t.pickup,t.destination),'fare for '+t.id);};
  fareCheck(await state());checks.faresFollowConfigFormula=true;
  checkHud(await hudSettled());await checkCityMap('city-map-destination.png');await snap('hud-destination.png');checks.destinationOnBothMaps=true;
  await press('p');const paused=await state();assert.equal((await hudSettled()).hud.pausedShown,true);await snap('hud-paused.png');
  await press('m',250);assert.equal((await state()).hud.mapOpen,false,'no map while paused');await keys(['w']);await wait(400);await keys([]);
  assert.equal((await state()).paused,true);assert(dist([paused.x,paused.z],[(await state()).x,(await state()).z])<.05);await press('p');checks.pause=true;

  const lockedFares=new Map();
  async function deliver(destination,completed) {
    await until(s=>!s.passengers.some(p=>p.state==='Boarding'),'boarding finished before departure',60000);
    const boarded=await state();boarded.passengers.filter(t=>t.state==='Onboard').forEach(t=>lockedFares.set(t.id,t.fare));
    await driveTo(destination);const before=await state();
    const due=before.passengers.filter(t=>t.state==='Onboard'&&t.destination===destination);
    for(const t of due)assert.equal(t.fare,lockedFares.get(t.id),'fare stays locked until drop-off: '+t.id);
    await press('e',700);const after=await state();
    assert.equal(after.balance,before.balance+due.reduce((sum,t)=>sum+t.fare,0));assert.equal(after.completed,completed);
    journeys.push({pickup:before.passengers.find(t=>t.state==='Onboard')?.pickup,destination,earned:after.balance-before.balance,balance:after.balance,receipts:after.receipts});
    if(characterTest){
      assert(after.passengers.some(p=>p.state==='Exiting'),'drop-off must have a visible exit sequence');
      await press('e',120);assert.equal((await state()).balance,after.balance,'repeat E during exit must not pay twice');
      checks.repeatedExitPaysOnce=true;
      const shot=await call('Page.captureScreenshot',{format:'png'});fs.writeFileSync(path.join(out,'dropoff-'+destination+'.png'),Buffer.from(shot.data,'base64'));
    }
    await until(s=>!s.passengers.some(p=>p.state==='Exiting'),'passengers clear door',60000);
  }
  await deliver('school',8);const afterSchool=(await state()).balance;
  await press('e',650);assert.equal((await state()).occupied,1);fareCheck(await state());
  await press('e',150);assert.equal((await state()).balance,afterSchool);checks.repeatedInteraction=true;
  await deliver('market',9);
  await press('e',650);assert.equal((await state()).occupied,1);fareCheck(await state());
  await deliver('terminal',10);checks.faresLockedAtBoarding=true;
  let final=await state();assert.equal(new Set(final.receipts.map(r=>r.tripId)).size,10);checks.threeJourneysAndUniquePayouts=true;
  assert(final.saveWrites>=3&&final.lastSaveOk,'drop-offs must save');assert.equal(final.completedTotal,10);checks.savesOnDropOff=true;
  const earned=final.balance;
  await press('r',1000);final=await state();assert(dist([final.x,final.z],[58,10])<.2);assert.equal(final.balance,earned);assert.equal(final.completed,10);checks.recoveryPreservesEconomy=true;
  const screenshot=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
  fs.writeFileSync(path.join(out,'main-map-browser.png'),Buffer.from(screenshot.data,'base64'));

  // Garage: preview is free, a purchase charges once, unaffordable items are refused, previews revert on exit.
  await driveTo('private-garage');
  assert.equal((await hudSettled()).hud.prompt,'[G] Open garage');
  await press('g',400);let g=await state();assert.equal(g.garageOpen,true);assert.equal(g.garageSlot,'paint');
  const beforeGarage=g.balance;const parked=[g.x,g.z];
  await keyboard('w',true);await wait(500);await keyboard('w',false);
  g=await state();assert(dist(parked,[g.x,g.z])<.05,'vehicle must not drive while the garage is open');
  await press('s',300);g=await state();
  assert.equal(g.garageSelection,'paint-mint');assert.equal(g.paintId,'paint-mint');assert.equal(g.balance,beforeGarage);checks.garagePreviewIsFree=true;
  await press('Enter',400);g=await state();
  const mint=economy.items.find(i=>i.id==='paint-mint').price;
  assert.equal(g.balance,beforeGarage-mint);assert(g.owned.includes('paint-mint'));
  await press('Enter',300);await press('Enter',300);assert.equal((await state()).balance,beforeGarage-mint);checks.garagePurchaseChargesOnce=true;
  const garageShot=await call('Page.captureScreenshot',{format:'png'});fs.writeFileSync(path.join(out,'phase3-garage.png'),Buffer.from(garageShot.data,'base64'));
  await press('e',300);await press('s',300);g=await state();assert.equal(g.garageSlot,'wheels');assert.equal(g.wheelId,'wheel-sport');
  const sport=economy.items.find(i=>i.id==='wheel-sport').price;assert(g.balance<sport,'test expects Kilat 5 to be unaffordable here');
  await press('Enter',400);g=await state();assert.equal(g.balance,beforeGarage-mint);assert(!g.owned.includes('wheel-sport'));
  assert.match(g.garageMessage,/Not enough money/);checks.garageRefusesUnaffordable=true;
  const wheelShot=await call('Page.captureScreenshot',{format:'png'});fs.writeFileSync(path.join(out,'phase3-garage-wheels.png'),Buffer.from(wheelShot.data,'base64'));
  await press('Escape',500);g=await state();
  assert((await hudSettled()).hud.visible,'HUD returns after the garage');
  assert.equal(g.garageOpen,false);assert.equal(g.wheelId,'wheel-stock');assert.equal(g.paintId,'paint-mint');checks.garageExitRevertsPreview=true;
  await keyboard('w',true);await wait(500);await stop();assert(dist(parked,[(await state()).x,(await state()).z])>.2,'driving resumes after the garage');
  final=await state();
  await call('Emulation.setDeviceMetricsOverride',{width:1024,height:768,deviceScaleFactor:1,mobile:false});await wait(700);await checkPage(1024,768);
  assert.equal((await state()).mapId,expectedMapId);checkHud(await hudSettled());await snap('hud-1024x768.png');
  await press('m',350);await snap('city-map-1024x768.png');await press('m',350);checks.resize=true;
  const reloadInto=async label=>{const id=(await state()).sessionId;await call('Page.reload',{ignoreCache:false});
    return until(s=>s.sessionId!==id&&s.mapId===expectedMapId,label,120000);};
  const fresh=await reloadInto('reloaded session');
  assert.equal(fresh.saveStatus,'Loaded');assert.equal(fresh.balance,final.balance);assert.equal(fresh.paintId,'paint-mint');
  assert(fresh.owned.includes('paint-mint'));assert.equal(fresh.completedTotal,10);assert.equal(fresh.completed,0);assert.equal(fresh.zoneCount,13);
  checks.saveSurvivesReload=true;checks.reload=true;

  // Damaged save: the game offers recovery instead of crashing.
  await evaluate(`localStorage.setItem('${SAVE_KEY}','{broken save')`);
  let broken=await reloadInto('corrupt save session');broken=await until(s=>s.recoveryPrompt,'recovery prompt');
  assert.equal(broken.saveStatus,'Corrupt');
  const promptShot=await call('Page.captureScreenshot',{format:'png'});fs.writeFileSync(path.join(out,'phase3-recovery.png'),Buffer.from(promptShot.data,'base64'));
  await evaluate('document.querySelector("canvas").focus()');
  await press('b',500);const restored=await until(s=>!s.recoveryPrompt,'restore backup');
  assert.equal(restored.saveStatus,'Restored');assert.equal(restored.balance,final.balance);assert.equal(restored.paintId,'paint-mint');checks.corruptSaveRestoresBackup=true;
  await evaluate(`localStorage.setItem('${SAVE_KEY}','not even json')`);
  await reloadInto('second corrupt session');await until(s=>s.recoveryPrompt,'second recovery prompt');
  await evaluate('document.querySelector("canvas").focus()');
  await press('n',500);const reset=await until(s=>!s.recoveryPrompt,'new game');
  assert.equal(reset.saveStatus,'Reset');assert.equal(reset.balance,economy.startBalance);assert.equal(reset.paintId,'paint-stock');checks.corruptSaveNewGameOption=true;
  await evaluate('localStorage.clear()');
  assert.equal(errors.length,0,'Browser runtime errors: '+JSON.stringify(errors));
  const sorted=fps.filter(Number.isFinite).sort((a,b)=>a-b);
  if(characterTest){assert(sorted[Math.floor(sorted.length*.1)]>=30,`1280x720 driving FPS p10 must reach 30 (p10 ${sorted[Math.floor(sorted.length*.1)].toFixed(1)}, median ${sorted[Math.floor(sorted.length*.5)].toFixed(1)}, ${sorted.length} samples)`);checks.characterPerformance30Fps=true;}
  const report={result:'passed',viewport:characterTest?'1280x720 (resize also tested at 1024x768)':'1440x1000',mode:'Chrome headless, real keyboard input, graph-routed physical driving; telemetry read only',
    browser:version.product,loadMs,checks,checkpoints,journeys,final,
    fps:{samples:sorted.length,p10:sorted[Math.floor(sorted.length*.1)],median:sorted[Math.floor(sorted.length*.5)]},errors};
  fs.writeFileSync(path.join(out,'main-map-browser-test.json'),JSON.stringify(report,null,2));
  console.log('MAIN_MAP_BROWSER_TEST_PASSED',JSON.stringify({loadMs,checks,fps:report.fps}));
}
main().catch(async error=>{
  try{if(call){const shot=await call('Page.captureScreenshot',{format:'png'});fs.writeFileSync(path.join(out,'main-map-browser-failure.png'),Buffer.from(shot.data,'base64'));}}catch{}
  fs.writeFileSync(path.join(out,'main-map-browser-test.json'),JSON.stringify({result:'failed',error:error.stack,checks,checkpoints,journeys,errors},null,2));
  console.error(error);process.exitCode=1;
}).finally(()=>{if(socket)socket.close();browser.kill();});
