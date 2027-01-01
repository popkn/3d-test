import { buildCubeSolverV2, EXPLODE } from '../src/cube-solver-v2/assemble.js';
import { SHEETS } from '../src/cube-solver-v2/assembly.js';
import { solved, turned } from '../src/cube-solver-v2/cube.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'cube-solver-v2', name: '세 손 큐브 로봇', mods: 11 };

const TEST_RATE = 0.15;     // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ALL_RATE = 0.08;      // 마지막 큐브 시험은 차례가 많아 더 천천히
const HIGH = 95;            // 큐브를 넣을 때 떠 있는 높이 (mm)
const OVER = 3;             // 집게와 큐브 사이의 틈만큼 더 돌렸다가 돌아오는 각 (°)
const T_DROP = 1.1, T_JAW = 0.55, T_TURN = 0.7, T_BACK = 0.2, T_RETURN = 0.5;      // 동작 하나에 걸리는 시간 (초)
const WAIT = 3;             // 미리 눌러 둘 수 있는 동작의 수

// 바닥에서부터 쌓는 조립 순서: 받치는 부품이 늘 먼저 나온다
const BUILD = ['01', '02', '11', '10', '05', '08', '06', '03', '09', '07', '04'];

// ── 동작의 차례. 상태 q = { left, right, low, turnL, turnR, turnB, s: 큐브 조각, y: 큐브 높이 (null = 없음) }
// 한 걸음 = { to: 움직여 갈 값, time, cube: (진행 0~1) => 큐브에 더할 값, s: 마친 뒤의 조각 }
const OPEN = { left: 1, right: 1, low: 0, turnL: 0, turnR: 0, turnB: 0, s: solved(), y: null };
const JAW = { turnL: 'left', turnR: 'right', turnB: 'low' }, LAYER = { turnL: 'L', turnR: 'R', turnB: 'D' };

/** 지킬 것 세 가지(BLUEPRINT.md)를 지키며 할 일을 걸음으로 바꾼다 */
function steps(job, q0) {
  const q = { ...q0 }, out = [];
  const go = (to, time, more = {}) => { Object.assign(q, to, more.s && { s: more.s }); out.push({ to, time, ...more }); };
  // 집게 하나를 놓고, 빈손으로 되돌리고, 다시 잡는다. 그동안 다른 두 집게가 큐브를 잡고 있다
  const back = (g) => {
    if (!q[g]) return;
    go({ [JAW[g]]: 1 }, T_JAW);
    go({ [g]: 0 }, T_RETURN * (q[g] / 90));
    go({ [JAW[g]]: 0 }, T_JAW);
  };
  const face = (g) => {
    const a = q[g], s = q.s;
    go({ [g]: a + 90 + OVER }, T_TURN, { cube: (k) => ({ layer: LAYER[g], a: Math.max(0, (90 + OVER) * k - OVER) }), s: turned(s, LAYER[g]) });
    go({ [g]: a + 90 }, T_BACK);
  };
  const flat = (g) => q[g] % 180 === 0;
  if (job === 'in') go({ y: 0 }, T_DROP);
  if (job === 'grab') go({ left: 0, right: 0 }, T_JAW * 1.4);
  if (job === 'out') {
    if (!q.left) { back('turnB'); go({ left: 1, right: 1 }, T_JAW * 1.4); }
    if (q.turnL || q.turnR) go({ turnL: 0, turnR: 0 }, T_RETURN * Math.max(q.turnL, q.turnR) / 90);
    go({ y: HIGH }, T_DROP);
    go({ y: null }, 0);
  }
  if (job === 'R' || job === 'L') {                     // 양옆이 돌 때 밑 집게는 앞뒤 방향
    if (!flat('turnB')) back('turnB');
    const g = `turn${job}`;
    if (q[g] >= (job === 'L' ? 90 : 180)) back(g);
    face(g);
  }
  if (job === 'B') {                                    // 밑이 돌 때 양옆 집게는 눕힌 방향
    if (q.turnB >= 180) back('turnB');
    if (!flat('turnR')) back('turnR');
    if (q.turnL) back('turnL');
    face('turnB');
  }
  if (job === 'roll') {                                 // 밑이 비키고 양옆이 함께 굴린다
    if (!flat('turnB')) back('turnB');
    if (q.turnR >= 180) back('turnR');
    if (q.turnL) back('turnL');
    go({ low: 1 }, T_JAW);
    go({ turnL: q.turnL + 90, turnR: q.turnR + 90 }, T_TURN * 1.3, { cube: (k) => ({ roll: 90 * k }), s: turned(q.s, 'roll') });
    go({ low: 0 }, T_JAW);
  }
  if (job === 'back') ['turnB', 'turnR', 'turnL'].forEach(back);
  return { out, end: q };
}

