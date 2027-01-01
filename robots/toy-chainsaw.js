import { buildToyChainsaw, EXPLODE } from '../src/toy-chainsaw/assemble.js';
import { SHEETS } from '../src/toy-chainsaw/assembly.js';
import { detailAdapter, ease, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'toy-chainsaw', name: '장난감 전기톱', mods: 8 };

const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ALL_RATE = 0.12;      // 처음부터 끝까지 해 보는 시험은 더 천천히

const SPEED = 410;          // 사슬이 가장 빠를 때 (mm/초). 130rpm 모터에 바로 달린 톱니 휠
const T_UP = 0.8;           // 천천히 출발해서 제 속도가 되기까지 (초)
const T_BRAKE = 0.2;        // 멈춤 발이 눌러 서기까지 (초)
const T_HOLD = 0.3;         // 서보가 멈춤 지레를 들거나 놓는 시간 (초)
const T_PRESS = 0.12;       // 손잡이와 방아쇠가 눌리거나 돌아오는 시간 (초)
const T_PUSH = 0.08;        // 보호판을 밀어 멈춤 발이 내려오는 시간 (초)
const T_TIGHT = 0.9;        // 서보가 사슬을 조이거나 푸는 시간 (초)
const LOOSE = 5;            // 사슬이 느슨할 때 틀이 앞으로 간 거리 (mm)

const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const mix = (a, b, k) => a + (b - a) * k;
/** x를 goal 쪽으로 많아야 step만큼 */
const slew = (x, goal, step) => x + clamp(goal - x, -step, step);

