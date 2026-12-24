import { buildWheelPlaneLauncher, EXPLODE } from '../src/wheel-plane-launcher/assemble.js';
import ASSEMBLY, { SHEETS } from '../src/wheel-plane-launcher/assembly.js';
import { detailAdapter, ease, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'wheel-plane-launcher', name: '종이비행기 바퀴 발사대', mods: 5 };

const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ALL_RATE = 0.16;      // 마지막 "쏘기" 시험은 차례가 많아 더 천천히

const RIM = Math.PI / 180 * 65;         // 바퀴가 1° 돌 때 테두리가 가는 거리 (mm)
const SPEED = { slow: 540, mid: 760, fast: 1000 };     // 화면 속 바퀴 (°/초. 살이 보이게 실제보다 느리다)
const T_SPIN = 0.9;         // 멈춘 바퀴가 가장 빨라질 때까지 (초)
const T_PUSH = 0.6;         // 미는 팔 (초)
const T_LOAD = 0.7;         // 비행기 놓기 (초)
const ABOVE = 70;           // 비행기를 놓을 때 내려오는 높이 (mm)
const REACH = 60;           // 비행기 뒤끝이 여기까지 오면 길을 떠난다 (mm)
const AWAY = 2500;          // 이만큼 멀어지면 감춘다 (mm)
const POWER = [['slow', '느리게'], ['mid', '보통'], ['fast', '빠르게']];

const clamp = (x, a, b) => Math.max(a, Math.min(b, x));

/** 다 민 자리에서 far (mm) 날아간 자리. 길을 떠나면 앞이 조금씩 숙는다 */
function flying(e, far) {
  const f = e.PUSH.to + far, out = Math.max(0, f - REACH) / 1000;
  return f > AWAY ? null : { f, h: e.RAIL.back - 60 * out * out, pitch: -7 * out };
}
/** 처음 자리의 바로 위 up (mm) */
const over = (e, up) => ({ f: e.PUSH.from, h: e.RAIL.back + up });

// 조립하는 차례: 도면 차례로는 판이 기둥보다 먼저 나와 공중에 떠 보여서, 받치는 것부터 놓는다
const RANK = {
  '03': ({ id, c, o }) => { const y = (c || o)[1]; return id === 'nut-m3' ? 37.5 : id.startsWith('bolt') ? y + 4 : y; },     // 기둥, 너트, 판, 볼트
  '04': ({ id, n }) => (id === 'l-frame-2x2' || n.includes('바닥 체결') ? 0 : id === 'servo-digital' ? 1 : 2),                 // 꺾쇠, 서보, 나머지
  '05': ({ id, n }) => (n.startsWith('배터리') ? 0 : (n.startsWith('CPU') ? 1 : 4) + (id === 'cpu-board-8m' || id === 'bt-module' ? 1 : id.startsWith('bolt') ? 2 : 0)),
};
function sorted(sheet, holders) {
  const rank = ASSEMBLY.filter((a) => a.s === sheet).map(RANK[sheet]);
  return holders.map((h, i) => ({ h, r: rank[i] })).sort((a, b) => a.r - b.r).map((x) => x.h);
}

