import { buildPalletizerArm, EXPLODE } from '../src/palletizer-arm/assemble.js';
import { SHEETS, TRACK } from '../src/palletizer-arm/assembly.js';
import { liftAngles, pose, solve } from '../src/palletizer-arm/linkage.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'palletizer-arm', name: '짐 쌓는 로봇 팔', mods: 6 };

const T = TRACK.arm, BOX = TRACK.box;
const [WAIT, TOP] = T.h, [NEAR, FAR] = T.f;             // 핀의 높이와 앞으로 나간 거리 (mm): 기다림 · 위, 놓는 자리 · 쌓는 자리
const LOW = T.carry[0];                                 // 포크가 놓는 자리의 상자에 닿는 높이
const PICK_Z = T.axis[1] - NEAR - BOX.ahead, PILE_Z = T.axis[1] - FAR - BOX.ahead;
const SPEED = 60;           // 핀이 움직이는 빠르기 (mm/s)
const LIFT_TIME = 2.4;      // 상자를 들어 올리는 시간 (초)
const HAND = 130;           // 손으로 상자를 놓거나 치울 때 드는 높이 (mm)
const TEST_RATE = 0.14;     // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const INPUT = [90, 180];                                // 서보에 넣는 값 = 팔 각도 + 이 값 (°)
const LINKS = ['crank', 'lv1', 'fore', 'lv2'];          // 짐판을 반듯하게 지키는 나란한 막대

// 실험: 곧게 올리려고 두 서보를 움직이는 방법. off = 앞뒤로 벗어나는 가장 큰 거리 (mm)
const samples = (way) => Array.from({ length: 201 }, (_, i) => pose(...liftAngles(way, i / 200, T), T).pin[1]);
const way = (id, label, note) => {
  const off = Math.max(...samples(id).map((f) => Math.abs(f - NEAR))).toFixed(1);
  return { label, note: note.replace('#', `${off} mm`) };
};
const WAYS = {
  two: way('two', '서보 2만', '서보 2만 돌리면 상자가 둥근 길로 올라가서 앞뒤로 # 벗어나요(계산값). 두 서보를 함께 돌리면 어떨까요?'),
  once: way('once', '한 번에', '두 서보를 처음과 끝 각도만 맞춰 함께 돌리면 # 벗어나요(계산값). 가는 도중의 각도는 맞지 않기 때문이에요.'),
  steps: way('steps', '4칸으로 나눠', '길을 4칸으로 나눠 칸마다 두 서보의 각도를 맞추면 #만 벗어나요(계산값). 실제 로봇은 관절이 헐거워 더 흔들려요.'),
};

const layerY = (n) => BOX.floor + (n - 1) * BOX.layer;
// 상자 n을 쌓는 길: [높이, 앞으로], 상자를 든 채로 가는 구간은 1 ~ 3번
const route = (n) => {
  const c = T.carry[n - 1], off = c - T.drop;
  return [[WAIT, NEAR], [LOW, NEAR], [TOP, NEAR], [TOP, FAR], [c, FAR], [off, FAR], [off, NEAR], [WAIT, NEAR]];
};

