import { BY_CODE as ONE } from './mechs.js';
import { compose } from './engine.js';
// 모터 2~6개 메커니즘 — 설계값 (단위 mm). 바꾸면 반드시 node tools/check-motor1.mjs 로 다시 검사한다.
// 필드 뜻은 mechs.js와 같다. 더 있는 것:
//   motors: 모터 자리(engine.js motorsOf) · sync: 한 프레임에 같이 걸려 늘 같은 각으로 도는 모터
//   units + benches: 검사를 마친 작은 메커니즘을 여러 개 놓아 만든 것 (engine.js compose)
//   plays: 박자 고르기 { id, name, rate: 모터마다 빠르기 배수(0 = 멈춤), phase: 모터마다 시작 각 }
//          뒤집어 놓은 모터는 거울처럼 반대로 돈다 → rate · phase는 뒤집기 전 기준

const TILT = {
  ground: { S: [-30, -40], S2: [40, -40], P: [-75, 55] },
  motors: [
    { s: 'S', c: 'C', dir: [-1, 0], tall: true },
    { s: 'S2', c: 'C2', dir: [1, 0], tall: true },
  ],
  joints: [
    { body: {pts: {M: 0, E1: 20, E2: 110}, links: [['M', 'P', 60], ['E1', 'C', 100], ['E2', 'C2', 100]], guess: [-15, 55, 0]} },
  ],
  bars: [
    { id: 'rod1', a: 'C', b: 'E1', h: 0, part: 'frame-s12-pcb', lvl: 3, pin: 'C' },
    { id: 'rod2', a: 'C2', b: 'E2', h: 0, part: 'frame-s12-pcb', lvl: 3, pin: 'C2' },
    { id: 'arm', a: 'P', b: 'M', h: 0, part: 'frame-s7-pcb', lvl: 1 },
    { id: 'plate', a: 'M', b: 'E2', h: 0, part: 'frame-s12-pcb', lvl: 2 },
  ],
  hooks: [
    { p: 'E1', join: ['rod1', 'plate'], lvl: 3 },
    { p: 'E2', join: ['rod2', 'plate'], lvl: 3 },
    { p: 'M', join: ['plate', 'arm'], lvl: 2 },
    { p: 'P', join: ['arm', 'base'], lvl: 1 },
  ],
  supports: [
    { id: 'base', part: 'frame-s3-pcb', at: [-75, 35], dir: [0, 1], posts: [0, 10] },
  ],
};

const PINCH = {
  ground: { S: [-70, -20], P1: [-25, -35], S2: [70, -20], P2: [25, -35] },
  motors: [
    { s: 'S', c: 'C', dir: [0, 1] },
    { s: 'S2', c: 'C2', dir: [0, 1], flip: true },
  ],
  joints: [
    { p: 'Q1', meet: ['C', 40, 'P1', 40, 1] },
    { p: 'T1', on: ['P1', 'Q1', 70] },
    { p: 'Q2', meet: ['C2', 40, 'P2', 40, -1] },
    { p: 'T2', on: ['P2', 'Q2', 70] },
  ],
  bars: [
    { id: 'rod1', a: 'C', b: 'Q1', h: 0, part: 'frame-s5-pcb', lvl: 2, pin: 'C' },
    { id: 'f1', a: 'P1', b: 'T1', h: 0, part: 'frame-s8-pcb', lvl: 1 },
    { id: 'rod2', a: 'C2', b: 'Q2', h: 0, part: 'frame-s5-pcb', lvl: 2, pin: 'C2' },
    { id: 'f2', a: 'P2', b: 'T2', h: 0, part: 'frame-s8-pcb', lvl: 1 },
  ],
  hooks: [
    { p: 'Q1', join: ['rod1', 'f1'], lvl: 2 },
    { p: 'Q2', join: ['rod2', 'f2'], lvl: 2 },
    { p: 'P1', join: ['f1', 'base:P1'], lvl: 1 },
    { p: 'P2', join: ['f2', 'base:P2'], lvl: 1 },
  ],
  supports: [
    { id: 'base:P1', part: 'frame-s4-pcb', at: [-45, -35], dir: [1, 0], posts: [0, 30] },
    { id: 'base:P2', part: 'frame-s4-pcb', at: [15, -35], dir: [1, 0], posts: [0, 30] },
  ],
};

