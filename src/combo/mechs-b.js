// 서보 + 모터 메커니즘: 바퀴 달린 집게 (A2 굴려 넣기 · A3 잡고 돌리기 · B3 병뚜껑 열기)
const ease = (u) => (1 - Math.cos(Math.PI * Math.max(0, Math.min(1, u)))) / 2;
const lerp = (a, b, u) => a + (b - a) * u;
const R = Math.PI / 180;

// ── A2: 바닥 서보의 양 끝 핀이 노란 막대 2개로 두 팔의 꼬리를 밀고 당겨 함께 벌리고 오므린다
const A2 = (() => {
  const OPEN = 202, CLOSE = 171.77;
  // 막대를 문 자리 (오므린 각도에서 두 바퀴 가운데)
  const XW = 64.55, Z1 = -37.5, Z2 = 37.8, IN = XW - 18, OUT = XW + 38;
  return {
    code: 'A2', servos: 1, motors: 2, short: '굴려 넣는 집게', name: '물건을 물고 굴려 넣는 바퀴 집게',
    use: '서보로 물건을 문 다음, 바퀴 두 개로 안쪽에 쏙 빨아들이거나 밖으로 밀어내요',
    boards: [[15, 0], [175, 0]], posts: [[0, -15], [0, 15]],
    drives: {
      S1: { type: 'servo', at: [-35, -10], rot: 90, range: [CLOSE, OPEN], arm: { s: 's5', from: -20 }, label: '서보 (벌리기)' },
      M1: { type: 'motor', at: [65, 0], rot: 180, on: 'armL', out: 'wheel', label: '모터 1 (왼쪽 바퀴)' },
      M2: { type: 'motor', at: [65, 0], rot: 180, on: 'armR', out: 'wheel', label: '모터 2 (오른쪽 바퀴)' },
    },
    rest: { S1: OPEN, M1: 0, M2: 0 },
    bodies: {
      ground: { role: 'fix', sheets: [{ s: 's7', L: 0, at: [0, -30], a: 90 }] },
      armL: { role: 'out', sheets: [{ s: 'mid', L: 1, at: [-40, -5] }], feet: [[20, 0]] },
      armR: { role: 'out', sheets: [{ s: 'mid', L: 1, at: [-40, -5] }], feet: [[20, 0]] },
      barL: { role: 'carry', sheets: [{ s: 's3', L: 2, at: [0, 0] }] },
      barR: { role: 'carry', sheets: [{ s: 's5', L: 2, at: [0, 0] }] },
    },
    joints: [
      ['ground', [0, -30], 'armL', [0, 0]],
      ['ground', [0, 30], 'armR', [0, 0]],
      ['S1', [-20, 0], 'barL', [0, 0]],
      ['barL', [20, 0], 'armL', [-30, 0]],
      ['S1', [20, 0], 'barR', [0, 0]],
      ['barR', [40, 0], 'armR', [-40, 5]],
    ],
    init: { armL: [0, -30, -21.7], armR: [0, 30, 21.7], barL: [-16.5, -2.5, -125], barR: [-53.5, -17.5, 69] },
    steps: [
      { role: 'servo', text: '서보 팔이 돌면 양 끝 핀이 반대쪽으로 움직여요', at: ['S1', [0, 0]] },
      { role: 'carry', text: '노란 막대 두 개가 두 팔의 꼬리를 밀고 당겨요', at: ['barR', [20, 0]] },
      { role: 'out', text: '파란 두 팔이 함께 오므라져 물건을 물어요', at: ['armL', [10, 0]] },
      { role: 'motor', text: '두 바퀴가 서로 반대로 돌면 물건이 안으로 들어와요', at: ['M1', [0, 0]] },
    ],
    tips: [{ body: 'armL', p: [30, 0] }, { body: 'armR', p: [30, 0] }],
    object: { shape: 'box', w: 80, d: 26.1, y0: 6.6, y1: 84, grip: [] },
    demo: {
      T: 12,
      at(t) {
        const s = lerp(OPEN, CLOSE, t < 7 ? ease((t - 1.5) / 1.5) : 1 - ease((t - 9.5) / 1.5));
        // 안으로 굴려 넣기 (3.3~4.7초) · 다시 내보내기 (6.3~7.7초)
        const k = t < 6 ? ease((t - 3.3) / 1.4) : 1 - ease((t - 6.3) / 1.4);
        const x = lerp(OUT, IN, k), roll = (OUT - x) / 25 / R;
        const say = t < 1.5 ? '벌리고 기다려요' : t < 3.2 ? '서보로 오므려 물어요' : t < 4.8 ? '바퀴가 굴려 안으로 넣어요' : t < 6.3 ? '꽉 물고 있어요' : t < 7.8 ? '바퀴를 거꾸로 돌려 내보내요' : '벌려서 놓아요';
        return { act: { S1: s, M1: roll, M2: -roll }, obj: t > 0.5 && t < 11.5 ? { x, z: (Z1 + Z2) / 2, a: 0 } : null, say };
      },
    },
  };
})();

