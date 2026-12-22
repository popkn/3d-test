// 서보 두 개로 펜을 평면의 어느 곳으로든 보내는 다섯 막대 링크. 점은 [x, d] mm (d = 두 서보 축을 잇는 선에서 앞으로 나간 거리)
// 값은 assembly.js의 TRACK.draw (도면 생성기가 만듦)
const DEG = Math.PI / 180;

/** 두 원이 만나는 점. side 1 = a에서 b를 볼 때 왼쪽, -1 = 오른쪽. 닿지 않으면 NaN */
function meet(a, ra, b, rb, side) {
  const dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy);
  const k = (ra * ra - rb * rb + d * d) / (2 * d), h = Math.sqrt(ra * ra - k * k);
  return [a[0] + (k * dx - side * h * dy) / d, a[1] + (k * dy + side * h * dx) / d];
}

/** 펜이 p에 있을 때의 자세 { pen, left, right: 서보에 넣는 각 °, e1, e2: 팔꿈치, joint: 가운데 관절 } */
export function poseFor(p, T) {
  const x = T.servo[0];
  const e1 = meet([-x, 0], T.arm, p, T.rod + T.pen, 1), f = T.rod / (T.rod + T.pen);
  const joint = [e1[0] + (p[0] - e1[0]) * f, e1[1] + (p[1] - e1[1]) * f];
  const e2 = meet([x, 0], T.arm, joint, T.rod, -1);
  const l = Math.atan2(e1[1], e1[0] + x) / DEG, r = Math.atan2(e2[1], e2[0] - x) / DEG;
  return { pen: [...p], left: (l < -90 ? l + 360 : l) + T.offset[0], right: r + T.offset[1], e1, e2, joint };
}

/** 두 서보가 left° · right°일 때 펜의 자리 */
export function penAt(left, right, T) {
  const x = T.servo[0], l = (left - T.offset[0]) * DEG, r = (right - T.offset[1]) * DEG;
  const e1 = [-x + T.arm * Math.cos(l), T.arm * Math.sin(l)], e2 = [x + T.arm * Math.cos(r), T.arm * Math.sin(r)];
  const j = meet(e1, T.rod, e2, T.rod, 1), f = (T.rod + T.pen) / T.rod;
  return [e1[0] + (j[0] - e1[0]) * f, e1[1] + (j[1] - e1[1]) * f];
}

/** 네모의 한 변을 n번에 나눈 점들 (한 바퀴, 처음 점 = 마지막 점) */
export function squarePoints(n, T) {
  const [x0, x1, d0, d1] = T.box, c = [[x0, d0], [x1, d0], [x1, d1], [x0, d1]], out = [];
  for (let i = 0; i < 4; i++) {
    const a = c[i], b = c[(i + 1) % 4];
    for (let s = 0; s < n; s++) out.push([a[0] + ((b[0] - a[0]) * s) / n, a[1] + ((b[1] - a[1]) * s) / n]);
  }
  return [...out, c[0]];
}

/** 점들 사이를 두 서보가 고르게 돌 때 k(0 ~ 1)만큼 간 순간의 [left, right] */
export function servoAlong(points, k, T) {
  const q = Math.min(Math.max(k, 0), 1) * (points.length - 1), i = Math.min(Math.floor(q), points.length - 2);
  const a = poseFor(points[i], T), b = poseFor(points[i + 1], T);
  return [a.left + (b.left - a.left) * (q - i), a.right + (b.right - a.right) * (q - i)];
}
