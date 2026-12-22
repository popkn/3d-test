// 서보 2개 메커니즘 검사: 구멍 맞음 · 관절 오차 · 두 서보가 만드는 모든 조합(3° 간격)에서 부딪힘(사이 0.3 mm 이상) · 함께 움직이는 길
// 사용법: node tools/check-servolab2.mjs [코드...] [--step=3] [--pose]     --pose: 처음 모양의 몸 위치를 적어 준다
import { MECHS2 } from '../src/servolab/mechs2.js';
import { compile, solveGrid, startPose, walk, playPath, checkAll, checkSelf, toWorld } from '../src/servolab/plane.js';

const args = process.argv.slice(2), only = args.filter((a) => !a.startsWith('--'));
const step = Number(args.find((a) => a.startsWith('--step='))?.slice(7) || 3);
let bad = 0;
for (const m of MECHS2.filter((x) => !only.length || only.includes(x.code))) {
  const c = compile(m), notes = [...c.errors];
  let info = '';
  if (!c.errors.length) {
    const st = startPose(c);
    if (args.includes('--pose')) for (const n of c.movers) console.log(`    ${n}: [${st.q[n][0].toFixed(1)}, ${st.q[n][1].toFixed(1)}, ${((st.q[n][2] * 180) / Math.PI).toFixed(1)}]`);
    const sol = solveGrid(c, step), cells = [...sol.table.values()];
    if (sol.maxErr > 1e-4) {
      const f = cells.filter((s) => s.err > 1e-4).map((s) => s.d.join('/'));
      notes.push(`관절이 안 맞음: 최대 ${sol.maxErr.toFixed(3)} mm · 각도 조합 ${f.slice(0, 6).join(' ')} (${f.length}칸)`);
    }
    if (sol.jump > 8) notes.push(`서보 1°에 ${sol.jump.toFixed(1)}° 튐 (꺾임점에 너무 가까움)`);
    for (const h of checkSelf(c)) notes.push(`같은 몸 겹침: ${h.a} ↔ ${h.b} ${h.depth.toFixed(1)} mm`);
    for (const h of checkAll(c, sol, { gap: 0.3 })) notes.push(`부딪힘: ${h.a} ↔ ${h.b} ${h.depth.toFixed(1)} mm (가장 깊은 곳 ${h.deg})`);
    if (!(m.allow || (() => true))(...m.rest)) notes.push('rest가 막아 둔 자리');
    for (const [a, b] of m.play || []) if (a < m.range[0] || a > m.range[1] || b < m.range2[0] || b > m.range2[1] || (m.allow && !m.allow(a, b))) notes.push(`play ${a},${b}: 범위 밖`);
    if (!notes.length) {
      const path = playPath(c, m, walk(c, st.q, [m.init.deg, m.init.deg2], m.rest).q), out = (v, [lo, hi]) => v < lo - 0.01 || v > hi + 0.01;
      if (path.some(({ d }) => out(d[0], m.range) || out(d[1], m.range2) || (m.allow && !m.allow(...d)))) notes.push('함께 움직이는 길이 범위를 벗어남');
      const D = [0, 1].map((k) => path.map((s) => s.d[k])).map((v) => `${Math.min(...v).toFixed(0)}~${Math.max(...v).toFixed(0)}`);
      info += ` · 길에서 쓰는 각도 ${D.join(' / ')}`;
    }
    const t = m.tips[0], w = cells.map((s) => toWorld(s.q[t.body], t.p));
    const R = (k) => `${Math.min(...w.map((p) => p[k])).toFixed(0)}~${Math.max(...w.map((p) => p[k])).toFixed(0)}`;
    info += ` · 조합 ${cells.length}/${sol.cells} · 끝점 u ${R(0)} v ${R(1)}`;
  }
  const n = Object.values(c.bodies).reduce((s, b) => s + b.sheets.length, 0);
  console.log(`${notes.length ? '✗' : '✓'} ${m.code} ${m.short} · 판 ${n}장 · 후크 ${c.joints.length}개${info}`);
  notes.forEach((x) => console.log('    ' + x));
  bad += notes.length ? 1 : 0;
}
process.exit(bad ? 1 : 0);
