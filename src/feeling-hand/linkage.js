// 느끼는 로봇 손의 막대 계산. 도면 생성기(tools/feeling_hand_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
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

export const LIFT = 215.4;                                   // 손가락 뿌리 축의 높이
// 손가락: V 서보 1 축, 서보 팔, 미는 막대, 꼬리. 마디는 40 · 40, 엇갈린 막대 40. 서보 각 206 폄 ~ 262 꽉
export const FINGER = { V: [25, -25], arm: 30, rod: 40, tail: 30, seg: 40, open: 206, hold: 223, max: 262 };
// 약지 · 새끼의 크랭크: V 모터 축, 핀, 막대. 크랭크 t = 0 활짝 폄 ~ 180 굽힘 (두 끝이 모두 죽은점)
export const RING = { V: [-15, -45], pin: 10, rod: 40 };
// 엄지: G 서보 2 축, 첫 마디, 끝마디 꼬리, 엇갈린 막대, C 막대의 손바닥 쪽 축. skin = 끝마디 축 줄에서 누르는 판 겉면까지
export const THUMB = { G: [-65, 36.2], arm: 50, tail: -30, rod: 40, C: [-80, 31.2], open: 80, min: 20, skin: 16.4, flap: -20 };
// 벌리기: P 묶음 축 [u, x], T 꼬리 핀 (축에서), C 크랭크 축, 핀, 막대. t = 0 모음 ~ 180 벌림
export const SPREAD = { P: [-50, 40], T: [-60, 3], C: [-135, 0], pin: 10, rod: 45.54 };        // 막대 구멍 사이는 45. 0.5는 구멍 여유
// 손목: W 축, L 손 쪽 핀, C 크랭크 축, 핀, 막대. t = 0 내림 ~ 180 듦
export const WRIST = { W: [-70, -33.2], L: [-120, -29.8], C: [-120, -149.8], pin: 20, rod: 100 };
// 손바닥 지렛대: 축, 놓였을 때와 떴을 때의 각
export const PALM = { P: [-40, 10.2], up: 2.15, down: .5 };
export const ROLLER = { thick: 20.3, thin: 15 };

