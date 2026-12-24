// 종이비행기 날리는 로봇의 막대 계산. 도면 생성기(tools/plane_launcher_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 자리 (f, h) (mm). f = 앞(비행기가 나가는 쪽), h = 돌림판 윗면에서 위로, s = 로봇의 왼쪽. 세계 좌표는 [−s, h + LIFT, −f]. 옆에서 본 각은 앞이 0°, 위가 90°
const DEG = Math.PI / 180;
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
const at = (p, a, r) => [p[0] + r * Math.cos(a * DEG), p[1] + r * Math.sin(a * DEG)];
const dist = (a, b) => Math.hypot(b[0] - a[0], b[1] - a[1]);

export const GAP = 39.2;                                         // 돌림판 아랫면과 바닥판 윗면 사이
export const LIFT = 5 + 3.2 + GAP + 1.6;                        // 뒤 발 5, 옆 받침과 바닥판, 틈, 돌림판
export const TILT = 10.1;                                       // 앞발이 높아 로봇 전체가 위를 보는 각
// 고무줄을 당기는 막대: 축, 이음 막대 핀까지, 손가락 끝까지, 크랭크 축, 크랭크, 이음 막대
export const ROCK = { P: [0, 44], b: 60, tip: 103, M: [100, 79], r: 30, rod: 100 };
export const DECK = 136.6;                                      // 판의 윗면
// 힘 조절: 아래 핀 둘, 팔 길이, 고무줄 기둥의 [앞, 옆] (막대가 가운데일 때), 서보 1의 [앞, 높이], 서보 팔, 이음 막대, 이음 막대가 걸린 자리(가운데일 때)
export const FORCE = { A: [[15, 44], [55, 44]], arm: 70, post: 25, side: 45, S: [150, 109], horn: 20, rod: 45, pin: 105, range: [18, 144] };
// 승강기: 맨 아래 가로대의 높이(가장 낮을 때), 칸 사이, 가장 높은 자리까지, 가로대에서 받침 윗면까지, 바퀴의 [옆, 높이, 앞뒤]
export const RACK = { low: 21, pitch: 40, travel: 140, top: 15.6, wheel: [44.8, 159, -151.2] };
// 돌림판: 서보 2의 축 [앞, 옆], 팔, 막대, 바닥의 핀 [앞, 옆]
export const TURN = { S: [-70, 70], horn: 30, rod: 70, pin: [-85, 0], max: 18 };
// 고무줄이 걸리는 높이, 손가락 사이의 반, 비행기 홈의 앞 벽이 놓이는 자리 [앞], 손가락 끝이 이 각보다 숙으면 고무줄을 놓음
export const BAND = { h: 138.2, finger: 4.8, wall: -36.5, release: 24.2 };
export const FORCES = 16, AIMS = 16;

