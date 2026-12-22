// 모터 1개 + 서보 1개
const ease = (u) => (1 - Math.cos(Math.PI * Math.max(0, Math.min(1, u)))) / 2;
export default [
  // A1: 모터가 미는 막대(push)가 초록 막대(ctl)를 흔든다. 초록 막대의 중심점은 서보가 정한다.
  //   초록 막대가 흔들리는 방향과 당기는 막대(pull) 방향이 직각에 가까우면 조금, 나란해질수록 크게 전해진다 → 팔 흔들림 12° ~ 38°
  {
    code: 'A1', servos: 1, motors: 1, short: '세기 바꾸기', name: '두드리는 세기를 바꾸는 팔',
    use: '모터는 똑같이 도는데, 서보로 살살 두드리기와 세게 두드리기를 바꿔요',
    boards: [[-20, 20]], posts: [[20, 25], [20, 75]],
    drives: {
      S1: { type: 'servo', at: [0, 0], rot: 0, range: [155, 205], arm: { s: 's5', from: -10 }, label: '서보 (세기)' },
      M1: { type: 'motor', at: [-90, -10], rot: 90, label: '모터 (두드리기)' },
    },
    rest: { S1: 205, M1: 0 },
    bodies: {
      ground: { role: 'fix', sheets: [{ s: 's7', L: 0, at: [20, 20], a: 90 }] },
      push: { role: 'carry', sheets: [{ s: 's7', L: 3, at: [0, 0] }, { s: 's3', L: 2, at: [0, 0] }], bolts: [[10, 0], [20, 0]] },
      ctl: { role: 'guide', sheets: [{ s: 'm6', L: 2, at: [0, -10] }] },
      pull: { role: 'carry', sheets: [{ s: 's7', L: 1, at: [0, 0] }] },
      arm: { role: 'out', sheets: [{ s: 's4', L: 2, at: [0, 0] }, { s: 's8', L: 1, at: [20, 0] }], bolts: [[20, 0], [30, 0]] },
    },
    joints: [
      ['M1', [20, 0], 'push', [0, 0]],
      ['push', [60, 0], 'ctl', [40, 0]],
      ['S1', [30, 0], 'ctl', [0, 0]],
      ['ctl', [40, -10], 'pull', [0, 0]],
      ['pull', [60, 0], 'arm', [0, 0]],
      ['ground', [20, 50], 'arm', [60, 0]],
    ],
    init: { push: [-70, -10, 38.2], ctl: [-27.2, -12.7, 83.7], pull: [-12.9, 26, 106.3], arm: [-29.7, 83.6, -34] },
    steps: [
      { role: 'motor', text: '모터가 같은 빠르기로 계속 돌아요', at: ['M1', [0, 0]] },
      { role: 'carry', text: '노란 막대가 초록 막대를 밀고 당겨요', at: ['push', [30, 0]] },
      { role: 'servo', text: '서보가 초록 막대의 중심점을 옮겨서 흔들리는 방향을 바꿔요', at: ['S1', [0, 0]] },
      { role: 'out', text: '방향이 맞을수록 힘이 많이 전해져서 파란 팔이 크게 두드려요', at: ['arm', [70, 0]] },
    ],
    tips: [{ body: 'arm', p: [90, 0] }],
    demo: {
      T: 16,
      at(t) {
        const u = t < 8 ? ease((t - 5) / 3) : 1 - ease((t - 13) / 3);
        return { act: { S1: 205 - 50 * u, M1: t * 180 }, obj: null, say: u < 0.05 ? '살살 두드려요' : u > 0.95 ? '세게 두드려요' : '서보가 세기를 바꿔요' };
      },
    },
  },
];
