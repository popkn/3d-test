// 모터 + 서보 메커니즘 9종. 코드 A = 서보 1개, B = 서보 2개, 숫자 = 모터 수
import A from './mechs-a.js';
import B from './mechs-b.js';
import C from './mechs-c.js';
import D from './mechs-d.js';

export const MECHS = [...A, ...B, ...C, ...D].sort((x, y) => x.code.localeCompare(y.code));
// 겹침 검사에서 겹쳐도 되는 짝: 축에 끼운 것 ↔ 모터 축, 후크 ↔ 끼운 막대
export const TRACK = {
  allowedPairs: [
    ['wheel-guide-30-nylon', 'dc-motor-130-rs'], ['wheel-guide-30-servo', 'servo-digital'], ['wheel-50-set', 'dc-motor-130-rs'],
    ...['s3', 's4', 's5', 's7', 's8', 's12', 'option', 'm6', 'mid'].map((k) => ['s-hook-35', `frame-${k}-pcb`]),
  ],
};
export const GROUPS = [[1, '서보 1개'], [2, '서보 2개']];