const SIX = ['left', 'right', 'low', 'turnL', 'turnR', 'turnB'];
/** 걸음 p를 k(0~1)만큼 했을 때의 모습 */
function show(e, q, p, k) {
  const now = { ...q }, u = ease(k);
  if (p) for (const n of Object.keys(p.to)) if (p.to[n] !== null) now[n] = (q[n] ?? HIGH) + (p.to[n] - (q[n] ?? HIGH)) * u;
  e.setAll(Object.fromEntries(SIX.map((n) => [n, now[n]])));
  e.cube.visible = now.y !== null;
  if (now.y !== null) e.setCube({ s: q.s, y: now.y, ...(p?.cube ? p.cube(u) : {}) });
}
const after = (q, p) => ({ ...q, ...p.to, s: p.s || q.s });

/** 일 여러 개를 이은 시험: at(0~1) → 그때의 모습 */
function script(jobs) {
  let q = OPEN;
  const all = [];
  for (const j of jobs) { const r = steps(j, q); for (const p of r.out) { all.push({ q, p }); q = after(q, p); } }
  const total = all.reduce((a, x) => a + x.p.time, 0);
  return (e, x) => {
    let t = x * total, i = 0;
    while (i < all.length - 1 && t > all[i].p.time) t -= all[i++].p.time;
    show(e, all[i].q, all[i].p, Math.min(1, t / (all[i].p.time || 1)));
  };
}

