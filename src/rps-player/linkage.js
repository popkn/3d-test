// 가위바위보 배우는 로봇의 막대 계산. 도면 생성기(tools/rps_player_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 자리 (f, h) (mm). f = 앞(사람 쪽), h = 바닥에서 위로, s = 로봇의 왼쪽. 세계 좌표는 [−s, h, −f]. 옆에서 본 각은 앞이 0°, 위가 90°
const DEG = Math.PI / 180;
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
const at = (p, a, r) => [p[0] + r * Math.cos(a * DEG), p[1] + r * Math.sin(a * DEG)];

export const HB = 11.6;                                         // 바닥판의 윗면
// 팔꿈치 축, 팔꿈치에서 손가락 축까지 [앞, 위], 크랭크 축, 크랭크, 막대, 막대가 걸린 자리(팔꿈치에서 [앞, 위])
export const ARM = { E: [-25, HB + 65], hand: [30, 156], M: [-85, HB + 89], r: 10, rod: 70, Q: [-5, 61] };
export const HAND = [ARM.E[0] + ARM.hand[0], ARM.E[1] + ARM.hand[1]];      // 손가락 축 (팔이 곧을 때)
export const FOLD = 165;                                        // 손가락이 접히는 각 (0 = 펴서 위를 봄)
// 엄지 축 (손가락 축에서 [왼쪽, 위]), 각 [접음, 폄] (위가 0°, 왼쪽으로 +. 아래를 지나 돈다)
export const THUMB = { M: [45, -80], stop: [270, 60] };
// 깃발 축 [앞, 높이], 기울기 (° , + = 사람 쪽)
export const FLAG = { M: [35, HB + 89], max: 45 };
// 단추: 뒤쪽 축 [앞, 높이], 누를 때 기우는 각 (앞이 내려감)
export const BUTTON = { P: [90, HB + 15.6], press: -1.5 };

/** 크랭크 각 m (°, 돌수록 커짐) → 팔의 각 a (0 = 곧음, + = 뒤로), 핀 C, 막대가 걸린 자리 Q */
export function arm(m) {
  const { E, M, r, rod, Q } = ARM, C = at(M, m, r), R = Math.hypot(...Q), q0 = ang([0, 0], Q);
  let lo = -40, hi = 40;                                        // 팔이 뒤로 가면(각이 커지면) 핀에 가까워진다
  for (let i = 0; i < 40; i++) { const a = (lo + hi) / 2, q = at(E, q0 + a, R); if (Math.hypot(C[0] - q[0], C[1] - q[1]) > rod) lo = a; else hi = a; }
  return { a: lo, C, Q: at(E, q0 + lo, R) };
}
// 팔이 곧게 서는 크랭크 각 (조립 자세)
export const CRANK0 = (() => { let lo = 100, hi = 220; for (let i = 0; i < 50; i++) { const m = (lo + hi) / 2; if (arm(m).a < 0) lo = m; else hi = m; } return lo; })();

export const REST = { crank: CRANK0, f1: 1, f2: 1, thumb: 0, flag: 0, b1: 0, b2: 0, b3: 0 };
/** 모든 묶음: 이름 → { axis, in: 붙어 있는 묶음, p: 세계 좌표 (팔이 곧을 때), a }. f1 = 검지와 중지, f2 = 약지와 새끼 (1 = 폄), thumb (0 접음 ~ 1 폄), flag (−1 로봇 쪽 ~ 1 사람 쪽) */
export function poses(s = {}) {
  const q = { ...REST, ...s }, A = arm(q.crank);
  const g = (p, a = 0, n) => ({ axis: 'x', in: n, p: [0, p[1], -p[0]], a });
  const btn = (k) => g(BUTTON.P, k * BUTTON.press);
  return {
    arm: g(ARM.E, A.a), crank: g(ARM.M, q.crank - 90), rod: g(A.C, ang(A.C, A.Q) - 90),
    f1: g(HAND, -FOLD * (1 - q.f1), 'arm'), f2: g(HAND, -FOLD * (1 - q.f2), 'arm'),
    thumb: { axis: 'z', in: 'arm', p: [-THUMB.M[0], HAND[1] + THUMB.M[1], 0], a: THUMB.stop[0] + (THUMB.stop[1] - THUMB.stop[0]) * q.thumb },
    flag: g(FLAG.M, -FLAG.max * q.flag), b1: btn(q.b1), b2: btn(q.b2), b3: btn(q.b3),
  };
}
