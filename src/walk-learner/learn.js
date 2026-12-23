// 걸음 배우기: 자세 25가지(위팔 5 × 발 막대 5)마다 동작 4개의 점수를 가진다.
// 나아간 거리는 녹화한 값이 아니라 막대 계산(linkage.js)으로 그때의 어깨 높이에서 구한다
import { GRID, ROLL, grip, ground, servo, stand } from './linkage.js';

const N = GRID.n, CUT = 20;                     // 한 칸을 나누어 계산하는 수
const CG = -14.7, FOOT = 0.6, ROLLING = 0.05;   // 무게중심 (앞뒤 mm), 고무발의 마찰, 굴림대의 저항 (모두 무게에 대한 비율)

/** 거리 센서의 눈금 한 칸 (mm): 굴림대 한 바퀴에 16칸 */
export const TICK = (Math.PI * 2 * ROLL.r) / 16;
/** 시험을 통과하는 거리 (한 동작에 mm) */
export const PASS = 3.5;
/** 동작: 위팔 내리기, 위팔 올리기, 발 당기기, 발 뻗기 → 자세 칸 [i, j]가 바뀌는 수 */
export const MOVES = [[1, 0], [-1, 0], [0, 1], [0, -1]];

/** 자세 칸 [i, j]에서 동작 k를 하면 가는 칸. 끝을 넘으면 null */
export function after([i, j], k) {
  const m = i + MOVES[k][0], n = j + MOVES[k][1];
  return m < 0 || n < 0 || m >= N || n >= N ? null : [m, n];
}

/** 발이 바닥을 잡고 있으면 그 값, 떠 있거나 미끄러지면 null */
function hold(i, j, h) {
  const s = { h, w: 0, ...servo(i, j) }, v = grip(s);
  if (v === null) return null;
  const q = stand(s), rear = ROLL.R[0], load = (CG - rear) / (ground(q.R.F, q.tilt)[0] - rear);      // 발에 실리는 무게의 비율
  return FOOT * load > ROLLING * (1 - load) ? v : null;
}

const paths = new Map();
/** 동작 k를 하는 동안 나아가는 거리 (mm): 0/20, 1/20, … 20/20 때의 값 21개 */
export function path([i, j], k, h) {
  const key = `${i}${j}${k}|${h}`;
  if (!paths.has(key)) {
    const out = [0];
    let last = hold(i, j, h);
    for (let q = 1; q <= CUT; q++) {
      const now = hold(i + (MOVES[k][0] * q) / CUT, j + (MOVES[k][1] * q) / CUT, h);
      out.push(out[q - 1] + (last !== null && now !== null ? last - now : 0));
      last = now;
    }
    paths.set(key, out);
  }
  return paths.get(key);
}
/** path의 값 사이를 이은 거리. t는 0 ~ 1 */
export function along(list, t) {
  const x = Math.min(1, Math.max(0, t)) * CUT, a = Math.min(CUT - 1, Math.floor(x));
  return list[a] + (list[a + 1] - list[a]) * (x - a);
}

/** 점수표 */
export class Scores {
  constructor(first) {
    this.first = first;
    this.q = Array.from({ length: N * N }, (_, s) => MOVES.map((_m, k) => (after([Math.floor(s / N), s % N], k) ? first : null)));
  }
  row([i, j]) { return this.q[i * N + j]; }
  can(s) { return [0, 1, 2, 3].filter((k) => this.row(s)[k] !== null); }
  /** 점수가 가장 높은 동작 (같으면 앞의 것) */
  best(s) { return this.can(s).reduce((a, k) => (this.row(s)[k] > this.row(s)[a] ? k : a)); }
  /** 가끔은(eps) 아무 동작이나, 보통은 가장 높은 동작 */
  pick(s, eps) {
    const can = this.can(s);
    return Math.random() < eps ? can[Math.floor(Math.random() * can.length)] : this.best(s);
  }
  /** 새 점수 = 옛 점수와 (나아간 눈금 × 64 + 다음 자세의 가장 높은 점수 × 7/8)의 가운데 */
  fix(s, k, ticks, to) {
    const row = this.row(s);
    row[k] = Math.round((row[k] + ticks * 64 + (this.row(to)[this.best(to)] * 7) / 8) / 2);
  }
}