/** 크랭크 각 m (°) → 막대의 각 a (위 = 0, 앞으로 +), 이음 막대 핀 B, 크랭크 핀 C, 손가락 끝 T */
export function rocker(m) {
  const { P, b, tip, M, r, rod } = ROCK, C = at(M, m, r), d = dist(P, C);
  const u = ang(P, C) + Math.acos((b * b + d * d - rod * rod) / (2 * b * d)) / DEG;
  return { a: 90 - u, B: at(P, u, b), C, T: at(P, u, tip) };
}
/** 기둥이 가운데에서 앞으로 x 간 자리 → 팔의 각(위 = 90), 막대가 내려간 높이 */
export function carrier(x) { const u = Math.acos(x / FORCE.arm) / DEG; return { u, dh: FORCE.arm * (Math.sin(u * DEG) - 1) }; }
/** 서보 1의 각 q (°. 0 = 팔이 뒤를 봄, + = 아래로 내려감) → 기둥이 간 자리 x, 팔 끝 H, 핀 K */
export function force(q) {
  const { S, horn, rod, pin, A, arm } = FORCE, H = at(S, 180 + q, horn), h0 = A[0][1] + arm;
  let lo = -30, hi = 30;                                         // 팔 끝에서 핀까지가 막대 길이와 같은 자리
  for (let i = 0; i < 40; i++) { const x = (lo + hi) / 2, c = carrier(x); if (dist([pin + x, h0 + c.dh], H) > rod) lo = x; else hi = x; }
  const c = carrier(lo);
  return { x: lo, ...c, H, K: [pin + lo, h0 + c.dh] };
}
/** 크랭크 각 m (°), 기둥의 앞뒤 자리 post → 고무줄 가운데의 앞뒤 자리. 손가락이 걸고 있지 않으면 post */
export function band(m, post) {
  const k = ((m % 360) + 360) % 360, back = k < DEAD[0] || k > DEAD[1], { a } = rocker(m), edge = ROCK.tip * Math.sin(a * DEG);
  if (back) return a > -BAND.release ? Math.min(post, edge - 1.5) : post;      // 뒤로 당기는 동안
  return a < BAND.release ? Math.max(post, edge + 1.5) : post;                  // 앞으로 돌아오며 밀다가, 앞에서 밑으로 지나감
}
const solve = (f, lo, hi) => { for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (f(m) < 0) lo = m; else hi = m; } return lo; };
/** 기둥이 x에 오게 하는 서보 1의 각 */
export const forceAngle = (x) => solve((q) => force(q).x - x, 0, 150);
/** 돌림판 각 t (°, 위에서 보아 왼쪽으로 +) → 서보 2의 각, 팔 끝, 바닥의 핀 (모두 돌림판에서 본 [앞, 옆]) */
export function turn(t) {
  const { S, horn, rod, pin } = TURN, c = Math.cos(t * DEG), s = Math.sin(t * DEG);
  const Q = [pin[0] * c + pin[1] * s, -pin[0] * s + pin[1] * c], d = dist(S, Q);
  const u = ang(S, Q) - Math.acos((horn * horn + d * d - rod * rod) / (2 * horn * d)) / DEG;
  return { u, H: at(S, u, horn), Q };
}
// 막대가 곧게 서는 크랭크 각 (조립 자세)
export const CRANK0 = solve((m) => -rocker(m).a, 20, 160);

// 막대가 가장 뒤, 가장 앞에 있는 크랭크 각
const DEAD = (() => { let lo = 0, hi = 0; for (let m = 0; m < 360; m++) { if (rocker(m).a < rocker(lo).a) lo = m; if (rocker(m).a > rocker(hi).a) hi = m; } return [lo, hi]; })();

export const REST = { crank: CRANK0, force: 0, rack: 1, turn: 0 };
/** 모든 묶음: 이름 → { axis, in: 붙어 있는 묶음, p: 세계 좌표, a }. crank (°), force = 기둥이 가운데에서 앞으로 간 거리, rack 0 가장 낮음 ~ 1 가장 높음, turn (°) */
export function poses(s = {}) {
  const q = { ...REST, ...s }, R = rocker(q.crank), F = force(forceAngle(q.force)), c0 = REST.force, U = turn(q.turn);
  const g = (p, a = 0, dz = 0) => ({ axis: 'x', in: 'turn', p: [-dz, p[1] + LIFT, -p[0]], a });
  const Y = (p, a, h = 0) => ({ axis: 'y', in: 'turn', p: [-p[1], h + LIFT, -p[0]], a });
  const [ws, wh, wf] = RACK.wheel, W = (k) => ({ axis: 'z', in: 'turn', p: [-k * ws, wh + LIFT, -wf], a: k * (q.rack - 1) * RACK.travel / 24.5 / DEG });
  return {
    turn: { axis: 'y', p: [0, LIFT, 0], a: q.turn },
    rock: g(ROCK.P, -R.a), crank: g(ROCK.M, q.crank - 90), rod: g(R.C, ang(R.C, R.B) - 90),
    armA: g(FORCE.A[0], F.u - 90), armB: g(FORCE.A[1], F.u - 90),
    slide: g([q.force - c0, F.dh]),
    horn1: g(FORCE.S, ang(FORCE.S, F.H) - 90), rod1: g(F.H, ang(F.H, F.K) - 90),
    rack: g([0, RACK.travel * (q.rack - 1)]),
    wheelL: W(1), wheelR: W(-1),
    horn2: Y(TURN.S, U.u), rod2: Y(U.H, ang(U.H, U.Q)),
  };
}
