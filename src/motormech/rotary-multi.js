import * as THREE from 'three';
import { DEG, createRig, partsBox, swing, swingSign } from './rotary-lib.js';
import { face, sweepBox } from './rotary.js';

// 모터 3 ~ 6개짜리 회전 전달 모형. 인터페이스와 만드는 방법은 rotary.js와 같다 (mods는 ROTARY_PART_IDS).
// 모터는 모두 모터프레임 2개에 붙인다. 높여야 할 때는 모터프레임 밑에 서포트를 쌓는다 (edgeMotor의 lift).
// 모든 움직임은 t(도)의 함수이고 1440° 안에서 되풀이된다.

const X = [1, 0, 0], Yv = [0, 1, 0], Z = [0, 0, 1];
const neg = (v) => v.map((x) => -x);
// 박자마다의 상자를 만들 때 한 번만 잰다 (색을 켜면 부품이 합쳐져 다시 잴 수 없다)
const remember = (plays, box) => { const m = new Map(plays.map((p) => [p, box(p)])); return (p) => m.get(p).clone(); };

// ── T1 굴림 컨베이어: 바퀴 셋 위로 긴 판을 넘긴다 ──
// 모터를 앞 · 뒤에서 번갈아 안쪽으로 향하게 해 바퀴 셋이 가운데 한 줄에 놓인다 (앞뒤 4 mm 어긋남 < 타이어 폭 8.5 mm)
export const ROLLER = { r: 25, xs: [-60, 0, 60], zs: [4, -4, 4], lift: [7], amp: 72, board: 158 };
const ROLL_PLAYS = [{ id: 'run', name: '밀고 당기기', rate: [1, 1, 1], phase: [0, 0, 0] }];

function buildRollers(mods, opts) {
  const R = createRig(mods, opts);
  const { r, xs, zs, lift, amp, board: len } = ROLLER;
  const T = R.bench(10), ay = T + lift[0] + 19, half = len / 2;
  const spots = [{ out: neg(Z), mid: -50 }, { out: Z, mid: 10 }, { out: neg(Z), mid: 50, flip: true }];
  const motors = spots.map((s) => R.edgeMotor(T, { ...s, face: -21, lift }));
  const wheels = xs.map((x, i) => {
    const c = [x, ay, zs[i]], g = R.rigid(R.pivot(c)), out = spots[i].out;
    R.wheel(g, 'wheel-50-set', `바퀴 ${i + 1} Ø50`, c, out);
    R.bolt(g, 'bolt-m26x10', '바퀴 가운데 볼트', [x, ay, zs[i] + 7 * out[2]], out);
    return g;
  });
  const board = R.pivot([0, ay + r, 0]);
  R.put(board, 'frame-m16-pcb', '옮기는 판 (중16 PCB)', [0, ay + r, 0]);

  wheels.forEach((w) => R.paint(w, 'spin'));
  R.paint(board, 'slide', () => false);
  R.paintStatics();

  const arcs = xs.map((x) => R.spinArrow('spin', [x, ay, 56], Z, 19));
  const holds = xs.map(() => R.moveArrow('push'));   // 지금 판을 받치고 있는 바퀴
  const go = R.moveArrow('slide');
  xs.forEach((x) => R.number(1, 'spin', [x, ay - 4, 62]));
  const two = R.number(2, 'slide', [0, 0, 0]), three = R.number(3, 'push', [0, 0, 0]);

  function apply(play, t, dir) {
    const phi = swing(t, amp) * DEG, sign = swingSign(t, amp) * dir, s = r * phi;
    board.position.x = s;
    wheels.forEach((w, i) => {
      w.rotation.z = -phi;
      R.hubSpin(motors[i]).rotation.y = -phi * spots[i].out[2];
      arcs[i].set(-sign);
      holds[i].set([xs[i], ay + 2, 13], Yv, Math.abs(xs[i] - s) <= half ? 0.4 : 0);
    });
    go.set([s + sign * (half + 6), ay + r + 4, 0], [sign, 0, 0], 1);
    two.position.set(s, ay + r + 12, 0);
    three.position.set(xs[1] + 9, ay + 8, 16);
  }
  const box = remember(ROLL_PLAYS, sweepBox(R, apply, [0, amp, 3 * amp]));
  const api = face(R, ROLL_PLAYS, apply, box, [0.42, 0.5, 1]);
  const travel = r * amp * DEG;
  // 무게중심에서 받치는 바퀴까지의 가장 작은 거리: 판 끝이 먼 바퀴를 막 벗어날 때 (half − 60)
  api.info = { travel, supportMargin: Math.min(half - xs[2], xs[2] - travel), board: len };
  return api;
}

