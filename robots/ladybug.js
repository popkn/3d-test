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

// 돌면서 등딱지 열기: 열었다 닫고, 제자리에서 90° 돌아 한 번 더 연다
const SHOW_TIME = 1, TURN_TIME = 1.8, TURN = Math.PI / 2;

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
  // 첫 구도에 열린 등딱지와 옆으로 돈 모습이 들어오게 하고, 아래쪽 조작 패널에 바퀴가 가리지 않게 구도를 올린다
  e.setShell(SHELL.maxDeg);
  ad.full.union(partBounds(e.root));
  ad.full.expandByPoint(new V3(0, -80, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = ladybugFn(e);
  return ad;
}

// 기능 조작: 펼침 = 돌면서 등딱지 열기 · 등딱지 · 바퀴 · 접힘 = 조절바
function ladybugFn(e) {
  const start = { open: false, roll: false, shell: SHELL.minDeg, wheel: 30 };
  const v = { ...start };
  const live = { shell: start.shell, wheel: start.wheel };
  let on = false, step = -1, t = 0, yaw = 0;            // 돌면서 열기: 몇 번째 동작 · 지난 시간 · 돈 각
  let dist = 0, speed = 0;

  const door = (deg) => () => { v.shell = deg; v.open = deg > 0; return live.shell === deg; };
  const timed = (time, f) => () => { f(ease(Math.min(1, t / time))); return t >= time; };
  const STEPS = [
    door(SHELL.maxDeg),
    () => t > SHOW_TIME,
    door(SHELL.minDeg),
    timed(TURN_TIME, (k) => { yaw = TURN * k; }),
    door(SHELL.maxDeg),
    () => t > SHOW_TIME,
    door(SHELL.minDeg),
    timed(TURN_TIME, (k) => { yaw = TURN * (1 - k); }),
  ];
  function stopShow() {
    step = -1; t = 0; yaw = 0;
    e.root.rotation.y = 0;
  }

  return {
    title: '',
    items: [
      { type: 'actions', items: [{ id: 'show', label: '돌면서 등딱지 열기', hot: true }] },
      { type: 'toggles', items: [{ id: 'open', label: '등딱지 열기' }, { id: 'roll', label: '바퀴 굴리기' }] },
      { type: 'note', text: '서보 하나가 등딱지 두 장을 함께 열어요. 왼쪽과 오른쪽이 똑같이 열리는지 찾아보세요. 바퀴는 등딱지를 닫아야 굴러요.' },
      { type: 'bar', id: 'shell', label: '등딱지 서보', col: 'ca', min: SHELL.minDeg, max: SHELL.maxDeg, step: 1, fmt: (x) => `${Math.round(x)}°` },
      { type: 'bar', id: 'wheel', label: '바퀴', col: 'cb', min: 10, max: 60, step: 5, fmt: (x) => `${Math.round(x)}%` },
    ],
    v,
    set(id, x) {
      if (id === 'wheel') { v.wheel = live.wheel = x; return; }
      if (id === 'show') {
        if (step < 0) { v.roll = false; step = 0; t = 0; }
        return;
      }
      if (step >= 0) stopShow();                       // 직접 조작하면 보여 주기를 멈춘다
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
        if (step >= STEPS.length) stopShow();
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
      stopShow();
      Object.assign(v, start);
      Object.assign(live, { shell: start.shell, wheel: start.wheel });
      dist = speed = 0;
      on = false;
      e.reset();
    },
  };
}
