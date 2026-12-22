// 서보 + 모터 메커니즘 묶음 D: A5 길 바꾸기(서보 1 + 모터 5) · B1 닦는 팔(서보 2 + 모터 1) · B2 손끝 굴리기(서보 2 + 모터 2)
const D2R = Math.PI / 180;
const ease = (u) => (1 - Math.cos(Math.PI * Math.max(0, Math.min(1, u)))) / 2;
// 서보 각도를 -180° ~ 180° 로
const norm = (v) => ((v % 360) + 540) % 360 - 180;

// ── A5 ─────────────────────────────────────────────────────────────
// 입구 바퀴 2개(M1 · M2)를 얹은 판을 서보가 바로 돌려, 긴 물건이 나갈 방향을 겨눈다.
// 출구는 바퀴 3개: 왼쪽 문 = M4 · M3 사이, 오른쪽 문 = M3 · M5 사이. 가운데 바퀴 M3은 고른 길에 맞춰 도는 방향을 바꾼다.
//   출구 문 가운데로 곧게 들어가는 겨눔 각 = atan(1/2) = 26.565°. 물건은 늘 입구 바퀴나 출구 바퀴 한 쌍 이상에 물려 있다(길이 130).
const A5_TH = Math.atan(0.5) / D2R;
const A5_W = 90;                         // 바퀴 빠르기 (도/초)
const A5_V = 25 * A5_W * D2R;            // 물건 빠르기 (mm/초)
const A5_GO = 128 / A5_V;                // 보내는 시간
const A5 = {
  code: 'A5', servos: 1, motors: 5, short: '길 바꾸기', name: '물건을 두 길로 나누는 장치',
  use: '서보가 겨눈 쪽으로 바퀴가 물건을 보내서 왼쪽 길과 오른쪽 길로 나눠요',
  boards: [[50, -60], [50, 60]], posts: [],
  drives: {
    S1: { type: 'servo', at: [0, 0], rot: 0, range: [-A5_TH, A5_TH], arm: { s: 's5', from: -20 }, label: '서보 (길 고르기)' },
    M1: { type: 'motor', at: [0, -40], rot: -90, on: 'aim', y0: 37.4, out: 'wheel', label: '모터 1 (입구 왼쪽 바퀴)' },
    M2: { type: 'motor', at: [0, 40], rot: 90, on: 'aim', y0: 37.4, out: 'wheel', label: '모터 2 (입구 오른쪽 바퀴)' },
    M3: { type: 'motor', at: [90, 0], rot: 0, y0: 35, out: 'wheel', label: '모터 3 (가운데 바퀴)' },
    M4: { type: 'motor', at: [90, -90], rot: 0, y0: 35, out: 'wheel', label: '모터 4 (왼쪽 길 바퀴)' },
    M5: { type: 'motor', at: [90, 90], rot: 0, y0: 35, out: 'wheel', label: '모터 5 (오른쪽 길 바퀴)' },
  },
  rest: { S1: -A5_TH, M1: 0, M2: 0, M3: 0, M4: 0, M5: 0 },
  bodies: {
    ground: { role: 'fix', sheets: [] },
    // 서보 팔의 핀 2개에 얹힌 판(층 2) + 모터 2개를 매단 판(층 3)
    aim: { role: 'out', sheets: [{ s: 'm6', L: 2, at: [-20, -5] }, { s: 'm6', L: 3, at: [5, -25], a: 90 }], bolts: [[5, -5], [5, 5]] },
  },
  joints: [['S1', [20, 0], 'aim', [20, 0]], ['S1', [-20, 0], 'aim', [-20, 0]]],
  init: { aim: [0, 0, -A5_TH] },
  steps: [
    { role: 'servo', text: '서보가 파란 판을 돌려 보낼 길을 겨눠요', at: ['S1', [0, 0]] },
    { role: 'motor', text: '입구 바퀴 두 개가 서로 반대로 돌며 물건을 밀어내요', at: ['M1', [0, 0]] },
    { role: 'motor', text: '가운데 바퀴는 고른 길에 맞춰 도는 방향을 바꿔요', at: ['M3', [0, 0]] },
    { role: 'motor', text: '바깥 바퀴가 물건을 이어받아 끝까지 보내요', at: ['M4', [0, 0]] },
  ],
  tips: [{ body: 'aim', p: [30, 0] }],
  object: { shape: 'box', w: 130, d: 30.8, y0: 70, y1: 88 },
  demo: {
    T: 2 * (A5_GO + 3.4),
    at(t) {
      const H = A5_GO + 3.4, k = t < H ? 0 : 1, u = t - k * H, side = k ? 1 : -1;     // k = 0 왼쪽(z-), 1 오른쪽
      // 한 길: 0.6초 물건 놓기 → 보내기 → 0.6초 쉼 → 2.2초 동안 서보가 반대쪽을 겨눔
      const go = Math.max(0, Math.min(A5_GO, u - 0.6)), turn = ease((u - A5_GO - 1.2) / 2.2);
      const S1 = side * A5_TH * (1 - 2 * turn), w = A5_W * (go + k * A5_GO);
      // 왼쪽 길에서 M3은 물건의 오른쪽(z+)에 닿고, 오른쪽 길에서는 왼쪽(z-)에 닿는다
      const act = { S1, M1: -w, M2: w, M3: A5_W * (k ? A5_GO - go : go), M4: -w, M5: w };
      const s = -40 + 25 * D2R * A5_W * go, a = side * A5_TH;
      const obj = u < A5_GO + 1.2 ? { x: s * Math.cos(a * D2R), z: s * Math.sin(a * D2R), a } : null;
      return { act, obj, say: u < A5_GO + 0.6 ? (k ? '오른쪽 길로 보내요' : '왼쪽 길로 보내요') : obj ? '다 보냈어요' : '서보가 반대쪽 길을 겨눠요' };
    },
  },
};

