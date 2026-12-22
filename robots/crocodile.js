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

// 반응 시간 실험: 혀의 접촉 센서가 눌리면 기다렸다가 턱을 닫는다. 먹이는 닿고 STAY초 뒤에 달아난다고 본다
const DELAYS = [['0', '0초'], ['0.5', '0.5초'], ['1', '1초']];
const BITE = 0.35;          // 턱이 40°에서 0°까지 닫히는 시간 (초)
const STAY = 0.9;           // 먹이가 혀에 닿고 달아날 때까지 (초)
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
  // 첫 구도에 벌린 턱, 휜 꼬리까지 들어오고, 아래쪽 조작 패널에 가리지 않게 한다
  e.setJaw(JAW.max);
  for (const deg of [TAIL.min, TAIL.max]) {
    e.setTail(deg);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -50, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; setHighlight(e.pivots.tongue, false); e.reset(); return getManual(); };
  ad.fn = crocodileFn(e);
  return ad;
}

// 기능 조작: 펼침 = 기다리는 시간 · 혀 누르기 · 접힘 = 조절바
// 프로그램: 턱을 벌리고 기다린다 → 혀가 눌리면 정한 시간 뒤 닫는다 → 꼬리를 두 번 흔든다 → 1초 뒤 다시 벌린다
function crocodileFn(e) {
  const start = { delay: '0', roll: false, jaw: JAW.max, tail: TAIL.rest };
  const v = { ...start };
  const live = { jaw: JAW.rest, tail: TAIL.rest };
  let jobs = [], wag = null, touch = false, pressed = false, dist = 0, speed = 0;

  const timed = (time, fn) => { let t = 0; return (dt) => { t += dt; fn?.(Math.min(1, t / time)); return t >= time; }; };
  const wait = (time) => timed(time);
  const jawTo = (deg, time) => { let from = null; return timed(time, (k) => { from ??= live.jaw; v.jaw = live.jaw = e.setJaw(from + (deg - from) * ease(k)); }); };
  const wagging = () => timed(WAG, (k) => { v.tail = live.tail = e.setTail(TAIL.max * Math.sin(4 * Math.PI * k) * Math.min(1, 6 * (1 - k))); });

  function feed() {
    touch = false;
    wag = null;
    const delay = Number(v.delay);
    jobs = [
      ...(live.jaw < JAW.max ? [jawTo(JAW.max, 0.5)] : []),
      wait(0.5),
      () => { touch = true; return true; },            // 혀의 접촉 센서가 눌린다
      ...(delay ? [wait(delay)] : []),
      jawTo(JAW.min, BITE),
      wagging(),
      wait(REOPEN),
      () => { touch = false; return true; },
      jawTo(JAW.max, 0.6),
    ];
  }
  function stop() { jobs = []; wag = null; touch = false; }

  return {
    title: '',
    get items() {
      const n = Number(v.delay);
      return [
        { type: 'seg', id: 'delay', label: '혀가 눌리고 나서 기다리는 시간', wide: true, options: DELAYS },
        { type: 'actions', items: [{ id: 'feed', label: '혀 누르기', hot: true }, { id: 'wag', label: '꼬리 흔들기' }] },
        { type: 'toggles', items: [{ id: 'roll', label: '바퀴 굴리기' }] },
        { type: 'note', text: `${n ? `${n}초 기다렸다가` : '바로'} 닫아서 혀가 눌리고 ${(n + BITE).toFixed(1)}초쯤 뒤에 턱이 닫혀요. ${STAY}초 만에 달아나는 먹이를 ${n + BITE <= STAY ? '잡을 수 있어요' : '놓쳐요'}. (계산값)` },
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
      if (pressed !== touch) {                         // 혀가 눌린 동안 파랗게
        pressed = touch;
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
    ],
    busy: () => jobs.length > 0 || !!wag || speed > 0,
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
