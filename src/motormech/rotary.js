import * as THREE from 'three';
import { mergeStatic } from '../assembly/merge.js';
import { DEG, createRig, frameBox, partsBox, swing, swingSign } from './rotary-lib.js';

// 회전 전달 메커니즘: 막대 링크 없이 돌리는 힘을 궤도 · 바퀴로 옮긴다. 키트에 기어는 없다.
// 부품 조립 방법은 기존 로봇과 같다: 모터는 판 가장자리의 모터프레임 2개, 궤도 뒤 바퀴는 축가이드 + 75 mm 축 +
// 캐터필러 휠가이드 (굴착기 · 배틀봇), 큰 바퀴는 D컷 허브 (모터 축이면 함께 돌고 둥근 75 mm 축이면 헛돈다).
// 모든 움직임은 t(도)의 함수이고 1440° 안에서 되풀이된다 (모터 허브 빠르기 = t × rate).

export const ROTARY_PART_IDS = [
  'frame-big-main', 'frame-main-pcb', 'frame-mid-plastic', 'frame-s8-pcb', 'dc-motor-130-rs', 'motor-frame-3x3', 'support-spacer',
  'caterpillar-link', 'caterpillar-rubber', 'caterpillar-sprocket', 'caterpillar-wheel-guide', 'shaft-75', 'axle-guide',
  'wheel-50-set', 'wheel-80-buggy-set', 'wheel-guide-30-nylon', 'cap-nut-m3', 'bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3',
  // rotary-multi.js
  'dc-motor-400-rs', 'frame-m16-pcb', 'frame-5x13-pcb', 'frame-option-pcb', 'frame-s5-pcb',
];

const RUN = { id: 'run', name: '돌리기', rate: [1], phase: [0] };
const X = [1, 0, 0], Yv = [0, 1, 0], Z = [0, 0, 1];
const neg = (v) => v.map((x) => -x);

// 화면에 보이는 인터페이스 (motor1/build.js의 buildOne과 같은 모양)
export function face(R, plays, apply, box, camera, onPlay) {
  let play = plays[0], last = [0, 1];
  const api = {
    root: R.root, holders: R.holders, statics: R.statics, info: {},
    setAngle(t, dir = 1) { last = [t, dir]; apply(play, t, dir); },
    setPlay(id) { play = plays.find((p) => p.id === id) || plays[0]; onPlay?.(play); apply(play, ...last); },
    setColor: R.setColor,
    frame() {
      const b = new THREE.Box3();
      for (const p of plays) b.union(box(p));   // 박자를 바꿔도 화면 안에 있게 모든 박자를 담는다
      apply(play, ...last);
      return frameBox(b, camera);
    },
  };
  api.setPlay();
  api.setAngle(0);
  return api;
}
// 여러 자세의 부품 상자를 합친다
export const sweepBox = (R, apply, times) => (play) => {
  const b = new THREE.Box3();
  for (const t of times) { apply(play, t, 1); b.union(partsBox(R.holders)); }
  return b.expandByScalar(8);
};

// ── 축 받침: 축가이드 + 서포트 4개. guide 바닥 높이 = 축 높이 − 5 ──
function bearing(R, T, [x, y], lens, guides) {
  const keep = (h) => { guides.push(h); return h; };
  keep(R.put(R.root, 'axle-guide', '축가이드', [x, y - 5, 45], { x: Z }));
  for (const dx of [-5, 5]) for (const z of [35, 55]) {
    let top = T;
    for (const len of lens) { top += len; keep(R.post(R.root, '축가이드 기둥 (서포트)', x + dx, top, z, len)); }
    R.nut(R.root, '축가이드 기둥 너트', [x + dx, T - 4, z]);
    R.bolt(R.root, 'bolt-m3x6', '축가이드 볼트', [x + dx, y - 5 + 2.9, z]);
  }
}
// 톱니 휠 한 벌: 캐터필러 휠가이드[육각](바깥) + 톱니 휠
function sprocket(R, parent, label, x, y) {
  R.put(parent, 'caterpillar-wheel-guide', `${label} 휠가이드`, [x, y, 93], { x: X, up: neg(Z) });
  R.put(parent, 'caterpillar-sprocket', `${label} 톱니 휠`, [x, y - 30, 79], { x: X });
}