const FINGER2 = {
  ground: { S: [-60, -10], S2: [-20, -50], P: [5, 15] },
  motors: [
    { s: 'S', c: 'C', dir: [0, -1] },
    { s: 'S2', c: 'C2', dir: [1, 0], tall: true },
  ],
  joints: [
    { p: 'Q', meet: ['C', 55, 'P', 50, 1] },
    { p: 'J', on: ['P', 'Q', -50] },
    { p: 'T1', on: ['P', 'Q', -50] },
    { p: 'K', meet: ['C2', 70, 'J', 50, -1] },
    { p: 'T', on: ['J', 'K', 70] },
  ],
  bars: [
    { id: 'rod1', a: 'C', b: 'Q', h: 0, part: 'frame-s7-pcb', lvl: 2, pin: 'C' },
    { id: 'prox', a: 'P', b: 'T1', h: 50, part: 'frame-s12-pcb', lvl: 1 },
    { id: 'rod2', a: 'C2', b: 'K', h: 0, part: 'frame-s8-pcb', lvl: 3, pin: 'C2' },
    { id: 'dist', a: 'J', b: 'T', h: 0, part: 'frame-s8-pcb', lvl: 2 },
  ],
  hooks: [
    { p: 'Q', join: ['rod1', 'prox'], lvl: 2 },
    { p: 'J', join: ['dist', 'prox'], lvl: 2 },
    { p: 'K', join: ['rod2', 'dist'], lvl: 3 },
    { p: 'P', join: ['prox', 'base:P'], lvl: 1 },
  ],
  supports: [
    { id: 'base:P', part: 'frame-s5-pcb', at: [5, 15], dir: [0, 1], posts: [30, 40] },
  ],
};

const PLATE3 = {
  ground: { S: [20, -30], S2: [70, -20], S3: [-40, 50] },
  motors: [
    { s: 'S', c: 'C', dir: [1, 0], tall: false },
    { s: 'S2', c: 'C2', dir: [0, -1], tall: false },
    { s: 'S3', c: 'C3', dir: [-1, 0] },
  ],
  joints: [
    { body: {pts: {M: 0, E1: 20, E2: 110}, links: [['M', 'C3', 55], ['E1', 'C', 90], ['E2', 'C2', 80]], guess: [15, 50, 0]} },
  ],
  bars: [
    { id: 'rod1', a: 'C', b: 'E1', h: 0, part: 'frame-s12-pcb', lvl: 2, pin: 'C' },
    { id: 'rod2', a: 'C2', b: 'E2', h: 0, part: 'frame-s12-pcb', lvl: 2, pin: 'C2' },
    { id: 'rod3', a: 'C3', b: 'M', h: 0, part: 'frame-s7-pcb', lvl: 2, pin: 'C3' },
    { id: 'plate', a: 'M', b: 'E2', h: 0, part: 'frame-s12-pcb', lvl: 1 },
  ],
  hooks: [
    { p: 'E1', join: ['rod1', 'plate'], lvl: 2 },
    { p: 'E2', join: ['rod2', 'plate'], lvl: 2 },
    { p: 'M', join: ['rod3', 'plate'], lvl: 2 },
  ],
  supports: [],
};

const LEG = {
  ground: { S: [60, 30], P: [60, -30] },
  motors: [
    { s: 'S', c: 'C', dir: [-1, 0] },
  ],
  joints: [
    { p: 'Q', meet: ['C', 40, 'P', 50, 1] },
    { p: 'T', on: ['C', 'Q', 110] },
  ],
  bars: [
    { id: 'leg', a: 'C', b: 'T', h: 0, part: 'frame-s12-pcb', lvl: 2, pin: true },
    { id: 'guide', a: 'P', b: 'Q', h: 0, part: 'frame-s7-pcb', lvl: 1 },
  ],
  hooks: [
    { p: 'Q', join: ['leg', 'guide'], lvl: 2 },
    { p: 'P', join: ['guide', 'base'], lvl: 1 },
  ],
  supports: [
    { id: 'base', part: 'frame-s7-pcb', at: [30, -30], dir: [1, 0], posts: [5, 15] },
  ],
};

