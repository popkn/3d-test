import { buildCarousel, EXPLODE } from '../src/carousel/assemble.js';
import { SHEETS, TRACK } from '../src/carousel/assembly.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'carousel', name: '회전목마', mods: 7 };

const C = TRACK.carousel;
const HORSES = [1, 2, 3, 4];
const RAMP = 1.5;           // 가장 빠르게 돌 때까지 걸리는 시간 (초)
const TEST_RATE = 0.25;     // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)

// 말마다 달린 흰 바퀴가 가운데 판 위를 굴러간다. 판이 기울어져 있어야 말이 오르내린다
const PLATES = {
  tilt: { label: '기울이기 (8°)', note: '말마다 달린 흰 바퀴가 기울어진 판 위를 굴러가요. 그래서 말이 높은 쪽에서 올라가고 낮은 쪽에서 내려와요. 평평하면 어떨까요?' },
  flat: { label: '평평하게 (0°)', note: '판에 높은 쪽과 낮은 쪽이 없으니 말이 돌기만 하고 오르내리지 않아요.' },
};

export async function makeAdapter(ctx) {
  const e = await buildCarousel(loadPart, ctx.onProgress, { merge: true });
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
      { port: 'M1', label: '아래 모터 (양축)', match: /^아래 모터 M1/ },
      { port: 'M1', label: '위 모터 (아래 모터와 같은 쪽으로 돌게)', match: /^위 모터 M1/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '왼쪽 배터리케이스 → CPU 전원', match: /^배터리 왼 \(/ },
      { port: '전원', label: '오른쪽 배터리케이스 → CPU 전원', match: /^배터리 오른 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'turn', afterHolder: last('04'), focusPt: new V3(0, C.pivotY, 0),
        name: '★ 돌리기 시험: 모터 두 개가 한 축을 돌리고, 흰 바퀴 4개가 기울어진 판 위를 굴러간다', short: '04 · ★ 돌리기 시험',
      },
      {
        id: 'horses', afterHolder: last('05'), focusPt: new V3(0, C.pivotY, 0),
        name: '★ 말 시험: 한 바퀴 도는 동안 말 4마리가 번갈아 오르내린다', short: '05 · ★ 말 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) e.setTurn(0);
      testing = id;
      if (id) e.setTurn(360 * ease(phase));             // 한 바퀴 돌아 제자리로
    },
  });
  // 첫 구도에 도는 말까지 들어오게 하고, 아래쪽 조작 패널에 받침이 가리지 않게 구도를 올린다
  for (const deg of [0, 45]) {
    e.setTurn(deg);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -115, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = carouselFn(e);
  return ad;
}

// 기능 조작: 펼침 = 판 기울기 실험 · 돌리기 · 지붕 열기 · 판 보기 · 1번 말 · 접힘 = 조절바
function carouselFn(e) {
  const start = { plate: 'tilt', open: false, cam: false, one: false, speed: 25, rise: e.getRises()[0] };
  const v = { ...start };
  const live = { speed: start.speed, rise: start.rise };
  let on = false, plate = 'tilt';                       // plate: 지금 판의 기울기
  let play = false, deg = 0, spin = 0;                  // 돌리기 · 돈 각도 (°) · 빠르기 (바퀴/분)
  let swap = -1;                                        // 판 옮기기: -1 = 안 함, 0부터 지난 시간
  const lit = new Map();                                // 파랗게 밝힌 묶음

  const toward = (now, want, step) => (Math.abs(want - now) <= step ? want : now + Math.sign(want - now) * step);
  const light = (k, want) => { if (!!lit.get(k) !== want) { lit.set(k, want); setHighlight(e.pivots[k], want); } };
  function show() {
    for (const k of ['06', '07']) e.setHidden(k, v.open || swap >= 0);   // 지붕을 숨겨 속을 보여 준다
    light('plate', v.cam || swap >= 0);
    for (const n of HORSES) light(`roll${n}`, v.cam);
    light('horse1', v.one);
  }

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'plate', label: '가운데 판의 기울기', wide: true, options: Object.entries(PLATES).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'play', label: '돌리기 · 멈추기', hot: true }] },
        { type: 'toggles', items: [{ id: 'open', label: '지붕 열기' }, { id: 'cam', label: '판 보기' }, { id: 'one', label: '1번 말' }] },
        { type: 'note', text: PLATES[v.plate].note },
        { type: 'bar', id: 'speed', label: '빠르기', col: 'ca', min: 5, max: C.rpmMax, step: 1, fmt: (x) => `1분 ${Math.round(x)}바퀴` },
        { type: 'bar', id: 'rise', label: '1번 말 높이', col: 'cb', min: -12, max: 12, step: 0.5, fmt: (x) => `${x > 0.5 ? '+' : ''}${Math.round(x) || 0} mm` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'speed') { v.speed = live.speed = x; return; }
      if (id === 'rise') return;                        // 읽기만 하는 값
      if (id === 'play') { play = !play; return; }
      if (id === 'plate') { v.plate = x; play = true; return 'rebuild'; }   // 멈추고 판을 옮긴 다음 돌린다
      v[id] = !!x;
      show();
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      const change = plate !== v.plate || swap >= 0;
      const want = play && !change ? v.speed : 0;
      if (spin !== want) spin = toward(spin, want, C.rpmMax * dt / RAMP);
      if (spin > 0) {
        deg += spin * 6 * dt;
        moved = true;
      } else if (change) {
        if (swap < 0) { swap = 0; show(); }
        swap += dt;
        if (swap > 0.9 && plate !== v.plate) { plate = v.plate; e.setExperiment(plate === 'flat'); }
        if (swap > 1.8) { swap = -1; show(); }
        moved = true;
      }
      if (moved) {
        e.setTurn(deg);
        v.rise = live.rise = e.getRises()[0];
      }
      return moved;
    },
    live,
    stats: () => [
      ['빠르기', `1분 ${Math.round(spin)}바퀴`],
      ['말 높이', e.getRises().map((x) => Math.round(x)).join(' · ')],
    ],
    busy: () => play || swap >= 0 || plate !== v.plate || spin > 0,
    exit() {
      Object.assign(v, start);
      Object.assign(live, { speed: start.speed, rise: start.rise });
      play = on = false;
      plate = 'tilt';
      deg = spin = 0;
      swap = -1;
      show();
      e.reset();
    },
  };
}
