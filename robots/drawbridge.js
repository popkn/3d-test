import { buildDrawbridge, EXPLODE } from '../src/drawbridge/assemble.js';
import { SHEETS, TRACK } from '../src/drawbridge/assembly.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'drawbridge', name: '도개교', mods: 7 };

const B = TRACK.bridge, BOAT = TRACK.boat;
const STEP = 0.005;         // 움직임을 나누는 시간 (초)
const RISE_TIME = 1.5;      // 다리가 다 올라가는 시간 (초)
const EDGE = -31;           // 상판의 앞 가장자리 z (mm). 다리가 덜 올라갔는데 뱃머리가 여기 오면 돛이 걸린다
const FROM = -215;          // 배가 들어오기 시작하는 자리와 나가서 서는 자리 (배 가운데 z, mm)
const TO = 130;             // 물길 밖으로 나가는 만큼은 손으로 미는 배가 지나는 길이다
const CLEAR = 85;           // 배 뒤끝이 상판 밑을 다 빠져나간 자리
const HAND_UP = 110;        // 손으로 들어 옮길 때의 높이 (mm)
const TEST_RATE = 0.25;     // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)

// 센서를 다는 자리 (다리 가운데에서 잰 거리). 배를 알아챈 뒤 뱃머리가 다리에 닿을 때까지의 시간이 1.5초보다 길어야 한다
const SENSORS = {
  0: { label: '65 mm', note: '센서가 다리와 너무 가까워요. 다리가 다 올라가려면 1.5초가 걸리는데 배가 먼저 도착해요. 더 앞에 달면 어떨까요?' },
  1: { label: '105 mm', note: '배가 느리면 지나가고 빠르면 걸려요. 조절바로 배의 빠르기를 바꿔 보세요. 시간은 거리 나누기 빠르기예요.' },
  2: { label: '155 mm', note: '배를 일찍 알아채서 다리가 먼저 다 올라가요. 하지만 배가 1초에 8 cm보다 빠르면 여기서도 늦어요.' },
};
const spare = (i, speed) => (EDGE - TRACK.sensorZ[i]) / (speed * 10) - RISE_TIME;   // 남는 시간 (초, 음수 = 늦음)

export async function makeAdapter(ctx) {
  const e = await buildDrawbridge(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.75, 0.75, -1], fit: 1.7, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'OUT1', label: '다리 서보', match: /^다리 서보 OUT1/ },
      { port: 'IN1', label: '적외선 센서 (물길 옆)', match: /^적외선 센서 \(/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '왼쪽 배터리케이스 → CPU 전원', match: /^배터리 왼 \(/ },
      { port: '전원', label: '오른쪽 배터리케이스 → CPU 전원', match: /^배터리 오른 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'servo', afterHolder: last('02'), focusPt: new V3(...B.servo, 0),
        name: '★ 서보 시험: 서보 팔이 −60°에서 30°까지 돌았다가 돌아온다', short: '02 · ★ 서보 시험',
      },
      {
        id: 'leaves', afterHolder: last('03'), focusPt: new V3(0, B.pivot[1], 0),
        name: '★ 상판 시험: 서보 하나가 막대 두 개로 두 상판을 함께 올렸다 내린다', short: '03 · ★ 상판 시험',
      },
      {
        id: 'boat', afterHolder: last('07'), focusPt: new V3(0, 120, -60),
        name: '★ 배 시험: 센서가 배를 알아채면 다리가 다 올라간 다음 배가 지나간다', short: '07 · ★ 배 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setBridge(B.rest); e.setBoat(BOAT.z); setHighlight(e.pivots.sensor, false); }
      testing = id;
      const lift = (k) => e.setBridge(B.minDeg + (B.maxDeg - B.minDeg) * k);
      const hump = (a, b, c, d) => (phase < b ? ease(Math.max(0, (phase - a) / (b - a))) : 1 - ease(Math.min(1, Math.max(0, (phase - c) / (d - c)))));
      if (id === 'servo' || id === 'leaves') lift(hump(0, 0.45, 0.55, 1));
      if (id === 'boat') {                              // 올리기 → 지나갔다가 돌아오기 → 내리기
        setHighlight(e.pivots.sensor, phase > 0.02 && phase < 0.25);
        lift(hump(0.05, 0.3, 0.75, 1));
        e.setBoat(BOAT.z + (BOAT.max - BOAT.z) * hump(0.3, 0.5, 0.55, 0.75));
      }
    },
  });
  // 첫 구도에 들어오는 배와 올라간 상판까지 들어오게 하고, 아래쪽 조작 패널에 받침이 가리지 않게 구도를 올린다
  e.setBridge(B.maxDeg);
  ad.full.union(partBounds(e.root));
  ad.full.expandByPoint(new V3(0, 110, FROM - 50));
  ad.full.expandByPoint(new V3(0, -115, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; setHighlight(e.pivots.sensor, false); e.reset(); return getManual(); };
  ad.fn = drawbridgeFn(e);
  return ad;
}

