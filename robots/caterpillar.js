import { buildCaterpillar, EXPLODE } from '../src/caterpillar/assemble.js';
import { SHEETS, TRACK } from '../src/caterpillar/assembly.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'caterpillar', name: '애벌레 로봇', mods: 8 };

const CAM = TRACK.cam;
const ROLL_SPEED = 260;     // 바퀴 굴리기 조절바가 끝일 때 (mm/s)
const RAMP = 0.8;           // 캠축이 가장 빠르게 돌 때까지 걸리는 시간 (초)
const HOME_SPEED = 300;     // 원판을 바꾸기 전에 캠축을 처음 자세로 모으는 속도 (°/s)
const CRAWL_TIME = 8;       // 기어가기 (초)
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)

// 캠: 가운데가 벗어난 노란 원판이 돌면서 위에 얹힌 등 마디를 한 바퀴에 한 번 밀어 올린다
const CAMS = {
  wave: { label: '90°씩 다르게', note: '가운데가 벗어난 노란 원판을 캠이라고 해요. 원판이 90°씩 어긋나 있어서 마디가 차례로 올라와 물결이 돼요. 모두 같게 하면 어떨까요?' },
  same: { label: '모두 같게', note: '원판 4개의 각도가 같으면 마디 4개가 한꺼번에 오르내려요. 물결이 되려면 차례가 있어야 해요.' },
};

export async function makeAdapter(ctx) {
  const e = await buildCaterpillar(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.95, 0.45, -1], fit: 1.6, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '왼쪽 앞 바퀴 모터', match: /^왼 앞 구동 모터 M1/ },
      { port: 'M1', label: '왼쪽 뒤 바퀴 모터', match: /^왼 뒤 구동 모터 M1/ },
      { port: 'M2', label: '오른쪽 앞 바퀴 모터', match: /^오른 앞 구동 모터 M2/ },
      { port: 'M2', label: '오른쪽 뒤 바퀴 모터', match: /^오른 뒤 구동 모터 M2/ },
      { port: 'A1', label: '캠 앞 모터 (모터 확장 보드)', match: /^캠 앞 모터 A1/ },
      { port: 'A2', label: '캠 뒤 모터 (모터 확장 보드, 앞 모터와 반대로 돌게)', match: /^캠 뒤 모터 A2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '앞 배터리케이스 → CPU 전원', match: /^앞 배터리 \(/ },
      { port: '전원', label: '뒤 배터리케이스 → CPU 전원', match: /^뒤 배터리 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'wheels', afterHolder: last('02'), focusPt: new V3(...TRACK.wheels.wheel_FR.pivot),
        name: '★ 바퀴 시험: 바퀴 4개가 함께 앞으로 굴렀다가 돌아온다', short: '02 · ★ 바퀴 시험',
      },
      {
        id: 'cam', afterHolder: last('04'), focusPt: new V3(0, CAM.axisY, 0),
        name: '★ 캠축 시험: 모터 두 개가 노란 원판 4개를 한 축으로 함께 돌린다', short: '04 · ★ 캠축 시험',
      },
      {
        id: 'wave', afterHolder: last('05'), focusPt: new V3(0, CAM.axisY + 20, 0),
        name: '★ 물결 시험: 원판이 돌면 등 마디 4개가 앞에서 뒤로 차례로 오르내린다', short: '05 · ★ 물결 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setWheels(0, 0); e.setCam(0); }
      testing = id;
      const k = Math.sin(Math.PI * phase) ** 2;         // 갔다가 제자리로
      if (id === 'wheels') e.setWheels(120 * k, 120 * k);
      if (id === 'cam' || id === 'wave') e.setCam(-360 * ease(phase));   // 한 바퀴 돌아 제자리로
    },
  });
  // 첫 구도에 올라온 등 마디까지 들어오게 하고, 아래쪽 조작 패널에 바퀴가 가리지 않게 구도를 올린다
  for (const deg of [0, 90, 180, 270]) {
    e.setCam(deg);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -115, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = caterpillarFn(e);
  return ad;
}

