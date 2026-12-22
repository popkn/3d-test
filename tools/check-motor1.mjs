// 모터 1~6개 메커니즘 검사: 구멍 · 층 · 후크 2장 · 한 바퀴(1개 1°, 2개 1~5°, 3개 20° 간격으로 모터 각의 모든 짝) 부딪힘 · 힘 전달 각도(30° 이상)
// 사용법: node tools/check-motor1.mjs [코드 ...]     (실제 부품 모델로 한 번 더 보기: node tools/check-overlap.mjs motor-A1 --sweep)
import { resolve, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
const src = resolve(dirname(fileURLToPath(import.meta.url)), '../src/motor1');
const { MECHS } = await import(pathToFileURL(`${src}/mechs.js`).href);
const { MULTI } = await import(pathToFileURL(`${src}/multi.js`).href);
const { LINKS } = await import(pathToFileURL(`${src}/../motormech/links.js`).href);
const { SLOTS } = await import(pathToFileURL(`${src}/../motormech/slots.js`).href);
const { LINKS_MULTI } = await import(pathToFileURL(`${src}/../motormech/links-multi.js`).href);
const { checkAny } = await import(pathToFileURL(`${src}/engine.js`).href);
const only = process.argv.slice(2);
let bad = 0;
for (const m of [...MECHS, ...MULTI, ...LINKS, ...SLOTS, ...LINKS_MULTI].filter((x) => !only.length || only.includes(x.code))) {
  const r = checkAny(m);
  if (!r.ok) bad++;
  console.log(`${r.ok ? '✓' : '✗'} ${m.code} ${m.name}: 가장 좁은 틈 ${r.minGap.toFixed(1)} mm (${r.minGapAt}) · 힘 전달 각도 ${r.minAngle.toFixed(0)}° 이상`);
  r.errors.forEach((e) => console.log(`    ${e}`));
}
process.exit(bad ? 1 : 0);