// ── B1 ─────────────────────────────────────────────────────────────
// 5막대: 서보 축 (∓50, 70), 팔 30, 왼쪽 파란 팔은 핀 → 만나는 점 (70, 5), 오른쪽 노란 막대 90, 원판 중심은 파란 팔의 (135, 0)
const B1 = (() => {
  const A = 50, ZS = 70, CR = 30, J = [70, 5], L2 = 90, WX = 135;
  const linkage = (a1, a2) => {
    const p1 = [-A + CR * Math.cos(a1 * D2R), ZS + CR * Math.sin(a1 * D2R)], p2 = [A + CR * Math.cos(a2 * D2R), ZS + CR * Math.sin(a2 * D2R)];
    const l1 = Math.hypot(...J), dx = p2[0] - p1[0], dz = p2[1] - p1[1], d = Math.hypot(dx, dz);
    const u = (l1 * l1 - L2 * L2 + d * d) / (2 * d), h = Math.sqrt(Math.max(0, l1 * l1 - u * u));
    const j = [p1[0] + (u * dx + h * dz) / d, p1[1] + (u * dz - h * dx) / d];
    const th = Math.atan2(j[1] - p1[1], j[0] - p1[0]) - Math.atan2(J[1], J[0]);
    return { W: [p1[0] + WX * Math.cos(th), p1[1] + WX * Math.sin(th)], th, p1, p2, j };
  };
  // 원판을 원하는 자리(t)에 두는 서보 각도 (뉴턴법)
  const solve = (t, from) => {
    let [a1, a2] = from;
    for (let i = 0; i < 40; i++) {
      const w = linkage(a1, a2).W, e = [t[0] - w[0], t[1] - w[1]];
      if (Math.hypot(...e) < 1e-6) break;
      const u = linkage(a1 + 1e-4, a2).W, v = linkage(a1, a2 + 1e-4).W;
      const a = (u[0] - w[0]) / 1e-4, b = (v[0] - w[0]) / 1e-4, c = (u[1] - w[1]) / 1e-4, d = (v[1] - w[1]) / 1e-4, det = a * d - b * c;
      const s1 = (d * e[0] - b * e[1]) / det, s2 = (a * e[1] - c * e[0]) / det, k = Math.min(1, 5 / Math.max(1e-9, Math.abs(s1), Math.abs(s2)));
      a1 += s1 * k; a2 += s2 * k;
    }
    return [a1, a2];
  };
  // ㄹ자 길
  const ROWS = [-76, -56, -36], XL = -46, XR = 20;
  const PTS = [[XR, ROWS[0]], [XL, ROWS[0]], [XL, ROWS[1]], [XR, ROWS[1]], [XR, ROWS[2]], [XL, ROWS[2]], [XR, ROWS[0]]];
  const DUR = [3, 1, 3, 1, 3, 3];
  const SAY = ['첫 줄을 왼쪽으로 닦아요', '한 줄 내려가요', '둘째 줄을 오른쪽으로 닦아요', '한 줄 내려가요', '셋째 줄을 왼쪽으로 닦아요', '처음 자리로 돌아가요'];
  const T = DUR.reduce((s, v) => s + v, 0);
  const goal = (t) => {
    t = ((t % T) + T) % T;
    let i = 0;
    while (i < DUR.length - 1 && t > DUR[i]) t -= DUR[i++];
    const u = ease(t / DUR[i]);
    return { i, p: [PTS[i][0] + (PTS[i + 1][0] - PTS[i][0]) * u, PTS[i][1] + (PTS[i + 1][1] - PTS[i][1]) * u] };
  };
  let table = null;                                   // 길을 따라 이어서 푼 표 (처음 한 번만)
  const angles = (t) => {
    if (!table) { table = []; let a = solve(PTS[0], [15, -55]); for (let i = 0; i <= 280; i++) { a = solve(goal(T * i / 280).p, a); table.push(a); } }
    return solve(goal(t).p, table[Math.round((((t % T) + T) % T) / T * 280)]);
  };
  const start = solve(PTS[0], [15, -55]), q = linkage(...start);
  return {
    code: 'B1', servos: 2, motors: 1, short: '닦는 팔', name: '유리창을 구석구석 닦는 팔',
    use: '서보 두 개가 천을 붙인 원판을 원하는 자리로 옮기고, 모터가 원판을 돌려 유리를 닦아요',
    boards: [[0, -10], [0, 110]], posts: [],
    drives: {
      S1: { type: 'servo', at: [-A, ZS], rot: 90, range: [-43, 76], arm: { s: 's5', from: -10 }, label: '서보 1 (왼쪽 팔)' },
      S2: { type: 'servo', at: [A, ZS], rot: 90, range: [-106.5, 4], arm: { s: 's5', from: -10 }, label: '서보 2 (오른쪽 팔)' },
      M1: { type: 'motor', at: [WX, 0], rot: 0, on: 'wiper', out: 'wheel', label: '모터 (닦는 원판)' },
    },
    rest: { S1: start[0], S2: start[1], M1: 0 },
    glass: { x: -13, z: -56, w: 120, d: 96, y0: 85.5, y1: 87.5 },   // 원판 윗면(82.8)과의 사이는 천 두께
    bodies: {
      ground: { role: 'fix', sheets: [] },
      // 파란 팔: 긴 띠(층 2) + 모터를 매단 판(층 1) + 바닥을 짚는 발
      wiper: { role: 'out', sheets: [{ s: 's7', L: 2, at: [0, 0] }, { s: 'mid', L: 1, at: [50, -5] }], bolts: [[50, 0], [60, 0]], feet: [[90, -5]] },
      link: { role: 'carry', sheets: [{ s: 's12', L: 2, at: [-20, 0] }] },
    },
    joints: [
      ['S1', [30, 0], 'wiper', [0, 0]],
      ['S2', [30, 0], 'link', [0, 0]],
      ['wiper', J, 'link', [L2, 0]],
    ],
    init: { wiper: [...q.p1, q.th / D2R], link: [...q.p2, Math.atan2(q.j[1] - q.p2[1], q.j[0] - q.p2[0]) / D2R] },
    steps: [
      { role: 'servo', text: '서보 두 개가 팔을 따로따로 돌려요', at: ['S1', [0, 0]] },
      { role: 'carry', text: '노란 막대와 파란 팔이 한 점에서 만나 서로 붙잡아요', at: ['link', [45, 0]] },
      { role: 'out', text: '두 서보 각도를 맞추면 파란 팔 끝이 원하는 자리로 가요', at: ['wiper', [40, 0]] },
      { role: 'motor', text: '끝의 원판이 빙글빙글 돌며 ㄹ자로 지나가 문질러 닦아요', at: ['M1', [0, 0]] },
    ],
    tips: [{ body: 'wiper', p: [WX, 0] }],
    demo: {
      T,
      at(t) {
        const [S1, S2] = angles(t);
        return { act: { S1, S2, M1: 210 * t }, obj: null, say: SAY[goal(t).i] };
      },
    },
  };
})();

