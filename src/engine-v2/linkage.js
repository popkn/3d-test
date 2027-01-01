// 밸브가 움직이는 4기통 엔진의 치수와 움직임. 도면 생성기(tools/engine_v2_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 자리 (mm): x = 앞에서 볼 때 오른쪽, y = 위, z = 앞(바람개비 쪽). 원점 = 크랭크축의 가운데. 세계 좌표는 [−x, LIFT + y, −z] (앞이 −z)
// 모든 묶음은 앞뒤로 누운 축 둘레로 돈다. 각 a(도)는 앞에서 볼 때 시계 반대 방향이 +. 크랭크 t(도)는 시계 방향이 +, 1번 피스톤이 맨 아래일 때 0
const DEG = Math.PI / 180;
export const BASE = -39;                                     // 바닥판 윗면 (모터 기둥 L자의 구멍이 정함)
export const LIFT = 30 + 1.6 - BASE;                         // 발 30 + 바닥판
export const CRANK = { r: 10, rod: 30, arm: 40, post: -40, y: [40, 50], turn: [180, 0, 0, 180] };      // 핀, 막대, 나란한 두 팔의 길이와 축(피스톤 핀보다 10, 20 위), 기통마다 크랭크 각
/** 사슬: 36마디를 이 18개짜리 톱니 휠 둘에 감음. 크랭크 두 바퀴 = 사슬 한 바퀴. H = 두 휠의 축 사이 */
export const CHAIN = { n: 36, H: 89.8, mid: 31.5, lobe: 7, front: -7.5, rear: -25.5 };                 // lobe = 고무를 끼운 마디 수, front · rear = 크랭크 0에서 첫 고무 마디의 자리
export const ROCKER = { x: 35, y: 105, arm: 20, edge: 4, half: 14.7 };   // 밸브 흔들대: 축, 신발판의 핀까지, 핀에서 신발판의 가장자리까지, 신발판이 닿는 길이의 반(끝의 모서리가 기울어 나오는 만큼 더함)
export const FAN = { x: 5, y: 44.6 };
/** 흔들대 넷: 누르는 사슬, 왼쪽(−1) · 오른쪽(1), 여는 밸브 [배기 기통, 흡기 기통] */
export const ROCKERS = { FL: ['front', -1, [1, 2]], FR: ['front', 1, [3, 1]], RL: ['rear', -1, [4, 3]], RR: ['rear', 1, [2, 4]] };
/** 점화 차례: 반 바퀴마다 */
export const FIRE = [3, 4, 2, 1];

/** 크랭크 t에서 불이 켜지는 기통(1~4)과, 그 반 바퀴가 지난 만큼 k(0 ~ 1) */
export const firing = (t) => { const h = (((t % 720) + 720) % 720) / 180; return { n: FIRE[Math.floor(h)], k: h % 1 }; };

