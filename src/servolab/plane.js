// 서보 메커니즘 설계 엔진 (three 없이 계산만). 화면(assemble.js)과 검사기(tools/check-servolab.mjs)가 같은 계산을 쓴다.
//
// 모든 판은 바닥과 나란히 눕고, 층(L) 번호로 높이를 정한다: 층 L의 판 아랫면 = 51.6 + 1.6·L (mm)
//   층 0 = 기둥(서포트 25 + 20) 위 고정 판, 층 1 = 서보 팔(휠가이드 바로 위). 0보다 아래층도 쓸 수 있다.
// 움직이는 관절은 후크 S35 하나로 바로 위아래 판 2장만 잇는다 (규칙 5.2). 위치는 관절 조건을 풀어서 구한다.
export const T = 1.6;
export const layerY = (L) => 51.6 + T * L;
const R = Math.PI / 180;

// 판 종류: 구멍 위치(첫 구멍 기준) · 가장자리 4 mm
const row = (n) => Array.from({ length: n }, (_, i) => i * 10);
export const SHEETS = {
  s3: { id: 'frame-s3-pcb', xs: row(3), ys: [0] },
  s4: { id: 'frame-s4-pcb', xs: row(4), ys: [0] },
  s5: { id: 'frame-s5-pcb', xs: row(5), ys: [0] },
  s7: { id: 'frame-s7-pcb', xs: row(7), ys: [0] },
  s8: { id: 'frame-s8-pcb', xs: row(8), ys: [0] },
  s12: { id: 'frame-s12-pcb', xs: row(12), ys: [0] },
  opt: { id: 'frame-option-pcb', xs: row(4), ys: [0, 10] },                                  // 38 × 18
  m6: { id: 'frame-m6-pcb', xs: [0, 10, 20, 25, 30, 40, 50], ys: [0, 5, 10] },               // 58 × 18
  mid: { id: 'frame-mid-pcb', xs: [0, 10, 20, 30, 35, 40, 50, 60, 70], ys: [0, 5, 10] },     // 78 × 18
};

export const rot = (a, [x, y]) => { const c = Math.cos(a), s = Math.sin(a); return [c * x - s * y, s * x + c * y]; };
export const toWorld = (q, p) => { const r = rot(q[2], p); return [q[0] + r[0], q[1] + r[1]]; };

// 판 하나: { s: 종류, L: 층, at: 첫 구멍 위치(몸 좌표), a: 각도(도) }
export function sheetInfo(sh) {
  const k = SHEETS[sh.s], a = (sh.a || 0) * R;
  const W = Math.max(...k.xs), D = Math.max(...k.ys);
  const put = (p) => { const r = rot(a, p); return [sh.at[0] + r[0], sh.at[1] + r[1]]; };
  return {
    id: k.id, L: sh.L, a, c: put([W / 2, D / 2]), hx: W / 2 + 4, hy: D / 2 + 4,
    holes: k.xs.flatMap((x) => k.ys.map((y) => put([x, y]))),
  };
}
const near = (p, q, e = 0.02) => Math.hypot(p[0] - q[0], p[1] - q[1]) < e;

