// 세 손 큐브 로봇의 치수와 움직임. 도면 생성기(tools/cube_solver_v2_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 자리 (mm): x = 앞에서 볼 때 왼쪽, y = 위, z = 뒤. 원점 = 잡힌 큐브의 가운데. 세계 좌표는 [x, LIFT + y, z]
// 앞(−z)에서 보면 −x가 오른쪽이다. 아래의 치수는 −x쪽(오른쪽 몸)으로 적었고, 왼쪽 몸은 그것을 세로축으로 180° 돌린 것 (거울이 아님)
const DEG = Math.PI / 180;
const at = (p, a, r, q = 0) => [p[0] + r * Math.cos(a * DEG) - q * Math.sin(a * DEG), p[1] + r * Math.sin(a * DEG) + q * Math.cos(a * DEG)];
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
const len = (a, b) => Math.hypot(b[0] - a[0], b[1] - a[1]);
const wrap = (a) => a - 360 * Math.round(a / 360);
/** p에서 a, q에서 b만큼 떨어진 점. s = 어느 쪽 */
function meet(p, a, q, b, s) {
  const dx = q[0] - p[0], dy = q[1] - p[1], d = Math.hypot(dx, dy), x = (d * d + a * a - b * b) / (2 * d), h = Math.sqrt(Math.max(0, a * a - x * x));
  return [p[0] + (x * dx - s * h * dy) / d, p[1] + (x * dy + s * h * dx) / d];
}
const solve = (f, lo, hi) => { for (let i = 0; i < 60; i++) { const m = (lo + hi) / 2; if (f(m) > 0) hi = m; else lo = m; } return lo; };      // f(lo) < 0 < f(hi)

// ── 양옆: 나란한 연결판(길이 110)이 받침판을 나르고, 반 바퀴 크랭크가 연결판의 60 자리를 당기고 민다. [x, y] (−x쪽 기준)
export const SIDE = { Ox: -75, back: -40, L: 110, lever: 60, axle: 14, Cx: -110, Ch: 79, crank: 10, rod: 30, A: 20, B: 10, shim: 1.6, top: -26.2 };
const S = SIDE, tilt0 = Math.asin((S.Cx - S.Ox + Math.sqrt((S.crank + S.rod) ** 2 - solveDy() ** 2)) / S.lever) / DEG;      // 닫힌 자리 = 크랭크와 막대가 한 줄이 되는 곳
function solveDy() { let dy = -5; for (let i = 0; i < 50; i++) { const s = (S.Cx - S.Ox + Math.sqrt(1600 - dy * dy)) / S.lever; dy = S.axle + S.lever * Math.sqrt(1 - s * s) - S.Ch; } return dy; }
/** 바닥판의 윗면 */
export const BASE = S.top - S.L * Math.cos(tilt0 * DEG) - S.axle;
export const LIFT = 25 + 1.6 - BASE;                        // 발 25 + 바닥판
const O = [S.Ox, BASE + S.axle], C = [S.Cx, BASE + S.Ch];
const lever = (t, n = 0) => { const s = Math.sin(t * DEG), c = Math.cos(t * DEG); return [O[0] + S.lever * s + n * c, O[1] + S.lever * c - n * s]; };      // t = 연결판이 선 자리에서 큐브 쪽으로 기운 각
const closedPin = ang(C, lever(tilt0));
const TRAVEL = (n) => { const r = S.rod - S.crank, t = solve((k) => len(C, lever(k, n)) - r, -35, tilt0); return wrap(ang(C, lever(t, n)) - 180 - closedPin + 360) - 360; };      // 밑으로 반 바퀴쯤
const TURN = [TRAVEL(0), TRAVEL(-S.shim)].map((a) => (a < -270 ? a + 360 : a));
/** 양옆의 벌어짐 k = 0 잡음 ~ 1 벌림. left면 막대가 두 마디 사슬이라 당기기만 한다 (조이는 것은 고무줄) */
export function side(k, left) {
  const n = left ? -S.shim : 0, a = closedPin + TURN[left ? 1 : 0] * k, pin = at(C, a, S.crank);
  const gap = (t) => len(pin, lever(t, n)) - S.rod;
  let t = tilt0;
  if (k > 0 && gap(tilt0) > 0) t = solve(gap, -35, tilt0);
  const P = lever(t, n), m = left ? meet(pin, S.A, P, S.B, -1) : null;
  return { t, d: S.L * (Math.sin(t * DEG) - Math.sin(tilt0 * DEG)), h: S.L * (Math.cos(t * DEG) - Math.cos(tilt0 * DEG)), crank: a, pin, P, mid: m, rod: ang(pin, left ? m : P), rod2: left ? ang(m, P) : 0 };
}
/** 받침판의 앞 윗 축 [x, y] (잡은 자리) */
export const CAR = [S.Ox + S.L * Math.sin(tilt0 * DEG), S.top];

