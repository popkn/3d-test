import { buildClawServo, EXPLODE } from '../src/claw-servo/assemble.js';
import { SHEETS } from '../src/claw-servo/assembly.js';
import { detailAdapter, ease, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'claw-servo', name: '밀어내는 손톱 로봇', mods: 7 };

const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ALL_RATE = 0.14;      // 마지막 "손톱" 시험은 차례가 많아 더 천천히

const OUT = 90;                                         // 나와서 멈추는 길이 (mm). 끝(95)까지 갔다가 조금 돌아온다
const T_OUT = 0.3, T_SETTLE = 0.2, T_IN = 0.5;          // 손톱이 나오기, 자리 잡기, 들어가기 (초)
const T_HAND = 0.6, T_NOD = 0.8;                        // 주먹, 손목 까딱이기 한 번 (초)
const ARM_SPEED = 45;                                   // 팔꿈치 (°/초)
const NODS = 3;                                         // 이어서 누를 수 있는 까딱이기

const mix = (a, b, k) => a + (b - a) * k;
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));

export async function makeAdapter(ctx) {
  const e = await buildClawServo(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();
  const last = (k) => e.order[k][e.order[k].length - 1];
  const rest = { claws: 0, wrist: 0, fist: 0, elbow: 0 };
  let testing = null;
  // 마지막 시험: 주먹을 만들고, 팔을 들고, 손톱을 내밀고, 까딱이고, 다시 넣는다
  function clawsOnce(phase) {
    const t = phase * 7, k = (a, b) => ease(clamp((t - a) / (b - a), 0, 1));
    e.setAll({ claws: OUT * (k(1.5, 1.9) - k(4.6, 5.2)), wrist: 720 * k(2.4, 4.2), fist: k(0, 0.7) - k(5.3, 6), elbow: 15 * (k(0.7, 1.4) - k(6, 6.8)) });
  }
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.95, 0.5, -0.85], fit: 1.8, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '손목 모터 왼', match: /^손목 모터 왼 M1/ },
      { port: 'M2', label: '손목 모터 오른', match: /^손목 모터 오른 M2/ },
      { port: 'M3', label: '손 모터', match: /^손 모터 M3/ },
      { port: 'OUT1', label: '손톱 서보', match: /^손톱 서보 1/ },
      { port: 'OUT2', label: '팔꿈치 서보', match: /^팔꿈치 서보 2/ },
      { port: 'IN1', label: '누름 센서 (접촉)', match: /^누름 센서 IN1/ },
      { port: 'IN2', label: '앞 센서 (적외선)', match: /^앞 센서 IN2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '배터리케이스 1 → CPU 전원', match: /^배터리 1 \(/ },
      { port: '전원', label: '배터리케이스 2 → CPU 전원', match: /^배터리 2 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'claws', afterHolder: last('03'), focusPt: new V3(0, 205, 90),
        name: '★ 손톱 밀기 시험: 서보 1이 손톱 세 개를 함께 밀어냈다가 넣는다', short: '03 · ★ 손톱 밀기 시험',
      },
      {
        id: 'hand', afterHolder: last('04'), focusPt: new V3(0, 162, -10),
        name: '★ 손 시험: 모터 3이 손가락을 접었다가 편다', short: '04 · ★ 손 시험',
      },
      {
        id: 'wrist', afterHolder: last('05'), focusPt: new V3(0, 180, 120),
        name: '★ 손목 시험: 모터 1과 2가 손목을 위아래로 까딱인다', short: '05 · ★ 손목 시험',
      },
      {
        id: 'elbow', afterHolder: last('06'), focusPt: new V3(0, 150, 140),
        name: '★ 팔꿈치 시험: 서보 2가 팔을 들었다가 내린다', short: '06 · ★ 팔꿈치 시험',
      },
      {
        id: 'all', afterHolder: last('07'), focusPt: new V3(0, 180, 30),
        name: '★ 손톱 시험: 앞에 사람이 없는지 보고, 주먹을 만들어 손톱을 내밀고 까딱인 다음 넣는다', short: '07 · ★ 손톱 시험',
      },
    ],
    // reset()은 조립 중에 감춘 부품까지 다시 켜므로 여기서는 쓰지 않는다
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      testing = id;
      const swing = Math.sin(Math.PI * phase) ** 2;     // 갔다가 제자리로
      if (id === 'all') { clawsOnce(phase); return; }
      e.setAll({
        ...rest,
        ...(id === 'claws' && { claws: OUT * swing }),
        ...(id === 'hand' && { fist: swing }),
        ...(id === 'wrist' && { wrist: 720 * phase }),
        ...(id === 'elbow' && { elbow: e.ELBOW.max * swing }),
      });
    },
  });
  const { rate, getManual } = ad;
  ad.full.expandByPoint(new V3(0, -90, -100));          // 앞으로 나온 손톱까지 보이고, 아래쪽 조작 패널에 바닥이 가리지 않는 구도
  Object.defineProperty(ad, 'rate', { get: () => (testing === 'all' ? ALL_RATE : testing ? TEST_RATE : rate) });
  let manual = null;
  ad.getManual = () => {
    testing = null;
    e.reset();
    return manual ??= getManual();
  };
  ad.fn = clawFn(e);
  return ad;
}

