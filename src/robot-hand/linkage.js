// 로봇 손의 링크 계산. 손 좌표 = 손가락 뿌리 축에서 [손가락이 뻗는 쪽 u, 손바닥 앞쪽 v] (mm), 각도는 u에서 v 쪽으로. T = TRACK.hand (도면 생성기가 만듦)
const DEG = Math.PI / 180;
const EAR = Math.hypot(10, 10);       // 마디 축에서 엇갈린 막대가 걸리는 귀까지
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
const on = (q, a, p) => { const c = Math.cos(a * DEG), s = Math.sin(a * DEG); return [q[0] + c * p[0] - s * p[1], q[1] + s * p[0] + c * p[1]]; };

/** a에서 ra, b에서 rb 떨어진 점 (a → b의 side 쪽) */
function meet(a, ra, b, rb, side) {
  const dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy), k = (ra * ra - rb * rb + d * d) / (2 * d), h = Math.sqrt(Math.max(0, ra * ra - k * k));
  return [a[0] + (k * dx - side * h * dy) / d, a[1] + (k * dy + side * h * dx) / d];
}

/** 서보가 d°일 때 묶음마다 [도는 점, 각(°)]. ph1 ~ ph3 세 마디, c1 · c2 엇갈린 막대, trod · lev 엄지 막대와 레버 (서보 2에만) */
export function pose(d, T) {
  const c = on(T.servo, d, [30, 0]), t = meet([0, 0], 30, c, 40, T.side[0]), a = ang(t, [0, 0]);
  const k = on([0, 0], a, [40, 0]), e = meet([0, 10], 40, k, EAR, T.side[1]), b = ang(k, e) + 135;
  const k2 = on(k, b, [40, 0]), g = on([0, 0], a, [40, 10]), f = meet(g, 40, k2, EAR, T.side[2]), h = ang(k2, f) + 135;
  const ct = on(T.servo, d, [40, 0]), l = meet(T.thumb, 30, ct, 90, T.side[3]);
  return {
    crank: [T.servo, d], rod: [c, ang(c, t)], ph1: [[0, 0], a], c1: [[0, 10], ang([0, 10], e)], ph2: [k, b], c2: [g, ang(g, f)], ph3: [k2, h],
    trod: [ct, ang(ct, l)], lev: [T.thumb, ang(T.thumb, l)],
  };
}

/** 손 모양마다 두 서보의 자리 [서보 1 (검지 · 중지), 서보 2 (약지 · 새끼 · 엄지)] */
export const SHAPES = { rock: ['close', 'close'], scissors: ['open', 'close'], paper: ['open', 'open'], four: ['close', 'open'] };
