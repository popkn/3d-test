import { compose } from '../motor1/engine.js';
// 여러 모터 링크 메커니즘 (단위 mm). 필드 뜻은 ../motor1/multi.js와 같고, use = 쓰임새. 바꾸면 반드시 engine.js의 checkAny로 다시 검사한다.
// W1~W3은 같은 '크랭크-흔들 팔' 단위를 compose로 여러 개 놓은 것, W4는 모터 두 개의 움직임을 팬터그래프에서 더한다.

// 받침은 놓는 자리마다 바닥판 구멍이 달라 단위마다 따로 준다
const on = (unit, support) => ({ ...unit, supports: [support] });
const ARM = { rod: 'push', arm: 'swing' };

// W1: 팔 끝(T)이 줄에 직각으로 60 mm 밀고 당긴다
const PUSH = {
  ground: {"S":[0,0],"P":[-35,50]},
  motors: [{"s":"S","c":"C","dir":[1,0]}],
  joints: [{"p":"Q","meet":["C",50,"P",40,-1]},{"p":"T","on":["P","Q",60]}],
  bars: [
    {"id":"rod","name":"커플러","a":"C","b":"Q","h":0,"part":"frame-s7-pcb","lvl":2,"pin":"C"},
    {"id":"arm","name":"미는 팔","a":"P","b":"T","h":0,"part":"frame-s7-pcb","lvl":1},
  ],
  hooks: [{"p":"Q","join":["rod","arm"],"lvl":2},{"p":"P","join":["arm","base:P"],"lvl":1}],
};

// W2: 받침(P)을 축으로 노 끝(T)이 앞뒤로 젓는다. 손잡이(Q)는 받침 안쪽
const OAR = {
  ground: {"S":[0,0],"P":[45,-40]},
  motors: [{"s":"S","c":"C","dir":[1,0]}],
  joints: [{"p":"Q","meet":["C",40,"P",50,-1]},{"p":"T","on":["P","Q",-60]}],
  bars: [
    {"id":"rod","name":"커플러","a":"C","b":"Q","h":0,"part":"frame-s5-pcb","lvl":2,"pin":"C"},
    {"id":"arm","name":"노","a":"Q","b":"P","h":0,"part":"frame-s12-pcb","lvl":1},
  ],
  hooks: [{"p":"Q","join":["rod","arm"],"lvl":2},{"p":"P","join":["arm","base:P"],"lvl":1}],
};

// W3: 가운데 (0,0)을 향해 턱 끝(T)이 반지름 10 ~ 70 mm를 오간다
const JAW = {
  ground: {"S":[-20,90],"P":[-55,40]},
  motors: [{"s":"S","c":"C","dir":[1,0]}],
  joints: [{"p":"Q","meet":["C",50,"P",40,1]},{"p":"T","on":["P","Q",60]}],
  bars: [
    {"id":"rod","name":"커플러","a":"C","b":"Q","h":0,"part":"frame-s7-pcb","lvl":2,"pin":"C"},
    {"id":"arm","name":"턱 팔","a":"P","b":"T","h":0,"part":"frame-s7-pcb","lvl":1},
  ],
  hooks: [{"p":"Q","join":["rod","arm"],"lvl":2},{"p":"P","join":["arm","base:P"],"lvl":1}],
};

