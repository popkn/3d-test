// 모터 + 서보 메커니즘 검사 (three 없이 바로): 구멍 · 층 · 후크 2장 · 관절 오차 · 모든 각도 부딪힘(사이 0.3 mm 이상) · 데모의 물체
// 사용법: node tools/check-combo.mjs [코드...]     설계 규칙과 계산은 src/combo/engine.js
import { MECHS } from '../src/combo/mechs.js';
import { check } from '../src/combo/engine.js';

const only = process.argv.slice(2);
let bad = 0;
for (const m of MECHS.filter((x) => !only.length || only.includes(x.code))) {
  const { errors, info, c } = check(m);
  if (errors.length) bad++;
  const n = Object.values(c.bodies).reduce((s, b) => s + b.sheets.length, 0);
  console.log(`${errors.length ? '✗' : '✓'} ${m.code} ${m.short} · 서보 ${m.servos} + 모터 ${m.motors} · 판 ${n}장 · 자세 ${info.poses}개 · 가장 좁은 틈 ${info.minGap.toFixed(1)} mm (${info.minGapAt})${info.slip === undefined ? '' : ` · 바퀴 미끄럼 ${info.slip.toFixed(1)} mm/s`}`);
  errors.forEach((t) => console.log('    ' + t));
}
process.exit(bad ? 1 : 0);
