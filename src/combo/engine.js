// 모터 + 서보 메커니즘 설계 엔진 (three 없이 계산만). 화면(build.js)과 검사기(tools/check-combo.mjs)가 같은 계산을 쓴다.
//
// 평면 좌표 [x, z] (mm, 위에서 본 모습: x 오른쪽 · z 아래쪽), 각도는 x → z 방향이 +.
// 모든 판은 바닥과 나란히 눕고 층(L)으로 높이를 정한다: 층 L의 판 아랫면 = 56.6 + 1.6·L
//   층 0 = 기둥(서포트 25 + 25) 위 고정 판 · 층 1 = 받침에 후크로 걸리는 움직이는 판 · 층 2 = 크랭크 핀에 걸리는 막대
// 크랭크(모터 · 서보 공통): 휠가이드 위 막대(층 -2.125)를 볼트로 붙이고, 그 끝에 서포트 5 mm 핀을 세운다.
//   → 핀에 걸린 층 2 막대가 가운데 볼트 머리 위로 지나가서 한 바퀴 내내 걸리지 않는다.
// 움직이는 판에 매단 모터: 층 1 판 아랫면에 모터 귀(한쪽 끝 구멍 2개)를 볼트로 붙인다. 이때 판 끝에는 바닥판 위를 미끄러지는 발(서포트 25 + 25)이 꼭 있어야 한다.
export const T = 1.6;
export const layerY = (L) => 56.6 + T * L;
export const ARM_L = -2.125;           // 크랭크 막대 층 (아랫면 53.2)
export const PIN_L = 2;                // 핀에 걸리는 첫 층
export const HANG_Y0 = 34.2;           // 층 1 판에 매단 모터의 바닥 높이 (귀 윗면 = 58.2)
export const HIGH_Y0 = 35;             // 바닥에 높이 세운 모터 (서포트 25 + 25 위). 매단 모터와 바퀴 높이를 맞출 때
export const WHEEL_R = 25;             // 바퀴 Ø50 세트
export const FLOOR = 6.6;              // 바닥판 윗면
const R = Math.PI / 180;

const row = (n) => Array.from({ length: n }, (_, i) => i * 10);
// 판 종류: 구멍 위치(첫 구멍 기준) · 가장자리 4 mm
export const SHEETS = {
  s3: { id: 'frame-s3-pcb', xs: row(3), ys: [0] },
  s4: { id: 'frame-s4-pcb', xs: row(4), ys: [0] },
  s5: { id: 'frame-s5-pcb', xs: row(5), ys: [0] },
  s7: { id: 'frame-s7-pcb', xs: [0, 5, 10, 15, 20, 30, 40, 45, 50, 55, 60], ys: [0] },
  s8: { id: 'frame-s8-pcb', xs: row(8), ys: [0] },
  s12: { id: 'frame-s12-pcb', xs: row(12), ys: [0] },
  opt: { id: 'frame-option-pcb', xs: row(4), ys: [0, 10] },                                  // 38 × 18
  m6: { id: 'frame-m6-pcb', xs: [0, 10, 20, 25, 30, 40, 50], ys: [0, 5, 10] },               // 58 × 18
  mid: { id: 'frame-mid-pcb', xs: [0, 10, 20, 30, 35, 40, 50, 60, 70], ys: [0, 5, 10] },     // 78 × 18
};
export const rot = (a, [x, y]) => { const c = Math.cos(a), s = Math.sin(a); return [c * x - s * y, s * x + c * y]; };
export const toWorld = (q, p) => { const r = rot(q[2], p); return [q[0] + r[0], q[1] + r[1]]; };
const near = (p, q, e = 0.02) => Math.hypot(p[0] - q[0], p[1] - q[1]) < e;

// 판 하나: { s: 종류, L: 층, at: 첫 구멍 위치(몸 좌표), a: 각도(도) }
export function sheetInfo(sh) {
  const k = SHEETS[sh.s], a = (sh.a || 0) * R, W = Math.max(...k.xs), D = Math.max(...k.ys);
  const put = (p) => { const r = rot(a, p); return [sh.at[0] + r[0], sh.at[1] + r[1]]; };
  return { id: k.id, s: sh.s, L: sh.L, a, c: put([W / 2, D / 2]), hx: W / 2 + 4, hy: D / 2 + 4, holes: k.xs.flatMap((x) => k.ys.map((y) => put([x, y]))) };
}

const BX = [0, 5, 15, 25, 35, 40, 45, 55, 65, 75], BZ = [0, 5, 15, 25, 35, 45, 55];
export function baseHole(p, boards) {
  const has = (a, v) => a.some((t) => Math.abs(t - v) < 0.02);
  return boards.some(([bx, bz]) => {
    const ax = Math.abs(p[0] - bx), az = Math.abs(p[1] - bz);
    return (has(BX, ax) && has(BZ, az)) || (Math.abs(az - 30) < 0.02 && has([35, 40, 45], ax));
  });
}
const onBoard = (p, boards, m) => boards.some(([bx, bz]) => Math.abs(p[0] - bx) <= 79 - m && Math.abs(p[1] - bz) <= 59 - m);

