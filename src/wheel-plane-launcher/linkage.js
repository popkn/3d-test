// 종이비행기 바퀴 발사대의 치수와 움직임. 도면 생성기(tools/wheel_plane_launcher_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 자리 (f, h) (mm). f = 앞(비행기가 나가는 쪽)이고 0 = 두 바퀴가 맞닿는 자리, h = 바닥판 윗면에서 위로, s = 로봇의 왼쪽. 세계 좌표는 [−s, h + LIFT, −f]
const DEG = Math.PI / 180;

export const FEET = { back: -155, front: 75, low: 15, high: 35 };  // 발의 앞뒤 자리와 길이
export const LIFT = FEET.low + 1.6;                              // 뒤 발, 바닥판
export const TILT = Math.atan2(FEET.high - FEET.low, FEET.front - FEET.back) / DEG;   // 로봇 전체가 위를 보는 각 (약 5°)
// 바퀴: 가운데의 옆 자리(두 바퀴의 돌기가 막 닿음), 반지름, 밑면과 윗면의 높이, 모터의 밑
export const WHEEL = { s: 64.5, r: 64.2, low: 40.9, high: 90.9, motor: 6.4 };
// 날개를 받치는 판의 윗면: 앞 판, 뒤 판 (뒤가 한 장 높음), 판 사이 틈의 반
export const RAIL = { front: 96.6, back: 98.2, slot: 6 };
// 미는 팔: 축, 축에서 볼트까지, 비행기 뒤끝이 처음 있는 자리와 다 민 자리 [앞], 볼트의 반지름
export const PUSH = { f: -140, h: 49, r: 40, from: -160, to: -110, pin: 1.5 };

/** 민 정도 k (0 = 기다림, 1 = 다 밂) → 미는 팔의 각 (°. 곧게 위 = 0, 앞 = +) */
export function pushAngle(k) { return Math.asin((PUSH.from + (PUSH.to - PUSH.from) * k - PUSH.pin - PUSH.f) / PUSH.r) / DEG; }

// 조립 자세: 미는 팔이 곧게 위
export const REST = { spin: 0, arm: 0 };
/** 모든 묶음: 이름 → { axis, p: 세계 좌표, a }. spin = 바퀴가 앞으로 쏘는 쪽으로 돈 각 (°), arm = 미는 팔의 각 (°) */
export function poses(s = {}) {
  const q = { ...REST, ...s }, W = (k) => ({ axis: 'y', p: [-k * WHEEL.s, WHEEL.low + 25 + LIFT, 0], a: -k * q.spin });
  return { wheelL: W(1), wheelR: W(-1), arm: { axis: 'x', p: [0, PUSH.h + LIFT, -PUSH.f], a: -q.arm } };
}