/** 사슬 위의 자리 u(마디). 0 = 왼쪽 위 접점, 위로 돌아 9 = 오른쪽 위, 18 = 오른쪽 아래. 돌려주는 것: 휠 쪽 축의 자리 c, 바깥쪽 n, 가는 쪽 t */
export function chainFrame(u) {
  const H = CHAIN.H, s = H / 9; u = ((u % 36) + 36) % 36;
  const arc = (y, d) => { const a = d * DEG; return { c: [0, y], n: [Math.cos(a), Math.sin(a)], t: [Math.sin(a), -Math.cos(a)] }; };
  if (u < 9) return arc(H, 180 - 20 * u);
  if (u < 18) return { c: [0, H - (u - 9) * s], n: [1, 0], t: [0, -1] };
  if (u < 27) return arc(0, -20 * (u - 18));
  return { c: [0, (u - 27) * s], n: [-1, 0], t: [0, 1] };
}
export const chainAt = (which, t, i = 0) => CHAIN[which] + t / 20 + i;
/** 마디 하나의 겉에서 판에 닿을 수 있는 점(신발판 끝이 마디 가운데에 걸릴 때도 있어 촘촘히 둠) [가는 쪽 q, 바깥쪽 r]: 마디 몸, 이음 고리, 고무 */
const BODY = [-4, -3, -2, -1, 0, 1, 2, 3, 4].map((q) => [q, 33]), RUB = [[-3.75, 35], [-3.25, 35.5], [-1.6, 35.5], [0, 35.5], [1.6, 35.5], [3.25, 35.5], [3.75, 35]];
const KNOB = Array.from({ length: 13 }, (_, i) => { const a = (30 + i * 10) * DEG; return [4.5 - 1.8 * Math.cos(a), 31.5 + 1.8 * Math.sin(a)]; });
/** 흔들대가 밀려난 각 a와 신발판이 기운 정도 tilt(도). 신발판은 핀에 자유롭게 걸려 마디 이음 두세 개에 함께 얹히므로, 이음이 하나씩 지나가도 밸브가 떨리지 않는다 */
export function push(which, sx, t) {
  const pts = [];
  for (let i = 0; i < CHAIN.n; i++) {
    const f = chainFrame(chainAt(which, t, i));
    if (f.n[0] * sx < 0.3 || f.c[1] + 33 * f.n[1] < 50) continue;
    for (const [q, r] of [...BODY, ...KNOB, ...(i < CHAIN.lobe ? RUB : [])]) pts.push([sx * (f.c[0] + q * f.t[0] + r * f.n[0]), f.c[1] + q * f.t[1] + r * f.n[1]]);
  }
  let a = 0, m = 0;
  for (let k = 0; k < 6; k++) {
    const y = ROCKER.y - ROCKER.arm * Math.cos(a), near = pts.filter((p) => Math.abs(p[1] - y) < ROCKER.half), up = near.filter((p) => p[1] >= y), dn = near.filter((p) => p[1] < y);
    let x = -99;
    for (const p of up) for (const q of dn) { const s = (p[0] - q[0]) / (p[1] - q[1]), v = q[0] + s * (y - q[1]); if (v > x) { x = v; m = s; } }
    a = Math.asin((x + ROCKER.edge * Math.hypot(1, m) - ROCKER.x) / ROCKER.arm);
  }
  return { a: a / DEG, tilt: Math.atan(m) / DEG };
}

export const REST = { t: 0, fan: 0 };
/** 묶음마다 축의 자리 p와 각 a */
export function poses({ t, fan } = REST) {
  const { r, rod, arm, post, y } = CRANK;
  const out = { crank: { p: [0, 0], a: -t }, topF: { p: [0, CHAIN.H], a: -t }, topR: { p: [0, CHAIN.H], a: -t }, fan: { p: [FAN.x, FAN.y], a: -fan } };
  CRANK.turn.forEach((a0, i) => {
    const a = (a0 + t) * DEG, pin = [r * Math.sin(a), r * Math.cos(a)];
    let b = 0;                                                                     // 나란한 팔의 각: 막대의 길이가 꼭 맞을 때까지
    const P = (q) => [post + arm * Math.cos(q), y[0] - 10 + arm * Math.sin(q)];
    let lo = -0.5, hi = 0.5;
    for (let k = 0; k < 40; k++) { b = (lo + hi) / 2; const q = P(b); if (Math.hypot(q[0] - pin[0], q[1] - pin[1]) > rod) hi = b; else lo = b; }
    const q = P(b), n = i + 1;
    out['rod' + n] = { p: pin, a: Math.atan2(q[1] - pin[1], q[0] - pin[0]) / DEG - 90 };
    out['pis' + n] = { p: q, a: 0 };
    out['lo' + n] = { p: [post, y[0]], a: b / DEG };
    out['hi' + n] = { p: [post, y[1]], a: b / DEG };
  });
  for (const k in ROCKERS) {
    const [c, s] = ROCKERS[k], { a, tilt } = push(c, s, t);
    out[k] = { p: [s * ROCKER.x, ROCKER.y], a: s * a };
    out['s' + k] = { p: [s * (ROCKER.x + ROCKER.arm * Math.sin(a * DEG)), ROCKER.y - ROCKER.arm * Math.cos(a * DEG)], a: -s * tilt };      // 신발판
  }
  return out;
}
