import { buildPlaneLauncher, EXPLODE } from '../src/plane-launcher/assemble.js';
import { SHEETS } from '../src/plane-launcher/assembly.js';
import { CRANK0, rocker } from '../src/plane-launcher/linkage.js';
import { CELLS, NEAR, STEP, TABLE, aimAngle, fresh, hear, newTarget, pick, shoot } from '../src/plane-launcher/learn.js';
import { detailAdapter, ease, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'plane-launcher', name: '종이비행기 날리는 로봇', mods: 10 };

const DEG = Math.PI / 180;
const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ALL_RATE = 0.12;      // 마지막 "쏘기" 시험은 차례가 많아 더 천천히

const PLANES = 4;           // 한 번에 싣는 비행기
const HOLD = 48;            // 접촉 센서가 눌려 멈추는 크랭크 각 (조립 자세에서 돈 각)
const FRONT = 260;          // 쏜 다음 막대가 앞에서 기다리는 크랭크 각
const REACH = 150;          // 비행기의 홈이 여기까지 오면 판을 떠난다 (판의 앞 끝, mm)
const AWAY = 2500;          // 이만큼 멀어지면 로봇 화면에서 감춘다 (mm)
const PULL_SPEED = 150, SHOT_SPEED = 190;       // 크랭크 (°/초)
const LIFT_SPEED = 90;                          // 승강기 (mm/초)
const T_AIM = 0.6, T_LOOK = 0.8;                // 겨누기, 떨어진 자리 보기 (초)
const SLOW = 0.12, FAST = 0.8;                  // 비행은 로봇 옆에서는 천천히, 멀어지면 빠르게 보인다 (실제 = 1)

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
  ad.full.expandByPoint(new V3(0, -290, 0));            // 아래쪽 조작 패널에 바닥이 가리지 않게 구도를 올린다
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

