import * as THREE from 'three';
import { buildLongNeckDino, EXPLODE } from '../src/long-neck-dino/assemble.js';
import { SHEETS, TRACK } from '../src/long-neck-dino/assembly.js';
import { solveNeck } from '../src/long-neck-dino/linkage.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'long-neck-dino', name: '목 긴 공룡 로봇', mods: 7 };

const DEG = Math.PI / 180;
const NECK = TRACK.neck, TAIL = TRACK.tail;
const ROLL_SPEED = 0.4 * 130 / 60 * Math.PI * 2 * TRACK.wheelR;   // 바퀴 굴리기: DC 모터 130 rpm의 40% (mm/s)
const NECK_SPEED = 35;      // 목 서보 (°/s)
const NECK_HOME = 40;       // 기능 조작을 시작할 때 목을 든 각. 꼬리를 떼도 서 있는 자세
const WAG_HZ = 0.6;         // 꼬리 흔들기 (1초에 몇 번)
const TIP_SPEED = 20;       // 기울어지는 빠르기 (°/s)
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)

// 균형: 앞바퀴 축이 받침점. 무게중심이 축보다 뒤로 얼마나 있는지는 2단계에서 계산한 값 (TRACK.balance, mm)
const AXLE = [TRACK.wheels.wheel_FR.pivot[2], TRACK.wheelR];       // [z, y]
const CELL_G = 23;                                                 // AA 건전지 하나 (g). 배터리케이스에 8개
const TAIL_G = 73;                                                 // 떼는 꼬리 (g)
const MOUTH_Z = -240;                                              // 목이 수평일 때 먹이를 매다는 자리
const CHEST = [-126.9, 9.4];                                       // 앞으로 기울면 바닥에 닿는 가슴 배터리 밑 [z, y]
const cos = (deg) => Math.cos(deg * DEG);

const TAILS = {
  on: { label: '꼬리 달기', key: 'tail', gram: 0, note: '긴 꼬리가 긴 목과 균형을 맞춰요. 먹이를 물고 목을 숙여도 뒷바퀴가 바닥에 있을까요?' },
  off: { label: '꼬리 떼기', key: 'none', gram: TAIL_G, note: '볼트 4개를 풀어 꼬리를 뗐어요. 목을 숙이면 무게중심이 앞바퀴보다 앞으로 가요.' },
};

// 무게중심이 앞바퀴 축보다 뒤로 있는 거리 (mm). 목을 숙인 값과 든 값 사이는 목의 수평 길이(cos)로 잇는다
function margin(deg, tail) {
  const at = (d) => TRACK.balance[`${TAILS[tail].key}|${d}`];
  const k = (cos(deg) - cos(NECK.maxDeg)) / (cos(NECK.minDeg) - cos(NECK.maxDeg));
  return at(NECK.maxDeg) + (at(NECK.minDeg) - at(NECK.maxDeg)) * k;
}
// 이 목 각도에서 뒷바퀴가 뜨기 시작하는 먹이 무게 (g). 0보다 작으면 먹이가 없어도 뜬다
const feedLimit = (deg, tail) => (TRACK.massG + 8 * CELL_G - TAILS[tail].gram) * margin(deg, tail)
  / (AXLE[0] - MOUTH_Z - NECK.arm * (1 - cos(deg)));

// 앞바퀴 축을 가운데로 앞으로 기울 때, 점 [z, y]가 바닥에 닿는 각 (rad)
function touchAngle([z, y]) {
  let lo = 0, hi = 0.6;
  for (let i = 0; i < 24; i++) {
    const m = (lo + hi) / 2;
    if ((y - AXLE[1]) * Math.cos(m) + (z - AXLE[0]) * Math.sin(m) > -AXLE[1]) lo = m; else hi = m;
  }
  return lo;
}
const TIP_ANGLE = touchAngle(CHEST);

