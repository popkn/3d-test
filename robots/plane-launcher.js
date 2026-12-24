import { buildPlaneLauncher, EXPLODE } from '../src/plane-launcher/assemble.js';
import { SHEETS } from '../src/plane-launcher/assembly.js';
import { CRANK0, rocker } from '../src/plane-launcher/linkage.js';
import { detailAdapter, ease, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'plane-launcher', name: '종이비행기 날리는 로봇', mods: 10 };

const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ALL_RATE = 0.12;      // 마지막 "쏘기" 시험은 차례가 많아 더 천천히

const PLANES = 4;           // 한 번에 싣는 비행기
const HOLD = 48;            // 접촉 센서가 눌려 멈추는 크랭크 각 (조립 자세에서 돈 각)
const FRONT = 260;          // 쏜 다음 막대가 앞에서 기다리는 크랭크 각
const REACH = 150;          // 비행기의 홈이 여기까지 오면 판을 떠난다 (판의 앞 끝, mm)
const AWAY = 2500;          // 이만큼 멀어지면 감춘다 (mm)
const PULL_SPEED = 150, SHOT_SPEED = 190;       // 크랭크 (°/초)
const LIFT_SPEED = 90;                          // 승강기 (mm/초)
const T_AIM = 0.6;                              // 힘과 방향 바꾸기 (초)
const FLY = [700, 1150];                        // 가장 약할 때와 셀 때 비행기의 빠르기 (화면 속 mm/초. 잘 보이게 실제보다 느리다)
const POWER = [['0', '약하게'], ['7.5', '중간'], ['15', '세게']];
const AIM = [['18', '왼쪽'], ['0', '앞'], ['-18', '오른쪽']];

const mix = (a, b, k) => a + (b - a) * k;
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));

export async function makeAdapter(ctx) {
  const e = await buildPlaneLauncher(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null, apart = 0;
  // 조립 자세로. reset()은 조립 중에 감춘 부품까지 다시 켜므로 여기서는 쓰지 않는다
  function neutral() {
    e.setAll({ crank: 0, force: 7.5, rack: 1, turn: 0 });
    for (let i = 0; i < PLANES; i++) e.setPlane(i, 'shelf');
  }
  // 마지막 시험: 당기고, 한 대 내리고, 겨누고, 쏜다
  function shootOnce(phase) {
    const t = phase * 8, k = (a, b) => ease(clamp((t - a) / (b - a), 0, 1)), line = (a, b) => clamp((t - a) / (b - a), 0, 1);
    const aim = k(2, 2.8) - k(5.2, 6);
    e.setAll({
      crank: HOLD * k(0, 1) + (FRONT - HOLD) * line(3.4, 4.6) + (360 - FRONT) * k(5.2, 6),
      rack: mix(1, e.rackFor(0), k(1.2, 1.7) - k(6.2, 6.7)), force: 7.5 + 6 * aim, turn: 9 * aim,
    });
    const far = Math.max(0, t - 3.44) * 1500;
    e.setPlane(0, far === 0 || t > 6.7 ? 'shelf' : far < 1600 ? { f: e.BAND.wall + far, h: e.DECK } : null);
  }
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.62, 0.42, -1], fit: 1.7, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '당기기 모터 왼', match: /^당기기 모터 왼 M1/ },
      { port: 'M2', label: '당기기 모터 오른', match: /^당기기 모터 오른 M2/ },
      { port: 'M3', label: '승강기 모터 왼', match: /^승강기 모터 왼 M3/ },
      { port: 'M4', label: '승강기 모터 오른', match: /^승강기 모터 오른 M4/ },
      { port: 'OUT1', label: '힘 서보', match: /^힘 서보 1/ },
      { port: 'OUT2', label: '좌우 서보', match: /^좌우 서보 2/ },
      { port: 'IN1', label: '당김 센서 (접촉)', match: /^당김 센서 IN1/ },
      { port: 'IN2', label: '칸 센서 (적외선)', match: /^칸 센서 IN2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '배터리케이스 1 → CPU 전원', match: /^배터리 1 \(/ },
      { port: '전원', label: '배터리케이스 2 → CPU 전원', match: /^배터리 2 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'pull', afterHolder: last('04'), focusPt: new V3(0, 170, -50),
        name: '★ 당기기 시험: 모터 1과 2가 크랭크를 돌려 막대를 뒤로 당겼다가 앞으로 보낸다', short: '04 · ★ 당기기 시험',
      },
      {
        id: 'force', afterHolder: last('06'), focusPt: new V3(0, 180, -60),
        name: '★ 힘 조절 시험: 서보 1이 고무줄 기둥 두 개를 앞뒤로 옮긴다', short: '06 · ★ 힘 조절 시험',
      },
      {
        id: 'rack', afterHolder: last('08'), focusPt: new V3(0, 200, 110),
        name: '★ 승강기 시험: 모터 3과 4가 비행기 받침 네 칸을 내렸다가 올린다', short: '08 · ★ 승강기 시험',
      },
      {
        id: 'turn', afterHolder: last('09'), focusPt: new V3(0, 100, 0),
        name: '★ 좌우 시험: 서보 2가 돌림판을 왼쪽과 오른쪽으로 돌린다', short: '09 · ★ 좌우 시험',
      },
      {
        id: 'all', afterHolder: last('10'), focusPt: new V3(0, 170, -20),
        name: '★ 쏘기 시험: 앞에 사람이 없는지 보고, 비행기 한 대를 내려 고무줄로 쏜다', short: '10 · ★ 쏘기 시험',
      },
    ],
    // 고무줄과 비행기는 부품이 아니므로 조립하는 동안과 분해 보기에서는 감춘다 (규칙 10.9.6)
    onPose(T) { e.showProps(apart < 0.001 && T >= ad.N - 1); },
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      if (testing !== id) neutral();
      testing = id;
      const swing = Math.sin(Math.PI * phase) ** 2;     // 갔다가 제자리로
      if (id === 'pull') e.setCrank(360 * phase);
      if (id === 'force') e.setForce(7.5 + 7.5 * Math.sin(2 * Math.PI * phase));
      if (id === 'rack') e.setRack(1 - swing);
      if (id === 'turn') e.setTurn(e.TURN.max * Math.sin(2 * Math.PI * phase));
      if (id === 'all') shootOnce(phase);
    },
  });
  const { rate, getManual, setExplode } = ad;
  ad.setExplode = (x) => { apart = x; setExplode(x); };
  ad.full.expandByPoint(new V3(0, -150, 0));            // 아래쪽 조작 패널에 바닥이 가리지 않게 구도를 올린다
  Object.defineProperty(ad, 'rate', { get: () => (testing === 'all' ? ALL_RATE : testing ? TEST_RATE : rate) });
  let manual = null;
  ad.getManual = () => {
    testing = null;
    e.reset();
    if (!manual) {
      manual = getManual();
      const { pose } = manual;
      manual.pose = (...a) => { e.showProps(false); return pose.apply(manual, a); };      // 쪽은 볼 때마다 그리므로 그때마다 감춘다
    }
    return manual;
  };
  ad.fn = shootFn(e);
  return ad;
}

