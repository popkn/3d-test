import { buildCrab, EXPLODE } from '../src/crab/assemble.js';
import { SHEETS, TRACK } from '../src/crab/assembly.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'crab', name: '꽃게 로봇', mods: 7 };

const CLAW = TRACK.claw;
const CLAW_SPEED = 60;      // 집게 서보 속도 (°/s)
const WALK_SPEED = 160;     // 옆걸음 속도 (mm/s)
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)

// 서보 하나가 막대 두 개로 두 집게를 함께 움직인다. 오른쪽 막대의 길이가 맞아야 양쪽이 똑같이 움직인다
const RODS = {
  fit: { label: '55 mm', min: CLAW.minDeg, note: '서보 하나가 막대 두 개를 밀고 당겨서 두 집게를 함께 움직여요. 오른쪽 막대가 조금 짧아야 양쪽이 똑같이 움직여요.' },
  same: { label: '60 mm', min: CLAW.exMin, note: '막대 길이를 똑같이 맞췄더니 오른쪽 집게만 더 오므라졌어요. 막대가 걸린 자리가 달라서 길이도 달라야 해요.' },
};

export async function makeAdapter(ctx) {
  const e = await buildCrab(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.4, 0.95, -1], fit: 1.6, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '앞 왼쪽 바퀴 모터', match: /^앞 왼 구동 모터 M1/ },
      { port: 'M1', label: '앞 오른쪽 바퀴 모터', match: /^앞 오른 구동 모터 M1/ },
      { port: 'M2', label: '뒤 왼쪽 바퀴 모터', match: /^뒤 왼 구동 모터 M2/ },
      { port: 'M2', label: '뒤 오른쪽 바퀴 모터', match: /^뒤 오른 구동 모터 M2/ },
      { port: 'OUT1', label: '집게 서보', match: /^집게 서보 OUT1/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '왼쪽 배터리케이스 → CPU 전원', match: /^왼 배터리 \(/ },
      { port: '전원', label: '오른쪽 배터리케이스 → CPU 전원', match: /^오른 배터리 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'wheels', afterHolder: last('02'), focusPt: new V3(...TRACK.wheels.wheel_FR.pivot),
        name: '★ 바퀴 시험: 바퀴 4개가 함께 오른쪽으로 굴렀다가 돌아온다', short: '02 · ★ 바퀴 시험',
      },
      {
        id: 'link', afterHolder: last('04'), focusPt: new V3(0, 90, 0),
        name: '★ 집게 링크 시험: 서보 하나가 막대 두 개로 두 팔을 함께 벌리고 오므린다', short: '04 · ★ 집게 링크 시험',
      },
      {
        id: 'claw', afterHolder: last('05'), focusPt: new V3(0, 70, -150),
        name: '★ 집게 시험: 두 집게발이 똑같이 벌어지고 오므라진다', short: '05 · ★ 집게 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setWheels(0, 0); e.setClaw(CLAW.rest); }
      testing = id;
      const k = Math.sin(Math.PI * phase) ** 2;         // 갔다가 제자리로
      if (id === 'wheels') e.setWheels(120 * k, 120 * k);
      if (id === 'link' || id === 'claw') {             // 벌렸다가 오므리고 제자리로
        const s = Math.sin(2 * Math.PI * phase);
        e.setClaw(s * (s > 0 ? CLAW.maxDeg : -CLAW.minDeg));
      }
    },
  });
  // 첫 구도에 벌린 집게까지 들어오게 하고, 아래쪽 조작 패널에 집게가 가리지 않게 구도를 올린다
  for (const deg of [CLAW.minDeg, CLAW.maxDeg]) {
    e.setClaw(deg);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -115, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = crabFn(e);
  return ad;
}

