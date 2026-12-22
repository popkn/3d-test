import { buildRobotHand, EXPLODE } from '../src/robot-hand/assemble.js';
import { SHEETS, TRACK } from '../src/robot-hand/assembly.js';
import { SHAPES } from '../src/robot-hand/linkage.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'robot-hand', name: '로봇 손', mods: 6 };

const T = TRACK.hand;
const SPEED = 110;          // 두 서보 빠르기 (°/s)
const SHAKE = 18;           // 가위바위보 앞에 손을 흔드는 각 (°)
const SHOW_TIME = 3;        // 낸 손을 보여 주는 시간 (초)
const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const STOPS = { open: '폄', half: '절반', close: '쥠' };   // 서보가 멈추는 자리 (각도는 TRACK.hand)
const KEYS = Object.keys(STOPS);
const NAMES = { rock: '바위', scissors: '가위', paper: '보', four: '네 번째' };
const RODS = ['crank', 'rod', 'c1', 'c2', 'trod'];      // 서보의 힘을 마디까지 보내는 막대

// 서보에 넣는 값: 허브를 반 바퀴 돌려 끼워서, 팔 각도에서 180°를 뺀 값 (서보는 0 ~ 180°만 돈다)
const servoText = (x) => `${Math.round(x - 180)}°`;
// 두 서보의 자리 → 모양 이름
const nameOf = (a, b) => NAMES[Object.keys(SHAPES).find((k) => SHAPES[k][0] === a && SHAPES[k][1] === b)] || '중간 모양';
const nearest = (d) => KEYS.reduce((m, k) => (Math.abs(T[k] - d) < Math.abs(T[m] - d) ? k : m));

export async function makeAdapter(ctx) {
  const e = await buildRobotHand(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.5, 0.45, -1], fit: 1.3, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'OUT1', label: '서보 1 (검지 · 중지)', match: /^검지 묶음 서보 OUT1/ },
      { port: 'OUT2', label: '서보 2 (엄지 · 약지 · 새끼)', match: /^약지 묶음 서보 OUT2/ },
      { port: 'IN1', label: '접촉 센서 (시작 단추)', match: /^시작 단추 \(/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '왼쪽 배터리케이스 → CPU 전원', match: /^배터리 왼 \(/ },
      { port: '전원', label: '오른쪽 배터리케이스 → CPU 전원', match: /^배터리 오른 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'first', afterHolder: last('02'), focusPt: new V3(45, T.root[0], T.root[1]),
        name: '★ 검지 · 중지 시험: 서보 하나가 두 손가락을 함께 굽힌다', short: '02 · ★ 검지 · 중지 시험',
      },
      {
        id: 'second', afterHolder: last('04'), focusPt: new V3(0, T.root[0], T.root[1]),
        name: '★ 약지 · 새끼 · 엄지 시험: 서보 하나가 세 손가락을 함께 굽힌다', short: '04 · ★ 약지 · 새끼 · 엄지 시험',
      },
      {
        id: 'game', afterHolder: last('06'), focusPt: new V3(0, T.root[0], T.root[1]),
        name: '★ 가위바위보 시험: 바위, 가위, 보를 차례로 만든다', short: '06 · ★ 가위바위보 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) e.setServos(T.open, T.open);
      testing = id;
      const d = T.open + (T.close - T.open) * Math.sin(Math.PI * phase) ** 2;   // 갔다가 제자리로
      if (id === 'first') e.setServos(d, T.open);
      if (id === 'second') e.setServos(T.open, d);
      if (id === 'game') {                              // 보 → 바위 → 가위 → 보. 모양마다 잠깐 멈춘다
        const list = ['paper', 'rock', 'scissors', 'paper'].map((k) => SHAPES[k].map((s) => T[s]));
        const q = Math.min(phase, 0.9999) * 3, i = Math.floor(q), k = ease((q - i) / 0.6);
        e.setServos(...list[i].map((a, n) => a + (list[i + 1][n] - a) * k));
      }
    },
  });
  // 첫 구도에 접은 손가락까지 들어오게 하고, 아래쪽 조작 패널에 받침이 가리지 않게 구도를 올린다
  for (const d of [T.half, T.close]) {
    e.setServos(d, d);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -300, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = handFn(e);
  return ad;
}

