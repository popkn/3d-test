import { buildGripperCarrier, EXPLODE } from '../src/gripper-carrier/assemble.js';
import { SHEETS, TRACK } from '../src/gripper-carrier/assembly.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'gripper-carrier', name: '집게 운반차', mods: 7 };

const GRIP = TRACK.grip;
const OPEN = GRIP.close - GRIP.open;                    // 다 벌릴 때까지 서보가 도는 각 (°). 0 = 오므림
const [GAP_MIN, GAP_MAX] = TRACK.gapMm;
const ROLL_SPEED = 0.4 * 130 / 60 * Math.PI * 2 * TRACK.wheelR;   // 바퀴 굴리기: DC 모터 130 rpm의 40% (mm/s)
const GRIP_SPEED = 40;      // 집게 서보 빠르기 (°/s)
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const HALF_TRACK = TRACK.wheels.wheel_FR.pivot[0];
const SWAP_AT = 8;          // 다리를 떼고 볼트를 끼우는 자리: 다리가 똑바로 앞을 봐서 두 구멍이 맞는다 (°)
const SWAP_TIME = 2.4;      // 다리를 바꾸는 동안 강조해서 보여 주는 시간 (초)

// 실험: 집게 판을 잡는 다리의 수 (한쪽)
const LEGS = {
  two: { label: '다리 2개', note: `길이가 같은 다리 두 개가 판을 잡아서, ${GAP_MIN}~${GAP_MAX} mm로 여닫아도 두 판이 늘 나란해요. 안쪽 다리를 떼면 어떻게 될까요?` },
  one: { label: '다리 1개', note: '판이 다리와 한 몸이 되어, 벌릴수록 밖으로 기울어요. 넓은 상자는 판의 뒤쪽 모서리만 닿아서 빠지기 쉬워요.' },
};
// 집어서 옮기기: 벌리고 다가가 오므린 다음, 돌아서 옮기고 내려놓는다. 구르기는 앞(+) · 뒤(-)로 몇 초
const CARRY = [
  { grip: OPEN }, { roll: 1.2 }, { grip: 20 }, { roll: -0.8 }, { yaw: -0.6 }, { roll: 1.2 },
  { grip: OPEN }, { roll: -1.2 }, { yaw: 0 }, { grip: 0 },
];
const TURN_SPEED = 0.6;     // 제자리 돌기 (rad/s)
const INNER = ['inR', 'inL'], ALL_LEGS = ['outR', 'outL', ...INNER];

// target 쪽으로 speed(1초에) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildGripperCarrier(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.5, 0.6, -1], fit: 1.55, minDist: 20 },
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
      { port: 'OUT1', label: '집게 서보', match: /^집게 서보 OUT1/ },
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
        id: 'grip', afterHolder: last('05'), focusPt: new V3(0, GRIP.y, GRIP.servoZ),
        name: '★ 집게 시험: 서보 하나가 두 판을 나란히 벌리고 오므린다', short: '05 · ★ 집게 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setWheels(0, 0); e.setGrip(GRIP.close); }
      testing = id;
      const k = Math.sin(Math.PI * phase) ** 2;         // 갔다가 제자리로
      if (id === 'wheels') e.setWheels(120 * k, 120 * k);
      if (id === 'grip') e.setGrip(GRIP.close - OPEN * k);
    },
  });
  // 첫 구도에 벌린 집게까지 들어오게 하고, 아래쪽 조작 패널에 바퀴가 가리지 않게 구도를 올린다
  e.setGrip(GRIP.open);
  for (const exp of [false, true]) {
    e.setExperiment(exp);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -90, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = gripperFn(e);
  return ad;
}

