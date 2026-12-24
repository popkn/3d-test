import { buildWheelPlaneRobot, EXPLODE } from '../src/wheel-plane-robot/assemble.js';
import { SHEETS } from '../src/wheel-plane-robot/assembly.js';
import { detailAdapter, ease, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'wheel-plane-robot', name: '모이는 바퀴 종이비행기 로봇', mods: 11 };

const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ALL_RATE = 0.12;      // 마지막 "쏘기" 시험은 차례가 많아 더 천천히

const PLANES = 4;           // 한 번에 싣는 비행기
const RIM = Math.PI / 180 * 65;         // 바퀴가 1° 돌 때 테두리가 가는 거리 (mm)
const SPIN = 760;           // 화면 속 바퀴 (°/초. 살이 보이게 실제보다 느리다)
const T_SPIN = 0.8;         // 멈춘 바퀴가 다 빨라질 때까지 (초)
const T_GRIP = 0.45;        // 벌리기, 모으기 (초)
const LIFT_SPEED = 90;      // 승강기 (mm/초)
const TURN_SPEED = 36;      // 방향 (°/초)
const REACH = 60;           // 비행기 뒤끝이 여기까지 오면 바퀴를 떠난다 (mm)
const AWAY = 2500;          // 이만큼 멀어지면 감춘다 (mm)
const AIM = [['18', '왼쪽'], ['0', '앞'], ['-18', '오른쪽']];

const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const toward = (x, to, most) => x + clamp(to - x, -most, most);

/** 판에 앉은 자리에서 far (mm) 날아간 자리. 바퀴를 떠나면 앞이 조금씩 숙는다 */
function flying(e, far) {
  const f = e.TAIL + far, out = Math.max(0, f - REACH) / 1000;
  return f > AWAY ? null : { f, h: e.SEAT - 60 * out * out, pitch: -7 * out };
}

export async function makeAdapter(ctx) {
  const e = await buildWheelPlaneRobot(loadPart, ctx.onProgress, { merge: true });
  const rest = () => { e.reset(); e.setBuild(); };      // 조립 자세: 두 흔들 받침이 곧음
  rest();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null, apart = 0;
  // 조립 자세로. reset()은 조립 중에 감춘 부품까지 다시 켜므로 여기서는 쓰지 않는다
  function neutral() {
    e.setBuild();
    for (let i = 0; i < PLANES; i++) e.setPlane(i, 'shelf');
  }
  // 마지막 시험: 바퀴를 벌려 돌리고, 한 대 내리고, 모아서 쏜다
  function shootOnce(phase) {
    const t = phase * 8, k = (a, b) => clamp((t - a) / (b - a), 0, 1);
    const wheels = t < 1 ? 360 * t * t : t < 5 ? 720 * t - 360 : 3240 + 360 * (1 - (1 - k(5, 6)) ** 2);      // 빨라지고, 돌고, 멈춘다
    e.setAll({
      wheels, turn: 0,
      grip: 1 - ease(k(0, 0.8)) + ease(k(2.6, 3.1)) - ease(k(4, 4.5)) + ease(k(7.2, 7.8)),
      rack: 1 + (e.rackFor(0) - 1) * (ease(k(1.2, 2.3)) - ease(k(5, 6.2))),
    });
    const far = Math.max(0, t - 3.1) * 1000;
    e.setPlane(0, far === 0 || t > 6.2 ? 'shelf' : flying(e, far));
  }
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.62, 0.42, -1], fit: 1.7, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '바퀴 모터 왼', match: /M1 \(/ },
      { port: 'M2', label: '바퀴 모터 오른', match: /M2 \(/ },
      { port: 'M3', label: '승강기 모터 왼', match: /M3 \(/ },
      { port: 'M4', label: '승강기 모터 오른', match: /M4 \(/ },
      { port: 'OUT1', label: '모으는 서보', match: /^모으는 서보 1/ },
      { port: 'OUT2', label: '좌우 서보', match: /^좌우 서보 2/ },
      { port: 'IN1', label: '칸 센서 (적외선)', match: /^칸 센서 IN1/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '배터리케이스 1 → CPU 전원', match: /^배터리 왼 \(/ },
      { port: '전원', label: '배터리케이스 2 → CPU 전원', match: /^배터리 오른 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'wheels', afterHolder: last('05'), focusPt: new V3(0, 170, 0),
        name: '★ 바퀴 시험: 모터 1과 2가 두 바퀴를 서로 반대로 돌린다. 마주 보는 쪽이 앞으로 간다', short: '05 · ★ 바퀴 시험',
      },
      {
        id: 'grip', afterHolder: last('06'), focusPt: new V3(0, 130, -40),
        name: '★ 모으기 시험: 서보 1이 두 바퀴를 벌렸다가 모은다', short: '06 · ★ 모으기 시험',
      },
      {
        id: 'rack', afterHolder: last('08'), focusPt: new V3(0, 220, 110),
        name: '★ 승강기 시험: 모터 3과 4가 비행기 받침 네 칸을 내렸다가 올린다', short: '08 · ★ 승강기 시험',
      },
      {
        id: 'turn', afterHolder: last('09'), focusPt: new V3(0, 120, 0),
        name: '★ 좌우 시험: 서보 2가 돌림판을 왼쪽과 오른쪽으로 돌린다', short: '09 · ★ 좌우 시험',
      },
      {
        id: 'all', afterHolder: last('11'), focusPt: new V3(0, 190, 0),
        name: '★ 쏘기 시험: 앞에 사람이 없는지 보고, 비행기를 내린 다음 도는 바퀴를 모아 쏜다', short: '11 · ★ 쏘기 시험',
      },
    ],
    // 비행기는 부품이 아니므로 조립하는 동안과 분해 보기에서는 감춘다 (규칙 10.9.6)
    onPose(T) { e.showProps(apart < 0.001 && T >= ad.N - 1); },
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      if (testing !== id) neutral();
      testing = id;
      const swing = Math.sin(Math.PI * phase) ** 2;     // 갔다가 제자리로
      if (id === 'wheels') e.setWheels(720 * phase);
      if (id === 'grip') e.setGrip(1 - swing);
      if (id === 'rack') e.setRack(1 - swing);
      if (id === 'turn') e.setTurn(e.TURN.max * Math.sin(2 * Math.PI * phase));
      if (id === 'all') shootOnce(phase);
    },
  });
  const { rate, getManual, setExplode } = ad;
  ad.setExplode = (x) => { apart = x; setExplode(x); };
  ad.full.expandByPoint(new V3(0, -150, 0));            // 아래쪽 조작 패널에 바닥이 가리지 않게 구도를 올린다
  Object.defineProperty(ad, 'rate', { get: () => (testing === 'all' ? ALL_RATE : testing ? TEST_RATE : rate) });
  let manual = null;
  ad.getManual = () => {
    testing = null;
    rest();
    if (!manual) {
      manual = getManual();
      const { pose } = manual;
      manual.pose = (...a) => { e.showProps(false); return pose.apply(manual, a); };      // 쪽은 볼 때마다 그리므로 그때마다 감춘다
    }
    return manual;
  };
  ad.fn = shootFn(e, rest);
  return ad;
}