export async function makeAdapter(ctx) {
  const e = await buildWheelPlaneLauncher(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  for (const k of Object.keys(RANK)) e.order[k] = sorted(k, e.order[k]);
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null, apart = 0;
  // 조립 자세로. reset()은 조립 중에 감춘 부품까지 다시 켜므로 여기서는 쓰지 않는다
  const neutral = () => e.setAll({ wheels: 0, push: 0, plane: 'rail' });
  // 마지막 시험: 바퀴를 돌리고, 비행기를 밀어 넣어 쏜다
  function shootOnce(phase) {
    const t = phase * 6, k = (a, b) => clamp((t - a) / (b - a), 0, 1);
    const far = Math.max(0, t - 2.2) * 900;
    const wheels = t < 1 ? 360 * t * t : t < 4.5 ? 720 * t - 360 : 2880 + 468 * (1 - (1 - k(4.5, 5.8)) ** 2);      // 빨라지고, 돌고, 멈춘다
    e.setAll({ wheels, push: ease(k(1.5, 2.2)) - ease(k(4.6, 5.4)), plane: far ? flying(e, far) : 'rail' });
  }
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.62, 0.42, -1], fit: 1.9, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '바퀴 모터 왼', match: /^바퀴 모터 왼 M1/ },
      { port: 'M2', label: '바퀴 모터 오른', match: /^바퀴 모터 오른 M2/ },
      { port: 'OUT1', label: '미는 서보', match: /^미는 서보 \(/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '배터리케이스 1 → CPU 전원', match: /^배터리 왼 \(/ },
      { port: '전원', label: '배터리케이스 2 → CPU 전원', match: /^배터리 오른 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'wheels', afterHolder: last('02'), focusPt: new V3(0, 80, 0),
        name: '★ 바퀴 시험: 모터 1과 2가 두 바퀴를 서로 반대로 돌린다. 마주 보는 쪽이 앞으로 간다', short: '02 · ★ 바퀴 시험',
      },
      {
        id: 'push', afterHolder: last('04'), focusPt: new V3(0, 90, 130),
        name: '★ 밀기 시험: 서보 1이 미는 팔을 앞으로 보냈다가 되돌린다', short: '04 · ★ 밀기 시험',
      },
      {
        id: 'all', afterHolder: last('05'), focusPt: new V3(0, 90, 20),
        name: '★ 쏘기 시험: 앞에 사람이 없는지 보고, 바퀴를 돌린 다음 비행기를 밀어 넣는다', short: '05 · ★ 쏘기 시험',
      },
    ],
    // 비행기는 부품이 아니므로 조립하는 동안과 분해 보기에서는 감춘다 (규칙 10.9.6)
    onPose(T) { e.showProps(apart < 0.001 && T >= ad.N - 1); },
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      if (testing !== id) neutral();
      testing = id;
      if (id === 'wheels') e.setWheels(720 * phase);
      if (id === 'push') e.setPush(Math.sin(Math.PI * phase) ** 2);
      if (id === 'all') shootOnce(phase);
    },
  });
  const { rate, getManual, setExplode } = ad;
  ad.setExplode = (x) => { apart = x; setExplode(x); };
  ad.full.expandByPoint(new V3(0, -110, 0));            // 아래쪽 조작 패널에 바닥이 가리지 않게 구도를 올린다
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
  ad.fn = shootFn(e);
  return ad;
}

