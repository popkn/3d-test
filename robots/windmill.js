import * as THREE from 'three';
import { buildWindmill, EXPLODE } from '../src/windmill/assemble.js';
import { SHEETS, TRACK } from '../src/windmill/assembly.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'windmill', name: '풍차 로봇', mods: 6 };

const DEG = Math.PI / 180;
const MOTOR = 130 / 60;     // 모터(DC 130 rpm)의 최고 속도, 1초에 도는 바퀴 수
const MAX = 60;             // 날개가 커서 60%까지만 쓴다 (%)
const RAMP = 0.3;           // 멈춤에서 최고 60%까지 빨라지는 시간 (초)
const TURNS = 10;           // 재는 바퀴 수
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)

const PACES = {
  slow: { label: '천천히', pct: 30, color: '#f2b01e' },
  fast: { label: '빨리', pct: 60, color: '#2f7de1' },
};
const [PX, PY] = TRACK.rotor.pivot;
const STICKER = { deg: TRACK.rotor.dataDeg, r: TRACK.rotor.radius - 20 };   // 날개 한 장의 끝
const TOP = 90 - STICKER.deg;                                               // 스티커가 맨 위에 오는 날개 각
const BOARD = { y: 386, w: 230, h: 92 };                                    // 기록판 (mm)

export async function makeAdapter(ctx) {
  const e = await buildWindmill(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.5, 0.25, -1], fit: 1.35, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '앞 날개 모터 (양축)', match: /^앞 모터 M1/ },
      { port: 'M1', label: '뒤 날개 모터', match: /^뒤 모터 M1/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '앞 배터리케이스 → CPU 전원', match: /^앞 배터리 \(/ },
      { port: '전원', label: '뒤 배터리케이스 → CPU 전원', match: /^뒤 배터리 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'motors', afterHolder: last('04'), focusPt: new V3(...TRACK.rotor.pivot),
        name: '★ 모터 시험: 모터 두 개가 같은 쪽으로 도는지 본다', short: '04 · ★ 모터 시험',
      },
      {
        id: 'rotor', afterHolder: last('06'), focusPt: new V3(...TRACK.rotor.pivot),
        name: '★ 날개 시험: 모터 두 개가 한 축으로 날개를 돌린다', short: '06 · ★ 날개 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) e.setRotor(0);
      testing = id;
      if (id) e.setRotor(360 * ease(phase));            // 한 바퀴 돌아 제자리로
    },
  });
  // 첫 구도에 도는 날개 끝과 위쪽 기록판까지 들어오게 하고, 아래쪽 조작 패널에 가리지 않게 구도를 올린다
  const r = TRACK.rotor.radius;
  ad.full.expandByPoint(new V3(PX - r, -170, 0)).expandByPoint(new V3(PX + r, BOARD.y + BOARD.h / 2, 0));
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = windmillFn(e);
  return ad;
}

// ── 노란 스티커(세기 쉽게)와 기록판(빠르기마다 바퀴 수 · 시간) ──
function createCounter(e) {
  let sticker = null, board = null, g = null, tex = null, shown = '';
  function make() {
    // 스티커: 날개 끝에서 가장 앞(−Z)으로 나온 면에 붙인다
    const rotor = e.pivots.rotor, x = STICKER.r * Math.cos(STICKER.deg * DEG), y = STICKER.r * Math.sin(STICKER.deg * DEG);
    const inv = new THREE.Matrix4(), m = new THREE.Matrix4(), p = new THREE.Vector3();
    let z = Infinity;
    e.root.updateMatrixWorld(true);
    inv.copy(rotor.matrixWorld).invert();
    rotor.traverse((o) => {
      const pos = o.isMesh && o.geometry.attributes.position;
      if (!pos) return;
      m.multiplyMatrices(inv, o.matrixWorld);
      for (let i = 0; i < pos.count; i++) {
        p.fromBufferAttribute(pos, i).applyMatrix4(m);
        if (Math.hypot(p.x - x, p.y - y) < 20) z = Math.min(z, p.z);
      }
    });
    if (z === Infinity) z = partBounds(rotor).min.z - rotor.position.z;
    sticker = new THREE.Mesh(new THREE.CylinderGeometry(11, 11, 1, 32), new THREE.MeshStandardMaterial({ color: 0xffc400, roughness: 0.6 }));
    sticker.rotation.x = Math.PI / 2;
    sticker.position.set(x, y, z - 0.6);
    sticker.userData.noBounds = true;
    rotor.add(sticker);

    const c = document.createElement('canvas');
    c.width = 690; c.height = 276;
    g = c.getContext('2d');
    tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    board = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, depthTest: false }));
    board.scale.set(BOARD.w, BOARD.h, 1);
    board.position.set(PX, BOARD.y, 0);
    board.renderOrder = 10;
    board.userData.noBounds = true;
    e.root.add(board);
  }
  return {
    show(on) {
      if (on && !sticker) make();
      if (sticker) sticker.visible = on;
      if (board && !on) board.visible = false;
    },
    // log: { slow: { turns, time }, fast: … } 바뀌었을 때만 다시 그린다
    draw(log) {
      const rows = Object.entries(PACES).filter(([id]) => log[id]);
      board.visible = rows.length > 0;
      const key = rows.map(([id]) => `${id}${log[id].turns}/${log[id].time.toFixed(1)}`).join();
      if (key === shown) return;
      shown = key;
      const { width: w, height: h } = g.canvas, rh = 122, top = (h - rh * rows.length) / 2;
      g.clearRect(0, 0, w, h);
      g.fillStyle = 'rgba(255,255,255,0.94)';
      g.beginPath(); g.roundRect(4, top - 8, w - 8, rh * rows.length + 16, 40); g.fill();
      g.textBaseline = 'middle';
      rows.forEach(([id, p], i) => {
        const y = top + rh * (i + 0.5) + 3;
        g.fillStyle = p.color;
        g.beginPath(); g.arc(54, y - 3, 20, 0, Math.PI * 2); g.fill();
        g.fillStyle = '#1d1d1f';
        g.font = '700 52px sans-serif'; g.textAlign = 'left'; g.fillText(p.label, 86, y);
        g.textAlign = 'right'; g.fillText(`${log[id].turns}바퀴`, 436, y);
        g.font = '800 62px sans-serif'; g.fillText(`${log[id].time.toFixed(1)}초`, w - 30, y);
      });
      tex.needsUpdate = true;
    },
  };
}