// 기능 조작: 펼침 = 과녁과 짐작 · 쏘기 · 저절로 쏘기 · 새 과녁 · 거리의 답 · 방향의 답, 접힘 = 조절바
// 로봇은 과녁이 어디 있는지 모른다. 사람의 답만 듣고 힘과 방향의 짐작을 고친다
function shootFn(e) {
  const zero = { rate: 1, pull: 0, force: 7.5, turn: 0 };
  const v = { ...zero };
  const live = { ...zero };
  const WORDS = [['짧다', '맞다', '길다'], ['왼쪽', '맞다', '오른쪽']];
  let target = newTarget(), guess = [fresh(), fresh()];      // 과녁(로봇은 모름), 힘과 방향의 짐작
  let shots = [], day = 0;                                   // 이 과녁에 쏜 자리들, 몇 번째 과녁인가
  let crank = 0, rack = 1, force = 7.5, turn = 0;            // 지금 자세
  let loaded = 0, flight = null, answer = [null, null];      // 다음에 쏠 칸, 날아가는 비행기, 들은 답
  let program = null, task = null, state = 'ready', wish = false, auto = false, on = false;

  // ── 한 동작: 남은 시간을 받아 움직이고, 끝나면 true
  const during = (time, f = () => {}) => { let t = 0; return (dt) => { t = t + dt > time - 1e-6 ? time : t + dt; f(t / time); return t === time; }; };
  const toCrank = (to, speed) => { const from = crank; return during((to - from) / speed, (k) => { crank = mix(from, to, k); }); };
  const toRack = (to) => { const from = rack; return during(Math.max(0.05, (Math.abs(to - from) * e.RACK.travel) / LIFT_SPEED), (k) => { rack = mix(from, to, ease(k)); }); };
  const aimed = () => force === pick(guess[0]) && turn === aimAngle(pick(guess[1]));
  const toAim = () => { const a = [force, turn], b = [pick(guess[0]), aimAngle(pick(guess[1]))]; return during(T_AIM, (k) => { force = mix(a[0], b[0], ease(k)); turn = mix(a[1], b[1], ease(k)); if (k === 1) [force, turn] = b; }); };

  // ── 쏘기: 막대가 판 밑으로 숨어 고무줄이 놓이면 비행기가 나간다. 그동안 크랭크는 앞까지 돈다
  function fire() {
    const cells = [pick(guess[0]), pick(guess[1])], from = day;
    const shot = shoot(target, ...cells);
    let push = 0, t = 0;
    const end = (shot.path.length - 1) * STEP, tilt = e.TILT * DEG, wall = e.BAND.wall;
    flight = null;
    return (dt) => {
      crank = Math.min(FRONT, crank + SHOT_SPEED * dt);
      if (!flight) {
        if (rocker(CRANK0 + crank).a > -e.BAND.release) return false;      // 아직 손가락에 걸려 있다
        flight = { shot, day: from, u: 0 };
      }
      const f = wall + push;
      if (f < REACH) {                                         // 판 위: 고무줄 기둥까지 빨라진다
        const k = clamp((push + 4) / (e.FORCE.post - wall), 0, 1);
        push += shot.v * 1000 * Math.sqrt(k) * SLOW * dt;
        e.setPlane(loaded, { f: wall + push, h: e.DECK });
        return false;
      }
      const [x0] = at(shot.path, t);
      t = Math.min(end, t + mix(SLOW, FAST, clamp((x0 - 0.5) / 0.6, 0, 1)) * dt);
      const [x, y, up] = at(shot.path, t), u = x / shot.land0, side = shot.bend * u * DEG;
      flight.u = u;
      // 비행 길은 땅에서 잰 것이므로, 기울어진 로봇에서 본 자리로 바꾼다
      const fwd = REACH + (x * Math.cos(tilt) + (y - TABLE) * Math.sin(tilt)) * 1000, high = e.DECK + ((y - TABLE) * Math.cos(tilt) - x * Math.sin(tilt)) * 1000;
      e.setPlane(loaded, fwd > AWAY ? null : { f: fwd * Math.cos(side), s: x * 1000 * Math.sin(side), h: high, pitch: up - e.TILT, yaw: 2 * shot.bend * u });
      if (t < end || crank < FRONT) return false;
      e.setPlane(loaded, null);
      if (from === day) shots.push({ land: shot.land, truth: shot.truth, cells });
      flight = null;
      return true;
    };
  }
  /** 비행 길에서 t초의 [앞, 높이, 위로 본 각] */
  function at(path, t) {
    const i = Math.min(path.length - 2, Math.floor(t / STEP)), k = clamp(t / STEP - i, 0, 1), [a, b] = [path[i], path[i + 1]];
    return [mix(a[0], b[0], k), mix(a[1], b[1], k), Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG];
  }

  function* run() {
    for (;;) {
      state = 'pull';
      if (loaded === PLANES) {                                // 네 대를 다 쏘면 끝까지 올려 새로 싣는다
        yield toRack(1);
        for (loaded = 0; loaded < PLANES; loaded++) e.setPlane(loaded, 'shelf');
        loaded = 0;
        yield during(0.4);
      }
      if (crank >= FRONT) crank -= 360;
      yield toCrank(HOLD, PULL_SPEED);                        // 접촉 센서가 눌릴 때까지
      state = 'load';
      yield toRack(e.rackFor(loaded));                        // 적외선 센서가 다음 칸을 볼 때까지
      state = 'aim';
      yield toAim();
      state = 'ready';
      while (!wish && !auto) yield aimed() ? null : toAim();
      if (!aimed()) yield toAim();
      wish = false;
      state = 'shoot';
      const from = day;
      yield fire();
      loaded++;
      if (from !== day) continue;                             // 나는 사이에 과녁이 바뀌었다
      state = 'ask';
      answer = [null, null];
      for (let look = 0; answer.includes(null) && from === day;) {
        if (auto && look) answer = [...shots[shots.length - 1].truth];
        else if (auto) { look = 1; yield during(T_LOOK); } else yield null;
      }
      if (from !== day) continue;
      const { cells } = shots[shots.length - 1];
      guess = guess.map((w, i) => hear(w, cells[i], answer[i]));
      state = 'learn';
      yield during(0.5);
    }
  }
  function clear() {
    target = newTarget();
    guess = [fresh(), fresh()];
    shots = [];
    answer = [null, null];
    day++;
  }

  // ── 버튼 판: 앱은 버튼을 누를 때만 다시 그리므로, 그림과 글은 여기서 바로 바꾼다
  const ID = 'plane-shoot';
  const BLUE = '#2f6fe0', RED = '#e5482d';
  const MW = 92, MH = 140, M = 15.2;                          // 과녁 그림의 크기와 1 m의 길이 (로봇은 아래 가운데, 앞이 위)
  const mx = (left) => MW / 2 - left * M, my = (ahead) => MH - 12 - ahead * M;
  function field() {
    const spot = ([a, s], r, more) => `<circle cx="${mx(s).toFixed(1)}" cy="${my(a).toFixed(1)}" r="${r}" ${more}/>`;
    let out = `<clipPath id="${ID}-clip"><rect width="${MW}" height="${MH}" rx="8"/></clipPath><g clip-path="url(#${ID}-clip)"><rect width="${MW}" height="${MH}" fill="rgba(0,0,0,.05)"/>`;
    const g = [target.goal, 0], hit = shots.some((s) => !s.truth[0] && !s.truth[1]);
    out += `<rect x="${mx(NEAR)}" y="${my(g[0] + NEAR)}" width="${2 * NEAR * M}" height="${2 * NEAR * M}" rx="3" fill="${hit ? 'rgba(229,72,45,.3)' : '#fff'}" stroke="${RED}" stroke-width="1.6"/>` + spot(g, 1.8, `fill="${RED}"`);
    out += `<path d="M${mx(0) - 6} ${MH - 4}L${mx(0)} ${MH - 14}L${mx(0) + 6} ${MH - 4}Z" fill="#2b2b2e" transform="rotate(${-turn.toFixed(1)} ${mx(0)} ${MH - 8})"/>`;
    shots.slice(-12).forEach((s, i, all) => { const now = i === all.length - 1 && !flight; out += spot(s.land, now ? 3.6 : 2.4, now ? `fill="${BLUE}" stroke="#fff" stroke-width="1.2"` : `fill="${BLUE}" opacity=".35"`); });
    if (flight && flight.day === day) {
      const line = [], { shot, u } = flight, to = (k) => { const a = (turn + shot.bend * k) * DEG; return [shot.land0 * k * Math.cos(a), shot.land0 * k * Math.sin(a)]; };
      for (let i = 0; i <= 12; i++) line.push(to((u * i) / 12));
      out += `<path d="M${line.map(([a, s]) => `${mx(s).toFixed(1)} ${my(a).toFixed(1)}`).join('L')}" fill="none" stroke="${BLUE}" stroke-width="1.6" stroke-dasharray="3 2"/>` + spot(to(u), 3, `fill="${BLUE}"`);
    }
    return out + '</g>';
  }
  function board() {
    const text = (x, y, s, size = 10, anchor = 'middle') => `<text x="${x}" y="${y}" font-size="${size}" font-weight="700" text-anchor="${anchor}" fill="currentColor">${s}</text>`;
    const hits = shots.filter((s) => !s.truth[0] && !s.truth[1]).length;
    let out = field() + text(104, 12, `${shots.length}발`, 12, 'start') + text(258, 12, `맞힘 ${hits}`, 12, 'end');
    // 16칸의 짐작. 진한 칸이 다음에 쏠 칸. 방향은 왼쪽 칸이 그림에서도 왼쪽에 오게 뒤집는다
    [['약', '힘', '강'], ['왼', '방향', '오른']].forEach(([a, name, b], n) => {
      const top = 18 + n * 62, w = guess[n], most = Math.max(...w), now = pick(w);
      w.forEach((q, i) => {
        const x = 104 + (n ? CELLS - 1 - i : i) * 9.7, h = 2 + (40 * q) / Math.max(most, 16);
        out += `<rect x="${x.toFixed(1)}" y="${(top + 44 - h).toFixed(1)}" width="8.2" height="${h.toFixed(1)}" rx="1.5" fill="${i === now ? BLUE : 'rgba(47,111,224,.3)'}"/>`;
      });
      out += text(104, top + 56, a, 10, 'start') + text(181, top + 56, name) + text(258, top + 56, b, 10, 'end');
    });
    return `<svg width="260" height="${MH}" viewBox="0 0 260 ${MH}" role="img" aria-label="과녁과 떨어진 자리, 힘과 방향의 짐작">${out}</svg>${tint()}`;
  }
  // 답 단추: 답을 기다릴 때만 또렷하게, 고른 답에는 테두리
  const KEY = (n, i) => `[data-act="${n ? 'd' : 'p'}${i}"]`;
  const button = (n, a) => KEY(n, n ? 1 - a : a + 1);          // 답 -1 = 오른쪽에 떨어짐(왼쪽으로 모자람)
  function tint() {
    let css = '';
    if (state !== 'ask') css += `${[0, 1].flatMap((n) => [0, 1, 2].map((i) => KEY(n, i)))}{opacity:.45}`;
    else answer.forEach((a, n) => { if (a !== null) css += `${button(n, a)}{outline:2.5px solid ${BLUE};outline-offset:-2.5px}`; });
    if (state === 'ask' || state === 'shoot' || auto) css += '[data-act="shoot"]{opacity:.45}';
    return `<style>${css}</style>`;
  }
  const drawn = {};
  function paint() {
    if (typeof document === 'undefined') return;
    const now = auto ? '멈추기' : '저절로 쏘기';
    const map = [day, shots.length, state, auto, answer, turn.toFixed(1), flight ? flight.u.toFixed(3) : '', guess[0], guess[1]].join('|');
    if (drawn.say !== now) { const el = document.getElementById(`${ID}-say`); if (el) { el.innerHTML = now; drawn.say = now; } }
    if (drawn.map !== map) { const el = document.getElementById(`${ID}-map`); if (el) { el.innerHTML = board(); drawn.map = map; } }
  }
  const STYLE = `<style>[data-act="map"]{height:156px!important}[data-act="auto"]{padding:0 2px!important}[id^="${ID}-"]{display:block;line-height:1.3;text-align:center}[id^="${ID}-"] svg{display:block;margin:auto;max-width:100%}</style>`;

  function show() {
    e.setAll({ crank, force, rack, turn });
    live.pull = v.pull = e.rocker().a;
    live.force = v.force = force;
    live.turn = v.turn = -turn;                               // 조절바에서도 왼쪽이 왼쪽
    paint();
  }

  const side = (x) => (Math.abs(x) < 0.5 ? '0°' : `${x < 0 ? '왼' : '오른'} ${Math.round(Math.abs(x))}°`);
  return {
    title: '',
    get items() {
      drawn.map = drawn.say = null;
      return [
        { type: 'actions', items: [{ id: 'map', label: `${STYLE}<span id="${ID}-map">${board()}</span>` }] },
        { type: 'actions', items: [{ id: 'shoot', label: '쏘기', hot: true }, { id: 'auto', label: `<span id="${ID}-say">${auto ? '멈추기' : '저절로 쏘기'}</span>` }, { id: 'clear', label: '새 과녁' }] },
        ...WORDS.map((w, n) => ({ type: 'actions', items: w.map((label, i) => ({ id: `${n ? 'd' : 'p'}${i}`, label })) })),
        { type: 'bar', id: 'rate', label: '빠르기', col: 'ca', min: 0.5, max: 4, step: 0.5, fmt: (x) => `${(Math.round(x * 2) / 2).toFixed(1)}배` },
        { type: 'bar', id: 'pull', label: '당기는 막대', col: 'cb', min: -30, max: 33, step: 0.5, fmt: (x) => `${Math.round(x) || 0}°` },
        { type: 'bar', id: 'force', label: '고무줄 힘', col: 'ca', min: 0, max: CELLS - 1, step: 0.1, fmt: (x) => `${Math.round(x) + 1}단계` },
        { type: 'bar', id: 'turn', label: '방향', col: 'cb', min: -18, max: 18, step: 0.1, fmt: side },
      ];
    },
    v,
    set(id, x) {
      if (id === 'rate') { live.rate = x; return; }
      if (id === 'auto') { auto = !auto; wish = false; return; }
      if (id === 'clear') { clear(); wish = false; return; }
      if (id === 'shoot') { if (!auto && state !== 'ask' && state !== 'shoot') wish = true; return; }
      if (!/^[pd][0-2]$/.test(id) || state !== 'ask' || auto) return;      // 그림과 나머지 조절바는 보여 주기만 한다
      const n = id[0] === 'd' ? 1 : 0;
      answer[n] = n ? 1 - id[1] : id[1] - 1;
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
      if (moved) show(); else paint();
      return moved;
    },
    live,
    stats: () => [
      ['상태', state],
      ['발', `${shots.length}`],
      ['맞힘', `${shots.filter((s) => !s.truth[0] && !s.truth[1]).length}`],
      ['다음 칸', `${pick(guess[0])} ${pick(guess[1])}`],
      ['바른 답', shots.length ? shots[shots.length - 1].truth.join(' ') : ''],
    ],
    busy: () => !!task || wish || auto,
    exit() {
      Object.assign(v, zero);
      Object.assign(live, zero);
      clear();
      crank = turn = loaded = 0;
      rack = 1;
      force = 7.5;
      program = task = flight = null;
      wish = auto = on = false;
      state = 'ready';
      e.reset();
    },
  };
}
