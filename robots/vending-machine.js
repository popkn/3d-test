import { buildVendingMachine, EXPLODE } from '../src/vending-machine/assemble.js';
import { SHEETS } from '../src/vending-machine/assembly.js';
import { AXLE, BOX, DOOR, HOLD, LIFT, PUSH, ROLL, hold, push } from '../src/vending-machine/linkage.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'vending-machine', name: '작은 자판기', mods: 12 };

const RPM = 15;             // 크랭크축이 처음에 도는 빠르기 (1분에 몇 바퀴)
const ARRIVE = 200;         // 상자가 승강대에 다 와서 크랭크축이 멈추는 각 (°)
const LIFT_SPEED = 60;      // 승강대 서보 빠르기 (°/s)
const DOOR_SPEED = 70;      // 문 서보 빠르기 (°/s)
const ROLL_SPEED = 300;     // 굴림 바퀴 빠르기 (°/s)
const GO_TIME = 1.8;        // 상자가 쟁반까지 나가는 시간 (초)
const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const BUY_RATE = 0.1;       // 마지막 "하나 사기" 시험은 차례가 많아 더 천천히

/** 크랭크축이 cam일 때 위 상자가 내려올 수 있는지: 밀대는 상자 밑에서, 포크는 상자 옆에서 비켜 있어야 한다 (도면 생성기의 window와 같은 기준) */
const FORK_IN = -123;       // 포크가 상자 밑에 들어와 멈춰 있을 때 팔의 각 (°)
const open = (cam, lead) => push(AXLE.start - cam).face <= BOX.home - BOX.half && Math.abs(hold(AXLE.start - cam + lead).ou - FORK_IN) > 6;
const gapOf = (lead) => Array.from({ length: 360 }, (_, c) => open(c, lead)).filter(Boolean).length;
const LEADS = { apart: AXLE.lead, same: 0 };          // 두 크랭크의 각도 차이 (°)
const GAP = { apart: gapOf(LEADS.apart), same: gapOf(LEADS.same) };    // 한 바퀴에서 상자가 내려올 수 있는 각 (°)

export async function makeAdapter(ctx) {
  const e = await buildVendingMachine(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();      // '10'이 맨 앞으로 오지 않게 번호 순서로
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.9, 0.5, -1], fit: 1.3, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '크랭크축 모터 1', match: /^크랭크축 왼 모터 M1/ },
      { port: 'M2', label: '크랭크축 모터 2 (M1과 반대로 연결)', match: /^크랭크축 오른 모터 M2/ },
      { port: 'M3', label: '굴림 모터 1', match: /^굴림 모터 왼 M3/ },
      { port: 'M4', label: '굴림 모터 2 (M3과 반대로 연결)', match: /^굴림 모터 오른 M4/ },
      { port: 'OUT1', label: '승강대 서보', match: /^승강대 서보 OUT1/ },
      { port: 'OUT2', label: '문 서보', match: /^문 서보 OUT2/ },
      { port: 'IN1', label: '접촉 센서 (사기 단추)', match: /^사기 단추 IN1/ },
      { port: 'IN2', label: '적외선 센서 (승강대)', match: /^승강대 적외선 센서 IN2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '왼쪽 배터리케이스 → CPU 전원', match: /^배터리 왼 \(/ },
      { port: '전원', label: '오른쪽 배터리케이스 → CPU 전원', match: /^배터리 오른 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'crank', afterHolder: last('04'), focusPt: new V3(0, (PUSH.y + HOLD.F[1]) / 2, -(AXLE.S[0] + HOLD.F[0]) / 2),
        name: '★ 크랭크축 시험: 축 하나가 밀대와 포크를 차례로 움직인다', short: '04 · ★ 크랭크축 시험',
      },
      {
        id: 'lift', afterHolder: last('07'), focusPt: new V3(0, LIFT.axis[1], 0),
        name: '★ 승강대 시험: 상자를 평평하게 들어 올린다', short: '07 · ★ 승강대 시험',
      },
      {
        id: 'roll', afterHolder: last('08'), focusPt: new V3(0, ROLL.axis[1], -ROLL.axis[0]),
        name: '★ 굴림 바퀴 시험: 두 바퀴가 같은 쪽으로 돈다', short: '08 · ★ 굴림 바퀴 시험',
      },
      {
        id: 'door', afterHolder: last('09'), focusPt: new V3(0, ROLL.axis[1], -DOOR.f),
        name: '★ 문 시험: 서보 하나가 두 문을 함께 연다', short: '09 · ★ 문 시험',
      },
      {
        id: 'buy', afterHolder: last('12'), focusPt: new V3(0, LIFT.axis[1], 0),
        name: '★ 하나 사기 시험: 밀기, 올리기, 문 열기, 굴리기를 차례로 한다', short: '12 · ★ 하나 사기 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      testing = id;
      const buy = id === 'buy', swing = Math.sin(Math.PI * phase) ** 2;      // 갔다가 제자리로
      const part = (a, b) => ease(Math.max(0, Math.min(1, (phase - a) / (b - a))));     // 하나 사기: 시험 시간의 a ~ b 동안 0 → 1
      const span = ([a, b], k) => a + (b - a) * k;
      const up = buy ? part(0.2, 0.32) - part(0.75, 0.85) : id === 'lift' ? swing : 0;
      const door = buy ? part(0.32, 0.42) - part(0.65, 0.75) : id === 'door' ? swing : 0;
      e.pivots.box0.visible = !buy || phase < 0.75 || phase >= 1;            // 쟁반의 상자는 손님이 가져간다
      e.setCam(buy ? ARRIVE * part(0, 0.2) + (360 - ARRIVE) * part(0.85, 1) : id === 'crank' ? phase * 360 : id === 'lift' ? ARRIVE : 0);
      e.setLift(span([LIFT.low, LIFT.high], up));
      e.setDoor(span([DOOR.closed, DOOR.open], door));
      e.setGo(buy ? part(0.42, 0.65) : 0);
      e.setRoll(buy ? part(0.42, 0.65) * 540 : id === 'roll' ? phase * 360 : 0);
    },
  });
  // 첫 구도에 열린 문까지 들어오게 하고, 아래쪽 조작 패널에 받침이 가리지 않게 구도를 올린다
  e.setDoor(DOOR.open);
  ad.full.union(partBounds(e.root));
  ad.full.expandByPoint(new V3(0, -200, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing === 'buy' ? BUY_RATE : testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.pivots.box0.visible = true; e.reset(); return getManual(); };
  ad.fn = shopFn(e);
  return ad;
}

