import * as THREE from 'three';
import { buildLadybug, EXPLODE } from '../src/ladybug/assemble.js';
import { SHEETS, TRACK } from '../src/ladybug/assembly.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'ladybug', name: '무당벌레 로봇', mods: 6 };

const SHELL = TRACK.shell;
const FULL_SPEED = 130 / 60 * Math.PI * 2 * TRACK.wheelR;   // DC 모터 130 rpm, 100%일 때 (mm/s)
const SHELL_SPEED = 40;     // 등딱지 서보 (°/s). 약 1초에 다 열린다
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const HALF_TRACK = TRACK.wheels.wheel_FR.pivot[0];

// 선물 옮기기: 오른쪽으로 넣고, 제자리에서 90° 돌아 다른 쪽에 내려놓는다
const GIFT = { size: [22, 22, 22], z: -43.5, floor: 60.4, inX: 0, outX: 132, liftY: 112 };   // 칸 안의 받침 사이 빈자리
const GIFT_TIME = 1.8, TURN_TIME = 1.8, TURN = Math.PI / 2;

// target 쪽으로 speed(1초에) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildLadybug(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.85, 0.55, -0.9], fit: 1.5, minDist: 20 },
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
      { port: 'OUT1', label: '등딱지 서보', match: /^등딱지 서보 OUT1/ },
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
        id: 'shell', afterHolder: last('05'), focusPt: new V3(0, SHELL.hinge[1], 0),
        name: '★ 등딱지 시험: 서보 하나가 등딱지 두 장을 함께 열고 닫는다', short: '05 · ★ 등딱지 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setWheels(0, 0); e.setShell(SHELL.minDeg); }
      testing = id;
      const k = Math.sin(Math.PI * phase) ** 2;         // 갔다가 제자리로
      if (id === 'wheels') e.setWheels(120 * k, 120 * k);
      if (id === 'shell') e.setShell(SHELL.maxDeg * k);
    },
  });
  // 첫 구도에 열린 등딱지와 선물 자리가 들어오게 하고, 아래쪽 조작 패널에 바퀴가 가리지 않게 구도를 올린다
  e.setShell(SHELL.maxDeg);
  ad.full.union(partBounds(e.root));
  ad.full.expandByPoint(new V3(GIFT.outX + 14, -80, 0));
  ad.full.expandByPoint(new V3(0, 0, -GIFT.outX - 14));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = ladybugFn(e);
  return ad;
}

// ── 선물 상자 (노란 상자 + 빨간 리본). 처음 쓸 때 만든다 ──
function createGift(e) {
  let g = null;
  const [w, h, d] = GIFT.size;
  function make() {
    g = new THREE.Group();
    const yellow = new THREE.MeshStandardMaterial({ color: 0xffc83d, roughness: 0.6 });
    const red = new THREE.MeshStandardMaterial({ color: 0xe0314b, roughness: 0.5 });
    const box = (x, y, z, m) => new THREE.Mesh(new THREE.BoxGeometry(x, y, z), m);
    g.add(box(w, h, d, yellow), box(w + 0.8, h + 0.8, 5, red), box(5, h + 0.8, d + 0.8, red));
    for (const s of [-1, 1]) {                          // 리본 매듭
      const loop = new THREE.Mesh(new THREE.TorusGeometry(3.4, 1.1, 8, 18), red);
      loop.position.set(s * 3.8, h / 2 + 3, 0);
      g.add(loop);
    }
    g.traverse((o) => { o.userData.noBounds = true; });
    e.root.add(g);
  }
  // k: 0 = 바깥 바닥, 1 = 선물 칸 안. 들어 올려 옆으로 옮긴 다음 내린다
  function place(k) {
    if (!g) make();
    const up = ease(Math.min(1, k / 0.35)), side = ease(Math.min(1, Math.max(0, (k - 0.3) / 0.4)));
    const down = ease(Math.max(0, (k - 0.7) / 0.3));
    const y0 = h / 2 + 0.4, y1 = GIFT.floor + h / 2 + 0.4;
    g.position.set(
      GIFT.outX + (GIFT.inX - GIFT.outX) * side,
      y0 + (GIFT.liftY - y0) * up + (y1 - GIFT.liftY) * down,
      GIFT.z,
    );
    g.scale.setScalar(1);
    g.visible = true;
  }
  return {
    place,
    shrink(k) { if (g) { g.scale.setScalar(Math.max(0.001, 1 - k)); g.visible = k < 1; } },
    hide() { if (g) g.visible = false; },
  };
}

// ── 대칭 거울: 몸 한가운데 세운 투명한 판 ──
function createMirror(e) {
  let m = null;
  return {
    show(on) {
      if (!m) {
        if (!on) return;
        m = new THREE.Mesh(
          new THREE.PlaneGeometry(250, 215),
          new THREE.MeshBasicMaterial({ color: 0x2f7de1, transparent: true, opacity: 0.3, side: THREE.DoubleSide, depthWrite: false }),
        );
        m.rotation.y = Math.PI / 2;
        m.position.set(0, 107.5, 0);
        m.userData.noBounds = true;
        e.root.add(m);
      }
      m.visible = !!on;
    },
  };
}

