import { buildFeelingHand, EXPLODE } from '../src/feeling-hand/assemble.js';
import { SHEETS } from '../src/feeling-hand/assembly.js';
import { FINGER, HOLD, LIFT, REST, ROLLER, THUMB, WRIST, wrist } from '../src/feeling-hand/linkage.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'feeling-hand', name: '만능 로봇 손', mods: 8 };

const SPEED = { index: 40, ring: 120, thumb: 60, spread: 90, wrist: 60 };     // 서보와 크랭크 빠르기 (°/s)
const FEEL_SPEED = 18;      // 잡을 때 엄지는 닿는 순간 멈출 수 있게 천천히 굽힌다 (°/s)
const HALF = 180;           // 크랭크 반 바퀴: 약지와 새끼 굽힘, 펼침, 손목 듦
const BEND = FINGER.max - FINGER.open, THUMB_BEND = THUMB.open - THUMB.min;     // 검지 서보와 엄지가 움직이는 각 (°)
const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ALL_RATE = 0.12;      // 마지막 "잡고 들기" 시험은 차례가 많아 더 천천히
// 엄지가 멈추는 때: 센서가 눌릴 때, 또는 늘 같은 각
const STOPS = { feel: null, less: HOLD.thick, more: HOLD.thin };

// 천천히 멈추며 목표로 간다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildFeelingHand(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();      // '10'이 맨 앞으로 오지 않게 번호 순서로
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.8, 0.45, -1], fit: 1.3, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '약지 · 새끼 모터', match: /^약지 · 새끼 모터 M1/ },
      { port: 'M2', label: '펼치기 모터', match: /^펼치기 모터 M2/ },
      { port: 'M3', label: '손목 모터 1', match: /^손목 모터 M3/ },
      { port: 'M4', label: '손목 모터 2 (M3과 반대로 연결)', match: /^손목 모터 M4/ },
      { port: 'OUT1', label: '검지 · 중지 서보', match: /^중지 · 검지 서보 1 OUT1/ },
      { port: 'OUT2', label: '엄지 서보', match: /^엄지 서보 2 OUT2/ },
      { port: 'IN1', label: '손바닥 접촉 센서', match: /^손바닥 접촉 센서 IN1/ },
      { port: 'IN2', label: '엄지 접촉 센서', match: /^엄지 접촉 센서 IN2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '왼쪽 배터리케이스 → CPU 전원', match: /^배터리 왼 \(/ },
      { port: '전원', label: '오른쪽 배터리케이스 → CPU 전원', match: /^배터리 오른 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'index', afterHolder: last('01'), focusPt: new V3(40, LIFT, -30),
        name: '★ 검지와 중지 시험: 서보 하나가 두 손가락을 마디마디 굽힌다', short: '01 · ★ 검지와 중지 시험',
      },
      {
        id: 'ring', afterHolder: last('02'), focusPt: new V3(-40, LIFT, -30),
        name: '★ 약지와 새끼 시험: 모터의 크랭크가 두 손가락을 굽힌다', short: '02 · ★ 약지와 새끼 시험',
      },
      {
        id: 'spread', afterHolder: last('04'), focusPt: new V3(0, LIFT, 60),
        name: '★ 펼치기 시험: 크랭크 핀 하나가 두 묶음을 함께 펼친다', short: '04 · ★ 펼치기 시험',
      },
      {
        id: 'thumb', afterHolder: last('05'), focusPt: new V3(0, LIFT + THUMB.G[1], -THUMB.G[0]),
        name: '★ 엄지 시험: 서보가 엄지를 손가락 쪽으로 굽힌다', short: '05 · ★ 엄지 시험',
      },
      {
        id: 'wrist', afterHolder: last('07'), focusPt: new V3(0, LIFT + WRIST.W[1], -WRIST.W[0]),
        name: '★ 손목 시험: 모터 두 개가 손을 내리고 든다', short: '07 · ★ 손목 시험',
      },
      {
        id: 'all', afterHolder: last('08'), focusPt: new V3(0, LIFT, 0),
        name: '★ 잡고 들기 시험: 손가락, 엄지, 손목을 차례로 움직인다', short: '08 · ★ 잡고 들기 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      testing = id;
      const all = id === 'all', swing = Math.sin(Math.PI * phase) ** 2;     // 갔다가 제자리로
      const part = (a, b) => ease(Math.max(0, Math.min(1, (phase - a) / (b - a))));     // 시험 시간의 a ~ b 동안 0 → 1
      const span = (a, b, k) => a + (b - a) * k;
      const bend = part(0, 0.18) - part(0.82, 1), press = part(0.18, 0.36) - part(0.66, 0.82), up = part(0.36, 0.5) - part(0.52, 0.66);
      e.setIndex(all ? span(REST.index, HOLD.index, bend) : span(REST.index, FINGER.max, id === 'index' ? swing : 0));
      e.setRing(span(REST.ring, HALF, all ? bend : id === 'ring' ? swing : 0));
      e.setSpread(id === 'spread' ? HALF * swing : 0);
      e.setThumb(all ? span(THUMB.open, HOLD.thick, press) : span(THUMB.open, THUMB.min, id === 'thumb' ? swing : 0));
      e.setWrist(all ? span(REST.wrist, HALF, up) : REST.wrist + (id === 'wrist' ? 360 * phase : 0));
    },
  });
  // 첫 구도에 펼친 손과 든 손까지 들어오게 하고, 아래쪽 조작 패널에 받침이 가리지 않게 구도를 올린다
  for (const [s, w] of [[HALF, REST.wrist], [HALF, HALF], [0, 0]]) {
    e.setSpread(s);
    e.setWrist(w);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -90, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing === 'all' ? ALL_RATE : testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = handFn(e);
  return ad;
}

