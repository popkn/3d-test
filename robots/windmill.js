import { buildWindmill, EXPLODE } from '../src/windmill/assemble.js';
import { SHEETS, TRACK } from '../src/windmill/assembly.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'windmill', name: '풍차 로봇', mods: 6 };

const MOTOR = 130 / 60;     // 모터(DC 130 rpm)의 최고 속도, 1초에 도는 바퀴 수
const MAX = 60;             // 날개가 커서 60%까지만 쓴다 (%)
const RAMP = 0.3;           // 멈춤에서 최고 60%까지 빨라지는 시간 (초)
const TURNS = 10;           // 재는 바퀴 수
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)

const PACES = {
  slow: { label: '천천히', pct: 30 },
  fast: { label: '빨리', pct: 60 },
};
const [PX, PY] = TRACK.rotor.pivot;
const TOP = 90 - TRACK.rotor.dataDeg;       // 날개 하나가 맨 위에 오는 각

export async function makeAdapter(ctx) {
  const e = await buildWindmill(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.5, 0.25, -1], fit: 1.35, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '앞 날개 모터 (양축)', match: /^앞 모터 M1/ },
      { port: 'M1', label: '뒤 날개 모터', match: /^뒤 모터 M1/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '앞 배터리케이스 → CPU 전원', match: /^앞 배터리 \(/ },
      { port: '전원', label: '뒤 배터리케이스 → CPU 전원', match: /^뒤 배터리 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'motors', afterHolder: last('04'), focusPt: new V3(...TRACK.rotor.pivot),
        name: '★ 모터 시험: 모터 두 개가 같은 쪽으로 도는지 본다', short: '04 · ★ 모터 시험',
      },
      {
        id: 'rotor', afterHolder: last('06'), focusPt: new V3(...TRACK.rotor.pivot),
        name: '★ 날개 시험: 모터 두 개가 한 축으로 날개를 돌린다', short: '06 · ★ 날개 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) e.setRotor(0);
      testing = id;
      if (id) e.setRotor(360 * ease(phase));            // 한 바퀴 돌아 제자리로
    },
  });
  // 첫 구도에 도는 날개 끝까지 들어오게 하고, 아래쪽 조작 패널에 가리지 않게 구도를 올린다
  const r = TRACK.rotor.radius;
  ad.full.expandByPoint(new V3(PX - r, -170, 0)).expandByPoint(new V3(PX + r, PY + r, 0));
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = windmillFn(e);
  return ad;
}

