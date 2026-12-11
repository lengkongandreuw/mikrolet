const fs = require('node:fs');
const path = require('node:path');
const { spawn } = require('node:child_process');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '..');
const output = path.join(root, 'Documentation');
const testPhase = process.env.MIKROLET_TEST_PHASE || '1';
const artifactPrefix = 'phase' + testPhase;
fs.mkdirSync(output, { recursive: true });
const browser = spawn('C:/Program Files/Google/Chrome/Application/chrome.exe', [
  '--headless=new', '--remote-debugging-port=9224', '--user-data-dir=' + path.join(root, 'Logs/chrome-phase1-profile'),
  '--no-first-run', '--no-default-browser-check', '--window-size=1440,1000', 'about:blank'
], { windowsHide: true, stdio: 'ignore' });
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
let socket, call;
const errors = [], consoleErrors = [], networkFailures = [], journeys = [], checks = {};
const checkpoints = [];
async function main() {
  let targets;
  for (let i = 0; i < 40; i++) {
    try { targets = await (await fetch('http://127.0.0.1:9224/json', { signal: AbortSignal.timeout(1000) })).json(); break; }
    catch { await delay(500); }
  }
  assert(targets, 'Chrome did not start');
  socket = new WebSocket(targets.find(t => t.type === 'page').webSocketDebuggerUrl);
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject; });
  let nextId = 0;
  const pending = new Map();
  socket.onmessage = event => {
    const msg = JSON.parse(event.data);
    if (msg.id) {
      const p = pending.get(msg.id);
      pending.delete(msg.id);
      if (p) msg.error ? p.reject(new Error(JSON.stringify(msg.error))) : p.resolve(msg.result);
    }
    if (msg.method === 'Runtime.exceptionThrown') errors.push(msg.params.exceptionDetails);
    if (msg.method === 'Runtime.consoleAPICalled' && msg.params.type === 'error')
      consoleErrors.push(msg.params.args.map(a => a.value || a.description).join(' '));
    if (msg.method === 'Network.loadingFailed') networkFailures.push(msg.params);
  };
  call = (method, params = {}) => new Promise((resolve, reject) => {
    const id = ++nextId;
    pending.set(id, { resolve, reject });
    socket.send(JSON.stringify({ id, method, params }));
  });
  const evaluate = async expression => {
    const value = await call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (value.exceptionDetails) throw new Error(JSON.stringify(value.exceptionDetails));
    return value.result.value;
  };
  const state = () => evaluate('window.mikroletPhaseOne || null');
  const keyboard = async (key, down, repeat = false) => {
    const codes = { w: 'KeyW', a: 'KeyA', s: 'KeyS', d: 'KeyD', e: 'KeyE', r: 'KeyR', p: 'KeyP', ' ': 'Space', ArrowUp: 'ArrowUp', Escape: 'Escape', '1': 'Digit1', '2': 'Digit2' };
    const vk = key === ' ' ? 32 : key === 'Escape' ? 27 : key === 'ArrowUp' ? 38 : key.toUpperCase().charCodeAt(0);
    await call('Input.dispatchKeyEvent', { type: down ? 'keyDown' : 'keyUp', code: codes[key], key,
      windowsVirtualKeyCode: vk, nativeVirtualKeyCode: vk, autoRepeat: repeat });
  };
  const press = async (key, hold = 40, settle = 160) => {
    await keyboard(key, true); await delay(hold); await keyboard(key, false); await delay(settle);
  };
  const until = async (predicate, label, timeout = 20000) => {
    const started = Date.now();
    while (Date.now() - started < timeout) {
      const current = await state();
      if (current && predicate(current)) return current;
      await delay(80);
    }
    throw new Error('Timeout: ' + label + ' / state: ' + JSON.stringify(await state()));
  };
  const stop = async () => {
    await keyboard(' ', true);
    await until(s => Math.abs(s.speed) < 0.02, 'handbrake stops vehicle');
    await keyboard(' ', false); await delay(180);
  };
  const driveTo = async (z, zone) => {
    const before = await state();
    const direction = Math.sign(z - before.z);
    const driveKey = direction > 0 ? 'w' : 's';
    await keyboard(driveKey, true);
    await until(s => direction * (z - s.z) <= s.speed * s.speed / 44 + 1.3, 'approach ' + zone);
    await keyboard(driveKey, false);
    await stop();
    const arrived = await state();
    assert.equal(arrived.zone, zone, 'Vehicle must physically arrive inside target stop');
    assert(Math.abs(arrived.speed) * 3.6 < 3, 'Drop-off approach must be stopped');
    return arrived;
  };
  await call('Runtime.enable'); await call('Network.enable'); await call('Page.enable');
  await call('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });
  const version = await call('Browser.getVersion');
  const loadStart = Date.now();
  await call('Page.navigate', { url: require('./preview-config.cjs').URL });
  const initial = await until(s => s.phase === testPhase, 'Phase ' + testPhase + ' Unity player loaded', 90000);
  if (testPhase === '2') {
    assert.equal(initial.vehicleAssetId, 'VEH-01', 'Imported vehicle must be active');
    assert.equal(initial.vehicleTriangleCount, 10057, 'Expected real model instead of placeholder');
    checks.importedVehicle = true;
    assert.equal(initial.wheelId, 'wheel-stock');
    assert.equal(initial.frontBumperId, 'bumper-stock');
  }
  const loadMs = Date.now() - loadStart;
  const rect = await evaluate('(() => { const r = document.querySelector("canvas").getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; })()');
  await call('Input.dispatchMouseEvent', { type: 'mousePressed', x: rect.x + rect.w / 2, y: rect.y + rect.h / 2, button: 'left', clickCount: 1 });
  await call('Input.dispatchMouseEvent', { type: 'mouseReleased', x: rect.x + rect.w / 2, y: rect.y + rect.h / 2, button: 'left', clickCount: 1 });
  assert.equal(initial.balance, 10000);
  assert.equal(initial.occupied, 0);
  if (testPhase === '2') {
    // Cycle through every part and wrap around, then leave variants fitted for all journeys.
    for (const [key, field, ids] of [['1', 'wheelId', ['wheel-sport', 'wheel-retro', 'wheel-stock', 'wheel-sport']],
        ['2', 'frontBumperId', ['bumper-classic', 'bumper-sport', 'bumper-stock', 'bumper-classic']]]) {
      for (const id of ids) {
        await press(key, 60, 300);
        assert.equal((await state())[field], id, 'Part swap via key ' + key);
      }
    }
    checks.partSwap = true;
  }
  // Real keyboard driving and steering, then recovery. No game-state mutation or teleport hook.
  await keyboard('w', true); await keyboard('d', true); await delay(650);
  await keyboard('d', false); await press('e');
  const moving = await state();
  assert(Math.abs(moving.speed) * 3.6 >= 3, 'Vehicle must be moving for speed-gate test');
  assert.equal(moving.occupied, 0, 'Moving pickup must be blocked');
  assert(moving.heading > 5 && moving.x > 0.1, 'Steering must rotate and move the vehicle');
  await keyboard('w', false); await stop(); await press('r');
  const recovered = await state();
  assert(Math.abs(recovered.x) < 0.01 && Math.abs(recovered.z) < 0.01 && recovered.heading < 0.1);
  checks.drivingSteeringAndSpeedGate = true;
  checkpoints.push({ label: 'moving pickup blocked', state: moving });
  // Trip 1: fill all 8 seats at terminal, reject the ninth, then drive to school.
  for (let i = 0; i < 8; i++) await press('e', 40, 480);
  const full = await state();
  assert.equal(full.occupied, 8);
  assert.equal(new Set(full.passengers.filter(p => p.state === 'Onboard').map(p => p.seat)).size, 8);
  await press('e');
  const ninth = await state();
  assert.equal(ninth.occupied, 8);
  assert.equal(ninth.passengers.filter(p => p.pickup === 'terminal' && p.state === 'Waiting').length, 1);
  assert.equal(ninth.balance, 10000, 'Wrong destination / pickup must not pay');
  checks.capacityAndUniqueSeats = true;
  checks.wrongDestination = true;
  await press('r');
  assert.equal((await state()).occupied, 8, 'Recovery must preserve active trips');
  const settlement = async (label, pickup, destination, count, fare, expectedBalance) => {
    const before = await state();
    // Full-capacity batch: rapid re-presses while all seats are still exiting.
    // Single passenger stops also have a legitimate next pickup, so hold E there
    // to test keyboard repeat without deliberately boarding the next passenger.
    if (count === 8) {
      await press('e', 35, 20);
      await press('e', 20, 20);
    }
    await keyboard('e', true);
    for (let i = 0; i < 10; i++) { await delay(50); await keyboard('e', true, true); }
    await keyboard('e', false);
    await delay(600);
    const after = await state();
    assert.equal(after.balance, expectedBalance, 'Exact fare settlement: ' + label);
    assert.equal(after.completed - before.completed, count, 'Expected newly completed trips');
    assert.equal(after.receipts.length, after.completed);
    assert.equal(new Set(after.receipts.map(r => r.tripId)).size, after.receipts.length, 'Every receipt ID must be unique');
    assert.equal(after.occupied, 0, 'Passengers must finish exiting before next pickup');
    journeys.push({ label, pickup, destination, passengers: count, fareEach: fare, earned: count * fare,
      balanceBefore: before.balance, balanceAfter: after.balance, position: { x: after.x, z: after.z },
      receipts: after.receipts.slice(before.receipts.length), repeatedInteractionDidNotDuplicatePayment: true });
    checkpoints.push({ label, state: after });
    console.log('PASS ' + label + ': Rp' + after.balance);
  };
  await driveTo(24, 'school');
  await settlement('Journey 1', 'terminal', 'school', 8, 3000, 34000);
  // Trip 2: one passenger from school to market, reversing along the same road.
  await press('e', 40, 500);
  const schoolPickup = await state();
  assert.equal(schoolPickup.occupied, 1);
  assert.equal(schoolPickup.passengers.find(p => p.id === 'school-market-1').state, 'Onboard');
  await press('e'); assert.equal((await state()).balance, 34000, 'Wrong drop-off cannot pay');
  await press('p');
  const pauseStart = await state();
  await keyboard('w', true); await delay(400); await keyboard('w', false);
  const pauseEnd = await state();
  assert(pauseEnd.paused && Math.abs(pauseEnd.z - pauseStart.z) < 0.01, 'Paused vehicle cannot move');
  await press('p'); checks.pause = true;
  await driveTo(-24, 'market');
  await settlement('Journey 2', 'school', 'market', 1, 4000, 38000);
  // Trip 3: market passenger returns to terminal.
  await press('e', 40, 500);
  assert.equal((await state()).occupied, 1);
  await driveTo(0, 'terminal');
  await settlement('Journey 3', 'market', 'terminal', 1, 5000, 43000);
  checks.threeJourneys = true;
  checks.noDuplicatePayout = true;
  const final = await state();
  assert.equal(final.completed, 10);
  assert.equal(final.balance, 10000 + final.receipts.reduce((sum, r) => sum + r.amount, 0));
  const screenshot = await call('Page.captureScreenshot', { format: 'png' });
  fs.writeFileSync(path.join(output, artifactPrefix + '-three-journeys.png'), Buffer.from(screenshot.data, 'base64'));
  const fps = [];
  for (let i = 0; i < 10; i++) { await delay(300); fps.push((await state()).fps); }
  await call('Emulation.setDeviceMetricsOverride', { width: 1024, height: 768, deviceScaleFactor: 1, mobile: false });
  await delay(500); assert.equal((await state()).balance, 43000); checks.resize = true;
  await evaluate('window.mikroletPhaseOne = null');
  await call('Page.reload', { ignoreCache: true });
  const reloaded = await until(s => s.sessionId !== final.sessionId, 'fresh session after reload', 60000);
  assert.equal(reloaded.balance, 10000);
  assert.equal(reloaded.completed, 0);
  assert.equal(reloaded.occupied, 0);
  assert.equal(reloaded.receipts.length, 0);
  checks.reloadSession = true;
  assert.equal(errors.length, 0, 'No JavaScript runtime exceptions');
  assert.equal(consoleErrors.length, 0, 'No error console messages');
  const report = { result: 'passed', phase: testPhase, mode: 'Chrome headless, isolated profile, real keyboard input; telemetry read only',
    version, loadMs, checks, journeys, final, reloaded, checkpoints,
    fps: { samples: fps, minimum: Math.min(...fps), average: fps.reduce((a,b) => a+b, 0) / fps.length },
    errors, consoleErrors, networkFailures };
  fs.writeFileSync(path.join(output, artifactPrefix + '-browser-test.json'), JSON.stringify(report, null, 2));
  console.log(JSON.stringify({ result: report.result, checks, journeys, fps: report.fps, errors, consoleErrors }, null, 2));
  await call('Browser.close'); socket.close();
}
main().catch(async error => {
  fs.writeFileSync(path.join(output, artifactPrefix + '-browser-failure.json'), JSON.stringify({ message: error.message, stack: error.stack,
    errors, consoleErrors, networkFailures, checkpoints, journeys }, null, 2));
  if (call) {
    try {
      const screenshot = await call('Page.captureScreenshot', { format: 'png' });
      fs.writeFileSync(path.join(output, artifactPrefix + '-failure.png'), Buffer.from(screenshot.data, 'base64'));
      await call('Browser.close');
    } catch {}
  }
  console.error(error); if (socket) socket.close(); browser.kill(); process.exitCode = 1;
});