// 기능 조작: 펼침 = 센서 자리 실험 · 배 출발 · 다리 올리기 · 링크 보기 · 접힘 = 조절바
function drawbridgeFn(e) {
  const start = { sensor: '2', up: false, link: false, speed: 5, spare: spare(2, 5) };
  const v = { ...start };
  const live = { speed: start.speed, spare: start.spare };
  let on = false;
  let raise = false;                                    // 다리를 올리는 중이거나 올려 둠 (단추 v.up과 달리 센서도 바꾼다)
  let bridge = 0;                                       // 다리가 올라간 정도 0 ~ 1 (서보가 고르게 돈다)
  let boat = BOAT.z, hand = 0;                          // 배 가운데 z · 손으로 든 높이 (mm)
  let jobs = [];                                        // 배 보내기의 남은 동작
  const lit = new Map();

  const light = (k, want) => { if (!!lit.get(k) !== want) { lit.set(k, want); setHighlight(e.pivots[k], want); } };
  const plan = () => { live.spare = v.spare = spare(Number(v.sensor), v.speed); };
  function pose() {
    e.setBridge(B.minDeg + (B.maxDeg - B.minDeg) * bridge);
    e.pivots.boat.position.set(0, hand, boat - BOAT.z);
  }

  // ── 배 보내기: 손으로 처음 자리에 놓기 → 센서 옮기기 → 밀기 → 다리 내리기. 끝나면 true
  const timed = (time, fn) => { let t = 0; return (dt) => { t = Math.min(time, t + dt); fn(t / time); return t >= time; }; };
  const hold = (time) => timed(time, () => {});
  const act = (fn) => () => { fn(); return true; };
  const carry = (to) => {
    let from = null, up = 0;
    return timed(1.2, (k) => {
      from ??= (up = hand, boat);
      boat = from + (to - from) * ease(k);
      hand = up * (1 - k) + HAND_UP * Math.sin(Math.PI * k);
      if (k === 1) hand = 0;
    });
  };
  const down = () => { raise = false; return bridge === 0; };
  const sail = (dt) => {
    const bow = boat + BOAT.bow, next = boat + v.speed * 10 * dt;
    if (!raise && bow >= TRACK.sensorZ[v.sensor]) { raise = true; light('sensor', true); }
    if (bow < EDGE && next + BOAT.bow >= EDGE && bridge < 1) {   // 다리가 덜 올라갔다: 상판 앞에서 멈춘다
      boat = EDGE - BOAT.bow;
      light('leafR', true);
      light('leafL', true);
      jobs = [];
      return false;
    }
    boat = Math.min(TO, next);
    if (boat > CLEAR) light('sensor', false);
    return boat === TO;
  };
  function dark() { for (const k of ['sensor', 'leafR', 'leafL']) light(k, false); }
  function go() {
    const move = Number(v.sensor) !== e.getSensor();
    dark();
    v.up = false;
    jobs = [];
    if (boat !== FROM || hand) jobs.push(carry(FROM));
    jobs.push(down);
    if (move) {
      jobs.push(act(() => light('sensor', true)), hold(0.6), act(() => e.setSensor(Number(v.sensor))), hold(0.6), act(() => light('sensor', false)));
    }
    jobs.push(hold(0.3), sail, down);
  }

  // 짧은 시간 dt만큼 남은 동작과 다리를 움직인다. 움직였으면 true
  function tick(dt) {
    let moved = false;
    if (jobs.length) {
      const done = jobs[0](dt);
      if (done) jobs.shift();
      moved = true;
    }
    const want = raise ? 1 : 0;
    if (bridge !== want) {
      const step = dt / RISE_TIME;
      bridge = Math.abs(want - bridge) <= step ? want : bridge + Math.sign(want - bridge) * step;
      moved = true;
    }
    return moved;
  }

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'sensor', label: '센서를 다리에서 얼마나 앞에 달까?', wide: true, options: Object.entries(SENSORS).map(([id, s]) => [id, s.label]) },
        { type: 'actions', items: [{ id: 'go', label: '배 보내기', hot: true }] },
        { type: 'toggles', items: [{ id: 'up', label: '다리 올리기' }, { id: 'link', label: '링크 보기' }] },
        { type: 'note', text: SENSORS[v.sensor].note },
        { type: 'bar', id: 'speed', label: '배', col: 'ca', min: 2, max: 10, step: 0.5, fmt: (x) => `1초 ${x} cm` },
        { type: 'bar', id: 'spare', label: '남는 시간', col: 'cb', min: -1.5, max: 5, step: 0.1, fmt: (x) => (x < 0 && x > -0.05 ? '조금 늦음' : x < 0 ? `${(-x).toFixed(1)}초 늦음` : `${x.toFixed(1)}초`) },
      ];
    },
    v,
    set(id, x) {
      if (id === 'spare') return;                       // 읽기만 하는 값
      if (id === 'speed') { v.speed = live.speed = x; plan(); return; }
      if (id === 'link') {                              // 물길과 땅, 탑, 배를 숨겨 서보와 막대를 보여 준다
        v.link = !!x;
        for (const k of ['04', '05', '06', '07']) e.setHidden(k, v.link);
        for (const k of ['rodR', 'rodL']) light(k, v.link);
        return;
      }
      if (id === 'sensor') { v.sensor = x; plan(); go(); return 'rebuild'; }
      if (id === 'go') { go(); return 'rebuild'; }
      if (id === 'up') {                                // 직접 올리고 내린다. 배가 다리 밑이나 앞에 있으면 먼저 치운다
        dark();
        jobs = [];
        if (boat !== BOAT.z || hand) jobs.push(carry(BOAT.z));
        v.up = !!x;
        if (v.up) raise = true;
        else jobs.push(down);
        return;
      }
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      // 배와 다리의 시간 차이가 0.1초쯤이라, 화면이 느린 폰에서도 결과가 같게 잘게 나눠 움직인다
      const n = Math.max(1, Math.ceil(dt / STEP)), d = dt / n;
      for (let i = 0; i < n; i++) if (tick(d)) moved = true;
      if (moved) pose();
      return moved;
    },
    live,
    stats: () => [
      ['두 상판', `왼 ${e.getLeaves().L.toFixed(0)}° · 오른 ${e.getLeaves().R.toFixed(0)}°`],
      ['배', `${Math.round(boat)} mm`],
    ],
    busy: () => jobs.length > 0 || bridge !== (raise ? 1 : 0),
    exit() {
      Object.assign(v, start);
      Object.assign(live, { speed: start.speed, spare: start.spare });
      jobs = [];
      raise = false;
      bridge = hand = 0;
      boat = BOAT.z;
      on = false;
      for (const k of [...lit.keys()]) light(k, false);
      for (const k of ['04', '05', '06', '07']) e.setHidden(k, false);
      pose();
      e.reset();
    },
  };
}