// 기능 조작: 펼침 = 다리 수 실험 · 여닫기 · 집어서 옮기기 · 다리 보기 · 바퀴 · 접힘 = 조절바
function gripperFn(e) {
  const start = { legs: 'two', roll: false, show: false, grip: 0, pad: 0 };
  const v = { ...start };
  const live = { grip: 0, pad: 0 };
  let on = false, legs = 'two', want = 0;               // legs: 지금 달린 다리 · want: 집게 서보가 갈 각도 (°, 0 = 오므림)
  let pose = e.setGrip(GRIP.close);                     // 다리 각과 판 사이
  let swap = -1;                                        // 다리 바꾸기: -1 = 안 함, 0부터 지난 시간
  let step = -1, clock = 0;                             // step: 옮기기의 몇 번째 동작 · clock: 그 동작에서 구른 시간 (초)
  let yaw = 0, dist = 0, speed = 0;
  const lit = new Map();

  const light = (obj, x) => { if (!!lit.get(obj) !== x) { lit.set(obj, x); setHighlight(obj, x); } };
  function show() {
    for (const k of ALL_LEGS) light(e.pivots[k], swap >= 0 ? INNER.includes(k) : v.show);
    for (const h of e.extra) light(h, swap >= 0);       // 안쪽 다리 대신 끼우는 볼트
  }
  const target = (x) => { want = v.grip = x; };
  const stopCarry = () => { step = -1; clock = 0; yaw = 0; e.root.rotation.y = 0; };
  const next = () => { step++; clock = 0; if (step >= CARRY.length) stopCarry(); };
  const padText = () => {
    if (pose.gap !== null) return `나란히 ${Math.round(pose.gap)} mm`;
    const a = Math.round((pose.R + pose.L) / 2);
    return a ? `${a > 0 ? '밖' : '안'}으로 ${Math.abs(a)}°` : '똑바로 0°';
  };

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'legs', label: '판 하나를 잡는 다리', wide: true, options: Object.entries(LEGS).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'carry', label: '집어서 옮기기', hot: true }, { id: 'open', label: '벌리기 · 오므리기' }] },
        { type: 'toggles', items: [{ id: 'show', label: '다리 보기' }, { id: 'roll', label: '바퀴 굴리기' }] },
        { type: 'note', text: LEGS[v.legs].note },
        { type: 'bar', id: 'grip', label: '집게 서보', col: 'ca', min: 0, max: OPEN, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'pad', label: '두 판', col: 'cb', min: 0, max: OPEN, step: 1, fmt: padText },
      ];
    },
    v,
    set(id, x) {
      if (id === 'pad') return;                         // 판 사이와 기울기는 보여 주기만 한다
      if (id === 'show') { v.show = !!x; show(); return; }
      if (id === 'carry') {
        if (step >= 0) return;
        step = clock = 0;
        v.roll = false;
        return 'rebuild';
      }
      if (step >= 0) stopCarry();                       // 직접 조작하면 옮기기를 멈춘다
      if (id === 'legs') { v.legs = x; target(OPEN); return 'rebuild'; }   // 다리를 바꾼 다음 벌려서 보여 준다
      if (id === 'open') { target(want > OPEN / 2 ? 0 : OPEN); return; }
      if (id === 'roll') v.roll = !!x;
      if (id === 'grip') target(x);
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      const change = legs !== v.legs || swap >= 0;
      if (change && live.grip === SWAP_AT) {
        if (swap < 0) { swap = 0; show(); }
        swap += dt;
        if (swap > SWAP_TIME / 2 && legs !== v.legs) { legs = v.legs; pose = e.setExperiment(legs === 'one'); }
        if (swap > SWAP_TIME) { swap = -1; show(); }
        moved = true;
      }
      const now = step >= 0 && !change ? CARRY[step] : null;
      let go = v.roll ? ROLL_SPEED : 0;
      if (now?.grip !== undefined) {
        if (speed === 0) target(now.grip);              // 바퀴가 멈춘 다음 집게를 움직인다
        if (speed === 0 && live.grip === want) next();
      } else if (now?.roll) {
        clock += dt;
        go = Math.sign(now.roll) * ROLL_SPEED;
        if (clock >= Math.abs(now.roll)) next();
      } else if (now && speed === 0) {
        yaw = approach(yaw, now.yaw, TURN_SPEED, dt);
        if (Math.abs(yaw - now.yaw) < 0.012) yaw = now.yaw;
        e.root.rotation.y = yaw;
        if (yaw === now.yaw) next();
        moved = true;
      }

      const goal = change ? SWAP_AT : want;
      if (live.grip !== goal) {
        live.grip = approach(live.grip, goal, GRIP_SPEED, dt);
        pose = e.setGrip(GRIP.close - live.grip);
        moved = true;
      }
      if (speed !== go) speed += Math.sign(go - speed) * Math.min(Math.abs(go - speed), 2 * ROLL_SPEED * dt);
      dist += speed * dt;
      if (speed !== 0) moved = true;
      if (moved) {
        e.setWheels(dist - yaw * HALF_TRACK, dist + yaw * HALF_TRACK);   // 왼쪽으로 돌면 오른쪽 바퀴가 앞으로
        v.pad = live.pad = live.grip;
      }
      return moved;
    },
    live,
    stats: () => [
      ['집게 서보', `${Math.round(live.grip)}°`],
      ['두 판', padText()],
      ['바퀴', `${(speed / 1000).toFixed(2)} m/s`],
    ],
    busy: () => step >= 0 || swap >= 0 || legs !== v.legs || speed !== 0 || v.roll || live.grip !== want,
    exit() {
      stopCarry();
      Object.assign(v, start);
      Object.assign(live, { grip: 0, pad: 0 });
      dist = speed = want = 0;
      legs = 'two';
      swap = -1;
      on = false;
      show();
      e.reset();
      pose = e.setGrip(GRIP.close);
    },
  };
}