export async function makeAdapter(ctx) {
  const e = await buildPalletizerArm(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [1, 0.55, -0.6], fit: 1.6, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'OUT1', label: '서보 1 (위팔)', match: /^서보 OUT1/ },
      { port: 'OUT2', label: '서보 2 (긴 막대)', match: /^서보 OUT2/ },
      { port: 'IN1', label: '접촉 센서 (시작 단추)', match: /^시작 단추 \(/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '왼쪽 배터리케이스 → CPU 전원', match: /^배터리 왼 \(/ },
      { port: '전원', label: '오른쪽 배터리케이스 → CPU 전원', match: /^배터리 오른 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'arm', afterHolder: last('02'), focusPt: new V3(BOX.x, T.axis[0] + 40, T.axis[1] - NEAR),
        name: '★ 팔 시험: 서보 두 개가 짐판을 위로, 앞으로 옮긴다', short: '02 · ★ 팔 시험',
      },
      {
        id: 'stack', afterHolder: last('05'), focusPt: new V3(BOX.x, BOX.floor, PICK_Z),
        name: '★ 쌓기 시험: 상자 하나를 떠서 3층에 올린다', short: '05 · ★ 쌓기 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setServos(...T.rest); e.setBox(3, BOX.floor, PICK_Z); }
      testing = id;
      if (!id) return;
      // 3층에 쌓는 길을 phase만큼 간 자리
      const way3 = route(3), len = way3.slice(1).map((p, i) => Math.hypot(p[0] - way3[i][0], p[1] - way3[i][1]));
      let go = ease(phase) * len.reduce((a, b) => a + b, 0), i = 0;
      while (i < len.length - 1 && go > len[i]) go -= len[i++];
      const k = Math.min(1, go / len[i]);
      e.setPin(way3[i][0] + (way3[i + 1][0] - way3[i][0]) * k, way3[i][1] + (way3[i + 1][1] - way3[i][1]) * k);
      if (id !== 'stack') return;
      if (i === 0) e.setBox(3, BOX.floor, PICK_Z);
      else if (i <= 3) e.carryBox(3);
      else e.setBox(3, layerY(3), PILE_Z);
    },
  });
  // 첫 구도에 팔을 올려 뻗은 자세까지 들어오게 하고, 아래쪽 조작 패널에 받침이 가리지 않게 구도를 올린다
  for (const f of [NEAR, FAR]) {
    e.setPin(TOP, f);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -90, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = stackFn(e);
  return ad;
}

// 기능 조작: 펼침 = 올리는 방법 실험 · 쌓기 · 올려 보기 · 나란한 막대 보기 · 접힘 = 조절바
function stackFn(e) {
  const deg = (a) => a.map((x, i) => x + INPUT[i]);     // 팔 각도 → 서보에 넣는 값
  const rest = deg(T.rest), up = deg(solve(TOP, NEAR, T)), out = deg(solve(TOP, FAR, T)), low = deg(solve(WAIT, FAR, T));
  const range = (i) => { const a = [rest, up, out, low].map((x) => x[i]); return [Math.floor(Math.min(...a)) - 5, Math.ceil(Math.max(...a)) + 5]; };
  const [r1, r2] = [range(0), range(1)];
  const start = { way: 'steps', show: false, h: WAIT, off: 0, s1: rest[0], s2: rest[1] };
  const v = { ...start };
  const live = { h: WAIT, off: 0, s1: rest[0], s2: rest[1] };
  let on = false, job = null, next = null, dt = 0;      // job: 진행 중인 동작 · next: 끝나면 할 동작
  let count = 2, ready = 3;                             // count: 쌓은 상자 수 · ready: 놓는 자리의 상자 번호 (0 = 없음)
  let goal = null;                                      // 조절바로 옮길 높이

  function move(angles) {
    const [h] = e.setServos(...angles);
    [live.s1, live.s2] = deg(angles);
    live.h = h;
  }
  const lifted = () => { if (ready) { if (live.h >= LOW) e.carryBox(ready); else e.setBox(ready, BOX.floor, PICK_Z); } };
  const show = (n, x) => { e.pivots[`box${n}`].visible = x; };

  function* rise(sec, f) { for (let t = 0; t < 1; t += dt / sec) { f(t); yield; } f(1); }
  function* line(h, f, each) {
    const a = e.getPose().pin, len = Math.hypot(h - a[0], f - a[1]);
    yield* rise(len / SPEED + 0.2, (t) => { const k = ease(t); move(solve(a[0] + (h - a[0]) * k, a[1] + (f - a[1]) * k, T)); each?.(); });
  }
  // 손으로 상자를 놓는다 (위에서 내려온다)
  function* give(n) {
    show(n, true);
    ready = n;
    yield* rise(0.8, (t) => e.setBox(n, BOX.floor + HAND * (1 - ease(t)), PICK_Z));
  }
  // 상자가 없으면 쌓은 것을 치우고 1번 상자부터 다시
  function* prepare() {
    yield* line(WAIT, NEAR, lifted);
    if (ready) return;
    yield* rise(0.8, (t) => { for (let n = 1; n <= count; n++) e.setBox(n, layerY(n) + HAND * ease(t), PILE_Z); });
    for (let n = 1; n <= 3; n++) show(n, false);
    count = 0;
    yield* give(1);
  }
  function* lift() {
    const id = v.way;
    yield* line(LOW, NEAR, lifted);
    live.off = 0;
    yield* rise(LIFT_TIME, (t) => {
      move(liftAngles(id, t, T));
      live.off = Math.max(live.off, Math.abs(e.getPose().pin[1] - NEAR));
      e.carryBox(ready);
    });
  }
  const jobs = {
    * stack() {
      yield* prepare();
      yield* rise(0.8, () => {});                       // 단추를 누른 손을 뺄 시간
      yield* lift();
      const n = ready, [, , , far, down, off, back, home] = route(n);
      yield* line(...far, () => e.carryBox(n));
      yield* line(...down, () => e.carryBox(n));
      e.setBox(n, layerY(n), PILE_Z);
      ready = 0;
      count = n;
      for (const p of [off, back, home]) yield* line(...p);
      if (n < 3) yield* give(n + 1);
    },
    * test() {
      yield* prepare();
      yield* lift();
      yield* rise(0.6, () => {});
      yield* line(WAIT, NEAR, lifted);
    },
  };

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'way', label: '상자를 곧게 올리는 방법', wide: true, options: Object.entries(WAYS).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'stack', label: '한 층 쌓기', hot: true }, { id: 'test', label: '올려만 보기' }] },
        { type: 'toggles', items: [{ id: 'show', label: '나란한 막대 보기' }] },
        { type: 'note', text: WAYS[v.way].note },
        { type: 'bar', id: 'h', label: '높이', col: 'ca', min: WAIT, max: TOP, step: 1, fmt: (x) => `${Math.round(x - WAIT)} mm` },
        { type: 'bar', id: 'off', label: '벗어난 거리', col: 'cb', min: 0, max: 8, step: 0.1, fmt: (x) => `${x.toFixed(1)} mm` },
        { type: 'bar', id: 's1', label: '서보 1', col: 'ca', min: r1[0], max: r1[1], step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 's2', label: '서보 2', col: 'cb', min: r2[0], max: r2[1], step: 1, fmt: (x) => `${Math.round(x)}°` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'off' || id === 's1' || id === 's2') return;   // 보여 주기만 한다
      if (id === 'show') { v.show = !!x; for (const k of LINKS) setHighlight(e.pivots[k], v.show); return; }
      if (id === 'h') { if (!job && !next) goal = x; return; }
      goal = null;
      if (id === 'way') { v.way = x; next = 'test'; return 'rebuild'; }   // 움직이는 중이면 끝난 다음에 해 본다
      if (jobs[id]) next = id;
    },
    update(step) {
      dt = step;
      let moved = false;
      if (!on) { on = true; moved = true; }
      if (!job && next) { job = jobs[next](); next = null; }
      if (job) {
        if (job.next().done) job = null;
        moved = true;
      } else if (goal !== null) {
        const h = live.h + Math.sign(goal - live.h) * Math.min(Math.abs(goal - live.h), SPEED * dt);
        move(solve(h, NEAR, T));
        if (h === goal) goal = null;
        lifted();
        moved = true;
      }
      if (moved) Object.assign(v, live);
      return moved;
    },
    live,
    stats: () => [
      ['두 서보', `${Math.round(live.s1)}° · ${Math.round(live.s2)}°`],
      ['높이', `${Math.round(live.h - WAIT)} mm`],
      ['쌓은 층', `${count}층`],
    ],
    busy: () => !!job || !!next || goal !== null,
    exit() {
      job = next = goal = null;
      on = false;
      count = 2;
      ready = 3;
      Object.assign(v, start);
      Object.assign(live, { h: WAIT, off: 0, s1: rest[0], s2: rest[1] });
      for (let n = 1; n <= 3; n++) show(n, true);
      for (const k of LINKS) setHighlight(e.pivots[k], false);
      e.reset();
    },
  };
}
