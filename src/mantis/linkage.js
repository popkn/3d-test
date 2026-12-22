// 앞다리 링크: 서보가 첫 마디를 돌리면, 몸에 걸린 막대가 둘째 마디의 팔꿈치 뒤쪽을 밀고 당겨 함께 접고 편다.
// 좌표는 옆에서 본 (앞, 위) mm, 원점 = 서보 축. 값은 assembly.js의 TRACK.arm (도면 생성기가 만듦)
const DEG = Math.PI / 180;

/** 첫 마디 deg°(0 = 수평 앞, + = 위)일 때 { fore, foreDeg, rodDeg }. 막대가 닿지 않는 각도면 null */
export function solveArm(deg, A, rod = A.rod) {
  const f = [A.axis[0] - A.link[0], A.link[1] - A.axis[1]];
  const j = [A.len * Math.cos(deg * DEG), A.len * Math.sin(deg * DEG)];
  const du = f[0] - j[0], dv = f[1] - j[1], d = Math.hypot(du, dv), l = Math.hypot(A.lu, A.lv);
  const k = (d * d + l * l - rod * rod) / (2 * d * l);
  if (Math.abs(k) >= 1) return null;
  const q = Math.atan2(dv, du) - Math.acos(k) - Math.atan2(A.lv, A.lu);
  const c = Math.cos(q), s = Math.sin(q);
  const tip = [j[0] + A.lu * c - A.lv * s, j[1] + A.lu * s + A.lv * c];
  return { fore: j, foreDeg: q / DEG, rodDeg: Math.atan2(tip[1] - f[1], tip[0] - f[0]) / DEG };
}
