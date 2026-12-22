// 모터 1~6개 메커니즘 — 기구학 계산 + 물리 검사 (three 없이 node에서도 돈다). 단위 mm, 평면 좌표 [x, z], 높이 y.
//
// 층 (모두 PCB 1.6 mm):  받침 막대 = 0층(윗면 58.2) · 1층 · 2층(크랭크 핀에 걸리는 층) · 3층, 받침 아래 = -1층
// 크랭크: 휠가이드 Ø30 위에 막대(53.2~54.8)를 볼트 2개 + 가운데 볼트로 붙이고, 끝(R=20)에 서포트 5 mm를 핀으로 세운다.
//   → 핀에 걸린 2층 프레임(59.8~)이 가운데 볼트 머리(~56.8) 위로 지나가므로 한 바퀴 내내 걸리지 않는다.
export const DEG = Math.PI / 180;
export const R = 20;
export const DISC = 53.2;
export const lvlY = (n) => 56.6 + 1.6 * n;   // n층 아랫면
export const PIN_LVL = 2;

// 모터 목록. 1개면 ground.S와 핀 C, 2개면 spec.motors에 적는다.
//   { s: 축 점, c: 핀 점, dir: 모터 몸통이 뻗는 방향, tall: true면 크랭크 막대를 2장 겹쳐 핀에 걸리는 층이 3층 }
const ONE = [{ s: 'S', c: 'C' }];
export const motorsOf = (spec) => (spec.motors || ONE).map((m, i) => ({ dir: [1, 0], tall: false, ...m, id: i ? `crank${i + 1}` : 'crank', body: i ? `motor${i + 1}` : 'motor' }));
export const pinLvl = (m) => PIN_LVL + (m.tall ? 1 : 0);
export const pinOf = (b) => (b.pin === true ? ['C'] : b.pin ? [].concat(b.pin) : []);   // 막대가 걸린 핀 점들
// 모터 몸통에서 앞으로 d, 옆으로 e 떨어진 점
export const motorPt = (S, dir, d, e) => [S[0] + dir[0] * d - dir[1] * e, S[1] + dir[1] * d + dir[0] * e];
export const MOTOR_POSTS = [[-15, -5], [-15, 5], [35, -5], [35, 5]];

// 막대 부품: 첫 구멍에서 잰 구멍 위치
const seq = (n) => Array.from({ length: n }, (_, i) => i * 10);
export const BARS = {
  'frame-s3-pcb': seq(3), 'frame-s4-pcb': seq(4), 'frame-s5-pcb': seq(5),
  'frame-s7-pcb': [0, 5, 10, 15, 20, 30, 40, 45, 50, 55, 60],
  'frame-s8-pcb': seq(8), 'frame-s12-pcb': seq(12),
};
export const barLen = (part) => BARS[part].at(-1);

// 벤치 바닥판(빅 메인) 구멍
const BX = [-75, -65, -55, -45, -40, -35, -25, -15, -5, 0, 5, 15, 25, 35, 40, 45, 55, 65, 75];
const BZ = [-55, -45, -35, -30, -25, -15, -5, 0, 5, 15, 25, 30, 35, 45, 55];
export const baseHole = ([x, z]) => {
  const i = BX.indexOf(x), j = BZ.indexOf(z);
  return i >= 0 && j >= 0 && !((j === 3 || j === 11) && ![3, 4, 5, 13, 14, 15].includes(i));
};

// 바닥판 여러 장: spec.benches = 판 가운데 자리 목록 (이어 붙이는 간격은 PITCH). 없으면 한 장
export const PITCH = [160, 120];
export const benchesOf = (spec) => spec.benches || [[0, 0]];
export const onBench = (spec, p) => benchesOf(spec).some(([x, z]) => baseHole([p[0] - x, p[1] - z]));

const sub = (a, b) => [a[0] - b[0], a[1] - b[1]];
export const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
export const along = (a, b, d) => { const L = dist(a, b); return [a[0] + (b[0] - a[0]) * d / L, a[1] + (b[1] - a[1]) * d / L]; };

