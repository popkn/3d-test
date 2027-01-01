// 열리는 얼굴 가면의 치수와 움직임. 도면 생성기(tools/hero_mask_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 자리 (mm): x = 앞, y = 위, z = 옆(+ 가 보는 사람의 왼쪽 = 로봇의 오른쪽). 원점 = 귀 높이. 세계 좌표는 [z, LIFT + y, −x]
const DEG = Math.PI / 180;
export const LIFT = 154;                                       // 귀 높이 (목 가리개의 밑테가 0)
const at = (p, a, r, q = 0) => [p[0] + r * Math.cos(a * DEG) - q * Math.sin(a * DEG), p[1] + r * Math.sin(a * DEG) + q * Math.cos(a * DEG)];
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
const wrap = (a) => a - 360 * Math.round(a / 360);
/** p에서 a, q에서 b만큼 떨어진 점. s = 어느 쪽. 안 닿으면 가장 가까운 쪽 */
function meet(p, a, q, b, s) {
  const dx = q[0] - p[0], dy = q[1] - p[1], d = Math.hypot(dx, dy), x = (d * d + a * a - b * b) / (2 * d), h = Math.sqrt(Math.max(0, a * a - x * x));
  return [p[0] + (x * dx - s * h * dy) / d, p[1] + (x * dy + s * h * dx) / d];
}
const len = (a, b) => Math.hypot(b[0] - a[0], b[1] - a[1]);

// ── 얼굴판: 네 마디 링크. 드는 팔 70, 따라가는 막대 55, 연결점 사이 40
export const FACE = { O1: [20, 60], O2: [20, 80], A: [60.8, 3.1], B: [60.8, 43.1], arm: 70, follow: 55, turn: 103 };
const T0 = ang(FACE.O1, FACE.A);
const table = (() => {                                           // 1°씩 이어 풀어 접힘이 뒤집히지 않게 한다
  const out = []; let last = 0;
  for (let i = 0; i <= 2 * (FACE.turn + 4); i++) {
    const A = at(FACE.O1, T0 + i / 2, FACE.arm);
    const c = [1, -1].map((s) => { const B = meet(A, 40, FACE.O2, FACE.follow, s); return [B, wrap(ang(A, B) - 90)]; }).sort((p, q) => Math.abs(p[1] - last) - Math.abs(q[1] - last))[0];
    last = c[1]; out.push(c[1]);
  }
  return out;
})();
export function face(t) {
  const A = at(FACE.O1, T0 + t, FACE.arm), i = Math.max(0, Math.min(2 * FACE.turn + 2, t * 2)), k = Math.floor(i), g = table[k] + (table[k + 1] - table[k]) * (i - k);
  const B = at(A, g + 90, 40);
  return { A, B, tilt: g, arm: T0 + t, follow: ang(FACE.O2, B) };
}
// ── 이마 덮개 둘 (모터 없음): 따라가는 막대의 윗변이 덮개 1의 핀을 들고, 덮개 1에 선 턱이 덮개 2의 앞 끝을 민다. 둘 다 무게로 내려와 받침에 닿는다
// r · d = 앞판의 안쪽 면까지와, 앞판이 팔에서 벌어진 각. stop = 팔의 꼬리가 걸리는 멈춤턱의 자리. 닫힌 각은 받침에 닿는 각
const TOUCH = 8;                                                // 판의 반폭 + 서포트의 반지름 (육각의 모서리까지)
const rest = (q, stop) => wrap(ang(q, stop) + 180) + Math.asin(TOUCH / len(q, stop)) / DEG;      // 받침은 팔의 꼬리 위에 있다
export const COVER = { Q1: [0, 60], stop1: [-40, 40], pin: 50, r1: Math.hypot(60, 15) + 14, d1: ang([0, 0], [60, 15]), stud: 15, studQ: 5, Q2: [-10, 60], stop2: [-30, 40], r2: Math.hypot(80, 15) + 14, d2: ang([0, 0], [80, 15]) };
COVER.a1 = rest(COVER.Q1, COVER.stop1); COVER.a2 = rest(COVER.Q2, COVER.stop2);
const solve = (ok, hi) => { if (ok(0)) return 0; let lo = 0; for (let i = 0; i < 30; i++) { const m = (lo + hi) / 2; if (ok(m)) hi = m; else lo = m; } return hi; };
/** 얼굴판의 팔이 t° 돌았을 때 두 덮개가 밀린 각 [덮개 1, 덮개 2] */
export function cover(t) {
  const C = COVER, f = face(t).follow * DEG;
  const th = solve((k) => { const p = at(C.Q1, C.a1 + k, C.pin), x = p[0] - FACE.O2[0], y = p[1] - FACE.O2[1]; return -x * Math.sin(f) + y * Math.cos(f) >= TOUCH; }, 80);
  const s = (C.a1 - C.d1 + th) * DEG, top = C.r1 + 1.6 + C.stud;
  const ph = solve((k) => {                                          // 덮개 2의 앞 끝(두께 1.6)이 턱(반지름 3.2)의 뒤에 있나
    for (let i = 0; i <= 8; i++) { const p = at(C.Q2, C.a2 - C.d2 + k, C.r2 + i * 0.2, -9), x = p[0] - C.Q1[0], y = p[1] - C.Q1[1]; if (x * Math.cos(s) + y * Math.sin(s) < top && y * Math.cos(s) - x * Math.sin(s) < C.studQ + 3.9) return false; }
    return true;
  }, 60);
  return [th, ph];
}
// ── 미는 판과 서보: 미는 판의 윗변이 팔의 핀(50)을 밑에서 민다
export const PUSH = { pin: 50, off: Math.asin(8 / 50) / DEG, rod: 30, S: [-5, -85], horn: 30, L: 150 };
export function push(t) {
  const a = T0 + t - PUSH.off, p = at(FACE.O1, a, PUSH.rod), c = meet(PUSH.S, PUSH.horn, p, PUSH.L, -1);
  return { a, p, c, horn: ang(PUSH.S, c), rod: ang(c, p) };
}
// ── 턱: 반 바퀴 크랭크. 두 끝이 모두 죽은점. k = 0 닫힘 ~ 1 열림
export const JAW = { J: [30, -60], P: [90.46, -88.13], M: [75, -125], crank: 10, rod: 30 };
export function jaw(k) {
  const c = at(JAW.M, ang(JAW.M, JAW.P) + 180 * k, JAW.crank), r = len(JAW.J, JAW.P), p = meet(JAW.J, r, c, JAW.rod, 1);
  return { a: wrap(ang(JAW.J, p) - ang(JAW.J, JAW.P)), crank: ang(JAW.M, c), c, p, rod: ang(c, p) };
}
// ── 볼판 (위에서 본 [x, z], 오른쪽 기준): 세로 경첩. 반 바퀴 크랭크가 막대로 벌림. k = 0 닫힘 ~ 1 벌림
export const CHEEK = { H: [40, 115], P: [75, 95], M: [75, 60], crank: 10, rod: 45 };
export function cheek(k) {
  const c = at(CHEEK.M, -90 - 180 * k, CHEEK.crank), r = len(CHEEK.H, CHEEK.P), p = meet(CHEEK.H, r, c, CHEEK.rod, 1);
  return { a: wrap(ang(CHEEK.H, p) - ang(CHEEK.H, CHEEK.P)), crank: ang(CHEEK.M, c), c, p, rod: ang(c, p) };
}
// ── 눈꺼풀 (얼굴판 위): 양축 모터 하나, 크랭크 10, 지레 14.1. k = 0 뜸 ~ 1 감음
export const LID = { E: [95.8, 43.1], Q: [-10, -10], M: [88.8, -16.9], crank: 10, rod: 60 };
export function lid(k) {
  const q1 = [LID.E[0] - 10, LID.E[1] + 10], c = at(LID.M, ang(LID.M, q1) + 180 * k, LID.crank), p = meet(LID.E, Math.SQRT2 * 10, c, LID.rod, -1);
  return { a: wrap(ang(LID.E, p) + 135), crank: ang(LID.M, c), c, p, rod: ang(c, p) };
}