// ── 밑: 길이 70 연결판이 밑 집게를 나른다. [z, y]. 크랭크가 탑에서 40 자리를 밀고 당긴다
export const DOWN = { T: [115, BASE + 1.6 + 74], L: 70, lever: 40, C: [70, BASE + 29], crank: 10, rod: 40, low: 30, Uz: 45, axle: 6 };
const D = DOWN, bar = (e, r) => [D.T[0] - Math.sqrt(r * r - (e * r / D.L) ** 2), D.T[1] + (e * r) / D.L];
const E0 = solve((e) => len(D.C, bar(e, D.lever)) - (D.rod + D.crank), -20, 30);
const E1 = solve((e) => len(D.C, bar(e, D.lever)) - (D.rod - D.crank), -60, 0);
const upPin = ang(D.C, bar(E0, D.lever)), dnPin = ang(D.C, bar(E1, D.lever)) + 180;
/** 밑 집게 k = 0 올림 ~ 1 내림 */
export function down(k) {
  const a = upPin + (wrap(dnPin - upPin) < 0 ? wrap(dnPin - upPin) : wrap(dnPin - upPin) - 360) * k, pin = at(D.C, a, D.crank);
  const e = solve((q) => len(pin, bar(q, D.lever)) - D.rod, -60, k ? E0 : E0), U = bar(e, D.L), P = bar(e, D.lever);
  return { e, U, P, pin, crank: a, rod: ang(pin, P), link: ang(D.T, U) };
}
/** 밑 집게 묶음의 윗 축 [z, y] (올린 자리) */
export const LIFTED = bar(E0, D.L);

export const REST = { left: 0, right: 0, low: 0, turnL: 0, turnR: 0, turnB: 0 };
/** 모든 묶음: 이름 → { p: [x, y, z], ax: 도는 축, a: 각 (°, 오른손 방향), in: 얹힌 묶음 }
 *  left · right = 0 잡음 ~ 1 벌림, low = 0 올림 ~ 1 내림, turnL 0 ~ 90, turnR · turnB 0 ~ 180 */
export function poses(s = {}) {
  const q = { ...REST, ...s }, out = {};
  for (const [n, left] of [['L', true], ['R', false]]) {
    const w = side(left ? q.left : q.right, left), g = left ? -1 : 1, pt = (p) => [g * p[0], p[1], 0];
    out[`car${n}`] = { p: pt([CAR[0] + w.d, CAR[1] + w.h]), ax: 'z', a: 0 };
    out[`grip${n}`] = { p: pt([CAR[0], 0]), ax: 'x', a: -(left ? q.turnL : q.turnR), in: `car${n}` };
    out[`lnk${n}`] = { p: pt(O), ax: 'z', a: -g * w.t };
    out[`rear${n}`] = { p: pt([O[0] + S.back, O[1]]), ax: 'z', a: -g * w.t };
    out[`crk${n}`] = { p: pt(C), ax: 'z', a: g * w.crank };
    out[`rod${n}`] = { p: pt(w.pin), ax: 'z', a: g * w.rod };
    if (left) out.rodL2 = { p: pt(w.mid), ax: 'z', a: g * w.rod2 };
  }
  const v = down(q.low), zy = (p) => [0, p[1], p[0]];      // x축 둘레 오른손 각 = −atan2(y, z)
  out.lift = { p: zy(v.U), ax: 'x', a: 0 };
  out.gripB = { p: [0, 0, 0], ax: 'y', a: q.turnB, in: 'lift' };
  out.lup = { p: zy(D.T), ax: 'x', a: -v.link };
  out.llo = { p: zy([D.T[0], D.T[1] - D.low]), ax: 'x', a: -v.link };
  out.crkB = { p: zy(D.C), ax: 'x', a: -v.crank };
  out.rodB = { p: zy(v.pin), ax: 'x', a: -v.rod };
  return out;
}
