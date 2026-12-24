import { buildRpsPlayer, EXPLODE } from '../src/rps-player/assemble.js';
import { SHEETS } from '../src/rps-player/assembly.js';
import { FLAG, HAND, arm, CRANK0 } from '../src/rps-player/linkage.js';
import { HANDS, Habit, PEOPLE, TABLES, result } from '../src/rps-player/habit.js';
import { detailAdapter, ease, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'rps-player', name: '가위바위보 배우는 로봇', mods: 11 };

const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ALL_RATE = 0.08;      // 마지막 "가위바위보" 시험은 차례가 많아 더 천천히
const STEP = 1 / 60;        // 한 번에 계산하는 시간 (초)

// 손 모양: [검지와 중지, 약지와 새끼, 엄지]. 0 접음 ~ 1 폄
const SHAPE = [[1, 0, 0], [0, 0, 0], [1, 1, 1]];
const ROCK = SHAPE[1];

// 움직이는 시간 (초): 팔 한 번 흔들기, 손 펴고 접기, 단추 누르기, 깃발, 결과 보기
const T_SHAKE = 0.46, T_HAND = 0.6, T_PRESS = 0.2, T_FLAG = 0.5, T_LOOK = 0.8;
const SHAKES = 3;
const MANY = 100, EACH = 0.06;                  // "100판 하기": 판 수와 한 판을 계산하는 시간 (초)
const WINDOW = 20;                              // 이긴 비율을 재는 판 수
const KEEP = 200;                               // 그래프에 그리는 판 수

const mix = (a, b, k) => a + (b - a) * k;
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));

export async function makeAdapter(ctx) {
  const e = await buildRpsPlayer(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  // 조립 자세로. reset()은 조립 중에 감춘 부품까지 다시 켜므로 여기서는 쓰지 않는다
  function neutral() {
    e.setHand(1, 1, 0);
    e.setShake(0);
    e.setFlag(0);
    for (const i of [1, 2, 3]) e.setButton(i, 0);
  }
  // 마지막 시험: 바위로 쥐고 팔을 세 번 흔든 다음 가위, 바위, 보를 차례로 낸다
  function playOnce(phase) {
    const t = phase * 12, k = (a, b) => ease(clamp((t - a) / (b - a), 0, 1));
    e.setShake(360 * SHAKES * clamp((t - 1) / 3, 0, 1));
    const two = 1 - k(0, 0.9) + k(4, 4.8) - k(5.8, 6.6) + k(7.6, 8.4);
    const ring = 1 - k(0, 0.9) + k(7.6, 8.4);
    e.setHand(two, ring, k(7.6, 8.4) - k(10.8, 11.8));
    e.setFlag(k(8.8, 9.4) - k(10.2, 10.8));
    e.setButton(2, k(8.4, 8.6) - k(9.6, 9.8));
  }
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.5, 0.42, -1], fit: 1.7, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '팔 흔들기 모터 왼', match: /^팔 흔들기 모터 M1/ },
      { port: 'M2', label: '팔 흔들기 모터 오른', match: /^팔 흔들기 모터 M2/ },
      { port: 'M3', label: '엄지 모터', match: /^엄지 모터 M3/ },
      { port: 'M4', label: '깃발 모터', match: /^깃발 모터 M4/ },
      { port: 'OUT1', label: '검지와 중지 서보', match: /^검지와 중지 서보 1/ },
      { port: 'OUT2', label: '약지와 새끼 서보', match: /^약지와 새끼 서보 2/ },
      { port: 'IN1', label: '가위 단추', match: /^가위 단추 IN1/ },
      { port: 'IN2', label: '바위 단추', match: /^바위 단추 IN2/ },
      { port: 'IN3', label: '보 단추', match: /^보 단추 IN3/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '배터리케이스 1 → CPU 전원', match: /^배터리 1 \(/ },
      { port: '전원', label: '배터리케이스 2 → CPU 전원', match: /^배터리 2 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'shake', afterHolder: last('04'), focusPt: new V3(0, 100, 40),
        name: '★ 흔들기 시험: 모터 1과 2가 팔을 앞뒤로 두 번 흔든다', short: '04 · ★ 흔들기 시험',
      },
      {
        id: 'fingers', afterHolder: last('07'), focusPt: new V3(0, HAND[1], 0),
        name: '★ 손가락 시험: 서보 1과 2가 두 손가락씩 접었다 편다', short: '07 · ★ 손가락 시험',
      },
      {
        id: 'thumb', afterHolder: last('08'), focusPt: new V3(-45, 150, 0),
        name: '★ 엄지 시험: 모터 3이 엄지를 폈다가 접는다', short: '08 · ★ 엄지 시험',
      },
      {
        id: 'flag', afterHolder: last('09'), focusPt: new V3(110, FLAG.M[1], -FLAG.M[0]),
        name: '★ 깃발 시험: 모터 4가 깃발을 사람 쪽과 로봇 쪽으로 돌린다', short: '09 · ★ 깃발 시험',
      },
      {
        id: 'all', afterHolder: last('11'), focusPt: new V3(0, 170, 0),
        name: '★ 가위바위보 시험: 팔을 세 번 흔들고 가위, 바위, 보를 차례로 낸다', short: '11 · ★ 가위바위보 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      if (testing !== id) neutral();
      testing = id;
      const half = (a) => Math.sin(Math.PI * clamp((phase - a) * 2, 0, 1)) ** 2;       // 반씩 차례로
      if (id === 'shake') e.setShake(720 * phase);
      if (id === 'fingers') e.setHand(1 - half(0), 1 - half(0.5), 0);
      if (id === 'thumb') e.setHand(1, 1, Math.sin(Math.PI * phase) ** 2);
      if (id === 'flag') e.setFlag(Math.sin(2 * Math.PI * phase));
      if (id === 'all') playOnce(phase);
    },
  });
  const { rate, getManual } = ad;
  ad.full.expandByPoint(new V3(0, -200, 0));            // 아래쪽 조작 패널에 단추가 가리지 않게 구도를 올린다
  Object.defineProperty(ad, 'rate', { get: () => (testing === 'all' ? ALL_RATE : testing ? TEST_RATE : rate) });
  let manual = null;
  ad.getManual = () => {
    testing = null;
    e.reset();
    return manual ??= getManual();
  };
  ad.fn = playFn(e);
  return ad;
}

