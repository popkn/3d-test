// 코끼리 로봇의 링크 계산 (순수 함수 — three.js 없음, node에서도 import 할 수 있다)
// - 코: 평면(f, v). 세계 좌표는 z = pivot.z − f, y = pivot.y + v. 각 0° = 앞 수평, + = 위 (세계 X축 +회전)
// - 귀: 평면 = 세계 XZ (앞 = −Z). 서보 크랭크 → 로드 → 귀 탭, 귀는 세로 경첩 축으로 벌어진다
// - 기본 치수는 TRACK.trunk / TRACK.ear 값으로 덮어쓴다

const DEG = Math.PI / 180;
const TWO_PI = Math.PI * 2;

export const TRUNK_DEFAULTS = {
  A: [10, 0],          // 1번 로드의 고정 끝 (몸통)
  P2: [55, -1],        // 2번 마디 축 (1번 마디 좌표)
  L2: 40,              // 2번 마디 길이 (2번 축 → 3번 축)
  lever2: [5, -18.6],  // 2번 마디 지렛대 (2번 마디 좌표)
  rod1: 60,
  C: [70, 10],         // 2번 로드의 앞 끝 (1번 마디 좌표)
  Cexp: [60, 10],      // 실험 모드의 C
  lever3: [5, -28.6],  // 3번 마디 지렛대 (3번 마디 좌표)
  rod2: 50,
  minDeg: -70, maxDeg: 0, expMinDeg: -60,
};

export const EAR_DEFAULTS = {
  crank: [0, 0, -40],  // 서보 크랭크 축 (x, y, z)
  R: 20,               // 크랭크 구멍 반지름
  hinge: [62, 0, -70], // 오른 귀 경첩 축 (왼쪽은 x 대칭)
  tab: [43.4, -45],    // 귀를 닫았을 때(b = 0) 오른 귀 탭 구멍 (x, z)
  rod: 60,
  minDeg: -15, maxDeg: 45, restDeg: 0,
};

// 코 각 추적 시작점: th1 = −70° 에서 1°씩 따라가며 같은 조립 갈래를 유지한다
const TRACK_START = -70;
const GUESS_C = -83 * DEG;
const GUESS_E = -98 * DEG;
const GUESS_E_EXP = -108 * DEG;

const rot = (p, a) => {
  const c = Math.cos(a), s = Math.sin(a);
  return [p[0] * c - p[1] * s, p[0] * s + p[1] * c];
};
const add = (a, b) => [a[0] + b[0], a[1] + b[1]];

// |pivot + R(th)·lever − anchor| = r 인 th 두 개 중 prev에 가까운 것
function circleSolve(anchor, pivot, lever, r, prev) {
  const wx = anchor[0] - pivot[0], wy = anchor[1] - pivot[1];
  const d = Math.hypot(wx, wy), l = Math.hypot(lever[0], lever[1]);
  const k = (d * d + l * l - r * r) / (2 * d * l);
  if (Math.abs(k) > 1) throw new RangeError(`링크가 닿지 않아요 (k = ${k.toFixed(4)})`);
  const base = Math.atan2(wy, wx) - Math.atan2(lever[1], lever[0]);
  const a = Math.acos(k);
  let best = null;
  for (let c of [base + a, base - a]) {
    c = prev + ((((c - prev + Math.PI) % TWO_PI) + TWO_PI) % TWO_PI) - Math.PI;
    if (best === null || Math.abs(c - prev) < Math.abs(best - prev)) best = c;
  }
  return best;
}

