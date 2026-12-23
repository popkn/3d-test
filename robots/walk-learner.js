import { buildWalkLearner, EXPLODE } from '../src/walk-learner/assemble.js';
import { SHEETS } from '../src/walk-learner/assembly.js';
import { GRID, servo } from '../src/walk-learner/linkage.js';
import { PASS, Scores, TICK, after, along, path } from '../src/walk-learner/learn.js';
import { detailAdapter, ease, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'walk-learner', name: '걸음을 스스로 배우는 로봇', mods: 8 };

const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ALL_RATE = 0.07;      // 마지막 "걷기" 시험은 차례가 많아 더 천천히
const STEP = 1 / 60;        // 한 번에 계산하는 시간 (초)

// 움직이는 시간 (초): 서보 한 칸, 움직인 뒤 기다리기, 어깨 높이 바꾸기, 바퀴 올리고 내리기
const T_MOVE = 0.25, T_WAIT = 0.2, T_HEIGHT = 1.2, T_WHEELS = 1.2;
const BACK_SPEED = 160;     // 바퀴로 되돌아가는 빠르기 (mm/초)
const WHEEL_R = 25;
const FAST = 24;            // "빨리 배우기"의 빠르기 (배)

// 배우기: 처음 동작 수, 더 배울 때의 동작 수, 더 배우는 횟수, 아무 동작이나 하는 비율 [처음, 다시, 가장 적게]
const FIRST = 250, MORE = 100, ROUNDS = 5, EPS = { first: 0.45, again: 0.35, least: 0.05 };
const WARM = 8, WINDOW = 40;                    // 시험: 8번은 재지 않고, 그다음 40번의 평균을 잰다
const SHAKE = 0.2, MISREAD = 0.05;              // 거리의 흔들림(±), 눈금을 하나 잘못 세는 비율
const KEEP = 700;                               // 그래프에 그리는 동작 수
const FOLLOW = 0.8;                             // 화면이 로봇을 따라가는 데 걸리는 시간 (초)
const ROOM = 35;                                // 화면 가운데에서 이보다 멀어지지 않음 (mm)

const HIGH = 0, BACK = GRID.n - 1;              // 팔을 든 자세 (0, 4)
const CENTER = [2, 2];
const mix = (a, b, k) => a + (b - a) * k;
const DEG = Math.PI / 180;

// 마지막 시험: 배운 걸음의 예. 어깨 내리기 · 당기기 · 당기기 · 어깨 올리기 · 뻗기 · 뻗기
const GAIT = [0, 2, 2, 1, 3, 3], GAIT_FROM = [2, 1];

