import { buildSteeringCar, EXPLODE } from '../src/steering-car/assemble.js';
import { SHEETS, TRACK } from '../src/steering-car/assembly.js';
import { idealInner, steerPose } from '../src/steering-car/linkage.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'steering-car', name: '조향 자동차', mods: 7 };

const S = TRACK.steer;
const RIGHT = S.right - S.rest, LEFT = S.left - S.rest, EXP_LEFT = S.expLeft - S.rest;   // 핸들 끝 (서보 °, 0 = 똑바로, + = 오른쪽)
const ROLL_SPEED = 0.6 * 130 / 60 * Math.PI * 2 * TRACK.wheelR;   // 달리기: DC 모터 130 rpm의 60% (mm/s)
const STEER_SPEED = 40;     // 조향 서보 빠르기 (°/s)
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const HALF_TRACK = S.track / 2;
const SWAP_TIME = 2.4;      // 잇는 막대를 바꾸는 동안 강조해서 보여 주는 시간 (초)

// 두 앞바퀴의 각 (°, + = 오른쪽) → 안쪽 · 바깥 바퀴의 각, 안쪽 바퀴가 미끄러지지 않는 각에서 어긋난 만큼
function inOut({ left, right }) {
  const [inner, outer] = left + right > 0 ? [right, left] : [-left, -right];
  return { inner, outer, off: outer > 0.05 ? Math.abs(inner - idealInner(outer, S)) : 0 };
}
// 뒤 축 가운데가 도는 원의 휜 정도 (1/mm, + = 오른쪽). 두 바퀴가 똑같이 꺾이면 바퀴가 끌리며 그 가운데쯤으로 돈다
function curve(p, equal) {
  const { inner, outer } = inOut(p);
  if (outer < 0.05) return 0;
  const R = S.wheelBase / Math.tan((equal ? (inner + outer) / 2 : outer) * Math.PI / 180) - (equal ? 0 : S.pivot[0]);
  return Math.sign(p.left + p.right) / R;
}

// 실험: 두 앞바퀴를 잇는 막대와 조향 팔
const full = (equal) => inOut(steerPose(S.right, S, equal));
const [BASE, SAME] = [full(false), full(true)];
const TIES = {
  base: { label: '안쪽을 더 꺾기', min: LEFT, note: `다 꺾으면 바깥 바퀴는 ${Math.round(BASE.outer)}°, 안쪽 바퀴는 ${Math.round(BASE.inner)}°예요. 네 바퀴가 한 점을 중심으로 돌아서 끌리지 않아요. 똑같이 꺾으면 어떨까요?` },
  same: { label: '똑같이 꺾기', min: EXP_LEFT, note: `두 바퀴가 똑같이 ${Math.round(SAME.outer)}° 꺾여요. 안쪽 바퀴가 ${SAME.off.toFixed(1)}° 모자라서 돌 때 바퀴가 옆으로 끌려요(계산값).` },
};
const LINKS = ['tie', 'rod', 'horn'];
const COVER_Y = 61, COVER_Z = 45;                       // 막대를 덮는 차체 앞판과 이음 판의 자리 (mm)

