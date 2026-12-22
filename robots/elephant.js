import { buildElephant, EXPLODE, TRUNK, EARS } from '../src/elephant/assemble.js';
import { SHEETS, TRACK } from '../src/elephant/assembly.js';
import { createTrunkSolver } from '../src/elephant/linkage.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'elephant', name: '코끼리 로봇', mods: 8 };

// 바퀴: DC 모터 130 rpm의 70%, 1초에 걸쳐 출발 · 정지 (무게 2.2 kg)
const WHEEL_SPEED = 0.7 * 130 / 60 * Math.PI * 2 * TRACK.wheelR;   // mm/s
const WHEEL_ACCEL = WHEEL_SPEED;                                    // mm/s²
// 서보는 초당 360°까지 돌 수 있지만, 마디가 접히는 순서가 보이게 천천히 돌린다
const TRUNK_SPEED = 60;     // °/s
const EAR_SPEED = 200;      // °/s
const FLAP_PERIOD = 1.4;    // 귀를 한 번 펄럭이는 시간 (초)
const SWAP_HOLD = 0.6;      // 구멍을 옮겨 끼우기 앞뒤로 멈추는 시간 (초)
const TEST_RATE = 0.3;      // 조립 중 링크 시험 단계의 재생 속도 (단계/초)

const earFlap = (t) => {
  const mid = (EARS.min + EARS.max) / 2;
  return mid + (EARS.max - mid) * Math.sin(t / FLAP_PERIOD * Math.PI * 2);
};
// target 쪽으로 speed(°/s) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildElephant(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-1, 0.45, -0.95], fit: 1.6, minDist: 20 },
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
      { port: 'OUT1', label: '코 서보', match: /^코 서보 OUT1/ },
      { port: 'OUT2', label: '귀 서보', match: /^귀 서보 OUT2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스/ },
      { port: '전원', label: '앞 배터리케이스 → CPU 전원', match: /^앞 배터리/ },
      { port: '전원', label: '뒤 배터리케이스 → CPU 전원', match: /^뒤 배터리/ },
    ],
    // 링크를 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'trunk', afterHolder: last('06'), focusPt: new V3(...TRACK.trunk.pivot),
        name: '★ 코 링크 시험: 서보 하나가 첫 마디를 올리면 막대 두 개가 다음 마디들을 접는다', short: '06 · ★ 코 링크 시험',
      },
      {
        id: 'ears', afterHolder: last('07'), focusPt: new V3(...TRACK.ear.crank),
        name: '★ 귀 링크 시험: 서보 하나가 막대 두 개를 밀어 두 귀를 함께 편다', short: '07 · ★ 귀 링크 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setTrunk(TRUNK.rest); e.setEars(EARS.rest); }
      testing = id;
      const k = Math.sin(Math.PI * phase) ** 2;       // 갔다가 제자리로
      if (id === 'trunk') e.setTrunk(TRUNK.min + (TRUNK.max - TRUNK.min) * k);
      if (id === 'ears') e.setEars(EARS.rest + (EARS.max - EARS.rest) * k);
    },
  });
  // 첫 구도에 말아 올린 코까지 들어오게 한다
  for (const deg of [(TRUNK.min + TRUNK.max) / 2, TRUNK.max]) {
    e.setTrunk(deg);
    e.root.updateMatrixWorld(true);
    ad.full.union(partBounds(e.root));
  }
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = elephantFn(e);
  return ad;
}

