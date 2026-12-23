// 큐브 맞추는 로봇의 큐브 (규칙 10.9.6: 이 로봇의 큐브만 부품이 아닌데도 3D에 보인다).
// - 조립 데이터 · 부품표 · 부품 개수에는 들어가지 않는다
// - 조각 26개의 자리와 방향을 정수로 가지고 있어, 섞고 맞춘 색이 실제 큐브와 똑같다
// - 자리는 접시 좌표 [x, y, z] (mm, 원점 = 접시 바닥 가운데). 로봇의 동작을 차례(steps)로 적으면 run().at(t)가 그때의 로봇 값과 큐브 자세를 준다
import * as THREE from 'three';
import { CUBE, FLIP, PARK, PUSH, STROKE, TRAY, flip, folded, push } from './linkage.js';

const DEG = Math.PI / 180, H = CUBE / 2, CELL = CUBE / 3;
const mix = (a, b, u) => a + (b - a) * u;
const soft = (u) => { const v = Math.max(0, Math.min(1, u)); return v * v * (3 - 2 * v); };

// ── 조각의 상태. p = 자리 (−1 · 0 · 1), m = 방향 (3 × 3 정수, 줄 단위)
const mul = (a, b) => a.map((r) => [0, 1, 2].map((j) => r[0] * b[0][j] + r[1] * b[1][j] + r[2] * b[2][j]));
const app = (a, v) => a.map((r) => r[0] * v[0] + r[1] * v[1] + r[2] * v[2]);
const I = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
const quarter = (axis, n) => {        // 축의 + 방향으로 90° × n
  const Q = { y: [[0, 0, 1], [0, 1, 0], [-1, 0, 0]], z: [[0, -1, 0], [1, 0, 0], [0, 0, 1]] }[axis];
  let m = I; for (let i = 0; i < ((n % 4) + 4) % 4; i++) m = mul(Q, m); return m;
};
/** 다 맞춘 큐브 */
export function solved() {
  const s = [];
  for (const x of [-1, 0, 1]) for (const y of [-1, 0, 1]) for (const z of [-1, 0, 1]) if (x || y || z) s.push({ home: [x, y, z], p: [x, y, z], m: I });
  return s;
}
const apply = (s, m, pick = () => true) => s.map((c) => (pick(c) ? { ...c, p: app(m, c.p), m: mul(m, c.m) } : c));
/** 모든 면이 한 색인가 (큐브가 통째로 돌아가 있어도 됨. 가운데 조각은 제자리에서 돌아도 색이 같음) */
export const isSolved = (s) => s.every((c) => String(c.p) === String(app(s[0].m, c.home)) && (c.home.filter(Boolean).length === 1 || String(c.m) === String(s[0].m)));

// ── 면 이름: U 위 · D 아래 · F 앞(−z) · B 뒤 · L (+x) · R (−x, 선반 쪽). 처음 큐브를 올려놓은 방향 기준이고, 그 뒤로는 가운데 조각을 따라간다
const FACE = { U: [0, 1, 0], D: [0, -1, 0], F: [0, 0, -1], B: [0, 0, 1], L: [1, 0, 0], R: [-1, 0, 0] };
const at = (s, home) => s.find((c) => String(c.home) === String(home)).p;
/** 거꾸로 돌리는 차례: "R U2 F'" → "F U2 R'" */
export const invert = (moves) => moves.trim().split(/\s+/).reverse().map((m) => (m.endsWith('2') ? m : m.endsWith("'") ? m[0] : `${m}'`)).join(' ');
/** 섞는 차례를 뽑는다 */
export function scramble(n = 6, rnd = Math.random) {
  const o = [], names = Object.keys(FACE);
  while (o.length < n) { const f = names[Math.floor(rnd() * 6)], q = o[o.length - 1]; if (q && FACE[q[0]].every((v, i) => Math.abs(v) === Math.abs(FACE[f][i]))) continue; o.push(f + ['', "'", '2'][Math.floor(rnd() * 3)]); }
  return o.join(' ');
}

