// 보물상자 뚜껑 · 받침 링크 (옆에서 본 Z-Y 평면, [z, y] mm · °). 도면 생성기의 _solve와 같은 식
// 서보 각 deg → { lid, tray }: 각각 { pin: 돌리는 막대의 핀, open: 열린 각, lug: 손잡이 구멍, rod: 미는 막대 방향(rad) }
const DEG = Math.PI / 180;

export function solveChest(deg, C) {
  const c = C.rest + deg, a = c * DEG, [cz, cy] = C.crank;
  const one = ({ axis: [az, ay], side, r, len, d, h }) => {
    const pin = [cz + r * Math.cos(a), cy + r * Math.sin(a)];
    const wx = side * (pin[0] - az), wy = pin[1] - ay;      // 축에서 판이 뻗는 쪽 · 위
    const D = Math.hypot(wx, wy), l = Math.hypot(d, h);
    const g = Math.acos(Math.max(-1, Math.min(1, (D * D + l * l - len * len) / (2 * D * l))));
    const b = Math.atan2(wy, wx) - Math.atan2(h, d);
    const wrap = (v) => ((v / DEG + 540) % 360) - 180, near = (c + 20) * 1.6;
    const [p, q] = [wrap(b + g), wrap(b - g)];
    const open = Math.abs(p - near) < Math.abs(q - near) ? p : q, t = open * DEG;
    const lug = [az + side * (d * Math.cos(t) - h * Math.sin(t)), ay + d * Math.sin(t) + h * Math.cos(t)];
    return { pin, open, lug, rod: Math.atan2(lug[1] - pin[1], lug[0] - pin[0]) };
  };
  return { lid: one(C.lid), tray: one(C.tray) };
}
