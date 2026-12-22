import * as THREE from 'three';
import { buildTurtle, EXPLODE, HEAD, WALK } from '../src/turtle/assemble.js';
import { SHEETS } from '../src/turtle/assembly.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'turtle', name: '걷는 거북이 로봇', mods: 6 };

const MOTOR = 130 / 60 * 360;   // 걷기 모터(DC 130 rpm 3개, 한 크랭크축)의 최고 속도, °/s
const START_TIME = 0.6;         // 출발 · 정지에 걸리는 시간 (초)
const HOME_SPEED = 330;         // 실험 전에 다리를 처음 자세로 모으는 속도 (°/s)
const MEASURE_TIME = 3;         // 한 바퀴 실험 시간 (초)
const HEAD_SPEED = 60;          // °/s
const LIFT = 32;                // 핀을 옮길 때 거북이를 들어 올리는 높이 (mm)
const TEST_RATE = 0.3;          // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)

// 다리 박자 실험: 오른쪽 크랭크 핀을 휠가이드의 다른 구멍으로 옮긴다 (delta = 오른쪽 − 왼쪽 크랭크 각)
const BEATS = [
  { id: '180', label: '번갈아', color: 0x2f7de1, why: '왼쪽과 오른쪽 다리가 번갈아 밀어서 계속 앞으로 가요.' },
  { id: '90', label: '조금 어긋나게', color: 0xf2b01e, why: '발을 바꿔 딛는 때가 고르지 않아서 조금 덜 가요.' },
  { id: '0', label: '똑같이', color: 0xe5484d, why: '양쪽 다리가 똑같이 움직여서, 앞으로 갔다가 다시 뒤로 밀려요.' },
];

// target 쪽으로 speed(°/s) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildTurtle(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.95, 0.5, -0.8], fit: 1.5, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '걷기 모터 가운데 (양축)', match: /^양축 모터 M1/ },
      { port: 'M2', label: '걷기 모터 왼쪽 바깥', match: /^왼 바깥 모터 M2/ },
      { port: 'M3', label: '걷기 모터 오른쪽 바깥', match: /^오른 바깥 모터 M3/ },
      { port: 'OUT1', label: '고개 서보', match: /^고개 서보 OUT1/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '배터리케이스 → CPU 전원', match: /^배터리케이스 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'legs', afterHolder: last('03'), focusPt: new V3(30, WALK.axisY, 0),
        name: '★ 다리 시험: 모터 3개가 크랭크축 하나를 함께 돌리면 네 다리가 걷는다', short: '03 · ★ 다리 시험',
      },
      {
        id: 'head', afterHolder: last('06'), focusPt: new V3(...HEAD.pivot),
        name: '★ 고개 시험: 서보가 머리를 들었다 내린다', short: '06 · ★ 고개 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setWalk(0); e.setHead(HEAD.rest); }
      testing = id;
      if (id === 'legs') e.setWalk(-360 * ease(phase));            // 한 바퀴 돌아 제자리로
      if (id === 'head') {
        const k = Math.sin(2 * Math.PI * ease(phase));             // 들었다가 숙이고 제자리로
        e.setHead(k > 0 ? HEAD.max * k : -HEAD.min * k);
      }
    },
  });
  // 첫 구도에 고개를 가장 숙였을 때와 들었을 때까지 들어오게 한다
  for (const deg of [HEAD.min, HEAD.max]) {
    e.setHead(deg);
    ad.full.union(partBounds(e.root));
  }
  // 한 바퀴 앞으로 간 자리와 오른쪽 거리 막대도 보이게 하고, 아래쪽 조작 패널에 막대가 가리지 않게 구도를 올린다
  ad.full.expandByPoint(new V3(MAT.x1, -110, ad.full.min.z - 80));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = turtleFn(e);
  return ad;
}

