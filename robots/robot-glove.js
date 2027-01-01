import { buildRobotGlove, EXPLODE } from '../src/robot-glove/assemble.js';
import { SHEETS } from '../src/robot-glove/assembly.js';
import { detailAdapter, ease, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'robot-glove', name: '손에 끼는 로봇 장갑', mods: 7 };

const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ALL_RATE = 0.14;      // 잡기와 집기를 이어서 하는 시험, 문 시험은 더 천천히

const T_HAND = 0.9;         // 손가락을 다 접거나 펴는 시간 (초)
const LAG = 0.14;           // 검지와 엄지는 세 손가락보다 조금 늦게 따라온다 (초)
const T_DOOR = 0.8;         // 문 하나 (초. 앞의 절반은 돌림쇠, 뒤의 절반은 문)
const STAGGER = 0.35;       // 다음 문이 움직이기 시작하는 때 (초)

const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const mix = (a, b, k) => a + (b - a) * k;

/** 문 셋이 차례로 열릴 때 t초의 자리 [손목, 팔 앞, 팔 뒤]. 팔 뒤부터 열리고, 닫을 때는 거꾸로 간다 */
const T_DOORS = T_DOOR + 2 * STAGGER;
const doorsAt = (t) => [2, 1, 0].map((n) => clamp((t - STAGGER * n) / T_DOOR, 0, 1));

/**
 * 똑같이 생긴 손가락 넷, 팔 문 둘은 하나씩 끝내지 않고 같은 부품끼리 나란히 조립한다.
 * 그러면 조립도에서 "같은 방법으로 4개"가 한 쪽에 모여 쪽수가 크게 준다.
 * 묶음 = 구조 부품들 + 그 부품을 거는 볼트와 너트. 짝마다 n번째 묶음을 모아 놓는다.
 */
function sideBySide(list, names) {
  const who = (h) => names.findIndex((n) => h.userData.name.startsWith(n));
  const sets = names.map(() => []), first = list.findIndex((h) => who(h) >= 0);
  let prev = null;
  for (const h of list) {
    const k = who(h);
    if (k < 0) continue;
    if (!sets[k].length || (prev && !h.userData.fastener)) sets[k].push([]);
    sets[k][sets[k].length - 1].push(h);
    prev = h.userData.fastener;
  }
  const out = [], most = Math.max(...sets.map((s) => s.length));
  for (let n = most; n > 0; n--) for (const s of sets) out.push(...(s[s.length - n] || []));      // 묶음이 적은 짝은 뒤에서부터 맞춘다
  return [...list.slice(0, first), ...out, ...list.slice(first).filter((h) => who(h) < 0)];
}

export async function makeAdapter(ctx) {
  const e = await buildRobotGlove(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  e.order['02'] = sideBySide(e.order['02'], ['새끼', '약지', '중지', '검지']);
  e.order['07'] = sideBySide(e.order['07'], ['팔 앞', '팔 뒤']);
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null, apart = 0;
  // 조립 자세로. reset()은 조립 중에 감춘 부품까지 다시 켜므로 여기서는 쓰지 않는다
  const neutral = () => e.setAll({ index: 0, others: 0, doors: [0, 0, 0] });
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.8, 0.42, -1], fit: 1.7, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'OUT1', label: '검지와 엄지 서보', match: /^검지 서보 1 \(/ },
      { port: 'OUT2', label: '세 손가락 서보', match: /^세 손가락 서보 2 \(/ },
      { port: 'IN1', label: '집기 단추 (접촉)', match: /^집기 단추 IN1/ },
      { port: 'IN2', label: '잡기 단추 (접촉)', match: /^잡기 단추 IN2/ },
      { port: '전원', label: '배터리케이스 → CPU 전원', match: /^배터리 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'fingers', afterHolder: last('03'), focusPt: new V3(0, 190, -30),
        name: '★ 손가락 시험: 서보 1과 2가 봉을 앞으로 보내면 네 손가락이 마디마다 접힌다', short: '03 · ★ 손가락 시험',
      },
      {
        id: 'pinch', afterHolder: last('04'), focusPt: new V3(-60, 140, 0),
        name: '★ 집기 시험: 서보 1 하나로 검지와 엄지가 함께 움직여 끝이 만난다', short: '04 · ★ 집기 시험',
      },
      {
        id: 'buttons', afterHolder: last('06'), focusPt: new V3(-20, 150, 0),
        name: '★ 단추 시험: 잡기 단추는 손가락을 모두 접고, 집기 단추는 검지와 엄지만 접는다', short: '06 · ★ 단추 시험',
      },
      {
        id: 'doors', afterHolder: last('07'), focusPt: new V3(0, 110, 140),
        name: '★ 문 시험: 돌림쇠를 풀어 팔 밑의 문 셋을 차례로 열고, 다시 닫아 잠근다', short: '07 · ★ 문 시험',
      },
    ],
    // 고무줄은 부품이 아니므로 조립하는 동안과 분해 보기에서는 감춘다 (규칙 10.9.6)
    onPose(T) { e.showProps(apart < 0.001 && T >= ad.N - 1); },
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      if (testing !== id) neutral();
      testing = id;
      const swing = Math.sin(Math.PI * phase) ** 2;     // 갔다가 제자리로
      const half = Math.sin(2 * Math.PI * phase) ** 2;  // 한 번에 두 번
      if (id === 'fingers') e.setAll({ index: e.GRAB_AT * swing, others: swing });
      if (id === 'pinch') e.setIndex(swing);
      if (id === 'buttons') e.setAll(phase < 0.5 ? { index: e.GRAB_AT * half, others: half } : { index: half, others: 0 });
      if (id === 'doors') e.setAll({ doors: doorsAt(T_DOORS * clamp(1.3 - Math.abs(2.6 * phase - 1.3), 0, 1)) });
    },
  });
  const { rate, getManual, setExplode } = ad;
  ad.setExplode = (x) => { apart = x; setExplode(x); };
  ad.full.expandByPoint(new V3(0, -60, 0));            // 아래쪽 조작 패널에 바닥이 가리지 않게 구도를 올린다
  Object.defineProperty(ad, 'rate', { get: () => (testing === 'buttons' || testing === 'doors' ? ALL_RATE : testing ? TEST_RATE : rate) });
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
  ad.fn = gloveFn(e);
  return ad;
}

