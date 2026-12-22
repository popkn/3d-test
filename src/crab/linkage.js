// 서보 하나로 두 집게를 여닫는 링크. 위에서 본 좌표 [x, z] mm (앞 = −z)
// 값은 assembly.js의 TRACK.claw (도면 생성기가 만듦)
const DEG = Math.PI / 180;

/** 서보 a°일 때 미는 막대가 걸리는 돌리는 막대의 구멍. R = 앞 구멍, L = 뒤 구멍 */
export function pinPoint(k, a, C) {
  const s = k === 'R' ? -1 : 1;
  return [s * C.r * Math.sin(a * DEG), C.rotorZ + s * C.r * Math.cos(a * DEG)];
}

/** 서보 a°일 때 집게팔이 바깥으로 벌어진 각 (°). rod = 미는 막대의 구멍 사이 */
export function clawAngle(k, a, C, rod = C.rods[k]) {
  const s = k === 'R' ? 1 : -1, p = pinPoint(k, a, C), b = C.back;
  const dx = -s * (p[0] - s * C.pivot[0]), dz = p[1] - C.pivot[1], r = Math.hypot(dx, dz);
  return (Math.atan2(dx, dz) - Math.acos((b * b + r * r - rod * rod) / (2 * b * r))) / DEG;
}
