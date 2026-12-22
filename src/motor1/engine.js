// 모터 1개 메커니즘 — 기구학 계산 + 물리 검사 (three 없이 node에서도 돈다). 단위 mm, 평면 좌표 [x, z], 높이 y.
//
// 층 (모두 PCB 1.6 mm):  받침 막대 = 0층(윗면 58.2) · 1층 · 2층(크랭크 핀에 걸리는 층) · 3층, 받침 아래 = -1층
// 크랭크: 휠가이드 Ø30 위에 막대(53.2~54.8)를 볼트 2개 + 가운데 볼트로 붙이고, 끝(R=20)에 서포트 5 mm를 핀으로 세운다.
//   → 핀에 걸린 2층 프레임(59.8~)이 가운데 볼트 머리(~56.8) 위로 지나가므로 한 바퀴 내내 걸리지 않는다.
export const DEG = Math.PI / 180;
export const R = 20;
export const DISC = 53.2;
export const lvlY = (n) => 56.6 + 1.6 * n;   // n층 아랫면
export const PIN_LVL = 2;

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
export function solve(spec, deg) {
  const t = deg * DEG, r = spec.R || R;
  const pts = { ...spec.ground, C: [spec.ground.S[0] + r * Math.cos(t), spec.ground.S[1] + r * Math.sin(t)] };
  for (const j of spec.joints) {
    let q;
    if (j.meet) { const [a, ra, b, rb, s] = j.meet; q = meet(pts[a], ra, pts[b], rb, s); }
    else if (j.add) q = [pts[j.add[0]][0] + j.add[1], pts[j.add[0]][1] + j.add[2]];
    else if (j.on) q = along(pts[j.on[0]], pts[j.on[1]], j.on[2]);
    else { const [a, L, z, s] = j.slide; const dz = z - pts[a][1]; if (Math.abs(dz) > L) return null; q = [pts[a][0] + s * Math.sqrt(L * L - dz * dz), z]; }
    if (!q) return null;
    pts[j.p] = q;
  }
  return pts;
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
  const S = pts.S, r = spec.R || R, out = [];
  const dirPt = (d) => along(S, pts.C, d);
  out.push(cap('crank', '원판', S, S, 15, 49.1, DISC));
  out.push(cap('crank', '크랭크 막대', dirPt(-10), dirPt(r), 4, DISC, DISC + 1.6));
  out.push(cap('crank', '가운데 볼트', S, S, 3.7, DISC + 1.6, DISC + 3.6));
  for (const d of [-10, 10]) out.push(cap('crank', '크랭크 볼트', dirPt(d), dirPt(d), 3.2, DISC + 1.6, DISC + 3.2));
  out.push(cap('crank', '핀 아래 볼트', pts.C, pts.C, 3.2, DISC - 1.6, DISC));
  const onPin = spec.bars.filter((b) => b.pin);
  out.push(cap(['crank', ...onPin.map((b) => b.id)], '크랭크 핀', pts.C, pts.C, 3.2, DISC + 1.6, lvlY(PIN_LVL)));
  out.push(cap(['crank', ...onPin.map((b) => b.id)], '핀 너트', pts.C, pts.C, 3.2, lvlY(PIN_LVL + onPin.length), lvlY(PIN_LVL + onPin.length) + 6));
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
  const S = spec.ground.S;
  out.push(cap('motor', '모터 몸통', [S[0], S[1]], [S[0] + 20, S[1]], 10, 10, 43));
  for (const dx of [-15, 35]) for (const dz of [-5, 5]) { const p = [S[0] + dx, S[1] + dz]; out.push(cap('motor', '모터 기둥', p, p, 3.2, 6.6, 40)); }
  out.push(...(spec.extraStatics || []).map((e) => cap(e.own, e.name, e.a, e.b, e.r, e.y0, e.y1)));
  return out;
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
  for (const dx of [-15, 35]) for (const dz of [-5, 5]) if (!baseHole([p0.S[0] + dx, p0.S[1] + dz])) errors.push('모터 기둥: 바닥판에 구멍 없음');
  for (const b of spec.bars.filter((x) => x.pin)) if (!holeOk(b.id, 'C')) errors.push(`핀: ${b.id}에 구멍 없음`);
  for (const s of spec.supports || []) for (const d of s.posts) {
    const q = [s.at[0] + s.dir[0] * d, s.at[1] + s.dir[1] * d];
    if (!baseHole(q)) errors.push(`기둥 ${s.id}: 바닥판에 구멍 없음 ${q}`);
    if (!BARS[s.part].includes(d)) errors.push(`기둥 ${s.id}: 받침에 구멍 없음 ${d}`);
  }
  if (spec.rail) for (const x of spec.rail.gates) for (const q of [-7.5, 7.5]) if (!baseHole([x, spec.rail.z + q])) errors.push(`레일 ${x}: 바닥판에 구멍 없음`);
  const st = staticBodies(spec);
  for (let i = 0; i < st.length; i++) for (let j = i + 1; j < st.length; j++) if (gap(st[i], st[j]) < -0.05) errors.push(`고정 부품 겹침: ${st[i].name} ↔ ${st[j].name}`);
  for (let deg = 0; deg < 360; deg += step) {
    const pts = solve(spec, deg);
    if (!pts) { errors.push(`${deg}°에서 조립 불가`); break; }
    const mv = movingBodies(spec, pts);
    for (let i = 0; i < mv.length; i++) for (const q of [...mv.slice(i + 1), ...st]) {
      const g = gap(mv[i], q);
      if (g < minGap) { minGap = g; minGapAt = `${mv[i].name} ↔ ${q.name} @${deg}°`; }
      if (g < 0.3) { const k = `${mv[i].name} ↔ ${q.name}`; if (!hit.has(k) || hit.get(k)[0] > g) hit.set(k, [g, deg]); }
    }
    // 힘 전달 각도: 두 막대가 만나는 각 (90°가 가장 좋고, 0°에 가까우면 걸린다)
    for (const j of spec.joints) if (j.meet && !j.dead) {
      const u = sub(pts[j.meet[0]], pts[j.p]), v = sub(pts[j.meet[2]], pts[j.p]);
      let a = Math.abs(Math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])) / DEG;
      if (a > 90) a = 180 - a;
      if (a < minAngle) { minAngle = a; minAngleAt = `${j.p} @${deg}°`; }
    }
  }
  for (const [k, [g, deg]] of hit) errors.push(`부딪힘 ${k} (${g.toFixed(1)} mm, ${deg}°)`);
  if (minAngle < 30) errors.push(`힘 전달 각도 부족 ${minAngle.toFixed(0)}° (${minAngleAt})`);
  return { ok: !errors.length, errors, minGap, minGapAt, minAngle, minAngleAt };
}

// 받침 자동 찾기: 점 names를 모두 구멍으로 지나고, 기둥 2개가 바닥판 구멍에 서고, 한 바퀴 내내 안 부딪히는 막대
export function findSupport(spec, names, id, step = 6) {
  const P = names.map((n) => spec.ground[n]), best = [];
  const frames = [];
  for (let d = 0; d < 360; d += step) { const p = solve(spec, d); if (!p) return null; frames.push(movingBodies(spec, p)); }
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
