// 캠: 도는 축에서 벗어난 원판 위에 반쪽 판의 안쪽이 얹혀 오르내린다.
// 좌표는 앞에서 본 (오른쪽, 위) mm. 값은 assembly.js의 TRACK.cam · TRACK.seg (도면 생성기가 만듦)
const DEG = Math.PI / 180;

/** 캠축이 deg°(앞에서 +X → +Y 쪽으로 +) 돌았을 때 i번 원판 중심 (축 기준 [x, y]) */
export function camCenter(i, deg, C, same = false) {
  const [x, y] = C.centers[same ? 0 : i], c = Math.cos(deg * DEG), s = Math.sin(deg * DEG);
  return [x * c - y * s, x * s + y * c];
}

/** 원판 중심이 [cx, cy]일 때 side(−1 왼, 1 오른)쪽 반쪽 판의 각도 (°, 안쪽 끝이 위로 +) */
export function liftAngle([cx, cy], side, C, S) {
  const dx = S.pivot[0] - cx * side, dy = cy + C.axisY - S.pivot[1], d = Math.hypot(dx, dy), th = Math.atan2(dy, dx);
  let a = th + Math.asin((C.r - S.h) / d);
  if (dx * Math.cos(a) + dy * Math.sin(a) > S.reach) {   // 닿는 점이 판 밖이면 안쪽 끝 모서리로 얹힘
    const r = Math.hypot(S.reach, S.h);
    a = th + Math.acos((d * d + r * r - C.r * C.r) / (2 * d * r)) - Math.atan2(S.h, S.reach);
  }
  return a / DEG;
}
