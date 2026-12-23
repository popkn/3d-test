import { buildBipedWalker, EXPLODE } from '../src/biped-walker/assemble.js';
import DATA, { SHEETS } from '../src/biped-walker/assembly.js';
import { ANKLE, ARM, arm, AXLE, offset, stance } from '../src/biped-walker/linkage.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, ease, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'biped-walker', name: '두 발로 걷는 로봇', mods: 8 };

const DEG = Math.PI / 180;
const RPM = 20;             // 크랭크가 처음에 도는 빠르기 (1분에 몇 바퀴). 한 바퀴에 두 걸음
const SPEED_UP = 300;       // 크랭크가 빨라지고 느려지는 정도 (°/s²)
const ANKLE_SPEED = 15;     // 발목 서보를 돌리는 빠르기 (°/s)
const SWAP_TIME = 1.4;      // 오른발 막대를 바꾸는 시간 (초)
const ROOM = 35;            // 화면 가운데에서 이만큼 나아가면 화면이 로봇을 따라간다 (mm)
const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ALL_RATE = 0.06;      // 마지막 "걷기" 시험은 여덟 걸음이라 더 천천히

const EPS = 1e-6;
const RIGHT = 90, LEFT = -90;                                               // 오른발로만, 왼발로만 서는 크랭크 각 (°)
const near = (t, base, turn = 360) => base + turn * Math.round((t - base) / turn);      // base와 같은 자세 가운데 가장 가까운 각
const oneLeg = (t) => Math.abs(t - near(t, 90, 180)) < EPS;
const half = (d) => d - 360 * Math.round(d / 360);                          // −180 ~ 180°로
const swing = (t) => half(arm(t, 1).arm - arm(0, 1).arm);                         // 오른팔이 흔들린 각 (°)

export async function makeAdapter(ctx) {
  const e = await buildBipedWalker(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.8, 0.45, -1], fit: 1.6, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '앞 축 왼쪽 모터', match: /^앞 축 모터 왼 M1/ },
      { port: 'M2', label: '앞 축 오른쪽 모터', match: /^앞 축 모터 오른 M2/ },
      { port: 'M3', label: '뒤 축 왼쪽 모터', match: /^뒤 축 모터 왼 M3/ },
      { port: 'M4', label: '뒤 축 오른쪽 모터', match: /^뒤 축 모터 오른 M4/ },
      { port: 'OUT1', label: '왼쪽 발목 서보', match: /^왼다리 발목 서보 1 OUT1/ },
      { port: 'OUT2', label: '오른쪽 발목 서보', match: /^오른다리 발목 서보 2 OUT2/ },
      { port: 'IN1', label: '접촉 센서 (오른발로만 선 때)', match: /^접촉 센서 왼 IN1/ },
      { port: 'IN2', label: '접촉 센서 (왼발로만 선 때)', match: /^접촉 센서 오른 IN2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '아래 배터리케이스 → CPU 전원', match: /^배터리 아래 \(/ },
      { port: '전원', label: '위 배터리케이스 → CPU 전원', match: /^배터리 위 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'crank', afterHolder: last('01'), focusPt: new V3(0, AXLE.y, 0),
        name: '★ 크랭크 시험: 모터 네 개가 앞뒤 크랭크축을 함께 돌린다', short: '01 · ★ 크랭크 시험',
      },
      {
        id: 'ankle', afterHolder: last('02'), focusPt: new V3(-ANKLE.x, 30, 0),
        name: '★ 발목 시험: 서보 1이 왼발을 양쪽으로 5°씩 돌린다', short: '02 · ★ 발목 시험',
      },
      {
        id: 'legs', afterHolder: last('03'), focusPt: new V3(0, 40, 0),
        name: '★ 다리 시험: 두 다리가 번갈아 오르내려도 발은 늘 평평하다', short: '03 · ★ 다리 시험',
      },
      {
        id: 'arms', afterHolder: last('06'), focusPt: new V3(0, ARM.S[1], -ARM.S[0]),
        name: '★ 팔 시험: 다리에 이은 막대가 두 팔을 번갈아 흔든다', short: '06 · ★ 팔 시험',
      },
      {
        id: 'all', afterHolder: last('08'), focusPt: new V3(0, 110, -40),
        name: '★ 걷기 시험: 앞으로 네 걸음 갔다가 뒤로 돌아온다', short: '08 · ★ 걷기 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      testing = id;
      e.setAnkle(0);
      e.setWalk(id === 'all' ? 720 * (phase < 0.5 ? ease(phase * 2) : ease(2 - phase * 2)) : 0);
      if (id === 'ankle') e.setAnkle(ANKLE.max * Math.sin(2 * Math.PI * phase), 0);
      else if (id && id !== 'all') e.setCrank(360 * ease(phase));
    },
  });
  // 첫 구도: 걸어 나가는 자리까지 넣고, 아래쪽 조작 패널에 발이 가리지 않게 올린다
  ad.full.expandByPoint(new V3(0, -110, 0));
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing === 'all' ? ALL_RATE : testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = walkFn(e);
  return ad;
}

