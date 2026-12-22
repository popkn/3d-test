// 모터 1개 메커니즘 7종 — 설계값 (단위 mm). 바꾸면 반드시 node tools/check-motor1.mjs 로 다시 검사한다.
// ground: 고정점 · joints: 점을 푸는 순서 · bars: 움직이는 프레임(h = a점이 첫 구멍에서 몇 mm) · hooks: 후크 S35(2장) · supports: 받침
// roles: 프레임마다 전하는 힘의 종류(색) · out: 끝 화살표를 붙일 점
export const MECHS = [
  {
    code: 'A1', group: 'A', name: '흔들기', what: '계속 도는 힘을 왔다 갔다 흔드는 힘으로', hand: '손목을 좌우로 흔들 때', out: 'T',
    roles: {"rod":"push","arm":"swing"},
    steps: [["spin","모터가 계속 돌아요"],["push","프레임이 밀고 당겨요"],["swing","팔이 좌우로 흔들려요"]],
    ground: {"S":[-30,0],"P":[40,0]},
    joints: [
      {"p":"Q","meet":["C",60,"P",40,1]},
      {"p":"T","on":["P","Q",70]},
    ],
    bars: [
      {"id":"rod","a":"C","b":"Q","h":0,"part":"frame-s7-pcb","lvl":2,"pin":true},
      {"id":"arm","a":"P","b":"T","h":0,"part":"frame-s8-pcb","lvl":1},
    ],
    hooks: [
      {"p":"Q","join":["rod","arm"],"lvl":2},
      {"p":"P","join":["arm","base"],"lvl":1},
    ],
    supports: [{"id":"base","part":"frame-s7-pcb","at":[10,0],"dir":[1,0],"posts":[5,45]}],
  },
  {
    code: 'A2', group: 'A', name: '곧게 밀기', what: '도는 힘을 앞뒤로 곧게 미는 힘으로', hand: '힘줄을 당기고 밀 때', out: 'X',
    roles: {"rod":"push","slide":"slide"},
    steps: [["spin","모터가 계속 돌아요"],["push","프레임이 밀고 당겨요"],["slide","레일 안에서 앞뒤로만 움직여요"]],
    ground: {"S":[-60,10]},
    joints: [
      {"p":"X","slide":["C",60,7.5,1]},
      {"p":"Y","add":["X",110,0]},
    ],
    bars: [
      {"id":"rod","a":"C","b":"X","h":0,"part":"frame-s7-pcb","lvl":2,"pin":true},
      {"id":"slide","a":"X","b":"Y","h":0,"part":"frame-s12-pcb","lvl":1},
    ],
    hooks: [
      {"p":"X","join":["rod","slide"],"lvl":2},
    ],
    supports: [],
    rail: {"bar":"slide","z":7.5,"gates":[35,65],"side":-1},
  },
  {
    code: 'A3', group: 'A', name: '나란히', what: '판이 기울지 않게 옮기기', hand: '손목을 수평으로 둔 채 팔을 옮길 때', out: 'T1',
    roles: {"rod":"push","arm1":"swing","arm2":"guide","tray":"slide"},
    steps: [["spin","모터가 계속 돌아요"],["push","프레임이 밀고 당겨요"],["swing","팔이 흔들려요"],["guide","똑같은 팔이 각도를 맞춰요"],["slide","판이 기울지 않고 옮겨져요"]],
    ground: {"S":[-50,0],"P1":[20,0],"P2":[60,0]},
    joints: [
      {"p":"Q","meet":["C",60,"P1",40,-1]},
      {"p":"T1","on":["P1","Q",70]},
      {"p":"T2","add":["T1",40,0]},
    ],
    bars: [
      {"id":"rod","a":"C","b":"Q","h":0,"part":"frame-s7-pcb","lvl":2,"pin":true},
      {"id":"arm1","a":"P1","b":"T1","h":0,"part":"frame-s8-pcb","lvl":1},
      {"id":"arm2","a":"P2","b":"T2","h":0,"part":"frame-s8-pcb","lvl":1},
      {"id":"tray","a":"T1","b":"T2","h":0,"part":"frame-s5-pcb","lvl":2},
    ],
    hooks: [
      {"p":"Q","join":["rod","arm1"],"lvl":2},
      {"p":"P1","join":["arm1","base"],"lvl":1},
      {"p":"P2","join":["arm2","base"],"lvl":1},
      {"p":"T1","join":["tray","arm1"],"lvl":2},
      {"p":"T2","join":["tray","arm2"],"lvl":2},
    ],
    supports: [{"id":"base","part":"frame-s7-pcb","at":[20,0],"dir":[1,0],"posts":[15,55]}],
  },
  {
    code: 'A4', group: 'A', name: '곧은 길', what: '레일 없이 거의 곧게 가기', hand: '손끝을 책상 위로 곧게 그을 때', out: 'T',
    roles: {"leg":"slide","guide":"guide"},
    steps: [["spin","모터가 계속 돌아요"],["guide","짧은 팔이 가운데를 잡아요"],["slide","끝이 곧게 갔다가 둥글게 돌아와요"]],
    ground: {"S":[-20,0],"P":[40,0]},
    joints: [
      {"p":"Q","meet":["C",40,"P",50,1]},
      {"p":"T","on":["C","Q",110]},
    ],
    bars: [
      {"id":"leg","a":"C","b":"T","h":0,"part":"frame-s12-pcb","lvl":2,"pin":true},
      {"id":"guide","a":"P","b":"Q","h":0,"part":"frame-s7-pcb","lvl":1},
    ],
    hooks: [
      {"p":"Q","join":["leg","guide"],"lvl":2},
      {"p":"P","join":["guide","base"],"lvl":1},
    ],
    supports: [{"id":"base","part":"frame-s7-pcb","at":[40,-15],"dir":[0,1],"posts":[0,50]}],
  },
  {
    code: 'B1', group: 'B', name: '집게', what: '손가락 두 개가 반대로 움직여 집기', hand: '엄지와 검지로 집을 때', out: 'T2',
    roles: {"rod":"push","jaw1":"swing","link":"push2","jaw2":"slide"},
    steps: [["spin","모터가 계속 돌아요"],["push","프레임이 밀고 당겨요"],["swing","첫째 손가락이 움직여요"],["push2","짧은 프레임이 힘을 반대로 넘겨요"],["slide","둘째 손가락이 반대로 움직여요"]],
    ground: {"S":[40,-40],"P1":[0,15],"P2":[-30,-5]},
    joints: [
      {"p":"E","meet":["C",55,"P1",60,1]},
      {"p":"B","on":["P1","E",10]},
      {"p":"A","meet":["B",30,"P2",10,-1]},
      {"p":"T1","on":["P1","E",-50]},
      {"p":"T2","on":["P2","A",70]},
    ],
    bars: [
      {"id":"jaw1","a":"P1","b":"T1","h":60,"part":"frame-s12-pcb","lvl":1},
      {"id":"jaw2","a":"P2","b":"T2","h":0,"part":"frame-s8-pcb","lvl":1},
      {"id":"link","a":"A","b":"B","h":0,"part":"frame-s4-pcb","lvl":2},
      {"id":"rod","a":"C","b":"E","h":0,"part":"frame-s7-pcb","lvl":2,"pin":true},
    ],
    hooks: [
      {"p":"P2","join":["jaw2","base:P2"],"lvl":1},
      {"p":"P1","join":["jaw1","base:P1"],"lvl":1},
      {"p":"E","join":["rod","jaw1"],"lvl":2},
      {"p":"A","join":["link","jaw2"],"lvl":2},
      {"p":"B","join":["link","jaw1"],"lvl":2},
    ],
    supports: [{"id":"base:P1","part":"frame-s7-pcb","at":[-15,15],"dir":[1,0],"posts":[0,60]},{"id":"base:P2","part":"frame-s7-pcb","at":[-40,-5],"dir":[1,0],"posts":[0,55]}],
  },
  {
    code: 'B2', group: 'B', name: '꽉 쥐기', what: '끝에서 천천히, 대신 세게 누르고 버티기', hand: '물건을 꽉 쥐고 있을 때', out: 'T',
    roles: {"rod":"push","knee1":"push2","knee2":"push2","lever":"swing"},
    steps: [["spin","모터가 계속 돌아요"],["push","프레임이 밀고 당겨요"],["push2","접힌 두 프레임이 무릎처럼 펴져요"],["swing","다 펴질 때 팔이 거의 멈추며 세게 눌러요"]],
    ground: {"S":[-60,-30],"A":[-10,-15],"P":[0,45]},
    joints: [
      {"p":"H","meet":["C",45,"A",40,-1]},
      {"p":"K","on":["A","H",-30],"dead":true},
      {"p":"B","meet":["K",30,"P",40,-1]},
      {"p":"T","on":["P","B",70]},
    ],
    bars: [
      {"id":"knee1","a":"A","b":"K","h":40,"part":"frame-s8-pcb","lvl":1},
      {"id":"knee2","a":"K","b":"B","h":0,"part":"frame-s4-pcb","lvl":2},
      {"id":"lever","a":"P","b":"B","h":0,"part":"frame-s8-pcb","lvl":1},
      {"id":"rod","a":"C","b":"H","h":0,"part":"frame-s7-pcb","lvl":2,"pin":true},
    ],
    hooks: [
      {"p":"A","join":["knee1","base:A"],"lvl":1},
      {"p":"P","join":["lever","base:P"],"lvl":1},
      {"p":"H","join":["rod","knee1"],"lvl":2},
      {"p":"K","join":["knee2","knee1"],"lvl":2},
      {"p":"B","join":["knee2","lever"],"lvl":2},
    ],
    supports: [{"id":"base:A","part":"frame-s7-pcb","at":[-25,-15],"dir":[1,0],"posts":[0,30]},{"id":"base:P","part":"frame-s7-pcb","at":[-15,45],"dir":[1,0],"posts":[0,60]}],
  },
  {
    code: 'B3', group: 'B', name: '손가락', what: '세 마디가 함께 굽혀지기', hand: '손가락을 구부릴 때', out: 'Tip',
    roles: {"rod":"push","prox":"swing","mid":"push2","dist":"slide","t1":"guide","t2":"guide"},
    steps: [["spin","모터가 계속 돌아요"],["push","프레임이 밀고 당겨요"],["swing","첫째 마디가 굽혀요"],["guide","힘줄이 뒤에서 잡아당겨요"],["push2","가운데 마디가 따라 굽혀요"],["slide","끝 마디가 가장 많이 굽혀요"]],
    ground: {"S":[0,-10],"P":[55,25],"G":[55,0],"H":[75,5],"A1":[75,-5],"A2":[75,-15]},
    joints: [
      {"p":"Q","meet":["C",40,"P",60,1]},
      {"p":"J1","on":["P","Q",-40]},
      {"p":"K","meet":["G",45,"J1",20,1]},
      {"p":"J2","on":["J1","K",-35]},
      {"p":"M","meet":["H",50,"J2",20,1]},
      {"p":"Tip","on":["J2","M",-20]},
    ],
    bars: [
      {"id":"rod","name":"커플러","a":"C","b":"Q","h":0,"part":"frame-s5-pcb","lvl":2,"pin":true},
      {"id":"prox","name":"첫째 마디","a":"P","b":"J1","h":70,"part":"frame-s12-pcb","lvl":1},
      {"id":"mid","name":"가운데 마디","a":"J1","b":"J2","h":20,"part":"frame-s7-pcb","lvl":0},
      {"id":"t1","name":"힘줄 1","a":"G","b":"K","h":5,"part":"frame-s7-pcb","lvl":-1},
      {"id":"dist","name":"끝 마디","a":"J2","b":"Tip","h":20,"part":"frame-s5-pcb","lvl":1},
      {"id":"t2","name":"힘줄 2","a":"H","b":"M","h":0,"part":"frame-s7-pcb","lvl":2},
      {"id":"plate","name":"고정 판","a":"H","b":"A1","h":0,"part":"frame-s3-pcb","lvl":1},
    ],
    hooks: [
      {"p":"Q","join":["rod","prox"],"lvl":2},
      {"p":"P","join":["prox","sup"],"lvl":1},
      {"p":"J1","join":["prox","mid"],"lvl":1},
      {"p":"K","join":["mid","t1"],"lvl":0},
      {"p":"G","join":["sup","t1"],"lvl":0},
      {"p":"J2","join":["dist","mid"],"lvl":1},
      {"p":"H","join":["t2","plate"],"lvl":2},
      {"p":"M","join":["t2","dist"],"lvl":2},
      {"p":"A1","join":["plate","sup2"],"lvl":1},
      {"p":"A2","join":["plate","sup2"],"lvl":1},
    ],
    supports: [{"id":"sup","part":"frame-s7-pcb","at":[55,55],"dir":[0,-1],"posts":[0,20]},{"id":"sup2","part":"frame-s5-pcb","at":[75,-45],"dir":[0,1],"posts":[0,10]}],
  },
];
export const GROUPS = [['A', '기본 움직임'], ['B', '손 움직임']];
export const BY_CODE = Object.fromEntries(MECHS.map((m) => [m.code, m]));
// 겹침 검사(tools/check-overlap.mjs)에서 끼워지는 짝: 후크 ↔ 막대, 휠가이드 ↔ 모터 축. 후크와 다른 막대 사이는 tools/check-motor1.mjs가 본다.
export const TRACK = {
  allowedPairs: [['wheel-guide-30-nylon', 'dc-motor-130-rs'], ...['s3', 's4', 's5', 's7', 's8', 's12'].map((k) => ['s-hook-35', `frame-${k}-pcb`])],
};
