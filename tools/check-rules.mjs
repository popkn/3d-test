// 조립 규칙 검사 — 로봇 조립 데이터(src/<로봇>/assembly.js)로 checkRobot(규칙 0 · 1 · 2 · 3.1 · 3.2 · 3.3 · 3.5 · 7.1)과 checkHoleAlignment(규칙 4.2), checkShaftAlignment(출력축 ↔ 허브), checkAxleThroughFrame(규칙 2.7, 경고만)을 돌린다.
// 사용법: node tools/check-rules.mjs <로봇 폴더 이름>   예: node tools/check-rules.mjs battlebot
// 조립 데이터의 role(weapon · always · idler)과 use(센서 · 입출력 보드를 어디에 쓰는지)를 그대로 넘긴다.
import { pathToFileURL } from 'node:url';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { checkRobot, checkHoleAlignment, checkShaftAlignment, checkWheelBolt, checkAxleThroughFrame } from '../src/assembly/rules.js';
import conn from '../src/catalog/connectors.js';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const robot = process.argv[2] || 'battlebot';
const mod = await import(pathToFileURL(resolve(root, `src/${robot}/assembly.js`)).href);
const A = mod.default;
const parts = A.map((a) => ({ pid: a.id, name: a.n, role: a.role, use: a.use }));
const r = checkRobot(parts, robot, new Set(Object.keys(conn)));
const h = checkHoleAlignment(A, conn);
h.errors.push(...checkShaftAlignment(A).errors);
const axle = checkAxleThroughFrame(A, conn).warnings;
console.log(`${robot}: ${r.summary}`);
console.log(`규칙 0 · 1 · 2 · 3.1 · 3.2 · 3.3 · 3.5 · 7.1: 오류 ${r.errors.length} · 경고 ${r.warnings.length}`);
[...r.errors.map((e) => `  ✘ ${e}`), ...r.warnings.map((w) => `  ! ${w}`)].forEach((l) => console.log(l));
console.log(`규칙 4.2 구멍 맞춤 · 출력축 맞춤: 오류 ${h.errors.length}`);
h.errors.slice(0, 30).forEach((e) => console.log(`  ✘ ${e}`));
console.log(`규칙 2.7 축과 프레임 구멍: 경고 ${axle.length}`);
axle.forEach((w) => console.log(`  ! ${w}`));
const wb = checkWheelBolt(A).warnings;
console.log(`규칙 5.3.2 바퀴의 가운데 볼트: 경고 ${wb.length}`);
wb.forEach((w) => console.log(`  ! ${w}`));
process.exit(r.errors.length || h.errors.length ? 1 : 0);
