// 나비 날개 링크 (앞에서 뒤로 본 X-Y 평면, mm · °). 도면 생성기의 solve_wing과 같은 식
// 서보 각 deg → 양쪽 { pin: 돌리는 막대의 핀, open: 날개 각(+ = 위로), lug: 손잡이 구멍, rod: 미는 막대 방향(rad) }
const DEG = Math.PI / 180;

export function solveWing(deg, S) {
  const a = (S.rest + deg) * DEG, [cx, cy] = S.crank, [hx, hy] = S.hinge;
  const one = ({ r, d, len }, side) => {
    const pin = [cx + r * Math.cos(a), cy + r * Math.sin(a)];
    const wx = side * pin[0] - hx, wy = pin[1] - hy;       // 경첩 축에서 바깥 · 위
    const D = Math.hypot(wx, wy), l = Math.hypot(d, S.lugH);
    const g = Math.acos(Math.max(-1, Math.min(1, (D * D + l * l - len * len) / (2 * D * l))));
    const b = Math.atan2(wy, wx) - Math.atan2(S.lugH, d);
    const wrap = (v) => ((v / DEG + 540) % 360) - 180;
    const [p, q] = [wrap(b + g), wrap(b - g)];
    const open = Math.abs(p - 10) < Math.abs(q - 10) ? p : q, t = open * DEG;
    const lug = [side * (hx + d * Math.cos(t) - S.lugH * Math.sin(t)), hy + d * Math.sin(t) + S.lugH * Math.cos(t)];
    return { pin, open, lug, rod: Math.atan2(lug[1] - pin[1], lug[0] - pin[0]) };
  };
  return { R: one(S.R, 1), L: one(S.L, -1) };
}
