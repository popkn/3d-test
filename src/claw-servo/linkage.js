// 밀어내는 손톱 로봇의 막대 계산. 도면 생성기(tools/claw_servo_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 자리 (f, u) (mm)는 팔과 손이 반듯할 때 잰 것. f = 앞(손톱이 나가는 쪽, 칼집 앞 끝이 0), u = 손톱 가운데 줄에서 위로, s = 왼쪽.
// 그때 세계 좌표는 [−s, u + LIFT, −f]. 옆에서 본 각은 앞이 0°, 위가 90°
const DEG = Math.PI / 180;
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
const at = (p, a, r) => [p[0] + r * Math.cos(a * DEG), p[1] + r * Math.sin(a * DEG)];
const dist = (a, b) => Math.hypot(b[0] - a[0], b[1] - a[1]);
const side = (a, b, c) => Math.acos(Math.max(-1, Math.min(1, (a * a + b * b - c * c) / (2 * a * b)))) / DEG;   // 변 a와 b 사이의 각

export const ELBOW = { f: -149, u: -42.6, h: 149, min: -5, max: 30 };   // 팔꿈치: 팔뚝에서 본 자리, 받침대 윗면에서의 높이
export const FLOOR = 5 + 1.6;                                   // 받침대 윗면: 발 5, 판
export const LIFT = FLOOR + ELBOW.h - ELBOW.u;
export const PITCH = 30.6;                                      // 손톱 사이
// 손톱 밀기: 서보 1의 축, 팔, 이음 막대, 손톱 핀이 들어갔을 때의 앞뒤 자리 (u = 0), 가장 많이 나온 길이
export const PUSH = { S: [-134, 42.4], arm: 60, rod: 40, pin: -144, max: 95 };
// 손목: 축, 손에 붙은 핀, 크랭크 축 (팔뚝), 크랭크, 이음 막대
export const WRIST = { W: [-99, -42.6], pin: [-104, 27.4], M: [-204, 17.4], r: 10, rod: 100 };
// 손가락: 첫 관절, 첫 마디, 둘째 마디에서 이음 막대 핀까지, 이음 막대, 몸에 붙은 핀 (첫 관절에서), 첫 마디의 각 [펴기, 주먹]
export const HAND = { J: [-19, -42.4], r1: 40, k: 20, rod: 60, G: [0, 15], open: 10, fist: -65 };

/** 손톱이 나온 길이 x → 서보 1의 팔의 각 u (앞 = 0°, 아래 = −90°), 팔 끝 T, 손톱의 핀 Q */
export function push(x) {
  const { S, arm, rod, pin } = PUSH, Q = [pin + x, 0], u = ang(S, Q) - side(arm, dist(S, Q), rod);
  return { u, T: at(S, u, arm), Q };
}
/** 크랭크 각 m (°) → 손목이 까딱인 각 a (앞이 들리면 +), 크랭크 핀 C, 손의 핀 Q (팔뚝에서 본 자리) */
export function wrist(m) {
  const { W, pin, M, r, rod } = WRIST, C = at(M, m, r), L = dist(W, pin), q = ang(W, C) - side(L, dist(W, C), rod);
  return { a: q - ang(W, pin), C, Q: at(W, q, L) };
}
/** 주먹 0 펴기 ~ 1 쥐기 → 첫 마디 각 a, 둘째 관절 K, 둘째 마디 각 b, 이음 막대의 두 끝 (앞이 0°, 위로 +) */
export function finger(x) {
  const { J, r1, k, rod, G, open, fist } = HAND, a = open + (fist - open) * x, K = at(J, a, r1), Q = [J[0] + G[0], J[1] + G[1]];
  const b = ang(K, Q) + side(k, dist(K, Q), rod);
  return { a, K, b, Q, E: at(K, b, k) };
}
// 손이 반듯한 크랭크 각 (조립 자세): 90° 가까이
export const CRANK0 = (() => { let lo = 60, hi = 120; const s = Math.sign(wrist(lo).a); for (let i = 0; i < 40; i++) { const c = (lo + hi) / 2; if (Math.sign(wrist(c).a) === s) lo = c; else hi = c; } return lo; })();
const swing = Array.from({ length: 360 }, (_, i) => wrist(i).a);
export const SWING = [Math.min(...swing), Math.max(...swing)];

export const REST = { crank: CRANK0, claws: 0, fist: 0, elbow: 0 };
/** 모든 묶음: 이름 → { axis, in: 붙어 있는 묶음, p: 세계 좌표 (붙은 묶음이 반듯할 때), a } */
export function poses(s = {}) {
  const q = { ...REST, ...s }, R = wrist(q.crank), H = finger(q.fist), A = push(q.claws);
  const g = (p, a = 0, on = 'hand') => ({ axis: 'x', in: on, p: [0, p[1] + LIFT, -p[0]], a });
  return {
    arm: { axis: 'x', p: [0, ELBOW.u + LIFT, -ELBOW.f], a: q.elbow },
    hand: g(WRIST.W, R.a, 'arm'), crank: g(WRIST.M, q.crank - 90, 'arm'), wrod: g(R.C, ang(R.C, R.Q) - 90, 'arm'),
    claws: g([q.claws, 0]), push: g(PUSH.S, A.u - 90), prod: g(A.T, ang(A.T, A.Q) - 90),
    f1: g(HAND.J, H.a - 90), f2: g(H.K, H.b - 90), flink: g(H.Q, ang(H.Q, H.E) - 90),
  };
}
