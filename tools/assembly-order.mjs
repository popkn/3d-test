// 조립 차례 계산: 공중에 뜨는 부품이 없게, 이미 붙어 있는 부품에 이어지는 것부터 놓는다 (3단계).
// 사용법: node tools/assembly-order.mjs <로봇> <도면 차례, 예: 01,02,03> [--list]
//   src/<로봇>/order.js에 도면마다 assembly.js의 몇 번째 부품인지를 차례로 적는다. --list는 파일을 쓰지 않고 이름을 보여 준다.
//   볼트 · 너트 · 후크는 꿰는 부품이 모두 놓인 바로 다음에 나온다. 받치는 것이 뒤 도면에 있는 부품은 그 도면으로 넘어간다.
//   assembly.js를 고치면 다시 돌린다.
import { writeFileSync } from 'node:fs';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { resolve, dirname } from 'node:path';
import conn from '../src/catalog/connectors.js';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..'), [robot, sheets] = process.argv.slice(2), list = process.argv.includes('--list');
if (!robot || !sheets) { console.error('사용법: node tools/assembly-order.mjs <로봇> <도면 차례> [--list]'); process.exit(2); }
const mod = await import(pathToFileURL(resolve(root, `src/${robot}/assembly.js`)).href), A = mod.default;
// 나사 구멍을 계산으로 알 수 없는 부품 [이름의 앞부분, 놓이는 곳의 앞부분]
const LINKS = { 'formula-car': [['건전지 위 (', '건전지 위 기둥'], ['건전지 밑 (', '차대 앞'], ['조향 서보 (', '서보 맞춤 띠'], ['옆 날개 모터 M4', '옆 날개 모터 받침'], ['앞 날개 모터 M3', '앞 날개 모터 받침'], ['뒤 날개 서보 (', '뒤 날개 서보 받침판']],
  'engine-v6': [['뒤 톱니 휠 (', '모터 4 ('], ['뒤 휠가이드 (', '뒤 톱니 휠 ('], ['앞 아래 톱니 휠 (', '모터 1 ('], ['앞 아래 휠가이드 (', '앞 아래 톱니 휠 ('], ['위 축 (', '축가이드 앞 ('], ['앞 위 톱니 휠 (', '위 축 ('], ['앞 위 휠가이드 (', '앞 위 톱니 휠 ('],
    ['사슬 마디 (', '앞 아래 톱니 휠 ('], ['사슬 마디 (', '앞 위 톱니 휠 ('], ['사슬 표시 고무 (', '사슬 마디 ('], ['바람개비 원판 (', '위 축 (']] }[robot] || [];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], sub = (a, b) => a.map((v, i) => v - b[i]);
