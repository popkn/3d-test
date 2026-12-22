import * as THREE from 'three';
import { buildPuppy, EXPLODE } from '../src/puppy/assemble.js';
import { SHEETS, TRACK } from '../src/puppy/assembly.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'puppy', name: '강아지 로봇', mods: 6 };

const DEG = Math.PI / 180;
const ROLL_SPEED = 0.4 * 130 / 60 * Math.PI * 2 * TRACK.wheelR;   // 바퀴 굴리기: DC 모터 130 rpm의 40% (mm/s)
const TAIL_SPEED = 120;     // 조절바로 움직일 때 (°/s)
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const TAIL = TRACK.tail;

// 꼬리 실험: 흔드는 크기(±°)와 빠르기(1초에 몇 번). 서보가 따라올 수 있는 속도(약 350°/s) 안쪽
const MOODS = {
  calm: { label: '얌전하게', deg: 15, tempo: 0.6, color: 0xf2b01e },
  happy: { label: '신나게', deg: TAIL.maxDeg, tempo: 1.5, color: 0x2f7de1 },
};
// 꼬리 잡기: 왼쪽 · 오른쪽 바퀴를 반대로 굴려 제자리에서 돈다
const CHASE = { time: 5, turns: 2 };
const HALF_TRACK = TRACK.wheels.wheel_FR.pivot[0];

// target 쪽으로 speed(1초에) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildPuppy(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.85, 0.5, -0.9], fit: 1.55, minDist: 20 },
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
      { port: 'OUT1', label: '꼬리 서보', match: /^꼬리 서보 OUT1/ },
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
        id: 'tail', afterHolder: last('04'), focusPt: new V3(...TAIL.pivot),
        name: '★ 꼬리 시험: 서보가 꼬리를 양쪽으로 똑같이 흔든다', short: '04 · ★ 꼬리 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setWheels(0, 0); e.setTail(0); }
      testing = id;
      const k = Math.sin(Math.PI * phase) ** 2;         // 갔다가 제자리로
      if (id === 'wheels') e.setWheels(120 * k, 120 * k);
      if (id === 'tail') e.setTail(TAIL.maxDeg * Math.sin(4 * Math.PI * ease(phase)));
    },
  });
  // 첫 구도에 흔드는 꼬리 끝까지 들어오게 하고, 아래쪽 조작 패널에 바퀴가 가리지 않게 구도를 올린다
  for (const deg of [TAIL.minDeg, TAIL.maxDeg]) {
    e.setTail(deg);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -80, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = puppyFn(e);
  return ad;
}

// ── 부채꼴: 꼬리가 지나간 자리. 해 본 것은 남아서 서로 비교된다 ──
function createFans(e) {
  const fans = {};
  let size = null;
  function make(id) {
    if (!size) {                                        // 꼬리 길이와 뒷면 (실제 모양에서 잰다)
      const now = e.getTail();
      e.setTail(0);
      const b = partBounds(e.pivots.tail);
      e.setTail(now);
      size = { r: b.max.y - TAIL.pivot[1], z: b.max.z };
    }
    const m = MOODS[id], big = id === 'happy';
    const fan = fans[id] = new THREE.Mesh(
      new THREE.RingGeometry(size.r * 0.3, size.r + (big ? 14 : 4), 32, 1, (90 - m.deg) * DEG, 2 * m.deg * DEG),
      new THREE.MeshBasicMaterial({ color: m.color, transparent: true, opacity: big ? 0.4 : 0.65, side: THREE.DoubleSide, depthWrite: false }),
    );
    fan.position.set(TAIL.pivot[0], TAIL.pivot[1], size.z + (big ? 3.5 : 2));
    fan.renderOrder = big ? 0 : 1;
    fan.userData.noBounds = true;
    e.root.add(fan);
  }
  return {
    show(id) { if (!fans[id]) make(id); fans[id].visible = true; },
    hide() { for (const f of Object.values(fans)) f.visible = false; },
  };
}

