import { buildDrumPanda, EXPLODE } from '../src/drum-panda/assemble.js';
import { SHEETS, TRACK } from '../src/drum-panda/assembly.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'drum-panda', name: '드럼 치는 판다', mods: 7 };

const REST = TRACK.crank.rest;
const RAMP = 0.6;           // 크랭크가 가장 빠르게 돌 때까지 걸리는 시간 (초)
const HOME_SPEED = 240;     // 막대를 옮기기 전에 크랭크를 처음 자세로 모으는 속도 (°/s)
const PRESS_TIME = 0.7;     // 발바닥을 눌렀다 떼는 시간 (초)
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)

// 크랭크 핀 하나에 두 막대가 걸려 있다. 왼팔 막대를 어깨 앞과 뒤 중 어디에 거느냐로 박자가 바뀐다
const HOOKS = {
  front: { label: '어깨 앞', note: '도는 핀 하나가 막대 두 개를 밀고 당겨요. 막대를 왼팔은 어깨 앞에, 오른팔은 어깨 뒤에 걸어서 번갈아 쳐요. 왼팔도 뒤에 걸면 어떨까요?' },
  rear: { label: '어깨 뒤', note: '두 막대를 모두 어깨 뒤에 걸면 두 팔이 같은 쪽으로 움직여서 북을 함께 쳐요.' },
};

export async function makeAdapter(ctx) {
  const e = await buildDrumPanda(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.95, 0.45, -1], fit: 1.45, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '왼쪽 크랭크 모터', match: /^왼쪽 모터 M1/ },
      { port: 'M2', label: '오른쪽 크랭크 모터 (왼쪽 모터와 반대로 돌게)', match: /^오른쪽 모터 M2/ },
      { port: 'IN1', label: '접촉 센서 (오른발)', match: /^접촉 센서 \(/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '앞 배터리케이스 → CPU 전원', match: /^배터리 앞 \(/ },
      { port: '전원', label: '뒤 배터리케이스 → CPU 전원', match: /^배터리 뒤 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'crank', afterHolder: last('02'), focusPt: new V3(0, TRACK.crank.axisY, 0),
        name: '★ 크랭크 시험: 모터 두 개가 핀 하나를 함께 한 바퀴 돌린다', short: '02 · ★ 크랭크 시험',
      },
      {
        id: 'arms', afterHolder: last('03'), focusPt: new V3(0, TRACK.arm.axisY - 20, -40),
        name: '★ 두 팔 시험: 크랭크를 앞뒤로 조금 돌리면 두 팔이 번갈아 오르내린다', short: '03 · ★ 두 팔 시험',
      },
      {
        id: 'drum', afterHolder: last('05'), focusPt: new V3(0, TRACK.stick.drumTop + 20, -100),
        name: '★ 북 시험: 크랭크가 두 바퀴 도는 동안 두 북채가 번갈아 북을 친다', short: '05 · ★ 북 시험',
      },
      {
        id: 'touch', afterHolder: last('06'), focusPt: new V3(0, ...TRACK.foot.axis),
        name: '★ 접촉 센서 시험: 오른발 발바닥을 누르면 북을 치기 시작한다', short: '06 · ★ 접촉 센서 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setCrank(REST); press(e, 0); }
      testing = id;
      if (id === 'crank') e.setCrank(REST + 360 * ease(phase));
      if (id === 'arms') e.setCrank(REST + 50 * Math.sin(2 * Math.PI * phase));   // 북이 없으니 북채가 북에 닿지 않는 범위만
      if (id === 'drum') e.setCrank(REST + 720 * ease(phase));
      if (id === 'touch') {
        press(e, phase < 0.25 ? Math.sin(4 * Math.PI * phase) : 0);
        e.setCrank(REST + 720 * ease(Math.max(0, (phase - 0.15) / 0.85)));
      }
    },
  });
  // 첫 구도에 올라온 두 팔까지 들어오게 하고, 아래쪽 조작 패널에 발이 가리지 않게 구도를 올린다
  for (const deg of [0, 90, 180, 270]) {
    e.setCrank(deg);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -115, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = drumPandaFn(e);
  return ad;
}

// 발바닥 누르기 0 ~ 1. 실제로 움직이는 거리가 1 mm도 안 되어, 센서가 눌린 동안 발바닥 색으로 알려 준다
function press(e, p) {
  const was = e.getFoot() > 0.5;
  e.setFoot(p);
  if (was !== p > 0.5) setHighlight(e.pivots.foot, p > 0.5);
}

