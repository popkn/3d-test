// 창고 정리하는 로봇의 막대 계산. 도면 생성기(tools/warehouse_sorter_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 자리 (f, h, s) (mm). f = 통로를 따라 로봇의 앞, h = 바닥판 윗면에서 위로, s = 로봇의 왼쪽. 세계 좌표는 [−s, h + LIFT, −f]
//   옆에서 본 각은 앞이 0°, 위가 90°. 포크가 보는 쪽은 왼쪽 0°, 앞 90°, 오른쪽 180°
const DEG = Math.PI / 180;
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
const at = (p, a, r) => [p[0] + r * Math.cos(a * DEG), p[1] + r * Math.sin(a * DEG)];
/** 두 원이 만나는 점 가운데 위쪽 (a가 b보다 왼쪽일 때) */
function meet(a, ra, b, rb) {
  const d = Math.hypot(b[0] - a[0], b[1] - a[1]), k = (ra * ra - rb * rb + d * d) / (2 * d), q = ra * ra - k * k;
  if (q < 0) return null;
  const h = Math.sqrt(q), ux = (b[0] - a[0]) / d, uy = (b[1] - a[1]) / d;
  const [p, r] = [1, -1].map((s) => [a[0] + k * ux - s * h * uy, a[1] + k * uy + s * h * ux]);
  return p[1] > r[1] ? p : r;
}
export const LIFT = 13.1;                                     // 땅에서 바닥판 윗면까지
// 차체: 바퀴 축 [f, h] (차체 원점에서), 바퀴 반지름, 차체 원점이 서는 두 자리 (멈춤턱)
export const CAR = { axle: [-65, 25], r: 25, rear: -38, front: 32 };
// 승강: 고정 축 [f, h] (위 팔), 두 팔의 간격, 팔, 막대가 걸린 자리, 서보 축, 크랭크, 막대, 팔 앞 축에서 포크 축까지, 팔 앞 축에서 포크 받침 바닥까지
export const RAISE = { R: [-90, 100], gap: 20, arm: 100, hole: 50, S: [-45, 65], r: 20, rod: 35, axis: 5, base: 29, low: -90, high: 90 };
// 포크: 크랭크, 막대, 멈춤턱에 닿은 크랭크 각 (당김 · 뻗음, 죽은점을 조금 지나 멈춤), 받침 바닥에서 포크 윗면까지, 막대 핀에서 상자 가운데까지
export const FORK = { r: 30, rod: 45, back: -16.3, out: 196.3, seat: 73, box: 11.1 };
// 선반: 열의 가운데 f [뒤, 앞], 상자 가운데 s, 레일 윗면 [1층, 2층], 상자의 발, 높이, 폭
export const SHELF = { cols: [-30, 40], rail: [166.6, 236.6], foot: 2.8 };
export const BOX = { w: 48, d: 48, h: 42.9 };