// 기능 조작: 펼침 = 막대 길이 실험 · 옆걸음하고 집기 · 집게 · 막대 보기 · 옆걸음 · 접힘 = 조절바
function crabFn(e) {
  const gap = () => { const a = e.getArms(); return Math.abs(a.R - a.L); };   // 두 집게의 각도 차이 (°)
  const start = { rod: 'fit', open: false, link: false, walk: false, claw: CLAW.rest, gap: gap() };
  const v = { ...start };
  const live = { claw: start.claw, gap: start.gap };
  let on = false, rod = 'fit', dist = 0, speed = 0;     // rod: 지금 달린 막대
  let swap = -1;                                        // 막대 바꾸기: -1 = 안 함, 0부터 지난 시간
  let step = -1, t = 0, way = 1;                        // 옆걸음하고 집기: 몇 번째 동작 · 지난 시간 · 1 = 오른쪽, -1 = 왼쪽
  let glow = false;

  const toward = (now, want, max) => (Math.abs(want - now) <= max ? want : now + Math.sign(want - now) * max);
  const shut = () => RODS[v.rod].min;
  // 등딱지와 다리를 숨기고 두 막대를 파랗게 밝힌다 (막대 보기를 켰거나 막대를 바꾸는 동안)
  function show() {
    const want = v.link || swap >= 0;
    if (glow === want) return;
    glow = want;
    for (const k of ['06', '07']) e.setHidden(k, want);
    for (const k of ['rodR', 'rodL']) setHighlight(e.pivots[k], want);
  }
  function moveClaw(deg) { v.claw = Math.max(shut(), deg); v.open = v.claw > CLAW.rest; }

  const claw = (deg) => () => { moveClaw(deg()); return live.claw === v.claw; };
  const open = claw(() => CLAW.maxDeg), close = claw(shut);
  const wait = (s) => () => t > s;
  const go = (dir) => () => { way = dir; v.walk = t < 1.6; return !v.walk && speed === 0; };
  const STEPS = [open, go(1), wait(0.3), close, wait(0.5), go(-1), wait(0.3), open, wait(0.2), close, open];
  function stopShow() {
    if (step >= 0) v.walk = false;
    step = -1; t = 0; way = 1;
  }

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'rod', label: '오른쪽 막대 길이 (왼쪽은 60 mm)', wide: true, options: Object.entries(RODS).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'show', label: '옆걸음하고 집기', hot: true }] },
        { type: 'toggles', items: [{ id: 'open', label: '집게 벌리기' }, { id: 'link', label: '막대 보기' }, { id: 'walk', label: '옆걸음' }] },
        { type: 'note', text: RODS[v.rod].note },
        { type: 'bar', id: 'claw', label: '집게 서보', col: 'ca', min: shut(), max: CLAW.maxDeg, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'gap', label: '좌우 차이', col: 'cb', min: 0, max: 8, step: 0.1, fmt: (x) => `${x.toFixed(1)}°` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'link') { v.link = !!x; show(); return; }
      if (id === 'gap') return;                         // 읽기만 하는 값
      if (id === 'show') { if (step < 0) { step = 0; t = 0; v.walk = false; } return; }
      stopShow();                                       // 직접 조작하면 멈춘다
      if (id === 'rod') {                               // 막대를 바꾼 다음 오므려 본다. 서보 조절바의 범위도 바뀐다
        v.rod = x;
        moveClaw(shut());
        return 'rebuild';
      }
      if (id === 'open') moveClaw(x ? CLAW.maxDeg : shut());
      if (id === 'claw') moveClaw(x);
      if (id === 'walk') v.walk = !!x;
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      // 막대 바꾸기: 서보를 가운데로 모으고 막대를 밝힌 다음 옮겨 단다
      if (rod !== v.rod && live.claw === CLAW.rest && swap < 0) { swap = 0; show(); }
      if (swap >= 0) {
        swap += dt;
        if (swap > 0.8 && rod !== v.rod) { rod = v.rod; e.setExperiment(rod === 'same'); }
        if (swap > 1.6) { swap = -1; show(); }
        moved = true;
      } else if (step >= 0 && rod === v.rod) {
        t += dt;
        if (STEPS[step]()) { step++; t = 0; }
        if (step >= STEPS.length) stopShow();
        moved = true;
      }
      const target = rod === v.rod && swap < 0 ? v.claw : CLAW.rest;
      if (live.claw !== target) {
        live.claw = toward(live.claw, target, CLAW_SPEED * dt);
        moved = true;
      }
      if (moved) {
        e.setClaw(live.claw);
        live.gap = v.gap = gap();
      }
      const want = v.walk ? WALK_SPEED * way : 0;
      if (speed !== want) speed = toward(speed, want, 2 * WALK_SPEED * dt);
      if (speed !== 0) {
        dist += speed * dt;
        e.setWheels(dist, dist);
        moved = true;
      }
      return moved;
    },
    live,
    stats: () => [
      ['두 집게', `왼 ${e.getArms().L.toFixed(1)}° · 오른 ${e.getArms().R.toFixed(1)}°`],
      ['옆걸음', `${(speed / 1000).toFixed(2)} m/s`],
    ],
    busy: () => step >= 0 || swap >= 0 || rod !== v.rod || live.claw !== v.claw || speed !== 0 || v.walk,
    exit() {
      stopShow();
      Object.assign(v, start);
      Object.assign(live, { claw: start.claw, gap: start.gap });
      rod = 'fit';
      dist = speed = 0;
      swap = -1;
      on = false;
      show();
      e.reset();
    },
  };
}
