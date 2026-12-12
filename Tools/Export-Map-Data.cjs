// Builds the runtime map data (minimap and big map) from the master-map layout.
// Run after the layout changes: node Tools/Export-Map-Data.cjs
// Unity position = (-x, -y) of the Blender layout, in metres.
const fs = require('node:fs'), path = require('node:path');
const root = path.resolve(__dirname, '..');
const layoutSource = fs.existsSync(path.join(root, 'Documentation/MasterMap-v3/layout.json')) ? 'Documentation/MasterMap-v3/layout.json' : 'Documentation/MasterMap-v2/layout.json';
const layout = JSON.parse(fs.readFileSync(path.join(root, layoutSource)));
const world = JSON.parse(fs.readFileSync(path.join(root, 'Assets/_Mikrolet/Art/Environment/MasterMap/UnityWorld.json')));
const extrasPath = path.join(root, 'Documentation/RemainingAssets/placements.json');
const extras = fs.existsSync(extrasPath) ? JSON.parse(fs.readFileSync(extrasPath)).placements.filter(p => p.category === 'structure') : [];
const round = v => Math.round(v * 100) / 100 + 0;
const flat = points => points.flatMap(p => [round(-p[0]), round(-p[1])]);
const box = (x0, x1, y0, y1) => [round(-x1), round(-y1), round(-x0), round(-y0)];
const anchor = id => { const a = world.anchors.find(v => v.id === id); if (!a) throw new Error('Missing anchor ' + id); return a.position; };
const poi = (id, kind, title, anchorId) => { const [x, z] = flat([anchor(anchorId)]); return { id, kind, title, x, z }; };
const data = {
  source: layoutSource, mapId: layout.version === 3 ? 'MasterMap-v3' : world.mapId, sizeMetres: layout.world_size_metres[0],
  land: flat(world.boundary.map(b => b.point)),
  roads: layout.roads.map(r => ({ id: r.id, width: r.width, closed: r.closed, points: flat(r.points) })),
  districts: layout.districts.map(d => ({ id: d.id, title: d.name, rect: box(d.bounds[0], d.bounds[1], d.bounds[2], d.bounds[3]) })),
  buildings: layout.buildings.concat(layout.new_buildings || []).map(b => ({ rect: box(...b.world_bounds_xy) }))
    .concat(extras.map(p => ({ rect: [round(p.rect[0]), round(p.rect[2]), round(p.rect[1]), round(p.rect[3])] }))),
  pois: [poi('fuel', 'fuel', 'FUEL STATION', 'INTERACT_Fuel'), poi('recovery', 'recovery', 'RECOVERY POINT', 'RECOVERY_Terminal')]
};
const out = path.join(root, 'Assets/_Mikrolet/Resources/MikroletMap.json');
fs.writeFileSync(out, JSON.stringify(data));
console.log('roads', data.roads.length, 'districts', data.districts.length, 'buildings', data.buildings.length, 'bytes', fs.statSync(out).size);
