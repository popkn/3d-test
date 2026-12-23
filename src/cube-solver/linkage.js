// 큐브 맞추는 로봇의 막대 계산. 도면 생성기(tools/cube_solver_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 접시 좌표 [x, y, z] (mm). x = 큐브가 밀려 가는 쪽, y = 위, z = 뒤. 원점 = 큐브가 놓이는 접시 바닥의 가운데. 세계 좌표는 y에 LIFT를 더한 값
//   각은 모두 그 축의 + 방향을 엄지로 한 오른손 방향이 +
const DEG = Math.PI / 180;
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
const at = (p, a, r) => [p[0] + r * Math.cos(a * DEG), p[1] + r * Math.sin(a * DEG)];
/** 두 원이 만나는 점. s = a → b를 볼 때 왼쪽(+1) · 오른쪽(−1) */
function meet(a, ra, b, rb, s) {
  const d = Math.hypot(b[0] - a[0], b[1] - a[1]), k = (ra * ra - rb * rb + d * d) / (2 * d), h = Math.sqrt(Math.max(0, ra * ra - k * k));
  const ux = (b[0] - a[0]) / d, uy = (b[1] - a[1]) / d;
  return [a[0] + k * ux - s * h * uy, a[1] + k * uy + s * h * ux];
}
export const LIFT = 114.5;                                    // 바닥에서 접시 바닥까지
export const CUBE = 57;
// 접시: rim = 테두리 높이, gap = 테두리 안쪽 면까지, max = 가운데에서 돌리는 각, over = 더 돌리는 각
export const TRAY = { rim: 11.2, gap: 30.6, max: 90, over: 6 };
// 넘기는 팔 (서보 2): 축 [x, y], 롤러 반지름, 쉬는 각, 끝까지 간 각
//   롤러는 팔 끝에 매달린 발톱 끝에 있다. pin = 발톱의 축 [팔을 따라, 팔의 + 쪽], claw = 발톱 길이, lean = 멈춤턱에 닿았을 때 발톱의 각 (팔 기준, 팔 안쪽을 보면 180)
//   밀 때는 멈춤턱이 막고, 돌아올 때는 발톱이 접혀 롤러가 큐브 윗면을 타고 넘는다. 다시 펴는 힘은 발톱의 무게
export const FLIP = { P: [-30, -62.4], r: 3.2, rest: 20, end: 82, pin: [150, 5], claw: 20, lean: 189 };
// 옆 벽 (모터 1 · 2): 다리의 축 [y, z], 지렛대, 크랭크축 [y, z], 핀, 막대. 각 = 바깥으로 기운 각
export const WALL = { P: [-27.4, 45], lever: 30, M: [-62.4, 80], r: 10, rod: 30, closed: -0.7, open: 15.5, face: 29.4, top: 46.6, low: 28.6 };
// 색 센서 팔 (모터 3), 위에서 본 [z, x]: 팔의 축, 지렛대, 센서 창까지, 크랭크축, 핀, 막대
export const SCAN = { P: [110, -15], lever: 20, arm: 110, M: [89.5, 40], r: 10, rod: 55, eye: 71.4 };
// 밀어 넣기 (모터 4), [x, y]: 팔의 축, 지렛대, 크랭크축, 핀, 막대, 롤러의 자리 [팔을 따라, 앞으로]
export const PUSH = { P: [-75, -77.4], lever: 30, M: [-129.25, -62.4], r: 10, rod: 50, tip: [110, 30], shelf: 13.2 };

