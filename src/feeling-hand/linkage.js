// 만능 로봇 손의 막대 계산. 도면 생성기(tools/feeling_hand_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 손 좌표 [u, v, x] (mm): u = 손가락이 뻗는 앞, v = 손바닥이 보는 위, x = 오른쪽. 원점 = 손가락 뿌리 축. 조립 자세 = 손목 수평, 손을 폄
//   세계 좌표는 [x, v + LIFT, −u]. 'side' 축 = 옆(x) 방향 축, 각은 앞에서 위로 +. 'up' 축 = 위(v) 방향 축, 각은 앞에서 오른쪽으로 +
const DEG = Math.PI / 180;
const at = ([x, y], a, u, v = 0) => { const c = Math.cos(a * DEG), s = Math.sin(a * DEG); return [x + c * u - s * v, y + s * u + c * v]; };
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
const norm = (a) => ((a + 180) % 360 + 360) % 360 - 180;
const len = (p) => Math.hypot(p[0], p[1]);
/** 두 원이 만나는 점. s = a → b를 볼 때 왼쪽(+1) · 오른쪽(−1) */
function meet(a, ra, b, rb, s) {
  const d = Math.hypot(b[0] - a[0], b[1] - a[1]), k = (ra * ra - rb * rb + d * d) / (2 * d), h = Math.sqrt(Math.max(0, ra * ra - k * k));
  const ux = (b[0] - a[0]) / d, uy = (b[1] - a[1]) / d;
  return [a[0] + k * ux - s * h * uy, a[1] + k * uy + s * h * ux];
}

export const LIFT = 216.8;                                   // 손가락 뿌리 축의 높이
export const FINGERS = ['A', 'B', 'C', 'D'];                 // 오른쪽에서 왼쪽으로: 검지 · 중지 · 약지 · 새끼
// 손가락: 마디는 40 · 40, 엇갈린 막대 40, 뒤로 뻗은 꼬리 30
export const FINGER = { tail: 30, seg: 40 };
// 캠: C 축, 노란 원판의 반지름, 핀의 자리와 반지름. half = 저울 막대 폭의 반
export const CAM = { C: [-115, 26.6], base: 20.3, peg: 25, r: 2.85, half: 4 };
// 핀의 각 (손가락 A · B · C · D). wave = 하나씩, pair = 둘씩 (실험)
export const PINS = { wave: [0, 90, 180, 270], pair: [0, 90, 0, 90] };
// 받침틀: S 축, 팔(받침점 F까지), 저울 막대의 앞 길이, 누르는 막대
export const FRAME = { S: [-150, 81.6], arm: 80, front: 50, rod: 55 };
// 받침틀을 당기는 서보 1: V 축, 핀, 막대, 당기는 팔에서 막대까지. 각은 받침틀(°): 폄 · 큰 롤러 · 꽉
export const PULL = { V: [-70, -5], pin: 10, rod: 55, at: 70 };
// 엄지: G 서보 2 축, 첫 마디, 끝마디 꼬리, 엇갈린 막대, C 막대의 회전판 쪽 축. skin = 끝마디 축 줄에서 누르는 판 겉면까지
export const THUMB = { G: [-60, 47.6], arm: 50, tail: -30, rod: 40, C: [-75, 42.6], open: 80, min: 20, skin: 16.4, flap: -20, side: 38 };
// 엄지 옆 돌리기: Y 회전판 축 [u, x], 레버, M 모터 2 축, 핀, 막대
export const YAW = { Y: [-60, 0], lever: 15, M: [-65, -90], pin: 10, rod: 90 };
// 손목: W 축, L 손 쪽 핀, C 크랭크 축, 핀, 막대. t = 0 내림 ~ 180 듦
export const WRIST = { W: [-70, -34.6], L: [-120, -31.2], C: [-120, -151.2], pin: 20, rod: 100 };
// 손바닥 지렛대: 축, 놓였을 때와 떴을 때의 각
export const PALM = { P: [-20, 10.6], up: 2.15, down: .5 };
export const ROLLER = { thick: 20.3, thin: 15 };

