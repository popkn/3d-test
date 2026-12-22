import { buildSpider, EXPLODE } from '../src/spider/assemble.js';
import { SHEETS, TRACK } from '../src/spider/assembly.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'spider', name: '거미 로봇', mods: 7 };

const MOTOR = 130 / 60 * 360;   // 걷기 모터(DC 130 rpm)의 최고 속도 (°/s)
const START_TIME = 0.6;     // 출발 · 정지에 걸리는 시간 (초)
const TURN_TIME = 1.8;      // 피하기에서 크랭크 한 바퀴에 걸리는 시간 (초)
const TEST_RATE = 0.25;     // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const LIFT = 32;            // 처음 자리로 옮길 때 들어 올리는 높이 (mm)
const DEG = Math.PI / 180;

// 피하기 실험 (크랭크 바퀴 수 · mm). 상자는 그리지 않고 센서 앞 공간을 숫자로 보여 준다 (규칙 10.9)
const SENSE = 30;           // 센서가 상자를 알아채는 거리
const NEED = 171;           // 큰 다리가 걸리지 않고 돌려면 센서 앞에 있어야 하는 공간 (다리 끝 반지름 269 − 센서 자리 98)
const HIT_TURNS = 0.95;     // 공간이 모자라면 큰 앞다리가 폭 20 cm 상자의 옆에 닿는 때 (약 30° 돌았을 때)
const COVERS = ['01', '05', '06', '07'];   // 걷는 다리를 가리는 도면
const NONE = -1;            // 앞 공간을 재지 않을 때

const BACKS = {
  1: { label: '1바퀴', note: `뒤로 1바퀴면 상자까지 약 92 mm예요. 돌려면 ${NEED} mm가 필요해서 큰 앞다리가 걸려요. 더 물러나면 어떨까요? (계산값)` },
  3: { label: '3바퀴', note: `뒤로 3바퀴면 약 216 mm라서 걸리지 않고 돌아 나와요. 진짜 로봇 앞에 폭 20 cm보다 좁은 상자를 놓고 해 보세요. (계산값)` },
};

