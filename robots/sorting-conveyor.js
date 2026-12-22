import { buildSortingConveyor, EXPLODE } from '../src/sorting-conveyor/assemble.js';
import { SHEETS, TRACK } from '../src/sorting-conveyor/assembly.js';
import { boxSpeed, gripStart, passTimes, result } from '../src/sorting-conveyor/linkage.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'sorting-conveyor', name: '분류 컨베이어', mods: 7 };

const T = TRACK.sort;
const A = T.aim;                                        // 겨눔 각 (°). - = 검은 길, + = 흰 길
const RPM = 80;             // 바퀴가 1분에 도는 수. 가운데 바퀴(DC 400)도 같은 빠르기로 낮춰 돌린다
const TURN_SPEED = 2 * A / 0.8;                         // 돌림판 빠르기: 한 길에서 다른 길까지 0.8초 (°/s)
const HAND_SPEED = 130;     // 손으로 상자를 미는 빠르기 (mm/s)
const LIFT = 165;           // 상자를 손으로 옮길 때 문틀을 넘는 높이 (mm)
const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const SEE = T.sensor - T.box[0] / 2;                    // 상자 앞 끝이 센서에 닿은 자리
const GRIP = gripStart(T);                              // 입구 바퀴가 상자를 무는 자리
const SPEED = boxSpeed(RPM, T), TIMES = passTimes(RPM, T);
const HOME = { W: A, B: -A };                           // 상자마다 가야 하는 길

// 실험: 입구 바퀴가 흰 상자를 문 뒤 판을 되돌리기까지 기다리는 시간 (초)
const NOTES = {
  turn: '상자가 입구 바퀴에만 물려 있어서 판과 함께 돌아요. 길이 틀어져서 가운데 바퀴에 부딪혀요.',
  jam: '상자가 입구와 출구 바퀴에 함께 물려 있어요. 이때 판을 되돌리면 상자가 비틀려서 걸려요.',
  ok: `${TIMES.done.toFixed(2)}초면 상자가 다 빠져나가서(계산값) 되돌려도 걸리지 않아요. 더 빨리 되돌리면 어떻게 될까요?`,
};
const WAITS = Object.fromEntries(T.waits.map((s) => [String(s), { label: `${s}초`, s, note: NOTES[result(s, RPM, T)] }]));
const STATES = ['준비', '상자 옮김', '상자 밀기', '흰색 확인', '길 바꿈', '내보냄', '통에 도착', '부딪힘', '걸림'];

// 상자가 가운데 출구 바퀴를 누르는 깊이 (mm). dist · deg = 상자의 자리와 방향
function press(dist, deg) {
  const r = deg * Math.PI / 180, x = T.outAt[0];
  const along = Math.abs(x * Math.cos(r) - dist) - T.box[0] / 2, side = Math.abs(x * Math.sin(r)) - T.box[1] / 2;
  return T.wheelR - Math.hypot(Math.max(0, along), Math.max(0, side));
}