const FINGER1 = {
  ground: { S: [-60, -40], P: [-55, 40] },
  motors: [
    { s: 'S', c: 'C', dir: [1, 0] },
  ],
  joints: [
    { p: 'Q', meet: ['C', 50, 'P', 60, -1] },
    { p: 'T', on: ['P', 'Q', 70] },
  ],
  bars: [
    { id: 'rod', a: 'C', b: 'Q', h: 0, part: 'frame-s7-pcb', lvl: 2, pin: true },
    { id: 'arm', a: 'P', b: 'T', h: 0, part: 'frame-s8-pcb', lvl: 1 },
  ],
  hooks: [
    { p: 'Q', join: ['rod', 'arm'], lvl: 2 },
    { p: 'P', join: ['arm', 'base'], lvl: 1 },
  ],
  supports: [
    { id: 'base', part: 'frame-s7-pcb', at: [-55, -5], dir: [0, 1], posts: [0, 60] },
  ],
};

// 그림 그리기: 크랭크 두 개가 긴 프레임 두 개의 만나는 점을 움직인다 (다섯 마디 링크)
const DRAW = {
  ground: { S: [-40, 20], S2: [40, 20] },
  motors: [
    { s: 'S', c: 'C', dir: [1, 0] },
    { s: 'S2', c: 'C2', dir: [1, 0], tall: true },
  ],
  joints: [
    { p: 'T', meet: ['C', 70, 'C2', 70, 1] },
  ],
  bars: [
    { id: 'rod1', a: 'C', b: 'T', h: 0, part: 'frame-s8-pcb', lvl: 2, pin: 'C' },
    { id: 'rod2', a: 'C2', b: 'T', h: 0, part: 'frame-s8-pcb', lvl: 3, pin: 'C2' },
  ],
  hooks: [
    { p: 'T', join: ['rod2', 'rod1'], lvl: 3 },
  ],
  supports: [],
};

// 판 옮기기: 크랭크 두 개가 한 프레임을 같이 돌린다
const DOUBLE = {
  sync: true,
  ground: { S: [-40, 0], S2: [40, 0] },
  motors: [
    { s: 'S', c: 'C', dir: [1, 0] },
    { s: 'S2', c: 'C2', dir: [1, 0] },
  ],
  joints: [
    { p: 'T', add: ['C2', 30, 0] },
  ],
  bars: [
    { id: 'plate', a: 'C', b: 'T', h: 0, part: 'frame-s12-pcb', lvl: 2, pin: ['C', 'C2'] },
  ],
  hooks: [],
  supports: [],
};

const fingerRoles = { rod1: 'push', prox: 'swing', rod2: 'push2', dist: 'slide' };
const thumbRoles = { rod: 'guide', arm: 'guide' };
const place = (of, list, roles) => list.map(([turn, flip, x, z]) => ({ of, turn, flip, at: [x, z], roles }));
const legs = (rows) => rows.flatMap((z) => place(LEG, [[0, false, 0, z], [0, true, 0, z]], { leg: 'slide', guide: 'guide' }));
const all = (n, v) => Array(n).fill(v);
const CURL = 105;   // 둘째 모터를 이만큼 앞서 돌리면 두 마디가 같이 굽는다