export async function makeAdapter(ctx) {
  const e = await buildToyChainsaw(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();
  const last = (k) => e.order[k][e.order[k].length - 1];
  // 사슬은 마디와 고무를 한 덩어리로 끼운다. 조립도의 부품 이름에 두 수가 모두 나오게 한다
  const chain = e.order['03'].find((h) => h.userData.name.startsWith('사슬'));
  Object.assign(chain.userData, { id: 'saw-chain', name: `톱 사슬 (궤도 ${e.CHAIN.n}마디 + 톱니 고무 29개)` });
  const TURN = 2 * Math.PI * e.CHAIN.r;      // 톱니 휠이 한 바퀴 돌 때 사슬이 가는 거리
  const { RUN, STOP } = e;
  /** 손의 힘(0 놓음 ~ 1 누름)과 지레(0 멈춤 ~ 1 들림), 조임(0 느슨 ~ 1 팽팽)으로 만든 자세 */
  const pose = ({ grip = 1, trig = 1, lift = 1, tight = 1, run = 0 }) => ({
    grip: RUN.grip * grip, trig: RUN.trig * trig,
    lever: mix(STOP.lever, RUN.lever, lift), hold: mix(STOP.hold, RUN.hold, lift),
    pull: RUN.pull * tight, slide: LOOSE * (1 - tight), run,
  });
  let testing = null, apart = 0;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.5, 0.55, -1], fit: 1.6, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'OUT1', label: '뒤 사슬 모터', match: /^뒤 사슬 모터 \(/ },
      { port: 'OUT2', label: '앞 사슬 모터', match: /^앞 사슬 모터 \(/ },
      { port: 'OUT3', label: '멈춤 푸는 서보', match: /^멈춤 푸는 서보/ },
      { port: 'OUT4', label: '사슬 당기는 서보', match: /^사슬 당기는 서보/ },
      { port: 'IN1', label: '방아쇠 (접촉)', match: /^방아쇠 센서 IN1/ },
      { port: 'IN2', label: '앞 손잡이 (접촉)', match: /^앞 손잡이 센서 IN2/ },
      { port: 'IN3', label: '손 보호판 (접촉)', match: /^손 보호판 센서 IN3/ },
      { port: '전원', label: '배터리케이스 → CPU 전원', match: /^배터리 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'chain', afterHolder: last('03'), focusPt: new V3(40, 80, -90),
        name: '★ 사슬 시험: 서보가 틀을 뒤로 당겨 사슬을 조이고, 앞뒤 모터가 함께 사슬을 돌린다', short: '03 · ★ 사슬 시험',
      },
      {
        id: 'engine', afterHolder: last('04'), focusPt: new V3(-15, 80, 20),
        name: '★ 피스톤 시험: 뒤 모터의 반대쪽 축이 크랭크를 돌려 피스톤 둘이 서로 반대로 움직인다', short: '04 · ★ 피스톤 시험',
      },
      {
        id: 'brake', afterHolder: last('05'), focusPt: new V3(20, 130, -120),
        name: '★ 멈춤 시험: 서보가 지레를 놓으면 고무줄이 멈춤 발을 내려 사슬을 세운다', short: '05 · ★ 멈춤 시험',
      },
      {
        id: 'hands', afterHolder: last('07'), focusPt: new V3(0, 130, 60),
        name: '★ 손잡이 시험: 앞 손잡이를 잡으면 누름 띠가, 방아쇠를 당기면 지레가 센서를 누른다', short: '07 · ★ 손잡이 시험',
      },
      {
        id: 'all', afterHolder: last('08'), focusPt: new V3(0, 110, -30),
        name: '★ 전체 시험: 손잡이를 잡고 방아쇠를 당기면 톱이 돌고, 놓으면 바로 멈춘다', short: '08 · ★ 전체 시험',
      },
    ],
    // 고무줄은 부품이 아니므로 조립하는 동안과 분해 보기에서는 감춘다 (규칙 10.9.6)
    onPose(T) { e.showProps(apart < 0.001 && T >= ad.N - 1); },
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      if (testing !== id) e.setAll(RUN);
      testing = id;
      const part = (a, b) => clamp((phase - a) / (b - a), 0, 1);      // 이 시험의 a ~ b 사이
      const there = (a, b) => ease(part(a, b)) - ease(part(1 - b, 1 - a));      // 갔다가 제자리로
      if (id === 'chain') e.setAll(pose({ tight: ease(part(0, 0.25)), run: 4 * TURN * ease(part(0.3, 1)) }));
      if (id === 'engine') e.setAll(pose({ run: 4 * TURN * ease(phase) }));
      if (id === 'brake') e.setAll(pose({ lift: 1 - there(0.45, 0.5), run: 2 * TURN * (ease(part(0, 0.47)) + ease(part(0.55, 1))) }));
      if (id === 'hands') e.setAll(pose({ grip: there(0.05, 0.2), trig: there(0.3, 0.42) }));
      if (id === 'all') {
        // 놓은 자세에서 시작해 잡고, 당기고, 돌고, 놓는다. 마지막에 다시 잡아 조립 자세로 돌아온다
        e.setAll(pose({
          grip: ease(part(0.08, 0.13)) - ease(part(0.84, 0.87)) + ease(part(0.96, 1)),
          trig: ease(part(0.18, 0.22)) - ease(part(0.78, 0.81)) + ease(part(0.96, 1)),
          lift: ease(part(0.22, 0.28)) - ease(part(0.79, 0.83)) + ease(part(0.96, 1)),
          run: 8 * TURN * ease(part(0.28, 0.83)),
        }));
      }
    },
  });
  const { rate, getManual, setExplode } = ad;
  ad.setExplode = (x) => { apart = x; setExplode(x); };
  ad.full.expandByPoint(new V3(0, -60, 0));            // 아래쪽 조작 패널에 톱이 가리지 않게 구도를 올린다
  Object.defineProperty(ad, 'rate', { get: () => (testing === 'all' ? ALL_RATE : testing ? TEST_RATE : rate) });
  let manual = null;
  ad.getManual = () => {
    testing = null;
    e.reset();
    if (!manual) {
      manual = getManual();
      const show = manual.pose;
      manual.pose = (...a) => { e.showProps(false); return show.apply(manual, a); };      // 쪽은 볼 때마다 그리므로 그때마다 감춘다
    }
    return manual;
  };
  ad.fn = sawFn(e, pose);
  return ad;
}

