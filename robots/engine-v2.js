import { buildEngineV2 } from '../src/engine-v2/assemble.js';
import { SHEETS } from '../src/engine-v2/assembly.js';
import { detailAdapter, ease, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'engine-v2', name: '4기통 밸브 엔진', mods: 11 };

const TEST_RATE = 0.15;     // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const TOP = 130;            // DC 모터가 가장 빠를 때 (1분에 도는 수)
const T_START = 1;          // 시동을 걸면 제 속도가 되기까지, 끄면 멈추기까지 (초)
const SLOW = 0.25;          // 천천히 보기
const FLASH = 0.7;          // 한 기통의 반 바퀴 가운데 점화등이 켜져 있는 만큼

// 바닥에서부터 쌓는 조립 순서: 피스톤의 팔이 달릴 기둥을 먼저 세운다
const BUILD = ['01', '02', '03', '04', '07', '05', '06', '08', '09', '10', '11'];
// 분해 보기에서 묶음을 밀어내는 방향 (mm). 높이 쌓인 묶음일수록 위로, 사슬과 바람개비는 앞으로
const APART = {
  '01': [0, -40, 0], '02': [0, -90, 0], '03': [0, 0, 0], '04': [-90, 10, 0], '05': [-120, 60, 0], '06': [110, 50, 0],
  '07': [0, 110, 0], '08': [0, 40, -90], '09': [90, 190, 0], '10': [-90, 190, 0], '11': [0, 0, -190],
};
// 피스톤 막대는 두 서포트 사이에 끼우므로 크랭크 핀을 만들 때 함께 넣는다
const PINS = ['크랭크 핀 앞 바깥쪽 1', '크랭크 핀 앞 안쪽 1', '크랭크 핀 뒤 안쪽 1', '크랭크 핀 뒤 바깥쪽 1'];
// 도면 11의 부품과 볼트가 나오는 차례
const FAN_ORDER = [
  /점화등 받침/, /점화등/, /기둥 쪽 꺾쇠 \(/, /기둥 쪽 꺾쇠 체결/, /쪽 띄움 \(/, /쪽 띄움 고정/, /받침 (왼|오른)쪽 \(/, /쪽 띄움 체결/,
  /모터 쪽 꺾쇠 \(/, /모터 쪽 꺾쇠 체결/, /^모터 4/, /바람개비 모터 체결/, /^센서 꺾쇠/, /적외선|^센서/,
  /원판/, /축 고정/, /기둥 안/, /기둥 체결/, /기둥 \(/, /가운데 띄움/, /바람개비 살/, /기둥 고정/, /날개 꺾쇠 \(/, /날개 꺾쇠 체결/, /바람개비 날개/, /날개 체결/,
];
// 도면 09와 10: 팔을 축에 건 다음 긴 대, 밸브, 신발판 차례
const ROCKER_ORDER = [
  /팔 (바깥|안쪽) \(/, /축 (바깥|안쪽) \(/, /꺾쇠 (바깥|안쪽) \(/, /꺾쇠 (바깥|안쪽) 체결/, /긴 대 \(/, /긴 대 (바깥|안쪽) 체결/,
  /밸브 팔 \(/, /밸브 팔 체결/, /밸브 위 \(/, /밸브 위 고정/, /밸브 \(/, /밸브 끝/, /밸브 고정/,
  /신발판 띄움/, /신발판 기둥 \(/, /신발판 기둥 체결/, /신발판 \(/, /신발판 축/,
];

export async function makeAdapter(ctx) {
  const e = await buildEngineV2(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const name = (h) => h.userData.name;
  PINS.forEach((pin, i) => {
    const rod = e.order['05'].findIndex((h) => name(h).startsWith(`${i + 1}번 막대`));
    e.order['04'].splice(e.order['04'].findIndex((h) => name(h).startsWith(pin)) + 1, 0, ...e.order['05'].splice(rod, 1));
  });
  // 팔보다 팔을 거는 받침이 먼저
  const base = (h) => name(h).includes('팔 받침');
  e.order['06'] = [...e.order['06'].filter(base), ...e.order['06'].filter((h) => !base(h))];

  // 점화등, 바람개비 모터, 센서, 바람개비 차례. 모터를 단 다음에 안쪽부터 바람개비를 쌓는다
  const sort = (k, list) => {
    const rank = (h) => { const i = list.findIndex((x) => x.test(name(h))); return i < 0 ? list.length : i; };
    e.order[k] = e.order[k].map((h) => [h, rank(h)]).sort((a, b) => a[1] - b[1]).map((x) => x[0]);
  };
  sort('11', FAN_ORDER);
  sort('09', ROCKER_ORDER);
  sort('10', ROCKER_ORDER);

  // 고무줄은 부품이 아니므로 조립하는 동안과 분해 보기에서는 감춘다 (규칙 10.9.6)
  const rubber = e.root.getObjectByName('rubber-band');
  const keys = BUILD.filter((k) => e.order[k]), no = (k) => String(keys.indexOf(k) + 1).padStart(2, '0');
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null, apart = 0;
  const test = (id, k, at, text, short) => ({ id, afterHolder: last(k), focusPt: new V3(...at), name: `★ ${short}: ${text}`, short: `${no(k)} · ★ ${short}` });
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: no(k), name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-1, 0.5, -0.72], fit: 1.92, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: Object.fromEntries(keys.map((k) => [no(k), APART[k]])),
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '가운데 크랭크 모터', match: /^모터 1 \(/ },
      { port: 'M2', label: '앞 크랭크 모터', match: /^모터 2 \(/ },
      { port: 'M3', label: '뒤 크랭크 모터', match: /^모터 3 \(/ },
      { port: 'M4', label: '바람개비 모터', match: /^모터 4 \(/ },
      { port: 'OUT1', label: '1번 점화등', match: /^1번 점화등 \(/ },
      { port: 'OUT2', label: '2번 점화등', match: /^2번 점화등 \(/ },
      { port: 'OUT3', label: '3번 점화등', match: /^3번 점화등 \(/ },
      { port: 'OUT4', label: '4번 점화등', match: /^4번 점화등 \(/ },
      { port: 'IN1', label: '적외선 센서 (사슬의 파란 고무)', match: /^적외선 센서 \(/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '앞 배터리케이스 → CPU 전원', match: /^건전지 앞 \(/ },
      { port: '전원', label: '뒤 배터리케이스 → CPU 전원', match: /^건전지 뒤 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      test('crank', '04', [0, e.LIFT, 0], '모터 세 개가 크랭크축 하나를 함께 돌린다', '크랭크축 시험'),
      test('piston', '06', [0, e.LIFT + 40, 0], '크랭크축이 돌면 피스톤 네 개가 오르내린다', '피스톤 시험'),
      test('chain', '08', [0, e.LIFT + 45, -140], '크랭크축이 두 바퀴 도는 동안 사슬은 한 바퀴 돈다', '사슬 시험'),
      test('valve', '10', [0, e.LIFT + 100, 0], '사슬의 파란 고무가 흔들대를 밀어 밸브를 차례로 연다', '밸브 시험'),
      test('all', '11', [0, e.LIFT + 30, 0], '엔진이 돌고, 점화등이 3번, 4번, 2번, 1번 차례로 켜진다', '엔진 시험'),
    ],
    onPose(T) { rubber.visible = apart < 0.001 && T >= ad.N - 1; },
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      testing = id;
      const t = id ? 720 * ease(phase) : 0;             // 두 바퀴 돌면 모두 제자리
      e.setAll({ t, fan: id === 'all' ? t * 2 : 0 });
      lamp(e, id === 'all' && phase > 0 && phase < 1 ? t : null);
    },
  });
  const { rate, getManual, setExplode } = ad;
  ad.setExplode = (x) => { apart = x; setExplode(x); };
  ad.full.expandByPoint(new V3(0, -60, 0));             // 아래쪽 조작 패널에 발이 가리지 않게 구도를 올린다
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  let manual = null;
  ad.getManual = () => {
    testing = null;
    e.reset();
    rubber.visible = false;
    if (!manual) {
      manual = getManual();
      const { pose } = manual;
      manual.pose = (...a) => { rubber.visible = false; return pose.apply(manual, a); };      // 쪽은 볼 때마다 그리므로 그때마다 감춘다
    }
    return manual;
  };
  ad.fn = engineFn(e);
  return ad;
}

// 크랭크 각 t에서 터지는 기통의 점화등만 켠다. null이면 모두 끔
function lamp(e, t) {
  const f = t === null ? null : e.firing(t);
  e.setLamp(f && f.k < FLASH ? f.n : 0);
}

// 기능 조작: 시동 · 멈춤 · 천천히 보기 · 바람개비, 접힘 = 빠르기. 거꾸로는 돌리지 않는다 (밸브 차례가 틀림)
function engineFn(e) {
  const start = { slow: false, fan: false, rate: 80 };
  const v = { ...start };
  const live = { rate: start.rate };
  let run = false, rpm = 0, wind = 0, t = 0, fan = 0, on = false;
  const near = (now, want, dt) => now + Math.sign(want - now) * Math.min(Math.abs(want - now), (TOP / T_START) * dt);

  return {
    title: '',
    get items() {
      return [
        { type: 'actions', items: [{ id: 'run', label: run ? '멈춤' : '시동', hot: !run }] },
        { type: 'toggles', items: [{ id: 'slow', label: '천천히 보기' }, { id: 'fan', label: '바람개비' }] },
        { type: 'bar', id: 'rate', label: '빠르기', col: 'ca', min: 20, max: TOP, step: 10, fmt: (x) => `1분에 ${Math.round(x)}바퀴` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'run') { run = !run; return 'rebuild'; }
      if (id === 'rate') v.rate = live.rate = x;
      else v[id] = !!x;
    },
    update(dt) {
      const first = !on;
      on = true;
      rpm = near(rpm, run ? v.rate : 0, dt);
      wind = near(wind, v.fan ? TOP : 0, dt);
      if (!rpm && !wind) { if (first) lamp(e, null); return first; }
      const d = dt * 6 * (v.slow ? SLOW : 1);           // 1분에 1바퀴 = 1초에 6°
      t = (t + rpm * d) % 720;
      fan = (fan + wind * d) % 360;
      e.setAll({ t, fan });
      lamp(e, rpm ? t : null);
      return true;
    },
    live,
    stats: () => [
      ['크랭크', `${Math.round(t)}°`],
      ['빠르기', `${Math.round(rpm)}바퀴`],
      ['점화', rpm ? `${e.firing(t).n}번` : '없음'],
      ['바람개비', `${Math.round(wind)}바퀴`],
    ],
    busy: () => rpm > 0 || wind > 0,
    exit() {
      Object.assign(v, start);
      live.rate = start.rate;
      run = on = false;
      rpm = wind = t = fan = 0;
      e.reset();
    },
  };
}