// ── 바닥 매트: 10 mm 눈금이 있는 줄자 바닥. 걷는 동안 뒤로 흐르고, 실험 때는 간 거리를 색 막대로 남긴다 ──
const MAT = { x0: -100, x1: 158, z0: -290, z1: 190, tile: 100, y: 0.4 };
const LANE = { x: 104, gap: 20, width: 14, text: [46, 17] };

function createMat(root) {
  const group = new THREE.Group();
  group.userData.noBounds = true;
  group.visible = false;
  root.add(group);
  const wide = MAT.x1 - MAT.x0, long = MAT.z1 - MAT.z0;

  const canvas = (w, h, draw) => {
    const c = document.createElement('canvas');
    c.width = w; c.height = h;
    draw(c.getContext('2d'), w, h);
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 4;
    return t;
  };
  // 100 mm 한 칸: 가로 = 매트 폭, 세로 = 앞뒤 방향
  const tex = canvas(1024, 512, (g, w, h) => {
    g.fillStyle = '#dce8d6'; g.fillRect(0, 0, w, h);
    g.fillStyle = '#cfdfc8'; g.fillRect(0, 0, w, h / 2);
    g.fillStyle = '#7d9476';
    const mm = w / wide;
    for (let i = 0; i < 10; i++) {
      const len = i === 0 ? wide : i === 5 ? 26 : 12;              // 100 mm마다 긴 줄, 10 mm마다 짧은 눈금
      g.fillRect(w - len * mm, i * h / 10, len * mm, i === 0 ? 8 : 4);
      if (i) g.fillRect(0, i * h / 10, len * mm, 4);
    }
  });
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(1, long / MAT.tile);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(wide, long), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.95 }));
  floor.rotation.x = -Math.PI / 2;
  floor.position.set((MAT.x0 + MAT.x1) / 2, MAT.y, (MAT.z0 + MAT.z1) / 2);
  floor.receiveShadow = true;
  group.add(floor);

  // 출발선 + 박자마다 막대와 숫자. 앞(−Z)으로 자란다
  const race = new THREE.Group();
  race.visible = false;
  group.add(race);
  const flat = (w, l, material) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, l), material);
    m.rotation.x = -Math.PI / 2;
    m.position.y = MAT.y + 0.5;
    race.add(m);
    return m;
  };
  const line = flat(LANE.gap * BEATS.length + 4, 3, new THREE.MeshBasicMaterial({ color: 0x1d1d1f }));
  line.position.x = LANE.x + LANE.gap;
  const lanes = {};
  BEATS.forEach((b, i) => {
    const bar = flat(LANE.width, 1, new THREE.MeshBasicMaterial({ color: b.color }));
    bar.position.x = LANE.x + LANE.gap * i;
    lanes[b.id] = { bar, label: null, x: bar.position.x };
  });
  let startZ = 0;
  function label(lane, mm) {
    const map = canvas(276, 102, (g, w, h) => {
      g.font = '800 84px sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
      g.fillStyle = '#1d1d1f'; g.fillText(`${mm} mm`, w / 2, h / 2 + 4, w);
    });
    lane.label = flat(...LANE.text, new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false }));
    lane.label.rotation.z = Math.PI / 2;                           // 오른쪽 옆에서 바로 읽히게
  }
  return {
    show(on) { group.visible = on; },
    scroll(mm) { tex.offset.y = (mm / MAT.tile) % 1; },
    setStart(z) { startZ = z; line.position.z = z; },
    setRace(on) { race.visible = on; },
    setBar(id, mm, done) {
      const l = lanes[id], len = Math.max(0.01, mm);
      l.bar.visible = mm > 0.5;
      l.bar.scale.y = len;
      l.bar.position.z = startZ - len / 2;
      if (done && !l.label) label(l, Math.round(mm));
      if (l.label) {
        l.label.visible = !!done;
        l.label.position.set(l.x, MAT.y + 0.6, startZ - len - LANE.text[0] / 2 - 3);
      }
    },
  };
}

