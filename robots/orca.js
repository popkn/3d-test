import * as THREE from 'three';
import { buildOrca, EXPLODE } from '../src/orca/assemble.js';
import { SHEETS, TRACK } from '../src/orca/assembly.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'orca', name: '범고래 로봇', mods: 6 };

const DEG = Math.PI / 180;
const ROLL_SPEED = 0.4 * 130 / 60 * Math.PI * 2 * TRACK.wheelR;   // 바퀴 굴리기: DC 모터 130 rpm의 40% (mm/s)
const TAIL_SPEED = 90;      // 조절바로 움직일 때 서보 빠르기 (°/s)
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const TAIL = TRACK.tail;
const MID = (TAIL.maxDeg + TAIL.minDeg) / 2, HALF = (TAIL.maxDeg - TAIL.minDeg) / 2;

// 꼬리 실험: 젓는 크기는 같고 빠르기만 다르다 (1초에 몇 번)
const PACES = {
  slow: { label: '느리게', tempo: 0.4 },
  fast: { label: '빠르게', tempo: 1.2 },
};
// 헤엄치기: 꼬리를 저으며 제자리에서 한 바퀴 돈다
const SWIM_TIME = 6;
const HALF_TRACK = TRACK.wheels.wheel_FR.pivot[0];

// target 쪽으로 speed(1초에) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildOrca(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  const hingePt = new V3(0, TAIL.hinge[1], TAIL.hinge[0]);
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [1, 0.5, -0.6], fit: 1.85, minDist: 20 },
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
        id: 'tail', afterHolder: last('05'), focusPt: hingePt,
        name: '★ 꼬리 시험: 서보가 막대를 밀고 당겨 경첩에 달린 꼬리를 위아래로 젓는다', short: '05 · ★ 꼬리 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setWheels(0, 0); e.setTail(0); }
      testing = id;
      const k = Math.sin(Math.PI * phase) ** 2;         // 갔다가 제자리로
      if (id === 'wheels') e.setWheels(120 * k, 120 * k);
      if (id === 'tail') {
        const s = Math.sin(4 * Math.PI * ease(phase));  // 0°에서 시작해 위 · 아래 끝까지 두 번
        e.setTail(s > 0 ? s * TAIL.maxDeg : -s * TAIL.minDeg);
      }
    },
  });
  // 첫 구도에 젓는 꼬리 끝까지 들어오게 하고, 아래쪽 조작 패널에 바퀴가 가리지 않게 구도를 올린다
  for (const deg of [TAIL.minDeg, TAIL.maxDeg]) {
    e.setTail(deg);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -80, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = orcaFn(e);
  return ad;
}

// ── 경첩 보기: 접히는 축(빨간 줄)과 꼬리가 접히는 범위(파란 부채꼴). 처음 켤 때 만든다 ──
function createHingeMark(e) {
  let g = null;
  function make() {
    const now = e.getTail();
    const at = (deg) => { e.setTail(deg); return e.getTailAngle(); };
    const lo = at(TAIL.minDeg), hi = at(TAIL.maxDeg);
    e.setTail(0);
    const b = partBounds(e.pivots.tail);
    e.setTail(now);
    g = new THREE.Group();
    g.position.set(0, TAIL.hinge[1], TAIL.hinge[0]);
    const axis = new THREE.Mesh(
      new THREE.CylinderGeometry(2.2, 2.2, 96, 16),
      new THREE.MeshBasicMaterial({ color: 0xe0314b, depthTest: false, transparent: true }),
    );
    axis.rotation.z = Math.PI / 2;
    axis.renderOrder = 2;
    const fan = new THREE.Mesh(
      new THREE.RingGeometry(12, b.max.z - TAIL.hinge[0], 32, 1, lo * DEG, (hi - lo) * DEG),
      new THREE.MeshBasicMaterial({ color: 0x2f7de1, transparent: true, opacity: 0.35, side: THREE.DoubleSide, depthWrite: false }),
    );
    fan.rotation.y = -Math.PI / 2;                      // 부채꼴의 0°가 뒤(+Z)를 본다. 꼬리 한가운데에 세운다
    g.add(axis, fan);
    for (const o of [g, axis, fan]) o.userData.noBounds = true;
    e.root.add(g);
  }
  return (on) => {
    if (on && !g) make();
    if (g) g.visible = !!on;
  };
}

