// 서보 1 · 2개 + 모터 4개: 네 바퀴 평행 턱 (A4 긴 판 보내기 · B4 두 방향으로 옮기기)
//   턱 = 긴 층 1 판(바깥) + 매단 모터 2개 + 발 2개 + 안쪽으로 뻗은 층 2 판. 층 2 판의 두 점에
//   '서보 팔'과 '초록 다리'(길이 같음)가 붙어 평행사변형 → 턱은 늘 물건과 나란하다.
//   아래 턱(A, z+)과 위 턱(B, z−)은 서로 180° 돌려놓은 모양.
const RAD = Math.PI / 180;
const ease = (u) => (1 - Math.cos(Math.PI * Math.max(0, Math.min(1, u)))) / 2;
const mix = (t, t0, t1, a, b) => a + (b - a) * ease((t - t0) / (t1 - t0));
const asinD = (v) => Math.asin(v) / RAD;
// keys = [[시각, 값], …] 사이를 부드럽게 잇는다
const track = (t, keys) => {
  let v = keys[0][1];
  for (let i = 1; i < keys.length; i++) if (t > keys[i - 1][0]) v = mix(t, keys[i - 1][0], keys[i][0], keys[i - 1][1], keys[i][1]);
  return v;
};

const boards = [[0, -60], [0, 60]];
// 바퀴 모터 4개 (M1 · M2 = 위 턱, M3 · M4 = 아래 턱). z = 처음 자세에서의 축 자리
const wheels = (z) => ({
  M1: { type: 'motor', on: 'jawB', at: [-40, -z], rot: -90, out: 'wheel', label: '모터 1 (위 왼쪽 바퀴)' },
  M2: { type: 'motor', on: 'jawB', at: [40, -z], rot: -90, out: 'wheel', label: '모터 2 (위 오른쪽 바퀴)' },
  M3: { type: 'motor', on: 'jawA', at: [-40, z], rot: 90, out: 'wheel', label: '모터 3 (아래 왼쪽 바퀴)' },
  M4: { type: 'motor', on: 'jawA', at: [40, z], rot: 90, out: 'wheel', label: '모터 4 (아래 오른쪽 바퀴)' },
});
// 두 턱. zb = 처음 자세에서 긴 판(층 1)의 z
const jaws = (zb) => ({
  jawA: { role: 'out', sheets: [{ s: 's12', L: 1, at: [-55, zb] }, { s: 'mid', L: 2, at: [15, zb], a: -90 }], bolts: [[15, zb], [25, zb]], feet: [[-55, zb], [55, zb]] },
  jawB: { role: 'out', sheets: [{ s: 's12', L: 1, at: [-55, -zb] }, { s: 'mid', L: 2, at: [-15, -zb], a: 90 }], bolts: [[-15, -zb], [-25, -zb]], feet: [[-55, -zb], [55, -zb]] },
});
// 바퀴 각도: 미끄럼 없이 (물건 x 이동 − 축 x 이동 = 25 × 회전각). 위 턱 바퀴는 반대로 돈다.
//   x0 = 처음 물었을 때의 물건 x, pose0 = 그때의 서보 각, obj = 지금 물건 x
const roll = (api, pose, pose0, x, x0) => {
  const now = api.pose(pose), axis = Object.fromEntries(['M1', 'M2', 'M3', 'M4'].map((n) => [n, now[n][0]]));
  const was = api.pose(pose0);
  return Object.fromEntries(Object.keys(axis).map((n) => [n, (n === 'M1' || n === 'M2' ? -1 : 1) * ((x - x0) - (axis[n] - was[n][0])) / 25 / RAD]));
};
const still = { M1: 0, M2: 0, M3: 0, M4: 0 };

