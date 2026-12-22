import * as THREE from 'three';
import { buildButterfly, EXPLODE } from '../src/butterfly/assemble.js';
import { SHEETS, TRACK } from '../src/butterfly/assembly.js';
import { detailAdapter, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'butterfly', name: '나비 로봇', mods: 6 };

const WING = TRACK.wing;
const ROLL_SPEED = 0.4 * 130 / 60 * Math.PI * 2 * TRACK.wheelR;   // 바퀴 굴리기: DC 모터 130 rpm의 40% (mm/s)
const WING_SPEED = 60;      // 조절바로 움직일 때 서보 빠르기 (°/s)
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const HALF_TRACK = TRACK.wheels.wheel_FR.pivot[0];

// 실험: 오른쪽 미는 막대의 길이
const RODS = {
  same: { label: '알맞은 막대', max: WING.maxDeg, note: '두 날개가 거울처럼 똑같이 움직여요. 대칭 거울을 켜고 왼쪽과 오른쪽을 비교해 보세요.' },
  long: { label: '긴 막대', max: WING.expMaxDeg, note: `오른쪽 막대만 ${WING.expLenR - WING.R.len} mm 길어요. 두 날개의 모양이 어떻게 달라졌나요? (서보는 ${WING.expMaxDeg}°까지)` },
};
// 춤추기: 날갯짓하고, 날개를 펴고 조금 돌기를 되풀이한다 (달릴 때는 날개를 편다)
const DANCE = [{ flaps: 2 }, { yaw: 0.7 }, { flaps: 2 }, { yaw: -0.7 }, { flaps: 2 }, { yaw: 0 }];
const DANCE_TEMPO = 1, TURN_SPEED = 0.6;                // 1초에 날갯짓 1번 · 0.6 rad/s

// target 쪽으로 speed(1초에) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildButterfly(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.6, 0.6, -1], fit: 1.5, minDist: 20 },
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
        id: 'wheels', afterHolder: last('02'), focusPt: new V3(...TRACK.wheels.wheel_FR.pivot),
        name: '★ 바퀴 시험: 모터 네 개가 바퀴를 하나씩 돌린다', short: '02 · ★ 바퀴 시험',
      },
      {
        id: 'wings', afterHolder: last('05'), focusPt: new V3(0, WING.hinge[1], 0),
        name: '★ 날개 시험: 서보 하나가 두 날개를 함께 접고 편다', short: '05 · ★ 날개 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setWheels(0, 0); e.setWings(WING.minDeg); }
      testing = id;
      const k = Math.sin(Math.PI * phase) ** 2;         // 갔다가 제자리로
      if (id === 'wheels') e.setWheels(120 * k, 120 * k);
      if (id === 'wings') e.setWings(WING.maxDeg * k);
    },
  });
  // 첫 구도에 접은 날개까지 들어오게 하고, 아래쪽 조작 패널에 바퀴가 가리지 않게 구도를 올린다
  for (const exp of [false, true]) {
    e.setExperiment(exp);
    e.setWings(WING.maxDeg);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -80, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = butterflyFn(e);
  return ad;
}

// ── 대칭 거울: 몸 한가운데 세운 투명한 판 ──
function createMirror(e) {
  let m = null;
  return (on) => {
    if (on && !m) {
      m = new THREE.Mesh(
        new THREE.PlaneGeometry(250, 215),
        new THREE.MeshBasicMaterial({ color: 0x2f7de1, transparent: true, opacity: 0.3, side: THREE.DoubleSide, depthWrite: false }),
      );
      m.rotation.y = Math.PI / 2;
      m.position.y = 107.5;
      m.userData.noBounds = true;
      e.root.add(m);
    }
    if (m) m.visible = !!on;
  };
}