export async function makeAdapter(ctx) {
  const e = await buildWalkLearner(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  // 처음 자세로. reset()은 조립 중에 감춘 부품까지 다시 켜므로 여기서는 쓰지 않는다
  function neutral() {
    e.setX(0);
    e.setSpin(0);
    e.setWheels(0);
    e.setShoulder(0);
    e.setPose(...CENTER);
  }
  // 걷기 시험: 여섯 동작을 두 번 되풀이하고, 팔을 들고 바퀴를 내려 처음 자리로 돌아온다
  function walkOnce(phase) {
    const WALK = 0.6, total = GAIT.length * 2, t = Math.min(phase / WALK, 1) * total;
    let s = GAIT_FROM, x = 0;
    for (let n = 0; n < total; n++) {
      const k = GAIT[n % GAIT.length], to = after(s, k), q = ease(Math.min(1, Math.max(0, t - n)));
      x += along(path(s, k, 0), q);
      if (t < n + 1) { s = [mix(s[0], to[0], q), mix(s[1], to[1], q)]; break; }
      s = to;
    }
    const part = (a, b) => ease(Math.min(1, Math.max(0, (phase - a) / (b - a))));
    const up = part(WALK, 0.68) - part(0.94, 1), drive = part(0.75, 0.88);
    e.setPose(mix(s[0], HIGH, up), mix(s[1], BACK, up));
    e.setWheels(part(0.68, 0.75) - part(0.88, 0.94));
    e.setSpin((x * drive) / WHEEL_R / DEG);
    e.setX(x * (1 - drive));
  }
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.95, 0.42, -0.75], fit: 2.0, minDist: 20 },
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
      { port: 'M3', label: '바퀴 올리기 모터', match: /^바퀴 올리기 모터 M3/ },
      { port: 'M4', label: '어깨 높이 모터', match: /^어깨 높이 모터 M4/ },
      { port: 'OUT1', label: '어깨 서보', match: /^어깨 서보 1 OUT1/ },
      { port: 'OUT2', label: '발 서보', match: /^발 서보 2 OUT2/ },
      { port: 'IN1', label: '왼 거리 센서 (굴림대의 눈금 볼트)', match: /^거리 센서 왼 IN1/ },
      { port: 'IN2', label: '오른 거리 센서 (굴림대의 눈금 볼트)', match: /^거리 센서 오른 IN2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '배터리케이스 1 → CPU 전원', match: /^배터리 1 \(/ },
      { port: '전원', label: '배터리케이스 2 → CPU 전원', match: /^배터리 2 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'wheels', afterHolder: last('03'), focusPt: new V3(0, 45, 20),
        name: '★ 바퀴 시험: 모터 3이 바퀴를 내리고, 두 바퀴가 돈 다음 다시 올린다', short: '03 · ★ 바퀴 시험',
      },
      {
        id: 'height', afterHolder: last('04'), focusPt: new V3(0, 95, 10),
        name: '★ 높이 시험: 모터 4가 나란한 팔을 올렸다가 내린다', short: '04 · ★ 높이 시험',
      },
      {
        id: 'arm', afterHolder: last('06'), focusPt: new V3(0, 80, -80),
        name: '★ 팔 시험: 서보 1이 팔을 들었다 내리고, 서보 2가 발을 당겼다 뻗는다', short: '06 · ★ 팔 시험',
      },
      {
        id: 'all', afterHolder: last('08'), focusPt: new V3(0, 80, -20),
        name: '★ 걷기 시험: 여섯 동작으로 두 번 걷고, 바퀴를 내려 처음 자리로 돌아온다', short: '08 · ★ 걷기 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      if (testing !== id) neutral();
      testing = id;
      const swing = Math.sin(Math.PI * phase) ** 2;     // 갔다가 제자리로
      if (id === 'wheels') {
        const k = Math.min(1, 4 * Math.min(phase, 1 - phase));
        e.setPose(HIGH, BACK);
        e.setWheels(ease(k));
        e.setSpin(360 * ease(Math.min(1, Math.max(0, (phase - 0.25) * 2))));
      }
      if (id === 'height') { e.setPose(HIGH, CENTER[1]); e.setShoulder(swing); }
      if (id === 'arm') e.setPose(2 - 2 * Math.sin(2 * Math.PI * phase), 2 - 2 * Math.sin(4 * Math.PI * phase));
      if (id === 'all') walkOnce(phase);
    },
  });
  const { rate, getManual } = ad;
  ad.full.expandByPoint(new V3(0, -90, 0));             // 아래쪽 조작 패널에 로봇이 가리지 않게 구도를 올린다
  Object.defineProperty(ad, 'rate', { get: () => (testing === 'all' ? ALL_RATE : testing ? TEST_RATE : rate) });
  let manual = null;
  ad.getManual = () => {
    testing = null;
    e.reset();
    return manual ??= getManual();
  };
  ad.fn = learnFn(e);
  return ad;
}

