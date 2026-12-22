// 서보 메커니즘 검사 (three 없이 바로): 구멍 맞음 · 관절 오차 · 전체 각도 부딪힘(1° 간격, 사이 0.3 mm 이상)
// 사용법: node tools/check-servolab.mjs [코드...]     설계 규칙과 계산은 src/servolab/plane.js
import { MECHS } from '../src/servolab/mechs.js';
import { compile, solveAll, checkAll, checkSelf } from '../src/servolab/plane.js';

const only = process.argv.slice(2);
let bad = 0;
for (const m of MECHS.filter((x) => !only.length || only.includes(x.code))) {
  const c = compile(m);
  const notes = [...c.errors];
  if (!c.errors.length) {
    const sol = solveAll(c);
    if (sol.maxErr > 1e-4) notes.push(`관절이 안 맞음: 최대 ${sol.maxErr.toFixed(3)} mm`);
    if (sol.jump > 12) notes.push(`1° 사이에 ${sol.jump.toFixed(1)}° 튐`);
    for (const h of checkSelf(c)) notes.push(`같은 몸 겹침: ${h.a} ↔ ${h.b} ${h.depth.toFixed(1)} mm`);
    for (const h of checkAll(c, sol, { gap: 0.3 })) notes.push(`부딪힘: ${h.a} ↔ ${h.b} ${h.depth.toFixed(1)} mm (${h.from}~${h.to}°)`);
  }
  const n = Object.values(c.bodies).reduce((s, b) => s + b.sheets.length, 0);
  console.log(`${notes.length ? '✗' : '✓'} ${m.code} ${m.short} · 서보 ${m.range[1] - m.range[0]}° · 판 ${n}장 · 후크 ${c.joints.length}개`);
  notes.forEach((t) => console.log('    ' + t));
  bad += notes.length ? 1 : 0;
}
process.exit(bad ? 1 : 0);
