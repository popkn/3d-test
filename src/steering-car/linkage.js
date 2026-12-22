// 서보 하나로 두 앞바퀴를 함께 꺾는 조향 링크. 위에서 본 세계 좌표 [x, z] mm (앞 = −z)
// 값은 assembly.js의 TRACK.steer (도면 생성기가 만듦)
const DEG = Math.PI / 180;

/** 두 원이 만나는 점 가운데 near에 가까운 점 */
function meet(a, ra, b, rb, near) {
  const dx = b[0] - a[0], dz = b[1] - a[1], d = Math.hypot(dx, dz);
  const k = (ra * ra - rb * rb + d * d) / (2 * d), h = Math.sqrt(ra * ra - k * k);
  const p = [1, -1].map((q) => [a[0] + (k * dx + q * h * dz) / d, a[1] + (k * dz - q * h * dx) / d]);
  return Math.hypot(p[0][0] - near[0], p[0][1] - near[1]) <= Math.hypot(p[1][0] - near[0], p[1][1] - near[1]) ? p[0] : p[1];
}

/** 꺾이는 축에서 v만큼 떨어진 점을 오른쪽으로 t° 돌린 자리 */
function turned(o, v, t) {
  const c = Math.cos(t * DEG), s = Math.sin(t * DEG);
  return [o[0] + c * v[0] - s * v[1], o[1] + s * v[0] + c * v[1]];
}

/** 왼 바퀴가 left°(+ = 오른쪽)일 때의 자세. equal = 두 바퀴를 똑같이 꺾는 실험 */
export function wheelPose(left, T, equal = false) {
  const [px, pz] = T.pivot, inside = equal ? 0 : T.arm[0], back = T.arm[1], len = 2 * (px - inside);
  let a, b = [px - inside, pz + back];
  const n = Math.max(1, Math.ceil(Math.abs(left) / 2));
  for (let i = 1; i <= n; i++) {
    a = turned([-px, pz], [inside, back], (left * i) / n);
    b = meet(T.pivot, Math.hypot(inside, back), a, len, b);
  }
  const right = (Math.atan2(b[1] - pz, b[0] - px) - Math.atan2(back, -inside)) / DEG;
  const f = (T.tieAt + len / 2) / len, joint = [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f];
  const dx = T.servo[0] - joint[0], dz = T.servo[1] - joint[1], d = Math.hypot(dx, dz);
  const k = (T.rod ** 2 - T.horn ** 2 + d * d) / (2 * d), h = Math.sqrt(T.rod ** 2 - k * k);
  const horn = [joint[0] + (k * dx - h * dz) / d, joint[1] + (k * dz + h * dx) / d];
  return { left, right, a, b, joint, horn, servo: Math.atan2(T.servo[1] - horn[1], horn[0] - T.servo[0]) / DEG };
}

/** 서보 s°(막대가 오른쪽 0°, 앞 90°)일 때의 자세 */
export function steerPose(s, T, equal = false) {
  let lo = -30, hi = 20;
  for (let i = 0; i < 40; i++) {
    const m = (lo + hi) / 2, v = wheelPose(m, T, equal).servo;
    if (Number.isNaN(v) ? m < 0 : v < s) lo = m; else hi = m;
  }
  return wheelPose((lo + hi) / 2, T, equal);
}

/** 바깥 바퀴가 out°일 때 옆으로 미끄러지지 않는 안쪽 바퀴의 각 (°) */
export function idealInner(out, T) {
  return Math.atan(1 / (1 / Math.tan(out * DEG) - (2 * T.pivot[0]) / T.wheelBase)) / DEG;
}
