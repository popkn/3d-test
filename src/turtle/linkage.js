// 걷는 거북이 로봇의 계산 (순수 함수 — three.js 없음, node에서도 import 할 수 있다)
// - 옆면(다리 평면) 좌표: u = 앞(= 세계 −Z), v = 위. 원점 = 크랭크 축. 세계 y = v + axisY, z = −u
//   (u, v) 평면의 + 각(u에서 v 쪽) = 세계 X축 +회전 (앞 끝이 들림)
// - 한쪽 다리: 크랭크 핀 A → 앞다리 판(원점 A, 각 tf, B는 (c, 0), C는 coff) → 앞 로커(R → Bf, 길이 k)
//   뒷다리 판은 앞다리 판의 C에 걸리고(원점 C, 각 tr, B는 (−c, 0)) → 뒤 로커(Rr → Br)
//   뒷다리는 앞다리 링크를 앞뒤로 뒤집은 것 (calc/geom.py side()의 FRONT · COFF · br = −1과 같은 식)
// - 박자: 왼쪽 크랭크가 기준, 오른쪽 = 왼쪽 + delta (180° = 정상). walk = 조립 자세에서 크랭크를 돌린 각
//   조립 자세: 오른쪽 restDeg, 왼쪽 restDeg + 180
// - 바닥: 발바닥 점(발마다 모서리 4 + 볼트 머리 4) 가운데 세 점에 얹혀 서는 준정적 계산 (calc/static.py와 같음)
// - 각은 모두 도(°). 치수는 TRACK.walk / TRACK.head / TRACK.sole / TRACK.cg 값으로 덮어쓴다

const DEG = Math.PI / 180;
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const mod = (v, m) => ((v % m) + m) % m;

export const WALK_DEFAULTS = {
  axisY: 68.4,             // 크랭크 축의 세계 높이
  r: 10, c: 60, k: 30,     // 크랭크 반지름 · 다리 판의 핀 → B · 로커 길이
  R: [50, 30],             // 앞 로커 고정점 (u, v). 뒤는 앞뒤로 뒤집은 자리
  coff: [-10, 0],          // 뒷다리를 거는 구멍 C (앞다리 판 좌표)
  restDeg: 0,              // 조립 자세의 오른쪽 크랭크 각 (왼쪽 = restDeg + 180)
  delta: 180,              // 박자: 오른쪽 − 왼쪽
};

export const HEAD_DEFAULTS = {
  pivot: [12, 123, -50],   // 고개 서보 축 (세계 좌표)
  restDeg: 0, minDeg: -5, maxDeg: 20,   // + = 코가 들림
};

export const SOLE_DEFAULTS = {
  xf: 38.3, xr: 39.9,      // 앞 · 뒷발 가운데 |x| (calc/geom.py XF · XR보다 3 mm 바깥)
  fx: 55,                  // 다리 틀 원점(A 또는 C)에서 발바닥 가운데까지 (앞다리는 앞, 뒷다리는 뒤)
  fz: 65.6,                // 발바닥 판 아랫면 (다리 틀 v = −fz)
  len: 40, wid: 40,        // 발바닥 (u × x)
  head: 1.8,               // 볼트 머리가 판 아래로 튀어나온 높이
  heads: [[5, 5], [15, 5], [-5, -5], [-15, -5]],   // 발바닥 가운데에서 (바깥 x, 앞 u)
};

// 점 [u, v]를 t° 돌리기
export function rot(t, [u, v]) {
  const c = Math.cos(t * DEG), s = Math.sin(t * DEG);
  return [u * c - v * s, u * s + v * c];
}

export const clampHead = (deg, head = HEAD_DEFAULTS) => clamp(deg, head.minDeg, head.maxDeg);

// 조립 자세에서 walk° 돌렸을 때 두 크랭크 각 (왼쪽이 기준)
export function crankAngles(walk, delta = 180, cfg = WALK_DEFAULTS) {
  const L = cfg.restDeg + 180 + walk;
  return { L, R: L + delta };
}

