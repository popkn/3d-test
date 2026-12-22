import { buildFireTruck, EXPLODE } from '../src/fire-truck/assemble.js';
import { SHEETS, TRACK } from '../src/fire-truck/assembly.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'fire-truck', name: '사다리 소방차 로봇', mods: 6 };

const DEG = Math.PI / 180;
const { ladder: LADDER, turn: TURN } = TRACK;
const ROLL_SPEED = 260;     // 바퀴 굴리기 (mm/s)
const UP_SPEED = 45;        // 서보가 사다리를 세우는 빠르기 (°/s). 힘이 들수록 느려진다
const DOWN_SPEED = 35;
const TURN_SPEED = 50;
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)

// 각도와 힘: 드는 힘(kg·cm) = 무게 × 축에서 옆으로 잰 거리. 사다리를 세울수록 그 거리가 줄어든다
const SERVO_MAX = 4;                                               // 서보가 낼 수 있는 힘 (kg·cm)
const FLAT_FORCE = 1.6;                                            // 눕힌 사다리와 빈 바구니를 드는 힘 (도면 생성기의 계산값)
const CELLS = 2, CELL_G = 23;                                      // 바구니에 넣는 AA 건전지 수, 하나의 무게 (g). 그리지 않고 셈에만 쓴다
const reach = (deg) => LADDER.basket * Math.cos(deg * DEG);        // 축에서 바구니까지 옆으로 잰 거리 (mm)
const force = (deg, heavy) => FLAT_FORCE * Math.cos(deg * DEG) + (heavy ? CELLS * CELL_G : 0) * reach(deg) / 10000;
const percent = (deg, heavy) => Math.round(force(deg, heavy) / SERVO_MAX * 100);

const ANGLES = [
  { id: '0', label: '눕히기 0°', ask: '세우면 힘이 어떻게 될까요?' },
  { id: '35', label: '중간 35°', ask: '더 세우면 힘이 어떻게 될까요?' },
  { id: '70', label: '세우기 70°', ask: '눕힐 때와 견주어 보세요.' },
];
const note = (a, heavy) => `바구니가 축에서 옆으로 ${Math.round(reach(Number(a.id)) / 10)} cm 떨어져서 서보 힘의 ${percent(Number(a.id), heavy)}%가 들어요. (계산값) ${a.ask}`;

// target 쪽으로 speed(1초에) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildFireTruck(loadPart, ctx.onProgress, { merge: true });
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
      { port: 'OUT1', label: '세우기 서보', match: /^세우기 서보 OUT1/ },
      { port: 'OUT2', label: '돌림 서보', match: /^돌림 서보 OUT2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '아래 배터리케이스 → CPU 전원', match: /^아래 배터리 \(/ },
      { port: '전원', label: '위 배터리케이스 → CPU 전원', match: /^위 배터리 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'wheels', afterHolder: last('02'), focusPt: new V3(...TRACK.wheels.wheel_FR.pivot),
        name: '★ 바퀴 시험: 바퀴 4개가 함께 앞으로 굴렀다가 돌아온다', short: '02 · ★ 바퀴 시험',
      },
      {
        id: 'turn', afterHolder: last('03'), focusPt: new V3(TURN.axis[0], 80, TURN.axis[1]),
        name: '★ 돌림판 시험: 서보가 돌림판을 오른쪽과 왼쪽으로 돌린다', short: '03 · ★ 돌림판 시험',
      },
      {
        id: 'ladder', afterHolder: last('04'), focusPt: new V3(0, LADDER.axis[1] + 60, LADDER.axis[0] - 60),
        name: '★ 사다리 시험: 서보가 사다리를 세워도 바구니는 똑바로 매달려 있다', short: '04 · ★ 사다리 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setWheels(0, 0); e.setTurn(0); e.setLadder(0); }
      testing = id;
      const k = Math.sin(Math.PI * phase) ** 2;         // 갔다가 제자리로
      if (id === 'wheels') e.setWheels(120 * k, 120 * k);
      if (id === 'turn') e.setTurn(TURN.maxDeg * Math.sin(2 * Math.PI * ease(phase)));
      if (id === 'ladder') e.setLadder(LADDER.maxDeg * k);
    },
  });
  // 첫 구도에 세운 사다리와 옆으로 돌린 사다리까지 들어오게 하고, 아래쪽 조작 패널에 바퀴가 가리지 않게 구도를 올린다
  for (const [up, turn] of [[LADDER.maxDeg, 0], [0, TURN.minDeg], [0, TURN.maxDeg]]) {
    e.setLadder(up);
    e.setTurn(turn);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -115, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = truckFn(e);
  return ad;
}