// 몸(body) = 함께 움직이는 판 묶음. crank는 서보 팔, ground는 움직이지 않는 판.
export function compile(m) {
  const bodies = {};
  for (const [name, b] of Object.entries(m.bodies)) {
    bodies[name] = { name, role: b.role, sheets: b.sheets.map(sheetInfo), bolts: b.bolts || [] };
  }
  const errors = [];
  const sheetsAt = (b, p) => bodies[b].sheets.filter((s) => s.holes.some((h) => near(h, p)));
  // 관절: 두 몸에서 그 구멍을 가진 판 가운데 바로 붙은 층 한 쌍을 고른다
  const joints = m.joints.map((j, i) => {
    const [A, pa, B, pb, opt = {}] = j;
    const pairs = [];
    for (const x of sheetsAt(A, pa)) for (const y of sheetsAt(B, pb)) if (Math.abs(x.L - y.L) === 1) pairs.push([x, y]);
    if (pairs.length !== 1) errors.push(`관절 ${i} (${A} ${pa} – ${B} ${pb}): 붙은 판 쌍 ${pairs.length}개 (1개여야 함) · ${A} 층 [${sheetsAt(A, pa).map((s) => s.L)}] / ${B} 층 [${sheetsAt(B, pb).map((s) => s.L)}]`);
    const [x, y] = pairs[0] || [];
    return { A, pa, B, pb, head: opt.head || 'up', lo: Math.min(x?.L ?? 0, y?.L ?? 0), sheets: [x, y] };
  });
  // 고정 볼트: 판을 L 순서로 뚫고 아래에 너트
  for (const b of Object.values(bodies)) {
    b.fix = b.bolts.map((p) => {
      const ss = b.sheets.filter((s) => s.holes.some((h) => near(h, p))).sort((x, y) => x.L - y.L);
      const lo = ss[0]?.L, hi = ss.at(-1)?.L;
      if (ss.length < 2 || hi - lo !== ss.length - 1) errors.push(`${b.name} 볼트 ${p}: 이어진 판이 2장 이상이어야 함 (층 ${ss.map((s) => s.L)})`);
      return { p, lo, hi };
    });
    // 판 여러 장으로 된 몸은 볼트 2개 이상으로 묶여야 한다 (서보 팔 1층 · 기둥은 따로 확인)
    if (b.sheets.length > 1 && b.name !== 'ground') {
      const seen = new Set([0]);
      for (let k = 0; k < b.sheets.length; k++) for (let i = 0; i < b.sheets.length; i++) if (!seen.has(i)) {
        const n = b.fix.filter((f) => [...seen].some((s) => b.sheets[s].holes.some((h) => near(h, f.p))) && b.sheets[i].holes.some((h) => near(h, f.p))).length;
        if (n >= 2) seen.add(i);
      }
      if (seen.size < b.sheets.length) errors.push(`${b.name}: 볼트 2개로 묶이지 않은 판이 있음`);
    }
  }
  // 기둥: 층 0 판의 구멍 + 바닥판 구멍에 모두 맞아야 한다
  const base = m.base || [0, 0];
  const stacks = (m.posts || []).map((p) => {
    const ss = bodies.ground.sheets.filter((s) => s.holes.some((h) => near(h, p))).sort((x, y) => x.L - y.L);
    if (!ss.length || ss[0].L !== 0) errors.push(`기둥 ${p}: 층 0 판에 구멍이 없음`);
    if (!baseHole([p[0] - base[0], p[1] - base[1]])) errors.push(`기둥 ${p}: 바닥판에 구멍이 없음`);
    let hi = 0;
    for (const s of ss) if (s.L === hi + 1) hi = s.L;
    return { p, hi };
  });
  const g0 = bodies.ground.sheets;
  for (const s of g0.filter((x) => x.L === 0)) {
    const n = (m.posts || []).filter((p) => s.holes.some((h) => near(h, p))).length;
    if (n < 2) errors.push(`고정 판(층 0, 가운데 ${s.c.map((v) => v.toFixed(0))}): 기둥 ${n}개 (2개 이상이어야 함)`);
  }
  for (const s of g0.filter((x) => x.L !== 0)) {
    const n = [...stacks.map((x) => x.p), ...bodies.ground.fix.map((f) => f.p)].filter((p) => s.holes.some((h) => near(h, p))).length;
    if (n < 2) errors.push(`고정 판(층 ${s.L}): 볼트 ${n}개 (2개 이상이어야 함)`);
  }
  // 서보: 첫째는 crank, 둘째(m.servo2)는 crank2 몸을 돌린다. 둘 다 바닥판에 선다
  const servos = [['crank', m.servo || {}], ...(m.servo2 ? [['crank2', m.servo2]] : [])].map(([body, v], i) => {
    const srot = (v.rot || 0) * R, hub = v.at || [0, 0], k = rot(srot, [10, 0]);
    const s = { body, hub, rot: srot, c: [hub[0] + k[0], hub[1] + k[1]], name: i ? '서보2' : '서보' };
    s.ears = [[-25, -5], [-25, 5], [25, -5], [25, 5]].map((p) => { const r = rot(srot, p); return [s.c[0] + r[0], s.c[1] + r[1]]; });
    for (const e of s.ears) if (!baseHole([e[0] - base[0], e[1] - base[1]])) errors.push(`${s.name} 귀 ${e.map((x) => x.toFixed(1))}: 바닥판에 구멍이 없음`);
    if (!bodies[body]) errors.push(`${body} 몸이 없음`);
    return s;
  });
  // 팔에 판을 덧대는 볼트는 휠가이드(반지름 15.3) 밖이어야 너트가 들어간다
  for (const v of servos) for (const f of bodies[v.body]?.fix || []) if (f.lo === 1 && Math.hypot(...f.p) < 18.6) errors.push(`${v.body} 볼트 ${f.p}: 휠가이드와 겹침`);
  // 세운 틀(m.stand): 바닥판을 벽처럼 세우고(u가 위쪽) 뒤에서 L자 프레임 2개로 땅판에 고정한다. 그 자리에는 기둥 · 서보를 둘 수 없다
  if (m.stand) for (const [what, p] of [...stacks.map((x) => ['기둥', x.p]), ...servos.flatMap((v) => v.ears.map((e) => [`${v.name} 귀`, e]))]) {
    const u = p[0] - base[0], v = Math.abs(p[1] - base[1]);
    if (u < -57.5 && v > 27.5 && v < 52.5) errors.push(`${what} ${p}: 세운 판의 L자 프레임 자리`);
  }
  const movers = Object.keys(bodies).filter((n) => n !== 'ground' && !servos.some((v) => v.body === n));
  return { m, bodies, joints, stacks, servos, servo: servos[0], base, movers, errors };
}

