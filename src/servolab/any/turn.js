// 서보 메커니즘 · 방향 · 각도 바꾸기 (적는 법: ../mechs3.js)
const deg = (r) => (r * 180) / Math.PI;
const turnText = (r) => { const a = Math.round(deg(r)); return a ? `${a > 0 ? '오른쪽' : '왼쪽'} ${Math.abs(a)}°` : '똑바로'; };

export const MECHS_TURN = [
  // ── T1 아커만 조향: 바퀴 두 개의 꺾이는 팔(뒤 35 · 안쪽 10)을 긴 막대로 이은 사다리꼴. 바퀴 축 사이 70, 앞뒤 축 120
  {
    code: 'T1', group: 'turn', short: '자동차 조향', name: '안쪽 바퀴가 더 꺾이는 자동차 조향',
    use: '자동차 앞바퀴 조향이에요. 길을 돌 때 안쪽 바퀴가 더 꺾여야 덜 미끄러져요',
    range: [39, 82], rest: 39,
    servo: { at: [-20, 10], rot: 180 }, base: [0, 0], posts: [[55, -5], [55, 5], [-65, -5], [-65, 5]],
    bodies: {
      ground: {
        role: 'fix',
        sheets: [
          { s: 's8', L: 0, at: [55, -35], a: 90 }, { s: 's8', L: 0, at: [-65, -35], a: 90 },
          { s: 'mid', L: 1, at: [-100, -35] }, { s: 'mid', L: 1, at: [-100, 25] },   // 뒷바퀴
        ],
        bolts: [[-65, -35], [-65, -25], [-65, 25], [-65, 35]],
      },
      // 서보 팔: 층 2에 뿔(s4)을 덧대 끝(반지름 50)을 긴 막대 높이 위에 올린다
      crank: { role: 'drive', sheets: [{ s: 's5', L: 1, at: [-10, 0] }, { s: 's4', L: 2, at: [20, 0] }], bolts: [[20, 0], [30, 0]] },
      drag: { role: 'carry', sheets: [{ s: 's5', L: 3, at: [0, 0] }] },
      knL: { role: 'out', sheets: [{ s: 'mid', L: 1, at: [-35, 0] }] },
      knR: { role: 'out', sheets: [{ s: 'mid', L: 1, at: [-35, -10] }] },
      tie: { role: 'guide', sheets: [{ s: 'mid', L: 2, at: [0, 0] }] },   // 타이로드: 양 끝(x 10 · 60)은 바퀴, 뒤쪽 줄(y 10)은 당기는 막대
    },
    joints: [
      ['ground', [55, -35], 'knL', [0, 0]],
      ['ground', [55, 35], 'knR', [0, 0]],
      ['knL', [-35, 10], 'tie', [10, 0]],
      ['knR', [-35, -10], 'tie', [60, 0]],
      ['crank', [50, 0], 'drag', [0, 0]],
      ['drag', [40, 0], 'tie', [50, 10]],
    ],
    init: { deg: 63, knL: [55, -35, 0], knR: [55, 35, 0], tie: [20, -35, 90], drag: [2.7, 54.5, -80] },
    steps: [
      { role: 'drive', text: '서보 팔이 돌아요', at: ['crank', [0, 0]] },
      { role: 'carry', text: '노란 막대가 초록 긴 막대를 밀고 당겨요', at: ['drag', [20, 0]] },
      { role: 'guide', text: '초록 긴 막대가 두 바퀴를 함께 돌려요', at: ['tie', [25, 0]] },
      { role: 'out', text: '안쪽 바퀴가 더 많이 꺾여요', at: ['knL', [25, 5]] },
    ],
    tips: [{ body: 'knL', p: [35, 5] }, { body: 'knR', p: [35, -5] }],
    stat: (q) => [['왼쪽 바퀴', turnText(q.knL[2])], ['오른쪽 바퀴', turnText(q.knR[2])]],
  },
  // ── T2 양쪽 여닫이문: 서보 팔의 두 자리(40,10 · -20,10)에서 막대 2개가 두 문의 뒤 꼬리를 당긴다. 톱니 없이 거의 똑같이 반대로 열린다
  {
    code: 'T2', group: 'turn', short: '양쪽 문', name: '서보 하나로 양쪽으로 여는 문',
    use: '버스 문이나 여닫이문 두 짝을 한 번에 열 때 써요',
    range: [148, 215], rest: 215, rev: true,
    servo: { at: [-50, 20], rot: -90 }, base: [20, 0], posts: [[20, -55], [60, -55], [20, 55], [60, 55]],
    bodies: {
      ground: { role: 'fix', sheets: [{ s: 'mid', L: 0, at: [0, -55] }, { s: 'mid', L: 0, at: [0, 45] }] },   // 문틀 양옆
      crank: { role: 'drive', sheets: [{ s: 'mid', L: 1, at: [-30, 0] }] },
      rodL: { role: 'carry', sheets: [{ s: 's12', L: 2, at: [0, 0] }] },   // 100
      rodR: { role: 'carry', sheets: [{ s: 's7', L: 2, at: [0, 0] }] },    // 50
      doorL: { role: 'out', sheets: [{ s: 's8', L: 1, at: [-30, 0] }] },   // 꼬리 30 + 문 40
      doorR: { role: 'out', sheets: [{ s: 's7', L: 1, at: [-20, 0] }] },   // 꼬리 20 + 문 40
    },
    joints: [
      ['ground', [0, -45], 'doorL', [0, 0]],
      ['ground', [0, 45], 'doorR', [0, 0]],
      ['crank', [40, 10], 'rodL', [0, 0]],
      ['rodL', [100, 0], 'doorL', [-30, 0]],
      ['crank', [-20, 10], 'rodR', [0, 0]],
      ['rodR', [50, 0], 'doorR', [-20, 0]],
    ],
    init: { deg: 215, doorL: [0, -45, 89.8], doorR: [0, 45, -89.1], rodL: [-77, -11.1, -39.7], rodR: [-27.9, 23.3, 56.5] },
    steps: [
      { role: 'drive', text: '서보 팔이 돌아요', at: ['crank', [0, 0]] },
      { role: 'carry', text: '두 막대가 문 뒤쪽 꼬리를 당겨요', at: ['rodL', [50, 0]] },
      { role: 'out', text: '두 문이 서로 반대로 활짝 열려요', at: ['doorR', [20, 0]] },
      { role: 'fix', text: '회색 문틀이 문의 축을 잡아 줘요', at: ['ground', [50, -50]] },
    ],
    tips: [{ body: 'doorL', p: [40, 0] }, { body: 'doorR', p: [40, 0] }],
    stat: (q) => [['왼쪽 문', `${Math.round(Math.max(0, 90 - deg(q.doorL[2])))}° 열림`], ['오른쪽 문', `${Math.round(Math.max(0, 90 + deg(q.doorR[2])))}° 열림`]],
  },
  // ── T3 와이퍼: 두 팔의 뒤 30 mm 꼬리 · 앞 30 mm 구멍. 앞 구멍끼리 긴 막대(70 = 축 사이 70)로 이어 평행사변형 → 늘 나란하다.
  //   서보 팔(40)이 짧은 막대(30)로 첫째 팔 꼬리를 밀어, 서보 63° 를 와이퍼 84° 로 만든다
  {
    code: 'T3', group: 'turn', short: '와이퍼', name: '두 팔이 나란히 닦는 와이퍼',
    use: '버스와 트럭이 넓은 앞 유리를 닦을 때 써요',
    range: [-41, 22], rest: -41,
    servo: { at: [-60, 0], rot: 0 }, base: [0, 0], posts: [[0, -15], [0, -5], [0, 5], [0, 15]],
    bodies: {
      ground: { role: 'fix', sheets: [{ s: 's8', L: 0, at: [0, -35], a: 90 }] },   // 양 끝 구멍 = 두 와이퍼 축
      crank: { role: 'drive', sheets: [{ s: 's7', L: 1, at: [-20, 0] }] },
      push: { role: 'carry', sheets: [{ s: 's4', L: 2, at: [0, 0] }] },
      link: { role: 'guide', sheets: [{ s: 's8', L: 2, at: [0, 0] }] },
      armL: { role: 'out', sheets: [{ s: 's12', L: 1, at: [-30, 0] }] },
      armR: { role: 'out', sheets: [{ s: 's12', L: 1, at: [-30, 0] }] },
    },
    joints: [
      ['ground', [0, -35], 'armL', [0, 0]],
      ['ground', [0, 35], 'armR', [0, 0]],
      ['armL', [30, 0], 'link', [0, 0]],
      ['armR', [30, 0], 'link', [70, 0]],
      ['crank', [40, 0], 'push', [0, 0]],
      ['push', [30, 0], 'armL', [-30, 0]],
    ],
    init: { deg: 22, armL: [0, -35, -41.8], armR: [0, 35, -41.8], link: [22.4, -55, 90], push: [-22.9, 15, -89] },
    steps: [
      { role: 'drive', text: '서보 팔이 돌아요', at: ['crank', [0, 0]] },
      { role: 'carry', text: '노란 막대가 왼쪽 팔 꼬리를 밀어요', at: ['push', [15, 0]] },
      { role: 'guide', text: '초록 긴 막대가 오른쪽 팔에도 전해요', at: ['link', [35, 0]] },
      { role: 'out', text: '두 팔이 늘 나란히 왔다 갔다 해요', at: ['armR', [75, 0]] },
    ],
    tips: [{ body: 'armL', p: [60, 0] }, { body: 'armR', p: [60, 0] }],
    stat: (q) => [['와이퍼 방향', turnText(q.armL[2])], ['두 팔의 각도 차', `${Math.abs(deg(q.armL[2] - q.armR[2])).toFixed(1)}°`]],
  },
  // ── T4 각도 키우기: 긴 서보 팔(70) · 막대(50) · 짧은 레버(35), 서보 축과 출력 축 사이 40 → 서보 70° 가 파란 팔 147° (약 2.1배)
  {
    code: 'T4', group: 'turn', short: '각도 키우기', name: '조금 돌려도 크게 도는 팔',
    use: '계기판 바늘처럼 작은 움직임을 크게 보여 줘요. 각도가 2배면 힘은 절반쯤으로 줄어요',
    range: [-87, -17], rest: -87,
    servo: { at: [0, 0], rot: 180 }, base: [30, 0], posts: [[35, 35], [45, 35]],
    bodies: {
      ground: { role: 'fix', sheets: [{ s: 'mid', L: 0, at: [45, 0], a: 90 }] },   // 출력 축 (40, 0)
      crank: { role: 'drive', sheets: [{ s: 's12', L: 1, at: [-20, 0] }] },
      rod: { role: 'carry', sheets: [{ s: 's7', L: 2, at: [0, 0] }] },
      out: { role: 'out', sheets: [{ s: 'mid', L: 1, at: [0, -5] }] },   // 축 0 · 막대 35 · 끝 70
    },
    joints: [
      ['ground', [40, 0], 'out', [0, 0]],
      ['crank', [70, 0], 'rod', [0, 0]],
      ['rod', [50, 0], 'out', [35, 0]],
    ],
    init: { deg: -87, rod: [3.7, -69.9, 44.3], out: [40, 0, -90.9] },
    steps: [
      { role: 'drive', text: '서보 팔은 조금만 돌아요', at: ['crank', [30, 0]] },
      { role: 'carry', text: '노란 막대가 짧은 레버를 밀어요', at: ['rod', [25, 0]] },
      { role: 'out', text: '파란 팔은 두 배 넘게 크게 돌아요', at: ['out', [65, 0]] },
      { role: 'fix', text: '회색 판이 파란 팔의 축을 잡아 줘요', at: ['ground', [40, 45]] },
    ],
    tips: [{ body: 'out', p: [70, 0] }],
    stat: (q) => [['서보가 돈 각도', `${Math.round(deg(q.crank[2]) + 87)}°`], ['파란 팔이 돈 각도', `${Math.round(deg(q.out[2]) + 90.9)}°`]],
  },
];