export async function makeAdapter(ctx) {
  const e = await buildSortingConveyor(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.3, 0.95, 1], fit: 1.6, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '입구 왼쪽 바퀴 모터', match: /^입구 모터 왼 M1/ },
      { port: 'M2', label: '입구 오른쪽 바퀴 모터', match: /^입구 모터 오른 M2/ },
      { port: 'M3', label: '출구 왼쪽 바퀴 모터', match: /^출구 모터 왼 M3/ },
      { port: 'M4', label: '출구 오른쪽 바퀴 모터', match: /^출구 모터 오른 M4/ },
      { port: '확장', label: '출구 가운데 바퀴 모터 → 모터 확장 보드', match: /^출구 모터 가운데 확장/ },
      { port: '확장', label: '모터 확장 보드 → CPU', match: /^모터 확장 보드 \(/ },
      { port: 'OUT1', label: '길 바꾸기 서보', match: /^길 바꾸기 서보 OUT1/ },
      { port: 'IN1', label: '적외선 센서', match: /^적외선 센서 IN1/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '왼쪽 배터리케이스 → CPU 전원', match: /^왼 배터리 \(/ },
      { port: '전원', label: '오른쪽 배터리케이스 → CPU 전원', match: /^오른 배터리 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'aim', afterHolder: last('02'), focusPt: new V3(0, T.boxY, 0),
        name: '★ 돌림판 시험: 서보가 판을 검은 길에서 흰 길로 돌린다', short: '02 · ★ 돌림판 시험',
      },
      {
        id: 'wheels', afterHolder: last('03'), focusPt: new V3(0, T.boxY, -T.outAt[0]),
        name: '★ 바퀴 시험: 마주 보는 바퀴가 서로 반대로 돈다', short: '03 · ★ 바퀴 시험',
      },
      {
        id: 'box', afterHolder: last('05'), focusPt: new V3(0, T.boxY, 0),
        name: '★ 상자 시험: 검은 상자가 검은 길을 지나 통에 들어간다', short: '05 · ★ 상자 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setAim(-A); e.setWheels({ inL: 0, inR: 0, outC: 0, outL: 0, outR: 0 }); e.setBox('B', T.start, -A); }
      testing = id;
      const turn = (deg) => e.setWheels({ inL: deg, inR: -deg, outC: -deg, outL: deg, outR: -deg });
      if (id === 'aim') e.setAim(-A + 2 * A * Math.sin(Math.PI * phase) ** 2);   // 갔다가 제자리로
      if (id === 'wheels') turn(720 * phase);
      if (id === 'box') {
        const s = T.start + (T.end - T.start) * ease(phase);
        turn((s - T.start) / T.wheelR * 180 / Math.PI);
        e.setBox('B', s, -A, s >= T.end ? T.binDrop : 0);
      }
    },
  });
  // 첫 구도에 흰 길로 돌린 판까지 들어오게 하고, 아래쪽 조작 패널에 받침이 가리지 않게 구도를 올린다
  e.setAim(A);
  e.setBox('B', T.start, A);
  ad.full.union(partBounds(e.root));
  ad.full.expandByPoint(new V3(0, -90, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = sortFn(e);
  return ad;
}

// 기능 조작: 펼침 = 기다리는 시간 실험 · 상자 보내기 · 돌림판 보기 · 접힘 = 조절바
// 센서는 검은 상자와 "상자 없음"을 구별하지 못해서, 평소에는 검은 길을 겨누고 흰 바닥이 보일 때만 길을 바꾼다
function sortFn(e) {
  const first = String(T.waits[T.waits.length - 1]);
  const start = { wait: first, show: false, aim: -A, time: 0, spin: 0, state: 0 };
  const v = { ...start };
  const live = { aim: -A, time: 0, spin: 0, state: 0 };
  let on = false, job = null, next = null, dt = 0;      // job: 진행 중인 동작 · next: 끝나면 보낼 상자
  let at = { W: 'bin', B: 'plate' }, box = { W: T.end, B: T.start };   // 상자가 있는 곳과 서보 축에서 잰 거리
  let stuck = false, power = false, center = -1;        // power: 바퀴 도는 중 · center: 가운데 바퀴의 방향
  let goal = null, wheel = 0, middle = 0;               // goal: 조절바로 돌릴 판의 각 · wheel, middle: 바퀴가 돈 각 (°)

  const say = (name) => { live.state = STATES.indexOf(name); };
  const put = (k, dist, deg, lift = 0) => { box[k] = dist; e.setBox(k, dist, deg, lift); };
  const onPlate = () => ['W', 'B'].find((k) => at[k] === 'plate');
  function aimTo(deg) {
    live.aim = e.setAim(deg);
    const k = onPlate();
    if (k) put(k, box[k], live.aim);                    // 판 위의 상자는 함께 돈다
  }
  // target 쪽으로 한 걸음. 다 왔으면 target
  const toward = (now, target, speed) => now + Math.sign(target - now) * Math.min(Math.abs(target - now), speed * dt);

  function* rest(sec) { for (let t = 0; t < sec; t += dt) yield; }
  function* turn(deg) { while (live.aim !== deg) { aimTo(toward(live.aim, deg, TURN_SPEED)); yield; } }
  function* slide(k, dist, speed) { while (box[k] !== dist) { put(k, toward(box[k], dist, speed), live.aim); yield; } }
  // 손으로 들어 통에서 판으로, 판에서 통으로 옮긴다. 간판을 피해 바깥쪽으로 돌아간다
  function* carry(k, to) {
    const g = e.pivots[`box${k}`], pose = () => ({ p: g.position.clone(), r: g.rotation.y });
    const from = pose();
    at[k] = to;
    const end = to === 'bin' ? [T.end, HOME[k], T.binDrop] : [T.start, -A, 0];
    put(k, ...end);
    const last = pose();
    for (let t = 0; t < 1; t += dt / 1.6) {
      const q = ease((t - 0.2) / 0.6), up = LIFT * (ease(t / 0.25) - ease((t - 0.75) / 0.25));
      g.position.lerpVectors(from.p, last.p, q);
      g.position.x += Math.sign(HOME[k]) * 4 * q * (1 - q) * (k === 'B' ? 90 : 20);
      g.position.y += up;
      g.rotation.y = from.r + (last.r - from.r) * q;
      yield;
    }
    put(k, ...end);
  }

  function* send(k) {
    const other = k === 'W' ? 'B' : 'W', wait = WAITS[v.wait].s;
    live.time = 0;
    say('상자 옮김');
    if (stuck) {                                        // 걸린 상자는 판을 바로 돌려 뒤로 빼낸다
      yield* turn(A);
      yield* slide('W', T.start, HAND_SPEED * 2);
      stuck = false;
    }
    if (at[other] === 'plate') yield* carry(other, 'bin');
    yield* turn(-A);
    if (at[k] === 'bin') yield* carry(k, 'plate');
    say('상자 밀기');
    center = -1;
    power = true;
    yield* slide(k, SEE, HAND_SPEED);
    if (k === 'W') {
      power = false;
      say('흰색 확인');
      yield* rest(0.5);
      say('길 바꿈');
      yield* turn(A);
      center = 1;
      power = true;
    }
    say('상자 밀기');
    yield* slide(k, GRIP, HAND_SPEED);
    say('내보냄');
    const back = k === 'W' ? wait : Infinity, end = result(back, RPM, T);
    for (;;) {
      live.time += dt;
      if (live.time >= TIMES.free) at[k] = 'path';      // 입구를 빠져나가면 판이 돌아도 따라 돌지 않는다
      box[k] = Math.min(T.end, box[k] + SPEED * dt);
      if (at[k] === 'path') e.setBox(k, box[k], HOME[k]);
      if (live.time >= back) {
        if (end === 'jam') break;
        aimTo(toward(live.aim, -A, TURN_SPEED));
      } else aimTo(live.aim);
      if (end === 'turn' && press(box[k], live.aim) > 1.3) break;
      if (box[k] === T.end && (k === 'B' || live.aim === -A)) break;
      yield;
    }
    if (end === 'jam') {                                // 상자가 비틀리기 시작하면 서보와 모터를 바로 멈춘다
      const s = box[k];
      for (let t = 0; t < 1; t += dt * 6) { live.aim = e.setAim(A - 4 * ease(t)); e.setBox(k, s, A - 2 * ease(t)); yield; }
    }
    power = false;
    stuck = end !== 'ok';
    if (!stuck) { at[k] = 'bin'; put(k, T.end, HOME[k], T.binDrop); }
    say(stuck ? (end === 'jam' ? '걸림' : '부딪힘') : '통에 도착');
  }

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'wait', label: '상자를 문 뒤 판을 되돌리는 때', wide: true, options: Object.entries(WAITS).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'W', label: '흰 상자 보내기', hot: true }, { id: 'B', label: '검은 상자 보내기' }] },
        { type: 'toggles', items: [{ id: 'show', label: '돌림판 보기' }] },
        { type: 'note', text: WAITS[v.wait].note },
        { type: 'bar', id: 'aim', label: '돌림판', col: 'ca', min: -A, max: A, step: 1, fmt: (x) => `${x < 0 ? '검은' : '흰'} 길 ${Math.abs(Math.round(x))}°` },
        { type: 'bar', id: 'time', label: '문 뒤 시간', col: 'cb', min: 0, max: 2, step: 0.1, fmt: (x) => `${x.toFixed(1)}초` },
        { type: 'bar', id: 'spin', label: '바퀴', col: 'ca', min: 0, max: RPM, step: 1, fmt: (x) => `1분 ${Math.round(x)}번` },
        { type: 'bar', id: 'state', label: '상태', col: 'cb', min: 0, max: STATES.length - 1, step: 1, fmt: (x) => STATES[Math.round(x)] },
      ];
    },
    v,
    set(id, x) {
      if (id === 'show') { v.show = !!x; setHighlight(e.pivots.aim, v.show); return; }
      if (id === 'W' || id === 'B') { next = id; goal = null; return; }   // 보내는 중이면 끝난 다음에 보낸다
      if (id === 'wait') { v.wait = x; next = 'W'; goal = null; return 'rebuild'; }
      if (id === 'aim' && !job && !next && !stuck) goal = x;
    },
    update(step) {
      dt = step;
      let moved = false;
      if (!on) { on = true; moved = true; }
      if (!job && next) { job = send(next); next = null; }
      if (job) {
        if (job.next().done) job = null;
        moved = true;
      } else if (goal !== null) {
        aimTo(toward(live.aim, goal, TURN_SPEED));
        if (live.aim === goal) goal = null;
        moved = true;
      }
      const rpm = power ? RPM : 0;
      if (live.spin !== rpm) live.spin = toward(live.spin, rpm, RPM * 5);
      if (live.spin > 0) {
        const d = live.spin * 6 * dt;                   // 1분에 1번 = 1초에 6°
        wheel = (wheel + d) % 360;
        middle = (middle + center * d) % 360;
        e.setWheels({ inL: wheel, inR: -wheel, outL: wheel, outR: -wheel, outC: middle });
        moved = true;
      }
      if (moved) Object.assign(v, live);
      return moved;
    },
    live,
    stats: () => [
      ['돌림판', `${Math.round(live.aim)}°`],
      ['상태', STATES[live.state]],
      ['상자', `흰 ${Math.round(box.W)} · 검은 ${Math.round(box.B)} mm`],
    ],
    busy: () => !!job || !!next || goal !== null || live.spin > 0,
    exit() {
      job = next = goal = null;
      stuck = power = on = false;
      wheel = middle = 0;
      center = -1;
      at = { W: 'bin', B: 'plate' };
      box = { W: T.end, B: T.start };
      Object.assign(v, start);
      Object.assign(live, { aim: -A, time: 0, spin: 0, state: 0 });
      setHighlight(e.pivots.aim, false);
      e.reset();
    },
  };
}