// 기능 조작: 펼침 = 막대 자리 실험 · 발바닥 · 속 보기 · 막대 보기 · 접힘 = 조절바
function drumPandaFn(e) {
  const start = { hook: 'front', open: false, rod: false, speed: 0.8, crank: REST };
  const v = { ...start };
  const live = { speed: start.speed, crank: start.crank };
  let on = false, hook = 'front';                       // hook: 지금 막대가 걸린 자리
  let play = false, deg = REST, spin = 0;               // 북 치기 · 크랭크 각 (°) · 크랭크 속도 (바퀴/초)
  let foot = -1;                                        // 발바닥: -1 = 안 누름, 0부터 지난 시간
  let swap = -1;                                        // 막대 옮기기: -1 = 안 함, 0부터 지난 시간
  let glow = false;

  const toward = (now, want, step) => (Math.abs(want - now) <= step ? want : now + Math.sign(want - now) * step);
  function body() {                                     // 몸통과 머리를 숨겨 속의 크랭크와 막대를 보여 준다
    for (const k of ['04', '07']) e.setHidden(k, v.open || swap >= 0);
  }
  function light() {
    const want = v.rod || swap >= 0;
    if (glow !== want) { glow = want; for (const k of ['rodR', 'rodL']) setHighlight(e.pivots[k], want); }
  }

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'hook', label: '왼팔 막대를 거는 자리', wide: true, options: Object.entries(HOOKS).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'foot', label: '오른발 누르기 (시작 · 멈춤)', hot: true }] },
        { type: 'toggles', items: [{ id: 'open', label: '몸속 보기' }, { id: 'rod', label: '막대 보기' }] },
        { type: 'note', text: HOOKS[v.hook].note },
        { type: 'bar', id: 'speed', label: '빠르기', col: 'ca', min: 0.3, max: 2, step: 0.1, fmt: (x) => `1초 ${x.toFixed(1)}바퀴` },
        { type: 'bar', id: 'crank', label: '크랭크', col: 'cb', min: 0, max: 360, step: 5, fmt: (x) => `${Math.round(x)}°` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'speed') { v.speed = live.speed = x; return; }
      if (id === 'crank') {                             // 손으로 크랭크를 돌려 본다
        play = false; spin = 0;
        deg = v.crank = live.crank = x;
        if (swap < 0 && hook === v.hook) e.setCrank(deg);
        return;
      }
      if (id === 'open') { v.open = !!x; body(); return; }
      if (id === 'rod') { v.rod = !!x; light(); return; }
      if (id === 'foot') { if (foot < 0) foot = 0; return; }
      if (id === 'hook') { v.hook = x; play = true; }   // 멈추고 막대를 옮긴 다음 북을 친다
      return 'rebuild';
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }

      if (foot >= 0) {
        const before = foot < PRESS_TIME / 2;
        foot += dt;
        if (before && foot >= PRESS_TIME / 2) play = !play;   // 센서가 눌리면 시작하고, 다시 눌리면 멈춘다
        press(e, foot < PRESS_TIME ? Math.sin(Math.PI * foot / PRESS_TIME) : 0);
        if (foot >= PRESS_TIME) foot = -1;
        moved = true;
      }

      // 크랭크. 막대를 옮길 때는 멈춘 다음 처음 자세로 모은다
      const change = hook !== v.hook || swap >= 0;
      const want = play && !change ? v.speed : 0;
      if (spin !== want) spin = toward(spin, want, 2 * dt / RAMP);
      if (spin > 0) {
        deg = (deg + spin * 360 * dt) % 360;
        moved = true;
      } else if (change && deg % 360 !== REST) {
        deg = Math.min(360, deg + HOME_SPEED * dt) % 360;
        moved = true;
      } else if (change) {
        if (swap < 0) { swap = 0; body(); light(); }
        swap += dt;
        if (swap > 0.9 && hook !== v.hook) { hook = v.hook; e.setExperiment(hook === 'rear'); }
        if (swap > 2) { swap = -1; body(); light(); }
        moved = true;
      }
      if (moved) {
        e.setCrank(deg);
        v.crank = live.crank = deg;
      }
      return moved;
    },
    live,
    stats: () => [
      ['크랭크', `1초 ${spin.toFixed(1)}바퀴`],
      ['두 팔', `왼 ${e.getArms().L.toFixed(0)}° · 오른 ${e.getArms().R.toFixed(0)}°`],
    ],
    busy: () => play || foot >= 0 || swap >= 0 || hook !== v.hook || spin > 0,
    exit() {
      Object.assign(v, start);
      Object.assign(live, { speed: start.speed, crank: start.crank });
      play = on = false;
      hook = 'front';
      deg = REST;
      spin = 0;
      foot = swap = -1;
      body();
      light();
      press(e, 0);
      e.reset();
    },
  };
}
