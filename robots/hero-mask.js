import { buildHeroMask, EXPLODE } from '../src/hero-mask/assemble.js';
import { SHEETS } from '../src/hero-mask/assembly.js';
import { detailAdapter, ease, sideBySide, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'hero-mask', name: '열리는 얼굴 가면', mods: 11 };

const TEST_RATE = 0.25;     // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ALL_RATE = 0.12;      // 처음부터 끝까지 차례로 열고 닫는 시험은 더 천천히

const clamp = (x, a, b) => Math.max(a, Math.min(b, x));

/**
 * 여는 차례 (닫을 때는 거꾸로). time = 그 조각이 움직이는 시간 (초), lead = 앞 조각이 이만큼 움직이면 함께 출발.
 * 얼굴판은 서보가 세 번에 나누어 든다: 이마 덮개 1은 팔 45도, 덮개 2는 86도에서 밀리기 시작하므로 거기서 잠깐 쉬면
 * 올라갈 때도 내려올 때도 조각이 하나씩 탁, 탁 움직인다
 */
const PIECES = [
  { id: 'lid', time: 0.25, name: '눈꺼풀' },
  { id: 'jaw', time: 0.35, name: '턱' },
  { id: 'cheekR', time: 0.3, name: '오른쪽 볼' },
  { id: 'cheekL', time: 0.3, name: '왼쪽 볼', lead: 0.65 },
  { id: 'face', time: 0.6, name: '얼굴판', from: 0, to: 45 },
  { id: 'face', time: 0.45, name: '이마 덮개 1', from: 45, to: 86 },
  { id: 'face', time: 0.3, name: '이마 덮개 2', from: 86, to: 103 },
];
const ALL = PIECES.length;
const HOLD = 0.1;           // 조각이 끝에 닿고 다음 조각이 움직이기까지 (초)
/** 조각의 진행(0 닫힘 ~ 1 열림)을 자리로. 열 때는 툭 튀어 나가 부드럽게 서고, 닫을 때는 점점 빨라져 탁 닿는다 */
const snap = (p) => 0.35 * p + 0.65 * Math.sin((Math.PI / 2) * p);

/** 조각 일곱의 진행을 가지고 차례를 지키는 것. goal = 열려 있어야 할 조각의 수. 가는 도중에 goal이 바뀌면 그 자리에서 되돌아간다 */
function sequence() {
  const p = PIECES.map(() => 0);
  let wait = 0;
  return {
    p, goal: 0,
    still() { return p.every((x, i) => x === (i < this.goal ? 1 : 0)); },
    step(dt) {
      if (wait > 0) { wait -= dt; return; }
      const near = (i) => (i < 1 ? 1 : p[i - 1]), far = (i) => (i >= ALL - 1 ? 0 : p[i + 1]);
      const go = [];
      for (let i = 0; i < ALL; i++) {
        if (i < this.goal && p[i] < 1 && near(i) >= (PIECES[i].lead ?? 1)) go.push([i, 1]);
        if (i >= this.goal && p[i] > 0 && far(i) <= (PIECES[i + 1]?.lead ? 1 - PIECES[i + 1].lead : 0)) go.push([i, -1]);
      }
      for (const [i, s] of go) {
        p[i] = clamp(p[i] + (s * dt) / PIECES[i].time, 0, 1);
        if (p[i] === (s > 0 ? 1 : 0) && go.length < 2) wait = HOLD;
      }
    },
    /** 모델에 넣을 자세 */
    pose() {
      const out = { face: 0 };
      PIECES.forEach((q, i) => { if (q.id === 'face') out.face += (q.to - q.from) * snap(p[i]); else out[q.id] = snap(p[i]); });
      return out;
    },
  };
}
/** 다 열었다가 다 닫는 자세들을 1/60초마다 미리 적어 둔 것 (조립 마지막의 시험에 씀) */
function film() {
  const q = sequence(), out = [q.pose()];
  for (const goal of [ALL, 0]) {
    q.goal = goal;
    while (!q.still()) { q.step(1 / 60); out.push(q.pose()); }
    for (let i = 0; i < 20; i++) out.push(q.pose());
  }
  return out;
}