// ── A3 · B3 가 함께 쓰는 세 바퀴 집게 (왼쪽 팔 = 바퀴 1개, 오른쪽 팔 = ㄷ자 틀에 바퀴 2개)
//   오른쪽 팔: 받침 막대(spine) + 가로 판(층 2) + 긴 막대(rail)를 볼트로 묶어 모터 두 개를 한 팔에 매단다
const TRI = {
  ground: { role: 'fix', sheets: [{ s: 's7', L: 0, at: [0, -30], a: 90 }] },
  armL: { role: 'out', sheets: [{ s: 'mid', L: 1, at: [-10, -5] }], feet: [[50, 0]] },
  armR: {
    role: 'out',
    sheets: [{ s: 'mid', L: 1, at: [-30, -5] }, { s: 'mid', L: 2, at: [40, 0], a: 90 }, { s: 's12', L: 1, at: [20, 40] }],
    bolts: [[30, 0], [40, 0], [30, 40], [40, 40]], feet: [[100, 40]],
  },
  barL: { role: 'carry', sheets: [{ s: 's4', L: 2, at: [0, 0] }] },
  barR: { role: 'carry', sheets: [{ s: 's3', L: 2, at: [0, 0] }] },
};
const TRI_JOINTS = [
  ['ground', [0, -30], 'armL', [0, 0]],
  ['ground', [0, 30], 'armR', [0, 0]],
  ['S1', [-20, 0], 'barL', [0, 0]],
  ['barL', [30, 0], 'armL', [40, 0]],
  ['S1', [20, 0], 'barR', [0, 0]],
  ['barR', [20, 0], 'armR', [20, 0]],
];
const TRI_MOTORS = {
  M1: { type: 'motor', at: [95, 0], rot: 180, on: 'armL', out: 'wheel', label: '모터 1 (왼쪽 바퀴)' },
  M2: { type: 'motor', at: [65, 5], rot: 90, on: 'armR', out: 'wheel', label: '모터 2 (오른쪽 뒤 바퀴)' },
  M3: { type: 'motor', at: [125, 5], rot: 90, on: 'armR', out: 'wheel', label: '모터 3 (오른쪽 앞 바퀴)' },
};