// 기능 조작: 펼침 = 하나 사기 · 한 단계씩 · 두 크랭크의 각도 실험 · 접힘 = 조절바
function shopFn(e) {
  const start = { mode: 'apart', rpm: RPM, time: 0, road: 0, left: BOX.count };
  const v = { ...start };
  const live = { rpm: RPM, time: 0, road: 0, left: BOX.count };
  const HOME = { cam: 0, up: LIFT.low, door: DOOR.closed, roll: 0, go: 0 };
  const now = { ...HOME };
  const part = (re) => Object.values(e.order).flat().find((h) => re.test(h.userData.name));
  const button = part(/^사기 단추 IN1/), eye = part(/^승강대 적외선 센서 IN2/);
  let sold = 0, at = 0, asked = 0;                      // sold: 팔린 상자 수 · at: 다음에 할 단계 · asked: 사 달라고 한 수 (단추 글자는 누를 때만 바뀌어 미리 센다)
  let job = null, dt = 0, spin = false, dirty = true;   // spin: 실험에서 크랭크축만 계속 돌림

  function* move(key, target, speed) {
    while (now[key] !== target) {
      const step = speed() * dt;
      now[key] += Math.sign(target - now[key]) * Math.min(step, Math.abs(target - now[key]));
      yield;
    }
  }
  function* rest(sec) { for (let t = 0; t < sec; t += dt) yield; }
  const camSpeed = () => live.rpm * 6;                  // 1분에 1바퀴 = 1초에 6°
  const box = (n, on) => { e.pivots[`box${n}`].visible = on; };

  // 한 개를 내주는 차례. 승강대가 위에 있을 때는 크랭크축을 돌리지 않는다
  const STEPS = [
    ['밀기', function* () {
      setHighlight(button, true);
      yield* rest(0.4);
      setHighlight(button, false);
      yield* move('cam', ARRIVE, camSpeed);
      setHighlight(eye, true);                          // 적외선이 상자를 봄
      yield* rest(0.5);
      setHighlight(eye, false);
    }],
    ['올리기', function* () { yield* move('up', LIFT.high, () => LIFT_SPEED); }],
    ['문 열기', function* () { yield* move('door', DOOR.open, () => DOOR_SPEED); }],
    ['굴리기', function* () {
      while (now.go < 1) {
        now.go = Math.min(1, now.go + dt / GO_TIME);
        now.roll += ROLL_SPEED * dt;
        yield;
      }
      yield* rest(0.8);
    }],
    ['문 닫기', function* () { yield* move('door', DOOR.closed, () => DOOR_SPEED); }],
    ['내리기', function* () {
      box(sold, false);                                 // 쟁반의 상자는 손님이 가져갔다
      yield* move('up', LIFT.low, () => LIFT_SPEED);
    }],
    ['다음 상자', function* () {
      yield* move('cam', 360, camSpeed);
      sold++;
      now.cam = now.go = 0;
      if (sold < BOX.count) e.setSold(sold);
    }],
  ];
  // 다음 단계부터 count개의 단계를 이어서 한다
  function run(count) {
    const list = STEPS.slice(at, at + count);
    at += list.length;
    if (at === STEPS.length) { at = 0; asked++; }
    return (function* () { for (const [, step] of list) yield* step(); })();
  }

  const dark = () => { setHighlight(button, false); setHighlight(eye, false); };
  function home() {                                     // 처음 자리로. 상자를 다시 채움 (실험에서는 상자를 빼고 크랭크축만 본다)
    job = null;
    spin = false;
    sold = at = asked = 0;
    Object.assign(now, HOME);
    dark();
    e.setSold(0);
    for (let n = 0; n < BOX.count; n++) box(n, v.mode === 'apart');
    dirty = true;
  }

  return {
    title: '',
    get items() {
      const test = v.mode === 'same', empty = asked >= BOX.count;
      const main = test ? { id: 'spin', label: spin ? '멈추기' : '크랭크축 돌리기' } : empty ? { id: 'fill', label: '상자 채우기' } : { id: 'buy', label: '하나 사기' };
      const buttons = [{ ...main, hot: true }];
      if (!test && !empty) buttons.push({ id: 'one', label: `한 단계: ${STEPS[at][0]}` });
      return [
        { type: 'actions', items: buttons },
        { type: 'seg', id: 'mode', label: `두 크랭크의 각도 차이 (상자가 내려올 틈 ${GAP[v.mode]}°)`, wide: true, options: Object.entries(LEADS).map(([k, d]) => [k, `${d}°`]) },
        { type: 'bar', id: 'rpm', label: '1분에', col: 'ca', min: 5, max: 40, step: 1, fmt: (x) => `${Math.round(x)}바퀴` },
        { type: 'bar', id: 'time', label: '틈 시간', col: 'cb', min: 0, max: 4, step: 0.01, fmt: (x) => `${x.toFixed(2)}초` },
        { type: 'bar', id: 'road', label: '상자 길', col: 'ca', min: 0, max: 1, step: 1, fmt: (x) => (x ? '열림' : '막힘') },
        { type: 'bar', id: 'left', label: '남은 상자', col: 'cb', min: 0, max: BOX.count, step: 1, fmt: (x) => `${x}개` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'time' || id === 'road' || id === 'left') return;     // 보여 주기만 한다
      dirty = true;
      if (id === 'rpm') {
        live.rpm = x;
        return;
      }
      if (id === 'mode') {
        v.mode = x;
        home();
        e.setSame(x === 'same');
      } else if (id === 'spin') spin = !spin;
      else if (job) return;                             // 한 가지가 끝난 뒤에 다음 일을 받는다
      else if (id === 'fill') home();
      else job = run(id === 'one' ? 1 : STEPS.length);
      return 'rebuild';
    },
    update(step) {
      dt = step;
      if (!job && !spin && !dirty) return false;
      dirty = false;
      if (spin) now.cam = (now.cam + camSpeed() * dt) % 360;
      if (job && job.next().done) job = null;
      e.setCam(now.cam);
      e.setLift(now.up);
      e.setDoor(now.door);
      e.setRoll(now.roll);
      e.setGo(now.go);
      live.time = GAP[v.mode] / camSpeed();
      live.road = +open(now.cam, LEADS[v.mode]);
      live.left = v.mode === 'same' ? 0 : BOX.count - sold;
      for (const k of Object.keys(live)) v[k] = live[k];
      return true;
    },
    live,
    stats: () => [
      ['상자 길', live.road ? '열림' : '막힘'],
      ['틈 시간', `${live.time.toFixed(2)}초`],
      ['남은 상자', `${live.left}개`],
    ],
    busy: () => !!job || spin,
    exit() {
      Object.assign(v, start);
      home();
      Object.assign(live, { rpm: RPM, time: 0, road: 0, left: BOX.count });
      e.reset();
    },
  };
}