// 두 원의 교점 (없으면 null)
export function meet(a, ra, b, rb, sgn) {
  const d = dist(a, b);
  if (d > ra + rb || d < Math.abs(ra - rb) || d < 1e-9) return null;
  const u = (ra * ra - rb * rb + d * d) / (2 * d), h = Math.sqrt(Math.max(0, ra * ra - u * u));
  const [ex, ez] = sub(b, a).map((v) => v / d);
  return [a[0] + u * ex - sgn * h * ez, a[1] + u * ez + sgn * h * ex];
}

// spec.joints를 차례로 풀어 점 좌표를 만든다. 못 만나면(조립 불가 자세) null
//   { p, meet: [A, ra, B, rb, sgn] }  A에서 ra, B에서 rb 떨어진 점
//   { p, on: [A, B, d] }              A→B 직선에서 A로부터 d (음수 = 뒤쪽)
//   { p, add: [A, dx, dz] }           A에서 (dx, dz)만큼 옮긴 점 (레일 위 막대의 반대쪽 끝)
//   { p, slide: [A, r, z, sgn] }      A에서 r 떨어지고 z = 일정한 줄 위의 점 (레일)
//   { body: { pts: { 점: 구멍 위치 }, links: [[점, 상대 점, 길이] ×3], guess: [x, z, 각] } }
//                                     막대 하나가 세 연결에 매달려 자리가 정해진다 (뉴턴법으로 푼다)
// degs: 모터 각 하나(모두 같은 각) 또는 모터마다의 각 목록
export function solve(spec, degs) {
  const r = spec.R || R, pts = { ...spec.ground };
  motorsOf(spec).forEach((m, i) => { const t = (Array.isArray(degs) ? degs[i] : degs) * DEG, S = pts[m.s]; pts[m.c] = [S[0] + r * Math.cos(t), S[1] + r * Math.sin(t)]; });
  for (const j of spec.joints) {
    let q;
    if (j.body) { if (!solveBody(j.body, pts)) return null; continue; }
    if (j.meet) { const [a, ra, b, rb, s] = j.meet; q = meet(pts[a], ra, pts[b], rb, s); }
    else if (j.add) q = [pts[j.add[0]][0] + j.add[1], pts[j.add[0]][1] + j.add[2]];
    else if (j.on) q = along(pts[j.on[0]], pts[j.on[1]], j.on[2]);
    else { const [a, L, z, s] = j.slide; const dz = z - pts[a][1]; if (Math.abs(dz) > L) return null; q = [pts[a][0] + s * Math.sqrt(L * L - dz * dz), z]; }
    if (!q) return null;
    pts[j.p] = q;
  }
  return pts;
}

function solveBody({ pts: holes, links, guess }, pts) {
  let u = [guess[0], guess[1], guess[2] * DEG];
  const at = (v, h) => [v[0] + h * Math.cos(v[2]), v[1] + h * Math.sin(v[2])];
  for (let k = 0; k < 40; k++) {
    // 식: |점 − 상대 점|² = L²
    const f = [], J = [];
    for (const [p, o, L] of links) {
      const h = holes[p], q = at(u, h), d = sub(q, pts[o]);
      f.push(d[0] ** 2 + d[1] ** 2 - L * L);
      J.push([2 * d[0], 2 * d[1], 2 * h * (-d[0] * Math.sin(u[2]) + d[1] * Math.cos(u[2]))]);
    }
    if (Math.hypot(...f) < 1e-6) { for (const [p, h] of Object.entries(holes)) pts[p] = at(u, h); return true; }
    const det = (m) => m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0]) + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]);
    const D = det(J);
    if (Math.abs(D) < 1e-3) return false;
    const du = [0, 1, 2].map((c) => det(J.map((row, i) => row.map((v, x) => (x === c ? f[i] : v)))) / D);
    u = u.map((v, i) => v - Math.max(i < 2 ? -15 : -0.3, Math.min(i < 2 ? 15 : 0.3, du[i])));
  }
  return false;
}

// ── 물리 검사 ─────────────────────────────────────────────
// 모든 부품을 "두께 있는 캡슐" { a, b, r, y0, y1, own }로 본다. own이 같은 것끼리는 붙어 있는 부품.
const cap = (own, name, a, b, r, y0, y1) => ({ own: [].concat(own), name, a, b, r, y0, y1 });

// 막대 { id, a, b, h, part, lvl }: 점 a가 첫 구멍에서 h mm 위치, 방향 a→b
export function barEnds(bar, pts) {
  const A = pts[bar.a], B = pts[bar.b];
  return [along(A, B, -bar.h), along(A, B, barLen(bar.part) - bar.h)];
}

