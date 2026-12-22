import { buildWaveBoat, EXPLODE } from '../src/wave-boat/assemble.js';
import { SHEETS, TRACK } from '../src/wave-boat/assembly.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'wave-boat', name: '파도 타는 배', mods: 7 };

const REST = TRACK.boat.rest;
const RAMP = 1;             // 1분에 60바퀴가 될 때까지 걸리는 시간 (초)
const ALIGN_SPEED = 90;     // 박자를 맞출 때 오른쪽 크랭크만 돌리는 빠르기 (°/s)
const DRIFT = 1.1;          // '따로'에서 오른쪽 모터가 이만큼 빠르다고 본다
const TEST_RATE = 0.25;     // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)

// 두 크랭크의 박자 차이 (°, 오른쪽 - 왼쪽). null = 맞추지 않음
const BEATS = {
  same: { label: '같은 박자', diff: 0, note: '두 크랭크가 같은 쪽을 보면 배가 나란히 오르내려요. 각도 센서가 없어서, 실제로는 M2 모터만 잠깐 돌려 눈으로 맞춰요.' },
  opposite: { label: '반대 박자', diff: 180, note: '두 크랭크가 반대쪽을 보면 배가 거의 제자리에서 앞뒤로 기울어요. 뱃머리 쪽 M2 모터만 반 바퀴 더 돌려 눈으로 맞춰요.' },
  free: { label: '따로', diff: null, note: '뱃머리 쪽 M2 모터가 10% 빨라서 박자가 조금씩 어긋나요. 오르내리던 배가 점점 기울다가 다시 나란해져요.' },
};

export async function makeAdapter(ctx) {
  const e = await buildWaveBoat(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.45, 0.35, -1], fit: 1.45, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '왼쪽 (배 꼬리 쪽) 크랭크 모터', match: /^왼 모터 M1/ },
      { port: 'M2', label: '오른쪽 (뱃머리 쪽) 크랭크 모터', match: /^오른 모터 M2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '왼쪽 배터리케이스 → CPU 전원', match: /^배터리 왼 \(/ },
      { port: '전원', label: '오른쪽 배터리케이스 → CPU 전원', match: /^배터리 오른 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'cranks', afterHolder: last('02'), focusPt: new V3(0, TRACK.boat.axes[0][1], 0),
        name: '★ 크랭크 시험: 모터 두 개가 크랭크를 하나씩 돌린다', short: '02 · ★ 크랭크 시험',
      },
      {
        id: 'boat', afterHolder: last('04'), focusPt: new V3(0, TRACK.boat.mid, 0),
        name: '★ 배 시험: 두 크랭크가 같은 박자로 돌면 배가 나란히 오르내린다', short: '04 · ★ 배 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) e.setCranks(REST, REST);
      testing = id;
      const a = REST + 360 * ease(phase);
      if (id) e.setCranks(a, a);
    },
  });
  // 첫 구도에 앞뒤로 기운 배까지 들어오게 하고, 아래쪽 조작 패널에 받침이 가리지 않게 구도를 올린다
  for (const a of [0, 90, 180, 270]) {
    e.setCranks(a, a + 180);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -150, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = boatFn(e);
  return ad;
}