// ── A3: 둥근 통을 세 바퀴로 물고 세 바퀴를 같은 방향으로 돌리면 통이 제자리에서 돈다
const A3 = (() => {
  const CLOSE = 150.02, OPEN = 132.8, CX = 94.79, CZ = -0.67, RC = 21.5;
  return {
    code: 'A3', servos: 1, motors: 3, short: '잡고 돌리기', name: '통을 세 바퀴로 잡고 제자리에서 돌리는 손',
    use: '서보로 둥근 통을 감싸 잡고, 바퀴 세 개로 병을 돌려 보듯 빙글빙글 돌려요',
    boards: [[65, -40], [65, 80]], posts: [[0, -15], [0, 15]],
    drives: { S1: { type: 'servo', at: [35, 0], rot: 90, range: [OPEN, CLOSE], arm: { s: 's5', from: -20 }, label: '서보 (벌리기)' }, ...TRI_MOTORS },
    rest: { S1: OPEN, M1: 0, M2: 0, M3: 0 },
    bodies: TRI, joints: TRI_JOINTS,
    init: { armL: [0, -30, -18], armR: [0, 30, 14], barL: [50, -15, -100], barR: [20, 15, 100] },
    steps: [
      { role: 'servo', text: '서보 하나가 노란 막대로 두 팔을 함께 움직여요', at: ['S1', [0, 0]] },
      { role: 'out', text: '바퀴 1개 팔과 2개 팔이 오므라져 통을 감싸요', at: ['armR', [20, 40]] },
      { role: 'motor', text: '바퀴 세 개가 같은 쪽으로 돌면 통은 반대쪽으로 돌아요', at: ['M1', [0, 0]] },
      { role: 'out', text: '세 곳에서 받쳐 주니까 통이 빠지지 않고 제자리에서 돌아요', at: ['armL', [60, 0]] },
    ],
    tips: [{ body: 'armL', p: [60, 0] }, { body: 'armR', p: [100, 40] }],
    object: { shape: 'cyl', r: RC, y0: 6.6, y1: 84, grip: [] },
    demo: {
      T: 14,
      at(t) {
        const s = lerp(OPEN, CLOSE, t < 7 ? ease((t - 1.2) / 1.8) : 1 - ease((t - 10.4) / 1.8));
        // 한쪽으로 한 바퀴 (3.3~6.3초), 다시 반대로 (6.9~9.9초)
        const w = 360 * (ease((t - 3.3) / 3) - ease((t - 6.9) / 3));
        const say = t < 1.2 ? '벌리고 기다려요' : t < 3.2 ? '서보로 세 바퀴를 오므려 잡아요' : t < 6.4 ? '바퀴가 돌면 통이 제자리에서 돌아요' : t < 6.9 ? '꽉 잡고 있어요' : t < 10 ? '거꾸로 돌리면 통도 거꾸로 돌아요' : '벌려서 놓아요';
        return { act: { S1: s, M1: w, M2: w, M3: w }, obj: t > 0.4 && t < 13.2 ? { x: CX, z: CZ, a: -w * 25 / RC } : null, say };
      },
    },
  };
})();

