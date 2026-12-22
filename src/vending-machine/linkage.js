// 작은 자판기의 막대 계산. 도면 생성기(tools/vending_machine_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 옆에서 본 좌표 = [앞쪽 거리 f(= −z), 높이 y], 뒤에서 본 좌표 = [왼쪽 거리 w(= −x), 높이 y] (mm). 각은 가로축에서 위쪽으로 + (°)
const DEG = Math.PI / 180;
const at = ([x, y], a, u, v = 0) => { const c = Math.cos(a * DEG), s = Math.sin(a * DEG); return [x + c * u - s * v, y + s * u + c * v]; };
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
/** 두 원이 만나는 점. s = a → b를 볼 때 왼쪽(+1) · 오른쪽(−1) */
function meet(a, ra, b, rb, s) {
  const d = dist(a, b), k = (ra * ra - rb * rb + d * d) / (2 * d), h = Math.sqrt(Math.max(0, ra * ra - k * k));
  const ux = (b[0] - a[0]) / d, uy = (b[1] - a[1]) / d;
  return [a[0] + k * ux - s * h * uy, a[1] + k * uy + s * h * ux];
}

// ── 크랭크축. 밀기 핀의 각은 START에서 시작해 줄어드는 쪽으로 돈다. 붙잡기 핀은 lead만큼 앞선 자리
export const AXLE = { S: [-170, 165.6], r: 20, start: 180, lead: 90 };
// ── 밀기 (motormech S1): 핀이 두 막대 사이 홈을 밀어, 앞으로는 빠르게 뒤로는 천천히
export const PUSH = { P: [-170, 210.2], arm: 90, slot: 7.5, rod: 70, y: 85.2, face: 47.6 };
export function push(t) {
  const C = at(AXLE.S, t, AXLE.r), a = ang(PUSH.P, C) + Math.asin(PUSH.slot / dist(PUSH.P, C)) / DEG;
  const U = at(PUSH.P, a, PUSH.arm), f = U[0] + Math.sqrt(PUSH.rod ** 2 - (U[1] - PUSH.y) ** 2);
  return { C, arm: a, U, rod: ang(U, [f, PUSH.y]), f, face: f + PUSH.face };
}
// ── 붙잡기 (motormech L1): 한 바퀴의 40% 동안 멈추는 팔. 팔에 단 포크가 두 번째 상자를 받친다
export const HOLD = { P0: [-125, 170.6], F: [-55, 190.6], coupler: 40, end: 70, stay: 30, link: 60, arm: 40 };
export function hold(t) {
  const C = at(AXLE.S, t, AXLE.r), Q = meet(C, HOLD.coupler, HOLD.P0, HOLD.stay, 1), cp = ang(C, Q), P = at(C, cp, HOLD.end), E = meet(HOLD.F, HOLD.arm, P, HOLD.link, 1);
  return { C, Q, P, E, cp, rk: ang(HOLD.P0, Q), ln: ang(P, E), ou: ang(HOLD.F, E) };
}
/** 포크 판의 눈금: 팔과 3 · 4 · 5 세모꼴로 비스듬히 이어 붙임. [h 앞, k 위] = 팔의 50 자리에서 */
export const FORK = { u: 50, turn: 180 - Math.atan2(4, 3) / DEG };

// ── 상자: 자리 = 바닥 가운데 [f, y]
export const BOX = { home: -49.2, floor: 76.2, h: 20, half: 19, count: 3 };
// ── 승강대 (servolab 평행 승강대). 뒤에서 본 좌표. top = 핀에서 윗판 윗면까지
export const LIFT = { axis: [95, 90.6], arm: 50, side: 20, low: -42.5, high: 44.5, top: 15.6 };
export function lift(deg) { return [LIFT.axis[0] - LIFT.arm * Math.cos(deg * DEG), LIFT.axis[1] + LIFT.arm * Math.sin(deg * DEG)]; }
// ── 굴림 바퀴: 옆면 위쪽 끝을 눌러 앞으로 굴려 보냄
export const ROLL = { axis: [10, 185.6], x: 40.5, r: 25 };
// ── 양쪽 문 (servolab T2). 위에서 본 좌표 = [앞쪽 거리 f, 옆 자리 x], 각은 앞에서 오른쪽으로 + (°)
export const DOOR = { f: 45, x: 50, servo: [10, 20], pinL: [30, -5], pinR: [30, 5], rodL: 60, rodR: 60, tail: 20, closed: 241, open: 306 };
export function doors(deg) {
  const A = at(DOOR.servo, deg, ...DOOR.pinL), B = at(DOOR.servo, deg, ...DOOR.pinR);
  const L = meet(A, DOOR.rodL, [DOOR.f, -DOOR.x], DOOR.tail, 1), R = meet(B, DOOR.rodR, [DOOR.f, DOOR.x], DOOR.tail, -1);
  return { A, B, L, R, left: ang([DOOR.f, -DOOR.x], L), right: ang([DOOR.f, DOOR.x], R), rodL: ang(A, L), rodR: ang(B, R) };
}
// ── 비탈 (60°): E = 윗면이 시작하는 자리, tray = 쟁반 윗면
export const CHUTE = { E: [22.85, 135.52], tray: 66.6, edge: 15, end: 104 };

