import { buildLighthouse } from '../src/lighthouse/assemble.js';
import { SHEETS, TRACK } from '../src/lighthouse/assembly.js';
import { createSpinner } from '../src/assembly/spinner.js';
import { detailAdapter, ease, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'lighthouse', name: '빛이 도는 등대', mods: 5 };

const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const PCT = 15;             // 처음 빠르기 (%)
const COLORS = {
  white: ['하양', 0xfff6df],
  yellow: ['노랑', 0xffc21a],
  red: ['빨강', 0xff2a1a],
  green: ['초록', 0x1fe05a],
  blue: ['파랑', 0x2a6bff],
};

export async function makeAdapter(ctx) {
  const e = await buildLighthouse(loadPart, ctx.onProgress, { merge: true });
  const led = e.handles['rgb-led-bright'][0];
  // 불빛: 전구 색과 둘레를 비추는 빛. null = 끔
  const shine = (c) => {
    led.shellMat.emissive.set(c ?? 0);
    led.shellMat.emissiveIntensity = c === null ? 0 : 1.5;
    led.light.color.set(c ?? 0xffffff);
    led.light.distance = 130;
    led.light.intensity = c === null ? 0 : 5000;
  };
  e.reset(); shine(null);
  const keys = Object.keys(SHEETS).sort().filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.6, 0.35, -1], fit: 1.3, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '빛 가리개 모터', match: /^빛 가리개 모터 M1/ },
      { port: 'OUT 1', label: '등대 불빛 (RGB LED)', match: /^등대 불빛/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '배터리케이스 → CPU 전원', match: /^건전지 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'shade', afterHolder: last('04'), focusPt: new V3(...TRACK.rotors.shade),
        name: '★ 가리개 시험: 모터가 부채 두 장을 돌린다', short: '04 · ★ 가리개 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) e.setRotor('shade', 0);
      testing = id;
      if (id) e.setRotor('shade', 360 * ease(phase));
    },
  });
  ad.full.expandByPoint(new V3(0, -60, 0));
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = lightFn(e, shine);
  return ad;
}

// 기능 조작: 불 켜기 · 돌리기 · 세 번 깜빡이기 · 불빛 색 · 빠르기
// 불은 계속 켜져 있다. 부채 두 장이 불 앞을 지나갈 때마다 앞에서는 한 번 깜빡여 보인다
function lightFn(e, shine) {
  const start = { lamp: true, spin: true, color: 'yellow', pct: PCT };
  const v = { ...start };
  const live = { pct: PCT };
  const rot = createSpinner();
  let dirty = true;
  return {
    title: '',
    items: [
      { type: 'toggles', items: [{ id: 'lamp', label: '불 켜기' }, { id: 'spin', label: '계속 돌리기' }] },
      { type: 'seg', id: 'color', label: '불빛 색', wide: true, options: Object.entries(COLORS).map(([id, [nm]]) => [id, nm]) },
      { type: 'actions', items: [{ id: 'blink', label: '세 번 깜빡이기', hot: true }] },
      { type: 'bar', id: 'pct', label: '도는 빠르기', col: 'ca', min: 5, max: 50, step: 5, fmt: (x) => `${Math.round(x)}%` },
    ],
    v,
    live,
    set(id, x) {
      dirty = true;
      if (id === 'pct') { v.pct = live.pct = x; return; }
      if (id === 'blink') {                             // 부채가 둘이라 한 바퀴 반이면 세 번. 부채가 앞을 막은 데서 시작해 막은 데서 끝난다
        v.lamp = true; v.spin = false;
        const off = ((rot.deg % 180) + 180) % 180;
        rot.go(540 + (180 - off) % 180, 25);
        return 'rebuild';
      }
      v[id] = x;
      if (id === 'color') v.lamp = true;
      if (id === 'spin') rot.halt();
      return 'rebuild';
    },
    update(dt) {
      const moved = rot.step(dt, v.spin ? v.pct : 0) || dirty;
      if (dirty) { shine(v.lamp ? COLORS[v.color][1] : null); dirty = false; }
      if (moved) e.setRotor('shade', rot.deg % 360);
      return moved;
    },
    stats: () => [['깜빡임', `1초에 ${Math.abs(rot.speed * 2).toFixed(1)}번`]],
    busy: () => rot.busy,
    exit() {
      Object.assign(v, start);
      live.pct = v.pct;
      rot.reset();
      dirty = true;
      shine(null);
      e.reset();
    },
  };
}
