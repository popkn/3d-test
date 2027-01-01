// 날개가 움직이는 포뮬러카의 치수와 움직임 (mm, °). 도면 생성기와 3D가 이 파일 하나를 함께 쓴다
// 좌표: x 오른쪽, y 위, 앞 = −z. 바닥 y = −1.6
const DEG = Math.PI / 180;

/** 바퀴: 축 높이 · 앞뒤 축 · 가운데 x */
export const WHEEL = { y: 38.4, zf: -150, zr: 140, x: 104.5, r: 40 };
/** 조향 (steering-car의 앞바퀴 묶음): 꺾이는 축, 조향 팔 [안쪽, 뒤], 잇는 막대 가운데에서 미는 막대까지 x, 서보 축 · 막대 */
export const STEER = { pivot: [75, -155], arm: [20, 60], tieAt: 25, servo: [-10, -60], horn: 30, rod: 55 };
/** 앞 날개: 앞 판의 축 P1, 뒤 판의 축 P2 [y, z] (두 판은 나란히 돎). 레버의 핀(축에서, 판이 누웠을 때): 밀대 a, 잇는 막대 b1 · b2. 크랭크 축 c, 반지름, 막대 */
export const FRONT = { p1: [35.2, -265], p2: [35.2, -235], a: [28.4, 20], b1: [18.4, 20], b2: [18.4, 20], link: 30, c: [82.2, -190], r: 10, rod: 70 };
/** 옆 날개판: 축 x, 축 z들, 레버, 첫 날개판에서 밀대가 걸리는 긴 레버, 크랭크 축 z, 반지름, 막대 */
export const SIDE = { x: 75, z: [-40, -20, 0, 20, 40, 60], lever: 20, arm: 30, c: 40, r: 10, rod: 100 };
/** 뒤 날개: 축 y 셋, 축 z, 레버, 서보 축 [y, z] */
export const REAR = { y: [104.8, 134.8, 164.8], z: 195, lever: 20, servo: [124.8, 155] };
/** 피스톤: 크랭크 반지름, 막대, 나란한 팔이 걸리는 축 [y, z, 팔 길이, 뻗는 쪽] */
export const PISTON = { r: 10, rod: 60, post: [[103.2, 90, 40, 1], [104.8, 190, 30, -1]] };
/** 처음 자세 */
export const REST = { steer: 0, front: 0, side: 0, rear: 0, left: 90, right: 0 };

/** 두 원이 만나는 점 가운데 near에 가까운 점 */
function meet(a, ra, b, rb, near) {
  const dx = b[0] - a[0], dz = b[1] - a[1], d = Math.hypot(dx, dz), k = (ra * ra - rb * rb + d * d) / (2 * d), h = Math.sqrt(Math.max(0, ra * ra - k * k));
  const p = [1, -1].map((q) => [a[0] + (k * dx + q * h * dz) / d, a[1] + (k * dz - q * h * dx) / d]);
  return Math.hypot(p[0][0] - near[0], p[0][1] - near[1]) <= Math.hypot(p[1][0] - near[0], p[1][1] - near[1]) ? p[0] : p[1];
}
/** 위에서 보아 오른쪽(시계 방향)으로 t° 돌린 [x, z] */
const turnY = (v, t) => { const c = Math.cos(t * DEG), s = Math.sin(t * DEG); return [c * v[0] - s * v[1], s * v[0] + c * v[1]]; };
/** 뒤쪽이 a°만큼 들리게 돌린 [y, z] */
const lift = (v, a) => { const c = Math.cos(a * DEG), s = Math.sin(a * DEG); return [c * v[0] + s * v[1], c * v[1] - s * v[0]]; };
const ang = (v) => Math.atan2(v[1], v[0]) / DEG;

