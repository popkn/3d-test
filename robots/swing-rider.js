import { buildSwingRider, EXPLODE } from '../src/swing-rider/assemble.js';
import { SHEETS } from '../src/swing-rider/assembly.js';
import { AXLE, LIMB, SWING_MAX } from '../src/swing-rider/linkage.js';
import { DT, HALVES, Swing, born, liftFor, next, score, sorted } from '../src/swing-rider/ride.js';
import { detailAdapter, ease, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'swing-rider', name: '그네 타는 로봇', mods: 9 };

const DEG = Math.PI / 180;
const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const GOOD = [0, 0, 2, 6];  // 마지막 "그네 타기" 시험에서 쓰는 몸놀림 (4096가지 가운데 가장 높이 오름)

const T_BRAKE = 0.6;        // 멈추개를 내리거나 올리는 시간 (초)
const T_STILL = 1;          // 센서가 이만큼 바뀌지 않으면 멈춘 것으로 본다
const T_READY = 0.6;        // 다리와 윗몸을 뒤로 하고 기다리는 시간
const LATE = 0.4;           // 몸을 움직이는 때가 흔들리는 정도 (1/8 칸)
const MISREAD = 0.03;       // 높이를 재는 센서의 오차
const TRY_TIME = 0.22;      // 빨리 배우기: 한 번 타는 계산을 이 시간마다 한다 (초)
const STUCK = 10;           // 이만큼 세대가 지나도 더 높아지지 않으면 그만 배운다

const clamp = (x, a, b) => Math.max(a, Math.min(b, x));

/** 계산한 움직임대로 그네, 다리, 윗몸, 몸의 높이, 멈추개를 놓는다 */
function place(e, s) {
  e.setSwing(s.th / DEG);
  e.setLeg(s.q1 / DEG);
  e.setTorso(s.q2 / DEG);
  e.setLift(liftFor(s.u));
  e.setBrake(ease(s.brake));
}
/** 다리와 윗몸을 곧게 편 처음 모습 */
function rested(use) {
  const s = new Swing(use);
  s.q1 = s.q2 = s.aim1 = s.aim2 = 0;
  return s;
}

/** 마지막 시험: 45°까지 타고 멈추개로 서는 것을 계산해 두고 차례로 보인다 */
function record() {
  const s = rested(), list = [], keep = () => list.push({ th: s.th, q1: s.q1, q2: s.q2, u: s.u, brake: s.brake });
  let n = 0;
  const run = (time, f = () => {}) => { for (let t = 0; t < time; t += DT) { f(t / time); s.step(); if (n++ % 20 === 0) keep(); } };
  s.ready();
  run(T_READY);
  s.start(GOOD, 45 * DEG);
  while (!s.ride.over) run(0.02);
  s.ready();
  run(T_BRAKE, (k) => { s.brake = k; });
  for (let t = 0; t < 8 && (s.w || t < 1); t += 0.1) run(0.1);
  s.aim1 = s.aim2 = 0;
  run(T_BRAKE);
  run(T_BRAKE, (k) => { s.brake = 1 - k; });
  return list;
}