export async function makeAdapter(ctx) {
  const e = await buildCubeSolverV2(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  // 큐브와 고무줄은 부품이 아니므로 조립하는 동안과 분해 보기에서는 감춘다 (규칙 10.9.6)
  const rubberMat = e.root.getObjectByName('rubber-band').children[0].material;
  const bands = [];
  e.root.traverse((o) => { if (o.isMesh && o.material === rubberMat) bands.push(o); });
  const toys = (on) => { e.cube.visible = on; for (const m of bands) m.visible = on; };

  const keys = BUILD.filter((k) => e.order[k]), no = (k) => String(keys.indexOf(k) + 1).padStart(2, '0');
  // 멈춤턱은 달릴 판이 놓인 다음에 단다
  const plate = e.order['06'], tip = plate.splice(0, 1 + plate.slice(1).findIndex((h) => !h.userData.fastener));
  plate.splice(plate.findIndex((h) => h.userData.name.startsWith('멈춤턱 받침')), 0, ...tip);
  const last = (k) => e.order[k][e.order[k].length - 1];
  const demo = script(['in', 'grab', 'R', 'B', 'back']);
  let testing = null, apart = 0;
  const test = (id, k, at, name, short) => ({ id, afterHolder: last(k), focusPt: new V3(...at), name: `★ ${short}: ${name}`, short: `${no(k)} · ★ ${short}` });
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: no(k), name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.62, 0.62, -1], fit: 1.5, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: Object.fromEntries(keys.filter((k) => EXPLODE[k]).map((k) => [no(k), EXPLODE[k]])),
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '왼쪽 집게를 돌리는 모터', match: /^모터 1 \(/ },
      { port: 'M2', label: '왼쪽을 여닫는 모터', match: /^모터 2 \(/ },
      { port: 'M3', label: '오른쪽을 여닫는 모터', match: /^모터 3 \(/ },
      { port: 'M4', label: '밑 집게를 올리는 모터', match: /^모터 4 \(/ },
      { port: 'OUT1', label: '밑 집게 서보', match: /^서보 1 \(/ },
      { port: 'OUT2', label: '오른쪽 집게 서보', match: /^서보 2 \(/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '오른쪽 배터리케이스 → CPU 전원', match: /^건전지 오른쪽/ },
      { port: '전원', label: '왼쪽 배터리케이스 → CPU 전원', match: /^건전지 왼쪽/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      test('low', '05', [0, e.LIFT - 50, 20], '모터 4가 밑 집게를 내리고, 서보 1이 반 바퀴 돌린 다음 다시 올린다', '밑 집게 시험'),
      test('left', '03', [90, e.LIFT - 40, 0], '모터 2가 왼쪽을 벌리고, 모터 1이 집게를 세웠다가 눕힌다', '왼쪽 집게 시험'),
      test('right', '07', [-90, e.LIFT - 40, 0], '모터 3이 오른쪽 받침판을 벌렸다가 다시 조인다', '오른쪽 벌리기 시험'),
      test('all', '04', [0, e.LIFT, 0], '큐브를 넣고 세 집게로 잡아서 오른쪽 면과 밑면을 돌린다', '큐브 시험'),
    ],
    onPose(T) { toys(apart < 0.001 && T >= ad.N - 1); },
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      if (testing !== id) { e.setAll({ left: 0, right: 0, low: 0, turnL: 0, turnR: 0, turnB: 0 }); e.setCube({}); }
      testing = id;
      if (id === 'all') { demo(e, phase); return; }
      const jaw = ease(Math.min(1, phase * 4, (1 - phase) * 4)), turn = Math.sin(Math.PI * Math.max(0, Math.min(1, phase * 2 - 0.5))) ** 2;
      if (id === 'low') e.setAll({ low: jaw, turnB: 180 * turn });
      if (id === 'left') e.setAll({ left: jaw, turnL: 90 * turn });
      if (id === 'right') e.setAll({ right: jaw });
    },
  });
  const { rate, getManual, setExplode } = ad;
  ad.setExplode = (x) => { apart = x; setExplode(x); };
  ad.full.expandByPoint(new V3(0, -50, 0));
  Object.defineProperty(ad, 'rate', { get: () => (testing === 'all' ? ALL_RATE : testing ? TEST_RATE : rate) });
  // 기능 조작은 양옆을 벌리고 큐브가 위에서 내려오므로 더 넓게 본다
  e.setAll(OPEN);
  const wide = partBounds(e.root).expandByPoint(new V3(0, e.LIFT + HIGH + 30, 0)).expandByPoint(new V3(0, -90, 0));
  e.reset();
  let manual = null;
  ad.getManual = () => {
    testing = null;
    e.reset();
    toys(false);
    if (!manual) {
      manual = getManual();
      const { pose } = manual;
      manual.pose = (...a) => { toys(false); return pose.apply(manual, a); };      // 쪽은 볼 때마다 그리므로 그때마다 감춘다
    }
    return manual;
  };
  ad.fn = handFn(e, toys, { root: e.root, box: wide, frameOpts: { ...ad.frameOpts, fit: 1.7 } });
  return ad;
}

// 기능 조작: 큐브 넣기 · 잡기 · 세 면 돌리기 · 통째로 굴리기 · 집게 되돌리기. 푸는 계산은 없다
function handFn(e, toys, view) {
  let q = OPEN, goal = OPEN;                            // q = 지금 걸음을 시작한 상태, goal = 눌러 둔 일을 모두 마친 상태
  let plan = [], t = 0, jobs = 0, on = false;           // plan: 남은 걸음, jobs: 남은 일의 수

  const held = () => goal.y === 0 && !goal.left;
  const free = () => jobs < WAIT;
  const can = {
    cube: free,
    grab: () => free() && goal.y === 0 && !held(),
    R: () => free() && held(),
    B: () => free() && held(),
    L: () => free() && held(),
    roll: () => free() && held(),
    back: () => free() && held() && !!(goal.turnL || goal.turnR || goal.turnB),
  };
  function add(job) {
    const r = steps(job, goal);
    r.out[r.out.length - 1].end = true;
    plan.push(...r.out);
    goal = r.end;
    jobs++;
  }
  const label = (id, text) => ({ id, label: `<span data-cube="${id}">${text}</span>` });
  function lights() {
    if (typeof document === 'undefined') return;
    for (const s of document.querySelectorAll('[data-cube]')) {
      const b = s.closest('button'), off = !can[s.dataset.cube]();
      if (!b || b.disabled === off) continue;
      b.disabled = off;
      b.style.opacity = off ? 0.4 : '';
    }
  }

  return {
    title: '',
    enter: async () => view,
    get items() {
      return [
        { type: 'actions', items: [{ ...label('cube', goal.y === null ? '큐브 넣기' : '큐브 빼기'), hot: goal.y === null }, { ...label('grab', '잡기'), hot: goal.y !== null && !held() }] },
        { type: 'actions', items: [label('R', '오른쪽 면'), label('B', '밑면'), label('L', '왼쪽 면')] },
        { type: 'actions', items: [label('roll', '통째로 굴리기'), label('back', '집게 되돌리기')] },
      ];
    },
    v: {},
    live: {},
    set(id) {
      if (!can[id]?.()) { lights(); return; }
      add(id === 'cube' ? (goal.y === null ? 'in' : 'out') : id);
      lights();
      if (id === 'cube' || id === 'grab') return 'rebuild';      // 넣기와 빼기가 바뀌고, 지금 누를 버튼이 붉어진다
    },
    update(dt) {
      lights();
      const first = !on;
      if (first) { on = true; toys(true); }
      if (!plan.length) { if (first) show(e, q); return first; }
      t += dt;
      while (plan.length && t >= plan[0].time) {
        const p = plan.shift();
        t -= p.time;
        q = after(q, p);
        if (p.end) jobs--;
      }
      if (!plan.length) t = 0;
      show(e, q, plan[0], plan.length ? t / plan[0].time : 0);
      return true;
    },
    stats: () => [
      ['큐브', q.y === null ? '없음' : q.left || q.right ? '놓음' : '잡음'],
      ['집게', `왼쪽 ${Math.round(q.turnL)}° · 오른쪽 ${Math.round(q.turnR)}° · 밑 ${Math.round(q.turnB)}°`],
    ],
    busy: () => plan.length > 0,
    exit() {
      q = goal = OPEN;
      plan = [];
      t = jobs = 0;
      on = false;
      toys(true);
      e.reset();
    },
  };
}
