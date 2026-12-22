// 서보 하나로 집게 판 두 장을 나란히 여닫는 링크. 위에서 본 좌표 [x, z] mm (앞 = −z)
// 값은 assembly.js의 TRACK.grip (도면 생성기가 만듦)
const DEG = Math.PI / 180;

/** 서보 s° (막대의 앞 구멍이 오른쪽 0°, 앞 90°)일 때 막대 끝. R = 앞 구멍, L = 뒤 구멍 */
export function hornPoint(k, s, G) {
  const q = k === 'R' ? G.horn : -G.horn;
  return [q * Math.cos(s * DEG), G.servoZ - q * Math.sin(s * DEG)];
}

/** 축이 x0인 다리를 따라 r만큼 앞으로 간 점. m = 바깥으로 벌어진 각 (°) */
export function onLeg(k, x0, r, m, G) {
  return [(k === 'R' ? 1 : -1) * (x0 + r * Math.sin(m * DEG)), G.pivotZ - r * Math.cos(m * DEG)];
}

/** 서보 s°일 때 다리가 바깥으로 벌어진 각 (°) */
export function legAngle(k, s, G) {
  const h = hornPoint(k, s, G), L = G.rods[k], q = G.lever;
  const dx = (k === 'R' ? 1 : -1) * h[0] - G.outer, dy = G.pivotZ - h[1], d = Math.hypot(dx, dy);
  return 90 - (Math.atan2(dy, dx) - Math.acos((q * q + d * d - L * L) / (2 * q * d))) / DEG;
}

/** 나란한 집게일 때 집는 판 사이 (mm) */
export function padGap(s, G) {
  return ['R', 'L'].reduce((t, k) => t + G.faceX[k] + G.leg * (Math.sin(legAngle(k, s, G) * DEG) - Math.sin(legAngle(k, G.close, G) * DEG)), 0);
}
