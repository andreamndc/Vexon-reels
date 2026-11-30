// Minimal TopoJSON decoder: reads states-albers-10m.json (data only) and writes SVG path data.
const fs = require('fs');
const topo = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const { scale, translate } = topo.transform;
const arcs = topo.arcs.map(arc => {
  let x = 0, y = 0;
  return arc.map(([dx, dy]) => { x += dx; y += dy; return [x * scale[0] + translate[0], y * scale[1] + translate[1]]; });
});
function ring(idx) {
  const pts = [];
  for (const i of idx) {
    const a = i < 0 ? arcs[~i].slice().reverse() : arcs[i];
    a.forEach((p, k) => { if (k > 0 || pts.length === 0) pts.push(p); });
  }
  return pts;
}
const r = n => Math.round(n * 10) / 10;
const out = {};
for (const g of topo.objects.states.geometries) {
  const polys = g.type === 'Polygon' ? [g.arcs] : g.arcs;
  let d = '', best = null, xs = [], ys = [];
  for (const p of polys) p.forEach((ri, i) => {
    const pts = ring(ri);
    d += 'M' + pts.map(([x, y]) => r(x) + ',' + r(y)).join('L') + 'Z';
    pts.forEach(([x, y]) => { xs.push(x); ys.push(y); });
    if (i === 0) {
      let A = 0, cx = 0, cy = 0;
      for (let k = 0; k < pts.length - 1; k++) {
        const [a, b] = pts[k], [c, e] = pts[k + 1], cr = a * e - c * b;
        A += cr; cx += (a + c) * cr; cy += (b + e) * cr;
      }
      A /= 2;
      if (!best || Math.abs(A) > Math.abs(best.A)) best = { A, cx: cx / (6 * A), cy: cy / (6 * A) };
    }
  });
  out[g.id] = { name: g.properties.name, d, bbox: [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)].map(r), c: [r(best.cx), r(best.cy)] };
}
fs.writeFileSync(process.argv[3], 'window.STATES=' + JSON.stringify(out) + ';');
for (const id of ['06', '32', '49', '08', '53', '41', '30', '56', '04', '35', '16']) console.log(id, out[id].name, out[id].bbox, out[id].c);
