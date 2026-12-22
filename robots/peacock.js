import { buildPeacock, EXPLODE } from '../src/peacock/assemble.js';
import { SHEETS, TRACK } from '../src/peacock/assembly.js';
import { fan } from '../src/peacock/linkage.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'peacock', name: '공작새 로봇', mods: 7 };

const TAIL = TRACK.tail;
const ROLL_SPEED = 0.4 * 130 / 60 * Math.PI * 2 * TRACK.wheelR;   // 바퀴 굴리기: DC 모터 130 rpm의 40% (mm/s)
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const HALF_TRACK = TRACK.wheels.wheel_FR.pivot[0];
const SWAP_TIME = 2;        // 막대를 옮겨 다는 동안 강조해서 보여 주는 시간 (초)

// 깃 사이의 각 (°): 가운데 ~ 안쪽 · 안쪽 ~ 중간 · 중간 ~ 바깥
const gaps = ({ I, M, O }) => [I, M - I, O - M];
const gapText = (deg) => `${gaps(deg).map((x) => Math.max(0, Math.round(x))).join(' · ')}°`;

// 실험: 중간 깃과 안쪽 깃을 잇는 막대의 구멍 자리
const HOLES = {
  base: { label: '원래 구멍', note: `다 펴면 깃 사이가 ${gapText(fan('R', TAIL.sweep, TAIL, false))}로 고르게 벌어져요. 안쪽 막대를 한 칸 위 구멍에 이으면 어떻게 될까요?` },
  up: { label: '한 칸 위 구멍', note: `안쪽 깃이 더 많이 돌아 깃 사이가 ${gapText(fan('R', TAIL.sweep, TAIL, true))}로 고르지 않아요. 축에서 구멍까지 거리의 비율이 도는 각의 비율을 바꿔요.` },
};
// 뽐내기: 꼬리를 펴서 떨고, 좌우로 돌아 보여 준 다음 접는다 (깃을 편 채 달리지 않고 제자리에서 천천히 돈다)
const SHAKE = TAIL.sweep - 9;
const SHOW = [
  { tail: TAIL.sweep }, { tail: SHAKE }, { tail: TAIL.sweep }, { tail: SHAKE }, { tail: TAIL.sweep },
  { yaw: 0.6 }, { yaw: -0.6 }, { yaw: 0 }, { tail: 0 },
];
const TURN_SPEED = 0.6;     // 제자리 돌기 (rad/s)
const BARS = ['rodR', 'rodL', 'MOR', 'MOL', 'MIR', 'MIL'];

