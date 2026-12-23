import { buildTictactoePlayer, EXPLODE } from '../src/tictactoe-player/assemble.js';
import { SHEETS } from '../src/tictactoe-player/assembly.js';
import { FULL, line, pick, scores, tally } from '../src/tictactoe-player/game.js';
import { ARM, BOARD, FEED, JAW, LIFT, PIECE, REST, arm, cell, eyeAt, queue, readAt, tray } from '../src/tictactoe-player/linkage.js';
import { detailAdapter, ease, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'tictactoe-player', name: '틱택토 두는 로봇', mods: 8 };

const DEG = Math.PI / 180;
const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ALL_RATE = 0.08;      // 마지막 "한 수 두기" 시험은 차례가 많아 더 천천히
const STEP = 1 / 60;        // 한 번에 계산하는 시간 (초)

// 움직이는 시간 (초)과 빠르기
const SERVO = 170;          // 서보가 도는 빠르기 (°/초)
const T_RAISE = 0.6, T_JAW = 0.35, T_FEED = 0.7, T_TILT = 1.3, T_HAND = 1.3;
const T_SENSE = 0.2;        // 팔이 멈추고 색을 읽기까지
const T_THINK = 1.2;        // 읽은 판의 수를 세어 보이는 시간
const T_END = 2.5;          // 끝난 판을 보여 주는 시간

// 색 센서: 파란 빛의 밝기. 노랑은 파란 빛을 적게, 흰색은 많이 돌려주고, 빈칸(검은 판)은 거의 안 돌려준다
const BLUE = { empty: 8, yellow: 35, white: 80 };
const NOISE = 6;            // 읽을 때마다 흔들리는 값
const GLITCH = 0.01;        // 가끔 엉뚱한 값이 나오는 비율. 세 번 읽어 가운데 값을 쓰면 걸러진다

const GRAVITY = 9810, FRICTION = 0.35;
const EDGE = 232;           // 말의 가운데가 판의 이 자리(d)를 지나면 떨어진다
const SLIDE = 220;          // 미끄러지는 가장 빠른 속도 (mm/초)
const FALL = [0.2, 0.2, 0.35];                  // 판 끝에서 쟁반까지 떨어지는 시간 (그 줄의 첫째 · 둘째 · 셋째 말)
const HEAP = { d: 256, h: tray(5)[2] };         // 떨어진 말이 쌓이는 자리
const PLATE = 1.6;           // 밀판의 두께. 다음 말은 먼저 이 위에 내려앉는다
const PLACE = [FEED.x, FEED.d];                 // 말 집는 자리
const SECOND = queue(1).slice(0, 2);            // 그다음 자리: 남은 말이 하나뿐이면 밀 말이 없어서 여기서 집는다
const HAND = { low: 60, out: 305, over: 10.2 }; // 사람 손이 말을 옮기는 길: 쟁반 위 높이, 판 앞으로 나오는 자리, 다른 말 위로 뜨는 높이

const mix = (a, b, k) => a + (b - a) * k;
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));

/** 꺾인 길을 둥글게 지나는 점: s = 0 ~ 1 */
function route(pts) {
  const len = [0];
  for (let i = 1; i < pts.length; i++) len.push(len[i - 1] + Math.hypot(...pts[i].map((x, j) => x - pts[i - 1][j])));
  const all = len[len.length - 1];
  const at = (q) => {
    const l = clamp(q, 0, all);
    let i = 1;
    while (i < pts.length - 1 && len[i] < l) i++;
    const k = (l - len[i - 1]) / (len[i] - len[i - 1] || 1);
    return pts[i].map((x, j) => mix(pts[i - 1][j], x, k));
  };
  return (s) => {
    const l = s * all, w = Math.min(12, l / 2, (all - l) / 2), ps = [-2, -1, 0, 1, 2].map((k) => at(l + k * w));
    return ps[0].map((_, j) => ps.reduce((a, p) => a + p[j], 0) / 5);
  };
}
/** 밀판이 앞으로 갈 때 밀려나는 말의 자리 (앞에서부터 d) */
const shove = (ds, edge) => {
  const out = [...ds];
  let wall = edge - PIECE.yellow;
  for (let i = out.length - 1; i >= 0; i--) { out[i] = Math.min(out[i], wall); wall = out[i] - FEED.disc; }
  return out;
};

