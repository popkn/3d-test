// 크랭크 하나로 두 팔을 움직이는 링크. 옆에서 본 좌표 [앞, 위] mm (앞 = 세계 −Z)
// 값은 assembly.js의 TRACK (도면 생성기가 만듦)
const DEG = Math.PI / 180;

/** 크랭크 t° (앞 0°, 위 90°)일 때 핀 자리 */
export function pinPoint(t, T) {
  return [T.crank.r * Math.cos(t * DEG), T.crank.axisY + T.crank.r * Math.sin(t * DEG)];
}

/** 크랭크 t°일 때 팔 각도 (°, 앞쪽이 위로 +). front = 막대를 어깨 앞 구멍에 걺, 아니면 뒤 구멍 */
export function leverAngle(t, front, T) {
  const p = pinPoint(t, T), px = p[0], py = p[1] - T.arm.axisY, d = Math.hypot(px, py), s = front ? 1 : -1, { q } = T.arm, L = T.crank.rod;
  const a = Math.atan2(py, px) + s * Math.acos((q * q + d * d - L * L) / (2 * q * d));
  return Math.atan2(s * Math.sin(a), s * Math.cos(a)) / DEG;
}

/** 팔 a°일 때 팔 위의 점 (r = 어깨에서 앞으로, v = 위로) */
export function armPoint(r, v, a, T) {
  const c = Math.cos(a * DEG), s = Math.sin(a * DEG);
  return [r * c - v * s, T.arm.axisY + r * s + v * c];
}

/** 팔 a°일 때 북채 각도 (°). 받침 핀에 얹혀 있다가 끝이 북에 닿으면 채만 들린다 */
export function stickAngle(a, T) {
  const hand = armPoint(...T.arm.stickAt, a, T), S = T.stick;
  return Math.max(a + T.arm.droop, Math.asin(Math.max(-1, (S.drumTop + S.r - hand[1]) / S.len)) / DEG);
}