// 기능 조작: 펼침 = ON/OFF 버튼 · 접힘 = 조절바
// 구멍 실험: 막대 2의 앞 끝을 팔 판에서 한 칸 옮겨 끼운다. 코를 내린 자세에서만 옮기고, 이때 코는 -60°까지만 내린다
function elephantFn(e) {
  const solve = createTrunkSolver(TRACK.trunk);
  const low = (exp) => (exp ? TRUNK.expMin : TRUNK.min);
  const tip = (deg, exp) => solve(deg, exp).th[2];
  const tipTurn = (deg, exp) => Math.round(tip(deg, exp) - tip(low(exp), exp));
  // 두 구멍을 모터가 똑같이 돈 만큼(실험 범위 60°)으로 비교한다
  const same = TRUNK.max - TRUNK.expMin;
  const NOTE = `링크: 코 모터는 하나인데 세 마디가 함께 말려요. 모터가 ${same}° 돌 때 코끝은 원래 구멍에서 ${tipTurn(low(false) + same, false)}°, 한 칸 옮긴 구멍에서 ${tipTurn(low(true) + same, true)}° 돌아요.`;

  const v = { trunkUp: false, flap: false, walk: false, hole: false, trunk: TRUNK.rest, ears: EARS.rest };
  const live = { trunk: TRUNK.rest, ears: EARS.rest };
  let flapT = 0, hello = -1, swapT = 0, speed = 0, dist = 0;
  const atRest = (id) => (id === 'trunk' ? low(v.hole) : EARS.rest);

  return {
    title: '',
    get items() {
      return [
        { type: 'toggles', items: [{ id: 'trunkUp', label: '코 말기' }, { id: 'flap', label: '귀 펄럭이기' }] },
        { type: 'toggles', items: [{ id: 'walk', label: '바퀴 굴리기' }, { id: 'hole', label: '막대 구멍 옮기기' }] },
        { type: 'actions', items: [{ id: 'hello', label: '🐘 인사하기', hot: true }] },
        { type: 'note', text: NOTE },
        {
          type: 'bar', id: 'trunk', label: '코', col: 'ca', min: low(v.hole), max: TRUNK.max, step: 1,
          fmt: (x) => { const d = Math.max(low(v.hole), x); return `${Math.round(d - low(v.hole))}° → 끝 ${tipTurn(d, v.hole)}°`; },
        },
        { type: 'bar', id: 'ears', label: '귀', col: 'cb', min: EARS.min, max: EARS.max, step: 1, fmt: (x) => `${Math.round(x)}°` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'hello') { hello = 0; return; }
      if (id === 'trunkUp') { v.trunkUp = !!x; v.trunk = v.trunkUp ? TRUNK.max : atRest('trunk'); hello = -1; return; }
      if (id === 'flap') { v.flap = !!x; flapT = 0; v.ears = EARS.rest; hello = -1; return; }
      if (id === 'walk') { v.walk = !!x; return; }
      if (id === 'hole') {
        const down = v.trunk <= atRest('trunk');
        v.hole = !!x;
        v.trunk = down ? atRest('trunk') : Math.max(v.trunk, atRest('trunk'));
        hello = -1; swapT = 0;
        return 'rebuild';                              // 코 조절바의 범위가 바뀐다
      }
      if (id === 'trunk') { v.trunk = x; v.trunkUp = x >= TRUNK.max - 0.5; hello = -1; }
      if (id === 'ears') { v.ears = x; v.flap = false; hello = -1; }
    },
    update(dt) {
      let moved = false;
      let trunk = v.trunk, ears = v.ears;
      if (v.flap) { flapT += dt; ears = earFlap(flapT); }
      if (hello >= 0) {                                // 인사: 코를 말아 올리고 귀를 두 번 펄럭인 뒤 돌아온다
        hello += dt;
        trunk = TRUNK.max;
        if (hello > 1) ears = earFlap(hello - 1);
        if (hello > 1 + FLAP_PERIOD * 2) hello = -1;
      }
      const swapping = v.hole !== e.getExperiment();
      if (swapping || swapT > 0) {
        trunk = TRUNK.expMin;                          // 두 구멍 모두 되는 자세로 내려온 다음 옮긴다
        if (live.trunk === trunk) {
          swapT += dt;
          if (swapping && swapT > SWAP_HOLD) { e.setExperiment(v.hole); setHighlight(e.pivots.bar2, v.hole); moved = true; }
          if (swapT > SWAP_HOLD * 2) swapT = 0;
        }
      }
      if (live.trunk !== trunk) {
        live.trunk = approach(live.trunk, trunk, TRUNK_SPEED, dt);
        e.setTrunk(live.trunk);
        moved = true;
      }
      if (live.ears !== ears) {
        live.ears = approach(live.ears, ears, EAR_SPEED, dt);
        e.setEars(live.ears);
        moved = true;
      }
      const want = v.walk ? WHEEL_SPEED : 0;
      if (speed !== want) speed += Math.sign(want - speed) * Math.min(Math.abs(want - speed), WHEEL_ACCEL * dt);
      if (speed > 0) {
        dist += speed * dt;
        e.setWheels(dist, dist);
        moved = true;
      }
      return moved;
    },
    live,
    stats: () => [
      ['코 모터', `${Math.round(live.trunk)}°`],
      ['코끝 마디', `${Math.round(tip(live.trunk, e.getExperiment()))}°`],
      ['귀 모터', `${Math.round(live.ears)}°`],
      ['바퀴', `${(speed / 1000).toFixed(2)} m/s`],
    ],
    busy: () => hello >= 0 || v.flap || speed > 0 || swapT > 0 || v.hole !== e.getExperiment(),
    exit() {
      Object.assign(v, { trunkUp: false, flap: false, walk: false, hole: false, trunk: TRUNK.rest, ears: EARS.rest });
      Object.assign(live, { trunk: TRUNK.rest, ears: EARS.rest });
      flapT = swapT = speed = dist = 0;
      hello = -1;
      setHighlight(e.pivots.bar2, false);
      e.reset();
      e.root.rotation.y = 0;
    },
  };
}
