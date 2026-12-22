// 짐 쌓는 로봇 팔의 링크 계산. 팔 좌표 = 서보 1 축에서 [위로 h, 앞으로 f] (mm), 각도는 위 0°, 앞 90°. T = TRACK.arm (도면 생성기가 만듦)
const DEG = Math.PI / 180;
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
const polar = (o, r, d) => [o[0] + r * Math.cos(d * DEG), o[1] + r * Math.sin(d * DEG)];

/** a에서 ra, b에서 rb 떨어진 점 (a → b의 side 쪽) */
function meet(a, ra, b, rb, side) {
  const dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy), k = (ra * ra - rb * rb + d * d) / (2 * d), h = Math.sqrt(ra * ra - k * k);
  return [a[0] + (k * dx - side * h * dy) / d, a[1] + (k * dy + side * h * dx) / d];
}

/** 두 서보 각도 → 관절의 자리와 각. e 팔꿈치, a 팔뚝 축, t 팔뚝 뒤 끝, p 긴 막대 아래, pin 짐판 핀, fore · rod = 팔뚝 · 긴 막대의 각 */
export function pose(t1, t2, T) {
  const e = polar(T.servo[0], T.upper, t1), a = [e[0] + T.neck, e[1]], p = polar(T.servo[1], T.horn2, t2);
  const t = meet(a, T.fore[0], p, T.rod, 1), fore = ang(t, a);
  return { t1, t2, e, a, p, t, fore, rod: ang(p, t), pin: polar(a, T.fore[1], fore) };
}

/** 짐판 핀을 (h, f)에 놓는 두 서보 각도 */
export function solve(h, f, T) {
  const e = meet(T.servo[0], T.upper, [h - T.neck, f], T.fore[1], -1), a = [e[0] + T.neck, e[1]], fore = ang(a, [h, f]);
  const p = meet(T.servo[1], T.horn2, polar(a, -T.fore[0], fore), T.rod, -1);
  return [ang(T.servo[0], e), ang(T.servo[1], p)];
}

/** 높이 h0 → h1로 올리는 세 가지 방법. u = 0 ~ 1에서의 두 서보 각도. way = 'two' 서보 2만 · 'once' 한 번에 · 'steps' 4칸으로 나눠 */
export function liftAngles(way, u, T, h0 = T.carry[0], h1 = T.h[1], f = T.f[0]) {
  const a = solve(h0, f, T), b = solve(h1, f, T), mix = (p, q, k) => [p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k];
  if (way === 'once') return mix(a, b, u);
  if (way === 'steps') {
    const i = Math.min(3, Math.floor(u * 4)), at = (k) => solve(h0 + ((h1 - h0) * k) / 4, f, T);
    return mix(at(i), at(i + 1), u * 4 - i);
  }
  let lo = b[1] - 30, hi = a[1];          // 서보 1은 그대로 두고 서보 2만 돌려 h1에 닿는 각
  for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (pose(a[0], m, T).pin[0] > h1) lo = m; else hi = m; }
  return [a[0], a[1] + (hi - a[1]) * u];
}
