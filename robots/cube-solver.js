import { buildCubeSolver, EXPLODE } from '../src/cube-solver/assemble.js';
import { SHEETS } from '../src/cube-solver/assembly.js';
import { invert, isSolved, plan, PLAY, reading, run, scramble } from '../src/cube-solver/cube.js';
import { CUBE, FLIP, LIFT, PARK, PUSH, SCAN, TRAY, WALL } from '../src/cube-solver/linkage.js';
import { detailAdapter, ease, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'cube-solver', name: '큐브 맞추는 로봇', mods: 8 };

const DEG = Math.PI / 180;
const FIRST = "R U2 F' L D' B";     // 사람이 처음에 섞어서 올려놓은 차례
const SHUFFLE = 5;          // "섞기"를 한 번 누르면 돌리는 수
const FIX_TIME = 0.5;       // 덜 돌아간 층을 바로잡는 시간 (초)
const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ALL_RATE = 0.07;      // 마지막 "큐브" 시험은 차례가 많아 더 천천히

// 동작 하나에 걸리는 시간 (초). from = 접시가 있던 각
const TIME = {
  load: () => 5,
  flip: () => 1.7,
  scan: () => 1.1,
  wall: () => 0.5,
  tray: (g, from) => 0.4 + Math.abs(g.to - from) / 180,
  layer: (g, from) => 0.5 + Math.abs(g.to - from) / 150,
};
const WORK = { load: '넣기', flip: '넘기기', scan: '색 읽기', wall: '벽', tray: '접시', layer: '돌리기' };

// 넘기기에서 큐브가 제 무게로 넘어지는 순간: 기운 각이 한 번에 63°에서 82°로 바뀌므로, 그 사이를 짧게 이어 준다
const FALL_TIME = 0.06;     // 넘어지는 데 걸리는 시간 (넘기기 하나 = 1)
const FALL_AT = (() => {
  const q = run([{ k: 'flip' }]);
  for (let u = 0, a = 0; u < 0.6; u += 0.0005) { const b = q.at(u).cube.a; if (b - a > 10) return u - 0.0005; a = b; }
  return 1;
})();
function show(e, r, t) {
  e.setRun(r, t);
  const i = Math.floor(t), k = (t - i - FALL_AT) / FALL_TIME;
  if (r.steps[i]?.k !== 'flip' || k <= 0 || k >= 1) return;
  const a = r.at(i + FALL_AT - 0.0005).cube, b = r.at(i + FALL_AT + FALL_TIME).cube, s = ease(k), c = a.a + (b.a - a.a) * s;
  const half = CUBE / 2 * (Math.cos(c * DEG) + Math.sin(c * DEG));      // 아래 모서리는 접시 바닥에 닿아 있다
  e.setCube({ ...a, x: a.x + (b.x - a.x) * s, y: half, a: c });
}

// 면 돌리기 차례를 짧게: 같은 면은 합치고, 되돌린 것은 지운다. 마주 보는 면은 순서를 바꿔도 같다
const ACROSS = { U: 'D', D: 'U', F: 'B', B: 'F', L: 'R', R: 'L' };
const count = (m) => (m.endsWith('2') ? 2 : m.endsWith("'") ? 3 : 1);
function shorten(moves) {
  const out = [];
  for (const m of moves) {
    let i = out.length - 1;
    if (i >= 0 && out[i][0] === ACROSS[m[0]] && out[i - 1]?.[0] === m[0]) i--;
    if (i < 0 || out[i][0] !== m[0]) { out.push(m); continue; }
    const n = (count(out[i]) + count(m)) % 4;
    if (n) out[i] = m[0] + ['', '', '2', "'"][n]; else out.splice(i, 1);
  }
  return out;
}
/** 처음 큐브: 사람이 손으로 섞은 상태 (면은 가운데 조각을 따라간다) */
const mixed = () => plan(FIRST).state;
/** 지금 바닥에 있는 면의 이름 */
const HOME = { '0,1,0': 'U', '0,-1,0': 'D', '0,0,-1': 'F', '0,0,1': 'B', '1,0,0': 'L', '-1,0,0': 'R' };
const bottom = (s) => HOME[String(s.find((c) => String(c.p) === '0,-1,0').home)];

