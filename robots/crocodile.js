import * as THREE from 'three';
import { buildCrocodile, EXPLODE, JAW, TAIL, TONGUE } from '../src/crocodile/assemble.js';
import { SHEETS } from '../src/crocodile/assembly.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'crocodile', name: '악어 로봇', mods: 8 };

const ROLL_SPEED = 0.5 * 130 / 60 * Math.PI * 80;   // 바퀴 굴리기: DC 모터 130 rpm의 50%, 바퀴 Ø80 (mm/s)
const JAW_SPEED = 90;       // 조절바로 움직일 때 (°/s)
const TAIL_SPEED = 90;
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)

// 반응 시간 실험: 물고기가 혀에 닿으면 기다렸다가 턱을 닫는다. 물고기는 닿고 STAY초 뒤에 뛰어나간다
const DELAYS = [['0', '0초'], ['0.5', '0.5초'], ['1', '1초']];
const BITE = 0.35;          // 턱이 40°에서 0°까지 닫히는 시간 (초)
const STAY = 0.9;           // 물고기가 혀 위에 머무는 시간 (초)
const JUMP = 0.65;          // 물고기가 뛰어들고 나가는 시간 (초)
const WAG = 1.4;            // 꼬리를 두 번 흔드는 시간 (초)
const REOPEN = 1;           // 꼬리를 흔든 뒤 다시 벌릴 때까지 (초)

// target 쪽으로 speed(°/s) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildCrocodile(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  const rest = () => { e.setWheels(0, 0); e.setJaw(JAW.rest); e.setTail(TAIL.rest); e.setTongue(0); };
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.8, 0.55, -1], fit: 1.4, minDist: 20 },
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
      { port: 'OUT1', label: '턱 서보', match: /^턱 서보 OUT1/ },
      { port: 'OUT2', label: '꼬리 서보', match: /^꼬리 서보 OUT2/ },
      { port: 'IN1', label: '접촉 센서 (혀)', match: /^접촉 센서 \(/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '앞 배터리케이스 → CPU 전원', match: /^앞 배터리 \(/ },
      { port: '전원', label: '뒤 배터리케이스 → CPU 전원', match: /^뒤 배터리 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'wheels', afterHolder: last('02'), focusPt: new V3(80, 40, 0),
        name: '★ 바퀴 시험: 모터 네 개가 바퀴를 하나씩 돌린다', short: '02 · ★ 바퀴 시험',
      },
      {
        id: 'jaw', afterHolder: last('04'), focusPt: new V3(...JAW.pivot),
        name: '★ 턱 시험: 서보가 위턱을 벌렸다 다문다', short: '04 · ★ 턱 시험',
      },
      {
        id: 'bite', afterHolder: last('05'), focusPt: new V3(0, ...TONGUE.pivot),
        name: '★ 접촉 센서 시험: 혀가 눌리면 턱이 닫힌다', short: '05 · ★ 접촉 센서 시험',
      },
      {
        id: 'tail', afterHolder: last('06'), focusPt: new V3(TAIL.pivot[0], 60, TAIL.pivot[1]),
        name: '★ 꼬리 시험: 서보 하나로 두 마디가 함께 휜다', short: '06 · ★ 꼬리 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { rest(); setHighlight(e.pivots.tongue, false); }
      testing = id;
      const k = Math.sin(Math.PI * phase) ** 2;       // 갔다가 제자리로
      if (id === 'wheels') e.setWheels(120 * k, 120 * k);
      if (id === 'jaw') e.setJaw(JAW.max * k);
      if (id === 'bite') {                            // 벌리기 → 혀 눌림 → 닫기
        e.setJaw(JAW.max * (phase < 0.5 ? ease(phase / 0.4) : 1 - ease((phase - 0.65) / 0.2)));
        const on = phase > 0.55 && phase < 0.95;
        e.setTongue(on ? 1 : 0);
        setHighlight(e.pivots.tongue, on);
      }
      if (id === 'tail') e.setTail(TAIL.max * Math.sin(2 * Math.PI * ease(phase)));
    },
  });
  // 첫 구도에 벌린 턱, 휜 꼬리, 앞에서 뛰어드는 물고기까지 들어오고, 아래쪽 조작 패널에 가리지 않게 한다
  e.setJaw(JAW.max);
  for (const deg of [TAIL.min, TAIL.max]) {
    e.setTail(deg);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -50, FISH.out[1]));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; setHighlight(e.pivots.tongue, false); e.reset(); return getManual(); };
  ad.fn = crocodileFn(e);
  return ad;
}

// ── 먹이: 입 앞에서 뛰어들어 혀 위에 옆으로 눕는 장난감 물고기 (길이 80 · 폭 30 · 두께 14 mm) ──
// [y, z] = 물고기 가운데. seat의 y는 혀 윗면에서 잰 값
const FISH = { out: [16, -330], seat: [7.5, -176], hop: 70 };

