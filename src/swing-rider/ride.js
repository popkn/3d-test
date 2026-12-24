// 그네 타기: 움직임 계산과 세대를 이어 가며 배우기 (진화).
// 로봇이 그네 위에서 다리, 윗몸, 몸의 높이를 움직이면 무게가 옮겨 가 그네가 높아진다. 녹화한 값이 아니라 그때그때 계산한다
import { LIFT, lift } from './linkage.js';

const G = 9.81;
/** 한 번 계산하는 시간 (초) */
export const DT = 0.001;
/** 한 번 탈 때 흔드는 횟수, 처음에 어림한 반 번 시간 (초) */
export const HALVES = 24;
const FIRST_T = 0.48;
// 무게와 자리 (kg, m): 그네 [무게 × 거리, 무게 × 앞, 도는 관성], 앉은 몸, 다리, 윗몸 [무게, 제 축에서 무게중심까지, 그 각, 그네 축에서 제 축까지, 제 관성]
const SWING = { d: 0.07883, x: 0.00381, j: 0.02011 };
const SEAT = { m: 0.35374, d: 0.22478, x: -0.00836, i: 0.00078 };
const LEG = { m: 0.1641, r: 0.08251, f: 0.18877, d: 0.24885, i: 0.0001, max: 0.6 };
const BACK = { m: 0.1641, r: 0.08251, f: 0.18877, d: 0.19885, i: 0.0001, max: 0.5 };
const UP = 0.01961, UP_SPEED = 0.048;           // 몸이 올라가는 높이 (m)와 빠르기 (m/초)
const SERVO = { acc: 60, top: 4.5 };            // 서보가 빨라지는 정도 (rad/초²)와 가장 빠른 때 (rad/초)
const RUB = 0.006, DRAG = 0.0012;               // 그네 축의 마찰 (N·m, N·m·초)
const PRESS = { torque: 1.0, reach: 0.12 };     // 멈추개: 문지르는 힘 (N·m), 고무가 바닥 판에 닿는 각 (rad)

const near = (x, to, step) => (Math.abs(to - x) <= step ? to : x + Math.sign(to - x) * step);

/** 올라간 높이 (m) → setLift에 넣는 값 0 ~ 1 */
const STEPS = 50, LOW = lift(0).d[1];
const RISE = Array.from({ length: STEPS + 1 }, (_, n) => (lift(n / STEPS).d[1] - LOW) / 1000);
export function liftFor(u) {
  if (u <= 0) return 0;
  const x = (u / UP) * RISE[STEPS], n = RISE.findIndex((y) => y >= x);
  return n < 1 ? 1 : (n - 1 + (x - RISE[n - 1]) / (RISE[n] - RISE[n - 1])) / STEPS;
}

