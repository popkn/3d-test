import * as THREE from 'three';
import { buildFishingBear, EXPLODE } from '../src/fishing-bear/assemble.js';
import { SHEETS, TRACK } from '../src/fishing-bear/assembly.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'fishing-bear', name: '낚시하는 곰 로봇', mods: 6 };

const DEG = Math.PI / 180;
const ARM = TRACK.arm;
const UP_SPEED = 60;        // 짐이 없을 때 서보가 드는 빠르기 (°/s). 힘이 들수록 느려진다
const DOWN_SPEED = 45;
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)

// 지레: 어깨 서보가 받침점. 드는 힘(kg·cm) = 팔과 고개를 드는 힘 + 물고기 무게 × 어깨에서 물고기까지 수평 거리
const SERVO_MAX = 4;                                               // 서보가 낼 수 있는 힘 (kg·cm)
const FISH_G = 27.7, CELL_G = 23;                                  // 물고기, AA 건전지 하나 (g)
const BODY = { flat: 0.843, up: 0.441 };                           // 팔과 고개를 드는 힘: 수평일 때, 끝까지 들었을 때 (도면 생성기의 계산값)

const SPOTS = {
  tip: { label: '낚싯대 끝', at: ARM.tip, note: '물고기가 어깨에서 멀어요. 옆에 선 힘 막대의 주황색이 물고기를 드는 힘이에요.' },
  mid: { label: '안쪽 구멍', at: ARM.mid, note: '같은 물고기를 어깨 가까이로 옮겼어요. 힘 막대의 주황색이 어떻게 바뀌었나요?' },
};
const bodyForce = (deg) => BODY.flat + (BODY.up - BODY.flat) * deg / ARM.maxDeg;
const fishForce = (deg, spot, cells) => (FISH_G + cells * CELL_G) * SPOTS[spot].at * Math.cos(deg * DEG) / 10000;

// target 쪽으로 speed(1초에) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildFishingBear(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.95, 0.4, -1], fit: 1.56, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'OUT1', label: '어깨 서보', match: /^어깨 서보 OUT1/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '앞 배터리케이스 → CPU 전원', match: /^배터리 앞 \(/ },
      { port: '전원', label: '뒤 배터리케이스 → CPU 전원', match: /^배터리 뒤 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'arm', afterHolder: last('05'), focusPt: new V3(0, ARM.axis[1] + 30, ARM.axis[0] - 60),
        name: '★ 낚싯대 시험: 서보 하나가 낚싯대를 들면 막대가 고개도 함께 든다', short: '05 · ★ 낚싯대 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) e.setArm(0);
      testing = id;
      if (id === 'arm') e.setArm(ARM.maxDeg * Math.sin(Math.PI * ease(phase)));   // 끝까지 들었다가 제자리로
    },
  });
  // 첫 구도에 낚싯대를 든 모습까지 들어오게 하고, 아래쪽 조작 패널에 발이 가리지 않게 구도를 올린다
  e.setArm(ARM.maxDeg);
  ad.full.union(partBounds(e.root));
  ad.full.expandByPoint(new V3(...GAUGE_AT));
  ad.full.expandByPoint(new V3(0, -90, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = bearFn(e);
  return ad;
}

// ── 건전지 · 지레 표시 · 힘 막대. 처음 쓸 때 만든다 ──
const GAUGE_AT = [95, 0, 115];   // 곰의 뒤 옆. 첫 구도에서 곰을 가리지 않는 자리
const GAUGE_H = 180;        // 힘 막대의 높이 = 서보가 낼 수 있는 힘 (mm)
// 틈에서 기둥 · 꼬리 볼트 · 도는 낚싯대를 피하는 자리 두 곳: 물고기 고리에서 [y, z, 눕힌 각]
const CELL_AT = [[-28, -14, 0], [-71, 0, 90]];

function createProps(e) {
  const mat = (color, o) => new THREE.MeshStandardMaterial({ color, roughness: 0.6, ...o });
  const helper = (o, parent) => { o.traverse((m) => { m.userData.noBounds = true; }); parent.add(o); return o; };
  const box = (w, h, d, m, x = 0, y = 0, z = 0) => {
    const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m);
    b.position.set(x, y, z);
    return b;
  };
  let cells = null, lever = null, gauge = null, base = null, fill = null;

  function makeCells() {            // 물고기 두 장 사이의 틈에 끼운 건전지
    const black = mat(0x2b2f36), gold = mat(0xd99a2b, { metalness: 0.3 }), steel = mat(0xc9ced6, { metalness: 0.5 });
    cells = CELL_AT.map(([y, z, turn]) => {
      const c = new THREE.Group();
      const a = new THREE.Mesh(new THREE.CylinderGeometry(7.1, 7.1, 36, 20), black);
      const b = new THREE.Mesh(new THREE.CylinderGeometry(7.1, 7.1, 12.5, 20), gold);
      const n = new THREE.Mesh(new THREE.CylinderGeometry(2.7, 2.7, 2, 12), steel);
      a.position.y = -7.25; b.position.y = 17; n.position.y = 24.25;
      c.add(a, b, n);
      c.rotation.x = turn * DEG;
      c.position.set(-5.3, y, z);
      return helper(c, e.pivots.fish);
    });
  }
  function makeLever() {            // 받침점(어깨)에서 물고기까지의 거리를 팔 옆에 나란히 보여 준다
    lever = new THREE.Group();
    const blue = mat(0x2f7de1), red = mat(0xe0314b);
    const pin = new THREE.Mesh(new THREE.SphereGeometry(8, 24, 16), red);
    pin.position.x = 76;
    lever.add(pin, box(4, 5, 1, blue, 76), box(70, 4, 4, blue, 41));
    helper(lever, e.pivots.arm);
  }
  function makeGauge() {            // 곰 옆에 세운 힘 막대. 회색 = 팔과 고개, 주황 = 물고기, 꼭대기의 빨간 줄 = 서보가 낼 수 있는 힘
    gauge = new THREE.Group();
    base = box(17, 1, 17, mat(0x7b8494));
    fill = box(17, 1, 17, mat(0xf2901e));
    gauge.add(box(24, 3, 24, mat(0x6b7280), 0, 1.5));
    for (const x of [-11, 11]) for (const z of [-11, 11]) gauge.add(box(2, GAUGE_H, 2, mat(0x9aa3b0), x, 3 + GAUGE_H / 2, z));
    for (const s of [-11, 11]) gauge.add(box(26, 4, 4, mat(0xe0314b), 0, 3 + GAUGE_H, s), box(4, 4, 26, mat(0xe0314b), s, 3 + GAUGE_H));
    gauge.add(base, fill);
    gauge.position.set(...GAUGE_AT);
    helper(gauge, e.root);
  }
  return {
    cells(n) {
      if (n && !cells) makeCells();
      if (cells) cells.forEach((c, i) => { c.visible = i < n; });
    },
    lever(on, at) {
      if (on && !lever) makeLever();
      if (!lever) return;
      lever.visible = !!on;
      lever.children[1].scale.z = at;
      lever.children[1].position.z = -at / 2;
      lever.children[2].position.z = -at;
    },
    gauge(on, body, fish) {
      if (on && !gauge) makeGauge();
      if (!gauge) return;
      gauge.visible = !!on;
      const h0 = GAUGE_H * body / SERVO_MAX, h1 = GAUGE_H * fish / SERVO_MAX;
      base.scale.y = h0;
      base.position.y = 3 + h0 / 2;
      fill.scale.y = h1;
      fill.position.y = 3 + h0 + h1 / 2;
    },
  };
}

