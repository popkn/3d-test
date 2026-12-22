// 홈(슬롯) · 캠 메커니즘 (모터 1개) — 설계값 (단위 mm). 바꾸면 반드시 motor1/engine.js의 check()로 다시 검사한다.
// 필드 뜻은 motor1/mechs.js와 같다. 더 있는 것:
//   motors.slotPin: 홈에 넣는 핀(서포트) 길이 · motors.cam: 편심 원판 자리
//   bolts: 볼트 + 너트로 조인 곳 { p, join: [위, 아래] } · slots: 홈 · cams: 원판을 감싸는 틀 · rails: 레일
// 홈 = 가운데 간격 15 mm로 나란한 막대 2개 (안쪽 틈 7 mm), 핀 = 서포트 (육각 맞변 5.5 · 대각 6.35 mm)

// 볼트 + 너트 목록: [점, 위 막대, 아래 막대]
const box = (list) => list.map(([p, up, low]) => ({ p, join: [up, low] }));

export const SLOTS = [
  {
    code: 'S1', n: 1, name: '빠른 되돌림', what: '갈 때는 천천히, 돌아올 때는 빠르게', use: '쇠를 깎는 기계(셰이퍼)가 깎을 땐 천천히, 돌아올 땐 빨리 움직일 때', out: ['U'],
    roles: { armA: 'swing', armB: 'swing', capIn: 'swing', capOut: 'swing' },
    steps: [['spin', '모터가 똑같은 빠르기로 돌아요'], ['swing', '핀이 홈 속을 미끄러지며 팔을 흔들어요. 한쪽으로는 천천히, 반대쪽으로는 빠르게 가요']],
    ground: { S: [0, 0], P: [0, -45] },
    motors: [{ s: 'S', c: 'C', dir: [1, 0], slotPin: 10 }],
    joints: [
      { p: 'U', slot: ['P', 'C', 7.5, 110] },
      { p: 'B0', rel: ['P', 'U', 0, 15] },
      { p: 'B1', rel: ['P', 'U', 110, 15] },
      { p: 'K1', rel: ['P', 'U', 10, 0] },
      { p: 'L1', rel: ['P', 'U', 10, 15] },
      { p: 'K2', rel: ['P', 'U', 80, 0] },
      { p: 'L2', rel: ['P', 'U', 80, 15] },
    ],
    bars: [
      { id: 'armA', name: '홈 팔 1', a: 'P', b: 'U', h: 0, part: 'frame-s12-pcb', lvl: 1 },
      { id: 'armB', name: '홈 팔 2', a: 'B0', b: 'B1', h: 0, part: 'frame-s12-pcb', lvl: 1 },
      { id: 'capIn', name: '안쪽 막음 막대', a: 'K1', b: 'L1', h: 15, part: 'frame-s7-pcb', lvl: 2 },
      { id: 'capOut', name: '바깥 막음 막대', a: 'K2', b: 'L2', h: 15, part: 'frame-s7-pcb', lvl: 2 },
    ],
    hooks: [{ p: 'P', join: ['armA', 'base'], lvl: 1 }],
    bolts: box([['K1', 'capIn', 'armA'], ['L1', 'capIn', 'armB'], ['K2', 'capOut', 'armA'], ['L2', 'capOut', 'armB']]),
    slots: [{ pin: 'C', walls: ['armA', 'armB'], ends: ['capIn', 'capOut'], pivot: 'P' }],
    supports: [{ id: 'base', part: 'frame-s7-pcb', at: [-5, -45], dir: [1, 0], posts: [40, 60] }],
  },
  {
    code: 'S2', n: 1, name: '홈으로 왕복', what: '도는 힘을 흔들림 없이 부드러운 왕복으로 (스카치 요크)', use: '밸브를 여닫는 장치나 시험 기계가 똑같은 박자로 왕복할 때', out: ['R3'],
    roles: { wallA: 'push', wallB: 'push', capTop: 'push', capBot: 'push', rodTop: 'slide', rodBot: 'slide' },
    steps: [['spin', '모터가 계속 돌아요'], ['push', '핀이 긴 홈 속을 오르내리며 홈을 옆으로 밀어요'], ['slide', '레일 두 곳이 잡아 줘서 앞뒤로만 부드럽게 왕복해요']],
    ground: { S: [-10, 0] },
    motors: [{ s: 'S', c: 'C', dir: [0, 1], slotPin: 10 }],
    joints: [
      { p: 'X', atz: ['C', 2.5] },                 // 홈 틀 가운데: 핀과 x가 같다
      { p: 'A0', add: ['X', -7.5, -35] },
      { p: 'A1', add: ['X', -7.5, 35] },
      { p: 'B0', add: ['X', 7.5, -35] },
      { p: 'B1', add: ['X', 7.5, 35] },
      { p: 'R1', add: ['X', 22.5, 35] },
      { p: 'R2', add: ['X', 32.5, 35] },
      { p: 'R3', add: ['X', 132.5, 35] },
      { p: 'Q1', add: ['X', -22.5, -35] },
      { p: 'Q2', add: ['X', -32.5, -35] },
      { p: 'Q3', add: ['X', -92.5, -35] },
    ],
    bars: [
      { id: 'wallA', name: '홈 막대 1', a: 'A0', b: 'A1', h: 0, part: 'frame-s8-pcb', lvl: 1 },
      { id: 'wallB', name: '홈 막대 2', a: 'B0', b: 'B1', h: 0, part: 'frame-s8-pcb', lvl: 1 },
      { id: 'capTop', name: '위 가로 막대', a: 'A1', b: 'B1', h: 0, part: 'frame-s7-pcb', lvl: 2 },
      { id: 'capBot', name: '아래 가로 막대', a: 'B0', b: 'A0', h: 0, part: 'frame-s7-pcb', lvl: 2 },
      { id: 'rodTop', name: '긴 밀대', a: 'R1', b: 'R3', h: 0, part: 'frame-s12-pcb', lvl: 1 },
      { id: 'rodBot', name: '짧은 밀대', a: 'Q1', b: 'Q3', h: 0, part: 'frame-s8-pcb', lvl: 1 },
    ],
    hooks: [],
    bolts: box([
      ['A1', 'capTop', 'wallA'], ['B1', 'capTop', 'wallB'], ['R1', 'capTop', 'rodTop'], ['R2', 'capTop', 'rodTop'],
      ['B0', 'capBot', 'wallB'], ['A0', 'capBot', 'wallA'], ['Q1', 'capBot', 'rodBot'], ['Q2', 'capBot', 'rodBot'],
    ]),
    slots: [{ pin: 'C', walls: ['wallA', 'wallB'], ends: ['capTop', 'capBot'] }],
    rails: [
      { bars: ['rodTop', 'capTop'], z: 37.5, side: -1, gates: [55], posts: [0, 20] },
      { bars: ['rodBot', 'capBot'], z: -32.5, side: 1, gates: [-75], posts: [15, 40] },
    ],
    supports: [],
  },
  {
    code: 'S3', n: 1, name: '편심 캠', what: '가운데를 벗어난 둥근 판이 네모 틀을 밀어 왕복', use: '재봉틀·펌프·엔진에서 둥근 캠으로 밀어 줄 때', out: ['TE'],
    roles: { fa: 'push', fb: 'push', rodTop: 'slide', rodBot: 'slide' },
    steps: [['spin', '모터가 둥근 판을 돌려요. 판은 가운데에서 14 mm 벗어나 있어요'], ['push', '둥근 판이 틀의 양쪽 벽을 번갈아 밀어요'], ['slide', '틀은 레일을 따라 앞뒤로 왕복해요']],
    ground: { S: [0, 0] },
    motors: [{ s: 'S', c: 'C', dir: [0, 1], cam: { at: [10, 10] } }],
    joints: [
      { p: 'D', rel: ['S', 'C', 10, 10] },        // 편심 원판 가운데
      { p: 'X', atz: ['D', 2.5] },                 // 틀 가운데: 원판과 x가 같다
      { p: 'A0', add: ['X', -25, -55] },
      { p: 'A1', add: ['X', -25, 55] },
      { p: 'B0', add: ['X', 25, -55] },
      { p: 'B1', add: ['X', 25, 55] },
      { p: 'TA', add: ['X', -25, 45] },
      { p: 'TB', add: ['X', 25, 45] },
      { p: 'TE', add: ['X', 85, 45] },
      { p: 'BB', add: ['X', 25, -45] },
      { p: 'BA', add: ['X', -25, -45] },
      { p: 'BE', add: ['X', -85, -45] },
    ],
    bars: [
      { id: 'fa', name: '틀 벽 1', a: 'A0', b: 'A1', h: 0, part: 'frame-s12-pcb', lvl: 2 },
      { id: 'fb', name: '틀 벽 2', a: 'B0', b: 'B1', h: 0, part: 'frame-s12-pcb', lvl: 2 },
      { id: 'rodTop', name: '위 밀대', a: 'TA', b: 'TE', h: 0, part: 'frame-s12-pcb', lvl: 1 },
      { id: 'rodBot', name: '아래 밀대', a: 'BB', b: 'BE', h: 0, part: 'frame-s12-pcb', lvl: 1 },
    ],
    hooks: [],
    bolts: box([['TA', 'fa', 'rodTop'], ['TB', 'fb', 'rodTop'], ['BA', 'fa', 'rodBot'], ['BB', 'fb', 'rodBot']]),
    cams: [{ pin: 'C', walls: ['fa', 'fb'], ends: ['rodTop', 'rodBot'] }],
    rails: [
      { bars: ['rodTop'], z: 47.5, side: -1, gates: [55], posts: [0, 20] },
      { bars: ['rodBot'], z: -42.5, side: 1, gates: [-55], posts: [15, 45] },
    ],
    supports: [],
  },
];