// ── R1 벨트로 옮기기: 캐터필러 궤도 ──
export const TRACK = {
  pitchR: 10 / (20 * DEG),   // 톱니 18개 = 마디 하나가 20° → 피치 반지름 28.6
  linkR: 27, rubberR: 33,    // 마디 · 러버 모델 원점까지 (굴착기와 같음: 마디 판 안쪽 = 톱니 끝 Ø60)
  from: -50, to: 50, z: 79,
  phase: 3.75,               // 안쪽 돌기가 톱니 사이에 들어가는 자리
};
// 궤도 길 위 거리 s → 축 자리 x, 바깥 방향 a(도). 앞에서 볼 때 반시계 방향
export function trackAt(s) {
  const d = TRACK.to - TRACK.from, half = Math.PI * TRACK.pitchR, L = 2 * d + 2 * half;
  let u = ((s % L) + L) % L;
  if (u < d) return { x: TRACK.to - u, a: 90 };
  u -= d;
  if (u < half) return { x: TRACK.from, a: 90 + u / TRACK.pitchR / DEG };
  u -= half;
  if (u < d) return { x: TRACK.from + u, a: 270 };
  return { x: TRACK.to, a: 270 + (u - d) / TRACK.pitchR / DEG };
}

function buildBelt(mods, opts) {
  const R = createRig(mods, opts), guides = [];
  const T = R.bench(20), ay = T + 19, { from: xs, to: xi, z, pitchR } = TRACK;
  const motor = R.edgeMotor(T, { out: Z, face: 59, mid: xs + 10 });
  const drive = R.pivot([xs, ay, z]), idle = R.pivot([xi, ay, z]);
  sprocket(R, drive, '모터 쪽', xs, ay);
  sprocket(R, idle, '먼 쪽', xi, ay);
  R.put(R.root, 'shaft-75', '먼 쪽 축 (75mm, 톱니 휠만 헛돎)', [xi, ay - 1.5, z - 17.5], { x: Z });
  bearing(R, T, [xi, ay], [7, 7], guides);

  // 궤도 고리: 마디 38 + 러버 38 (한 부품으로 다룬다)
  const loop = R.holder(R.pivot([0, ay, z]), 'caterpillar-link', '궤도 (마디 38 + 러버 38)', [0, ay, z]);
  const count = Math.round((2 * (xi - xs) + 2 * Math.PI * pitchR) / 10);
  const template = (id) => mergeStatic(R.model(id).object3d);
  const linkT = template('caterpillar-link'), rubberT = template('caterpillar-rubber');
  const links = Array.from({ length: count }, () => [[linkT.clone(), TRACK.linkR], [rubberT.clone(), TRACK.rubberR]]);
  links.flat().forEach(([g]) => loop.add(g));

  R.paint(drive, 'spin');
  R.paint(idle, 'slide');
  R.paint(loop, 'push');
  R.paintStatics(guides);

  const arcs = [R.spinArrow('spin', [xs, ay, 102], Z), R.spinArrow('slide', [xi, ay, 102], Z)];
  const top = R.moveArrow('push'), bottom = R.moveArrow('push');
  R.number(1, 'spin', [xs, ay, 104]);
  R.number(2, 'push', [-22, ay + pitchR + 4, 96]);
  R.number(3, 'slide', [xi, ay, 104]);

  const m4 = new THREE.Matrix4(), xv = new THREE.Vector3(), yv = new THREE.Vector3(), zv = new THREE.Vector3(0, 0, 1);
  function apply(play, t, dir) {
    const th = t * DEG;
    drive.rotation.z = idle.rotation.z = th;
    R.hubSpin(motor).rotation.y = th;
    links.forEach((pair, i) => {
      const p = trackAt(TRACK.phase + i * 10 + th * pitchR), c = Math.cos(p.a * DEG), s = Math.sin(p.a * DEG);
      m4.makeBasis(xv.set(-s, c, 0), yv.set(c, s, 0), zv);
      for (const [g, r] of pair) { g.position.set(p.x + c * r, s * r, 0); g.quaternion.setFromRotationMatrix(m4); }
    });
    for (const a of arcs) a.set(dir);
    top.set([10, ay + pitchR + 15, 92], [-dir, 0, 0], 1);
    bottom.set([-10, ay - pitchR - 15, 92], [dir, 0, 0], 1);
  }
  return face(R, [RUN], apply, sweepBox(R, apply, [0]), [0.22, 0.42, 1]);
}