// target 쪽으로 speed(1초에) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildPeacock(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.5, 0.35, -1], fit: 1.5, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '왼쪽 앞 바퀴 모터', match: /^왼 앞 구동 모터 M1/ },
      { port: 'M1', label: '왼쪽 뒤 바퀴 모터', match: /^왼 뒤 구동 모터 M1/ },
      { port: 'M2', label: '오른쪽 앞 바퀴 모터', match: /^오른 앞 구동 모터 M2/ },
      { port: 'M2', label: '오른쪽 뒤 바퀴 모터', match: /^오른 뒤 구동 모터 M2/ },
      { port: 'OUT1', label: '꼬리 서보', match: /^꼬리 서보 OUT1/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '앞 배터리케이스 → CPU 전원', match: /^앞 배터리 \(/ },
      { port: '전원', label: '뒤 배터리케이스 → CPU 전원', match: /^뒤 배터리 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'wheels', afterHolder: last('02'), focusPt: new V3(...TRACK.wheels.wheel_FR.pivot),
        name: '★ 바퀴 시험: 모터 네 개가 바퀴를 하나씩 돌린다', short: '02 · ★ 바퀴 시험',
      },
      {
        id: 'tail', afterHolder: last('05'), focusPt: new V3(0, TAIL.y + 50, 0),
        name: '★ 꼬리 시험: 서보 하나가 깃 여섯 장을 함께 펴고 접는다', short: '05 · ★ 꼬리 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setWheels(0, 0); e.setTail(0); }
      testing = id;
      const k = Math.sin(Math.PI * phase) ** 2;         // 갔다가 제자리로
      if (id === 'wheels') e.setWheels(120 * k, 120 * k);
      if (id === 'tail') e.setTail(TAIL.sweep * k);
    },
  });
  // 첫 구도에 편 꼬리까지 들어오게 하고, 아래쪽 조작 패널에 바퀴가 가리지 않게 구도를 올린다
  e.setTail(TAIL.sweep);
  ad.full.union(partBounds(e.root));
  ad.full.expandByPoint(new V3(0, -80, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = peacockFn(e);
  return ad;
}

// 기능 조작: 펼침 = 막대 구멍 실험 · 꼬리 펴기 · 뽐내기 · 바퀴 · 링크 보기 · 접힘 = 조절바
function peacockFn(e) {
  const start = { hole: 'base', roll: false, link: false, tail: 0, gap: 0, tempo: 40 };
  const v = { ...start };
  const live = { tail: 0, gap: 0, tempo: start.tempo };
  let on = false, hole = 'base', want = 0;              // hole: 지금 이은 구멍 · want: 꼬리 서보가 갈 각도 (°)
  let swap = -1;                                        // 막대 옮기기: -1 = 안 함, 0부터 지난 시간
  let step = -1, yaw = 0, dist = 0, speed = 0;          // step: 뽐내기의 몇 번째 동작
  const lit = new Map();

  const light = (k, x) => { if (!!lit.get(k) !== x) { lit.set(k, x); setHighlight(e.pivots[k], x); } };
  function show() {
    const inside = v.link || swap >= 0;                 // 몸통과 머리를 숨겨 뒤의 막대를 보여 준다
    e.setHidden('06', inside);
    e.setHidden('07', inside);
    for (const k of BARS) light(k, swap >= 0 ? k.startsWith('MI') : v.link);
  }
  const target = (x) => { want = v.tail = x; };
  function stopShow() { step = -1; yaw = 0; e.root.rotation.y = 0; }

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'hole', label: '안쪽 깃을 끄는 막대 자리', wide: true, options: Object.entries(HOLES).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'fan', label: '꼬리 펴기 · 접기', hot: true }, { id: 'show', label: '뽐내기' }] },
        { type: 'toggles', items: [{ id: 'link', label: '막대 보기' }, { id: 'roll', label: '바퀴 굴리기' }] },
        { type: 'note', text: HOLES[v.hole].note },
        { type: 'bar', id: 'tail', label: '꼬리 서보', col: 'ca', min: 0, max: TAIL.sweep, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'gap', label: '깃 사이', col: 'cb', min: 0, max: 35, step: 1, fmt: () => gapText(e.getFeathers().R) },
        { type: 'bar', id: 'tempo', label: '꼬리 빠르기', col: 'ca', min: 10, max: 60, step: 5, fmt: (x) => `1초 ${Math.round(x)}°` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'gap') return;                         // 깃 사이는 보여 주기만 한다
      if (id === 'tempo') { v.tempo = live.tempo = x; return; }
      if (id === 'link') { v.link = !!x; show(); return; }
      if (id === 'show') {
        if (step >= 0) return;
        step = 0;
        v.roll = false;
        return 'rebuild';
      }
      if (step >= 0) stopShow();                        // 직접 조작하면 뽐내기를 멈춘다
      if (id === 'hole') { v.hole = x; v.roll = false; target(TAIL.sweep); return 'rebuild'; }   // 접고 막대를 옮긴 다음 편다
      if (id === 'fan') { target(want > TAIL.sweep / 2 ? 0 : TAIL.sweep); v.roll = false; return 'rebuild'; }
      if (id === 'roll') { v.roll = !!x; if (v.roll) target(0); }     // 달릴 때는 꼬리를 접는다
      if (id === 'tail') { target(x); if (x > 0 && v.roll) { v.roll = false; return 'rebuild'; } }
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      const change = hole !== v.hole || swap >= 0;
      if (change && live.tail === 0) {
        if (swap < 0) { swap = 0; show(); }
        swap += dt;
        if (swap > SWAP_TIME / 2 && hole !== v.hole) { hole = v.hole; e.setExperiment(hole === 'up'); }
        if (swap > SWAP_TIME) { swap = -1; show(); }
        moved = true;
      }
      const still = speed === 0;                        // 바퀴가 멈춘 다음 꼬리를 편다
      const now = step >= 0 && !change && still ? SHOW[step] : null;
      if (now?.tail !== undefined) {
        target(now.tail);
        if (live.tail === want) step++;
      } else if (now) {
        yaw = approach(yaw, now.yaw, TURN_SPEED, dt);
        if (Math.abs(yaw - now.yaw) < 0.012) { yaw = now.yaw; step++; }
        e.root.rotation.y = yaw;
        moved = true;
      }
      if (step >= SHOW.length) stopShow();

      const goal = change ? 0 : want;
      if (live.tail !== goal && (still || goal < live.tail)) {
        live.tail = approach(live.tail, goal, v.tempo, dt);
        e.setTail(live.tail);
        moved = true;
      }
      const go = v.roll && live.tail === 0 ? ROLL_SPEED : 0;
      if (speed !== go) speed += Math.sign(go - speed) * Math.min(Math.abs(go - speed), ROLL_SPEED * dt);
      dist += speed * dt;
      if (speed > 0) moved = true;
      if (moved) {
        e.setWheels(dist - yaw * HALF_TRACK, dist + yaw * HALF_TRACK);   // 왼쪽으로 돌면 오른쪽 바퀴가 앞으로
        v.gap = live.gap = e.getFeathers().R.I;
      }
      return moved;
    },
    live,
    stats: () => [
      ['꼬리 서보', `${Math.round(live.tail)}°`],
      ['깃 사이', gapText(e.getFeathers().R)],
      ['바퀴', `${(speed / 1000).toFixed(2)} m/s`],
    ],
    busy: () => step >= 0 || swap >= 0 || hole !== v.hole || speed > 0 || v.roll || live.tail !== want,
    exit() {
      stopShow();
      Object.assign(v, start);
      Object.assign(live, { tail: 0, gap: 0, tempo: start.tempo });
      dist = speed = want = 0;
      hole = 'base';
      swap = -1;
      on = false;
      show();
      e.reset();
    },
  };
}