const BX = [0, 5, 15, 25, 35, 40, 45, 55, 65, 75], BZ = [0, 5, 15, 25, 35, 45, 55];
export function baseHole([x, z]) {
  const ax = Math.abs(x), az = Math.abs(z);
  const has = (a, v) => a.some((t) => Math.abs(t - v) < 0.02);
  return (has(BX, ax) && has(BZ, az)) || (Math.abs(az - 30) < 0.02 && has([35, 40, 45], ax));
}

// ── 위치 풀기: 관절마다 두 구멍이 같은 자리에 오도록 모든 몸의 위치 · 각도를 함께 구한다 (감쇠 뉴턴법)
export function solveAt(c, deg, q0, deg2 = 0) {
  const { m, joints, movers, servos } = c;
  const q = { ...Object.fromEntries(movers.map((n) => [n, [...q0[n]]])), ground: [0, 0, 0] };
  servos.forEach((v, i) => { q[v.body] = [v.hub[0], v.hub[1], (i ? deg2 : deg) * R]; });
  const idx = Object.fromEntries(movers.map((n, i) => [n, i * 3]));
  const N = movers.length * 3;
  const extra = m.extra ? m.extra(deg, deg2) : [];   // 덧붙는 조건 { f:(각도들) => 값 } : 물체에 닿은 손가락처럼 자유도가 남을 때
  let err = Infinity;
  for (let it = 0; it < 60; it++) {
    const H = Array.from({ length: N }, () => new Float64Array(N + 1));
    err = 0;
    const add = (row, r) => { // row: [[col, val]...]
      for (const [i, a] of row) { for (const [j, b] of row) H[i][j] += a * b; H[i][N] -= a * r; }
    };
    for (const j of joints) {
      const A = toWorld(q[j.A], j.pa), B = toWorld(q[j.B], j.pb);
      const ex = A[0] - B[0], ey = A[1] - B[1];
      err = Math.max(err, Math.hypot(ex, ey));
      const rx = [], ry = [];
      for (const [n, w, s] of [[j.A, A, 1], [j.B, B, -1]]) {
        if (!(n in idx)) continue;
        const k = idx[n], dx = w[0] - q[n][0], dy = w[1] - q[n][1];
        rx.push([k, s], [k + 2, -s * dy]);
        ry.push([k + 1, s], [k + 2, s * dx]);
      }
      add(rx, ex); add(ry, ey);
    }
    for (const e of extra) {
      const val = () => e(Object.fromEntries(movers.map((n) => [n, q[n][2] / R])));
      const v0 = val(), row = [];
      for (const n of movers) { q[n][2] += 1e-6; const d = (val() - v0) / 1e-6; q[n][2] -= 1e-6; if (Math.abs(d) > 1e-9) row.push([idx[n] + 2, d * 0.5]); }
      err = Math.max(err, Math.abs(v0) * 0.5);
      add(row, v0 * 0.5);
    }
    if (err < 1e-7) break;
    for (let i = 0; i < N; i++) H[i][i] += 1e-9;
    // 가우스 소거
    for (let i = 0; i < N; i++) {
      let p = i; for (let r = i + 1; r < N; r++) if (Math.abs(H[r][i]) > Math.abs(H[p][i])) p = r;
      [H[i], H[p]] = [H[p], H[i]];
      if (Math.abs(H[i][i]) < 1e-14) return { q, err: 99 };
      for (let r = i + 1; r < N; r++) { const f = H[r][i] / H[i][i]; if (f) for (let k = i; k <= N; k++) H[r][k] -= f * H[i][k]; }
    }
    const x = new Float64Array(N);
    for (let i = N - 1; i >= 0; i--) { let s = H[i][N]; for (let k = i + 1; k < N; k++) s -= H[i][k] * x[k]; x[i] = s / H[i][i]; }
    let big = 0; for (let i = 2; i < N; i += 3) big = Math.max(big, Math.abs(x[i]));
    const sc = big > 0.3 ? 0.3 / big : 1;
    for (const n of movers) for (let k = 0; k < 3; k++) q[n][k] += x[idx[n] + k] * sc;
  }
  return { q, err };
}

