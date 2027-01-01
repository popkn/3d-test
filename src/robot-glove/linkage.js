// 손에 끼는 로봇 장갑의 치수와 움직임. 도면 생성기(tools/robot_glove_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 자리 [u, v] (mm): u = 앞, v = 아래. 옆 z는 + 가 엄지 쪽. 원점 = 손가락 뿌리 축. 각은 앞이 0°, 아래로 +. 세계 좌표는 [−z, LIFT − v, −u]
const DEG = Math.PI / 180;
export const LIFT = 186.8;                                       // 뿌리 축의 높이 (화면에서 바닥의 높이를 정하는 값일 뿐, 바닥에 놓지 않음)
const at = (p, a, r, q = 0) => [p[0] + r * Math.cos(a * DEG) - q * Math.sin(a * DEG), p[1] + r * Math.sin(a * DEG) + q * Math.cos(a * DEG)];
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
const len = (q) => Math.hypot(q[0], q[1]);
const wrap = (a) => a - 360 * Math.round(a / 360);
/** p에서 a, q에서 b만큼 떨어진 점. s = 어느 쪽 */
function meet(p, a, q, b, s) {
  const dx = q[0] - p[0], dy = q[1] - p[1], d = Math.hypot(dx, dy), x = (d * d + a * a - b * b) / (2 * d), h = Math.sqrt(Math.max(0, a * a - x * x));
  return [p[0] + (x * dx - s * h * dy) / d, p[1] + (x * dy + s * h * dx) / d];
}
const solve = (f, lo, hi) => { const up = f(hi) > f(lo); for (let i = 0; i < 44; i++) { const m = (lo + hi) / 2; if ((f(m) < 0) === up) lo = m; else hi = m; } return lo; };

// ── 손가락 (넷이 같다): 첫 마디 50, 둘째 40, 끝 34. 막대 1은 고정 덧판 → 둘째 마디, 막대 2는 첫 마디 → 끝마디
export const FINGER = { L1: 50, L2: 40, tip: 34, G1: [10, -10], Q1: [0, 10], C1: 45, G2: [50, -10], Q2: [0, 10], C2: 45, open: 5, fist: 33, pinch: 39 };
/** 손가락의 층: 고정 판 밑면의 z. 새끼 · 약지 · 중지 · 검지 */
export const FZ = [-35.4, -13, 9.4, 37];
/** 첫 마디의 각 t → 세 마디의 각 a, 관절 J2 · J3, 손끝 T, 막대의 시작점과 각 */
export function finger(t) {
  const F = FINGER, J2 = at([0, 0], t, F.L1), e1 = meet(F.G1, F.C1, J2, len(F.Q1), 1), a1 = t + wrap(ang(J2, e1) - ang([0, 0], F.Q1) - t);
  const J3 = at(J2, a1, F.L2), g2 = at([0, 0], t, ...F.G2), e2 = meet(g2, F.C2, J3, len(F.Q2), 1), a2 = a1 + wrap(ang(J3, e2) - ang([0, 0], F.Q2) - a1);
  return { a: [t, a1, a2], J2, J3, T: at(J3, a2, F.tip), g2, r1: ang(F.G1, e1), r2: ang(g2, e2) };
}

// ── 당기는 팔과 서보: 봉이 첫 마디에 선 뿔의 앞면을 뒤로 당겨 편다. 팔은 뿌리에서 봉으로 가는 쪽이 0°인 자기 틀로 잰다
const BAR = [17.2, -Math.sqrt(40 * 40 - 17.2 * 17.2)];           // 첫 마디에서 본 봉의 가운데. 뿔의 앞면 14 + 봉의 반지름 3.2
export const ARM = { bar: 40, pin: [50, -5], S: [-65, -35], horn: 20, rod: 100 };
export const ARM_OFF = Math.atan2(BAR[1], BAR[0]) / DEG;
/** 팔이 손가락 각 t를 편 자리일 때: 팔의 각 a, 서보 팔의 각 horn, 막대 */
export function arm(t) {
  const a = t + ARM_OFF, p = at([0, 0], a, ...ARM.pin), c = meet(ARM.S, ARM.horn, p, ARM.rod, -1);
  return { a, p, c, horn: ang(ARM.S, c), rod: ang(c, p) };
}

// ── 엄지: 두 마디. 검지 팔의 뒤끝 핀이 지렛대의 뒷변을 밀어 내리면 펴지고, 핀이 올라가면 고무줄이 따라 올린다
export const THUMB = { R: [-40, 19.6], L1: 50, tip: 54, G: [10, 0], Q: [0, 10], C: 50, pin: 20, edge: 2.0 };
export function thumb(t) {
  const T = THUMB, p = at([0, 0], t + ARM_OFF + 180, T.pin), d = [p[0] - T.R[0], p[1] - T.R[1]], x = Math.atan2(d[1], d[0]) / DEG - Math.asin(T.edge / len(d)) / DEG + 90;
  const G = [T.R[0] + T.G[0], T.R[1] + T.G[1]], J = at(T.R, x, T.L1), e = meet(G, T.C, J, len(T.Q), 1), y = x + wrap(ang(J, e) - ang([0, 0], T.Q) - x);
  return { a: [x, y], J, T: at(J, y, T.tip), r1: ang(G, e), G };
}

