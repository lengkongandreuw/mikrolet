const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const phaseOneRoot = path.resolve(__dirname, '../../MIKROLET-Web-Phase1');
const phaseTwoRoot = path.resolve(__dirname, '../../MIKROLET-Web-Phase2');
const root = process.env.MIKROLET_PREVIEW_ROOT || (fs.existsSync(path.join(phaseTwoRoot, 'index.html')) ? phaseTwoRoot : fs.existsSync(path.join(phaseOneRoot, 'index.html')) ? phaseOneRoot : path.resolve(__dirname, '../../MIKROLET-Web-Phase0'));
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.wasm': 'application/wasm', '.data': 'application/octet-stream', '.css': 'text/css', '.png': 'image/png', '.ico': 'image/x-icon' };
http.createServer((req, res) => {
  let pathname;
  try { pathname = decodeURIComponent(new URL(req.url, 'http://localhost').pathname); }
  catch { res.writeHead(400).end('Invalid URL'); return; }
  const file = path.resolve(root, '.' + (pathname === '/' ? '/index.html' : pathname));
  if (file !== root && !file.startsWith(root + path.sep)) { res.writeHead(403).end(); return; }
  fs.stat(file, (err, stat) => {
    if (err || !stat.isFile()) { res.writeHead(404).end('Not found'); return; }
    res.writeHead(200, { 'Content-Type': types[path.extname(file)] || 'application/octet-stream', 'Content-Length': stat.size, 'Cache-Control': 'no-cache' });
    fs.createReadStream(file).pipe(res);
  });
}).listen(8080, '127.0.0.1', () => console.log('MIKROLET: http://127.0.0.1:8080'));