// 기능 조작: 펼침 = 쏘기 · 다시 싣기 · 힘 · 방향, 접힘 = 조절바
// 로봇은 늘 다음 한 대를 당겨 놓고 기다린다. 네 대를 다 쏘면 "다시 싣기"나 "쏘기"를 누를 때 새로 싣는다
function shootFn(e) {
  const zero = { rate: 1, pull: 0, force: 7.5, turn: 0 };
  const start = { power: '7.5', aim: '0' };
  const v = { ...zero, ...start };
  const live = { ...zero };
  let crank = 0, rack = 1, force = 7.5, turn = 0;            // 지금 자세
  let next = 0;                                              // 다음에 쏠 비행기
  let program = null, task = null, state = 'pull', wish = null, on = false;

  // ── 한 동작: 남은 시간을 받아 움직이고, 끝나면 true
  const during = (time, f = () => {}) => { let t = 0; return (dt) => { t = t + dt > time - 1e-6 ? time : t + dt; f(t / time); return t === time; }; };
  const toCrank = (to) => { const from = crank; return during((to - from) / PULL_SPEED, (k) => { crank = mix(from, to, k); }); };
  const toRack = (to) => { const from = rack; return during(Math.max(0.05, (Math.abs(to - from) * e.RACK.travel) / LIFT_SPEED), (k) => { rack = mix(from, to, ease(k)); }); };
  const aimed = () => force === +v.power && turn === +v.aim;
  const toAim = () => { const a = [force, turn], b = [+v.power, +v.aim]; return during(T_AIM, (k) => { force = mix(a[0], b[0], ease(k)); turn = mix(a[1], b[1], ease(k)); }); };

  /** 쏘기: 막대가 판 밑으로 숨어 고무줄이 놓이면 비행기가 나간다. 그동안 크랭크는 앞까지 돈다 */
  function fire() {
    const speed = mix(...FLY, force / 15), wall = e.BAND.wall;
    let far = 0, gone = false;
    return (dt) => {
      crank = Math.min(FRONT, crank + SHOT_SPEED * dt);
      gone ||= rocker(CRANK0 + crank).a < -e.BAND.release;     // 그전에는 손가락에 걸려 있다
      if (!gone) return false;
      far += speed * dt;
      const f = wall + far, out = Math.max(0, f - REACH) / 1000;      // 판을 떠난 거리 (m)
      const away = f > AWAY;
      e.setPlane(next, away ? null : { f, h: e.DECK - 60 * out * out, pitch: -7 * out });
      return away && crank === FRONT;
    };
  }

  function* run() {
    for (;;) {
      if (next === PLANES || wish === 'refill') {             // 끝까지 올려 새로 싣는다
        state = 'refill';
        wish = wish === 'refill' ? null : wish;
        yield toRack(1);
        for (next = 0; next < PLANES; next++) e.setPlane(next, 'shelf');
        next = 0;
        yield during(0.4);
      }
      state = 'pull';
      if (crank >= FRONT) crank -= 360;
      if (crank < HOLD) yield toCrank(HOLD);                  // 접촉 센서가 눌릴 때까지
      yield toRack(e.rackFor(next));                          // 적외선 센서가 다음 칸을 볼 때까지
      state = 'ready';
      while (!wish || !aimed()) yield aimed() ? null : toAim();
      if (wish === 'refill') continue;
      wish = null;
      state = 'shoot';
      yield fire();
      next++;
      state = 'empty';
      while (next === PLANES && !wish) yield aimed() ? null : toAim();
    }
  }

  function show() {
    e.setAll({ crank, force, rack, turn });
    live.pull = v.pull = e.rocker().a;
    live.force = v.force = force;
    live.turn = v.turn = -turn;                               // 조절바에서도 왼쪽이 왼쪽
  }

  const side = (x) => (Math.abs(x) < 0.5 ? '0°' : `${x < 0 ? '왼' : '오른'} ${Math.round(Math.abs(x))}°`);
  return {
    title: '',
    get items() {
      return [
        { type: 'actions', items: [{ id: 'shoot', label: '쏘기', hot: true }, { id: 'refill', label: '다시 싣기' }] },
        { type: 'seg', id: 'power', label: '고무줄 힘', wide: true, options: POWER },
        { type: 'seg', id: 'aim', label: '방향', wide: true, options: AIM },
        { type: 'bar', id: 'rate', label: '빠르기', col: 'ca', min: 0.5, max: 4, step: 0.5, fmt: (x) => `${(Math.round(x * 2) / 2).toFixed(1)}배` },
        { type: 'bar', id: 'pull', label: '당기는 막대', col: 'cb', min: -30, max: 33, step: 0.5, fmt: (x) => `${Math.round(x) || 0}°` },
        { type: 'bar', id: 'force', label: '고무줄 힘', col: 'ca', min: 0, max: 15, step: 0.1, fmt: (x) => `${Math.round((x / 15) * 100)}%` },
        { type: 'bar', id: 'turn', label: '방향', col: 'cb', min: -18, max: 18, step: 0.1, fmt: side },
      ];
    },
    v,
    set(id, x) {
      if (id === 'rate') live.rate = x;
      if (id === 'power' || id === 'aim') { v[id] = String(x); return 'rebuild'; }
      if (id === 'refill' && !(next === 0 && state !== 'shoot')) wish = 'refill';      // 이미 네 대가 다 있으면 할 일이 없다
      if (id === 'shoot' && state !== 'shoot' && wish !== 'refill') wish = 'shoot';
    },
    update(dt) {
      let rest = Math.min(dt, 0.1) * live.rate, moved = !on;
      if (!on) { on = true; program = run(); task = null; }
      while (rest > 1e-9) {
        task ??= program.next().value;
        if (!task) break;                               // 기다리는 중
        const step = Math.min(1 / 60, rest);
        rest -= step;
        moved = true;
        if (task(step)) task = null;
      }
      if (moved) show();
      return moved;
    },
    live,
    stats: () => [['상태', state], ['남은 비행기', `${PLANES - next}`]],
    busy: () => !!task || !!wish,
    exit() {
      Object.assign(v, zero, start);
      Object.assign(live, zero);
      crank = turn = next = 0;
      rack = 1;
      force = 7.5;
      program = task = wish = null;
      on = false;
      state = 'pull';
      e.reset();
    },
  };
}
