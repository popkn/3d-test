// 손에 끼는 로봇 장갑의 치수와 움직임. 도면 생성기(tools/robot_glove_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 자리 [u, v] (mm): u = 앞, v = 아래. 옆 z는 + 가 엄지 쪽. 원점 = 손가락 뿌리 축. 각은 앞이 0°, 아래로 +. 세계 좌표는 [−z, LIFT − v, −u]
const DEG = Math.PI / 180;
export const LIFT = 186.8;                                       // 뿌리 축의 높이 (받침대의 너트 밑이 0)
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
export const FINGER = { L1: 50, L2: 40, tip: 34, G1: [10, -10], Q1: [0, 10], C1: 45, G2: [50, 10], Q2: [-10, -10], C2: 35, open: 5, fist: 43 };
/** 손가락의 층: 고정 판 밑면의 z. 새끼 · 약지 · 중지 · 검지 */
export const FZ = [-35.4, -13, 9.4, 37];
/** 첫 마디의 각 t → 세 마디의 각 a, 관절 J2 · J3, 손끝 T, 막대의 시작점과 각 */
export function finger(t) {
  const F = FINGER, J2 = at([0, 0], t, F.L1), e1 = meet(F.G1, F.C1, J2, len(F.Q1), 1), a1 = t + wrap(ang(J2, e1) - ang([0, 0], F.Q1) - t);
  const J3 = at(J2, a1, F.L2), g2 = at([0, 0], t, ...F.G2), e2 = meet(g2, F.C2, J3, len(F.Q2), -1), a2 = a1 + wrap(ang(J3, e2) - ang([0, 0], F.Q2) - a1);
  return { a: [t, a1, a2], J2, J3, T: at(J3, a2, F.tip), g2, r1: ang(F.G1, e1), r2: ang(g2, e2) };
}

// ── 미는 팔과 서보: 봉이 첫 덧판의 아랫변을 밑에서 받친다. 팔은 봉의 자리가 [30, 0]인 자기 틀로 잰다
export const ARM = { bar: 30, pin: [-20, -30], S: [-65, -35], horn: 20, rod: 80 };
const BAR = [24.6, 17.25];                                       // 첫 마디에서 본 봉의 가운데
export const ARM_OFF = Math.atan2(BAR[1], BAR[0]) / DEG;
/** 팔이 손가락 각 t를 받치는 자리일 때: 팔의 각 a, 서보 팔의 각 horn, 막대 */
export function arm(t) {
  const a = t + ARM_OFF, p = at([0, 0], a, ...ARM.pin), c = meet(ARM.S, ARM.horn, p, ARM.rod, -1);
  return { a, p, c, horn: ang(ARM.S, c), rod: ang(c, p) };
}

// ── 엄지: 두 마디. 첫 마디에 붙은 지렛대를 반 바퀴 크랭크가 민다. 두 끝이 모두 죽은점
export const THUMB = { R: [-20, 102.8], L1: 50, tip: 44, G: [-10, 10], Q: [0, -10], C: 50, lever: [20, 35], M: [-65, 137.8], crank: 10, rod: 40 };
function thumbAt(c) {                                            // 크랭크 핀의 자리 → 첫 마디의 각
  const T = THUMB, q = meet(T.R, len(T.lever), c, T.rod, -1);
  return wrap(ang(T.R, q) - ang([0, 0], T.lever));
}
const dead = (s) => { const T = THUMB, q = meet(T.R, len(T.lever), T.M, T.rod + s * T.crank, -1); return ang(T.M, q); };
/** 크랭크 각: 편 죽은점에서 위쪽 반원을 지나 접은 죽은점까지 */
export const CRANK = { open: dead(-1) + 180, shut: dead(1) + 360 };
/** k = 0 편 것 ~ 1 접은 것 (크랭크가 돈 몫) */
export function thumb(k) {
  const T = THUMB, f = CRANK.open + (CRANK.shut - CRANK.open) * k, c = at(T.M, f, T.crank), x = thumbAt(c), lp = at(T.R, x, ...T.lever);
  const G = [T.R[0] + T.G[0], T.R[1] + T.G[1]], J = at(T.R, x, T.L1), e = meet(G, T.C, J, len(T.Q), -1), y = x + wrap(ang(J, e) - ang([0, 0], T.Q) - x);
  return { a: [x, y], J, T: at(J, y, T.tip), crank: f, c, rod: ang(c, lp), r1: ang(G, e), G };
}

export const REST = { f: [5, 5, 5, 5], armA: 5, armI: 5, thumb: 0 };
/** 모든 묶음: 이름 → { p: 축의 자리 [u, v], a: 각 (°) }. f = 네 손가락의 첫 마디 각, armA = 세 손가락을 받치는 팔, armI = 검지 팔, thumb = 0 ~ 1 */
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
  const t = thumb(q.thumb);
  Object.assign(out, { ta: { p: THUMB.R, a: t.a[0] }, tb: { p: t.J, a: t.a[1] }, tr: { p: t.G, a: t.r1 }, crank: { p: THUMB.M, a: t.crank }, trod: { p: t.c, a: t.rod } });
  return out;
}
/** 엄지와 만나는 검지의 각: 두 손끝이 가장 가까울 때 */
export const PINCH = (() => { const T = thumb(1).T; let b = [99, 0]; for (let t = 15; t < 43; t += 0.25) { const q = finger(t).T, d = Math.hypot(q[0] - T[0], q[1] - T[1]); if (d < b[0]) b = [d, t]; } return { t: b[1], gap: b[0] }; })();
