import * as THREE from 'three';
import { buildPenguin, EXPLODE, WINGS } from '../src/penguin/assemble.js';
import { SHEETS, TRACK } from '../src/penguin/assembly.js';
import { detailAdapter, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'penguin', name: '펭귄 로봇', mods: 6 };

const DEG = Math.PI / 180;
const ROLL_SPEED = 0.4 * 130 / 60 * Math.PI * 2 * TRACK.wheelR;   // 바퀴 굴리기: DC 모터 130 rpm의 40% (키가 커서 60% 안쪽, mm/s)
const WING_SPEED = 120;     // 조절바로 움직일 때 (서보 °/s)
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)

// 날개 실험: 서보를 움직이는 크기만 바꾼다 [가장 내린 각, 가장 올린 각]
const FLAPS = {
  small: { label: '작게', range: [5, 25], color: 0xf2b01e },
  big: { label: '크게', range: [WINGS.min, WINGS.max], color: 0x2f7de1 },
};
// 뒤뚱뒤뚱 춤: 왼쪽 · 오른쪽 바퀴를 번갈아 앞뒤로 굴려 제자리에서 몸을 흔든다
const DANCE = { time: 4.8, turns: 4, yaw: 13 };
const HALF_TRACK = TRACK.wheels.wheel_FR[0];