// 기능 조작: 펼침 = 걷기 · 한 걸음 · 돌기 · 한 발로 서기 · 막대 실험, 접힘 = 조절바
function walkFn(e) {
  const zero = { rpm: RPM, crank: 0, ankle: 0, arm: 0 };
  const v = { ...zero, bar: 'long' };
  const live = { ...zero };
  // 지금 자세: t 크랭크 각 (°, 쌓임) · w 도는 빠르기 (°/s) · a 발목을 돌린 각 (°, 오른발 기준. 왼발은 반대) · f, x, yaw 몸이 간 자리
  const s = { t: 0, w: 0, a: 0, f: 0, x: 0, yaw: 0 };
  let cam = [0, 0];                                     // 화면이 따라간 자리 [f, x]
  let cmd = { do: 'stop' };                             // 시킨 일: stop · walk · step · stand · turn · crank · ankle
  let goal = null;                                      // 지금 하는 동작: { k: 't' 크랭크 | 'a' 발목, to }
  let bar = 'long', swap = -1;                          // bar: 지금 달린 막대 · swap: 바꾸는 중이면 지난 시간
  let on = false, lit = false;
  const count = {}, parts = [...e.extra];               // 바꿔 끼우는 막대와 볼트
  for (const a of DATA) {
    const i = count[a.s] = (count[a.s] ?? -1) + 1;
    if (a.swap) parts.push(e.order[a.s][i]);
  }
  function light(x) {
    if (lit === x) return;
    lit = x;
    for (const h of parts) setHighlight(h, x);
  }

  // 디딘 발은 바닥에 붙어 있으므로, 크랭크나 발목이 움직이면 몸이 옮겨 간다
  const foot = (t, side, yaw) => {
    const f = offset(t, side)[0], x = side * ANKLE.x, c = Math.cos(yaw * DEG), n = Math.sin(yaw * DEG);
    return [f * c - x * n, f * n + x * c];
  };
  function carry(t, a) {
    const cut = Math.floor(s.t / 180 + EPS) !== Math.floor(t / 180 + EPS) ? [near((s.t + t) / 2, 0, 180), t] : [t];      // 두 발로 서는 자리에서 디딘 발이 바뀐다
    for (const to of cut) {
      const side = stance((s.t + to) / 2), yaw = s.yaw + side * (s.a - a), p = foot(s.t, side, s.yaw), q = foot(to, side, yaw);
      s.f += p[0] - q[0];
      s.x += p[1] - q[1];
      s.yaw = yaw;
      s.t = to;
      s.a = a;
    }
  }

  // 지금 자세에서 다음에 할 동작. 발목은 한 발로 선 때만 돌리고, 두 발이 어긋난 채로는 걷지 않는다
  function plan() {
    const { t, a } = s, one = oneLeg(t);
    if (cmd.do === 'turn') {
      const R = near(t, RIGHT), L = near(t, LEFT);
      if (!one) return { k: 't', to: R };
      const right = Math.abs(t - R) < EPS, want = ANKLE.max * cmd.dir * (right ? -1 : 1);
      if (a !== want) return { k: 'a', to: want };
      return { k: 't', to: right ? t - 180 : t + 180 };
    }
    if (cmd.do === 'ankle') return one ? (a === cmd.to ? null : { k: 'a', to: cmd.to }) : { k: 't', to: near(t, 90, 180) };
    if (a) return { k: 'a', to: 0 };
    if (cmd.do === 'walk') return { k: 't', to: cmd.dir * Infinity };
    const to = cmd.do === 'step' || cmd.do === 'crank' ? cmd.to : cmd.do === 'stand' ? near(t, cmd.side > 0 ? RIGHT : LEFT) : s.w ? 180 * (s.w > 0 ? Math.ceil(t / 180 - EPS) : Math.floor(t / 180 + EPS)) : near(t, 0, 180);
    return Math.abs(to - t) < EPS ? null : { k: 't', to };
  }
  function order(c) {
    cmd = c;
    if (goal && !(goal.k === 't' && s.a)) goal = null;      // 발목을 돌린 채 발을 바꾸는 중이면 마저 디딘 다음에 바꾼다
  }
  const doing = (k, dir) => cmd.do === k && cmd.dir === dir;
  const moving = () => cmd.do === 'walk' || cmd.do === 'turn';

  function place() {
    e.setCrank(s.t);
    e.setAnkle(-s.a, s.a);
    const d = [s.f - cam[0], s.x - cam[1]], far = Math.hypot(...d), k = far > ROOM ? 1 - ROOM / far : 0;
    cam = [cam[0] + d[0] * k, cam[1] + d[1] * k];
    e.root.position.set(s.x - cam[1], 0, cam[0] - s.f);
    e.root.rotation.y = -s.yaw * DEG;
    live.crank = ((s.t % 360) + 360) % 360;
    live.ankle = s.a;
    live.arm = swing(s.t);
    for (const k of Object.keys(live)) v[k] = live[k];
  }

  return {
    title: '',
    get items() {
      const long = v.bar === 'long', side = cmd.do === 'stand' ? cmd.side : 0;
      return [
        { type: 'actions', items: [
          moving() ? { id: 'stop', label: '멈추기', hot: true } : { id: 'walk', label: '앞으로 걷기', hot: true },
          doing('walk', -1) ? { id: 'walk', label: '앞으로 걷기' } : { id: 'back', label: '뒤로 걷기' },
        ] },
        { type: 'actions', items: [
          { id: 'step', label: '한 걸음' },
          { id: 'stand', label: side > 0 ? '왼발로 서기' : side < 0 ? '두 발로 서기' : '오른발로 서기' },
        ] },
        ...(long ? [{ type: 'actions', items: [{ id: 'turnL', label: '왼쪽으로 돌기' }, { id: 'turnR', label: '오른쪽으로 돌기' }] }] : []),
        { type: 'seg', id: 'bar', label: `오른발 막대 (무게중심이 발 ${long ? '안쪽 31 mm' : '바깥 39 mm'})`, wide: true, options: [['long', '긴 막대'], ['short', '짧은 막대']] },
        { type: 'bar', id: 'rpm', label: '빠르기', col: 'ca', min: 8, max: 30, step: 1, fmt: (x) => `${Math.round(x)}바퀴/분` },
        { type: 'bar', id: 'crank', label: '크랭크', col: 'cb', min: 0, max: 360, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'ankle', label: '발목', col: 'ca', min: -ANKLE.max, max: ANKLE.max, step: 0.5, fmt: (x) => `${(Math.round(x * 2) / 2) || 0}°` },
        { type: 'bar', id: 'arm', label: '오른팔', col: 'cb', min: Math.floor(Math.min(swing(LEFT), swing(RIGHT))), max: Math.ceil(Math.max(swing(LEFT), swing(RIGHT))), step: 1, fmt: (x) => `${Math.round(x) || 0}°` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'arm') return;                         // 보여 주기만 한다
      if (id === 'rpm') { live.rpm = x; return; }
      if (id === 'crank') { order({ do: 'crank', to: s.t + half(x - live.crank) }); return; }
      if (id === 'ankle') { if (bar === 'long' && v.bar === 'long') order({ do: 'ankle', to: x }); return; }
      if (id === 'stop') order({ do: 'stop' });
      if (id === 'walk' || id === 'back') order({ do: 'walk', dir: id === 'walk' ? 1 : -1 });
      if (id === 'step') order({ do: 'step', to: 180 * (Math.floor((cmd.do === 'step' ? cmd.to : s.t) / 180 + EPS) + 1) });
      if (id === 'stand') order(cmd.do !== 'stand' ? { do: 'stand', side: 1 } : cmd.side > 0 ? { do: 'stand', side: -1 } : { do: 'stop' });
      if (id === 'turnL' || id === 'turnR') order({ do: 'turn', dir: id === 'turnR' ? 1 : -1 });
      if (id === 'bar') { v.bar = x; order({ do: 'stand', side: 1 }); }      // 두 발로 서서 막대를 바꾼 다음 오른발로 서 본다
      return 'rebuild';
    },
    update(dt) {
      let moved = !on;
      on = true;
      const change = bar !== v.bar || swap >= 0;
      const keep = cmd;
      if (change) cmd = { do: 'stop' };                 // 막대는 두 발로 섰을 때 바꾼다
      goal ??= plan();
      if (goal?.k === 'a') {
        s.w = 0;
        const d = goal.to - s.a, step = Math.sign(d) * Math.min(Math.abs(d), ANKLE_SPEED * dt), done = Math.abs(d) <= ANKLE_SPEED * dt;
        carry(s.t, done ? goal.to : s.a + step);
        if (done) goal = null;
        moved = true;
      } else if (goal) {
        const d = goal.to - s.t, top = Math.min(live.rpm * 6, Math.sqrt(2 * SPEED_UP * Math.abs(d)) * 0.95 + 1), want = Math.sign(d) * top;
        s.w += Math.max(-SPEED_UP * dt, Math.min(SPEED_UP * dt, want - s.w));
        if (Math.sign(s.w) === Math.sign(d) && Math.abs(s.w) > top) s.w = want;
        const done = Math.abs(d) <= Math.abs(s.w) * dt && Math.sign(s.w) === Math.sign(d);
        carry(done ? goal.to : s.t + s.w * dt, s.a);
        if (done) { s.w = 0; goal = null; }
        moved = true;
      } else if (change) {
        if (swap < 0) swap = 0;
        light(true);
        swap += dt;
        if (swap > SWAP_TIME / 2 && bar !== v.bar) { bar = v.bar; e.setBar(bar); }
        if (swap > SWAP_TIME) { swap = -1; light(false); }
        moved = true;
      }
      if (cmd.do === 'walk' || change) goal = goal?.k === 't' && !s.a ? null : goal;      // 다음 번에 다시 정한다
      cmd = keep;
      if (moved) place();
      return moved;
    },
    live,
    stats: () => [
      ['크랭크', `${Math.round(live.crank)}°`],
      ['발목', `${live.ankle.toFixed(1)}°`],
      ['간 거리', `${Math.round(s.f)} · ${Math.round(s.x)} mm`],
      ['방향', `${Math.round(s.yaw)}°`],
    ],
    busy: () => !!goal || !!s.w || swap >= 0 || bar !== v.bar || !!plan(),
    exit() {
      light(false);
      Object.assign(v, zero, { bar: 'long' });
      Object.assign(live, zero);
      Object.assign(s, { t: 0, w: 0, a: 0, f: 0, x: 0, yaw: 0 });
      cam = [0, 0];
      cmd = { do: 'stop' };
      goal = null;
      bar = 'long';
      swap = -1;
      on = false;
      e.root.position.set(0, 0, 0);
      e.root.rotation.y = 0;
      e.reset();
    },
  };
}