export function movingBodies(spec, pts) {
  const r = spec.R || R, out = [], two = motorsOf(spec).length > 1;
  motorsOf(spec).forEach((m, i) => {
    const S = pts[m.s], C = pts[m.c], id = m.id, no = two ? ` ${i + 1}` : '', up = m.tall ? 1.6 : 0;
    const dirPt = (d) => along(S, C, d);
    out.push(cap(id, `원판${no}`, S, S, 15, 49.1, DISC));
    out.push(cap(id, `크랭크 막대${no}`, dirPt(-10), dirPt(r), 4, DISC, DISC + 1.6 + up));
    out.push(cap(id, `가운데 볼트${no}`, S, S, 3.7, DISC + 1.6 + up, DISC + 3.6 + up));
    for (const d of [-10, 10]) out.push(cap(id, `크랭크 볼트${no}`, dirPt(d), dirPt(d), 3.2, DISC + 1.6 + up, DISC + 3.2 + up));
    out.push(cap(id, `핀 아래 볼트${no}`, C, C, 3.2, DISC - 1.6, DISC));
    const onPin = spec.bars.filter((b) => pinOf(b).includes(m.c)), own = [id, ...onPin.map((b) => b.id)], top = lvlY(pinLvl(m) + onPin.length);
    out.push(cap(own, `크랭크 핀${no}`, C, C, 3.2, DISC + 1.6 + up, lvlY(pinLvl(m))));
    out.push(cap(own, `핀 너트${no}`, C, C, 3.2, top, top + 6));
  });
  for (const b of spec.bars) { const [p, q] = barEnds(b, pts); out.push(cap(b.id, b.name || b.id, p, q, 4, lvlY(b.lvl), lvlY(b.lvl) + 1.6)); }
  // 후크 { p, join: [위 부품, 아래 부품], lvl: 위 부품 층 } — 머리는 위로 2.6, 꼬리는 아래 부품 밑으로 2.9
  for (const h of spec.hooks) {
    const top = lvlY(h.lvl) + 1.6, P = pts[h.p];
    out.push(cap(h.join, `후크 머리 ${h.p}`, P, P, 3.25, top, top + 2.6));
    out.push(cap(h.join, `후크 꼬리 ${h.p}`, P, P, 2.6, top - 6.1, top - 3.2));
  }
  return out;
}

// 받침 { id: 'base:..', part, at: 첫 구멍 [x,z], dir: [1,0].., posts: [구멍 위치, 구멍 위치] }
export function staticBodies(spec) {
  const out = [];
  for (const s of spec.supports || []) {
    const P = (d) => [s.at[0] + s.dir[0] * d, s.at[1] + s.dir[1] * d];
    out.push(cap(s.id, `받침 ${s.id}`, P(0), P(barLen(s.part)), 4, lvlY(0), lvlY(0) + 1.6));
    for (const d of s.posts) {
      out.push(cap(s.id, `기둥 ${s.id}`, P(d), P(d), 3.2, 6.6, lvlY(0)));
      out.push(cap(s.id, `기둥 너트 ${s.id}`, P(d), P(d), 3.2, lvlY(1), lvlY(1) + 4.4));
    }
  }
  // 레일 { bar: 미끄러지는 막대 id, z: 막대 가운데 줄, gates: [x..], side } — 문마다 받침 막대(0층) 위에 서포트 5 mm 벽 2개(15 mm 간격)와 덮개
  if (spec.rail) for (const x of spec.rail.gates) {
    const { z, bar, side = 1 } = spec.rail, z0 = z - side * 7.5, z1 = z + side * 7.5, zEnd = z0 + side * 60;
    const own = ['rail', bar];
    out.push(cap(own, `레일 받침 ${x}`, [x, z0], [x, zEnd], 4, lvlY(0), lvlY(1)));
    for (const q of [z0, z1]) {
      out.push(cap(own, `레일 기둥 ${x}`, [x, q], [x, q], 3.2, 6.6, lvlY(0)));
      out.push(cap(own, `레일 벽 ${x}`, [x, q], [x, q], 3.2, lvlY(1), lvlY(1) + 11));
    }
    out.push(cap(own, `레일 덮개 ${x}`, [x, z0], [x, zEnd], 4, lvlY(1) + 5, lvlY(1) + 6.6));
  }
  for (const m of motorsOf(spec)) {
    const S = spec.ground[m.s];
    out.push(cap(m.body, '모터 몸통', S, motorPt(S, m.dir, 20, 0), 10, 10, 43));
    for (const [d, e] of MOTOR_POSTS) { const p = motorPt(S, m.dir, d, e); out.push(cap(m.body, '모터 기둥', p, p, 3.2, 6.6, 40)); }
  }
  out.push(...(spec.extraStatics || []).map((e) => cap(e.own, e.name, e.a, e.b, e.r, e.y0, e.y1)));
  return out;
}