// 기능 조작: 펼침 = 두 서보의 자리 · 가위바위보 · 모든 모양 · 막대 보기 · 접힘 = 조절바
function handFn(e) {
  const start = { a: 'open', b: 'open', show: false, s1: T.open, s2: T.open, made: 1, shape: 0 };
  const v = { ...start };
  const live = { s1: T.open, s2: T.open, made: 1, shape: 0 };
  let on = false, job = null, dt = 0;                   // job: 진행 중인 동작
  let want = [T.open, T.open];                          // 두 서보가 갈 각도
  let found = new Set(['open open']);                   // 지금까지 만든 모양

  const there = () => live.s1 === want[0] && live.s2 === want[1];
  const go = (a, b) => { want = [T[a], T[b]]; };
  const pick = (a, b) => { v.a = a; v.b = b; };         // 단추에 보이는 자리
  const count = (a, b) => { found.add(`${a} ${b}`); live.made = found.size; };
  function* reach() { while (!there()) yield; }
  function* rest(sec) { for (let t = 0; t < sec; t += dt) yield; }

  // 바위에서 두 번 흔들고 하나를 낸 다음, 잠시 뒤 바위로 돌아온다
  function* game(shape) {
    go('close', 'close');
    yield* reach();
    for (let i = 0; i < 2; i++) {
      want = [T.close - SHAKE, T.close - SHAKE];
      yield* reach();
      go('close', 'close');
      yield* reach();
    }
    go(...SHAPES[shape]);
    yield* reach();
    yield* rest(SHOW_TIME);
    go('close', 'close');
    yield* reach();
  }
  function* all() {
    for (const a of KEYS) for (const b of KEYS) {
      go(a, b);
      yield* reach();
      count(a, b);
      yield* rest(0.8);
    }
    go('open', 'open');
    yield* reach();
  }
  const note = () => (found.size === 9 || v.all
    ? '서보마다 자세가 3가지라 3 × 3 = 9가지 모양이 나와요. 그래도 검지만 펴는 모양은 못 만들어요. 서보가 더 필요해요.'
    : `지금까지 ${found.size}가지 모양을 만들었어요. 폄과 쥠만 쓰면 2 × 2 = 4가지예요. 절반까지 쓰면 몇 가지가 될까요?`);

  return {
    title: '',
    get items() {
      const options = Object.entries(STOPS);
      return [
        { type: 'seg', id: 'a', label: '서보 1: 검지 · 중지', wide: true, options },
        { type: 'seg', id: 'b', label: '서보 2: 엄지 · 약지 · 새끼', wide: true, options },
        { type: 'actions', items: [{ id: 'game', label: '가위바위보', hot: true }, { id: 'all', label: '모든 모양 보기' }] },
        { type: 'toggles', items: [{ id: 'show', label: '막대 보기' }] },
        { type: 'note', text: note() },
        { type: 'bar', id: 's1', label: '서보 1', col: 'ca', min: T.open, max: T.close, step: 1, fmt: servoText },
        { type: 'bar', id: 's2', label: '서보 2', col: 'cb', min: T.open, max: T.close, step: 1, fmt: servoText },
        { type: 'bar', id: 'shape', label: '모양', col: 'ca', min: 0, max: 9, step: 1, fmt: (x) => (x >= 9 ? '바꾸는 중' : nameOf(KEYS[Math.floor(x / 3)], KEYS[x % 3])) },
        { type: 'bar', id: 'made', label: '만든 모양', col: 'cb', min: 0, max: 9, step: 1, fmt: (x) => `${x}가지` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'shape' || id === 'made') return;      // 보여 주기만 한다
      if (id === 'show') {
        v.show = !!x;
        for (const s of ['A', 'B']) for (const k of RODS) if (e.pivots[`${s}_${k}`]) setHighlight(e.pivots[`${s}_${k}`], v.show);
        return;
      }
      job = null;                                       // 직접 조작하면 자동 동작을 멈춘다
      v.all = false;
      if (id === 's1' || id === 's2') {
        want = [live.s1, live.s2];
        want[id === 's1' ? 0 : 1] = x;
        pick(...want.map(nearest));
        return;
      }
      if (id === 'game') {
        const shape = ['rock', 'scissors', 'paper'][Math.floor(Math.random() * 3)];
        count('close', 'close');
        count(...SHAPES[shape]);
        pick('close', 'close');
        job = game(shape);
      } else if (id === 'all') {
        v.all = true;
        pick('open', 'open');
        job = all();
      } else {
        v[id] = x;
        go(v.a, v.b);
        count(v.a, v.b);
      }
      return 'rebuild';
    },
    update(step) {
      dt = step;
      let moved = false;
      if (!on) { on = true; moved = true; }
      if (job && job.next().done) job = null;
      if (job) moved = true;
      if (!there()) {
        const to = (now, target) => now + Math.sign(target - now) * Math.min(Math.abs(target - now), SPEED * dt);
        [live.s1, live.s2] = e.setServos(to(live.s1, want[0]), to(live.s2, want[1]));
        moved = true;
      }
      if (moved) {
        const [a, b] = [live.s1, live.s2].map((d) => KEYS.findIndex((k) => Math.abs(T[k] - d) < 2));
        live.shape = a < 0 || b < 0 ? 9 : a * 3 + b;
        for (const k of Object.keys(live)) v[k] = live[k];
      }
      return moved;
    },
    live,
    stats: () => [
      ['두 서보', `${servoText(live.s1)} · ${servoText(live.s2)}`],
      ['모양', live.shape >= 9 ? '바꾸는 중' : nameOf(KEYS[Math.floor(live.shape / 3)], KEYS[live.shape % 3])],
      ['만든 모양', `${live.made}가지`],
    ],
    busy: () => !!job || !there(),
    exit() {
      job = null;
      on = false;
      want = [T.open, T.open];
      found = new Set(['open open']);
      Object.assign(v, start, { all: false });
      Object.assign(live, { s1: T.open, s2: T.open, made: 1, shape: 0 });
      for (const s of ['A', 'B']) for (const k of RODS) if (e.pivots[`${s}_${k}`]) setHighlight(e.pivots[`${s}_${k}`], false);
      e.reset();
    },
  };
}
