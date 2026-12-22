// 기울어진 판 위를 구르는 바퀴가 팔을 들어 올리는 계산. 각도는 라디안, 길이는 mm
// 값은 assembly.js의 TRACK.carousel (도면 생성기가 만듦)
const DEG = Math.PI / 180;

/** 말이 phi에 있을 때(0 = +X, 90° = 뒤 = 판의 높은 쪽) 팔이 들린 각. flat = 판을 평평하게 한 실험 */
export function armAngle(phi, C, flat = false) {
  const t = flat ? 0 : C.tiltDeg * DEG, yb = flat ? C.flatY : C.tiltY;
  const nz = -Math.sin(t), ny = Math.cos(t), s = Math.sin(phi);
  // 바퀴 테두리와 판 윗면 사이 (0이면 닿음)
  const gap = (q) => {
    const c = Math.cos(q), sn = Math.sin(q);
    const r = C.pivotR + C.rollA * c + C.rollD * sn, y = C.pivotY + C.rollA * sn - C.rollD * c;
    const an = c * s * nz + sn * ny;
    return r * s * nz + (y - yb) * ny - C.plateUp - C.rollHalf * Math.abs(an) - C.rollR * Math.sqrt(1 - an * an);
  };
  let lo = -0.7, hi = 0.7;
  for (let i = 0; i < 50; i++) { const m = (lo + hi) / 2; if (gap(m) > 0) hi = m; else lo = m; }
  return (lo + hi) / 2;
}

/** 말이 가운데 높이에서 오르내린 거리 (mm) */
export const horseRise = (phi, C, flat = false) => C.arm * Math.sin(armAngle(phi, C, flat));
