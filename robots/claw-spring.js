import { buildClawSpring, EXPLODE } from '../src/claw-spring/assemble.js';
import { SHEETS } from '../src/claw-spring/assembly.js';
import { CRANK0, pushed, rocker } from '../src/claw-spring/linkage.js';
import { detailAdapter, ease, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'claw-spring', name: '튀어나오는 손톱 로봇', mods: 7 };

const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ALL_RATE = 0.12;      // 마지막 "손톱" 시험은 차례가 많아 더 천천히

const T_HAND = 0.6, T_SLIDE = 0.18, T_LOCK = 0.25;      // 주먹, 걸쇠 한 칸, 걸쇠 잠그기 (초)
const T_POP = 0.16, T_BOUNCE = 0.16, BOUNCE = 7;        // 손톱이 나오는 시간(실제는 약 0.06초), 멈춤에 닿고 되튀는 시간과 거리 (mm)
const CRANK_SPEED = 220, ARM_SPEED = 45;                // 크랭크, 팔꿈치 (°/초)
const NEXT = [0, 0.45, 0.7, 1];                         // 걸쇠를 이만큼 열면 손톱이 0, 1, 2, 3개 풀린다 (왼쪽부터)
const COUNT = 3;

const mix = (a, b, k) => a + (b - a) * k;
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
/** 풀린 지 t초 뒤에 나온 정도: 멈춤까지 튀어 나갔다가 조금 되튄다 (mm) */
const pop = (t, far) => (t <= 0 ? 0 : t < T_POP ? far * (t / T_POP) ** 1.5 : far - BOUNCE * Math.sin(Math.PI * clamp((t - T_POP) / T_BOUNCE, 0, 1)));

