// 크랭크 두 개가 배의 앞과 뒤를 따로 밀어 올리는 링크. 세계 좌표 [x, y] mm
// 값은 assembly.js의 TRACK.boat (도면 생성기가 만듦)
const DEG = Math.PI / 180;

/** i번 크랭크(0 = 왼쪽, 1 = 오른쪽)가 t°(+x 쪽 0°, 위 90°)일 때 크랭크 핀의 자리 */
export function crankPin(i, t, T) {
  return [T.axes[i][0] + T.crank * Math.cos(t * DEG), T.axes[i][1] + T.crank * Math.sin(t * DEG)];
}

/**
 * 두 크랭크가 t1° · t2°일 때의 자세. 미는 막대 두 개와 길잡이 팔의 길이가 모두 맞는 배의 자리를 찾는다
 * { pins: 크랭크 핀, ends: 배에 걸린 막대 끝, x, y: 배 가운데, tilt: 기울기 ° (+ = 뱃머리가 들림), height: 가운데 높이에서 오르내린 mm }
 */
export function boatPose(t1, t2, T) {
  const pins = [crankPin(0, t1, T), crankPin(1, t2, T)];
  const span = T.axes[1][0] - T.axes[0][0];
  const v = [T.hull[0], (pins[0][1] + pins[1][1]) / 2 + T.rod - 3, Math.atan2(pins[1][1] - pins[0][1], span)];
  const ends = ([x, y, a]) => [-1, 1].map((q) => [x + q * T.half * Math.cos(a), y + q * T.half * Math.sin(a)]);
  const miss = (w) => {
    const e = ends(w);
    return [
      Math.hypot(e[0][0] - pins[0][0], e[0][1] - pins[0][1]) - T.rod,
      Math.hypot(e[1][0] - pins[1][0], e[1][1] - pins[1][1]) - T.rod,
      Math.hypot(w[0] - T.pivot[0], w[1] - T.pivot[1]) - T.arm,
    ];
  };
  for (let n = 0; n < 30; n++) {
    const e = miss(v);
    if (Math.max(...e.map(Math.abs)) < 1e-9) break;
    const m = e.map((q) => [0, 0, 0, -q]);
    for (let j = 0; j < 3; j++) {
      const w = [...v]; w[j] += 1e-6;
      miss(w).forEach((q, i) => { m[i][j] = (q - e[i]) / 1e-6; });
    }
    for (let i = 0; i < 3; i++) {
      let k = i;
      for (let q = i + 1; q < 3; q++) if (Math.abs(m[q][i]) > Math.abs(m[k][i])) k = q;
      [m[i], m[k]] = [m[k], m[i]];
      for (let q = 0; q < 3; q++) {
        if (q === i) continue;
        const d = m[q][i] / m[i][i];
        m[q] = m[q].map((a, c) => a - d * m[i][c]);
      }
    }
    for (let i = 0; i < 3; i++) v[i] += m[i][3] / m[i][i];
  }
  return { pins, ends: ends(v), x: v[0], y: v[1], tilt: v[2] / DEG, height: v[1] - T.mid };
}
