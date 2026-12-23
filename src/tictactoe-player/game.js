// 틱택토 두는 로봇의 수 고르기: 게임 나무를 끝까지 읽는다 (1단계 계산 calc/t.c와 같은 알고리즘).
// 판은 비트 9개씩 두 개: 로봇 말 me, 사람 말 yo. 칸 번호는 linkage.js의 cell(0 ~ 8)과 같다
const LINES = [7, 56, 448, 73, 146, 292, 273, 84];
export const FULL = 511;
/** 세 칸을 이은 줄 (없으면 0) */
export const line = (b) => LINES.find((w) => (b & w) === w) || 0;

let nodes = 0;
// 지금 둘 차례인 쪽이 me. 이기면 +, 지면 − (빨리 끝날수록 크다), 비기면 0. limit = 내다보는 수
function look(me, yo, a, b, d, limit, top) {
  nodes++;
  if (line(yo)) return d - 10;
  if ((me | yo) === FULL || d >= limit) return 0;
  let best = -20;
  for (let i = 0; i < 9; i++) {
    const k = 1 << i;
    if ((me | yo) & k) continue;
    const v = -look(yo, me | k, -b, -a, d + 1, limit);
    if (v > best) { best = v; if (top) top.cell = i; }
    if (v > a) a = v;
    if (a >= b) break;
  }
  return best;
}
/** 로봇이 둘 칸과 읽은 판의 수 */
export function pick(me, yo, limit = 9) {
  const top = { cell: -1 };
  nodes = 0;
  look(me, yo, -20, 20, 0, limit, top);
  return { cell: top.cell, nodes };
}
/** 빈칸마다 거기에 두었을 때의 점수 (화면에 보여 줄 값). 둘 수 없는 칸은 null */
export function scores(me, yo, limit = 9) {
  return Array.from({ length: 9 }, (_, i) => ((me | yo) >> i & 1 ? null : -look(yo, me | 1 << i, -20, 20, 1, limit)));
}
/** 사람이 둘 수 있는 모든 방법으로 끝까지 두어 본 결과: 로봇이 이긴 판 · 비긴 판 · 진 판 (먼저 두는 쪽 둘 다) */
export function tally(limit = 9) {
  const known = new Map(), sum = { win: 0, draw: 0, lose: 0 };
  const choose = (me, yo) => {
    const key = me << 9 | yo;
    if (!known.has(key)) known.set(key, pick(me, yo, limit).cell);
    return known.get(key);
  };
  const play = (me, yo, mine) => {
    if (line(me)) sum.win++;
    else if (line(yo)) sum.lose++;
    else if ((me | yo) === FULL) sum.draw++;
    else if (mine) play(me | 1 << choose(me, yo), yo, false);
    else for (let i = 0; i < 9; i++) if (!((me | yo) >> i & 1)) play(me, yo | 1 << i, true);
  };
  play(0, 0, true);
  play(0, 0, false);
  return sum;
}