// 바닥판 두 장을 잇는 옵션 프레임(2 × 4) 두 장: 맞닿은 변을 가로질러 바닥판 아래에 볼트 4개씩
export function seams(boards, at = [60, 40]) {   // at: 가운데에서 이음 판까지 (z로 이을 때, x로 이을 때). 모터 귀와 겹치면 두 자리를 따로 [a, b]로 준다
  const out = [];
  for (let i = 0; i < boards.length; i++) for (let k = i + 1; k < boards.length; k++) {
    const dx = boards[k][0] - boards[i][0], dz = boards[k][1] - boards[i][1];
    if (dx === 0 && Math.abs(dz) === 120) for (const s of [-at[0], at[0]]) out.push({ c: [boards[i][0] + s, boards[i][1] + dz / 2], a: Math.PI / 2 });
    if (dz === 0 && Math.abs(dx) === 160) for (const s of Array.isArray(at[1]) ? at[1] : [-at[1], at[1]]) out.push({ c: [boards[i][0] + dx / 2, boards[i][1] + s], a: 0 });
  }
  return out.map((s) => ({ ...s, bolts: [[-15, -5], [-15, 5], [15, -5], [15, 5]].map((p) => toWorld([...s.c, s.a], p)) }));
}

export const legs = (boards) => boards.flatMap(([x, z]) => [[-75, -55], [-75, 55], [75, -55], [75, 55]].map(([a, b]) => [x + a, z + b]));