// 기능 조작: 펼침 = 바퀴 돌리기 · 쏘기 · 다시 놓기 · 바퀴 빠르기, 접힘 = 조절바
// 지금 할 수 없는 버튼은 꺼 둔다. 비행기가 길에 있을 때 = 쏘기, 날아간 다음 = 다시 놓기
function shootFn(e) {
  const zero = { rate: 1, speed: 0, push: 0 };
  const start = { spin: false, power: 'mid' };
  const v = { ...zero, ...start };
  const live = { ...zero };
  let wheels = 0, speed = 0, push = 0, plane = 'rail';       // 지금 자세. speed = 바퀴 (°/초)
  let task = null, state = 'ready', on = false;

  // ── 한 동작: 남은 시간을 받아 움직이고, 끝나면 true
  const during = (time, f) => { let t = 0; return (dt) => { t = t + dt > time - 1e-6 ? time : t + dt; f(t / time); return t === time; }; };
  const goal = () => (v.spin || (state === 'shoot' && plane) ? SPEED[v.power] : 0);      // 쏘는 중에는 비행기가 나갈 때까지 멈추지 않는다

  /** 쏘기: 바퀴가 다 빨라지면 비행기를 밀어 넣는다. 비행기는 바퀴 테두리와 같은 빠르기로 나가고, 팔은 그 뒤에 되돌아온다 */
  function shoot() {
    const go = during(T_PUSH, (k) => { push = ease(k); }), back = during(T_PUSH, (k) => { push = 1 - ease(k); });
    let step = 0, far = 0;
    return (dt) => {
      if (step === 0) step = speed === goal() ? 1 : 0;
      else if (step === 1) step = go(dt) ? 2 : 1;
      else if (step === 2) {
        far += speed * RIM * dt;
        plane = flying(e, far);
        if (!plane) step = 3;
      } else return back(dt);
      return false;
    };
  }
  const load = () => during(T_LOAD, (k) => { plane = k < 1 ? over(e, ABOVE * (1 - ease(k))) : 'rail'; });

  function show() {
    e.setAll({ wheels, push, plane });
    live.speed = v.speed = speed;
    live.push = v.push = push;
  }
  /** 지금 누를 수 없는 버튼은 흐리게 하고 눌리지 않게 한다 */
  const can = { shoot: () => state === 'ready', load: () => state === 'empty' };
  function lights() {
    for (const s of document.querySelectorAll('[data-wpl]')) {
      const b = s.closest('button'), off = !can[s.dataset.wpl]();
      if (b && b.disabled !== off) { b.disabled = off; b.style.opacity = off ? 0.4 : ''; }
    }
  }
  const label = (id, text) => `<span data-wpl="${id}">${text}</span>`;
  const percent = (max) => (x) => `${Math.round((x / max) * 100)}%`;

  return {
    title: '',
    get items() {
      return [
        { type: 'actions', items: [{ id: 'shoot', label: label('shoot', '쏘기'), hot: true }, { id: 'load', label: label('load', '다시 놓기') }] },
        { type: 'toggles', items: [{ id: 'spin', label: '바퀴 돌리기' }] },
        { type: 'seg', id: 'power', label: '바퀴 빠르기', wide: true, options: POWER },
        { type: 'bar', id: 'rate', label: '빠르기', col: 'ca', min: 0.5, max: 4, step: 0.5, fmt: (x) => `${(Math.round(x * 2) / 2).toFixed(1)}배` },
        { type: 'bar', id: 'speed', label: '바퀴', col: 'cb', min: 0, max: SPEED.fast, step: 5, fmt: percent(SPEED.fast) },
        { type: 'bar', id: 'push', label: '미는 팔', col: 'ca', min: 0, max: 1, step: 0.01, fmt: percent(1) },
      ];
    },
    v,
    set(id, x) {
      if (id === 'rate') { live.rate = x; return; }
      if (id === 'spin') { v.spin = !!x; return 'rebuild'; }
      if (id === 'power') { v.power = String(x); return 'rebuild'; }
      if (!can[id]?.()) return;
      if (id === 'load') { state = 'load'; task = load(); }
      if (id === 'shoot') { state = 'shoot'; task = shoot(); v.spin = true; return 'rebuild'; }       // 바퀴가 멈춰 있으면 먼저 돌린다
    },
    update(dt) {
      let rest = Math.min(dt, 0.1) * live.rate, moved = !on;
      on = true;
      while (rest > 1e-9 && (task || speed || goal())) {
        const step = Math.min(1 / 60, rest), to = goal(), most = (SPEED.fast / T_SPIN) * step;
        rest -= step;
        moved = true;
        speed += clamp(to - speed, -most, most);
        wheels = (wheels + speed * step) % 360;
        if (!task?.(step)) continue;
        task = null;
        state = state === 'shoot' ? 'empty' : 'ready';
      }
      if (moved) show();
      lights();
      return moved;
    },
    live,
    stats: () => [['상태', state], ['바퀴', `${Math.round(speed)}`]],
    busy: () => !!task || speed !== goal(),
    exit() {
      Object.assign(v, zero, start);
      Object.assign(live, zero);
      wheels = speed = push = 0;
      plane = 'rail';
      task = null;
      state = 'ready';
      on = false;
      e.reset();
    },
  };
}
