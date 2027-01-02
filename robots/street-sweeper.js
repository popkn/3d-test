import { buildStreetSweeper } from '../src/street-sweeper/assemble.js';
import { SHEETS, TRACK } from '../src/street-sweeper/assembly.js';
import { detailAdapter, partBounds, V3 } from './lib.js';
import { makeDriver } from './drive.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'street-sweeper', name: '거리 청소차', mods: 5 };

const TEST_RATE = 0.25;     // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const TOP = 270;            // 달리는 빠르기 (mm/초). DC 모터 130rpm에 지름 80 바퀴의 절반
const SPIN = 11;            // 솔이 도는 빠르기 (rad/초). 실제는 더 빠르지만 도는 쪽이 눈에 보이게 줄임
const STEP = 60, TURN = 45; // 한 번에 가는 거리 (mm)와 도는 각 (°)
const SIDE = 80;            // 길 쓸기: 네모난 길의 가로 · 세로 절반 (mm)
const FAR = 2 * STEP + 1;   // 화면 가운데에서 이만큼까지만 간다 (mm)
const ROOM = 275;           // 기능 조작 화면에 담을 넓이의 절반 (mm)
const WAIT = 3;             // 미리 눌러 둘 수 있는 동작의 수

export async function makeAdapter(ctx) {
  const e = await buildStreetSweeper(loadPart, ctx.onProgress, { merge: true });
  const keys = Object.keys(SHEETS).sort().filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.62, 0.5, -1], fit: 1.45, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '왼쪽 앞 바퀴 모터', match: /^왼 앞 모터 M1/ },
      { port: 'M1', label: '왼쪽 뒤 바퀴 모터', match: /^왼 뒤 모터 M1/ },
      { port: 'M2', label: '오른쪽 앞 바퀴 모터', match: /^오른 앞 모터 M2/ },
      { port: 'M2', label: '오른쪽 뒤 바퀴 모터', match: /^오른 뒤 모터 M2/ },
      { port: 'M3', label: '왼쪽 솔 모터', match: /^왼 솔 모터 M3/ },
      { port: 'M4', label: '오른쪽 솔 모터', match: /^오른 솔 모터 M4/ },
      { port: 'OUT1', label: '주황 알림 불', match: /^알림 불 OUT1/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '앞 배터리케이스 → CPU 전원', match: /^건전지 앞 \(/ },
      { port: '전원', label: '뒤 배터리케이스 → CPU 전원', match: /^건전지 뒤 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'wheels', afterHolder: last('01'), focusPt: new V3(0, TRACK.wheelR, 0),
        name: '★ 바퀴 시험: 네 바퀴가 함께 앞으로 돌고, 다음에는 왼쪽과 오른쪽이 반대로 돈다', short: '01 · ★ 바퀴 시험',
      },
      {
        id: 'brush', afterHolder: last('02'), focusPt: new V3(0, 20, TRACK.pivots.brushL[2]),
        name: '★ 솔 시험: 두 솔이 서로 반대로 돌아 앞쪽이 가운데로 모인다', short: '02 · ★ 솔 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setWheels(0, 0); e.setBrush(0); }
      testing = id;
      if (id === 'wheels') {
        const one = Math.sin(Math.PI * Math.min(1, phase * 2)) ** 2, two = Math.sin(Math.PI * Math.max(0, phase * 2 - 1)) ** 2;
        e.setWheels(150 * (one + two), 150 * (one - two));
      }
      if (id === 'brush') e.setBrush(Math.PI * 4 * phase);
    },
  });
  // 기능 조작에서는 달리는 길이 모두 화면에 들어오게 더 넓게 본다
  const wide = partBounds(e.root);
  for (const s of [1, -1]) wide.expandByPoint(new V3(s * ROOM, -110, s * ROOM));
  ad.full.expandByPoint(new V3(0, -50, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = sweepFn(e, { root: e.root, box: wide, frameOpts: { ...ad.frameOpts, fit: 1.42 } });
  return ad;
}

// 기능 조작: 앞으로 · 뒤로 · 왼쪽 · 오른쪽 · 길 쓸기(네모난 길을 한 바퀴) · 솔 돌리기
function sweepFn(e, view) {
  const car = makeDriver(e, { half: TRACK.halfTrack, top: TOP });
  const v = { brush: false };
  let route = false, spin = 0, angle = 0, time = 0;
  const free = () => !route && car.left < WAIT;
  const fits = (d) => { const p = car.after(d); return Math.max(Math.abs(p.x), Math.abs(p.z)) < FAR && Math.hypot(p.x, p.z) < FAR + 10; };
  const can = { fwd: () => free() && fits(STEP), back: () => free() && fits(-STEP), left: free, right: free, sweep: () => !route && !car.left };
  const ACT = {
    fwd: () => car.straight(STEP),
    back: () => car.straight(-STEP),
    left: () => car.turn(-TURN),
    right: () => car.turn(TURN),
    sweep() {
      car.home();
      for (const s of [SIDE, SIDE, 2 * SIDE, 2 * SIDE, 2 * SIDE, SIDE]) { car.straight(s); car.turn(90); }
      car.straight(SIDE);
      car.turn(180);
      route = true;
    },
  };
  const label = (id, text) => ({ id, label: `<span data-sweep="${id}">${text}</span>` });
  function dim() {                                       // 지금 할 수 없는 버튼은 흐리게
    if (typeof document === 'undefined') return;
    for (const s of document.querySelectorAll('[data-sweep]')) {
      const b = s.closest('button'), off = !can[s.dataset.sweep]();
      if (!b || b.disabled === off) continue;
      b.disabled = off;
      b.style.opacity = off ? 0.4 : '';
    }
  }
  return {
    title: '',
    enter: async () => view,
    items: [
      { type: 'actions', items: [label('fwd', '앞으로'), label('back', '뒤로')] },
      { type: 'actions', items: [label('left', '왼쪽'), label('right', '오른쪽')] },
      { type: 'actions', items: [{ ...label('sweep', '길 쓸기'), hot: true }] },
      { type: 'toggles', items: [{ id: 'brush', label: '솔 돌리기' }] },
    ],
    v,
    live: {},
    set(id, x) {
      if (id === 'brush') v.brush = !!x;
      else if (can[id]?.()) ACT[id]();
      dim();
    },
    update(dt) {
      dim();
      const moved = car.update(dt);
      if (!car.left) route = false;
      const want = v.brush || route ? SPIN : 0;
      if (spin !== want) spin += Math.sign(want - spin) * Math.min(Math.abs(want - spin), 2 * SPIN * dt);
      if (!spin) { if (time) { time = 0; e.setLamp(false); return true; } return moved; }
      angle += spin * dt;
      time += dt;
      e.setBrush(angle);
      e.setLamp(time % 0.8 < 0.4);
      return true;
    },
    stats: () => [
      ['솔', spin ? '도는 중' : '멈춤'],
      ['왼쪽 바퀴', `${Math.round(car.rolled[0])} mm`],
      ['오른쪽 바퀴', `${Math.round(car.rolled[1])} mm`],
    ],
    busy: () => car.left > 0 || spin > 0,
    exit() {
      v.brush = route = false;
      spin = angle = time = 0;
      car.reset();
      e.reset();
    },
  };
}