// ── A4: 서보 팔의 양 끝(±20)이 두 턱의 한쪽 다리. 바퀴 축 z = 35 + 20·sin(서보각)
//   두께 20 인 판: 서보 -0.6° 에서 물고, 44° 에서 한쪽 14 mm 씩 벌어진다. 범위 -7° ~ 45° = 바퀴 사이 15 ~ 48 mm (두께 16~24 를 문다).
const A_GRIP = asinD(-0.2 / 20), A_OPEN = 44, A_X = 30;
const A4 = {
  code: 'A4', servos: 1, motors: 4, short: '긴 판 보내기', name: '긴 판을 바퀴 넷으로 똑바로 보내기',
  use: '프린터가 종이를 보내듯, 긴 물건을 비뚤어지지 않게 물고 앞뒤로 보내요',
  boards, posts: [[0, 25], [0, 55], [0, -25], [0, -55]],
  drives: {
    S1: { type: 'servo', at: [0, 0], rot: 0, range: [-7, 45], arm: { s: 's5', from: -20 }, label: '서보 (벌리기)' },
    ...wheels(35),
  },
  rest: { S1: 44, ...still },
  bodies: {
    ground: { role: 'fix', sheets: [{ s: 's4', L: 0, at: [0, 25], a: 90 }, { s: 's4', L: 0, at: [0, -25], a: -90 }] },
    ...jaws(70),
    legA: { role: 'guide', sheets: [{ s: 's3', L: 1, at: [0, 0] }] },
    legB: { role: 'guide', sheets: [{ s: 's3', L: 1, at: [0, 0] }] },
  },
  joints: [
    ['S1', [20, 0], 'jawA', [20, 0]],
    ['S1', [-20, 0], 'jawB', [-20, 0]],
    ['ground', [0, 35], 'legA', [0, 0]],
    ['legA', [20, 0], 'jawA', [20, 35]],
    ['ground', [0, -35], 'legB', [0, 0]],
    ['legB', [20, 0], 'jawB', [-20, -35]],
  ],
  init: {
    jawA: [-5.6, 13.9, 0], jawB: [5.6, -13.9, 0], legA: [0, 35, 44], legB: [0, -35, 224],
  },
  object: { shape: 'box', w: 150, d: 20, y0: 68, y1: 86 },
  steps: [
    { role: 'servo', text: '서보 팔의 양 끝이 두 턱을 똑같이 오므리고 벌려요', at: ['S1', [0, 0]] },
    { role: 'guide', text: '초록 다리가 서보 팔과 나란히 돌아서 턱이 비뚤어지지 않아요', at: ['legA', [10, 0]] },
    { role: 'out', text: '파란 턱 두 개가 늘 나란해서 바퀴 4개가 모두 닿아요', at: ['jawA', [0, 70]] },
    { role: 'motor', text: '바퀴 4개가 함께 돌면 긴 판이 똑바로 나아가요', at: ['M4', [0, 0]] },
  ],
  tips: [{ body: 'jawA', p: [55, 70] }, { body: 'jawB', p: [-55, -70] }],
  demo: {
    T: 14,
    at(t, api) {
      const S1 = track(t, [[0, A_OPEN], [2, A_OPEN], [3.8, A_GRIP], [10.6, A_GRIP], [12.4, A_OPEN]]);
      const x = track(t, [[0, -A_X], [4.4, -A_X], [6.4, A_X], [7.6, A_X], [9.6, -A_X]]);
      const held = t >= 3.8 && t <= 10.6;
      const M = held ? roll(api, { S1, ...still }, { S1: A_GRIP, ...still }, x, -A_X) : still;
      const say = t < 0.8 ? '턱이 벌어져 있어요' : t < 2 ? '긴 판을 넣어요' : t < 4.4 ? '서보 하나가 두 턱을 함께 오므려요'
        : t < 6.9 ? '바퀴 4개가 돌며 앞으로 보내요' : t < 10.6 ? '바퀴를 거꾸로 돌려 다시 가져와요' : '턱을 벌려 놓아요';
      return { act: { S1, ...M }, obj: t >= 0.8 && t < 12.6 ? { x, z: 0, a: 0 } : null, say };
    },
  },
};