// ── R2 바퀴로 힘 바꾸기: 작은 바퀴가 큰 바퀴의 타이어를 굴린다 ──
export const FRICTION = { small: 25, big: 40, from: [-30, 19], to: [20, 60] };   // [x, 판 윗면에서 높이]

function buildFriction(mods, opts) {
  const R = createRig(mods, opts), guides = [];
  const T = R.bench(10);
  const [xs, ys] = [FRICTION.from[0], T + FRICTION.from[1]], [xd, yd] = [FRICTION.to[0], T + FRICTION.to[1]];
  const ratio = FRICTION.small / FRICTION.big;
  const motor = R.edgeMotor(T, { out: Z, face: 59, mid: xs + 10 });
  const small = R.pivot([xs, ys, 76]), big = R.pivot([xd, yd, 84.5]);
  R.wheel(small, 'wheel-50-set', '작은 바퀴 Ø50 (모터)', [xs, ys, 76], Z);
  R.bolt(small, 'bolt-m26x10', '바퀴 가운데 볼트', [xs, ys, 83], Z);
  R.wheel(big, 'wheel-80-buggy-set', '큰 바퀴 Ø80', [xd, yd, 84.5], Z);
  R.put(R.root, 'shaft-75', '큰 바퀴 축 (75mm, 헛돎)', [xd, yd - 1.5, 61.5], { x: Z });
  bearing(R, T, [xd, yd], [40, 15], guides);

  R.paint(small, 'spin');
  R.paint(big, 'slide');
  R.paintStatics(guides);

  const d = Math.hypot(xd - xs, yd - ys), u = [(xd - xs) / d, (yd - ys) / d];
  const touch = [xs + u[0] * FRICTION.small, ys + u[1] * FRICTION.small, 80];
  const arcs = [R.spinArrow('spin', [xs, ys, 92], Z, 17), R.spinArrow('slide', [xd, yd, 104], Z, 17)];
  const push = R.moveArrow('push');
  R.number(1, 'spin', [xs, ys, 94]);
  R.number(2, 'push', [touch[0], touch[1], 106]);
  R.number(3, 'slide', [xd, yd, 106]);

  function apply(play, t, dir) {
    const th = t * DEG;
    small.rotation.z = th;
    R.hubSpin(motor).rotation.y = th;
    big.rotation.z = -th * ratio;
    arcs[0].set(dir);
    arcs[1].set(-dir * ratio);
    // 닿는 곳에서 두 타이어가 함께 지나가는 방향
    push.set([touch[0] + u[1] * 14 * dir, touch[1] - u[0] * 14 * dir, 103], [-u[1] * dir, u[0] * dir, 0], 1);
  }
  const api = face(R, [RUN], apply, sweepBox(R, apply, [0]), [-0.45, 0.42, 1]);
  api.info = { distance: d, radii: [FRICTION.small, FRICTION.big], ratio };
  return api;
}

// ── R3 축 방향 바꾸기: 눕혀 도는 판 위에 바퀴를 세워 올린다 ──
export const DISC = { axis: [-10, 0], top: 51.8, inner: 19, outer: 35, wheelR: 25, squeeze: 0.2 };