/** 그네와 로봇의 움직임. use = 쓰는 몸놀림 { leg, back, up } */
export class Swing {
  constructor(use = { leg: true, back: true, up: true }) {
    this.use = use;
    this.th = this.w = this.H = 0;              // 그네의 각 (rad, + 앞), 빠르기, 도는 힘의 양
    this.q1 = this.aim1 = use.leg ? -LEG.max : 0;
    this.q2 = this.aim2 = use.back ? -BACK.max : 0;
    this.v1 = this.v2 = 0;
    this.u = this.aimU = 0;                     // 몸이 올라간 높이
    this.brake = 0;                             // 멈추개 0 ~ 1
    this.ride = null;
  }
  /** 타기 시작: 유전자 네 개대로 몸을 움직인다. late = 때가 흔들리는 정도 (1/8 칸), limit = 닿으면 그만두는 각 (rad) */
  start(genes, limit, late = 0) {
    this.ride = { genes, limit, late, t: 0, half: FIRST_T, side: 1, n: 0, top: 0, last: 0, done: [0, 0, 0, 0], off: [0, 0, 0, 0], over: false };
  }
  /** 다음에 탈 준비: 다리와 윗몸을 뒤로 하고 몸을 내린다 */
  ready() {
    this.ride = null;
    this.aim1 = this.use.leg ? -LEG.max : 0;
    this.aim2 = this.use.back ? -BACK.max : 0;
    this.aimU = 0;
  }
  servo(q, v, aim) {
    const { acc, top } = SERVO, d = aim - q;
    const want = Math.sign(d) * Math.min(top, Math.sqrt(2 * acc * Math.abs(d)));
    if (Math.abs(d) < 0.002 && Math.abs(v) < acc * DT * 2) return [aim, 0];
    const now = v + Math.max(-acc, Math.min(acc, (want - v) / DT)) * DT;
    return [q + now * DT, now];
  }
  step() {
    const r = this.ride;
    if (r) {
      const f = (r.t / r.half) * 8, go = (k) => !r.done[k] && f >= r.genes[k] + r.off[k] && (r.done[k] = 1);
      if (go(0) && this.use.leg) this.aim1 = r.side * LEG.max;
      if (go(1) && this.use.back) this.aim2 = r.side * BACK.max;
      if (go(2) && this.use.up) this.aimU = UP;
      if (go(3)) this.aimU = 0;
    }
    [this.q1, this.v1] = this.servo(this.q1, this.v1, this.aim1);
    [this.q2, this.v2] = this.servo(this.q2, this.v2, this.aim2);
    const u = near(this.u, this.aimU, UP_SPEED * DT), vu = (u - this.u) / DT;
    this.u = u;
    // 다리와 윗몸은 저마다 제 축에서 돌고, 몸이 오르면 셋이 함께 그네 축에 가까워진다
    const s = SEAT.d - u, l = LEG.d - u, b = BACK.d - u, a1 = this.q1 + LEG.f, a2 = this.q2 + BACK.f, c1 = Math.cos(a1), c2 = Math.cos(a2);
    const J = SWING.j + SEAT.m * (s * s + SEAT.x * SEAT.x) + SEAT.i + LEG.m * (l * l + LEG.r * LEG.r + 2 * l * LEG.r * c1) + LEG.i + BACK.m * (b * b + BACK.r * BACK.r - 2 * b * BACK.r * c2) + BACK.i;
    const own = (LEG.m * (LEG.r * LEG.r + l * LEG.r * c1) + LEG.i) * this.v1 + (BACK.m * (BACK.r * BACK.r - b * BACK.r * c2) + BACK.i) * this.v2
      + (SEAT.m * SEAT.x + LEG.m * LEG.r * Math.sin(a1) - BACK.m * BACK.r * Math.sin(a2)) * vu;
    const pull = -G * ((SWING.d + SEAT.m * s + LEG.m * l + BACK.m * b) * Math.sin(this.th) + (SWING.x + SEAT.m * SEAT.x) * Math.cos(this.th) + LEG.m * LEG.r * Math.sin(this.th + a1) - BACK.m * BACK.r * Math.sin(this.th + a2));
    this.w = (this.H - own) / J;
    const rub = PRESS.torque * Math.max(0, this.brake * 2 - 1) * Math.max(0, 1 - (this.th / PRESS.reach) ** 2);
    if (rub && Math.abs(this.w) * J <= Math.max(0, rub - Math.abs(pull)) * DT * 2) {
      this.w = 0;                               // 고무가 붙잡고 있다
      this.H = own;
    } else {
      this.H += (pull - (RUB + rub) * Math.sign(this.w) * Math.min(1, Math.abs(this.w) / 0.05) - DRAG * this.w) * DT;
      this.th += this.w * DT;
    }
    if (r) this.count(r);
  }
  /** 끝에 닿아 돌아서는 때를 센다. 반 번 시간은 늘 다시 잰다 */
  count(r) {
    r.t += DT;
    r.top = Math.max(r.top, Math.abs(this.th));
    const turned = r.t > 0.55 * FIRST_T && r.side * this.w < 0 && r.side * this.th > 0;
    if (!turned && r.t <= 1.45 * FIRST_T) return;
    if (turned) r.half = (r.half + r.t) / 2;
    r.last = r.top;
    r.t = r.top = 0;
    r.side = -r.side;
    r.n++;
    r.done = [0, 0, 0, 0];
    r.off = r.off.map(() => r.late * (2 * Math.random() - 1));
    r.over = r.last > r.limit || r.n >= HALVES;
  }
}

/** 점수: 목표에 닿으면 23 + 남은 횟수, 아니면 올라간 각에 맞춰 0 ~ 22 */
export const score = (angle, goal, n) => (angle >= goal ? 23 + HALVES - n : Math.floor((angle / goal) * 22));

const any = (n) => Math.floor(Math.random() * n);
export const KEEP = 3, SIZE = 8;
export const born = () => Array.from({ length: SIZE }, () => ({ g: [any(8), any(8), any(8), any(8)], h: null }));
/** 다음 세대: 잘한 셋은 남고, 나머지는 셋 가운데 둘을 섞고 가끔 조금 바꾼다 */
export function next(list) {
  const best = sorted(list).slice(0, KEEP);
  return best.concat(Array.from({ length: SIZE - KEEP }, () => {
    const a = best[any(KEEP)], b = best[any(KEEP)];
    return { h: null, g: a.g.map((x, k) => {
      const v = (any(2) ? a : b).g[k], r = any(100);
      return r < 20 ? (v + (r & 1 ? 1 : 7)) % 8 : r < 28 ? any(8) : v;
    }) };
  }));
}
export const sorted = (list) => [...list].sort((a, b) => (b.h ?? -1) - (a.h ?? -1));
