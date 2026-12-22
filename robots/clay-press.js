import { buildClayPress, EXPLODE } from '../src/clay-press/assemble.js';
import { SHEETS, TRACK } from '../src/clay-press/assembly.js';
import { pressForce, pressPose } from '../src/clay-press/linkage.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'clay-press', name: '점토 프레스', mods: 7 };

const P = TRACK.press;
const PRESS_SPEED = 44;     // 누름 서보 빠르기 (°/s): 1초쯤에 다 내려온다
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const SWAP_TIME = 2.4;      // 받침 기둥을 바꾸는 동안 강조해서 보여 주는 시간 (초)
const TOUCH_TIME = 0.5, HOLD_TIME = 0.6;                // 단추를 누르고 있는 시간 · 다 누르고 멈추는 시간 (초)
const GAP = 10;             // 두 받침을 비교하는 틈 = 점토를 누른 두께 (mm)

// 서보 각도는 올린 자세를 0°로 센다. 받침마다 서보가 갈 수 있는 끝과, 틈이 GAP이 되는 각도
const reach = (raised) => (raised ? P.expDownDeg : P.downDeg) - P.upDeg;
function atGap(raised) {
  let [lo, hi] = [0, reach(raised)];
  for (let i = 0; i < 30; i++) {
    const mid = (lo + hi) / 2;
    if (pressPose(P.upDeg + mid, P, raised).gap > GAP) lo = mid; else hi = mid;
  }
  return lo;
}
const kg = (deg) => pressForce(P.upDeg + deg, P).toFixed(1);

// 실험: 받침 기둥의 길이
const LOW = { max: reach(0), stop: atGap(0) }, HIGH = { max: reach(P.raise), stop: atGap(P.raise) };
const BEDS = {
  low: { ...LOW, label: '낮은 받침 (5 mm)', note: `무릎이 거의 펴질 때 가장 세게 눌러요. ${GAP} mm까지 누를 때 힘은 약 ${kg(LOW.stop)} kg이에요(계산값). 받침을 높이면 어떻게 될까요?` },
  high: { ...HIGH, label: '높은 받침 (15 mm)', note: `같은 ${GAP} mm라도 무릎이 더 굽었을 때 눌러서 힘이 약 ${kg(HIGH.stop)} kg뿐이에요(계산값). 무릎이 펴질수록 힘이 커져요.` },
};
const KNEE = ['upper', 'lower', 'rod'];

