const fs = require('node:fs');
const path = require('node:path');
const { spawn } = require('node:child_process');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '..');
const output = path.join(root, 'Documentation');
fs.mkdirSync(output, { recursive: true });
const exe = process.argv[2] || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const browserName = exe.toLowerCase().includes('msedge') ? 'edge' : 'chrome';
const browser = spawn(exe, ['--headless=new', '--remote-debugging-port=9223',
  '--user-data-dir=' + path.join(root, 'Logs', browserName + '-test-profile'),
  '--no-first-run', '--no-default-browser-check', '--window-size=1440,1000', 'about:blank'],
  { windowsHide: true, stdio: 'ignore' });
const delay = ms => new Promise(r => setTimeout(r, ms));
let socket;
(async () => {
  let targets;
  for (let i = 0; i < 40; i++) {
    try { targets = await (await fetch('http://127.0.0.1:9223/json')).json(); break; } catch { await delay(500); }
  }
  assert(targets, 'Browser debugging endpoint did not open');
  const target = targets.find(t => t.type === 'page');
  socket = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((r, j) => { socket.onopen = r; socket.onerror = j; });
  let nextId = 0;
  const pending = new Map();
  const errors = [], consoleErrors = [], networkFailures = [];
  socket.onmessage = e => {
    const message = JSON.parse(e.data);
    if (message.id) {
      const p = pending.get(message.id);
      pending.delete(message.id);
      if (p) message.error ? p.reject(new Error(JSON.stringify(message.error))) : p.resolve(message.result);
    }
    if (message.method === 'Runtime.exceptionThrown') errors.push(message.params.exceptionDetails);
    if (message.method === 'Runtime.consoleAPICalled' && message.params.type === 'error')
      consoleErrors.push(message.params.args.map(a => a.value || a.description).join(' '));
    if (message.method === 'Network.loadingFailed') networkFailures.push(message.params);
  };
  const call = (method, params = {}) => new Promise((resolve, reject) => {
    const id = ++nextId;
    pending.set(id, { resolve, reject });
    socket.send(JSON.stringify({ id, method, params }));
  });
  const evaluate = async expression => {
    const result = await call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (result.exceptionDetails) throw new Error(JSON.stringify(result.exceptionDetails));
    return result.result.value;
  };
  await call('Runtime.enable');
  await call('Network.enable');
  await call('Page.enable');
  await call('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });
  const version = await call('Browser.getVersion');
  const started = Date.now();
  await call('Page.navigate', { url: require('./preview-config.cjs').URL });
  let initial;
  for (let i = 0; i < 180; i++) {
    initial = await evaluate('window.mikroletSpike || null');
    if (initial) break;
    await delay(500);
  }
  assert(initial, 'Unity player did not report readiness within 90 seconds');
  const loadMs = Date.now() - started;
  const canvas = await evaluate('(() => { const r = document.querySelector("canvas").getBoundingClientRect(); return { x:r.x, y:r.y, width:r.width, height:r.height }; })()');
  const cx = canvas.x + canvas.width / 2, cy = canvas.y + canvas.height / 2;
  await call('Input.dispatchMouseEvent', { type: 'mousePressed', x: cx, y: cy, button: 'left', clickCount: 1 });
  await call('Input.dispatchMouseEvent', { type: 'mouseReleased', x: cx, y: cy, button: 'left', clickCount: 1 });
  const key = async (code, keyValue, ms = 100) => {
    const vk = keyValue.length === 1 ? keyValue.toUpperCase().charCodeAt(0) : ({ArrowUp:38,ArrowDown:40,ArrowLeft:37,ArrowRight:39,Escape:27}[keyValue]);
    await call('Input.dispatchKeyEvent', { type: 'keyDown', code, key: keyValue, windowsVirtualKeyCode: vk, nativeVirtualKeyCode: vk });
    await delay(ms);
    await call('Input.dispatchKeyEvent', { type: 'keyUp', code, key: keyValue, windowsVirtualKeyCode: vk, nativeVirtualKeyCode: vk });
    await delay(350);
  };
  const state = () => evaluate('window.mikroletSpike');
  await key('KeyW', 'w', 1000);
  const forward = await state();
  assert(forward.z > initial.z + 2 && forward.inputFrames > initial.inputFrames, 'W did not move cube forward');
  await key('KeyD', 'd', 650);
  const right = await state();
  assert(right.x > forward.x + 1, 'D did not move cube right');
  await key('KeyS', 's', 450);
  const backward = await state();
  assert(backward.z < right.z - 1, 'S did not move cube backward');
  await key('KeyA', 'a', 450);
  const left = await state();
  assert(left.x < backward.x - 1, 'A did not move cube left');
  await key('KeyP', 'p');
  const paused = await state();
  assert(paused.paused, 'P did not pause');
  await key('KeyW', 'w', 500);
  const still = await state();
  assert(Math.abs(still.z - paused.z) < 0.01, 'Cube moved while paused');
  await key('KeyP', 'p');
  await key('KeyR', 'r');
  const reset = await state();
  assert(Math.abs(reset.x) < 0.01 && Math.abs(reset.z) < 0.01 && reset.resetCount > 0, 'R did not reset');
  await key('ArrowUp', 'ArrowUp', 450);
  const arrow = await state();
  assert(arrow.z > 1, 'Arrow key did not move cube');
  await key('Escape', 'Escape');
  assert((await state()).paused, 'Escape did not pause');
  await key('Escape', 'Escape');
  assert(!(await state()).paused, 'Escape did not resume');
  await key('KeyR', 'r');
  await call('Emulation.setDeviceMetricsOverride', { width: 1024, height: 768, deviceScaleFactor: 1, mobile: false });
  await delay(750);
  assert(await evaluate('!!window.mikroletSpike && !!document.querySelector("canvas")'), 'Player unavailable after resize');
  await call('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });
  await delay(500);
  const screenshot = await call('Page.captureScreenshot', { format: 'png' });
  fs.writeFileSync(path.join(output, browserName + '-phase0.png'), Buffer.from(screenshot.data, 'base64'));
  const samples = [];
  for (let i = 0; i < 10; i++) { await delay(500); samples.push((await state()).fps); }
  const graphics = await evaluate('(() => { const c = document.querySelector("canvas"); const gl = c.getContext("webgl2"); if (!gl) return null; const e = gl.getExtension("WEBGL_debug_renderer_info"); return { version: gl.getParameter(gl.VERSION), renderer: e ? gl.getParameter(e.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER) }; })()');
  await evaluate('window.mikroletSpike = null');
  await call('Page.reload', { ignoreCache: true });
  let reloaded;
  for (let i = 0; i < 120; i++) {
    reloaded = await state();
    if (reloaded) break;
    await delay(500);
  }
  assert(reloaded && reloaded.resetCount === 0 && Math.abs(reloaded.z) < 0.01, 'Reload failed to restart scene');
  assert.equal(errors.length, 0, 'Browser runtime errors detected');
  assert.equal(consoleErrors.length, 0, 'Console errors detected');
  const report = { browserName, version, mode: 'headless, isolated test profile', loadMs, graphics,
    checks: { load: true, wasd: true, arrows: true, pause: true, reset: true, resize: true, reload: true },
    fps: { samples, minimum: Math.min(...samples), average: samples.reduce((a,b) => a+b, 0) / samples.length },
    initial, forward, right, backward, left, paused, reset, arrow, reloaded, errors, consoleErrors, networkFailures };
  fs.writeFileSync(path.join(output, browserName + '-smoke.json'), JSON.stringify(report, null, 2));
  console.log(JSON.stringify(report, null, 2));
  await call('Browser.close');
  socket.close();
})().catch(async e => {
  console.error(e);
  if (socket) socket.close();
  browser.kill();
  process.exitCode = 1;
});