// target 쪽으로 speed(1초에) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildSteeringCar(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.5, 0.5, -1], fit: 1.45, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '왼쪽 앞 바퀴 모터', match: /^왼 앞 구동 모터 M1/ },
      { port: 'M1', label: '왼쪽 뒤 바퀴 모터', match: /^왼 뒤 구동 모터 M1/ },
      { port: 'M2', label: '오른쪽 앞 바퀴 모터', match: /^오른 앞 구동 모터 M2/ },
      { port: 'M2', label: '오른쪽 뒤 바퀴 모터', match: /^오른 뒤 구동 모터 M2/ },
      { port: 'OUT1', label: '조향 서보', match: /^조향 서보 OUT1/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '아래 배터리케이스 → CPU 전원', match: /^아래 배터리 \(/ },
      { port: '전원', label: '짐칸 배터리케이스 → CPU 전원', match: /^짐칸 배터리 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'wheels', afterHolder: last('02'), focusPt: new V3(...TRACK.wheels.wheel_FR.pivot),
        name: '★ 바퀴 시험: 모터 네 개가 바퀴를 하나씩 돌린다', short: '02 · ★ 바퀴 시험',
      },
      {
        id: 'steer', afterHolder: last('03'), focusPt: new V3(0, TRACK.wheelR, S.pivot[1]),
        name: '★ 조향 시험: 서보 하나가 두 앞바퀴를 함께 왼쪽과 오른쪽으로 꺾는다', short: '03 · ★ 조향 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setWheels(0, 0); e.setSteer(S.rest); }
      testing = id;
      const k = Math.sin(Math.PI * phase) ** 2;         // 갔다가 제자리로
      if (id === 'wheels') e.setWheels(120 * k, 120 * k);
      if (id === 'steer') { const q = Math.sin(Math.PI * 2 * phase); e.setSteer(S.rest + (q > 0 ? RIGHT : -LEFT) * q); };
    },
  });
  // 한 바퀴 도는 동안 화면을 벗어나지 않게 하고, 아래쪽 조작 패널에 바퀴가 가리지 않게 구도를 올린다
  for (const deg of [45, 90, 135]) {
    e.root.rotation.y = deg * Math.PI / 180;
    e.root.updateMatrixWorld(true);
    ad.full.union(partBounds(e.root));
  }
  e.root.rotation.y = 0;
  ad.full.expandByPoint(new V3(0, -90, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = steerFn(e);
  return ad;
}

// 기능 조작: 펼침 = 잇는 막대 실험 · 한 바퀴 돌기 · 좌우로 꺾기 · 막대 보기 · 달리기 · 접힘 = 조절바
// 자동차를 따라가며 보는 화면이라, 앞으로 가는 만큼은 옮기지 않고 도는 만큼만 차를 돌린다
function steerFn(e) {
  const start = { tie: 'base', drive: false, link: false, steer: 0, wheels: 0, off: 0 };
  const v = { ...start };
  const live = { steer: 0, wheels: 0, off: 0 };
  let on = false, tie = 'base', want = 0;               // tie: 지금 단 막대 · want: 핸들이 갈 각도 (서보 °, + = 오른쪽)
  let pose = e.setSteer(S.rest);                        // 두 앞바퀴의 각
  let swap = -1;                                        // 막대 바꾸기: -1 = 안 함, 0부터 지난 시간
  let plan = [], left = 0;                              // plan: 남은 동작 { steer } · { turn } · left: 남은 도는 각 (rad)
  let yaw = 0, dl = 0, dr = 0, speed = 0;
  const lit = new Map();
  const cover = e.order['01'].filter((h) => h.position.y > COVER_Y && h.position.z < COVER_Z);

  const light = (obj, x) => { if (!!lit.get(obj) !== x) { lit.set(obj, x); setHighlight(obj, x); } };
  function show() {
    const inside = v.link || swap >= 0;                 // 앞 덮개와 운전석, 차체 앞판을 숨겨 조향 막대를 보여 준다
    for (const k of ['04', '05', '07']) e.setHidden(k, inside);
    if (inside) for (const h of cover) h.visible = false;
    for (const k of LINKS) light(e.pivots[k], swap >= 0 ? k === 'tie' : v.link);
    for (const h of e.extra) if (h.parent !== e.pivots.tie) light(h, swap >= 0);
  }
  const target = (x) => { want = v.steer = x; };
  function next() {
    plan.shift();
    left = plan[0]?.turn || 0;
  }
  const side = (x) => (Math.round(x) === 0 ? '똑바로' : `${x > 0 ? '오른쪽' : '왼쪽'} ${Math.abs(Math.round(x))}°`);

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'tie', label: '돌 때 안쪽 앞바퀴를', wide: true, options: Object.entries(TIES).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'circle', label: '한 바퀴 돌기', hot: true }, { id: 'swing', label: '좌우로 꺾기' }] },
        { type: 'toggles', items: [{ id: 'link', label: '막대 보기' }, { id: 'drive', label: '달리기' }] },
        { type: 'note', text: TIES[v.tie].note },
        { type: 'bar', id: 'steer', label: '조향 서보', col: 'ca', min: Math.ceil(TIES[v.tie].min), max: Math.floor(RIGHT), step: 1, fmt: side },
        { type: 'bar', id: 'off', label: '안쪽 어긋남', col: 'cb', min: 0, max: 6, step: 0.1, fmt: (x) => `${x.toFixed(1)}°` },
        { type: 'bar', id: 'wheels', label: '두 앞바퀴', col: 'ca', min: -25, max: 25, step: 1, fmt: () => `${Math.abs(Math.round(pose.left))} · ${Math.abs(Math.round(pose.right))}°` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'off' || id === 'wheels') return;      // 바퀴 각과 어긋난 각은 보여 주기만 한다
      if (id === 'link') { v.link = !!x; show(); return; }
      if (id === 'circle') {
        if (plan.length) return;
        plan = [{ steer: RIGHT }, { turn: Math.PI * 2 }, { steer: 0 }];
        v.drive = false;
        return 'rebuild';
      }
      plan = [];                                        // 직접 조작하면 하던 동작을 멈춘다
      if (id === 'tie') { v.tie = x; v.drive = false; target(RIGHT); return 'rebuild'; }   // 똑바로 놓고 막대를 바꾼 다음 꺾는다
      if (id === 'swing') plan = [{ steer: RIGHT }, { steer: TIES[v.tie].min }, { steer: 0 }];
      if (id === 'drive') v.drive = !!x;
      if (id === 'steer') target(Math.max(TIES[v.tie].min, x));
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      const change = tie !== v.tie || swap >= 0;
      if (change && live.steer === 0 && speed === 0) {
        if (swap < 0) { swap = 0; show(); }
        swap += dt;
        if (swap > SWAP_TIME / 2 && tie !== v.tie) { tie = v.tie; pose = e.setExperiment(tie === 'same'); show(); }
        if (swap > SWAP_TIME) { swap = -1; show(); }
        moved = true;
      }
      const now = change ? null : plan[0];
      if (now?.steer !== undefined) {
        target(now.steer);
        if (live.steer === want && speed === 0) next();
      }
      const goal = change ? 0 : want;
      if (live.steer !== goal) {
        live.steer = approach(live.steer, goal, STEER_SPEED, dt);
        pose = e.setSteer(S.rest + live.steer);
        moved = true;
      }

      const bend = curve(pose, tie === 'same');
      let go = v.drive && !change ? ROLL_SPEED : 0;
      if (now?.turn && bend) go = Math.min(ROLL_SPEED, Math.sqrt(2 * ROLL_SPEED * left / Math.abs(bend)) + 4);   // 다 돌 때쯤 부드럽게 멈춘다
      if (speed !== go) speed += Math.sign(go - speed) * Math.min(Math.abs(go - speed), ROLL_SPEED * dt);
      if (speed > 0) {
        const s = speed * dt;
        let turn = s * bend;                            // 이번에 돈 각 (rad, + = 오른쪽)
        if (now?.turn) {
          turn = Math.sign(turn) * Math.min(Math.abs(turn), left);
          left -= Math.abs(turn);
          if (left <= 0) { speed = 0; next(); }
        }
        yaw = (yaw - turn) % (Math.PI * 2);
        if (Math.abs(Math.abs(yaw) - Math.PI * 2) < 1e-6 || Math.abs(yaw) < 1e-6) yaw = 0;
        e.root.rotation.y = yaw;
        dl += s + turn * HALF_TRACK;                    // 오른쪽으로 돌면 왼쪽 바퀴가 더 많이 구른다
        dr += s - turn * HALF_TRACK;
        moved = true;
      }
      if (moved) {
        e.setWheels(dl, dr);
        v.wheels = live.wheels = pose.left;
        v.off = live.off = inOut(pose).off;
      }
      return moved;
    },
    live,
    stats: () => [
      ['조향', side(live.steer)],
      ['바퀴', `${pose.left.toFixed(1)} · ${pose.right.toFixed(1)}° 어긋남 ${live.off.toFixed(1)}°`],
      ['속도', `${(speed / 1000).toFixed(2)} m/s, 방향 ${Math.round(yaw * 180 / Math.PI)}°`],
    ],
    busy: () => plan.length > 0 || swap >= 0 || tie !== v.tie || speed > 0 || v.drive || live.steer !== want,
    exit() {
      Object.assign(v, start);
      Object.assign(live, { steer: 0, wheels: 0, off: 0 });
      plan = [];
      left = yaw = dl = dr = speed = want = 0;
      e.root.rotation.y = 0;
      tie = 'base';
      swap = -1;
      on = false;
      show();
      e.reset();
      pose = e.setSteer(S.rest);
    },
  };
}