export async function makeAdapter(ctx) {
  const e = await buildTictactoePlayer(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  // 처음 자세로. reset()은 조립 중에 감춘 부품까지 다시 켜므로 여기서는 쓰지 않는다
  function neutral() {
    e.setArm(REST.a, REST.b);
    e.setRaise(1);
    e.setJaw(0);
    e.setFeed(0);
    e.setBoard(0);
    e.setPiece(0, ...REST.pieces[0]);
  }
  // 마지막 시험: 말 하나를 집어 가운데 칸에 놓는다
  function placeOne(phase) {
    const A = e.toGrip(PLACE), B = e.toGrip(cell(4));
    const t = phase * 10, k = (a, b) => ease(clamp((t - a) / (b - a), 0, 1));
    const go = k(0, 1.5), back = k(4, 5.5), home = k(8, 9.5);
    const to = (f) => mix(mix(mix(REST[f], A[f], go), B[f], back), REST[f], home);
    e.setArm(to('a'), to('b'));
    e.setRaise(1 - k(1.5, 2.3) + k(3.1, 3.9) - k(5.5, 6.3) + k(7.1, 7.9));
    e.setJaw(k(2.3, 3) - k(6.3, 7));
    const p = t < 3.1 ? [...PLACE, BOARD.top] : t < 6.3 ? e.held() : [...cell(4), BOARD.top];
    e.setPiece(0, ...p);
  }
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.42, 1.02, -1], fit: 1.72, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '올리기 모터', match: /^올리기 모터 M1/ },
      { port: 'M2', label: '집게 모터', match: /^집게 모터 M2/ },
      { port: 'M3', label: '말 내주기 모터', match: /^내주기 모터 M3/ },
      { port: 'M4', label: '판 비우기 모터', match: /^비우기 모터 M4/ },
      { port: 'OUT1', label: '왼팔 서보', match: /^왼 팔 서보 1 OUT1/ },
      { port: 'OUT2', label: '오른팔 서보', match: /^오른 팔 서보 2 OUT2/ },
      { port: 'IN1', label: '접촉 센서 (다 두었는지)', match: /^접촉 센서 IN1/ },
      { port: 'IN2', label: '색 센서 (칸에 놓인 말)', match: /^색 센서 IN2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '배터리케이스 1 → CPU 전원', match: /^배터리 1 \(/ },
      { port: '전원', label: '배터리케이스 2 → CPU 전원', match: /^배터리 2 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'raise', afterHolder: last('02'), focusPt: new V3(0, LIFT + 90, 20),
        name: '★ 올리기 시험: 모터 1이 받침판을 내렸다가 올린다', short: '02 · ★ 올리기 시험',
      },
      {
        id: 'arm', afterHolder: last('03'), focusPt: new V3(0, LIFT + 130, -80),
        name: '★ 팔 시험: 두 서보가 함께 돌아 팔 끝을 앞뒤와 옆으로 옮긴다', short: '03 · ★ 팔 시험',
      },
      {
        id: 'jaw', afterHolder: last('04'), focusPt: new V3(0, LIFT + 130, -100),
        name: '★ 집게 시험: 모터 2가 집게를 오므렸다가 편다', short: '04 · ★ 집게 시험',
      },
      {
        id: 'board', afterHolder: last('05'), focusPt: new V3(0, LIFT + 80, -150),
        name: '★ 판 비우기 시험: 모터 4가 놀이판을 기울였다가 되돌린다', short: '05 · ★ 판 비우기 시험',
      },
      {
        id: 'feed', afterHolder: last('06'), focusPt: new V3(FEED.x, LIFT + 100, -190),
        name: '★ 말 내주기 시험: 모터 3이 밀판을 앞으로 밀었다가 당긴다', short: '06 · ★ 말 내주기 시험',
      },
      {
        id: 'all', afterHolder: last('08'), focusPt: new V3(20, LIFT + 100, -120),
        name: '★ 한 수 두기 시험: 노란 말을 집어 가운데 칸에 놓는다', short: '08 · ★ 한 수 두기 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      if (testing !== id) neutral();
      testing = id;
      const swing = Math.sin(Math.PI * phase) ** 2;     // 갔다가 제자리로
      if (id === 'raise') e.setRaise(1 - swing);
      if (id === 'arm') {
        const w = Math.sin(Math.PI * phase), g = [BOARD.x0 + 45 * w * Math.sin(4 * Math.PI * phase), BOARD.d0 + 20 + 45 * w * w];
        e.setGrip(...g);
      }
      if (id === 'jaw') e.setJaw(swing);
      if (id === 'board') e.setBoard(swing);
      if (id === 'feed') e.setFeed(swing);
      if (id === 'all') placeOne(phase);
    },
  });
  const { rate, getManual } = ad;
  ad.full.expandByPoint(new V3(0, -260, 0));            // 아래쪽 조작 패널에 받침이 가리지 않게 구도를 올린다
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

