// 서보 메커니즘(mechs3.js) 검사: 구멍 맞음 · 관절 오차 · 튐 · 전체 각도(서보 2개는 모든 조합) 부딪힘 (사이 0.3 mm 이상)
// 사용법: node tools/check-servomech.mjs [코드...] [--step=1] [--pose]     --step: 서보 2개일 때 각도 간격 (기본 3°)
import { MECHS3 } from '../src/servolab/mechs3.js';
import { compile, solveAll, solveGrid, startPose, walk, playPath, checkAll, checkSelf, toWorld } from '../src/servolab/plane.js';

const args = process.argv.slice(2), only = args.filter((a) => !a.startsWith('--'));
const step = Number(args.find((a) => a.startsWith('--step='))?.slice(7) || 3);
let bad = 0;
for (const m of MECHS3.filter((x) => !only.length || only.includes(x.code))) {
  const c = compile(m), notes = [...c.errors], two = !!m.servo2;
  let info = '';
  if (!c.errors.length) {
    const st = startPose(c);
    if (args.includes('--pose')) for (const n of c.movers) console.log(`    ${n}: [${st.q[n][0].toFixed(1)}, ${st.q[n][1].toFixed(1)}, ${((st.q[n][2] * 180) / Math.PI).toFixed(1)}]`);
    const sol = two ? solveGrid(c, step) : solveAll(c), cells = [...sol.table];
    if (sol.maxErr > 1e-4) notes.push(`관절이 안 맞음: 최대 ${sol.maxErr.toFixed(3)} mm · ${cells.filter(([, s]) => s.err > 1e-4).slice(0, 6).map(([d]) => d).join(' ')}`);
    if (sol.jump > 10) notes.push(`서보 1°에 ${sol.jump.toFixed(1)}° 튐 (꺾임점에 너무 가까움)`);
    for (const h of checkSelf(c)) notes.push(`같은 몸 겹침: ${h.a} ↔ ${h.b} ${h.depth.toFixed(1)} mm`);
    for (const h of checkAll(c, sol, { gap: 0.3 })) notes.push(`부딪힘: ${h.a} ↔ ${h.b} ${h.depth.toFixed(1)} mm (가장 깊은 곳 ${h.deg}${two ? '' : `°, ${h.from}~${h.to}°`})`);
    if (two && !notes.length) {
      const out = (v, [lo, hi]) => v < lo - 0.01 || v > hi + 0.01;
      const path = playPath(c, m, walk(c, st.q, [m.init.deg, m.init.deg2], m.rest).q);
      if (path.some(({ d }) => out(d[0], m.range) || out(d[1], m.range2) || (m.allow && !m.allow(...d)))) notes.push('함께 움직이는 길이 범위를 벗어남');
    }
    for (const t of m.tips) {
      const w = cells.map(([, s]) => toWorld(s.q[t.body], t.p)), R = (k) => `${Math.min(...w.map((p) => p[k])).toFixed(0)}~${Math.max(...w.map((p) => p[k])).toFixed(0)}`;
      info += ` · 끝점 u ${R(0)} v ${R(1)}`;
    }
    info = ` · ${two ? `조합 ${cells.length}/${sol.cells}` : `서보 ${m.range[1] - m.range[0]}°`}${info}`;
  }
  const n = Object.values(c.bodies).reduce((s, b) => s + b.sheets.length, 0);
  console.log(`${notes.length ? '✗' : '✓'} ${m.code} ${m.short}${m.stand ? ' (세움)' : ''} · 판 ${n}장 · 후크 ${c.joints.length}개${info}`);
  notes.forEach((x) => console.log('    ' + x));
  bad += notes.length ? 1 : 0;
}
process.exit(bad ? 1 : 0);