// 전체 각도를 1°씩 이어서 푼 표. m.init = { deg, 몸: [u, v, 각도(도)] } 는 시작 짐작값
export function solveAll(c) {
  const { m, movers } = c;
  const [lo, hi] = m.range, d0 = m.init.deg ?? lo;
  const guess = Object.fromEntries(movers.map((n) => { const g = m.init[n] || [0, 0, 0]; return [n, [g[0], g[1], g[2] * R]]; }));
  const start = solveAt(c, d0, guess);
  const table = new Map([[d0, start]]);
  let maxErr = start.err, jump = 0;
  for (const dir of [1, -1]) {
    let prev = start.q, pp = null;
    for (let d = d0 + dir; dir > 0 ? d <= hi : d >= lo; d += dir) {
      const g = pp ? Object.fromEntries(movers.map((n) => [n, prev[n].map((v, k) => 2 * v - pp[n][k])])) : prev;
      let s = solveAt(c, d, g);
      if (s.err > 1e-5) s = solveAt(c, d, prev);
      maxErr = Math.max(maxErr, s.err);
      for (const n of movers) jump = Math.max(jump, Math.abs(s.q[n][2] - prev[n][2]) / R);
      table.set(d, s);
      pp = prev; prev = s.q;
    }
  }
  return { table, maxErr, jump };
}
export function poseAt(c, sol, deg) {
  const [lo, hi] = c.m.range;
  const d = Math.max(lo, Math.min(hi, deg)), k = Math.floor(d), t = d - k;
  const a = sol.table.get(k).q;
  if (t < 1e-6) return a;
  const b = sol.table.get(Math.min(hi, k + 1)).q;
  return Object.fromEntries(Object.keys(a).map((n) => [n, a[n].map((v, i) => v + (b[n][i] - v) * t)]));
}

