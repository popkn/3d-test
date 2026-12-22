// 변신 로봇의 막대 계산. 도면 생성기(tools/transformer_robot_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 옆에서 본 좌표 = [앞쪽 거리 f(= −z), 높이 y] (mm). 각은 앞쪽에서 위로 + (°). 관절 축은 모두 좌우 방향
// 몸 위의 자리 [u, h]: u = 몸 축에서 몸을 따라, h = 눕혔을 때 위(세우면 등) 쪽
const DEG = Math.PI / 180;
const at = ([x, y], a, u, v = 0) => { const c = Math.cos(a * DEG), s = Math.sin(a * DEG); return [x + c * u - s * v, y + s * u + c * v]; };
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
const norm = (a) => ((a + 180) % 360 + 360) % 360 - 180;
/** 두 원이 만나는 점. s = a → b를 볼 때 왼쪽(+1) · 오른쪽(−1) */
function meet(a, ra, b, rb, s) {
  const d = Math.hypot(b[0] - a[0], b[1] - a[1]), k = (ra * ra - rb * rb + d * d) / (2 * d), h = Math.sqrt(Math.max(0, ra * ra - k * k));
  const ux = (b[0] - a[0]) / d, uy = (b[1] - a[1]) / d;
  return [a[0] + k * ux - s * h * uy, a[1] + k * uy + s * h * ux];
}

export const WHEEL = { f: 60, y: 40 };
// 몸 세우기: P 몸 축, V 서보 1 축, 서보 팔, 미는 막대, K 몸 쪽 핀 [u, h]
export const BODY = { P: [-45, 95], V: [-40, 70], arm: 30, rod: 50, K: [40, -24.6], max: 90 };
// 머리: H 목 축 [u, h], 나란한 막대가 두 축에서 똑같이 비켜난 거리
export const HEAD = { H: [130, 0], link: [20, -20], rod: 130 };
// 두 팔: S 어깨 [u, h], 윗팔, A 팔꿈치 막대의 몸 쪽 축, T 아랫팔의 꼬리 핀, 막대. 각은 몸을 세웠을 때 앞이 0°, 아래가 −90°
export const ARM = { S: [80, 0], upper: 50, A: [90, -20], T: [-20, -10], rod: 50, down: -90, up: -10, body: 90 };
// 팔 서보: V 서보 2 축 [u, h], 서보 팔, 막대, C 두 팔을 잇는 가로대의 핀 (윗팔 위의 자리)
export const LIFT = { V: [65, 0], arm: 30, rod: 30, C: [-18.4, -20] };

/** 몸이 b° 일어섰을 때 */
export function rise(b) {
  const k = at(BODY.P, b, ...BODY.K), e = meet(BODY.V, BODY.arm, k, BODY.rod, -1);
  const H = at(BODY.P, b, ...HEAD.H), base = [BODY.P[0] + HEAD.link[0], BODY.P[1] + HEAD.link[1]];
  return { k, e, H, base, servo: ang(BODY.V, e), rod: ang(e, k) };
}
/** 몸이 b°, 윗팔이 a°일 때 */
export function lift(b, a) {
  const P = BODY.P, S = at(P, b, ...ARM.S), w = b + a - 90, E = at(S, w, ARM.upper), A = at(P, b, ...ARM.A);
  const T = meet(E, Math.hypot(...ARM.T), A, ARM.rod, 1), fore = ang(E, T) - ang([0, 0], ARM.T);
  const V = at(P, b, ...LIFT.V), C = at(S, w, ...LIFT.C), e = meet(V, LIFT.arm, C, LIFT.rod, 1);
  return { S, E, A, T, V, C, e, upper: w, fore, link: ang(A, T), horn: ang(V, e), rod: ang(e, C), bend: norm(fore - w) };
}

/** 모든 묶음의 자리: 이름 → ['side', 축의 자리, 각]. fixed = 실험: 머리 막대를 빼고 머리를 몸에 볼트로 고정 */
export function poses({ body = 0, arm = ARM.down, left = 0, right = 0, fixed = false } = {}) {
  const r = rise(body), l = lift(body, arm);
  const P = { body: ['side', BODY.P, body], horn1: ['side', BODY.V, r.servo], push: ['side', r.e, r.rod], head: ['side', r.H, fixed ? body : 0], headRod: ['side', r.base, body] };
  Object.assign(P, { upper: ['side', l.S, l.upper], fore: ['side', l.E, l.fore], elbow: ['side', l.A, l.link], horn2: ['side', l.V, l.horn], armRod: ['side', l.e, l.rod] });
  for (const [k, s, d] of [['wheelFL', 1, left], ['wheelRL', -1, left], ['wheelFR', 1, right], ['wheelRR', -1, right]]) P[k] = ['side', [WHEEL.f * s, WHEEL.y], -d];
  return P;
}
