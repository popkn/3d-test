import { detailAdapter, partBounds, V3 } from './lib.js';

// 바퀴 넷 달린 작은 차의 공용 어댑터 (몬스터 버기카 · 아이스크림 트럭). 달리는 법은 포뮬러 레이싱카와 같다
// cfg = { TRACK, SHEETS, wiring: 더 꽂는 전선, test: 움직임 시험, lapName, top: 가장 빠를 때 mm/초,
//         extra: (e, api) => 차마다 다른 움직임 { items, v, set, lap, update, stats, busy, reset } }

const TEST_RATE = 0.25;     // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const DEG = Math.PI / 180;
const ACCEL = 500;          // 출발하고 멈출 때 (mm/초²)
const STEP = 45;            // 앞으로 · 뒤로 한 번에 가는 거리 (mm)
const TURN = 45;            // 왼쪽 · 오른쪽 한 번에 도는 각 (°)
const FAR = 2 * STEP + 1;   // 화면 가운데에서 앞뒤와 옆으로 이만큼까지만 간다 (mm)
const CORNER = 101;         // 모서리 쪽은 화면 밖으로 나가기 쉬워 조금 덜 간다 (mm)
const LAP = 90;             // 한 바퀴 달리는 동그라미의 반지름 (mm)
const ROOM = 230;           // 기능 조작 화면에 담을 넓이의 절반 (mm)
const WAIT = 3;             // 미리 눌러 둘 수 있는 동작의 수

const norm = (a) => Math.atan2(Math.sin(a), Math.cos(a));

// 자리 { x, z, yaw } (yaw: + = 오른쪽)에서 왼쪽 바퀴가 l, 오른쪽 바퀴가 r만큼 굴렀을 때의 새 자리
function travel(p, l, r, HALF) {
  const s = (l + r) / 2, a = (l - r) / (2 * HALF), yaw = p.yaw + a;
  if (Math.abs(a) < 1e-9) return { x: p.x + s * Math.sin(yaw), z: p.z - s * Math.cos(yaw), yaw };
  const R = s / a;          // 도는 동그라미의 반지름
  return { x: p.x + R * (Math.cos(p.yaw) - Math.cos(yaw)), z: p.z + R * (Math.sin(p.yaw) - Math.sin(yaw)), yaw };
}

// 시험 단계 하나의 흐름 0~1에서 갔다가 돌아오기
const wave = (x) => Math.sin(Math.PI * Math.min(1, Math.max(0, x))) ** 2;

