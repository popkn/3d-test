// 목 긴 공룡 목 링크: 길이가 같은 목 팔과 수평 막대가 평행사변형을 이뤄 머리가 늘 앞을 본다
// 목 서보 각 deg (0 = 수평, + = 위) → 머리 아래 관절 [z, y] (mm)
export function solveNeck(deg, N) {
  const a = deg * Math.PI / 180, [z, y] = N.axis;
  return [z - N.arm * Math.cos(a), y + N.arm * Math.sin(a)];
}