const EAR = Math.hypot(10, 10);
/** 첫 마디가 a°일 때 손가락 (옆에서 본 [u, v]) */
export function finger(a) {
  const O = [0, 0], k = at(O, a, 40), e = meet([0, 10], 40, k, EAR, -1), b = ang(k, e) + 135;
  const k2 = at(k, b, 40), g = at(O, a, 40, 10), f = meet(g, 40, k2, EAR, -1), h = ang(k2, f) + 135;
  return { ph1: [O, norm(a)], c1: [[0, 10], ang([0, 10], e)], ph2: [k, norm(b)], c2: [g, ang(g, f)], ph3: [k2, norm(h)] };
}
/** 구동 핀이 c에 있을 때 첫 마디의 꼬리 */
function tail(c, rod, s) { const t = meet([0, 0], FINGER.tail, c, rod, s); return { t, a: ang(t, [0, 0]) }; }
export function index(d) { const c = at(FINGER.V, d, FINGER.arm), q = tail(c, FINGER.rod, -1); return { ...finger(q.a), crank: [FINGER.V, d], rod: [c, ang(c, q.t)], a: q.a }; }
export function ring(t) {
  // 크랭크 0° = 핀이 꼬리에서 가장 먼 자리. 꼬리까지 50(막대 + 핀)이 되는 방향을 찾는다
  const T0 = meet([0, 0], FINGER.tail, RING.V, RING.rod + RING.pin, -1), a0 = ang(RING.V, T0);
  const T1 = meet([0, 0], FINGER.tail, RING.V, RING.rod - RING.pin, -1), a1 = ang(RING.V, T1) + 180;
  const w = a0 + (a1 - a0) * t / 180, c = at(RING.V, w, RING.pin), q = tail(c, RING.rod, -1);
  return { ...finger(q.a), crank: [RING.V, w], rod: [c, ang(c, q.t)], a: q.a };
}
/** 엄지 첫 마디가 w°일 때 */
export function thumb(w) {
  const { G, arm, tail: tl, rod, C } = THUMB, A = at(G, w, arm), K = meet(A, -tl, C, rod, 1), e = norm(ang(K, A));
  return { th1: [G, w], th2: [A, e], cross: [C, ang(C, K)], A, K, e };
}
/** 벌리기. 두 묶음의 각 (바깥으로 +). 크랭크 핀 하나에 막대 두 개 */
export function spread(t) {
  const { P, T, C, pin, rod } = SPREAD, p = at(C, t, pin), out = { crank: t, p };       // [u, x]
  for (const [k, s] of [['A', 1], ['B', -1]]) {
    const Q = [P[0], P[1]], c = [p[0], p[1] * s], q = meet(Q, len(T), c, rod, -1), a = ang(Q, q) - ang([0, 0], T);
    out[k] = { a: norm(a), q: [q[0], q[1] * s], rod: ang(p, [q[0], q[1] * s]) };
  }
  return out;
}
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
export function touch(kind, a = index(FINGER.hold).a) {
  const r = ROLLER[kind], c = seat(a, r);
  let lo = THUMB.min - 15, hi = THUMB.open;
  for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (gap(m, c, r).d > 0) hi = m; else lo = m; }
  return hi;
}
/** 크랭크가 어디 있을 때 첫 마디가 a°인가 */
function ringAt(a) { let lo = 0, hi = 180; for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (ring(m).a < a) lo = m; else hi = m; } return lo; }
export const REST = { index: FINGER.open, ring: ringAt(index(FINGER.open).a), thumb: THUMB.open, spread: 0, wrist: 0, roller: null, press: 0, palm: 0 };
{ let lo = 0, hi = 90; for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (wrist(m).a < 0) lo = m; else hi = m; } REST.wrist = lo; }      // 조립 자세 = 손 수평
export const HOLD = { index: FINGER.hold, ring: 180, thick: touch('thick'), thin: touch('thin') };

/** 모든 묶음: 이름 → { in: 붙어 있는 묶음, axis, p: [u, v, x] (붙은 묶음이 조립 자세일 때의 자리), a: 각 } */
export function poses(s = {}) {
  const q = { ...REST, ...s }, P = {}, w = wrist(q.wrist), sp = spread(q.spread), th = thumb(q.thumb);
  const side = (n, to, [c, a]) => { P[n] = { in: to, axis: 'side', p: [c[0], c[1], 0], a }; };
  side('hand', null, [WRIST.W, w.a]); side('wristCrank', null, [WRIST.C, w.crank]); side('wristRod', null, [w.c, w.rod]);
  for (const [k, s1, f] of [['A', 1, index(q.index)], ['B', -1, ring(q.ring)]]) {
    P[`pair${k}`] = { in: 'hand', axis: 'up', p: [SPREAD.P[0], 0, SPREAD.P[1] * s1], a: sp[k].a * s1 };
    P[`spread${k}`] = { in: 'hand', axis: 'up', p: [sp.p[0], 0, sp.p[1]], a: sp[k].rod };
    for (const n of ['crank', 'rod', 'ph1', 'c1', 'ph2', 'c2', 'ph3']) side(`${k}_${n}`, `pair${k}`, f[n]);
  }
  P.spreadCrank = { in: 'hand', axis: 'up', p: [SPREAD.C[0], 0, SPREAD.C[1]], a: q.spread };
  side('th1', 'hand', th.th1); side('th2', 'hand', th.th2); side('thRod', 'hand', th.cross);
  side('flap', 'hand', [at(th.A, th.e, THUMB.flap), th.e - 1.2]);
  { const r = ROLLER[q.roller] || ROLLER.thick; side('roller', 'hand', [seat(Math.max(index(q.index).a, ring(q.ring).a), r), 0]); }      // 더 많이 굽은 손가락에 얹힘
  side('palm', 'hand', [PALM.P, PALM.up + (PALM.down - PALM.up) * q.palm]);
  return P;
}