export async function makeAdapter(ctx) {
  const e = await buildSpider(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  const sensor = e.order['07'].find((h) => /^적외선 센서 \(/.test(h.userData.name));
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.7, 0.6, -1], fit: 1.85, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '왼쪽 안쪽 걷기 모터', match: /^왼 안쪽 모터 M1/ },
      { port: 'M1', label: '왼쪽 바깥 걷기 모터 (안쪽과 반대로 돌게)', match: /^왼 바깥 모터 M1/ },
      { port: 'M2', label: '오른쪽 안쪽 걷기 모터', match: /^오른 안쪽 모터 M2/ },
      { port: 'M2', label: '오른쪽 바깥 걷기 모터 (안쪽과 반대로 돌게)', match: /^오른 바깥 모터 M2/ },
      { port: 'IN1', label: '적외선 센서 (머리 앞)', match: /^적외선 센서 \(/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '아래 배터리케이스 → CPU 전원', match: /^배터리 아래 \(/ },
      { port: '전원', label: '위 배터리케이스 → CPU 전원', match: /^배터리 위 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'inner', afterHolder: last('03'), focusPt: new V3(50, TRACK.walk.axisY, 0),
        name: '★ 안쪽 다리 시험: 모터가 크랭크를 돌리면 안쪽 다리 4개가 걷는다', short: '03 · ★ 안쪽 다리 시험',
      },
      {
        id: 'outer', afterHolder: last('04'), focusPt: new V3(105, TRACK.walk.axisY, 0),
        name: '★ 여덟 다리 시험: 바깥쪽 다리는 안쪽 다리보다 90° 앞서서 걷는다', short: '04 · ★ 여덟 다리 시험',
      },
      {
        id: 'sensor', afterHolder: last('07'), focusPt: new V3(0, 86, -95),
        name: '★ 적외선 센서 시험: 앞에 손을 대면 걷던 다리가 멈춘다', short: '07 · ★ 적외선 센서 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setCranks(0, 0); setHighlight(sensor, false); }
      testing = id;
      if (id === 'inner' || id === 'outer') e.setCranks(-360 * ease(phase));   // 한 바퀴 돌아 제자리로
      if (id === 'sensor') {
        e.setCranks(-360 * ease(Math.min(1, phase / 0.6)));
        setHighlight(sensor, phase > 0.55 && phase < 1);
      }
    },
  });
  // 첫 구도에 도는 동안의 큰 다리까지 들어오게 하고, 아래쪽 조작 패널에 발이 가리지 않게 구도를 올린다
  ad.full.union(partBounds(e.root));
  ad.full.expandByPoint(new V3(0, -115, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; setHighlight(sensor, false); e.reset(); return getManual(); };
  ad.fn = spiderFn(e, sensor);
  return ad;
}

// 기능 조작: 펼침 = 물러나는 거리 실험 · 피하기 · 걷기 · 돌기 · 다리 보기 · 접힘 = 조절바
function spiderFn(e, sensor) {
  const start = { back: '1', walk: false, turn: false, legs: false, speed: 40, gap: NONE };
  const v = { ...start };
  const live = { speed: start.speed, gap: start.gap };
  const bigLeg = e.order['05'].filter((h) => /^오른 첫째 다리 /.test(h.userData.name));   // 왼쪽으로 돌 때 상자에 닿는 다리
  let on = false;
  let left = 0, right = 0;                              // 크랭크 각 (°, 줄어드는 쪽이 앞)
  let x = 0, z = 0, yaw = 0, lift = 0;                  // 화면에서 로봇의 자리 (mm, °. + = 왼쪽으로 돎)
  let spin = [0, 0];                                    // 계속 걷기의 크랭크 속도 (°/s)
  let jobs = [];                                        // 피하기의 남은 동작
  const lit = new Map();

  const light = (h, want) => { if (!!lit.get(h) !== want) { lit.set(h, want); setHighlight(h, want); } };
  const sense = (want) => light(sensor, want);
  const caught = (want) => bigLeg.forEach((h) => light(h, want));

  function pose() {
    e.setCranks(left, right);
    e.root.position.set(x, lift, z);
    e.root.rotation.y = yaw * DEG;
  }
  // 양쪽 크랭크를 dl · dr° 돌리고, 그동안 걸은 만큼 로봇을 옮긴다. 앞으로 간 거리(mm)를 돌려준다
  function crank(dl, dr) {
    const n = Math.max(1, Math.ceil(Math.max(Math.abs(dl), Math.abs(dr)) / 5));
    let sum = 0;
    for (let i = 0; i < n; i++) {
      const s = e.step(left, right, dl / n, dr / n);
      left = (left + dl / n) % 360; right = (right + dr / n) % 360;
      x -= Math.sin(yaw * DEG) * s.forward;
      z -= Math.cos(yaw * DEG) * s.forward;
      yaw += s.turn;
      sum += s.forward;
    }
    return sum;
  }

  // ── 피하기 순서: 처음 자리로 → 앞으로 1바퀴 → 센서가 알아챔 → 뒤로 → 왼쪽으로 돌기. 끝나면 true
  const timed = (time, fn) => { let t = 0; return (dt) => { t = Math.min(time, t + dt); fn(t / time); return t >= time; }; };
  const hold = (time) => timed(time, () => {});
  const act = (fn) => () => { fn(); return true; };
  const home = () => {
    let from = null;
    return timed(1, (k) => {
      from ??= { x, z, yaw: ((yaw + 180) % 360 + 360) % 360 - 180, left, right };
      const r = 1 - ease(k);
      x = from.x * r; z = from.z * r; yaw = from.yaw * r;
      left = from.left * r; right = from.right * r;
      lift = LIFT * Math.sin(Math.PI * k);
      if (k === 1) lift = 0;
    });
  };
  const turns = (n, dl, dr, straight) => {
    let done = 0;
    return timed(n * TURN_TIME, (k) => {
      const deg = 360 * n * ease(k), d = crank(dl * (deg - done), dr * (deg - done));
      done = deg;
      if (straight) live.gap = v.gap = Math.max(0, v.gap - d);
    });
  };
  function avoid() {
    const n = Number(v.back);
    const enough = n > 1;
    v.walk = v.turn = false;
    spin = [0, 0];
    clear();
    jobs = [];
    if (x || z || yaw || left || right) jobs.push(home());
    jobs.push(
      act(() => { live.gap = v.gap = SENSE + ahead(); }), hold(0.3),
      turns(1, -1, -1, true),
      act(() => sense(true)), hold(0.8),
      turns(n, 1, 1, true),
      act(() => sense(false)), hold(0.4),
      turns(enough ? 3 : HIT_TURNS, 1, -1, false),
    );
    if (!enough) jobs.push(act(() => caught(true)));
  }
  // 앞으로 1바퀴 걷는 거리 (mm). 처음 자세에서 잰다
  function ahead() {
    let sum = 0;
    for (let a = 0; a < 360; a += 5) sum += e.step(-a, -a, -5, -5).forward;
    return sum;
  }
  function clear() {
    sense(false);
    caught(false);
    live.gap = v.gap = NONE;
  }

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'back', label: '상자를 만나면 뒤로 몇 바퀴?', wide: true, options: Object.entries(BACKS).map(([id, b]) => [id, b.label]) },
        { type: 'actions', items: [{ id: 'avoid', label: '상자 피하기', hot: true }] },
        { type: 'toggles', items: [{ id: 'walk', label: '걷기' }, { id: 'turn', label: '돌기' }, { id: 'legs', label: '다리 보기' }] },
        { type: 'note', text: BACKS[v.back].note },
        { type: 'bar', id: 'speed', label: '속도', col: 'ca', min: 10, max: 100, step: 5, fmt: (s) => `${Math.round(s)}%` },
        { type: 'bar', id: 'gap', label: '상자까지', col: 'cb', min: 0, max: 220, step: 1, fmt: (s) => (s < 0 ? '안 잼' : `${Math.round(s)} mm`) },
      ];
    },
    v,
    set(id, val) {
      if (id === 'speed') { v.speed = live.speed = val; return; }
      if (id === 'gap') return;                         // 읽기만 하는 값
      if (id === 'legs') {                              // 차체와 큰 다리, 배, 머리를 숨겨 걷는 다리를 보여 준다
        v.legs = !!val;
        for (const k of COVERS) e.setHidden(k, v.legs);
        return;
      }
      if (id === 'back' || id === 'avoid') {
        if (id === 'back') v.back = val;
        avoid();
        return 'rebuild';
      }
      v[id] = !!val;                                    // 걷기와 돌기는 하나만 켜진다
      if (v[id]) v[id === 'walk' ? 'turn' : 'walk'] = false;
      jobs = [];
      lift = 0;
      clear();
      return 'rebuild';
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; e.setGround(true); moved = true; }
      if (jobs.length) {
        if (jobs[0](dt)) jobs.shift();
        moved = true;
      } else {
        const s = MOTOR * v.speed / 100, want = v.walk ? [-s, -s] : v.turn ? [s, -s] : [0, 0];
        const most = MOTOR / START_TIME * 0.5 * dt;
        spin = spin.map((now, i) => now + Math.sign(want[i] - now) * Math.min(Math.abs(want[i] - now), most));
        if (spin[0] || spin[1]) {
          crank(spin[0] * dt, spin[1] * dt);
          // 화면이 따라가듯 로봇이 가운데로 돌아온다
          const k = 1 - Math.min(1, 3 * dt);
          x *= k; z *= k;
          moved = true;
        }
      }
      if (moved) pose();
      return moved;
    },
    live,
    stats: () => [
      ['크랭크', `왼 ${Math.round(spin[0])} · 오른 ${Math.round(spin[1])} °/s`],
      ['자리', `앞 ${Math.round(-z)} mm · ${Math.round(yaw)}°`],
    ],
    busy: () => jobs.length > 0 || v.walk || v.turn || !!spin[0] || !!spin[1],
    exit() {
      Object.assign(v, start);
      Object.assign(live, { speed: start.speed, gap: start.gap });
      jobs = [];
      spin = [0, 0];
      left = right = x = z = yaw = lift = 0;
      on = false;
      clear();
      for (const k of COVERS) e.setHidden(k, false);
      e.root.position.set(0, 0, 0);
      e.root.rotation.y = 0;
      e.reset();
    },
  };
}