/** 왼쪽 앞바퀴가 left°(+ = 오른쪽)일 때의 조향 */
export function steerPose(left) {
  const { pivot: [px, pz], arm: [inside, back], servo, horn, rod, tieAt } = STEER, len = 2 * (px - inside);
  let a, b = [px - inside, pz + back];
  const n = Math.max(1, Math.ceil(Math.abs(left) / 2));
  for (let i = 1; i <= n; i++) { const q = turnY([inside, back], (left * i) / n); a = [q[0] - px, q[1] + pz]; b = meet([px, pz], Math.hypot(inside, back), a, len, b); }
  const right = ang([b[0] - px, b[1] - pz]) - ang([-inside, back]), f = (tieAt + len / 2) / len, j = [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f];
  const dx = servo[0] - j[0], dz = servo[1] - j[1], d = Math.hypot(dx, dz), k = (rod ** 2 - horn ** 2 + d * d) / (2 * d), h = Math.sqrt(rod ** 2 - k * k);
  const tip = [j[0] + (k * dx - h * dz) / d, j[1] + (k * dz + h * dx) / d];
  return { left, right, a, b, j, tip, servo: ang([tip[0] - servo[0], servo[1] - tip[1]]) };
}
/** 앞 날개 크랭크 k°(0 = 판이 누운 죽은점, 180 = 선 죽은점)일 때 앞 판 a1, 뒤 판 a2 (뒤쪽이 들린 각) */
const LA = Math.hypot(...FRONT.a), K0 = (() => { let b = [1e9]; for (let k = 0; k < 360; k += 0.25) { const q = frontRaw(k); if (q.a1 < b[0]) b = [q.a1, k]; } return b[1]; })();
function frontRaw(k) {
  const F = FRONT, pin = [F.c[0] + F.r * Math.sin(k * DEG), F.c[1] + F.r * Math.cos(k * DEG)];
  const t = meet(F.p1, Math.hypot(...F.a), pin, F.rod, [F.p1[0] + 30, F.p1[1] + 10]);
  return { k, pin, tip: t, a1: ang(F.a) - ang([t[0] - F.p1[0], t[1] - F.p1[1]]) };
}
export function frontPose(k) {
  const F = FRONT, q = frontRaw(K0 - k), b1 = lift(F.b1, q.a1), m = [F.p1[0] + b1[0], F.p1[1] + b1[1]];
  const e = meet(F.p2, Math.hypot(...F.b2), m, F.link, [m[0], m[1] + F.link]), a2 = ang(F.b2) - ang([e[0] - F.p2[0], e[1] - F.p2[1]]);
  return { ...q, m, e, a2 };
}
/** 옆 크랭크 k°(0 = 닫힌 죽은점, 180 = 열린 죽은점)일 때 오른쪽 · 왼쪽 레버의 각 (0 = 안쪽, + = 앞으로 열림) */
export function sidePose(k) {
  const S = SIDE, pin = [S.r * Math.sin(k * DEG), S.c + S.r * Math.cos(k * DEG)], out = { k, pin };
  for (const [n, s] of [['R', 1], ['L', -1]]) {
    const e = meet([s * S.x, S.z[0]], S.arm, pin, S.rod, [s * (S.x - S.arm), S.z[0] - 6]);
    out[n] = { a: ang([S.x - s * e[0], S.z[0] - e[1]]), e };
  }
  return out;
}
/** 피스톤 크랭크 w°(0 = 핀이 위, + = 앞으로 구름) */
export function pistonPose(w) {
  const P = PISTON, c = [WHEEL.y, WHEEL.zr], pin = [c[0] + P.r * Math.cos(w * DEG), c[1] - P.r * Math.sin(w * DEG)];
  return { pin, j: P.post.map(([y, z, arm, s]) => { const o = [y - 10, z], j = meet(o, arm, pin, P.rod, [o[0], z + s * arm]); return { o, j, a: Math.asin((j[0] - o[0]) / arm) / DEG, s }; }) };
}