/** 면을 돌리는 차례를 로봇의 동작으로 바꾼다: 그 면이 바닥에 오게 넘기고(필요하면 접시를 먼저 돌림), 벽을 닫고, 접시를 돌린다 */
export function plan(moves, state = solved(), tray = 0) {
  const steps = []; let s = state, a = tray;
  for (const mv of moves.trim().split(/\s+/).filter(Boolean)) {
    const face = FACE[mv[0]], turns = mv.endsWith('2') ? [2, -2] : [mv.endsWith("'") ? -1 : 1];
    // 가장 빨리 되는 차례 찾기 (넘기기 3, 접시 90° 1 + 0.6씩)
    const start = { d: at(s, face), a, cost: 0, path: [] }, open = [start], seen = {};
    let best = null;
    while (open.length) {
      open.sort((p, q) => p.cost - q.cost); const n = open.shift(), k = `${n.d}|${n.a}`;
      if (seen[k]) continue; seen[k] = 1;
      const q = n.d[1] === -1 && turns.find((t) => Math.abs(n.a + t * 90) <= TRAY.max);
      if (q) { best = { ...n, q }; break; }
      open.push({ d: app(quarter('z', 1), n.d), a: n.a, cost: n.cost + 3, path: [...n.path, { k: 'flip' }] });
      for (const b of [-90, 0, 90]) if (b !== n.a) open.push({ d: app(quarter('y', (b - n.a) / 90), n.d), a: b, cost: n.cost + 1 + 0.6 * Math.abs(b - n.a) / 90, path: [...n.path, { k: 'tray', to: b }] });
    }
    const go = [...best.path, { k: 'wall', to: 1 }, { k: 'layer', to: best.a + best.q * 90 }, { k: 'wall', to: 0 }];
    for (const g of go) s = after(s, g, a, (v) => { a = v; });
    steps.push(...go);
  }
  return { steps, state: s, tray: a };
}
function after(s, g, a, set) {
  if (g.k === 'flip') return apply(s, quarter('z', 1));
  if (g.k === 'tray') { const r = apply(s, quarter('y', (g.to - a) / 90)); set(g.to); return r; }
  if (g.k === 'layer') { const r = apply(s, quarter('y', (g.to - a) / 90), (c) => c.p[1] === -1); set(g.to); return r; }
  return s;
}
/** 여섯 면의 색 읽기: 한 면을 접시 0 · 45 · 90 · 135°에서 한 번씩 훑는다. 넘기기 세 번으로 네 면, 접시를 돌려 나머지 두 면 */
export function reading() {
  const face = [{ k: 'tray', to: -45 }, { k: 'scan' }, { k: 'tray', to: 0 }, { k: 'scan' }, { k: 'tray', to: 45 }, { k: 'scan' }, { k: 'tray', to: 90 }, { k: 'scan' }, { k: 'tray', to: 0 }];
  const F = { k: 'flip' }, T = (to) => ({ k: 'tray', to });
  return [...face, F, ...face, F, ...face, F, ...face, T(90), F, T(0), ...face, F, F, ...face];
}

// ── 넘기기: 옆에서 본 큐브의 각 (팔의 각 → 기운 각). 앞 모서리는 바닥을 미끄러지고 앞면은 앞 테두리의 윗모서리에 기댄다
const lim = TRAY.gap, rim = TRAY.rim;
/** 기운 각 th → 앞 아래 모서리의 x. 앞면은 앞 테두리의 윗모서리에 기대고, FALL부터는 앞 위 모서리가 테두리 안으로 들어온다 */
const slide = (th) => Math.max(-H, -lim + Math.min(rim * Math.tan(th * DEG), CUBE * Math.sin(th * DEG)));
export const FALL = Math.acos(rim / CUBE) / DEG;                    // 여기서 앞 위 모서리가 테두리를 넘어 접시 안으로 떨어진다
export function tilt(arm) {
  const h = flip(arm).tip;
  const out = (th) => { const c = Math.cos(th * DEG), s = Math.sin(th * DEG); return (h[0] - slide(th) - CUBE * c) * c + (h[1] - CUBE * s) * s - FLIP.r; };
  if (h[0] < 0 && arm < 45) return 0;
  if (out(0) >= 0) return 0;
  for (let t = 0.25; t < 89; t += 0.25) if (out(t) >= 0) return t;
  return 90;
}
/** 다 넘어가기 시작하는 팔의 각 */
export const OVER = (() => { for (let a = 55; a <= FLIP.end; a += 0.1) if (tilt(a) >= FALL) return a; return FLIP.end; })();
/** 기운 각 th일 때 큐브 가운데의 자리 */
const tilted = (th) => { const c = Math.cos(th * DEG), s = Math.sin(th * DEG), x = slide(th); return [x + H * c - H * s, H * s + H * c]; };

