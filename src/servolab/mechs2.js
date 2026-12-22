// 서보 2개로 움직이는 메커니즘 (서보 하나로는 안 되는 동작만)
//
// 적는 법은 mechs.js와 같고, 서보 2개에 필요한 것이 더 있다.
//   servo · servo2: 첫째 서보는 crank 몸(빨강 drive), 둘째 서보는 crank2 몸(보라 drive2)을 돌린다. 둘 다 바닥판에 선다
//   range · range2: 두 서보 각도 범위   rest: [각도1, 각도2] 처음 모양   init: 시작 짐작값 { deg, deg2, 몸: [u, v, 각도] }
//   play: 두 서보가 함께 움직이는 길 [[각도1, 각도2] …] 또는 draw: 첫째 끝점(tips[0])이 지나갈 자리 [[u, v] …]
//   allow(각도1, 각도2): false면 제어로 막는 조합 (두 손가락이 서로 부딪히는 자리)
//   loads: 잡히는 물체 { at, r, h, L } 또는 { pos: (q) => [u, v, 도는 각(라디안)], r, h, L } (물체가 함께 움직일 때)
//   only: ['서보 1만 돌릴 때', '서보 2만 돌릴 때'] 설명
//   role에 sum(주황: 두 서보의 힘이 만나는 막대)을 더 쓸 수 있다
import { MECHS_FINGER } from './two/finger.js';
import { MECHS_GRIP } from './two/grip.js';
import { MECHS_ARM } from './two/arm.js';

export const GROUPS2 = [
  { id: 'finger', name: '손가락' },
  { id: 'grip', name: '잡기' },
  { id: 'arm', name: '손목 · 팔' },
];
export const MECHS2 = [...MECHS_FINGER, ...MECHS_GRIP, ...MECHS_ARM];