// 기능 조작: 펼침 = 손톱 내기 · 손톱 넣기 · 손목 까딱 · 주먹 · 팔 들기, 접힘 = 조절바
// 손톱은 주먹일 때만 나온다. 손을 펴면 손톱부터 넣는다. 손목과 팔은 다른 동작과 함께 움직여도 된다
function clawFn(e) {
  const zero = { rate: 1, claw: 0, wrist: 0, elbow: 0 };
  const off = { fist: false, up: false };
  const v = { ...zero, ...off };
  const live = { ...zero };
  let claws = 0, wrist = 0, fist = 0, elbow = 0;             // 지금 자세
  let out = false, want = false, nods = 0;                   // 나와 있나, 내밀고 싶나, 남은 까딱이기
  let task = null, on = false;

  // ── 한 동작: 남은 시간을 받아 움직이고, 끝나면 true
  const during = (time, f) => { let t = 0; return (dt) => { t = t + dt > time - 1e-6 ? time : t + dt; f(t / time, t); return t === time; }; };
  const toHand = (to) => { const from = fist; return during(T_HAND, (k) => { fist = mix(from, to, ease(k)); }); };
  const push = () => during(T_OUT + T_SETTLE, (k, t) => {
    const a = clamp(t / T_OUT, 0, 1), b = clamp((t - T_OUT) / T_SETTLE, 0, 1);
    claws = e.PUSH.max * (1 - (1 - a) ** 2) + (OUT - e.PUSH.max) * ease(b);
  });
  const pull = () => during(T_IN, (k) => { claws = OUT * (1 - ease(k)); });

  /** 다음에 할 동작. 없으면 null */
  function next() {
    if (out && !want) { out = false; return pull(); }
    if (fist !== +v.fist) return toHand(+v.fist);
    if (want && !out) { out = true; return push(); }
    return null;
  }

  function show() {
    e.setAll({ claws, wrist, fist, elbow });
    live.claw = v.claw = claws;
    live.wrist = v.wrist = e.tilt();
    live.elbow = v.elbow = elbow;
  }
  const high = () => (v.up ? e.ELBOW.max : 0);

  const deg = (x) => `${Math.round(x) || 0}°`;
  return {
    title: '',
    get items() {
      return [
        { type: 'actions', items: [{ id: 'out', label: '손톱 내기', hot: true }, { id: 'in', label: '손톱 넣기' }, { id: 'nod', label: '손목 까딱' }] },
        { type: 'toggles', items: [{ id: 'fist', label: '주먹' }, { id: 'up', label: '팔 들기' }] },
        { type: 'bar', id: 'rate', label: '빠르기', col: 'ca', min: 0.5, max: 4, step: 0.5, fmt: (x) => `${(Math.round(x * 2) / 2).toFixed(1)}배` },
        { type: 'bar', id: 'claw', label: '손톱', col: 'cb', min: 0, max: e.PUSH.max, step: 0.5, fmt: (x) => `${Math.round(x)} mm` },
        { type: 'bar', id: 'wrist', label: '손목', col: 'ca', min: -9, max: 9, step: 0.1, fmt: deg },
        { type: 'bar', id: 'elbow', label: '팔', col: 'cb', min: 0, max: e.ELBOW.max, step: 0.5, fmt: deg },
      ];
    },
    v,
    set(id, x) {
      if (id === 'rate') live.rate = x;
      if (id === 'up') v.up = !!x;
      if (id === 'fist') { v.fist = !!x; if (!v.fist) want = false; }
      if (id === 'in') want = false;
      if (id === 'nod') nods = Math.min(NODS, nods + 1);
      if (id === 'out') { want = v.fist = true; return 'rebuild'; }
    },
    update(dt) {
      let rest = Math.min(dt, 0.1) * live.rate, moved = !on;
      on = true;
      if (elbow !== high()) { elbow += clamp(high() - elbow, -ARM_SPEED * rest, ARM_SPEED * rest); moved = true; }
      if (nods) {
        wrist += (360 / T_NOD) * rest;
        if (wrist >= 360) { nods--; wrist = nods ? wrist - 360 : 0; }
        moved = true;
      }
      while (rest > 1e-9) {
        task ??= next();
        if (!task) break;                                    // 기다리는 중
        const step = Math.min(1 / 60, rest);
        rest -= step;
        moved = true;
        if (task(step)) task = null;
      }
      if (moved) show();
      return moved;
    },
    live,
    stats: () => [['손톱', out ? '나옴' : '들어감'], ['주먹', `${fist}`], ['까딱', `${nods}`]],
    busy: () => !!task || want !== out || fist !== +v.fist || !!nods || elbow !== high(),
    exit() {
      Object.assign(v, zero, off);
      Object.assign(live, zero);
      claws = wrist = fist = elbow = nods = 0;
      out = want = on = false;
      task = null;
      e.reset();
    },
  };
}
