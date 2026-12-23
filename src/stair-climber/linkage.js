// 계단 오르는 로봇의 막대 계산. 도면 생성기(tools/stair_climber_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 몸 좌표 [x 앞, y 위, z 오른쪽] (mm). 원점 = 몸 가운데, 굴림대 바닥 높이. 조립 자세의 세계 좌표는 [z, y + LIFT, −x], 바닥 = 0
//   모든 축은 옆(z) 방향이고, 각은 앞에서 위로 +
const DEG = Math.PI / 180;
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
const norm = (a) => ((a + 180) % 360 + 360) % 360 - 180;
/** 두 원이 만나는 점. s = a → b를 볼 때 왼쪽(+1) · 오른쪽(−1) */
function meet(a, ra, b, rb, s) {
  const d = Math.hypot(b[0] - a[0], b[1] - a[1]), k = (ra * ra - rb * rb + d * d) / (2 * d), h = Math.sqrt(Math.max(0, ra * ra - k * k));
  const ux = (b[0] - a[0]) / d, uy = (b[1] - a[1]) / d;
  return [a[0] + k * ux - s * h * uy, a[1] + k * uy + s * h * ux];
}

export const WHEEL = 25, ROLLER = 15;                         // 바퀴 · 굴림대 반지름
export const ARM = { len: 60, gap: 20 };                      // 평행한 두 팔의 길이와 간격
// 바퀴 틀에서 바퀴 축을 기준으로: 아래 팔이 걸리는 곳, 미는 막대가 걸리는 곳 (앞 승강 기준, 뒤는 앞뒤로 뒤집음)
export const UNIT = { arm: [-25, 15], tie: [-5, -5] };
// 승강: P 아래 팔의 몸 쪽 축, S 서보 축, 핀, 미는 막대 (뒤는 x를 뒤집어 적음)
export const LIFTS = {
  F: { dir: 1, P: [5, 55], S: [80, 78.4], pin: 20, rod: 40 },
  R: { dir: -1, P: [5, 35], S: [80, 78.4], pin: 20, rod: 70 },
};
export const ROLL = { F: 30, R: -10 };                         // 굴림대 축의 x (높이 15)
// 부품으로 만든 계단: 첫 턱의 앞면이 x = 0, 디딤판 깊이, 윗면 높이
export const STAIRS = { depth: 240, tops: [28.1, 58.1] };

/** 승강 k의 서보가 t°일 때 (바로 앞 = 0, 위 = 90. 뒤 승강은 바로 뒤 = 0). x는 앞이 +인 몸 좌표로 돌려준다 */
export function lift(k, t) {
  const { dir, P, S, pin, rod } = LIFTS[k], c = [S[0] + pin * Math.cos(t * DEG), S[1] + pin * Math.sin(t * DEG)];
  const off = [UNIT.tie[0] - UNIT.arm[0], UNIT.tie[1] - UNIT.arm[1]];      // 팔 끝 → 막대가 걸리는 곳
  const A = meet(P, ARM.len, [c[0] - off[0], c[1] - off[1]], rod, -1), T = [A[0] + off[0], A[1] + off[1]], ax = [A[0] - UNIT.arm[0], A[1] - UNIT.arm[1]];
  const f = ([x, y]) => [x * dir, y];
  return { P: f(P), S: f(S), pin: f(c), A: f(A), tie: f(T), axle: f(ax), w: ax[1] - WHEEL, arm: ang(f(P), f(A)), rod: ang(f(c), f(T)), crank: ang(f(S), f(c)) };
}
const bisect = (f, lo, hi) => { for (let i = 0; i < 50; i++) { const m = (lo + hi) / 2; if (f(m) > 0) hi = m; else lo = m; } return (lo + hi) / 2; };
const peak = (k, s) => { let b = 0; for (let t = -120; t <= 120; t += 0.5) if (s * lift(k, t).w > s * lift(k, b).w) b = t; return b; };
/** 서보 각: 앞바퀴 위 · 아래, 뒷바퀴 위 · 평지 · 아래 */
export const SERVO = { front: { up: peak('F', 1), down: peak('F', -1) }, rear: { up: peak('R', 1), down: 0, flat: 0 } };
const FLAT = lift('F', SERVO.front.down).w;                     // 네 바퀴로 설 때의 바퀴 바닥 (굴림대는 바닥에서 이만큼 뜸)
const RISE = 29;                                               // 뒷바퀴를 더 내려 몸을 올리는 높이 (두 턱 28.1과 30의 사이)
const rearAt = (w) => bisect((t) => lift('R', t).w - w, peak('R', -1), SERVO.rear.up);
SERVO.rear.flat = rearAt(FLAT); SERVO.rear.down = rearAt(FLAT - RISE);
export const LIFT = -FLAT;