/** 승강 서보 각 t (−90 ~ 90) → 팔의 각, 크랭크 핀 C, 막대가 걸린 자리 Q, 앞 축 F, 포크 받침 바닥의 높이 T, 포크 축의 f (차체 원점에서) */
export function lift(t) {
  const { R, arm, hole, S, r, rod, axis, base } = RAISE, C = at(S, t, r), Q = meet(R, hole, C, rod), a = ang(R, Q), F = at(R, a, arm);
  return { a, C, Q, F, rod: ang(C, Q), T: F[1] + base, axis: F[0] + axis };
}
const LOW = lift(RAISE.low).T;
/** 가장 낮은 자리에서 h만큼 올리는 서보 각 */
export function servoFor(h) {
  let a = RAISE.low, b = RAISE.high;
  for (let i = 0; i < 50; i++) { const m = (a + b) / 2; if (lift(m).T - LOW < h) a = m; else b = m; }
  return (a + b) / 2;
}
export const TOP = lift(RAISE.high).T - LOW;
/** 층 (0 · 1), 상자를 들었는지 → 올린 높이 */
export const LEVEL = [[0, TOP - 70], [70, TOP]];
/** 포크 크랭크 각 (0 = 끝까지 당김, 180 = 끝까지 뻗음) → 핀 C [앞으로, 옆으로], 막대의 각, 포크 핀까지의 거리 */
export function fork(c) {
  const { r, rod } = FORK, C = [-r * Math.cos(c * DEG), r * Math.sin(c * DEG)], v = C[0] + Math.sqrt(rod * rod - C[1] * C[1]);
  return { C, v, rod: Math.atan2(-C[1], v - C[0]) / DEG };
}
export const REACH = fork(FORK.out).v + FORK.box;             // 상자를 놓는 자리의 가운데 s
/** 상자의 밑면이 받침 바닥에서 h에 있을 때 서보 각 (선반에 닿는 순간) */
const touchAt = (fl) => servoFor(SHELF.rail[fl] + SHELF.foot - FORK.seat - LOW);
/** 칸 0 ~ 5 (1층 왼쪽 뒤, 왼쪽 앞, 오른쪽, 2층 같은 차례) → 상자 자리 [f, h, s, 보는 쪽] */
export function cell(i) {
  const fl = i > 2 ? 1 : 0, c = i % 3, x = c === 1 ? CAR.front : CAR.rear;
  return [x + lift(touchAt(fl)).axis, SHELF.rail[fl] + SHELF.foot, c === 2 ? -REACH : REACH, c === 2 ? 180 : 0];
}
/** 칸 앞에 서는 자세: 차체 원점, 포크가 보는 쪽, 층 */
export const stand = (i) => ({ x: i % 3 === 1 ? CAR.front : CAR.rear, turn: i % 3 === 2 ? 180 : 0, floor: i > 2 ? 1 : 0 });

export const REST = { x: CAR.rear, t: RAISE.low, turn: 0, c: FORK.back, boxes: [0, 3, 1, 4, 2].map(cell) };
/** 지금 자세에서 포크가 문 상자의 자리 */
export function carried(s) {
  const L = lift(s.t), v = fork(s.c).v + FORK.box, a = s.turn * DEG;
  return [s.x + L.axis + v * Math.sin(a), L.T + FORK.seat, v * Math.cos(a), s.turn];
}
/** 모든 묶음: 이름 → { axis, p: 세계 좌표(바닥판 윗면이 0), a }. 각의 0은 축 x = +y, 축 y = +z */
export function poses(s = {}) {
  const q = { ...REST, ...s }, G = {}, L = lift(q.t), K = fork(q.c), side = ([f, h]) => [0, h, -(f + q.x)];
  const up = (v, w = 0) => { const a = q.turn * DEG; return [-(v * Math.cos(a) - w * Math.sin(a)), L.T, -(q.x + L.axis) - (v * Math.sin(a) + w * Math.cos(a))]; };
  const yaw = (b) => -90 - q.turn + b;
  G.car = { axis: 'y', p: [0, 0, -q.x], a: 0 };
  G.wheels = { axis: 'x', p: side(CAR.axle), a: -q.x / CAR.r / DEG };
  G.crank1 = { axis: 'x', p: side(RAISE.S), a: q.t - 90 };
  G.rod1 = { axis: 'x', p: side(L.C), a: L.rod - 90 };
  for (const [k, d] of [['armU', 0], ['armD', RAISE.gap]]) G[k] = { axis: 'x', p: side([RAISE.R[0], RAISE.R[1] - d]), a: L.a - 90 };
  G.lift = { axis: 'y', p: side([L.axis, L.T]), a: 0 };
  G.turn = { axis: 'y', p: up(0), a: yaw(0) };
  G.crank3 = { axis: 'y', p: up(0), a: yaw(180 - q.c) };
  G.rod3 = { axis: 'y', p: up(K.C[0], -K.C[1]), a: yaw(K.rod) };
  G.slide = { axis: 'y', p: up(K.v), a: yaw(0) };
  q.boxes.forEach(([f, h, y, a], i) => { G[`b${i}`] = { axis: 'y', p: [-y, h, -f], a: -90 - a }; });
  return G;
}