// ── 바퀴로 다니는 차 (T2 ~ T4): 왼 · 오른 빠르기 비 lr = [왼, 오른], 왼 = +X (앞 = +Z를 보고) ──
const REF = 25;   // 바탕 각 f → 왼 · 오른 비 1인 쪽이 땅에서 25·f 만큼 간다
export function skidPose([kl, kr], half, f) {
  const v = (REF * (kl + kr)) / 2, w = (REF * (kr - kl)) / (2 * half), h = w * f;
  return w ? { x: (v / w) * (1 - Math.cos(h)), z: (v / w) * Math.sin(h), h } : { x: 0, z: v * f, h: 0 };
}
// 바퀴 각 = 땅에서 앞으로 지나는 빠르기 (v − ω·x) ÷ 바퀴 반지름
export function wheelRate([kl, kr], half, x, r) {
  const v = (REF * (kl + kr)) / 2, w = (REF * (kr - kl)) / (2 * half);
  return (v - w * x) / r;
}
export const FOUR = { half: 76, wheels: [1, -1].flatMap((side) => [30, -50].map((mid) => ({ side, mid, x: side * 76, z: mid + 10, r: 25 }))) };
export const SIX = {
  half: 56,
  wheels: [1, -1].flatMap((side) => [70, -10, -90].map((mid) => {
    const big = mid === -10, r = big ? 40 : 25;
    return { side, mid, big, x: side * (14 + (big ? 50.5 : 42)), z: mid + 10, r };
  })),
};
const carPlay = (layout, id, name, lr, amp, extra = []) => ({
  id, name, lr, amp,
  rate: [...layout.wheels.map((w) => wheelRate(lr, layout.half, w.x, w.r)), ...extra],
  phase: [...layout.wheels, ...extra].map(() => 0),
});
const FOUR_PLAYS = [
  carPlay(FOUR, 'go', '곧게', [1, 1], 90),
  carPlay(FOUR, 'wide', '크게 돌기', [0.25, 1], 180),
  carPlay(FOUR, 'spin', '제자리', [-1, 1], 360),
];
const SWEEP_PLAYS = [carPlay(FOUR, 'drive', '달리며 쓸기', [1, 1], 90, [1]), carPlay(FOUR, 'stay', '서서 쓸기', [0, 0], 90, [1])];
const SIX_PLAYS = [carPlay(SIX, 'go', '곧게', [1, 1], 90), carPlay(SIX, 'spin', '제자리', [-1, 1], 360)];

function newCar(mods, opts) {
  const R = createRig(mods, opts);
  const car = R.pivot([0, 0, 0]), body = R.rigid(R.pivot([0, 0, 0], car));
  return { R, car, body };
}
// 앞이 어느 쪽인지 보이는 막대 (소8)
function bumper(R, body, T, z) {
  const bar = R.put(body, 'frame-s8-pcb', '앞 막대 (소8)', [0, T, z]);
  for (const x of [-35, 35]) {
    R.bolt(body, 'bolt-m3x6', '앞 막대 볼트', [x, T + 1.6, z]);
    R.nut(body, '앞 막대 너트', [x, T - 4, z]);
  }
  R.paint(bar, 'push', () => false);
}
// 바퀴 + 가운데 볼트 (모터 축)
function driveWheel(R, body, w, motor) {
  const c = [w.x, w.r, w.z], g = R.rigid(R.pivot(c, body)), out = [w.side, 0, 0], big = w.r === 40;
  R.wheel(g, big ? 'wheel-80-buggy-set' : 'wheel-50-set', `${w.side > 0 ? '왼' : '오른'} 바퀴 Ø${w.r * 2}`, c, out);
  R.bolt(g, 'bolt-m26x10', '바퀴 가운데 볼트', [w.x + w.side * (big ? 10 : 7), w.r, w.z], out);
  return { ...w, g, motor };
}
// 차체 색: 판은 옅게, 모터프레임 · 서포트는 회색, 모터 · 바퀴 타이어는 그대로
function paintCar(R, body, wheels) {
  for (const h of body.children) {
    const id = h.userData.id;
    if (!id || id.startsWith('dc-motor') || h.userData.done) continue;
    if (id === 'frame-big-main' || id === 'frame-main-pcb') R.paint(h, 'ghost', () => false);
    else if (id === 'motor-frame-3x3' || id === 'support-spacer' || id === 'frame-option-pcb') R.paint(h, 'post', () => false);
  }
  wheels.forEach((w) => R.paint(w.g, 'spin'));
}