// 기능 조작: 펼침 = 박자 고르기 · 파도 타기 · 크랭크 보기 · 접힘 = 조절바
function boatFn(e) {
  const start = { beat: 'same', show: false, speed: 35, diff: 0, height: 0, tilt: 0 };
  const v = { ...start };
  const live = { speed: start.speed, diff: 0, height: 0, tilt: 0 };
  const ang = [REST, REST];                             // 왼쪽 · 오른쪽 크랭크 각도 (°)
  let on = false, play = false, spin = 0;               // spin: 지금 빠르기 (바퀴/분)
  let aligned = true;                                   // 고른 박자로 맞춰졌는지
  const lit = new Map();

  const wrap = (x) => ((x % 360) + 360) % 360;
  const toward = (now, want, step) => (Math.abs(want - now) <= step ? want : now + Math.sign(want - now) * step);
  const light = (k, x) => { if (!!lit.get(k) !== x) { lit.set(k, x); setHighlight(e.pivots[k], x); } };
  function show() {
    e.setHidden('07', v.show);                          // 앞 방파제를 숨겨 크랭크를 보여 준다
    for (const k of ['crankL', 'crankR', 'rodL', 'rodR']) light(k, v.show || (!aligned && k === 'crankR'));
  }
  function place() {
    const p = e.setCranks(ang[0], ang[1]);
    v.height = live.height = p.height;
    v.tilt = live.tilt = p.tilt;
    v.diff = live.diff = wrap(ang[1] - ang[0]);
  }
  const signed = (x) => { const n = Math.round(x); return n > 0 ? `+${n}` : `${n || 0}`; };

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'beat', label: '두 크랭크의 박자', wide: true, options: Object.entries(BEATS).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'play', label: '파도 타기 · 멈추기', hot: true }] },
        { type: 'toggles', items: [{ id: 'show', label: '크랭크 보기' }] },
        { type: 'note', text: BEATS[v.beat].note },
        { type: 'bar', id: 'speed', label: '빠르기', col: 'ca', min: 10, max: 60, step: 5, fmt: (x) => `1분 ${Math.round(x)}바퀴` },
        { type: 'bar', id: 'diff', label: '박자 차이', col: 'cb', min: 0, max: 360, step: 5, fmt: (x) => `${Math.round(x) % 360}°` },
        { type: 'bar', id: 'height', label: '배 높이', col: 'ca', min: -20, max: 20, step: 1, fmt: (x) => `${signed(x)} mm` },
        { type: 'bar', id: 'tilt', label: '뱃머리', col: 'cb', min: -21, max: 21, step: 1, fmt: (x) => (Math.round(x) ? `${x > 0 ? '위로' : '아래로'} ${Math.abs(Math.round(x))}°` : '나란히') },
      ];
    },
    v,
    set(id, x) {
      if (id === 'speed') { v.speed = live.speed = x; return; }
      if (id === 'diff' || id === 'height' || id === 'tilt') return;   // 보여 주기만 한다
      if (id === 'play') { play = !play; return; }
      if (id === 'beat') { v.beat = x; aligned = BEATS[x].diff === null; play = true; show(); return 'rebuild'; }   // 멈추고 박자를 맞춘 다음 돈다
      v.show = !!x;
      show();
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      const want = play && aligned ? v.speed : 0;
      if (spin !== want) spin = toward(spin, want, 60 * dt / RAMP);
      if (spin > 0) {
        const s = spin * 6 * dt;
        ang[0] = wrap(ang[0] + s);
        ang[1] = wrap(ang[1] + s * (v.beat === 'free' ? DRIFT : 1));
        moved = true;
      } else if (!aligned) {                            // 왼쪽은 멈춰 두고 오른쪽만 돌려 박자를 맞춘다
        const left = wrap(BEATS[v.beat].diff - (ang[1] - ang[0]));
        if (left < 0.001 || left > 359.999) { aligned = true; show(); }
        else ang[1] = wrap(ang[1] + Math.min(left, Math.min(ALIGN_SPEED, left * 6 + 6) * dt));
        moved = true;
      }
      if (moved) place();
      return moved;
    },
    live,
    stats: () => [
      ['박자 차이', `${Math.round(live.diff)}°`],
      ['배', `${live.height.toFixed(1)} mm, ${live.tilt.toFixed(1)}°`],
      ['빠르기', `1분 ${Math.round(spin)}바퀴`],
    ],
    busy: () => play || !aligned || spin > 0,
    exit() {
      Object.assign(v, start);
      Object.assign(live, { speed: start.speed, diff: 0, height: 0, tilt: 0 });
      ang[0] = ang[1] = REST;
      play = on = false;
      aligned = true;
      spin = 0;
      show();
      e.reset();
    },
  };
}
