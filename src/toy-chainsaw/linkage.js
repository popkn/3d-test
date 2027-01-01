// 장난감 전기톱의 움직임 (순수 계산). 자리 [x 앞, y 위] mm. 원점 = 뒤 톱니 휠의 축(틀이 가운데일 때)
// 묶음의 각 a(도)는 오른쪽(+z)에서 보아 시계 반대 방향이 +. 도면 생성기(tools/toy_chainsaw_blueprint.py)와 assemble.js가 같이 쓴다
const D = Math.PI / 180;
export const LIFT = 80;                                             // 세계 좌표의 높이 = y + LIFT (가장 낮은 곳이 0 가까이)
export const CHAIN = { n: 59, r: 31.5, front: 200, z: 49.8 };       // 마디 수, 마디가 도는 반지름(모델), 앞 휠 축의 x, 사슬 가운데의 z
export const FRAME = { link: 30, low: -5, rear: -55, front: 35, min: -5, max: 5 };   // 평행 링크 틀: 링크 길이, 아래 축의 y와 x 둘, 앞뒤로 움직이는 끝
export const PULL = { x: -90, y: 30, arm: 20, peg: -45, pegY: 25 };                 // 당김 서보의 축, 팔, 틀에 달린 걸이

/** 틀이 앞으로 s: 링크 각과 내려간 높이 */
export function frame(s) {
  const a = Math.asin(s / FRAME.link);
  return { s, drop: FRAME.link * (1 - Math.cos(a)), link: -a / D };
}

/** 사슬 한 바퀴 (뒤 축 [x0, y0], 앞 축 [200, 0]) */
export const chainLength = (s, drop) => 2 * Math.hypot(CHAIN.front - s, drop) + 2 * Math.PI * CHAIN.r;
/** 경로 위 거리 d: 도는 축 [x, y], 바깥쪽 n, 가는 쪽 t. d = 0은 뒤 휠의 꼭대기, 윗줄이 앞으로 간다 */
export function chainFrame(d, s, drop) {
  const R = CHAIN.r, L = Math.hypot(CHAIN.front - s, drop), b = Math.atan2(drop, CHAIN.front - s), all = 2 * L + 2 * Math.PI * R;
  d = ((d % all) + all) % all;
  let u, v, th;                          // 뒤 축에서 앞 축으로 u, 수직 v, 바깥쪽의 각
  if (d < L) { u = d; th = 90; } else if (d < L + Math.PI * R) { u = L; th = 90 - (d - L) / R / D; } else if (d < 2 * L + Math.PI * R) { u = 2 * L + Math.PI * R - d; th = -90; } else { u = 0; th = -90 - (d - 2 * L - Math.PI * R) / R / D; }
  const g = th * D + b;
  return { c: [s + u * Math.cos(b), -drop + u * Math.sin(b)], n: [Math.cos(g), Math.sin(g)], t: [Math.sin(g), -Math.cos(g)] };
}

export const ENGINE = { pin: 10, rod: 40, arm: 45, x: -45, y: 45 };       // 피스톤: 크랭크 핀의 반지름, 막대, 흔들 팔, 팔의 축(위아래로 마주 봄)
export const LEVER = { x: 115, y: 45, run: 4, stop: -0.5, tail: 25, tailY: 10, post: [125, -5] };      // 멈춤 지레: 축, 들린 각(돌기)과 누른 각(멈춤), 고무줄 걸이 둘(앞뒤로 25), 멈춤 고무줄의 고정 기둥
export const HOLD = { x: 90, y: 0, arm: 20 };                              // 멈춤을 풀어 주는 서보
export const GRIP = { x: 45, y: 84.6, press: -1.6 };                         // 앞 손잡이 누름 띠의 축
/** 뒤 손잡이: 위쪽 팔은 등뼈의 T에서 막대까지 55, 막대에 직각. 기울기는 아래쪽 팔의 길이가 꼭 110이 되게 정해진다 */
export const HANDLE = (() => {
  const T = [-135, 35], B = [-135, -35], at = (t) => { const c = Math.cos(t * D), n = Math.sin(t * D); return { top: [T[0] - 55 * c, T[1] + 55 * n], low: [T[0] - 60 * c - 130 * n, T[1] + 60 * n - 130 * c] }; };
  let lo = 15, hi = 30;
  for (let i = 0; i < 60; i++) { const m = (lo + hi) / 2, e = at(m).low; if (Math.hypot(e[0] - B[0], e[1] - B[1]) < 110) lo = m; else hi = m; }
  const e = at(lo);
  return { tilt: lo, T, B, ...e, trig: [e.top[0] + 25 * Math.cos(lo * D), e.top[1] - 25 * Math.sin(lo * D)], pull: -9 };
})();

/** 핀 P에서 길이 rod, 축 O에서 길이 arm인 점 (side: 핀에서 축을 볼 때의 어느 쪽) */
function meet(P, rod, O, arm, side) {
  const dx = O[0] - P[0], dy = O[1] - P[1], d = Math.hypot(dx, dy), x = (d * d + rod * rod - arm * arm) / (2 * d), h = Math.sqrt(Math.max(0, rod * rod - x * x));
  return [P[0] + (x * dx - side * h * dy) / d, P[1] + (x * dy + side * h * dx) / d];
}
const ang = (p, q) => Math.atan2(q[1] - p[1], q[0] - p[0]) / D;

/** 돌기: 사슬이 팽팽하고, 멈춤 지레가 들리고, 두 손잡이의 누름 띠와 방아쇠가 눌림 */
export const RUN = { slide: 0, pull: 180, run: 0, lever: LEVER.run, hold: 270, grip: GRIP.press, trig: HANDLE.pull };
/** 멈춤: 손을 놓음 */
export const STOP = { ...RUN, lever: LEVER.stop, hold: 90, grip: 0, trig: 0 };
export const REST = RUN;
/** 묶음마다 축의 자리 p와 각 a. slide = 틀이 앞으로 간 거리, pull · hold = 두 서보의 팔, run = 사슬이 간 거리, lever · grip · trig = 세 지레의 각 */
export function poses({ slide, pull, run, lever, hold, grip, trig } = REST) {
  const f = frame(slide), w = -run / CHAIN.r / D, c = [f.s, -f.drop];
  const P = [c[0] + ENGINE.pin * Math.cos(w * D), c[1] + ENGINE.pin * Math.sin(w * D)], out = {};
  for (const [k, s] of [['U', 1], ['D', -1]]) {
    const O = [ENGINE.x, s * ENGINE.y], W = meet(P, ENGINE.rod, O, ENGINE.arm, -s);
    out['rod' + k] = { p: P, a: ang(P, W) }; out['arm' + k] = { p: O, a: ang(O, W) };
  }
  return {
    frame: { p: c, a: 0 },
    linkR: { p: [FRAME.rear, FRAME.low], a: f.link },
    linkF: { p: [FRAME.front, FRAME.low], a: f.link },
    wheelR: { p: c, a: w },
    wheelF: { p: [CHAIN.front, 0], a: w },
    pull: { p: [PULL.x, PULL.y], a: pull },
    ...out,
    lever: { p: [LEVER.x, LEVER.y], a: lever },
    hold: { p: [HOLD.x, HOLD.y], a: hold },
    grip: { p: [GRIP.x, GRIP.y], a: grip },
    trig: { p: HANDLE.trig, a: -HANDLE.tilt + trig },
  };
}