export async function makeAdapter(ctx) {
  const e = await buildSwingRider(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null, film = null;
  // 처음 자세로. reset()은 조립 중에 감춘 부품까지 다시 켜므로 여기서는 쓰지 않는다
  const neutral = () => { e.setSwing(0); e.setLeg(0); e.setTorso(0); e.setLift(0); e.setBrake(0); };
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [1, 0.34, -0.55], fit: 1.6, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '몸 올리기 모터 왼', match: /^몸 올리기 모터 M1/ },
      { port: 'M2', label: '몸 올리기 모터 오른', match: /^몸 올리기 모터 M2/ },
      { port: 'M3', label: '멈추개 모터', match: /^멈추개 모터 M3/ },
      { port: 'OUT1', label: '다리 서보', match: /^다리 서보 1/ },
      { port: 'OUT2', label: '윗몸 서보', match: /^윗몸 서보 2/ },
      { port: 'IN1', label: '높이 센서 1 (흰 판을 지나는 빠르기)', match: /^높이 센서 IN1/ },
      { port: 'IN2', label: '높이 센서 2 (흰 판을 지나는 빠르기)', match: /^높이 센서 IN2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '배터리케이스 1 → CPU 전원', match: /^다리 배터리 1 \(/ },
      { port: '전원', label: '배터리케이스 2 → CPU 전원', match: /^윗몸 배터리 2 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'swing', afterHolder: last('04'), focusPt: new V3(0, AXLE - 60, 0),
        name: '★ 그네 시험: 막대를 손으로 밀어 그네가 가볍게 흔들리는지 본다', short: '04 · ★ 그네 시험',
      },
      {
        id: 'lift', afterHolder: last('06'), focusPt: new V3(0, 165, 0),
        name: '★ 몸 올리기 시험: 모터 1과 2가 앉은 몸을 올렸다가 내린다', short: '06 · ★ 몸 올리기 시험',
      },
      {
        id: 'limbs', afterHolder: last('07'), focusPt: new V3(0, 165, 0),
        name: '★ 몸놀림 시험: 서보 1이 다리를 차고, 서보 2가 윗몸을 젖힌다', short: '07 · ★ 몸놀림 시험',
      },
      {
        id: 'brake', afterHolder: last('08'), focusPt: new V3(50, 70, 0),
        name: '★ 멈추개 시험: 모터 3이 고무를 바닥 판까지 내렸다가 올린다', short: '08 · ★ 멈추개 시험',
      },
      {
        id: 'all', afterHolder: last('09'), focusPt: new V3(0, 200, 0),
        name: '★ 그네 타기 시험: 스스로 몸을 움직여 45도까지 오르고 멈추개로 선다', short: '09 · ★ 그네 타기 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      if (testing !== id) neutral();
      testing = id;
      const wave = Math.sin(2 * Math.PI * phase), swing = Math.sin(Math.PI * phase) ** 2;
      if (id === 'swing') e.setSwing(35 * wave);
      if (id === 'lift') e.setLift(swing);
      if (id === 'limbs') { e.setLeg(LIMB.legMax * wave); e.setTorso(LIMB.torsoMax * wave); }
      if (id === 'brake') e.setBrake(swing);
      if (id === 'all') { film ??= record(); place(e, film[Math.min(film.length - 1, Math.floor(phase * film.length))]); }
    },
  });
  const { rate, getManual } = ad;
  for (const z of [-285, 285]) ad.full.expandByPoint(new V3(0, 120, z));      // 가장 높이 흔들릴 때의 다리까지 넣는다
  ad.full.expandByPoint(new V3(0, -290, 0));            // 아래쪽 조작 패널에 바닥이 가리지 않게 구도를 올린다
  Object.defineProperty(ad, 'rate', { get: () => (testing === 'all' ? 1 / ((film ??= record()).length * 20 * DT) : testing ? TEST_RATE : rate) });
  let manual = null;
  ad.getManual = () => {
    testing = null;
    e.reset();
    return manual ??= getManual();
  };
  ad.fn = rideFn(e);
  return ad;
}