function createFish(e) {
  const fish = new THREE.Group();        // 앞 = +Z(입 안쪽), 두께 = Y
  fish.userData.noBounds = true;
  fish.visible = false;
  const skin = new THREE.MeshStandardMaterial({ color: 0xff7a1a, roughness: 0.5 });
  const fin = new THREE.MeshStandardMaterial({ color: 0xffb347, roughness: 0.6, side: THREE.DoubleSide });
  const dark = new THREE.MeshBasicMaterial({ color: 0x1d1d1f });
  const ball = new THREE.SphereGeometry(1, 24, 16);
  const add = (geo, mat, [x, y, z], [sx, sy, sz]) => {
    const m = new THREE.Mesh(geo, mat);
    m.position.set(x, y, z);
    m.scale.set(sx, sy, sz);
    m.castShadow = true;
    fish.add(m);
    return m;
  };
  add(ball, skin, [0, 0, 8], [15, 7, 32]);
  const tail = new THREE.Shape();
  tail.moveTo(0, 0); tail.lineTo(14, -20); tail.lineTo(0, -14); tail.lineTo(-14, -20); tail.closePath();
  const tailFin = add(new THREE.ExtrudeGeometry(tail, { depth: 3, bevelEnabled: false }), fin, [0, 1.5, -20], [1, 1, 1]);
  tailFin.rotation.x = Math.PI / 2;
  for (const y of [-1, 1]) add(ball, dark, [5, y * 5, 26], [2.6, 2.6, 2.6]);
  e.root.add(fish);

  // 결과 말풍선: 늘 화면을 본다
  const words = {};
  const say = (text, color) => {
    if (!words[text]) {
      const c = document.createElement('canvas');
      c.width = 384; c.height = 128;
      const g = c.getContext('2d');
      g.fillStyle = color;
      g.beginPath(); g.roundRect(4, 4, 376, 120, 60); g.fill();
      g.font = '800 68px sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
      g.fillStyle = '#fff'; g.fillText(text, 192, 68, 340);
      const map = new THREE.CanvasTexture(c);
      map.colorSpace = THREE.SRGBColorSpace;
      const s = words[text] = new THREE.Sprite(new THREE.SpriteMaterial({ map, depthTest: false }));
      s.userData.noBounds = true;
      s.scale.set(132, 44, 1);
      s.position.set(0, 235, -150);
      s.renderOrder = 10;
      e.root.add(s);
    }
    for (const [k, s] of Object.entries(words)) s.visible = k === text;
  };

  let top = null;                        // 눌린 혀의 윗면 높이
  let state = 'none', t = 0;
  const go = (s) => { state = s; t = 0; };
  // k: 0 = 바깥, 1 = 혀 위
  function place(k, leaving) {
    const [y0, z0] = FISH.out, y1 = top + FISH.seat[0], z1 = FISH.seat[1];
    fish.position.set(0, y0 + (y1 - y0) * k + 4 * FISH.hop * k * (1 - k), z0 + (z1 - z0) * k);
    const slope = Math.atan2(y1 - y0 + 4 * FISH.hop * (1 - 2 * k), z1 - z0);
    const air = Math.min(1, 6 * k * (1 - k));
    fish.rotation.set(-slope * air, leaving ? Math.PI * ease((1 - k) * 2.5) : 0, 0);
    fish.scale.setScalar(Math.max(0.01, Math.min(1, k * 6)));
  }
  return {
    get state() { return state; },
    get touching() { return state === 'on' || state === 'caught'; },
    enter() {
      if (top === null) {
        const p = e.getTongue();
        e.setTongue(1);
        e.root.updateMatrixWorld(true);
        top = partBounds(e.pivots.tongue).max.y;
        e.setTongue(p);
      }
      say(null);
      fish.visible = true;
      go('in');
      place(0);
    },
    leave() { if (this.touching) go('out'); },
    say,
    remove() { fish.visible = false; say(null); state = 'none'; },
    // 턱이 지금 jaw°일 때의 한 장면. 움직였으면 true
    update(dt, jaw) {
      if (state === 'none') return false;
      t += dt;
      if (state === 'in') {
        place(Math.min(1, t / JUMP));
        if (t >= JUMP) go('on');
      } else if (state === 'on') {
        place(1);
        fish.rotation.y = 0.12 * Math.sin(t * 22);
        // 이빨 울타리 사이가 물고기 두께보다 좁아지면 갇힌다
        if (jaw < 4) { go('caught'); say('잡았다!', '#1f9d55'); }
        else if (t >= STAY && jaw > 25) { go('out'); say('놓쳤다!', '#e5484d'); }
      } else if (state === 'caught') {
        place(1);
        fish.rotation.y = 0.08 * Math.sin(t * 26) * Math.max(0, 1 - t / 1.5);
      } else if (state === 'out') {
        const k = 1 - t / JUMP;
        if (k <= 0) { fish.visible = false; state = 'none'; } else place(k, true);
      }
      return true;
    },
  };
}