export async function makeAdapter(ctx) {
  const e = await buildClawSpring(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();
  const last = (k) => e.order[k][e.order[k].length - 1];
  const rest = { crank: 0, claws: [0, 0, 0], slide: 0, fist: 0, elbow: 0 };
  let testing = null, apart = 0;
  // 마지막 시험: 주먹을 만들고, 손톱을 차례로 내고, 크랭크로 다시 건다
  function clawsOnce(phase) {
    const t = phase * 8, k = (a, b) => ease(clamp((t - a) / (b - a), 0, 1)), far = e.CLAW.travel;
    const front = 360 + e.WAIT;                       // 앞에서 기다리는 자리까지 가는 길에 한 번 뒤를 지난다
    const crank = front * k(0, 1.4) + 360 * k(4.2, 6) - e.WAIT * k(6.6, 7.4);
    const claws = [3, 2.6, 2.2].map((at) => (t < 4.2 + 1.8 ? Math.min(pop(t - at, far), pushed(CRANK0 + crank)) : 0));
    if (t > 4.2 && t < 6) lockAt(crank - front, claws);
    e.setAll({ crank, claws, slide: t < 5.1 ? NEXT[1] * k(2, 2.2) + (NEXT[2] - NEXT[1]) * k(2.4, 2.6) + (1 - NEXT[2]) * k(2.8, 3) : 0, fist: k(1, 1.7) - k(6.6, 7.4), elbow: 12 * (k(1.4, 2) - k(6, 6.6)) });
  }
  /** 크랭크가 뒤를 지난 다음에는 손톱이 걸쇠에 걸려 있다 */
  function lockAt(turned, claws) {
    if (turned < e.BACK - e.WAIT) return;
    claws.forEach((c, i) => { claws[i] = Math.min(0, c); });
  }
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.95, 0.5, -0.85], fit: 1.65, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '크랭크 모터 왼', match: /^크랭크 모터 왼 M1/ },
      { port: 'M2', label: '크랭크 모터 오른', match: /^크랭크 모터 오른 M2/ },
      { port: 'M3', label: '손 모터', match: /^손 모터 M3/ },
      { port: 'OUT1', label: '걸쇠 서보', match: /^걸쇠 서보 1/ },
      { port: 'OUT2', label: '팔꿈치 서보', match: /^팔꿈치 서보 2/ },
      { port: 'IN1', label: '밀대 센서 (접촉)', match: /^밀대 센서 IN1/ },
      { port: 'IN2', label: '박자 센서 (접촉)', match: /^박자 센서 IN2/ },
      { port: 'IN3', label: '앞 센서 (적외선)', match: /^앞 센서 IN3/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '배터리케이스 1 → CPU 전원', match: /^배터리 1 \(/ },
      { port: '전원', label: '배터리케이스 2 → CPU 전원', match: /^배터리 2 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'crank', afterHolder: last('03'), focusPt: new V3(0, 170, 120),
        name: '★ 밀대 시험: 모터 1과 2가 크랭크를 돌려 밀대를 앞뒤로 보낸다', short: '03 · ★ 밀대 시험',
      },
      {
        id: 'latch', afterHolder: last('04'), focusPt: new V3(-12, 244, 127),
        name: '★ 걸쇠 시험: 서보 1이 걸쇠 막대를 옆으로 밀었다가 되돌린다', short: '04 · ★ 걸쇠 시험',
      },
      {
        id: 'hand', afterHolder: last('05'), focusPt: new V3(0, 162, -10),
        name: '★ 손 시험: 모터 3이 손가락을 접었다가 편다', short: '05 · ★ 손 시험',
      },
      {
        id: 'elbow', afterHolder: last('06'), focusPt: new V3(0, 150, 90),
        name: '★ 팔꿈치 시험: 서보 2가 팔을 들었다가 내린다', short: '06 · ★ 팔꿈치 시험',
      },
      {
        id: 'all', afterHolder: last('07'), focusPt: new V3(0, 180, 0),
        name: '★ 손톱 시험: 고무줄을 걸고 앞에 사람이 없는지 본 다음, 손톱을 차례로 냈다가 다시 건다', short: '07 · ★ 손톱 시험',
      },
    ],
    // 고무줄은 부품이 아니므로 조립하는 동안과 분해 보기에서는 감춘다 (규칙 10.9)
    onPose(T) { e.showProps(apart < 0.001 && T >= ad.N - 1); },
    // reset()은 조립 중에 감춘 부품까지 다시 켜므로 여기서는 쓰지 않는다
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      testing = id;
      const swing = Math.sin(Math.PI * phase) ** 2;     // 갔다가 제자리로
      if (id === 'all') { clawsOnce(phase); return; }
      const crank = id === 'crank' ? 360 * phase : 0, push = Math.min(0, pushed(CRANK0 + crank));
      e.setAll({ ...rest, crank, claws: [push, push, push], slide: id === 'latch' ? swing : 0, fist: id === 'hand' ? swing : 0, elbow: id === 'elbow' ? e.ELBOW.max * swing : 0 });
    },
  });
  const { rate, getManual, setExplode } = ad;
  ad.setExplode = (x) => { apart = x; setExplode(x); };
  ad.full.expandByPoint(new V3(0, -90, -100));          // 앞으로 나온 손톱까지 보이고, 아래쪽 조작 패널에 바닥이 가리지 않는 구도
  Object.defineProperty(ad, 'rate', { get: () => (testing === 'all' ? ALL_RATE : testing ? TEST_RATE : rate) });
  let manual = null;
  ad.getManual = () => {
    testing = null;
    e.reset();
    if (!manual) {
      manual = getManual();
      const { pose } = manual;
      manual.pose = (...a) => { e.showProps(false); return pose.apply(manual, a); };      // 쪽은 볼 때마다 그리므로 그때마다 감춘다
    }
    return manual;
  };
  ad.fn = clawFn(e);
  return ad;
}

