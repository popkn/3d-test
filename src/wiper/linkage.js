// 크랭크 하나로 두 와이퍼를 흔드는 링크. 뒤에서 본 좌표 [x, y] mm (세계 X, Y)
// 값은 assembly.js의 TRACK (도면 생성기가 만듦)
const DEG = Math.PI / 180;

/** 크랭크 t° (오른쪽 +X = 0°, 위 = 90°)일 때 핀 자리. r = 크랭크 길이 */
export function pinPoint(t, r, T) {
  const [x, y] = T.crank.axis;
  return [x + r * Math.cos(t * DEG), y + r * Math.sin(t * DEG)];
}

/** 크랭크 t°일 때 두 팔이 기운 각도 (°, 위 = 0, +X쪽 +). 두 팔은 늘 나란하다 */
export function wiperAngle(t, r, T) {
  const p = pinPoint(t, r, T), [px, py] = T.wiper.pivots[0], { lever, rod } = T.wiper;
  const dx = p[0] - px, dy = p[1] - py, d = Math.hypot(dx, dy);
  const h = Math.atan2(dy, dx) - Math.acos((lever * lever + d * d - rod * rod) / (2 * lever * d));
  return -(h / DEG + 90);
}

/** 팔 a°일 때 팔 위의 점. i = 0 첫째 팔, 1 둘째 팔. k = 축에서 날 쪽으로 (레버는 −) */
export function armPoint(i, k, a, T) {
  const [x, y] = T.wiper.pivots[i];
  return [x + k * Math.sin(a * DEG), y + k * Math.cos(a * DEG)];
}