// 코 링크 계산기. solve(th1[°], 실험 모드) → 각 [th1, th2, th3](°)과 평면 점들
export function createTrunkSolver(cfg = {}) {
  const T = { ...TRUNK_DEFAULTS, ...cfg };
  const tables = [new Map(), new Map()];   // [보통, 실험] : 정수 각도 → {c, e}

  function step(th1, exp, prev) {
    const F = th1 * DEG;
    const P2 = rot(T.P2, F);
    const c = circleSolve(T.A, P2, T.lever2, T.rod1, prev.c);
    const P3 = add(P2, rot([T.L2, 0], c));
    const Cw = rot(exp ? T.Cexp : T.C, F);
    const e = circleSolve(Cw, P3, T.lever3, T.rod2, prev.e);
    return { c, e, P2, P3, Cw };
  }

  function tracked(n, exp) {
    const table = tables[exp ? 1 : 0];
    if (!table.has(TRACK_START)) table.set(TRACK_START, step(TRACK_START, exp, { c: GUESS_C, e: exp ? GUESS_E_EXP : GUESS_E }));
    const dir = n >= TRACK_START ? 1 : -1;
    let k = n;
    while (!table.has(k)) k -= dir;
    while (k !== n) { table.set(k + dir, step(k + dir, exp, table.get(k))); k += dir; }
    return table.get(n);
  }

  return function solve(th1, exp = false) {
    const n = th1 >= TRACK_START ? Math.floor(th1 + 1e-9) : Math.ceil(th1 - 1e-9);
    const base = tracked(n, exp);
    const s = Math.abs(th1 - n) < 1e-9 ? base : step(th1, exp, base);
    return {
      th: [th1, s.c / DEG, s.e / DEG],
      P2: s.P2, P3: s.P3,
      A: [...T.A], B1: add(s.P2, rot(T.lever2, s.c)),
      C: s.Cw, B2: add(s.P3, rot(T.lever3, s.e)),
    };
  };
}

// 오른 귀의 탭 구멍: 경첩 축 둘레로 b(°)만큼 벌림 (세계 +Y 회전 → 뒤 끝이 +x로 나간다)
export function earTab(bDeg, cfg = {}) {
  const E = { ...EAR_DEFAULTS, ...cfg };
  const hx = E.hinge[0], hz = E.hinge[2];
  const rx = E.tab[0] - hx, rz = E.tab[1] - hz;
  const c = Math.cos(bDeg * DEG), s = Math.sin(bDeg * DEG);
  return [hx + rx * c + rz * s, hz - rx * s + rz * c];
}

// 크랭크 구멍 H(x, z)에 로드가 닿는 오른 귀 벌림각(°)
function openAngle(H, E) {
  const hx = E.hinge[0], hz = E.hinge[2];
  const rx = E.tab[0] - hx, rz = E.tab[1] - hz;
  const wx = H[0] - hx, wz = H[1] - hz;
  const d = Math.hypot(wx, wz), l = Math.hypot(rx, rz);
  const k = (d * d + l * l - E.rod * E.rod) / (2 * d * l);
  if (Math.abs(k) > 1) throw new RangeError(`귀 링크가 닿지 않아요 (k = ${k.toFixed(4)})`);
  const b = Math.atan2(rz, rx) - Math.atan2(wz, wx) + Math.acos(k);
  return Math.atan2(Math.sin(b), Math.cos(b)) / DEG;
}

// 서보 각 a(°) → 크랭크 구멍 H, 귀 벌림각 b(°), 귀 탭 (모두 [x, z]). R = 오른쪽, L = 왼쪽
export function solveEar(aDeg, cfg = {}) {
  const E = { ...EAR_DEFAULTS, ...cfg };
  const s = Math.sin(aDeg * DEG), c = Math.cos(aDeg * DEG);
  const cx = E.crank[0], cz = E.crank[2];
  const HR = [cx + E.R * s, cz - E.R * c];   // 앞 구멍 → 오른 귀
  const HL = [cx - E.R * s, cz + E.R * c];   // 뒤 구멍 → 왼 귀
  const bR = openAngle(HR, E);
  const bL = openAngle([-HL[0], HL[1]], E);  // 왼쪽은 x 대칭
  const tabL = earTab(bL, E);
  return { H: { R: HR, L: HL }, b: { R: bR, L: bL }, tab: { R: earTab(bR, E), L: [-tabL[0], tabL[1]] } };
}
