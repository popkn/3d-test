// 낚시하는 곰 팔 · 고개 링크 (옆에서 본 Z-Y 평면, [z, y] mm · °). 도면 생성기의 head_deg와 같은 식
// 서보 각 deg (0 = 수평, + = 위) → { tip: 낚싯대 끝, pin: 팔의 막대 구멍, head: 고개 각 (앞이 위로 +), rod: 막대 방향(rad) }
const DEG = Math.PI / 180;

export function solveBear(deg, A, H) {
  const at = (r) => [A.axis[0] - r * Math.cos(deg * DEG), A.axis[1] + r * Math.sin(deg * DEG)];
  const pin = at(H.r), [lz, ly] = H.lug;
  const lug = (t) => { const c = Math.cos(t * DEG), s = Math.sin(t * DEG); return [H.axis[0] + lz * c + ly * s, H.axis[1] + ly * c - lz * s]; };
  const f = (t) => { const p = lug(t); return Math.hypot(p[0] - pin[0], p[1] - pin[1]) - H.len; };
  let lo = deg * 0.35 - 6, hi = deg * 0.35 + 8;
  for (let i = 0; i < 50; i++) { const m = (lo + hi) / 2; if (f(lo) * f(m) > 0) lo = m; else hi = m; }
  const e = lug(lo);
  return { tip: at(A.tip), pin, head: lo, rod: Math.atan2(e[1] - pin[1], e[0] - pin[0]) };
}
