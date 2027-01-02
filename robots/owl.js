import { buildOwl } from '../src/owl/assemble.js';
import { SHEETS, TRACK } from '../src/owl/assembly.js';
import { detailAdapter, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'owl', name: '부엉이 로봇', mods: 5 };

const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const MAX = TRACK.head.max; // 머리가 도는 끝 (°)
const SPIN = 5;             // 눈이 도는 빠르기 (rad/초)
// 머리가 차례로 보는 곳 [각(°), 빠르기(°/초), 머무는 시간(초)]과 그동안 눈이 도는 빠르기
const SHOW = {
  look: { eyes: 0, moves: [[-70, 110, 0.7], [70, 110, 0.7], [-30, 110, 0.4], [0, 90, 0]] },
  wow: { eyes: 12, moves: [[-18, 240, 0], [18, 240, 0], [-18, 240, 0], [18, 240, 0], [-18, 240, 0], [0, 200, 0.8]] },
};

export async function makeAdapter(ctx) {
  const e = await buildOwl(loadPart, ctx.onProgress, { merge: true });
  const keys = Object.keys(SHEETS).sort().filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.62, 0.32, -1], fit: 1.45, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '왼쪽 눈 모터', match: /^왼 눈 모터 M1/ },
      { port: 'M2', label: '오른쪽 눈 모터', match: /^오른 눈 모터 M2/ },
      { port: 'OUT1', label: '목 서보', match: /^목 서보 OUT1/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '배터리케이스 → CPU 전원', match: /^건전지 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'neck', afterHolder: last('04'), focusPt: new V3(...TRACK.pivots.head),
        name: '★ 목 시험: 서보가 허브를 왼쪽, 오른쪽으로 돌리고 가운데에 선다', short: '04 · ★ 목 시험',
      },
      {
        id: 'eyes', afterHolder: last('05'), focusPt: new V3(0, TRACK.pivots.eyeL.at[1], TRACK.pivots.eyeL.at[2]),
        name: '★ 눈 시험: 머리가 좌우를 보고 두 눈이 서로 반대로 돈다', short: '05 · ★ 눈 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setHead(0); e.setEyes(0, 0); }
      testing = id;
      if (!id) return;
      e.setHead(MAX * Math.sin(Math.PI * 2 * phase));
      if (id === 'eyes') e.setEyes(Math.PI * 4 * phase, -Math.PI * 4 * phase);
    },
  });
  // 첫 구도에 옆을 볼 때의 머리까지 들어오고, 조작 패널에 발이 가리지 않게 한다
  ad.full.expandByPoint(new V3(0, -45, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = owlFn(e);
  return ad;
}

// 기능 조작: 두리번두리번 · 깜짝 놀라기 · 눈 돌리기 · 머리 조절바
function owlFn(e) {
  const v = { eyes: false, head: 0 }, live = { head: 0 };
  let show = null, step = 0, wait = 0, spin = 0, angle = 0;
  const stop = () => { show = null; step = wait = 0; };
  return {
    title: '',
    items: [
      { type: 'actions', items: [{ id: 'look', label: '두리번두리번', hot: true }, { id: 'wow', label: '깜짝 놀라기' }] },
      { type: 'toggles', items: [{ id: 'eyes', label: '눈 돌리기' }] },
      { type: 'bar', id: 'head', label: '머리', col: 'ca', min: -MAX, max: MAX, step: 1, fmt: (x) => `${Math.round(x)}°` },
    ],
    v,
    live,
    set(id, x) {
      if (SHOW[id]) { stop(); show = SHOW[id]; }
      if (id === 'eyes') v.eyes = !!x;
      if (id === 'head') { stop(); v.head = x; }
    },
    update(dt) {
      let moved = false, top = 150;
      if (show) {
        const [to, fast, rest] = show.moves[step];
        v.head = to; top = fast;
        if (live.head === to && (wait += dt) >= rest) { wait = 0; if (++step === show.moves.length) stop(); }
      }
      const d = v.head - live.head;
      if (d) {                                           // 서보: 정한 각도로 가서 선다 (가까워지면 천천히)
        const s = Math.min(Math.abs(d), Math.min(top, Math.abs(d) * 9 + 6) * dt);
        live.head = Math.abs(d) - s < 0.05 ? v.head : live.head + Math.sign(d) * s;
        e.setHead(live.head);
        moved = true;
      }
      const want = Math.max(v.eyes ? SPIN : 0, show?.eyes || 0);
      if (spin !== want) spin += Math.sign(want - spin) * Math.min(Math.abs(want - spin), 14 * dt);
      if (spin) { angle += spin * dt; e.setEyes(angle, -angle); moved = true; }   // 모터: 멈추라고 할 때까지 돈다
      return moved;
    },
    stats: () => [['목 서보', `${Math.round(live.head)}°`], ['눈 모터', spin ? '도는 중' : '멈춤']],
    busy: () => !!show || spin > 0 || live.head !== v.head,
    exit() {
      stop();
      v.eyes = false;
      v.head = live.head = spin = angle = 0;
      e.reset();
    },
  };
}
