// 병뚜껑 여는 로봇의 막대 계산. 도면 생성기(tools/bottle_opener_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 위에서 본 좌표 = [x, z] (손 메커니즘 B3의 좌표, z = 앞쪽 거리), 앞에서 본 좌표 = [x, y]. x는 화면 오른쪽(+). 로봇의 옆 자리 X = XC − x (mm, °)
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
export const XC = 85;

// ── 뚜껑 손 (combo B3): 서보 1이 막대 2개로 두 팔을 오므린다. 바퀴 3개가 뚜껑을 돌린다
export const HAND = { S: [35, 0], L: [0, -30], R: [0, 30], barL: 30, barR: 20, holdL: 40, holdR: 20, open: 132.8, close: 150.8, wheels: { M1: [95, 0], M2: [65, 5], M3: [125, 5] }, r: 25 };
export function hand(s1) {
  const A = at(HAND.S, s1, -20), B = at(HAND.S, s1, 20);
  const P = meet(A, HAND.barL, HAND.L, HAND.holdL, 1), Q = meet(B, HAND.barR, HAND.R, HAND.holdR, -1);
  const armL = ang(HAND.L, P), armR = ang(HAND.R, Q);
  return { A, B, armL, armR, barL: ang(A, P), barR: ang(B, Q), M1: at(HAND.L, armL, 95, 0), M2: at(HAND.R, armR, 65, 5), M3: at(HAND.R, armR, 125, 5) };
}
// ── 병 손: 서보 2가 턱을 당겨 병을 받침에 누른다
export const JAW = { S: [155, 0], P: [160, -25], bar: 30, hold: 30, tip: 60, open: 184, close: 175.1 };
export function jaw(s2) {
  const A = at(JAW.S, s2, 20), Q = meet(A, JAW.bar, JAW.P, JAW.hold, -1), a = ang(Q, JAW.P);
  return { A, Q, bar: ang(A, Q), jaw: a, tip: at(JAW.P, a, -JAW.tip) };
}
// ── 올리기와 밀기: 양축 모터 하나. 앞에서 본 [x, y]. t = 밀기 핀의 각 (start에서 시작해 늘어나는 쪽으로 돎)
export const AXLE = { S: [125, 85.6], r: 20, ecc: Math.hypot(10, 10), camR: 20.3, lead: 135, start: 147 };
/** 캠(핀보다 lead 앞선 원판)이 아래 팔 밑면을 밀어 올린다. 팔 끝에서 받침까지 top */
export const LIFT = { P: [195, 110.6], side: 30, arm: 100, half: 4, top: 75.6 };
export function lift(cam) {
  const c = at(AXLE.S, cam, AXLE.ecc), x = LIFT.P[0] - c[0], y = c[1] - LIFT.P[1];
  const a = Math.atan2(y, x) / DEG + Math.asin((AXLE.camR + LIFT.half) / Math.hypot(x, y)) / DEG;
  return { cam: c, a, end: at(LIFT.P, 180 - a, LIFT.arm) };
}
/** 밀개: 홈 팔(S1) → 막대 → 흔들 막대. face = 뚜껑에 닿는 면의 자리(흔들 막대에서 옆으로) */
export const SWEEP = { P: [140, 30.6], arm: 90, slot: -7.5, rod: 60, R: [85, 180.6], low: 50, up: 100, face: 10.6 };
export function sweep(t) {
  const C = at(AXLE.S, t, AXLE.r), a = ang(SWEEP.P, C) + Math.asin(SWEEP.slot / dist(SWEEP.P, C)) / DEG;
  const U = at(SWEEP.P, a, SWEEP.arm), Q = [1, -1].map((s) => meet(U, SWEEP.rod, SWEEP.R, SWEEP.low, s)).sort((m, n) => m[1] - n[1])[0];
  const b = ang(Q, SWEEP.R);
  return { C, arm: a, U, Q, rod: ang(U, Q), rocker: b, tip: at(SWEEP.R, b, SWEEP.up, SWEEP.face) };
}

// ── 병과 뚜껑. x = 병 가운데, neck = 받침 윗면에서 병목 끝까지, hub = 병목 끝에서 뚜껑 원판까지(허브), rise = 나사가 다 풀릴 때까지 뚜껑이 올라가는 높이, r = 뚜껑 반지름
export const BOTTLE = { x: 94.3, z: -0.9, neck: 62, hub: 5.3, rise: 1.7, r: 20.3 };
/** 뚜껑이 미끄러지는 비탈(30°). O = 꺾쇠의 모서리, n = 모서리에서 레일 윗면까지, stop = 뚜껑이 멈추는 자리(비탈을 따라 잰 값) */
export const SLOPE = { O: [-24, 204.6], deg: 30, n: 6.6, stop: 50.2 };
const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), mix = (a, b, k) => a + (b - a) * clamp(k, 0, 1);

