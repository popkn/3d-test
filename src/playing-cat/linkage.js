// 연주하는 고양이의 막대 계산. 도면 생성기(tools/playing_cat_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 옆에서 본 좌표 = [앞쪽 거리 f(= −z), 높이 y], 뒤에서 본 좌표 = [왼쪽 거리 w(= −x), 높이 y] (mm). 각은 가로축에서 위쪽으로 + (°)
const DEG = Math.PI / 180;
const at = ([x, y], a, u, v = 0) => { const c = Math.cos(a * DEG), s = Math.sin(a * DEG); return [x + c * u - s * v, y + s * u + c * v]; };
const ang = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG;
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
const norm = (a) => ((a + 180) % 360 + 360) % 360 - 180;
/** 두 원이 만나는 점. s = a → b를 볼 때 왼쪽(+1) · 오른쪽(−1) */
function meet(a, ra, b, rb, s) {
  const d = dist(a, b), k = (ra * ra - rb * rb + d * d) / (2 * d), h = Math.sqrt(Math.max(0, ra * ra - k * k));
  const ux = (b[0] - a[0]) / d, uy = (b[1] - a[1]) / d;
  return [a[0] + k * ux - s * h * uy, a[1] + k * uy + s * h * ux];
}

// ── 캠축과 받침 막대
export const CAM = { axis: [0, 70.6], r: 20.3, ecc: Math.hypot(10, 10), phase: [45, 135, 225] };   // phase = 0°일 때 원판 중심의 각 (뒤쪽에서 위로 +)
export const LEVER = { pivot: [55, 80.6], under: [14, 15.6, 14], rod: [30, 30, 30], rodUp: [19.6, 21.2, 19.6] };    // under = 축에서 밑면까지 (위로), rod = 미는 막대 구멍
/** i번 받침 막대가 뒤로 누운 각 (°, 뒤 끝이 위로 +). same = 실험: 원판 3장이 모두 1번과 같은 각 */
export function leverAngle(i, deg, same = false) {
  const p = (CAM.phase[same ? 0 : i] + deg) * DEG;
  const x = LEVER.pivot[0] - (CAM.axis[0] - CAM.ecc * Math.cos(p)), y = CAM.axis[1] + CAM.ecc * Math.sin(p) - LEVER.pivot[1];
  return Math.atan2(y, x) / DEG + Math.asin((CAM.r - LEVER.under[i]) / Math.hypot(x, y)) / DEG;
}
const rodHole = (i, l) => at(LEVER.pivot, 180 - l, LEVER.rod[i], -LEVER.rodUp[i]);

// ── 앞발: 받침 막대 → 미는 막대 → 윗팔 → 아랫팔 (버팀 막대가 아랫팔을 함께 굽힘)
export const PAW = { S: [15, 200.6], drive: 30, rod: 100, elbow: 70, G: [55, 190.6], K: [-20, 10], stay: 30, end: [85, -5.6] };
export function paw(l) {
  const q = rodHole(0, l), A = meet(PAW.S, PAW.drive, q, PAW.rod, 1), ua = ang(PAW.S, A), E = at(PAW.S, ua, PAW.elbow);
  const K = meet(E, Math.hypot(...PAW.K), PAW.G, PAW.stay, -1), fa = norm(ang(E, K) - ang([0, 0], PAW.K));
  return { q, A, E, K, ua, fa, rod: ang(q, A), stay: ang(PAW.G, K), end: at(E, fa, ...PAW.end) };
}

// ── 고개: 가운데 받침 막대 → 긴 막대 → 머리 바닥의 L자
export const NECK = { axis: [-5, 230.6], push: [40, 10], rod: 140 };
export function neck(l) {
  const q = rodHole(1, l), H = meet(NECK.axis, Math.hypot(...NECK.push), q, NECK.rod, 1);
  return { q, H, nod: norm(ang(NECK.axis, H) - ang([0, 0], NECK.push)), rod: ang(q, H) };
}

// ── 건반: 축에서 앞으로 뻗은 지렛대. 센서 단추가 받치고 있다가 앞발이 내려오면 눌림
export const KEY = { pivot: [75, 112.2], under: 0.6, top: 18.8, button: 10, stemTop: 112.3, press: 0.25 };
const keyRest = (push = 0, far = 0) => { const h = KEY.stemTop - push - KEY.pivot[1]; let a = 0; for (let i = 0; i < 20; i++) a = Math.asin((h * Math.cos(a) - KEY.under) / (KEY.button + far)) || 0; return a / DEG; };
export const KEY_UP = keyRest(), KEY_DOWN = keyRest(KEY.press);
/** 앞발 끝이 [f, y]에 있을 때 건반이 눌린 각 (안 닿으면 KEY_UP) */
const keyTouch = (e) => { const d = dist(e, KEY.pivot); return ang(KEY.pivot, e) - Math.asin(KEY.top / d) / DEG; };

/** 앞발 하나: 캠축 deg에서의 받침 막대 · 앞발 · 건반. 건반이 다 눌리면 앞발이 멈추고 받침 막대가 원판에서 잠깐 뜬다 */
export function play(i, deg, same = false, far = 0) {
  const up = keyRest(0, far), down = far ? up : KEY_DOWN;       // far = 실험: 센서가 멀면 앞발의 힘이 모자라 건반이 안 눌림
  let l = leverAngle(i, deg, same), p = paw(l), k = keyTouch(p.end), lifted = false;
  if (k < down) {
    let lo = l, hi = l + 30;
    for (let n = 0; n < 30; n++) { const m = (lo + hi) / 2; if (keyTouch(paw(m).end) < down) lo = m; else hi = m; }
    l = hi; p = paw(l); k = down; lifted = true;
  }
  return { ...p, lever: l, key: Math.min(up, k), lifted, pressed: !far && k <= KEY_DOWN + 0.2 };
}