// ── B3: A3의 세 바퀴 집게가 뚜껑을 돌리고, 맞은편 병 집게(움직이는 턱 + 고정 받침)가 병 몸통을 붙잡는다
const B3 = (() => {
  // 서보 1: 뚜껑(반지름 23.6)에 세 바퀴가 닿는 각 · 서보 2: 턱이 병(반지름 26.3)에 닿는 각
  const OPEN = 132.8, CLOSE = 148, OPEN2 = 188, CLOSE2 = 172.31, CX = 95.79, CZ = -0.32, RB = 26.3, RC = 23.6;
  const TURN = 540;   // 바퀴가 도는 각 (뚜껑은 TURN × 25 / RC 만큼)
  return {
    code: 'B3', servos: 2, motors: 3, short: '병뚜껑 열기', name: '병을 붙잡고 뚜껑을 돌려 여는 두 손',
    use: '아래 손은 병을 꽉 잡고, 위 손의 바퀴 세 개가 뚜껑을 돌려 열고 다시 잠가요',
    boards: [[65, 20], [225, 20]], seamAt: [60, [-20, 40]], posts: [[0, -15], [0, 15], [90, 55], [100, 55], [180, -25], [200, -25]],
    drives: {
      S1: { type: 'servo', at: [35, 0], rot: 90, range: [OPEN, CLOSE], arm: { s: 's5', from: -20 }, label: '서보 1 (뚜껑 손)' },
      S2: { type: 'servo', at: [155, 0], rot: 90, range: [CLOSE2, OPEN2], arm: { s: 's5', from: -20 }, label: '서보 2 (병 손)' },
      ...TRI_MOTORS,
    },
    rest: { S1: OPEN, S2: OPEN2, M1: 0, M2: 0, M3: 0 },
    bodies: {
      ...TRI,
      // 바닥판 한 줄(z -39..79)에 맞춰 발을 안쪽 구멍으로 옮긴다
      armL: { ...TRI.armL, feet: [[30, 5]] },
      armR: { ...TRI.armR, feet: [[20, 40]] },
      // 고정 판: 뚜껑 손의 중심점 · 병 받침(혀 모양 판) · 병 손의 중심점
      ground: { role: 'fix', sheets: [...TRI.ground.sheets, { s: 'm6', L: 0, at: [100, 30], a: 90 }, { s: 's5', L: 0, at: [160, -25] }] },
      jaw: { role: 'out', sheets: [{ s: 's7', L: 1, at: [-50, 0] }] },
      barJ: { role: 'carry', sheets: [{ s: 's4', L: 2, at: [0, 0] }] },
    },
    joints: [
      ...TRI_JOINTS,
      ['ground', [160, -25], 'jaw', [0, 0]],
      ['S2', [20, 0], 'barJ', [0, 0]],
      ['barJ', [30, 0], 'jaw', [-30, 0]],
    ],
    init: { armL: [0, -30, -18], armR: [0, 30, 14], barL: [50, -15, -100], barR: [20, 15, 100], jaw: [160, -25, 15], barJ: [130, -3, -90] },
    steps: [
      { role: 'servo', text: '서보 2가 노란 막대를 당겨 병을 받침에 꽉 눌러 잡아요', at: ['S2', [0, 0]] },
      { role: 'servo', text: '서보 1이 세 바퀴를 오므려 뚜껑을 잡아요', at: ['S1', [0, 0]] },
      { role: 'motor', text: '세 바퀴가 같은 쪽으로 돌면 뚜껑이 반대로 돌며 열려요', at: ['M1', [0, 0]] },
      { role: 'out', text: '병은 안 돌고 뚜껑만 돌아요', at: ['jaw', [-45, 0]] },
    ],
    tips: [{ body: 'jaw', p: [-50, 0] }, { body: 'armR', p: [100, 40] }, { body: 'armL', p: [60, 0] }],
    object: { shape: 'cyl', r: RB, y0: 6.6, y1: 64, grip: ['jaw', 'ground'], cap: { r: RC, y0: 64, y1: 84 } },
    demo: {
      T: 18,
      at(t) {
        // 병 손 (2~3.2초에 잡고 15.6~16.8초에 놓기) · 뚜껑 손 (3.4~5초에 잡고 13.8~15.4초에 놓기)
        const s2 = lerp(OPEN2, CLOSE2, t < 9 ? ease((t - 1.8) / 1.4) : 1 - ease((t - 15.6) / 1.4));
        const s1 = lerp(OPEN, CLOSE, t < 9 ? ease((t - 3.4) / 1.6) : 1 - ease((t - 13.8) / 1.6));
        // 열기 (5.2~8.8초) · 다시 잠그기 (9.8~13.4초)
        const k = ease((t - 5.2) / 3.6) - ease((t - 9.8) / 3.6), w = TURN * k;
        const say = t < 1.8 ? '병이 놓여요' : t < 3.3 ? '병 손이 병을 붙잡아요' : t < 5.1 ? '뚜껑 손이 뚜껑을 잡아요' : t < 8.9 ? '바퀴가 돌며 뚜껑을 열어요' : t < 9.8 ? '뚜껑이 열렸어요' : t < 13.5 ? '거꾸로 돌려 다시 잠가요' : '두 손을 벌려 놓아요';
        return { act: { S1: s1, S2: s2, M1: w, M2: w, M3: w }, obj: t > 0.6 && t < 17.4 ? { x: CX, z: CZ, a: 0, capA: -w * 25 / RC, capUp: 6 * k } : null, say };
      },
    },
  };
})();

export default [A2, A3, B3];
