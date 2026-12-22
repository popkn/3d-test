import { buildThreeFingerGripper, EXPLODE } from '../src/three-finger-gripper/assemble.js';
import { SHEETS, TRACK } from '../src/three-finger-gripper/assembly.js';
import { gripPose } from '../src/three-finger-gripper/linkage.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'three-finger-gripper', name: '세 손가락 집게', mods: 6 };

const G = TRACK.grip, H = TRACK.thumb, OBJ = TRACK.object;
const THUMB_SPEED = 45, GRIP_SPEED = 22;                // 두 서보 빠르기 (°/s)
const AWAY = [40, -150];    // 물건을 놓고 치울 때 손이 지나는 곳: 위로 · 앞으로 (mm)
const SWAP_TIME = 2.4;      // 고정 막대를 달거나 떼는 동안 강조해서 보여 주는 시간 (초)
const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const LINKS = ['crank2', 'bar', 'lL', 'lR', 'lock'];    // 서보 2의 힘이 두 손가락까지 가는 길

// 실험: 힘 나누는 막대가 기울 수 있는지. 숫자는 연습용 물건을 잡았을 때의 계산값
const TILT = Math.abs(gripPose(OBJ.free, G, OBJ.stop).bar);
const BARS = {
  free: { label: '자유롭게', note: `막대가 약 ${Math.round(TILT)}° 기울어서, 한쪽이 튀어나온 물건에도 두 손가락이 함께 닿아요(계산값). 막대를 고정하면 어떻게 될까요?` },
  lock: { label: '고정', note: `튀어나온 쪽 손가락이 먼저 닿아 멈추고, 반대쪽에는 ${Math.round(OBJ.gap)} mm 틈이 남아요(계산값). 힘이 한쪽에만 걸려요.` },
};