/** 모든 묶음의 자리 p와 돌아간 정도 r(차례로 [축, °]). 축 x는 뒤쪽이 들리는 쪽이 +, 축 y는 위에서 보아 오른쪽이 + */
export function poses(o = REST) {
  const q = { ...REST, ...o }, out = {}, X = (a) => ['x', a], Y = (a) => ['y', a];
  const st = steerPose(q.steer), [px, pz] = STEER.pivot, W = WHEEL;
  for (const [k, s, a, spin] of [['L', -1, st.left, q.left], ['R', 1, st.right, q.right]]) {
    out['kn' + k] = { p: [s * px, 0, pz], r: [Y(a)] };
    const c = turnY([s * (W.x - px), W.zf - pz], a);
    out['wF' + k] = { p: [s * px + c[0], W.y, pz + c[1]], r: [Y(a), X(spin)] };
    out['wR' + k] = { p: [s * W.x, W.y, W.zr], r: [X(spin)] };
  }
  out.tie = { p: [st.a[0], 0, st.a[1]], r: [Y(ang([st.b[0] - st.a[0], st.b[1] - st.a[1]]))] };
  out.srod = { p: [st.j[0], 0, st.j[1]], r: [Y(ang([st.tip[0] - st.j[0], st.tip[1] - st.j[1]]))] };
  out.horn = { p: [STEER.servo[0], 0, STEER.servo[1]], r: [Y(ang([st.tip[0] - STEER.servo[0], st.tip[1] - STEER.servo[1]]))] };
  const f = frontPose(q.front), yz = (a, b) => -ang([b[1] - a[1], b[0] - a[0]]);          // 막대가 눕는 각: 뒤쪽이 들리면 +
  out.fw1 = { p: [0, ...FRONT.p1], r: [X(f.a1)] };
  out.fw2 = { p: [0, ...FRONT.p2], r: [X(f.a2)] };
  out.flink = { p: [0, ...f.m], r: [X(-yz(f.m, f.e))] };
  out.frod = { p: [0, ...f.tip], r: [X(-yz(f.tip, f.pin))] };
  out.fcr = { p: [0, ...FRONT.c], r: [X(f.k)] };                                            // 핀은 k = 0에서 뒤쪽
  const d = sidePose(q.side), S = SIDE;
  out.scr = { p: [0, 0, S.c], r: [Y(-q.side)] };                                            // 핀은 0에서 뒤쪽
  for (const [n, s] of [['R', 1], ['L', -1]]) {
    const { a, e } = d[n];
    S.z.forEach((z, i) => { out[`lv${n}${i}`] = { p: [s * S.x, 0, z], r: [Y(s * a)] }; });
    const b = turnY([s * -S.lever, 0], s * a); out['bar' + n] = { p: [s * S.x + b[0], 0, S.z[0] + b[1]], r: [] };
    out['slk' + n] = { p: [d.pin[0], 0, d.pin[1]], r: [Y(ang([e[0] - d.pin[0], e[1] - d.pin[1]]))] };
  }
  const R = REAR;
  R.y.forEach((y, i) => { out['rw' + i] = { p: [0, y, R.z], r: [X(q.rear)] }; });
  const t = lift([0, -R.lever], q.rear);
  out.rlink = { p: [0, R.y[1] + t[0], R.z + t[1]], r: [] };
  out.rrod = { p: [0, R.servo[0] + t[0], R.servo[1] + t[1]], r: [] };
  out.rhorn = { p: [0, ...R.servo], r: [X(q.rear)] };
  const e = pistonPose(q.left);
  e.j.forEach(({ o: c, j, a, s }, i) => {
    const n = i + 1;
    out['rod' + n] = { p: [0, ...e.pin], r: [X(ang([j[0] - e.pin[0], j[1] - e.pin[1]]) * -1)] };     // 0 = 막대가 위
    out['pis' + n] = { p: [0, ...j], r: [] };
    for (const [m, v] of [['lo', 10], ['hi', 20]]) out[m + n] = { p: [0, c[0] + v, c[1]], r: [X(s * a)] };
  });
  return out;
}
