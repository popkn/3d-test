// 서보 하나로 두 상판을 올리는 링크. 앞에서 본 좌표 [x, y] mm
// 값은 assembly.js의 TRACK.bridge (도면 생성기가 만듦)
const DEG = Math.PI / 180;

/** 서보 a°(팔 위 끝이 오른쪽으로 기운 각)일 때 막대가 걸리는 팔 구멍. L = 위 끝, R = 아래 끝 */
export function armPin(k, a, B) {
  const s = k === 'L' ? 1 : -1;
  return [B.servo[0] + s * B.arm * Math.sin(a * DEG), B.servo[1] + s * B.arm * Math.cos(a * DEG)];
}

/** 서보 a°일 때 상판이 들린 각 (°). 0 = 누움 */
export function leafAngle(k, a, B) {
  const s = k === 'L' ? -1 : 1, p = armPin(k, a, B);
  const dx = s * p[0] - B.pivot[0], dy = p[1] - B.pivot[1], d = Math.hypot(dx, dy), r = Math.hypot(...B.lever);
  const lever = Math.atan2(dy, dx) + Math.acos((r * r + d * d - B.rods[k] ** 2) / (2 * r * d));
  return (Math.atan2(B.lever[1], B.lever[0]) - lever) / DEG;
}

/** 상판이 deg° 들렸을 때 레버 구멍 [x, y] */
export function leverPin(k, deg, B) {
  const s = k === 'L' ? -1 : 1, c = Math.cos(deg * DEG), n = Math.sin(deg * DEG), [u, v] = B.lever;
  return [s * (B.pivot[0] + u * c + v * n), B.pivot[1] - u * n + v * c];
}