// ── 밀어 넣기: 밀대가 닿는 곳(롤러와 앞판의 두 모서리) → 큐브의 자리와 기운 각 (앞으로 숙이면 −)
/** 큐브 뒷면을 미는 곳: [x, y, 반지름] */
function touch(t) {
  const { arm } = push(t), c = Math.cos(arm * DEG), s = Math.sin(arm * DEG), f = (u, v, r) => [PUSH.P[0] + u * c - v * s, PUSH.P[1] + u * s + v * c, r];
  return [f(PUSH.tip[0], -PUSH.tip[1], FLIP.r), f(PUSH.tip[0] + 4, -PUSH.tip[1] - 4, 0), f(PUSH.tip[0] - 14, -PUSH.tip[1] - 4, 0)];
}
const flat = (t) => Math.max(...touch(t).filter((q) => q[1] > PUSH.shelf).map((q) => q[0] + q[2])) + H;
/** 사람이 큐브를 올려놓는 자리 (밀대에서 0.5 앞) */
export const SHELF = { x: flat(STROKE.back) + 0.5, y: PUSH.shelf };
/** 큐브 뒤 모서리가 뒤 테두리를 넘어 접시 안으로 떨어지는 자리 (앞 아래 모서리의 x) */
const DROP = Math.sqrt(CUBE * CUBE - rim * rim) - lim;
function pushed(t) {
  const x = Math.max(SHELF.x, flat(t)), y0 = SHELF.y;
  if (x <= -lim) return { x, y: y0 + H, a: 0 };                                 // 무게 가운데가 테두리를 넘기 전까지는 수평
  // 앞이 접시 바닥으로 숙음: 밑면은 테두리 윗모서리에 기대고 앞 아래 모서리는 바닥에
  const pose = (xf) => { const a = Math.atan2(rim, xf + lim), c = Math.cos(a), s = Math.sin(a), B = [xf - CUBE * c, CUBE * s]; return { a, gap: Math.min(...touch(t).map((q) => (B[0] - q[0]) * c + (q[1] - B[1]) * -s * -1 - q[2])) }; };
  let lo = -10, hi = DROP;
  for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (pose(m).gap < 0) lo = m; else hi = m; }
  const k = soft((x + lim) / 6), a = pose(lo).a * k, F = [mix(x + H, lo, k), mix(y0, 0, k)];
  return { x: F[0] - H * Math.cos(a) + H * Math.sin(a), y: F[1] + H * Math.sin(a) + H * Math.cos(a), a: -a / DEG, drop: lo > DROP - 0.01 };
}

/** 접시가 큐브의 아래층을 밀기 시작할 때까지 헛도는 각 (틈 때문) */
export const PLAY = (() => { let d = 0; while (lim * Math.cos(d * DEG) - 19 * Math.sin(d * DEG) > H) d += 0.05; return d; })();

/** 동작의 차례를 시간으로: at(t), t = 0 ~ steps.length. 동작 하나가 1
 *  load 밀어 넣기 · flip 넘기기 · tray { to } 접시 돌리기 (벽 열림) · wall { to: 1 닫기 | 0 열기 } · layer { to } 아래층 돌리기 (벽 닫힘) · scan 한 번 훑기
 *  over = 더 돌리는 각 (실험). 0이면 아래층이 PLAY만큼 덜 돌아간다. hold = false면 벽을 안 닫아 큐브가 통째로 돈다 (실험) */
