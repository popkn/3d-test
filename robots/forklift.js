import * as THREE from 'three';
import { buildForklift, EXPLODE } from '../src/forklift/assemble.js';
import { SHEETS, TRACK } from '../src/forklift/assembly.js';
import { solveFork } from '../src/forklift/linkage.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'forklift', name: '지게차 로봇', mods: 7 };

const DEG = Math.PI / 180;
const FORK = TRACK.fork, TIP = TRACK.tip;
const ROLL_SPEED = 0.4 * 130 / 60 * Math.PI * 2 * TRACK.wheelR;   // 바퀴 굴리기: DC 모터 130 rpm의 40% (mm/s)
const FORK_SPEED = 30;      // 포크 서보 (°/s)
const TIP_SPEED = 30;       // 기울어지는 빠르기 (°/s)
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)

// 넘어짐: 앞바퀴 축이 받침점. 뒤쪽 무게(몸 + 건전지)가 짐과 맞선다. 값은 2단계에서 계산한 무게 (TRACK)
const AXLE = [TRACK.wheels.wheel_FR.pivot[2], TRACK.wheelR];       // [z, y]
const BODY_MOMENT = TRACK.massG * (TRACK.cg[2] - AXLE[0]);
const AA_MOMENT = TIP.aaG * (TIP.aaCenter[2] - AXLE[0]);
const LOAD_ARM = BODY_MOMENT / TIP.loadG['0|끝'];                  // 팔이 수평일 때 받침점에서 짐까지 (mm)
const FORK_TIP = [-129, -43.5];     // 포크 아래 관절에서 포크 끝 밑까지 [z, y]
const NOSE = [-80, 9];              // 앞으로 기울면 바닥에 닿는 차체 앞 끝 (배터리 밑) [z, y]

const AA_COUNT = Math.round(TIP.aaG / 24);                          // AA 건전지 하나 24 g
const WEIGHTS = {
  empty: { label: '빈 상자', note: '앞바퀴가 시소의 받침점이에요. 뒤 상자가 비었을 때 무거운 짐을 들면 어떻게 될까요?' },
  full: { label: `건전지 ${AA_COUNT}개`, note: `뒤 상자에 건전지 ${AA_COUNT}개를 넣었어요. 같은 짐을 다시 들어 보고 뒷바퀴를 살펴보세요.` },
};

// 이 팔 각도에서 뒷바퀴가 뜨기 시작하는 짐 (g, 포크 끝에 실었을 때)
const loadLimit = (deg, aa) => (BODY_MOMENT + (aa ? AA_MOMENT : 0)) / (LOAD_ARM - FORK.arm * (1 - Math.cos(deg * DEG)));

// 앞바퀴 축을 가운데로 앞으로 기울 때, 점 [z, y]가 바닥에 닿는 각 (rad)
function touchAngle([z, y]) {
  let lo = 0, hi = 0.6;
  for (let i = 0; i < 24; i++) {
    const m = (lo + hi) / 2;
    if ((y - AXLE[1]) * Math.cos(m) + (z - AXLE[0]) * Math.sin(m) > -AXLE[1]) lo = m; else hi = m;
  }
  return lo;
}
const NOSE_ANGLE = touchAngle(NOSE);
function tipAngle(deg) {            // 포크 끝이나 차체 앞 끝이 바닥에 닿을 때까지 기운다
  const { pin } = solveFork(deg, FORK);
  return Math.min(NOSE_ANGLE, touchAngle([pin[0] + FORK_TIP[0], pin[1] + FORK_TIP[1]]));
}