/** 계단의 높이. x = 첫 턱에서 앞으로 */
export const ground = (x) => (x < 0 ? 0 : STAIRS.tops[Math.min(STAIRS.tops.length - 1, Math.floor(x / STAIRS.depth))]);
/** 반지름 r인 바퀴의 축이 x에 있을 때, 바퀴 바닥이 내려갈 수 있는 가장 낮은 높이 */
function rest(x, r) { let m = -1e9; for (let i = -40; i <= 40; i++) { const d = r * i / 40; m = Math.max(m, ground(x + d) - (r - Math.sqrt(Math.max(0, r * r - d * d)))); } return m; }
export const CG = 13;                                           // 무게중심 x (도면 생성기가 재는 값과 맞춤)
/** 몸이 x에 있고 서보가 f · r일 때 서는 자세: y 몸의 높이, tilt 앞이 들린 각, on 버티는 두 곳 */
export function stand(x, f, r) {
  const F = lift('F', f), R = lift('R', r);
  const C = [['frontWheel', F.axle[0], WHEEL, F.w], ['frontRoller', ROLL.F, ROLLER, 0], ['rearRoller', ROLL.R, ROLLER, 0], ['rearWheel', R.axle[0], WHEEL, R.w]].map(([n, cx, rr, w]) => ({ n, x: cx, y: rest(x + cx, rr) - w }));
  let best = null;
  for (const a of C) for (const b of C) if (a.x > CG && b.x <= CG) {
    const k = (a.y - b.y) / (a.x - b.x), y = b.y - k * b.x;
    if (C.every((c) => y + k * c.x >= c.y - 1e-6)) best = { y, tilt: Math.atan(k) / DEG, on: [a.n, b.n], margin: Math.min(a.x - CG, CG - b.x) };
  }
  return best;
}

const EDGE = { stop: 12, roller: 4, belly: 42, over: 100 };     // 턱 앞에서 멈추는 틈, 굴림대가 물러나는 틈, 배 밑 센서의 자리, 뒷바퀴를 내리는 자리
/** 오르는 차례. 칸마다 여덟 동작: { x 몸이 갈 곳, f 앞 서보, r 뒤 서보 } */
export const START = -170;
export const STEPS = (() => {
  const { front: a, rear: b } = SERVO, S = [], ax = lift('F', a.down).axle[0];
  STAIRS.tops.forEach((_, i) => {
    const e = i * STAIRS.depth, near = e - ax - WHEEL - EDGE.stop, touch = e - ROLL.F - ROLLER - EDGE.roller;
    S.push(['drive', near, a.down, b.flat], ['frontUp', near, a.up, b.flat], ['drive', touch, a.up, b.flat], ['bodyUp', touch, a.down, b.down],
      ['drive', e + EDGE.belly, a.down, b.down], ['rearUp', e + EDGE.belly, a.down, b.up], ['drive', e + EDGE.over, a.down, b.up], ['rearDown', e + EDGE.over, a.down, b.flat]);
  });
  return S.map(([id, x, f, r]) => ({ id, x, f, r }));
})();
/** 차례 p (0 = 처음, k = k번째 동작이 끝남)의 자리와 서보 각 */
export function climb(p) {
  const q = Math.max(0, Math.min(STEPS.length, p)), i = Math.min(STEPS.length - 1, Math.floor(q)), k = q - i;
  const a = i ? STEPS[i - 1] : { x: START, f: SERVO.front.down, r: SERVO.rear.flat }, b = STEPS[i];
  if (b.id === 'bodyUp') {      // 몸이 기울지 않게: 뒤 서보는 앞바퀴가 윗단에 닿은 뒤부터, 앞바퀴가 내려가는 만큼 따라 내린다
    const f = a.f + (b.f - a.f) * k, w = lift('F', f).w - RISE;
    return { x: a.x, f, r: rearAt(Math.max(FLAT - RISE, Math.min(FLAT, w))) };
  }
  return { x: a.x + (b.x - a.x) * k, f: a.f + (b.f - a.f) * k, r: a.r + (b.r - a.r) * k };
}
export const REST = { battery: 'front', x: START, f: SERVO.front.down, r: SERVO.rear.flat, roll: 0 };

/** 모든 묶음: 이름 → { in: 붙어 있는 묶음, p: [x, y] (붙은 묶음이 조립 자세일 때의 자리), a: 각 } */
export function poses(s = {}) {
  const q = { ...REST, ...s }, P = {}, b = stand(q.x, q.f, q.r) || { y: LIFT, tilt: 0 };
  P.body = { p: [q.x - START, b.y - LIFT], a: b.tilt };
  const far = q.x - REST.x + (q.roll || 0), spin = -far / WHEEL / DEG, roll = -far / ROLLER / DEG;
  for (const [k, t] of [['F', q.f], ['R', q.r]]) {
    const l = lift(k, t), up = [l.P[0], l.P[1] + ARM.gap];
    P[`${k}_low`] = { in: 'body', p: l.P, a: l.arm }; P[`${k}_top`] = { in: 'body', p: up, a: l.arm };
    P[`${k}_unit`] = { in: 'body', p: l.axle, a: 0 }; P[`${k}_wheel`] = { in: `${k}_unit`, p: lift(k, REST[k.toLowerCase()]).axle, a: spin };
    P[`${k}_crank`] = { in: 'body', p: l.S, a: l.crank }; P[`${k}_rod`] = { in: 'body', p: l.pin, a: l.rod };
    P[`${k}_roller`] = { in: 'body', p: [ROLL[k], ROLLER], a: roll };
  }
  return P;
}
