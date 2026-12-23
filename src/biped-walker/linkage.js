// 두 발로 걷는 로봇의 막대 계산. 도면 생성기(tools/biped_walker_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 몸 좌표 [f 앞, y 위, x 오른쪽] (mm). 원점 = 몸 가운데의 바닥. 조립 자세의 세계 좌표는 [x, y, −f]
//   옆 방향(side) 축의 각은 앞에서 위로 +, 위 방향(up) 축의 각은 앞에서 오른쪽으로 +
const DEG = Math.PI / 180;
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
/** 두 원이 만나는 점. s = a → b를 볼 때 왼쪽(+1) · 오른쪽(−1) */
function meet(a, ra, b, rb, s) {
  const d = Math.hypot(b[0] - a[0], b[1] - a[1]), k = (ra * ra - rb * rb + d * d) / (2 * d), h = Math.sqrt(Math.max(0, ra * ra - k * k));
  const ux = (b[0] - a[0]) / d, uy = (b[1] - a[1]) / d;
  return [a[0] + k * ux - s * h * uy, a[1] + k * uy + s * h * ux];
}

// 크랭크축 2개: 높이, 가운데에서 앞뒤로, 핀의 반지름. 오른다리 핀에서 왼다리 핀은 180°, 앞뒤를 잇는 막대의 핀은 90°
export const AXLE = { y: 98.7, f: 55, r: 10 };
// 발목 서보 축의 x (왼쪽 −, 오른쪽 +)와 한쪽으로 돌리는 각
export const ANKLE = { x: 53, max: 5 };
// 팔: 어깨 축, 지렛대, 미는 막대, 막대가 걸리는 다리 쪽 자리
export const ARM = { S: [30, 183.3], lever: 30, rod: 110, lug: [0, 70.3] };