// target 쪽으로 speed(1초에) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildForklift(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [1, 0.5, -0.75], fit: 1.85, minDist: 20 },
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
      { port: 'OUT1', label: '포크 서보', match: /^포크 서보 OUT1/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '앞 배터리케이스 → CPU 전원', match: /^앞 배터리 \(/ },
      { port: '전원', label: '뒤 배터리케이스 → CPU 전원', match: /^뒤 배터리 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'wheels', afterHolder: last('02'), focusPt: new V3(...TRACK.wheels.wheel_FR.pivot),
        name: '★ 바퀴 시험: 모터 네 개가 바퀴를 하나씩 돌린다', short: '02 · ★ 바퀴 시험',
      },
      {
        id: 'fork', afterHolder: last('04'), focusPt: new V3(0, FORK.axis[1], FORK.axis[0] - FORK.arm),
        name: '★ 포크 시험: 길이가 같은 막대 두 쌍이 포크를 늘 수평으로 든다', short: '04 · ★ 포크 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setWheels(0, 0); e.setFork(0); }
      testing = id;
      const k = Math.sin(Math.PI * phase) ** 2;         // 갔다가 제자리로
      if (id === 'wheels') e.setWheels(120 * k, 120 * k);
      if (id === 'fork') {
        const s = Math.sin(2 * Math.PI * ease(phase));  // 0°에서 시작해 위 끝, 아래 끝을 지나 제자리로
        e.setFork(s > 0 ? s * FORK.maxDeg : -s * FORK.minDeg);
      }
    },
  });
  // 첫 구도에 포크가 움직이는 끝까지 들어오게 하고, 아래쪽 조작 패널에 바퀴가 가리지 않게 구도를 올린다
  for (const deg of [FORK.minDeg, FORK.maxDeg]) {
    e.setFork(deg);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -90, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = forkliftFn(e);
  return ad;
}

// ── 짐 상자 · 건전지 · 받침점 표시. 처음 쓸 때 만든다 ──
function createProps(e) {
  const mat = (color, o) => new THREE.MeshStandardMaterial({ color, roughness: 0.6, ...o });
  const helper = (o, parent) => { o.traverse((m) => { m.userData.noBounds = true; }); parent.add(o); return o; };
  let load = null, cells = null, mark = null;

  function makeLoad() {
    const { pin } = solveFork(0, FORK);
    load = new THREE.Group();
    const box = new THREE.Mesh(new THREE.BoxGeometry(60, 1, 34), mat(0x2f7de1));
    const band = new THREE.Mesh(new THREE.BoxGeometry(60.8, 1, 7), mat(0xffffff));
    load.add(box, band);
    // 포크 묶음의 원점은 아래 관절. 포크 윗면의 볼트 머리 위에 놓는다
    load.position.set(0, -37.5, AXLE[0] - LOAD_ARM - pin[0]);
    helper(load, e.pivots.fork);
  }
  function makeCells() {
    cells = new THREE.Group();
    const body = new THREE.CylinderGeometry(7.1, 7.1, 36, 20), top = new THREE.CylinderGeometry(7.1, 7.1, 12.5, 20), cap = new THREE.CylinderGeometry(2.7, 2.7, 2, 12);
    const black = mat(0x2b2f36), gold = mat(0xd99a2b, { metalness: 0.3 }), steel = mat(0xc9ced6, { metalness: 0.5 });
    // 상자 모서리의 L자와 바닥 볼트를 피해 2줄로 세운다
    const cols = AA_COUNT / 2;
    for (let i = 0; i < cols; i++) for (const z of [-7.5, 7.5]) {
      const c = new THREE.Group();
      const a = new THREE.Mesh(body, black), b = new THREE.Mesh(top, gold), n = new THREE.Mesh(cap, steel);
      a.position.y = 18; b.position.y = 42.25; n.position.y = 49.5;
      c.add(a, b, n);
      c.position.set((i - (cols - 1) / 2) * 14.4, 64.5, TIP.aaCenter[2] + z);
      cells.add(c);
    }
    helper(cells, e.root);
  }
  function makeMark() {             // 앞바퀴 양옆의 세모: 시소의 받침점
    mark = new THREE.Group();
    const shape = new THREE.Shape([new THREE.Vector2(0, 0), new THREE.Vector2(-24, -AXLE[1]), new THREE.Vector2(24, -AXLE[1])]);
    const geo = new THREE.ExtrudeGeometry(shape, { depth: 6, bevelEnabled: false }), red = mat(0xe0314b);
    for (const x of [106, -112]) {
      const m = new THREE.Mesh(geo, red);
      m.rotation.y = Math.PI / 2;
      m.position.x = x;
      mark.add(m);
    }
    mark.position.set(0, AXLE[1], AXLE[0]);
    helper(mark, e.root);
  }
  return {
    load(on, g) {
      if (on && !load) makeLoad();
      if (!load) return;
      load.visible = !!on;
      const h = 14 + g * 0.1;       // 무거울수록 높은 상자
      load.children.forEach((m, i) => { m.scale.y = h + i * 0.8; m.position.y = h / 2; });
    },
    cells(on) { if (on && !cells) makeCells(); if (cells) cells.visible = !!on; },
    mark(on) { if (on && !mark) makeMark(); if (mark) mark.visible = !!on; },
    level(tilt) { if (mark) mark.rotation.x = tilt; },   // 몸이 기울어도 세모는 바닥에 선다
  };
}