// ── 서보 2개: 두 각도가 만드는 칸마다 이웃 칸에서 이어 푼다 (m.init = { deg, deg2, 몸: ... })
//   m.allow(d1, d2)가 false인 칸은 제어로 막는 자리라 건너뛴다 (예: 두 손가락이 서로 부딪히는 조합)
export function solveGrid(c, step = 3) {
  const { m, movers } = c;
  const axis = ([lo, hi]) => { const a = []; for (let d = lo; d < hi; d += step) a.push(d); return [...a, hi]; };
  const A = axis(m.range), B = axis(m.range2), ok = m.allow || (() => true);
  const start = startPose(c);
  const near0 = (list, v) => list.reduce((b, x, i) => (Math.abs(x - v) < Math.abs(list[b] - v) ? i : b), 0);
  const i0 = near0(A, m.init.deg), j0 = near0(B, m.init.deg2);
  const table = new Map(), seen = new Set([`${i0},${j0}`]);
  let maxErr = start.err, jump = 0;
  const queue = [[i0, j0, walk(c, start.q, [m.init.deg, m.init.deg2], [A[i0], B[j0]])]];
  while (queue.length) {
    const [i, j, s] = queue.shift();
    table.set(`${A[i]}°,${B[j]}°`, { ...s, d: [A[i], B[j]] });
    maxErr = Math.max(maxErr, s.err);
    if (s.err > 1e-4) continue;
    for (const [x, y] of [[i + 1, j], [i - 1, j], [i, j + 1], [i, j - 1]]) {
      const k = `${x},${y}`;
      if (x < 0 || y < 0 || x >= A.length || y >= B.length || seen.has(k) || !ok(A[x], B[y])) continue;
      seen.add(k);
      const t = walk(c, s.q, [A[i], B[j]], [A[x], B[y]]);
      for (const n of movers) jump = Math.max(jump, Math.abs(t.q[n][2] - s.q[n][2]) / R / step);
      queue.push([x, y, t]);
    }
  }
  // 어느 길로 와도 같은 모양이어야 한다 (다르면 도중에 뒤집히는 자리가 있다)
  let flip = 0;
  for (const [i, a] of A.entries()) for (const [j, b] of B.entries()) for (const [x, y] of [[i + 1, j], [i, j + 1]]) {
    const s = table.get(`${a}°,${b}°`), t = table.get(`${A[x]}°,${B[y]}°`);
    if (s && t) for (const n of movers) flip = Math.max(flip, Math.abs(s.q[n][2] - t.q[n][2]) / R / step);
  }
  return { table, maxErr, jump: Math.max(jump, flip), cells: A.length * B.length };
}
export function startPose(c) {
  const { m, movers } = c;
  return solveAt(c, m.init.deg, Object.fromEntries(movers.map((n) => { const g = m.init[n] || [0, 0, 0]; return [n, [g[0], g[1], g[2] * R]]; })), m.init.deg2);
}
// 지금 모양(q)에서 두 서보를 조금씩(한 번에 2° 이하) 옮겨 가며 푼다
export function walk(c, q, from, to) {
  const n = Math.max(1, Math.ceil(Math.max(Math.abs(to[0] - from[0]), Math.abs(to[1] - from[1])) / 2));
  let s = { q, err: 0 };
  for (let i = 1; i <= n; i++) s = solveAt(c, from[0] + ((to[0] - from[0]) * i) / n, s.q, from[1] + ((to[1] - from[1]) * i) / n);
  return s;
}

// 두 서보가 함께 움직이는 길. m.play = 두 각도의 꼭짓점들(순서대로 돌아 제자리로), m.draw = 끝점이 지나갈 자리들(각도는 거꾸로 푼다)
export function playPath(c, m, q0) {
  const out = [];
  let q = q0, d = [...m.rest];
  const go = (to) => { const s = walk(c, q, d, to); q = s.q; d = to; return s; };
  if (m.draw) {
    const t = m.tips[0], tip = (s) => toWorld(s[t.body], t.p);
    for (const p of m.draw) {
      for (let it = 0; it < 30; it++) {
        const a = tip(q), e = [p[0] - a[0], p[1] - a[1]];
        if (Math.hypot(...e) < 1e-3) break;
        const u = tip(solveAt(c, d[0] + 0.1, q, d[1]).q).map((x, i) => (x - a[i]) / 0.1), v = tip(solveAt(c, d[0], q, d[1] + 0.1).q).map((x, i) => (x - a[i]) / 0.1);
        const D = u[0] * v[1] - v[0] * u[1], s = [(e[0] * v[1] - v[0] * e[1]) / D, (u[0] * e[1] - e[0] * u[1]) / D];
        const k = Math.min(1, 6 / Math.max(...s.map(Math.abs)));
        go(d.map((x, i) => x + s[i] * k));
      }
      out.push({ d: [...d], q });
    }
    return out;
  }
  for (let i = 0; i < m.play.length; i++) {
    const a = m.play[i], b = m.play[(i + 1) % m.play.length], n = Math.ceil(Math.max(Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1])) / 1.5);
    for (let k = 0; k < n; k++) { const e = 0.5 - 0.5 * Math.cos((Math.PI * k) / n); go(a.map((x, j) => x + (b[j] - x) * e)); out.push({ d: [...d], q }); }
  }
  return out;
}

