import * as THREE from 'three';
import { buildHelicopter, EXPLODE } from '../src/helicopter/assemble.js';
import { SHEETS, TRACK } from '../src/helicopter/assembly.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'helicopter', name: '헬리콥터 로봇', mods: 6 };

const DEG = Math.PI / 180;
const MOTOR = 130 / 60;     // 모터(DC 130 rpm)의 최고 속도, 1초에 도는 바퀴 수
const MAX = 60;             // 날개가 커서 60%까지만 쓴다 (%)
const RAMP = 0.7;           // 날개가 멈춤에서 최고 60%까지 빨라지는 시간 (초)
const PAUSE = 0.6;          // 방향을 바꿀 때 멈춰 있는 시간 (초)
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)

// 날개 방향 (위에서 볼 때). sign: + = 시계 반대 방향 (세계 Y축 +회전)
const WAYS = {
  left: { label: '왼쪽으로', sign: 1, color: 0xf2b01e, clock: '시계 바늘과 반대쪽' },
  stop: { label: '멈춤', sign: 0 },
  right: { label: '오른쪽으로', sign: -1, color: 0x2f7de1, clock: '시계 바늘과 같은 쪽' },
};
const [PX, PY, PZ] = TRACK.rotor.pivot;
const STICKER = { x: (TRACK.rotor.radius - 22) * Math.cos(TRACK.rotor.dataDeg * DEG), z: -(TRACK.rotor.radius - 22) * Math.sin(TRACK.rotor.dataDeg * DEG) };
// 제자리 한 바퀴: 왼쪽 · 오른쪽 바퀴를 반대로 굴린다
const TURN_TIME = 4;
const HALF_TRACK = TRACK.wheels.wheel_FR.pivot[0];

export async function makeAdapter(ctx) {
  const e = await buildHelicopter(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.75, 0.6, -1], fit: 1.35, minDist: 20 },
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
      { port: 'M5', label: '윗날개 모터 (확장 보드)', match: /^날개 모터 M5/ },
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
        id: 'rotor', afterHolder: last('06'), focusPt: new V3(PX, PY, PZ),
        name: '★ 날개 시험: 윗날개가 꼬리에 닿지 않고 도는지 본다', short: '06 · ★ 날개 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setRotor(0); e.setWheels(0, 0); }
      testing = id;
      const k = Math.sin(Math.PI * phase) ** 2;         // 갔다가 제자리로
      if (id === 'wheels') e.setWheels(120 * k, 120 * k);
      if (id === 'rotor') e.setRotor(360 * ease(phase));
    },
  });
  // 첫 구도에 도는 날개 끝까지 들어오게 하고, 아래쪽 조작 패널에 바퀴가 가리지 않게 구도를 올린다
  const r = TRACK.rotor.radius;
  ad.full.expandByPoint(new V3(PX - r, PY + 30, PZ - r)).expandByPoint(new V3(PX + r, -90, PZ + r));
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = helicopterFn(e);
  return ad;
}

// ── 날개 한 장의 노란 스티커와, 도는 쪽을 가리키는 둥근 화살표 ──
function createSigns(e) {
  let sticker = null;
  const arrows = {};
  const mark = (o) => { o.userData.noBounds = true; o.visible = false; return o; };
  function make() {
    // 스티커: 날개 끝 윗면에 붙인다
    const rotor = e.pivots.rotor, inv = new THREE.Matrix4(), m = new THREE.Matrix4(), p = new THREE.Vector3();
    let y = -Infinity;
    e.root.updateMatrixWorld(true);
    inv.copy(rotor.matrixWorld).invert();
    rotor.traverse((o) => {
      const pos = o.isMesh && o.geometry.attributes.position;
      if (!pos) return;
      m.multiplyMatrices(inv, o.matrixWorld);
      for (let i = 0; i < pos.count; i++) {
        p.fromBufferAttribute(pos, i).applyMatrix4(m);
        if (Math.hypot(p.x - STICKER.x, p.z - STICKER.z) < 20) y = Math.max(y, p.y);
      }
    });
    const top = partBounds(rotor).max.y;
    if (y === -Infinity) y = top - rotor.position.y;
    sticker = mark(new THREE.Mesh(new THREE.CylinderGeometry(10, 10, 1, 32), new THREE.MeshStandardMaterial({ color: 0xffc400, roughness: 0.6 })));
    sticker.position.set(STICKER.x, y + 0.6, STICKER.z);
    rotor.add(sticker);

    // 화살표: 날개 위에 뜬 납작한 고리 3/4바퀴 + 끝의 세모. 모양은 왼쪽(+)으로 그리고 오른쪽은 뒤집는다
    const R = 62, W = 7, span = 1.5 * Math.PI, shape = new THREE.Shape();
    shape.absarc(0, 0, R + W, 0, span, false);
    shape.lineTo(-(R + W + 11) * Math.sin(span - Math.PI / 2), (R + W + 11) * Math.cos(span - Math.PI / 2));
    const tip = span + 0.42;
    shape.lineTo(R * Math.cos(tip), R * Math.sin(tip));
    shape.lineTo((R - W - 11) * Math.cos(span), (R - W - 11) * Math.sin(span));
    shape.lineTo((R - W) * Math.cos(span), (R - W) * Math.sin(span));
    shape.absarc(0, 0, R - W, span, 0, true);
    const geo = new THREE.ShapeGeometry(shape, 48);
    for (const id of ['left', 'right']) {
      const a = arrows[id] = mark(new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: WAYS[id].color, side: THREE.DoubleSide })));
      a.rotation.x = -Math.PI / 2;                      // 도형의 (x, y) = 위에서 본 (x, −z)
      a.scale.x = WAYS[id].sign;
      a.position.set(PX, top + 14, PZ);
      e.root.add(a);
    }
  }
  return {
    show(on) {
      if (on && !sticker) make();
      if (sticker) sticker.visible = on;
      if (!on) this.point(0);
    },
    point(sign) {
      if (!arrows.left) return;
      arrows.left.visible = sign > 0;
      arrows.right.visible = sign < 0;
    },
  };
}

