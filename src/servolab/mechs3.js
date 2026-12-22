// 서보 메커니즘 (손과 상관없는 것): 서보 1~2개로 할 수 있는 움직임을 종류별로 모은다
//
// 서보 1개는 mechs.js, 2개는 mechs2.js와 적는 법이 같다. 더 있는 것:
//   stand: true  바닥판을 벽처럼 세운다. u = 위쪽, v = 오른쪽(앞에서 볼 때), 중력은 -u 쪽. 땅 높이는 u = base[0] - 79
//   (들어 올리기 · 기울이기처럼 위아래가 중요한 것은 세우고, 나머지는 눕힌다)
import { MECHS_LIFT } from './any/lift.js';
import { MECHS_TURN } from './any/turn.js';
import { MECHS_PATH } from './any/path.js';
import { MECHS_DUO } from './any/duo.js';

export const GROUPS3 = [
  { id: 'lift', name: '올리기' },
  { id: 'turn', name: '방향' },
  { id: 'path', name: '길 · 힘' },
  { id: 'duo', name: '서보 2개' },
];
export const MECHS3 = [...MECHS_LIFT, ...MECHS_TURN, ...MECHS_PATH, ...MECHS_DUO];