// 기능 조작: 펼침 = 원판 각도 실험 · 기어가기 · 물결 · 캠 보기 · 바퀴 · 접힘 = 조절바
function caterpillarFn(e) {
  const start = { cams: 'wave', wave: false, open: false, roll: false, turn: 0.5, wheel: 40 };
  const v = { ...start };
  const live = { turn: start.turn, wheel: start.wheel };
  let on = false, cams = 'wave';                        // cams: 지금 달린 원판
  let deg = 0, spin = 0, dist = 0, speed = 0;           // 캠축 각(°, 줄어드는 쪽 = 앞에서 뒤로 물결) · 캠축 속도(바퀴/초)
  let swap = -1;                                        // 원판 바꾸기: -1 = 안 함, 0부터 지난 시간
  let crawl = -1;                                       // 기어가기: -1 = 안 함, 0부터 지난 시간

  const toward = (now, want, step) => (Math.abs(want - now) <= step ? want : now + Math.sign(want - now) * step);
  const back = () => e.setHidden('05', v.open || swap >= 0);   // 등 마디를 숨겨 속의 원판을 보여 준다
  function stopCrawl() {
    if (crawl >= 0) v.wave = v.roll = false;
    crawl = -1;
  }

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'cams', label: '노란 원판 4개의 각도', wide: true, options: Object.entries(CAMS).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'crawl', label: '꿈틀꿈틀 기어가기', hot: true }] },
        { type: 'toggles', items: [{ id: 'wave', label: '등 움직이기' }, { id: 'open', label: '원판 보기' }, { id: 'roll', label: '바퀴 굴리기' }] },
        { type: 'note', text: CAMS[v.cams].note },
        { type: 'bar', id: 'turn', label: '캠축', col: 'ca', min: 0.2, max: 1, step: 0.1, fmt: (x) => `1초 ${x.toFixed(1)}바퀴` },
        { type: 'bar', id: 'wheel', label: '바퀴', col: 'cb', min: 10, max: 100, step: 5, fmt: (x) => `${Math.round(x)}%` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'turn' || id === 'wheel') { v[id] = live[id] = x; return; }
      if (id === 'open') { v.open = !!x; back(); return; }
      if (id === 'crawl') { if (crawl < 0) { crawl = 0; v.wave = v.roll = true; } return 'rebuild'; }
      stopCrawl();                                      // 직접 조작하면 기어가기를 멈춘다
      if (id === 'cams') { v.cams = x; v.wave = true; } // 멈추고 원판을 바꾼 다음 다시 돌린다
      if (id === 'wave') v.wave = !!x;
      if (id === 'roll') v.roll = !!x;
      return 'rebuild';
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      if (crawl >= 0 && swap < 0 && cams === v.cams) {
        crawl += dt;
        if (crawl >= CRAWL_TIME) stopCrawl();
        moved = true;
      }

      // 캠축. 원판을 바꿀 때는 멈춘 다음 처음 자세로 모은다
      const change = cams !== v.cams || swap >= 0;
      const want = v.wave && !change ? v.turn : 0;
      if (spin !== want) spin = toward(spin, want, dt / RAMP);
      if (spin > 0) {
        deg = (deg - spin * 360 * dt) % 360;
        moved = true;
      } else if (change && deg !== 0) {
        deg = Math.min(0, deg + HOME_SPEED * dt);
        moved = true;
      } else if (change) {
        if (swap < 0) { swap = 0; back(); }
        swap += dt;
        if (swap > 0.8 && cams !== v.cams) { cams = v.cams; e.setExperiment(cams === 'same'); }
        if (swap > 1.8) { swap = -1; back(); }
        moved = true;
      }
      if (moved) e.setCam(deg);

      const go = v.roll ? ROLL_SPEED * v.wheel / 100 : 0;
      if (speed !== go) speed = toward(speed, go, ROLL_SPEED * dt);
      if (speed > 0) {
        dist += speed * dt;
        e.setWheels(dist, dist);
        moved = true;
      }
      return moved;
    },
    live,
    stats: () => [
      ['캠축', `1초 ${spin.toFixed(1)}바퀴`],
      ['바퀴', `${(speed / 1000).toFixed(2)} m/s`],
    ],
    busy: () => crawl >= 0 || swap >= 0 || cams !== v.cams || spin > 0 || speed > 0,
    exit() {
      stopCrawl();
      Object.assign(v, start);
      Object.assign(live, { turn: start.turn, wheel: start.wheel });
      cams = 'wave';
      deg = spin = dist = speed = 0;
      swap = -1;
      on = false;
      back();
      e.reset();
    },
  };
}