export async function makeAdapter(ctx) {
  const e = await buildCubeSolver(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();
  const last = (k) => e.order[k][e.order[k].length - 1];
  const push = run([{ k: 'load' }], { loaded: false });
  const demo = run([{ k: 'load' }, { k: 'flip' }, { k: 'wall', to: 1 }, { k: 'layer', to: 90 }, { k: 'wall', to: 0 }, { k: 'flip' }], { loaded: false });
  let testing = null, apart = 0;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.75, 0.75, -1], fit: 1.72, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '앞 벽 모터', match: /^앞 벽 모터 M1/ },
      { port: 'M2', label: '뒤 벽 모터', match: /^뒤 벽 모터 M2/ },
      { port: 'M3', label: '색 센서 팔 모터', match: /^색 센서 모터 M3/ },
      { port: 'M4', label: '밀대 모터', match: /^밀대 모터 M4/ },
      { port: 'OUT1', label: '접시 서보', match: /^접시 서보 1 OUT1/ },
      { port: 'OUT2', label: '넘기는 팔 서보', match: /^넘기기 서보 2 OUT2/ },
      { port: 'IN1', label: '접촉 센서 (큐브를 올렸는지)', match: /^접촉 센서 IN1/ },
      { port: 'IN2', label: '색 센서 (스티커의 색)', match: /^색 센서 IN2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '배터리케이스 1 → CPU 전원', match: /^배터리 1 \(/ },
      { port: '전원', label: '배터리케이스 2 → CPU 전원', match: /^배터리 2 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'tray', afterHolder: last('02'), focusPt: new V3(0, LIFT, 0),
        name: '★ 접시 시험: 서보 1이 접시를 양쪽으로 90°씩 돌린다', short: '02 · ★ 접시 시험',
      },
      {
        id: 'flip', afterHolder: last('03'), focusPt: new V3(40, LIFT, 0),
        name: '★ 넘기기 시험: 서보 2가 팔을 들어 올렸다가 내린다', short: '03 · ★ 넘기기 시험',
      },
      {
        id: 'wall', afterHolder: last('04'), focusPt: new V3(0, LIFT + WALL.low, 0),
        name: '★ 옆 벽 시험: 두 모터가 양쪽 벽을 함께 닫았다가 연다', short: '04 · ★ 옆 벽 시험',
      },
      {
        id: 'scan', afterHolder: last('05'), focusPt: new V3(SCAN.P[1], LIFT + SCAN.eye, 40),
        name: '★ 색 센서 시험: 모터가 센서 팔을 접시 위로 한 번 갔다 오게 한다', short: '05 · ★ 색 센서 시험',
      },
      {
        id: 'push', afterHolder: last('06'), focusPt: new V3(PUSH.P[0], LIFT, 0),
        name: '★ 밀대 시험: 색 센서가 비킨 다음 밀대가 앞으로 갔다 온다', short: '06 · ★ 밀대 시험',
      },
      {
        id: 'all', afterHolder: last('08'), focusPt: new V3(-20, LIFT + 10, 0),
        name: '★ 큐브 시험: 큐브를 넣고, 넘기고, 아래층을 돌린다', short: '08 · ★ 큐브 시험',
      },
    ],
    // 큐브는 부품이 아니므로 조립하는 동안과 분해 보기에서는 감춘다 (규칙 10.9.6)
    onPose(T) { e.cube.visible = apart < 0.001 && T >= ad.N - 1; },
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      testing = id;
      const swing = Math.sin(Math.PI * phase) ** 2;     // 갔다가 제자리로
      show(e, id === 'push' ? push : demo, id === 'push' ? phase : id === 'all' ? phase * demo.length : 0);
      if (id === 'tray') e.setTray(TRAY.max * Math.sin(2 * Math.PI * phase));
      if (id === 'flip') e.setFlip(FLIP.rest + (FLIP.end - FLIP.rest) * swing);
      if (id === 'wall') e.setWall(swing);
      if (id === 'scan') e.setScan(PARK.front + 360 * phase);
    },
  });
  const { rate, getManual, setExplode } = ad;
  ad.setExplode = (x) => { apart = x; setExplode(x); };
  ad.full.expandByPoint(new V3(0, -90, 0));             // 아래쪽 조작 패널에 받침이 가리지 않게 구도를 올린다
  Object.defineProperty(ad, 'rate', { get: () => (testing === 'all' ? ALL_RATE : testing ? TEST_RATE : rate) });
  let manual = null;
  ad.getManual = () => {
    testing = null;
    e.reset();
    if (!manual) {
      manual = getManual();
      const { pose } = manual;
      manual.pose = (...a) => { e.cube.visible = false; return pose.apply(manual, a); };      // 쪽은 볼 때마다 그리므로 그때마다 큐브를 감춘다
    }
    return manual;
  };
  ad.fn = cubeFn(e);
  return ad;
}