function buildDisc(mods, opts) {
  const R = createRig(mods, opts), guides = [];
  const T = R.bench(5), [ax, az] = DISC.axis, face0 = DISC.top - 1.6;   // face0 = 휠가이드 윗면
  for (const x of [ax - 5, ax + 5]) for (const z of [az - 15, az + 35]) {
    R.bolt(R.root, 'bolt-m3x6', '모터 기둥 볼트', [x, 5, z], neg(Yv));
    R.studUp(R.root, '모터 기둥 (서포트 15)', x, T, z, 15);
    R.studUp(R.root, '모터 기둥 (서포트 7)', x, T + 15, z, 7);
    R.nut(R.root, '모터 기둥 너트', [x, T + 24.4, z]);
  }
  const motor = R.put(R.root, 'dc-motor-130-rs', 'DC 모터', [ax, face0 - 43.2, az + 10], { x: Z });
  const disc = R.pivot([ax, face0, az]);
  R.put(disc, 'wheel-guide-30-nylon', '휠가이드 Ø30', [ax, face0 - 0.3, az], { up: neg(Yv) });
  R.put(disc, 'frame-main-pcb', '도는 판 (메인 PCB)', [ax - 5, face0, az]);
  for (const dx of [-10, 10]) {
    R.bolt(disc, 'bolt-m3x10', '판 볼트', [ax + dx, DISC.top, az]);
    R.nut(disc, '판 너트', [ax + dx, face0 - 5.4, az]);
  }
  R.bolt(disc, 'bolt-m26x10', '가운데 볼트', [ax, DISC.top, az]);

  const h = DISC.top + DISC.wheelR - DISC.squeeze;
  const radii = [DISC.inner, DISC.outer];
  const wheels = radii.map((r, i) => {
    const c = [ax + r, h, az], g = R.pivot(c);
    R.wheel(g, 'wheel-50-set', i ? '바깥 바퀴 Ø50' : '안쪽 바퀴 Ø50', c, X);
    return g;
  });
  R.put(R.root, 'shaft-75', '바퀴 축 (75mm, 헛돎)', [35.5, h - 1.5, az], { x: X });
  guides.push(R.put(R.root, 'axle-guide', '축가이드', [65, h - 5, az], { x: X }));
  for (const z of [az - 5, az + 5]) {
    guides.push(R.post(R.root, '축가이드 기둥 (서포트 40)', 75, T + 40, z, 40));
    guides.push(R.post(R.root, '축가이드 기둥 (서포트 25)', 75, T + 65, z, 25));
    R.nut(R.root, '축가이드 기둥 너트', [75, 5 - 2.4, z]);
    R.bolt(R.root, 'bolt-m3x6', '축가이드 볼트', [75, h - 5 + 2.9, z]);
  }

  R.paint(disc, 'spin');
  R.paint(wheels[0], 'swing');
  R.paint(wheels[1], 'slide');
  R.paintStatics(guides);

  const k = radii.map((r) => r / DISC.wheelR), kMax = k[1];
  const discArc = R.spinArrow('spin', [ax, DISC.top + 4, az], Yv, 46, 140 * DEG);
  const arcs = [R.spinArrow('swing', [ax + radii[0] - 8, h, az], X, 30), R.spinArrow('slide', [ax + radii[1] + 8, h, az], X, 30)];
  const speeds = [R.moveArrow('swing'), R.moveArrow('slide')];
  R.number(1, 'spin', [ax - 46, DISC.top + 10, az]);
  R.number(2, 'swing', [ax + radii[0] - 8, h + 36, az - 8]);
  R.number(3, 'slide', [ax + radii[1] + 10, h + 36, az + 8]);

  function apply(play, t, dir) {
    const th = t * DEG;
    disc.rotation.y = th;
    R.hubSpin(motor).rotation.y = th;
    wheels.forEach((w, i) => { w.rotation.x = th * k[i]; });
    discArc.set(dir * 0.6);
    arcs.forEach((a, i) => a.set((dir * k[i]) / kMax));
    // 바퀴 밑에서 판이 지나가는 빠르기 (가운데에서 멀수록 길다)
    speeds.forEach((s, i) => s.set([ax + radii[i], DISC.top + 2.5, az - dir * 24], [0, 0, -dir], k[i] / kMax));
  }
  const api = face(R, [RUN], apply, sweepBox(R, apply, [0, 45, 90, 135, 180, 225, 270, 315]), [0.62, 0.85, 0.9]);
  api.info = { radii, ratios: k };
  return api;
}

// ── R4 굴림 이송: 마주 보는 두 바퀴가 판의 양옆을 물고 밀었다 당긴다 ──
export const FEED = { wheelR: 25, board: [90, 40], z: 5, y: 51.6, swing: 90 };