export function smallCarAdapter(e, cfg) {
  const { TRACK, SHEETS } = cfg;
  e.reset();
  const keys = Object.keys(SHEETS).sort().filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.62, 0.5, -1], fit: 1.45, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: e.explodeDir,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '왼쪽 앞 바퀴 모터', match: /^왼 앞 모터 M1/ },
      { port: 'M1', label: '왼쪽 뒤 바퀴 모터', match: /^왼 뒤 모터 M1/ },
      { port: 'M2', label: '오른쪽 앞 바퀴 모터', match: /^오른 앞 모터 M2/ },
      { port: 'M2', label: '오른쪽 뒤 바퀴 모터', match: /^오른 뒤 모터 M2/ },
      ...cfg.wiring,
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '배터리케이스 → CPU 전원', match: /^건전지 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'wheels', afterHolder: last('01'), focusPt: new V3(0, TRACK.wheelR, 0),
        name: '★ 바퀴 시험: 네 바퀴가 함께 앞으로 돌고, 다음에는 왼쪽과 오른쪽이 반대로 돈다', short: '01 · ★ 바퀴 시험',
      },
      { id: cfg.test.turn, afterHolder: last(cfg.test.after), focusPt: new V3(...TRACK.pivots[cfg.test.turn]), name: `★ ${cfg.test.name}`, short: `${cfg.test.after} · ★ ${cfg.test.short}` },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setWheels(0, 0); e.setTurn(cfg.test.turn, 0); }
      testing = id;
      if (id === 'wheels') {
        const one = wave(phase * 2), two = wave(phase * 2 - 1);
        e.setWheels(120 * (one + two), 120 * (one - two));
      } else if (id === cfg.test.turn) e.setTurn(id, cfg.test.at(phase, wave));
    },
  });
  // 기능 조작에서는 달리는 길이 모두 화면에 들어오게 더 넓게 본다 (좁은 330 px 화면에서도)
  const wide = partBounds(e.root);
  for (const [x, z] of [[1, 1], [-1, -1]]) wide.expandByPoint(new V3(x * ROOM, -110, z * ROOM));
  ad.full.expandByPoint(new V3(0, -60, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = driveFn(e, { root: e.root, box: wide, frameOpts: { ...ad.frameOpts, fit: 1.42 } }, cfg);
  return ad;
}

function place(root, { x, z, yaw }) {
  root.position.set(x, 0, z);
  root.rotation.y = -yaw;
}

// 기능 조작: 앞으로 · 뒤로 · 왼쪽 · 오른쪽 · 한 바퀴 달리기 + 차마다 다른 움직임 (extra)
// 길을 따로 그리지 않는다. 왼쪽과 오른쪽 바퀴가 굴러간 거리에서 차의 자리를 계산하므로 바퀴가 미끄러지지 않는다
function driveFn(e, view, cfg) {
  const HALF = cfg.TRACK.halfTrack, STEP_SPEED = cfg.top * 0.5, extra = cfg.extra(e);
  const home = { x: 0, z: 0, yaw: 0 };
  let plan = [];                                        // 남은 동작 { l, r, top }: 왼쪽 · 오른쪽 바퀴가 굴러갈 거리
  let from = home, now = home, goal = home;             // 지금 동작을 시작한 자리 · 지금 자리 · 남은 동작을 마친 자리
  let gone = 0, speed = 0;                              // 더 많이 구르는 바퀴가 굴러간 거리와 빠르기
  let base = [0, 0], rolled = [0, 0], lap = false, on = false;

  function add(l, r, top = STEP_SPEED) {
    if (Math.max(Math.abs(l), Math.abs(r)) < 0.01) return;
    plan.push({ l, r, top });
    goal = travel(goal, l, r, HALF);
  }
  const straight = (d) => add(d, d);
  const turn = (a) => add(...e.turnFor(a / DEG));
  const fits = (d) => { const p = travel(goal, d, d, HALF); return Math.max(Math.abs(p.x), Math.abs(p.z)) < FAR && Math.hypot(p.x, p.z) < CORNER; };
  const free = () => !lap && plan.length < WAIT;
  const can = {
    fwd: () => free() && fits(STEP),
    back: () => free() && fits(-STEP),
    left: free,
    right: free,
    lap: () => !lap && !plan.length,
  };
  const ACT = {
    fwd: () => straight(STEP),
    back: () => straight(-STEP),
    left: () => turn(-TURN * DEG),
    right: () => turn(TURN * DEG),
    // 동그라미로 나가서 한 바퀴를 달리고 가운데로 돌아온다
    lap() {
      const d = Math.hypot(goal.x, goal.z);
      if (d > 0.5) {
        const out = norm(Math.atan2(goal.x, -goal.z) - goal.yaw);
        const rear = Math.abs(out) > Math.PI / 2 + 0.01;   // 적게 도는 쪽으로 돌아서 앞이나 뒤로 간다
        turn(rear ? norm(out + Math.PI) : out);
        straight(rear ? d - LAP : LAP - d);
        turn(rear ? -Math.PI / 2 : Math.PI / 2);
      } else {
        straight(LAP);
        turn(Math.PI / 2);
      }
      const a = Math.PI * 2;
      add((LAP + HALF) * a, (LAP - HALF) * a, cfg.top);     // 왼쪽 바퀴가 더 많이 굴러 오른쪽으로 크게 돈다
      turn(-Math.PI / 2);
      straight(-LAP);
      turn(norm(-goal.yaw));
      lap = true;
      extra.lap(true);
    },
  };
  const label = (id, text) => ({ id, label: `<span data-car="${id}">${text}</span>` });
  function lights() {
    if (typeof document === 'undefined') return;
    for (const s of document.querySelectorAll('[data-car]')) {
      const b = s.closest('button'), off = !can[s.dataset.car]();
      if (!b || b.disabled === off) continue;
      b.disabled = off;
      b.style.opacity = off ? 0.4 : '';
    }
  }

  return {
    title: '',
    enter: async () => view,
    items: [
      { type: 'actions', items: [label('fwd', '앞으로'), label('back', '뒤로')] },
      { type: 'actions', items: [label('left', '왼쪽'), label('right', '오른쪽')] },
      { type: 'actions', items: [{ ...label('lap', cfg.lapName), hot: true }] },
      ...extra.items,
    ],
    v: extra.v,
    live: {},
    set(id, x) {
      if (id in extra.v) { extra.set(id, x); return 'rebuild'; }
      if (can[id]?.()) ACT[id]();
      lights();
    },
    update(dt) {
      lights();
      const first = !on;
      on = true;
      const moved = extra.update(dt), m = plan[0];
      if (!m) return first || moved;
      const far = Math.max(Math.abs(m.l), Math.abs(m.r));
      speed = Math.min(speed + ACCEL * dt, m.top, Math.sqrt(2 * ACCEL * (far - gone)) + 4);
      gone = Math.min(far, gone + speed * dt);
      const k = gone / far;
      now = travel(from, m.l * k, m.r * k, HALF);
      rolled = [base[0] + m.l * k, base[1] + m.r * k];
      if (k === 1) {
        plan.shift();
        base = rolled;
        gone = speed = 0;
        if (!plan.length) {                             // 계산 오차가 쌓이지 않게 가까운 각으로 맞춘다
          now = { x: now.x, z: now.z, yaw: Math.round(norm(now.yaw) / (TURN * DEG)) * TURN * DEG };
          if (lap) { now = home; extra.lap(false); }
          goal = now;
          lap = false;
        }
        from = now;
      }
      e.setWheels(...rolled);
      place(e.root, now);
      return true;
    },
    stats: () => [
      ['왼쪽 바퀴', `${Math.round(rolled[0])} mm`],
      ['오른쪽 바퀴', `${Math.round(rolled[1])} mm`],
      ['자리', `${Math.round(now.x)}, ${Math.round(now.z)}, ${Math.round(now.yaw / DEG)}°`],
      ...extra.stats(),
    ],
    busy: () => plan.length > 0 || extra.busy(),
    exit() {
      plan = [];
      from = now = goal = home;
      gone = speed = 0;
      base = [0, 0]; rolled = [0, 0];
      lap = on = false;
      extra.reset();
      e.reset();
      place(e.root, home);
    },
  };
}
