// 서보 하나로 무릎 링크를 펴서 누름판을 내리는 링크. 세계 좌표 [x, y] mm
// 값은 assembly.js의 TRACK.press (도면 생성기가 만듦)
const DEG = Math.PI / 180;

/** 두 원이 만나는 점 가운데 아래쪽 점 */
function lower(a, ra, b, rb) {
  const dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy);
  const k = (ra * ra - rb * rb + d * d) / (2 * d), h = Math.sqrt(ra * ra - k * k);
  const p = [1, -1].map((q) => [a[0] + (k * dx + q * h * dy) / d, a[1] + (k * dy - q * h * dx) / d]);
  return p[0][1] < p[1][1] ? p[0] : p[1];
}

/**
 * 서보 s° (막대가 오른쪽 0°, 위 90°)일 때의 자세
 * { b: 무릎이 굽은 각(위 다리와 수직선 사이 °), horn, rodAt, knee, pin: 점, guide: 안내 막대 각 °, gap: 누름판과 받침 사이 mm }
 */
export function pressPose(s, T, raised = 0) {
  const { g, guide } = T;
  const horn = [T.servo[0] + T.horn * Math.cos(s * DEG), T.servo[1] + T.horn * Math.sin(s * DEG)];
  const rodAt = lower(g, T.rodAt, horn, T.rod);
  const b = Math.atan2(rodAt[0] - g[0], g[1] - rodAt[1]);
  const knee = [g[0] + T.up * Math.sin(b), g[1] - T.up * Math.cos(b)];
  const pin = lower([guide.x + guide.dx, guide.lo], guide.len, knee, T.low);
  return {
    b: b / DEG, horn, rodAt, knee, pin,
    guide: Math.atan2(pin[1] - guide.lo, pin[0] - guide.dx - guide.x) / DEG,
    gap: pin[1] - T.faceDy - T.bedY - raised,
  };
}

/** 서보가 kgcm(kg·cm)를 낼 때 누르는 힘 (kg, 마찰을 뺀 값). 판이 덜 움직이는 만큼 커진다 */
export function pressForce(s, T, kgcm = 3) {
  const e = 0.25;
  return (kgcm * 10 * 2 * e * DEG) / (pressPose(s - e, T).pin[1] - pressPose(s + e, T).pin[1]);
}