// 기능 조작: 펼침 = 박자 고르기 · 걷기 버튼 · 접힘 = 조절바
// 박자 실험: 박자를 고르면 거북이를 들어 핀을 옮기고, 출발선에서 크랭크를 한 바퀴 돌려 간 거리를 막대로 남긴다
function turtleFn(e) {
  let mat = null;
  const v = { beat: '180', walk: false, speed: 40, head: HEAD.rest };
  const live = { head: HEAD.rest };
  let on = false;
  let walk = 0;               // 크랭크 각 (−360 ~ 0, 줄어드는 쪽이 앞)
  let ahead = 0, scroll = 0;  // 화면에서 앞으로 나간 거리 · 매트가 뒤로 흐른 거리 (mm)
  let lift = 0, speed = 0;
  let jobs = [], nods = [];

  const beat = () => String(((e.getPhase() % 360) + 360) % 360);

  function pose() {
    e.setWalk(walk);
    e.body.position.z -= ahead;
    e.body.position.y += lift;
    mat.scroll(scroll);
  }
  // 크랭크를 deg°만큼 앞으로 돌리고 그동안 간 거리(mm)를 돌려준다
  function turn(deg) {
    const from = e.travel(walk);
    walk -= deg;
    const d = e.travel(walk) - from;
    if (walk <= -360) walk += 360;
    return d;
  }
  function start() {
    on = true;
    if (!mat) {
      mat = createMat(e.root);
      e.setGround(true);
      e.root.updateMatrixWorld(true);
      mat.setStart(partBounds(e.pivots.F_R).min.z);                // 오른쪽 앞발 끝
      for (const b of BEATS) mat.setBar(b.id, 0, false);
    }
    e.setGround(true);
    mat.show(true);
    pose();
  }

  // ── 실험 순서: 다리 모으기 → 들기 → (핀 옮기기) → 내려놓기 → 한 바퀴. 끝나면 true
  const home = () => (dt) => {
    if (walk === 0) return true;
    const rest = 360 + walk, next = approach(rest, 0, HOME_SPEED, dt);
    scroll += turn(rest - next);
    if (next === 0) walk = 0;
    return next === 0;
  };
  const timed = (time, fn) => { let t = 0; return (dt) => { t = Math.min(time, t + dt); fn(t / time); return t >= time; }; };
  const raise = () => {
    let from = null;
    return timed(0.7, (k) => { from ??= ahead; lift = LIFT * ease(k); ahead = from * (1 - ease(k)); });
  };
  const lower = () => timed(0.5, (k) => { lift = LIFT * (1 - ease(k)); });
  const hold = (time) => timed(time, () => {});
  const glow = (x) => () => { setHighlight(e.pivots.crank_R, x); return true; };
  const movePin = (to) => () => { e.setPhase(to); return true; };
  const measure = () => {
    let done = 0, id = null;
    return timed(MEASURE_TIME, (k) => {
      if (!id) { id = beat(); mat.setRace(true); }
      const deg = 360 * ease(k);
      ahead += turn(deg - done);
      done = deg;
      if (k === 1) walk = 0;
      mat.setBar(id, ahead, k === 1);
    });
  };
  function experiment() {
    const to = Number(v.beat), change = beat() !== v.beat;
    v.walk = false;
    setHighlight(e.pivots.crank_R, false);
    jobs = [home()];
    if (change || ahead || lift) {
      jobs.push(raise());
      if (change) jobs.push(glow(true), hold(0.6), movePin(to), hold(0.5), glow(false));
      jobs.push(lower());
    }
    jobs.push(hold(0.3), measure());
    speed = 0;
  }
  function note() {
    const b = BEATS.find((x) => x.id === v.beat), mm = Math.round(e.travel(-360, Number(v.beat)));
    return `${b.label}: 크랭크 한 바퀴에 ${mm} mm 가요. ${b.why} (계산값)`;
  }

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'beat', label: '왼쪽과 오른쪽 다리의 박자', wide: true, options: BEATS.map((b) => [b.id, b.label]) },
        { type: 'actions', items: [{ id: 'measure', label: '한 바퀴 재기', hot: true }, { id: 'nod', label: '고개 끄덕이기' }] },
        { type: 'toggles', items: [{ id: 'walk', label: '계속 걷기' }] },
        { type: 'note', text: note() },
        { type: 'bar', id: 'speed', label: '속도', col: 'ca', min: 10, max: 100, step: 5, fmt: (x) => `${Math.round(x)}%` },
        { type: 'bar', id: 'head', label: '고개', col: 'cb', min: HEAD.min, max: HEAD.max, step: 1, fmt: (x) => `${Math.round(x)}°` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'beat') { v.beat = x; experiment(); return 'rebuild'; }
      if (id === 'measure') { experiment(); return 'rebuild'; }    // 계속 걷기 단추도 꺼진다
      if (id === 'walk') {
        v.walk = !!x;
        if (v.walk && !jobs.length && beat() === v.beat) return;
        if (v.walk) {                                              // 하던 실험을 그만두고, 고른 박자로 바꿔서 걷는다
          setHighlight(e.pivots.crank_R, false);
          if (beat() !== v.beat) e.setPhase(Number(v.beat));
          jobs = lift ? [timed(0.3, ((from) => (k) => { lift = from * (1 - ease(k)); })(lift))] : [];
        }
        return;
      }
      if (id === 'speed') { v.speed = x; return; }
      if (id === 'nod') { nods = [HEAD.max, HEAD.min, HEAD.max * 0.7, HEAD.rest]; return; }
      if (id === 'head') { nods = []; v.head = x; }
    },
    update(dt) {
      let moved = false;
      if (!on) { start(); moved = true; }

      if (nods.length) {
        v.head = nods[0];
        if (live.head === nods[0]) nods.shift();
      }
      if (live.head !== v.head) {
        live.head = e.setHead(approach(live.head, v.head, HEAD_SPEED * (nods.length ? 1.5 : 1), dt));
        moved = true;
      }

      if (jobs.length) {
        if (jobs[0](dt)) jobs.shift();
        moved = true;
      } else {
        const want = v.walk ? MOTOR * v.speed / 100 : 0;
        if (speed !== want) speed += Math.sign(want - speed) * Math.min(Math.abs(want - speed), MOTOR / START_TIME * 0.5 * dt);
        if (speed > 0) {
          mat.setRace(false);
          scroll += turn(speed * dt);
          // 실험으로 앞에 나가 있었으면 화면이 따라가듯 가운데로 돌아온다 (발은 매트에서 미끄러지지 않음)
          const back = ahead < 0.05 ? ahead : ahead * Math.min(1, 3 * dt);
          ahead -= back;
          scroll += back;
          moved = true;
        }
      }
      if (moved) pose();
      return moved;
    },
    live,
    stats: () => [
      ['걷기 모터', '3개가 한 축'],
      ['박자', `${beat()}°`],
      ['한 바퀴', `${Math.round(e.travel(-360))} mm`],
      ['속도', `${(speed / 360 * e.travel(-360) / 1000).toFixed(2)} m/s`],
      ['고개', `${Math.round(live.head)}°`],
    ],
    busy: () => jobs.length > 0 || nods.length > 0 || speed > 0,
    exit() {
      Object.assign(v, { beat: '180', walk: false, speed: 40, head: HEAD.rest });
      live.head = HEAD.rest;
      jobs = []; nods = [];
      walk = ahead = scroll = lift = speed = 0;
      on = false;
      setHighlight(e.pivots.crank_R, false);
      if (mat) {
        for (const b of BEATS) mat.setBar(b.id, 0, false);
        mat.setRace(false);
        mat.show(false);
      }
      e.reset();
      e.root.rotation.y = 0;
    },
  };
}
