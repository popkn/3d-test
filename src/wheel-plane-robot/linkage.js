// 모이는 바퀴 종이비행기 로봇의 치수와 움직임. 도면 생성기(tools/wheel_plane_robot_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 자리 (f, s, h) (mm). f = 앞(비행기가 나가는 쪽), s = 로봇의 왼쪽, h = 돌림판 윗면에서 위로. 세계 좌표는 [−s, h + LIFT, −f]. 위에서 본 각은 앞이 0°, 왼쪽이 90°
// 바닥, 돌림판, 좌우 서보, 승강기는 고무줄 로봇(plane-launcher)과 같은 치수
import { GAP, LIFT, RACK, TILT, TURN, turn } from '../plane-launcher/linkage.js';

export { GAP, LIFT, RACK, TILT, TURN };
const DEG = Math.PI / 180;
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
const at = (p, a, r) => [p[0] + r * Math.cos(a * DEG), p[1] + r * Math.sin(a * DEG)];
const dist = (a, b) => Math.hypot(b[0] - a[0], b[1] - a[1]);

export const FLOOR = 26.6;                                       // 받침 마루의 윗면
export const DECK = 130.6;                                       // 몸통이 앉는 판의 윗면
// 흔들 받침: 도는 핀의 [앞, 옆], 바퀴 축의 옆 자리(받침이 곧을 때), 이음 막대가 걸리는 핀의 [앞, 옆]
export const SWING = { pivot: [95, 65], side: 65, pin: [30, 50] };
// 쏘는 바퀴: 반지름, 모터의 밑, 밑면과 윗면의 높이, 두 바퀴가 맞닿는 옆 자리
export const WHEEL = { r: 64.2, motor: 72.2, low: 106.7, high: 156.7, touch: 64.5 };
// 모으는 서보 1: 축의 [앞, 옆], 팔(양쪽으로 하나씩), 이음 막대, 벌렸을 때의 각
export const GRIP = { S: [30, 0], horn: 20, rod: 40, open: 88 };
export const TAIL = -117;                                        // 싣거나 판에 앉은 비행기 뒤끝의 앞뒤 자리 (받침의 볼트 머리 바로 앞)

const solve = (f, lo, hi) => { for (let i = 0; i < 44; i++) { const m = (lo + hi) / 2; if (f(m) < 0) lo = m; else hi = m; } return lo; };
/** 받침이 o° 벌어졌을 때 이음 핀의 자리. k = 1 왼쪽, −1 오른쪽 */
function pin(o, k) {
  const [pf, ps] = SWING.pivot, c = Math.cos(o * DEG), s = Math.sin(o * DEG), x = SWING.pin[0] - pf, y = SWING.pin[1] - ps;
  return [pf + x * c + y * s, k * (ps - x * s + y * c)];
}
const horn = (q, k) => at(GRIP.S, k > 0 ? q : q + 180, GRIP.horn);
const raw = (q, k) => solve((o) => dist(pin(o, k), horn(q, k)) - GRIP.rod, -3, 12);
/** 서보 1의 각 (조립 자세): 두 받침이 곧은 때 */
export const GRIP0 = solve((q) => raw(q, 1) + raw(q, -1), 20, 70);
const OFF = { 1: raw(GRIP0, 1), [-1]: raw(GRIP0, -1) };          // 좌우 차이 (0.1° 안쪽). 조립 자세에서 둘 다 0으로 봄
/** 서보 1의 각 q → 왼쪽(k = 1), 오른쪽(k = −1) 받침이 벌어진 각 (°) */
export const swing = (q, k) => raw(q, k) - OFF[k];
/** 받침이 벌어진 각 → 바퀴 축의 옆 자리 */
export const wheelSide = (o) => SWING.side + SWING.pivot[0] * Math.sin(o * DEG);
/** 두 바퀴가 막 닿는 서보 각 */
export const GRIP_CLOSED = solve((q) => wheelSide(swing(q, 1)) + wheelSide(swing(q, -1)) - 2 * WHEEL.touch, 20, 70);
/** 모은 정도 k (0 = 벌림, 1 = 모음) → 서보 1의 각 */
export const gripAngle = (k) => GRIP.open + (GRIP_CLOSED - GRIP.open) * k;

export const REST = { spin: 0, grip: GRIP0, rack: 1, turn: 0 };
/** 모든 묶음: 이름 → { axis, in: 붙어 있는 묶음, p: 세계 좌표, a }. spin = 쏘는 바퀴가 돈 각 (°), grip = 서보 1의 각 (°), rack 0 가장 낮음 ~ 1 가장 높음, turn (°) */
export function poses(s = {}) {
  const q = { ...REST, ...s }, U = turn(q.turn), out = {};
  const Y = (p, a, into = 'turn', h = 0) => ({ axis: 'y', in: into, p: [-p[1], h + LIFT, -p[0]], a });
  const [ws, wh, wf] = RACK.wheel, W = (k) => ({ axis: 'z', in: 'turn', p: [-k * ws, wh + LIFT, -wf], a: k * (q.rack - 1) * RACK.travel / 24.5 / DEG });
  out.turn = { axis: 'y', p: [0, LIFT, 0], a: q.turn };
  for (const [k, n] of [[1, 'L'], [-1, 'R']]) {
    const o = swing(q.grip, k), H = horn(q.grip, k), Q = pin(o, k);
    out[`car${n}`] = Y([SWING.pivot[0], k * SWING.pivot[1]], -k * o);
    out[`shoot${n}`] = Y([0, k * SWING.side], -k * q.spin, `car${n}`);
    out[`rod${n}`] = Y(H, ang(H, Q));
  }
  out.horn1 = Y(GRIP.S, q.grip);
  out.rack = { axis: 'x', in: 'turn', p: [0, RACK.travel * (q.rack - 1) + LIFT, 0], a: 0 };
  Object.assign(out, { wheelL: W(1), wheelR: W(-1), horn2: Y(TURN.S, U.u), rod2: Y(U.H, ang(U.H, U.Q)) });
  return out;
}