// A에서 c, R에서 k 떨어진 점 B (두 원의 교점 가운데 br = −1 쪽)
function solveB(A, R, c, k) {
  const wx = R[0] - A[0], wy = R[1] - A[1], L = Math.hypot(wx, wy);
  const a = (c * c - k * k + L * L) / (2 * L), h2 = c * c - a * a;
  if (h2 < 0) throw new RangeError(`다리 링크가 닿지 않아요 (핀 ${A[0].toFixed(1)}, ${A[1].toFixed(1)})`);
  const h = Math.sqrt(h2), ex = wx / L, ey = wy / L;
  return [A[0] + a * ex + h * ey, A[1] + a * ey - h * ex];
}

const angleOf = (from, to) => Math.atan2(to[1] - from[1], to[0] - from[0]) / DEG;

// 한쪽 옆면의 자세: 크랭크 각 th → 관절 점 (u, v)과 판 · 로커의 각
export function solveSide(th, cfg = WALK_DEFAULTS) {
  const { r, c, k, R, coff } = cfg;
  const A = [r * Math.cos(th * DEG), r * Math.sin(th * DEG)];
  const Bf = solveB(A, R, c, k);
  const tf = angleOf(A, Bf);
  const off = rot(tf, coff);
  const C = [A[0] + off[0], A[1] + off[1]];
  // 뒷다리: C를 앞뒤로 뒤집어 앞다리 식으로 푼 다음 다시 뒤집는다
  const Cm = [-(C[0] - coff[0]), C[1] - coff[1]];
  const Bm = solveB(Cm, R, c, k);
  const tr = -angleOf(Cm, Bm);
  const Br = [coff[0] - Bm[0], coff[1] + Bm[1]];
  const Rr = [coff[0] - R[0], coff[1] + R[1]];
  return { th, A, Bf, tf, C, Br, tr, R: [R[0], R[1]], Rr, rf: angleOf(R, Bf), rr: angleOf(Rr, Br) };
}

// 움직이는 묶음의 틀: o = 원점 (u, v), a = 각. 키는 묶음 이름의 앞부분 (crank_R, F_L …)
export function sideFrames(s) {
  return {
    crank: { o: [0, 0], a: s.th },
    F: { o: s.A, a: s.tf },     // 앞다리 판
    R: { o: s.C, a: s.tr },     // 뒷다리 판
    rf: { o: s.R, a: s.rf },    // 앞 로커
    rr: { o: s.Rr, a: s.rr },   // 뒤 로커
  };
}

// 한 발의 발바닥 점 8개 (다리 틀 좌표 [|x|, u, v])
export function soleLocal(front, sole = SOLE_DEFAULTS) {
  const xc = front ? sole.xf : sole.xr, fu = front ? sole.fx : -sole.fx;
  const pts = [];
  for (const su of [-1, 1]) for (const sx of [-1, 1]) pts.push([xc + sx * sole.wid / 2, fu + su * sole.len / 2, -sole.fz]);
  for (const [hx, hu] of sole.heads) pts.push([xc + hx, fu + hu, -sole.fz - sole.head]);
  return pts;
}

// 네 발의 점 32개 (몸통 좌표 [x, u, v]). 8개씩 왼앞 · 왼뒤 · 오른앞 · 오른뒤
export function solePoints(walk, delta = 180, cfg = WALK_DEFAULTS, sole = SOLE_DEFAULTS) {
  const th = crankAngles(walk, delta, cfg);
  const out = [];
  for (const [side, sx] of [['L', -1], ['R', 1]]) {
    const s = solveSide(th[side], cfg);
    for (const front of [true, false]) {
      const o = front ? s.A : s.C, a = front ? s.tf : s.tr;
      for (const [x, u, v] of soleLocal(front, sole)) {
        const p = rot(a, [u, v]);
        out.push([sx * x, o[0] + p[0], o[1] + p[1]]);
      }
    }
  }
  return out;
}