// 기능 조작: 펼침 = 오른쪽 막대 바꾸기 · 춤추기 · 날갯짓 · 바퀴 · 대칭 거울 · 접힘 = 조절바
function butterflyFn(e) {
  const showMirror = createMirror(e);
  const start = { rod: 'same', flap: false, roll: false, mirror: false, wing: WING.minDeg, tempo: 0.6 };
  const v = { ...start };
  const live = { wing: start.wing, tempo: start.tempo };
  let on = false, rod = 'same', beat = 0;               // rod: 지금 달린 막대 · beat: 날갯짓 박자
  let step = -1, yaw = 0, dist = 0, speed = 0;          // step: 춤의 몇 번째 동작

  const wave = (b) => RODS[rod].max * (1 - Math.cos(b * Math.PI * 2)) / 2;   // 편 자세에서 시작해 편 자세로
  function stopDance() { step = -1; yaw = 0; beat = 0; e.root.rotation.y = 0; }
  function spread() { v.flap = false; v.wing = WING.minDeg; }

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'rod', label: '오른쪽 날개를 미는 막대', wide: true, options: Object.entries(RODS).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'dance', label: '팔랑팔랑 춤추기', hot: true }] },
        { type: 'toggles', items: [{ id: 'flap', label: '날갯짓' }, { id: 'roll', label: '바퀴 굴리기' }, { id: 'mirror', label: '대칭 거울' }] },
        { type: 'note', text: RODS[v.rod].note },
        { type: 'bar', id: 'wing', label: '날개 서보', col: 'ca', min: WING.minDeg, max: RODS[v.rod].max, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'tempo', label: '날갯짓 빠르기', col: 'cb', min: 0.3, max: 1.2, step: 0.1, fmt: (x) => `1초 ${x.toFixed(1)}번` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'mirror') { v.mirror = !!x; showMirror(v.mirror); return; }
      if (id === 'tempo') { v.tempo = live.tempo = x; return; }
      if (id === 'dance') {
        if (step < 0) { spread(); v.roll = false; step = 0; beat = 0; }
        return;
      }
      if (step >= 0) { stopDance(); v.wing = WING.minDeg; }   // 직접 조작하면 춤을 멈춘다
      if (id === 'rod') { v.rod = x; spread(); return 'rebuild'; }   // 날개를 편 다음 막대를 바꾼다
      if (id === 'flap') { v.flap = !!x; if (v.flap) v.roll = false; else v.wing = WING.minDeg; }
      if (id === 'roll') { v.roll = !!x; if (v.roll) spread(); }     // 달릴 때는 날개를 편다
      if (id === 'wing') { v.flap = false; v.wing = x; if (x > WING.minDeg) v.roll = false; }
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      const flat = live.wing === WING.minDeg;
      if (rod !== v.rod && flat) {
        rod = v.rod;
        e.setExperiment(rod === 'long');
        moved = true;
      }
      const ready = rod === v.rod && speed === 0;       // 막대를 바꾸고 바퀴가 멈춘 다음 날개를 움직인다
      const now = step >= 0 ? DANCE[step] : null;
      let next = live.wing;
      if (now?.flaps && ready && (beat > 0 || flat)) {
        beat = Math.min(now.flaps, beat + dt * DANCE_TEMPO);
        next = beat === now.flaps ? WING.minDeg : wave(beat);
        if (beat === now.flaps) { step++; beat = 0; }
      } else if (now && now.yaw !== undefined) {
        yaw = approach(yaw, now.yaw, TURN_SPEED, dt);
        if (Math.abs(yaw - now.yaw) < 0.012) { yaw = now.yaw; step++; }
        if (step >= DANCE.length) stopDance();
        e.root.rotation.y = yaw;
        moved = true;
      } else if (v.flap && ready && (beat > 0 || flat)) {
        beat += dt * v.tempo;
        next = v.wing = wave(beat);
      } else {
        beat = 0;
        if (ready || v.wing < live.wing) next = approach(live.wing, v.wing, WING_SPEED, dt);
      }
      if (next !== live.wing) { live.wing = e.setWings(next); moved = true; }

      const want = v.roll && flat ? ROLL_SPEED : 0;
      if (speed !== want) speed += Math.sign(want - speed) * Math.min(Math.abs(want - speed), ROLL_SPEED * dt);
      dist += speed * dt;
      if (speed > 0) moved = true;
      if (moved) e.setWheels(dist - yaw * HALF_TRACK, dist + yaw * HALF_TRACK);   // 왼쪽으로 돌면 오른쪽 바퀴가 앞으로
      return moved;
    },
    live,
    stats: () => {
      const o = e.getWingOpen();
      return [
        ['왼쪽 날개', `${Math.round(o.L)}°`],
        ['오른쪽 날개', `${Math.round(o.R)}°`],
        ['바퀴', `${(speed / 1000).toFixed(2)} m/s`],
      ];
    },
    busy: () => step >= 0 || v.flap || speed > 0 || live.wing !== v.wing,
    exit() {
      stopDance();
      Object.assign(v, start);
      Object.assign(live, { wing: start.wing, tempo: start.tempo });
      dist = speed = 0;
      rod = 'same';
      on = false;
      showMirror(false);
      e.reset();
    },
  };
}
