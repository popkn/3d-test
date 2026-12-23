import { buildWarehouseSorter, EXPLODE } from '../src/warehouse-sorter/assemble.js';
import { SHEETS } from '../src/warehouse-sorter/assembly.js';
import { GOAL, move, tally, WAYS } from '../src/warehouse-sorter/plan.js';
import { LIFT, SHELF, TOP, cell, stand } from '../src/warehouse-sorter/linkage.js';
import { detailAdapter, ease, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'warehouse-sorter', name: '창고 정리하는 로봇', mods: 8 };

const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ALL_RATE = 0.07;      // 마지막 "상자 옮기기" 시험은 차례가 많아 더 천천히
const STEP = 1 / 60;        // 한 번에 계산하는 시간 (초)

// 움직이는 시간 (초): 통로 끝에서 끝까지, 180° 돌기, 포크를 맨 아래에서 맨 위까지, 끝까지 뻗기
const T_DRIVE = 0.9, T_TURN = 0.9, T_LIFT = 1.1, T_FORK = 0.55;
const T_PUSH = 0.3;         // 멈춤턱에 닿은 뒤 약하게 더 미는 시간
const T_SENSE = 0.2;        // 멈추고 색을 읽기까지
const T_THINK = 1.2;        // 찾아본 배치의 수를 세어 보이는 시간
const MIX = 4;              // "섞기"를 한 번 누르면 옮기는 횟수
const SHORT = 0.2;          // 실험: 포크가 이만큼만 뻗어 상자 밑에 못 들어간다

// 상자: 색의 글자와 색 센서가 읽는 값 [빨강, 파랑]
const COLOR = ['Y', 'Y', 'W', 'W', 'B'];
const SEE = { '.': [8, 8], Y: [78, 30], W: [85, 82], B: [15, 62] };
const NOISE = 6;            // 읽을 때마다 흔들리는 값
const GLITCH = 0.01;        // 가끔 엉뚱한 값이 나오는 비율. 세 번 읽어 가운데 값을 쓰면 걸러진다
const PAINT = { Y: ['#f6b62a', '#c98a08'], W: ['#ffffff', '#8d8a84'], B: ['#2f6fe0', '#1d4ea8'] };

const mix = (a, b, k) => a + (b - a) * k;
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
/** 포크에 실린 상자의 자리. 아직 레일에 발이 닿아 있으면 레일이 받친다 */
const resting = (held, c) => (held[1] > c[1] ? held : c);