// 기능 조작: 펼침 = 뒤 상자 · 짐 들어 보기 · 짐 · 포크 · 바퀴 · 받침점 · 접힘 = 조절바
function forkliftFn(e) {
  const props = createProps(e);
  const start = { weight: 'empty', loaded: false, up: false, roll: false, mark: false, fork: 0, load: 300 };
  const v = { ...start };
  const live = { fork: 0, load: start.load };
  let on = false, tilt = 0, dist = 0, speed = 0;        // tilt: 앞으로 기운 각 (rad)
  let step = -1, t = 0;                                 // 짐 들어 보기: 몇 번째 동작 · 지난 시간

  function setLoad(x) { v.loaded = x; props.load(x, v.load); }
  function moveFork(deg) { v.fork = deg; v.up = deg > 0; }
  const goFork = (deg) => () => { moveFork(deg); return live.fork === deg; };
  const STEPS = [
    goFork(FORK.minDeg),
    () => { setLoad(true); return t > 0.5; },
    goFork(FORK.maxDeg),
    () => t > 1.8,
    goFork(FORK.minDeg),
    () => { if (t > 0.5) setLoad(false); return t > 0.5; },
    goFork(0),
  ];
  function stopTry() { step = -1; t = 0; }

  // 앞바퀴 축을 가운데로 몸을 기울인다. 모터가 멈춰 있으니 바퀴도 그만큼 앞으로 구른다
  function setTilt(a) {
    tilt = a;
    const c = Math.cos(a), s = Math.sin(a), [z, y] = AXLE;
    e.root.rotation.x = -a;
    e.root.position.set(0, y - (y * c + z * s), z - (z * c - y * s) - TRACK.wheelR * a);
    props.level(a);
  }

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'weight', label: '뒤쪽 무게추 상자', wide: true, options: Object.entries(WEIGHTS).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'try', label: '짐 들어 보기', hot: true }] },
        { type: 'toggles', items: [{ id: 'loaded', label: '짐' }, { id: 'up', label: '포크' }, { id: 'roll', label: '바퀴' }, { id: 'mark', label: '받침점' }] },
        { type: 'note', text: WEIGHTS[v.weight].note },
        { type: 'bar', id: 'fork', label: '포크 서보', col: 'ca', min: FORK.minDeg, max: FORK.maxDeg, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'load', label: '짐 무게', col: 'cb', min: 100, max: 500, step: 10, fmt: (x) => `${Math.round(x)} g` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'mark') { v.mark = !!x; props.mark(v.mark); props.level(tilt); return; }
      if (id === 'weight') { v.weight = x; props.cells(x === 'full'); return 'rebuild'; }   // 짐을 든 채로 바꿔 볼 수 있다
      if (id === 'load') { v.load = live.load = x; props.load(v.loaded, x); return; }
      if (id === 'try') { if (step < 0) { step = 0; t = 0; v.roll = false; setLoad(false); } return; }
      if (id === 'roll') { v.roll = !!x; if (v.roll) stopTry(); return; }
      stopTry();                                        // 직접 조작하면 짐 들어 보기를 멈춘다
      if (id === 'loaded') setLoad(!!x);
      if (id === 'up') moveFork(x ? FORK.maxDeg : 0);
      if (id === 'fork') moveFork(x);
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
      if (live.fork !== v.fork) {
        live.fork = e.setFork(approach(live.fork, v.fork, FORK_SPEED, dt));
        moved = true;
      }
      const heavy = v.loaded && v.load > loadLimit(live.fork, v.weight === 'full');
      const lean = heavy ? tipAngle(live.fork) : 0;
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
      ['포크 높이', `${Math.round(e.getForkHeight())} mm`],
      ['뒷바퀴', tilt > 0.005 ? '떴어요' : '바닥에 있어요'],
    ],
    busy: () => step >= 0 || speed > 0 || live.fork !== v.fork,
    exit() {
      stopTry();
      Object.assign(v, start);
      Object.assign(live, { fork: 0, load: start.load });
      dist = speed = 0;
      on = false;
      setTilt(0);
      props.load(false, v.load);
      props.cells(false);
      props.mark(false);
      e.reset();
    },
  };
}
