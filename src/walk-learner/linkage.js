// 걸음을 스스로 배우는 로봇의 막대 계산. 도면 생성기(tools/walk_learner_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 자리 (f, h) (mm). f = 로봇의 앞, h = 땅에서 위로. 세계 좌표는 [−왼쪽, h, −f]. 옆에서 본 각은 앞이 0°, 위가 90°
//   몸에 달린 것은 모두 몸이 반듯할 때의 자리로 적는다. 몸은 뒤 굴림대 축을 가운데로 기운다
const DEG = Math.PI / 180;
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
const at = (p, a, r) => [p[0] + r * Math.cos(a * DEG), p[1] + r * Math.sin(a * DEG)];
/** 두 원이 만나는 점 가운데 앞쪽(side = 1) 또는 뒤쪽 */
function meet(a, ra, b, rb, side = 1) {
  const d = Math.hypot(b[0] - a[0], b[1] - a[1]), k = (ra * ra - rb * rb + d * d) / (2 * d), h = Math.sqrt(Math.max(0, ra * ra - k * k));
  const ux = (b[0] - a[0]) / d, uy = (b[1] - a[1]) / d, [p, r] = [1, -1].map((s) => [a[0] + k * ux - s * h * uy, a[1] + k * uy + s * h * ux]);
  return (p[0] > r[0]) === (side > 0) ? p : r;
}
// 굴림대: 뒤 축 · 앞 축, 반지름
export const ROLL = { R: [-45, 15], F: [40, 15], r: 15 };
// 팔: 위팔, 팔꿈치에서 발 가운데까지, 고무발 반지름, 서보 2의 크랭크(팔꿈치 위로 남은 막대와 같음)
export const ARM = { a: 70, b: 70, foot: 25, crank: 30 };
// 자세 25가지: 위팔 각 = a0 − da·i (0 ~ 4), 발 막대가 앞으로 기운 각 = c0 − dc·j (0 ~ 4)
export const GRID = { a0: 20, da: 10.5, c0: 28, dc: 12, n: 5 };
// 어깨 받침: 뒤 축(위아래 30 간격 가운데 아래 것), 나란한 팔, 앞 축에서 어깨까지 [앞, 위], 모터 4의 축, 크랭크, 막대, 막대가 걸린 자리(앞 축에서 [앞, 위]), 멈춤턱에 닿는 크랭크 각 [낮게, 높게]
export const LIFT4 = { P: [-50, 84.6], gap: 30, arm: 40, S: [55, 15], M: [-5, 91.2], r: 10, rod: 30, Q: [10, 30], stop: [-102, 102] };
// 바퀴 틀: 앞 축, 막대가 걸린 자리와 바퀴 축까지 (틀이 반듯할 때), 바퀴 반지름, 모터 3의 축, 크랭크, 막대, 멈춤턱에 닿는 크랭크 각 [올림, 내림]
export const WHEEL = { W: [50, 40], Q: [-110, -10], axle: [-45, -15], r: 25, M: [-65, 50], c: 10, rod: 20, stop: [78, 282] };