// 기능 조작: 펼침 = 젓는 빠르기 · 헤엄치기 · 꼬리 · 바퀴 · 경첩 보기 · 접힘 = 조절바
function orcaFn(e) {
  const showHinge = createHingeMark(e);
  const start = { pace: 'slow', stroke: false, roll: false, hinge: false, tail: 0, tempo: PACES.slow.tempo };
  const v = { ...start };
  const live = { tail: 0, tempo: start.tempo };
  let on = false, amp = 0, beat = 0;                    // 젓기: 폭(0~1) · 박자
  let swim = -1, dist = 0, speed = 0;

  const stroking = () => v.stroke || swim >= 0;

  return {
    title: '',
    get items() {
      const p = PACES[v.pace];
      return [
        { type: 'seg', id: 'pace', label: '꼬리를 젓는 빠르기', wide: true, options: Object.entries(PACES).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'swim', label: '한 바퀴 헤엄치기', hot: true }] },
        { type: 'toggles', items: [{ id: 'stroke', label: '꼬리 젓기' }, { id: 'roll', label: '바퀴 굴리기' }, { id: 'hinge', label: '경첩 보기' }] },
        { type: 'note', text: `${p.label}: 꼬리를 10초에 ${Math.round(p.tempo * 10)}번 저어요. 고래 꼬리는 위아래로 움직여요. 어디가 접히는지 찾아보세요.` },
        { type: 'bar', id: 'tail', label: '꼬리 서보', col: 'ca', min: TAIL.minDeg, max: TAIL.maxDeg, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'tempo', label: '빠르기', col: 'cb', min: 0.3, max: 1.4, step: 0.1, fmt: (x) => `1초 ${x.toFixed(1)}번` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'pace') { v.pace = x; v.tempo = live.tempo = PACES[x].tempo; v.stroke = true; return 'rebuild'; }   // 꼬리 젓기 단추도 켜진다
      if (id === 'stroke') { v.stroke = !!x; if (!v.stroke) v.tail = 0; return; }
      if (id === 'swim') { if (swim < 0) swim = 0; return; }
      if (id === 'roll') { v.roll = !!x; return; }
      if (id === 'hinge') { v.hinge = !!x; showHinge(v.hinge); return; }
      if (id === 'tempo') { v.tempo = live.tempo = x; return; }
      if (id === 'tail') {                              // 손으로 움직이면 젓기를 멈춘다
        v.stroke = false;
        if (swim >= 0) { swim = -1; e.root.rotation.y = 0; }
        v.tail = x;
      }
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      if (stroking()) {
        if (amp === 0) beat = 0;
        amp = approach(amp, 1, 2, dt);
        beat += dt * v.tempo;
        const want = amp * (MID + HALF * Math.sin(beat * Math.PI * 2));
        live.tail = v.tail = e.setTail(live.tail + Math.max(-200 * dt, Math.min(200 * dt, want - live.tail)));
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
      if (swim >= 0) {
        swim += dt;
        yaw = 2 * Math.PI * ease(Math.min(1, swim / SWIM_TIME));
        if (swim >= SWIM_TIME) { swim = -1; yaw = 0; if (!v.stroke) v.tail = 0; }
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
      ['꼬리', `${Math.round(e.getTailAngle())}°`],
      ['바퀴', `${(speed / 1000).toFixed(2)} m/s`],
    ],
    busy: () => stroking() || speed > 0,
    exit() {
      Object.assign(v, start);
      Object.assign(live, { tail: 0, tempo: start.tempo });
      amp = beat = dist = speed = 0;
      swim = -1;
      on = false;
      showHinge(false);
      e.reset();
      e.root.rotation.y = 0;
    },
  };
}
