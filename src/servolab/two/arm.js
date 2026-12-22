// 서보 2개 · 손목과 팔 (적는 법: ../mechs2.js)
import { toWorld } from '../plane.js';
const ring = (n, f) => Array.from({ length: n }, (_, i) => f(i / n));
const deg = (r) => (r * 180) / Math.PI;

// A2: 손(서보 1 팔) 좌표. 서보 2를 닫은 각 · 연 각, 손가락 사이(mm)
const A2_SHUT = 159.52, A2_OPEN = 206.52;
// A3: 서보 팔 각도 범위(두 서보 같음). 손바닥이 가장 뒤일 때의 u
const A3_LO = -130, A3_HI = -50, A3_MID = -90, A3_BACK = 20.4;

export const MECHS_ARM = [
  // ── A1 다섯 막대: 서보 팔 2개 + 긴 막대 2개가 손끝 하나에서 만난다 → 손끝이 평면 어디든 간다
  {
    code: 'A1', group: 'arm', short: '그림 그리기', name: '두 서보로 그림 그리는 손끝',
    use: '펜을 꽂아 네모나 동그라미를 그릴 때 써요',
    range: [15, 75], range2: [-75, -15], rest: [50, -50],
    servo: { at: [-20, 20], rot: 180 }, servo2: { at: [-20, -20], rot: 180 }, base: [0, 0], posts: [],
    bodies: {
      ground: { role: 'guide', sheets: [] },
      crank: { role: 'drive', sheets: [{ s: 's7', L: 1, at: [-10, 0] }] },
      // 둘째 팔은 끝을 한 층 높여, 두 노란 막대가 끝에서 위아래로 겹치게 한다
      crank2: { role: 'drive2', sheets: [{ s: 's5', L: 1, at: [-10, 0] }, { s: 's4', L: 2, at: [20, 0] }], bolts: [[20, 0], [30, 0]] },
      d1: { role: 'carry', sheets: [{ s: 's8', L: 2, at: [0, 0] }] },
      d2: { role: 'carry', sheets: [{ s: 's8', L: 3, at: [0, 0] }] },
    },
    joints: [
      ['crank', [50, 0], 'd1', [0, 0]],
      ['crank2', [50, 0], 'd2', [0, 0]],
      ['d1', [70, 0], 'd2', [70, 0]],
    ],
    init: { deg: 45, deg2: -45, d1: [15, 60, -60], d2: [15, -60, 60] },
    draw: ring(120, (t) => { const k = t * 4, i = Math.floor(k), f = (k - i) * 32, q = [[f, 0], [32, f], [32 - f, 32], [0, 32 - f]][i]; return [44 + q[0], -16 + q[1]]; }),
    steps: [
      { role: 'drive', text: '첫째 서보 팔이 돌아요', at: ['crank', [20, 0]] },
      { role: 'drive2', text: '둘째 서보 팔이 따로 돌아요', at: ['crank2', [20, 0]] },
      { role: 'carry', text: '노란 막대 두 개가 한 점에서 만나요', at: ['d1', [35, 0]] },
      { role: 'out', text: '두 각도를 맞추면 손끝이 네모를 그려요', at: ['d2', [70, 0]] },
    ],
    only: ['손끝이 둥글게만 움직여요', '손끝이 반대쪽으로 둥글게만 움직여요'],
    tips: [{ body: 'd1', p: [70, 0] }],
    stat: (q) => { const p = toWorld(q.d1, [70, 0]); return [['손끝 앞뒤', `${p[0].toFixed(0)} mm`], ['손끝 좌우', `${p[1].toFixed(0)} mm`]]; },
  },
  // ── A2 손목 돌리며 집기: 서보 1 = 손목(손 전체가 서보 팔), 서보 2 = 바닥에 서서 긴 막대로 손가락을 여닫는다
  //   손가락은 곧은 지렛대 한 장: 손가락 축(손목 앞 20) 뒤로 20 mm 꼬리. 다 집은 자세에서 꼬리 끝(막대 관절)이 손목 축 바로 위에 온다.
  //   그래서 물건을 쥔 채 손목을 돌려도 막대 길이가 맞아 손가락이 안 움직인다. 벌린 자세에서는 꼬리 끝이 축에서 최대 15 mm 벗어나 조금 변한다.
  //   손목 축 위에는 서보 가운데 볼트가 있어서, 막대 관절은 층 5-6 (head down)에 올렸다 (막대 끝에 판을 한 장 덧댐).
  {
    code: 'A2', group: 'arm', short: '돌리며 집기', name: '손목을 돌리며 집는 손',
    use: '물건을 쥔 채 손목을 돌려 방향을 바꿀 때 써요',
    range: [-25, 25], range2: [A2_SHUT, A2_OPEN], rest: [0, A2_OPEN],
    servo: { at: [-10, -20], rot: 180 }, servo2: { at: [-10, 30], rot: 180 }, base: [0, 0], posts: [],
    bodies: {
      ground: { role: 'guide', sheets: [] },
      // 손 = 서보 팔(층 1) + 엄지 받침 + 손바닥 판(층 4) + 고정 엄지(층 5)
      crank: {
        role: 'drive',
        sheets: [
          { s: 'm6', L: 1, at: [10, -30], a: 90 },
          { s: 's5', L: 2, at: [0, -30] },
          { s: 'opt', L: 3, at: [40, -30], a: 90 },
          { s: 's3', L: 4, at: [30, -30] },
          { s: 'm6', L: 4, at: [20, -10] },
          { s: 's5', L: 5, at: [30, -30] },
        ],
        bolts: [[0, -30], [10, -30], [30, -30], [40, -30], [30, -10], [40, -10]],
      },
      finger: { role: 'out', sheets: [{ s: 's8', L: 5, at: [-20, 0] }] },   // 꼬리 끝 -20 · 축 0 · 손끝 50
      rod: { role: 'carry', sheets: [{ s: 's5', L: 5, at: [0, 0] }, { s: 's5', L: 6, at: [20, 0] }], bolts: [[20, 0], [30, 0]] },
      // 둘째 서보 팔: 막대가 층 5라서 끝에 판을 겹쳐 층 4까지 올린다
      crank2: { role: 'drive2', sheets: [{ s: 's7', L: 1, at: [-20, 0] }, { s: 's3', L: 2, at: [30, 0] }, { s: 's3', L: 3, at: [30, 0] }, { s: 's3', L: 4, at: [20, 0] }], bolts: [[30, 0], [40, 0]] },
    },
    joints: [
      ['crank', [20, 0], 'finger', [0, 0]],
      ['crank2', [20, 0], 'rod', [0, 0]],
      ['rod', [60, 0], 'finger', [-20, 0], { head: 'down' }],
    ],
    init: { deg: 0, deg2: A2_OPEN, finger: [10, -20, 45], rod: [-27.9, 21.1, -66.7] },
    play: [[0, A2_OPEN], [25, A2_OPEN], [25, A2_SHUT], [0, A2_SHUT], [-25, A2_SHUT], [-25, A2_OPEN]],
    // 손바닥 위에 올려놓은 작은 원통: 손과 함께 돌고, 손가락이 엄지 쪽으로 눌러 잡는다
    loads: [{ at: [46, -35], pos: (q) => { const c = Math.cos(q.crank[2]), s = Math.sin(q.crank[2]); return [q.crank[0] + 56 * c + 15 * s, q.crank[1] + 56 * s - 15 * c, q.crank[2]]; }, r: 11, h: 10, L: 8.125 }],
    steps: [
      { role: 'drive', text: '첫째 서보가 손목이라 손이 통째로 돌아요', at: ['crank', [0, -30]] },
      { role: 'drive2', text: '둘째 서보는 바닥에 서서 막대를 밀어요', at: ['crank2', [0, 0]] },
      { role: 'carry', text: '막대 끝이 손목 가운데 가까이를 지나요', at: ['rod', [30, 0]] },
      { role: 'out', text: '파란 손가락이 엄지 쪽으로 닫혀 집어요', at: ['finger', [46, 0]] },
    ],
    only: ['손목만 돌고 손가락 사이는 거의 그대로예요', '손목은 그대로, 손가락만 여닫혀요'],
    tips: [{ body: 'finger', p: [50, 0] }],
    stat: (q) => [
      ['손목 각도', `${Math.round(deg(q.crank[2]))}°`],
      ['손가락 사이', `${(22 + 50 * Math.sin(q.finger[2] - q.crank[2])).toFixed(0)} mm`],
    ],
  },

  // ── A3 더하기 빼기 손바닥 (차동): 똑같은 서보 2개가 긴 막대로 손바닥의 왼쪽 · 오른쪽을 민다
  //   두 서보 팔이 같은 쪽을 보고 나란하므로, 같은 각도면 손바닥은 기울지 않고 앞으로만 간다 (합).
  //   반대로 움직이면 앞뒤 자리는 거의 그대로이고 기울기만 생긴다 (차).
  //   남는 자유도(옆으로 미끄러짐)는 옆에 선 고정 축에서 온 초록 막대(70 mm)가 막는다. 그 관절은 손바닥 가운데 뒤 10 mm.
  //   층: 막대 0 · 서보 팔과 손바닥 1 · 손가락 2 · 뒤 꼬리 3 · 초록 막대 4 (미는 막대 관절의 후크 위를 지나가도록)
  {
    code: 'A3', group: 'arm', short: '더하고 빼기', name: '두 서보의 힘을 더하고 빼는 손바닥',
    use: '손바닥을 앞으로 내밀면서 방향도 바꿀 때 써요',
    range: [A3_LO, A3_HI], range2: [A3_LO, A3_HI], rest: [A3_LO, A3_LO],
    servo: { at: [-30, -30], rot: 180 }, servo2: { at: [-30, 30], rot: 180 }, base: [0, 0], posts: [[25, 55], [35, 55]],
    bodies: {
      ground: {
        role: 'guide',
        sheets: [{ s: 's3', L: 0, at: [25, 55] }, { s: 's3', L: 1, at: [25, 55] }, { s: 's3', L: 2, at: [25, 55] }, { s: 'm6', L: 3, at: [35, 30], a: 90 }],
      },
      crank: { role: 'drive', sheets: [{ s: 's5', L: 1, at: [-10, 0] }] },
      crank2: { role: 'drive2', sheets: [{ s: 's5', L: 1, at: [-10, 0] }] },
      rodL: { role: 'carry', sheets: [{ s: 's8', L: 0, at: [0, 0] }] },
      rodR: { role: 'carry', sheets: [{ s: 's8', L: 0, at: [0, 0] }] },
      // 손바닥: 가로 판 + 손가락 3개 + 뒤 꼬리(초록 막대 자리)
      palm: {
        role: 'sum',
        sheets: [
          { s: 'mid', L: 1, at: [10, -40], a: 90 },
          { s: 's7', L: 2, at: [0, -20] }, { s: 's8', L: 2, at: [0, 0] }, { s: 's7', L: 2, at: [0, 20] },
          { s: 's3', L: 3, at: [-10, 0] },
        ],
        bolts: [[0, -20], [10, -20], [0, 0], [10, 0], [0, 20], [10, 20]],
      },
      guide: { role: 'guide', sheets: [{ s: 's8', L: 4, at: [0, 0] }] },
    },
    joints: [
      ['crank', [30, 0], 'rodL', [0, 0]],
      ['crank2', [30, 0], 'rodR', [0, 0]],
      ['rodL', [70, 0], 'palm', [0, -30]],
      ['rodR', [70, 0], 'palm', [0, 30]],
      ['ground', [30, 40], 'guide', [0, 0]],
      ['guide', [70, 0], 'palm', [-10, 0]],
    ],
    init: { deg: A3_LO, deg2: A3_LO, palm: [A3_BACK, -28, 0], rodL: [-49.3, -53, -5], rodR: [-49.3, 7, -5], guide: [30, 40, -106] },
    play: [[A3_LO, A3_LO], [A3_HI, A3_LO], [A3_LO, A3_LO], [A3_LO, A3_HI], [A3_LO, A3_LO], [A3_HI, A3_HI], [A3_MID, A3_MID], [A3_HI, A3_LO], [A3_LO, A3_HI], [A3_MID, A3_MID]],
    steps: [
      { role: 'drive', text: '첫째 서보는 손바닥 왼쪽을 밀어요', at: ['crank', [0, 0]] },
      { role: 'drive2', text: '둘째 서보는 손바닥 오른쪽을 밀어요', at: ['crank2', [0, 0]] },
      { role: 'sum', text: '같이 밀면 앞으로 곧게 나가요', at: ['palm', [0, 0]] },
      { role: 'sum', text: '서로 반대로 움직이면 방향을 틀어요', at: ['palm', [52, 0]] },
      { role: 'guide', text: '초록 막대는 옆으로 안 밀리게 잡아요', at: ['guide', [30, 0]] },
    ],
    only: ['왼쪽만 밀려서 손바닥이 오른쪽을 봐요', '오른쪽만 밀려서 손바닥이 왼쪽을 봐요'],
    tips: [{ body: 'palm', p: [70, 0] }],
    stat: (q) => {
      const a = Math.round(deg(q.palm[2]));
      return [
        ['앞으로 간 거리', `${Math.max(0, q.palm[0] - A3_BACK).toFixed(0)} mm`],
        ['손바닥 방향', a ? `${a > 0 ? '오른쪽' : '왼쪽'} ${Math.abs(a)}°` : '똑바로'],
      ];
    },
  },
];
