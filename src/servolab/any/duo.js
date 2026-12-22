// 서보 메커니즘 · 서보 2개 (적는 법: ../mechs3.js)
import { toWorld } from '../plane.js';
const R = Math.PI / 180;
const deg = (r) => (r * 180) / Math.PI;
const PT = (q, b, p) => toWorld(q[b], p);

// ── W3 늘어나는 자바라 팔: 서보 축 (0, ∓35), 서보 팔 30, 막대 반쪽 30
const W3_IN = 12, W3_OUT = 57;
// ── W4 걷는 다리: 서보 축 (0, ∓20), 서보 팔 40, 다리 막대 70. 발이 지나갈 길 (땅에서 뒤로 46 mm, 18 mm 들고 앞으로)
const W4_D = 80, W4_HALF = 23, W4_LIFT = 18;
const W4_PATH = [
  ...Array.from({ length: 40 }, (_, i) => [-W4_D, W4_HALF - (2 * W4_HALF * i) / 40]),
  ...Array.from({ length: 40 }, (_, i) => { const t = i / 40; return [-W4_D + W4_LIFT * Math.sin(Math.PI * t), -W4_HALF * Math.cos(Math.PI * t)]; }),
];
// 발끝 자리 → 두 서보 각도 (첫 모양을 정할 때). 무릎은 바깥으로
const W4_REST = [-1, 1].map((s) => {
  const du = W4_PATH[0][0], dv = W4_PATH[0][1] - 20 * s, d = Math.hypot(du, dv);
  const a = deg(Math.atan2(dv, du) - s * Math.acos((40 * 40 + d * d - 70 * 70) / (2 * 40 * d)));
  return ((a - 134 * s + 540) % 360) - 180 + 134 * s;   // 서보 범위 가운데(±134°) 근처의 값으로
});

// 처음 모양의 다리 막대 자리 · 각도 (무릎에서 발끝 쪽으로)
const W4_LEG = (hub, a) => {
  const k = [40 * Math.cos(a * R), hub + 40 * Math.sin(a * R)];
  return [...k, deg(Math.atan2(W4_PATH[0][1] - k[1], W4_PATH[0][0] - k[0]))];
};

// 두 서보 각도 → 발끝 높이 u (무릎 두 점에서 70 mm 인 점 가운데 아래쪽)
const W4_FOOT = (d1, d2) => {
  const [a, b] = [[-20, d1], [20, d2]].map(([h, d]) => [40 * Math.cos(d * R), h + 40 * Math.sin(d * R)]);
  const du = b[0] - a[0], dv = b[1] - a[1], D = Math.hypot(du, dv), k = Math.sqrt(70 * 70 - (D / 2) ** 2) / D;
  return (a[0] + b[0]) / 2 - Math.abs(k * dv);
};