// 움직임 · 화살표 · 번호 · 카메라. broom = { group, motor, at } (있으면 눕혀 돈다)
function driveCar({ R, car }, wheels, { half, plays, camera, broom, frontZ }) {
  const arcs = wheels.map((w) => R.spinArrow('spin', [0, 0, 0], X, w.r + 6));
  const turn = R.spinArrow('swing', [0, 0, 0], Yv, 30), go = R.moveArrow('push');
  const ones = wheels.map(() => R.number(1, 'spin', [0, 0, 0]));
  const two = R.number(2, broom ? 'swing' : 'push', [0, 0, 0]), three = R.number(3, broom ? 'slide' : 'swing', [0, 0, 0]);
  const sweep = broom && R.spinArrow('swing', [0, 0, 0], Yv, 31);
  const q0 = arcs.map((a) => a.group.quaternion.clone()), qt = turn.group.quaternion.clone(), qs = sweep?.group.quaternion.clone();
  const Ry = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);
  const kMax = Math.max(...plays.flatMap((p) => p.rate.slice(0, wheels.length).map(Math.abs)));
  // 부품 상자는 처음 자세(차 기준)에서 한 번 잰다
  const local = partsBox(R.holders).expandByScalar(8);
  local.min.x -= 6;
  local.max.x += 6;

  let P = { x: 0, z: 0, h: 0 };
  const toW = (lx, y, lz) => [P.x + lx * Math.cos(P.h) + lz * Math.sin(P.h), y, P.z - lx * Math.sin(P.h) + lz * Math.cos(P.h)];
  const place = (f, play) => {
    P = skidPose(play.lr, half, f);
    car.position.set(P.x, 0, P.z);
    car.rotation.y = P.h;
  };

  function apply(play, t, dir) {
    const f = swing(t, play.amp) * DEG, sign = swingSign(t, play.amp) * dir;
    place(f, play);
    Ry.setFromAxisAngle(up, P.h);
    wheels.forEach((w, i) => {
      const k = play.rate[i];
      w.g.rotation.x = k * f;
      R.hubSpin(w.motor).rotation.y = w.side * k * f;
      arcs[i].group.position.set(...toW(w.x + w.side * 12, w.r, w.z));
      arcs[i].group.quaternion.copy(Ry).multiply(q0[i]);
      arcs[i].set((k * sign) / kMax);
      ones[i].position.set(...toW(w.x + w.side * 4, w.r * 2 + 14, w.z));
    });
    const [kl, kr] = play.lr, v = ((kl + kr) / 2) * sign;
    turn.group.position.set(...toW(0, 58, 0));
    turn.group.quaternion.copy(Ry).multiply(qt);
    turn.set(((kr - kl) / 2) * sign);
    go.set(toW(0, 40, v < 0 ? -34 : 34), [Math.sin(P.h) * Math.sign(v), 0, Math.cos(P.h) * Math.sign(v)], Math.abs(v));
    if (broom) {
      const th = t * DEG, k = play.rate[wheels.length];
      broom.group.rotation.y = k * th;
      R.hubSpin(broom.motor).rotation.y = -k * th;   // 이 모터는 축이 아래를 본다
      sweep.group.position.set(...toW(0, broom.at[1] + 6, broom.at[2]));
      sweep.group.quaternion.copy(Ry).multiply(qs);
      sweep.set(k * dir);
      two.position.set(...toW(0, 68, broom.at[2]));
      three.position.set(...toW(36, 14, broom.at[2]));
    } else {
      two.position.set(...toW(0, 52, v < 0 ? -34 : 34));
      three.position.set(...toW(-30, 62, 0));
    }
  }
  const box = (play) => {
    const b = new THREE.Box3();
    for (let i = 0; i < 16; i++) {
      place(swing((play.amp * i) / 4, play.amp) * DEG, play);
      car.updateMatrix();
      b.union(local.clone().applyMatrix4(car.matrix));
    }
    return b;
  };
  // 앞 막대가 지나가는 길
  const onPlay = (play) => {
    const pts = [];
    for (let i = -40; i <= 40; i++) {
      place((play.amp * DEG * i) / 40, play);
      pts.push(toW(0, 2, frontZ));
    }
    R.path('push', pts);
  };
  return face(R, plays, apply, box, camera, onPlay);
}

