// 범고래 꼬리 링크 (옆에서 본 Z-Y 평면, [z, y] mm · °). 도면 생성기의 solve_tail과 같은 식
// 서보 각 deg → { pin: 돌리는 막대의 핀, tail: 꼬리 각(+ = 위로), lug: 손잡이 구멍, rod: 미는 막대 방향(rad) }
const DEG = Math.PI / 180;

export function solveTail(deg, T) {
  const a = (T.rest + deg) * DEG, [cz, cy] = T.crank, [hz, hy] = T.hinge, [d, h] = T.lug;
  const pin = [cz + T.r * Math.cos(a), cy + T.r * Math.sin(a)];
  const wz = pin[0] - hz, wy = pin[1] - hy;
  const D = Math.hypot(wz, wy), l = Math.hypot(d, h);
  const g = Math.acos(Math.max(-1, Math.min(1, (D * D + l * l - T.rod * T.rod) / (2 * D * l))));
  const b = Math.atan2(wy, wz) - Math.atan2(h, d);
  const wrap = (v) => ((v / DEG + 540) % 360) - 180;
  const [p, q] = [wrap(b + g), wrap(b - g)];
  const tail = Math.abs(p) < Math.abs(q) ? p : q, t = tail * DEG;
  const lug = [hz + d * Math.cos(t) - h * Math.sin(t), hy + d * Math.sin(t) + h * Math.cos(t)];
  return { pin, tail, lug, rod: Math.atan2(lug[1] - pin[1], lug[0] - pin[0]) };
}