// 발바닥 점들 가운데 어느 세 점에 얹혀 서는가: 모든 점이 그 면 위에 있고, 무게중심을 면에 수직으로
// 내린 발이 세모 안에 드는 면들 가운데 가장 평평한 것. 좌표는 [x, u, v]
// 결과: n = 면의 위쪽 단위 법선, h = 면에서 무게중심까지 높이, tri = 점 번호 3개, w = 점마다 실리는 비율.
// 설 수 있는 면이 없으면 null
export function restPlane(pts, com, maxTilt = 35) {
  const M = pts.length;
  let best = Math.cos(maxTilt * DEG), out = null;
  for (let i = 0; i < M; i++) {
    const a = pts[i];
    for (let j = i + 1; j < M; j++) {
      const b = pts[j];
      const e1x = b[0] - a[0], e1u = b[1] - a[1], e1v = b[2] - a[2];
      for (let k = j + 1; k < M; k++) {
        const c = pts[k];
        const e2x = c[0] - a[0], e2u = c[1] - a[1], e2v = c[2] - a[2];
        let nx = e1u * e2v - e1v * e2u, nu = e1v * e2x - e1x * e2v, nv = e1x * e2u - e1u * e2x;
        const len = Math.hypot(nx, nu, nv);
        if (len < 1e-6) continue;
        const sg = (nv < 0 ? -1 : 1) / len;
        nx *= sg; nu *= sg; nv *= sg;
        if (nv <= best + 1e-12) continue;
        const h = nx * (com[0] - a[0]) + nu * (com[1] - a[1]) + nv * (com[2] - a[2]);
        const qx = com[0] - h * nx, qu = com[1] - h * nu, qv = com[2] - h * nv;
        const area = (p, q, r) => {
          const x1 = q[0] - p[0], u1 = q[1] - p[1], v1 = q[2] - p[2];
          const x2 = r[0] - p[0], u2 = r[1] - p[1], v2 = r[2] - p[2];
          return (u1 * v2 - v1 * u2) * nx + (v1 * x2 - x1 * v2) * nu + (x1 * u2 - u1 * x2) * nv;
        };
        const q = [qx, qu, qv];
        const tot = area(a, b, c);
        const s = tot < 0 ? -1 : 1, ta = Math.abs(tot) + 1e-12;
        const w0 = area(q, b, c) * s / ta, w1 = area(a, q, c) * s / ta, w2 = 1 - w0 - w1;
        if (!(w0 > -1e-6 && w1 > -1e-6 && w2 > -1e-6)) continue;
        const d = nx * a[0] + nu * a[1] + nv * a[2];
        let above = true;
        for (let m = 0; m < M; m++) {
          const p = pts[m];
          if (nx * p[0] + nu * p[1] + nv * p[2] - d <= -0.02) { above = false; break; }
        }
        if (!above) continue;
        best = nv;
        out = { n: [nx, nu, nv], h, tri: [i, j, k], w: [w0, w1, w2] };
      }
    }
  }
  return out;
}

// ── 바닥에 놓기 (한 바퀴 표를 만들어 두고 사이는 직선) ─────────────────
const STEPS = 360;
const NO_CFG = {};
const CACHE = new WeakMap();   // 설정 객체 → { 치수, 박자별 표 }

// 설정 객체(TRACK처럼 walk · sole · cg · floorY) → 빠진 값을 채운 것. cg는 세계 좌표
function resolve(cfg) {
  const walk = { ...WALK_DEFAULTS, ...cfg.walk };
  return {
    walk,
    sole: { ...SOLE_DEFAULTS, ...cfg.sole },
    cg: cfg.cg || [0, walk.axisY + 45, 5],
    floorY: cfg.floorY ?? 0,
  };
}

