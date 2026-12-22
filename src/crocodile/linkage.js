// 악어 로봇의 계산 (순수 함수 — three.js 없음, node에서도 import 할 수 있다)
// - 좌표: mm, X 오른쪽 +, Y 위 +, 앞 = −Z
// - 턱: 축 O(pivot)를 받침점으로 YZ 평면에서 돈다. 위턱 좌표 s = 축에서 앞, t = 팔에 직각 위.
//   θ = 0° 다묾, + = 벌림 (앞 끝이 올라감 = 세계 X축 +회전)
//     y = py + s·sinθ + t·cosθ,  z = pz − (s·cosθ − t·sinθ)
// - 꼬리: 위에서 본 XZ 평면. 각 + = 꼬리 끝이 +X로 (세계 Y축 +회전)
//   servo = 마디 1의 각, rel = 마디 1에 대한 마디 2의 각, total = servo + rel (꼬리 끝이 향하는 각)
//   엇갈린 막대(몸통 A → 마디 2 레버 L)의 길이가 늘 rod라서 rel이 정해진다
// - 혀: 경첩 축(세계 X와 나란) 둘레의 각, 0° = 수평, + = 혀끝(앞)이 올라감
// - 바퀴: 굴러간 거리(+ = 앞 −Z) → 세계 X축 회전각
// - 각은 모두 도(°). 치수는 TRACK.jaw / TRACK.tail / TRACK.tongue / TRACK.wheels 값으로 덮어쓴다

const DEG = Math.PI / 180;
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const wrap = (deg) => deg - 360 * Math.round(deg / 360);

export const JAW_DEFAULTS = {
  pivot: [0, 90, -40],   // 턱 축 (세계 좌표)
  restDeg: 0, minDeg: 0, maxDeg: 40,   // 0° 아래로는 닫지 않는다 (손가락 안전)
};

export const TAIL_DEFAULTS = {
  pivot: [0, 60],        // 꼬리 서보 축 (세로) [x, z]
  hinge: [-3.6, 105],    // 꼬리를 편 자세의 경첩 축 [x, p] — p = 서보 축에서 뒤(+Z)로 잰 거리
  lever: [15, 5],        // 레버의 후크 구멍 L [x, 경첩 축에서 뒤] — 꼬리를 편 자세
  anchor: [-15, 75],     // 막대 고정점 A [x, z] (몸통)
  rod: 100,
  restDeg: 0, minDeg: -20, maxDeg: 20,
  data2Deg: 0,           // 도면에 마디 2를 놓은 각 (rel). 도면의 막대는 A에서 그때의 L을 향한다
};

export const TONGUE_DEFAULTS = {
  pivot: [61.2, -100],   // 혀 경첩 축 [y, z]
  restDeg: 2,            // 누름 기둥이 버튼에 얹혀 쉬는 각
  pressDeg: 0,           // 버튼이 눌린 각
};

export const WHEEL_DEFAULTS = {
  wheels: { wheel_FL: [-84.5, 40, -60], wheel_RL: [-84.5, 40, 60], wheel_FR: [84.5, 40, -60], wheel_RR: [84.5, 40, 60] },
  wheelR: 40,
};

// ── 턱 ─────────────────────────────────────────────
export const clampJaw = (deg, jaw = JAW_DEFAULTS) => clamp(deg, jaw.minDeg, jaw.maxDeg);

// 위턱 좌표 (s, t) → 세계 [x, y, z] (x는 따로 정함)
export function jawPoint(s, t, deg, x = 0, jaw = JAW_DEFAULTS) {
  const [, py, pz] = jaw.pivot;
  const c = Math.cos(deg * DEG), n = Math.sin(deg * DEG);
  return [x, py + s * n + t * c, pz - (s * c - t * n)];
}

// ── 꼬리 ───────────────────────────────────────────
export const clampTail = (deg, tail = TAIL_DEFAULTS) => clamp(deg, tail.minDeg, tail.maxDeg);