// 검사할 모터 각 목록: 따로 도는 모터는 모든 짝, spec.sync면 늘 같은 각
export function* poses(spec, step) {
  const n = motorsOf(spec).length, free = spec.sync ? 1 : n, a = Array(free).fill(0);
  for (;;) {
    yield spec.sync ? Array(n).fill(a[0]) : [...a];
    let i = free - 1;
    while (i >= 0 && (a[i] += step) >= 360) a[i--] = 0;
    if (i < 0) return;
  }
}

function segDist(a, b, c, d) {
  const pd = (p, u, v) => { const w = sub(v, u), L = w[0] ** 2 + w[1] ** 2; const t = L ? Math.max(0, Math.min(1, ((p[0] - u[0]) * w[0] + (p[1] - u[1]) * w[1]) / L)) : 0; return Math.hypot(p[0] - u[0] - w[0] * t, p[1] - u[1] - w[1] * t); };
  const o = (p, q, r) => (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]);
  if (o(a, b, c) * o(a, b, d) < 0 && o(c, d, a) * o(c, d, b) < 0) return 0;
  return Math.min(pd(a, c, d), pd(b, c, d), pd(c, a, b), pd(d, a, b));
}
const shares = (p, q) => p.own.some((o) => q.own.includes(o));

// 두 부품 사이 틈 (음수 = 겹침). 높이가 안 겹치면 Infinity
export function gap(p, q) {
  if (Math.min(p.y1, q.y1) - Math.max(p.y0, q.y0) < 0.05 || shares(p, q)) return Infinity;
  return segDist(p.a, p.b, q.a, q.b) - p.r - q.r;
}

// 세 연결에 매달린 막대가 얼마나 잘 잡혀 있는지: 두 연결의 힘 줄이 만나는 점에서 셋째 연결의 힘이 얼마나 비켜 가는지를 각으로 (0° = 흔들려 버림)
export function bodyAngle({ links, pts: holes }, pts) {
  const Lc = Math.max(...Object.values(holes)) / 2;
  const w = links.map(([p, o]) => { const d = sub(pts[p], pts[o]), n = Math.hypot(...d), u = [d[0] / n, d[1] / n], r = sub(pts[p], pts[links[1][0]]); return [u[0], u[1], (r[0] * u[1] - r[1] * u[0]) / Lc]; });
  const D = w[0][0] * (w[1][1] * w[2][2] - w[1][2] * w[2][1]) - w[0][1] * (w[1][0] * w[2][2] - w[1][2] * w[2][0]) + w[0][2] * (w[1][0] * w[2][1] - w[1][1] * w[2][0]);
  return Math.asin(Math.min(1, Math.abs(D))) / DEG;
}