// 기능 조작: 펼침 = 선물 옮기기 · 등딱지 · 바퀴 · 대칭 거울 · 접힘 = 조절바
function ladybugFn(e) {
  const gift = createGift(e), mirror = createMirror(e);
  const start = { open: false, roll: false, mirror: false, shell: SHELL.minDeg, wheel: 30 };
  const v = { ...start };
  const live = { shell: start.shell, wheel: start.wheel };
  let on = false, step = -1, t = 0, yaw = 0;            // 선물 옮기기: 몇 번째 동작 · 지난 시간 · 돈 각
  let dist = 0, speed = 0;

  const door = (deg) => () => { v.shell = deg; v.open = deg > 0; return live.shell === deg; };
  const timed = (time, f) => () => { f(ease(Math.min(1, t / time))); return t >= time; };
  const STEPS = [
    door(SHELL.maxDeg),
    timed(GIFT_TIME, (k) => gift.place(k)),
    door(SHELL.minDeg),
    timed(TURN_TIME, (k) => { yaw = TURN * k; }),
    door(SHELL.maxDeg),
    timed(GIFT_TIME, (k) => gift.place(1 - k)),
    door(SHELL.minDeg),
    timed(0.8, (k) => gift.shrink(k)),
    timed(TURN_TIME, (k) => { yaw = TURN * (1 - k); }),
  ];
  function stopCarry() {
    step = -1; t = 0; yaw = 0;
    e.root.rotation.y = 0;
    gift.hide();
  }

  return {
    title: '',
    items: [
      { type: 'actions', items: [{ id: 'carry', label: '선물 숨겨서 옮기기', hot: true }] },
      { type: 'toggles', items: [{ id: 'open', label: '등딱지 열기' }, { id: 'roll', label: '바퀴 굴리기' }, { id: 'mirror', label: '대칭 거울' }] },
      { type: 'note', text: '서보 하나가 등딱지 두 장을 함께 열어요. 거울을 켜고 왼쪽과 오른쪽이 똑같은지 찾아보세요. 바퀴는 등딱지를 닫아야 굴러요.' },
      { type: 'bar', id: 'shell', label: '등딱지 서보', col: 'ca', min: SHELL.minDeg, max: SHELL.maxDeg, step: 1, fmt: (x) => `${Math.round(x)}°` },
      { type: 'bar', id: 'wheel', label: '바퀴', col: 'cb', min: 10, max: 60, step: 5, fmt: (x) => `${Math.round(x)}%` },
    ],
    v,
    set(id, x) {
      if (id === 'mirror') { v.mirror = !!x; mirror.show(v.mirror); return; }
      if (id === 'wheel') { v.wheel = live.wheel = x; return; }
      if (id === 'carry') {
        if (step < 0) { v.roll = false; gift.place(0); step = 0; t = 0; }
        return;
      }
      if (step >= 0) stopCarry();                       // 직접 조작하면 선물 옮기기를 멈춘다
      if (id === 'open') { v.open = !!x; v.shell = v.open ? SHELL.maxDeg : SHELL.minDeg; }
      if (id === 'shell') { v.shell = x; v.open = x > 0; }
      if (id === 'roll') { v.roll = !!x; if (v.roll) { v.open = false; v.shell = SHELL.minDeg; } }
      else if (v.open) v.roll = false;                  // 등딱지를 연 채로 달리지 않는다
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      const shut = live.shell === SHELL.minDeg;
      if (step >= 0 && speed === 0) {
        t += dt;
        if (STEPS[step]()) { step++; t = 0; }
        if (step >= STEPS.length) stopCarry();
        e.root.rotation.y = yaw;
        moved = true;
      }
      // 달리던 중이면 바퀴가 멈춘 다음에 연다
      if (live.shell !== v.shell && (speed === 0 || v.shell < live.shell)) {
        live.shell = e.setShell(approach(live.shell, v.shell, SHELL_SPEED, dt));
        moved = true;
      }
      const want = v.roll && shut ? FULL_SPEED * v.wheel / 100 : 0;
      if (speed !== want) speed += Math.sign(want - speed) * Math.min(Math.abs(want - speed), FULL_SPEED * 0.6 * dt);
      dist += speed * dt;
      if (speed > 0 || yaw > 0) moved = true;
      if (moved) e.setWheels(dist - yaw * HALF_TRACK, dist + yaw * HALF_TRACK);   // 왼쪽으로 돌면 오른쪽 바퀴가 앞으로
      return moved;
    },
    live,
    stats: () => {
      const o = e.getShellOpen();
      return [
        ['왼쪽 등딱지', `${Math.round(o.L)}°`],
        ['오른쪽 등딱지', `${Math.round(o.R)}°`],
        ['바퀴', `${(speed / 1000).toFixed(2)} m/s`],
      ];
    },
    busy: () => step >= 0 || speed > 0 || live.shell !== v.shell,
    exit() {
      stopCarry();
      Object.assign(v, start);
      Object.assign(live, { shell: start.shell, wheel: start.wheel });
      dist = speed = 0;
      on = false;
      mirror.show(false);
      e.reset();
    },
  };
}
