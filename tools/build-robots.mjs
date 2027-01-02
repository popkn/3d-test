// 완성 로봇 파일 만들기 (parts 브랜치 → main 브랜치 app/robots/)
// 로봇마다 JS 파일 하나: 그 로봇의 조립 데이터 + 쓰인 부품 모델만 (부품 87개 전체가 아님) + 앱 재생기용 어댑터.
// 사용법: node tools/build-robots.mjs [출력 폴더=dist-robots] [--only=<id>,<id>]   (--only: 그 로봇만 만든다)
// 새 로봇: robots/<id>.js (meta · makeAdapter) 를 만들고 아래 ROBOTS에 부품 목록 함수를 추가한다.
import { execFileSync } from 'node:child_process';
import { readFileSync, writeFileSync, mkdirSync, rmSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { resolve, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const only = args.filter((a) => a.startsWith('--only=')).flatMap((a) => a.slice(7).split(','));
const out = resolve(args.find((a) => !a.startsWith('--')) || resolve(root, 'dist-robots'));
const gen = resolve(root, 'robots/.gen');
const imp = (p) => import(pathToFileURL(resolve(root, p)).href);

const ROBOTS = {
  eagle: async () => (await imp('src/eagle/assembly.js')).default.map((a) => a.id),
  bot: async () => (await imp('src/battlebot/assembly.js')).default.map((a) => a.id),
  hammer: async () => (await imp('src/hammer/assembly.js')).default.map((a) => a.id),
  elephant: async () => (await imp('src/elephant/assembly.js')).default.map((a) => a.id),
  excavator: async () => (await imp('src/excavator/assembly.js')).default.map((a) => a.id),
  turtle: async () => (await imp('src/turtle/assembly.js')).default.map((a) => a.id),
  crocodile: async () => (await imp('src/crocodile/assembly.js')).default.map((a) => a.id),
  penguin: async () => (await imp('src/penguin/assembly.js')).default.map((a) => a.id),
  windmill: async () => (await imp('src/windmill/assembly.js')).default.map((a) => a.id),
  helicopter: async () => (await imp('src/helicopter/assembly.js')).default.map((a) => a.id),
  puppy: async () => (await imp('src/puppy/assembly.js')).default.map((a) => a.id),
  shark: async () => (await imp('src/shark/assembly.js')).default.map((a) => a.id),
  ladybug: async () => (await imp('src/ladybug/assembly.js')).default.map((a) => a.id),
  orca: async () => (await imp('src/orca/assembly.js')).default.map((a) => a.id),
  butterfly: async () => (await imp('src/butterfly/assembly.js')).default.map((a) => a.id),
  'treasure-chest': async () => (await imp('src/treasure-chest/assembly.js')).default.map((a) => a.id),
  forklift: async () => (await imp('src/forklift/assembly.js')).default.map((a) => a.id),
  'long-neck-dino': async () => (await imp('src/long-neck-dino/assembly.js')).default.map((a) => a.id),
  'fishing-bear': async () => (await imp('src/fishing-bear/assembly.js')).default.map((a) => a.id),
  'fire-truck': async () => (await imp('src/fire-truck/assembly.js')).default.map((a) => a.id),
  'scissor-lift': async () => (await imp('src/scissor-lift/assembly.js')).default.map((a) => a.id),
  mantis: async () => (await imp('src/mantis/assembly.js')).default.map((a) => a.id),
  'drum-panda': async () => (await imp('src/drum-panda/assembly.js')).default.map((a) => a.id),
  caterpillar: async () => (await imp('src/caterpillar/assembly.js')).default.map((a) => a.id),
  crab: async () => (await imp('src/crab/assembly.js')).default.map((a) => a.id),
  carousel: async () => (await imp('src/carousel/assembly.js')).default.map((a) => a.id),
  spider: async () => (await imp('src/spider/assembly.js')).default.map((a) => a.id),
  drawbridge: async () => (await imp('src/drawbridge/assembly.js')).default.map((a) => a.id),
  wiper: async () => (await imp('src/wiper/assembly.js')).default.map((a) => a.id),
  peacock: async () => (await imp('src/peacock/assembly.js')).default.map((a) => a.id),
  'gripper-carrier': async () => (await imp('src/gripper-carrier/assembly.js')).default.map((a) => a.id),
  'clay-press': async () => (await imp('src/clay-press/assembly.js')).default.map((a) => a.id),
  // 실험에만 쓰는 부품(소4)이 있어 함께 담는다
  'steering-car': async () => { const m = await imp('src/steering-car/assembly.js'); return [...m.default, ...m.EXPERIMENT].map((a) => a.id); },
  'wave-boat': async () => (await imp('src/wave-boat/assembly.js')).default.map((a) => a.id),
  'drawing-robot': async () => (await imp('src/drawing-robot/assembly.js')).default.map((a) => a.id),
  chameleon: async () => { const m = await imp('src/chameleon/assembly.js'); return [...m.default, ...m.EXPERIMENT].map((a) => a.id); },
  'sorting-conveyor': async () => (await imp('src/sorting-conveyor/assembly.js')).default.map((a) => a.id),
  'palletizer-arm': async () => (await imp('src/palletizer-arm/assembly.js')).default.map((a) => a.id),
  'three-finger-gripper': async () => { const m = await imp('src/three-finger-gripper/assembly.js'); return [...m.default, ...m.EXPERIMENT].map((a) => a.id); },
  'robot-hand': async () => (await imp('src/robot-hand/assembly.js')).default.map((a) => a.id),
  'playing-cat': async () => { const m = await imp('src/playing-cat/assembly.js'); return [...m.default, ...m.EXPERIMENT].map((a) => a.id); },
  'walking-horse': async () => { const m = await imp('src/walking-horse/assembly.js'); return [...m.default, ...m.EXPERIMENT].map((a) => a.id); },
  'vending-machine': async () => { const m = await imp('src/vending-machine/assembly.js'); return [...m.default, ...m.EXPERIMENT].map((a) => a.id); },
  'bottle-opener': async () => { const m = await imp('src/bottle-opener/assembly.js'); return [...m.default, ...m.EXPERIMENT].map((a) => a.id); },
  'transformer-robot': async () => { const m = await imp('src/transformer-robot/assembly.js'); return [...m.default, ...m.EXPERIMENT].map((a) => a.id); },
  'feeling-hand': async () => { const m = await imp('src/feeling-hand/assembly.js'); return [...m.default, ...m.EXPERIMENT].map((a) => a.id); },
  'stair-climber': async () => { const m = await imp('src/stair-climber/assembly.js'); return [...m.default, ...m.EXPERIMENT].map((a) => a.id); },
  'biped-walker': async () => { const m = await imp('src/biped-walker/assembly.js'); return [...m.default, ...m.EXPERIMENT].map((a) => a.id); },
  'cube-solver': async () => (await imp('src/cube-solver/assembly.js')).default.map((a) => a.id),
  'warehouse-sorter': async () => (await imp('src/warehouse-sorter/assembly.js')).default.map((a) => a.id),
  'tictactoe-player': async () => { const m = await imp('src/tictactoe-player/assembly.js'); return [...m.default, ...m.EXPERIMENT].map((a) => a.id); },
  'walk-learner': async () => (await imp('src/walk-learner/assembly.js')).default.map((a) => a.id),
  'swing-rider': async () => (await imp('src/swing-rider/assembly.js')).default.map((a) => a.id),
  'rps-player': async () => (await imp('src/rps-player/assembly.js')).default.map((a) => a.id),
  'plane-launcher': async () => (await imp('src/plane-launcher/assembly.js')).default.map((a) => a.id),
  'claw-spring': async () => (await imp('src/claw-spring/assembly.js')).default.map((a) => a.id),
  'claw-servo': async () => (await imp('src/claw-servo/assembly.js')).default.map((a) => a.id),
  'easy-plane-launcher': async () => (await imp('src/easy-plane-launcher/assembly.js')).default.map((a) => a.id),
  'wheel-plane-launcher': async () => (await imp('src/wheel-plane-launcher/assembly.js')).default.map((a) => a.id),
  'wheel-plane-robot': async () => (await imp('src/wheel-plane-robot/assembly.js')).default.map((a) => a.id),
  'robot-glove': async () => (await imp('src/robot-glove/assembly.js')).default.map((a) => a.id),
  'hero-mask': async () => (await imp('src/hero-mask/assembly.js')).default.map((a) => a.id),
  'toy-chainsaw': async () => (await imp('src/toy-chainsaw/assembly.js')).default.map((a) => a.id),
  owl: async () => (await imp('src/owl/assembly.js')).default.map((a) => a.id),
  'street-sweeper': async () => (await imp('src/street-sweeper/assembly.js')).default.map((a) => a.id),
  'ice-cream-truck': async () => (await imp('src/ice-cream-truck/assembly.js')).default.map((a) => a.id),
  'buggy-monster': async () => (await imp('src/buggy-monster/assembly.js')).default.map((a) => a.id),
  lighthouse: async () => (await imp('src/lighthouse/assembly.js')).default.map((a) => a.id),
  snowflake: async () => (await imp('src/snowflake/assembly.js')).default.map((a) => a.id),
  'easy-formula-car': async () => (await imp('src/easy-formula-car/assembly.js')).default.map((a) => a.id),
  'pinwheel-garden': async () => (await imp('src/pinwheel-garden/assembly.js')).default.map((a) => a.id),
  'cube-solver-v2': async () => (await imp('src/cube-solver-v2/assembly.js')).default.map((a) => a.id),
  'engine-v2': async () => (await imp('src/engine-v2/assembly.js')).default.map((a) => a.id),
  'engine-v6': async () => (await imp('src/engine-v6/assembly.js')).default.map((a) => a.id),
  'formula-car': async () => (await imp('src/formula-car/assembly.js')).default.map((a) => a.id),
  'formula-car': async () => (await imp('src/formula-car/assembly.js')).default.map((a) => a.id),
  train: async () => {
    const { A } = (await imp('src/train/tree.js')).buildTrainTree();
    return [...A.parts.map((p) => p.pid), ...A.fastens.flatMap((f) => [f.item, f.nut]).filter(Boolean)];
  },
  bigbot: async () => (await imp('src/bigbot/assembly.js')).default.map((a) => a.id),
  gatling: async () => (await imp('src/gatling/assembly.js')).default.map((a) => a.id),
  scorpion: async () => (await imp('src/scorpion/assembly.js')).default.map((a) => a.id),
  mechlab: async () => (await imp('src/servolab/assemble.js')).SERVOLAB_PART_IDS,
  motorlab: async () => (await imp('src/motor1/build.js')).PART_IDS,
  motormech: async () => (await imp('src/motormech/build.js')).ALL_PART_IDS,
  combolab: async () => (await imp('src/combo/build.js')).PART_IDS,
  dualservo: async () => (await imp('src/servolab/assemble.js')).SERVOLAB_PART_IDS,
  servomech: async () => (await imp('src/servolab/assemble.js')).STAND_PART_IDS,
  engine: async () => (await imp('src/engine/assembly.js')).ENGINE_PART_IDS,
};

// 로봇 파일 한도 (main 브랜치 docs/stage4-optimization.md). 넘는 로봇만 줄여서 다른 로봇의 버전은 바뀌지 않는다
const MAX_BYTES = 300 * 1024;
// 조립 데이터에서 되풀이되는 부품 번호(id) · 이름(n) · 체결 설명(h) 글을 변수 하나로 묶는다. 값은 그대로다
const TEXTS = /([{,](?:id|n|h):)("[^"\\\n]*")/g;
// 그래도 넘으면 되풀이되는 방향과 크기(up · xdir · exp · z)의 배열도 묶는다. 조립 코드는 이 배열을 읽기만 한다
const ARRAYS = /([{,](?:up|xdir|exp|z):)(\[[-\d.,e]+\])/g;
function hoistStrings(code, field = TEXTS, mark = '_') {
  const count = new Map();
  for (const [, , text] of code.matchAll(field)) count.set(text, (count.get(text) || 0) + 1);
  const names = new Map();
  for (const [text, n] of count) {
    const name = `$${names.size.toString(36)}${mark}`;
    if (code.includes(name)) throw new Error('이미 쓰인 이름: ' + name);
    const size = Buffer.byteLength(text), used = name.length;
    if (n * (size - used) > size + used + 2) names.set(text, name);
  }
  if (!names.size) return code;
  const vars = [...names].map(([text, name]) => `${name}=${text}`).join(',');
  return `var ${vars};\n` + code.replace(field, (all, key, text) => (names.has(text) ? key + names.get(text) : all));
}

rmSync(gen, { recursive: true, force: true });
mkdirSync(gen, { recursive: true });
mkdirSync(out, { recursive: true });
const index = { updated: new Date().toISOString(), robots: [] };
for (const [id, partsOf] of Object.entries(ROBOTS)) {
  if (only.length && !only.includes(id)) continue;
  const ids = [...new Set(await partsOf())].sort();
  // 쓰인 부품만 정적으로 불러오는 loadPart
  writeFileSync(resolve(gen, `${id}.parts.js`), ids.map((p, i) => `import { build as b${i} } from '../../src/catalog/parts/${p}/model.js';`).join('\n')
    + `\nconst P = { ${ids.map((p, i) => `'${p}': { build: b${i} }`).join(', ')} };\nexport async function loadPart(id) { if (!P[id]) throw new Error('로봇 파일에 없는 부품: ' + id); return P[id]; }\n`);
  writeFileSync(resolve(gen, `${id}.entry.js`), readFileSync(resolve(root, `robots/${id}.js`), 'utf8').replaceAll("'virtual:parts'", `'./${id}.parts.js'`).replaceAll(/'\.\/(lib|drive|driver|small-car)\.js'/g, "'../$1.js'").replaceAll("'../src/", "'../../src/"));
  const file = resolve(out, `${id}.js`);
  execFileSync('npx', ['--yes', 'esbuild@0.25.0', resolve(gen, `${id}.entry.js`), '--bundle', '--format=esm', '--minify', '--charset=utf8', '--external:three', '--external:three/addons/*', '--log-level=warning', `--outfile=${file}`], { cwd: root, stdio: 'inherit' });
  let code = readFileSync(file, 'utf8');
  if (Buffer.byteLength(code) > MAX_BYTES) {
    const before = Buffer.byteLength(code);
    code = hoistStrings(code);
    if (Buffer.byteLength(code) > MAX_BYTES) code = hoistStrings(code, ARRAYS, '$');
    writeFileSync(file, code);
    console.log(`${id}: 한도 ${MAX_BYTES / 1024} KB를 넘어 되풀이되는 글을 묶음 (${Math.round(before / 1024)} → ${Math.round(Buffer.byteLength(code) / 1024)} KB)`);
  }
  const m = (await import(pathToFileURL(file).href + `?v=${Date.now()}`)).meta;   // 만든 파일에서 이름 · 모듈 수
  index.robots.push({ ...m, file: `${id}.js`, version: createHash('sha1').update(code).digest('hex').slice(0, 10), size: code.length, parts: ids.length });
  console.log(`${id}: 부품 ${ids.length}종 · ${(code.length / 1024).toFixed(0)} KB`);
}
writeFileSync(resolve(out, 'index.json'), JSON.stringify(index, null, 2) + '\n');
rmSync(gen, { recursive: true, force: true });
console.log(`완성 로봇 ${index.robots.length}개 → ${out}`);
