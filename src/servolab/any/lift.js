// 서보 메커니즘 · 들어 올리기 · 기울이기 (모두 세운 틀, 적는 법: ../mechs3.js)
const deg = (r) => (r * 180) / Math.PI;

export const MECHS_LIFT = [
  // ── L1 평행 승강대: 서보 팔과 초록 막대가 길이 같은(50) 평행사변형, 축 사이 30 → 윗판이 늘 수평
  {
    code: 'L1', group: 'lift', short: '평행 승강대', name: '기울지 않고 올라가는 승강대', stand: true,
    use: '물건을 쏟지 않고 들어 올릴 때 써요 (지게차, 휠체어 리프트)',
    range: [50, 130], rest: 130, rev: true,
    servo: { at: [0, 0], rot: 90 }, base: [0, 20], posts: [[-35, -25], [-35, -15]],
    bodies: {
      ground: { role: 'guide', sheets: [{ s: 'm6', L: 0, at: [-30, -25], a: 90 }] },
      crank: { role: 'drive', sheets: [{ s: 's7', L: 1, at: [-10, 0] }] },
      link: { role: 'guide', sheets: [{ s: 's7', L: 1, at: [0, 0] }] },
      table: { role: 'out', sheets: [{ s: 'mid', L: 2, at: [-30, 0] }, { s: 's8', L: 3, at: [30, 0], a: 90 }], bolts: [[30, 0], [30, 10]] },
    },
    joints: [
      ['ground', [-30, 0], 'link', [0, 0]],
      ['crank', [50, 0], 'table', [0, 0]],
      ['link', [50, 0], 'table', [-30, 0]],
    ],
    init: { deg: 90, link: [-30, 0, 90], table: [0, 50, 0] },
    steps: [
      { role: 'drive', text: '서보 팔이 위아래로 돌아요', at: ['crank', [0, 0]] },
      { role: 'guide', text: '길이가 똑같은 초록 막대가 나란히 따라 돌아요', at: ['link', [25, 0]] },
      { role: 'out', text: '그래서 판이 기울지 않고 올라가요', at: ['table', [30, 45]] },
    ],
    tips: [{ body: 'table', p: [30, 70] }],
    stat: (q) => [['올라간 높이', `${(q.table[0] + 32.1).toFixed(0)} mm`], ['기운 각도', `${Math.abs(deg(q.table[2])).toFixed(0)}°`]],
  },
  // ── L2 덤프트럭 짐칸: 뒤쪽 끝(왼쪽)을 축으로 긴 판이 돈다. 서보 팔 30 → 막대 60 → 짐칸의 축에서 50 되는 곳.
  //   서보 110° → 20° (90°) 에 짐칸 0° → 50°. 전달각 63° 이상. 처음(평평할 때)에는 서보 2° 에 짐칸 1° 쯤(중간은 1.2°) 움직여, 짐이 가장 무겁게 걸릴 때 힘이 덜 든다
  {
    code: 'L2', group: 'lift', short: '덤프 짐칸', name: '덤프트럭 짐칸 기울이기', stand: true,
    use: '짐을 쏟아 내릴 때 써요 (덤프트럭)',
    range: [20, 110], rest: 110, rev: true,
    servo: { at: [-45, 45], rot: 90 }, base: [5, 45], posts: [[-40, 0], [-20, 0]],
    bodies: {
      ground: { role: 'guide', sheets: [{ s: 's5', L: 0, at: [-40, 0] }] },
      crank: { role: 'drive', sheets: [{ s: 's5', L: 1, at: [-10, 0] }] },
      rod: { role: 'carry', sheets: [{ s: 's7', L: 2, at: [0, 0] }] },
      bed: { role: 'out', sheets: [{ s: 's12', L: 1, at: [0, -10], a: 90 }, { s: 'opt', L: 2, at: [0, 90] }], bolts: [[0, 90], [0, 100]] },
    },
    joints: [
      ['ground', [0, 0], 'bed', [0, 0]],
      ['crank', [30, 0], 'rod', [0, 0]],
      ['rod', [60, 0], 'bed', [0, 50]],
    ],
    init: { deg: 110, rod: [-55.3, 73.2, -22.8], bed: [0, 0, 0] },
    steps: [
      { role: 'drive', text: '서보 팔이 돌면서 막대를 밀어요', at: ['crank', [0, 0]] },
      { role: 'carry', text: '노란 막대가 짐칸 가운데를 밀어 올려요', at: ['rod', [30, 0]] },
      { role: 'fix', text: '뒤쪽 끝은 회색 판에 꽂혀 돌기만 해요', at: ['ground', [-20, 0]] },
      { role: 'out', text: '긴 짐칸이 기울어 짐이 쏟아져요', at: ['bed', [0, 80]] },
    ],
    tips: [{ body: 'bed', p: [0, 100] }],
    stat: (q) => [['짐칸 기운 각도', `${Math.max(0, -deg(q.bed[2])).toFixed(0)}°`]],
  },
  // ── L3 위로 올라가 눕는 문: 4절 링크 (서보 팔 60 · 아래 막대 30 · 문 위의 두 구멍 사이 60 = 문이 잇는 막대)
  //   서보 50° → -48° (98°) 에 문이 0° → 85° 로 눕는다. 전달각 49° 이상. 문 아래 끝은 닫힌 자리보다 내려가지 않고 올라가며,
  //   닫힌 문 면 바깥으로 튀어나오는 길이는 약 10 mm. 문 윗끝은 뒤(안쪽)로 넘어간다
  {
    code: 'L3', group: 'lift', short: '들창문', name: '위로 올라가 눕는 문', stand: true,
    use: '차고 문, 위로 올려 여는 수납장 문',
    range: [-48, 50], rest: 50, rev: true,
    servo: { at: [0, -20], rot: 270 }, base: [-10, 0], posts: [[-50, 0], [-25, 0]],
    bodies: {
      ground: { role: 'guide', sheets: [{ s: 'm6', L: 0, at: [-50, 0] }] },
      crank: { role: 'drive', sheets: [{ s: 's8', L: 1, at: [-10, 0] }] },
      rocker: { role: 'guide', sheets: [{ s: 's4', L: 1, at: [0, 0] }] },
      door: { role: 'out', sheets: [{ s: 'mid', L: 2, at: [0, -5] }] },
    },
    joints: [
      ['ground', [0, 0], 'rocker', [0, 0]],
      ['crank', [60, 0], 'door', [60, 0]],
      ['rocker', [30, 0], 'door', [0, -5]],
    ],
    init: { deg: 50, rocker: [0, 0, 135.6], door: [-21.5, 26, 0] },
    steps: [
      { role: 'drive', text: '서보 팔이 문 위쪽을 잡고 돌아요', at: ['crank', [30, 0]] },
      { role: 'guide', text: '짧은 초록 막대가 문 아래쪽을 이끌어요', at: ['rocker', [12, 0]] },
      { role: 'out', text: '선 문이 올라가며 뒤로 눕혀져요', at: ['door', [30, 0]] },
    ],
    tips: [{ body: 'door', p: [70, 0] }, { body: 'door', p: [0, 0] }],
    stat: (q) => [['문이 열린 각도', `${Math.abs(deg(q.door[2])).toFixed(0)}°`]],
  },
  // ── L4 가위 리프트 (후크만): X자 막대 100 두 개. 윗판 왼쪽 축을 긴 흔들 막대 70 이 거의 곧게 위로 이끌면
  //   (스콧 러셀 원리) 아랫발은 저절로 거의 옆으로만 움직인다. 윗판 오른쪽은 짧은 막대 50 으로 다른 X 막대에 매단다.
  //   서보 80° → 22° (58°) 에 32 mm 올라가고 윗판 기울기는 최대 2.1°. 흔들 막대 고정 축은 바닥판 왼쪽 밖이라 긴 고정 판(m6)을 내민다
  {
    code: 'L4', group: 'lift', short: '가위 리프트', name: 'X자 가위 리프트', stand: true,
    use: '높은 곳 일할 때 타는 가위 리프트',
    range: [22, 80], rest: 80, rev: true,
    servo: { at: [-35, 45], rot: 270 }, base: [25, 5], posts: [[-30, 0], [-20, 0], [90, -40], [90, -50]],
    bodies: {
      ground: { role: 'guide', sheets: [{ s: 's5', L: 0, at: [-40, 0] }, { s: 's4', L: 0, at: [90, -50], a: 90 }, { s: 'm6', L: 1, at: [100, -70], a: 90 }] },
      crank: { role: 'drive', sheets: [{ s: 's5', L: 1, at: [-10, 0] }] },
      rod: { role: 'drive', sheets: [{ s: 's8', L: 2, at: [0, 0] }] },
      x1: { role: 'carry', sheets: [{ s: 's12', L: 1, at: [0, 0] }] },
      x2: { role: 'carry', sheets: [{ s: 's12', L: 0, at: [0, 0] }] },
      rocker: { role: 'guide', sheets: [{ s: 's8', L: 2, at: [0, 0] }] },
      link: { role: 'guide', sheets: [{ s: 's7', L: 2, at: [0, 0] }] },
      deck: { role: 'out', sheets: [{ s: 's8', L: 1, at: [0, 0] }, { s: 's3', L: 2, at: [50, 0] }, { s: 'mid', L: 3, at: [60, 0], a: 90 }], bolts: [[60, 0], [50, 0]] },
    },
    joints: [
      ['ground', [0, 0], 'x1', [0, 0]],
      ['x1', [50, 0], 'x2', [50, 0]],
      ['x2', [100, 0], 'deck', [0, 0]],
      ['ground', [100, -70], 'rocker', [0, 0]],
      ['rocker', [70, 0], 'deck', [40, 0]],
      ['x1', [100, 0], 'link', [0, 0]],
      ['link', [50, 0], 'deck', [50, 60]],
      ['crank', [30, 0], 'rod', [0, 0]],
      ['rod', [70, 0], 'x1', [60, 0]],
    ],
    init: { deg: 80, x1: [0, 0, 54], x2: [2.3, 82.4, -57.1], rocker: [100, -70, 92.9], link: [58.8, 80.9, -24.4], deck: [56.5, -1.5, 2.1], rod: [-29.8, 74.5, -22] },
    steps: [
      { role: 'drive', text: '빨간 팔과 막대가 X자를 밀어 올려요', at: ['crank', [0, 0]] },
      { role: 'carry', text: '가운데가 묶인 X자 막대가 일어서요', at: ['x1', [50, 0]] },
      { role: 'guide', text: '긴 흔들 막대가 윗판을 위로 이끌어요', at: ['rocker', [35, 0]] },
      { role: 'out', text: '윗판은 거의 평평하게 높이 올라가요', at: ['deck', [60, 18]] },
    ],
    tips: [{ body: 'deck', p: [60, 45] }],
    stat: (q) => [['올라간 높이', `${(q.deck[0] - 56.4).toFixed(0)} mm`], ['윗판 기운 각도', `${Math.abs(deg(q.deck[2])).toFixed(1)}°`]],
  },
];