// 기능 조작: 펼침 = 물고기 자리 · 물고기 낚기 · 낚싯대 · 지레 · 힘 막대 · 접힘 = 조절바
function bearFn(e) {
  const props = createProps(e);
  const start = { spot: 'tip', up: false, lever: false, gauge: true, arm: 0, cells: 0 };
  const v = { ...start };
  const live = { arm: 0, cells: 0 };
  let on = false, step = -1, t = 0;                     // 물고기 낚기: 몇 번째 동작 · 지난 시간

  function moveArm(deg) { v.arm = deg; v.up = deg > 0; }
  const goArm = (deg) => () => { moveArm(deg); return live.arm === deg; };
  const STEPS = [goArm(0), () => t > 0.4, goArm(ARM.maxDeg), () => t > 1.5, goArm(0)];
  function stopTry() { step = -1; t = 0; }
  const parts = () => [bodyForce(live.arm), fishForce(live.arm, v.spot, v.cells)];
  const load = () => parts()[0] + parts()[1];
  const show = () => {
    props.cells(v.cells);
    props.lever(v.lever, SPOTS[v.spot].at);
    props.gauge(v.gauge, ...parts());
  };

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'spot', label: '물고기를 다는 자리', wide: true, options: Object.entries(SPOTS).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'try', label: '물고기 낚기', hot: true }] },
        { type: 'toggles', items: [{ id: 'up', label: '낚싯대 들기' }, { id: 'lever', label: '지레 보기' }, { id: 'gauge', label: '힘 막대' }] },
        { type: 'note', text: SPOTS[v.spot].note },
        { type: 'bar', id: 'arm', label: '어깨 서보', col: 'ca', min: ARM.minDeg, max: ARM.maxDeg, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'cells', label: '넣은 건전지', col: 'cb', min: 0, max: CELL_AT.length, step: 1, fmt: (x) => `${Math.round(x)}개` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'spot') { v.spot = x; e.setExperiment(x === 'mid'); show(); return 'rebuild'; }   // 든 채로 옮겨 볼 수 있다
      if (id === 'cells') { v.cells = live.cells = Math.round(x); show(); return; }
      if (id === 'lever' || id === 'gauge') { v[id] = !!x; show(); return; }
      if (id === 'try') { if (step < 0) { step = 0; t = 0; } return; }
      stopTry();                                        // 직접 조작하면 물고기 낚기를 멈춘다
      if (id === 'up') moveArm(x ? ARM.maxDeg : 0);
      if (id === 'arm') moveArm(x);
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; show(); moved = true; }
      if (step >= 0) {
        t += dt;
        if (STEPS[step]()) { step++; t = 0; }
        if (step >= STEPS.length) stopTry();
        moved = true;
      }
      if (live.arm !== v.arm) {
        const speed = v.arm > live.arm ? UP_SPEED * (1 - load() / SERVO_MAX) : DOWN_SPEED;
        live.arm = e.setArm(approach(live.arm, v.arm, speed, dt));
        props.gauge(v.gauge, ...parts());
        moved = true;
      }
      return moved;
    },
    live,
    stats: () => [
      ['드는 힘', `${load().toFixed(1)} / ${SERVO_MAX} kg·cm`],
      ['물고기까지', `${Math.round(SPOTS[v.spot].at)} mm`],
    ],
    busy: () => step >= 0 || live.arm !== v.arm,
    exit() {
      stopTry();
      Object.assign(v, start);
      Object.assign(live, { arm: 0, cells: 0 });
      on = false;
      props.cells(0);
      props.lever(false, ARM.tip);
      props.gauge(false, 0, 0);
      e.reset();
    },
  };
}