function buildFeed(mods, opts) {
  const R = createRig(mods, opts);
  const T = R.bench(5), half = FEED.board[1] / 2;
  const zs = [FEED.z - half - FEED.wheelR, FEED.z + half + FEED.wheelR];   // 뒤 · 앞 바퀴 축
  const motors = [], wheels = [];
  zs.forEach((z, i) => {
    for (const x of [-15, 35]) for (const dz of [-5, 5]) {
      R.bolt(R.root, 'bolt-m3x6', '모터 기둥 볼트', [x, 5, z + dz], neg(Yv));
      R.studUp(R.root, '모터 기둥 (서포트 25)', x, T, z + dz, 25);
      R.nut(R.root, '모터 기둥 너트', [x, 34, z + dz]);
    }
    motors.push(R.put(R.root, 'dc-motor-130-rs', `DC 모터 ${i + 1}`, [10, 10, z], { x: X }));
    const g = R.pivot([0, 52, z]);
    R.wheel(g, 'wheel-50-set', i ? '앞 바퀴 Ø50' : '뒤 바퀴 Ø50', [0, 52, z], Yv);
    R.bolt(g, 'bolt-m26x10', '바퀴 가운데 볼트', [0, 59, z]);
    wheels.push(g);
  });
  const guides = [];
  for (const x of [-45, -15, 15, 45]) {
    guides.push(R.post(R.root, '판 받침 (서포트 40)', x, T + 40, FEED.z, 40));
    guides.push(R.post(R.root, '판 받침 (서포트 5)', x, T + 45, FEED.z, 5));
    R.nut(R.root, '판 받침 너트', [x, 5 - 2.4, FEED.z]);
  }
  const board = R.pivot([0, FEED.y, FEED.z]);
  R.put(board, 'frame-mid-plastic', '옮기는 판 (중 플라스틱)', [0, FEED.y, FEED.z]);

  wheels.forEach((w) => R.paint(w, 'spin'));
  R.paint(board, 'slide', () => false);
  R.paintStatics(guides);

  const arcs = zs.map((z) => R.spinArrow('spin', [0, 63, z], Yv, 18, z > 0 ? 200 * DEG : 20 * DEG));
  const go = R.moveArrow('slide');
  zs.forEach((z) => R.number(1, 'spin', [0, 66, z]));
  const n2 = R.number(2, 'slide', [0, 60, FEED.z]), n3 = R.number(3, 'push', [0, 60, FEED.z]);

  function apply(play, t, dir) {
    const phi = swing(t, FEED.swing) * DEG, sign = swingSign(t, FEED.swing) * dir;
    const s = FEED.wheelR * phi;
    board.position.x = s;
    wheels.forEach((w, i) => { w.rotation.y = R.hubSpin(motors[i]).rotation.y = i ? -phi : phi; });
    arcs.forEach((a, i) => a.set(i ? -sign : sign));
    go.set([s + sign * 46, 56, FEED.z], [sign, 0, 0], 1);
    n2.position.set(s, 60, FEED.z);
    n3.position.set(s - sign * 36, 60, FEED.z);
  }
  const api = face(R, FEED_PLAYS, apply, sweepBox(R, apply, [0, 90, 270]), [0.12, 1.25, 0.85]);
  api.info = { gap: zs[1] - zs[0] - 2 * FEED.wheelR - FEED.board[1], travel: FEED.wheelR * FEED.swing * DEG };
  return api;
}
const FEED_PLAYS = [{ id: 'run', name: '밀고 당기기', rate: [1, -1], phase: [0, 0] }];

// ── R5 두 바퀴 조향 ──
export const CAR = { wheelR: 25, track: 112, axleZ: 30, skidZ: -55 };
// rate = [왼 바퀴, 오른 바퀴] (운전하는 쪽에서 본 왼 · 오른), amp = 왕복 폭(모터 각, rate 1 기준)
const CAR_PLAYS = [
  { id: 'go', name: '곧게', rate: [1, 1], phase: [0, 0], amp: 90 },
  { id: 'turn', name: '한쪽만', rate: [0, 1], phase: [0, 0], amp: 180 },
  { id: 'wide', name: '크게 돌기', rate: [0.5, 1], phase: [0, 0], amp: 180 },
  { id: 'spin', name: '제자리', rate: [-1, 1], phase: [0, 0], amp: 360 },
];
// f(라디안) = 왕복하는 바탕 각 → 바퀴 축 가운데 자리 (x, z)와 방향 h
export function carPose([kl, kr], f) {
  const { wheelR: r, track: w, axleZ } = CAR, c = (r * (kr - kl)) / w, v = (r * (kl + kr)) / 2;
  const h = c * f;
  return c ? { x: (v / c) * (1 - Math.cos(h)), z: axleZ + (v / c) * Math.sin(h), h } : { x: 0, z: axleZ + v * f, h: 0 };
}