// 기능 조작: 펼침 = 사다리 각도 고르기 · 출동하기 · 건전지 · 바퀴 · 접힘 = 조절바
function truckFn(e) {
  const start = { angle: '0', heavy: false, roll: false, ladder: 0, turn: 0 };
  const v = { ...start };
  const live = { ladder: 0, turn: 0 };
  let on = false, dist = 0, speed = 0;
  let step = -1, t = 0;                                 // 출동하기: 몇 번째 동작 · 지난 시간

  function moveLadder(deg) {
    v.ladder = deg;
    v.angle = ANGLES.reduce((a, b) => (Math.abs(b.id - deg) < Math.abs(a.id - deg) ? b : a)).id;
  }
  const goLadder = (deg) => () => { moveLadder(deg); return live.ladder === deg; };
  const goTurn = (deg) => () => { v.turn = deg; return live.turn === deg; };
  const STEPS = [
    () => { moveLadder(0); v.turn = 0; return live.ladder === 0 && live.turn === 0; },
    () => { v.roll = t < 1.6; return t >= 1.6 && speed === 0; },
    goLadder(LADDER.maxDeg),
    goTurn(TURN.maxDeg),
    goTurn(TURN.minDeg),
    goTurn(0),
    goLadder(0),
  ];
  function stopShow() {
    if (step >= 0) v.roll = false;
    step = -1; t = 0;
  }

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'angle', label: '사다리 각도', wide: true, options: ANGLES.map((a) => [a.id, a.label]) },
        { type: 'actions', items: [{ id: 'go', label: '불 끄러 출동', hot: true }] },
        { type: 'toggles', items: [{ id: 'heavy', label: `건전지 ${CELLS}개 넣기` }, { id: 'roll', label: '바퀴 굴리기' }] },
        { type: 'note', text: note(ANGLES.find((a) => a.id === v.angle), v.heavy) },
        { type: 'bar', id: 'ladder', label: '사다리', col: 'ca', min: LADDER.minDeg, max: LADDER.maxDeg, step: 1, fmt: (x) => `${Math.round(x)}° 힘 ${percent(x, v.heavy)}%` },
        { type: 'bar', id: 'turn', label: '돌림판', col: 'cb', min: TURN.minDeg, max: TURN.maxDeg, step: 1, fmt: (x) => `${Math.round(x)}°` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'heavy') { v.heavy = !!x; return 'rebuild'; }   // 사다리를 든 채로 견주어 볼 수 있다
      if (id === 'go') { if (step < 0) { step = 0; t = 0; v.roll = false; moveLadder(0); } return 'rebuild'; }
      stopShow();                                       // 직접 조작하면 출동하기를 멈춘다
      if (id === 'angle') { moveLadder(Number(x)); return 'rebuild'; }
      if (id === 'ladder') moveLadder(x);
      if (id === 'turn') v.turn = x;
      if (id === 'roll') v.roll = !!x;
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      if (step >= 0) {
        t += dt;
        if (STEPS[step]()) { step++; t = 0; }
        if (step >= STEPS.length) stopShow();
        moved = true;
      }
      if (live.ladder !== v.ladder) {
        const rate = v.ladder > live.ladder ? UP_SPEED * (1 - force(live.ladder, v.heavy) / SERVO_MAX) : DOWN_SPEED;
        live.ladder = e.setLadder(approach(live.ladder, v.ladder, rate, dt));
        moved = true;
      }
      if (live.turn !== v.turn) {
        live.turn = e.setTurn(approach(live.turn, v.turn, TURN_SPEED, dt));
        moved = true;
      }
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
      ['드는 힘', `${force(live.ladder, v.heavy).toFixed(1)} / ${SERVO_MAX} kg·cm`],
      ['옆으로 잰 거리', `${Math.round(reach(live.ladder))} mm`],
    ],
    busy: () => step >= 0 || speed > 0 || live.ladder !== v.ladder || live.turn !== v.turn,
    exit() {
      stopShow();
      Object.assign(v, start);
      Object.assign(live, { ladder: 0, turn: 0 });
      dist = speed = 0;
      on = false;
      e.reset();
    },
  };
}
