// 답을 듣고 짐작을 고쳐 가는 프로그램과 종이비행기의 비행. 1단계의 calc/발사배우기.c를 그대로 옮긴 것이라 셈도 정수로 한다
// 칸 16개마다 "여기가 답일 것 같은 정도"를 들고 있어서, 한 번 틀린 답이 들어와도 다시 돌아온다

export const CELLS = 16;
const DEG = Math.PI / 180;

export const fresh = () => Array(CELLS).fill(8);

/** 양쪽 무게가 같아지는 칸 */
export function pick(w) {
  const half = Math.floor((w.reduce((a, b) => a + b, 0) + 1) / 2);
  let sum = 0;
  for (let i = 0; i < CELLS; i++) {
    sum += w[i];
    if (sum >= half) return i;
  }
  return CELLS - 1;
}

/** at 칸으로 쏘고 들은 답 a: -1 모자람, 0 맞음, 1 넘침. 새 무게를 돌려준다 */
export function hear(w, at, a) {
  const t = w.map((x, i) => {
    const d = Math.abs(i - at);
    if (a === 0) return x * (d <= 1 ? 8 : d === 2 ? 4 : 1);
    if (d === 0) return x * 3;
    return x * ((a < 0) === (i > at) ? 8 : 2);
  });
  const most = Math.max(1, ...t);
  return t.map((x) => Math.max(1, Math.floor((x * 200) / most)));
}

// 힘 16단계에서 비행기가 나가는 빠르기 (m/s). 2단계 치수로 계산한 calc/speed_2단계.h
export const SPEED = [4.733, 4.954, 5.174, 5.394, 5.614, 5.831, 6.045, 6.256, 6.463, 6.668, 6.870, 7.070, 7.267, 7.462, 7.655, 7.846];
const MASS = 0.0027, WING = 0.0105, AIR = (0.6 * WING) / MASS;      // A5 종이비행기 (kg, m²)
export const TABLE = 0.9;                                            // 로봇을 올려놓은 책상의 높이 (m)
export const STEP = 0.004;                                           // 비행을 계산하는 시간 (초)
export const NEAR = 0.5;                                             // 과녁에서 이만큼 안이면 맞은 것 (m)

/** 비행: 빠르기 v, 위로 본 각 up (°), 날개가 뜨는 힘 cl, 공기가 막는 힘 cd → STEP마다의 [앞 x, 높이 y] (m). 바닥에 닿으면 끝 */
export function fly(v, up, cl, cd) {
  let x = 0, y = TABLE, vx = v * Math.cos(up * DEG), vy = v * Math.sin(up * DEG);
  const path = [[x, y]];
  while (y > 0 && path.length <= 3000) {
    const s = Math.hypot(vx, vy);
    const ax = (-cd * vx - cl * vy) * s * AIR, ay = -9.81 + (-cd * vy + cl * vx) * s * AIR;
    vx += ax * STEP;
    vy += ay * STEP;
    x += vx * STEP;
    y += vy * STEP;
    path.push([x, y]);
  }
  return path;
}

const rnd = Math.random;
const wobble = () => Math.sqrt(-2 * Math.log(1 - rnd())) * Math.cos(2 * Math.PI * rnd());      // 가운데가 많은 흔들림
const reach = (path) => path[path.length - 1][0];

/** 새 과녁: 비행기를 접은 모양(cl, cd, 휘는 각)과 과녁까지의 거리가 매번 다르다 */
export function newTarget() {
  const cl = 0.10 + 0.08 * rnd(), cd = 0.033 + 0.014 * rnd(), veer = (rnd() * 2 - 1) * 12;
  const lo = reach(fly(SPEED[2], 10, cl, cd)), hi = reach(fly(SPEED[13], 10, cl, cd));
  return { cl, cd, veer, goal: lo + (hi - lo) * rnd() };
}

/** 방향 칸 → 돌림판의 각 (°, + = 왼쪽) */
export const aimAngle = (g) => (g - 7.5) * 2.4;

/** 한 발: 힘 칸 p, 방향 칸 g → 비행 길, 돌림판에서 휘어진 각, 날아간 거리 land0, 떨어진 자리 [앞, 왼쪽] (m), 바른 답 [거리, 방향] */
export function shoot({ cl, cd, veer, goal }, p, g) {
  const v = SPEED[p] * (1 + 0.03 * wobble()), up = 10 + 1.5 * wobble();
  const path = fly(v, up, cl, cd), bend = veer + 2 * wobble(), x = reach(path), t = (aimAngle(g) + bend) * DEG;
  const land = [x * Math.cos(t), x * Math.sin(t)];
  const say = (e) => (Math.abs(e) < NEAR ? 0 : Math.sign(e));
  return { v, path, bend, land0: x, land, truth: [say(land[0] - goal), say(land[1])] };
}