// XZ 평면의 벡터 [x, z]를 세계 Y축으로 deg° 돌리기 (+ = 뒤(+Z)를 향한 벡터가 +X로)
export function rotXZ(deg, [x, z]) {
  const c = Math.cos(deg * DEG), s = Math.sin(deg * DEG);
  return [x * c + z * s, -x * s + z * c];
}

// [x, z] 방향의 각 (+Z = 0°, +X = 90°)
export const dirXZ = (from, to) => Math.atan2(to[0] - from[0], to[1] - from[1]) / DEG;

// 마디 각 servo · rel에서 경첩 축과 레버 구멍의 세계 [x, z]
export function tailPoints(servo, rel, tail = TAIL_DEFAULTS) {
  const [px, pz] = tail.pivot, [hx, hp] = tail.hinge;
  const h = rotXZ(servo, [hx - px, hp]);
  const hinge = [px + h[0], pz + h[1]];
  const l = rotXZ(servo + rel, [tail.lever[0] - hx, tail.lever[1]]);
  return { hinge, lever: [hinge[0] + l[0], hinge[1] + l[1]] };
}

// 막대 길이가 rod가 되는 rel. 두 해 가운데 곧은 꼬리(hint)에 가까운 쪽
export function solveTailRel(servo, tail = TAIL_DEFAULTS, hint = tail.rest2Deg ?? 0) {
  const { hinge } = tailPoints(servo, 0, tail);
  const lever = [tail.lever[0] - tail.hinge[0], tail.lever[1]];
  const d = Math.hypot(tail.anchor[0] - hinge[0], tail.anchor[1] - hinge[1]), l = Math.hypot(...lever);
  const k = (d * d + l * l - tail.rod * tail.rod) / (2 * d * l);
  if (Math.abs(k) > 1) throw new RangeError(`꼬리 막대가 닿지 않아요 (서보 ${servo}°, k = ${k.toFixed(4)})`);
  const base = dirXZ(hinge, tail.anchor) - dirXZ([0, 0], lever) - servo;
  const a = Math.acos(k) / DEG;
  const r1 = wrap(base + a), r2 = wrap(base - a);
  return Math.abs(wrap(r1 - hint)) <= Math.abs(wrap(r2 - hint)) ? r1 : r2;
}

// 서보 각 → 꼬리의 자세. rodDeg = 막대(A → L)의 방향
export function solveTail(servo, tail = TAIL_DEFAULTS) {
  const rel = solveTailRel(servo, tail);
  const { hinge, lever } = tailPoints(servo, rel, tail);
  return { servo, rel, total: servo + rel, hinge, lever, anchor: [...tail.anchor], rodDeg: dirXZ(tail.anchor, lever) };
}

// 도면 자세 (서보 restDeg, 마디 2 = data2Deg): 막대는 A에서 L을 곧게 향한다 (길이는 rod와 조금 다를 수 있음)
export function tailDataPose(tail = TAIL_DEFAULTS) {
  const rel = tail.data2Deg ?? 0;
  const { hinge, lever } = tailPoints(tail.restDeg, rel, tail);
  return { servo: tail.restDeg, rel, hinge, lever, rodDeg: dirXZ(tail.anchor, lever) };
}

// ── 혀 ─────────────────────────────────────────────
export const clampPress = (press) => clamp(press, 0, 1);

// 눌림 0(쉼) ~ 1(버튼 눌림) → 혀의 각
export function tongueAngle(press, tongue = TONGUE_DEFAULTS) {
  return tongue.restDeg + (tongue.pressDeg - tongue.restDeg) * clampPress(press);
}

// ── 바퀴 ───────────────────────────────────────────
// 굴러간 거리(mm, + = 앞 −Z) → 세계 X축 회전각(°)
export const wheelAngle = (dist, r = WHEEL_DEFAULTS.wheelR) => -dist / r / DEG;