// target 쪽으로 speed(1초에) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildPenguin(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.5, 0.3, -1], fit: 1.45, minDist: 20 },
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
      { port: 'OUT1', label: '날개 서보', match: /^날개 서보 OUT1/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '앞 배터리케이스 → CPU 전원', match: /^앞 배터리 \(/ },
      { port: '전원', label: '뒤 배터리케이스 → CPU 전원', match: /^뒤 배터리 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'wheels', afterHolder: last('02'), focusPt: new V3(...TRACK.wheels.wheel_FR),
        name: '★ 바퀴 시험: 모터가 바퀴를 빙글빙글 돌린다', short: '02 · ★ 바퀴 시험',
      },
      {
        id: 'wings', afterHolder: last('04'), focusPt: new V3(0, TRACK.wing.yBase - TRACK.wing.crank[2], 0),
        name: '★ 날개 시험: 서보 하나가 두 날개를 함께 올렸다 내린다', short: '04 · ★ 날개 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setWheels(0, 0); e.setWings(WINGS.rest); }
      testing = id;
      const k = Math.sin(Math.PI * phase) ** 2;       // 갔다가 제자리로
      if (id === 'wheels') e.setWheels(120 * k, 120 * k);
      if (id === 'wings') e.setWings(WINGS.rest + (WINGS.max - WINGS.rest) * k);
    },
  });
  // 첫 구도에 활짝 편 날개까지 들어오게 하고, 아래쪽 조작 패널에 발이 가리지 않게 한다
  e.setWings(WINGS.max);
  ad.full.union(partBounds(e.root)).expandByPoint(new V3(0, -50, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = penguinFn(e);
  return ad;
}

// ── 부채꼴: 날개가 움직인 자리. 크기마다 색이 다르고, 해 본 것은 남아서 서로 비교된다 ──
function createFans(e, openAt) {
  const { hinge, yBase } = TRACK.wing;
  const group = new THREE.Group();
  group.userData.noBounds = true;
  e.root.add(group);
  const fans = {};
  let size = null;
  function make(id) {
    if (!size) {                                       // 날개 길이와 앞 가장자리 (실제 모양에서 잰다)
      const b = partBounds(e.pivots.earR);
      const a = e.getWingOpen().R * DEG;
      size = { r: (b.max.x - hinge[0]) / Math.sin(a), z: b.min.z };
    }
    const g = fans[id] = new THREE.Group();
    const [lo, hi] = FLAPS[id].range.map(openAt), layer = id === 'big' ? 0 : 1;
    const mat = new THREE.MeshBasicMaterial({ color: FLAPS[id].color, transparent: true, opacity: 0.4 + 0.25 * layer, side: THREE.DoubleSide, depthWrite: false });
    for (const k of ['R', 'L']) {
      // 날개 각 0° = 아래, + = 바깥으로 올라감
      const from = k === 'R' ? lo[k] - 90 : 270 - hi[k];
      const m = new THREE.Mesh(new THREE.RingGeometry(size.r * 0.35, size.r + 4 + 10 * (1 - layer), 32, 1, from * DEG, (hi[k] - lo[k]) * DEG), mat);
      m.position.set(k === 'R' ? hinge[0] : -hinge[0], yBase - hinge[2], size.z - 3 - 1.5 * layer);
      m.renderOrder = layer;
      g.add(m);
    }
    group.add(g);
  }
  return {
    show(id) { if (!fans[id]) make(id); fans[id].visible = true; },
    hide() { for (const g of Object.values(fans)) g.visible = false; },
  };
}

// 기능 조작: 펼침 = 날개 크기 고르기 · 춤 · 파닥이기 · 바퀴 · 접힘 = 조절바
function penguinFn(e) {
  const openAt = (deg) => {
    const now = e.getWings();
    e.setWings(deg);
    const o = e.getWingOpen();
    e.setWings(now);
    return o;
  };
  const fans = createFans(e, openAt);
  const start = { size: 'big', flap: false, roll: false, wings: WINGS.rest, tempo: 0.8 };
  const v = { ...start };
  const live = { wings: WINGS.rest };
  let amp = 0, mid = WINGS.rest, beat = 0;             // 파닥이기: 가운데 각 · 폭 · 박자
  let dance = -1, yaw = 0, dist = 0, speed = 0;

  const swing = (id) => { const [a, b] = FLAPS[id].range; return Math.round(openAt(b).R - openAt(a).R); };
  const flapping = () => v.flap || dance >= 0;
  function flap() {
    if (amp === 0) { mid = live.wings; beat = 0; }
    fans.show(v.size);
  }

  return {
    title: '',
    get items() {
      const f = FLAPS[v.size];
      return [
        { type: 'seg', id: 'size', label: '날개를 움직이는 크기', wide: true, options: Object.entries(FLAPS).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'dance', label: '뒤뚱뒤뚱 춤', hot: true }] },
        { type: 'toggles', items: [{ id: 'flap', label: '파닥파닥' }, { id: 'roll', label: '바퀴 굴리기' }] },
        { type: 'note', text: `${f.label} 움직이면 날개가 ${swing(v.size)}°만큼 왔다 갔다 해요. 바퀴는 한쪽으로 빙글빙글 돌아요. 무엇이 다른가요?` },
        { type: 'bar', id: 'wings', label: '날개', col: 'ca', min: WINGS.min, max: WINGS.max, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'tempo', label: '빠르기', col: 'cb', min: 0.4, max: 1.4, step: 0.1, fmt: (x) => `1초 ${x.toFixed(1)}번` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'size') { v.size = x; v.flap = true; flap(); return 'rebuild'; }   // 파닥파닥 단추도 켜진다
      if (id === 'flap') { v.flap = !!x; if (v.flap) flap(); else v.wings = WINGS.rest; return; }
      if (id === 'dance') { dance = 0; flap(); return; }
      if (id === 'roll') { v.roll = !!x; return; }
      if (id === 'tempo') { v.tempo = x; return; }
      if (id === 'wings') {                            // 손으로 움직이면 파닥이기와 춤을 멈춘다
        v.flap = false;
        dance = -1;
        amp = 0;
        v.wings = x;
      }
    },
    update(dt) {
      let moved = false;
      if (flapping()) {
        const [a, b] = FLAPS[v.size].range;
        mid = approach(mid, (a + b) / 2, 80, dt);
        amp = approach(amp, (b - a) / 2, 80, dt);
        beat += dt * v.tempo;
        live.wings = e.setWings(mid + amp * Math.sin(beat * Math.PI * 2));
        v.wings = live.wings;
        moved = true;
      } else {
        amp = 0;
        if (live.wings !== v.wings) {
          live.wings = e.setWings(approach(live.wings, v.wings, WING_SPEED, dt));
          moved = true;
        }
      }

      let turn = 0;
      if (dance >= 0) {
        dance += dt;
        const k = dance / DANCE.time;
        if (k >= 1) { dance = -1; if (!v.flap) v.wings = WINGS.rest; } else turn = DANCE.yaw * Math.sin(k * DANCE.turns * Math.PI * 2) * Math.min(1, 6 * k, 6 * (1 - k));
      }
      if (dance < 0 && yaw !== 0) turn = approach(yaw, 0, 60, dt);
      const spun = turn !== yaw;
      if (spun) { yaw = turn; e.root.rotation.y = yaw * DEG; }

      const want = v.roll ? ROLL_SPEED : 0;
      if (speed !== want) speed += Math.sign(want - speed) * Math.min(Math.abs(want - speed), ROLL_SPEED * dt);
      dist += speed * dt;
      if (spun || speed > 0) {
        const arc = yaw * DEG * HALF_TRACK;            // 왼쪽으로 돌면 오른쪽 바퀴가 앞으로
        e.setWheels(dist - arc, dist + arc);
        moved = true;
      }
      return moved;
    },
    live,
    stats: () => [
      ['날개 서보', `${Math.round(live.wings)}°`],
      ['날개', `${Math.round(e.getWingOpen().R)}°`],
      ['바퀴', `${(speed / 1000).toFixed(2)} m/s`],
    ],
    busy: () => flapping() || speed > 0 || yaw !== 0,
    exit() {
      Object.assign(v, start);
      live.wings = mid = WINGS.rest;
      amp = beat = yaw = dist = speed = 0;
      dance = -1;
      fans.hide();
      e.reset();
      e.root.rotation.y = 0;
    },
  };
}