// ── 충돌 검사 (판 = 직사각형 기둥, 후크 · 볼트 · 너트 · 기둥 = 원기둥)
function solids(c) {
  const S = [];
  for (const b of Object.values(c.bodies)) {
    for (const s of b.sheets) S.push({ body: b.name, kind: 'sheet', s, y0: layerY(s.L), y1: layerY(s.L) + T, name: `${b.name} 판(층 ${s.L})` });
    if (b.name === 'ground') continue;
    for (const f of b.fix) {
      const extra = /^crank/.test(b.name) && f.lo === 1 ? 2.7 : 0;
      S.push({ body: b.name, kind: 'cyl', p: f.p, r: 3.3, y0: layerY(f.hi) + T, y1: layerY(f.hi) + T + 1.6, name: `${b.name} 볼트 머리` });
      const n = f.hi - f.lo + 1, len = n * T + extra + 2.4 <= 6 ? 6 : 10;
      S.push({ body: b.name, kind: 'cyl', p: f.p, r: 3.3, y0: layerY(f.lo) - extra - 2.4, y1: layerY(f.lo) - extra, name: `${b.name} 너트` });
      S.push({ body: b.name, kind: 'cyl', p: f.p, r: 1.5, y0: layerY(f.hi) + T - len, y1: layerY(f.lo), name: `${b.name} 볼트 끝` });
    }
  }
  // 서보 · 휠가이드 · 가운데 볼트 · 팔 고정 볼트
  for (const v of c.servos) {
    const body = v.body;
    S.push({ body, kind: 'cyl', p: [0, 0], r: 15.3, y0: 50.2, y1: 53.2, name: '휠가이드' });
    S.push({ body, kind: 'cyl', p: [0, 0], r: 4, y0: 54.8, y1: 57, name: '가운데 볼트 머리' });
    for (const p of armBolts(c, body)) {
      S.push({ body, kind: 'cyl', p, r: 3.3, y0: 54.8, y1: 56.4, name: '팔 고정 볼트 머리' });
      S.push({ body, kind: 'cyl', p, r: 4.6, y0: 48, y1: 50.6, name: '팔 고정 너트' });
      S.push({ body, kind: 'cyl', p, r: 1.5, y0: 44.8, y1: 48, name: '팔 고정 볼트 끝' });
    }
    S.push({ body: 'ground', kind: 'box', c: v.c, a: v.rot, hx: 20, hy: 10, y0: 10, y1: 43, name: `${v.name} 몸통` });
    S.push({ body: 'ground', kind: 'box', c: v.c, a: v.rot, hx: 30, hy: 10, y0: 31.6, y1: 39, name: `${v.name} 귀` });
  }
  S.push({ body: 'ground', kind: 'box', c: c.base, a: 0, hx: 79, hy: 59, y0: 5, y1: 6.6, name: '바닥판' });
  if (c.m.stand) S.push({ body: 'ground', kind: 'box', c: [c.base[0] - 99, c.base[1]], a: 0, hx: 20, hy: 200, y0: 6.6, y1: 110, name: '땅' });
  for (const { p, hi } of c.stacks) {
    S.push({ body: 'ground', kind: 'cyl', p, r: 3.2, y0: 6.6, y1: 51.6, name: `기둥 ${p}` });
    S.push({ body: 'ground', kind: 'cyl', p, r: 3.3, y0: layerY(hi) + T, y1: layerY(hi) + T + 1.6, name: `기둥 볼트 머리 ${p}` });
  }
  for (const f of c.bodies.ground.fix) {
    S.push({ body: 'ground', kind: 'cyl', p: f.p, r: 3.3, y0: layerY(f.hi) + T, y1: layerY(f.hi) + T + 1.6, name: '고정 볼트 머리' });
    S.push({ body: 'ground', kind: 'cyl', p: f.p, r: 3.3, y0: layerY(f.lo) - 2.4, y1: layerY(f.lo), name: '고정 너트' });
    S.push({ body: 'ground', kind: 'cyl', p: f.p, r: 1.5, y0: layerY(f.lo) - 5, y1: layerY(f.lo), name: '고정 볼트 끝' });
  }
  // 후크: 머리 r 3.25 × 2.55, 걸림 턱 r 2.6 × 2.7 (판 2장 바깥으로 튀어나온 부분만)
  c.joints.forEach((j, i) => {
    const top = layerY(j.lo) + 2 * T, bot = layerY(j.lo), up = j.head === 'up';
    const h = (r, y0, y1, what) => S.push({ body: `@${i}`, joint: i, kind: 'cyl', on: j.A, p: j.pa, r, y0, y1, name: `후크 ${j.A}–${j.B} ${what}` });
    if (up) { h(3.25, top, top + 2.55, '머리'); h(2.6, bot - 2.9, bot, '걸림 턱'); }
    else { h(3.25, bot - 2.55, bot, '머리'); h(2.6, top, top + 2.9, '걸림 턱'); }
  });
  return S;
}
export function armBolts(c, body = 'crank') {   // 서보 팔(층 1)을 휠가이드 십자 구멍에 묶는 볼트 자리
  const arm = c.bodies[body].sheets.filter((s) => s.L === 1);
  return [[10, 0], [-10, 0], [0, 10], [0, -10]].filter((p) => arm.some((s) => s.holes.some((h) => near(h, p))));
}
// 두 도형이 겹친 깊이 (양수 = 겹침, 음수 = 사이 거리(근삿값))
const boxOf = (o, q) => (o.kind === 'sheet'
  ? { c: toWorld(q, o.s.c), a: q[2] + o.s.a, hx: o.s.hx, hy: o.s.hy }
  : { c: toWorld(q, o.c), a: q[2] + o.a, hx: o.hx, hy: o.hy });