// 기능 조작: 펼침 = 손잡이 잡기 · 방아쇠 당기기 · 보호판 밀기 · 사슬 조이기, 접힘 = 조절바
// 두 손으로 잡아야 돌고 한 손이라도 놓으면 멈춘다. 지금 할 수 없는 버튼은 꺼 둔다
function sawFn(e, pose) {
  const zero = { rate: 0.5, speed: 0, brake: 1, tight: 1 };
  const start = { grip: false, trig: false, chain: true };
  const v = { ...zero, ...start };
  const live = { ...zero };
  const fresh = () => ({ grip: 0, trig: 0, lift: 0, tight: 1, run: 0, speed: 0 });      // 손을 놓고 멈춘 자세
  let s = fresh(), pushed = false, on = false;      // pushed = 보호판이 밀려 멈춤 발이 내려가는 중

  /** 서보가 지레를 들어야 하는가: 두 손으로 잡았을 때만 */
  const go = () => v.grip && v.trig && v.chain;
  const goals = () => ({ grip: +v.grip, trig: +v.trig, lift: +go(), tight: +v.chain });
  const still = () => { const g = goals(); return !go() && s.speed === 0 && Object.keys(g).every((k) => s[k] === g[k]); };

  function step(dt) {
    const g = goals();
    s.grip = slew(s.grip, g.grip, dt / T_PRESS);
    s.trig = slew(s.trig, g.trig, dt / T_PRESS);
    s.tight = slew(s.tight, g.tight, dt / T_TIGHT);
    // 방아쇠가 센서를 누른 다음에 서보가 멈춤 지레를 든다. 놓을 때는 바로
    if (!g.lift || s.trig === 1) s.lift = slew(s.lift, g.lift, dt / (pushed ? T_PUSH : T_HOLD));
    if (s.lift === 0) pushed = false;
    // 모터는 멈춤 발이 다 들린 다음에 돌고, 손을 놓으면 바로 꺼진다
    const full = SPEED * live.rate;
    if (go() && s.lift === 1) s.speed = slew(s.speed, full, (SPEED * dt) / T_UP);
    else s.speed = slew(s.speed, 0, (SPEED * dt) / T_BRAKE);
    s.run = (s.run + s.speed * dt) % (e.CHAIN.n * 2 * Math.PI * e.CHAIN.r);
  }
  function show() {
    e.setAll(pose({ ...s, grip: ease(s.grip), trig: ease(s.trig), lift: ease(s.lift), tight: ease(s.tight) }));
    live.speed = v.speed = s.speed / SPEED;
    live.brake = v.brake = 1 - ease(s.lift);
    live.tight = v.tight = ease(s.tight);
  }
  /** 지금 누를 수 없는 버튼은 흐리게 하고 눌리지 않게 한다 */
  const can = {
    grip: () => true,
    trig: () => v.grip && v.chain && s.tight === 1,
    guard: () => go(),
    chain: () => !v.trig && s.speed === 0 && s.lift === 0,
  };
  function lights() {
    for (const t of document.querySelectorAll('[data-saw]')) {
      const b = t.closest('button'), off = !can[t.dataset.saw]();
      if (b && b.disabled !== off) { b.disabled = off; b.style.opacity = off ? 0.4 : ''; }
    }
  }
  const label = (id, text) => `<span data-saw="${id}">${text}</span>`;
  const percent = (x) => `${Math.round(x * 100)}%`;

  return {
    title: '',
    get items() {
      return [
        { type: 'toggles', items: [{ id: 'grip', label: label('grip', '손잡이 잡기') }, { id: 'trig', label: label('trig', '방아쇠 당기기') }] },
        { type: 'actions', items: [{ id: 'guard', label: label('guard', '보호판 밀어 멈추기'), hot: true }] },
        { type: 'toggles', items: [{ id: 'chain', label: label('chain', '사슬 조이기') }] },
        { type: 'bar', id: 'rate', label: '톱 빠르기', col: 'ca', min: 0.25, max: 1, step: 0.25, fmt: percent },
        { type: 'bar', id: 'speed', label: '지금 빠르기', col: 'cb', min: 0, max: 1, step: 0.01, fmt: percent },
        { type: 'bar', id: 'brake', label: '멈춤 발', col: 'ca', min: 0, max: 1, step: 0.01, fmt: percent },
        { type: 'bar', id: 'tight', label: '사슬 조임', col: 'cb', min: 0, max: 1, step: 0.01, fmt: percent },
      ];
    },
    v,
    set(id, x) {
      if (id === 'rate') { live.rate = x; return; }
      if (id === 'guard') {
        if (!can.guard()) return;
        pushed = true;
        v.trig = false;                                  // 다시 돌리려면 방아쇠를 새로 당긴다
        return 'rebuild';
      }
      if (id in start) {
        if (can[id]()) {
          v[id] = !!x;
          if (id === 'grip' && !x) v.trig = false;
        }
        return 'rebuild';
      }
    },
    update(dt) {
      let rest = Math.min(dt, 0.1);
      const moved = !on || !still();
      on = true;
      while (rest > 1e-9 && !still()) {
        const d = Math.min(1 / 120, rest);
        rest -= d;
        step(d);
      }
      if (moved) show();
      lights();
      return moved;
    },
    live,
    stats: () => [['상태', s.speed > 0 ? '돎' : '멈춤'], ['사슬', v.chain ? '팽팽' : '느슨']],
    busy: () => !go() && !still(),
    exit() {
      Object.assign(v, zero, start);
      Object.assign(live, zero);
      s = fresh();
      pushed = false;
      on = false;
      e.reset();
    },
  };
}
