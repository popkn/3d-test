import { buildBottleOpener, EXPLODE } from '../src/bottle-opener/assemble.js';
import { SHEETS } from '../src/bottle-opener/assembly.js';
import { AXLE, BOTTLE, HAND, JAW, SWEEP, lift, sweep } from '../src/bottle-opener/linkage.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'bottle-opener', name: '병뚜껑 여는 로봇', mods: 11 };

const WHEEL_RPM = 60;       // 바퀴 3개가 처음에 도는 빠르기 (1분에 몇 바퀴)
const AXLE_RPM = 12;        // 올리고 미는 축이 처음에 도는 빠르기
const HAND_SPEED = 18;      // 뚜껑 손 서보 빠르기 (°/s). 18°만 움직여도 다 오므린다
const JAW_SPEED = 9;        // 병 손 서보 빠르기 (°/s)
const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const OPEN_RATE = 0.1;      // 마지막 "뚜껑 열기" 시험은 차례가 많아 더 천천히
const LEADS = { good: AXLE.lead, late: AXLE.lead - 90 };      // 캠이 밀개 핀보다 앞선 각 (°)
const TURN = { good: 360, late: 180 };                        // 축을 돌리는 각. 실험은 더 돌리면 돌아오는 밀개에 병이 걸린다

const LOW = Math.min(...Array.from({ length: 360 }, (_, c) => lift(c).end[1]));     // 받침이 가장 낮은 높이
const heightAt = (cam, lead) => lift(AXLE.start + cam + lead).end[1] - LOW;           // 축이 cam일 때 병이 올라온 높이 (mm)
const TOUCH = Array.from({ length: 180 }, (_, c) => c).find((c) => sweep(AXLE.start + c).tip[0] - BOTTLE.r <= BOTTLE.x);    // 밀개가 뚜껑에 닿는 때 (°)

export async function makeAdapter(ctx) {
  const e = await buildBottleOpener(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();      // '10'이 맨 앞으로 오지 않게 번호 순서로
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.75, 0.75, -1], fit: 1.3, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '바퀴 모터 1', match: /^바퀴 모터 1 M1/ },
      { port: 'M2', label: '바퀴 모터 2', match: /^바퀴 모터 2 M2/ },
      { port: 'M3', label: '바퀴 모터 3', match: /^바퀴 모터 3 M3/ },
      { port: 'M4', label: '올리고 미는 모터 (양축)', match: /^올리고 미는 모터 M4/ },
      { port: 'OUT1', label: '뚜껑 손 서보', match: /^서보 1 OUT1/ },
      { port: 'OUT2', label: '병 손 서보', match: /^서보 2 OUT2/ },
      { port: 'IN1', label: '접촉 센서 (병 받침)', match: /^병 접촉 센서 IN1/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '왼쪽 배터리케이스 → CPU 전원', match: /^배터리 왼 \(/ },
      { port: '전원', label: '오른쪽 배터리케이스 → CPU 전원', match: /^배터리 오른 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'hand', afterHolder: last('03'), focusPt: new V3(0, 190, 0),
        name: '★ 뚜껑 손 시험: 서보 하나가 두 팔을 오므린다', short: '03 · ★ 뚜껑 손 시험',
      },
      {
        id: 'jaw', afterHolder: last('04'), focusPt: new V3(-60, 170, 0),
        name: '★ 병 손 시험: 턱을 당겨 병을 누른다', short: '04 · ★ 병 손 시험',
      },
      {
        id: 'lift', afterHolder: last('07'), focusPt: new V3(0, LOW, 0),
        name: '★ 승강대 시험: 캠이 병을 똑바로 들어 올린다', short: '07 · ★ 승강대 시험',
      },
      {
        id: 'sweep', afterHolder: last('09'), focusPt: new V3(0, SWEEP.R[1], 0),
        name: '★ 밀개 시험: 병이 다 올라오면 뚜껑을 비탈로 민다', short: '09 · ★ 밀개 시험',
      },
      {
        id: 'open', afterHolder: last('11'), focusPt: new V3(0, SWEEP.R[1], 0),
        name: '★ 뚜껑 열기 시험: 잡기, 풀기, 놓기, 올리고 밀기를 차례로 한다', short: '11 · ★ 뚜껑 열기 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      testing = id;
      const all = id === 'open', swing = Math.sin(Math.PI * phase) ** 2;     // 갔다가 제자리로
      const part = (a, b) => ease(Math.max(0, Math.min(1, (phase - a) / (b - a))));     // 뚜껑 열기: 시험 시간의 a ~ b 동안 0 → 1
      const span = (a, b, k) => a + (b - a) * k;
      // 병 손이 먼저 잡고 나중에 놓는다
      e.setJaw(span(JAW.open, JAW.close, all ? part(0, 0.1) - part(0.55, 0.62) : id === 'jaw' ? swing : 0));
      e.setHand(span(HAND.open, HAND.close, all ? part(0.1, 0.2) - part(0.48, 0.55) : id === 'hand' ? swing : 0));
      e.setSpin(all ? e.off * part(0.2, 0.48) : id === 'sweep' ? e.off : 0);
      e.setCam(all ? 360 * Math.max(0, (phase - 0.62) / 0.38) : id === 'sweep' ? 360 * phase : id === 'lift' ? 95 * swing : 0);
    },
  });
  // 첫 구도에 올라온 병과 젖혀진 밀개까지 들어오게 하고, 아래쪽 조작 패널에 받침이 가리지 않게 구도를 올린다
  for (const c of [TOUCH, 190]) {
    e.setCam(c);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -200, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing === 'open' ? OPEN_RATE : testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = openerFn(e);
  return ad;
}