/** 크랭크축이 cam만큼 돌았을 때 맨 아래 상자가 밀려간 자리 (뒤로 돌아와도 상자는 그대로) */
export function pushed(cam) {
  let f = BOX.home;
  for (let c = 0; c <= Math.min(cam, 360); c += 3) f = Math.max(f, push(AXLE.start - c).face + BOX.half);
  return Math.max(f, push(AXLE.start - Math.min(cam, 360)).face * (cam <= 160 ? 1 : 0) - (cam <= 160 ? 0 : 1e3) + BOX.half);
}
/** 위 상자들이 내려오는 때 (밀대와 포크가 모두 비킨 뒤) */
export const DROP = { from: 316, to: 334 };

/** 나가는 상자: go 0 ~ 1 → [바닥 가운데 자리, 기운 각]. 굴러 나가다 문턱에서 기울어 비탈을 미끄러지고 쟁반에 눕는다 */
export function exit(f0, y0, go) {
  const L = BOX.half + 2.6, T = [CHUTE.edge, y0], s3 = Math.sqrt(3) / 2;
  const on = [CHUTE.E[0] - (y0 - CHUTE.E[1]) / Math.sqrt(3), y0], total = (y0 - CHUTE.tray) / s3 - L - 0.6;
  if (go <= 0.3) return [[f0 + (30 - f0) * go / 0.3, y0], 0];
  if (go <= 0.5) { const k = (go - 0.3) / 0.2, a = 60 * k, d = 30 - CHUTE.edge + 14 * k; return [[T[0] + (on[0] - T[0]) * k + d * Math.cos(a * DEG), y0 - d * Math.sin(a * DEG)], -a]; }
  if (go <= 0.8) { const d = 27 + (total - 27) * (go - 0.5) / 0.3; return [[on[0] + d / 2, y0 - d * s3], -60]; }
  const front = on[0] + (total + L) / 2, k = (go - 0.8) / 0.2, a = 60 * (1 - k);       // 뒤 모서리는 비탈, 앞 모서리는 쟁반
  const h = 2 * L * Math.sin(a * DEG), rf = CHUTE.E[0] + (CHUTE.E[1] - CHUTE.tray - h) / Math.sqrt(3);
  return [[Math.max(rf, front - 2 * L * Math.cos(a * DEG)) + L * Math.cos(a * DEG), CHUTE.tray + h / 2], -a];
}

/** 모든 묶음의 자리: 이름 → [면('side' | 'back' | 'yaw'), 축의 자리, 각] */
export function poses({ cam = 0, same = false, sold = 0, up = LIFT.low, roll = 0, go = 0, door = DOOR.closed } = {}) {
  const P = {}, c = ((cam % 360) + 360) % 360, t = AXLE.start - cam, h0 = t + (same ? 0 : AXLE.lead), a = push(t), h = hold(h0);
  P.crank = ['side', AXLE.S, t]; P.holdCrank = ['side', AXLE.S, h0];
  P.pushArm = ['side', PUSH.P, a.arm]; P.pushRod = ['side', a.U, a.rod]; P.pusher = ['side', [a.f, PUSH.y], 0];
  P.holdBar = ['side', h.C, h.cp]; P.holdStay = ['side', HOLD.P0, h.rk]; P.holdLink = ['side', h.P, h.ln]; P.holdArm = ['side', HOLD.F, h.ou];
  const pin = lift(up), low = lift(LIFT.low), dx = low[0] - pin[0], top = pin[1] + LIFT.top;
  P.liftArm = ['back', LIFT.axis, 180 - up]; P.liftLink = ['back', [LIFT.axis[0], LIFT.axis[1] - LIFT.side], 180 - up]; P.table = ['back', pin, 0];
  P.rollL = ['side', ROLL.axis, roll]; P.rollR = ['side', ROLL.axis, roll];
  const d = doors(door);
  P.doorHorn = ['yaw', DOOR.servo, door]; P.rodL = ['yaw', d.A, d.rodL]; P.rodR = ['yaw', d.B, d.rodR]; P.doorL = ['yaw', [DOOR.f, -DOOR.x], d.left]; P.doorR = ['yaw', [DOOR.f, DOOR.x], d.right];
  const drop = clamp((c - DROP.from) / (DROP.to - DROP.from), 0, 1) ** 2;
  for (let i = 0; i < BOX.count; i++) {
    const n = i - sold;      // 0 = 이번에 나갈 상자
    if (n <= 0) {
      const f = pushed(c), on = clamp((f + 11) / 6, 0, 1), y = BOX.floor + (top - BOX.floor) * on, [q, tilt] = exit(f, y, go);
      P[`box${i}`] = ['side', q, tilt, dx * on];
    } else P[`box${i}`] = ['side', [BOX.home, BOX.floor + BOX.h * (n - drop)], 0, 0];
  }
  return P;
}