// ── 뒷발: 크랭크 핀이 다리의 홈을 밀어 앞으로는 빠르게, 뒤로는 느리게 (motormech S1을 거꾸로 매닮)
export const FOOT = { S: [0, 107.2], P: [0, 152.2], r: 20, slot: 7.5, sole: [104, 105.6], toe: 39 };
export const PEDAL = { pivot: [105, 40.6], under: 4, rest: 146 };
export function foot(deg) {
  const crank = -90 - deg, C = at(FOOT.S, crank, FOOT.r);
  const leg = ang(FOOT.P, C) + Math.asin(FOOT.slot / dist(FOOT.P, C)) / DEG;
  // 페달: 발끝 위쪽 모서리가 밀어 올린다
  let pedal = PEDAL.rest;
  for (const u of FOOT.sole) { const t = at(FOOT.P, leg, u, FOOT.toe), a = (norm(ang(PEDAL.pivot, t)) + 360) % 360 + Math.asin(PEDAL.under / dist(PEDAL.pivot, t)) / DEG; if (t[0] < PEDAL.pivot[0]) pedal = Math.min(pedal, a); }
  return { crank, C, leg: norm(leg), pedal };
}

// ── 꼬리: 쉬었다가 북을 치는 막대 (motormech L1). 뒤에서 본 좌표 [왼쪽 w, 높이 y]
export const TAIL = { S: [90, 107.2], F: [-25, 132.2], P0: [45, 112.2], r: 20, half: 15 };
export const DRUM = { pivot: [-110, 112.2], top: 17.2, half: 44 };
export function tail(deg) {
  const crank = -deg, C = at(TAIL.S, crank, TAIL.r), Q = meet(C, 40, TAIL.P0, 30, -1), cp = ang(C, Q), P = at(C, cp, 70), E = meet(TAIL.F, 40, P, 60, -1), out = ang(E, TAIL.F);
  // 북: 꼬리 아래쪽 모서리가 안쪽 끝을 누른 만큼 기울어짐
  const low = (d) => { const q = at(DRUM.pivot, d, DRUM.half, DRUM.top), dx = q[0] - TAIL.F[0], dy = q[1] - TAIL.F[1]; return dx * Math.sin(out * DEG) - dy * Math.cos(out * DEG); };   // 꼬리 가운데 줄에서 위로 잰 거리
  let drum = 0;
  if (low(0) > -TAIL.half) { let a = 0, b = -30; for (let n = 0; n < 30; n++) { const m = (a + b) / 2; if (low(m) > -TAIL.half) a = m; else b = m; } drum = b; }
  return { crank, C, Q, P, E, cp, rk: ang(TAIL.P0, Q), ln: ang(P, E), out: norm(out), drum };
}

// ── 귀: 서보 팔의 양 끝이 두 귀의 레버를 서로 반대로 당긴다. 고개 0°일 때 뒤에서 본 좌표 [왼쪽 w, 높이 y], 머리와 함께 움직임
export const EAR = { servo: [0, 285.2], arm: 20, rest: 80, axis: [45, 320.2], lever: 40, rod: 40, max: 20 };
export function ears(d) {
  const a = 180 - EAR.rest - d, out = { horn: a };
  for (const [k, s] of [['R', -1], ['L', 1]]) {
    const tip = at(EAR.servo, a, s < 0 ? EAR.arm : -EAR.arm), F = [EAR.axis[0] * s, EAR.axis[1]], e = meet(F, EAR.lever, tip, EAR.rod, s);
    out[k] = { tip, F, end: e, ear: ang(e, F), rod: ang(tip, e) };
  }
  return out;
}

/** 모든 묶음의 자리: 이름 → [면('side' | 'back'), 축의 자리, 각] */
export function poses({ cam = 0, same = false, tail: td = 0, foot: fd = 0, ear = 0, sensor = 0 } = {}) {
  const P = { cam: ['side', CAM.axis, -cam] };
  for (const [i, s] of [[0, 'L'], [2, 'R']]) {
    const p = play(i, cam, same, sensor);
    P[`lever${s}`] = ['side', LEVER.pivot, 180 - p.lever];
    P[`rod${s}`] = ['side', p.q, p.rod]; P[`upper${s}`] = ['side', PAW.S, p.ua]; P[`fore${s}`] = ['side', p.E, p.fa]; P[`stay${s}`] = ['side', PAW.G, p.stay];
    P[`key${s}`] = ['side', KEY.pivot, p.key];
  }
  const l = leverAngle(1, cam, same), n = neck(l);
  P.leverM = ['side', LEVER.pivot, 180 - l]; P.neckRod = ['side', n.q, n.rod]; P.head = ['side', NECK.axis, n.nod];
  const f = foot(fd), t = tail(td);
  P.footCrank = ['side', FOOT.S, f.crank]; P.leg = ['side', FOOT.P, f.leg]; P.pedal = ['side', PEDAL.pivot, f.pedal];
  P.tailCrank = ['back', TAIL.S, t.crank]; P.tailRod = ['back', t.C, t.cp]; P.tailArm = ['back', TAIL.P0, t.rk]; P.tailLink = ['back', t.P, t.ln]; P.tail = ['back', TAIL.F, t.out]; P.drum = ['back', DRUM.pivot, t.drum];
  const e = ears(ear);       // 넷째 값 = 함께 움직이는 묶음 (고개 0°일 때의 자리로 적음)
  P.horn = ['back', EAR.servo, e.horn, 'head'];
  for (const k of ['L', 'R']) { P[`earRod${k}`] = ['back', e[k].tip, e[k].rod, 'head']; P[`ear${k}`] = ['back', e[k].F, e[k].ear, 'head']; }
  return P;
}