// target 쪽으로 speed(1초에) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildLongNeckDino(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [1, 0.5, -0.75], fit: 1.66, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '왼쪽 앞 바퀴 모터', match: /^왼 앞 구동 모터 M1/ },
      { port: 'M1', label: '왼쪽 뒤 바퀴 모터', match: /^왼 뒤 구동 모터 M1/ },
      { port: 'M2', label: '오른쪽 앞 바퀴 모터', match: /^오른 앞 구동 모터 M2/ },
      { port: 'M2', label: '오른쪽 뒤 바퀴 모터', match: /^오른 뒤 구동 모터 M2/ },
      { port: 'OUT1', label: '목 서보', match: /^목 서보 OUT1/ },
      { port: 'OUT2', label: '꼬리 서보', match: /^꼬리 서보 OUT2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '안쪽 배터리케이스 → CPU 전원', match: /^가슴 배터리 안 \(/ },
      { port: '전원', label: '바깥 배터리케이스 → CPU 전원', match: /^가슴 배터리 바깥 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'wheels', afterHolder: last('02'), focusPt: new V3(...TRACK.wheels.wheel_FR.pivot),
        name: '★ 바퀴 시험: 모터 네 개가 바퀴를 하나씩 돌린다', short: '02 · ★ 바퀴 시험',
      },
      {
        id: 'neck', afterHolder: last('04'), focusPt: new V3(0, NECK.axis[1], NECK.axis[0] - NECK.arm),
        name: '★ 목 시험: 길이가 같은 막대 두 쌍이 머리를 늘 앞으로 향하게 한다', short: '04 · ★ 목 시험',
      },
      {
        id: 'tail', afterHolder: last('05'), focusPt: new V3(TAIL.axis[0], 100, TAIL.axis[1] + 100),
        name: '★ 꼬리 시험: 서보가 꼬리를 왼쪽과 오른쪽으로 흔든다', short: '05 · ★ 꼬리 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setWheels(0, 0); e.setNeck(0); e.setTail(0); }
      testing = id;
      const k = Math.sin(Math.PI * phase) ** 2;         // 갔다가 제자리로
      if (id === 'wheels') e.setWheels(120 * k, 120 * k);
      const s = Math.sin(2 * Math.PI * ease(phase));    // 0°에서 시작해 한쪽 끝, 다른 쪽 끝을 지나 제자리로
      if (id === 'neck') e.setNeck(s > 0 ? s * NECK.maxDeg : -s * NECK.minDeg);
      if (id === 'tail') e.setTail(s * TAIL.maxDeg);
    },
  });
  // 첫 구도에 목을 든 모습까지 들어오게 하고, 아래쪽 조작 패널에 바퀴가 가리지 않게 구도를 올린다
  e.setNeck(NECK.maxDeg);
  ad.full.union(partBounds(e.root));
  ad.full.expandByPoint(new V3(0, -90, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = dinoFn(e);
  return ad;
}

// ── 먹이 바구니(건전지) · 받침점 표시. 처음 쓸 때 만든다 ──
function createProps(e) {
  const mat = (color, o) => new THREE.MeshStandardMaterial({ color, roughness: 0.6, ...o });
  const helper = (o, parent) => { o.traverse((m) => { m.userData.noBounds = true; }); parent.add(o); return o; };
  let feed = null, cells = null, mark = null, tilt = 0;

  function makeFeed() {
    feed = new THREE.Group();
    const green = mat(0x3fa34d), rope = mat(0x8a6d3b);
    const put = (w, h, d, x, y, z, m) => {
      const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m);
      b.position.set(x, y, z);
      feed.add(b);
    };
    // 건전지 4개를 눕혀 담는 낮은 바구니. 목을 숙여 몸이 기울어도 바닥에 닿지 않는 높이
    put(64, 1.6, 56, 0, -41, 0, green);
    for (const s of [-1, 1]) {
      put(64, 10, 1.6, 0, -36, s * 27.2, green);
      put(1.6, 10, 56, s * 31.2, -36, 0, green);
      put(1, 32, 1, s * 31.2, -16, 0, rope);
    }
    put(63.4, 1, 1, 0, 0, 0, rope);
    cells = [-22.5, -7.5, 7.5, 22.5].map((x) => {
      const c = new THREE.Group();
      const a = new THREE.Mesh(new THREE.CylinderGeometry(7.1, 7.1, 36, 20), mat(0x2b2f36));
      const b = new THREE.Mesh(new THREE.CylinderGeometry(7.1, 7.1, 12.5, 20), mat(0xd99a2b, { metalness: 0.3 }));
      const n = new THREE.Mesh(new THREE.CylinderGeometry(2.7, 2.7, 2, 12), mat(0xc9ced6, { metalness: 0.5 }));
      a.position.y = -7; b.position.y = 17.25; n.position.y = 24.5;
      c.add(a, b, n);
      c.rotation.x = -Math.PI / 2;
      c.position.set(x, -33, 0);
      feed.add(c);
      return c;
    });
    // 머리 묶음의 원점은 아래 관절. 아래턱 밑에 매단다
    const [z0, y0] = solveNeck(0, NECK);
    feed.position.set(0, 83.2 - y0, MOUTH_Z - z0);
    helper(feed, e.pivots.head);
  }
  function makeMark() {             // 앞바퀴 양옆의 세모: 시소의 받침점
    mark = new THREE.Group();
    const shape = new THREE.Shape([new THREE.Vector2(0, 0), new THREE.Vector2(-24, -AXLE[1]), new THREE.Vector2(24, -AXLE[1])]);
    const geo = new THREE.ExtrudeGeometry(shape, { depth: 6, bevelEnabled: false }), red = mat(0xe0314b);
    for (const x of [134, -140]) {
      const m = new THREE.Mesh(geo, red);
      m.rotation.y = Math.PI / 2;
      m.position.x = x;
      mark.add(m);
    }
    mark.position.set(0, AXLE[1], AXLE[0]);
    helper(mark, e.root);
  }
  const level = () => { for (const o of [feed, mark]) if (o) o.rotation.x = tilt; };
  return {
    feed(on, n) {
      if (on && !feed) makeFeed();
      if (!feed) return;
      feed.visible = !!on;
      cells.forEach((c, i) => { c.visible = i < n; });
      level();
    },
    mark(on) { if (on && !mark) makeMark(); if (mark) mark.visible = !!on; level(); },
    tilt(a) { tilt = a; level(); },   // 몸이 기울어도 세모는 바닥에 서고 바구니는 곧게 매달린다
  };
}