const EAR = Math.hypot(10, 10);
/** 첫 마디가 a°일 때 손가락 (옆에서 본 [u, v]) */
export function finger(a) {
  const O = [0, 0], k = at(O, a, 40), e = meet([0, 10], 40, k, EAR, -1), b = ang(k, e) + 135;
  const k2 = at(k, b, 40), g = at(O, a, 40, 10), f = meet(g, 40, k2, EAR, -1), h = ang(k2, f) + 135;
  return { ph1: [O, norm(a)], c1: [[0, 10], ang([0, 10], e)], ph2: [k, norm(b)], c2: [g, ang(g, f)], ph3: [k2, norm(h)] };
}
/** 캠 핀이 저울 막대에서 t° 돌아가 있을 때, 캠 축에서 막대 아랫면까지 */
function lift(t) { const d = Math.abs(norm(t)); return Math.max(CAM.base, d < 90 ? CAM.peg * Math.cos(d * DEG) + CAM.r : 0); }
/** 받침틀이 b°, 캠 핀이 (수평에서) w°일 때 손가락 하나 */
export function drive(b, w) {
  const { C } = CAM, { S, arm, front, rod } = FRAME, F = at(S, b, arm), d = Math.hypot(C[0] - F[0], C[1] - F[1]), g = Math.atan2(C[1] - F[1], C[0] - F[0]);
  let l = 180;      // 막대가 뒤로 뻗은 방향. 핀의 자리가 막대의 기울기에 따라 달라지므로 되풀이해 푼다
  for (let i = 0; i < 12; i++) l = (g - Math.asin((lift(w - (l - 90)) + CAM.half) / d)) / DEG;
  const E = at(F, l, -front), T = meet([0, 0], FINGER.tail, E, rod, 1), a = ang(T, [0, 0]);
  return { ...finger(a), lever: [F, norm(l + 180)], rod: [E, ang(E, T)], a, F, E, T };
}
/** 받침틀 각 b에서 서보 1의 각과 당기는 막대 */
export function pull(b) {
  const { V, pin, rod, at: r } = PULL, R = at(FRAME.S, b, r), c = meet(V, pin, R, rod, 1);
  return { crank: [V, norm(ang(V, c))], rod: [c, ang(c, R)] };
}
/** 엄지 첫 마디가 w°일 때 (회전판이 가운데일 때의 자리) */
export function thumb(w) {
  const { G, arm, tail: tl, rod, C } = THUMB, A = at(G, w, arm), K = meet(A, -tl, C, rod, 1), e = norm(ang(K, A));
  return { th1: [G, w], th2: [A, e], cross: [C, ang(C, K)], A, K, e };
}
/** 엄지 옆 돌리기. t = 크랭크 각 [u, x에서 앞이 0, 오른쪽이 90]. a = 옆 각 (오른쪽이 +) */
export function yaw(t) {
  const { Y, lever, M, pin, rod } = YAW, c = at(M, t, pin), q = meet(Y, lever, c, rod, 1);
  return { a: ang(Y, q), c, q, rod: ang(c, q) };
}
/** 엄지를 옆으로 a° 돌렸을 때 굽힐 수 있는 가장 작은 각. 옆에서는 누름판이 안쪽 손가락의 저울 막대에 닿기 전에 멈춤 */
export const thumbMin = (a) => THUMB.min + (THUMB.side - THUMB.min) * Math.min(1, Math.max(0, (Math.abs(a) - 5) / 15));
/** 손목. 손의 각 (앞이 위로 +) */
export function wrist(t) {
  const { W, L, C, pin, rod } = WRIST, c = at(C, 90 - t, pin), r = [L[0] - W[0], L[1] - W[1]], q = meet(W, len(r), c, rod, -1);
  return { a: norm(ang(W, q) - ang([0, 0], r)), crank: 90 - t, c, rod: ang(c, q), q };
}
/** 첫 마디(바깥 판 가장자리까지 14)와 둘째 마디(막대 가장자리까지 4)에 얹힌 롤러의 가운데 */
export function seat(a, r) {
  const f = finger(a), n = (d) => [-Math.sin(d * DEG), Math.cos(d * DEG)], n1 = n(f.ph1[1]), n2 = n(f.ph2[1]), k = f.ph2[0];
  const c1 = r + 14, c2 = n2[0] * k[0] + n2[1] * k[1] + r + 4, D = n1[0] * n2[1] - n1[1] * n2[0];
  return [(c1 * n2[1] - n1[1] * c2) / D, (n1[0] * c2 - c1 * n2[0]) / D];
}
/** 엄지의 누르는 판과 롤러 사이의 틈 (−면 눌림), s = 닿는 자리 */
export function gap(w, c, r) {
  const q = thumb(w), dx = c[0] - q.A[0], dy = c[1] - q.A[1], ce = Math.cos(q.e * DEG), se = Math.sin(q.e * DEG);
  return { d: dx * se - dy * ce - THUMB.skin - r, s: dx * ce + dy * se };
}
/** 엄지가 롤러에 닿는 첫 마디 각 */
export function touch(kind, a = HOLD.finger) {
  const r = ROLLER[kind], c = seat(a, r);
  let lo = THUMB.min - 15, hi = THUMB.open;
  for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (gap(m, c, r).d > 0) hi = m; else lo = m; }
  return hi;
}

