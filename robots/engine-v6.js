import { buildEngineV6 } from '../src/engine-v6/assemble.js';
import ASSEMBLY, { SHEETS } from '../src/engine-v6/assembly.js';
import ORDER from '../src/engine-v6/order.js';
import { detailAdapter, ease, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'engine-v6', name: '덮개 6기통 엔진', mods: 10 };

const TEST_RATE = 0.15;     // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const TOP = 130;            // DC 모터가 가장 빠를 때 (1분에 도는 수)
const T_START = 1;          // 시동을 걸면 제 속도가 되기까지, 끄면 멈추기까지 (초)
const SLOW = 0.25;          // 천천히 보기
const FLASH = 0.7;          // 한 기통의 차례 가운데 점화등이 켜져 있는 만큼
const T_LID = 1.6;          // 덮개를 다 열거나 닫는 데 걸리는 시간 (초). 손이 끼지 않게 천천히 (설계서 9장)
const START = { t: 120, lid: 100 };     // 처음 모습: V자와 피스톤이 보이게 덮개를 연다

const BUILD = ['01', '02', '03', '04', '05', '06', '07', '08', '09', '10'];
// 분해 보기에서 묶음을 밀어내는 방향 (mm). 기통 줄은 V자의 양옆으로, 등뼈와 덮개는 위로, 사슬과 바람개비는 앞으로
const APART = {
  '01': [0, -60, 0], '02': [0, -110, 0], '03': [0, 0, 0], '04': [0, 20, 0], '05': [-130, 60, 0], '06': [130, 60, 0],
  '07': [0, 110, 0], '08': [0, 20, -170], '09': [0, 210, 0], '10': [0, 90, 150],
};
// 막대는 두 서포트 사이에 끼우므로 크랭크축을 만들 때 함께 넣는다. 도면 04의 부품이 나오는 차례
const CRANK = [/크랭크 원판 \(/, /크랭크 원판 축/, /핀 바깥쪽 \(/, /핀 바깥쪽 고정/, /번 막대 \(/, /핀 안쪽 \(/, /크랭크 팔/, /핀 안쪽 체결/, /뒤 톱니 휠 \(/, /뒤 휠가이드/, /뒤 톱니 휠 축/];

export async function makeAdapter(ctx) {
  const e = await buildEngineV6(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  // 조립 차례(order.js)는 assembly.js의 몇 번째 부품인지로 적혀 있다. 사슬은 마디와 고무가 한 덩어리
  const at = {}, next = (a) => e.order[a.s][(at[a.s] = (at[a.s] ?? -1) + 1)];
  let chain = null;
  const holder = ASSEMBLY.map((a) => (/^caterpillar-(link|rubber)/.test(a.id) ? (chain ??= next(a)) : next(a)));
  const rod = (i) => /번 막대 \(|핀 안쪽 체결/.test(ASSEMBLY[i].n), rank = (i) => CRANK.findIndex((x) => x.test(ASSEMBLY[i].n));
  const lists = { ...ORDER, '05': ORDER['05'].filter((i) => !rod(i)), '06': ORDER['06'].filter((i) => !rod(i)) };
  lists['04'] = [...ORDER['04'], ...[...ORDER['05'], ...ORDER['06']].filter(rod)].sort((a, b) => rank(a) - rank(b));
  const steps = Object.fromEntries(BUILD.map((k) => [k, [...new Set(lists[k].map((i) => holder[i]))]]));

  const test = (id, k, p, text, short) => ({ id, afterHolder: steps[k].at(-1), focusPt: new V3(...p), name: `★ ${short}: ${text}`, short: `${k} · ★ ${short}` });
  let testing = null;
  const ad = detailAdapter(e.root, BUILD.map((k) => ({ no: k, name: SHEETS[k], holders: steps[k] })), {
    frameOpts: { dir: [-1, 0.5, -0.72], fit: 1.9, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: APART,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품). 모터 3, 4는 앞뒤를 뒤집어 달아서 반대로 돌려야 한 축을 함께 돌린다
    wiring: [
      { port: 'M1', label: '맨 앞 크랭크 모터', match: /^모터 1 \(/ },
      { port: 'M2', label: '앞 가운데 크랭크 모터', match: /^모터 2 \(/ },
      { port: 'M3', label: '뒤 가운데 크랭크 모터 (M1과 반대로 돌게)', match: /^모터 3 \(/ },
      { port: 'M4', label: '맨 뒤 크랭크 모터 (M1과 반대로 돌게)', match: /^모터 4 \(/ },
      { port: 'OUT1', label: '앞 점화등 (1번, 2번 기통)', match: /^1번 점화등 \(/ },
      { port: 'OUT2', label: '가운데 점화등 (3번, 4번 기통)', match: /^2번 점화등 \(/ },
      { port: 'OUT3', label: '뒤 점화등 (5번, 6번 기통)', match: /^3번 점화등 \(/ },
      { port: 'OUT4', label: '덮개 서보', match: /^덮개 서보 \(/ },
      { port: 'IN1', label: '적외선 센서 (사슬의 파란 고무)', match: /^적외선 센서 \(/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '앞 배터리케이스 → CPU 전원', match: /^건전지 앞 \(/ },
      { port: '전원', label: '뒤 배터리케이스 → CPU 전원', match: /^건전지 뒤 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      test('motor', '03', [0, e.LIFT, 0], '모터를 하나씩 켜서 네 축이 모두 같은 쪽으로 도는지 본다. 모터 3과 4는 1, 2와 반대로 돌게 한다', '모터 방향 시험'),
      test('crank', '04', [0, e.LIFT, 0], '모터 네 개가 크랭크축 하나를 함께 돌린다', '크랭크축 시험'),
      test('piston', '06', [0, e.LIFT + 40, 0], '크랭크축이 돌면 피스톤 여섯 개가 차례로 오르내린다', '피스톤 시험'),
      test('fan', '08', [0, e.LIFT + 40, -140], '크랭크축이 사슬을 돌리고, 사슬이 바람개비를 돌린다', '바람개비 시험'),
      test('all', '10', [0, e.LIFT + 60, 0], '덮개가 날개처럼 열리고, 엔진이 돌면서 점화등이 차례로 켜진다', '엔진 시험'),
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      testing = id;
      if (id !== 'all') { e.setAll({ t: id ? 720 * ease(phase) : 0, lid: 0 }); lamp(e, null); return; }
      // 열고, 두 바퀴 돌리고, 닫는다
      const part = (a, b) => ease(Math.max(0, Math.min(1, (phase - a) / (b - a)))), t = 720 * part(0.2, 0.8);
      e.setAll({ t, lid: 100 * (part(0, 0.2) - part(0.8, 1)) });
      lamp(e, t > 0 && t < 720 ? t : null);
    },
  });
  const { rate, getManual } = ad;
  // 덮개를 열면 커지므로 연 모습까지 화면에 담고, 아래쪽 조작 패널에 발이 가리지 않게 구도를 올린다
  e.setAll(START);
  ad.full.expandByObject(e.root);
  e.reset();
  ad.full.expandByPoint(new V3(0, -50, 0));
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = engineFn(e);
  return ad;
}

// 크랭크 각 t에서 터지는 기통의 점화등만 켠다. null이면 모두 끔
function lamp(e, t) {
  const f = t === null ? null : e.firing(t);
  e.setLamp(f && f.k < FLASH ? f.lamp : 0);
}

// 기능 조작: 시동 · 멈춤, 덮개 열기 · 닫기, 천천히 보기, 접힘 = 빠르기. 거꾸로는 돌리지 않는다 (점화 차례가 틀림)
function engineFn(e) {
  const live = { rate: 60 };
  const v = { slow: false, rate: 60 };
  let run = false, open = true, rpm = 0, { t, lid } = START, on = false;

  return {
    title: '',
    get items() {
      return [
        { type: 'actions', items: [{ id: 'run', label: run ? '멈춤' : '시동', hot: !run }, { id: 'lid', label: open ? '덮개 닫기' : '덮개 열기' }] },
        { type: 'toggles', items: [{ id: 'slow', label: '천천히 보기' }] },
        { type: 'bar', id: 'rate', label: '빠르기', col: 'ca', min: 20, max: TOP, step: 10, fmt: (x) => `1분에 ${Math.round(x)}바퀴` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'run') { run = !run; return 'rebuild'; }
      if (id === 'lid') { open = !open; return 'rebuild'; }
      if (id === 'rate') v.rate = live.rate = x;
      else v[id] = !!x;
    },
    update(dt) {
      const first = !on, want = run ? v.rate : 0, goal = open ? 100 : 0;
      on = true;
      rpm += Math.sign(want - rpm) * Math.min(Math.abs(want - rpm), (TOP / T_START) * dt);
      const moving = lid !== goal;
      lid += Math.sign(goal - lid) * Math.min(Math.abs(goal - lid), (100 / T_LID) * dt);
      if (!rpm && !moving && !first) { lamp(e, null); return false; }
      t = (t + rpm * dt * 6 * (v.slow ? SLOW : 1)) % 720;           // 1분에 1바퀴 = 1초에 6°
      e.setAll({ t, lid });
      lamp(e, rpm ? t : null);
      return true;
    },
    live,
    stats: () => [
      ['크랭크', `${Math.round(t)}°`],
      ['빠르기', `${Math.round(rpm)}바퀴`],
      ['점화', rpm ? `${e.firing(t).n}번` : '없음'],
      ['덮개', `${Math.round(lid)}%`],
    ],
    busy: () => rpm > 0 || lid !== (open ? 100 : 0),
    exit() {
      Object.assign(v, { slow: false, rate: 60 });
      live.rate = 60;
      run = on = false;
      open = true;
      rpm = 0;
      ({ t, lid } = START);
      e.reset();
    },
  };
}