// 기능 조작: 펼침 = 섞기 · 맞추기 · 넘기기 · 돌리기 · 색 읽기 · 돌리기 실험, 접힘 = 조절바
function cubeFn(e) {
  const zero = { rate: 1, go: 0, tray: 0, flip: 0 };
  const v = { ...zero, turn: 'over' };
  const live = { ...zero };
  // 일감: from 시작할 때의 상태, steps 로봇의 동작들 (layer에는 돌리는 면의 이름 mv), r = run(steps), t = 지금까지 한 동작의 수
  const START = { state: mixed(), tray: 0, loaded: false, moves: FIRST.split(' ') };
  let from = START, steps = [], opt = {}, r = run([], from), t = 0;
  let fix = 0;                                          // 덜 돌아간 층을 바로잡는 중이면 남은 시간
  let next = null;                                      // 하던 동작을 마치면 시작할 일
  let on = false;

  const over = { over: {}, none: { over: 0 }, open: { hold: false } };       // 실험: 6° 더 돌림 · 딱 90°만 · 벽을 안 닫음
  const work = (list, o = opt) => run(list, { ...from, ...o });
  // 동작 n개를 마쳤을 때까지 돌린 면. 벽을 안 닫으면 큐브가 통째로 돌아 어느 면도 안 돌아간다
  const turned = (n) => shorten([...from.moves, ...(opt.hold === false ? [] : steps.slice(0, n).filter((g) => g.mv).map((g) => g.mv))]);
  // 면 돌리기 차례 → 로봇의 동작. layer마다 어느 면인지 적어 둔다
  function turns(moves, state, tray) {
    const out = [];
    for (const mv of moves) {
      const q = plan(mv, state, tray);
      out.push(...q.steps.map((g) => (g.k === 'layer' ? { ...g, mv } : g)));
      ({ state, tray } = q);
    }
    return out;
  }
  // 하던 일을 지금 동작까지만 하고 마무리한다: 벽을 열고, 센서를 비키고, 비스듬한 접시를 바로 놓는다
  function settle() {
    if (t < steps.length) {
      const n = Math.ceil(t - 1e-9), s = r.states[n];
      steps = steps.slice(0, n);
      if (s.wall) steps.push({ k: 'wall', to: 0 });
      if (s.scan !== PARK.front) steps.push({ k: 'scan' });
      if (s.yaw) steps.push({ k: 'tray', to: s.tray - s.yaw });
      r = work(steps);
    }
  }
  // 새 일을 이어 붙인다. make(상태, 접시 각, 돌린 면들) → 동작들
  function add(make, o = {}) {
    settle();
    next = null;
    if (t < steps.length && JSON.stringify(o) !== JSON.stringify(opt)) { next = () => add(make, o); return; }      // 돌리는 방법이 바뀌면 하던 동작을 마친 다음에
    if (t >= steps.length) {                            // 앞의 일이 끝났으면 여기서 새로 시작
      if (r.end.layer) fix = FIX_TIME;
      from = { state: r.end.s, tray: r.end.tray, loaded: r.end.loaded, moves: turned(steps.length), layer: r.end.layer };
      steps = [];
      opt = o;
      r = work(steps);
      t = 0;
    }
    if (!r.end.loaded) steps = [...steps, { k: 'load' }];
    const end = work(steps).end;
    steps = [...steps, ...make(end.s, end.tray, turned(steps.length))];
    r = work(steps);
  }
  const turnOnce = () => add((s, tray) => turns([bottom(s)], s, tray), over[v.turn]);

  function place() {
    e.cube.visible = true;
    show(e, r, t);
    if (fix > 0) e.setCube({ ...r.at(t).cube, layer: from.layer * (fix / FIX_TIME) });
    const now = e.get();
    live.go = steps.length ? (100 * t) / steps.length : 0;
    live.tray = now.tray;
    live.flip = now.flip - FLIP.rest;
    for (const k of Object.keys(live)) v[k] = live[k];
  }
  const doing = () => (t < steps.length ? WORK[steps[Math.floor(t)].k] : '쉼');

  return {
    title: '',
    get items() {
      return [
        { type: 'actions', items: [{ id: 'mix', label: '섞기' }, { id: 'solve', label: '맞추기', hot: true }, { id: 'stop', label: '멈춤' }] },
        { type: 'actions', items: [{ id: 'flipOne', label: '넘기기' }, { id: 'turnOne', label: '돌리기' }, { id: 'read', label: '색 읽기' }] },
        { type: 'seg', id: 'turn', label: `돌리기 실험 (${{ over: '아래층이 딱 맞게 돎', none: `아래층이 ${PLAY.toFixed(1)}° 덜 돎`, open: '큐브가 통째로 돎' }[v.turn]})`, wide: true, options: [['over', `${TRAY.over}° 더`], ['none', '90°만'], ['open', '벽 열고']] },
        { type: 'bar', id: 'rate', label: '빠르기', col: 'ca', min: 0.5, max: 4, step: 0.5, fmt: (x) => `${(Math.round(x * 2) / 2).toFixed(1)}배` },
        { type: 'bar', id: 'go', label: '진행', col: 'cb', min: 0, max: 100, step: 1, fmt: (x) => `${Math.round(x)}%` },
        { type: 'bar', id: 'tray', label: '접시', col: 'ca', min: -TRAY.max - TRAY.over, max: TRAY.max + TRAY.over, step: 1, fmt: (x) => `${Math.round(x) || 0}°` },
        { type: 'bar', id: 'flip', label: '넘기는 팔', col: 'cb', min: 0, max: FLIP.end - FLIP.rest, step: 1, fmt: (x) => `${Math.round(x)}°` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'tray' || id === 'flip') return;       // 보여 주기만 한다
      if (id === 'rate') { live.rate = x; return; }
      if (id === 'go') { t = (x / 100) * steps.length; on = false; return; }      // 끌어서 앞뒤로 본다. 놓으면 거기서 이어 간다
      if (id === 'turn') { v.turn = x; turnOnce(); return 'rebuild'; }
      if (id === 'turnOne') turnOnce();
      else if (id === 'stop') { next = null; settle(); }
      else {
        v.turn = 'over';                                // 실험은 "돌리기"에만 쓴다
        if (id === 'flipOne') add(() => [{ k: 'flip' }]);
        if (id === 'read') add(() => reading());
        if (id === 'mix') add((s, tray) => turns(scramble(SHUFFLE).split(' '), s, tray));
        if (id === 'solve') {
          add((s, tray, moves) => {
            const mix = moves.length ? [] : scramble(SHUFFLE).split(' ');      // 이미 다 맞춘 큐브면 섞은 다음에 맞춘다
            return turns([...mix, ...invert([...moves, ...mix].join(' ')).split(' ')], s, tray);
          });
        }
      }
      return 'rebuild';
    },
    update(dt) {
      let moved = !on;
      on = true;
      if (fix > 0) {
        fix = Math.max(0, fix - dt);
        moved = true;
      } else if (t < steps.length) {
        let left = dt * live.rate;
        while (left > 0 && t < steps.length) {
          const i = Math.floor(t + 1e-9);
          if (i >= steps.length) { t = i; break; }
          const need = TIME[steps[i].k](steps[i], r.states[i].tray), rest = (i + 1 - t) * need;
          if (left < rest) { t += left / need; left = 0; } else { t = i + 1; left -= rest; }
        }
        moved = true;
      } else if (next) {
        next();
        moved = true;
      }
      if (moved) place();
      return moved;
    },
    live,
    stats: () => [
      ['동작', `${Math.floor(t)} / ${steps.length} ${doing()}`],
      ['큐브', isSolved(r.states[Math.min(steps.length, Math.floor(t + 1e-9))].s) ? '맞춤' : '섞임'],
      ['돌린 면', turned(Math.floor(t + 1e-9)).join(' ') || '없음'],
    ],
    busy: () => fix > 0 || !!next || t < steps.length,
    exit() {
      Object.assign(v, zero, { turn: 'over' });
      Object.assign(live, zero);
      from = START;
      steps = [];
      opt = {};
      r = run([], from);
      t = fix = 0;
      next = null;
      on = false;
      e.reset();
    },
  };
}
