// 고정 검사 (규칙 10.1 · 12.1): 같은 묶음(group) 안에서 볼트 · 서포트로 이어지지 않은 덩어리를 찾는다. check-rules는 이것을 잡지 못한다.
// 사용법: node tools/check-loose.mjs <로봇>
// 결과는 오류가 아니라 "눈으로 확인할 곳"이다. 경첩 · 축 · 끼움으로 잡힌 부품과 좌우가 따로 움직이는 부품도 나올 수 있다.
// 배터리 · 모터 · 서보 · 바퀴 · 휠가이드 · 축은 이 계산으로 고정을 알 수 없어 혼자 남아도 적지 않는다. 직접 본다.
import { pathToFileURL, fileURLToPath } from 'node:url';
import { resolve, dirname } from 'node:path';
import conn from '../src/catalog/connectors.js';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..'), robot = process.argv[2];
if (!robot) { console.error('사용법: node tools/check-loose.mjs <로봇>'); process.exit(2); }
const A = (await import(pathToFileURL(resolve(root, `src/${robot}/assembly.js`)).href)).default;
if (A.some((a) => !a.o || !a.up)) { console.log(`${robot}: 기준점(o · up)이 없는 옛 조립 데이터라 검사할 수 없음`); process.exit(0); }
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], sub = (a, b) => a.map((v, i) => v - b[i]);
const unit = (a) => a.map((v) => v / Math.hypot(...a)), cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const basis = (a) => { const u = unit(a.up); let x = a.xdir || (Math.abs(u[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0]); x = unit(sub(x, u.map((v) => v * dot(x, u)))); return [x, u, cross(x, u)]; };
const S = A.filter((a) => !a.fastener && a.id !== 's-hook-35'), par = S.map((_, i) => i), find = (i) => (par[i] === i ? i : (par[i] = find(par[i])));
const grp = (a) => a.group || '(고정부)';
// 연결점의 실제 자리와 방향
const H = S.map((a) => {
  const def = conn[a.id], [x, u, z] = basis(a), off = def?.off || [0, 0, 0];
  return (def?.c || []).map((c) => { const p = c.p.map((v, i) => v - off[i]), n = c.a || [0, 1, 0]; return { p: a.o.map((v, i) => v + x[i] * p[0] + u[i] * p[1] + z[i] * p[2]), d: x.map((_, i) => x[i] * n[0] + u[i] * n[1] + z[i] * n[2]) }; });
});
// 점 o에서 방향 v로 lo ~ hi 사이를 지나는 나사가 꿰는 같은 묶음의 부품을 한 덩어리로
function thread(o, v, lo, hi, g, self) {
  const hit = self === undefined ? [] : [self];
  S.forEach((a, i) => {
    if (i === self || grp(a) !== g) return;
    const on = (p) => { const d = sub(p, o), t = dot(d, v); return Math.hypot(...sub(d, v.map((q) => q * t))) < 1 ? t : null; };
    if (a.id === 'support-spacer') {
      const w = unit(a.up); if (Math.abs(dot(w, v)) < 0.99) return;
      const t = on(a.o); if (t === null) return;
      const t2 = t + a.length * dot(w, v); if (Math.max(t, t2) > lo - 0.5 && Math.min(t, t2) < hi + 0.5) hit.push(i);
    } else if (H[i].some((h) => { if (Math.abs(dot(unit(h.d), v)) < 0.95) return false; const t = on(h.p); return t !== null && t > lo - 2 && t < hi + 2; })) hit.push(i);
  });
  for (const i of hit) par[find(i)] = find(hit[0]);
}
for (const a of A) if (/^bolt-m3/.test(a.id)) thread(a.o, unit(a.up), 0, a.id === 'bolt-m3x6' ? 6 : 10, grp(a));
S.forEach((a, i) => { if (a.id === 'support-spacer') { const v = unit(a.up); thread(a.o.map((q, k) => q + v[k] * a.length), v, 0, 6, grp(a), i); } });
const skip = /^(battery|dc-motor|servo|wheel|tire|shaft|motor-guide|caterpillar|hinge)/;
const G = {}; S.forEach((a, i) => ((G[grp(a)] ||= {})[find(i)] ||= []).push(a));
let n = 0;
for (const [g, c] of Object.entries(G)) {
  const [main, ...rest] = Object.values(c).sort((p, q) => q.length - p.length);
  const side = (s) => s.replace(/오른|왼/g, '◦').replace(/\(.*$/, ''), twins = new Set(main.map((a) => side(a.n)));
  const odd = rest.filter((r) => !r.every((a) => skip.test(a.id)) && !r.every((a) => twins.has(side(a.n))));      // 좌우 짝은 뺀다
  for (const r of odd) { n++; console.log(`  ? ${g}: ${r.slice(0, 4).map((a) => a.n).join(' + ')}${r.length > 4 ? ` … 모두 ${r.length}개` : ''}`); }
}
console.log(`${robot}: 눈으로 확인할 덩어리 ${n}곳`);
