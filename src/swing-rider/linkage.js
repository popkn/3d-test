// 그네 타는 로봇의 막대 계산. 도면 생성기(tools/swing_rider_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 자리 (f, h) (mm). f = 앞(흔들리는 쪽), h = 바닥에서 위로. 세계 좌표는 [−왼쪽, h, −f]. 옆에서 본 각은 앞이 0°, 위가 90°
//   그네에 달린 것은 모두 그네가 곧게 내린 때의 자리로 적는다. 그네는 축(AXLE)을 가운데로 흔들린다
const DEG = Math.PI / 180;
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
const at = (p, a, r) => [p[0] + r * Math.cos(a * DEG), p[1] + r * Math.sin(a * DEG)];

// 그네 축의 높이, 축에서 몸(엉덩이) 가운데까지, 가장 크게 흔들 수 있는 각
export const AXLE = 384.2, HIP = 214.4, SWING_MAX = 50;
const B = AXLE - HIP;                                           // 몸이 가운데 높이일 때 몸 가운데의 높이
// 다리 · 윗몸의 축 (몸 가운데에서 위로)과 움직이는 각
export const LIMB = { leg: -25, torso: 25, legMax: 34, torsoMax: 29 };
// 몸 올리기: 나란한 팔의 그네 쪽 축(몸 가운데에서 [앞, 위]) 둘, 팔 길이(뒤로 뻗음), 크랭크 축, 크랭크, 막대, 막대가 걸린 자리, 멈추는 크랭크 각 [내림, 올림]
export const LIFT = { P: [[-5, 25], [-5, -25]], arm: 30, M: [15, 10], r: 10, rod: 20, Q: [15, -10], stop: [-102, 102] };
// 멈추개: 크랭크 축 [앞, 높이], 고무 가운데 (크랭크 핀 쪽을 0°로 본 [앞, 위]), 고무 반지름, 크랭크 각 [올림: 뒤쪽 핀이 막대 옆에 닿음, 누름: 고무가 바닥 판에 닿음]
export const BRAKE = { M: [15, 69.8], C: [20, 0], r: 25, stop: [18, -75] };

/** 몸 올리기 k (0 내림 ~ 1 올림) → 크랭크 각 m, 핀 C, 막대가 걸린 자리 Q, 팔의 각 t, 몸이 옮겨 간 거리 d */
export function lift(k) {
  const { arm, M, r, rod, Q, stop } = LIFT, m = stop[0] + (stop[1] - stop[0]) * k, C = at([M[0], B + M[1]], m, r);
  const d = (t) => [arm - arm * Math.cos(t * DEG), arm * Math.sin(t * DEG)], q = (t) => [Q[0] + d(t)[0], B + Q[1] + d(t)[1]];
  let lo = -40, hi = 40;                                        // t가 커지면 몸이 올라가 막대가 짧아진다
  for (let i = 0; i < 40; i++) { const t = (lo + hi) / 2, p = q(t); if (Math.hypot(C[0] - p[0], C[1] - p[1]) > rod) lo = t; else hi = t; }
  return { m, C, Q: q(lo), rod: ang(C, q(lo)), t: 180 - lo, d: d(lo) };
}
/** 멈추개 k (0 올림 ~ 1 누름) → 크랭크 각 */
export const brake = (k) => BRAKE.stop[0] + (BRAKE.stop[1] - BRAKE.stop[0]) * k;
export const REST = { swing: 0, leg: 0, torso: 0, lift: 0, brake: 0 };
/** 모든 묶음: 이름 → { axis, in: 붙어 있는 묶음, p: 세계 좌표 (그네가 곧게 내린 때), a }. 각의 0은 위(+y). 그네 · 다리 · 윗몸의 각 = 프로그램 계산(calc/p.c)의 θ · q1 · q2 */
export function poses(s = {}) {
  const q = { ...REST, ...s }, L = lift(q.lift);
  const g = (p, a = 0, n = 'swing') => ({ axis: 'x', in: n, p: [0, p[1], -p[0]], a });
  const J = (i) => [LIFT.P[i][0], B + LIFT.P[i][1]], b = [L.d[0], B + L.d[1]];
  const R = lift(REST.lift).d, limb = (h) => [R[0], B + R[1] + h];      // 몸에 붙은 묶음은 몸이 조립 자세일 때의 자리로
  return {
    swing: { axis: 'x', p: [0, AXLE, 0], a: q.swing },
    crank: g([LIFT.M[0], B + LIFT.M[1]], L.m - 90), rod: g(L.C, L.rod - 90), armU: g(J(0), L.t - 90), armD: g(J(1), L.t - 90),
    body: g(b), leg: g(limb(LIMB.leg), q.leg, 'body'), torso: g(limb(LIMB.torso), q.torso, 'body'),
    brake: g(BRAKE.M, brake(q.brake) - 90),
  };
}