// 기능 조작: 펼침 = 놀이판 아홉 칸 · 다 두었어요 · 저절로 두기 · 새 판 · 내다보기 · 먼저 · 놓치기, 접힘 = 조절바
// 로봇의 프로그램을 실제로 돌린다: 상태마다 함수가 하나 있고, 끝나면 다음 상태의 이름을 돌려준다.
// 로봇이 아는 것은 mem(기억하는 판)과 색 센서가 읽은 값뿐이고, 말이 정말 어디 있는지는 where에 있다
function playFn(e) {
  const zero = { rate: 1, left: Math.round(REST.a), right: Math.round(REST.b), high: 20 };
  const v = { ...zero, first: 'you', depth: '9', slip: '0' };
  const live = { ...zero };
  const now = { a: REST.a, b: REST.b, raise: 1, jaw: 0, feed: 0, board: 0 };
  const score = { win: 0, draw: 0, lose: 0 };
  const counts = {};                                    // 내다보는 수 → 모든 판을 두어 본 결과
  // 말의 자리: { on: 'cell' | 'queue' | 'tray' | 'heap' | 'grip' | 'air', n } 와 화면의 자리 [x, d, h, 기운 각]
  let where, pos;
  let mem, turn, slips, held, spent;                    // mem 로봇이 기억하는 판, slips 이번에 놓칠 횟수, held 집은 말, spent 집는 자리가 비었는지
  let program = null, task = null, state = 'wait', say = '', points = null, win = 0;
  let tap = null, pressed = false, again = false, auto = false, fresh = null;      // 사람이 한 일: 누른 칸, 다 두었어요, 새 판, 저절로 두기. fresh = 이번에 놓은 흰 말
  let on = false;

  function clear() {
    where = [0, 1, 2, 3, 4].map((n) => ({ on: 'queue', n })).concat([0, 1, 2, 3, 4].map((n) => ({ on: 'tray', n })));
    pos = REST.pieces.map((p) => [...p]);
    mem = { me: 0, yo: 0 };
    turn = v.first;
    slips = +v.slip;
    held = null; spent = false; points = null; win = 0; fresh = null;
  }
  clear();

  const put = (i, x, d, h, t = 0) => { pos[i] = [x, d, h, t]; e.setPiece(i, x, d, h, t); };
  const carry = () => { if (held !== null) put(held, ...e.held()); };
  const inCell = (n) => where.findIndex((w) => w.on === 'cell' && w.n === n);
  const inQueue = (n) => where.findIndex((w) => w.on === 'queue' && w.n === n);
  const bits = (own) => where.reduce((b, w, i) => (w.on === 'cell' && (i < 5) === own ? b | 1 << w.n : b), 0);

  // ── 한 동작: 남은 시간을 받아 움직이고, 끝나면 true
  const during = (time, f) => { let t = 0; return (dt) => { t = t + dt > time - 1e-6 ? time : t + dt; f(ease(t / time), t / time); return t === time; }; };
  const rest = (time) => during(time, () => {});
  const toArm = (s) => {
    const a = now.a, b = now.b, far = Math.max(Math.abs(s.a - a), Math.abs(s.b - b));
    return during(0.12 + far / SERVO, (k) => { now.a = mix(a, s.a, k); now.b = mix(b, s.b, k); e.setArm(now.a, now.b); carry(); });
  };
  const motor = (id, set, to, time) => { const from = now[id]; return during(Math.max(0.01, time * Math.abs(to - from)), (k) => { now[id] = mix(from, to, k); set(now[id]); carry(); }); };
  const raise = (to) => motor('raise', e.setRaise, to, T_RAISE);
  const jaw = (to) => motor('jaw', e.setJaw, to, T_JAW);
  const home = () => toArm(REST);
  /** 고개를 젓듯 팔을 흔들어 알린다 */
  function* shake() {
    yield home();
    yield during(1.2, (_, u) => { const s = 6 * Math.sin(6 * Math.PI * u) * Math.sin(Math.PI * u); now.a = REST.a + s; now.b = REST.b + s; e.setArm(now.a, now.b); });
  }

  // ── 색 센서: 지금 창 바로 아래에 있는 것을 세 번 읽어 가운데 값을 쓴다
  function sense() {
    const [x, d] = eyeAt(arm(now.a, now.b));
    const i = pos.findIndex((p, k) => k !== held && p[2] > BOARD.top - 1 && Math.hypot(p[0] - x, p[1] - d) < (k < 5 ? PIECE.yellow : PIECE.white));
    const real = i < 0 ? BLUE.empty : i < 5 ? BLUE.yellow : BLUE.white;
    const three = [0, 1, 2].map(() => (Math.random() < GLITCH ? Math.random() * 100 : real + (Math.random() * 2 - 1) * NOISE)).sort((a, b) => a - b);
    return three[1] < (BLUE.empty + BLUE.yellow) / 2 ? 'empty' : three[1] < (BLUE.yellow + BLUE.white) / 2 ? 'yellow' : 'white';
  }
  function* look(spot) {
    yield toArm(readAt(spot));
    yield rest(T_SENSE);
    return sense();
  }

  // ── 사람 손: 말 하나를 길을 따라 옮긴다
  const over = (i, ...to) => {
    const [x, d, h] = pos[i], w = where[i].on;
    const up = w === 'cell' ? [[x, d, BOARD.top + HAND.over], [x, HAND.out, BOARD.top + HAND.over]] : [[x, d, HAND.low], [x, w === 'tray' ? 262 : d, HAND.low]];
    return route([[x, d, h], ...up, ...to]);
  };
  const toCell = (i, n) => { const [x, d] = cell(n), y = BOARD.top + HAND.over; return over(i, [pos[i][0], HAND.out, HAND.low + 10], [x, HAND.out, y], [x, d, y], [x, d, BOARD.top]); };
  const toTray = (i, n) => { const [x, d, h] = tray(n); return over(i, ...(where[i].on === 'cell' ? [[x, HAND.out, HAND.low]] : []), [x, 262, HAND.low], [x, d, HAND.low], [x, d, h]); };
  const toQueue = (i, n) => { const [x, d, h] = queue(n), y = BOARD.top + 70; return over(i, [pos[i][0], HAND.out, HAND.low], [pos[i][0], HAND.out, y], [x, HAND.out, y], [x, d, y], [x, d, h]); };
  const carryAll = (list, gap = 0.45) => {               // list: [말, 길, 다음 자리]를 조금씩 늦게 떠나보낸다
    const all = T_HAND + gap * (list.length - 1);
    list.forEach(([i]) => { where[i] = { on: 'air' }; });
    return during(all, (_, u) => list.forEach(([i, way, to], k) => {
      const s = u >= 1 ? 1 : clamp((u * all - k * gap) / T_HAND, 0, 1);
      put(i, ...way(ease(s)));
      if (s >= 1) where[i] = to;
    }));
  };

  // ── 판 비우기: 기울어진 판에서 말이 미끄러져 쟁반으로 떨어진다
  function* dump() {
    const list = where.map((w, i) => ({ i, w })).filter(({ w }) => w.on === 'cell').map(({ i }) => ({ i, row: where[i].n % 3, x: pos[i][0], d: pos[i][1], v: 0, fall: null }));
    const pile = [0, 0, 0];                             // 세로줄마다 쟁반에 쌓인 말의 수
    let t = 0;
    list.forEach(({ i }) => { where[i] = { on: 'air' }; });
    yield (dt) => {
      t += dt;
      now.board = ease(Math.min(1, t / T_TILT));
      e.setBoard(now.board);
      const tilt = e.tilt(), pull = GRAVITY * (Math.sin(-tilt * DEG) - FRICTION * Math.cos(tilt * DEG));
      for (const p of list) {
        if (p.done) continue;
        if (!p.fall) {
          if (pull > 0 || p.v > 0) { p.v = clamp(p.v + pull * dt, 0, SLIDE); p.d += p.v * dt; }
          e.setPieceOnBoard(p.i, p.x, p.d);
          pos[p.i] = [...e.get().pieces[p.i]];
          if (p.d > EDGE - (pile[p.row] > 1 ? 8 : 0)) { p.fall = { t: 0, n: pile[p.row]++, from: pos[p.i] }; }
        } else {
          const { n, from } = p.fall;
          p.fall.t = Math.min(1, p.fall.t + dt / FALL[n]);
          // 셋째 말은 튀어 오르며 평평해진 다음 쌓인 말 위로 넘어간다
          const s = p.fall.t, go = n < 2 ? ease(s) : ease((s - 0.1) / 0.9), flat = n < 2 ? ease((s - 0.3) / 0.7) : ease(s / 0.4);
          const h = mix(from[2], HEAP.h + n * PIECE.high, n < 2 ? s * s : ease((s - 0.6) / 0.4)) + (n < 2 ? 3 * Math.sin(Math.PI * s) : 14 * Math.sin(Math.PI * Math.min(1, s / 0.8)));
          put(p.i, p.x, mix(from[1], HEAP.d, go), h, mix(from[3], 0, flat));
          if (s >= 1) { p.done = true; where[p.i] = { on: 'heap', n }; }
        }
      }
      return t >= T_TILT + 0.3 && list.every((p) => p.done);
    };
    yield motor('board', e.setBoard, 0, T_TILT);
  }

  const ended = () => line(mem.me) || line(mem.yo) || (mem.me | mem.yo) === FULL;
  // ── 로봇의 프로그램: 상태 이름 → 하는 일. 돌려주는 값이 다음 상태
  const STATES = {
    // 기다림: 사람이 흰 말을 놓고 접촉 센서를 누르기를 기다린다
    * wait() {
      say = '';
      if (now.a !== REST.a || now.b !== REST.b) yield home();
      if (!again && turn === 'robot' && !(mem.me | mem.yo)) return 'think';
      for (;;) {
        if (again) return 'empty';
        if (auto) {
          yield rest(0.4);
          const free = [0, 1, 2, 3, 4, 5, 6, 7, 8].filter((n) => inCell(n) < 0);
          if (fresh === null) tap = free[Math.floor(Math.random() * free.length)];
          pressed = true;
        }
        if (tap !== null) {
          const n = tap, i = inCell(n);
          tap = null;
          if (i >= 0 && i === fresh) { yield carryAll([[i, toTray(i, i - 5), { on: 'tray', n: i - 5 }]]); fresh = null; }      // 다시 누르면 쟁반으로
          else if (i < 0) {
            const w = fresh ?? where.findIndex((q) => q.on === 'tray');
            if (w >= 5) { fresh = w; yield carryAll([[w, toCell(w, n), { on: 'cell', n }]]); }
          }
          continue;
        }
        if (pressed) { pressed = false; return 'read'; }
        yield null;                                     // 할 일이 없으면 쉰다
      }
    },
    // 읽기: 비어 있던 칸만 차례로 가서 색을 읽는다. 흰 말이 정확히 하나 늘었어야 한다
    * read() {
      for (let go = 0; go < 2; go++) {
        const found = [];
        say = go ? '다시 읽기' : '색 읽기';
        for (let n = 0; n < 9; n++) if (!((mem.me | mem.yo) >> n & 1) && (yield* look(cell(n))) === 'white') found.push(n);
        if (again) return 'wait';
        if (found.length === 1) { mem.yo |= 1 << found[0]; fresh = null; return ended() ? 'end' : 'think'; }
      }
      say = '흰 말 없음';
      yield* shake();
      return 'wait';
    },
    // 생각: 남은 수를 끝까지 두어 보고 가장 좋은 칸을 고른다
    * think() {
      const deep = +v.depth, { cell: n, nodes } = pick(mem.me, mem.yo, deep);
      yield during(T_THINK, (k) => { say = `생각하기<br>${Math.max(1, Math.round(nodes * k)).toLocaleString('en-US')}판`; });
      points = scores(mem.me, mem.yo, deep);
      mem.goal = n;
      slips = +v.slip;
      yield rest(0.8);
      return again ? 'wait' : 'feed';
    },
    // 내주기: 집는 자리가 비었으면 밀판을 한 번 오간다
    * feed() {
      const line2 = [1, 2].map(inQueue);                // 둘째 자리와 말 통의 맨 아래
      mem.spot = PLACE;
      if (spent && line2[1] < 0) mem.spot = SECOND;     // 말 통이 비면 밀 말이 없다
      else if (spent) {
        say = '말 내주기';
        const row = line2.filter((i) => i >= 0), from = row.map((i) => pos[i][1]), stack = [3, 4].map(inQueue).filter((i) => i >= 0);
        const drop = stack.map((i) => pos[i][2]), gone = FEED.stack - FEED.disc + 1;
        const shift = (step) => { now.feed = step; e.setFeed(step); };
        yield during(T_FEED, (k) => {
          shift(k);
          const edge = e.feedEdge(), d = shove(from, edge), sink = clamp((gone - d[row.length - 1]) / 3, 0, 1) * (PIECE.high - PLATE);
          row.forEach((i, j) => put(i, FEED.x, d[j], BOARD.top));
          stack.forEach((i, j) => put(i, FEED.x, FEED.stack, drop[j] - sink));
        });
        const low = stack.map((i) => pos[i][2]);
        yield during(T_FEED, (k) => {
          shift(1 - k);
          const sink = clamp((e.feedEdge() - (FEED.stack + PIECE.yellow)) / 8, 0, 1);
          stack.forEach((i, j) => put(i, FEED.x, FEED.stack, mix(low[j], drop[j] - PIECE.high, sink)));
        });
        [...row, ...stack].forEach((i) => { where[i].n--; });
        spent = false;
      }
      mem.tries = 0;
      return 'grab';
    },
    // 집기: 집는 자리로 가서 내리고, 오므리고, 올린다
    * grab() {
      if (again && mem.tries) return 'wait';
      say = mem.tries ? '다시 집기' : '집기';
      const i = inQueue(mem.spot === PLACE ? 0 : 1);
      yield toArm(e.toGrip(mem.spot));
      yield raise(0);
      const [x, d] = pos[i], to = e.held();
      yield during(T_JAW, (k) => { now.jaw = k; e.setJaw(k); put(i, mix(x, to[0], k), mix(d, to[1], k), BOARD.top); });
      held = i;
      if (slips > 0) {                                  // 실험: 들다가 놓친다
        slips--;
        yield raise(0.35);
        held = null;
        const h = pos[i][2];
        yield during(0.07, (_, u) => { now.raise = 0.35 + 0.1 * u; e.setRaise(now.raise); put(i, to[0], to[1], mix(h, BOARD.top, u * u)); });
      }
      yield raise(1);
      return 'check';
    },
    // 확인 1: 집는 자리에 아직 노란색이 보이면 못 집은 것. 세 번까지 다시 한다
    * check() {
      say = '집었나 확인';
      if ((yield* look(mem.spot)) !== 'yellow') return 'put';
      yield jaw(0);
      if (++mem.tries < 3) return 'grab';
      say = '못 집음';
      yield* shake();
      return 'halt';
    },
    // 멈춤: 세 번 놓쳤다. 누르면 다시 해 본다
    * halt() {
      while (!pressed && !again) { say = '다시 하기'; yield null; }
      pressed = false;
      mem.tries = 0;
      return again ? 'wait' : 'grab';
    },
    // 놓기: 고른 칸으로 가서 내리고, 펴고, 곧게 올린다
    * put() {
      say = '놓기';
      const i = held;
      yield toArm(e.toGrip(cell(mem.goal)));
      yield raise(0);
      held = null;
      where[i] = { on: 'cell', n: mem.goal };
      if (mem.spot === PLACE) spent = true;
      points = null;
      yield jaw(0);
      yield raise(1);
      return 'sure';
    },
    // 확인 2: 그 칸이 노란색인지 본다
    * sure() {
      say = '놓았나 확인';
      for (let go = 0; go < 3; go++) if ((yield* look(cell(mem.goal))) === 'yellow') { mem.me |= 1 << mem.goal; return ended() ? 'end' : 'wait'; }
      yield* shake();
      return 'sure';
    },
    // 끝: 누가 이겼는지 보여 준다
    * end() {
      win = line(mem.me) || line(mem.yo);
      const how = line(mem.me) ? 'win' : line(mem.yo) ? 'lose' : 'draw';
      score[how]++;
      say = { win: '로봇이 이김', lose: '사람이 이김', draw: '비김' }[how];
      auto = false;
      yield home();
      yield rest(T_END);
      return 'empty';
    },
    // 비우기: 팔을 올린 채 판을 기울였다 되돌리고, 사람이 말을 제자리에 놓는다
    * empty() {
      again = false;
      if (where.some((w) => w.on === 'cell')) {
        say = '판 비우기';
        points = null;
        win = 0;
        yield home();
        yield* dump();
      }
      const heap = where.map((w, i) => [i, w]).filter(([, w]) => w.on === 'heap').sort((a, b) => Math.round(pos[b[0]][0] - pos[a[0]][0]) || b[1].n - a[1].n).map(([i]) => i);      // 말 통에 가까운 줄부터, 위에 있는 것부터
      const slots = [0, 1, 2, 3, 4].filter((n) => inQueue(n) < 0);      // 빈자리: 앞에서부터 채운다
      const put = heap.map((i) => { const n = i < 5 ? slots.shift() : i - 5; return [i, i < 5 ? toQueue(i, n) : toTray(i, n), { on: i < 5 ? 'queue' : 'tray', n }]; });
      if (put.length) yield carryAll(put);
      mem = { me: 0, yo: 0 };
      turn = v.first;
      spent = false; fresh = null; tap = null; pressed = false; win = 0; points = null;
      return 'wait';
    },
  };
  function* run() { for (;;) state = yield* STATES[state](); }

  // ── 버튼 판: 앱은 버튼을 누를 때만 다시 그리므로, 말과 점수는 여기서 바로 바꾼다
  const ID = 'ttt-player';
  const mark = (n) => {
    const i = inCell(n), p = points?.[n];
    if (i >= 0) return `<svg width="26" height="26" viewBox="0 0 26 26" aria-label="${i < 5 ? '로봇 말' : '사람 말'}"><circle cx="13" cy="13" r="${i < 5 ? 11 : 9}" fill="${i < 5 ? '#f6b62a' : '#fff'}" stroke="${win >> n & 1 ? '#e5482d' : i < 5 ? '#c98a08' : '#8d8a84'}" stroke-width="${win >> n & 1 ? 3 : 1.4}"/></svg>`;
    return p == null ? '' : `<span style="opacity:${n === mem.goal ? 1 : 0.5}">${p > 0 ? '이김' : p < 0 ? '짐' : '비김'}</span>`;
  };
  const drawn = {};
  function paint(all) {
    if (typeof document === 'undefined') return;
    const want = { say: say || '다 두었어요' };
    for (let n = 0; n < 9; n++) want[n] = mark(n);
    for (const [k, x] of Object.entries(want)) {
      if (!all && drawn[k] === x) continue;
      const el = document.getElementById(`${ID}-${k}`);
      if (el) { el.innerHTML = x; drawn[k] = x; }
    }
  }
  const spot = (k, x) => { drawn[k] = x; return `<span id="${ID}-${k}">${x}</span>`; };
  const STYLE = `<style>${[0, 1, 2, 3, 4, 5, 6, 7, 8].map((n) => `[data-act="c${n}"]`).join()}{height:38px!important}[data-act="done"]{padding:0 2px!important}[id^="${ID}"]{display:block;line-height:1.35;text-align:center}[id^="${ID}"] svg{display:block}</style>`;
  // 화면에서 보는 쪽(사람 자리)에 맞춘 순서: 먼 줄이 위, 로봇의 오른쪽이 화면의 왼쪽
  const rowOf = (r) => ({ type: 'actions', items: [2, 1, 0].map((c) => ({ id: `c${r * 3 + c}`, label: spot(r * 3 + c, mark(r * 3 + c)) })) });
  const count = () => counts[v.depth] ??= tally(+v.depth);

  function show() {
    live.left = v.left = Math.round(now.a);
    live.right = v.right = Math.round(now.b);
    live.high = v.high = Math.round(e.held()[2] - BOARD.top);
    paint();
  }

  return {
    title: '',
    get items() {
      const t = count();
      return [
        rowOf(0), rowOf(1), rowOf(2),
        { type: 'actions', items: [{ id: 'done', label: STYLE + spot('say', say || '다 두었어요'), hot: true }, { id: 'auto', label: '저절로 두기' }, { id: 'new', label: '새 판' }] },
        { type: 'seg', id: 'depth', label: `내다보기 (모든 판: ${t.win}승 ${t.draw}무 ${t.lose}패)`, wide: true, options: [['1', '1수'], ['3', '3수'], ['9', '끝까지']] },
        { type: 'seg', id: 'first', label: '먼저 두기', col: 'ca', options: [['you', '사람'], ['robot', '로봇']] },
        { type: 'seg', id: 'slip', label: '집다가 놓치기', col: 'cb', options: [['0', '0번'], ['1', '1번'], ['3', '3번']] },
        { type: 'bar', id: 'rate', label: '빠르기', col: 'ca', min: 0.5, max: 4, step: 0.5, fmt: (x) => `${(Math.round(x * 2) / 2).toFixed(1)}배` },
        { type: 'bar', id: 'high', label: '집게 높이', col: 'cb', min: 0, max: 20, step: 1, fmt: (x) => `${Math.round(x)}mm` },
        { type: 'bar', id: 'left', label: '왼팔 서보', col: 'ca', min: 90, max: 200, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'right', label: '오른팔 서보', col: 'cb', min: -30, max: 90, step: 1, fmt: (x) => `${Math.round(x)}°` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'left' || id === 'right' || id === 'high') return;      // 보여 주기만 한다
      if (id === 'rate') { live.rate = x; return; }
      if (id === 'depth') { v.depth = x; return 'rebuild'; }             // 다음에 생각할 때부터
      if (id === 'slip') { v.slip = x; slips = +x; return 'rebuild'; }
      if (id === 'first') { v.first = x; again = true; auto = false; return 'rebuild'; }
      if (id === 'new') { again = true; auto = false; return; }
      if (id === 'auto') { auto = true; return; }
      if (state !== 'wait' && state !== 'halt') return;                  // 로봇이 두는 동안에는 받지 않는다
      if (id === 'done') pressed = true;
      else if (state === 'wait') { tap = +id.slice(1); auto = false; }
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
      ['판', [0, 1, 2, 3, 4, 5, 6, 7, 8].map((n) => { const i = inCell(n); return i < 0 ? '.' : i < 5 ? 'Y' : 'w'; }).join('')],
      ['로봇', `${score.win}승 ${score.draw}무 ${score.lose}패`],
    ],
    busy: () => !!task || state !== 'wait' || again || auto || pressed || tap !== null,
    exit() {
      Object.assign(v, zero, { first: 'you', depth: '9', slip: '0' });
      Object.assign(live, zero);
      Object.assign(now, { a: REST.a, b: REST.b, raise: 1, jaw: 0, feed: 0, board: 0 });
      Object.assign(score, { win: 0, draw: 0, lose: 0 });
      program = task = tap = null;
      state = 'wait';
      say = '';
      on = pressed = again = auto = false;
      clear();
      e.reset();
    },
  };
}