// 한 바퀴 검사 → { ok, errors, minGap, minGapAt, minAngle, ... }
export function check(spec, step = 3) {
  const errors = [], hit = new Map();
  let minGap = Infinity, minGapAt = '', minAngle = 90, minAngleAt = '';
  // 구멍 · 연결 규칙
  const barById = Object.fromEntries(spec.bars.map((b) => [b.id, b]));
  const p0 = solve(spec, 0);
  if (!p0) return { ok: false, errors: ['0°에서 조립 불가'], minGap: -1, minAngle: 0 };
  const holeOk = (id, p) => {
    const b = barById[id];
    if (b) { const [s] = barEnds(b, p0), d = dist(s, p0[p]); return BARS[b.part].some((h) => Math.abs(h - d) < 0.01) && Math.abs(dist(p0[p], barEnds(b, p0)[1]) + d - barLen(b.part)) < 0.01; }
    const s = (spec.supports || []).find((x) => x.id === id);
    if (s) return BARS[s.part].some((h) => dist([s.at[0] + s.dir[0] * h, s.at[1] + s.dir[1] * h], p0[p]) < 0.01);
    return false;
  };
  for (const h of spec.hooks) {
    if (h.join.length !== 2) errors.push(`후크 ${h.p}: 2장만 가능`);
    for (const id of h.join) if (!holeOk(id, h.p)) errors.push(`후크 ${h.p}: ${id}에 구멍 없음`);
    const lv = h.join.map((id) => barById[id]?.lvl ?? 0);
    if (Math.abs(lv[0] - lv[1]) !== 1 || Math.max(...lv) !== h.lvl) errors.push(`후크 ${h.p}: 두 장이 맞닿은 층이 아님 (${lv})`);
  }
  for (const m of motorsOf(spec)) {
    for (const [d, e] of MOTOR_POSTS) if (!onBench(spec, motorPt(p0[m.s], m.dir, d, e))) errors.push(`${m.body} 기둥: 바닥판에 구멍 없음`);
    const on = spec.bars.filter((b) => pinOf(b).includes(m.c));
    for (const b of on) if (!holeOk(b.id, m.c)) errors.push(`핀: ${b.id}에 구멍 없음`);
    if (!on.length || on.some((b, i) => !on.find((x) => x.lvl === pinLvl(m) + i))) errors.push(`핀 ${m.c}: 걸린 막대의 층이 맞지 않음`);
  }
  for (const s of spec.supports || []) for (const d of s.posts) {
    const q = [s.at[0] + s.dir[0] * d, s.at[1] + s.dir[1] * d];
    if (!onBench(spec, q)) errors.push(`기둥 ${s.id}: 바닥판에 구멍 없음 ${q}`);
    if (!BARS[s.part].includes(d)) errors.push(`기둥 ${s.id}: 받침에 구멍 없음 ${d}`);
  }
  if (spec.rail) for (const x of spec.rail.gates) for (const q of [-7.5, 7.5]) if (!onBench(spec, [x, spec.rail.z + q])) errors.push(`레일 ${x}: 바닥판에 구멍 없음`);
  for (const l of spec.limits || []) l.range = null;
  const st = staticBodies(spec);
  for (let i = 0; i < st.length; i++) for (let j = i + 1; j < st.length; j++) if (gap(st[i], st[j]) < -0.05) errors.push(`고정 부품 겹침: ${st[i].name} ↔ ${st[j].name}`);
  const angle = (pts, a, p, b, name, at) => {
    const u = sub(pts[a], pts[p]), v = sub(pts[b], pts[p]);
    let x = Math.abs(Math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])) / DEG;
    if (x > 90) x = 180 - x;
    if (x < minAngle) { minAngle = x; minAngleAt = `${name} @${at}`; }
  };
  for (const degs of poses(spec, step)) {
    const pts = solve(spec, degs), at = `${(spec.sync ? degs.slice(0, 1) : degs).join('° · ')}°`;
    if (!pts) { errors.push(`${at}에서 조립 불가`); break; }
    const mv = movingBodies(spec, pts);
    for (let i = 0; i < mv.length; i++) for (const q of [...mv.slice(i + 1), ...st]) {
      const g = gap(mv[i], q);
      if (g < minGap) { minGap = g; minGapAt = `${mv[i].name} ↔ ${q.name} @${at}`; }
      if (g < 0.3) { const k = `${mv[i].name} ↔ ${q.name}`; if (!hit.has(k) || hit.get(k)[0] > g) hit.set(k, [g, at]); }
    }
    // 힘 전달 각도: 두 막대가 만나는 각 (90°가 가장 좋고, 0°에 가까우면 걸린다)
    for (const j of spec.joints) {
      if (j.meet && !j.dead) angle(pts, j.meet[0], j.p, j.meet[2], j.p, at);
      if (j.body) minAngle = Math.min(minAngle, bodyAngle(j.body, pts));
    }
    // 두 막대 사이 각의 범위 (집게가 겹치거나 손가락이 꺾이지 않게)
    for (const l of spec.limits || []) {
      const u = sub(pts[l.of[1]], pts[l.of[0]]), v = sub(pts[l.of[3]], pts[l.of[2]]);
      const x = Math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1]) / DEG;
      l.range = l.range ? [Math.min(l.range[0], x), Math.max(l.range[1], x)] : [x, x];
    }
  }
  for (const l of spec.limits || []) if (l.range[0] < l.min || l.range[1] > l.max) errors.push(`${l.name} 범위 벗어남 ${l.range.map((x) => x.toFixed(0))}`);
  for (const [k, [g, deg]] of hit) errors.push(`부딪힘 ${k} (${g.toFixed(1)} mm, ${deg})`);
  if (minAngle < 30) errors.push(`힘 전달 각도 부족 ${minAngle.toFixed(0)}° (${minAngleAt})`);
  return { ok: !errors.length, errors, minGap, minGapAt, minAngle, minAngleAt };
}