function depth2(A, B) {
  if (A.r !== undefined && B.r !== undefined) return A.r + B.r - Math.hypot(A.c[0] - B.c[0], A.c[1] - B.c[1]);
  if (A.r !== undefined) return depth2(B, A);
  if (B.r !== undefined) {
    const d = rot(-A.a, [B.c[0] - A.c[0], B.c[1] - A.c[1]]);
    const x = Math.abs(d[0]) - A.hx, y = Math.abs(d[1]) - A.hy;
    const dist = x > 0 && y > 0 ? Math.hypot(x, y) : Math.max(x, y);
    return B.r - dist;
  }
  let min = Infinity;
  for (const P of [A, B]) for (const n of [0, Math.PI / 2]) {
    const L = [Math.cos(P.a + n), Math.sin(P.a + n)];
    const ext = (Q) => Q.hx * Math.abs(Math.cos(Q.a) * L[0] + Math.sin(Q.a) * L[1]) + Q.hy * Math.abs(-Math.sin(Q.a) * L[0] + Math.cos(Q.a) * L[1]);
    min = Math.min(min, ext(A) + ext(B) - Math.abs((A.c[0] - B.c[0]) * L[0] + (A.c[1] - B.c[1]) * L[1]));
  }
  return min;
}
// 반환: 부딪힌 짝 목록 [{ a, b, depth, deg }] (같은 짝은 가장 깊은 곳 하나). gap: 이만큼 떨어져야 통과
export function checkAll(c, sol, { gap = 0.4, step = 1 } = {}) {
  const S = solids(c), hits = new Map();
  const pairs = [];
  const own = (o) => (o.joint !== undefined ? null : o.body);
  for (let i = 0; i < S.length; i++) for (let k = i + 1; k < S.length; k++) {
    const a = S[i], b = S[k];
    if (Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0) <= 0.05) continue;
    if (own(a) && own(a) === own(b)) continue;
    const hook = a.joint !== undefined ? [a, b] : b.joint !== undefined ? [b, a] : null;
    if (hook && hook[1].kind === 'sheet' && c.joints[hook[0].joint].sheets.includes(hook[1].s)) continue;
    if (a.joint !== undefined && a.joint === b.joint) continue;
    pairs.push([a, b]);
  }
  for (const [deg, { q }] of sol.table) {
    if (!c.m.servo2 && (deg - c.m.range[0]) % step) continue;
    const place = new Map();
    const at = (o) => {
      if (!place.has(o)) {
        const body = q[o.on || o.body];
        place.set(o, o.kind === 'cyl' ? { c: toWorld(body, o.p), r: o.r } : boxOf(o, body));
      }
      return place.get(o);
    };
    for (const [a, b] of pairs) {
      const d = depth2(at(a), at(b)) + gap;
      if (d <= 0) continue;
      const key = `${a.name}|${b.name}`, h = hits.get(key);
      if (!h) hits.set(key, { a: a.name, b: b.name, depth: d - gap, deg, from: deg, to: deg });
      else { if (deg < h.from) h.from = deg; if (deg > h.to) h.to = deg; if (d - gap > h.depth) { h.depth = d - gap; h.deg = deg; } }
    }
  }
  return [...hits.values()].sort((x, y) => y.depth - x.depth);
}