// 기능 조작: 펼침 = 잡기 · 집기 · 펴기 · 팔 문 열기, 접힘 = 조절바
// 지금 할 수 없는 버튼은 꺼 둔다. 문은 손을 편 채로만 열고, 손가락은 문을 잠근 다음에 움직인다
function gloveFn(e) {
  const zero = { rate: 1, index: 0, others: 0, door: 0 };
  const start = { open: false };
  const v = { ...zero, ...start };
  const live = { ...zero };
  const GOAL = { grab: [e.GRAB_AT, 1], pinch: [1, 0], flat: [0, 0] };      // [검지와 엄지, 세 손가락]
  let hand = [0, 0], doorT = 0;                             // 지금 자세. doorT = 문을 연 시간 (초)
  let task = null, state = 'flat', on = false;

  /** 손가락을 지금 자리에서 name의 자리로. 두 서보가 부드럽게 출발하고 멈춘다 */
  function move(name) {
    const from = [...hand], to = GOAL[name];
    let t = 0;
    state = name;
    return (dt) => {
      t += dt;
      hand = [LAG, 0].map((lag, i) => mix(from[i], to[i], ease(clamp((t - lag) / T_HAND, 0, 1))));
      return t >= T_HAND + LAG;
    };
  }
  const doors = (to) => (dt) => { doorT = clamp(doorT + Math.sign(to - doorT) * dt, 0, T_DOORS); return doorT === to; };

  function show() {
    const d = doorsAt(doorT).map(ease);
    e.setAll({ index: hand[0], others: hand[1], doors: d });
    live.index = v.index = hand[0];
    live.others = v.others = hand[1];
    live.door = v.door = (d[0] + d[1] + d[2]) / 3;
  }
  /** 지금 누를 수 없는 버튼은 흐리게 하고 눌리지 않게 한다 */
  const locked = () => !v.open && doorT === 0;
  const can = {
    grab: () => locked() && state !== 'grab',
    pinch: () => locked() && state !== 'pinch',
    flat: () => locked() && state !== 'flat',
    open: () => state === 'flat' && !task,
  };
  function lights() {
    for (const s of document.querySelectorAll('[data-glove]')) {
      const b = s.closest('button'), off = !can[s.dataset.glove]();
      if (b && b.disabled !== off) { b.disabled = off; b.style.opacity = off ? 0.4 : ''; }
    }
  }
  const label = (id, text) => `<span data-glove="${id}">${text}</span>`;
  const percent = (x) => `${Math.round(x * 100)}%`;

  return {
    title: '',
    get items() {
      return [
        { type: 'actions', items: [{ id: 'grab', label: label('grab', '잡기'), hot: true }, { id: 'pinch', label: label('pinch', '집기') }, { id: 'flat', label: label('flat', '펴기') }] },
        { type: 'toggles', items: [{ id: 'open', label: label('open', '팔 문 열기') }] },
        { type: 'bar', id: 'rate', label: '빠르기', col: 'ca', min: 0.5, max: 4, step: 0.5, fmt: (x) => `${(Math.round(x * 2) / 2).toFixed(1)}배` },
        { type: 'bar', id: 'index', label: '검지와 엄지', col: 'cb', min: 0, max: 1, step: 0.01, fmt: percent },
        { type: 'bar', id: 'others', label: '세 손가락', col: 'ca', min: 0, max: 1, step: 0.01, fmt: percent },
        { type: 'bar', id: 'door', label: '팔 문', col: 'cb', min: 0, max: 1, step: 0.01, fmt: percent },
      ];
    },
    v,
    set(id, x) {
      if (id === 'rate') { live.rate = x; return; }
      if (id === 'open') {
        if (can.open() && v.open !== !!x) { v.open = !!x; task = doors(x ? T_DOORS : 0); }
        return 'rebuild';
      }
      if (can[id]?.()) task = move(id);
    },
    update(dt) {
      let rest = Math.min(dt, 0.1) * live.rate;
      const moved = !on || !!task;
      on = true;
      while (task && rest > 1e-9) {
        const step = Math.min(1 / 60, rest);
        rest -= step;
        if (task(step)) task = null;
      }
      if (moved) show();
      lights();
      return moved;
    },
    live,
    stats: () => [['상태', state], ['문', v.open ? '열림' : '잠금']],
    busy: () => !!task,
    exit() {
      Object.assign(v, zero, start);
      Object.assign(live, zero);
      hand = [0, 0];
      doorT = 0;
      task = null;
      state = 'flat';
      on = false;
      e.reset();
    },
  };
}
