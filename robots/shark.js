import { buildShark, EXPLODE } from '../src/shark/assemble.js';
import { SHEETS, TRACK } from '../src/shark/assembly.js';
import { detailAdapter, partBounds, V3 } from './lib.js';
import { makeDriver } from './driver.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'shark', name: '상어 로봇', mods: 6 };

const TEST_RATE = 0.25;     // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const TOP = 340;            // 바퀴가 가장 빠를 때 (mm/초). DC 모터 130rpm에 지름 50 바퀴
const SERVO = 220;          // 서보 빠르기 (°/초)
const WAG = 1.1;            // 꼬리를 1초에 젓는 번수
const BITE = 0.55;          // 한 번 무는 데 걸리는 시간 (초)
const ROOM = 285;           // 기능 조작 화면에 담을 넓이의 절반 (mm)
const ROUTE = [[65, 360], [65, -360]];   // 헤엄치는 길: 8자로 돌면 제자리로 돌아온다
const { jaw: JAW, tail: TAIL } = TRACK;

// target 쪽으로 speed(1초에) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d), s = Math.min(a, Math.min(speed, a * 14 + 6) * dt);
  return a - s < 0.05 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildShark(loadPart, ctx.onProgress, { merge: true });
  const rest = () => { e.reset(); e.setJaw(JAW.minDeg); };
  e.reset();
  const keys = Object.keys(SHEETS).sort().filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.8, 0.42, -1], fit: 1.45, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '왼쪽 앞 바퀴 모터', match: /^왼 앞 모터 M1/ },
      { port: 'M1', label: '왼쪽 뒤 바퀴 모터', match: /^왼 뒤 모터 M1/ },
      { port: 'M2', label: '오른쪽 앞 바퀴 모터', match: /^오른 앞 모터 M2/ },
      { port: 'M2', label: '오른쪽 뒤 바퀴 모터', match: /^오른 뒤 모터 M2/ },
      { port: 'OUT1', label: '턱 서보', match: /^턱 서보 OUT1/ },
      { port: 'OUT2', label: '꼬리 서보', match: /^꼬리 서보 OUT2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '배터리케이스 → CPU 전원', match: /^건전지 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      { id: 'wheels', afterHolder: last('01'), focusPt: new V3(0, TRACK.wheelR, 0), name: '★ 바퀴 시험: 네 바퀴가 함께 앞으로 돌고, 다음에는 왼쪽과 오른쪽이 반대로 돈다', short: '01 · ★ 바퀴 시험' },
      { id: 'jaw', afterHolder: last('03'), focusPt: new V3(...TRACK.pivots.jaw), name: '★ 입 시험: 서보가 윗턱을 들어 입을 열고 닫는다', short: '03 · ★ 입 시험' },
      { id: 'tail', afterHolder: last('05'), focusPt: new V3(...TRACK.pivots.tail), name: '★ 꼬리 시험: 서보가 꼬리를 옆으로 젓는다', short: '05 · ★ 꼬리 시험' },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setWheels(0, 0); e.setJaw(0); e.setTail(0); }
      testing = id;
      const one = Math.sin(Math.PI * Math.min(1, phase * 2)) ** 2, two = Math.sin(Math.PI * Math.max(0, phase * 2 - 1)) ** 2;
      if (id === 'wheels') e.setWheels(120 * (one + two), 120 * (one - two));
      if (id === 'jaw') e.setJaw(JAW.maxDeg * (one + two));
      if (id === 'tail') e.setTail(TAIL.maxDeg * Math.sin(4 * Math.PI * phase));
    },
  });
  // 기능 조작에서는 헤엄치는 길이 모두 화면에 들어오게 더 넓게 본다
  const wide = partBounds(e.root);
  for (const [x, z] of [[1, 1], [-1, -1]]) wide.expandByPoint(new V3(x * ROOM, -110, z * ROOM));
  ad.full.expandByPoint(new V3(0, -60, 0));
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = sharkFn(e, rest, { root: e.root, box: wide, frameOpts: { ...ad.frameOpts, fit: 1.42 } });
  return ad;
}

// 기능 조작: 앞으로 · 뒤로 · 왼쪽 · 오른쪽 · 입 열기 · 꼬리 젓기 · 앙 물기 · 헤엄치기 (달리는 동안에는 꼬리를 저절로 젓는다)
function sharkFn(e, rest, view) {
  const drive = makeDriver(e, { half: TRACK.halfTrack, top: TOP, step: 45, turn: 45, far: 91, corner: 101, route: ROUTE });
  const v = { mouth: false, wag: false };
  let bite = 0, beat = 0, on = false, swam = false;     // bite = 남은 물기 시간

  return {
    title: '',
    enter: async () => view,
    items: [
      { type: 'actions', items: [drive.button('fwd', '앞으로'), drive.button('back', '뒤로')] },
      { type: 'actions', items: [drive.button('left', '왼쪽'), drive.button('right', '오른쪽')] },
      { type: 'toggles', items: [{ id: 'mouth', label: '입 열기' }, { id: 'wag', label: '꼬리 젓기' }] },
      { type: 'actions', items: [{ id: 'bite', label: '앙 물기' }, drive.button('tour', '헤엄치기', { hot: true })] },
    ],
    v,
    live: {},
    set(id, x) {
      if (id === 'mouth' || id === 'wag') v[id] = !!x;
      else if (id === 'bite') { if (bite <= 0) bite = 2 * BITE; }
      else drive.act(id);
      drive.lights();
    },
    update(dt) {
      drive.lights();
      let moved = !on;
      on = true;
      if (drive.run(dt)) moved = true;
      if (drive.touring()) swam = true;
      else if (swam) { swam = false; bite = 2 * BITE; }  // 다 헤엄치면 두 번 문다
      // 꼬리: 젓는 동안은 물결, 멈추면 가운데로
      const wag = v.wag || drive.moving();
      beat = wag ? beat + dt * WAG : 0;
      const tail = approach(e.getTail(), wag ? TAIL.maxDeg * Math.sin(2 * Math.PI * beat) : 0, SERVO, dt);
      if (tail !== e.getTail()) { e.setTail(tail); moved = true; }
      // 입: 물 때는 크게 열었다가 꽉 다문다
      if (bite > 0) bite = Math.max(0, bite - dt);
      const open = bite > 0 ? (bite % BITE) > BITE * 0.45 : v.mouth;
      const jaw = approach(e.getJaw(), open ? JAW.maxDeg : JAW.minDeg, SERVO, dt);
      if (jaw !== e.getJaw()) { e.setJaw(jaw); moved = true; }
      return moved;
    },
    stats: () => [['입', `${Math.round(e.getJaw() - JAW.minDeg)}°`], ['꼬리', `${Math.round(e.getTail())}°`], ...drive.stats()],
    busy: () => drive.moving() || v.wag || bite > 0,
    exit() {
      Object.assign(v, { mouth: false, wag: false });
      bite = beat = 0;
      on = swam = false;
      drive.reset();
      rest();
      e.setJaw(0);
    },
  };
}