// ── B4: 턱마다 서보 1개. 서보 팔(30)이 그대로 턱의 다리. 바퀴 축 z = ±(50 + 30·sin φ)
//   S1 = φ1, S2 = 180 + φ2. 물건(두께 50) 가운데를 z, 벌림 여유를 o 라 하면
//     sin φ1 = (o + z) / 30,  sin φ2 = (o − z) / 30   (o = -0.2 물기, o = 10 벌림)
//   두 서보가 물건을 문 채 같은 쪽으로 돌면 z ±15, 바퀴가 돌면 x ±25. (S2 는 180° 가 가운데)
const B_GRIP = -0.2, B_OPEN = 10, B_X = 25, B_Z = 15.2;
const bServo = (z, o) => ({ S1: asinD((o + z) / 30), S2: 180 + asinD((o - z) / 30) });
const open = bServo(0, B_OPEN), ph = (open.S1) * RAD, sx = 30 * (1 - Math.cos(ph)), sz = 30 * Math.sin(ph);
const B4 = {
  code: 'B4', servos: 2, motors: 4, short: '두 방향 옮기기', name: '물건을 앞뒤 · 양옆으로 옮기는 바퀴 손',
  use: '손가락으로 연필을 옮기듯, 물건을 문 채로 원하는 자리에 옮겨요',
  boards, posts: [[-25, 15], [-25, 35], [25, -15], [25, -35]],
  drives: {
    S1: { type: 'servo', at: [-10, 50], rot: 90, range: [-31, 31], arm: { s: 's5', from: -10 }, label: '서보 1 (아래 턱)' },
    S2: { type: 'servo', at: [10, -50], rot: -90, range: [149, 211], arm: { s: 's5', from: -10 }, label: '서보 2 (위 턱)' },
    ...wheels(50),
  },
  rest: { ...open, ...still },
  bodies: {
    ground: { role: 'fix', sheets: [{ s: 'opt', L: 0, at: [-15, 5], a: 90 }, { s: 'opt', L: 0, at: [15, -5], a: -90 }] },
    ...jaws(85),
    legA: { role: 'guide', sheets: [{ s: 's4', L: 1, at: [0, 0] }] },
    legB: { role: 'guide', sheets: [{ s: 's4', L: 1, at: [0, 0] }] },
  },
  joints: [
    ['S1', [30, 0], 'jawA', [20, 50]],
    ['S2', [30, 0], 'jawB', [-20, -50]],
    ['ground', [-15, 25], 'legA', [0, 0]],
    ['legA', [30, 0], 'jawA', [15, 25]],
    ['ground', [15, -25], 'legB', [0, 0]],
    ['legB', [30, 0], 'jawB', [-15, -25]],
  ],
  init: {
    jawA: [-sx, sz, 0], jawB: [sx, -sz, 0], legA: [-15, 25, open.S1], legB: [15, -25, 180 + open.S1],
  },
  object: { shape: 'box', w: 150, d: 50, y0: 68, y1: 86 },
  steps: [
    { role: 'servo', text: '서보 2개가 턱을 하나씩 맡아 움직여요', at: ['S1', [0, 0]] },
    { role: 'guide', text: '초록 다리가 서보 팔과 나란히 돌아서 턱이 비뚤어지지 않아요', at: ['legA', [15, 0]] },
    { role: 'out', text: '두 턱이 같은 쪽으로 가면 물건이 옆으로 옮겨져요', at: ['jawA', [0, 85]] },
    { role: 'motor', text: '바퀴 4개가 돌면 물건이 앞뒤로 움직여요', at: ['M4', [0, 0]] },
  ],
  tips: [{ body: 'jawA', p: [55, 85] }, { body: 'jawB', p: [-55, -85] }],
  demo: {
    T: 17,
    at(t, api) {
      const o = track(t, [[0, B_OPEN], [1.6, B_OPEN], [3.2, B_GRIP], [14.4, B_GRIP], [16, B_OPEN]]);
      const z = track(t, [[0, 0], [3.6, 0], [5.2, -B_Z], [7.6, -B_Z], [10.2, B_Z], [12.4, B_Z], [14, 0]]);
      const x = track(t, [[0, -B_X], [5.4, -B_X], [7.4, B_X], [10.4, B_X], [12.3, -B_X]]);
      const servo = bServo(z, o), held = t >= 3.2 && t <= 14.4;
      const M = held ? roll(api, { ...servo, ...still }, { ...bServo(0, B_GRIP), ...still }, x, -B_X) : still;
      const say = t < 0.8 ? '턱이 벌어져 있어요' : t < 1.6 ? '물건을 넣어요' : t < 3.5 ? '서보 2개가 두 턱을 오므려 물어요'
        : t < 5.3 ? '두 서보가 같이 돌아 옆으로 옮겨요' : t < 7.5 ? '바퀴가 돌아 앞으로 보내요' : t < 10.3 ? '이번엔 반대쪽 옆으로 옮겨요'
          : t < 12.3 ? '바퀴를 거꾸로 돌려 뒤로 보내요' : t < 14.4 ? '가운데로 돌아와요' : '턱을 벌려 놓아요';
      return { act: { ...servo, ...M }, obj: t >= 0.8 && t < 16.2 ? { x, z, a: 0 } : null, say };
    },
  },
};

export default [A4, B4];