/** 옆 벽. side = 1 뒤(+z) · −1 앞(−z), lean = 바깥으로 기운 각. [y, z] 자리는 side = 1일 때의 값 */
export function wall(lean) {
  const E = at(WALL.P, lean + 90, WALL.lever), C = meet(WALL.M, WALL.r, E, WALL.rod, 1);
  return { E, C, crank: ang(WALL.M, C), rod: ang(C, E) };
}
/** 색 센서 팔: 크랭크 각 → 팔의 각 (−z 쪽이 0, + = x 쪽) */
export function scan(t) {
  const C = at(SCAN.M, t, SCAN.r), E = meet(C, SCAN.rod, SCAN.P, SCAN.lever, -1), a = ang(SCAN.P, E);
  const eye = at(SCAN.P, a, SCAN.arm);
  return { C, E, arm: a, rod: ang(C, E), x: eye[1], z: eye[0] };
}
/** 밀어 넣기: 크랭크 각 → 팔의 각 (x축에서), 롤러의 자리 */
export function push(t) {
  const C = at(PUSH.M, t, PUSH.r), E = meet(C, PUSH.rod, PUSH.P, PUSH.lever, 1), a = ang(PUSH.P, E), p = at(PUSH.P, a, PUSH.tip[0]), q = at(p, a - 90, PUSH.tip[1]);
  return { C, E, arm: a, rod: ang(C, E), x: q[0], y: q[1] };
}
/** 넘기는 팔: 팔의 각 · 발톱이 접힌 각 → 발톱의 축, 롤러의 자리 */
export function flip(a, fold = 0) {
  const o = at(FLIP.P, a, FLIP.pin[0]), A = at(o, a + 90, FLIP.pin[1]), claw = a + FLIP.lean - fold;
  return { A, claw, tip: at(A, claw, FLIP.claw) };
}
/** 큐브가 접시에 놓여 있을 때, 돌아오는 팔의 롤러가 큐브 위를 넘으려면 발톱이 접히는 각 */
export function folded(a) {
  const h = CUBE / 2;
  for (let f = 0; f < 90; f += 0.25) { const [x, y] = flip(a, f).tip; if (Math.hypot(Math.max(0, x - h), Math.max(0, y - CUBE)) >= FLIP.r) return f; }
  return 90;
}
const best = (f, s) => { let b = 0; for (let t = 0; t < 360; t += 0.5) if (s * f(t) > s * f(b)) b = t; return b; };
/** 크랭크의 양 끝: 센서가 접시 앞(−x)에 비킨 자리 · 접시 뒤(+x)에 비킨 자리, 밀대가 뒤 · 앞 */
export const PARK = { front: best((t) => scan(t).x, -1), back: best((t) => scan(t).x, 1) };
export const STROKE = { back: best((t) => push(t).x, -1), front: best((t) => push(t).x, 1) };

export const REST = { tray: 0, flip: FLIP.rest, fold: 0, wallF: WALL.open, wallB: WALL.open, scan: PARK.front, push: STROKE.back };
/** 모든 묶음: 이름 → { axis, p: [x, y, z], a: 각 }. 각의 0은 축 x = +y, 축 y = +z, 축 z = +x */
export function poses(s = {}) {
  const q = { ...REST, ...s }, P = {};
  P.tray = { axis: 'y', p: [0, 0, 0], a: q.tray };
  P.flip = { axis: 'z', p: [...FLIP.P, 0], a: q.flip };
  const l = flip(q.flip, q.fold);
  P.claw = { axis: 'z', p: [...l.A, 0], a: l.claw };
  for (const [k, sd] of [['F', -1], ['B', 1]]) {
    const w = wall(q[`wall${k}`]), p = ([y, z]) => [0, y, z * sd];
    P[`wall${k}`] = { axis: 'x', p: p(WALL.P), a: sd * q[`wall${k}`] };
    P[`crank${k}`] = { axis: 'x', p: p(WALL.M), a: sd * w.crank };
    P[`rod${k}`] = { axis: 'x', p: p(w.C), a: sd * w.rod };
  }
  const c = scan(q.scan), h = push(q.push);
  P.scan = { axis: 'y', p: [SCAN.P[1], 0, SCAN.P[0]], a: c.arm };
  P.crankS = { axis: 'y', p: [SCAN.M[1], 0, SCAN.M[0]], a: q.scan };
  P.rodS = { axis: 'y', p: [c.C[1], 0, c.C[0]], a: c.rod };
  P.push = { axis: 'z', p: [...PUSH.P, 0], a: h.arm };
  P.crankP = { axis: 'z', p: [...PUSH.M, 0], a: q.push };
  P.rodP = { axis: 'z', p: [...h.C, 0], a: h.rod };
  return P;
}