const unit = (a) => a.map((v) => v / Math.hypot(...a)), cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const basis = (a) => { const u = unit(a.up); let x = a.xdir || (Math.abs(u[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0]); x = unit(sub(x, u.map((v) => v * dot(x, u)))); return [x, u, cross(x, u)]; };
const pin = (a) => !!a.fastener || a.id === 's-hook-35';
// 연결점의 실제 자리와 방향
const H = A.map((a) => {
  const def = conn[a.id]; if (pin(a) || !def) return [];
  const [x, u, z] = basis(a), off = def.off || [0, 0, 0];
  return (def.c || []).map((c) => { const p = c.p.map((v, i) => v - off[i]), n = c.a || [0, 1, 0]; return { p: a.o.map((v, i) => v + x[i] * p[0] + u[i] * p[1] + z[i] * p[2]), d: unit(x.map((_, i) => x[i] * n[0] + u[i] * n[1] + z[i] * n[2])) }; });
});
// 점 o에서 방향 v로 lo ~ hi를 지나는 나사가 꿰는 부품
function thread(o, v, lo, hi, self) {
  const hit = [];
  A.forEach((a, i) => {
    if (i === self || pin(a)) return;
    const on = (p) => { const d = sub(p, o), t = dot(d, v); return Math.hypot(...sub(d, v.map((q) => q * t))) < 1 ? t : null; };
    if (a.id === 'support-spacer') {
      const w = unit(a.up), t = on(a.o); if (Math.abs(dot(w, v)) < 0.99 || t === null) return;
      const t2 = t + a.length * dot(w, v); if (Math.max(t, t2) > lo - 0.5 && Math.min(t, t2) < hi + 0.5) hit.push(i);
    } else if (H[i].some((h) => { if (Math.abs(dot(h.d, v)) < 0.95) return false; const t = on(h.p); return t !== null && t > lo - 2 && t < hi + 2; })) hit.push(i);
  });
  return hit;
}
const LEN = { 'bolt-m3x6': [0, 6], 'bolt-m3x10': [0, 10], 'bolt-m26x10': [0, 10], 's-hook-35': [-4, 4] }, nut = (a) => /nut/.test(a.id);
const edge = A.map(() => new Set()), join = (l) => { for (const i of l) for (const j of l) if (i !== j) edge[i].add(j); };
const c = (a) => a.c || a.o, far = (i, j) => Math.hypot(...sub(c(A[i]), c(A[j])));
const nearest = (i) => A.map((_, j) => j).filter((j) => j !== i && !pin(A[j])).sort((p, q) => far(i, p) - far(i, q))[0];
// 볼트 이름의 앞부분이 LINKS의 부품이면 그 부품도 놓인 다음에 조인다
const hold = (a) => LINKS.flatMap(([p]) => { const q = p.replace(/ [M(].*/, ' '); return new RegExp(`^${q}(체결|고정)`).test(a.n) ? A.map((_, j) => j).filter((j) => A[j].n.startsWith(p)) : []; });
const through = A.map((a, i) => {
  if (pin(a) && !nut(a)) { const l = [...thread(a.o, unit(a.up), ...LEN[a.id]), ...hold(a)]; join(l); return l.length ? l : [nearest(i)]; }
  if (a.id === 'support-spacer') { const v = unit(a.up); join([i, ...thread(a.o.map((q, k) => q + v[k] * a.length), v, 0, 6, i), ...thread(a.o, v, -1, 0.5, i)]); }
  return null;
});
// 너트는 같은 줄에 있는 볼트 다음. 볼트가 없으면 서포트의 나사에 끼운 것
A.forEach((a, i) => {
  if (!nut(a)) return;
  const v = unit(a.up), bolt = A.map((_, j) => j).filter((j) => /^bolt/.test(A[j].id) && Math.abs(dot(unit(A[j].up), v)) > 0.95 && far(i, j) < 14 && Math.hypot(...cross(sub(A[j].o, a.o), v)) < 1).sort((p, q) => Math.hypot(...sub(A[p].o, a.o)) - Math.hypot(...sub(A[q].o, a.o)))[0];
  const l = bolt === undefined ? thread(a.o, v, -5, 5) : [bolt, ...through[bolt]];
  through[i] = [...new Set([...(l.length ? l : [nearest(i)]), ...hold(a)])];
});
// 나사 없이 끼우는 부품은 LINKS로, 없으면 가장 가까운 부품에 잇는다
for (const [p, q] of LINKS) A.forEach((a, i) => A.forEach((b, j) => { if (a.n.startsWith(p) && b.n.startsWith(q)) join([i, j]); }));
A.forEach((a, i) => {
  if (pin(a) || edge[i].size) return;
  const near = nearest(i);
  join([i, near]); console.log(`  나사 없이 끼움: ${a.n} → ${A[near].n}`);
});

const kind = (a) => `${a.id}|${a.n.replace(/\(.*/, '').replace(/왼|오른|[0-9]/g, '').trim()}`;
const placed = new Set(), out = {};
let wait = [];
for (const s of sheets.split(',')) {
  const o = out[s] = []; wait = [...wait, ...A.map((_, i) => i).filter((i) => A[i].s === s)];
  const put = (i) => { placed.add(i); o.push(i); wait.splice(wait.indexOf(i), 1); };
  const pins = () => { for (const n of [false, true]) for (const i of wait.filter((i) => pin(A[i]) && nut(A[i]) === n && through[i].every((j) => placed.has(j)))) put(i); };
  if (!placed.size) put(wait.find((i) => !pin(A[i])));
  for (;;) {
    pins();
    const ok = (i) => !pin(A[i]) && [...edge[i]].some((j) => placed.has(j)), first = wait.find(ok);
    if (first === undefined) break;
    for (const i of wait.filter((i) => ok(i) && kind(A[i]) === kind(A[first]))) put(i);
  }
  const mine = wait.filter((i) => A[i].s === s);
  if (mine.length) console.log(`${s}에서 다음으로 넘김 ${mine.length}: ${[...new Set(mine.map((i) => A[i].n.replace(/ \(.*/, '')))].join(', ')}`);
}
if (wait.length) { console.log(`끝까지 이어지지 않음 ${wait.length}: ${wait.map((i) => A[i].n).join(', ')}`); out[sheets.split(',').at(-1)].push(...wait); }
if (list) for (const [s, o] of Object.entries(out)) { let p = ''; console.log(`\n== ${s} ${o.length}\n` + o.map((i) => (A[i].fastener ? '.' : ` | ${A[i].n.replace(/ \(.*/, '')}`)).filter((t) => t === '.' || t !== p && (p = t)).join('')); }
else {
  writeFileSync(resolve(root, `src/${robot}/order.js`), `// 조립 차례 (생성: node tools/assembly-order.mjs ${robot} ${sheets}). 도면마다 assembly.js의 몇 번째 부품인지\nexport default ${JSON.stringify(out).replace(/"(\d+)":/g, "\n  '$1': ").replace(/\}$/, '\n}')};\n`);
  console.log(`${robot}: ${Object.values(out).flat().length}개를 적음`);
}