// 기능 조작: 펼침 = 몸놀림 표와 그래프 · 한 번 타기 · 한 세대 · 빨리 배우기 · 가장 잘하는 것 · 처음부터 · 멈춤 · 쓰는 몸놀림 · 목표, 접힘 = 조절바
// 로봇의 프로그램을 실제로 돌린다: 상태마다 함수가 하나 있고, 끝나면 다음 상태의 이름을 돌려준다
function rideFn(e) {
  const zero = { rate: 1, swing: 0, leg: 0, torso: 0 };
  const parts = { leg: true, back: true, up: true };
  const v = { ...zero, goal: '45', useLeg: true, useBack: true, useUp: true };
  const live = { ...zero };
  const use = { ...parts };
  let body = rested(use);
  let list = born(), gen = 1, line = [], top = 0, since = 0;      // 여덟 가지 몸놀림, 세대, 세대마다 가장 높은 각, 지금까지 가장 높은 각, 높아지지 않은 세대
  let met = false, miss = 0;                            // 목표에 닿은 적이 있는지, 뽐내다 못 닿은 횟수
  let program = null, task = null, state = 'idle', say = '', wish = null, mode = 'idle', on = false;
  let fast = false, wait = 0, cur = -1;                 // 빨리 배우는 중, 다음 계산까지 남은 시간, 지금 타는 몸놀림

  const goal = () => +v.goal;
  const todo = () => list.findIndex((x) => x.h === null);
  const best = () => sorted(list)[0];
  // 움직임 계산을 이어 가는 동작: 끝나면 true
  const until = (f) => () => { body.step(); return f(); };
  const during = (time, f = () => {}) => { let t = 0; return until(() => { t += DT; f(Math.min(1, t / time)); return t >= time; }); };
  const read = (angle) => angle * (1 + MISREAD * (2 * Math.random() - 1));

  /** 탄 결과를 적는다. 여덟을 다 탔으면 잘한 차례로 세우고 그래프에 넣는다 */
  function mark(x, ride) {
    x.a = read(ride.last / DEG);
    x.h = score(x.a, goal(), ride.n);
    if (todo() >= 0) return;
    list = sorted(list);
    const high = Math.max(...list.map((y) => y.a));
    line.push(high);
    since = high > top + 0.5 ? 0 : since + 1;
    top = Math.max(top, high);
    if (list[0].h >= 23) met = true;
  }
  /** 다음에 탈 몸놀림의 번호. 다 탔으면 다음 세대를 만든다 */
  function turnTo() {
    if (todo() < 0) { list = next(list); gen++; }
    return todo();
  }
  const learned = () => todo() < 0 && (list[0].h >= 23 || since >= STUCK);

  // ── 로봇의 프로그램: 상태 이름 → 하는 일. 돌려주는 값이 다음 상태
  const STATES = {
    * idle() {
      say = '';
      mode = 'idle';
      while (!wish) yield null;                         // 할 일이 없으면 쉰다
      return 'next';
    },
    * next() {
      mode = wish;
      wish = null;
      miss = 0;
      return 'still';
    },
    // 세우기: 멈추개를 내리고, 센서가 1초 동안 안 바뀌면 올린다. 그동안 다리와 윗몸을 처음 자리로 한다
    * still() {
      say = '세우기';
      const end = mode === 'idle';
      body.ready();
      if (end) body.aim1 = body.aim2 = 0;
      if (Math.abs(body.th) > 0.03 || Math.abs(body.w) > 0.1) {
        yield during(T_BRAKE, (k) => { body.brake = k; });
        let still = 0, t = 0;
        yield until(() => { t += DT; still = body.w ? 0 : still + DT; return still >= T_STILL || t > 10; });
        yield during(T_BRAKE, (k) => { body.brake = 1 - k; });
      } else yield during(T_READY);
      if (wish) return 'next';
      return end ? 'idle' : 'ride';
    },
    // 타기: 유전자대로 24번 흔든다. 목표에 닿으면 바로 그만둔다
    * ride() {
      const show = mode === 'best';
      if (show && todo() === 0 && !fast) mode = 'one';  // 아직 아무것도 안 타 봤으면 하나를 타 본다
      while (fast && !best().h && best().h !== 0) yield during(0.05);      // 첫 계산을 기다린다
      if (mode !== 'best') cur = turnTo();
      const x = mode === 'best' ? best() : list[cur];
      body.start(x.g, goal() * DEG, LATE);
      const r = body.ride;
      yield until(() => { say = `타기<br>${r.n}/${HALVES}`; return r.over || !!wish; });
      cur = -1;
      if (wish) { body.ready(); return 'next'; }
      if (mode === 'best') {
        miss = r.last >= goal() * DEG ? 0 : miss + 1;
        if (met && miss >= 3 && !fast) { miss = 0; mode = 'again'; }       // 세 번 이어서 못 닿으면 한 세대를 더 배운다
        return 'still';
      }
      mark(x, r);
      if (mode === 'again' && todo() < 0) mode = 'best';
      else if (mode === 'one' || (mode === 'gen' && todo() < 0)) mode = 'idle';
      return 'still';
    },
  };
  function* run() { for (;;) state = yield* STATES[state](); }

  /** 빨리 배우기: 화면의 로봇이 지금까지 가장 잘한 몸놀림으로 타는 동안, 같은 움직임 계산으로 나머지를 차례로 타 본다 */
  function hurry(dt) {
    wait -= dt;
    if (wait > 0) return false;
    wait = TRY_TIME;
    if (learned()) { fast = false; miss = 0; return true; }
    cur = turnTo();
    const s = new Swing(use);
    s.start(list[cur].g, goal() * DEG, LATE);
    while (!s.ride.over) s.step();
    mark(list[cur], s.ride);
    return true;
  }
  function clear() {
    list = born();
    gen = 1;
    line = [];
    top = since = miss = 0;
    met = fast = false;
    cur = -1;
  }

  // ── 버튼 판: 앱은 버튼을 누를 때만 다시 그리므로, 표와 상태 글은 여기서 바로 바꾼다
  const ID = 'sw-ride';
  function board() {
    const X = 30, C = 15, ROWS = ['다리', '윗몸', '올림', '내림'];
    const text = (x, y, s, size = 11, anchor = 'middle', more = '') => `<text x="${x}" y="${y}" font-size="${size}" font-weight="700" text-anchor="${anchor}" fill="currentColor"${more}>${s}</text>`;
    let out = ROWS.map((s, k) => text(0, 32 + k * C, s, 11, 'start')).join('');
    out += text(0, 14, `${gen}세대`, 12, 'start') + text(260, 14, `${Math.round(Math.max(top, ...list.map((x) => x.a ?? 0)))}°`, 12, 'end');
    list.forEach((x, i) => {
      const at = X + i * C;
      x.g.forEach((g, k) => {
        out += `<rect x="${at + 0.75}" y="${21 + k * C}" width="13.5" height="13.5" rx="3" fill="rgba(47,111,224,${(0.08 + 0.07 * g).toFixed(2)})"/>` + text(at + 7.5, 31.5 + k * C, g, 10);
      });
      // 점수 막대: 목표에 닿으면 진하게
      if (x.h !== null) { const t = clamp(x.a / goal(), 0.04, 1) * 24; out += `<rect x="${at + 2.5}" y="${(110 - t).toFixed(1)}" width="10" height="${t.toFixed(1)}" rx="2" fill="${x.h >= 23 ? '#2f9e5b' : '#9bb8ee'}"/>`; }
      if (i === cur) out += `<rect x="${at}" y="20" width="15" height="91" rx="4" fill="none" stroke="#e5482d" stroke-width="1.8"/>`;
    });
    // 그래프: 세대마다 가장 높이 오른 각. 점선은 목표
    const L = 162, W = 98, T = 21, H = 90, y = (a) => T + H - 5 - (Math.min(50, a) / 50) * (H - 10), n = Math.max(line.length, 10), at = (i) => (L + 6 + (i / (n - 1)) * (W - 12)).toFixed(1);
    out += `<rect x="${L}" y="${T}" width="${W}" height="${H}" rx="6" fill="rgba(0,0,0,.05)"/><path d="M${L + 4} ${y(goal()).toFixed(1)}H${L + W - 4}" stroke="#e5482d" stroke-dasharray="4 3" stroke-width="1.2"/>`;
    if (line.length > 1) out += `<path d="M${line.map((a, i) => `${at(i)} ${y(a).toFixed(1)}`).join('L')}" fill="none" stroke="#2f6fe0" stroke-width="1.8" stroke-linejoin="round"/>`;
    if (line.length) out += `<circle cx="${at(line.length - 1)}" cy="${y(line[line.length - 1]).toFixed(1)}" r="2.6" fill="#2f6fe0"/>`;
    return `<svg width="260" height="112" viewBox="0 0 260 112" role="img" aria-label="몸놀림 표와 세대마다 오른 각">${out}</svg>`;
  }
  const words = () => (fast ? '배우는 중' : say || '한 번 타기');
  const drawn = {};
  function paint() {
    if (typeof document === 'undefined') return;
    const map = `${gen}|${cur}|${line.length}|${goal()}|${list.map((x) => `${x.g.join('')}${x.h}`)}`, now = words();
    if (drawn.say !== now) { const el = document.getElementById(`${ID}-say`); if (el) { el.innerHTML = now; drawn.say = now; } }
    if (drawn.map !== map) { const el = document.getElementById(`${ID}-map`); if (el) { el.innerHTML = board(); drawn.map = map; } }
  }
  const STYLE = `<style>[data-act="map"]{height:128px!important}[data-act="one"],[data-act="fast"],[data-act="best"]{padding:0 2px!important}[id^="${ID}"]{display:block;line-height:1.3;text-align:center}[id^="${ID}"] svg{display:block;margin:auto;max-width:100%}</style>`;

  function show() {
    place(e, body);
    live.swing = v.swing = body.th / DEG;
    live.leg = v.leg = body.q1 / DEG;
    live.torso = v.torso = body.q2 / DEG;
    paint();
  }

  const angle = (x) => `${Math.round(x) || 0}°`;
  return {
    title: '',
    get items() {
      return [
        { type: 'actions', items: [{ id: 'map', label: `${STYLE}<span id="${ID}-map">${board()}</span>` }] },
        { type: 'actions', items: [{ id: 'one', label: `<span id="${ID}-say">${words()}</span>`, hot: true }, { id: 'gen', label: '한 세대' }, { id: 'fast', label: '빨리 배우기' }] },
        { type: 'actions', items: [{ id: 'best', label: '최고로 타기' }, { id: 'clear', label: '처음부터' }, { id: 'stop', label: '멈춤' }] },
        { type: 'toggles', items: [{ id: 'useLeg', label: '다리' }, { id: 'useBack', label: '윗몸' }, { id: 'useUp', label: '올리기' }] },
        { type: 'seg', id: 'goal', label: '목표', wide: true, options: [['30', '30°'], ['40', '40°'], ['45', '45°']] },
        { type: 'bar', id: 'rate', label: '빠르기', col: 'ca', min: 0.5, max: 4, step: 0.5, fmt: (x) => `${(Math.round(x * 2) / 2).toFixed(1)}배` },
        { type: 'bar', id: 'swing', label: '그네', col: 'cb', min: -SWING_MAX, max: SWING_MAX, step: 1, fmt: angle },
        { type: 'bar', id: 'leg', label: '다리', col: 'ca', min: -LIMB.legMax, max: LIMB.legMax, step: 1, fmt: angle },
        { type: 'bar', id: 'torso', label: '윗몸', col: 'cb', min: -LIMB.torsoMax, max: LIMB.torsoMax, step: 1, fmt: angle },
      ];
    },
    v,
    set(id, x) {
      if (id === 'map' || id === 'swing' || id === 'leg' || id === 'torso') return;      // 보여 주기만 한다
      if (id === 'rate') { live.rate = x; return; }
      if (id === 'goal' || id.startsWith('use')) {      // 조건이 바뀌면 처음부터 다시 배운다
        v[id] = x;
        Object.assign(use, { leg: v.useLeg, back: v.useBack, up: v.useUp });
        clear();
        if (state !== 'idle') wish = 'idle';
        return 'rebuild';
      }
      if (id === 'clear') { clear(); if (state !== 'idle') wish = 'idle'; return 'rebuild'; }
      if (id === 'stop') { fast = false; if (state !== 'idle') wish = 'idle'; return; }
      if (id === 'fast') {
        if (fast) return;
        if (learned()) { list = next(list); gen++; since = 0; }            // 이미 다 배웠으면 한 세대 더
        fast = true;
        wait = 0;
        if (mode !== 'best') wish = 'best';
        return;
      }
      fast = false;
      cur = -1;
      wish = id;
    },
    update(dt) {
      const t = Math.min(dt, 0.1);
      let left = t * live.rate + (this.rest ?? 0), moved = !on;
      if (!on) { on = true; program = run(); task = null; }
      if (fast && hurry(t)) moved = true;
      while (left >= DT) {
        task ??= program.next().value;
        if (!task) { left = 0; break; }                 // 기다리는 중
        left -= DT;
        moved = true;
        if (task()) task = null;
      }
      this.rest = left;
      if (moved) show(); else paint();
      return moved;
    },
    live,
    stats: () => [
      ['상태', `${state} ${mode} ${say}`],
      ['세대', `${gen}`],
      ['가장 높은 각', `${top.toFixed(1)}°`],
      ['그네', `${(body.th / DEG).toFixed(1)}°`],
    ],
    busy: () => !!task || state !== 'idle' || !!wish || fast,
    exit() {
      Object.assign(v, zero, { goal: '45', useLeg: true, useBack: true, useUp: true });
      Object.assign(live, zero);
      Object.assign(use, parts);
      clear();
      body = rested(use);
      program = task = wish = null;
      state = mode = 'idle';
      say = '';
      on = false;
      e.reset();
    },
  };
}