/** 어깨 받침 k (0 낮게 ~ 1 높게) → 크랭크 핀 C, 막대가 걸린 자리 Q, 나란한 팔의 각 t, 앞 축 J (아래), 어깨 S */
export function shoulder(k) {
  const { P, arm, S, M, r, rod, Q, stop } = LIFT4, m = stop[0] + (stop[1] - stop[0]) * k, C = at(M, m, r);
  // Q는 뒤 축에서 [Q]만큼 옮긴 점을 가운데로 하는 반지름 arm의 원 위에 있다
  const q = meet([P[0] + Q[0], P[1] + Q[1]], arm, C, rod, 1), J = [q[0] - Q[0], q[1] - Q[1]];
  return { m, C, Q: q, rod: ang(C, q), t: ang(P, J), J, S: [J[0] + S[0], J[1] + S[1]] };
}
/** 바퀴 틀 k (0 올림 ~ 1 내림) → 크랭크 핀 C, 막대가 걸린 자리 Q, 틀이 기운 각 t, 바퀴 축 A */
export function frame(k) {
  const { W, Q, axle, M, c, rod, stop } = WHEEL, m = stop[0] + (stop[1] - stop[0]) * k, C = at(M, m, c), l = Math.hypot(...Q), a = [W, l, C, rod];
  const p = meet(...a, 1), r = meet(...a, -1), q = p[1] < r[1] ? p : r;      // 막대는 늘 핀 아래로 내려감
  const t = (((ang(W, q) - ang([0, 0], Q)) % 360) + 540) % 360 - 180;
  const co = Math.cos(t * DEG), si = Math.sin(t * DEG);
  return { m, C, Q: q, rod: ang(C, q), t, A: [W[0] + axle[0] * co - axle[1] * si, W[1] + axle[0] * si + axle[1] * co] };
}
/** 자세 칸 (i, j) → 두 서보 각 { a: 위팔, c: 발 막대 } */
export const servo = (i, j) => ({ a: GRID.a0 - GRID.da * i, c: GRID.c0 - GRID.dc * j });
/** 팔꿈치 E, 발 가운데 F, 발 막대 위 끝 T, 서보 2 크랭크 핀 C */
export function arm(S, a, c) {
  const E = at(S, a, ARM.a), up = 90 + c;
  return { S, E, F: at(E, up + 180, ARM.b), T: at(E, up, ARM.crank), C: at(S, up, ARM.crank) };
}
/** 뒤 굴림대 축에서 본 점 p가 반지름 r로 땅에 닿을 때까지 몸이 기우는 각 (이미 떠 있으면 0) */
function lean(p, r) {
  if (p[1] >= r) return 0;
  const x = p[0] - ROLL.R[0], y = p[1] - ROLL.R[1];
  return Math.asin((r - ROLL.R[1]) / Math.hypot(x, y)) / DEG - Math.atan2(y, x) / DEG;
}
/** 자세 → 어깨, 틀, 팔, 몸이 기운 각과 받치는 것 */
export function stand(s) {
  const L = shoulder(s.h), W = frame(s.w), R = arm(L.S, s.a, s.c), f = lean(R.F, ARM.foot), w = lean(W.A, WHEEL.r), tilt = Math.max(0, f, w);
  return { L, W, R, tilt, on: tilt === 0 ? 'roller' : f >= w ? 'foot' : 'wheel' };
}
/** 몸이 기울었을 때 몸의 점 p가 있는 자리 (뒤 굴림대 축이 x만큼 나아갔을 때) */
export function ground(p, tilt, x = 0) {
  const c = Math.cos(tilt * DEG), n = Math.sin(tilt * DEG), u = p[0] - ROLL.R[0], v = p[1] - ROLL.R[1];
  return [ROLL.R[0] + x + u * c - v * n, ROLL.R[1] + u * n + v * c];
}
/** 발이 땅에 닿아 있으면 구르지 않는 동안 그대로인 값, 아니면 null. 한 동작에 나아간 거리 = 앞의 값 − 뒤의 값 (잘게 나누어 더함) */
export function grip(s) {
  const q = stand(s);
  return q.on === 'foot' ? ground(q.R.F, q.tilt)[0] + ARM.foot * (s.c + q.tilt) * DEG : null;
}

export const REST = { x: 0, ...servo(2, 2), h: 0, w: 0, wheel: 0 };
/** 모든 묶음: 이름 → { axis, in: 붙어 있는 묶음, p: 세계 좌표 (몸이 반듯할 때), a }. 각의 0은 위(+y) */
export function poses(s = {}) {
  const q = { ...REST, ...s }, { L, W, R, tilt } = stand(q), roll = -q.x / ROLL.r / DEG;
  const g = (p, a = 0, n = 'body') => ({ axis: 'x', in: n, p: [0, p[1], -p[0]], a });
  return {
    body: { axis: 'x', p: [0, ROLL.R[1], -(ROLL.R[0] + q.x)], a: tilt },
    rollR: g(ROLL.R, roll), rollF: g(ROLL.F, roll),
    crank4: g(LIFT4.M, L.m - 90), rod4: g(L.C, L.rod - 90),
    armU: g([LIFT4.P[0], LIFT4.P[1] + LIFT4.gap], L.t - 90), armD: g(LIFT4.P, L.t - 90),
    lift: g(L.J), upper: g(L.S, q.a - 90), crank2: g(L.S, q.c), link: g(R.C, q.a - 90), foot: g(R.E, q.c),
    crank3: g(WHEEL.M, W.m - 90), rod3: g(W.C, W.rod - 90), frame: g(WHEEL.W, W.t), wheels: g(W.A, W.t + q.wheel),
  };
}
