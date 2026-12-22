import { buildTransformerRobot, EXPLODE } from '../src/transformer-robot/assemble.js';
import { SHEETS } from '../src/transformer-robot/assembly.js';
import { ARM, BODY, HEAD, WHEEL } from '../src/transformer-robot/linkage.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'transformer-robot', name: '변신 로봇', mods: 8 };

const RPM = 30;             // 바퀴가 처음에 도는 빠르기 (1분에 몇 바퀴)
const ROBOT_PACE = 0.5;     // 로봇 모습에서는 뒤로 29°까지만 버티므로 반 속도로 달린다
const SPEED_UP = 240;       // 바퀴가 빨라지고 느려지는 정도 (°/s²)
const BODY_SPEED = 45;      // 몸 세우기 빠르기 (°/s). 90°를 2초쯤에 선다
const ARM_SPEED = 70;       // 팔 들기 빠르기 (°/s)
const LIFT_MAX = ARM.up - ARM.down;     // 두 팔을 드는 각 (°)
const SWAP_TIME = 1.4;      // 머리 막대를 빼거나 끼우는 시간 (초)
const HALF_TRACK = 84.5;    // 가운데에서 바퀴까지 (mm)
const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ALL_RATE = 0.12;      // 마지막 "변신" 시험은 차례가 많아 더 천천히

// 천천히 멈추며 목표로 간다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildTransformerRobot(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();      // '10'이 맨 앞으로 오지 않게 번호 순서로
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.8, 0.45, -1], fit: 1.45, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '왼쪽 앞 바퀴 모터', match: /^왼 앞 바퀴 모터 M1/ },
      { port: 'M1', label: '왼쪽 뒤 바퀴 모터', match: /^왼 뒤 바퀴 모터 M1/ },
      { port: 'M2', label: '오른쪽 앞 바퀴 모터', match: /^오른 앞 바퀴 모터 M2/ },
      { port: 'M2', label: '오른쪽 뒤 바퀴 모터', match: /^오른 뒤 바퀴 모터 M2/ },
      { port: 'OUT1', label: '몸 세우기 서보', match: /^서보 1 OUT1/ },
      { port: 'OUT2', label: '팔 들기 서보', match: /^서보 2 OUT2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '앞 배터리케이스 → CPU 전원', match: /^앞 배터리 \(/ },
      { port: '전원', label: '뒤 배터리케이스 → CPU 전원', match: /^뒤 배터리 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'wheels', afterHolder: last('02'), focusPt: new V3(0, WHEEL.y, 0),
        name: '★ 바퀴 시험: 모터 네 개가 바퀴를 하나씩 돌린다', short: '02 · ★ 바퀴 시험',
      },
      {
        id: 'body', afterHolder: last('04'), focusPt: new V3(0, BODY.P[1], -BODY.P[0]),
        name: '★ 몸 시험: 서보 1이 막대를 밀어 몸을 90° 세운다', short: '04 · ★ 몸 시험',
      },
      {
        id: 'head', afterHolder: last('05'), focusPt: new V3(0, BODY.P[1] + HEAD.H[0] / 2, -BODY.P[0]),
        name: '★ 머리 시험: 몸이 서도 나란한 막대가 머리를 앞으로 둔다', short: '05 · ★ 머리 시험',
      },
      {
        id: 'arm', afterHolder: last('07'), focusPt: new V3(0, BODY.P[1] + ARM.S[0], -BODY.P[0]),
        name: '★ 팔 시험: 몸을 세운 뒤 서보 2가 두 팔을 함께 든다', short: '07 · ★ 팔 시험',
      },
      {
        id: 'all', afterHolder: last('08'), focusPt: new V3(0, BODY.P[1], 0),
        name: '★ 변신 시험: 달리다 멈추고, 몸을 세우고, 팔을 든다', short: '08 · ★ 변신 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      testing = id;
      const all = id === 'all', swing = Math.sin(Math.PI * phase) ** 2;     // 갔다가 제자리로
      const part = (a, b) => ease(Math.max(0, Math.min(1, (phase - a) / (b - a))));     // 시험 시간의 a ~ b 동안 0 → 1
      const roll = id === 'wheels' ? 120 * swing : all ? 360 * part(0, 0.25) : 0;
      const up = id === 'body' || id === 'head' ? swing : id === 'arm' ? part(0, 0.3) - part(0.7, 1) : all ? part(0.25, 0.45) - part(0.8, 1) : 0;
      const raise = id === 'arm' ? part(0.3, 0.5) - part(0.5, 0.7) : all ? part(0.45, 0.6) - part(0.65, 0.8) : 0;
      e.setDrive(roll);
      e.setBody(BODY.max * up);                         // 팔은 몸이 다 선 동안에만 든다
      e.setArm(ARM.down + LIFT_MAX * raise);
    },
  });
  // 첫 구도에 로봇으로 선 모습까지 들어오게 하고, 아래쪽 조작 패널에 바퀴가 가리지 않게 구도를 올린다
  e.setBody(BODY.max);
  for (const a of [ARM.down, ARM.up]) {
    e.setArm(a);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -90, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing === 'all' ? ALL_RATE : testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = transformFn(e);
  return ad;
}

