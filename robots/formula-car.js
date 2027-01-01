import { buildFormulaCar } from '../src/formula-car/assemble.js';
import ASSEMBLY, { SHEETS } from '../src/formula-car/assembly.js';
import ORDER from '../src/formula-car/order.js';
import { detailAdapter, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'formula-car', name: '날개 포뮬러카', mods: 11 };

const DEG = Math.PI / 180;
const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const TOP = 540;            // 가장 빠를 때 (mm/초). DC 모터 130rpm에 지름 80 바퀴
const CORNER = TOP * 0.6;   // 코너에서의 빠르기
const SPEED_UP = TOP / 1.5; // 직선에서는 천천히 빨라진다 (mm/초²)
const SLOW_DOWN = TOP / 0.6;
const ROUND = 251;          // 바퀴가 한 바퀴 구르는 거리 (mm)
const TRACK = 104.5;        // 가운데에서 바퀴까지 (mm)
const RADIUS = 737;         // 다 꺾었을 때 차의 가운데가 그리는 원의 반지름 (mm). 도는 가운데는 뒤 축의 연장선 위
const STEER = { left: -24, mid: 0, right: 20 };         // 왼쪽 앞바퀴의 각 (°)
const RATE = { steer: 70, front: 260, side: 260, rear: 110 };    // 모터가 도는 빠르기 (°/초)
const REAR = { down: 0, corner: 30, up: 45 };
const LAMP = 0.5;           // 멈춘 뒤에도 뒤 등이 켜져 있는 시간 (초)
const ROOM = 262;           // 차가 돌아도 화면에 담기게 (mm)

// 받치는 것부터 쌓는 차례: 바퀴와 조향, 피스톤, 엔진 덮개, 옆 날개, 앞 날개, 코, 운전석, 뒤 날개
const BUILD = ['01', '02', '03', '04', '05', '10', '08', '06', '07', '09', '11'];
// 분해 보기에서 묶음을 밀어내는 방향 (mm)
const APART = {
  '01': [0, 0, 0], '02': [0, -90, -40], '03': [0, -150, 0], '04': [0, -90, 60], '05': [-120, 60, 60], '10': [0, 130, 70], '08': [0, 50, 0],
  '06': [0, -20, -170], '07': [0, 90, -110], '09': [0, 190, -20], '11': [0, 60, 190],
};

