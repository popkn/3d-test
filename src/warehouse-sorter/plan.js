// 창고 정리하는 로봇의 차례 찾기 (1단계 계산 calc/w.c와 같은 알고리즘).
// 배치 = 칸 0 ~ 5의 색 여섯 개를 이은 글자 (칸 번호는 linkage.js의 cell(0 ~ 5)): Y 노랑, W 흰색, B 파랑, . 빈칸
/** 목표: 열마다 같은 색, 2층 오른쪽 칸은 비움 */
export const GOAL = 'YWBYW.';
/** 칸 a의 상자를 빈칸 b로 옮긴 배치 */
export const move = (s, a, b) => [...s].map((c, i) => (i === a ? '.' : i === b ? s[a] : c)).join('');

/** 가장 짧은 차례: 목표에서 거꾸로 한 번씩 옮겨 보며 지금 배치가 나올 때까지 넓혀 간다 (너비 우선 탐색) */
export function shortest(from) {
  const seen = new Map([[GOAL, null]]), line = [GOAL];
  for (let h = 0; h < line.length && line[h] !== from; h++) {
    const s = line[h], e = s.indexOf('.');
    for (let i = 0; i < 6; i++) {
      if (i === e) continue;
      const n = move(s, i, e);
      if (!seen.has(n)) { seen.set(n, { next: s, step: [e, i] }); line.push(n); }
    }
  }
  if (!seen.has(from)) return null;
  const steps = [];
  for (let s = from; seen.get(s); s = seen.get(s).next) steps.push(seen.get(s).step);
  return { steps, looked: seen.size };
}
/** 눈앞만 보기: 빈칸에 맞는 색의 상자를 옮기고, 비워 둘 칸이 비었으면 잘못 놓인 첫 상자를 옮긴다 */
export function nearest(from) {
  const steps = [];
  let s = from, looked = 0;
  while (s !== GOAL && steps.length < 20) {
    const e = s.indexOf('.');
    const i = [...s].findIndex((c, k) => { looked++; return c !== '.' && c !== GOAL[k] && (GOAL[e] === '.' || c === GOAL[e]); });
    steps.push([i, e]);
    s = move(s, i, e);
  }
  return { steps, looked };
}
export const WAYS = { short: shortest, near: nearest };
/** 모든 배치 */
export function layouts() {
  const all = new Set([GOAL]);
  for (const s of all) { const e = s.indexOf('.'); for (let i = 0; i < 6; i++) if (i !== e) all.add(move(s, i, e)); }
  return [...all];
}
/** 모든 배치를 정리해 보고 센 옮기는 횟수 */
export function tally(way) {
  const n = layouts().map((s) => WAYS[way](s).steps.length);
  return { all: n.length, mean: n.reduce((a, b) => a + b, 0) / n.length, max: Math.max(...n) };
}
