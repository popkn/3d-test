// 튀어나오는 손톱 로봇의 막대 계산. 도면 생성기(tools/claw_spring_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 자리 (f, u) (mm)는 팔뚝에서 잰 것. f = 앞(손톱이 나가는 쪽, 칼집 앞 끝이 0), u = 손톱 가운데 줄에서 위로, s = 왼쪽.
// 팔이 반듯할 때 세계 좌표는 [−s, u + LIFT, −f]. 옆에서 본 각은 앞이 0°, 위가 90°
const DEG = Math.PI / 180;
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
const at = (p, a, r) => [p[0] + r * Math.cos(a * DEG), p[1] + r * Math.sin(a * DEG)];
const dist = (a, b) => Math.hypot(b[0] - a[0], b[1] - a[1]);

export const ELBOW = { f: -99, u: -42.6, h: 149, min: -5, max: 25 };   // 팔꿈치: 팔뚝에서 본 자리, 받침대 윗면에서의 높이
export const FLOOR = 5 + 1.6;                                   // 받침대 윗면: 발 5, 판
export const LIFT = FLOOR + ELBOW.h - ELBOW.u;
export const PITCH = 30.6;                                      // 손톱 사이
// 손톱: 걸렸을 때 칼집 앞으로 나온 길이, 나오는 거리, 뒤끝에서 잰 핀 자리 대신 앞 끝에서 잰 [고무줄, 걸쇠, 밀대] 핀
export const CLAW = { cocked: 2.4, travel: 90.4, band: -154, latch: -144, push: -124 };
// 고무줄의 앞 기둥 (오른쪽 손톱부터 앞뒤 자리, 높이): 칼집을 잇는 서포트
export const BAND = { f: [-4, -14, -4], u: 12.4 };
export const LATCH = { tips: [10.2, 8.2, 5.6], gap: [4.7, 4.1, 3.5], tooth: -138.4, slide: 6.8 };   // 오른쪽 손톱부터: 핀 끝, 이의 모서리 (손톱에서 왼쪽으로), 이의 뒷면 앞뒤 자리, 다 연 거리
// 다시 거는 밀대: 축, 이음 막대 핀까지, 끝까지, 크랭크 축, 크랭크, 이음 막대
export const ROCK = { P: [-74, -82.6], b: 60, tip: 104, M: [-159, -52.6], r: 30, rod: 90 };
// 서보 1: 축 [왼쪽, 위], 팔, 이음 막대, 걸쇠 막대의 핀 [왼쪽, 위] (걸린 자세)
export const SERVO = { S: [1, 52.4], horn: 20, rod: 30, pin: [-31.9, 30.4] };
// 손가락: 첫 관절, 첫 마디, 둘째 마디에서 이음 막대 핀까지, 이음 막대, 몸에 붙은 핀 (첫 관절에서), 첫 마디의 각 [펴기, 주먹]
export const HAND = { J: [-19, -42.4], r1: 40, k: 20, rod: 60, G: [0, 15], open: 10, fist: -65 };

/** 크랭크 각 m (°) → 밀대의 각 a (위 = 0, 앞으로 +), 이음 막대 핀 B, 크랭크 핀 C */
export function rocker(m) {
  const { P, b, M, r, rod } = ROCK, C = at(M, m, r), d = dist(P, C);
  const u = ang(P, C) - Math.acos((b * b + d * d - rod * rod) / (2 * b * d)) / DEG;
  return { a: 90 - u, B: at(P, u, b), C };
}
const solve = (f, lo, hi) => { for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (f(m) < 0) lo = m; else hi = m; } return lo; };
/** 걸쇠 막대가 왼쪽으로 x 간 자리 → 서보 1의 각 (왼쪽 = 0°, 위 = 90°)과 팔 끝 */
export function latch(x) {
  const { S, horn, rod, pin } = SERVO, B = [pin[0] + x, pin[1]], d = dist(S, B);
  const u = ang(S, B) + Math.acos((horn * horn + d * d - rod * rod) / (2 * horn * d)) / DEG;
  return { u, H: at(S, u, horn), B };
}
/** 손톱 i (0 오른쪽 ~ 2 왼쪽)가 풀리는 걸쇠 막대의 자리 */
export const releaseAt = (i) => LATCH.tips[i] - LATCH.gap[i];
/** 밀대가 핀을 미는 자리 → 손톱이 나온 길이 (밀대가 닿지 않으면 travel보다 큼) */
export function pushed(m) {
  const a = rocker(m).a * DEG, back = ROCK.P[0] - ROCK.P[1] * Math.tan(a) - 8 / Math.cos(a);
  return back - CLAW.push - CLAW.cocked;
}
/** 주먹 0 펴기 ~ 1 쥐기 → 첫 마디 각 a, 둘째 관절 K, 둘째 마디 각 b, 이음 막대의 두 끝 (앞이 0°, 위로 +) */
export function finger(x) {
  const { J, r1, k, rod, G, open, fist } = HAND, a = open + (fist - open) * x, K = at(J, a, r1), Q = [J[0] + G[0], J[1] + G[1]], d = dist(K, Q);
  const b = ang(K, Q) + Math.acos(Math.max(-1, Math.min(1, (k * k + d * d - rod * rod) / (2 * k * d)))) / DEG;
  return { a, K, b, Q, E: at(K, b, k) };
}
const scan = Array.from({ length: 720 }, (_, i) => [rocker(i / 2).a, i / 2]).sort((a, b) => a[0] - b[0]);
export const BACK = scan[0][1], FRONT = scan[719][1];           // 밀대가 가장 뒤, 가장 앞에 있는 크랭크 각
export const SWING = [scan[0][0], scan[719][0]];
// 밀대가 곧게 서는 크랭크 각 (조립 자세)
export const CRANK0 = scan.reduce((b, q) => (Math.abs(q[0]) < Math.abs(b[0]) && q[1] < 180 ? q : b), [99, 0])[1];

export const REST = { crank: CRANK0, claws: [0, 0, 0], slide: 0, fist: 0, elbow: 0 };
/** 모든 묶음: 이름 → { axis, in: 붙어 있는 묶음, p: 세계 좌표, a } */
export function poses(s = {}) {
  const q = { ...REST, ...s }, R = rocker(q.crank), H = finger(q.fist), Lc = latch(q.slide);
  const g = (p, a = 0, ds = 0) => ({ axis: 'x', in: 'arm', p: [-ds, p[1] + LIFT, -p[0]], a });
  const Z = (p, a, f = 0) => ({ axis: 'z', in: 'arm', p: [-p[0], p[1] + LIFT, -f], a });
  return {
    arm: { axis: 'x', p: [0, ELBOW.u + LIFT, -ELBOW.f], a: q.elbow },
    claw0: g([q.claws[0], 0]), claw1: g([q.claws[1], 0]), claw2: g([q.claws[2], 0]),
    rock: g(ROCK.P, -R.a), crank: g(ROCK.M, q.crank - 90), rod: g(R.C, ang(R.C, R.B) - 90),
    bar: g([0, 0], 0, q.slide),
    f1: g(HAND.J, H.a - 90), f2: g(H.K, H.b - 90), flink: g(H.Q, ang(H.Q, H.E) - 90),
    horn1: Z(SERVO.S, 180 - Lc.u), rod1: Z(Lc.H, 180 - ang(Lc.H, Lc.B)),
  };
}