const bisect = (f, lo, hi) => { for (let i = 0; i < 50; i++) { const m = (lo + hi) / 2; if (f(m) > 0) hi = m; else lo = m; } return (lo + hi) / 2; };
/** 캠이 밀지 않을 때 첫 마디가 a°가 되는 받침틀 각 */
export const frameAt = (a) => bisect((x) => drive(-x, 0).a - a, 22, 35);
/** 캠축이 c°일 때 손가락 i의 핀이 수평에서 있는 각. c = 0이면 A의 핀이 맨 위 */
export const pinAt = (c, i, pins = 'wave') => 90 - c + PINS[pins][i];
export const GRIP = { open: 20, thick: 34, thin: 34, tight: 50 };      // 첫 마디 각 (°)
export const FRAMES = Object.fromEntries(Object.entries(GRIP).map(([k, a]) => [k, -frameAt(a)]));
export const MEAN = 54;                                        // 네 손가락이 고르게 접히는 캠축 각 (핀과 핀 사이)
export const HOLD = { finger: drive(FRAMES.thick, pinAt(MEAN, 0)).a };
export const REST = { frame: FRAMES.open, cam: MEAN, pins: 'wave', thumb: THUMB.open, yaw: 0, wrist: 0, roller: null, palm: 0 };
REST.wrist = bisect((t) => wrist(t).a, 0, 90);                 // 조립 자세 = 손 수평
REST.yaw = bisect((t) => yaw(t).a, 0, 180);                    // 조립 자세 = 엄지 가운데
HOLD.thick = touch('thick'); HOLD.thin = touch('thin');

/** 모든 묶음: 이름 → { in: 붙어 있는 묶음, axis, p: [u, v, x] (붙은 묶음이 조립 자세일 때의 자리), a: 각 } */
export function poses(s = {}) {
  const q = { ...REST, ...s }, P = {}, w = wrist(q.wrist), pl = pull(q.frame), y = yaw(q.yaw), th = thumb(q.thumb);
  const side = (n, to, [c, a]) => { P[n] = { in: to, axis: 'side', p: [c[0], c[1], 0], a }; };
  side('hand', null, [WRIST.W, w.a]); side('wristCrank', null, [WRIST.C, w.crank]); side('wristRod', null, [w.c, w.rod]);
  side('cam', 'hand', [CAM.C, 90 - q.cam]); side('frame', 'hand', [FRAME.S, q.frame]); side('pull', 'hand', pl.crank); side('pullRod', 'hand', pl.rod);
  let most = 0;
  FINGERS.forEach((k, i) => {
    const f = drive(q.frame, pinAt(q.cam, i, q.pins)); most = Math.max(most, f.a);
    for (const n of ['lever', 'rod', 'ph1', 'c1', 'ph2', 'c2', 'ph3']) side(`${k}_${n}`, 'hand', f[n]);
  });
  P.turn = { in: 'hand', axis: 'up', p: [YAW.Y[0], 0, YAW.Y[1]], a: y.a };
  P.yawCrank = { in: 'hand', axis: 'up', p: [YAW.M[0], 0, YAW.M[1]], a: q.yaw };
  P.yawRod = { in: 'hand', axis: 'up', p: [y.c[0], 0, y.c[1]], a: y.rod };
  side('th1', 'turn', th.th1); side('th2', 'turn', th.th2); side('thRod', 'turn', th.cross);
  side('flap', 'turn', [at(th.A, th.e, THUMB.flap), th.e - 1.2]);
  { const r = ROLLER[q.roller] || ROLLER.thick; side('roller', 'hand', [seat(most, r), 0]); }      // 가장 많이 굽은 손가락에 얹힘
  side('palm', 'hand', [PALM.P, PALM.up + (PALM.down - PALM.up) * q.palm]);
  return P;
}