// 기능 조작: 펼침 = 표와 그래프 · 가위 · 바위 · 보 · 버릇 · 100판 하기 · 처음부터 · 쓰는 표, 접힘 = 조절바
// 로봇은 사람이 단추를 누르기 전에 낼 손을 정해 둔다(mine). 정한 손은 단추를 읽은 뒤에 바뀌지 않는다
function playFn(e) {
  const zero = { rate: 1, arm: arm(CRANK0).a, two: 0, ring: 0 };
  const v = { ...zero, table: '-1' };
  const live = { ...zero };
  const people = Object.keys(PEOPLE);
  let habit = new Habit(), mine = habit.pick();
  let who = 0, games = 0, wins = [0, 0, 0], line = [], recent = [];      // 사람의 버릇, 판 수, [비김, 로봇, 사람], 그래프
  let shown = null, seen = null;                        // 마지막 판 { me, you, used }, 표에 그리는 줄
  let hand = [1, 1, 0], turn = 0, flag = 0, press = [0, 0, 0];
  let program = null, task = null, state = 'idle', wish = null, on = false, left = 0, wait = 0;

  // ── 한 동작: 남은 시간을 받아 움직이고, 끝나면 true
  const during = (time, f = () => {}) => { let t = 0; return (dt) => { t = t + dt > time - 1e-6 ? time : t + dt; f(t / time); return t === time; }; };
  const toHand = (to) => { const from = [...hand]; return during(T_HAND, (k) => { hand = from.map((x, i) => mix(x, to[i], ease(k))); }); };
  const toFlag = (to) => { const from = flag; return during(from === to ? 0.01 : T_FLAG, (k) => { flag = mix(from, to, ease(k)); }); };

  /** 한 판: 로봇은 이미 mine을 정해 두었다. 사람의 손을 읽고, 배우고, 다음에 낼 손을 정한다 */
  function round(you) {
    const me = mine, used = habit.used, row = [...habit.row];
    habit.learn(you, me);
    seen = row;
    shown = { me, you, used };
    games++;
    const r = result(you, me);
    wins[r]++;
    recent.push(r === 1 ? 1 : 0);
    if (recent.length > WINDOW) recent.shift();
    line.push(recent.reduce((a, b) => a + b, 0) / recent.length);
    if (line.length > KEEP) line.shift();
    mine = habit.pick(+v.table);
    return shown;
  }
  const person = () => PEOPLE[people[who]].next({ last: habit.last, before: habit.before, won: habit.won, n: games });

  function* run() {
    yield toHand(ROCK);
    for (;;) {
      state = 'idle';
      while (wish === null && !left) yield null;        // 사람을 기다린다
      const you = wish, from = turn;
      wish = null;
      state = 'shake';
      yield during(T_SHAKE * SHAKES, (k) => { turn = from + 360 * SHAKES * k; });
      turn = 0;
      state = 'show';
      // 100판을 하는 동안에는 방금 계산한 판을 보인다
      const game = you === null ? shown ?? round(person()) : round(you);
      yield during(T_PRESS, (k) => { press[game.you] = k; });
      yield toHand(SHAPE[game.me]);
      const r = result(game.you, game.me);
      if (r) yield toFlag(r === 1 ? -1 : 1);
      state = 'end';                                    // 여기서부터는 다음 손을 눌러도 된다
      yield during(T_LOOK);
      yield during(T_PRESS, (k) => { press[game.you] = 1 - k; });
      yield toHand(ROCK);
    }
  }
  function clear() {
    habit = new Habit();
    mine = habit.pick(+v.table);
    games = left = 0;
    wins = [0, 0, 0];
    line = [];
    recent = [];
    shown = seen = null;
  }

  // ── 버튼 판: 앱은 버튼을 누를 때만 다시 그리므로, 표와 글은 여기서 바로 바꾼다
  const ID = 'rps-play';
  const COLOR = ['#8d8a84', '#2f6fe0', '#e5482d'];      // 비김, 로봇, 사람
  const hidden = () => state === 'idle' || state === 'shake';      // 다음 손을 정했지만 아직 보이지 않는 때
  function board() {
    const text = (x, y, s, size = 11, anchor = 'middle', more = 'fill="currentColor"') => `<text x="${x}" y="${y}" font-size="${size}" font-weight="700" text-anchor="${anchor}" ${more}>${s}</text>`;
    let out = text(0, 12, `${games}판`, 12, 'start') + HANDS.map((h, i) => text(65 + i * 22, 12, h, 9)).join('');
    // 표마다 지금까지 센 수(줄 하나)와 요즘 맞힌 점수. 로봇이 고른 표에 테두리
    TABLES.forEach((name, k) => {
      const y = 18 + k * 24, q = seen ? habit.count[k][seen[k]] : [0, 0, 0];
      out += text(0, y + 15, name, 11, 'start');
      q.forEach((n, i) => { out += `<rect x="${55 + i * 22}" y="${y}" width="20" height="21" rx="4" fill="rgba(47,111,224,${(0.06 + (0.6 * n) / 44).toFixed(2)})"/>` + text(65 + i * 22, y + 15, n, 10); });
      out += text(139, y + 15, habit.good[k], 11, 'end');
      if (shown?.used === k) out += `<rect x="52.5" y="${y - 1.5}" width="91" height="24" rx="5" fill="none" stroke="#e5482d" stroke-width="1.8"/>`;
    });
    // 두 사람이 낸 손: 로봇은 누르기 전에 이미 정해 두어 물음표 카드로 보인다
    const card = (x, who1, h, fill, color) => `<rect x="${x}" y="1" width="50" height="30" rx="6" fill="${fill}"/>` + text(x + 25, 12, who1, 9, 'middle', `fill="${color}"`) + text(x + 25, 25, h, 12, 'middle', `fill="${color}"`);
    const secret = hidden() && !left, r = shown ? result(shown.you, shown.me) : 0;
    out += secret || !shown ? card(152, '로봇', '정함 ?', '#2b2b2e', '#fff') : card(152, '로봇', HANDS[shown.me], r === 1 ? COLOR[1] : 'rgba(0,0,0,.07)', r === 1 ? '#fff' : 'currentColor');
    out += secret || !shown ? card(208, '나', '…', 'rgba(0,0,0,.07)', 'currentColor') : card(208, '나', HANDS[shown.you], r === 2 ? COLOR[2] : 'rgba(0,0,0,.07)', r === 2 ? '#fff' : 'currentColor');
    // 그래프: 최근 20판에서 로봇이 이긴 비율. 점선은 아무렇게나 낼 때의 33%
    const L = 152, W = 106, T = 36, H = 78, y = (p) => T + H - 5 - p * (H - 10), n = Math.max(line.length, 40), at = (i) => (L + 5 + (i / (n - 1)) * (W - 10)).toFixed(1);
    out += `<rect x="${L}" y="${T}" width="${W}" height="${H}" rx="6" fill="rgba(0,0,0,.05)"/><path d="M${L + 4} ${y(1 / 3).toFixed(1)}H${L + W - 4}" stroke="#e5482d" stroke-dasharray="4 3" stroke-width="1.2"/>`;
    if (line.length > 1) out += `<path d="M${line.map((p, i) => `${at(i)} ${y(p).toFixed(1)}`).join('L')}" fill="none" stroke="#2f6fe0" stroke-width="1.8" stroke-linejoin="round"/>`;
    if (line.length) out += text(L + W - 5, T + H - 7, `${Math.round(line[line.length - 1] * 100)}%`, 12, 'end', 'fill="#2f6fe0"');
    return `<svg width="260" height="116" viewBox="0 0 260 116" role="img" aria-label="버릇 표와 로봇이 이긴 비율">${out}</svg>`;
  }
  const many = () => (left ? `${MANY - left}판째` : `${MANY}판 하기`);
  const drawn = {};
  function paint() {
    if (typeof document === 'undefined') return;
    const map = `${games}|${hidden() && !left}|${v.table}|${mine}`, now = many();
    if (drawn.say !== now) { const el = document.getElementById(`${ID}-say`); if (el) { el.innerHTML = now; drawn.say = now; } }
    if (drawn.map !== map) { const el = document.getElementById(`${ID}-map`); if (el) { el.innerHTML = board(); drawn.map = map; } }
  }
  const STYLE = `<style>[data-act="map"]{height:132px!important}[data-act="who"],[data-act="many"]{padding:0 2px!important}[id^="${ID}"]{display:block;line-height:1.3;text-align:center}[id^="${ID}"] svg{display:block;margin:auto;max-width:100%}</style>`;

  function show() {
    e.setHand(...hand);
    e.setShake(turn);
    e.setFlag(flag);
    press.forEach((k, i) => e.setButton(i + 1, k));
    live.arm = v.arm = e.armAngle();
    live.two = v.two = hand[0];
    live.ring = v.ring = hand[1];
    paint();
  }

  const open = (x) => `${Math.round(x * 100)}%`;
  return {
    title: '',
    get items() {
      return [
        { type: 'actions', items: [{ id: 'map', label: `${STYLE}<span id="${ID}-map">${board()}</span>` }] },
        { type: 'actions', items: HANDS.map((h, i) => ({ id: `h${i}`, label: h, hot: true })) },
        { type: 'actions', items: [{ id: 'who', label: `<span id="${ID}-who">사람의 버릇<br>${PEOPLE[people[who]].name}</span>` }, { id: 'many', label: `<span id="${ID}-say">${many()}</span>` }, { id: 'clear', label: '처음부터' }] },
        { type: 'seg', id: 'table', label: '쓰는 표', wide: true, options: [['-1', '모두'], ...TABLES.map((t, k) => [String(k), t])] },
        { type: 'bar', id: 'rate', label: '빠르기', col: 'ca', min: 0.5, max: 4, step: 0.5, fmt: (x) => `${(Math.round(x * 2) / 2).toFixed(1)}배` },
        { type: 'bar', id: 'arm', label: '팔', col: 'cb', min: -16, max: 7, step: 0.5, fmt: (x) => `${Math.round(-x) || 0}°` },
        { type: 'bar', id: 'two', label: '검지와 중지', col: 'ca', min: 0, max: 1, step: 0.01, fmt: open },
        { type: 'bar', id: 'ring', label: '약지와 새끼', col: 'cb', min: 0, max: 1, step: 0.01, fmt: open },
      ];
    },
    v,
    set(id, x) {
      if (id === 'map' || id === 'arm' || id === 'two' || id === 'ring') return;      // 보여 주기만 한다
      if (id === 'rate') { live.rate = x; return; }
      if (id === 'table') { v.table = x; clear(); return 'rebuild'; }                 // 조건이 바뀌면 처음부터 다시 배운다
      if (id === 'who') { who = (who + 1) % people.length; clear(); return 'rebuild'; }
      if (id === 'clear') { clear(); return 'rebuild'; }
      if (id === 'many') { if (!left) { left = MANY; wait = 0; } return; }
      if (left || (state !== 'idle' && state !== 'end')) return;                      // 한 판이 끝나기 전에는 누르지 못한다
      wish = +id[1];
    },
    update(dt) {
      const t = Math.min(dt, 0.1);
      let rest = t * live.rate, moved = !on;
      if (!on) { on = true; program = run(); task = null; }
      if (left) {
        for (wait -= t; wait <= 0 && left; wait += EACH) { round(person()); left--; }
        moved = true;
      }
      while (rest > 1e-9) {
        task ??= program.next().value;
        if (!task) break;                               // 기다리는 중
        const step = Math.min(STEP, rest);
        rest -= step;
        moved = true;
        if (task(step)) task = null;
      }
      if (moved) show(); else paint();
      return moved;
    },
    live,
    stats: () => [
      ['상태', state],
      ['판', `${games}`],
      ['비김 · 로봇 · 사람', wins.join(' · ')],
      ['낸 손', shown ? `${HANDS[shown.me]} ${HANDS[shown.you]}` : ''],
    ],
    busy: () => !!task || state !== 'idle' || wish !== null || !!left,
    exit() {
      Object.assign(v, zero, { table: '-1' });
      Object.assign(live, zero);
      who = 0;
      clear();
      hand = [1, 1, 0];
      turn = flag = 0;
      press = [0, 0, 0];
      program = task = wish = null;
      state = 'idle';
      on = false;
      e.reset();
    },
  };
}
