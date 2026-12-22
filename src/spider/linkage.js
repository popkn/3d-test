import { solveSide, sideFrames, restPlane, rot } from '../turtle/linkage.js';

// 거미의 계산 (순수 함수 — three.js 없음). 다리 링크 한 벌은 걷는 거북이와 같다
// - 옆면 좌표: u = 앞(= 세계 −Z), v = 위, 원점 = 크랭크 축. 세계 y = v + axisY, z = −u
// - 한쪽에 다리 두 벌: 1 = 안쪽(핀 1), 2 = 바깥쪽(핀 2, pin2° 앞섬). 왼쪽과 오른쪽 크랭크는 따로 돈다
// - 바닥: 발바닥 네 모서리 가운데 세 점에 얹혀 서는 준정적 계산
// - 각은 모두 도(°). cfg = assembly.js의 TRACK (walk · sole · cgFull)

const DEG = Math.PI / 180;

const crank = (side, turn, w) => w.restDeg + (side === 'L' ? w.delta : 0) + turn;

// 조립 자세에서 왼쪽 · 오른쪽 크랭크를 돌린 각 → 묶음마다 틀 { crank_R: { o: [u, v], a }, F1_R: … }
export function legFrames(left, right, { walk }) {
  const out = {};
  for (const [side, turn] of [['L', left], ['R', right]]) {
    const th = crank(side, turn, walk);
    for (const j of [1, 2]) {
      const { crank: c, ...legs } = sideFrames(solveSide(th + (j === 2 ? walk.pin2 : 0), walk));
      if (j === 1) out[`crank_${side}`] = c;
      for (const [k, f] of Object.entries(legs)) out[`${k}${j}_${side}`] = f;
    }
  }
  return out;
}

// 여덟 발의 바닥 모서리 32개 (몸통 좌표 [x, u, v]). 4개씩 왼 안앞 · 안뒤 · 밖앞 · 밖뒤, 오른쪽도 같은 순서
export function solePoints(left, right, { walk, sole }) {
  const out = [];
  for (const [side, sx, turn] of [['L', -1, left], ['R', 1, right]]) {
    const th = crank(side, turn, walk);
    for (const j of [1, 2]) {
      const s = solveSide(th + (j === 2 ? walk.pin2 : 0), walk);
      for (const front of [true, false]) {
        const o = front ? s.A : s.C, a = front ? s.tf : s.tr, xc = sole[`${front ? 'xf' : 'xr'}${j}`];
        for (const du of [-1, 1]) for (const dx of [-1, 1]) {
          const p = rot(a, [(front ? sole.fx : -sole.fx) + du * sole.len / 2, -sole.fz - sole.head]);
          out.push([sx * (xc + dx * sole.wid / 2), o[0] + p[0], o[1] + p[1]]);
        }
      }
    }
  }
  return out;
}

const comOf = ({ cgFull: c, walk }) => [c[0], -c[2], c[1] - walk.axisY];

// 발이 평평한 바닥에 닿게 놓은 몸의 자세 (뜻은 거북이의 groundPose와 같다). contact = 여덟 발이 닿는지, stable = 설 수 있는지
export function groundPose(left, right, cfg) {
  const pts = solePoints(left, right, cfg), com = comOf(cfg);
  const s = restPlane(pts, com) || { n: [0, 0, 1], h: com[2] - Math.min(...pts.map((p) => p[2])), tri: null };
  const [x, u, v] = s.n;
  const contact = Array(8).fill(false);
  pts.forEach((p, m) => {
    if (x * (p[0] - com[0]) + u * (p[1] - com[1]) + v * (p[2] - com[2]) + s.h < 0.5) contact[m >> 2] = true;
  });
  return {
    height: (cfg.floorY ?? 0) + s.h - cfg.cgFull[1],
    pitch: Math.atan2(u, v) / DEG, roll: Math.atan2(x, v) / DEG,
    h: s.h, n: [x, v, -u], cg: [...cfg.cgFull], contact, stable: !!s.tri, tri: s.tri, w: s.w,
  };
}

// 크랭크가 dl · dr° (한 번에 5° 안쪽) 도는 동안 몸이 앞으로 간 거리(mm)와 왼쪽으로 돈 각(°).
// 받치는 세 점이 가장 적게 미끄러지는 움직임을 고른다 (실린 무게로 가중한 최소 제곱)
export function step(left, right, dl, dr, cfg) {
  const g = groundPose(left, right, cfg);
  if (!g.tri) return { forward: 0, turn: 0 };
  const P = solePoints(left, right, cfg), Q = solePoints(left + dl, right + dr, cfg), com = comOf(cfg);
  // 바닥에 멈춘 발: 몸이 (0, f)로 가고 q만큼 돌면 0 = f + q·x + du, 0 = −q·y + dx (dx = 0)
  let a = 0, b = 0, c = 0, d = 0, e = 0;
  g.tri.forEach((t, m) => {
    const w = Math.max(g.w[m], 1e-3), x = P[t][0] - com[0], y = P[t][1] - com[1], du = Q[t][1] - P[t][1];
    a += w; b += w * x; c += w * (x * x + y * y); d -= w * du; e -= w * du * x;
  });
  const det = a * c - b * b;
  return { forward: (d * c - b * e) / det, turn: (a * e - b * d) / det / DEG };
}