function buildCar(mods, opts) {
  const R = createRig(mods, opts);
  const { wheelR, track, axleZ, skidZ } = CAR, T = 6;
  const car = R.pivot([0, 0, axleZ]);
  const body = R.rigid(R.pivot([0, wheelR, axleZ], car));
  R.put(body, 'frame-main-pcb', '차체 (메인 PCB)', [0, T - 1.6, 0], { x: Z });
  const motors = [X, neg(X)].map((out) => R.edgeMotor(T, { out, face: 39, mid: 20, parent: body }));
  const wheels = [1, -1].map((s, i) => {
    const c = [s * (track / 2), wheelR, axleZ], g = R.rigid(R.pivot(c, body));
    R.wheel(g, 'wheel-50-set', i ? '오른 바퀴 Ø50' : '왼 바퀴 Ø50', c, [s, 0, 0]);
    R.bolt(g, 'bolt-m26x10', '바퀴 가운데 볼트', [s * (track / 2 + 7), wheelR, axleZ], [s, 0, 0]);
    return g;
  });
  // 뒤 받침: 둥근 캡너트가 바닥을 미끄러진다. 앞: 어느 쪽이 앞인지 보이는 막대
  R.put(body, 'cap-nut-m3', '뒤 받침 (캡너트)', [0, T - 7.6, skidZ]);
  R.bolt(body, 'bolt-m3x6', '받침 볼트', [0, T, skidZ]);
  const bumper = R.put(body, 'frame-s8-pcb', '앞 막대 (소8)', [0, T, 55]);
  for (const x of [-35, 35]) {
    R.bolt(body, 'bolt-m3x6', '앞 막대 볼트', [x, T + 1.6, 55]);
    R.nut(body, '앞 막대 너트', [x, T - 4, 55]);
  }
  // 캡너트가 판보다 1.6 mm 길게 내려오므로 차체가 바퀴 축 둘레로 뒤가 살짝 들린다
  body.rotation.x = Math.asin(1.6 / (axleZ - skidZ));

  R.paint(body, 'post', (m) => !isUnder(m, ['motor-frame-3x3']));
  R.paint(body, 'ghost', (m) => !isUnder(m, ['frame-main-pcb']));
  R.paint(bumper, 'push', () => false);
  wheels.forEach((w) => R.paint(w, 'spin'));

  const arcs = [1, -1].map(() => R.spinArrow('spin', [0, 0, 0], X, 31));
  const turn = R.spinArrow('swing', [0, 0, 0], Yv, 30), go = R.moveArrow('slide');
  const ones = [R.number(1, 'spin', [0, 0, 0]), R.number(1, 'spin', [0, 0, 0])];
  const two = R.number(2, 'push', [0, 0, 0]), three = R.number(3, 'swing', [0, 0, 0]);
  const qx = arcs.map((a) => a.group.quaternion.clone()), qy = turn.group.quaternion.clone();
  const Ry = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);

  let P = carPose([1, 1], 0);
  // 차 기준(바퀴 축 가운데) 자리 → 세계
  const toW = (lx, y, lz) => [P.x + lx * Math.cos(P.h) + lz * Math.sin(P.h), y, P.z - lx * Math.sin(P.h) + lz * Math.cos(P.h)];

  function apply(play, t, dir) {
    const f = swing(t, play.amp) * DEG, sign = swingSign(t, play.amp) * dir;
    P = carPose(play.rate, f);
    car.position.set(P.x, 0, P.z);
    car.rotation.y = P.h;
    wheels.forEach((w, i) => {
      w.rotation.x = play.rate[i] * f;
      R.hubSpin(motors[i]).rotation.y = (i ? -1 : 1) * play.rate[i] * f;
    });
    Ry.setFromAxisAngle(up, P.h);
    arcs.forEach((a, i) => {
      const s = i ? -1 : 1;
      a.group.position.set(...toW(s * 68, wheelR, 0));
      a.group.quaternion.copy(Ry).multiply(qx[i]);
      a.set(play.rate[i] * sign);
      ones[i].position.set(...toW(s * 68, wheelR + 40, 0));
    });
    const [kl, kr] = play.rate;
    turn.group.position.set(...toW(0, 42, 0));
    turn.group.quaternion.copy(Ry).multiply(qy);
    turn.set(((kr - kl) / 2) * sign);
    const v = ((kl + kr) / 2) * sign;
    go.set(toW(0, 14, v < 0 ? -95 : 36), [Math.sin(P.h) * Math.sign(v), 0, Math.cos(P.h) * Math.sign(v)], Math.abs(v));
    two.position.set(...toW(0, 45, 0));
    three.position.set(...toW(0, 20, 32));
  }
  // 앞 막대가 지나가는 길
  const onPlay = (play) => {
    const pts = [];
    for (let i = -40; i <= 40; i++) {
      P = carPose(play.rate, (play.amp * DEG * i) / 40);
      pts.push(toW(0, 2, 26));
    }
    R.path('slide', pts);
  };
  const box = (play) => {
    const b = new THREE.Box3(), v = new THREE.Vector3();
    for (let i = -20; i <= 20; i++) {
      P = carPose(play.rate, (play.amp * DEG * i) / 20);
      for (const x of [-70, 70]) for (const z of [-90, 32]) b.expandByPoint(v.set(...toW(x, 0, z))).expandByPoint(v.set(...toW(x, 50, z)));
    }
    return b;
  };
  const api = face(R, CAR_PLAYS, apply, box, [0.12, 1, 0.9], onPlay);
  api.info = { track, wheelR };
  return api;
}
// 메시가 어느 부품의 것인지
function isUnder(mesh, ids) {
  for (let o = mesh; o; o = o.parent) if (o.userData?.id) return ids.includes(o.userData.id);
  return false;
}

