// 틱택토 두는 로봇의 막대 계산. 도면 생성기(tools/tictactoe_player_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 자리 [x, d, h] (mm). x = 로봇의 오른쪽, d = 사람 쪽, h = 받침 윗면에서 위로. 원점 = 두 서보 축의 가운데. 세계 좌표는 [x, h + LIFT, −d]
//   위에서 본 각은 오른쪽(+x)이 0°, 사람 쪽(+d)이 90°. 옆에서 본 각은 사람 쪽이 0°, 위가 90°
const DEG = Math.PI / 180;
const at = (p, a, r) => [p[0] + r * Math.cos(a * DEG), p[1] + r * Math.sin(a * DEG)];
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
/** 두 원이 만나는 점. s = a → b를 볼 때 왼쪽(+1) · 오른쪽(−1). 안 만나면 null */
function meet(a, ra, b, rb, s) {
  const d = Math.hypot(b[0] - a[0], b[1] - a[1]), k = (ra * ra - rb * rb + d * d) / (2 * d), q = ra * ra - k * k;
  if (q < 0) return null;
  const h = Math.sqrt(q), ux = (b[0] - a[0]) / d, uy = (b[1] - a[1]) / d;
  return [a[0] + k * ux - s * h * uy, a[1] + k * uy + s * h * ux];
}
export const LIFT = 14.7;                                     // 바닥에서 받침 윗면까지
// 팔: 서보 축 (±base, 0), 위팔 upper, 팔꿈치에서 두 막대가 만나는 축까지 (왼 left · 오른 right)
//   grip = 집은 말의 가운데 [왼 막대를 따라, 바깥으로], eye = 색 센서의 창 [오른 막대를 따라, 바깥(−)으로]
export const ARM = { base: 20, upper: 100, left: 130, right: 140, grip: [145, 10.2], eye: [100, -15] };
// 놀이판: 윗면 높이, 칸의 간격과 첫 칸, 기울이는 축 [d, h], 막대가 걸린 자리 [d, h], 크랭크축, 핀, 막대, 크랭크의 평평한 자리 · 쏟는 자리
export const BOARD = { top: 111.6, pitch: 45, x0: 5, d0: 100, axis: [75, 94.4], joint: [165, 92.8], M: [155, 38.7], r: 25, rod: 30, flat: 79.5, dump: 260 };
// 받침판 올리기: 고정 축의 d와 가운데 높이, 평행 팔, 크랭크축 [x, h], 핀, 막대
export const RAISE = { d: -44.6, h: [94, 54], arm: 60, stroke: 20, M: [5, 49], r: 10, rod: 60, down: -90, up: 90 };
// 집게: 지렛대 축 [막대를 따라, 바깥으로], 막대를 거는 자리까지, 크랭크축, 핀, 막대. 각은 왼 막대가 0°. closed · open = 크랭크 각
export const JAW = { P: [100, 25], arm: 40, M: [55, 0], r: 10, rod: 20, closed: 15, open: -36 };
// 말 내주기: 집는 자리 [x, d], 쌓은 자리의 d, 말의 지름, 크랭크축 [d, h], 핀, 막대, 밀판의 고리 높이, 고리에서 밀판 앞 끝까지
export const FEED = { x: 105, d: 113.2, stack: 198.7, disc: 40.6, M: [225, 59], r: 25, rod: 70, h: 97.6, reach: 73.5, back: 24, push: 239 };
export const PIECE = { high: 8.3, yellow: 20.3, white: 15.3 };