export async function makeAdapter(ctx) {
  const e = await buildHeroMask(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();
  for (const k of keys) e.order[k] = sideBySide(e.order[k], ['오른쪽', '왼쪽']);      // 왼쪽과 오른쪽을 나란히
  const last = (k) => e.order[k][e.order[k].length - 1];
  const SHUT = { face: 0, jaw: 0, cheek: 0, lid: 0, eyes: 1 };
  let testing = null, frames = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.75, 0.3, -1], fit: 1.8, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 5,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'OUT1', label: '오른쪽 서보', match: /^오른쪽 서보 1 \(/ },
      { port: 'OUT2', label: '왼쪽 서보', match: /^왼쪽 서보 2 \(/ },
      { port: 'OUT3', label: '턱 모터 1', match: /^모터 1 \(/ },
      { port: 'OUT4', label: '오른쪽 볼 모터 2', match: /모터 2 \(/ },
      { port: 'OUT5', label: '왼쪽 볼 모터 3', match: /모터 3 \(/ },
      { port: 'OUT6', label: '눈꺼풀 모터 4', match: /^모터 4 \(/ },
      { port: 'IN1', label: '누르는 단추 (접촉)', match: /^누르는 단추 IN1/ },
      { port: 'IN2', label: '손을 보는 센서 (적외선)', match: /^얼굴 자리 센서 IN2/ },
      { port: '전원', label: '배터리케이스 → CPU 전원', match: /^배터리 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'lift', afterHolder: last('03'), focusPt: new V3(0, 170, 0),
        name: '★ 서보 시험: 서보 둘이 긴 막대를 밀어 올리면 팔이 옆판을 앞으로 내밀었다가 위로 든다', short: '03 · ★ 서보 시험',
      },
      {
        id: 'lid', afterHolder: last('05'), focusPt: new V3(0, 180, -90),
        name: '★ 눈꺼풀 시험: 모터 4가 반 바퀴 돌면 두 눈꺼풀이 함께 감긴다', short: '05 · ★ 눈꺼풀 시험',
      },
      {
        id: 'jaw', afterHolder: last('07'), focusPt: new V3(0, 80, -90),
        name: '★ 턱 시험: 모터 1이 반 바퀴 돌면 턱이 내려간다. 턱이 닫혀 있으면 얼굴판이 잠긴다', short: '07 · ★ 턱 시험',
      },
      {
        id: 'cover', afterHolder: last('08'), focusPt: new V3(0, 250, -20),
        name: '★ 이마 덮개 시험: 얼굴판이 올라가며 덮개 1을 밀고, 덮개 1이 덮개 2를 민다', short: '08 · ★ 이마 덮개 시험',
      },
      {
        id: 'cheek', afterHolder: last('09'), focusPt: new V3(0, 110, -60),
        name: '★ 볼 시험: 모터 2와 3이 반 바퀴씩 돌면 두 볼이 하나씩 벌어진다', short: '09 · ★ 볼 시험',
      },
      {
        id: 'all', afterHolder: last('11'), focusPt: new V3(0, 170, 0),
        name: '★ 전체 시험: 눈꺼풀, 턱, 두 볼, 얼굴판, 이마 덮개 둘이 차례로 열리고 거꾸로 닫힌다', short: '11 · ★ 전체 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      if (testing !== id) e.setAll(SHUT);
      testing = id;
      const swing = Math.sin(Math.PI * phase) ** 2;     // 갔다가 제자리로
      const there = (a, b) => ease((phase - a) / (b - a)) - ease((phase - 1 + b) / (b - a));      // 일찍 열고 늦게 닫기
      if (id === 'lift') e.setAll({ face: e.TURN * swing });
      if (id === 'lid') e.setAll({ lid: swing, eyes: 0 });
      if (id === 'jaw') e.setAll({ jaw: swing });
      if (id === 'cover') e.setAll({ jaw: there(0, 0.18), face: e.TURN * there(0.18, 0.5) });
      if (id === 'cheek') e.setAll({ cheekR: there(0, 0.3), cheekL: there(0.2, 0.5) });
      if (id === 'all') { frames ??= film(); e.setAll(frames[Math.round(phase * (frames.length - 1))]); }
    },
  });
  const { rate, getManual } = ad;
  ad.full.expandByPoint(new V3(0, 372, 0));            // 다 열린 높이
  ad.full.expandByPoint(new V3(0, -60, 0));            // 아래쪽 조작 패널에 바닥이 가리지 않게 구도를 올린다
  Object.defineProperty(ad, 'rate', { get: () => (testing === 'all' ? ALL_RATE : testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = maskFn(e);
  return ad;
}

// 기능 조작: 펼침 = 열기 · 닫기 · 한 조각씩 · 눈 깜빡이기 · 눈 불, 접힘 = 조절바
// 열기와 닫기는 움직이는 도중에도 눌러 되돌릴 수 있다. 차례는 sequence가 지킨다
function maskFn(e) {
  const zero = { rate: 1, jaw: 0, cheek: 0, face: 0 };
  const start = { eyes: true };
  const v = { ...zero, ...start };
  const live = { ...zero };
  let seq = sequence(), dir = 1, blink = 0, on = false, light = true;      // dir = 한 조각씩이 가는 쪽, blink = 남은 깜빡임 시간 (초)
  const BLINK = 0.3;        // 한 번 깜빡이는 시간 (초). 두 번 한다

  function show() {
    const q = seq.pose(), k = blink > 0 ? Math.sin((Math.PI * blink) / BLINK) ** 2 : 0;
    e.setAll({ ...q, lid: Math.max(q.lid, k), eyes: v.eyes ? 1 : 0 });
    live.jaw = v.jaw = q.jaw;
    live.cheek = v.cheek = (q.cheekR + q.cheekL) / 2;
    live.face = v.face = q.face / e.TURN;
  }
  /** 지금 누를 수 없는 버튼은 흐리게 하고 눌리지 않게 한다 */
  const shut = () => seq.goal === 0 && seq.still();
  const can = {
    open: () => seq.goal < ALL && !blink,
    shut: () => seq.goal > 0,
    one: () => seq.still() && !blink,
    blink: () => shut() && !blink,
    eyes: () => shut() && !blink,
  };
  function lights() {
    for (const s of document.querySelectorAll('[data-mask]')) {
      const b = s.closest('button'), off = !can[s.dataset.mask]();
      if (b && b.disabled !== off) { b.disabled = off; b.style.opacity = off ? 0.4 : ''; }
    }
  }
  const label = (id, text) => `<span data-mask="${id}">${text}</span>`;
  const percent = (x) => `${Math.round(x * 100)}%`;

  return {
    title: '',
    get items() {
      return [
        { type: 'actions', items: [{ id: 'open', label: label('open', '열기'), hot: true }, { id: 'shut', label: label('shut', '닫기') }] },
        { type: 'actions', items: [{ id: 'one', label: label('one', '한 조각씩') }, { id: 'blink', label: label('blink', '눈 깜빡이기') }] },
        { type: 'toggles', items: [{ id: 'eyes', label: label('eyes', '눈 불') }] },
        { type: 'bar', id: 'rate', label: '빠르기', col: 'ca', min: 0.5, max: 2, step: 0.5, fmt: (x) => `${(Math.round(x * 2) / 2).toFixed(1)}배` },
        { type: 'bar', id: 'jaw', label: '턱', col: 'cb', min: 0, max: 1, step: 0.01, fmt: percent },
        { type: 'bar', id: 'cheek', label: '두 볼', col: 'ca', min: 0, max: 1, step: 0.01, fmt: percent },
        { type: 'bar', id: 'face', label: '얼굴판', col: 'cb', min: 0, max: 1, step: 0.01, fmt: percent },
      ];
    },
    v,
    set(id, x) {
      if (id === 'rate') { live.rate = x; return; }
      if (id === 'eyes') { if (can.eyes()) { v.eyes = !!x; light = true; } return 'rebuild'; }
      if (!can[id]?.()) return;
      if (id === 'open') { seq.goal = ALL; dir = -1; }
      if (id === 'shut') { seq.goal = 0; dir = 1; }
      if (id === 'one') {
        if (seq.goal === ALL) dir = -1;
        if (seq.goal === 0) dir = 1;
        seq.goal += dir;
      }
      if (id === 'blink') blink = 2 * BLINK;
    },
    update(dt) {
      let rest = Math.min(dt, 0.1) * live.rate;
      const moved = !on || light || blink > 0 || !seq.still();
      on = true; light = false;
      blink = Math.max(0, blink - rest);
      while (rest > 1e-9 && !seq.still()) {
        const step = Math.min(1 / 60, rest);
        rest -= step;
        seq.step(step);
      }
      if (moved) show();
      lights();
      return moved;
    },
    live,
    stats: () => [['열린 조각', `${seq.goal} / ${ALL}`]],
    busy: () => !!blink || !seq.still(),
    exit() {
      Object.assign(v, zero, start);
      Object.assign(live, zero);
      seq = sequence();
      dir = 1;
      blink = 0;
      on = false;
      e.reset();
    },
  };
}