// 기능 조작: 펼침 = 꼬리 · 먹이 물어 보기 · 먹이 · 꼬리 흔들기 · 바퀴 · 받침점 · 접힘 = 조절바
function dinoFn(e) {
  const props = createProps(e);
  const start = { tail: 'on', fed: false, wag: false, roll: false, mark: false, neck: NECK_HOME, feed: 2 };
  const v = { ...start };
  const live = { neck: 0, feed: start.feed };
  let on = false, tilt = 0, dist = 0, speed = 0;        // tilt: 앞으로 기운 각 (rad)
  let wagT = 0, wagAmp = 0;                             // 꼬리 흔들기: 지난 시간 · 폭 (0~1)
  let step = -1, t = 0;                                 // 먹이 물어 보기: 몇 번째 동작 · 지난 시간

  function setFed(x) { v.fed = x; props.feed(x, v.feed); }
  const goNeck = (deg) => () => { v.neck = deg; return live.neck === deg; };
  const STEPS = [
    goNeck(NECK.minDeg),
    () => t > 0.8,
    () => { setFed(true); return t > 2; },
    goNeck(NECK.maxDeg),
    () => t > 1.5,
    goNeck(NECK.minDeg),
    () => { if (t > 0.8) setFed(false); return t > 1.2; },
    goNeck(NECK_HOME),
  ];
  function stopTry() { step = -1; t = 0; }

  // 앞바퀴 축을 가운데로 몸을 기울인다. 모터가 멈춰 있으니 바퀴도 그만큼 앞으로 구른다
  function setTilt(a) {
    tilt = a;
    const c = Math.cos(a), s = Math.sin(a), [z, y] = AXLE;
    e.root.rotation.x = -a;
    e.root.position.set(0, y - (y * c + z * s), z - (z * c - y * s) - TRACK.wheelR * a);
    props.tilt(a);
  }

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'tail', label: '꼬리 균형 실험', wide: true, options: Object.entries(TAILS).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'try', label: '먹이 물어 보기', hot: true }] },
        { type: 'toggles', items: [{ id: 'fed', label: '먹이' }, { id: 'wag', label: '꼬리' }, { id: 'roll', label: '바퀴' }, { id: 'mark', label: '받침점' }] },
        { type: 'note', text: TAILS[v.tail].note },
        { type: 'bar', id: 'neck', label: '목 서보', col: 'ca', min: NECK.minDeg, max: NECK.maxDeg, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'feed', label: '먹이 건전지', col: 'cb', min: 1, max: 4, step: 1, fmt: (x) => `${Math.round(x)}개` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'mark') { v.mark = !!x; props.mark(v.mark); return; }
      if (id === 'tail') {                              // 목을 숙인 채로 떼어 볼 수 있다
        v.tail = x;
        if (x === 'off') v.wag = false;
        e.setExperiment(x === 'off');
        return 'rebuild';
      }
      if (id === 'feed') { v.feed = live.feed = Math.round(x); props.feed(v.fed, v.feed); return; }
      if (id === 'try') { if (step < 0) { step = 0; t = 0; v.roll = false; setFed(false); } return; }
      if (id === 'roll') { v.roll = !!x; if (v.roll) stopTry(); return; }
      if (id === 'wag') {
        v.wag = !!x;
        if (v.wag && v.tail === 'off') { v.tail = 'on'; e.setExperiment(false); return 'rebuild'; }   // 흔들려면 꼬리를 다시 단다
        return;
      }
      stopTry();                                        // 직접 조작하면 먹이 물어 보기를 멈춘다
      if (id === 'fed') setFed(!!x);
      if (id === 'neck') v.neck = x;
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      if (step >= 0 && speed === 0) {
        t += dt;
        if (STEPS[step]()) { step++; t = 0; }
        if (step >= STEPS.length) stopTry();
        moved = true;
      }
      if (live.neck !== v.neck) {
        live.neck = e.setNeck(approach(live.neck, v.neck, NECK_SPEED, dt));
        moved = true;
      }
      if (v.wag || wagAmp > 0) {
        wagAmp = Math.max(0, Math.min(1, wagAmp + (v.wag ? dt : -dt) * 2));
        wagT = wagAmp > 0 ? wagT + dt : 0;
        e.setTail(TAIL.maxDeg * wagAmp * Math.sin(2 * Math.PI * WAG_HZ * wagT));
        moved = true;
      }
      const lean = (v.fed ? v.feed * CELL_G : 0) > feedLimit(live.neck, v.tail) ? TIP_ANGLE : 0;
      if (tilt !== lean) {
        setTilt(approach(tilt / DEG, lean / DEG, TIP_SPEED, dt) * DEG);
        if (Math.abs(tilt - lean) < 1e-4) setTilt(lean);
        moved = true;
      }
      const want = v.roll && tilt === 0 ? ROLL_SPEED : 0;   // 뒷바퀴가 뜨면 달리지 않는다
      if (speed !== want) speed += Math.sign(want - speed) * Math.min(Math.abs(want - speed), ROLL_SPEED * dt);
      if (speed > 0) {
        dist += speed * dt;
        e.setWheels(dist, dist);
        moved = true;
      }
      return moved;
    },
    live,
    stats: () => [
      ['먹이', v.fed ? `${v.feed * CELL_G} g` : '없음'],
      ['뒷바퀴', tilt > 0.005 ? '떴어요' : '바닥에 있어요'],
    ],
    busy: () => step >= 0 || speed > 0 || wagAmp > 0 || live.neck !== v.neck,
    exit() {
      stopTry();
      Object.assign(v, start);
      Object.assign(live, { neck: 0, feed: start.feed });
      dist = speed = wagT = wagAmp = 0;
      on = false;
      setTilt(0);
      props.feed(false, v.feed);
      props.mark(false);
      e.reset();
    },
  };
}
