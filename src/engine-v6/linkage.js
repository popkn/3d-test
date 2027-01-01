// 덮개가 열리는 6기통 엔진의 치수와 움직임. 도면 생성기(tools/engine_v6_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 자리 (mm): x = 앞에서 볼 때 오른쪽, y = 위, z = 앞(바람개비 쪽). 원점 = 크랭크축의 가운데. 세계 좌표는 [−x, LIFT + y, −z] (앞이 −z)
// 모든 묶음은 앞뒤로 누운 축 둘레로 돈다. 각 a(도)는 앞에서 볼 때 시계 반대 방향이 +. 크랭크 t(도)는 시계 방향이 +, 1번 크랭크 핀이 맨 위일 때 0
const DEG = Math.PI / 180;
export const BASE = -39;                                     // 바닥판 윗면 (모터를 단 기둥의 구멍이 정함)
export const LIFT = 30 + 1.6 - BASE;                         // 발 30 + 바닥판
/** 크랭크와 기통. V = 수직에서 기운 각, off = 기통 줄 전체를 [바깥, 위]로 옮긴 거리(120도 꺾쇠가 바닥판 구멍에 꼭 맞고, 피스톤이 줄의 한가운데를 지나게) */
export const CRANK = { r: 10, rod: 30, arm: 40, V: 30, z: [90, 0, -90], off: [-0.725, -0.275], y: [40, 50] };
/** 기통 1~6: 마디(0 앞, 1 가운데, 2 뒤), 줄(−1 왼쪽, 1 오른쪽), t = 0에서 핀의 각(위에서 시계 방향) */
export const CYL = [[0, -1, 0], [0, 1, 60], [1, -1, 240], [1, 1, 300], [2, -1, 120], [2, 1, 180]];
/** 사슬: 36마디를 이 18개짜리 톱니 휠 둘에 감음. 크랭크 두 바퀴 = 사슬 한 바퀴. rubber = 고무를 끼운 마디(크랭크 한 바퀴에 한 번씩 센서 앞을 지남) */
export const CHAIN = { n: 36, H: 89, rubber: [0, 1, 2, 18, 19, 20], start: 13.5 };
/** 덮개: 축 [±x, y], 미는 자리까지 att, 닫힘과 열림의 각(수평에서). 서보: 축, 팔에서 왼쪽 · 오른쪽 밀대를 단 자리, 밀대 */
export const LID = { x: 15, y: 95, att: 20, shut: -28, open: 22, servo: [-40, 50], horn: [35, 45], rod: 50 };
/** 점화 차례: 1/3 바퀴마다 [크랭크 각, 기통] */
export const FIRE = [[90, 3], [210, 6], [330, 1], [450, 4], [570, 5], [690, 2]];

/** 크랭크 t에서 터지고 있는 기통 n(1~6), 그 점화등 lamp(1 앞, 2 가운데, 3 뒤), 1/3 바퀴가 지난 만큼 k(0 ~ 1) */
export const firing = (t) => { const h = (((t - 90) % 720 + 720) % 720) / 120, n = FIRE[Math.floor(h)][1]; return { n, lamp: Math.ceil(n / 2), k: h % 1 }; };

/** 사슬 위의 자리 u(마디). 0 = 왼쪽 위 접점, 위로 돌아 9 = 오른쪽 위, 18 = 오른쪽 아래. 돌려주는 것: 휠 쪽 축의 자리 c, 바깥쪽 n, 가는 쪽 t */
export function chainFrame(u) {
  const H = CHAIN.H, s = H / 9; u = ((u % 36) + 36) % 36;
  const arc = (y, d) => { const a = d * DEG; return { c: [0, y], n: [Math.cos(a), Math.sin(a)], t: [Math.sin(a), -Math.cos(a)] }; };
  if (u < 9) return arc(H, 180 - 20 * u);
  if (u < 18) return { c: [0, H - (u - 9) * s], n: [1, 0], t: [0, -1] };
  if (u < 27) return arc(0, -20 * (u - 18));
  return { c: [0, (u - 27) * s], n: [-1, 0], t: [0, 1] };
}
export const chainAt = (t, i = 0) => CHAIN.start + t / 20 + i;