export async function makeAdapter(ctx) {
  const e = await buildThreeFingerGripper(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.5, 0.75, -1], fit: 1.45, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'OUT1', label: '엄지 서보', match: /^엄지 서보 OUT1/ },
      { port: 'OUT2', label: '옆 손가락 서보', match: /^옆 손가락 서보 OUT2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '왼쪽 배터리케이스 → CPU 전원', match: /^배터리 왼 \(/ },
      { port: '전원', label: '오른쪽 배터리케이스 → CPU 전원', match: /^배터리 오른 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'grip', afterHolder: last('02'), focusPt: new V3(0, OBJ.at[1], G.z),
        name: '★ 옆 손가락 시험: 서보 하나가 막대를 밀어 두 손가락을 함께 오므린다', short: '02 · ★ 옆 손가락 시험',
      },
      {
        id: 'thumb', afterHolder: last('03'), focusPt: new V3(0, H.axis[0] - 30, H.axis[1] - H.len),
        name: '★ 엄지 시험: 서보 하나가 두 마디를 함께 굽힌다', short: '03 · ★ 엄지 시험',
      },
      {
        id: 'hold', afterHolder: last('05'), focusPt: new V3(...OBJ.at),
        name: '★ 잡기 시험: 엄지가 누른 다음 두 손가락이 물건을 감싼다', short: '05 · ★ 잡기 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setGrip(G.open); e.setThumb(0); e.setObject(!id || id === 'hold'); }
      testing = id;
      const k = Math.sin(Math.PI * phase) ** 2;         // 갔다가 제자리로
      if (id === 'grip') e.setGrip(G.open + (G.max - G.open) * k);
      if (id === 'thumb') e.setThumb(H.max * k);
      if (id === 'hold') {                              // 엄지 먼저, 놓을 때는 옆 손가락 먼저
        const q = Math.min(1, 2.4 * Math.min(phase, 1 - phase));
        e.setThumb(H.hold * ease(q / 0.4));
        e.setGrip(G.open + (OBJ.free - G.open) * ease((q - 0.4) / 0.6));
      }
    },
  });
  // 첫 구도에 움직이는 손가락이 다 들어오게 하고, 아래쪽 조작 패널에 받침이 가리지 않게 구도를 올린다
  ad.full.union(partBounds(e.root));
  e.setThumb(H.hold);
  ad.full.union(partBounds(e.root));
  ad.full.expandByPoint(new V3(0, -90, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = gripFn(e);
  return ad;
}

// 기능 조작: 펼침 = 막대 고정 실험 · 잡기 · 막대 보기 · 물건 · 접힘 = 조절바
function gripFn(e) {
  const g0 = e.getGrip();
  const start = { bar: 'free', show: false, obj: true, thumb: 0, grip: G.open, tilt: g0.bar, gap: g0.gapRight };
  const v = { ...start };
  const live = { thumb: 0, grip: G.open, tilt: g0.bar, gap: g0.gapRight };
  let on = false, job = null, next = null, dt = 0;      // job: 진행 중인 동작 · next: 끝나면 할 동작
  let bar = 'free', obj = true, closed = false;         // 지금 달린 막대와 놓인 물건 · 잡고 있는지
  let goal = null;                                      // 조절바로 옮길 각도 { thumb, grip }
  let swap = false;
  const lit = new Map();

  function show() {
    for (const k of LINKS) {
      const x = swap ? k === 'lock' : v.show;
      if (!!lit.get(k) !== x) { lit.set(k, x); setHighlight(e.pivots[k], x); }
    }
  }
  const toward = (now, target, speed) => now + Math.sign(target - now) * Math.min(Math.abs(target - now), speed * dt);
  function read(p) {
    live.grip = p.servo;
    live.tilt = p.bar;
    live.gap = p.gapRight ?? 0;
  }
  // 한 걸음 움직인다. 다 갔거나 물건에 닿아 멈추면 true
  function thumbTo(deg) {
    const want = toward(live.thumb, deg, THUMB_SPEED);
    live.thumb = e.setThumb(want);
    return live.thumb === deg || live.thumb < want;
  }
  function gripTo(deg) {
    const want = toward(live.grip, deg, GRIP_SPEED);
    read(e.setGrip(want));
    return want === deg || live.grip < want - 1e-6;
  }

  function* rise(sec, f) { for (let t = 0; t < 1; t += dt / sec) { f(t); yield; } f(1); }
  function* open() {
    while (!gripTo(G.open)) yield;
    while (!thumbTo(0)) yield;
    closed = false;
  }
  // 물건을 앞에서 들고 와 놓거나(q: 0 → 1) 들고 나간다
  function* bring(x) {
    if (x) read(e.setObject(true));
    yield* rise(1, (t) => {
      const q = x ? 1 - t : t, [, y, z] = OBJ.at;
      e.pivots.obj.position.y = y + AWAY[0] * ease(q / 0.35);
      e.pivots.obj.position.z = z + AWAY[1] * ease((q - 0.2) / 0.8);
    });
    if (!x) read(e.setObject(false));
    e.pivots.obj.position.set(...OBJ.at);
    obj = x;
  }
  const jobs = {
    * hold() {
      if (bar !== v.bar || obj !== v.obj) {             // 막대와 물건은 손가락을 다 벌린 다음에 바꾼다
        yield* open();
        if (bar !== v.bar) {
          bar = v.bar;
          swap = true;
          const lock = bar === 'lock';
          show();
          yield* rise(SWAP_TIME / 2, () => {});
          read(e.setExperiment(lock));
          yield* rise(SWAP_TIME / 2, () => {});
          swap = false;
          show();
        }
        if (obj !== v.obj) yield* bring(v.obj);
      }
      while (!thumbTo(H.hold)) yield;
      while (!gripTo(bar === 'lock' ? G.lockMax : G.max)) yield;
      closed = true;
    },
    * free() { yield* open(); },
  };

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'bar', label: '힘 나누는 막대', wide: true, options: Object.entries(BARS).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'hold', label: '잡기 · 놓기', hot: true }] },
        { type: 'toggles', items: [{ id: 'show', label: '막대 보기' }, { id: 'obj', label: '연습용 물건' }] },
        { type: 'note', text: BARS[v.bar].note },
        { type: 'bar', id: 'thumb', label: '엄지 서보', col: 'ca', min: 0, max: Math.ceil(H.hold), step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'grip', label: '옆 서보', col: 'cb', min: G.open, max: G.max, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'tilt', label: '막대 기울기', col: 'ca', min: -15, max: 15, step: 1, fmt: (x) => `${Math.abs(Math.round(x))}°` },
        { type: 'bar', id: 'gap', label: '반대쪽 틈', col: 'cb', min: 0, max: 60, step: 1, fmt: (x) => (obj ? `${Math.round(x)} mm` : '물건 없음') },
      ];
    },
    v,
    set(id, x) {
      if (id === 'tilt' || id === 'gap') return;        // 보여 주기만 한다
      if (id === 'show') { v.show = !!x; show(); return; }
      if (id === 'thumb' || id === 'grip') {
        if (job || next) return;
        goal ||= { thumb: live.thumb, grip: live.grip };
        goal[id] = id === 'thumb' ? Math.min(H.hold, x) : Math.min(x, bar === 'lock' ? G.lockMax : G.max);
        return;
      }
      goal = null;
      if (id === 'hold') { next = closed || live.grip > G.open + 1 ? 'free' : 'hold'; return; }
      v[id] = id === 'obj' ? !!x : x;
      next = 'hold';                                    // 바꾼 다음 다시 잡아 본다. 움직이는 중이면 끝난 다음에
      if (id === 'bar') return 'rebuild';
    },
    update(step) {
      dt = step;
      let moved = false;
      if (!on) { on = true; moved = true; }
      if (!job && next) { job = jobs[next](); next = null; }
      if (job) {
        if (job.next().done) job = null;
        moved = true;
      } else if (goal) {
        const a = thumbTo(goal.thumb), b = gripTo(goal.grip);
        if (a && b) goal = null;
        closed = live.grip > G.open + 1;
        moved = true;
      }
      if (moved) Object.assign(v, live);
      return moved;
    },
    live,
    stats: () => [
      ['두 서보', `${Math.round(live.thumb)}° · ${live.grip.toFixed(1)}°`],
      ['막대', `${live.tilt.toFixed(1)}°`],
      ['틈', obj ? `${live.gap.toFixed(1)} mm` : '-'],
    ],
    busy: () => !!job || !!next || !!goal,
    exit() {
      job = next = goal = null;
      on = swap = closed = false;
      bar = 'free';
      obj = true;
      Object.assign(v, start);
      Object.assign(live, { thumb: 0, grip: G.open, tilt: g0.bar, gap: g0.gapRight });
      show();
      e.pivots.obj.position.set(...OBJ.at);
      e.reset();
    },
  };
}