export async function makeAdapter(ctx) {
  const e = await buildFormulaCar(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  // 조립 차례(order.js)는 assembly.js의 몇 번째 부품인지로 적혀 있다
  const at = {}, holder = ASSEMBLY.map((a) => e.order[a.s][(at[a.s] = (at[a.s] ?? -1) + 1)]);
  const no = (k) => String(BUILD.indexOf(k) + 1).padStart(2, '0'), steps = Object.fromEntries(BUILD.map((k) => [k, ORDER[k].map((i) => holder[i])]));
  const test = (id, k, p, text, short) => ({ id, afterHolder: steps[k].at(-1), focusPt: new V3(...p), name: `★ ${short}: ${text}`, short: `${no(k)} · ★ ${short}` });
  let testing = null;
  const ad = detailAdapter(e.root, BUILD.map((k) => ({ no: no(k), name: SHEETS[k], holders: steps[k] })), {
    frameOpts: { dir: [-0.8, 0.55, -1], fit: 1.5, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: Object.fromEntries(BUILD.map((k) => [no(k), APART[k]])),
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '왼쪽 앞 바퀴 모터', match: /^왼 앞 모터 M1/ },
      { port: 'M1', label: '왼쪽 뒤 바퀴 모터', match: /^왼 뒤 모터 M1/ },
      { port: 'M2', label: '오른쪽 앞 바퀴 모터', match: /^오른 앞 모터 M2/ },
      { port: 'M2', label: '오른쪽 뒤 바퀴 모터', match: /^오른 뒤 모터 M2/ },
      { port: 'M3', label: '앞 날개 모터', match: /^앞 날개 모터 M3/ },
      { port: 'M4', label: '옆 날개 모터', match: /^옆 날개 모터 M4/ },
      { port: 'OUT2', label: '조향 서보', match: /^조향 서보 \(/ },
      { port: 'OUT3', label: '뒤 날개 서보', match: /^뒤 날개 서보 \(/ },
      { port: 'OUT1', label: '뒤 등', match: /^뒤 등 \(/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '위 배터리케이스 → CPU 전원', match: /^건전지 위 \(/ },
      { port: '전원', label: '밑 배터리케이스 → CPU 전원', match: /^건전지 밑 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      test('steer', '03', [0, 40, -120], '서보가 두 앞바퀴를 함께 꺾는다', '조향 시험'),
      test('wheel', '05', [0, 60, 130], '네 바퀴가 돌고, 왼쪽 뒤 모터가 피스톤 두 개를 오르내린다', '바퀴 시험'),
      test('side', '08', [0, 90, 10], '모터 하나가 옆 날개 열두 장을 함께 연다', '옆 날개 시험'),
      test('front', '07', [0, 40, -250], '모터가 반 바퀴 돌면 앞 날개 네 장이 선다', '앞 날개 시험'),
      test('all', '11', [0, 100, 60], '뒤 날개 세 장이 서고, 다른 날개도 함께 움직인다', '모든 날개 시험'),
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      testing = id;
      const up = (1 - Math.cos(2 * Math.PI * phase)) / 2, on = (...l) => (l.includes(id) ? up : 0);
      e.setAll({
        steer: id === 'steer' ? 20 * Math.sin(2 * Math.PI * phase) : 0,
        front: 180 * on('front', 'all'), side: 180 * on('side', 'all'), rear: 45 * on('all'),
        left: 90 + 360 * (id === 'wheel' ? phase : 0), right: 360 * (id === 'wheel' ? phase : 0),
      });
      e.setLamp(id === 'all' && phase > 0 && phase < 1);
    },
  });
  // 기능 조작에서는 차가 돌아도 화면 밖으로 나가지 않게 더 넓게 본다
  const wide = partBounds(e.root), mid = (wide.min.z + wide.max.z) / 2;
  for (const s of [1, -1]) wide.expandByPoint(new V3(s * ROOM, -130, mid + s * ROOM));
  ad.full.expandByPoint(new V3(0, -60, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = raceFn(e, mid, { root: e.root, box: wide, frameOpts: { ...ad.frameOpts, fit: 1.85 } });
  return ad;
}

const near = (now, want, step) => now + Math.sign(want - now) * Math.min(Math.abs(want - now), step);

// 기능 조작: 달리기 · 멈추기, 한 바퀴 달리기, 핸들, 세 날개
// 화면은 차를 따라가므로 차는 몸의 가운데(z = mid)를 중심으로 방향만 바뀐다. 달리는 상황이 바뀌면 프로그램이 날개를 스스로 바꾸고, 날개 단추로 하나씩 바꿔 볼 수도 있다
function raceFn(e, mid, view) {
  const v = { turn: 'mid', front: false, side: false, rear: false };
  const now = { steer: 0, front: 0, side: 0, rear: 0, left: 90, right: 0 };
  let run = false, speed = 0, yaw = 0, rear = REAR.down, lamp = 0, lit = null, on = false;
  let lap = null;                                       // 한 바퀴 달리기 { leg, gone, aim }: 몇 번째 구간, 그 구간에서 달린 거리(직선, mm)나 돈 각(코너, °), 지금 구간을 마칠 때의 방향
  const LEGS = [['mid', 1100], ['left', 180], ['mid', 1100], ['left', 180], ['mid', 300]];

  function wings(front, side, r) { v.front = front; v.side = side; v.rear = r > 0; rear = r; }
  // 달리는 상황마다 날개를 정한다 (도면 12의 표)
  function mode() {
    if (!run) return wings(true, true, REAR.up);
    if (v.turn !== 'mid') return wings(true, false, REAR.corner);
    return wings(false, false, REAR.down);
  }
  const face = () => { e.root.rotation.y = -yaw; e.root.position.set(mid * Math.sin(yaw), 0, mid * (1 - Math.cos(yaw))); };
  const go = (x) => { run = x; mode(); };
  const turn = (x) => { if (v.turn === x) return; v.turn = x; if (run) mode(); };
  const drop = () => { lap = null; };

  // 스스로 달리는 동안 바뀐 상태를 단추에도 보인다
  let shown = '';
  function show() {
    const key = JSON.stringify([v, run]);
    if (key === shown || typeof document === 'undefined') return;
    shown = key;
    for (const k of ['front', 'side', 'rear']) document.querySelector(`#fnGrid [data-tog="${k}"]`)?.setAttribute('aria-pressed', String(v[k]));
    const name = document.querySelector('#fnGrid [data-car6="run"]');
    if (name) { name.textContent = run ? '멈추기' : '달리기'; name.closest('button')?.classList.toggle('hot', !run); }
    const seg = document.querySelector('#fnGrid [data-seg="turn"]');
    if (!seg) return;
    const list = [...seg.querySelectorAll('button')], i = list.findIndex((b) => b.dataset.v === v.turn);
    list.forEach((b, k) => b.setAttribute('aria-pressed', String(k === i)));
    const pill = seg.querySelector('.pill');
    if (pill) pill.style.transform = `translateX(${i * 100}%)`;
  }

  return {
    title: '',
    enter: async () => view,
    get items() {
      return [
        { type: 'actions', items: [{ id: 'run', label: `<span data-car6="run">${run ? '멈추기' : '달리기'}</span>`, hot: !run }, { id: 'lap', label: '한 바퀴 달리기' }] },
        { type: 'seg', id: 'turn', label: '핸들', options: [['left', '왼쪽'], ['mid', '똑바로'], ['right', '오른쪽']] },
        { type: 'toggles', items: [{ id: 'front', label: '앞 날개' }, { id: 'side', label: '옆 날개' }, { id: 'rear', label: '뒤 날개' }] },
      ];
    },
    v,
    live: {},
    set(id, x) {
      if (id === 'run') { drop(); go(!run); return 'rebuild'; }
      if (id === 'lap') { if (lap) return; lap = { leg: 0, gone: 0, aim: yaw }; v.turn = 'mid'; go(true); return 'rebuild'; }
      drop();
      if (id === 'turn') return turn(x);
      v[id] = !!x;
      if (id === 'rear') rear = x ? REAR.up : REAR.down;
    },
    update(dt) {
      const first = !on;
      on = true;
      show();
      const want = { front: v.front ? 180 : 0, side: v.side ? 180 : 0, rear };
      const top = !run ? 0 : v.turn === 'mid' ? TOP : CORNER, brake = speed > top + 0.5;
      // 달릴 때는 앞 날개가 다 서고 빠르기가 준 다음에 바퀴를 꺾고, 바퀴가 똑바로 된 다음에 날개를 눕힌다
      const ready = !run || v.turn === 'mid' || (!brake && Math.abs(now.front - want.front) < 1);
      want.steer = ready ? STEER[v.turn] : now.steer;
      if (run && v.turn === 'mid' && Math.abs(now.steer) > 0.5) { want.front = now.front; want.rear = now.rear; }
      let moved = first;
      for (const k in want) { const q = near(now[k], want[k], RATE[k] * dt); if (q !== now[k]) { now[k] = q; moved = true; } }
      speed = near(speed, top, (brake ? SLOW_DOWN : SPEED_UP) * dt);
      if (speed > 0) {
        const d = speed * dt, k = now.steer < 0 ? now.steer / -STEER.left : now.steer / STEER.right, a = (d * k) / RADIUS;      // a = 차가 오른쪽으로 돈 각
        now.left = (now.left + ((d + a * TRACK) * 360) / ROUND) % 360;
        now.right = (now.right + ((d - a * TRACK) * 360) / ROUND) % 360;
        yaw += a;
        if (lap) drive(d, a, dt);
        face();
        moved = true;
      }
      lamp = brake ? LAMP : Math.max(0, lamp - dt);
      if (lit !== lamp > 0) { lit = lamp > 0; e.setLamp(lit); moved = true; }
      if (moved) e.setAll(now);
      return moved;
    },
    stats: () => [
      ['빠르기', `1초에 ${Math.round(speed / 10)} cm`],
      ['앞바퀴', `${Math.round(now.steer)}°`],
      ['앞 날개', `${Math.round(now.front)}°`],
      ['옆 날개', `${Math.round(now.side)}°`],
      ['뒤 날개', `${Math.round(now.rear)}°`],
      ['방향', `${Math.round(yaw / DEG)}°`],
    ],
    busy: () => run || speed > 0 || lamp > 0 || ['front', 'side'].some((k) => now[k] !== (v[k] ? 180 : 0)) || now.rear !== rear || now.steer !== STEER[v.turn],
    exit() {
      run = on = false;
      drop();
      speed = yaw = lamp = 0;
      lit = null;
      shown = '';
      v.turn = 'mid';
      wings(false, false, REAR.down);
      Object.assign(now, { steer: 0, front: 0, side: 0, rear: 0, left: 90, right: 0 });
      face();
      e.reset();
    },
  };

  function drive(d, a, dt) {
    const [way, far] = LEGS[lap.leg];
    if (way === 'mid' && !now.steer) yaw = near(yaw, lap.aim, 3 * DEG * dt);      // 계산 오차만큼 방향을 바로잡는다
    lap.gone += way === 'mid' ? d : Math.abs(a) / DEG;
    // 바퀴를 되돌리는 동안에도 차가 조금 더 돌므로 그만큼 먼저 되돌린다
    const back = way === 'mid' ? 0 : ((speed * (-STEER.left / RATE.steer)) / 2 / RADIUS) / DEG;
    if (lap.gone < far - back) return;
    lap.leg++; lap.gone = 0;
    if (lap.leg === LEGS.length) { drop(); go(false); return; }
    turn(LEGS[lap.leg][0]);
    if (v.turn !== 'mid') lap.aim -= Math.PI;
  }
}
