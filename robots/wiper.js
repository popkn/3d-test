import { buildWiper, EXPLODE } from '../src/wiper/assemble.js';
import { SHEETS, TRACK } from '../src/wiper/assembly.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'wiper', name: '와이퍼 로봇', mods: 7 };

const REST = TRACK.crank.rest;
const RPM_MAX = 60;         // 조절바의 끝 (바퀴/분)
const RAMP = 1;             // 가장 빠르게 돌 때까지 걸리는 시간 (초)
const HOME_SPEED = 240;     // 핀을 옮기기 전에 크랭크를 처음 자세로 모으는 속도 (°/s)
const TEST_RATE = 0.25;     // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)

// 크랭크 길이 = 축에서 핀까지. 길이를 바꾸면 두 팔이 흔들리는 각도와 닦는 넓이가 바뀐다
const [WIDE, NARROW] = [TRACK.sweep.base, TRACK.sweep.exp].map(([a, b]) => Math.round(b - a));
const [WIDE_CM2, NARROW_CM2] = TRACK.sweep.areaCm2.map(Math.round);
const CRANKS = {
  long: { label: '20 mm', note: `도는 핀이 막대를 밀고 당겨 두 팔을 ${WIDE}°씩 나란히 흔들어요. 한 팔이 ${WIDE_CM2} cm²를 닦아요. 길이를 반으로 줄이면 넓이도 반이 될까요?` },
  short: { label: '10 mm', note: `두 팔이 ${NARROW}°만 흔들려 한 팔이 ${NARROW_CM2} cm²를 닦아요. 반보다 조금 작은 까닭은 막대 끝이 둥근 길로 움직이기 때문이에요.` },
};

export async function makeAdapter(ctx) {
  const e = await buildWiper(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.45, 0.4, -1], fit: 1.45, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '앞 크랭크 모터', match: /^앞 모터 M1/ },
      { port: 'M2', label: '뒤 크랭크 모터 (앞 모터와 반대로 돌게)', match: /^뒤 모터 M2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '안쪽 배터리케이스 → CPU 전원', match: /^배터리 안 \(/ },
      { port: '전원', label: '바깥쪽 배터리케이스 → CPU 전원', match: /^배터리 바깥 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'crank', afterHolder: last('02'), focusPt: new V3(...TRACK.crank.axis, 0),
        name: '★ 크랭크 시험: 마주 보는 모터 두 개가 핀 하나를 함께 한 바퀴 돌린다', short: '02 · ★ 크랭크 시험',
      },
      {
        id: 'arms', afterHolder: last('03'), focusPt: new V3(0, TRACK.wiper.pivots[0][1] + 40, 0),
        name: '★ 와이퍼 시험: 크랭크가 한 바퀴 돌면 두 팔이 나란히 한 번 왕복한다', short: '03 · ★ 와이퍼 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) e.setCrank(REST);
      testing = id;
      if (id) e.setCrank(REST + 360 * ease(phase));
    },
  });
  // 아래쪽 조작 패널에 범퍼가 가리지 않게 구도를 올린다
  ad.full.union(partBounds(e.root));
  ad.full.expandByPoint(new V3(0, -150, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = wiperFn(e);
  return ad;
}

// 기능 조작: 펼침 = 크랭크 길이 실험 · 닦기 · 보닛 열기 · 막대 보기 · 접힘 = 조절바
function wiperFn(e) {
  const start = { size: 'long', open: false, rod: false, speed: 40, crank: 0 };
  const v = { ...start };
  const live = { speed: start.speed, crank: start.crank };
  let on = false, size = 'long';                        // size: 지금 핀이 꽂힌 자리
  let play = false, deg = 0, spin = 0;                  // 닦기 · 처음 자세에서 돈 각 (°) · 빠르기 (바퀴/분)
  let swap = -1;                                        // 핀 옮기기: -1 = 안 함, 0부터 지난 시간
  const lit = new Map();

  const toward = (now, want, step) => (Math.abs(want - now) <= step ? want : now + Math.sign(want - now) * step);
  const light = (k, want) => { if (!!lit.get(k) !== want) { lit.set(k, want); setHighlight(e.pivots[k], want); } };
  function show() {
    e.setHidden('04', v.open || swap >= 0);             // 보닛을 숨겨 속의 크랭크를 보여 준다
    for (const k of ['rod', 'link']) light(k, v.rod);
    light('pin', swap >= 0);
  }

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'size', label: '크랭크 길이 (축에서 핀까지)', wide: true, options: Object.entries(CRANKS).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'play', label: '유리 닦기 · 멈추기', hot: true }] },
        { type: 'toggles', items: [{ id: 'open', label: '보닛 열기' }, { id: 'rod', label: '막대 보기' }] },
        { type: 'note', text: CRANKS[v.size].note },
        { type: 'bar', id: 'speed', label: '빠르기', col: 'ca', min: 10, max: RPM_MAX, step: 5, fmt: (x) => `1분 ${Math.round(x)}바퀴` },
        { type: 'bar', id: 'crank', label: '크랭크', col: 'cb', min: 0, max: 360, step: 5, fmt: (x) => `${Math.round(x)}°` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'speed') { v.speed = live.speed = x; return; }
      if (id === 'crank') {                             // 손으로 크랭크를 돌려 본다
        play = false; spin = 0;
        deg = v.crank = live.crank = x;
        if (swap < 0 && size === v.size) e.setCrank(REST + deg);
        return;
      }
      if (id === 'play') { play = !play; return; }
      if (id === 'size') { v.size = x; play = true; return 'rebuild'; }   // 멈추고 핀을 옮긴 다음 닦는다
      v[id] = !!x;
      show();
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      // 핀을 옮길 때는 멈춘 다음 처음 자세(핀이 위)로 모은다
      const change = size !== v.size || swap >= 0;
      const want = play && !change ? v.speed : 0;
      if (spin !== want) spin = toward(spin, want, RPM_MAX * dt / RAMP);
      if (spin > 0) {
        deg = (deg + spin * 6 * dt) % 360;
        moved = true;
      } else if (change && deg % 360 !== 0) {
        deg = Math.min(360, deg + HOME_SPEED * dt) % 360;
        moved = true;
      } else if (change) {
        if (swap < 0) { swap = 0; show(); }
        swap += dt;
        if (swap > 0.9 && size !== v.size) { size = v.size; e.setExperiment(size === 'short'); }
        if (swap > 2) { swap = -1; show(); }
        moved = true;
      }
      if (moved) {
        e.setCrank(REST + deg);
        v.crank = live.crank = deg;
      }
      return moved;
    },
    live,
    stats: () => [
      ['크랭크', `1분 ${Math.round(spin)}바퀴`],
      ['두 팔', `${Math.round(e.getArm())}°`],
    ],
    busy: () => play || swap >= 0 || size !== v.size || spin > 0,
    exit() {
      Object.assign(v, start);
      Object.assign(live, { speed: start.speed, crank: start.crank });
      play = on = false;
      size = 'long';
      deg = spin = 0;
      swap = -1;
      show();
      e.reset();
    },
  };
}
