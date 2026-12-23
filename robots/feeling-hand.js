import { buildFeelingHand, EXPLODE } from '../src/feeling-hand/assemble.js';
import { SHEETS } from '../src/feeling-hand/assembly.js';
import { CAM, FRAMES, HOLD, LIFT, MEAN, REST, ROLLER, THUMB, WRIST, drive, frameAt, pinAt, thumbMin, touch, wrist, yaw } from '../src/feeling-hand/linkage.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, ease, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'feeling-hand', name: '만능 로봇 손', mods: 9 };

const SPEED = { frame: 2, cam: 90, thumb: 50, yaw: 60, wrist: 60 };     // 처음 빠르기 (°/s). 받침틀은 4°만 움직여도 손가락이 30° 접힌다
const WAVE_RPM = 12;        // 물결칠 때 캠축이 처음에 도는 빠르기 (1분에 몇 바퀴)
const SLOW = 18;            // 잡거나 맞댈 때 엄지는 닿는 순간 멈출 수 있게 천천히 굽힌다 (°/s)
const UP = 180;             // 손목 크랭크 반 바퀴 = 다 듦
const YAWS = [-101, 80];    // 엄지 돌리기 크랭크의 양 끝 (°): 새끼 쪽 끝 ~ 검지 쪽 끝
const CLEAR = 60;           // 엄지가 이보다 덜 굽어 있으면 손가락이 따로 접혀도 닿지 않는다 (°)
const FIST = 45;            // 주먹을 쥘 때 엄지를 굽힐 수 있는 끝 (°)
const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ALL_RATE = 0.08;      // 손가락 시험과 마지막 시험은 차례가 많아 더 천천히

// 롤러를 잡는 자리: 받침틀 각과 엄지가 닿는 각. 작은 롤러는 손가락을 조금 더 접어야 엄지가 닿는다
const THIN = -frameAt(38);
const GRABS = {
  thick: { frame: FRAMES.thick, thumb: HOLD.thick },
  thin: { frame: THIN, thumb: touch('thin', drive(THIN, pinAt(MEAN, 0)).a) },
};
// 엄지와 맞대는 손가락: 엄지가 그 손가락 끝에 닿는 자리 (부품 겹침 검사로 잰 값)
const MEETS = [
  { name: '중지', cam: { wave: 90, pair: 90 }, yaw: 60, thumb: 49 },
  { name: '약지', cam: { wave: 180, pair: 0 }, yaw: -101, thumb: 47 },
];
// 캠 핀 자리에 따라 차례로 접히는 손가락과 그때의 캠축 각
const FOLDS = {
  wave: [['검지', 0], ['중지', 90], ['약지', 180], ['새끼', 270]],
  pair: [['첫 쌍', 0], ['둘째 쌍', 90]],
};
const norm = (a) => ((a + 180) % 360 + 360) % 360 - 180;

