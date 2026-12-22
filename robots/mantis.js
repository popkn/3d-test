import { buildMantis, EXPLODE } from '../src/mantis/assemble.js';
import { SHEETS, TRACK } from '../src/mantis/assembly.js';
import { solveArm } from '../src/mantis/linkage.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'mantis', name: '사마귀 로봇', mods: 7 };

const ARM = TRACK.arm;
const ROLL_SPEED = 260;     // 바퀴 굴리기 (mm/s)
const OUT_SPEED = 130;      // 서보가 앞다리를 뻗는 빠르기 (°/s)
const IN_SPEED = 70;        // 접는 빠르기
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)

// 링크: 서보는 첫 마디만 돌리고, 몸에 걸린 막대가 둘째 마디를 밀고 당긴다. bend = 팔꿈치가 접힌 각 (0° = 일직선)
const RODS = {
  long: { label: '알맞은 막대', len: ARM.rod, min: ARM.minDeg },
  short: { label: '한 구멍 짧게', len: ARM.shortRod, min: ARM.shortMin },
};
const bend = (deg, rod) => (((deg - solveArm(deg, ARM, RODS[rod].len).foreDeg) % 360) + 360) % 360;
const [FOLD, OPEN] = [ARM.maxDeg, ARM.minDeg].map((d) => Math.round(bend(d, 'long')));
const SHORT_FOLD = Math.round(bend(ARM.maxDeg, 'short'));
RODS.long.note = `서보 하나가 ${ARM.maxDeg - ARM.minDeg}° 움직이면 막대가 둘째 마디를 밀어서 팔꿈치가 ${FOLD}°에서 ${OPEN}°까지 펴져요. 막대를 짧게 하면 어떻게 될까요?`;
RODS.short.note = `막대가 짧으면 팔꿈치가 ${SHORT_FOLD}°만 접혀요. 뻗을 때는 막대가 걸려서 서보를 ${ARM.shortMin}°까지만 내릴 수 있어요. 끝까지 안 펴져요.`;

