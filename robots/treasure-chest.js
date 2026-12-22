import * as THREE from 'three';
import { buildTreasureChest, EXPLODE } from '../src/treasure-chest/assemble.js';
import { SHEETS, TRACK } from '../src/treasure-chest/assembly.js';
import { detailAdapter, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'treasure-chest', name: '보물상자 로봇', mods: 6 };

const CHEST = TRACK.chest;
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const SHOW_TIME = 2.6;      // 보물 자랑하기: 다 연 채로 기다리는 시간 (초)

// 실험: 뚜껑에 다는 경첩의 수
const HINGES = {
  two: { label: '경첩 2개', note: '서보 하나가 뚜껑과 보물 받침을 함께 움직여요. 경첩 보기를 켜고 접히는 곳을 찾아보세요.' },
  one: { label: '경첩 1개', note: '경첩 하나를 뗐어요. 뚜껑이 똑바로 열리나요? 양쪽 끝의 높이를 비교해 보세요.' },
};

// target 쪽으로 speed(1초에) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildTreasureChest(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.5, 0.65, -1], fit: 1.55, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'OUT1', label: '뚜껑 서보', match: /^뚜껑 서보 OUT1/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '왼쪽 배터리케이스 → CPU 전원', match: /^배터리 왼 \(/ },
      { port: '전원', label: '오른쪽 배터리케이스 → CPU 전원', match: /^배터리 오른 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'tray', afterHolder: last('04'), focusPt: new V3(0, CHEST.tray.axis[1], CHEST.tray.axis[0]),
        name: '★ 보물 받침 시험: 서보가 막대를 밀어 금화를 올린다', short: '04 · ★ 보물 받침 시험',
      },
      {
        id: 'lid', afterHolder: last('05'), focusPt: new V3(0, CHEST.lid.axis[1], CHEST.lid.axis[0]),
        name: '★ 뚜껑 시험: 뚜껑이 경첩을 축으로 열리고 보물 받침이 함께 올라온다', short: '05 · ★ 뚜껑 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) e.setLid(CHEST.minDeg);
      testing = id;
      if (id) e.setLid(CHEST.maxDeg * Math.sin(Math.PI * phase) ** 2);   // 갔다가 제자리로
    },
  });
  // 첫 구도에 열린 뚜껑까지 들어오게 하고, 아래쪽 조작 패널에 상자가 가리지 않게 구도를 올린다
  e.setLid(CHEST.maxDeg);
  ad.full.union(partBounds(e.root));
  ad.full.expandByPoint(new V3(0, -110, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = chestFn(e);
  return ad;
}

// ── 경첩 보기: 뚜껑과 보물 받침이 접히는 축 (빨간 줄 · 파란 줄). 처음 켤 때 만든다 ──
function createAxes(e) {
  let g = null;
  function make() {
    g = new THREE.Group();
    for (const [{ axis: [z, y] }, x, len, color] of [[CHEST.lid, 0, 180, 0xe0314b], [CHEST.tray, -10, 60, 0x2f7de1]]) {
      const bar = new THREE.Mesh(
        new THREE.CylinderGeometry(1.8, 1.8, len, 16),
        new THREE.MeshBasicMaterial({ color, depthTest: false, transparent: true }),
      );
      bar.rotation.z = Math.PI / 2;
      bar.position.set(x, y, z);
      bar.renderOrder = 2;
      g.add(bar);
    }
    g.traverse((o) => { o.userData.noBounds = true; });
    e.root.add(g);
  }
  return (on) => {
    if (on && !g) make();
    if (g) g.visible = !!on;
  };
}

// ── 반짝이: 보물 위로 떠오르는 금빛 조각 (보물 자랑하기 때만) ──
const SPARKS = 12;
function createSparks(e) {
  let g = null;
  function make() {
    g = new THREE.Group();
    const geo = new THREE.OctahedronGeometry(6), mat = new THREE.MeshBasicMaterial({ color: 0xffc83d });
    for (let i = 0; i < SPARKS; i++) g.add(new THREE.Mesh(geo, mat));
    g.traverse((o) => { o.userData.noBounds = true; });
    e.root.add(g);
  }
  return {
    show(k) {                                           // k: 0~1 (자랑하는 동안)
      if (!g) make();
      g.visible = true;
      g.children.forEach((m, i) => {
        const p = (k * 2 + i / SPARKS) % 1, turn = i * 2.4;
        m.position.set(-15 + 48 * Math.cos(turn), 122 + 62 * p, -20 + 20 * Math.sin(turn));
        m.rotation.y = turn + k * 12;
        m.scale.set(0.7, 1.3, 0.7).multiplyScalar(Math.max(0.001, Math.sin(Math.PI * p) * Math.min(1, k * 6, (1 - k) * 6)));
      });
    },
    hide() { if (g) g.visible = false; },
  };
}

// 기능 조작: 펼침 = 경첩 수 실험 · 보물 자랑하기 · 뚜껑 · 속 보기 · 경첩 보기 · 접힘 = 조절바
function chestFn(e) {
  const showAxes = createAxes(e), sparks = createSparks(e);
  const start = { hinge: 'two', open: false, inside: false, axes: false, lid: CHEST.minDeg, speed: 30 };
  const v = { ...start };
  const live = { lid: start.lid, speed: start.speed };
  let on = false, hinge = 'two';                        // hinge: 지금 달린 경첩
  let show = -1;                                        // 보물 자랑하기: -1 = 안 함, 0 = 여는 중, 0보다 크면 기다린 시간

  const inside = (x) => { for (const no of ['02', '06']) e.setHidden(no, x); };   // 상자 벽 · 앞 꾸미기를 숨긴다
  function stopShow() { show = -1; sparks.hide(); }
  function move(open) { v.open = open; v.lid = open ? CHEST.maxDeg : CHEST.minDeg; }

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'hinge', label: '뚜껑에 다는 경첩', wide: true, options: Object.entries(HINGES).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'show', label: '보물 자랑하기', hot: true }] },
        { type: 'toggles', items: [{ id: 'open', label: '뚜껑 열기' }, { id: 'inside', label: '속 보기' }, { id: 'axes', label: '경첩 보기' }] },
        { type: 'note', text: HINGES[v.hinge].note },
        { type: 'bar', id: 'lid', label: '뚜껑 서보', col: 'ca', min: CHEST.minDeg, max: CHEST.maxDeg, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'speed', label: '여는 빠르기', col: 'cb', min: 10, max: 60, step: 5, fmt: (x) => `1초 ${Math.round(x)}°` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'inside') { v.inside = !!x; inside(v.inside); return; }
      if (id === 'axes') { v.axes = !!x; showAxes(v.axes); return; }
      if (id === 'speed') { v.speed = live.speed = x; return; }
      if (id === 'show') { if (show < 0) { show = 0; move(true); } return; }
      stopShow();                                       // 직접 조작하면 자랑하기를 멈춘다
      if (id === 'hinge') { v.hinge = x; move(true); return 'rebuild'; }   // 닫고 경첩을 바꾼 다음 연다
      if (id === 'open') move(!!x);
      if (id === 'lid') { v.lid = x; v.open = x > CHEST.minDeg; }
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      if (hinge !== v.hinge && live.lid === CHEST.minDeg) {
        hinge = v.hinge;
        e.setExperiment(hinge === 'one');
        moved = true;
      }
      const target = hinge === v.hinge ? v.lid : CHEST.minDeg;
      if (live.lid !== target) {
        live.lid = e.setLid(approach(live.lid, target, v.speed, dt));
        moved = true;
      }
      if (show >= 0 && live.lid === CHEST.maxDeg) {
        show += dt;
        if (show < SHOW_TIME) sparks.show(show / SHOW_TIME);
        else { stopShow(); move(false); }
        moved = true;
      }
      return moved;
    },
    live,
    stats: () => {
      const o = e.getOpen();
      return [['뚜껑', `${Math.round(o.lid)}°`], ['보물 받침', `${Math.round(o.tray)}°`]];
    },
    busy: () => show >= 0 || hinge !== v.hinge || live.lid !== v.lid,
    exit() {
      stopShow();
      Object.assign(v, start);
      Object.assign(live, { lid: start.lid, speed: start.speed });
      hinge = 'two';
      on = false;
      showAxes(false);
      inside(false);
      e.reset();
    },
  };
}