// 기능 조작: 펼침 = 뚜껑 열기 · 한 단계씩 · 캠 각도 실험 · 접힘 = 조절바
function openerFn(e) {
  const start = { mode: 'good', wheel: WHEEL_RPM, axle: AXLE_RPM, turns: 0, high: 0 };
  const v = { ...start };
  const live = { wheel: WHEEL_RPM, axle: AXLE_RPM, turns: 0, high: 0 };
  const HOME = { jaw: JAW.open, hand: HAND.open, spin: 0, cam: 0 };
  const now = { ...HOME };
  const sensor = e.order['10'].find((h) => h.userData.id === 'sensor-touch');
  let at = 0, job = null, dt = 0, dirty = true;         // at: 다음에 할 단계 (STEPS.length = 다 끝남)

  function* move(key, target, speed) {
    while (now[key] !== target) {
      const step = speed() * dt;
      now[key] += Math.sign(target - now[key]) * Math.min(step, Math.abs(target - now[key]));
      yield;
    }
  }
  function* rest(sec) { for (let t = 0; t < sec; t += dt) yield; }
  function* press() {                                   // 접촉 센서가 눌림: 병이 놓여 있고 받침이 맨 아래에 있다
    setHighlight(sensor, true);
    yield* rest(0.6);
    setHighlight(sensor, false);
  }

  // 뚜껑을 여는 차례. 병 손이 먼저 잡고 나중에 놓는다. 축은 두 손을 다 벌린 뒤에 돌린다
  const STEPS = [
    ['병 잡기', function* () {
      yield* press();
      yield* move('jaw', JAW.close, () => JAW_SPEED);
    }],
    ['뚜껑 잡기', function* () { yield* move('hand', HAND.close, () => HAND_SPEED); }],
    ['돌려 풀기', function* () { yield* move('spin', e.off, () => live.wheel * 6); }],      // 1분에 1바퀴 = 1초에 6°
    ['손 벌리기', function* () {
      yield* move('hand', HAND.open, () => HAND_SPEED);
      yield* move('jaw', JAW.open, () => JAW_SPEED);
    }],
    ['올리고 밀기', function* () {
      yield* move('cam', TURN[v.mode], () => live.axle * 6);
      if (now.cam === 360) yield* press();
    }],
  ];
  // 다음 단계부터 count개의 단계를 이어서 한다
  function run(count) {
    const list = STEPS.slice(at, at + count);
    at += list.length;
    return (function* () { for (const [, step] of list) yield* step(); })();
  }
  function home() {                                     // 병을 새로 올려놓은 처음 자리로
    job = null;
    // 실험: 캠을 옮겨 달면 처음 자리의 병이 16 mm 떠 있어 손으로 잡지 않는다. 풀어 둔 뚜껑으로 올리고 밀기만 해 본다
    at = v.mode === 'late' ? STEPS.length - 1 : 0;
    Object.assign(now, HOME, { spin: v.mode === 'late' ? e.off : 0 });
    setHighlight(sensor, false);
    dirty = true;
  }

  return {
    title: '',
    get items() {
      const done = at === STEPS.length;
      const buttons = [done ? { id: 'again', label: '새 병 놓기', hot: true } : { id: 'open', label: v.mode === 'late' ? '올리고 밀기' : '뚜껑 열기', hot: true }];
      if (!done && v.mode === 'good') buttons.push({ id: 'one', label: `한 단계: ${STEPS[at][0]}` });
      return [
        { type: 'actions', items: buttons },
        { type: 'seg', id: 'mode', label: `캠이 앞선 각도 (밀 때 병 높이 ${Math.round(heightAt(TOUCH, LEADS[v.mode]))} mm)`, wide: true, options: Object.entries(LEADS).map(([k, d]) => [k, `${d}°`]) },
        { type: 'bar', id: 'wheel', label: '바퀴', col: 'ca', min: 20, max: 60, step: 1, fmt: (x) => `${Math.round(x)}바퀴/분` },
        { type: 'bar', id: 'axle', label: '축', col: 'cb', min: 5, max: 20, step: 1, fmt: (x) => `${Math.round(x)}바퀴/분` },
        { type: 'bar', id: 'turns', label: '푼 뚜껑', col: 'ca', min: 0, max: 4, step: 0.1, fmt: (x) => `${x.toFixed(1)}바퀴` },
        { type: 'bar', id: 'high', label: '병 높이', col: 'cb', min: 0, max: 45, step: 1, fmt: (x) => `${Math.round(x)} mm` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'turns' || id === 'high') return;      // 보여 주기만 한다
      dirty = true;
      if (id === 'wheel' || id === 'axle') {
        live[id] = x;
        return;
      }
      if (id === 'mode') {
        v.mode = x;
        home();
        e.setSame(x === 'late');
      } else if (id === 'again') home();
      else if (job) return;                             // 한 가지가 끝난 뒤에 다음 일을 받는다
      else if (at < STEPS.length) job = run(id === 'one' ? 1 : STEPS.length);
      return 'rebuild';
    },
    update(step) {
      dt = step;
      if (!job && !dirty) return false;
      dirty = false;
      if (job && job.next().done) job = null;
      e.setJaw(now.jaw);
      e.setHand(now.hand);
      e.setSpin(now.spin);
      e.setCam(now.cam);
      live.turns = (now.spin * HAND.r) / BOTTLE.r / 360;
      live.high = heightAt(now.cam, LEADS[v.mode]);
      for (const k of Object.keys(live)) v[k] = live[k];
      return true;
    },
    live,
    stats: () => [
      ['푼 뚜껑', `${live.turns.toFixed(1)}바퀴`],
      ['병 높이', `${Math.round(live.high)} mm`],
      ['축', `${Math.round(now.cam)}°`],
    ],
    busy: () => !!job,
    exit() {
      Object.assign(v, start);
      home();
      Object.assign(live, { wheel: WHEEL_RPM, axle: AXLE_RPM, turns: 0, high: 0 });
      e.reset();
    },
  };
}