export function run(steps, { state = solved(), tray = 0, loaded = true, over = TRAY.over, hold = true } = {}) {
  const S = [{ s: state, tray, yaw: 0, loaded, wall: 0, scan: PARK.front, layer: 0 }];
  for (const g of steps) {
    const b = S[S.length - 1], n = { ...b };
    if (g.k === 'load') n.loaded = true;
    else if (g.k === 'flip') n.s = after(b.s, g);
    else if (g.k === 'wall') n.wall = hold ? g.to : 0;
    else if (g.k === 'scan') n.scan = b.scan === PARK.front ? PARK.back : PARK.front;
    else if (g.k === 'tray' || (g.k === 'layer' && !b.wall)) { n.tray = g.to; const y = b.yaw + g.to - b.tray, q = Math.round(y / 90); if (Math.abs(y - q * 90) < 1e-6) { n.s = apply(b.s, quarter('y', q)); n.yaw = 0; } else n.yaw = y; }
    else if (g.k === 'layer') { n.tray = g.to; n.s = after(b.s, g, b.tray, () => {}); n.layer = over >= PLAY ? 0 : -Math.sign(g.to - b.tray) * (PLAY - over); }
    S.push(n);
  }
  function at_(t) {
    const i = Math.min(steps.length - 1, Math.max(0, Math.floor(t))), g = steps[i], u = steps.length ? Math.min(1, t - i) : 0, b = S[Math.max(0, i)], e = S[Math.min(S.length - 1, i + 1)];
    if (!steps.length || u <= 0 || u >= 1) { const q = u >= 1 ? e : b; return { robot: robot(q), cube: rest(q) }; }
    const r = robot(b); let c = rest(b);
    if (g.k === 'load') {
      r.scan = mix(PARK.front, PARK.back, soft(u / 0.15)); if (u > 0.85) r.scan = mix(PARK.back, PARK.front + 360, soft((u - 0.85) / 0.15));
      const w = soft((u - 0.15) / 0.4), t1 = mix(STROKE.back, FRONT, w), v = (u - 0.55) / 0.3;
      r.push = v > 0 ? mix(FRONT, STROKE.back + (FRONT > STROKE.back ? 360 : -360), soft(v)) : t1;
      let p = pushed(v > 0 ? FRONT : t1);
      if (u > UDROP) {      // 뒤 모서리가 테두리를 넘은 뒤: 앞 아래 모서리를 축으로 내려앉고, 가운데로 놓인다
        const a = mix(Math.asin(rim / CUBE), 0, soft((u - UDROP) / 0.05)), m = soft((u - UDROP - 0.12) / 0.1);
        p = { x: mix(DROP - H * Math.cos(a) + H * Math.sin(a), 0, m), y: H * Math.sin(a) + H * Math.cos(a), a: -a / DEG };
        p.x = Math.max(p.x, H - lim, Math.min(lim - H, flat(v > 0 ? mix(FRONT, STROKE.back + (FRONT > STROKE.back ? 360 : -360), soft(v)) : t1)));      // 앞판이 아직 밀고 있으면 앞 테두리 쪽에 붙음
      }
      c = { ...c, x: p.x, y: p.y, a: p.a };
    } else if (g.k === 'flip') {
      const arm = u < 0.6 ? mix(FLIP.rest, FLIP.end, soft(u / 0.6)) : mix(FLIP.end, FLIP.rest, soft((u - 0.6) / 0.4)); r.flip = arm; r.fold = u < 0.6 ? 0 : folded(arm);
      const th = u < 0.6 && arm < OVER ? tilt(arm) : null, k = th === null ? 1 - (1 - Math.min(1, (u - TOVER) / 0.08)) ** 1.6 : 0, a = th === null ? Math.max(mix(FALL, 90, k), u < 0.6 ? tilt(arm) : 0) : th, q = tilted(a), k2 = soft((u - TOVER - 0.08) / 0.05);
      c = { ...c, x: mix(q[0], 0, k2), y: q[1], a };
      if (u >= TOVER + 0.13) c = rest(e);
    } else if (g.k === 'wall') { const w = mix(b.wall, e.wall, soft(u)); r.wall = w; if (b.layer) c.layer = b.layer; }
    else if (g.k === 'scan') r.scan = b.scan === PARK.front ? mix(PARK.front, PARK.back, soft(u)) : mix(PARK.back, PARK.front + 360, soft(u));
    else {
      const d = Math.sign(e.tray - b.tray), full = e.tray + d * over, hot = g.k === 'layer' && b.wall;
      r.tray = hot ? (u < 0.85 ? mix(b.tray, full, soft(u / 0.85)) : mix(full, e.tray, soft((u - 0.85) / 0.15))) : mix(b.tray, e.tray, soft(u));
      if (hot) { const far = u < 0.85 ? r.tray : full; c.layer = d * Math.max(0, Math.min(Math.abs(e.tray - b.tray), Math.abs(far - b.tray) - PLAY)); }
      else c.yaw = b.yaw + r.tray - b.tray;
    }
    return { robot: r, cube: c };
  }
  const robot = (q) => ({ tray: q.tray, wall: q.wall, scan: q.scan, flip: FLIP.rest, fold: 0, push: STROKE.back });
  // layer = 아래층만 더 돌아간 각
  const rest = (q) => ({ s: q.s, x: q.loaded ? 0 : SHELF.x, y: H + (q.loaded ? 0 : SHELF.y), a: 0, yaw: q.yaw, layer: q.layer });
  return { at: at_, length: steps.length, steps, states: S, end: S[S.length - 1] };
}
const FRONT = STROKE.front < STROKE.back ? STROKE.front + 360 : STROKE.front;      // 크랭크는 한쪽으로만 돈다
const TOVER = (() => { for (let u = 0; u < 0.6; u += 0.002) if (mix(FLIP.rest, FLIP.end, soft(u / 0.6)) >= OVER) return u; return 0.6; })();