export const REST = { face: 0, servo: 0, jaw: 0, cheekR: 0, cheekL: 0, lid: 0 };
/** 모든 묶음: 이름 → { p: [x, y, z] 축의 자리, a: 각 (°), y: 세로축인가, in: 얹힌 묶음 }. face = 팔이 돈 각 0 ~ 103, servo = 미는 판이 돈 각 (얼굴판이 걸려 멈추면 더 낮아질 수 있음) */
export function poses(s = {}) {
  const q = { ...REST, ...s }, out = {}, F = face(q.face), U = push(q.servo), J = jaw(q.jaw), E = lid(q.lid), W = cover(q.face);
  const side = (p, a, more) => ({ p: [p[0], p[1], 0], a, ...more });
  out.face = side(F.A, F.tilt); out.arm = side(FACE.O1, F.arm); out.fol = side(FACE.O2, F.follow);
  out.push = side(FACE.O1, U.a); out.horn = side(PUSH.S, U.horn); out.rod = side(U.c, U.rod);
  out.jaw = side(JAW.J, J.a); out.jcr = side(JAW.M, J.crank); out.jrod = side(J.c, J.rod);
  out.cov1 = side(COVER.Q1, COVER.a1 + W[0]); out.cov2 = side(COVER.Q2, COVER.a2 + W[1]);
  for (const [n, k] of [['R', 1], ['L', -1]]) {
    const C = cheek(q[`cheek${n}`]);
    const top = (p, a) => ({ p: [p[0], 0, k * p[1]], a: k * a, y: true });
    out[`chk${n}`] = top(CHEEK.H, C.a); out[`ccr${n}`] = top(CHEEK.M, C.crank); out[`crod${n}`] = top(C.c, C.rod);
  }
  out.lid = side(LID.E, E.a, { in: 'face' }); out.lcr = side(LID.M, E.crank, { in: 'face' }); out.lrod = side(E.c, E.rod, { in: 'face' });
  return out;
}