// 받침 자동 찾기: 점 names를 모두 구멍으로 지나고, 기둥 2개가 바닥판 구멍에 서고, 한 바퀴 내내 안 부딪히는 막대
export function findSupport(spec, names, id, step = 6) {
  const P = names.map((n) => spec.ground[n]), best = [];
  const frames = [];
  for (const degs of poses(spec, step)) { const p = solve(spec, degs); if (!p) return null; frames.push(movingBodies(spec, p)); }
  const others = staticBodies(spec);
  for (const part of Object.keys(BARS)) for (const dir of [[1, 0], [-1, 0], [0, 1], [0, -1]]) for (const h0 of BARS[part]) {
    const at = [P[0][0] - dir[0] * h0, P[0][1] - dir[1] * h0];
    const hs = BARS[part], pos = (d) => [at[0] + dir[0] * d, at[1] + dir[1] * d];
    if (!P.every((q) => hs.some((h) => dist(pos(h), q) < 0.01))) continue;
    for (const d1 of hs) for (const d2 of hs) {
      if (d2 - d1 < 10 || !baseHole(pos(d1)) || !baseHole(pos(d2))) continue;
      if (P.some((q) => dist(pos(d1), q) < 9 || dist(pos(d2), q) < 9)) continue;
      const s = { id, part, at, dir, posts: [d1, d2] };
      const bodies = staticBodies({ ...spec, supports: [s] }).filter((b) => b.own[0] === id);
      let g = Infinity;
      for (const b of bodies) { for (const o of others) g = Math.min(g, gap(b, o)); for (const f of frames) { for (const m of f) { g = Math.min(g, gap(b, m)); } if (g < 0.5) break; } if (g < 0.5) break; }
      if (g < 0.5) continue;
      const reach = Math.max(...P.map((q) => Math.min(dist(pos(d1), q), dist(pos(d2), q))));
      best.push({ s, score: reach + barLen(part) * 0.3 - (d2 - d1) * 0.2 - Math.min(g, 3) });
    }
  }
  best.sort((a, b) => a.score - b.score);
  return best[0]?.s || null;
}

// ── 묶음: 검사를 마친 작은 메커니즘(단위)을 돌리고 뒤집고 옮겨 하나로 합친다 ──
// units: [{ of: spec, turn: 0~3 (90°씩), flip: 좌우 뒤집기, at: [dx, dz], roles?, phase? }]
// 단위 i의 점 · 막대 이름 뒤에는 `#i`가 붙는다. 모터는 단위 순서대로 이어진다.
export function compose({ units, benches, ...rest }) {
  const out = { ...rest, benches, ground: {}, motors: [], joints: [], bars: [], hooks: [], supports: [], roles: {}, units };
  units.forEach(({ of, turn = 0, flip = false, at, roles }, i) => {
    const n = (k) => `${k}#${i + 1}`;
    const rot = ([x, z]) => { let p = [flip ? -x : x, z]; for (let k = 0; k < turn; k++) p = [-p[1], p[0]]; return p.map((v) => v + 0); };
    const put = (p) => { const q = rot(p); return [q[0] + at[0], q[1] + at[1]]; };
    const sg = flip ? -1 : 1;
    for (const [k, p] of Object.entries(of.ground)) out.ground[n(k)] = put(p);
    for (const m of motorsOf(of)) out.motors.push({ s: n(m.s), c: n(m.c), dir: rot(m.dir), tall: m.tall, turn, flip });
    for (const j of of.joints) {
      if (j.meet) { const [a, ra, b, rb, s] = j.meet; out.joints.push({ ...j, p: n(j.p), meet: [n(a), ra, n(b), rb, s * sg] }); }
      else if (j.on) out.joints.push({ p: n(j.p), on: [n(j.on[0]), n(j.on[1]), j.on[2]] });
      else if (j.add) { const d = rot([j.add[1], j.add[2]]); out.joints.push({ p: n(j.p), add: [n(j.add[0]), ...d] }); }
      else throw new Error('묶음에 쓸 수 없는 연결');
    }
    for (const b of of.bars) out.bars.push({ ...b, id: n(b.id), a: n(b.a), b: n(b.b), pin: b.pin && pinOf(b).map(n) });
    for (const h of of.hooks) out.hooks.push({ ...h, p: n(h.p), join: h.join.map(n) });
    for (const s of of.supports || []) out.supports.push({ ...s, id: n(s.id), at: put(s.at), dir: rot(s.dir) });
    for (const [k, v] of Object.entries(roles || of.roles || {})) out.roles[n(k)] = v;
  });
  return out;
}
export const unitSpec = (u, benches) => compose({ units: [u], benches });