// 기능 조작: 펼침 = 손톱 모두 · 손톱 하나 · 손톱 넣기 · 주먹 · 팔 들기, 접힘 = 조절바
// 손톱은 주먹일 때, 밀대가 앞에서 기다릴 때만 나온다. 손을 펴면 손톱부터 넣는다
function clawFn(e) {
  const zero = { rate: 1, claw: 0, pusher: 0, elbow: 0 };
  const off = { fist: false, up: false };
  const v = { ...zero, ...off };
  const live = { ...zero };
  const far = e.CLAW.travel, loop = e.BACK - e.WAIT;         // 다시 걸 때 앞에서 뒤 끝까지 도는 각
  let crank = 0, claws = [0, 0, 0], slide = 0, fist = 0, elbow = 0;      // 지금 자세
  let out = 0, want = 0;                                     // 나와 있는 손톱 수, 바라는 수
  let program = null, task = null, on = false;

  // ── 한 동작: 남은 시간을 받아 움직이고, 끝나면 true
  const during = (time, f = () => {}) => { let t = 0; return (dt) => { t = t + dt > time - 1e-6 ? time : t + dt; f(t / time, t); return t === time; }; };
  const toHand = (to) => { const from = fist; return during(T_HAND, (k) => { fist = mix(from, to, ease(k)); }); };
  const push = (c) => Math.min(c, pushed(CRANK0 + crank));

  /** 다음 손톱 하나: 걸쇠를 한 칸 열면 고무줄이 당겨 튀어 나온다 */
  function release() {
    const from = slide, to = NEXT[out + 1], i = COUNT - 1 - out, at = T_SLIDE * 0.75;      // 왼쪽 손톱부터
    return during(T_SLIDE + T_POP + T_BOUNCE, (k, t) => {
      slide = mix(from, to, clamp(t / T_SLIDE, 0, 1));
      claws[i] = pop(t - at, far);
    });
  }
  /** 다시 걸기 1: 크랭크가 밀대를 뒤 끝까지 보내며 손톱을 민다. 2: 걸쇠를 잠근다. 3: 밀대가 앞으로 돌아온다 */
  function* rewind(home) {
    const start = crank;
    yield during((home + loop - start) / CRANK_SPEED, (k) => { crank = mix(start, home + loop, k); claws = claws.map(push); });
    const from = slide;
    yield during(from ? T_LOCK : 0.01, (k) => { slide = from * (1 - k); });
    yield during((360 - loop) / CRANK_SPEED, (k) => { crank = home + loop + (360 - loop) * k; claws = claws.map(() => push(0)); });
    crank = e.WAIT;
    claws = [0, 0, 0];
  }

  function* run() {
    yield* rewind(e.WAIT);                                   // 켜면 밀대를 한 번 돌려 앞에 둔다
    for (;;) {
      if (want < out) { yield* rewind(crank); out = 0; }
      else if (fist !== +v.fist) yield toHand(+v.fist);
      else if (want > out) { yield release(); out++; }
      else yield null;
    }
  }

  function show() {
    e.setAll({ crank, claws, slide, fist, elbow });
    live.claw = v.claw = Math.max(0, ...claws);
    live.pusher = v.pusher = rocker(CRANK0 + crank).a;
    live.elbow = v.elbow = elbow;
  }

  const deg = (x) => `${Math.round(x) || 0}°`;
  return {
    title: '',
    get items() {
      return [
        { type: 'actions', items: [{ id: 'out', label: '손톱 모두', hot: true }, { id: 'one', label: '손톱 하나' }, { id: 'in', label: '손톱 넣기' }] },
        { type: 'toggles', items: [{ id: 'fist', label: '주먹' }, { id: 'up', label: '팔 들기' }] },
        { type: 'bar', id: 'rate', label: '빠르기', col: 'ca', min: 0.5, max: 4, step: 0.5, fmt: (x) => `${(Math.round(x * 2) / 2).toFixed(1)}배` },
        { type: 'bar', id: 'claw', label: '손톱', col: 'cb', min: 0, max: far, step: 0.5, fmt: (x) => `${Math.round(x)} mm` },
        { type: 'bar', id: 'pusher', label: '밀대', col: 'ca', min: -30, max: 34, step: 0.5, fmt: deg },
        { type: 'bar', id: 'elbow', label: '팔', col: 'cb', min: 0, max: e.ELBOW.max, step: 0.5, fmt: deg },
      ];
    },
    v,
    set(id, x) {
      if (id === 'rate') live.rate = x;
      if (id === 'up') v.up = !!x;
      if (id === 'fist') { v.fist = !!x; if (!v.fist) want = 0; }
      if (id === 'in') want = 0;
      if (id === 'out' || id === 'one') {
        want = id === 'out' ? COUNT : Math.min(COUNT, want + 1);
        v.fist = true;
        return 'rebuild';
      }
    },
    update(dt) {
      let rest = Math.min(dt, 0.1) * live.rate, moved = !on;
      if (!on) { on = true; program = run(); task = null; }
      const to = v.up ? e.ELBOW.max : 0;                     // 팔은 다른 동작과 함께 움직여도 된다
      if (elbow !== to) { elbow += clamp(to - elbow, -ARM_SPEED * rest, ARM_SPEED * rest); moved = true; }
      while (rest > 1e-9) {
        task ??= program.next().value;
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
    stats: () => [['나온 손톱', `${out}`], ['주먹', `${fist}`], ['걸쇠', slide.toFixed(2)]],
    busy: () => !!task || want !== out || elbow !== (v.up ? e.ELBOW.max : 0),
    exit() {
      Object.assign(v, zero, off);
      Object.assign(live, zero);
      crank = slide = fist = elbow = out = want = 0;
      claws = [0, 0, 0];
      program = task = null;
      on = false;
      e.reset();
    },
  };
}