// ── T2 네 바퀴 굴림차 ──
function chassisFour(R, body) {
  const T = 6;
  R.put(body, 'frame-big-main', '차체 (빅 메인)', [0, T - 1.6, 0], { x: Z });
  const wheels = FOUR.wheels.map((w) => driveWheel(R, body, w, R.edgeMotor(T, { out: [w.side, 0, 0], face: 59, mid: w.mid, parent: body })));
  bumper(R, body, T, 75);
  return { T, wheels };
}
function buildFour(mods, opts) {
  const base = newCar(mods, opts), { R, body } = base;
  const { wheels } = chassisFour(R, body);
  paintCar(R, body, wheels);
  const api = driveCar(base, wheels, { half: FOUR.half, plays: FOUR_PLAYS, camera: [0.35, 1, 0.9], frontZ: 75 });
  api.info = { track: 2 * FOUR.half, wheelbase: 80 };
  return api;
}

// ── T3 청소차: 네 바퀴 + 앞에 눕혀 도는 빗자루 ──
export const BROOM = { arm: 56, post: 25, z: 100, shaft: 110, bar: 48 };
function buildSweeper(mods, opts) {
  const base = newCar(mods, opts), { R, body } = base;
  const { T, wheels } = chassisFour(R, body);
  const A = BROOM.arm, y0 = A - BROOM.post + 21.6, face0 = y0 - 43.2, zc = BROOM.z, zs = BROOM.shaft;
  // 팔: 차체 기둥 4개(10 + 40) 위의 5×13 프레임이 앞으로 뻗는다
  for (const x of [-15, 15]) for (const z of [15, 25]) {
    R.bolt(body, 'bolt-m3x6', '팔 기둥 볼트', [x, T - 1.6, z], neg(Yv));
    R.studUp(body, '팔 기둥 (서포트 10)', x, T, z, 10);
    R.studUp(body, '팔 기둥 (서포트 40)', x, T + 10, z, 40);
    R.nut(body, '팔 기둥 너트', [x, A + 1.6, z]);
  }
  const arm = R.put(body, 'frame-5x13-pcb', '빗자루 팔 (5×13)', [0, A, 70], { x: Z });
  // 빗자루 모터: 축이 아래, 귀를 팔에서 내린 서포트 4개에 붙인다
  for (const x of [-5, 5]) for (const z of [zc - 25.5, zc + 25.5]) {
    R.post(body, '모터 귀 기둥 (서포트 25)', x, A, z, BROOM.post);
    R.bolt(body, 'bolt-m3x6', '팔 볼트', [x, A + 1.6, z]);
    R.nut(body, '모터 귀 너트', [x, y0 - 26.4, z]);
  }
  const motor = R.put(body, 'dc-motor-400-rs', '빗자루 모터', [0, y0, zc], { x: neg(Z), up: neg(Yv) });
  // 빗자루: 허브의 휠가이드 밑에 소7 48mm 판을 대고, 양 끝에 서포트 5 mm 빗살
  const group = R.rigid(R.pivot([0, face0, zs], body));
  R.put(group, 'wheel-guide-30-nylon', '휠가이드 Ø30', [0, face0 + 0.3, zs]);
  R.put(group, 'frame-s5-pcb', '빗자루 판 (소7 48)', [0, face0 - 1.6, zs]);
  for (const x of [-10, 10]) {
    R.bolt(group, 'bolt-m3x10', '빗자루 판 볼트', [x, face0 - 1.6, zs], neg(Yv));
    R.nut(group, '빗자루 판 너트', [x, face0 + 3, zs]);
  }
  R.bolt(group, 'bolt-m26x10', '가운데 볼트', [0, face0 - 1.6, zs], neg(Yv));
  for (const x of [-20, 20]) {
    R.studUp(group, '빗살 (서포트 5)', x, face0 - 6.6, zs, 5);
    R.nut(group, '빗살 너트', [x, face0, zs]);
  }

  paintCar(R, body, wheels);
  R.paint(arm, 'post', () => false);
  R.paint(group, 'swing', () => false);
  const api = driveCar(base, wheels, { half: FOUR.half, plays: SWEEP_PLAYS, camera: [0.95, 0.6, 0.55], frontZ: 75, broom: { group, motor, at: [0, face0, zs] } });
  api.info = { bristleGap: face0 - 6.6, barRadius: BROOM.bar / 2, frontClear: zs - BROOM.bar / 2 - 79 };
  return api;
}