// 기능 조작: 펼침 = 기다리는 시간 · 먹이 주기 · 접힘 = 조절바
// 프로그램: 턱을 벌리고 기다린다 → 혀가 눌리면 정한 시간 뒤 닫는다 → 꼬리를 두 번 흔든다 → 1초 뒤 다시 벌린다
function crocodileFn(e) {
  const fish = createFish(e);
  const start = { delay: '0', roll: false, jaw: JAW.max, tail: TAIL.rest };
  const v = { ...start };
  const live = { jaw: JAW.rest, tail: TAIL.rest };
  let jobs = [], wag = null, pressed = false, dist = 0, speed = 0;

  const timed = (time, fn) => { let t = 0; return (dt) => { t += dt; fn?.(Math.min(1, t / time)); return t >= time; }; };
  const wait = (time) => timed(time);
  const jawTo = (deg, time) => { let from = null; return timed(time, (k) => { from ??= live.jaw; v.jaw = live.jaw = e.setJaw(from + (deg - from) * ease(k)); }); };
  const wagging = () => timed(WAG, (k) => { v.tail = live.tail = e.setTail(TAIL.max * Math.sin(4 * Math.PI * k) * Math.min(1, 6 * (1 - k))); });

  function feed() {
    fish.remove();
    wag = null;
    const delay = Number(v.delay);
    jobs = [
      ...(live.jaw < JAW.max ? [jawTo(JAW.max, 0.5)] : []),
      () => { fish.enter(); return true; },
      () => fish.touching,                             // 접촉 센서가 눌릴 때까지
      ...(delay ? [wait(delay)] : []),
      jawTo(JAW.min, BITE),
      wagging(),
      wait(REOPEN),
      () => { fish.say(null); return true; },
      jawTo(JAW.max, 0.6),
      () => { fish.leave(); return true; },            // 잡힌 물고기도 놓아준다
      () => fish.state === 'none',
    ];
  }
  function stop() { jobs = []; wag = null; fish.remove(); }

  return {
    title: '',
    get items() {
      const n = Number(v.delay);
      return [
        { type: 'seg', id: 'delay', label: '혀에 닿고 나서 기다리는 시간', wide: true, options: DELAYS },
        { type: 'actions', items: [{ id: 'feed', label: '먹이 주기', hot: true }, { id: 'wag', label: '꼬리 흔들기' }] },
        { type: 'toggles', items: [{ id: 'roll', label: '바퀴 굴리기' }] },
        { type: 'note', text: `물고기는 혀에 닿고 ${STAY}초 뒤에 도망가요. 턱이 닫히는 데 ${BITE}초쯤 걸려요. ${n ? `${n}초 기다렸다가` : '바로'} 닫으면 잡을 수 있을까요?` },
        { type: 'bar', id: 'jaw', label: '턱', col: 'ca', min: JAW.min, max: JAW.max, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'tail', label: '꼬리', col: 'cb', min: TAIL.min, max: TAIL.max, step: 1, fmt: (x) => `${Math.round(x)}°` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'delay') { v.delay = x; feed(); return 'rebuild'; }
      if (id === 'feed') { feed(); return; }
      if (id === 'wag') { if (!jobs.length) wag = wagging(); return; }
      if (id === 'roll') { v.roll = !!x; return; }
      if (id === 'jaw' || id === 'tail') { stop(); v[id] = x; }
    },
    update(dt) {
      let moved = false;
      if (jobs.length) {
        if (jobs[0](dt)) jobs.shift();
        moved = true;
      } else if (live.jaw !== v.jaw) {
        live.jaw = e.setJaw(approach(live.jaw, v.jaw, JAW_SPEED, dt));
        moved = true;
      }
      if (wag) {
        if (wag(dt)) wag = null;
        moved = true;
      } else if (live.tail !== v.tail) {
        live.tail = e.setTail(approach(live.tail, v.tail, TAIL_SPEED, dt));
        moved = true;
      }
      if (fish.update(dt, live.jaw)) moved = true;
      if (pressed !== fish.touching) {                 // 혀가 눌린 동안 파랗게
        pressed = fish.touching;
        e.setTongue(pressed ? 1 : 0);
        setHighlight(e.pivots.tongue, pressed);
        moved = true;
      }

      const want = v.roll ? ROLL_SPEED : 0;
      if (speed !== want) speed += Math.sign(want - speed) * Math.min(Math.abs(want - speed), ROLL_SPEED * dt);
      if (speed > 0) {
        dist += speed * dt;
        e.setWheels(dist, dist);
        moved = true;
      }
      return moved;
    },
    live,
    stats: () => [
      ['턱', `${Math.round(live.jaw)}°`],
      ['꼬리', `${Math.round(live.tail)}°`],
      ['접촉 센서', pressed ? '0 (눌림)' : '1'],
      ['먹이', fish.state],
    ],
    busy: () => jobs.length > 0 || !!wag || fish.state !== 'none' || speed > 0,
    exit() {
      stop();
      Object.assign(v, start);
      Object.assign(live, { jaw: JAW.rest, tail: TAIL.rest });
      dist = speed = 0;
      pressed = false;
      setHighlight(e.pivots.tongue, false);
      e.reset();
      e.root.rotation.y = 0;
    },
  };
}