export const LINKS_MULTI = [
  {
    code: 'W1', n: 3, name: '물결 밀기', what: '팔 세 개가 차례로 밀어 물결 만들기', use: '물건을 차례로 넘길 때 (연동 펌프 · 이송 장치)', out: ['T#1', 'T#2', 'T#3'],
    ...compose({ benches: [[-80,0],[80,0]], units: [
      { of: on(PUSH, {"id":"base:P","part":"frame-s7-pcb","at":[-35,5],"dir":[0,1],"posts":[0,60]}), at: [-70,-30], roles: ARM },
      { of: on(PUSH, {"id":"base:P","part":"frame-s4-pcb","at":[-35,30],"dir":[0,1],"posts":[0,30]}), at: [0,-30], roles: ARM },
      { of: on(PUSH, {"id":"base:P","part":"frame-s4-pcb","at":[-35,30],"dir":[0,1],"posts":[0,30]}), at: [70,-30], roles: ARM },
    ] }),
    steps: [['spin', '모터 세 개가 팔을 하나씩 맡아요'], ['push', '프레임이 팔을 밀고 당겨요'], ['swing', '팔 끝이 차례로 밀고 나와 물결이 돼요']],
    plays: [
      { id: 'wave', name: '물결', rate: [1, 1, 1], phase: [0, 240, 120] },
      { id: 'back', name: '거꾸로 물결', rate: [1, 1, 1], phase: [0, 120, 240] },
      { id: 'same', name: '한꺼번에', rate: [1, 1, 1], phase: [0, 0, 0] },
    ],
  },
  {
    code: 'W2', n: 6, name: '여섯 노 젓기', what: '양쪽 노 세 개씩을 박자 맞춰 젓기', use: '물 위에서 나아가거나 돌 때 (노 젓는 배)', out: ['T#1', 'T#2', 'T#3', 'T#4', 'T#5', 'T#6'],
    ...compose({ benches: [[-80,-60],[80,-60],[-80,60],[80,60]], units: [
      { of: on(OAR, {"id":"base:P","part":"frame-s7-pcb","at":[45,-40],"dir":[0,1],"posts":[10,55]}), turn: 3, at: [-90,-30], roles: ARM },
      { of: on(OAR, {"id":"base:P","part":"frame-s7-pcb","at":[45,-55],"dir":[0,1],"posts":[0,60]}), turn: 3, at: [0,-30], roles: ARM },
      { of: on(OAR, {"id":"base:P","part":"frame-s5-pcb","at":[45,-50],"dir":[0,1],"posts":[0,40]}), turn: 3, at: [90,-30], roles: ARM },
      { of: on(OAR, {"id":"base:P","part":"frame-s7-pcb","at":[45,-40],"dir":[0,1],"posts":[10,55]}), turn: 3, flip: true, at: [-90,30], roles: ARM },
      { of: on(OAR, {"id":"base:P","part":"frame-s7-pcb","at":[45,-55],"dir":[0,1],"posts":[0,60]}), turn: 3, flip: true, at: [0,30], roles: ARM },
      { of: on(OAR, {"id":"base:P","part":"frame-s5-pcb","at":[45,-50],"dir":[0,1],"posts":[0,40]}), turn: 3, flip: true, at: [90,30], roles: ARM },
    ] }),
    steps: [['spin', '모터 여섯 개가 노를 하나씩 맡아요'], ['push', '프레임이 노 손잡이를 밀고 당겨요'], ['swing', '노가 받침을 축으로 앞뒤로 저어요']],
    plays: [
      { id: 'same', name: '함께 젓기', rate: [1, 1, 1, 1, 1, 1], phase: [0, 0, 0, 0, 0, 0] },
      { id: 'wave', name: '물결 젓기', rate: [1, 1, 1, 1, 1, 1], phase: [0, 240, 120, 300, 180, 60] },
      { id: 'turn', name: '제자리 돌기', rate: [1, 1, 1, 1, 1, 1], phase: [0, 0, 0, 180, 180, 180] },
    ],
  },
  {
    code: 'W3', n: 4, name: '네 방향 물림', what: '턱 네 개가 가운데로 모여 물건 물기', use: '모양이 고르지 않은 재료를 물 때 (선반의 네 발 척)', out: ['T#1', 'T#2', 'T#3', 'T#4'],
    ...compose({ benches: [[-80,-60],[80,-60],[-80,60],[80,60]], units: [
      { of: on(JAW, {"id":"base:P","part":"frame-s7-pcb","at":[-55,25],"dir":[0,1],"posts":[0,60]}), at: [0,-20], roles: ARM },
      { of: on(JAW, {"id":"base:P","part":"frame-s3-pcb","at":[-75,40],"dir":[1,0],"posts":[0,10]}), turn: 1, at: [0,-20], roles: ARM },
      { of: on(JAW, {"id":"base:P","part":"frame-s3-pcb","at":[-55,40],"dir":[-1,0],"posts":[10,20]}), turn: 2, at: [0,-20], roles: ARM },
      { of: on(JAW, {"id":"base:P","part":"frame-s3-pcb","at":[-55,40],"dir":[-1,0],"posts":[10,20]}), turn: 3, at: [0,-20], roles: ARM },
    ] }),
    steps: [['spin', '모터 네 개가 턱을 하나씩 맡아요'], ['push', '프레임이 팔을 밀고 당겨요'], ['swing', '턱 끝 네 개가 가운데로 모였다 벌어져요']],
    plays: [
      { id: 'grip', name: '함께 물기', rate: [1, 1, 1, 1], phase: [0, 0, 0, 0] },
      { id: 'pair', name: '짝지어', rate: [1, 1, 1, 1], phase: [0, 180, 0, 180] },
      { id: 'turn', name: '차례로', rate: [1, 1, 1, 1], phase: [0, 270, 180, 90] },
      { id: 'two', name: '두 턱만', rate: [1, 0, 1, 0], phase: [0, 90, 0, 90] },
    ],
  },
  {
    code: 'W4', n: 2, name: '더해 그리기', what: '두 모터의 움직임을 더해 큰 무늬 그리기', use: '장식 무늬를 새길 때 (무늬 새기는 기계)', out: ['P', 'C'],
    ground: {"S":[40,-20],"S2":[-40,20],"P0":[5,-15]},
    motors: [{"s":"S","c":"C","dir":[-1,0],"tall":true},{"s":"S2","c":"C2","dir":[1,0]}],
    joints: [
      {"p":"H","meet":["C2",40,"P0",50,-1]},
      {"p":"O","on":["P0","H",30]},
      {"p":"D","meet":["O",50,"C",50,-1]},
      {"p":"B","on":["O","D",100]},
      {"p":"E","meet":["B",50,"C",50,-1]},
      {"p":"P","on":["B","E",100]},
    ],
    bars: [
      {"id":"cp2","name":"흔드는 커플러","a":"C2","b":"H","h":0,"part":"frame-s5-pcb","lvl":2,"pin":"C2"},
      {"id":"rk","name":"가운데 팔","a":"P0","b":"H","h":0,"part":"frame-s7-pcb","lvl":1},
      {"id":"ob","name":"긴 팔","a":"O","b":"B","h":0,"part":"frame-s12-pcb","lvl":2},
      {"id":"da","name":"짧은 팔","a":"C","b":"D","h":0,"part":"frame-s7-pcb","lvl":3,"pin":"C"},
      {"id":"ae","name":"받는 팔","a":"C","b":"E","h":0,"part":"frame-s7-pcb","lvl":4,"pin":"C"},
      {"id":"bp","name":"그리는 팔","a":"B","b":"P","h":0,"part":"frame-s12-pcb","lvl":3},
    ],
    hooks: [
      {"p":"H","join":["cp2","rk"],"lvl":2},
      {"p":"O","join":["ob","rk"],"lvl":2},
      {"p":"D","join":["da","ob"],"lvl":3},
      {"p":"B","join":["bp","ob"],"lvl":3},
      {"p":"E","join":["ae","bp"],"lvl":4},
      {"p":"P0","join":["rk","base:P0"],"lvl":1},
    ],
    supports: [{"id":"base:P0","part":"frame-s3-pcb","at":[5,-15],"dir":[0,1],"posts":[10,20]}],
    roles: { cp2: 'guide', rk: 'guide', da: 'push', ae: 'push2', ob: 'swing', bp: 'slide' },
    steps: [['spin', '모터 두 개가 따로 돌아요'], ['push', '첫째 모터의 핀이 작은 원을 그려요'], ['push2', '마주 보는 팔이 네모 모양을 지켜요'], ['guide', '둘째 모터가 가운데 점을 흔들어요'], ['swing', '긴 팔이 두 움직임을 함께 받아요'], ['slide', '끝이 두 움직임을 더한 큰 무늬를 그려요']],
    plays: [
      { id: 'same', name: '같은 박자', rate: [1, 1], phase: [0, 0] },
      { id: 'two', name: '두 배속', rate: [1, 2], phase: [0, 0] },
      { id: 'back', name: '거꾸로', rate: [1, -1], phase: [0, 0] },
      { id: 'big', name: '크게만', rate: [1, 0], phase: [0, 0] },
    ],
  },
];