// target 쪽으로 speed(1초에) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildClayPress(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  // 시작 단추(접촉 센서): 누르면 스위치가 들어가고 센서를 강조한다
  const sensor = e.order['07'].find((h) => h.userData.id === 'sensor-touch');
  let sw = null, down = false;
  sensor.traverse((o) => { if (o.userData.press) sw = o; });
  const button = (x) => { if (down === x) return; down = x; sw?.userData.press(x); setHighlight(sensor, x); };
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.4, 0.3, -1], fit: 1.45, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'OUT1', label: '누름 서보', match: /^누름 서보 OUT1/ },
      { port: 'IN1', label: '접촉 센서 (시작 단추)', match: /^시작 단추 \(/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '안쪽 배터리케이스 → CPU 전원', match: /^배터리 안 \(/ },
      { port: '전원', label: '바깥쪽 배터리케이스 → CPU 전원', match: /^배터리 바깥 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'press', afterHolder: last('05'), focusPt: new V3(P.g[0], P.g[1] - P.up, 0),
        name: '★ 누름 시험: 서보가 무릎 링크를 펴면 누름판이 수평으로 내려온다', short: '05 · ★ 누름 시험',
      },
      {
        id: 'button', afterHolder: last('07'), focusPt: new V3(0, P.g[1] / 2, 0),
        name: '★ 단추 시험: 시작 단추를 누르면 누름판이 내려왔다가 올라간다', short: '07 · ★ 단추 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setPress(P.upDeg); button(false); }
      testing = id;
      const lead = id === 'button' ? 0.25 : 0;          // 단추를 먼저 누른다
      const k = Math.sin(Math.PI * Math.max(0, phase - lead) / (1 - lead)) ** 2;   // 갔다가 제자리로
      if (id === 'button') button(phase > 0.05 && phase < lead + 0.05);
      if (id) e.setPress(P.upDeg + reach(0) * k);
    },
  });
  // 아래쪽 조작 패널에 받침이 가리지 않게 구도를 올린다
  ad.full.expandByPoint(new V3(0, -90, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = pressFn(e, button);
  return ad;
}

// 기능 조작: 펼침 = 받침 높이 실험 · 시작 단추 · 10 mm까지 누르기 · 무릎 보기 · 접힘 = 조절바
function pressFn(e, button) {
  const start = { bed: 'low', knee: false, press: 0, force: 0, gap: 0 };
  const v = { ...start };
  const live = { press: 0, force: 0, gap: 0 };
  let on = false, bed = 'low', want = 0;                // bed: 지금 단 받침 · want: 누름 서보가 갈 각도 (°, 0 = 올림)
  let swap = -1;                                        // 받침 바꾸기: -1 = 안 함, 0부터 지난 시간
  let step = -1, clock = 0;                             // 단추 동작: 0 누르기 · 1 내리기 · 2 멈추기 · 3 올리기
  const lit = new Map();

  const light = (k, x) => { if (!!lit.get(k) !== x) { lit.set(k, x); setHighlight(e.pivots[k], x); } };
  function show() {
    for (const k of KNEE) light(k, v.knee);
    light('bed', swap >= 0);
  }
  const target = (x) => { want = v.press = x; };
  const stopCycle = () => { step = -1; clock = 0; button(false); };
  function read(r) {
    v.force = live.force = r.force;
    v.gap = live.gap = r.gap;
  }
  read(e.setPress(P.upDeg));

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'bed', label: '점토를 올리는 받침', wide: true, options: Object.entries(BEDS).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'start', label: '시작 단추 누르기', hot: true }, { id: 'stop', label: `${GAP} mm까지 누르기` }] },
        { type: 'toggles', items: [{ id: 'knee', label: '무릎 링크 보기' }] },
        { type: 'note', text: BEDS[v.bed].note },
        { type: 'bar', id: 'press', label: '누름 서보', col: 'ca', min: 0, max: BEDS[v.bed].max, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'force', label: '누르는 힘', col: 'cb', min: 0, max: 2.5, step: 0.1, fmt: (x) => `약 ${x.toFixed(1)} kg` },
        { type: 'bar', id: 'gap', label: '판과 받침 사이', col: 'ca', min: 0, max: 36, step: 1, fmt: (x) => `${Math.round(x)} mm` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'force' || id === 'gap') return;       // 힘과 틈은 보여 주기만 한다
      if (id === 'knee') { v.knee = !!x; show(); return; }
      if (id === 'start') {
        if (step < 0) { step = clock = 0; target(0); }
        return;
      }
      stopCycle();                                      // 직접 조작하면 단추 동작을 멈춘다
      if (id === 'bed') { v.bed = x; target(BEDS[x].stop); return 'rebuild'; }   // 판을 올리고 받침을 바꾼 다음 눌러 본다
      if (id === 'stop') target(Math.abs(want - BEDS[v.bed].stop) < 0.1 ? 0 : BEDS[v.bed].stop);
      if (id === 'press') target(Math.min(x, BEDS[v.bed].max));
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      const change = bed !== v.bed || swap >= 0;
      if (change && live.press === 0) {
        if (swap < 0) { swap = 0; show(); }
        swap += dt;
        if (swap > SWAP_TIME / 2 && bed !== v.bed) { bed = v.bed; read(e.setExperiment(bed === 'high')); }
        if (swap > SWAP_TIME) { swap = -1; show(); }
        moved = true;
      }
      if (step >= 0 && !change) {
        const there = live.press === want;
        if (step === 0 && there) {
          button(true);
          clock += dt;
          if (clock > TOUCH_TIME) { button(false); step = 1; clock = 0; target(BEDS[bed].max); }
        } else if (step === 1 && there) step = 2;
        else if (step === 2) {
          clock += dt;
          if (clock > HOLD_TIME) { step = 3; target(0); }
        } else if (step === 3 && there) stopCycle();
        moved = true;
      }
      const goal = change ? 0 : want;
      if (live.press !== goal) {
        live.press = approach(live.press, goal, PRESS_SPEED, dt);
        read(e.setPress(P.upDeg + live.press));
        moved = true;
      }
      return moved;
    },
    live,
    stats: () => [
      ['누름 서보', `${Math.round(live.press)}°`],
      ['틈', `${live.gap.toFixed(1)} mm`],
      ['힘', `${live.force.toFixed(1)} kg`],
    ],
    busy: () => step >= 0 || swap >= 0 || bed !== v.bed || live.press !== want,
    exit() {
      stopCycle();
      Object.assign(v, start);
      live.press = want = 0;
      bed = 'low';
      swap = -1;
      on = false;
      show();
      e.reset();
      read(e.setPress(P.upDeg));
    },
  };
}