// ── 설계값(m) → 몸 · 관절 · 고정물
//   drives: { S1: { type:'servo'|'motor', at:[x,z], rot(모터 몸통 방향, 도), on: 몸(생략 = ground), out:'crank'|'wheel', arm:{ s, from, L } , range:[lo,hi] } }
//   크랭크 몸의 이름 = 구동기 이름. 크랭크 좌표계는 축이 원점이고, 각도 0이면 막대가 x 방향.
export function compile(m) {
  const errors = [], boards = m.boards || [[0, 0]];
  const bodies = {};
  for (const [name, b] of Object.entries(m.bodies)) bodies[name] = { name, role: b.role, sheets: b.sheets.map(sheetInfo), bolts: b.bolts || [], feet: b.feet || [] };
  bodies.ground ??= { name: 'ground', role: 'fix', sheets: [], bolts: [], feet: [] };
  const drives = Object.entries(m.drives).map(([name, d]) => {
    const on = d.on || 'ground', srot = (d.rot || 0) * R, out = d.out || 'crank', y0 = d.y0 ?? (on === 'ground' ? 10 : HANG_Y0);
    const P = (p) => toWorld([...d.at, srot], p);
    const v = { name, type: d.type, at: d.at, rot: srot, on, out, y0, range: d.range || [0, 360], c: P([10, 0]), ears: [[-15, -5], [-15, 5], [35, -5], [35, 5]].map(P) };
    const sheets = [];
    if (out === 'crank') { const arm = d.arm || { s: 's4', from: -10 }; sheets.push(sheetInfo({ s: arm.s, L: ARM_L, at: [arm.from, 0], a: 0 })); }
    bodies[name] = { name, role: 'drive', sheets, bolts: [], feet: [], drive: v };
    v.armBolts = [];
    if (on === 'ground') {
      if (![10, HIGH_Y0].includes(y0)) errors.push(`${name}: 바닥에 붙인 모터 높이는 10 또는 ${HIGH_Y0}`);
      for (const e of v.ears) if (seams(boards, m.seamAt).some((x) => x.bolts.some((p) => near(p, e)))) errors.push(`${name} 귀 ${e}: 이음 볼트와 같은 구멍`);
      for (const e of v.ears) if (!baseHole(e, boards)) errors.push(`${name} 귀 ${e.map((x) => +x.toFixed(1))}: 바닥판에 구멍이 없음`);
    } else {
      v.top = (y0 + 24 - layerY(0)) / T;                          // 귀가 붙는 판의 층 (귀 윗면 = 판 아랫면)
      const B = bodies[on], held = [0, 1].filter((side) => v.ears.slice(side * 2, side * 2 + 2).every((e) => B.sheets.some((s) => Math.abs(s.L - v.top) < 0.01 && s.holes.some((h) => near(h, e)))));
      if (held.length !== 1) errors.push(`${name}: ${on}의 층 ${v.top.toFixed(1)} 판이 한쪽 귀 구멍 2개와 맞아야 함 (맞는 쪽 ${held.length}곳)`);
      v.held = held.length ? v.ears.slice(held[0] * 2, held[0] * 2 + 2) : [];
      // 서보 팔의 핀 2개에 얹힌 판(모터 2개가 양쪽에서 균형)은 서보가 바로 받치므로 발이 없어도 된다
      const riders = m.joints.filter((j) => (j[0] in m.drives && j[2] === on) || (j[2] in m.drives && j[0] === on)).length;
      if (!B.feet.length && riders < 2) errors.push(`${on}: 모터를 매달았는데 바닥을 짚는 발(feet)이 없음`);
    }
    return v;
  });
  const dn = new Set(drives.map((d) => d.name));

  const sheetsAt = (b, p) => bodies[b].sheets.filter((s) => s.holes.some((h) => near(h, p)));
  // 관절 [몸, 구멍, 몸, 구멍, { head, pin }]. 크랭크와 만나면 핀(서포트 5), 나머지는 후크 S35(바로 붙은 판 2장)
  const pins = [];
  const joints = [];
  for (const [i, j] of m.joints.entries()) {
    let [A, pa, B, pb, opt = {}] = j;
    for (const n of [A, B]) if (!bodies[n]) throw new Error(`관절 ${i}: 몸 ${n}이 없음`);
    if (dn.has(B)) [A, pa, B, pb] = [B, pb, A, pa];
    if (dn.has(A)) {
      const ss = sheetsAt(B, pb).filter((s) => s.L >= PIN_L), r = Math.hypot(...pa);
      if (!sheetsAt(A, pa).length) errors.push(`관절 ${i}: ${A} 크랭크 막대의 ${pa}에 구멍이 없음`);
      if (r < 19.9) errors.push(`관절 ${i}: 핀은 축에서 20 mm 이상이어야 함`);
      if (!ss.length) errors.push(`관절 ${i}: ${B} ${pb}에 핀에 걸릴 판(층 2 이상)이 없음`);
      let pin = pins.find((p) => p.body === A && near(p.p, pa));
      if (!pin) pins.push(pin = { body: A, p: pa, on: [] });
      for (const x of ss) pin.on.push({ body: B, s: x, L: x.L });
      joints.push({ A, pa, B, pb, pin, sheets: ss, lo: 2 });
      continue;
    }
    const pairs = [];
    for (const x of sheetsAt(A, pa)) for (const y of sheetsAt(B, pb)) if (Math.abs(Math.abs(x.L - y.L) - 1) < 1e-6) pairs.push([x, y]);
    if (pairs.length !== 1) errors.push(`관절 ${i} (${A} ${pa} – ${B} ${pb}): 붙은 판 쌍 ${pairs.length}개 (1개여야 함) · ${A} 층 [${sheetsAt(A, pa).map((s) => s.L)}] / ${B} 층 [${sheetsAt(B, pb).map((s) => s.L)}]`);
    const [x, y] = pairs[0] || [];
    joints.push({ A, pa, B, pb, head: opt.head || 'up', lo: Math.min(x?.L ?? 0, y?.L ?? 0), sheets: [x, y] });
  }
  for (const p of pins) {
    const L = p.on.map((o) => o.L).sort();
    if (L.length > 2 || L.some((v, i) => v !== PIN_L + i)) errors.push(`${p.body} 핀: 걸린 판이 층 2부터 차례로 1~2장이어야 함 (${L})`);
    p.n = p.on.length;
  }
  // 크랭크 막대는 핀이 아닌 십자 구멍(±10)에 볼트 2개 + 가운데 볼트
  for (const d of drives) if (d.out === 'crank') {
    const s = bodies[d.name].sheets[0];
    d.armBolts = [[10, 0], [-10, 0]].filter((p) => s.holes.some((h) => near(h, p)));
    if (!s.holes.some((h) => near(h, [0, 0])) || d.armBolts.length < 2) errors.push(`${d.name}: 크랭크 막대가 가운데와 ±10 구멍에 맞지 않음`);
  }
  // 고정 볼트: 이어진 판을 뚫고 아래에 너트
  for (const b of Object.values(bodies)) {
    b.fix = b.bolts.map((p) => {
      const ss = b.sheets.filter((s) => s.holes.some((h) => near(h, p))).sort((x, y) => x.L - y.L), lo = ss[0]?.L, hi = ss.at(-1)?.L;
      if (ss.length < 2 || hi - lo !== ss.length - 1) errors.push(`${b.name} 볼트 ${p}: 이어진 판이 2장 이상이어야 함 (층 ${ss.map((s) => s.L)})`);
      return { p, lo, hi };
    });
    if (b.sheets.length > 1 && b.name !== 'ground') {
      const seen = new Set([0]);
      for (let k = 0; k < b.sheets.length; k++) for (let i = 0; i < b.sheets.length; i++) if (!seen.has(i)) {
        const n = b.fix.filter((f) => [...seen].some((s) => b.sheets[s].holes.some((h) => near(h, f.p))) && b.sheets[i].holes.some((h) => near(h, f.p))).length;
        if (n >= 2) seen.add(i);
      }
      if (seen.size < b.sheets.length) errors.push(`${b.name}: 볼트 2개로 묶이지 않은 판이 있음`);
    }
    for (const f of b.feet) if (!b.sheets.some((s) => s.L === 1 && s.holes.some((h) => near(h, f)))) errors.push(`${b.name} 발 ${f}: 층 1 판에 구멍이 없음`);
  }
  // 기둥: 층 0 판의 구멍 + 바닥판 구멍
  const G = bodies.ground;
  const stacks = (m.posts || []).map((p) => {
    const ss = G.sheets.filter((s) => s.holes.some((h) => near(h, p)));
    if (!ss.some((s) => s.L === 0)) errors.push(`기둥 ${p}: 층 0 판에 구멍이 없음`);
    if (!baseHole(p, boards)) errors.push(`기둥 ${p}: 바닥판에 구멍이 없음`);
    const hi = ss.some((s) => s.L === 1) ? 1 : 0;
    if (ss.some((s) => s.L === 2)) errors.push(`기둥 ${p}: 서포트 나사(6 mm)는 판 2장까지만 지나감`);
    return { p, hi };
  });
  for (const s of G.sheets) {
    const n = (s.L === 0 ? (m.posts || []) : [...stacks.map((x) => x.p), ...G.fix.map((f) => f.p)]).filter((p) => s.holes.some((h) => near(h, p))).length;
    if (n < 2) errors.push(`고정 판(층 ${s.L}, 가운데 ${s.c.map((v) => v.toFixed(0))}): ${s.L === 0 ? '기둥' : '볼트'} ${n}개 (2개 이상이어야 함)`);
  }
  const movers = Object.keys(bodies).filter((n) => n !== 'ground' && !dn.has(n));
  return { m, bodies, joints, pins, stacks, drives, boards, movers, errors };
}