export const MECHS_DUO = [
  // ── W1 팔레타이저: 서보 1 = 위팔(서보 팔 50), 서보 2 = 아래에서 긴 막대(120)로 팔뚝 뒤 꼬리를 움직인다.
  //   팔꿈치 판(늘 반듯함)은 위팔 끝에 달리고, 초록 막대(G → T1, 위팔과 나란함)가 붙잡는다. 팔뚝 축은 팔꿈치 핀 30 위.
  //   끝 판은 또 하나의 초록 막대(T2 → W, 팔뚝과 나란함)가 붙잡아서 늘 반듯하다. 후크 하나에는 판 2장만 걸리므로 이렇게 나눴다.
  {
    code: 'W1', group: 'duo', short: '짐 옮기기', name: '짐 옮기는 로봇 팔', stand: true,
    use: '공장에서 상자를 옮겨 쌓는 로봇 팔이 이 모양이에요',
    range: [-30, 30], range2: [-118, -76], rest: [0, -90],
    servo: { at: [0, 0], rot: -90 }, servo2: { at: [-40, 0], rot: -90 }, base: [0, 20],
    posts: [[-15, 25], [-15, 35]],
    bodies: {
      ground: {
        role: 'guide',
        sheets: [{ s: 's3', L: 0, at: [-15, 25], a: 90 }, { s: 'm6', L: 1, at: [10, 35], a: 180 }],
      },
      crank: { role: 'drive', sheets: [{ s: 's7', L: 1, at: [-10, 0] }] },
      crank2: { role: 'drive2', sheets: [{ s: 's7', L: 1, at: [-10, 0] }] },
      // 팔꿈치 판: 팔꿈치 핀 [0,0] · 팔뚝 축 [30,0] · 끝 판 막대 [50,0] · 바닥 막대 [10,30]
      elbow: { role: 'carry', sheets: [{ s: 's7', L: 2, at: [0, 0] }, { s: 'opt', L: 1, at: [20, 0], a: 90 }], bolts: [[10, 0], [20, 0]] },
      fore: { role: 'sum', sheets: [{ s: 's12', L: 3, at: [0, 0] }] },   // 꼬리 0 · 축 40 · 끝 110
      // 긴 막대 120 = 판 2장을 아래 판으로 이어 붙임
      rod: { role: 'carry', sheets: [{ s: 's8', L: 2, at: [0, 0] }, { s: 's5', L: 2, at: [80, 0] }, { s: 's4', L: 1, at: [60, 0] }], bolts: [[60, 0], [70, 0], [80, 0], [90, 0]] },
      lv1: { role: 'guide', sheets: [{ s: 's7', L: 2, at: [0, 0] }] },
      lv2: { role: 'guide', sheets: [{ s: 's8', L: 3, at: [0, 0] }] },
      plate: { role: 'out', sheets: [{ s: 'opt', L: 4, at: [0, 0] }, { s: 'opt', L: 5, at: [10, 10], a: 90 }], bolts: [[0, 10], [10, 10]] },
    },
    joints: [
      ['crank', [50, 0], 'elbow', [0, 0]],
      ['ground', [10, 30], 'lv1', [0, 0]],
      ['lv1', [50, 0], 'elbow', [10, 30]],
      ['elbow', [30, 0], 'fore', [40, 0]],
      ['crank2', [40, 0], 'rod', [0, 0]],
      ['rod', [120, 0], 'fore', [0, 0]],
      ['elbow', [50, 0], 'lv2', [0, 0]],
      ['fore', [110, 0], 'plate', [0, 0]],
      ['lv2', [70, 0], 'plate', [20, 0]],
    ],
    init: { deg: 0, deg2: -90, elbow: [50, 0, 0], lv1: [10, 30, 0], fore: [80, -40, 90], rod: [-40, -40, 0], lv2: [100, 0, 90], plate: [80, 70, 0] },
    play: [[0, -90], [30, -90], [-30, -90], [0, -90], [0, -76], [0, -118], [0, -90], [28, -76], [28, -115], [-30, -115], [-30, -82]],
    steps: [
      { role: 'drive', text: '첫째 서보가 위팔을 앞뒤로 돌려요', at: ['crank', [20, 0]] },
      { role: 'drive2', text: '둘째 서보는 긴 막대로 팔뚝을 올려요', at: ['crank2', [20, 0]] },
      { role: 'sum', text: '팔뚝 끝은 두 서보가 함께 옮겨요', at: ['fore', [65, 0]] },
      { role: 'guide', text: '초록 막대들이 나란히 따라 움직여요', at: ['lv1', [25, 0]] },
      { role: 'out', text: '그래서 끝의 짐판은 늘 반듯해요', at: ['plate', [0, 25]] },
    ],
    only: ['위팔이 앞뒤로 가면서 짐판이 옮겨져요', '팔뚝이 위아래로 움직여요'],
    tips: [{ body: 'plate', p: [0, 0] }],
    stat: (q) => { const p = PT(q, 'plate', [0, 0]); return [['짐판 높이', `${(p[0] + 79).toFixed(0)} mm`], ['앞으로 뻗은 거리', `${p[1].toFixed(0)} mm`], ['짐판 기울기', `${Math.abs(deg(q.plate[2])).toFixed(0)}°`]]; },
  },

  // ── W2 지게차: 빨간 팔과 노란 팔(둘 다 60, 축 사이 40)이 평행사변형 → 서보 1 은 기울이지 않고 올린다.
  //   노란 팔의 바닥 축은 서보 2 팔 끝(반지름 30)에 있어서, 서보 2 가 그 축을 앞뒤로 밀면 짐받이가 기운다.
  {
    code: 'W2', group: 'duo', short: '들고 기울기', name: '들어 올리고 기울이는 지게발', stand: true,
    use: '지게차가 짐을 들고 뒤로 살짝 기울일 때처럼 써요',
    range: [58, 112], range2: [-22, 22], rest: [112, 0],
    servo: { at: [0, 0], rot: -90 }, servo2: { at: [-70, 0], rot: -90 }, base: [-40, 20], posts: [],
    bodies: {
      ground: { role: 'guide', sheets: [] },
      crank: { role: 'drive', sheets: [{ s: 's8', L: 1, at: [-10, 0] }] },
      // 둘째 팔: 노란 팔이 층 3 이라 끝에 층 2 판(뿔)을 올렸다
      crank2: { role: 'drive2', sheets: [{ s: 'opt', L: 1, at: [-10, -10] }, { s: 'opt', L: 2, at: [30, -10], a: 90 }], bolts: [[20, -10], [20, 0]] },
      arm: { role: 'carry', sheets: [{ s: 's7', L: 3, at: [0, 0] }] },
      // 짐받이: 세로 판(위 관절 0 · 아래 관절 -40) + 아래쪽 지게발
      fork: { role: 'out', sheets: [{ s: 's8', L: 2, at: [0, 0], a: 180 }, { s: 'm6', L: 1, at: [-60, 0], a: 90 }], bolts: [[-60, 0], [-70, 0]] },
    },
    joints: [
      ['crank', [60, 0], 'fork', [0, 0]],
      ['arm', [60, 0], 'fork', [-40, 0]],
      ['crank2', [30, 0], 'arm', [0, 0]],
    ],
    init: { deg: 90, deg2: 0, arm: [-40, 0, 90], fork: [0, 60, 0] },
    play: [[112, 0], [58, 0], [58, 22], [58, -22], [58, 0], [112, 0], [112, 22], [58, 22], [58, -22], [112, -22]],
    steps: [
      { role: 'drive', text: '첫째 서보가 팔을 돌려 짐받이를 올려요', at: ['crank', [30, 0]] },
      { role: 'carry', text: '노란 팔이 나란해서 올려도 잘 안 기울어요', at: ['arm', [30, 0]] },
      { role: 'drive2', text: '둘째 서보는 노란 팔의 뿌리를 밀어요', at: ['crank2', [20, 0]] },
      { role: 'out', text: '그러면 파란 지게발이 앞뒤로 기울어요', at: ['fork', [-65, 40]] },
    ],
    only: ['지게발이 기울지 않고 오르내려요', '지게발이 제자리에서 앞뒤로 기울어요'],
    tips: [{ body: 'fork', p: [-65, 50] }],
    stat: (q) => {
      const a = Math.round(deg(q.fork[2]));
      return [['올라간 높이', `${(q.fork[0] - 60 * Math.cos(112 * R)).toFixed(0)} mm`], ['지게발 기울기', a ? `${a > 0 ? '앞으로 숙임' : '뒤로 젖힘'} ${Math.abs(a)}°` : '수평']];
    },
  },

  // ── W3 자바라 팔(레이지 텅): 두 서보 팔 끝에서 X자 막대 두 단이 이어지고, 끝은 짧은 막대 두 개가 만난다.
  //   두 팔을 오므리면 X가 길쭉해져 멀리 뻗고, 두 팔을 같은 쪽으로 돌리면 두 팔 끝을 잇는 선이 기울어 끝이 옆으로 휜다.
  {
    code: 'W3', group: 'duo', short: '자바라 팔', name: '늘어나는 자바라 팔',
    use: '벽에서 쭉 늘어나는 거울 팔, 접이식 문에 써요',
    range: [W3_IN, W3_OUT], range2: [-W3_OUT, -W3_IN], rest: [W3_IN, -W3_IN],
    servo: { at: [0, -35], rot: 180 }, servo2: { at: [0, 35], rot: 180 }, base: [20, 5], posts: [],
    bodies: {
      ground: { role: 'guide', sheets: [] },
      crank: { role: 'drive', sheets: [{ s: 's5', L: 1, at: [-10, 0] }] },
      crank2: { role: 'drive2', sheets: [{ s: 'opt', L: 1, at: [-10, -10] }, { s: 'opt', L: 2, at: [30, -10], a: 90 }], bolts: [[20, -10], [20, 0]] },
      a1: { role: 'carry', sheets: [{ s: 's7', L: 2, at: [0, 0] }] },
      b1: { role: 'carry', sheets: [{ s: 's7', L: 3, at: [0, 0] }] },
      a2: { role: 'sum', sheets: [{ s: 's7', L: 3, at: [0, 0] }] },
      b2: { role: 'sum', sheets: [{ s: 's7', L: 2, at: [0, 0] }] },
      p: { role: 'out', sheets: [{ s: 's4', L: 2, at: [0, 0] }] },
      r: { role: 'out', sheets: [{ s: 's4', L: 3, at: [0, 0] }] },
    },
    joints: [
      ['crank', [30, 0], 'a1', [0, 0]],
      ['crank2', [30, 0], 'b1', [0, 0]],
      ['a1', [30, 0], 'b1', [30, 0]],
      ['a1', [60, 0], 'a2', [0, 0]],
      ['b1', [60, 0], 'b2', [0, 0]],
      ['a2', [30, 0], 'b2', [30, 0]],
      ['a2', [60, 0], 'p', [0, 0]],
      ['b2', [60, 0], 'r', [0, 0]],
      ['p', [30, 0], 'r', [30, 0]],
    ],
    init: {
      deg: 35, deg2: -35, a1: [24.6, -17.8, 36.4], b1: [24.6, 17.8, -36.4], a2: [72.9, 17.8, -36.4], b2: [72.9, -17.8, 36.4],
      p: [121.2, -17.8, 36.4], r: [121.2, 17.8, -36.4],
    },
    play: [[W3_IN, -W3_IN], [W3_OUT, -W3_OUT], [W3_IN, -W3_IN], [35, -35], [W3_OUT, -W3_IN - 8], [W3_OUT, -W3_OUT], [W3_IN + 8, -W3_OUT], [35, -35]],
    steps: [
      { role: 'drive', text: '첫째 서보 팔이 왼쪽 막대를 밀어요', at: ['crank', [0, 0]] },
      { role: 'drive2', text: '둘째 서보 팔이 오른쪽 막대를 밀어요', at: ['crank2', [0, 0]] },
      { role: 'carry', text: '두 팔을 오므리면 X자가 길쭉해져요', at: ['a1', [30, 0]] },
      { role: 'sum', text: 'X자가 이어져서 늘어난 길이가 더해져요', at: ['a2', [30, 0]] },
      { role: 'out', text: '끝이 멀리 뻗고 좌우로도 움직여요', at: ['p', [30, 0]] },
    ],
    only: ['조금 늘어나면서 끝이 왼쪽으로 휘어요', '조금 늘어나면서 끝이 오른쪽으로 휘어요'],
    tips: [{ body: 'p', p: [30, 0] }],
    stat: (q) => {
      const t = PT(q, 'p', [30, 0]), e = PT(q, 'a1', [0, 0]), f = PT(q, 'b1', [0, 0]);
      const a = Math.round(deg(Math.atan2(-(f[0] - e[0]), f[1] - e[1])));
      return [['뻗은 길이', `${Math.hypot(t[0] - (e[0] + f[0]) / 2, t[1] - (e[1] + f[1]) / 2).toFixed(0)} mm`], ['끝 방향', a ? `${a > 0 ? '오른쪽' : '왼쪽'} ${Math.abs(a)}°` : '똑바로']];
    },
  },

  // ── W4 다섯 막대 다리: 서보 팔 2개(무릎) + 긴 막대 2개가 발끝에서 만난다. 두 각도를 맞춰 걸음 모양을 그린다.
  {
    code: 'W4', group: 'duo', short: '걷는 다리', name: '두 서보로 걷는 로봇 다리', stand: true,
    use: '네 발로 걷는 로봇의 다리에 이 모양을 써요',
    range: [-166, -105], range2: [105, 166], rest: W4_REST,
    allow: (d1, d2) => W4_FOOT(d1, d2) >= -W4_D - 1,   // 발이 땅에 닿는 조합은 갈 수 없다
    servo: { at: [0, -20], rot: 0 }, servo2: { at: [0, 20], rot: 0 }, base: [-10, 0], posts: [],
    bodies: {
      ground: { role: 'guide', sheets: [] },
      crank: { role: 'drive', sheets: [{ s: 's7', L: 1, at: [-10, 0] }] },
      // 둘째 팔은 끝을 한 층 높여, 두 다리 막대가 발끝에서 위아래로 겹치게 한다
      crank2: { role: 'drive2', sheets: [{ s: 'opt', L: 1, at: [-10, 0] }, { s: 'opt', L: 2, at: [20, 0] }], bolts: [[20, 0], [20, 10]] },
      leg1: { role: 'out', sheets: [{ s: 's8', L: 2, at: [0, 0] }] },
      leg2: { role: 'out', sheets: [{ s: 's8', L: 3, at: [0, 0] }] },
    },
    joints: [
      ['crank', [40, 0], 'leg1', [0, 0]],
      ['crank2', [40, 0], 'leg2', [0, 0]],
      ['leg1', [70, 0], 'leg2', [70, 0]],
    ],
    init: { deg: W4_REST[0], deg2: W4_REST[1], leg1: W4_LEG(-20, W4_REST[0]), leg2: W4_LEG(20, W4_REST[1]) },
    draw: W4_PATH,
    steps: [
      { role: 'drive', text: '첫째 서보가 한쪽 무릎을 움직여요', at: ['crank', [20, 0]] },
      { role: 'drive2', text: '둘째 서보가 반대쪽 무릎을 움직여요', at: ['crank2', [20, 0]] },
      { role: 'out', text: '두 다리 막대가 발끝에서 만나요', at: ['leg1', [35, 0]] },
      { role: 'out', text: '땅에서는 뒤로 밀고, 들어서 앞으로 가요', at: ['leg2', [40, 0]] },
    ],
    only: ['발끝이 비스듬히 둥근 길로만 움직여요', '발끝이 반대쪽 둥근 길로만 움직여요'],
    tips: [{ body: 'leg1', p: [70, 0] }],
    stat: (q) => { const p = PT(q, 'leg1', [70, 0]); return [['발 높이', `${Math.max(0, p[0] + W4_D).toFixed(0)} mm`], ['발 앞뒤', `${p[1].toFixed(0)} mm`]]; },
  },
];