/** 크랭크가 t°일 때 다리가 몸에서 옮겨진 자리 [앞, 위] (side = 1 오른쪽 · −1 왼쪽). 아래에 있는 발이 뒤로 가므로 몸은 앞으로 간다 */
export const offset = (t, side) => [side * AXLE.r * Math.cos(t * DEG), -side * AXLE.r * Math.sin(t * DEG)];
/** 바닥을 딛는 쪽: 오른발 1 · 왼발 −1 (두 발로 서면 앞으로 디딜 발) */
export const stance = (t) => (Math.sin(t * DEG) >= -1e-9 && ((t % 360) + 360) % 360 < 180 - 1e-9 ? 1 : -1);
export const arm = (t, side) => {
  const o = offset(t, side), B = [ARM.lug[0] + o[0], ARM.lug[1] + o[1]], E = meet(B, ARM.rod, ARM.S, ARM.lever, 1);
  return { B, E, arm: ang(ARM.S, E), rod: ang(B, E) };
};
const rot = ([f, x], a) => { const c = Math.cos(a * DEG), s = Math.sin(a * DEG); return [f * c - x * s, f * s + x * c]; };
/** 몸 자세에서 발목 축이 있는 바닥 위의 자리 [f, x] */
const pivotAt = (b, t, side) => { const q = rot([offset(t, side)[0], side * ANKLE.x], b.yaw); return [b.f + q[0], b.x + q[1]]; };
/** 디딘 발은 바닥에 붙어 있다: 크랭크와 발목이 (t0, a0) → (t1, a1)로 갈 때 몸이 옮겨 가는 자리 */
function carry(b, side, t0, a0, t1, a1) {
  const p = pivotAt(b, t0, side), yaw = b.yaw + a0 - a1, q = rot([offset(t1, side)[0], side * ANKLE.x], yaw);
  return { f: p[0] - q[0], x: p[1] - q[1], yaw };
}
/** 실험: 오른발의 막대. 짧으면 무게중심 밑에 발이 없어, 오른발로만 설 때 왼쪽으로 기울어 왼발 바깥쪽이 바닥에 닿는다 */
export const BAR = { edge: 39, far: 97 };
export const lean = (s) => (s.bar === 'short' && !s.yaw && Math.sin(s.t * DEG) > 1e-6 ? Math.asin(2 * AXLE.r * Math.sin(s.t * DEG) / (BAR.edge + BAR.far)) / DEG : 0);
export const REST = { bar: 'long', t: 0, left: 0, right: 0, f: 0, x: 0, yaw: 0 };
/** 걷기: 처음 자세에서 크랭크가 t° 돌았을 때 (+ 앞으로, − 뒤로). 한 바퀴에 두 걸음, 40 mm */
export function walk(t) {
  let b = { f: 0, x: 0, yaw: 0 }, at = 0; const d = Math.sign(t) || 1;
  while (at !== t) { const next = d > 0 ? Math.min(t, (Math.floor(at / 180) + 1) * 180) : Math.max(t, (Math.ceil(at / 180) - 1) * 180); b = carry(b, stance((at + next) / 2), at, 0, next, 0); at = next; }
  return { t, left: 0, right: 0, ...b };
}
/** 제자리 돌기의 차례 (한 번에 20°). dir = 1 오른쪽 · −1 왼쪽. 발목은 한 발로 선 때만 돌린다. 크랭크는 앞 90° → 뒤로 180° → 앞 90°라서 제자리에 남는다 */
export const TURN = [['t', 90], ['a', -1], ['t', -90], ['a', 1], ['t', 0]];
/** p = 0 ~ 5 × 번수. 발목을 먼저 dir × 5°로 벌려 둔 자세에서 시작한다 */
export function turn(p, dir = 1) {
  const m = ANKLE.max * dir; let s = { t: 0, a: 1 }, b = { f: 0, x: 0, yaw: 0 };
  for (let i = 0; i < Math.ceil(p - 1e-9); i++) {
    const [k, v] = TURN[i % 5], u = Math.min(1, p - i), n = { ...s, [k]: s[k] + (v - s[k]) * u };
    // 크랭크가 두 발로 서는 자리(0°)를 지나면 디딘 발이 바뀐다
    const cut = k === 't' && s.t * n.t < 0 ? [s.t, 0, n.t] : [s.t, n.t];
    for (let j = 1; j < cut.length; j++) { const sd = stance((cut[j - 1] + cut[j]) / 2); b = carry(b, sd, cut[j - 1], sd * m * s.a, cut[j], sd * m * n.a); }
    s = n;
  }
  return { t: s.t, right: m * s.a, left: -m * s.a, ...b };
}

/** 모든 묶음: 이름 → { in: 붙어 있는 묶음, axis, p: [f, y, x] (붙은 묶음이 조립 자세일 때의 자리), a: 각 } */
export function poses(s = {}) {
  const q = { ...REST, ...s }, P = {}, t = q.t;
  P.body = { axis: 'up', p: [q.f, Math.abs(AXLE.r * Math.sin(t * DEG)), q.x], a: q.yaw };
  for (const [k, side, a] of [['L', -1, q.left], ['R', 1, q.right]]) {
    const o = offset(t, side), o0 = offset(REST.t, side), g = arm(t, side);
    P[`leg${k}`] = { in: 'body', axis: 'side', p: [o[0], o[1], 0], a: 0 };
    P[`foot${k}`] = { in: `leg${k}`, axis: 'up', p: [o0[0], o0[1], side * ANKLE.x], a };
    P[`arm${k}`] = { in: 'body', axis: 'side', p: [...ARM.S, 0], a: g.arm };
    P[`rod${k}`] = { in: 'body', axis: 'side', p: [...g.B, 0], a: g.rod };
  }
  P.crankF = { in: 'body', axis: 'side', p: [AXLE.f, AXLE.y, 0], a: -t }; P.crankB = { in: 'body', axis: 'side', p: [-AXLE.f, AXLE.y, 0], a: -t };
  P.tie = { in: 'body', axis: 'side', p: [AXLE.r * Math.sin(t * DEG), AXLE.y + AXLE.r * Math.cos(t * DEG), 0], a: 0 };
  return P;
}