// ── 위치 풀기: 관절마다 두 구멍이 같은 자리에 오도록 모든 몸의 위치 · 각도를 함께 구한다 (감쇠 뉴턴법)
// act = { S1: 도, M1: 도 ... }. 크랭크 각도 = 붙어 있는 몸의 각도 + act
function place(c, q, act) {
  for (const d of c.drives) {
    const b = q[d.on], o = toWorld(b, d.at);
    q[d.name] = [o[0], o[1], b[2] + (act[d.name] || 0) * R];
  }
  return q;
}
export function solveAt(c, act, q0) {
  const { m, joints, movers } = c;
  const q = { ground: [0, 0, 0] };
  for (const n of movers) q[n] = [...q0[n]];
  const idx = Object.fromEntries(movers.map((n, i) => [n, i * 3])), N = movers.length * 3;
  if (!N) return { q: place(c, q, act), err: 0 };
  let err = Infinity;
  for (let it = 0; it < 60; it++) {
    place(c, q, act);
    const H = Array.from({ length: N }, () => new Float64Array(N + 1));
    err = 0;
    for (const j of joints) {
      const A = toWorld(q[j.A], j.pa), B = toWorld(q[j.B], j.pb), ex = A[0] - B[0], ey = A[1] - B[1];
      err = Math.max(err, Math.hypot(ex, ey));
      const rx = [], ry = [];
      for (const [n, w, s] of [[j.A, A, 1], [j.B, B, -1]]) {
        if (!(n in idx)) continue;
        const k = idx[n], dx = w[0] - q[n][0], dy = w[1] - q[n][1];
        rx.push([k, s], [k + 2, -s * dy]); ry.push([k + 1, s], [k + 2, s * dx]);
      }
      for (const [r, e] of [[rx, ex], [ry, ey]]) for (const [i, a] of r) { for (const [k, b] of r) H[i][k] += a * b; H[i][N] -= a * e; }
    }
    if (err < 1e-7) break;
    for (let i = 0; i < N; i++) H[i][i] += 1e-9;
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
  return { q: place(c, q, act), err };
}

// 이어서 푸는 풀이기: 바로 앞 자세에서 3°씩 나눠 따라가므로 다른 조립 모양으로 튀지 않는다.
export function solver(c) {
  const { m, movers } = c;
  const rest = { ...Object.fromEntries(c.drives.map((d) => [d.name, 0])), ...m.rest };
  const init = Object.fromEntries(movers.map((n) => { const g = m.init?.[n] || [0, 0, 0]; return [n, [g[0], g[1], g[2] * R]]; }));
  const first = solveAt(c, rest, init);
  let cur = { act: { ...rest }, ...first }, maxErr = first.err, turn = 0;
  const linked = new Set(c.drives.filter((d) => d.out === 'crank' && c.joints.some((j) => j.A === d.name)).map((d) => d.name));
  function goto(act) {
    const full = { ...cur.act, ...act }, from = cur.act;
    let big = 0; for (const n of linked) big = Math.max(big, Math.abs(full[n] - from[n]));
    const k = Math.max(1, Math.ceil(big / 3));
    for (let i = 1; i <= k; i++) {
      const a = Object.fromEntries(Object.keys(full).map((n) => [n, from[n] + (full[n] - from[n]) * i / k]));
      const s = solveAt(c, a, cur.q);
      if (big > 0) for (const n of movers) turn = Math.max(turn, Math.abs(s.q[n][2] - cur.q[n][2]) / R / (big / k));
      maxErr = Math.max(maxErr, s.err);
      cur = { act: a, ...s };
    }
    return cur;
  }
  return { rest, first, goto, get cur() { return cur; }, set cur(v) { cur = v; }, get maxErr() { return maxErr; }, get turn() { return turn; } };
}

// ── 충돌 검사용 도형 (판 = 직사각형 기둥, 나머지 = 원기둥 · 상자)
export function solids(c) {
  const S = [];
  const cyl = (body, p, r, y0, y1, name, more) => S.push({ body, kind: 'cyl', p, r, y0, y1, name, ...more });
  for (const b of Object.values(c.bodies)) {
    for (const s of b.sheets) S.push({ body: b.name, kind: 'sheet', s, y0: layerY(s.L), y1: layerY(s.L) + T, name: `${b.name} 판(층 ${s.L})` });
    for (const f of b.fix) {
      const len = (f.hi - f.lo + 1) * T + 2.4 <= 6 ? 6 : 10;
      cyl(b.name, f.p, 3.3, layerY(f.hi) + T, layerY(f.hi) + T + 1.6, `${b.name} 볼트 머리`);
      cyl(b.name, f.p, 3.3, layerY(f.lo) - 2.4, layerY(f.lo), `${b.name} 너트`);
      cyl(b.name, f.p, 1.5, layerY(f.hi) + T - len, layerY(f.lo), `${b.name} 볼트 끝`);
    }
    for (const f of b.feet) {
      cyl(b.name, f, 3.3, FLOOR, layerY(1), `${b.name} 발`, { foot: true });
      cyl(b.name, f, 3.3, layerY(2), layerY(2) + 4.4, `${b.name} 발 너트`);
    }
  }
  for (const d of c.drives) {
    const u = d.y0 - 10, n = d.name;
    S.push({ body: d.on, kind: 'box', c: d.c, a: d.rot, hx: 20, hy: 10, y0: d.y0, y1: d.y0 + 33, name: `${n} 몸통` });
    S.push({ body: d.on, kind: 'box', c: d.c, a: d.rot, hx: 30, hy: 10, y0: d.y0 + 21.6, y1: d.y0 + 24, name: `${n} 귀`, drive: n });
    if (d.on === 'ground') for (const e of d.ears) cyl('ground', e, 3.3, FLOOR, d.y0 + 30, `${n} 기둥`);
    else for (const e of d.held) { cyl(d.on, e, 3.3, layerY(d.top + 1), layerY(d.top + 1) + 1.6, `${n} 귀 볼트 머리`); cyl(d.on, e, 3.3, layerY(d.top) - 4.8, layerY(d.top) - 2.4, `${n} 귀 너트`); cyl(d.on, e, 1.5, layerY(d.top + 1) - 10, layerY(d.top) - 4.8, `${n} 귀 볼트 끝`); }
    if (d.out === 'wheel') { cyl(n, [0, 0], WHEEL_R, u + 44.6, u + 58.6, `${n} 바퀴`, { wheel: true }); continue; }
    cyl(n, [0, 0], 15.3, 50.2 + u, 53.2 + u, `${n} 휠가이드`);
    cyl(n, [0, 0], 4, 54.8 + u, 56.8 + u, `${n} 가운데 볼트 머리`);
    for (const p of d.armBolts) { cyl(n, p, 3.3, 54.8, 56.4, `${n} 팔 볼트 머리`); cyl(n, p, 4.6, 47.8, 50.2, `${n} 팔 너트`); cyl(n, p, 1.5, 44.8, 47.8, `${n} 팔 볼트 끝`); }
  }
  for (const p of c.pins) {
    const top = layerY(PIN_L + p.n), on = p.on.map((o) => o.body);
    cyl(p.body, p.p, 3.3, 54.8, layerY(PIN_L), `${p.body} 핀`, { pin: p, on });
    cyl(p.body, p.p, 3.3, top, top + 6, `${p.body} 핀 너트`, { pin: p, on });
    cyl(p.body, p.p, 3.3, 51.6, 53.2, `${p.body} 핀 볼트`);
  }
  for (const [bx, bz] of c.boards) S.push({ body: 'ground', kind: 'box', c: [bx, bz], a: 0, hx: 79, hy: 59, y0: 5, y1: FLOOR, name: '바닥판' });
  for (const p of legs(c.boards)) cyl('ground', p, 3.3, FLOOR, FLOOR + 2.4, '다리 너트');
  for (const s of seams(c.boards, c.m.seamAt)) for (const p of s.bolts) cyl('ground', p, 3.3, FLOOR, FLOOR + 1.6, '이음 볼트 머리');
  for (const { p, hi } of c.stacks) {
    cyl('ground', p, 3.3, FLOOR, layerY(0), `기둥 ${p}`);
    cyl('ground', p, 3.3, layerY(hi + 1), layerY(hi + 1) + (hi ? 2.8 : 4.4), `기둥 너트 ${p}`);
  }
  c.joints.forEach((j, i) => {
    if (j.pin) return;
    const top = layerY(j.lo + 2), bot = layerY(j.lo);
    const h = (r, y0, y1, what) => S.push({ body: `@${i}`, joint: i, kind: 'cyl', on1: j.A, p: j.pa, r, y0, y1, name: `후크 ${j.A}–${j.B} ${what}` });
    if (j.head === 'up') { h(3.25, top, top + 2.55, '머리'); h(2.6, bot - 2.9, bot, '걸림 턱'); }
    else { h(3.25, bot - 2.55, bot, '머리'); h(2.6, top, top + 2.9, '걸림 턱'); }
  });
  return S;
}
const boxOf = (o, q) => (o.kind === 'sheet' ? { c: toWorld(q, o.s.c), a: q[2] + o.s.a, hx: o.s.hx, hy: o.s.hy } : { c: toWorld(q, o.c), a: q[2] + o.a, hx: o.hx, hy: o.hy });
// 두 도형이 겹친 깊이 (양수 = 겹침, 음수 = 사이 거리(근삿값))
export function depth2(A, B) {
  if (A.r !== undefined && B.r !== undefined) return A.r + B.r - Math.hypot(A.c[0] - B.c[0], A.c[1] - B.c[1]);
  if (A.r !== undefined) return depth2(B, A);
  if (B.r !== undefined) {
    const d = rot(-A.a, [B.c[0] - A.c[0], B.c[1] - A.c[1]]), x = Math.abs(d[0]) - A.hx, y = Math.abs(d[1]) - A.hy;
    return B.r - (x > 0 && y > 0 ? Math.hypot(x, y) : Math.max(x, y));
  }
  let min = Infinity;
  for (const P of [A, B]) for (const n of [0, Math.PI / 2]) {
    const L = [Math.cos(P.a + n), Math.sin(P.a + n)];
    const ext = (Q) => Q.hx * Math.abs(Math.cos(Q.a) * L[0] + Math.sin(Q.a) * L[1]) + Q.hy * Math.abs(-Math.sin(Q.a) * L[0] + Math.cos(Q.a) * L[1]);
    min = Math.min(min, ext(A) + ext(B) - Math.abs((A.c[0] - B.c[0]) * L[0] + (A.c[1] - B.c[1]) * L[1]));
  }
  return min;
}
const shapeAt = (o, q) => { const b = q[o.on1 || o.body]; return o.kind === 'cyl' ? { c: toWorld(b, o.p), r: o.r } : boxOf(o, b); };

// 검사할 자세 목록: 링크를 움직이는 구동기만 촘촘히 (바퀴 모터는 둥글어서 각도와 상관없음). 지그재그로 이어서 푼다.
function* sweep(c, sv, stepServo, stepMotor) {
  const moving = c.drives.filter((d) => d.out === 'crank');
  const grids = moving.map((d) => {
    const [lo, hi] = d.range, st = d.type === 'servo' ? stepServo : stepMotor, n = Math.max(d.type === 'servo' ? 24 : 1, Math.ceil((hi - lo) / st));
    return Array.from({ length: n + 1 }, (_, i) => lo + (hi - lo) * i / n);
  });
  const idx = grids.map(() => 0), dir = grids.map(() => 1);
  for (;;) {
    yield sv.goto(Object.fromEntries(moving.map((d, i) => [d.name, grids[i][idx[i]]])));
    let k = grids.length - 1;
    while (k >= 0 && !(idx[k] + dir[k] >= 0 && idx[k] + dir[k] < grids[k].length)) { dir[k] = -dir[k]; k--; }
    if (k < 0) return;
    idx[k] += dir[k];
  }
}

// 전체 검사 → { errors: [글], info: { minGap, minGapAt, poses, turn } }
export function check(m, { gap = 0.3, stepServo = 3, stepMotor = 6, draft = false } = {}) {
  const c = compile(m), errors = [...c.errors], info = { minGap: Infinity, minGapAt: '', poses: 0, turn: 0 };
  if (errors.length && !draft) return { errors, info, c };   // draft: 기둥을 아직 안 정한 설계도 부딪힘을 본다
  const S = solids(c);
  const all = [];
  for (let i = 0; i < S.length; i++) for (let k = i + 1; k < S.length; k++) {
    const a = S[i], b = S[k];
    if (Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0) <= 0.05) continue;
    if (a.joint !== undefined && a.joint === b.joint) continue;
    const hook = a.joint !== undefined ? [a, b] : b.joint !== undefined ? [b, a] : null;
    if (hook && hook[1].kind === 'sheet' && c.joints[hook[0].joint].sheets.includes(hook[1].s)) continue;
    const pn = a.pin ? [a, b] : b.pin ? [b, a] : null;
    if (pn && pn[1].kind === 'sheet' && pn[0].pin.on.some((o) => o.s === pn[1].s)) continue;
    all.push([a, b]);
  }
  const O = { ground: [0, 0, 0] };
  // 같은 몸 안에서 겹치는 곳 (한 번만)
  const near2 = (a, b) => a.kind === 'cyl' && b.kind === 'cyl' && near(a.p, b.p);
  for (const [a, b] of all) {
    if (a.body !== b.body || a.joint !== undefined) continue;
    if (near2(a, b)) continue;
    const nm = `${a.name}|${b.name}`;
    if (/바닥판|휠가이드/.test(nm) || (a.name.split(' ')[0] === b.name.split(' ')[0] && /몸통|귀|기둥/.test(a.name) && /몸통|귀|기둥/.test(b.name) && a.name.split(' ')[0] in m.drives)) continue;
    const thru = [a, b].find((o) => o.kind === 'cyl' && (o.r < 2)), plate = [a, b].find((o) => o.kind === 'sheet');
    if (thru && plate && plate.s.holes.some((h) => near(h, thru.p))) continue;
    const q0 = { [a.body]: [0, 0, 0] }, d = depth2(shapeAt({ ...a, on1: a.body }, q0), shapeAt({ ...b, on1: b.body }, q0));
    if (d > 0.05) errors.push(`같은 몸 겹침: ${a.name} ↔ ${b.name} ${d.toFixed(1)} mm`);
  }
  const pairs = all.filter(([a, b]) => a.body !== b.body || a.joint !== undefined);
  const hits = new Map(), sv = solver(c);
  if (sv.first.err > 1e-4) { errors.push(`처음 자세가 안 풀림: 관절 오차 ${sv.first.err.toFixed(2)} mm (init 짐작값을 고칠 것)`); return { errors, info, c }; }
  const feet = S.filter((o) => o.foot);
  const obj = m.demo ? objectSolid(m) : null;
  const test = (cur, label, withObj) => {
    const memo = new Map(), at = (o) => { if (!memo.has(o)) memo.set(o, shapeAt(o, cur.q)); return memo.get(o); };
    const rec = (a, b, d) => { const key = `${a} ↔ ${b}`, h = hits.get(key); if (!h || h.d < d) hits.set(key, { d, label }); };
    for (const [a, b] of pairs) {
      const d = depth2(at(a), at(b));
      if (-d < info.minGap) { info.minGap = -d; info.minGapAt = `${a.name} ↔ ${b.name} (${label})`; }
      if (d > -gap) rec(a.name, b.name, d);
    }
    for (const f of feet) if (!onBoard(at(f).c, c.boards, 3)) rec(f.name, '바닥판 밖으로 나감', 1);
    if (withObj?.obj) {
      const o = obj(withObj.obj);
      for (const s of S) if (Math.min(s.y1, o.y1) - Math.max(s.y0, o.y0) > 0.05) {
        const d = depth2(at(s), o.shape), allow = s.wheel || (m.object.grip || []).includes(s.body) ? 1.0 : -0.2;
        if (d > allow) rec(s.name, '물체', d);
      }
    }
  };
  for (const cur of sweep(c, sv, stepServo, stepMotor)) {
    info.poses++;
    if (cur.err > 1e-4) { errors.push(`관절이 안 맞음 ${cur.err.toFixed(2)} mm @ ${JSON.stringify(cur.act)}`); break; }
    test(cur, c.drives.filter((d) => d.out === 'crank').map((d) => `${d.name} ${cur.act[d.name].toFixed(0)}°`).join(' '));
  }
  info.turn = sv.turn;
  if (sv.turn > 5) errors.push(`막대가 구동기 1°에 ${sv.turn.toFixed(1)}°나 돎 (걸리기 쉬운 자세 · 5° 이하로)`);
  // 데모: 물체가 부품을 뚫지 않는지, 서보가 범위 안인지
  if (m.demo) for (let i = 0; i <= 240; i++) {
    const t = m.demo.T * i / 240, f = m.demo.at(t, api(c, sv));
    for (const d of c.drives) if (d.type === 'servo' && f.act[d.name] !== undefined && (f.act[d.name] < d.range[0] - 0.01 || f.act[d.name] > d.range[1] + 0.01)) { hits.set(`데모 ${d.name} ${f.act[d.name].toFixed(0)}° 범위 밖`, { d: 1, label: `${t.toFixed(1)}초` }); }
    test(sv.goto(f.act), `데모 ${t.toFixed(1)}초`, f.obj ? { obj: f.obj } : null);
  }
  if (m.demo && m.object) errors.push(...rolling(c, sv, info));
  for (const [k, h] of [...hits].sort((x, y) => y[1].d - x[1].d)) errors.push(`부딪힘: ${k} ${h.d.toFixed(1)} mm (${h.label})`);
  return { errors, info, c };
}
// 바퀴에 물린 물체가 미끄러지지 않고 구르는지: 닿은 점에서 바퀴 겉면과 물체의 빠르기(닿는 선 방향)를 견준다
function rolling(c, sv, info) {
  const { m } = c, dt = 0.004, worst = new Map(), O = m.object, touching = new Set();
  const box = O.shape === 'box' && !O.cap, r0 = O.cap ? O.cap.r : O.r;
  for (let i = 0; i < 480; i++) {
    const t = m.demo.T * i / 480, f = m.demo.at(t, api(c, sv)), g = m.demo.at(t + dt, api(c, sv));
    if (!f.obj || !g.obj) continue;
    const P = sv.goto(f.act).q, Q = sv.goto(g.act).q;
    for (const d of c.drives) if (d.out === 'wheel') {
      const w = P[d.name], v = Q[d.name], o = f.obj, n = g.obj;
      if (Math.min(d.y0 + 48.6, O.cap?.y1 ?? O.y1) - Math.max(d.y0 + 34.6, O.cap?.y0 ?? O.y0) <= 0) continue;
      let q;                                                   // 물체 겉에서 바퀴에 가장 가까운 점
      const a0 = (o.a || 0) * R;
      if (box) { const l = rot(-a0, [w[0] - o.x, w[1] - o.z]); q = rot(a0, [Math.max(-O.w / 2, Math.min(O.w / 2, l[0])), Math.max(-O.d / 2, Math.min(O.d / 2, l[1]))]); q = [q[0] + o.x, q[1] + o.z]; }
      else { const L = Math.hypot(w[0] - o.x, w[1] - o.z); q = [o.x + (w[0] - o.x) * r0 / L, o.z + (w[1] - o.z) * r0 / L]; }
      const nx = q[0] - w[0], nz = q[1] - w[1], L = Math.hypot(nx, nz);
      if (L > WHEEL_R + 0.05) continue;
      touching.add(d.name);
      const spin = (O.cap ? (n.capA - o.capA) : ((n.a || 0) - (o.a || 0))) * R / dt, ww = (v[2] - w[2]) / dt;
      const vo = [(n.x - o.x) / dt - spin * (q[1] - o.z), (n.z - o.z) / dt + spin * (q[0] - o.x)];
      const vw = [(v[0] - w[0]) / dt - ww * WHEEL_R * nz / L, (v[1] - w[1]) / dt + ww * WHEEL_R * nx / L];
      const slip = Math.abs((vo[0] - vw[0]) * -nz / L + (vo[1] - vw[1]) * nx / L);
      if (slip > (worst.get(d.name)?.slip ?? 0)) worst.set(d.name, { slip, t });
    }
  }
  info.slip = Math.max(0, ...[...worst.values()].map((x) => x.slip));
  const out = [...worst].filter(([, x]) => x.slip > 8).map(([n, x]) => `미끄러짐: ${n} 바퀴와 물체가 ${x.slip.toFixed(0)} mm/s 다름 (데모 ${x.t.toFixed(1)}초)`);
  for (const d of c.drives) if (d.out === 'wheel' && !touching.has(d.name)) out.push(`${d.name} 바퀴가 물체에 한 번도 안 닿음`);
  return out;
}
// 물체: m.object = { shape:'cyl', r } 또는 { shape:'box', w, d }, y0, y1, grip:[닿아도 되는 몸]. obj 자세 = { x, z, a(도) }
export const objectSolid = (m) => (o) => ({ y0: m.object.y0, y1: m.object.y1, shape: m.object.shape === 'cyl' ? { c: [o.x, o.z], r: m.object.r } : { c: [o.x, o.z], a: (o.a || 0) * R, hx: m.object.w / 2, hy: m.object.d / 2 } });
// 데모에서 쓰는 도구: pose(act) = 그 각도에서의 몸 자세, point(act, 몸, [x,z]) = 몸 위 한 점의 자리
export const api = (c, sv) => ({
  pose: (act) => sv.goto(act).q,
  point: (act, body, p) => toWorld(sv.goto(act).q[body], p),
});