// 기능 조작: 펼침 = 변신 · 팔 · 달리기 · 머리 막대 실험 · 접힘 = 조절바
function transformFn(e) {
  const start = { go: 'stop', rods: 'on', body: 0, arm: 0, head: 0, rpm: RPM };
  const zero = { body: 0, arm: 0, head: 0, rpm: RPM };  // body 몸 · arm 팔을 든 각 · head 머리가 위를 보는 각 (°)
  const v = { ...start };
  const live = { ...zero };
  const want = { body: 0, arm: 0 };                     // 몸과 팔이 갈 각
  let rods = 'on', swap = -1;                           // rods: 지금 달린 상태 · swap: 막대를 바꾸는 중이면 지난 시간
  let left = 0, right = 0, vl = 0, vr = 0;              // 바퀴가 돈 각 (°)과 빠르기 (°/s)
  let on = false, lit = false;

  function light(x) {                                   // 빼고 끼우는 막대와 볼트를 밝힌다
    if (lit === x) return;
    lit = x;
    for (const h of [e.pivots.headRod, ...e.extra]) setHighlight(h, x);
  }
  const transform = (robot) => { want.body = robot ? BODY.max : 0; want.arm = 0; };
  const face = () => (v.rods === 'on' ? '앞' : '하늘');

  return {
    title: '',
    get items() {
      return [
        { type: 'actions', items: [
          want.body > BODY.max / 2 ? { id: 'truck', label: '트럭으로 변신', hot: true } : { id: 'robot', label: '로봇으로 변신', hot: true },
          { id: 'hands', label: want.arm > LIFT_MAX / 2 ? '팔 내리기' : '팔 들기' },
        ] },
        { type: 'seg', id: 'go', label: '달리기', wide: true, options: [['stop', '멈춤'], ['front', '앞으로'], ['back', '뒤로'], ['turn', '돌기']] },
        { type: 'seg', id: 'rods', label: `머리 막대 2개 (로봇이 되면 ${face()}을 봄)`, wide: true, options: [['on', '끼움'], ['off', '뺌']] },
        { type: 'bar', id: 'body', label: '몸', col: 'ca', min: 0, max: BODY.max, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'arm', label: '팔', col: 'cb', min: 0, max: LIFT_MAX, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'head', label: '머리', col: 'ca', min: 0, max: BODY.max, step: 1, fmt: (x) => (Math.round(x) ? `위로 ${Math.round(x)}°` : '앞 0°') },
        { type: 'bar', id: 'rpm', label: '바퀴', col: 'cb', min: 10, max: 60, step: 1, fmt: (x) => `${Math.round(x)}바퀴/분` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'head') return;                        // 보여 주기만 한다
      if (id === 'rpm') { live.rpm = x; return; }
      if (id === 'go') { v.go = x; return 'rebuild'; }
      if (id === 'body') { want.body = x; if (x < BODY.max) want.arm = 0; return; }
      if (id === 'arm') { want.arm = x; if (x > 0) want.body = BODY.max; return; }      // 팔은 몸이 다 섰을 때만 든다
      if (id === 'robot' || id === 'truck') transform(id === 'robot');
      if (id === 'hands') {
        const up = want.arm <= LIFT_MAX / 2;
        if (up) want.body = BODY.max;
        want.arm = up ? LIFT_MAX : 0;
      }
      if (id === 'rods') { v.rods = x; transform(true); }      // 트럭으로 누워 막대를 바꾼 다음 일어서서 보여 준다
      return 'rebuild';
    },
    update(dt) {
      let moved = !on;
      on = true;
      const change = rods !== v.rods || swap >= 0;
      const goal = change ? 0 : want.body, turning = live.body !== goal;

      // 바퀴: 몸이 움직이거나 막대를 바꾸는 동안에는 세운다
      const pace = turning || change ? 0 : live.rpm * 6 * (live.body > 0 ? ROBOT_PACE : 1);
      const [gl, gr] = { stop: [0, 0], front: [pace, pace], back: [-pace, -pace], turn: [-pace, pace] }[v.go];
      const speedUp = SPEED_UP * dt * (live.body > 0 ? ROBOT_PACE : 1);
      vl += Math.max(-speedUp, Math.min(speedUp, gl - vl));
      vr += Math.max(-speedUp, Math.min(speedUp, gr - vr));
      if (vl || vr) {
        left += vl * dt;
        right += vr * dt;
        e.setDrive(left, right);
        e.root.rotation.y = ((right - left) / 2) * (Math.PI / 180) * (WHEEL.y / HALF_TRACK);     // 양쪽이 반대로 돌면 제자리에서 돈다
        moved = true;
      }

      // 팔은 몸이 다 선 동안에만 든다. 몸은 바퀴가 멈추고 팔을 내린 뒤에 움직인다
      const hands = turning || live.body < BODY.max ? 0 : want.arm;
      if (live.arm !== hands) {
        live.arm = approach(live.arm, hands, ARM_SPEED, dt);
        e.setArm(ARM.down + live.arm);
        moved = true;
      } else if (turning && live.arm === 0 && !vl && !vr) {
        live.body = approach(live.body, goal, BODY_SPEED, dt);
        e.setBody(live.body);
        moved = true;
      } else if (change && live.body === 0) {
        if (swap < 0) swap = 0;
        light(true);
        swap += dt;
        if (swap > SWAP_TIME / 2 && rods !== v.rods) { rods = v.rods; e.setFixed(rods === 'off'); }
        if (swap > SWAP_TIME) { swap = -1; light(false); }
        moved = true;
      }
      if (moved) {
        live.head = rods === 'off' ? live.body : 0;
        for (const k of Object.keys(live)) v[k] = live[k];
      }
      return moved;
    },
    live,
    stats: () => [
      ['몸', `${Math.round(live.body)}°`],
      ['팔', `${Math.round(live.arm)}°`],
      ['머리', `${Math.round(live.head)}°`],
      ['바퀴', `${Math.round(vl / 6)} · ${Math.round(vr / 6)}바퀴/분`],
    ],
    busy: () => v.go !== 'stop' || !!vl || !!vr || swap >= 0 || rods !== v.rods || live.body !== want.body || live.arm !== want.arm,
    exit() {
      light(false);
      Object.assign(v, start);
      Object.assign(live, zero);
      want.body = want.arm = 0;
      left = right = vl = vr = 0;
      rods = 'on';
      swap = -1;
      on = false;
      e.root.rotation.y = 0;
      e.reset();
    },
  };
}
