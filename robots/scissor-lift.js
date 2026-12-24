import { buildScissorLift, EXPLODE } from '../src/scissor-lift/assemble.js';
import { SHEETS, TRACK } from '../src/scissor-lift/assembly.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'scissor-lift', name: '고소작업차 로봇', mods: 6 };

const DEG = Math.PI / 180;
const LIFT = TRACK.lift;
const ROLL_SPEED = 260;     // 바퀴 굴리기 (mm/s). 발판을 올린 채로는 천천히 달린다
const SLOW = 0.35;
const UP_SPEED = 35;        // 서보가 발판을 올리는 빠르기 (°/s). 힘이 들수록 느려진다
const DOWN_SPEED = 25;
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)

// X자 링크: 서보가 막대를 세우면 한 층이 막대 길이 × sin(각도)만큼 높아진다. 두 층이 똑같이 펴진다
const LOW_TOP = 136.4;                                             // 내린 자세에서 발판 윗면 높이 (mm, 도면 생성기의 값)
const rise = (deg, floors) => floors * LIFT.len * (Math.sin(deg * DEG) - Math.sin(LIFT.minDeg * DEG));
const height = (deg) => LOW_TOP + rise(deg, 2);
const RISE = [1, 2].map((n) => Math.round(rise(LIFT.maxDeg, n)));  // 끝까지 올렸을 때 1층, 2층 위쪽 핀이 올라간 높이

// 드는 힘(kg·cm). 막대가 누울수록 크다. 건전지는 그리지 않고 셈에만 쓴다
const SERVO_MAX = 4;                                               // 서보가 낼 수 있는 힘
const EMPTY_FORCE = 2.75;                                          // 막대가 수평일 때 빈 발판과 링크를 드는 힘 (도면 생성기의 계산값)
const CELL_G = 23;                                                 // AA 건전지 하나 (g)
const force = (deg, heavy) => (EMPTY_FORCE + (heavy ? CELL_G * 2 * LIFT.len / 10000 : 0)) * Math.cos(deg * DEG);
const percent = (x) => Math.round(x / SERVO_MAX * 100);

const FLOORS = {
  all: { label: '전체', bars: [], note: '서보 하나가 막대를 세우면 X자 두 층이 똑같이 펴져서 발판이 늘 수평이에요. 1층과 2층을 눌러 높이를 견주어 보세요.' },
  one: { label: '1층', bars: ['up1', 'dn1'], note: `파란 막대가 1층이에요. 끝까지 올리면 1층의 위쪽 핀이 ${RISE[0]} mm 올라가요. (계산값) 2층은 얼마나 올라갈까요?` },
  two: { label: '2층', bars: ['up2', 'dn2'], note: `파란 막대가 2층이에요. 2층의 위쪽 핀은 ${RISE[1]} mm 올라가요. (계산값) 1층의 두 배예요. 서보 각도는 똑같아요.` },
};