// 천천히 멈추며 목표로 간다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildFeelingHand(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();      // '10'이 맨 앞으로 오지 않게 번호 순서로
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.5, 0.45, -1], fit: 1.35, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '캠축 모터 (양축)', match: /^캠축 모터 M1/ },
      { port: 'M2', label: '엄지 돌리기 모터', match: /^엄지 돌리기 모터 M2/ },
      { port: 'M3', label: '손목 모터 1', match: /^손목 모터 M3/ },
      { port: 'M4', label: '손목 모터 2 (M3과 반대로 연결)', match: /^손목 모터 M4/ },
      { port: 'OUT1', label: '받침틀 서보', match: /^받침틀 서보 1 OUT1/ },
      { port: 'OUT2', label: '엄지 서보', match: /^엄지 서보 2 OUT2/ },
      { port: 'IN1', label: '손바닥 접촉 센서', match: /^손바닥 접촉 센서 IN1/ },
      { port: 'IN2', label: '엄지 접촉 센서', match: /^엄지 접촉 센서 IN2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '왼쪽 배터리케이스 → CPU 전원', match: /^배터리 왼 \(/ },
      { port: '전원', label: '오른쪽 배터리케이스 → CPU 전원', match: /^배터리 오른 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'fingers', afterHolder: last('04'), focusPt: new V3(0, LIFT + CAM.C[1], -CAM.C[0] / 2),
        name: '★ 손가락 시험: 캠축이 하나씩 접고, 받침틀 서보가 함께 접는다', short: '04 · ★ 손가락 시험',
      },
      {
        id: 'thumb', afterHolder: last('06'), focusPt: new V3(0, LIFT + THUMB.G[1], -THUMB.G[0]),
        name: '★ 엄지 시험: 모터가 옆으로 돌리고 서보가 굽힌다', short: '06 · ★ 엄지 시험',
      },
      {
        id: 'wrist', afterHolder: last('08'), focusPt: new V3(0, LIFT + WRIST.W[1], -WRIST.W[0]),
        name: '★ 손목 시험: 모터 두 개가 손을 내리고 든다', short: '08 · ★ 손목 시험',
      },
      {
        id: 'all', afterHolder: last('09'), focusPt: new V3(0, LIFT, 0),
        name: '★ 물결치고 잡기 시험: 손가락, 엄지, 손목을 차례로 움직인다', short: '09 · ★ 물결치고 잡기 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      testing = id;
      const all = id === 'all', swing = Math.sin(Math.PI * phase) ** 2;     // 갔다가 제자리로
      const part = (a, b) => ease(Math.max(0, Math.min(1, (phase - a) / (b - a))));     // 시험 시간의 a ~ b 동안 0 → 1
      const span = (a, b, k) => a + (b - a) * k;
      const bend = part(0.4, 0.5) - part(0.9, 1), press = part(0.5, 0.6) - part(0.8, 0.9), up = part(0.6, 0.7) - part(0.7, 0.8);
      const side = Math.sin(2 * Math.PI * phase);       // 엄지: 검지 쪽으로 갔다가 새끼 쪽으로
      e.setCam(MEAN + (id === 'fingers' ? 360 * part(0, 0.65) : all ? 360 * part(0, 0.4) : 0));
      e.setFrame(all ? span(FRAMES.open, FRAMES.thick, bend) : span(FRAMES.open, FRAMES.tight, id === 'fingers' ? part(0.65, 0.82) - part(0.82, 1) : 0));
      e.setYaw(id === 'thumb' ? span(REST.yaw, YAWS[side > 0 ? 1 : 0], Math.abs(side)) : REST.yaw);
      e.setThumb(all ? span(THUMB.open, HOLD.thick, press) : span(THUMB.open, FIST, id === 'thumb' ? Math.sin(2 * Math.PI * phase) ** 2 : 0));
      e.setWrist(all ? span(REST.wrist, UP, up) : REST.wrist + (id === 'wrist' ? 360 * phase : 0));
    },
  });
  // 첫 구도에 옆으로 돌린 엄지와 든 손까지 들어오게 하고, 아래쪽 조작 패널에 받침이 가리지 않게 구도를 올린다
  for (const w of [REST.wrist, UP]) {
    e.setWrist(w);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -190, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing === 'all' || testing === 'fingers' ? ALL_RATE : testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = handFn(e);
  return ad;
}

