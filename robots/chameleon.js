import { buildChameleon, EXPLODE } from '../src/chameleon/assemble.js';
import { SHEETS, TRACK } from '../src/chameleon/assembly.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'chameleon', name: '카멜레온', mods: 8 };

const T = TRACK.tongue;
const OUT = T.out - T.in;                               // 혀를 다 내밀 때까지 서보가 도는 각 (°). 0 = 접음
const ROLL_SPEED = 0.4 * 130 / 60 * Math.PI * 2 * TRACK.wheelR;   // 바퀴 굴리기: DC 모터 130 rpm의 40% (mm/s)
const PUSH_SPEED = 90;      // 혀를 내밀고 접는 서보 빠르기 (°/s)
const AIM_SPEED = 40;       // 옆으로 겨누는 빠르기 (°/s)
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const SWAP_TIME = 2.4;      // 막대를 잇거나 떼는 동안 강조해서 보여 주는 시간 (초)

// 실험: X자 막대의 칸 수
const [LEN2, LEN3] = [TRACK.reachMm[2], TRACK.reachMm[3]];
const CELLS = {
  two: { label: 'X자 2칸', note: `서보는 ${OUT}°만 도는데 혀는 ${LEN2[1] - LEN2[0]} mm나 늘어나요(계산값). X자 막대를 한 칸 더 이으면 얼마나 더 길어질까요?` },
  three: { label: 'X자 3칸', note: `서보는 똑같이 도는데 ${LEN3[1] - LEN3[0]} mm 늘어나요(계산값). 한 칸에 약 40 mm씩 더해져요. 대신 혀가 더 처지고 흔들려요.` },
};
// 자동 동작: push = 내미는 각, aim = 두 서보의 차이 (°), hold = 그 자세로 멈추는 시간 (초)
const MOVES = {
  lick: [{ push: OUT, aim: 0, hold: 0.5 }, { push: 0, aim: 0 }],
  look: [
    { push: OUT, aim: 0 }, { push: OUT, aim: T.aim, hold: 0.4 }, { push: OUT, aim: -T.aim, hold: 0.4 },
    { push: OUT, aim: 0 }, { push: 0, aim: 0 },         // 접을 때는 두 각도를 먼저 같게 맞춘다
  ],
};
const SIDE_MAX = 40;        // 옆으로 조절바의 끝 (mm)
const ADDED = ['l2', 'r2'], BARS = ['armL', 'armR', 'l0', 'r0', 'l1', 'r1', 'tipL', 'tipR', ...ADDED];

// 내민 각과 두 서보의 차이를 왼 · 오른 서보 각도로
const arms = (push, aim) => [T.in + Math.max(0, push - Math.max(0, aim)), T.in + Math.max(0, push - Math.max(0, -aim))];