// 기능 조작: 펼침 = 센서로 잡기 · 손목 · 펼치기 · 롤러 · 엄지 센서 실험 · 접힘 = 조절바
function handFn(e) {
  const OPEN = { index: REST.index, ring: REST.ring, thumb: REST.thumb };       // 편 손
  const HOME = { ...OPEN, spread: 0, wrist: REST.wrist };
  const MOVE = { index: e.setIndex, ring: e.setRing, thumb: e.setThumb, spread: e.setSpread, wrist: e.setWrist };
  const now = { ...HOME }, want = { ...HOME };          // 지금 각과 갈 각
  // 조절바의 값과 각 사이: 검지와 엄지는 편 자리에서 굽힌 각으로 보여 준다
  const BAR = {
    index: { to: (x) => FINGER.open + x, from: (a) => a - FINGER.open },
    ring: { to: (x) => x, from: (a) => a },
    thumb: { to: (x) => THUMB.open - x, from: (a) => THUMB.open - a },
    wrist: { to: (x) => x, from: (a) => a },
  };
  const bars = () => Object.fromEntries(Object.entries(BAR).map(([k, b]) => [k, b.from(now[k])]));
  const live = bars();
  const start = { roller: 'thick', stop: 'feel', ...live };
  const v = { ...start };
  const sensors = Object.fromEntries([['palm', '03'], ['thumb', '05']].map(([k, s]) => [k, e.order[s].find((h) => h.userData.id === 'sensor-touch')]));
  let held = false, job = null, letting = false;        // held: 롤러를 잡았거나 잡으러 가는 중 · letting: 놓는 중
  let raise = false;                                    // 잡는 동안 누른 손목 들기: 다 잡은 뒤에 든다
  let later = {}, dt = 0, dirty = true, slow = false;   // later: 놓은 다음 갈 각 · slow: 엄지가 센서를 보며 천천히 굽는 중

  const over = () => (STOPS[v.stop] === null ? 0 : HOLD[v.roller] - STOPS[v.stop]);      // 닿는 각보다 더 굽힌 각 (+ 더 누름, − 모자람)
  const firm = () => over() > -0.01;
  const result = () => (Math.abs(over()) < 0.01 ? '꼭 잡음' : `${Math.round(Math.abs(over()))}° ${over() > 0 ? '더 누름' : '모자라 헐거움'}`);

  function* reach(goal) {
    Object.assign(want, goal);
    while (Object.keys(goal).some((k) => now[k] !== want[k])) yield;
  }
  function* press(sensor) {                             // 접촉 센서가 눌림
    setHighlight(sensor, true);
    for (let t = 0; t < 0.8; t += dt) yield;
    setHighlight(sensor, false);
  }
  function* release() {
    letting = true;
    if (e.get().roller) {                               // 손을 내리고, 엄지와 손가락을 차례로 편다
      yield* reach({ wrist: REST.wrist });
      yield* reach({ thumb: OPEN.thumb });
    }
    yield* reach(OPEN);
    e.setRoller(null);
    letting = false;
    Object.assign(want, later);
    later = {};
  }
  function* grab() {
    yield* reach({ ...OPEN, spread: 0, wrist: REST.wrist });      // 손가락을 모으고 편다
    e.setRoller(v.roller);
    yield* press(sensors.palm);                         // 손바닥 센서가 눌린다
    yield* reach({ index: HOLD.index, ring: HOLD.ring });
    slow = true;
    yield* reach({ thumb: Math.max(HOLD[v.roller], STOPS[v.stop] ?? 0) });      // 닿으면 더 굽히지 못한다
    slow = false;
    if (v.stop === 'feel') yield* press(sensors.thumb);           // 엄지 센서가 눌려 멈춘다
    if (raise) want.wrist = HALF;
  }
  function* both(...list) { for (const f of list) yield* f(); }
  function begin(...list) {                             // 하던 일을 그만두고 새로 시작한다
    for (const s of Object.values(sensors)) setHighlight(s, false);
    slow = raise = false;
    letting = list[0] === release;
    later = {};
    job = both(...list);
  }

  return {
    title: '',
    get items() {
      const up = job ? raise : want.wrist > (REST.wrist + HALF) / 2;
      const lift = { id: 'lift', label: up ? '손목 내리기' : '손목 들기' };
      const buttons = held
        ? [{ id: 'drop', label: '놓기', hot: true }, ...(firm() ? [lift] : [])]
        : [{ id: 'grab', label: '센서로 잡기', hot: true }, lift, { id: 'spread', label: want.spread > HALF / 2 ? '모으기' : '펼치기' }];
      return [
        { type: 'actions', items: buttons },
        { type: 'seg', id: 'roller', label: '잡을 롤러', wide: true, options: Object.entries(ROLLER).map(([k, x]) => [k, `${k === 'thick' ? '큰' : '작은'} 것 ${Math.floor(x * 2)} mm`]) },
        { type: 'seg', id: 'stop', label: `엄지가 멈추는 때 (${result()})`, wide: true, options: [['feel', '닿을 때'], ['less', `늘 ${Math.round(THUMB.open - HOLD.thick)}°`], ['more', `늘 ${Math.round(THUMB.open - HOLD.thin)}°`]] },
        { type: 'bar', id: 'index', label: '검지 · 중지', col: 'ca', min: 0, max: BEND, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'ring', label: '약지 · 새끼', col: 'cb', min: 0, max: HALF, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'thumb', label: '엄지', col: 'ca', min: 0, max: THUMB_BEND, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'wrist', label: '손목', col: 'cb', min: 0, max: HALF, step: 1, fmt: (x) => `${Math.round(wrist(x).a) || 0}°` },
      ];
    },
    v,
    set(id, x) {
      dirty = true;
      if (BAR[id]) {
        const a = BAR[id].to(x);
        if (letting) later[id] = a;
        else if (id === 'wrist' && !job && (!held || firm())) want.wrist = a;
        else if (id !== 'wrist' && held) {              // 롤러를 놓은 다음 직접 움직인다
          held = false;
          begin(release);
          later = { [id]: a };
        } else if (!held) want[id] = a;
        return;
      }
      if (id === 'roller' || id === 'stop') {
        v[id] = x;
        if (held) begin(release, grab);                 // 잡고 있었으면 놓고 새로 잡는다
      } else if (id === 'grab') {
        held = true;
        begin(...(e.get().roller ? [release, grab] : [grab]));
      } else if (id === 'drop') {
        held = false;
        begin(release);
      } else if (id === 'lift') {
        if (job && held) raise = !raise;                // 다 잡은 뒤에 든다
        else if (!job) want.wrist = want.wrist > (REST.wrist + HALF) / 2 ? REST.wrist : HALF;
      } else if (id === 'spread' && !job) {
        want.spread = want.spread > HALF / 2 ? 0 : HALF;
      }
      return 'rebuild';
    },
    update(step) {
      dt = step;
      let moved = dirty || !!job;
      dirty = false;
      if (job && job.next().done) job = null;
      for (const k of Object.keys(now)) {
        if (now[k] === want[k]) continue;
        now[k] = approach(now[k], want[k], k === 'thumb' && slow ? FEEL_SPEED : SPEED[k], dt);
        MOVE[k](now[k]);
        moved = true;
      }
      if (moved) {
        Object.assign(live, bars());
        Object.assign(v, live);
      }
      return moved;
    },
    live,
    stats: () => [
      ['검지', `${Math.round(live.index)}°`],
      ['약지', `${Math.round(live.ring)}°`],
      ['엄지', `${live.thumb.toFixed(1)}°`],
      ['손목', `${Math.round(wrist(now.wrist).a)}°`],
      ['롤러', `${e.get().roller || '없음'} ${e.get().touching ? '닿음' : ''}`],
    ],
    busy: () => !!job || Object.keys(now).some((k) => now[k] !== want[k]),
    exit() {
      begin();
      job = null;
      held = false;
      Object.assign(now, HOME);
      Object.assign(want, HOME);
      Object.assign(v, start);
      Object.assign(live, bars());
      dirty = true;
      e.setRoller(null);
      e.reset();
    },
  };
}