function buildTable(delta, { walk, sole, cg }) {
  const com = [cg[0], -cg[2], cg[1] - walk.axisY];   // 세계 → 옆면 좌표 [x, u, v]
  const h = new Float64Array(STEPS), nx = new Float64Array(STEPS), nu = new Float64Array(STEPS), nv = new Float64Array(STEPS);
  const run = new Float64Array(STEPS + 1);           // 누적 전진 거리
  const contact = new Uint8Array(STEPS);             // 닿은 다리 (비트 0~3 = 왼앞 · 왼뒤 · 오른앞 · 오른뒤)
  let unstable = 0;
  const first = solePoints(0, delta, walk, sole);
  let P = first;
  for (let i = 0; i < STEPS; i++) {
    const Q = i + 1 < STEPS ? solePoints((i + 1) * 360 / STEPS, delta, walk, sole) : first;
    let s = restPlane(P, com);
    if (!s) { unstable++; s = { n: [0, 0, 1], h: com[2] - Math.min(...P.map((p) => p[2])), tri: null }; }
    const [ax, au, av] = s.n;
    h[i] = s.h; nx[i] = ax; nu[i] = au; nv[i] = av;
    const per = P.length / 4;
    P.forEach((p, m) => {
      const dist = ax * (p[0] - com[0]) + au * (p[1] - com[1]) + av * (p[2] - com[2]) + s.h;
      if (dist < 0.5) contact[i] |= 1 << Math.floor(m / per);
    });
    // 전진: 받치는 세 점이 몸에 대해 뒤로 간 거리 (실린 무게로 가중한 가운데값)
    let med = 0;
    if (s.tri) {
      const d = s.tri.map((t, m) => [Q[t][1] - P[t][1], Math.max(0, s.w[m])]).sort((a, b) => a[0] - b[0]);
      const half = 0.5 * (d[0][1] + d[1][1] + d[2][1]);
      let acc = 0;
      for (const [du, w] of d) { acc += w; med = du; if (acc >= half) break; }
    }
    run[i + 1] = run[i] - med;
    P = Q;
  }
  return { h, nx, nu, nv, run, contact, unstable };
}

function tableFor(delta, cfg = NO_CFG) {
  let c = CACHE.get(cfg);
  if (!c) CACHE.set(cfg, c = { ...resolve(cfg), tables: new Map() });
  const key = mod(delta, 360);
  let t = c.tables.get(key);
  if (!t) c.tables.set(key, t = buildTable(key, c));
  return [c, t];
}

// walk → 표의 칸 i, j와 사이 비율 f, 지난 바퀴 수
function at(walk) {
  const turns = Math.floor(walk / 360);
  const x = (walk - turns * 360) * STEPS / 360;
  const i = Math.min(STEPS - 1, Math.floor(x));
  return { turns, i, j: (i + 1) % STEPS, f: x - i };
}

// 발이 평평한 바닥에 닿게 놓은 몸의 자세.
//   height = 몸을 올리고 내릴 양(mm), pitch = 앞뒤 기울기(°, + = 코가 들림), roll = 좌우 기울기(°, + = 오른쪽이 들림)
//   몸은 무게중심 cg(세계)를 가운데로 기울이고 height만큼 옮긴다. h = 바닥에서 무게중심까지, n = 몸에서 본 바닥 법선(세계 축)
//   contact = [왼앞, 왼뒤, 오른앞, 오른뒤] 닿음, stable = 설 수 있는 면을 찾았는지
export function groundPose(walkDeg, delta = 180, cfg) {
  const [c, t] = tableFor(delta, cfg);
  const { i, j, f } = at(walkDeg);
  const mix = (a) => a[i] + (a[j] - a[i]) * f;
  let x = mix(t.nx), u = mix(t.nu), v = mix(t.nv);
  const len = Math.hypot(x, u, v);
  x /= len; u /= len; v /= len;
  const h = mix(t.h), bits = t.contact[f < 0.5 ? i : j];
  return {
    height: c.floorY + h - c.cg[1],
    pitch: Math.atan2(u, v) / DEG,
    roll: Math.atan2(x, v) / DEG,
    h,
    n: [x, v, -u],
    cg: [...c.cg],
    contact: [0, 1, 2, 3].map((k) => !!(bits >> k & 1)),
    stable: t.unstable === 0,
  };
}

// 조립 자세에서 walkDeg까지 돌리는 동안 앞(−Z)으로 간 거리(mm). 음수 = 뒤로
export function travel(walkDeg, delta = 180, cfg) {
  const [, t] = tableFor(delta, cfg);
  const { turns, i, f } = at(walkDeg);
  return turns * t.run[STEPS] + t.run[i] + (t.run[i + 1] - t.run[i]) * f;
}