// 기능 조작: 펼침 = 점수표와 그래프 · 배우기 · 빨리 배우기 · 걷기 · 되돌아가기 · 처음부터 · 멈춤 · 어깨 높이 · 처음 점수, 접힘 = 조절바
// 로봇의 프로그램을 실제로 돌린다: 상태마다 함수가 하나 있고, 끝나면 다음 상태의 이름을 돌려준다.
// 로봇이 아는 것은 굴림대의 눈금뿐이고, 정말 나아간 거리는 where에 있다
function learnFn(e) {
  const zero = { rate: 1, arm: servo(...CENTER).a, foot: servo(...CENTER).c, gain: 0 };
  const v = { ...zero, high: '0', first: '600' };
  const live = { ...zero };
  let scores = new Scores(600), count = 0, line = [];   // 점수표, 배운 동작 수, 그래프 [동작마다 나아간 거리]
  let pose = [...CENTER];                               // 지금 자세 칸
  let at = [...CENTER], where = 0, high = 0, wheels = 0, spin = 0, cam = 0;      // 화면에 놓는 값
  let rest = 0;                                         // 아직 한 눈금이 못 된 거리
  let recent = [];                                      // 최근 동작의 눈금
  let todo = null;                                      // 배우는 중: { left, size, eps, round }
  let program = null, task = null, state = 'idle', say = '', wish = null, back = 'idle', fast = false, on = false;

  // ── 한 동작: 남은 시간을 받아 움직이고, 끝나면 true
  const during = (time, f) => { let t = 0; return (dt) => { t = t + dt > time - 1e-6 ? time : t + dt; f(t / time); return t === time; }; };
  const wait = (time) => during(time, () => {});
  /** 동작 k: 서보를 한 칸 움직이고 기다린다. 그동안 센 눈금을 돌려준다 */
  function* act(k) {
    const from = pose, to = after(from, k), way = path(from, k, high), x0 = where, slip = 1 + SHAKE * (2 * Math.random() - 1);
    yield during(T_MOVE, (t) => {
      const q = ease(t);
      at = [mix(from[0], to[0], q), mix(from[1], to[1], q)];
      where = x0 + along(way, q) * slip;
    });
    pose = to;
    yield wait(T_WAIT);
    const gone = rest + where - x0, ticks = Math.round(gone / TICK);
    rest = gone - ticks * TICK;
    const read = ticks + (Math.random() < MISREAD ? (Math.random() < 0.5 ? -1 : 1) : 0);
    recent.push(read);
    if (recent.length > WINDOW) recent.shift();
    return read;
  }
  const mean = () => (recent.length ? (recent.reduce((a, b) => a + b, 0) / recent.length) * TICK : 0);
  const note = () => { line.push(mean()); if (line.length > KEEP) line.shift(); };
  /** 팔을 든다: 위팔부터 올리고 발을 당긴다. 발이 바닥에 없어야 어깨 높이를 바꾸고 바퀴를 내릴 수 있다 */
  function* lift() {
    while (pose[0] !== HIGH) yield* act(1);
    while (pose[1] !== BACK) yield* act(2);
  }
  const lesson = (size, eps, round) => ({ left: size, size, eps, round });

  // ── 로봇의 프로그램: 상태 이름 → 하는 일. 돌려주는 값이 다음 상태
  const STATES = {
    * idle() {
      say = '';
      back = 'idle';
      if (!wish) fast = false;
      while (!wish) yield null;                         // 할 일이 없으면 쉰다
      return 'next';
    },
    // 버튼으로 시킨 일. 높이 바꾸기와 되돌아가기는 끝나면 하던 일로 돌아온다
    * next() {
      const w = wish;
      wish = null;
      if (w === 'learn') { todo ??= count ? lesson(MORE, EPS.again, 1) : lesson(FIRST, EPS.first, 0); return 'learn'; }
      if (w === 'clear') {
        scores = new Scores(+v.first);
        count = 0;
        line = [];
        recent = [];
        todo = null;
        live.gain = v.gain = 0;
        return 'idle';
      }
      return w;
    },
    // 배우기: 동작을 고르고, 움직이고, 나아간 눈금으로 점수를 고친다
    * learn() {
      while (todo.left > 0) {
        say = '배우는 중';
        const eps = Math.max(EPS.least, todo.eps * (1 - (todo.size - todo.left) / (todo.size * 0.75)));
        const from = pose, k = scores.pick(from, eps), ticks = yield* act(k);
        scores.fix(from, k, ticks, pose);
        count++;
        todo.left--;
        note();
        if (wish) { back = 'learn'; return 'next'; }
      }
      return 'test';
    },
    // 시험: 가장 높은 동작만으로 걸어 보고 평균을 잰다. 모자라면 더 배운다
    * test() {
      say = '시험';
      for (let n = 0; n < WARM + WINDOW; n++) {
        if (n === WARM) recent = [];
        yield* act(scores.best(pose));
        note();
        if (wish) { back = 'test'; return 'next'; }
      }
      if (mean() >= PASS) { todo = null; fast = false; return 'walk'; }
      if (todo.round >= ROUNDS) { todo = null; return 'fail'; }
      todo = lesson(MORE, EPS.again, todo.round + 1);
      return 'learn';
    },
    // 걷기: 배운 걸음으로 간다. 최근 40번의 평균이 떨어지면 점수표는 그대로 두고 다시 배운다
    * walk() {
      say = '걷기';
      fast = false;
      for (;;) {
        yield* act(scores.best(pose));
        note();
        if (wish) { back = 'walk'; return 'next'; }
        if (recent.length === WINDOW && mean() < PASS) { todo = lesson(FIRST, count ? EPS.again : EPS.first, 0); return 'learn'; }
      }
    },
    * fail() {
      say = '못 배움';
      fast = false;
      yield wait(2.5);
      return 'idle';
    },
    // 어깨 높이 바꾸기 (모터 4)
    * height() {
      say = '높이 바꾸기';
      yield* lift();
      const from = high, to = +v.high;
      yield during(T_HEIGHT, (t) => { high = t === 1 ? to : mix(from, to, ease(t)); });
      return wish ? 'next' : back;
    },
    // 되돌아가기: 팔을 들고 바퀴를 내려 처음 자리까지 간다 (모터 1 · 2 · 3)
    * home() {
      say = '되돌아가기';
      yield* lift();
      yield during(T_WHEELS, (t) => { wheels = ease(t); });
      const x0 = where, s0 = spin;
      yield during(0.3 + Math.abs(x0) / BACK_SPEED, (t) => { where = x0 * (1 - ease(t)); spin = s0 + (x0 - where) / WHEEL_R / DEG; });
      yield during(T_WHEELS, (t) => { wheels = 1 - ease(t); });
      where = rest = 0;
      return wish ? 'next' : back;
    },
  };
  function* run() { for (;;) state = yield* STATES[state](); }

  // ── 버튼 판: 앱은 버튼을 누를 때만 다시 그리므로, 점수표와 상태 글은 여기서 바로 바꾼다
  const ID = 'wl-learn';
  // 화면에서 로봇의 앞이 오른쪽이라, 발을 당기는 화살표가 왼쪽을 본다. 줄은 위팔(위 ~ 아래), 칸은 발(뒤 ~ 앞)
  const ARROW = ['M0 -5V5M-3.5 1.5L0 5L3.5 1.5', 'M0 5V-5M-3.5 -1.5L0 -5L3.5 -1.5', 'M5 0H-5M-1.5 -3.5L-5 0L-1.5 3.5', 'M-5 0H5M1.5 -3.5L5 0L1.5 3.5'];
  function board() {
    const C = 22, all = scores.q.flat().filter((x) => x !== null), lo = Math.min(...all), hi = Math.max(...all);
    let out = '';
    for (let i = 0; i < GRID.n; i++) for (let j = 0; j < GRID.n; j++) {
      const row = scores.row([i, j]), k = scores.best([i, j]), x = (BACK - j) * C + C / 2 + 1, y = i * C + C / 2 + 1;
      const known = scores.can([i, j]).some((n) => row[n] !== scores.first), here = pose[0] === i && pose[1] === j;
      const good = hi > lo ? (row[k] - lo) / (hi - lo) : 0;
      out += `<rect x="${x - 10}" y="${y - 10}" width="20" height="20" rx="4" fill="${known ? `rgba(47,111,224,${(0.08 + 0.5 * good).toFixed(2)})` : 'rgba(0,0,0,.05)'}"${here ? ' stroke="#e5482d" stroke-width="2"' : ''}/>`;
      out += known ? `<path d="${ARROW[k]}" transform="translate(${x} ${y})" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>` : '';
    }
    // 그래프: 최근 40번의 평균. 점선은 시험을 통과하는 거리
    const X = 122, W = 116, T = 24, H = 86, TOP = 8, y = (d) => T + H - 6 - (Math.min(TOP, Math.max(0, d)) / TOP) * (H - 12), n = Math.max(line.length, 120);
    const every = Math.max(1, Math.floor(line.length / 100));
    const dots = line.map((d, i) => (i % every && i !== line.length - 1 ? '' : `${(X + 4 + (i / (n - 1)) * (W - 8)).toFixed(1)} ${y(d).toFixed(1)}`)).filter(Boolean);
    out += `<text x="${X}" y="14" font-size="12" font-weight="700" fill="currentColor">${count}번</text><text x="${X + W}" y="14" font-size="12" font-weight="700" text-anchor="end" fill="currentColor">${(Math.round(mean() * 10) / 10 || 0).toFixed(1)}mm</text>`;
    out += `<rect x="${X}" y="${T}" width="${W}" height="${H}" rx="6" fill="rgba(0,0,0,.05)"/><path d="M${X + 4} ${y(PASS).toFixed(1)}H${X + W - 4}" stroke="#e5482d" stroke-dasharray="4 3" stroke-width="1.2"/>`;
    if (dots.length > 1) out += `<path d="M${dots.join('L')}" fill="none" stroke="#2f6fe0" stroke-width="1.8" stroke-linejoin="round"/>`;
    return `<svg width="240" height="112" viewBox="0 0 240 112" role="img" aria-label="점수표와 나아간 거리">${out}</svg>`;
  }
  const words = () => (say ? (fast && (state === 'learn' || state === 'test') ? '빨리<br>' : '') + say : '배우기');
  const drawn = {};
  function paint() {
    if (typeof document === 'undefined') return;
    const mark = `${count}|${line.length}|${pose}|${mean()}|${scores.first}|${line[line.length - 1]}`;
    const say1 = words();
    if (drawn.say !== say1) { const el = document.getElementById(`${ID}-say`); if (el) { el.innerHTML = say1; drawn.say = say1; } }
    if (drawn.map !== mark) { const el = document.getElementById(`${ID}-map`); if (el) { el.innerHTML = board(); drawn.map = mark; } }
  }
  const STYLE = `<style>[data-act="map"]{height:128px!important}[data-act="learn"],[data-act="fast"]{padding:0 2px!important}[id^="${ID}"]{display:block;line-height:1.3;text-align:center}[id^="${ID}"] svg{display:block;margin:auto;max-width:100%}</style>`;

  function show() {
    e.setPose(...at);
    e.setShoulder(high);
    e.setWheels(wheels);
    e.setSpin(spin);
    e.setX(where);
    e.root.position.z = cam;                            // 로봇이 멀리 가므로 화면이 천천히 따라간다
    const s = servo(...at);
    live.arm = v.arm = s.a;
    live.foot = v.foot = s.c;
    live.gain = v.gain = mean();
    paint();
  }

  return {
    title: '',
    get items() {
      return [
        { type: 'actions', items: [{ id: 'map', label: `${STYLE}<span id="${ID}-map">${board()}</span>` }] },
        { type: 'actions', items: [{ id: 'learn', label: `<span id="${ID}-say">${words()}</span>`, hot: true }, { id: 'fast', label: '빨리 배우기' }, { id: 'walk', label: '걷기' }] },
        { type: 'actions', items: [{ id: 'home', label: '되돌아가기' }, { id: 'clear', label: '처음부터' }, { id: 'stop', label: '멈춤' }] },
        { type: 'seg', id: 'high', label: '어깨 높이', col: 'ca', options: [['0', '낮게'], ['1', '높게']] },
        { type: 'seg', id: 'first', label: '처음 점수', col: 'cb', options: [['0', '0'], ['600', '600'], ['1200', '1200']] },
        { type: 'bar', id: 'rate', label: '빠르기', col: 'ca', min: 0.5, max: 4, step: 0.5, fmt: (x) => `${(Math.round(x * 2) / 2).toFixed(1)}배` },
        { type: 'bar', id: 'gain', label: '한 동작에', col: 'cb', min: 0, max: 8, step: 0.1, fmt: (x) => `${(Math.round(x * 10) / 10 || 0).toFixed(1)}mm` },
        { type: 'bar', id: 'arm', label: '위팔', col: 'ca', min: servo(BACK, 0).a, max: servo(0, 0).a, step: 0.5, fmt: (x) => `${Math.round(x) || 0}°` },
        { type: 'bar', id: 'foot', label: '발', col: 'cb', min: servo(0, BACK).c, max: servo(0, 0).c, step: 0.5, fmt: (x) => `${Math.round(x) || 0}°` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'arm' || id === 'foot' || id === 'gain' || id === 'map') return;      // 보여 주기만 한다
      if (id === 'rate') { live.rate = x; return; }
      if (id === 'high') { v.high = x; if (state === 'height' || +x !== high) wish = 'height'; return 'rebuild'; }
      if (id === 'first') { v.first = x; wish = 'clear'; return 'rebuild'; }           // 점수표를 새로 채운다
      if (id === 'learn' || id === 'fast') {
        fast = id === 'fast';
        if (state === 'learn' || state === 'test') return;                             // 빠르기만 바꾼다
        wish = 'learn';
        return;
      }
      if (id === 'stop') { if (state !== 'idle') wish = 'idle'; back = 'idle'; return; }
      wish = id;
    },
    update(dt) {
      const t = Math.min(dt, 0.1);
      let left = t * live.rate * (fast && (state === 'learn' || state === 'test') ? FAST : 1), moved = !on;
      if (!on) { on = true; program = run(); task = null; }
      while (left > 1e-9) {
        task ??= program.next().value;
        if (!task) break;                               // 기다리는 중
        const step = Math.min(STEP, left);
        left -= step;
        moved = true;
        if (task(step)) task = null;
      }
      const far = where - cam;
      if (Math.abs(far) > 0.05) {
        cam += far * (1 - Math.exp((-t * live.rate) / FOLLOW));
        cam = Math.min(where + ROOM, Math.max(where - ROOM, cam));
        moved = true;
      }
      if (moved) show(); else paint();
      return moved;
    },
    live,
    stats: () => [
      ['상태', `${state} ${say}`],
      ['배운 동작', `${count}번`],
      ['한 동작에', `${mean().toFixed(1)} mm`],
      ['간 거리', `${Math.round(where)} mm`],
    ],
    busy: () => !!task || state !== 'idle' || !!wish || Math.abs(where - cam) > 0.05,
    exit() {
      Object.assign(v, zero, { high: '0', first: '600' });
      Object.assign(live, zero);
      scores = new Scores(600);
      count = where = high = wheels = spin = cam = rest = 0;
      line = [];
      recent = [];
      pose = [...CENTER];
      at = [...CENTER];
      todo = program = task = wish = null;
      state = back = 'idle';
      say = '';
      fast = on = false;
      e.root.position.z = 0;
      e.reset();
    },
  };
}