// 기능 조작: 펼침 = 흔드는 모습 고르기 · 꼬리 잡기 · 흔들기 · 바퀴 · 접힘 = 조절바
function puppyFn(e) {
  const fans = createFans(e);
  const start = { mood: 'calm', wag: false, roll: false, tail: 0, tempo: MOODS.calm.tempo };
  const v = { ...start };
  const live = { tail: 0, tempo: start.tempo };
  let on = false, amp = 0, beat = 0;                    // 흔들기: 폭 · 박자
  let chase = -1, dist = 0, speed = 0;

  const wagging = () => v.wag || chase >= 0;
  function wag() {
    if (amp === 0) beat = 0;
    fans.show(v.mood);
  }

  return {
    title: '',
    get items() {
      const m = MOODS[v.mood];
      return [
        { type: 'seg', id: 'mood', label: '꼬리를 흔드는 모습', wide: true, options: Object.entries(MOODS).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'chase', label: '꼬리 잡기 놀이', hot: true }] },
        { type: 'toggles', items: [{ id: 'wag', label: '꼬리 흔들기' }, { id: 'roll', label: '바퀴 굴리기' }] },
        { type: 'note', text: `${m.label}: 꼬리를 ${m.deg * 2}°만큼, 10초에 ${Math.round(m.tempo * 10)}번 흔들어요. 강아지의 기분이 어때 보이나요?` },
        { type: 'bar', id: 'tail', label: '꼬리', col: 'ca', min: TAIL.minDeg, max: TAIL.maxDeg, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'tempo', label: '빠르기', col: 'cb', min: 0.4, max: 1.6, step: 0.1, fmt: (x) => `1초 ${x.toFixed(1)}번` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'mood') { v.mood = x; v.tempo = live.tempo = MOODS[x].tempo; v.wag = true; wag(); return 'rebuild'; }   // 꼬리 흔들기 단추도 켜진다
      if (id === 'wag') { v.wag = !!x; if (v.wag) wag(); else v.tail = 0; return; }
      if (id === 'chase') { if (chase < 0) chase = 0; wag(); return; }
      if (id === 'roll') { v.roll = !!x; return; }
      if (id === 'tempo') { v.tempo = live.tempo = x; return; }
      if (id === 'tail') {                              // 손으로 움직이면 흔들기를 멈춘다
        v.wag = false;
        if (chase >= 0) { chase = -1; e.root.rotation.y = 0; }
        v.tail = x;
      }
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      if (wagging()) {
        amp = approach(amp, MOODS[v.mood].deg, 80, dt);
        beat += dt * v.tempo;
        live.tail = v.tail = e.setTail(amp * Math.sin(beat * Math.PI * 2));
        moved = true;
      } else {
        amp = 0;
        if (live.tail !== v.tail) {
          live.tail = e.setTail(approach(live.tail, v.tail, TAIL_SPEED, dt));
          moved = true;
        }
      }

      const want = v.roll ? ROLL_SPEED : 0;
      if (speed !== want) speed += Math.sign(want - speed) * Math.min(Math.abs(want - speed), ROLL_SPEED * dt);
      dist += speed * dt;
      let yaw = 0;
      if (chase >= 0) {
        chase += dt;
        yaw = 2 * Math.PI * CHASE.turns * ease(chase / CHASE.time);
        if (chase >= CHASE.time) { chase = -1; yaw = 0; if (!v.wag) v.tail = 0; }
        e.root.rotation.y = yaw;
        moved = true;
      }
      if (speed > 0 || yaw > 0) {                       // 왼쪽으로 돌면 오른쪽 바퀴가 앞으로
        e.setWheels(dist - yaw * HALF_TRACK, dist + yaw * HALF_TRACK);
        moved = true;
      }
      return moved;
    },
    live,
    stats: () => [
      ['꼬리', `${Math.round(live.tail)}°`],
      ['바퀴', `${(speed / 1000).toFixed(2)} m/s`],
    ],
    busy: () => wagging() || speed > 0,
    exit() {
      Object.assign(v, start);
      Object.assign(live, { tail: 0, tempo: start.tempo });
      amp = beat = dist = speed = 0;
      chase = -1;
      on = false;
      fans.hide();
      e.reset();
      e.root.rotation.y = 0;
    },
  };
}