export async function makeAdapter(ctx) {
  const e = await buildWarehouseSorter(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();
  const last = (k) => e.order[k][e.order[k].length - 1];
  const HOME_BOXES = e.get().boxes;
  let testing = null;
  // 처음 자세로. reset()은 조립 중에 감춘 부품까지 다시 켜므로 여기서는 쓰지 않는다
  function neutral() {
    e.setFork(0);
    e.setLift(0);
    e.setTurn(0);
    e.setDrive(0);
    e.setBox(0, HOME_BOXES[0]);
  }
  // 마지막 시험: 1층 왼쪽 뒤의 상자를 꺼내 2층 오른쪽 빈칸에 넣는다
  function carryOne(phase) {
    const t = phase * 10, k = (a, b) => ease(clamp((t - a) / (b - a), 0, 1));
    const A = cell(0), B = cell(5);
    e.setFork(k(0, 1.2) - k(2, 3.2) + k(6.8, 8) - k(8.8, 10));
    e.setLift(e.LEVEL[0][1] * k(1.2, 2) + (TOP - e.LEVEL[0][1]) * k(3.2, 4.8) - (TOP - e.LEVEL[1][0]) * k(8, 8.8));
    e.setTurn(180 * k(4.8, 6.8));
    e.setBox(0, t < 1.2 ? A : t < 2 ? resting(e.held(), A) : t < 8 ? e.held() : t < 8.8 ? resting(e.held(), B) : B);
  }
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.62, 0.62, -1], fit: 1.85, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '왼 바퀴 모터', match: /^왼 바퀴 모터 M1/ },
      { port: 'M2', label: '오른 바퀴 모터', match: /^오른 바퀴 모터 M2/ },
      { port: 'M3', label: '포크 모터', match: /^포크 모터 M3/ },
      { port: 'OUT1', label: '승강 서보', match: /^승강 서보 1 OUT1/ },
      { port: 'OUT2', label: '돌리기 서보', match: /^돌리기 서보 2 OUT2/ },
      { port: 'IN1', label: '접촉 센서 (상자가 실렸는지)', match: /^접촉 센서 IN1/ },
      { port: 'IN2', label: '색 센서 (칸에 놓인 상자)', match: /^색 센서 IN2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '배터리케이스 1 → CPU 전원', match: /^배터리 1 \(/ },
      { port: '전원', label: '배터리케이스 2 → CPU 전원', match: /^배터리 2 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'drive', afterHolder: last('04'), focusPt: new V3(0, LIFT + 40, 0),
        name: '★ 달리기 시험: 두 바퀴가 통로를 앞 멈춤턱까지 갔다가 돌아온다', short: '04 · ★ 달리기 시험',
      },
      {
        id: 'lift', afterHolder: last('05'), focusPt: new V3(0, LIFT + 110, 0),
        name: '★ 승강 시험: 서보 1이 받침을 80 올렸다가 내린다', short: '05 · ★ 승강 시험',
      },
      {
        id: 'turn', afterHolder: last('06'), focusPt: new V3(0, LIFT + 130, 0),
        name: '★ 돌리기 시험: 서보 2가 받침을 반 바퀴 돌렸다가 되돌린다', short: '06 · ★ 돌리기 시험',
      },
      {
        id: 'fork', afterHolder: last('07'), focusPt: new V3(-30, LIFT + 150, 0),
        name: '★ 포크 시험: 모터 3이 포크를 선반 속으로 뻗었다가 당긴다', short: '07 · ★ 포크 시험',
      },
      {
        id: 'all', afterHolder: last('08'), focusPt: new V3(0, LIFT + 180, 0),
        name: '★ 상자 옮기기 시험: 1층 상자를 꺼내 맞은편 2층 빈칸에 넣는다', short: '08 · ★ 상자 옮기기 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      if (testing !== id) neutral();
      testing = id;
      const swing = Math.sin(Math.PI * phase) ** 2;     // 갔다가 제자리로
      if (id === 'drive') e.setDrive(swing);
      if (id === 'lift') e.setLift(TOP * swing);
      if (id === 'turn') e.setTurn(180 * swing);
      if (id === 'fork') e.setFork(swing);
      if (id === 'all') carryOne(phase);
    },
  });
  const { rate, getManual } = ad;
  ad.full.expandByPoint(new V3(0, -190, 0));            // 아래쪽 조작 패널에 바닥이 가리지 않게 구도를 올린다
  Object.defineProperty(ad, 'rate', { get: () => (testing === 'all' ? ALL_RATE : testing ? TEST_RATE : rate) });
  let manual = null;
  ad.getManual = () => {
    testing = null;
    e.reset();
    return manual ??= getManual();
  };
  ad.fn = sortFn(e);
  return ad;
}