const UDROP = (() => { for (let u = 0.15; u < 0.6; u += 0.001) if (pushed(mix(STROKE.back, FRONT, soft((u - 0.15) / 0.4))).drop) return u; return NaN; })();

// ── 그림: 조각마다 검은 몸과 색 스티커를 한 모양으로 (조각 26개 = 그리기 26번)
export const COLORS = { U: 0xf4f4f0, D: 0xf5cf1f, F: 0x1f9e4a, B: 0x1f5fd6, L: 0xf07a1a, R: 0xd3262b };
export function buildCube() {
  const group = new THREE.Group(), pieces = [], mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.42, metalness: 0 });
  const b = CELL / 2 - 0.12, r = 1.1, dark = new THREE.Color(0x17181b), col = new THREE.Color();
  for (const { home } of solved()) {
    const pos = [], nor = [], clr = [];
    const quad = (n, u, v, d, hu, hv, c) => {
      const P = [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]];
      for (const [i, j] of P) { pos.push(...n.map((q, k) => q * d + u[k] * hu * i + v[k] * hv * j)); nor.push(...n); clr.push(c.r, c.g, c.b); }
    };
    for (const [f, n] of Object.entries(FACE)) {
      const u = [n[1], n[2], n[0]], v = [n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]];
      quad(n, u, v, b, b - r, b - r, dark);
      if (n.some((q, k) => q && q === home[k])) quad(n, u, v, b + 0.12, b - 1.3, b - 1.3, col.set(COLORS[f]));
    }
    // 모서리 12개를 45°로 깎음
    for (const [i, j, k] of [[0, 1, 2], [1, 2, 0], [2, 0, 1]]) for (const p of [-1, 1]) for (const q of [-1, 1]) {
      const w = [0, 0, 0], n = [0, 0, 0], u = [0, 0, 0]; w[i] = 1; n[j] = p * Math.SQRT1_2; n[k] = q * Math.SQRT1_2; u[j] = p; u[k] = -q; const s = p * q > 0 ? -1 : 1;
      const A = (e, m) => { const o = [0, 0, 0]; o[i] = m * (b - r) * s; o[j] = p * (e ? b : b - r); o[k] = q * (e ? b - r : b); return o; };
      for (const [e, m] of [[0, -1], [1, -1], [1, 1], [0, -1], [1, 1], [0, 1]]) { pos.push(...A(e, m)); nor.push(...n); clr.push(dark.r, dark.g, dark.b); }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); geo.setAttribute('color', new THREE.Float32BufferAttribute(clr, 3));
    const m = new THREE.Mesh(geo, mat); m.castShadow = true; m.receiveShadow = true; group.add(m); pieces.push(m);
  }
  const M = new THREE.Matrix4(), L = new THREE.Matrix4();
  /** run().at(t).cube를 그린다 */
  group.userData.show = (c, lift) => {
    group.position.set(c.x, c.y + lift, 0); group.rotation.set(0, c.yaw * DEG, c.a * DEG, 'ZYX');
    c.s.forEach((q, i) => {
      M.set(q.m[0][0], q.m[0][1], q.m[0][2], q.p[0] * CELL, q.m[1][0], q.m[1][1], q.m[1][2], q.p[1] * CELL, q.m[2][0], q.m[2][1], q.m[2][2], q.p[2] * CELL, 0, 0, 0, 1);
      if (c.layer && q.p[1] === -1) M.premultiply(L.makeRotationY(c.layer * DEG));
      M.decompose(pieces[i].position, pieces[i].quaternion, pieces[i].scale);
    });
  };
  return group;
}

export const LOADED = UDROP;      // 큐브가 접시에 떨어지는 때 (load의 0 ~ 1). NaN이면 덜 밀린 것