// 기능 조작: 펼침 = 날개 방향 고르기 · 방향 바꾸기 · 바퀴 · 접힘 = 조절바
function helicopterFn(e) {
  const signs = createSigns(e);
  const start = { way: 'stop', roll: false, pct: 40, wheel: 40 };
  const v = { ...start };
  const live = {};
  let on = false, deg = 0, spin = 0, rest = PAUSE, last = 'right';   // spin: 날개 속도 (바퀴/초, + = 왼쪽)
  let dist = 0, speed = 0, turning = -1;

  const toward = (now, want, step) => (Math.abs(want - now) <= step ? want : now + Math.sign(want - now) * step);

  return {
    title: '',
    get items() {
      const w = WAYS[v.way];
      return [
        { type: 'seg', id: 'way', label: '윗날개가 도는 쪽 (위에서 볼 때)', wide: true, options: Object.entries(WAYS).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'flip', label: '방향 바꾸기', hot: true }, { id: 'turn', label: '제자리 한 바퀴' }] },
        { type: 'toggles', items: [{ id: 'roll', label: '바퀴 굴리기' }] },
        { type: 'note', text: w.sign ? `${w.label}: ${w.clock}으로 돌아요. 방향을 바꿀 때는 날개가 한 번 멈췄다가 반대로 돌아요. 노란 스티커를 잘 보세요.` : '날개를 거꾸로 돌릴 수 있을까요? 왼쪽과 오른쪽을 번갈아 눌러 보세요.' },
        { type: 'bar', id: 'pct', label: '날개', col: 'ca', min: 10, max: MAX, step: 5, fmt: (x) => `${Math.round(x)}%` },
        { type: 'bar', id: 'wheel', label: '바퀴', col: 'cb', min: 10, max: MAX, step: 5, fmt: (x) => `${Math.round(x)}%` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'way') { v.way = x; if (x !== 'stop') last = x; return 'rebuild'; }
      if (id === 'flip') { v.way = last = last === 'left' ? 'right' : 'left'; return 'rebuild'; }
      if (id === 'turn') { if (turning < 0) turning = 0; return; }
      if (id === 'roll') { v.roll = !!x; return; }
      if (id === 'pct' || id === 'wheel') v[id] = x;
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; signs.show(true); moved = true; }

      // 윗날개: 반대로 돌리려면 먼저 멈추고, 잠깐 쉰 다음 돈다
      const sign = WAYS[v.way].sign, want = sign * MOTOR * v.pct / 100;
      if (spin === 0) rest += dt;
      const goal = spin === 0 ? (rest >= PAUSE ? want : 0) : (spin * want < 0 ? 0 : want);
      if (spin !== goal) {
        const now = toward(spin, goal, MOTOR * MAX / 100 / RAMP * dt);
        if (now === 0) rest = 0;
        spin = now;
        signs.point(spin);
        moved = true;
      }
      if (spin !== 0) {
        deg = (deg + spin * 360 * dt) % 360;
        e.setRotor(deg);
        moved = true;
      }

      // 바퀴: 굴리기 + 제자리 한 바퀴 (왼쪽으로 돌면 오른쪽 바퀴가 앞으로)
      const full = MOTOR * 2 * Math.PI * TRACK.wheelR;
      speed = toward(speed, v.roll ? full * v.wheel / 100 : 0, full * dt);
      dist += speed * dt;
      let yaw = 0;
      if (turning >= 0) {
        turning += dt;
        yaw = 2 * Math.PI * ease(turning / TURN_TIME);
        if (turning >= TURN_TIME) { turning = -1; yaw = 0; }
        e.root.rotation.y = yaw;
      }
      if (speed > 0 || yaw > 0 || turning >= 0) {
        e.setWheels(dist - yaw * HALF_TRACK, dist + yaw * HALF_TRACK);
        moved = true;
      }
      return moved || (sign !== 0 && spin === 0);      // 쉬는 동안에도 다음 움직임을 기다린다
    },
    live,
    stats: () => [
      ['윗날개', spin === 0 ? '멈춤' : `${spin > 0 ? '왼쪽' : '오른쪽'} 1초에 ${Math.abs(spin).toFixed(2)}바퀴`],
      ['바퀴', `${(speed / 1000).toFixed(2)} m/s`],
    ],
    busy: () => spin !== 0 || v.way !== 'stop' || speed > 0 || turning >= 0,
    exit() {
      Object.assign(v, start);
      deg = spin = dist = speed = 0;
      turning = -1;
      rest = PAUSE;
      last = 'right';
      on = false;
      signs.show(false);
      e.reset();
      e.root.rotation.y = 0;
    },
  };
}