// target 쪽으로 speed(1초에) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildScissorLift(loadPart, ctx.onProgress, { merge: true });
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
      { port: 'OUT1', label: '올리기 서보', match: /^올리기 서보 OUT1/ },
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
        id: 'lift', afterHolder: last('05'), focusPt: new V3(0, LIFT.axis[1] + 60, 0),
        name: '★ 발판 시험: 서보가 X자 두 층을 함께 펴서 발판을 수평으로 올린다', short: '05 · ★ 발판 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setWheels(0, 0); e.setLift(LIFT.rest); }
      testing = id;
      const k = Math.sin(Math.PI * phase) ** 2;         // 갔다가 제자리로
      if (id === 'wheels') e.setWheels(120 * k, 120 * k);
      if (id === 'lift') e.setLift(LIFT.rest + (LIFT.maxDeg - LIFT.rest) * k);
    },
  });
  // 첫 구도에 끝까지 올린 발판이 들어오게 하고, 아래쪽 조작 패널에 바퀴가 가리지 않게 구도를 올린다
  e.setLift(LIFT.maxDeg);
  ad.full.union(partBounds(e.root));
  ad.full.expandByPoint(new V3(0, -115, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = liftFn(e);
  return ad;
}

// 기능 조작: 펼침 = 층 고르기 · 높은 곳 일하기 · 발판 · 건전지 · 바퀴 · 접힘 = 조절바
function liftFn(e) {
  const start = { floor: 'all', up: false, heavy: false, roll: false, lift: LIFT.minDeg, force: force(LIFT.minDeg, false) };
  const v = { ...start };
  const live = { lift: start.lift, force: start.force };
  let on = false, dist = 0, speed = 0;
  let step = -1, t = 0;                                 // 높은 곳 일하기: 몇 번째 동작 · 지난 시간

  // 고른 층의 막대를 파랗게 밝힌다
  const links = Object.values(e.order).flat().filter((h) => /막대 (왼|오른)/.test(h.userData.name));
  const show = (bars) => links.forEach((h) => setHighlight(h, bars.some((k) => h.parent === e.pivots[k])));

  function moveLift(deg) { v.lift = deg; v.up = deg > LIFT.minDeg; }
  const goLift = (deg) => () => { moveLift(deg); return live.lift === deg; };
  const STEPS = [
    goLift(LIFT.minDeg),
    () => { v.roll = t < 1.6; return t >= 1.6 && speed === 0; },
    goLift(LIFT.maxDeg),
    () => t > 1.5,
    goLift(LIFT.minDeg),
  ];
  function stopWork() {
    if (step >= 0) v.roll = false;
    step = -1; t = 0;
  }

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'floor', label: 'X자 링크 살펴보기', wide: true, options: Object.entries(FLOORS).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'work', label: '높은 곳에서 일하기', hot: true }] },
        { type: 'toggles', items: [{ id: 'up', label: '발판 올리기' }, { id: 'heavy', label: '건전지 싣기' }, { id: 'roll', label: '바퀴 굴리기' }] },
        { type: 'note', text: FLOORS[v.floor].note },
        { type: 'bar', id: 'lift', label: '발판', col: 'ca', min: LIFT.minDeg, max: LIFT.maxDeg, step: 1, fmt: (x) => `${Math.round(x)}° ${Math.round(height(x))} mm` },
        { type: 'bar', id: 'force', label: '드는 힘', col: 'cb', min: 0, max: SERVO_MAX, step: 0.1, fmt: (x) => `${percent(x)}%` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'floor') { v.floor = x; show(FLOORS[x].bars); return 'rebuild'; }
      if (id === 'heavy') { v.heavy = !!x; return; }    // 발판을 올린 채로 견주어 볼 수 있다
      if (id === 'force') return;                       // 읽기만 하는 값
      if (id === 'work') { if (step < 0) { step = 0; t = 0; v.roll = false; } return; }
      stopWork();                                       // 직접 조작하면 일하기를 멈춘다
      if (id === 'up') moveLift(x ? LIFT.maxDeg : LIFT.minDeg);
      if (id === 'lift') moveLift(x);
      if (id === 'roll') v.roll = !!x;
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      if (step >= 0) {
        t += dt;
        if (STEPS[step]()) { step++; t = 0; }
        if (step >= STEPS.length) stopWork();
        moved = true;
      }
      if (live.lift !== v.lift) {
        const rate = v.lift > live.lift ? UP_SPEED * (1.2 - live.force / SERVO_MAX) : DOWN_SPEED;
        live.lift = e.setLift(approach(live.lift, v.lift, rate, dt));
        moved = true;
      }
      live.force = v.force = force(live.lift, v.heavy);
      const want = v.roll ? ROLL_SPEED * (live.lift > LIFT.minDeg ? SLOW : 1) : 0;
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
      ['발판 높이', `${Math.round(height(live.lift))} mm`],
      ['드는 힘', `${live.force.toFixed(1)} / ${SERVO_MAX} kg·cm`],
    ],
    busy: () => step >= 0 || speed > 0 || live.lift !== v.lift,
    exit() {
      stopWork();
      Object.assign(v, start);
      Object.assign(live, { lift: start.lift, force: start.force });
      dist = speed = 0;
      on = false;
      show([]);
      e.reset();
    },
  };
}