/** 기통 줄의 자리 [n 바깥, u 위] → [x, y] */
export const bank = (s, n, u) => { const c = Math.cos(CRANK.V * DEG), q = Math.sin(CRANK.V * DEG); return [s * (n * c + u * q), -n * q + u * c]; };

/** 서보 팔의 각 k(수평에서, 위가 +)에서 [왼쪽, 오른쪽] 밀대의 핀 p와 덮개의 각 g(바깥쪽으로 편 수평에서, 위가 +) */
function lids(k) {
  const { x, y, att, servo, horn, rod } = LID, p = horn.map((h) => [servo[0] + h * Math.cos(k * DEG), servo[1] + h * Math.sin(k * DEG)]);
  const g = [-1, 1].map((s, i) => {
    const dx = p[i][0] - s * x, dy = p[i][1] - y, d = Math.hypot(dx, dy);     // 덮개의 축에서 핀까지. 세 변을 아는 삼각형
    return Math.atan2(dy, s * dx) / DEG + Math.acos((att * att + d * d - rod * rod) / (2 * att * d)) / DEG;
  });
  return { p, g };
}
const solve = (g0) => { let lo = -40, hi = 40; for (let i = 0; i < 50; i++) { const k = (lo + hi) / 2, { g } = lids(k); if ((g[0] + g[1]) / 2 < g0) lo = k; else hi = k; } return lo; };
LID.k = [solve(LID.shut), solve(LID.open)];
/** 덮개를 연 정도 lid(0 닫힘 ~ 100 열림)에서 서보 팔의 각 */
export const hornAt = (lid) => LID.k[0] + (LID.k[1] - LID.k[0]) * lid / 100;

export const REST = { t: 0, lid: 0 };
/** 묶음마다 축의 자리 p와 각 a */
export function poses({ t, lid } = REST) {
  const { r, rod, arm, V, off, y } = CRANK;
  const out = { crank: { p: [0, 0], a: -t }, top: { p: [0, CHAIN.H], a: -t } };
  CYL.forEach(([, s, a0], i) => {
    const a = (a0 + t) * DEG, pin = [r * Math.sin(a), r * Math.cos(a)], n = i + 1;
    const P = (b) => bank(s, arm + off[0] - arm * Math.cos(b), y[0] - 10 + off[1] + arm * Math.sin(b));
    let lo = -0.6, hi = 0.6, q;                                                       // 나란한 팔의 각: 막대의 길이가 꼭 맞을 때까지
    for (let k = 0; k < 40; k++) { const b = (lo + hi) / 2; q = P(b); if (Math.hypot(q[0] - pin[0], q[1] - pin[1]) > rod) hi = b; else lo = b; }
    out['rod' + n] = { p: pin, a: Math.atan2(q[1] - pin[1], q[0] - pin[0]) / DEG - 90 };
    out['pis' + n] = { p: q, a: -s * V };
    out['lo' + n] = { p: bank(s, arm + off[0], y[0] + off[1]), a: -s * (V + lo / DEG) };
    out['hi' + n] = { p: bank(s, arm + off[0], y[1] + off[1]), a: -s * (V + lo / DEG) };
  });
  const k = hornAt(lid), { p, g } = lids(k);
  out.horn = { p: LID.servo, a: k };
  [-1, 1].forEach((s, i) => {
    const n = s < 0 ? 'L' : 'R', q = [s * (LID.x + LID.att * Math.cos(g[i] * DEG)), LID.y + LID.att * Math.sin(g[i] * DEG)];
    out['lid' + n] = { p: [s * LID.x, LID.y], a: s * g[i] };
    out['push' + n] = { p: p[i], a: Math.atan2(q[1] - p[i][1], q[0] - p[i][0]) / DEG - 90 };
  });
  return out;
}