/** 칸 0 ~ 8 (사람 쪽에서 보아 먼 줄부터, 로봇의 왼쪽부터) → [x, d] */
export const cell = (i) => [BOARD.x0 + (i % 3 - 1) * BOARD.pitch, BOARD.d0 + Math.floor(i / 3) * BOARD.pitch];
/** 서보 각 [왼, 오른] → 팔꿈치 P · Q, 끝 축 T, 막대의 각 l · r */
export function arm(a, b) {
  const { base, upper, left, right } = ARM, P = at([-base, 0], a, upper), Q = at([base, 0], b, upper), T = meet(P, left, Q, right, 1);
  return T && { a, b, P, Q, T, l: ang(P, T), r: ang(Q, T) };
}
/** 막대 위의 점 [따라, 왼쪽으로] → [x, d] */
const on = (p, a, [u, w]) => [p[0] + u * Math.cos(a * DEG) - w * Math.sin(a * DEG), p[1] + u * Math.sin(a * DEG) + w * Math.cos(a * DEG)];
export const gripAt = (s) => on(s.P, s.l, ARM.grip);
export const eyeAt = (s) => on(s.Q, s.r, ARM.eye);
/** 끝 축을 T에 놓는 서보 각 (팔꿈치는 늘 바깥쪽) */
function solveT([x, y]) {
  const { base, upper: A, left, right } = ARM, o = [];
  for (const [s, sg, B] of [[-base, 1, left], [base, -1, right]]) {
    const dx = x - s, r = Math.hypot(dx, y), c = (A * A + r * r - B * B) / (2 * A * r);
    if (Math.abs(c) > 1) return null;
    o.push((Math.atan2(y, dx) + sg * Math.acos(c)) / DEG);
  }
  return arm(o[0], o[1]);
}
function reach(goal, tool, sg) {
  let T = [goal[0], goal[1] + sg * 20];
  for (let i = 0; i < 300; i++) {
    const s = solveT(T); if (!s) return null;
    const p = tool(s), ex = goal[0] - p[0], ey = goal[1] - p[1];
    if (Math.hypot(ex, ey) < 1e-4) return s;
    T = [T[0] + ex * 0.5, T[1] + ey * 0.5];
  }
  return null;
}
/** 집게를 [x, d]에 놓는 팔 자세. 닿지 않으면 null */
export const toGrip = (g) => reach(g, gripAt, -1);
/** 색 센서의 창을 [x, d]에 놓는 팔 자세 */
export const toEye = (g) => reach(g, eyeAt, 1);
/** 막대 사이의 각 셋 (왼 팔꿈치, 오른 팔꿈치, 끝): 힘이 잘 전해지려면 30° ~ 150° */
export function angles(s) {
  const f = (p, a, b) => { const q = Math.abs(ang(p, a) - ang(p, b)) % 360; return q > 180 ? 360 - q : q; };
  return [f(s.P, [-ARM.base, 0], s.T), f(s.Q, [ARM.base, 0], s.T), f(s.T, s.P, s.Q)];
}
/** 말의 가운데를 피해 색을 읽는 자리: 가운데에서 11 옆 여덟 방향 가운데 막대 사이 각이 가장 좋은 곳 */
export function readAt([x, d], off = 11) {
  let best = null, m = -1;
  for (let q = 0; q < 360; q += 45) {
    const s = toEye(at([x, d], q, off)); if (!s) continue;
    const k = Math.min(...angles(s).map((v) => Math.min(v, 180 - v)));
    if (k > m) { m = k; best = s; }
  }
  return best;
}
/** 받침판: 크랭크 각(−90 내림 ~ 90 올림) → 올라간 높이, 앞뒤로 밀린 거리, 팔의 각, 막대의 각 */
export function raise(t) {
  const { M, r, rod, arm: L, stroke } = RAISE, C = at(M, t, r), y = C[1] + Math.sqrt(rod * rod - (C[0] - M[0]) ** 2), z = y - (M[1] - r + rod);
  const a = Math.asin((z - stroke / 2) / L), a0 = Math.asin(-stroke / 2 / L);
  return { z, d: L * (Math.cos(a) - Math.cos(a0)), arm: a / DEG, C, rod: ang(C, [M[0], y]) };
}
/** 놀이판: 크랭크 각 → 기운 각 (사람 쪽이 내려가면 −) */
export function board(t) {
  const { axis: P, joint: J, M, r, rod } = BOARD, R = Math.hypot(J[0] - P[0], J[1] - P[1]), C = at(M, t, r), E = meet(P, R, C, rod, 1);
  return { C, E, tilt: ang(P, E) - ang(P, J), rod: ang(C, E) };
}
/** 집게: 크랭크 각 → 지렛대의 각 (왼 막대 기준, 180° = 팔꿈치 쪽) */
export function jaw(t) {
  const { P, arm: L, M, r, rod } = JAW, C = at(M, t, r), E = meet(C, rod, P, L, 1);
  return { C, E, lever: ang(E, P), rod: ang(C, E) };
}
/** 밀판: 크랭크 각 → 고리의 d, 밀판 앞 끝의 d */
export function feed(t) {
  const { M, r, rod, h, reach: q } = FEED, C = at(M, t, r), d = C[0] + Math.sqrt(rod * rod - (h - C[1]) ** 2);
  return { C, d, edge: d - q, rod: ang(C, [d, h]) };
}
/** 놀이판 위의 점 (평평할 때의 [d, h]) → 기울었을 때의 [d, h] */
export function onBoard([d, h], tilt) {
  const [pd, ph] = BOARD.axis, c = Math.cos(tilt * DEG), s = Math.sin(tilt * DEG);
  return [pd + (d - pd) * c - (h - ph) * s, ph + (d - pd) * s + (h - ph) * c];
}
/** 노란 말 k번째(0 = 집는 자리)가 기다리는 자리 [x, d, h]. 0 ~ 2는 한 줄, 그 뒤는 쌓인 것 */
export function queue(k) {
  const { x, d, stack, disc } = FEED;
  return k < 2 ? [x, d + disc * k, BOARD.top] : [x, stack, BOARD.top + (k - 2) * PIECE.high];
}
/** 쟁반에 놓인 말의 자리 [x, d, h]. 0 ~ 4 뒷줄(작은 말), 5 ~ 8 앞줄(큰 말도 됨) */
export const tray = (n) => (n < 5 ? [-78 + n * 34, 214, 0] : [-71 + (n - 5) * 42, 250, 3.2]);