// ── 팔 밑의 문 셋 (손목, 팔 앞, 팔 뒤): u = 가운데, v = 문의 윗면, out = 엄지 쪽 옆판의 바깥 면 z(back = 새끼 쪽이 다를 때), piv = 돌림쇠 축의 u, dir = 돌림쇠를 푸는 쪽(+ 앞), open = 돌림쇠를 푸는 각(없으면 90)
//    경첩의 축은 문 밑면에서 3 아래, 옆판 바깥 면에서 1 안쪽. 돌림쇠의 축은 옆판에서 4 바깥
export const DOORS = [
  { n: '손목', u: -90, v: 73.6, out: 53, back: 50.6, piv: -75, dir: 1, open: 72 },
  { n: '팔 앞', u: -150, v: 73.6, out: 42.2, piv: -135, dir: 1 },
  { n: '팔 뒤', u: -190, v: 83.6, out: 42.2, piv: -175, dir: 1 },
];

export const REST = { f: [5, 5, 5, 5], armA: 5, armI: 5, doors: [0, 0, 0], latches: [0, 0, 0] };
/** 모든 묶음: 이름 → { p: 축의 자리 [u, v], a: 각 (°) }. f = 네 손가락의 첫 마디 각, armA = 세 손가락을 펴는 팔, armI = 검지와 엄지를 펴는 팔 */
export function poses(s = {}) {
  const q = { ...REST, ...s }, out = {};
  q.f.forEach((t, i) => {
    const F = finger(t);
    out[`f${i}a`] = { p: [0, 0], a: F.a[0] }; out[`f${i}b`] = { p: F.J2, a: F.a[1] }; out[`f${i}c`] = { p: F.J3, a: F.a[2] };
    out[`f${i}r`] = { p: FINGER.G1, a: F.r1 }; out[`f${i}s`] = { p: F.g2, a: F.r2 };
  });
  for (const k of ['A', 'I']) {
    const m = arm(q[`arm${k}`]);
    out[`arm${k}`] = { p: [0, 0], a: m.a }; out[`horn${k}`] = { p: ARM.S, a: m.horn }; out[`rod${k}`] = { p: m.c, a: m.rod };
  }
  const t = thumb(q.armI);
  Object.assign(out, { ta: { p: THUMB.R, a: t.a[0] }, tb: { p: t.J, a: t.a[1] }, tr: { p: t.G, a: t.r1 } });
  // 문은 앞뒤로 누운 축, 돌림쇠는 선 축 둘레로 돈다. a = 세계 축 둘레의 각
  DOORS.forEach((D, i) => {
    out[`d${i}`] = { p: [D.u, D.v + 4.6], z: 1 - (D.back || D.out), ax: 'z', a: q.doors[i] };
    out[`l${i}`] = { p: [D.piv, D.v + 1.6], z: D.out + 4, ax: 'y', a: D.dir * q.latches[i] };
  });
  return out;
}
// 집는 자리: 검지의 손끝 마개(끝마디의 x 44까지, y −15.6~4)와 엄지 끝 가로 판(엄지 끝마디의 틀에서 x 46~54, y −5.6~−4)이 0.4까지 다가가는 각
const PAD = [[46, -5.6], [54, -5.6], [54, -4], [46, -4]], TIP = [[34, -15.6], [44, -15.6], [44, 4], [34, 4]];
const segd = (p, a, b) => { const d = [b[0] - a[0], b[1] - a[1]], k = Math.max(0, Math.min(1, ((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1]) / (d[0] * d[0] + d[1] * d[1]))); return Math.hypot(p[0] - a[0] - d[0] * k, p[1] - a[1] - d[1] * k); };
/** 검지 각 t에서 검지 끝마디와 엄지 가로 판의 틈 (옆에서 본 두 네모의 거리) */
export function pinchGap(t) {
  const F = finger(t), H = thumb(t), A = TIP.map((q) => at(F.J3, F.a[2], ...q)), B = PAD.map((q) => at(H.J, H.a[1], ...q)); let g = 99;
  for (const [P, Q] of [[A, B], [B, A]]) for (const p of P) Q.forEach((a, i) => { g = Math.min(g, segd(p, a, Q[(i + 1) % 4])); });
  return g;
}
export const PINCH = (() => { let t = 15; while (t < FINGER.pinch && pinchGap(t) > 0.4) t += 0.05; return { t, gap: pinchGap(t) }; })();
