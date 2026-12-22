// 지게차 포크 링크: 길이가 같은 팔과 수평 막대가 평행사변형을 이뤄 포크가 늘 수평이다 ([z, y] mm · °)
// 서보 각 deg (0 = 팔이 수평, + = 위) → { axis: 서보 축, pin: 포크 아래 관절, top: 포크 윗면 높이 }
const DEG = Math.PI / 180;

export function solveFork(deg, F) {
  const a = deg * DEG, [z, y] = F.axis;
  const pin = [z - F.arm * Math.cos(a), y + F.arm * Math.sin(a)];
  return { axis: F.axis, pin, top: pin[1] - 39 };
}