// 기능 조작: 펼침 = 여섯 칸 · 정리하기 · 한 번만 · 섞기 · 멈춤 · 차례 찾기 · 놓치기, 접힘 = 조절바
// 로봇의 프로그램을 실제로 돌린다: 상태마다 함수가 하나 있고, 끝나면 다음 상태의 이름을 돌려준다.
// 로봇이 아는 것은 mem(읽어서 기억한 배치)과 두 센서의 값뿐이고, 상자가 정말 어디 있는지는 where에 있다
function sortFn(e) {
  const zero = { rate: 1, high: 0, turn: 0, reach: 0 };
  const v = { ...zero, way: 'short', slip: '0' };
  const live = { ...zero };
  const START = [0, 3, 1, 4, 2];                        // 상자마다 처음에 놓인 칸
  const now = { drive: 0, lift: 0, turn: 0, fork: 0 };
  const sums = {};                                      // 차례 찾는 방법 → 모든 배치를 정리해 본 결과
  let where = [...START];                               // 상자 → 칸 (포크에 실려 있으면 −1)
  let held = null, mem = null, steps = [], done = 0, tries = 0, slips = 0;
  let program = null, task = null, state = 'idle', say = '', job = null, wish = null, stop = false;
  let on = false;

  const boxAt = (n) => where.indexOf(n);
  const put = (i, p) => e.setBox(i, p);
  const carry = () => { if (held !== null) put(held, e.held()); };

  // ── 한 동작: 남은 시간을 받아 움직이고, 끝나면 true
  const during = (time, f) => { let t = 0; return (dt) => { t = t + dt > time - 1e-6 ? time : t + dt; f(ease(t / time), t / time); return t === time; }; };
  const rest = (time) => during(time, () => {});
  const motor = (id, set, to, time, more = carry) => {
    const from = now[id];
    return during(Math.max(0.01, time), (k) => { now[id] = mix(from, to, k); set(now[id]); more(); });
  };
  const fork = (to) => motor('fork', e.setFork, to, T_FORK * Math.abs(to - now.fork));
  const lift = (to, more) => motor('lift', e.setLift, to, 0.1 + T_LIFT * Math.abs(to - now.lift) / TOP, more);
  /** 칸 앞에 선다: 포크를 당긴 채로만 달리고, 돌고, 층을 바꾼다 */
  function* go(s, full) {
    const x = s.x < 0 ? 0 : 1, h = e.LEVEL[s.floor][full ? 1 : 0];
    if (now.fork !== 0) yield fork(0);
    if (now.drive !== x) { yield motor('drive', e.setDrive, x, T_DRIVE); yield rest(T_PUSH); }
    if (now.turn !== s.turn) yield motor('turn', e.setTurn, s.turn, 0.1 + T_TURN * Math.abs(s.turn - now.turn) / 180);
    if (Math.abs(now.lift - h) > 1e-6) yield lift(h);
  }

  // ── 센서
  const shake = (x) => (Math.random() < GLITCH ? Math.random() * 100 : x + (Math.random() * 2 - 1) * NOISE);
  const middle = (x) => [shake(x), shake(x), shake(x)].sort((a, b) => a - b)[1];
  /** 색 센서: 지금 마주 보는 칸을 세 번 읽어 가운데 값을 쓰고, 가장 가까운 색을 고른다 */
  function sense() {
    const front = [0, 1, 2, 3, 4, 5].find((n) => { const s = e.lookAt(n); return (s.x < 0 ? 0 : 1) === now.drive && s.turn === now.turn && e.LEVEL[s.floor][0] === now.lift; });
    const i = boxAt(front), real = SEE[i < 0 ? '.' : COLOR[i]], got = real.map(middle);
    return Object.entries(SEE).map(([c, w]) => [c, Math.hypot(w[0] - got[0], w[1] - got[1])]).reduce((a, b) => (b[1] < a[1] ? b : a))[0];
  }
  /** 접촉 센서: 포크를 다 당겼을 때 실린 상자가 단추를 민다 */
  const touched = () => held !== null && now.fork === 0;
  function* look(n) {
    yield* go(e.lookAt(n));
    yield rest(T_SENSE);
    return sense();
  }
  const status = (word) => { say = job.kind === 'tap' || job.kind === 'one' ? word : `${job.kind === 'mix' ? '섞기' : word}<br>${steps.length}번 남음`; };
  /** 섞는 차례: 방금 옮긴 상자는 다시 옮기지 않는다. 정리하는 데 세 번 넘게 걸리는 배치가 나올 때까지 고른다 */
  function shuffle(from) {
    for (;;) {
      const out = [];
      let s = from;
      while (out.length < MIX) {
        const b = s.indexOf('.'), can = [0, 1, 2, 3, 4, 5].filter((n) => n !== b && n !== out[out.length - 1]?.[1]), a = can[Math.floor(Math.random() * can.length)];
        out.push([a, b]);
        s = move(s, a, b);
      }
      if (WAYS.short(s).steps.length >= 3) return out;
    }
  }

  // ── 로봇의 프로그램: 상태 이름 → 하는 일. 돌려주는 값이 다음 상태
  const STATES = {
    * idle() {
      job = null;
      steps = [];
      stop = false;
      for (;;) {
        if (wish) {
          job = wish;
          wish = null;
          slips = +v.slip;
          done = 0;
          say = '';
          return mem && job.kind !== 'sort' ? 'think' : 'read';      // 배치를 이미 알면 바로 시작
        }
        yield null;                                     // 할 일이 없으면 쉰다
      }
    },
    // 읽기: 1층 낮게, 뒤 멈춤턱에서 시작해 여섯 칸의 색을 읽는다. 노랑 2 · 흰색 2 · 파랑 1 · 빈칸 1이어야 한다
    * read() {
      for (let k = 0; k < 2; k++) {
        const got = [];
        say = k ? '다시 읽기' : '색 읽기';
        for (const n of [0, 3, 4, 1, 2, 5]) { got[n] = yield* look(n); if (stop) return 'idle'; }
        const s = got.join('');
        if ([...s].sort().join('') === [...GOAL].sort().join('')) { mem = s; return 'think'; }
      }
      say = '못 읽음';
      yield rest(1.5);
      return 'idle';
    },
    // 계산: 지금 배치에서 옮길 차례를 정한다
    * think() {
      if (job.kind === 'tap') {
        steps = [[job.n, mem.indexOf('.')]];
        return mem[job.n] === '.' ? 'idle' : 'take';
      }
      if (job.kind === 'mix' || (mem === GOAL && !done)) {      // 이미 정리된 창고면 섞은 다음에 정리한다
        const then = job.kind === 'mix' ? job.then : job.kind;
        steps = shuffle(mem);
        job = { kind: 'mix', then };
        return 'take';
      }
      if (mem === GOAL) return 'end';
      const { steps: way, looked } = WAYS[v.way](mem);
      yield during(T_THINK, (k) => { say = `생각하기<br>${Math.max(1, Math.round(looked * k))}가지`; });
      steps = job.kind === 'one' ? way.slice(0, 1) : way;
      if (stop) return 'idle';
      return 'take';
    },
    // 꺼내기: 칸 앞에 서서 낮게 뻗고, 10 들고, 당긴다
    * take() {
      const [a] = steps[0], s = stand(a), i = boxAt(a), c = cell(a), [low, high] = e.LEVEL[s.floor];
      status(tries ? '다시 꺼내기' : '꺼내기');
      yield* go(s, false);
      const miss = slips > 0;
      if (miss) slips--;
      yield fork(miss ? SHORT : 1);                     // 실험: 덜 뻗으면 돌기가 상자 밑에 못 들어간다
      yield lift(high, () => { if (!miss) put(i, resting(e.held(), c)); });
      if (!miss) { held = i; where[i] = -1; }
      yield fork(0);
      return 'check';
    },
    // 확인 1: 접촉 센서가 눌렸는지. 아니면 다시 꺼내고, 세 번이면 처음부터 다시 읽는다
    * check() {
      status('확인');
      yield rest(0.3);
      if (touched()) { tries = 0; return 'give'; }
      yield lift(e.LEVEL[stand(steps[0][0]).floor][0]);
      if (++tries < 3) return stop ? 'idle' : 'take';
      tries = 0;
      return 'read';
    },
    // 넣기: 빈칸 앞에 서서 든 채 뻗고, 10 내리고, 당긴다
    * give() {
      const b = steps[0][1], s = stand(b), i = held, c = cell(b);
      status('넣기');
      yield* go(s, true);
      yield fork(1);
      held = null;
      yield lift(e.LEVEL[s.floor][0], () => put(i, resting(e.held(), c)));
      put(i, c);
      where[i] = b;
      yield fork(0);
      return 'sure';
    },
    // 확인 2: 접촉 센서가 떨어졌는지 보고, 색 센서를 돌려 그 칸의 색을 읽는다
    * sure() {
      const [a, b] = steps[0], want = mem[a];
      status('확인');
      let ok = false;
      for (let k = 0; k < 2 && !ok; k++) ok = !touched() && (yield* look(b)) === want;
      if (!ok) return 'read';                           // 다르면 처음부터 다시 읽고 계산한다
      mem = move(mem, a, b);
      done++;
      steps.shift();
      if (stop) return 'idle';
      if (steps.length) return 'take';
      if (job.kind === 'mix' && job.then) { job = { kind: job.then }; return 'think'; }
      return job.kind === 'sort' ? 'end' : 'idle';
    },
    // 끝: 여섯 칸을 한 번 더 읽는다. 목표가 아니면 다시 계산한다
    * end() {
      say = '다시 보기';
      for (const n of [5, 2, 0, 3, 4, 1]) {
        if ((yield* look(n)) !== GOAL[n]) return stop ? 'idle' : 'read';
        if (stop) return 'idle';
      }
      say = '정리 끝';
      yield rest(2.5);
      return 'idle';
    },
  };
  function* run() { for (;;) state = yield* STATES[state](); }

  // ── 버튼 판: 앱은 버튼을 누를 때만 다시 그리므로, 상자의 색과 상태 글은 여기서 바로 바꾼다
  const ID = 'wh-sorter';
  const mark = (n) => {
    const i = boxAt(n), from = steps[0]?.[0] === n, to = steps[0]?.[1] === n;
    if (i >= 0) { const [f, s] = PAINT[COLOR[i]]; return `<svg width="26" height="26" viewBox="0 0 26 26"><rect x="3" y="3" width="20" height="20" rx="4" fill="${f}" stroke="${from ? '#e5482d' : s}" stroke-width="${from ? 3 : 1.4}"/></svg>`; }
    return to ? '<svg width="26" height="26" viewBox="0 0 26 26"><rect x="3" y="3" width="20" height="20" rx="4" fill="none" stroke="#e5482d" stroke-width="2" stroke-dasharray="4 3"/></svg>' : '';
  };
  const drawn = {};
  function paint() {
    if (typeof document === 'undefined') return;
    const want = { say: state === 'idle' ? '정리하기' : say || '정리하기' };
    for (let n = 0; n < 6; n++) want[n] = mark(n);
    for (const [k, x] of Object.entries(want)) {
      if (drawn[k] === x) continue;
      const el = document.getElementById(`${ID}-${k}`);
      if (el) { el.innerHTML = x; drawn[k] = x; }
    }
  }
  const spot = (k, x) => { drawn[k] = x; return `<span id="${ID}-${k}">${x}</span>`; };
  const STYLE = `<style>[data-act="sort"]{padding:0 2px!important}[id^="${ID}"]{display:block;line-height:1.35;text-align:center}[id^="${ID}"] svg{display:block}</style>`;
  // 화면에서 보는 쪽에 맞춘 순서: 위 줄이 2층, 화면의 왼쪽이 오른쪽 선반
  const row = (list) => ({ type: 'actions', items: list.map((n) => ({ id: `c${n}`, label: spot(n, mark(n)) })) });

  function show() {
    live.high = v.high = now.lift;
    live.turn = v.turn = now.turn;
    live.reach = v.reach = e.pose().fork.v - 15;
    paint();
  }

  return {
    title: '',
    get items() {
      const t = sums[v.way] ??= tally(v.way);
      return [
        row([5, 3, 4]), row([2, 0, 1]),
        { type: 'actions', items: [{ id: 'sort', label: STYLE + spot('say', state === 'idle' ? '정리하기' : say || '정리하기'), hot: true }, { id: 'one', label: '한 번만' }, { id: 'mix', label: '섞기' }, { id: 'stop', label: '멈춤' }] },
        { type: 'seg', id: 'way', label: `차례 찾기 (평균 ${t.mean.toFixed(1)}번, 최대 ${t.max}번)`, wide: true, options: [['short', '가장 짧게'], ['near', '눈앞만 보기']] },
        { type: 'seg', id: 'slip', label: '상자 놓치기', wide: true, options: [['0', '0번'], ['1', '1번'], ['3', '3번']] },
        { type: 'bar', id: 'rate', label: '빠르기', col: 'ca', min: 0.5, max: 4, step: 0.5, fmt: (x) => `${(Math.round(x * 2) / 2).toFixed(1)}배` },
        { type: 'bar', id: 'high', label: '포크 높이', col: 'cb', min: 0, max: 80, step: 1, fmt: (x) => `${Math.round(x)}mm` },
        { type: 'bar', id: 'turn', label: '포크 방향', col: 'ca', min: 0, max: 180, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'reach', label: '뻗은 길이', col: 'cb', min: 0, max: 60, step: 1, fmt: (x) => `${Math.round(x)}mm` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'high' || id === 'turn' || id === 'reach') return;      // 보여 주기만 한다
      if (id === 'rate') { live.rate = x; return; }
      if (id === 'way') { v.way = x; return 'rebuild'; }                 // 다음에 생각할 때부터
      if (id === 'slip') { v.slip = x; slips = +x; return 'rebuild'; }
      if (id === 'stop') { if (state !== 'idle') stop = true; wish = null; return; }      // 옮기던 상자는 넣고 멈춘다
      const next = id[0] === 'c' ? { kind: 'tap', n: +id.slice(1) } : { kind: id };
      if (next.kind === 'tap' && (boxAt(next.n) < 0 || state !== 'idle')) return;
      if (state !== 'idle') stop = true;                // 하던 상자까지만 옮기고 새 일을 시작한다
      wish = next;
    },
    update(dt) {
      let left = Math.min(dt, 0.1) * live.rate, moved = !on;
      if (!on) { on = true; program = run(); task = null; }
      while (left > 1e-9) {
        task ??= program.next().value;
        if (!task) break;                               // 기다리는 중
        const step = Math.min(STEP, left);
        left -= step;
        moved = true;
        if (task(step)) task = null;
      }
      if (moved) show(); else paint();
      return moved;
    },
    live,
    stats: () => [
      ['상태', `${state} ${say}`],
      ['칸', [0, 1, 2, 3, 4, 5].map((n) => { const i = boxAt(n); return i < 0 ? '.' : COLOR[i]; }).join('')],
      ['옮긴 상자', `${done}번`],
    ],
    busy: () => !!task || state !== 'idle' || !!wish,
    exit() {
      Object.assign(v, zero, { way: 'short', slip: '0' });
      Object.assign(live, zero);
      Object.assign(now, { drive: 0, lift: 0, turn: 0, fork: 0 });
      where = [...START];
      held = mem = program = task = job = wish = null;
      steps = [];
      done = tries = slips = 0;
      state = 'idle';
      say = '';
      on = stop = false;
      e.reset();
    },
  };
}