// ── B2 ─────────────────────────────────────────────────────────────
// 손가락 = 바닥 축(∓45, 35)에 걸린 긴 띠. 바퀴 중심은 축에서 H 떨어져 있고, 서보 팔(20) → 막대(40) → 손가락의 50 자리.
const B2 = (() => {
  const GX = 45, GZ = 35, TAU = Math.atan2(35, 65), H = Math.hypot(65, 35), RC = 20, GRIP = 2 * (25 + RC) - 1.2, OPEN = 114;
  const SX = 30, SZ = 10, CR = 20, ROD = 40, RHO = 50, SHIFT = 15;
  // 손가락 각도(세로에서 x→z 쪽, 라디안) → 바퀴 중심
  const tip = (side, a) => [side * GX + H * Math.sin(a), GZ - H * Math.cos(a)];
  // 통 중심 x 와 두 바퀴 간격 D → 두 손가락 각도
  const fingers = (X, D) => {
    let aL = Math.asin((X - D / 2 + GX) / H), aR = Math.asin((X + D / 2 - GX) / H);
    const f = (p, q) => { const l = tip(-1, p), r = tip(1, q); return [(l[0] + r[0]) / 2 - X, Math.hypot(r[0] - l[0], r[1] - l[1]) - D]; };
    for (let i = 0; i < 30; i++) {
      const e = f(aL, aR);
      if (Math.hypot(...e) < 1e-9) break;
      const u = f(aL + 1e-6, aR), v = f(aL, aR + 1e-6);
      const a = (u[0] - e[0]) / 1e-6, b = (v[0] - e[0]) / 1e-6, c = (u[1] - e[1]) / 1e-6, d = (v[1] - e[1]) / 1e-6, det = a * d - b * c;
      aL -= (d * e[0] - b * e[1]) / det; aR -= (a * e[1] - c * e[0]) / det;
    }
    return [aL, aR];
  };
  const G0 = [-GX - RHO * Math.sin(TAU), GZ - RHO * Math.cos(TAU)];     // 왼손가락의 막대 자리
  const rodEnd = (a) => { const x = G0[0] + GX, z = G0[1] - GZ; return [-GX + x * Math.cos(a) - z * Math.sin(a), GZ + x * Math.sin(a) + z * Math.cos(a)]; };
  const servoL = (a) => {                                               // 왼손가락 각도 → 왼쪽 서보 각도(도)
    const P = rodEnd(a), dx = P[0] + SX, dz = P[1] - SZ, d = Math.hypot(dx, dz);
    return norm((Math.atan2(dz, dx) + Math.acos((d * d + CR * CR - ROD * ROD) / (2 * d * CR))) / D2R);
  };
  const S1of = (a) => servoL(a), S2of = (a) => norm(180 - servoL(-a));  // 오른쪽은 좌우를 뒤집은 것

  const [r0L, r0R] = fingers(0, OPEN);
  const A = rodEnd(r0L), phi = S1of(r0L) * D2R;
  const rodAng = Math.atan2(SZ + CR * Math.sin(phi) - A[1], -SX + CR * Math.cos(phi) - A[0]) / D2R;
  const lever = Math.atan2(-Math.cos(TAU), -Math.sin(TAU)) / D2R;       // 왼손가락 띠의 방향
  const [gL, gR] = fingers(0, GRIP), Z0 = (tip(-1, gL)[1] + tip(1, gR)[1]) / 2;

  return {
    code: 'B2', servos: 2, motors: 2, short: '손끝 굴리기', name: '두 손끝으로 통을 굴리는 손',
    use: '엄지와 검지로 연필을 굴리듯, 통을 물고 제자리에서 돌리거나 옆으로 옮겨요',
    boards: [[0, 0]], posts: [[-GX, 45], [-GX, 55], [GX, 45], [GX, 55]],
    drives: {
      S1: { type: 'servo', at: [-SX, SZ], rot: 90, range: [-118, -50], arm: { s: 's4', from: -10 }, label: '서보 1 (왼손가락)' },
      S2: { type: 'servo', at: [SX, SZ], rot: 90, range: [-130, -62], arm: { s: 's4', from: -10 }, label: '서보 2 (오른손가락)' },
      M1: { type: 'motor', at: [65, 35], rot: -90, on: 'fingerL', out: 'wheel', label: '모터 1 (왼쪽 손끝)' },
      M2: { type: 'motor', at: [65, -35], rot: 90, on: 'fingerR', out: 'wheel', label: '모터 2 (오른쪽 손끝)' },
    },
    rest: { S1: S1of(r0L), S2: S2of(r0R), M1: 0, M2: 0 },
    bodies: {
      ground: { role: 'fix', sheets: [{ s: 's4', L: 0, at: [-GX, GZ], a: 90 }, { s: 's4', L: 0, at: [GX, GZ], a: 90 }] },
      fingerL: { role: 'out', sheets: [{ s: 's8', L: 1, at: [0, 0] }], feet: [[30, 0]] },
      fingerR: { role: 'out', sheets: [{ s: 's8', L: 1, at: [0, 0] }], feet: [[30, 0]] },
      rodL: { role: 'carry', sheets: [{ s: 's5', L: 2, at: [0, 0] }] },
      rodR: { role: 'carry', sheets: [{ s: 's5', L: 2, at: [0, 0] }] },
    },
    joints: [
      ['ground', [-GX, GZ], 'fingerL', [0, 0]],
      ['ground', [GX, GZ], 'fingerR', [0, 0]],
      ['fingerL', [RHO, 0], 'rodL', [0, 0]],
      ['fingerR', [RHO, 0], 'rodR', [0, 0]],
      ['S1', [CR, 0], 'rodL', [ROD, 0]],
      ['S2', [CR, 0], 'rodR', [ROD, 0]],
    ],
    init: {
      fingerL: [-GX, GZ, lever + r0L / D2R], fingerR: [GX, GZ, 180 - lever + r0R / D2R],
      rodL: [A[0], A[1], rodAng], rodR: [-A[0], A[1], 180 - rodAng],
    },
    steps: [
      { role: 'servo', text: '서보 두 개가 손가락을 하나씩 움직여요', at: ['S1', [0, 0]] },
      { role: 'motor', text: '두 손끝의 바퀴가 통을 살짝 물어요', at: ['M1', [0, 0]] },
      { role: 'motor', text: '두 바퀴가 같은 쪽으로 돌면 통이 제자리에서 굴러요', at: ['M2', [0, 0]] },
      { role: 'out', text: '두 손가락이 같은 쪽으로 가면 문 채로 옆으로 옮겨져요', at: ['fingerR', [40, 0]] },
    ],
    tips: [{ body: 'fingerL', p: [65, 0] }, { body: 'fingerR', p: [65, 0] }],
    object: { shape: 'cyl', r: RC, y0: 6.6, y1: 86, grip: [] },
    demo: {
      T: 14,
      at(t) {
        // 벌림 → 물기(1~2.5) → 제자리 돌리기(2.5~5.5) → 오른쪽(5.5~7) → 굴리며 왼쪽(7.2~10.2) → 가운데(10.4~11.9) → 놓기(12~13.5)
        const D = OPEN + (GRIP - OPEN) * (ease((t - 1) / 1.5) - ease((t - 12) / 1.5));
        const X = SHIFT * (ease((t - 5.5) / 1.5) - 2 * ease((t - 7.2) / 3) + ease((t - 10.4) / 1.5));
        const [aL, aR] = fingers(X, D);
        // 바퀴: 제자리 3초 + 왼쪽으로 가는 3초 동안 약 163°/s (부드럽게 시작하고 멈춤)
        const W = 864 / 5.3;
        const spin = (t0, d) => { const u = Math.max(0, Math.min(d, t - t0)), r = 0.3; return W * (u < r ? u * u / (2 * r) : u < d - r ? u - r / 2 : d - r - (d - u) * (d - u) / (2 * r)); };
        const M = spin(2.6, 2.9) + spin(7.2, 3);      // 합 864° → 통이 꼭 3바퀴
        const l = tip(-1, aL), r = tip(1, aR), gripped = t >= 2.5 && t <= 12;
        // 물린 통은 바퀴 겉면과 같이 굴러요 (바퀴의 실제 회전 = 모터 + 손가락 기울기)
        const turn = -(25 / RC) * (M + (gripped ? (aL + aR) / 2 / D2R : 0));
        const obj = gripped ? { x: (l[0] + r[0]) / 2, z: (l[1] + r[1]) / 2, a: turn } : { x: 0, z: Z0, a: turn };
        const say = t < 1 ? '두 손끝이 벌어져 있어요' : t < 2.5 ? '통을 살짝 물어요' : t < 5.5 ? '제자리에서 빙글빙글 굴려요' : t < 7.2 ? '문 채로 오른쪽으로 옮겨요' : t < 10.3 ? '굴리면서 왼쪽으로 옮겨요' : t < 12 ? '가운데로 돌아와요' : '살며시 놓아요';
        return { act: { S1: S1of(aL), S2: S2of(aR), M1: M, M2: M }, obj, say };
      },
    },
  };
})();

export default [A5, B1, B2];
