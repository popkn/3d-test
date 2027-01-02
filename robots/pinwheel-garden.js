import { buildPinwheelGarden } from '../src/pinwheel-garden/assemble.js';
import { SHEETS, TRACK } from '../src/pinwheel-garden/assembly.js';
import { detailAdapter, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'pinwheel-garden', name: '바람개비 꽃밭', mods: 4 };

const TEST_RATE = 0.25;             // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
// 꽃: 단추 · 도는 쪽(+ = 앞에서 보아 왼쪽으로) · 박수를 듣고 몇 초 뒤에 도는지
const FLOWERS = [{ id: 'c', dir: -1, wait: 0 }, { id: 'l', dir: 1, wait: 0.5 }, { id: 'r', dir: -1, wait: 1 }];
const SHOW = 5;                     // 박수를 친 뒤 모두 멈추기 시작할 때까지 (초)
const UP = 300, DOWN = 130;         // 빨라지고 느려지는 정도 (°/초²). 멈출 때는 천천히
const RPM = 60;                     // 처음 빠르기 (분에 몇 바퀴). DC 모터는 130까지

export async function makeAdapter(ctx) {
  const e = await buildPinwheelGarden(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).sort().filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  const at = (k) => new V3(...TRACK.pivots[k].pos);
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.5, 0.24, -1], fit: 1.42, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '가운데 꽃 모터', match: /^가운데 꽃 모터 M1/ },
      { port: 'M2', label: '왼쪽 꽃 모터', match: /^왼쪽 꽃 모터 M2/ },
      { port: 'M3', label: '오른쪽 꽃 모터', match: /^오른쪽 꽃 모터 M3/ },
      { port: 'IN1', label: '소리 센서', match: /^소리 센서 IN1/ },
      { port: '전원', label: '배터리케이스 → CPU 전원', match: /^건전지 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      { id: 'center', afterHolder: last('03'), focusPt: at('flowerC'), name: '★ 가운데 꽃 시험: 꽃이 줄기에 닿지 않고 한 바퀴 돈다', short: '03 · ★ 가운데 꽃 시험' },
      { id: 'sides', afterHolder: last('04'), focusPt: at('flowerC'), name: '★ 꽃 셋 시험: 왼쪽 꽃은 왼쪽으로, 오른쪽 꽃은 오른쪽으로 돈다', short: '04 · ★ 꽃 셋 시험' },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) e.setFlowers(0, 0, 0);
      testing = id;
      if (!id) return;
      const a = 360 * phase * phase * (3 - 2 * phase);
      e.setFlowers(...FLOWERS.map((f) => (id === 'sides' || f.id === 'c' ? f.dir * a : 0)));
    },
  });
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = gardenFn(e);
  return ad;
}

// 기능 조작: 박수 치기(소리 센서) · 꽃마다 돌리기 · 빠르기
function gardenFn(e) {
  const start = { c: false, l: false, r: false, rpm: RPM };
  const v = { ...start };
  const ang = [0, 0, 0], spd = [0, 0, 0];               // 꽃마다 돈 각(°)과 빠르기(°/초)
  let clap = -1, on = false;                            // clap: 박수를 듣고 지난 시간 (초). -1 = 듣지 않음
  const wanted = (f) => v[f.id] || (clap >= f.wait && clap < SHOW);
  return {
    title: '',
    items: [
      { type: 'actions', items: [{ id: 'clap', label: '박수 치기', hot: true }] },
      { type: 'toggles', items: [{ id: 'l', label: '왼쪽' }, { id: 'c', label: '가운데' }, { id: 'r', label: '오른쪽' }] },
      { type: 'bar', id: 'rpm', label: '빠르기', min: 20, max: 130, step: 10, fmt: (x) => `1분에 ${Math.round(x)}바퀴` },
    ],
    v,
    live: {},
    set(id, x) {
      if (id === 'rpm') v.rpm = x;
      else if (id === 'clap') { clap = 0; v.c = v.l = v.r = false; }
      else v[id] = !!x;
    },
    update(dt) {
      const first = !on;
      on = true;
      let moving = false;
      if (clap >= 0) { clap += dt; moving = true; if (clap >= SHOW) clap = -1; }
      FLOWERS.forEach((f, i) => {
        const goal = wanted(f) ? v.rpm * 6 : 0, d = goal - spd[i];
        spd[i] += Math.sign(d) * Math.min(Math.abs(d), (d > 0 ? UP : DOWN) * dt);
        if (!spd[i]) return;
        ang[i] = (ang[i] + f.dir * spd[i] * dt) % 360;
        moving = true;
      });
      if (moving) e.setFlowers(...ang);
      return first || moving;
    },
    stats: () => ['가운데 꽃', '왼쪽 꽃', '오른쪽 꽃'].map((n, i) => [n, `1분에 ${Math.round(spd[i] / 6)}바퀴`]),
    busy: () => clap >= 0 || spd.some((s) => s > 0),
    exit() {
      Object.assign(v, start);
      ang.fill(0); spd.fill(0);
      clap = -1; on = false;
      e.reset();
    },
  };
}