// 기능 조작: 펼침 = 쏘기 · 다시 싣기 · 바퀴 돌리기 · 바퀴 모으기 · 방향, 접힘 = 조절바
// 지금 할 수 없는 버튼은 꺼 둔다. 도는 바퀴를 모으면 비행기가 나가므로, 모으기는 바퀴가 멈춰 있을 때만 된다
function shootFn(e, rest) {
  const zero = { rate: 1, speed: 0, gap: 30, rack: 1, turn: 0 };
  const start = { spin: false, grip: false, aim: '0' };
  const v = { ...zero, ...start };
  const live = { ...zero };
  let wheels = 0, speed = 0, grip = 0, rack = 1, turn = 0;       // 지금 자세. speed = 바퀴 (°/초)
  let next = 0;                                                  // 다음에 쏠 비행기
  let task = null, state = 'rest', hold = false, on = false;     // hold = 쏘느라 바퀴를 모은 동안

  // ── 저마다 목표까지 따라간다. 비행기를 물지 않게 바퀴는 다 벌어진 다음에 돈다
  const goal = {
    grip: () => (hold || v.grip ? 1 : 0),
    speed: () => ((v.spin || state === 'shoot') && (hold || grip === 0) ? SPIN : 0),
    turn: () => +v.aim,
  };
  const still = () => grip === goal.grip() && speed === goal.speed() && turn === goal.turn();
  const toRack = (to) => (dt) => { rack = toward(rack, to, (LIFT_SPEED / e.RACK.travel) * dt); return rack === to; };

  /** 쏘기: 바퀴를 벌려 돌리고, 한 대를 바퀴 사이로 내리고, 모은다. 비행기는 바퀴 테두리와 같은 빠르기로 나간다 */
  function* shoot() {
    yield still;
    yield toRack(e.rackFor(next));
    hold = true;
    yield still;
    let far = 0;
    yield (dt) => {
      far += speed * RIM * dt;
      const q = flying(e, far);
      e.setPlane(next, q);
      if (e.TAIL + far > REACH) hold = false;                    // 비행기가 지나가면 벌린다
      return !q;
    };
    yield still;
    next++;
  }
  /** 다시 싣기: 승강기를 끝까지 올리고 네 칸을 채운다 */
  function* refill() {
    yield toRack(1);
    for (let i = 0; i < PLANES; i++) e.setPlane(i, 'shelf');
    next = 0;
  }
  const begin = (name, steps) => { state = name; task = { steps, now: steps.next().value }; };

  function show() {
    e.setAll({ wheels, grip: ease(grip), rack, turn });
    live.speed = v.speed = speed;
    live.gap = v.gap = 30 * (1 - ease(grip));
    live.rack = v.rack = rack;
    live.turn = v.turn = -turn;                                  // 조절바에서도 왼쪽이 왼쪽
  }
  /** 지금 누를 수 없는 버튼은 흐리게 하고 눌리지 않게 한다 */
  const free = () => state === 'rest';
  const can = {
    shoot: () => free() && next < PLANES,
    refill: () => free() && next > 0,
    grip: () => free() && !v.spin && speed === 0,
    aim: free,
  };
  function lights() {
    for (const s of document.querySelectorAll('[data-wpr]')) {
      const b = s.closest('button'), off = !can[s.dataset.wpr]();
      if (b && b.disabled !== off) { b.disabled = off; b.style.opacity = off ? 0.4 : ''; }
    }
  }
  const label = (id, text) => `<span data-wpr="${id}">${text}</span>`;
  const percent = (max) => (x) => `${Math.round((x / max) * 100)}%`;
  const side = (x) => (Math.abs(x) < 0.5 ? '0°' : `${x < 0 ? '왼' : '오른'} ${Math.round(Math.abs(x))}°`);

  return {
    title: '',
    get items() {
      return [
        { type: 'actions', items: [{ id: 'shoot', label: label('shoot', '쏘기'), hot: true }, { id: 'refill', label: label('refill', '다시 싣기') }] },
        { type: 'toggles', items: [{ id: 'spin', label: '바퀴 돌리기' }, { id: 'grip', label: label('grip', '바퀴 모으기') }] },
        { type: 'seg', id: 'aim', label: '방향', wide: true, options: AIM.map(([k, t]) => [k, label('aim', t)]) },
        { type: 'bar', id: 'rate', label: '빠르기', col: 'ca', min: 0.5, max: 4, step: 0.5, fmt: (x) => `${(Math.round(x * 2) / 2).toFixed(1)}배` },
        { type: 'bar', id: 'gap', label: '바퀴 사이', col: 'cb', min: 0, max: 30, step: 0.5, fmt: (x) => `${Math.round(x)} mm` },
        { type: 'bar', id: 'rack', label: '승강기', col: 'ca', min: 0, max: 1, step: 0.01, fmt: percent(1) },
        { type: 'bar', id: 'turn', label: '방향', col: 'cb', min: -18, max: 18, step: 0.1, fmt: side },
      ];
    },
    v,
    set(id, x) {
      if (id === 'rate') { live.rate = x; return; }
      if (id === 'spin') { v.spin = !!x; if (x) v.grip = false; return 'rebuild'; }
      if (id === 'grip') { if (can.grip()) v.grip = !!x; return 'rebuild'; }
      if (!can[id]?.()) return;
      if (id === 'aim') v.aim = String(x);
      if (id === 'shoot') { v.spin = true; v.grip = false; begin('shoot', shoot()); }
      if (id === 'refill') begin('refill', refill());
      return 'rebuild';
    },
    update(dt) {
      let rest = Math.min(dt, 0.1) * live.rate, moved = !on;
      on = true;
      while (rest > 1e-9 && (task || speed || !still())) {
        const step = Math.min(1 / 60, rest);
        rest -= step;
        moved = true;
        speed = toward(speed, goal.speed(), (SPIN / T_SPIN) * step);
        grip = toward(grip, goal.grip(), step / T_GRIP);
        turn = toward(turn, goal.turn(), TURN_SPEED * step);
        wheels = (wheels + speed * step) % 360;
        if (!task?.now(step)) continue;
        task.now = task.steps.next().value;
        if (!task.now) { task = null; state = 'rest'; }
      }
      if (moved) show();
      lights();
      return moved;
    },
    live,
    stats: () => [['상태', state], ['남은 비행기', `${PLANES - next}`], ['바퀴', `${Math.round(speed)}`], ['모음', grip.toFixed(1)]],
    busy: () => !!task || !still(),
    exit() {
      Object.assign(v, zero, start);
      Object.assign(live, zero);
      wheels = speed = grip = turn = next = 0;
      rack = 1;
      task = null;
      state = 'rest';
      hold = on = false;
      rest();
    },
  };
}
