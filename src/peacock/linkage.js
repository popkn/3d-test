// 서보 하나로 꼬리 깃을 부채처럼 펴는 링크. 뒤에서 본 좌표 [x, y] mm (y는 중간 깃 축 높이에서 잰 값)
// 값은 assembly.js의 TRACK.tail (도면 생성기가 만듦)
const DEG = Math.PI / 180;

/** 축 p에서 깃을 따라 r만큼 간 점. m = 바깥으로 벌어진 각 (°). 오른쪽 기준 (왼쪽은 x 부호만 바꿈) */
export function onFeather(p, r, m) {
  return [p[0] + r * Math.sin(m * DEG), p[1] + r * Math.cos(m * DEG)];
}

/** 서보가 t° 돌았을 때 (0 = 접음) 서보 팔 끝. R = 아래 끝, L = 위 끝 */
export function hornPoint(k, t, T) {
  const a = (T.fold - t) * DEG, r = k === 'R' ? -T.rLow : T.rHigh;
  return [T.servo[0] + r * Math.sin(a), T.servo[1] + r * Math.cos(a)];
}

/** 깃 1이 m1°일 때 막대 [r1, r2, 길이]로 이어진 깃 2의 각 (guess에 가까운 쪽) */
function follow(p1, m1, p2, [r1, r2, L], guess) {
  const a = onFeather(p1, r1, m1), dx = a[0] - p2[0], dy = a[1] - p2[1], d = Math.hypot(dx, dy);
  const b = Math.atan2(dx, dy) / DEG, k = Math.acos((r2 * r2 + d * d - L * L) / (2 * r2 * d)) / DEG;
  return Math.abs(b - k - guess) < Math.abs(b + k - guess) ? b - k : b + k;
}

/** 서보 t°일 때 한쪽 깃 세 장이 바깥으로 벌어진 각 { I, M, O } (°). experiment = 안쪽 막대를 한 칸 위 구멍에 이음 */
export function fan(k, t, T, experiment = false) {
  const h = hornPoint(k, t, T), s = k === 'R' ? 1 : -1, P = T.pivots, L = T.rods[k], q = T.lever;
  const dx = s * h[0] - P.M[0], dy = h[1], d = Math.hypot(dx, dy);
  const M = 90 - (Math.atan2(dy, dx) - Math.acos((q * q + d * d - L * L) / (2 * q * d))) / DEG;
  const mi = experiment ? T.miX : T.mi;
  return { I: follow(P.M, M, P.I, mi, M * mi[0] / mi[1]), M, O: follow(P.M, M, P.O, T.mo, 1.5 * M) };
}