// 기능 조작: 펼침 = 센서로 잡기 · 손목 · 물결치기 · 하나씩 접기 · 엄지 맞대기 · 롤러 · 캠 핀 실험 · 접힘 = 조절바
function handFn(e) {
  const OPEN = { frame: FRAMES.open, thumb: THUMB.open };       // 편 손
  const HOME = { ...OPEN, cam: MEAN, yaw: REST.yaw, wrist: REST.wrist };
  const MOVE = { frame: e.setFrame, cam: e.setCam, thumb: e.setThumb, yaw: e.setYaw, wrist: e.setWrist };
  const now = { ...HOME }, want = { ...HOME };          // 지금 각과 갈 각
  // 조절바의 값과 각 사이. 네 손가락은 접은 정도(%), 엄지는 편 자리에서 굽힌 각
  const BAR = {
    frame: { to: (x) => FRAMES.open + (FRAMES.tight - FRAMES.open) * (x / 100), from: (a) => (100 * (a - FRAMES.open)) / (FRAMES.tight - FRAMES.open) },
    thumb: { to: (x) => THUMB.open - x, from: (a) => THUMB.open - a },
    yaw: { to: (x) => x, from: (a) => a },
  };
  const live = { rpm: WAVE_RPM };
  const show = () => { for (const [k, b] of Object.entries(BAR)) live[k] = b.from(now[k]); };
  show();
  const start = { roller: 'thick', pins: 'wave', ...live };
  const v = { ...start };
  const sensors = Object.fromEntries([['palm', '05'], ['thumb', '06']].map(([k, s]) => [k, e.order[s].find((h) => h.userData.id === 'sensor-touch')]));
  const pegs = [...e.order['03'], ...e.extra].filter((h) => /^(약지|새끼) 캠 핀/.test(h.userData.name));      // 실험에서 옮기는 핀

  let hold = null, job = null, letting = false;         // hold: 'roller' 잡음 · 'meet' 맞댐 (하러 가는 중에도) · letting: 놓는 중
  let waving = false, raise = false;                    // raise: 잡는 동안 누른 손목 들기. 다 잡은 뒤에 든다
  let fold = -1, meet = -1;                             // 지금 접은 손가락과 맞댄 손가락의 차례 (-1 = 없음)
  let close = false, slow = false;                      // close: 엄지가 정해진 자리에서 손가락에 다가가는 중
  let later = {}, dt = 0, dirty = true;                 // later: 놓은 다음 갈 각

  const down = () => now.wrist === REST.wrist;
  const even = () => !waving && Math.abs(norm(now.cam - MEAN)) < 0.001 && Math.abs(norm(want.cam - MEAN)) < 0.001;      // 네 손가락이 고름
  const turnCam = (a) => { want.cam = now.cam + norm(a - now.cam); };      // 가까운 쪽으로 돈다
  // 손가락과 엄지가 부딪히지 않게 지금 갈 수 있는 자리. null = 다른 곳이 비킬 때까지 기다린다
  function goal(k) {
    const w = want[k], past = Math.min(now.frame, want.frame) < FRAMES.thick - 0.001;      // 롤러를 잡을 때보다 더 접음
    if (k === 'cam') return down() && now.frame >= FRAMES.thick - 0.001 && (close || now.thumb >= CLEAR) ? w : null;
    if (k === 'frame') return !even() ? Math.max(w, FRAMES.thick) : w < FRAMES.thick && !close && now.thumb < FIST ? FRAMES.thick : w;
    if (k === 'thumb') return Math.max(w, close ? 0 : !even() ? CLEAR : past ? FIST : 0, thumbMin(yaw(now.yaw).a));
    if (k === 'wrist') return even() || w < now.wrist ? w : null;      // 물결은 손목이 내려와 있을 때만 친다
    return w;
  }
  const there = (k) => { const g = goal(k); return g === null || now[k] === g; };

  function* reach(to) {
    Object.assign(want, to);
    do yield; while (Object.keys(to).some((k) => now[k] !== want[k]));
  }
  function* wait(sec) { for (let t = 0; t < sec; t += dt) yield; }
  function* press(sensor) {                             // 접촉 센서가 눌림
    setHighlight(sensor, true);
    yield* wait(0.8);
    setHighlight(sensor, false);
  }
  function* release() {                                 // 손목을 내리고, 엄지와 손가락을 차례로 편다
    letting = true;
    if (e.get().roller) yield* reach({ wrist: REST.wrist });
    yield* reach({ thumb: THUMB.open });
    close = false;
    turnCam(MEAN);
    yield* reach({ frame: FRAMES.open, cam: want.cam });
    e.setRoller(null);
    letting = false;
    Object.assign(want, later);
    later = {};
  }
  function* grab() {
    turnCam(MEAN);
    yield* reach({ ...OPEN, cam: want.cam, yaw: REST.yaw, wrist: REST.wrist });      // 손을 펴고 엄지를 가운데로
    e.setRoller(v.roller);
    yield* press(sensors.palm);                         // 손바닥 센서가 눌린다
    close = slow = true;
    yield* reach({ frame: GRABS[v.roller].frame });
    yield* reach({ thumb: GRABS[v.roller].thumb });
    slow = false;
    yield* press(sensors.thumb);                        // 엄지 센서가 눌려 멈춘다
    if (raise) want.wrist = UP;
  }
  function* touchTip() {                                // 손가락 하나를 더 접고 엄지를 옆으로 돌려 맞댄다
    const m = MEETS[meet];
    turnCam(m.cam[v.pins]);
    yield* reach({ frame: FRAMES.thick, cam: want.cam, yaw: m.yaw, wrist: REST.wrist });
    close = slow = true;
    yield* reach({ thumb: m.thumb });
    slow = false;
    yield* press(sensors.thumb);
  }
  function* movePegs() {                                // 캠 핀 두 개를 옮겨 끼우고 물결로 보여 준다
    turnCam(MEAN);
    yield* reach({ ...OPEN, cam: want.cam, wrist: REST.wrist });
    for (const h of pegs) setHighlight(h, true);
    yield* wait(0.7);
    e.setPins(v.pins);
    yield* wait(0.7);
    for (const h of pegs) setHighlight(h, false);
    waving = true;
  }
  function* both(...list) { for (const f of list) yield* f(); }
  function begin(...list) {                             // 하던 일을 그만두고 새로 시작한다
    for (const h of [...Object.values(sensors), ...pegs]) setHighlight(h, false);
    slow = raise = letting = waving = false;
    later = {};
    if (!list.includes(movePegs)) e.setPins(v.pins);
    if (e.get().roller || close) list.unshift(release);
    letting = list[0] === release;
    job = list.length ? both(...list) : null;
  }
  // 롤러를 놓거나 맞댄 엄지를 떼고, 다른 버튼의 차례도 처음으로
  function clear(...list) {
    hold = null;
    fold = meet = -1;
    begin(...list);
  }

  return {
    title: '',
    get items() {
      const up = job ? raise : want.wrist > (REST.wrist + UP) / 2;
      const folds = FOLDS[v.pins];
      return [
        { type: 'actions', items: [
          hold === 'roller' ? { id: 'drop', label: '놓기', hot: true } : { id: 'grab', label: '센서로 잡기', hot: true },
          { id: 'lift', label: up ? '손목 내리기' : '손목 들기' },
        ] },
        { type: 'actions', items: [
          { id: 'wave', label: waving ? '물결 멈춤' : '물결치기' },
          { id: 'fold', label: fold + 1 < folds.length ? `접기: ${folds[fold + 1][0]}` : '모두 펴기' },
          { id: 'meet', label: meet + 1 < MEETS.length ? `맞대기: ${MEETS[meet + 1].name}` : '엄지 떼기' },
        ] },
        { type: 'seg', id: 'roller', label: '잡을 롤러', wide: true, options: Object.entries(ROLLER).map(([k, x]) => [k, `${k === 'thick' ? '큰' : '작은'} 것 ${Math.floor(x * 2)} mm`]) },
        { type: 'seg', id: 'pins', label: `손가락 접는 차례 (캠 핀 ${v.pins === 'wave' ? '0 · 90 · 180 · 270°' : '0 · 90 · 0 · 90°'})`, wide: true, options: [['wave', '하나씩'], ['pair', '둘씩']] },
        { type: 'bar', id: 'frame', label: '네 손가락', col: 'ca', min: 0, max: 100, step: 1, fmt: (x) => `${Math.round(x)}%` },
        { type: 'bar', id: 'rpm', label: '물결', col: 'cb', min: 4, max: 30, step: 1, fmt: (x) => `${Math.round(x)}바퀴/분` },
        { type: 'bar', id: 'thumb', label: '엄지 굽힘', col: 'ca', min: 0, max: THUMB.open - THUMB.min, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'yaw', label: '엄지 옆', col: 'cb', min: YAWS[0], max: YAWS[1], step: 1, fmt: (x) => { const a = Math.round(yaw(x).a); return a ? `${a > 0 ? '검지' : '새끼'} 쪽 ${Math.abs(a)}°` : '가운데'; } },
      ];
    },
    v,
    set(id, x) {
      dirty = true;
      if (id === 'rpm') { live.rpm = x; return; }
      if (BAR[id]) {
        const a = BAR[id].to(x);
        if (hold) clear();                              // 놓은 다음 직접 움직인다
        if (letting) later[id] = a; else if (!job) want[id] = a;
        return;
      }
      if (id === 'roller') {
        v.roller = x;
        if (hold === 'roller') begin(grab);             // 잡고 있었으면 놓고 새로 잡는다
      } else if (id === 'pins') {
        v.pins = x;
        clear(movePegs);
      } else if (id === 'grab') {
        clear(grab);
        hold = 'roller';
      } else if (id === 'drop') clear();
      else if (id === 'lift') {
        if (job && hold === 'roller') raise = !raise;   // 다 잡은 뒤에 든다
        else {
          const to = want.wrist > (REST.wrist + UP) / 2 ? REST.wrist : UP;
          if (hold !== 'roller') { clear(); turnCam(MEAN); }
          if (letting) { later.wrist = to; raise = to === UP; } else want.wrist = to;
        }
      } else if (id === 'wave') {
        const on = !waving;
        clear();
        want.wrist = REST.wrist;
        if (on) waving = true; else turnCam(MEAN);
      } else if (id === 'fold') {
        const next = fold + 1 < FOLDS[v.pins].length ? fold + 1 : -1;
        clear();
        fold = next;
        const to = next < 0 ? MEAN : FOLDS[v.pins][next][1];
        const go = function* () { turnCam(to); yield* reach({ ...OPEN, cam: want.cam, wrist: REST.wrist }); };
        begin(go);
      } else if (id === 'meet') {
        const next = meet + 1 < MEETS.length ? meet + 1 : -1;
        clear(...(next < 0 ? [] : [touchTip]));
        meet = next;
        hold = next < 0 ? null : 'meet';
      }
      return 'rebuild';
    },
    update(step) {
      dt = step;
      let moved = dirty || !!job || waving;
      dirty = false;
      if (job && job.next().done) job = null;
      if (waving && !job && goal('cam') !== null) {
        now.cam = want.cam = now.cam + live.rpm * 6 * dt;
        e.setCam(now.cam);
      }
      for (const k of Object.keys(now)) {
        if (there(k)) continue;
        now[k] = approach(now[k], goal(k), k === 'thumb' && slow ? SLOW : SPEED[k], dt);
        MOVE[k](now[k]);
        moved = true;
      }
      if (moved) {
        show();
        Object.assign(v, live);
      }
      return moved;
    },
    live,
    stats: () => [
      ['손가락', e.get().fingers.map((a) => `${Math.round(a)}°`).join(' ')],
      ['엄지', `${live.thumb.toFixed(1)}°`],
      ['엄지 옆', `${Math.round(yaw(now.yaw).a)}°`],
      ['손목', `${Math.round(wrist(now.wrist).a)}°`],
      ['롤러', `${e.get().roller || '없음'}${e.get().touching ? ' 닿음' : ''}`],
    ],
    busy: () => !!job || waving || Object.keys(now).some((k) => !there(k)),
    exit() {
      for (const h of [...Object.values(sensors), ...pegs]) setHighlight(h, false);
      job = hold = null;
      letting = waving = raise = close = slow = false;
      fold = meet = -1;
      later = {};
      Object.assign(now, HOME);
      Object.assign(want, HOME);
      Object.assign(live, { rpm: WAVE_RPM });
      show();
      Object.assign(v, start);
      dirty = true;
      e.setPins('wave');
      e.setRoller(null);
      e.reset();
    },
  };
}
