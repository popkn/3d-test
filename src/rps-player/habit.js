// 가위바위보 버릇 찾기: 사람이 낸 손을 표 네 가지로 세어 다음 손을 미리 맞힌다.
// 로봇은 늘 먼저 정하고(pick) 나중에 읽는다(learn)
export const HANDS = ['가위', '바위', '보'];              // 0 가위 · 1 바위 · 2 보
/** 손 a를 이기는 손 */
export const beat = (a) => (a + 1) % 3;
/** 로봇이 보는 결과: 0 비김 · 1 로봇이 이김 · 2 사람이 이김 */
export const result = (you, me) => (you === me ? 0 : beat(you) === me ? 1 : 2);
/** 표의 이름: 자주 내는 손 · 바로 앞의 손 · 앞의 두 손 · 바로 앞의 손과 이겼는지 */
export const TABLES = ['자주', '앞 손', '앞 둘', '이겼나'];
const FULL = 40, ADD = 4;                                 // 한 칸이 이만큼 차면 그 줄을 반으로 줄인다. 한 번에 더하는 수
const any = (n) => Math.floor(Math.random() * n);

export class Habit {
  constructor() {
    this.count = TABLES.map(() => Array.from({ length: 9 }, () => [0, 0, 0]));
    this.good = TABLES.map(() => 0);                      // 표마다 요즘 맞힌 점수
    this.row = [0, 0, 0, 0];                              // 표마다 지금 보는 줄
    this.guess = [0, 0, 0, 0];                            // 표마다 맞힌 사람의 다음 손
    this.last = this.before = this.won = 0;
    this.used = -1;                                       // 이번에 고른 표 (−1 = 아무거나)
  }
  /** 다음에 낼 손을 정한다. only = 표를 하나만 쓰는 실험 (−1이면 가장 잘 맞힌 표) */
  pick(only = -1) {
    this.row = [0, this.last, this.last * 3 + this.before, this.last * 3 + this.won];
    this.guess = this.row.map((r, k) => {
      const q = this.count[k][r], from = any(3);
      let most = from;
      for (const i of [(from + 1) % 3, (from + 2) % 3]) if (q[i] > q[most]) most = i;
      return most;
    });
    const best = this.good.reduce((a, x, k) => (x > this.good[a] ? k : a), 0);
    this.used = only >= 0 ? only : this.good[best] > 0 ? best : -1;
    return this.used < 0 ? any(3) : beat(this.guess[this.used]);
  }
  /** 사람이 낸 손을 네 표에 더하고, 표마다 맞혔는지 점수를 고친다 */
  learn(you, me) {
    this.row.forEach((r, k) => {
      const q = this.count[k][r], g = this.guess[k];
      const point = g === you ? 4 : beat(beat(g)) === you ? -4 : 0;
      this.good[k] += point - Math.trunc(this.good[k] / 8);
      if (q[you] >= FULL) for (let i = 0; i < 3; i++) q[i] = Math.floor(q[i] / 2);
      for (let i = 0; i < 3; i++) q[i] = i === you ? q[i] + ADD : Math.max(0, q[i] - 1);
    });
    this.won = result(you, me);
    this.before = this.last;
    this.last = you;
  }
}

/** 버릇이 있는 사람: past = { last, before, won, n }을 보고 다음 손을 낸다. 가끔은 아무 손이나 낸다 */
export const PEOPLE = {
  rock: { name: '바위 자주', next: () => (any(100) < 60 ? 1 : any(3)) },
  turn: { name: '차례로', next: (p) => (any(100) < 75 ? beat(p.last) : any(3)) },
  keep: { name: '이기면 그대로', next: (p) => (any(100) >= 70 || p.won === 0 ? any(3) : p.won === 2 ? p.last : beat(p.last)) },
  pair: { name: '두 번씩', next: (p) => (any(100) < 70 ? (p.last === p.before ? beat(p.last) : p.last) : any(3)) },
  change: { name: '자꾸 바뀜', next: (p) => PEOPLE[['rock', 'turn', 'keep', 'pair'][Math.floor(p.n / 40) % 4]].next(p) },
  random: { name: '아무렇게나', next: () => any(3) },
};