// target 쪽으로 speed(1초에) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildMantis(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.95, 0.45, -1], fit: 1.3, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '왼쪽 앞 바퀴 모터', match: /^왼 앞 구동 모터 M1/ },
      { port: 'M1', label: '왼쪽 뒤 바퀴 모터', match: /^왼 뒤 구동 모터 M1/ },
      { port: 'M2', label: '오른쪽 앞 바퀴 모터', match: /^오른 앞 구동 모터 M2/ },
      { port: 'M2', label: '오른쪽 뒤 바퀴 모터', match: /^오른 뒤 구동 모터 M2/ },
      { port: 'OUT1', label: '앞다리 서보', match: /^앞다리 서보 OUT1/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '앞 배터리케이스 → CPU 전원', match: /^앞 배터리 \(/ },
      { port: '전원', label: '뒤 배터리케이스 → CPU 전원', match: /^뒤 배터리 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'wheels', afterHolder: last('02'), focusPt: new V3(...TRACK.wheels.wheel_FR.pivot),
        name: '★ 바퀴 시험: 바퀴 4개가 함께 앞으로 굴렀다가 돌아온다', short: '02 · ★ 바퀴 시험',
      },
      {
        id: 'arm', afterHolder: last('04'), focusPt: new V3(0, ARM.axis[1] + 40, ARM.axis[0] - 60),
        name: '★ 앞다리 시험: 서보 하나가 두 마디를 함께 뻗었다가 접는다', short: '04 · ★ 앞다리 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setWheels(0, 0); e.setArm(ARM.rest); }
      testing = id;
      const k = Math.sin(Math.PI * phase) ** 2;         // 갔다가 제자리로
      if (id === 'wheels') e.setWheels(120 * k, 120 * k);
      if (id === 'arm') e.setArm(ARM.rest + (ARM.minDeg - ARM.rest) * k);
    },
  });
  // 첫 구도에 끝까지 뻗은 앞다리가 들어오게 하고, 아래쪽 조작 패널에 바퀴가 가리지 않게 구도를 올린다
  e.setArm(ARM.minDeg);
  ad.full.union(partBounds(e.root));
  ad.full.expandByPoint(new V3(0, -115, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = mantisFn(e);
  return ad;
}

// 기능 조작: 펼침 = 막대 길이 실험 · 사냥하기 · 앞다리 · 막대 보기 · 바퀴 · 접힘 = 조절바
function mantisFn(e) {
  const start = { rod: 'long', out: false, link: false, roll: false, arm: ARM.maxDeg, bend: bend(ARM.maxDeg, 'long') };
  const v = { ...start };
  const live = { arm: start.arm, bend: start.bend };
  let on = false, rod = 'long', dist = 0, speed = 0;    // rod: 지금 달린 막대
  let swap = -1;                                        // 막대 바꾸기: -1 = 안 함, 0부터 지난 시간
  let step = -1, t = 0;                                 // 사냥하기: 몇 번째 동작 · 지난 시간

  // 펴는 막대를 파랗게 밝힌다 (막대 보기를 켰거나 막대를 바꾸는 동안)
  const rods = Object.values(e.order).flat().filter((h) => /^펴는 막대 (왼|오른) \(/.test(h.userData.name));
  const glow = () => rods.forEach((h) => setHighlight(h, v.link || swap >= 0));

  const open = () => RODS[v.rod].min;
  function moveArm(deg) { v.arm = Math.max(open(), deg); v.out = v.arm < ARM.maxDeg; }
  const goArm = (deg) => () => { moveArm(deg()); return live.arm === v.arm; };
  const fold = goArm(() => ARM.maxDeg), strike = goArm(open);
  const STEPS = [
    fold,
    () => { v.roll = t < 1.2; return t >= 1.2 && speed === 0; },
    () => t > 0.6,
    strike,
    () => t > 0.25,
    fold,
    strike,
    () => t > 0.6,
    fold,
  ];
  function stopHunt() {
    if (step >= 0) v.roll = false;
    step = -1; t = 0;
  }

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'rod', label: '펴는 막대 길이', wide: true, options: Object.entries(RODS).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'hunt', label: '사냥하기', hot: true }] },
        { type: 'toggles', items: [{ id: 'out', label: '다리 뻗기' }, { id: 'link', label: '막대 보기' }, { id: 'roll', label: '바퀴 굴리기' }] },
        { type: 'note', text: RODS[v.rod].note },
        { type: 'bar', id: 'arm', label: '서보', col: 'ca', min: open(), max: ARM.maxDeg, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'bend', label: '팔꿈치', col: 'cb', min: 0, max: 130, step: 1, fmt: (x) => `${Math.round(x)}°` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'link') { v.link = !!x; glow(); return; }
      if (id === 'bend') return;                        // 읽기만 하는 값
      if (id === 'hunt') { if (step < 0) { step = 0; t = 0; v.roll = false; } return; }
      stopHunt();                                       // 직접 조작하면 사냥하기를 멈춘다
      if (id === 'rod') {                               // 접고 막대를 바꾼 다음 뻗어 본다. 서보 조절바의 범위도 바뀐다
        v.rod = x;
        moveArm(rod === x ? open() : ARM.maxDeg);
        v.out = true;
        return 'rebuild';
      }
      if (id === 'out') moveArm(x ? open() : ARM.maxDeg);
      if (id === 'arm') moveArm(x);
      if (id === 'roll') v.roll = !!x;
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      // 막대 바꾸기: 접은 자세에서 막대를 밝히고, 옮겨 단 다음 끝까지 뻗는다
      if (rod !== v.rod && live.arm === ARM.maxDeg && swap < 0) { swap = 0; glow(); }
      if (swap >= 0) {
        swap += dt;
        if (swap > 0.7 && rod !== v.rod) { rod = v.rod; e.setShortRod(rod === 'short'); }
        if (swap > 1.4) { swap = -1; glow(); if (step < 0) moveArm(open()); }
        moved = true;
      } else if (step >= 0 && rod === v.rod) {
        t += dt;
        if (STEPS[step]()) { step++; t = 0; }
        if (step >= STEPS.length) stopHunt();
        moved = true;
      }
      const target = rod === v.rod && swap < 0 ? v.arm : ARM.maxDeg;
      if (live.arm !== target) {
        live.arm = e.setArm(approach(live.arm, target, target < live.arm ? OUT_SPEED : IN_SPEED, dt));
        moved = true;
      }
      live.bend = v.bend = bend(live.arm, rod);
      const want = v.roll ? ROLL_SPEED : 0;
      if (speed !== want) speed += Math.sign(want - speed) * Math.min(Math.abs(want - speed), ROLL_SPEED * 1.5 * dt);
      if (speed > 0) {
        dist += speed * dt;
        e.setWheels(dist, dist);
        moved = true;
      }
      return moved;
    },
    live,
    stats: () => [
      ['막대', `${e.getRod()} mm`],
      ['팔꿈치', `${Math.round(live.bend)}°`],
    ],
    busy: () => step >= 0 || swap >= 0 || speed > 0 || rod !== v.rod || live.arm !== v.arm,
    exit() {
      stopHunt();
      Object.assign(v, start);
      Object.assign(live, { arm: start.arm, bend: start.bend });
      rod = 'long';
      dist = speed = 0;
      swap = -1;
      on = false;
      glow();
      e.reset();
    },
  };
}