// ── T4 여섯 바퀴 탐사차: 메인 PCB 2장 + 가운데는 버기 바퀴(15 mm 올린 모터) ──
function buildSix(mods, opts) {
  const base = newCar(mods, opts), { R, body } = base;
  const T = 6;
  for (const z of [-60, 60]) R.put(body, 'frame-main-pcb', z > 0 ? '차체 앞판 (메인 PCB)' : '차체 뒤판 (메인 PCB)', [0, T - 1.6, z], { x: Z });
  R.put(body, 'frame-option-pcb', '이음 판 (옵션 PCB)', [0, T, 0], { x: Z });
  for (const x of [-5, 5]) for (const z of [-15, 15]) {
    R.bolt(body, 'bolt-m3x6', '이음 판 볼트', [x, T + 1.6, z]);
    R.nut(body, '이음 판 너트', [x, T - 4, z]);
  }
  const wheels = SIX.wheels.map((w) => driveWheel(R, body, w, R.edgeMotor(T, {
    out: [w.side, 0, 0], face: 39, mid: w.mid, parent: body,
    // 서포트 15 mm는 7개뿐이라 오른쪽 가운데 모터는 10 + 5
    lift: w.big ? (w.side > 0 ? [15] : [10, 5]) : [],
    id: w.mid === -90 ? 'dc-motor-400-rs' : 'dc-motor-130-rs',
  })));
  bumper(R, body, T, 115);
  paintCar(R, body, wheels);
  const api = driveCar(base, wheels, { half: SIX.half, plays: SIX_PLAYS, camera: [0.45, 0.95, 0.85], frontZ: 115 });
  api.info = { rates: Object.fromEntries(SIX_PLAYS.map((p) => [p.id, p.rate.map((v) => +v.toFixed(3))])) };
  return api;
}

export const ROTARY_MULTI = [
  {
    code: 'T1', n: 3, name: '굴림 컨베이어', what: '바퀴 셋으로 긴 판을 넘겨 옮기기',
    use: '물건을 바퀴 위로 굴려 옮길 때 (택배 롤러, 공장 컨베이어)',
    steps: [['spin', '모터 셋이 바퀴를 모두 같은 쪽으로 돌려요'], ['slide', '판이 바퀴를 타고 옆 바퀴로 넘어가요'], ['push', '판은 언제나 바퀴 두 개 이상이 받쳐 줘요']],
    plays: ROLL_PLAYS, build: buildRollers,
  },
  {
    code: 'T2', n: 4, name: '네 바퀴 굴림', what: '바퀴 넷을 모두 모터로 돌리기',
    use: '힘세게 달리고 제자리에서 돌 때 (탐사 로봇, 작은 굴착 장비)',
    steps: [['spin', '모터 넷이 바퀴를 하나씩 돌려요'], ['push', '양쪽이 같은 빠르기면 곧게, 다르면 느린 쪽으로 돌아요'], ['swing', '제자리에서 돌 때는 바퀴가 옆으로 조금 미끄러져요']],
    plays: FOUR_PLAYS, build: buildFour,
  },
  {
    code: 'T3', n: 5, name: '청소차', what: '달리면서 빗자루 돌리기',
    use: '바닥을 쓸며 다닐 때 (도로 청소차, 로봇청소기)',
    steps: [['spin', '모터 넷이 바퀴를 돌려 앞뒤로 가요'], ['swing', '다섯째 모터가 빗자루를 눕혀서 돌려요'], ['slide', '빗자루는 바닥 바로 위에 떠서, 서 있을 때도 돌아요']],
    plays: SWEEP_PLAYS, build: buildSweeper,
  },
  {
    code: 'T4', n: 6, name: '여섯 바퀴 탐사차', what: '바퀴 여섯을 따로 돌리기',
    use: '짐을 여러 바퀴에 나눠 싣고 다닐 때 (탐사차, 배달 로봇)',
    steps: [['spin', '모터 여섯이 바퀴를 하나씩 돌려요'], ['push', '큰 바퀴는 더 천천히 돌려야 작은 바퀴와 빠르기가 맞아요'], ['swing', '제자리에서 돌 때는 바퀴가 옆으로 조금 미끄러져요']],
    plays: SIX_PLAYS, build: buildSix,
  },
];
