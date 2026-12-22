import { buildFishingBear, EXPLODE } from '../src/fishing-bear/assemble.js';
import { SHEETS, TRACK } from '../src/fishing-bear/assembly.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'fishing-bear', name: '낚시하는 곰 로봇', mods: 6 };

const DEG = Math.PI / 180;
const ARM = TRACK.arm;
const UP_SPEED = 60;        // 짐이 없을 때 서보가 드는 빠르기 (°/s). 힘이 들수록 느려진다
const DOWN_SPEED = 45;
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)

// 지레: 어깨 서보가 받침점. 드는 힘(kg·cm) = 팔과 고개를 드는 힘 + 물고기 무게 × 어깨에서 물고기까지 수평 거리
const SERVO_MAX = 4;                                               // 서보가 낼 수 있는 힘 (kg·cm)
const FISH_G = 27.7, CELL_G = 23;                                  // 물고기, AA 건전지 하나 (g)
const BODY = { flat: 0.843, up: 0.441 };                           // 팔과 고개를 드는 힘: 수평일 때, 끝까지 들었을 때 (도면 생성기의 계산값)

const CELLS = 2;                                                   // 물고기 틈에 들어가는 건전지 수
const SPOTS = {
  tip: { label: '낚싯대 끝', at: ARM.tip },
  mid: { label: '안쪽 구멍', at: ARM.mid },
};
const bodyForce = (deg) => BODY.flat + (BODY.up - BODY.flat) * deg / ARM.maxDeg;
const fishForce = (deg, spot, cells) => (FISH_G + cells * CELL_G) * SPOTS[spot].at * Math.cos(deg * DEG) / 10000;

const note = (spot, cells) => `물고기가 어깨에서 ${Math.round(SPOTS[spot].at / 10)} cm 떨어져 있어요. 물고기만 드는 힘은 서보 힘의 ${Math.round(fishForce(0, spot, cells) / SERVO_MAX * 100)}%예요. (계산값) ${spot === 'tip' ? '안쪽' : '끝'}에 달면 어떨까요?`;

// target 쪽으로 speed(1초에) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildFishingBear(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.95, 0.4, -1], fit: 1.42, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'OUT1', label: '어깨 서보', match: /^어깨 서보 OUT1/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '앞 배터리케이스 → CPU 전원', match: /^배터리 앞 \(/ },
      { port: '전원', label: '뒤 배터리케이스 → CPU 전원', match: /^배터리 뒤 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'arm', afterHolder: last('05'), focusPt: new V3(0, ARM.axis[1] + 30, ARM.axis[0] - 60),
        name: '★ 낚싯대 시험: 서보 하나가 낚싯대를 들면 막대가 고개도 함께 든다', short: '05 · ★ 낚싯대 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) e.setArm(0);
      testing = id;
      if (id === 'arm') e.setArm(ARM.maxDeg * Math.sin(Math.PI * ease(phase)));   // 끝까지 들었다가 제자리로
    },
  });
  // 첫 구도에 낚싯대를 든 모습까지 들어오게 하고, 아래쪽 조작 패널에 발이 가리지 않게 구도를 올린다
  e.setArm(ARM.maxDeg);
  ad.full.union(partBounds(e.root));
  ad.full.expandByPoint(new V3(0, -90, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = bearFn(e);
  return ad;
}

// 기능 조작: 펼침 = 물고기 자리 · 물고기 낚기 · 낚싯대 · 무거운 물고기 · 접힘 = 조절바
function bearFn(e) {
  const start = { spot: 'tip', up: false, heavy: false, arm: 0, force: 0 };
  const v = { ...start };
  const live = { arm: 0, force: 0 };
  let on = false, step = -1, t = 0;                     // 물고기 낚기: 몇 번째 동작 · 지난 시간

  function moveArm(deg) { v.arm = deg; v.up = deg > 0; }
  const goArm = (deg) => () => { moveArm(deg); return live.arm === deg; };
  const STEPS = [goArm(0), () => t > 0.4, goArm(ARM.maxDeg), () => t > 1.5, goArm(0)];
  function stopTry() { step = -1; t = 0; }
  const cells = () => (v.heavy ? CELLS : 0);
  const load = () => bodyForce(live.arm) + fishForce(live.arm, v.spot, cells());
  live.force = v.force = start.force = load();

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'spot', label: '물고기를 다는 자리', wide: true, options: Object.entries(SPOTS).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'try', label: '물고기 낚기', hot: true }] },
        { type: 'toggles', items: [{ id: 'up', label: '낚싯대 들기' }, { id: 'heavy', label: '건전지 2개 넣기' }] },
        { type: 'note', text: note(v.spot, cells()) },
        { type: 'bar', id: 'arm', label: '어깨 서보', col: 'ca', min: ARM.minDeg, max: ARM.maxDeg, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'force', label: '서보가 드는 힘', col: 'cb', min: 0, max: SERVO_MAX, step: 0.1, fmt: (x) => `${Math.round(x / SERVO_MAX * 100)}%` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'spot') { v.spot = x; e.setExperiment(x === 'mid'); return 'rebuild'; }   // 든 채로 옮겨 볼 수 있다
      if (id === 'heavy') { v.heavy = !!x; return 'rebuild'; }
      if (id === 'force') return;                       // 읽기만 하는 값
      if (id === 'try') { if (step < 0) { step = 0; t = 0; } return; }
      stopTry();                                        // 직접 조작하면 물고기 낚기를 멈춘다
      if (id === 'up') moveArm(x ? ARM.maxDeg : 0);
      if (id === 'arm') moveArm(x);
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      if (step >= 0) {
        t += dt;
        if (STEPS[step]()) { step++; t = 0; }
        if (step >= STEPS.length) stopTry();
        moved = true;
      }
      if (live.arm !== v.arm) {
        const speed = v.arm > live.arm ? UP_SPEED * (1 - load() / SERVO_MAX) : DOWN_SPEED;
        live.arm = e.setArm(approach(live.arm, v.arm, speed, dt));
        moved = true;
      }
      live.force = v.force = load();
      return moved;
    },
    live,
    stats: () => [
      ['드는 힘', `${load().toFixed(1)} / ${SERVO_MAX} kg·cm`],
      ['물고기까지', `${Math.round(SPOTS[v.spot].at)} mm`],
    ],
    busy: () => step >= 0 || live.arm !== v.arm,
    exit() {
      stopTry();
      Object.assign(v, start);
      Object.assign(live, { arm: 0, force: start.force });
      on = false;
      e.reset();
    },
  };
}