// target 쪽으로 speed(1초에) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildChameleon(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.5, 0.55, -1], fit: 1.2, minDist: 20 },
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
      { port: 'OUT1', label: '왼쪽 혀 서보', match: /^혀 서보 왼 OUT1/ },
      { port: 'OUT2', label: '오른쪽 혀 서보', match: /^혀 서보 오른 OUT2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '앞 배터리케이스 → CPU 전원', match: /^앞 배터리 \(/ },
      { port: '전원', label: '뒤 배터리케이스 → CPU 전원', match: /^뒤 배터리 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'wheels', afterHolder: last('02'), focusPt: new V3(...TRACK.wheels.wheel_FR.pivot),
        name: '★ 바퀴 시험: 모터 네 개가 바퀴를 하나씩 돌린다', short: '02 · ★ 바퀴 시험',
      },
      {
        id: 'tongue', afterHolder: last('04'), focusPt: new V3(0, T.y, T.servo[1] - T.arm),
        name: '★ 혀 시험: 서보 두 개가 X자 막대를 오므려 혀를 길게 내민다', short: '04 · ★ 혀 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setWheels(0, 0); e.setTongue(T.in, T.in); }
      testing = id;
      const k = Math.sin(Math.PI * phase) ** 2;         // 갔다가 제자리로
      if (id === 'wheels') e.setWheels(120 * k, 120 * k);
      if (id === 'tongue') e.setTongue(T.in + OUT * k, T.in + OUT * k);
    },
  });
  // 첫 구도에 다 내민 혀(3칸)까지 들어오게 하고, 아래쪽 조작 패널에 바퀴가 가리지 않게 구도를 올린다
  e.setExperiment(true);
  e.setTongue(T.out, T.out);
  ad.full.union(partBounds(e.root));
  ad.full.expandByPoint(new V3(0, -90, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = tongueFn(e);
  return ad;
}

// 기능 조작: 펼침 = X자 칸 수 실험 · 혀 내밀기 · 겨누기 · 막대 보기 · 바퀴 · 접힘 = 조절바
function tongueFn(e) {
  const start = { cells: 'two', roll: false, show: false, push: 0, aim: 0, len: LEN2[0], side: 0 };
  const v = { ...start };
  const live = { push: 0, aim: 0, len: LEN2[0], side: 0 };
  const want = { push: 0, aim: 0 };                     // 두 서보가 갈 자세
  let on = false, cells = 'two';                        // cells: 지금 이어진 칸 수
  let swap = -1;                                        // 막대 잇기: -1 = 안 함, 0부터 지난 시간
  let move = null, step = 0, clock = 0;                 // 자동 동작 · 몇 번째 자세 · 그 자세로 멈춘 시간 (초)
  let dist = 0, speed = 0;
  const lit = new Map();

  function show() {
    for (const k of BARS) {
      const x = swap >= 0 ? ADDED.includes(k) : v.show;
      if (!!lit.get(k) !== x) { lit.set(k, x); setHighlight(e.pivots[k], x); }
    }
  }
  const target = (push, aim) => { want.push = v.push = push; want.aim = v.aim = aim; };
  function place() {
    const { tip } = e.setTongue(...arms(live.push, live.aim));
    v.side = live.side = tip[0];
    v.len = live.len = tip[1];
  }

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'cells', label: '혀를 이루는 X자 막대', wide: true, options: Object.entries(CELLS).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'lick', label: '혀 내밀기', hot: true }, { id: 'look', label: '좌우로 겨누기' }] },
        { type: 'toggles', items: [{ id: 'show', label: '막대 보기' }, { id: 'roll', label: '바퀴 굴리기' }] },
        { type: 'note', text: CELLS[v.cells].note },
        { type: 'bar', id: 'push', label: '두 서보', col: 'ca', min: 0, max: OUT, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'aim', label: '두 서보 차이', col: 'cb', min: -T.aim, max: T.aim, step: 1, fmt: (x) => `${Math.abs(Math.round(x))}°` },
        { type: 'bar', id: 'len', label: '혀 길이', col: 'ca', min: LEN2[0], max: LEN3[1], step: 1, fmt: (x) => `${Math.round(x)} mm` },
        { type: 'bar', id: 'side', label: '옆으로', col: 'cb', min: -SIDE_MAX, max: SIDE_MAX, step: 1, fmt: (x) => `${Math.abs(Math.round(x))} mm` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'len' || id === 'side') return;        // 혀 끝 자리는 보여 주기만 한다
      if (id === 'show') { v.show = !!x; show(); return; }
      if (id === 'roll') { v.roll = !!x; return; }
      move = null;                                      // 직접 조작하면 자동 동작을 멈춘다
      if (MOVES[id]) { move = MOVES[id]; step = clock = 0; return; }
      if (id === 'cells') { v.cells = x; move = MOVES.lick; step = clock = 0; return 'rebuild'; }   // 막대를 바꾼 다음 내밀어 보여 준다
      if (id === 'push') target(x, want.aim);
      if (id === 'aim') target(want.push < T.aim ? OUT : want.push, x);   // 접은 혀는 겨눌 수 없어서 먼저 내민다
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      const change = cells !== v.cells || swap >= 0;    // 막대는 혀를 접은 다음에 바꾼다
      if (change && live.push === 0 && live.aim === 0) {
        if (swap < 0) { swap = 0; show(); }
        swap += dt;
        if (swap > SWAP_TIME / 2 && cells !== v.cells) { cells = v.cells; e.setExperiment(cells === 'three'); }
        if (swap > SWAP_TIME) { swap = -1; show(); }
        moved = true;
      } else if (move && !change) {
        const m = move[step];
        target(m.push, m.aim);
        if (live.push === m.push && live.aim === m.aim) {
          clock += dt;
          if (clock >= (m.hold || 0)) { clock = 0; if (++step >= move.length) move = null; }
        }
      }
      const goal = change ? { push: 0, aim: 0 } : want;
      if (live.push !== goal.push || live.aim !== goal.aim) {
        live.aim = approach(live.aim, goal.aim, AIM_SPEED, dt);
        live.push = approach(live.push, goal.push, PUSH_SPEED, dt);
        moved = true;
      }
      const go = v.roll ? ROLL_SPEED : 0;
      if (speed !== go) speed += Math.sign(go - speed) * Math.min(Math.abs(go - speed), 2 * ROLL_SPEED * dt);
      dist += speed * dt;
      if (speed !== 0) moved = true;
      if (moved) { place(); e.setWheels(dist, dist); }
      return moved;
    },
    live,
    stats: () => [
      ['두 서보', arms(live.push, live.aim).map((x) => `${Math.round(x)}°`).join(' · ')],
      ['혀', `${Math.round(live.len)} mm`],
      ['바퀴', `${(speed / 1000).toFixed(2)} m/s`],
    ],
    busy: () => !!move || swap >= 0 || cells !== v.cells || speed !== 0 || v.roll || live.push !== want.push || live.aim !== want.aim,
    exit() {
      move = null;
      Object.assign(v, start);
      Object.assign(live, { push: 0, aim: 0 });
      want.push = want.aim = 0;
      dist = speed = step = clock = 0;
      cells = 'two';
      swap = -1;
      on = false;
      show();
      e.reset();
      place();
    },
  };
}