/** 뚜껑 원판 밑면의 가운데와 기울기. cam = 돌아간 각(0 ~ 360), 밀개가 닿으면 병목에서 비탈로 넘어간다 */
function capPose(cam, neck, lifted, lead) {
  const rest = [[neck[0], neck[1] + lifted], 0];
  if (lead !== AXLE.lead) return rest;      // 실험: 병이 낮아 밀개가 헛지나간다
  const face = (c) => sweep(AXLE.start + c).tip[0], pushed = (c) => face(c) - BOTTLE.r - 1.4;
  const [T0, T1, T2] = [100, 150, 200];     // 이 사이에 밀고, 미끄러진다
  if (cam <= T0) return rest;
  const c = Math.min(cam, T1), x = Math.min(neck[0], pushed(c)), a = SLOPE.deg, s30 = Math.sin(a * DEG), c30 = Math.cos(a * DEG);
  const on = (s) => [SLOPE.O[0] + s * c30 - (SLOPE.n + 0.1) * s30, SLOPE.O[1] + s * s30 + (SLOPE.n + 0.1) * c30];
  const x0 = 86, k = clamp((x0 - x) / 14, 0, 1);
  if (k <= 0) return [[x, neck[1] + BOTTLE.rise], 0];
  const s1 = (x + (SLOPE.n + 0.1) * s30 - SLOPE.O[0]) / c30, flat = lift(AXLE.start + c + AXLE.lead).end[1] + LIFT.top + BOTTLE.neck + BOTTLE.hub + BOTTLE.rise;
  const tilt = a * k, land = on(s1), y = mix(flat, land[1], k) + 2 * Math.sin(Math.PI * k);
  if (cam <= T1 && k < 1) return [[x, y], tilt];
  return [on(mix(s1, SLOPE.stop, ((cam - T1) / (T2 - T1)) ** 2)), a];
}

/** 모든 묶음의 자리: 이름 → [면('back' = 앞뒤로 선 면 | 'yaw' = 위에서 본 면), 축의 자리, 각].
 *  hand = 뚜껑 손 서보, jaw = 병 손 서보, spin = 바퀴가 돈 각, off = 뚜껑이 풀린 정도(0 ~ 1), cam = 올리고 미는 축이 돈 각 */
export function poses({ hand: s1 = HAND.open, jaw: s2 = JAW.open, spin = 0, off = 0, cam = 0, same = false } = {}) {
  const P = {}, h = hand(s1), j = jaw(s2), lead = same ? AXLE.lead - 90 : AXLE.lead, t = AXLE.start + cam;
  const flat = (name, [x, z], a) => { P[name] = ['yaw', [z, XC - x], a - 90]; };
  const up = (name, [x, y], a) => { P[name] = ['back', [x - XC, y], a]; };
  flat('horn1', HAND.S, s1); flat('barL', h.A, h.barL); flat('barR', h.B, h.barR); flat('armL', HAND.L, h.armL); flat('armR', HAND.R, h.armR);
  flat('wheel1', h.M1, h.armL + spin); flat('wheel2', h.M2, h.armR + spin); flat('wheel3', h.M3, h.armR + spin);
  flat('horn2', JAW.S, s2); flat('barJ', j.A, j.bar); flat('jaw', JAW.P, j.jaw);
  const l = lift(t + lead), s = sweep(t), low = lift(AXLE.start + AXLE.lead), dx = BOTTLE.x - low.end[0];
  up('crank', AXLE.S, t);      // 캠도 이 묶음에 있음 (핀보다 lead 앞섬)
  up('liftLow', LIFT.P, 180 - l.a); up('liftUp', [LIFT.P[0], LIFT.P[1] + LIFT.side], 180 - l.a); up('table', l.end, 0);
  const foot = [l.end[0] + dx, l.end[1] + LIFT.top];
  up('bottle', foot, 0);
  const [q, tilt] = capPose(((cam % 360) + 360) % 360 || (cam ? 360 : 0), [foot[0], foot[1] + BOTTLE.neck + BOTTLE.hub], BOTTLE.rise * off, lead);
  up('cap', q, tilt);
  up('slotArm', SWEEP.P, s.arm); up('rod', s.U, s.rod); up('rocker', SWEEP.R, s.rocker);
  return P;
}
