import { buildSnowflake } from '../src/snowflake/assemble.js';
import { SHEETS, TRACK } from '../src/snowflake/assembly.js';
import { createSpinner } from '../src/assembly/spinner.js';
import { detailAdapter, ease, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'snowflake', name: '반대로 도는 눈꽃', mods: 5 };

const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const PCT = 15;             // 처음 빠르기 (%)
const SIX = 60;             // 눈꽃은 60°를 돌 때마다 같은 모양

export async function makeAdapter(ctx) {
  const e = await buildSnowflake(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).sort().filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.4, 0.2, -1], fit: 1.3, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '앞 눈꽃 모터', match: /^앞 눈꽃 모터 M1/ },
      { port: 'M2', label: '뒤 눈꽃 모터', match: /^뒤 눈꽃 모터 M2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '배터리케이스 → CPU 전원', match: /^건전지 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      { id: 'front', afterHolder: last('04'), focusPt: new V3(...TRACK.rotors.front), name: '★ 앞 눈꽃 시험: 모터 M1이 앞 눈꽃을 돌린다', short: '04 · ★ 앞 눈꽃 시험' },
      { id: 'both', afterHolder: last('05'), focusPt: new V3(0, TRACK.axisY, 0), name: '★ 눈꽃 시험: 앞뒤 눈꽃이 서로 반대로 돈다', short: '05 · ★ 눈꽃 시험' },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setRotor('front', 0); e.setRotor('rear', 0); }
      testing = id;
      if (!id) return;
      e.setRotor('front', 360 * ease(phase));
      if (id === 'both') e.setRotor('rear', -360 * ease(phase));
    },
  });
  ad.full.expandByPoint(new V3(0, -70, 0));
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = flakeFn(e);
  return ad;
}

// 기능 조작: 계속 돌리기 · 서로 반대로 / 같은 쪽으로 · 한 칸(60°) 돌리기 · 빠르기
function flakeFn(e) {
  const start = { spin: true, way: 'cross', pct: PCT };
  const v = { ...start };
  const live = { pct: PCT };
  const front = createSpinner(), rear = createSpinner();
  const sign = () => (v.way === 'cross' ? -1 : 1);
  let on = false;
  const next = (r, s) => {                              // 가는 쪽의 다음 60° 자리까지. 이미 그 자리면 한 칸을 더 간다
    const left = SIX - (((r.deg * s) % SIX) + SIX) % SIX;
    return s * (left < 0.5 ? left + SIX : left);
  };
  return {
    title: '',
    items: [
      { type: 'toggles', items: [{ id: 'spin', label: '계속 돌리기' }] },
      { type: 'seg', id: 'way', label: '도는 쪽', wide: true, options: [['cross', '서로 반대로'], ['same', '같은 쪽으로']] },
      { type: 'actions', items: [{ id: 'six', label: '한 칸 돌리기 (60°)', hot: true }] },
      { type: 'bar', id: 'pct', label: '빠르기', col: 'ca', min: 5, max: 50, step: 5, fmt: (x) => `${Math.round(x)}%` },
    ],
    v,
    live,
    set(id, x) {
      if (id === 'pct') { v.pct = live.pct = x; return; }
      if (id === 'six') {
        if (front.busy || rear.busy) return;
        v.spin = false;
        front.go(next(front, 1), 20);
        rear.go(next(rear, sign()), 20);
        return 'rebuild';
      }
      v[id] = x;
      if (id === 'way') v.spin = true;
      front.halt(); rear.halt();
      return 'rebuild';
    },
    update(dt) {
      const pct = v.spin ? v.pct : 0;
      const a = front.step(dt, pct), b = rear.step(dt, pct * sign());
      if (!a && !b && on) return false;
      on = true;
      e.setRotor('front', front.deg % 360);
      e.setRotor('rear', rear.deg % 360);
      return true;
    },
    stats: () => [['앞 눈꽃', `1초에 ${Math.abs(front.speed).toFixed(2)}바퀴`], ['뒤 눈꽃', `1초에 ${Math.abs(rear.speed).toFixed(2)}바퀴`]],
    busy: () => front.busy || rear.busy,
    exit() {
      Object.assign(v, start);
      live.pct = v.pct;
      front.reset(); rear.reset();
      on = false;
      e.reset();
    },
  };
}
