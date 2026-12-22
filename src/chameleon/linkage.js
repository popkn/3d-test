// 서보 두 개로 X자 막대 혀를 뻗고 겨누는 링크. 점은 [x, u] mm (u = 두 서보 축을 잇는 선에서 앞으로 나간 거리)
// 값은 assembly.js의 TRACK.tongue (도면 생성기가 만듦)
const DEG = Math.PI / 180;

/** 왼 · 오른 서보 팔을 안쪽으로 l° · r° 오므리고 X자가 n칸일 때의 혀. bars = 막대마다 [시작점, 끝점], tip = 혀 끝 */
export function tonguePose(l, r, n, T) {
  const L = [-T.servo[0] + T.arm * Math.sin(l * DEG), T.arm * Math.cos(l * DEG)];
  const R = [T.servo[0] - T.arm * Math.sin(r * DEG), T.arm * Math.cos(r * DEG)];
  const dx = R[0] - L[0], du = R[1] - L[1], w = Math.hypot(dx, du) / 2, h = Math.sqrt(T.half ** 2 - w * w);
  const side = [dx / 2 / w, du / 2 / w], front = [-side[1], side[0]];
  const at = (s, k) => [0, 1].map((i) => (L[i] + R[i]) / 2 + front[i] * h * k + side[i] * w * s);
  const bars = {};
  for (let i = 0; i < n; i++) {
    bars[`l${i}`] = [at(-1, 2 * i), at(1, 2 * i + 2)];
    bars[`r${i}`] = [at(1, 2 * i), at(-1, 2 * i + 2)];
  }
  const tip = at(0, 2 * n + 1);
  bars.tipL = [at(-1, 2 * n), tip];
  bars.tipR = [at(1, 2 * n), tip];
  return { L, R, bars, tip, aim: Math.atan2(front[0], front[1]) / DEG };
}

/** 두 서보의 각을 움직여도 되는 범위 안으로 (차이는 T.aim°까지) */
export function limitTongue(l, r, T) {
  const c = (v) => Math.max(T.in, Math.min(T.out, v));
  const a = c(l), b = c(r);
  return [a, Math.max(a - T.aim, Math.min(a + T.aim, b))];
}
