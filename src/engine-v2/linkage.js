// 밸브가 움직이는 4기통 엔진의 치수와 움직임. 도면 생성기(tools/engine_v2_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 자리 (mm): x = 앞에서 볼 때 오른쪽, y = 위, z = 앞(바람개비 쪽). 원점 = 크랭크축의 가운데. 세계 좌표는 [−x, LIFT + y, −z] (앞이 −z)
// 모든 묶음은 앞뒤로 누운 축 둘레로 돈다. 각 a(도)는 앞에서 볼 때 시계 반대 방향이 +. 크랭크 t(도)는 시계 방향이 +, 1번 피스톤이 맨 아래일 때 0
const DEG = Math.PI / 180;
export const BASE = -39;                                     // 바닥판 윗면 (모터 기둥 L자의 구멍이 정함)
export const LIFT = 30 + 1.6 - BASE;                         // 발 30 + 바닥판
export const CRANK = { r: 10, rod: 30, arm: 40, post: -40, y: [40, 50], turn: [180, 0, 0, 180] };      // 핀, 막대, 나란한 두 팔의 길이와 축(피스톤 핀보다 10, 20 위), 기통마다 크랭크 각
/** 사슬: 36마디를 이 18개짜리 톱니 휠 둘에 감음. 크랭크 두 바퀴 = 사슬 한 바퀴. H = 두 휠의 축 사이 */
export const CHAIN = { n: 36, H: 89.8, mid: 31.5, lobe: 7, front: -7.5, rear: -25.5 };                 // lobe = 고무를 끼운 마디 수, front · rear = 크랭크 0에서 첫 고무 마디의 자리
export const ROCKER = { x: 35, y: 115, arm: 20, pad: 3.3 };   // 밸브 흔들대: 축, 따라가는 기둥까지, 기둥(육각 5.5)의 반지름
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
/** 흔들대가 밀려난 각: 따라가는 기둥이 마디와 고무의 겉면에 닿는 자리 (고무가 없으면 마디 위에 얹힘) */
export function push(which, sx, t) {
  const near = [];
  for (let i = 0; i < CHAIN.n; i++) { const f = chainFrame(chainAt(which, t, i)); if (Math.abs(f.c[1] + 33 * f.n[1] - 95) < 22 && f.n[0] * sx > 0) near.push([f, i < CHAIN.lobe]); }
  const clear = (a) => {
    const x = sx * (ROCKER.x + ROCKER.arm * Math.sin(a * DEG)), y = ROCKER.y - ROCKER.arm * Math.cos(a * DEG);
    return near.every(([f, rub]) => {
      const dx = x - f.c[0], dy = y - f.c[1], r = dx * f.n[0] + dy * f.n[1], q = dx * f.t[0] + dy * f.t[1], s = Math.abs(q);
      const far = (half, top) => Math.hypot(Math.max(0, s - half), Math.max(0, r - top)) >= ROCKER.pad;
      return far(4, 33) && Math.hypot(s - 4.5, r - 31.5) >= ROCKER.pad + 2.7 && (!rub || far(3.75, 35.5));
    });
  };
  let lo = -2, hi = 20;
  for (let i = 0; i < 30; i++) { const m = (lo + hi) / 2; if (clear(m)) hi = m; else lo = m; }
  return hi;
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
  for (const k in ROCKERS) { const [c, s] = ROCKERS[k]; out[k] = { p: [s * ROCKER.x, ROCKER.y], a: s * push(c, s, t) }; }
  return out;
}