// 뒤집고 돌리기 전 기준의 모터 각 → 실제 각
export const realAngles = (spec, list) => motorsOf(spec).map((m, i) => (m.flip ? 180 - list[i] : list[i]) + 90 * (m.turn || 0));

// 단위가 움직이며 지나가는 자리 전부를 2.5 mm 칸 × 높이 층으로 칠한다. 두 단위의 칸이 하나도 안 겹치면 모터가 어떤 각도로 돌아도 서로 안 부딪힌다.
const CELL = 2.5, HALF = CELL * Math.SQRT1_2;
const SLICES = [6.6, 40, 43, 49.1, 51.6, 53.2, 54.8, 56.6, 58.2, 59.8, 61.4, 63, 64.6, 66.2, 80];
export function footprint(spec, step = 6) {
  const map = new Map();
  const paint = (c) => {
    let bits = 0;
    for (let i = 0; i + 1 < SLICES.length; i++) if (Math.min(c.y1, SLICES[i + 1]) - Math.max(c.y0, SLICES[i]) > 0.05) bits |= 1 << i;
    const R0 = c.r + HALF, lo = (k) => Math.floor((Math.min(c.a[k], c.b[k]) - R0) / CELL), hi = (k) => Math.ceil((Math.max(c.a[k], c.b[k]) + R0) / CELL);
    for (let i = lo(0); i <= hi(0); i++) for (let j = lo(1); j <= hi(1); j++) {
      const p = [(i + 0.5) * CELL, (j + 0.5) * CELL];
      if (segDist(p, p, c.a, c.b) <= R0) { const k = `${i},${j}`; map.set(k, (map.get(k) || 0) | bits); }
    }
  };
  staticBodies(spec).forEach(paint);
  for (const degs of poses(spec, step)) movingBodies(spec, solve(spec, degs)).forEach(paint);
  return map;
}
export function footprintsClash(A, B) {
  const [s, l] = A.size < B.size ? [A, B] : [B, A];
  for (const [k, b] of s) if ((l.get(k) || 0) & b) return k;
  return null;
}

// 묶음 검사: 단위마다 check, 단위끼리는 footprint가 안 겹치는지
export function checkAny(spec, step) {
  if (!spec.units) return check(spec, step ?? [1, 1, 5, 20][motorsOf(spec).length]);
  const rs = spec.units.map((u) => { const one = unitSpec(u, spec.benches); return { one, r: check(one, step ?? (motorsOf(one).length > 1 ? 5 : 1)) }; });
  const errors = rs.flatMap(({ r }, i) => r.errors.map((e) => `[${i + 1}] ${e}`));
  const maps = rs.map(({ one }) => footprint(one, 5));
  maps.forEach((A, i) => maps.slice(0, i).forEach((B, j) => { const k = footprintsClash(A, B); if (k) errors.push(`단위 ${j + 1} ↔ ${i + 1} 자리 겹침 (칸 ${k})`); }));
  const tight = rs.reduce((a, b) => (b.r.minGap < a.r.minGap ? b : a)).r, angle = rs.reduce((a, b) => (b.r.minAngle < a.r.minAngle ? b : a)).r;
  return { ok: !errors.length, errors, minGap: tight.minGap, minGapAt: tight.minGapAt, minAngle: angle.minAngle, minAngleAt: angle.minAngleAt };
}