// 같은 몸 안에서 겹치는 곳: 판끼리 같은 층에서 겹침 · 볼트 머리나 너트가 자기 판에 걸림 · 기둥이 서보나 아래층 판에 걸림
export function checkSelf(c) {
  const S = solids(c), out = [], O = [0, 0, 0];
  const q = { ground: O };
  const at = (o) => (o.kind === 'cyl' ? { c: o.p, r: o.r } : boxOf(o, q[o.body] || O));
  for (let i = 0; i < S.length; i++) for (let k = i + 1; k < S.length; k++) {
    const a = S[i], b = S[k];
    if (a.body !== b.body || a.joint !== undefined) continue;
    if (Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0) <= 0.05) continue;
    const names = `${a.name}|${b.name}`;
    if (a.kind === 'cyl' && b.kind === 'cyl' && near(a.p, b.p)) continue;                    // 같은 축
    if (/서보 몸통\|서보 귀|서보2 몸통\|서보2 귀|기둥.*\|바닥판|바닥판\|기둥|휠가이드|팔 고정 볼트 끝/.test(names)) continue;
    const thru = [a, b].find((o) => o.kind === 'cyl' && o.r < 2), plate = [a, b].find((o) => o.kind === 'sheet');
    if (thru && plate && plate.s.holes.some((h) => near(h, thru.p))) continue;               // 구멍을 지나는 나사
    const d = depth2(at(a), at(b));
    if (d > 0.05) out.push({ a: a.name, b: b.name, depth: d });
  }
  for (const v of c.servos) for (const e of v.ears) {
    for (const { p } of c.stacks) {
      const d = 6.4 - Math.hypot(e[0] - p[0], e[1] - p[1]);
      if (d > 0.05) out.push({ a: `${v.name} 기둥`, b: `기둥 ${p}`, depth: d });
    }
    for (const w of c.servos) if (w !== v) for (const f of w.ears) {
      const d = 6.4 - Math.hypot(e[0] - f[0], e[1] - f[1]);
      if (d > 0.05) out.push({ a: `${v.name} 기둥`, b: `${w.name} 기둥`, depth: d });
    }
    for (const s of c.bodies.ground.sheets) if (layerY(s.L) < 40.5) out.push({ a: `${v.name} 기둥`, b: `ground 판(층 ${s.L})`, depth: 1 });
  }
  return out;
}