export const ROTARY = [
  {
    code: 'R1', n: 1, name: '벨트 옮기기', what: '궤도로 멀리 있는 바퀴 돌리기',
    use: '떨어진 곳에 도는 힘을 보낼 때 (자전거 체인, 컨베이어 벨트)',
    steps: [['spin', '모터가 톱니 바퀴를 돌려요'], ['push', '톱니에 걸린 궤도가 따라 움직여요'], ['slide', '먼 바퀴도 같은 쪽으로 똑같은 빠르기로 돌아요']],
    plays: [RUN], build: buildBelt,
  },
  {
    code: 'R2', n: 1, name: '바퀴로 감속', what: '작은 바퀴로 큰 바퀴 천천히 돌리기',
    use: '느려도 힘센 회전이 필요할 때 (재봉틀 실감개, 회전 드럼)',
    steps: [['spin', '모터가 작은 바퀴를 돌려요'], ['push', '타이어끼리 비벼서 큰 바퀴를 반대로 굴려요'], ['slide', '큰 바퀴는 더 느리게 돌지만 힘이 세져요']],
    plays: [RUN], build: buildFriction,
  },
  {
    code: 'R3', n: 1, name: '직각 전달', what: '눕혀 도는 판으로 세운 바퀴 돌리기',
    use: '도는 방향을 직각으로 바꿀 때 (원판 마찰 변속기)',
    steps: [['spin', '모터가 판을 눕힌 채로 돌려요'], ['swing', '판에 얹은 바퀴는 세워진 채 돌아요'], ['slide', '가운데에서 먼 바퀴가 더 빨리 돌아요']],
    plays: [RUN], build: buildDisc,
  },
  {
    code: 'R4', n: 2, name: '굴림 이송', what: '두 바퀴 사이에 판을 끼워 밀기',
    use: '판이나 종이를 밀어 옮길 때 (프린터 종이 넣기, 기판 컨베이어)',
    steps: [['spin', '두 모터가 바퀴를 서로 반대로 돌려요'], ['slide', '바퀴 사이에 낀 판이 밀려 가요'], ['push', '두 모터를 거꾸로 돌리면 판이 되돌아와요']],
    plays: FEED_PLAYS, build: buildFeed,
  },
  {
    code: 'R5', n: 2, name: '두 바퀴 조향', what: '두 바퀴 빠르기로 방향 바꾸기',
    use: '바퀴로 다니며 방향을 바꿀 때 (로봇청소기, 전동휠체어)',
    steps: [['spin', '모터 둘이 바퀴를 하나씩 따로 돌려요'], ['push', '빠르기가 같으면 곧게 가고 다르면 느린 쪽으로 돌아요'], ['swing', '서로 반대로 돌리면 제자리에서 돌아요']],
    plays: CAR_PLAYS, build: buildCar,
  },
];