const home = toGrip([BOARD.x0, BOARD.d0 + 20]);
// 말: 0 ~ 4 노란 말(로봇), 5 ~ 9 흰 말(사람). [x, d, h, 기운 각]
export const REST = { a: home.a, b: home.b, raise: RAISE.up, jaw: JAW.open, board: BOARD.flat, feed: FEED.back,
  pieces: [...[0, 1, 2, 3, 4].map((k) => [...queue(k), 0]), ...[0, 1, 2, 3, 4].map((k) => [...tray(k), 0])] };
/** 모든 묶음: 이름 → { axis, p: 세계 좌표(받침 윗면이 0), a }. 각의 0은 축 x = +y, 축 y = +z, 축 z = +x */
export function poses(s = {}) {
  const q = { ...REST, ...s }, G = {};
  const L = raise(q.raise), top = (x, d) => [x, L.z, -d - L.d], side = ([d, h], x = 0) => [x, h, -d];
  const A = arm(q.a, q.b), J = jaw(q.jaw), B = board(q.board), F = feed(q.feed);
  G.plat = { axis: 'y', p: [0, L.z, -L.d], a: 0 };
  RAISE.h.forEach((h, i) => { G[`lift${i}`] = { axis: 'x', p: side([RAISE.d, h]), a: L.arm - 90 }; });
  G.crank1 = { axis: 'z', p: [...RAISE.M, 0], a: q.raise };
  G.rod1 = { axis: 'z', p: [...L.C, 0], a: L.rod };
  G.upL = { axis: 'y', p: top(-ARM.base, 0), a: q.a + 90 };
  G.upR = { axis: 'y', p: top(ARM.base, 0), a: q.b + 90 };
  G.barL = { axis: 'y', p: top(...A.P), a: A.l + 90 };
  G.barR = { axis: 'y', p: top(...A.Q), a: A.r + 90 };
  G.lever = { axis: 'y', p: top(...on(A.P, A.l, JAW.P)), a: A.l + J.lever + 90 };
  G.crank2 = { axis: 'y', p: top(...on(A.P, A.l, JAW.M)), a: A.l + q.jaw + 90 };
  G.rod2 = { axis: 'y', p: top(...on(A.P, A.l, J.C)), a: A.l + J.rod + 90 };
  G.board = { axis: 'x', p: side(BOARD.axis), a: B.tilt - 90 };
  G.crank4 = { axis: 'x', p: side(BOARD.M), a: q.board - 90 };
  G.rod4 = { axis: 'x', p: side(B.C), a: B.rod - 90 };
  G.slider = { axis: 'y', p: [0, 0, -F.d], a: 0 };
  G.crank3 = { axis: 'x', p: side(FEED.M), a: q.feed - 90 };
  G.rod3 = { axis: 'x', p: side(F.C), a: F.rod - 90 };
  q.pieces.forEach(([x, d, h, t = 0], i) => { G[`p${i}`] = { axis: 'x', p: [x, h, -d], a: t }; });
  return G;
}