export const MULTI = [
  {
    code: 'C1', n: 2, name: '힘 합치기', what: '모터 두 개가 한 프레임을 같이 돌려 힘이 두 배', hand: '무거운 판을 기울이지 않고 들어 옮길 때', out: ['T'],
    ...DOUBLE, roles: { plate: 'slide' },
    steps: [['spin', '모터 두 개가 같이 돌아요'], ['slide', '두 힘이 한 프레임에 모여요. 판은 기울지 않고 둥글게 움직여요']],
    plays: [{ id: 'same', name: '같이 돌리기', rate: [1, 1], phase: [0, 0] }],
  },
  {
    code: 'C2', n: 2, name: '판 기울이기', what: '박자가 같으면 밀고, 반대면 기울이기', hand: '손목을 밀고 기울일 때', out: ['E1', 'E2'],
    ...TILT, roles: { rod1: 'push', rod2: 'push2', plate: 'slide', arm: 'guide' },
    steps: [['spin', '모터 두 개가 따로 돌아요'], ['push', '한쪽 끝을 밀어요'], ['push2', '다른 쪽 끝을 밀어요'], ['guide', '팔이 옆으로 못 가게 잡아요'], ['slide', '두 힘이 더해져 판이 움직여요']],
    plays: [
      { id: 'same', name: '같은 박자', rate: [1, 1], phase: [0, 0] },
      { id: 'anti', name: '반대 박자', rate: [1, 1], phase: [0, 180] },
      { id: 'free', name: '따로', rate: [1, 1.25], phase: [0, 0] },
    ],
  },
  {
    code: 'C3', n: 2, name: '그림 그리기', what: '두 모터의 빠르기와 박자로 끝점의 길 바꾸기', hand: '손끝으로 그림을 그릴 때', out: ['T'],
    ...DRAW, roles: { rod1: 'push', rod2: 'push2' },
    steps: [['spin', '모터 두 개가 따로 돌아요'], ['push', '왼쪽 프레임이 밀어요'], ['push2', '오른쪽 프레임이 밀어요'], ['slide', '만나는 점이 그림을 그려요']],
    plays: [
      { id: 'same', name: '같은 박자', rate: [1, 1], phase: [0, 0] },
      { id: 'anti', name: '거꾸로', rate: [1, -1], phase: [0, 90] },
      { id: 'two', name: '두 배속', rate: [1, 2], phase: [0, 0] },
      { id: 'flower', name: '꽃 모양', rate: [2, -3], phase: [0, 0] },
    ],
  },
  {
    code: 'D1', n: 2, name: '두 손가락 집기', what: '엄지와 검지를 모터가 하나씩 맡기', hand: '엄지와 검지로 집을 때', out: ['T1', 'T2'],
    ...PINCH, roles: { rod1: 'push', f1: 'swing', rod2: 'push2', f2: 'slide' },
    steps: [['spin', '모터 두 개가 따로 돌아요'], ['push', '왼쪽을 밀고 당겨요'], ['swing', '왼쪽 손가락이 움직여요'], ['push2', '오른쪽을 밀고 당겨요'], ['slide', '오른쪽 손가락이 움직여요']],
    plays: [
      { id: 'same', name: '같이 집기', rate: [1, 1], phase: [0, 0] },
      { id: 'left', name: '왼쪽만', rate: [1, 0], phase: [0, 0] },
      { id: 'right', name: '오른쪽만', rate: [0, 1], phase: [0, 0] },
      { id: 'anti', name: '번갈아', rate: [1, 1], phase: [0, 180] },
    ],
  },
  {
    code: 'D2', n: 2, name: '마디 따로 손가락', what: '두 마디를 모터가 하나씩 굽히기', hand: '손가락 마디를 따로 굽힐 때', out: ['T'],
    ...FINGER2, roles: fingerRoles,
    steps: [['spin', '모터 두 개가 따로 돌아요'], ['push', '첫째 프레임이 밀고 당겨요'], ['swing', '첫째 마디가 굽혀요'], ['push2', '둘째 프레임이 밀고 당겨요'], ['slide', '끝 마디가 굽혀요']],
    plays: [
      { id: 'curl', name: '같이 굽히기', rate: [1, 1], phase: [0, CURL] },
      { id: 'prox', name: '첫 마디만', rate: [1, 0], phase: [0, 0] },
      { id: 'dist', name: '끝 마디만', rate: [0, 1], phase: [0, 0] },
    ],
  },
  {
    code: 'E1', n: 3, name: '세 방향 판', what: '판 하나를 밀고, 기울이고, 옆으로 옮기기', hand: '손목을 세 방향으로 움직일 때', out: ['E2'],
    ...PLATE3, roles: { rod1: 'push', rod2: 'push2', rod3: 'guide', plate: 'slide' },
    steps: [['spin', '모터 세 개가 따로 돌아요'], ['push', '한쪽을 밀어요'], ['push2', '다른 쪽을 밀어요'], ['guide', '옆에서 밀어요'], ['slide', '세 힘이 더해져 판이 움직여요']],
    plays: [
      { id: 'move', name: '밀기', rate: [1, 1, 0], phase: [0, 0, 90] },
      { id: 'tilt', name: '기울이기', rate: [1, 1, 0], phase: [0, 180, 90] },
      { id: 'side', name: '옆으로', rate: [0, 0, 1], phase: [0, 0, 0] },
      { id: 'all', name: '모두', rate: [1, 1.25, 0.75], phase: [0, 0, 0] },
    ],
  },
  {
    code: 'E2', n: 3, name: '손가락과 엄지', what: '두 마디 손가락과 엄지가 마주 보기', hand: '엄지를 맞대고 잡을 때', out: ['T#1', 'T#2'],
    ...compose({ benches: [[0, 0], [0, 120]], units: [...place(FINGER2, [[1, false, -20, 10]], fingerRoles), ...place(ONE.A1, [[3, false, -40, 130]], thumbRoles)] }),
    steps: [['spin', '모터 세 개가 따로 돌아요'], ['push', '첫째 프레임이 밀어요'], ['swing', '첫째 마디가 굽혀요'], ['push2', '둘째 프레임이 밀어요'], ['slide', '끝 마디가 굽혀요'], ['guide', '엄지가 맞은편에서 와요']],
    plays: [
      { id: 'grip', name: '같이 잡기', rate: [1, 1, 1], phase: [0, CURL, 0] },
      { id: 'finger', name: '손가락만', rate: [1, 1, 0], phase: [0, CURL, 0] },
      { id: 'thumb', name: '엄지만', rate: [0, 0, 1], phase: [0, CURL, 0] },
    ],
  },
  {
    code: 'F1', n: 4, name: '네 발 걷기', what: '발마다 모터 하나, 박자로 걸음 바꾸기', hand: '네 발 로봇이 걸을 때', out: all(4).map((_, i) => `T#${i + 1}`),
    ...compose({ benches: [[0, 0], [0, 120]], units: legs([0, 120]) }),
    steps: [['spin', '모터 네 개가 발을 하나씩 맡아요'], ['guide', '짧은 팔이 다리 가운데를 잡아요'], ['slide', '발끝이 곧게 밀고 둥글게 돌아와요']],
    plays: [
      { id: 'trot', name: '두 발씩', rate: all(4, 1), phase: [0, 180, 180, 0] },
      { id: 'walk', name: '한 발씩', rate: all(4, 1), phase: [0, 180, 90, 270] },
      { id: 'same', name: '모두 같이', rate: all(4, 1), phase: all(4, 0) },
    ],
  },
  {
    code: 'F2', n: 4, name: '두 팔 협동', what: '두 팔이 마주 보고 물건 넘기기', hand: '두 손으로 물건을 주고받을 때', out: ['T#1', 'T#2'],
    ...compose({ benches: [[0, 0], [0, 120]], units: place({ ...DRAW, joints: [{ p: 'T', meet: ['C', 70, 'C2', 70, -1] }] }, [[2, false, 0, -10], [0, true, 0, 130]], { rod1: 'push', rod2: 'push2' }) }),
    steps: [['spin', '모터 두 개가 팔 하나를 맡아요'], ['push', '첫째 프레임이 밀어요'], ['push2', '둘째 프레임이 밀어요'], ['slide', '두 손끝이 가운데에서 만나요']],
    plays: [
      { id: 'meet', name: '같이 만나기', rate: all(4, 1), phase: [0, 0, 0, 0] },
      { id: 'turn', name: '번갈아', rate: all(4, 1), phase: [0, 0, 180, 180] },
      { id: 'free', name: '따로', rate: [1, 2, 2, 1], phase: all(4, 0) },
    ],
  },
  {
    code: 'F3', n: 4, name: '두 손가락 손', what: '두 마디 손가락 두 개로 감싸 잡기', hand: '물건 모양에 맞춰 잡을 때', out: ['T#1', 'T#2'],
    ...compose({ benches: [[0, 0], [160, 0]], units: place(FINGER2, [[0, false, -10, 0], [0, true, 170, 0]], fingerRoles) }),
    steps: [['spin', '모터 두 개가 손가락 하나를 맡아요'], ['push', '첫째 프레임이 밀어요'], ['swing', '첫째 마디가 굽혀요'], ['push2', '둘째 프레임이 밀어요'], ['slide', '끝 마디가 굽혀요']],
    plays: [
      { id: 'grip', name: '같이 잡기', rate: all(4, 1), phase: [0, CURL, 0, CURL] },
      { id: 'turn', name: '번갈아', rate: all(4, 1), phase: [0, CURL, 180, 180 + CURL] },
      { id: 'tip', name: '끝 마디만', rate: [0, 1, 0, 1], phase: [60, 0, 60, 0] },
    ],
  },
  {
    code: 'G1', n: 5, name: '다섯 손가락', what: '손가락마다 모터 하나, 박자로 물결 만들기', hand: '손가락을 하나씩 움직일 때', out: all(5).map((_, i) => `T#${i + 1}`),
    ...compose({ benches: [[0, 0], [160, 0]], units: place(FINGER1, [[0, true, -100, -10], [0, true, -40, 0], [0, false, 130, 0], [0, false, 190, -10], [0, false, 260, -10]], { rod: 'push', arm: 'swing' }) }),
    steps: [['spin', '모터 다섯 개가 손가락을 하나씩 맡아요'], ['push', '프레임이 밀고 당겨요'], ['swing', '손가락이 좌우로 움직여요']],
    plays: [
      { id: 'wave', name: '물결', rate: all(5, 1), phase: [180, 240, 120, 180, 240] },
      { id: 'same', name: '모두 같이', rate: all(5, 1), phase: [180, 180, 0, 0, 0] },
      { id: 'one', name: '가운데만', rate: [0, 0, 1, 0, 0], phase: all(5, 0) },
    ],
  },
  {
    code: 'H1', n: 6, name: '여섯 발 걷기', what: '세 발씩 번갈아 딛는 곤충 걸음', hand: '여섯 발 로봇이 걸을 때', out: all(6).map((_, i) => `T#${i + 1}`),
    ...compose({ benches: [[0, -120], [0, 0], [0, 120]], units: legs([-120, 0, 120]) }),
    steps: [['spin', '모터 여섯 개가 발을 하나씩 맡아요'], ['guide', '짧은 팔이 다리 가운데를 잡아요'], ['slide', '발끝이 곧게 밀고 둥글게 돌아와요']],
    plays: [
      { id: 'tripod', name: '세 발씩', rate: all(6, 1), phase: [0, 180, 180, 0, 0, 180] },
      { id: 'wave', name: '한 발씩', rate: all(6, 1), phase: [0, 180, 60, 240, 120, 300] },
      { id: 'same', name: '모두 같이', rate: all(6, 1), phase: all(6, 0) },
    ],
  },
  {
    code: 'H2', n: 6, name: '세 손가락 손', what: '두 마디 손가락 세 개가 가운데로 모이기', hand: '큰 물건을 감싸 잡을 때', out: ['T#1', 'T#2', 'T#3'],
    ...compose({ benches: [[0, 0], [160, 0], [0, 120]], units: place(FINGER2, [[0, false, -10, 0], [0, true, 170, 0], [1, true, 20, 90]], fingerRoles) }),
    steps: [['spin', '모터 두 개가 손가락 하나를 맡아요'], ['push', '첫째 프레임이 밀어요'], ['swing', '첫째 마디가 굽혀요'], ['push2', '둘째 프레임이 밀어요'], ['slide', '끝 마디가 굽혀요']],
    plays: [
      { id: 'grip', name: '같이 잡기', rate: all(6, 1), phase: [0, CURL, 0, CURL, 0, CURL] },
      { id: 'wave', name: '차례로', rate: all(6, 1), phase: [0, CURL, 120, 120 + CURL, 240, 240 + CURL] },
      { id: 'tip', name: '끝 마디만', rate: [0, 1, 0, 1, 0, 1], phase: [60, 0, 60, 0, 60, 0] },
    ],
  },
];