// 기능 조작: 펼침 = 빠르기 고르기 · 열 바퀴 재기 · 돌리기 · 접힘 = 조절바
function windmillFn(e) {
  const start = { pace: 'slow', spin: false, back: false, pct: PACES.slow.pct, turns: 0 };
  const v = { ...start };
  const live = { pct: PACES.slow.pct, turns: 0 };        // turns: 지금 재는 바퀴 수 (조절바 자리에 글자로 보여 준다)
  let on = false, deg = 0, speed = 0;                  // 날개 각(°), 지금 속도(바퀴/초, + = 앞에서 볼 때 시계 방향)
  let log = {}, run = null, time = 0;                  // run: { id, state: 'home' | 'ready' | 'go', t, from }

  const spinTo = (want, dt) => {
    const step = MOTOR * MAX / 100 / RAMP * dt;
    speed = Math.abs(want - speed) <= step ? want : speed + Math.sign(want - speed) * step;
  };
  const records = () => Object.entries(PACES).filter(([id]) => log[id]?.turns === TURNS).map(([id, p]) => `${p.label} ${log[id].time.toFixed(1)}초`).join(', ');
  const target = () => (v.spin ? MOTOR * v.pct / 100 * (v.back ? -1 : 1) : 0);
  function measure() {
    v.spin = v.back = false;
    v.pct = live.pct = PACES[v.pace].pct;
    delete log[v.pace];
    live.turns = time = 0;
    run = { id: v.pace, state: 'home', t: 0, from: 0 };
  }
  function cancel() {
    live.turns = time = 0;
    if (run && log[run.id] && log[run.id].turns < TURNS) delete log[run.id];
    run = null;
  }

  function step(dt) {
    if (run.state === 'home') {                        // 날개 하나를 맨 위로
      if (speed !== 0) spinTo(0, dt);
      else {
        const left = (((TOP - deg) % 360) + 360) % 360;
        const s = Math.min(left, Math.min(300, left * 6 + 6) * dt);
        deg += s;
        if (left - s < 0.05) { deg = TOP; run.state = 'ready'; run.t = 0; }
        return;
      }
    } else if (run.state === 'ready') {                // 잠깐 멈췄다가 출발
      run.t += dt;
      if (run.t >= 0.6) { run.state = 'go'; run.t = 0; run.from = deg; }
      return;
    } else {
      spinTo(MOTOR * PACES[run.id].pct / 100, dt);
      const left = TURNS * 360 - (deg - run.from), d = speed * 360 * dt;
      run.t += d >= left ? dt * left / d : dt;
      live.turns = Math.min(TURNS, (deg + d - run.from) / 360);
      time = run.t;
      log[run.id] = { turns: Math.min(TURNS, Math.floor((deg + d - run.from) / 360 + 1e-6)), time: run.t };
      if (d >= left) run = null;                       // 열 바퀴: 기록을 남기고 천천히 멈춘다
    }
    deg += speed * 360 * dt;
  }

  return {
    title: '',
    get items() {
      const p = PACES[v.pace];
      return [
        { type: 'seg', id: 'pace', label: '날개 빠르기', wide: true, options: Object.entries(PACES).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'measure', label: '열 바퀴 재기', hot: true }] },
        { type: 'toggles', items: [{ id: 'spin', label: '계속 돌리기' }, { id: 'back', label: '반대로 돌리기' }] },
        { type: 'note', text: `${records() ? `열 바퀴 기록: ${records()}. 다른 빠르기와 비교해 보세요.` : '날개 하나를 보며 열 바퀴를 세어 보세요. 몇 초 걸릴까요?'} 조작판을 접으면 바퀴 수와 시간이 보여요.` },
        { type: 'bar', id: 'pct', label: '빠르기', col: 'ca', min: 10, max: MAX, step: 5, fmt: (x) => `${Math.round(x)}%` },
        { type: 'bar', id: 'turns', label: '기록', col: 'cb', min: 0, max: TURNS, step: 1, fmt: (x) => `${Math.floor(x + 1e-6)}바퀴 ${time.toFixed(1)}초` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'pace') {                             // 고르면 바로 잰다. 돌고 있었으면 빠르기만 바꾼다
        v.pace = x;
        if (v.spin) v.pct = live.pct = PACES[x].pct;
        else { cancel(); measure(); }
        return 'rebuild';
      }
      if (id === 'measure') { cancel(); measure(); return 'rebuild'; }
      if (id === 'spin') { cancel(); v.spin = !!x; if (!v.spin) v.back = false; return 'rebuild'; }
      if (id === 'back') { cancel(); v.back = !!x; if (v.back) v.spin = true; return 'rebuild'; }
      if (id === 'pct') { cancel(); v.pct = live.pct = x; }
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      if (run) { step(dt); moved = true; } else {
        spinTo(target(), dt);
        if (speed !== 0) { deg += speed * 360 * dt; moved = true; }
      }
      if (moved) {
        if (!run) deg %= 360;
        e.setRotor(deg);
      }
      return moved;
    },
    live,
    stats: () => [
      ['날개', `1초에 ${Math.abs(speed).toFixed(2)}바퀴`],
      ...Object.keys(log).map((id) => [PACES[id].label, `${log[id].turns}바퀴 ${log[id].time.toFixed(1)}초`]),
    ],
    busy: () => !!run || speed !== 0,
    exit() {
      Object.assign(v, start);
      live.pct = v.pct;
      live.turns = time = 0;
      run = null;
      log = {};
      deg = speed = 0;
      on = false;
      e.reset();
      e.root.rotation.y = 0;
    },
  };
}
