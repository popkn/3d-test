// 세 손가락 집게의 링크 계산. G = TRACK.grip, H = TRACK.thumb (도면 생성기가 만듦)
// 옆 손가락 좌표 = 두 손가락 축의 가운데에서 [앞으로 u, 오른쪽 v], 엄지 좌표 = 서보 1 축에서 [앞으로 u, 아래로 v]. 각도(°)는 앞에서 v 쪽으로
const DEG = Math.PI / 180;
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
const wrap = (a) => ((((a + 180) % 360) + 360) % 360) - 180;
export const on = (q, a, p) => { const c = Math.cos(a * DEG), s = Math.sin(a * DEG); return [q[0] + c * p[0] - s * p[1], q[1] + s * p[0] + c * p[1]]; };

/** a에서 ra, b에서 rb 떨어진 점 (a → b의 side 쪽) */
function meet(a, ra, b, rb, side) {
  const dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy), k = (ra * ra - rb * rb + d * d) / (2 * d), h = Math.sqrt(Math.max(0, ra * ra - k * k));
  return [a[0] + (k * dx - side * h * dy) / d, a[1] + (k * dy + side * h * dx) / d];
}

/** 옆 손가락 하나 (s = 1 오른쪽, -1 왼쪽). d = 서보 2 각, b = 힘 나누는 막대의 기울기. close = 안쪽으로 오므린 각 */
function side(s, d, b, G) {
  const c = on(G.servo, d, [G.arm, 0]), end = on(c, b, [0, G.half * s]), p = [0, G.pivot * s], q = meet(p, Math.hypot(...G.ear), end, G.link, s);
  return { c, end, link: ang(end, q), close: wrap(-s * (ang(p, q) + (s * Math.atan2(G.ear[1], G.ear[0])) / DEG)) };
}

/**
 * 서보 2가 d°일 때 옆 손가락의 자세.
 * stop = [왼, 오른] 손가락이 물건에 닿아 더 못 가는 오므린 각 (없으면 막는 것이 없음), lock = 고정 막대를 달았는지
 * full = 서보가 더 돌 수 없음 (자유로울 때는 둘 다 닿은 뒤, 고정했을 때는 하나라도 닿은 뒤)
 */
export function gripPose(d, G, stop = null, lock = false) {
  const at = (b) => [side(-1, d, b, G), side(1, d, b, G)];
  const solve = (f) => {
    let lo = -30, hi = 30;
    const up = f(at(lo)) > 0;
    for (let i = 0; i < 50; i++) { const m = (lo + hi) / 2; if (f(at(m)) > 0 === up) lo = m; else hi = m; }
    return (lo + hi) / 2;
  };
  let bar = lock ? 0 : solve(([l, r]) => l.close - r.close), f = at(bar), full = false;
  if (stop) {
    const over = f.map((v, i) => v.close - stop[i]);
    if (lock) full = Math.max(...over) > 0;
    else if (Math.max(...over) > 0) {
      const i = over[0] > over[1] ? 0 : 1;
      bar = solve((v) => v[i].close - stop[i]);
      f = at(bar);
      full = f[1 - i].close > stop[1 - i];
    }
  }
  return { d, bar, L: f[0], R: f[1], full };
}

/** 오므린 각 a에서 손끝 판과, 축에서 앞으로 u · 가운데에서 x 떨어진 반지름 r인 것 사이의 틈 (mm, 음수면 파고듦) */
export const tipGap = (a, u, x, r, G) => (G.pivot - x) * Math.cos(a * DEG) - u * Math.sin(a * DEG) - G.pad - r;

/** 엄지: 서보 1이 t°일 때 끝마디 뿌리 knee, 끝마디 각 tip, 엇갈린 막대 각 link */
export function thumbPose(t, H) {
  const knee = on([0, 0], t, [H.len, 0]), q = meet(knee, Math.hypot(...H.tail), H.ground, H.link, 1);
  return { t, knee, tip: wrap(ang(knee, q) - Math.atan2(H.tail[1], H.tail[0]) / DEG), link: ang(H.ground, q) };
}
