// 걸음을 바꾸는 말의 막대 계산. 도면 생성기(tools/walking_horse_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 옆에서 본 좌표 = [앞쪽 거리 f(= −z), 높이 y], 뒤에서 본 좌표 = [왼쪽 거리 w(= −x), 높이 y] (mm). 각은 가로축에서 위쪽으로 + (°)
const DEG = Math.PI / 180;
const at = ([x, y], a, u, v = 0) => { const c = Math.cos(a * DEG), s = Math.sin(a * DEG); return [x + c * u - s * v, y + s * u + c * v]; };
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
/** 두 원이 만나는 점. s = a → b를 볼 때 왼쪽(+1) · 오른쪽(−1) */
function meet(a, ra, b, rb, s) {
  const d = dist(a, b), k = (ra * ra - rb * rb + d * d) / (2 * d), h = Math.sqrt(Math.max(0, ra * ra - k * k));
  const ux = (b[0] - a[0]) / d, uy = (b[1] - a[1]) / d;
  return [a[0] + k * ux - s * h * uy, a[1] + k * uy + s * h * ux];
}

// ── 크랭크축 2개 (뒤 · 앞). center = 가운데 핀, r = 다리 핀
export const AXLE = { y: 140.6, rear: -125, front: 35, center: 10, r: 20 };
/** 걸음: 같은 쪽 뒷다리 크랭크가 앞다리보다 앞선 각 (°) */
export const GAITS = { walk: 90, trot: 180, pace: 0 };

// ── 다리 (motormech L6). 크랭크축에서 잰 자리
export const LEG = { P0: [55, -30], P1: [50, 30], coupler: 60, end: 90, stay: 30, knee: 30, thigh: 50, foot: 146 };
export function leg(axis, deg) {
  const S = [axis, AXLE.y], P0 = [axis + LEG.P0[0], AXLE.y + LEG.P0[1]], P1 = [axis + LEG.P1[0], AXLE.y + LEG.P1[1]];
  const C = at(S, deg, AXLE.r), Q = meet(C, LEG.coupler, P0, LEG.stay, 1), cp = ang(C, Q), P = at(C, cp, LEG.end), E = meet(P1, LEG.knee, P, LEG.thigh, 1), lg = ang(E, P);
  return { C, Q, P, E, P0, P1, cp, rk: ang(P0, Q), leg: lg, ou: ang(P1, E), foot: at(E, lg, LEG.foot) };
}

// ── 목: 앞 크랭크축 가운데 핀 → 미는 막대 → 목. 나란한 막대가 머리 받침을 늘 수평으로 잡음
export const NECK = { axis: [125, 190.2], lever: 50, rod: 70, top: 90, side: 20 };
export function neck(pin) {
  const K = meet(pin, NECK.rod, NECK.axis, NECK.lever, -1), a = ang(K, NECK.axis);
  return { K, neck: a, rod: ang(pin, K), H: at(NECK.axis, a, NECK.top) };
}
// 고개 서보 축 = 머리 받침 핀에서 [앞, 위]
export const HEAD = { servo: [5, 74], max: 30 };

// ── 꼬리 (motormech S1): 핀이 홈을 밀어 한쪽으로는 천천히, 반대쪽으로는 빠르게. 뒤에서 본 좌표
export const TAIL = { S: [0, 135.6], P: [0, 180.6], r: 20, slot: 7.5 };
export function tail(deg) {
  const crank = -90 - deg, C = at(TAIL.S, crank, TAIL.r);
  return { crank, C, tail: ang(TAIL.P, C) + Math.asin(TAIL.slot / dist(TAIL.P, C)) / DEG };
}

/** 모든 묶음의 자리: 이름 → [면('side' | 'back' | 'yaw'), 축의 자리, 각]. cam = 크랭크축이 돈 각 (앞으로 걷는 쪽 +), drift = 잇는 막대를 뺐을 때 뒤 축이 더 돈 각 */
export function poses({ cam = 0, gait = GAITS.walk, drift = 0, tail: td = 0, turn = 0 } = {}) {
  const P = {}, back = cam + drift, F = [AXLE.front, AXLE.y], B = [AXLE.rear, AXLE.y];
  P.frontAxle = ['side', F, cam]; P.rearAxle = ['side', B, back]; P.rearArm = ['side', B, back + gait];
  for (const [k, axis, a] of [['FL', AXLE.front, cam + 90], ['FR', AXLE.front, cam - 90], ['BL', AXLE.rear, back + gait + 90], ['BR', AXLE.rear, back + gait - 90]]) {
    const g = leg(axis, a);
    P[`coupler${k}`] = ['side', g.C, g.cp]; P[`stay${k}`] = ['side', g.P0, g.rk]; P[`leg${k}`] = ['side', g.E, g.leg]; P[`knee${k}`] = ['side', g.P1, g.ou];
  }
  const pin = at(F, cam, AXLE.center), n = neck(pin), t = tail(td);
  P.tie = ['side', pin, 0];
  P.neckRod = ['side', pin, n.rod]; P.neck = ['side', NECK.axis, n.neck]; P.neckSide = ['side', [NECK.axis[0] + NECK.side, NECK.axis[1]], n.neck];
  P.head = ['side', n.H, 0]; P.face = ['yaw', [n.H[0] + HEAD.servo[0], n.H[1] + HEAD.servo[1]], turn];
  P.tailCrank = ['back', TAIL.S, t.crank]; P.tail = ['back', TAIL.P, t.tail];
  return P;
}