// 기능 조작: 펼침 = 빠르기 고르기 · 열 바퀴 재기 · 돌리기 · 접힘 = 조절바
function windmillFn(e) {
  const counter = createCounter(e);
  const start = { pace: 'slow', spin: false, back: false, pct: PACES.slow.pct };
  const v = { ...start };
  const live = { pct: PACES.slow.pct };
  let on = false, deg = 0, speed = 0;                  // 날개 각(°), 지금 속도(바퀴/초, + = 앞에서 볼 때 시계 방향)
  let log = {}, run = null;                            // run: { id, state: 'home' | 'ready' | 'go', t, from }

  const spinTo = (want, dt) => {
    const step = MOTOR * MAX / 100 / RAMP * dt;
    speed = Math.abs(want - speed) <= step ? want : speed + Math.sign(want - speed) * step;
  };
  const target = () => (v.spin ? MOTOR * v.pct / 100 * (v.back ? -1 : 1) : 0);
  function measure() {
    v.spin = v.back = false;
    v.pct = live.pct = PACES[v.pace].pct;
    delete log[v.pace];
    run = { id: v.pace, state: 'home', t: 0, from: 0 };
  }
  function cancel() {
    if (run && log[run.id] && log[run.id].turns < TURNS) delete log[run.id];
    run = null;
  }

  function step(dt) {
    if (run.state === 'home') {                        // 스티커를 맨 위로
      if (speed !== 0) spinTo(0, dt);
      else {
        const left = (((TOP - deg) % 360) + 360) % 360;
        const s = Math.min(left, Math.min(300, left * 6 + 6) * dt);
        deg += s;
        if (left - s < 0.05) { deg = TOP; run.state = 'ready'; run.t = 0; }
        return;
      }
    } else if (run.state === 'ready') {                // 잠깐 멈췄다가 출발
      run.t += dt;
      if (run.t >= 0.6) { run.state = 'go'; run.t = 0; run.from = deg; }
      return;
    } else {
      spinTo(MOTOR * PACES[run.id].pct / 100, dt);
      const left = TURNS * 360 - (deg - run.from), d = speed * 360 * dt;
      run.t += d >= left ? dt * left / d : dt;
      log[run.id] = { turns: Math.min(TURNS, Math.floor((deg + d - run.from) / 360 + 1e-6)), time: run.t };
      if (d >= left) run = null;                       // 열 바퀴: 기록을 남기고 천천히 멈춘다
    }
    deg += speed * 360 * dt;
  }

  return {
    title: '',
    get items() {
      const p = PACES[v.pace];
      return [
        { type: 'seg', id: 'pace', label: '날개 빠르기', wide: true, options: Object.entries(PACES).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'measure', label: '열 바퀴 재기', hot: true }] },
        { type: 'toggles', items: [{ id: 'spin', label: '계속 돌리기' }, { id: 'back', label: '반대로 돌리기' }] },
        { type: 'note', text: `${p.label}: 모터 힘의 ${p.pct}%로 돌려요. 노란 스티커를 보며 세어 보세요. 열 바퀴 도는 데 몇 초 걸릴까요?` },
        { type: 'bar', id: 'pct', label: '빠르기', col: 'ca', min: 10, max: MAX, step: 5, fmt: (x) => `${Math.round(x)}%` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'pace') {                             // 고르면 바로 잰다. 돌고 있었으면 빠르기만 바꾼다
        v.pace = x;
        if (v.spin) v.pct = live.pct = PACES[x].pct;
        else { cancel(); measure(); }
        return 'rebuild';
      }
      if (id === 'measure') { cancel(); measure(); return 'rebuild'; }
      if (id === 'spin') { cancel(); v.spin = !!x; if (!v.spin) v.back = false; return 'rebuild'; }
      if (id === 'back') { cancel(); v.back = !!x; if (v.back) v.spin = true; return 'rebuild'; }
      if (id === 'pct') { cancel(); v.pct = live.pct = x; }
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; counter.show(true); moved = true; }
      if (run) { step(dt); moved = true; } else {
        spinTo(target(), dt);
        if (speed !== 0) { deg += speed * 360 * dt; moved = true; }
      }
      if (moved) {
        if (!run) deg %= 360;
        e.setRotor(deg);
        counter.draw(log);
      }
      return moved;
    },
    live,
    stats: () => [
      ['날개', `1초에 ${Math.abs(speed).toFixed(2)}바퀴`],
      ...Object.keys(log).map((id) => [PACES[id].label, `${log[id].turns}바퀴 ${log[id].time.toFixed(1)}초`]),
    ],
    busy: () => !!run || speed !== 0,
    exit() {
      Object.assign(v, start);
      live.pct = v.pct;
      run = null;
      log = {};
      deg = speed = 0;
      on = false;
      counter.show(false);
      e.reset();
      e.root.rotation.y = 0;
    },
  };
}
