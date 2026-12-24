import { buildEasyPlaneLauncher, EXPLODE } from '../src/easy-plane-launcher/assemble.js';
import ASSEMBLY, { SHEETS } from '../src/easy-plane-launcher/assembly.js';
import { detailAdapter, ease, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'easy-plane-launcher', name: '종이비행기 발사대', mods: 5 };

const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ALL_RATE = 0.14;      // 마지막 "쏘기" 시험은 차례가 많아 더 천천히

const ARM_SPEED = 130;      // 팔 (°/초)
const T_BAND = 0.5;         // 고무줄 기둥 옮기기 (초)
const T_LOAD = 0.7;         // 비행기 걸기 (초)
const ABOVE = 70;           // 비행기를 걸 때 내려오는 높이 (mm)
const REACH = 150;          // 비행기의 홈이 여기까지 오면 판을 떠난다 (판의 앞 끝, mm)
const AWAY = 2500;          // 이만큼 멀어지면 감춘다 (mm)
const FLY = [700, 1150];    // 약할 때와 셀 때 비행기의 빠르기 (화면 속 mm/초. 잘 보이게 실제보다 느리다)
const POWER = [['0', '약하게'], ['1', '중간'], ['2', '세게']];

const mix = (a, b, k) => a + (b - a) * k;
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));

/** 비행기가 고무줄 바로 위 up (mm)에 있는 자리 */
const over = (e, up) => ({ f: e.hold().f + e.BAND.r, h: e.DECK + up });
/** 놓인 자리 from에서 far (mm) 날아간 자리. 판을 떠나면 앞이 조금씩 숙는다 */
function flying(e, from, far) {
  const f = from + far, out = Math.max(0, f - REACH) / 1000;
  return f > AWAY ? null : { f, h: e.DECK - 60 * out * out, pitch: -7 * out };
}

/** 판과 받침(04)을 아래에서 위로 쌓는 차례. 도면 차례로는 판이 기둥보다 먼저 나와 공중에 떠 보인다 */
function stacked(holders) {
  const parts = ASSEMBLY.filter((a) => a.s === '04');
  const group = (n) => (n.startsWith('고무줄') ? (n.includes('왼') ? 2 : 3) : n.includes('뒤') ? 1 : 0);
  // 밑의 너트는 첫 기둥을 세운 다음, 판을 누르는 볼트는 판을 얹은 다음
  const level = ({ id, c, o }) => { const y = (c || o)[1]; return id === 'nut-m3' && y < 10 ? 30 : id.startsWith('bolt') ? y + 1.6 : y; };
  return parts.map((a, i) => ({ h: holders[i], g: group(a.n), y: level(a) })).sort((a, b) => a.g - b.g || a.y - b.y).map((x) => x.h);
}

export async function makeAdapter(ctx) {
  const e = await buildEasyPlaneLauncher(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  e.order['04'] = stacked(e.order['04']);
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null, apart = 0;
  // 조립 자세로. reset()은 조립 중에 감춘 부품까지 다시 켜므로 여기서는 쓰지 않는다
  const neutral = () => e.setAll({ arm: 180, band: 1, plane: null });
  // 마지막 시험: 당기고, 비행기를 걸고, 쏜다
  function shootOnce(phase) {
    const t = phase * 7, k = (a, b) => clamp((t - a) / (b - a), 0, 1);
    e.setAll({ arm: 180 + (e.WAIT - 180) * k(0, 1) + (540 - e.WAIT) * k(2.4, 5), band: 1, plane: null });
    if (t > 1.2 && t <= 2.4) e.setPlane(t < 2 ? over(e, ABOVE * (1 - ease(k(1.2, 2)))) : 'band');
    if (t > 2.4 && t < 5) e.setPlane(e.get().arm < e.RELEASE ? 'band' : flying(e, -40, (t - 2.42) * 1100));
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
      { port: 'IN1', label: '당김 센서 (접촉)', match: /^당김 센서 IN1/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '배터리케이스 1 → CPU 전원', match: /^배터리 1 \(/ },
      { port: '전원', label: '배터리케이스 2 → CPU 전원', match: /^배터리 2 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'arm', afterHolder: last('03'), focusPt: new V3(0, 90, 0),
        name: '★ 팔 시험: 모터 1과 2가 팔을 한 바퀴 돌린다. 위쪽이 앞에서 뒤로 간다', short: '03 · ★ 팔 시험',
      },
      {
        id: 'band', afterHolder: last('04'), focusPt: new V3(0, 130, -20),
        name: '★ 세기 바꾸기: 고무줄 기둥 두 개를 다른 구멍에 옮겨 꽂는다', short: '04 · ★ 세기 바꾸기',
      },
      {
        id: 'all', afterHolder: last('05'), focusPt: new V3(0, 130, -20),
        name: '★ 쏘기 시험: 앞에 사람이 없는지 보고, 고무줄을 당긴 다음 비행기를 걸고 쏜다', short: '05 · ★ 쏘기 시험',
      },
    ],
    // 고무줄과 비행기는 부품이 아니므로 조립하는 동안과 분해 보기에서는 감춘다 (규칙 10.9.6)
    onPose(T) { e.showProps(apart < 0.001 && T >= ad.N - 1); },
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      if (testing !== id) neutral();
      testing = id;
      if (id === 'arm') e.setArm(180 + 360 * phase);
      if (id === 'band') e.setBand(1 + Math.sin(2 * Math.PI * phase));
      if (id === 'all') shootOnce(phase);
    },
  });
  const { rate, getManual, setExplode } = ad;
  ad.setExplode = (x) => { apart = x; setExplode(x); };
  ad.full.expandByPoint(new V3(0, -110, 0));            // 아래쪽 조작 패널에 바닥이 가리지 않게 구도를 올린다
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

// 기능 조작: 펼침 = 당기기 · 쏘기 · 고무줄 세기, 접힘 = 조절바
// 지금 할 수 있는 버튼만 켠다. 쉴 때 = 당기기와 세기 (당긴 채로는 기둥을 옮기지 않는다), 비행기를 건 다음 = 쏘기
function shootFn(e) {
  const zero = { rate: 1, arm: 0, len: 0 };
  const v = { ...zero, power: '1' };
  const live = { ...zero };
  let arm = 0, band = 1, plane = null;                  // 지금 자세
  let task = null, state = 'rest', on = false;

  // ── 한 동작: 남은 시간을 받아 움직이고, 끝나면 true
  const during = (time, f) => { let t = 0; return (dt) => { t = t + dt > time - 1e-6 ? time : t + dt; f(t / time); return t === time; }; };

  /** 당기기: 접촉 센서가 눌릴 때까지 팔을 돌리고, 비행기를 고무줄에 건다 */
  function pull() {
    const turn = during(e.WAIT / ARM_SPEED, (k) => { arm = e.WAIT * k; });
    const load = during(T_LOAD, (k) => { plane = k < 1 ? over(e, ABOVE * (1 - ease(k))) : 'band'; });
    let pulled = false;
    return (dt) => {
      if (pulled) return load(dt);
      pulled = turn(dt);
      return false;
    };
  }
  /** 쏘기: 팔이 조금 더 돌면 고무줄이 손가락에서 벗어나 비행기가 나간다. 팔은 아래까지 돌아가 쉰다 */
  function shoot() {
    const speed = mix(...FLY, band / 2), from = e.hold().f;
    let far = 0;
    return (dt) => {
      arm = Math.min(360, arm + ARM_SPEED * dt);
      if (arm < e.RELEASE) return false;
      far += speed * dt;
      plane = flying(e, from, far);
      if (plane || arm < 360) return false;
      arm = 0;
      return true;
    };
  }
  const move = () => { const a = band, b = +v.power; return during(T_BAND, (k) => { band = mix(a, b, ease(k)); }); };

  function show() {
    e.setAll({ arm, band, plane });
    const b = e.hold();
    live.arm = v.arm = arm;
    live.len = v.len = b.held ? e.BAND.posts[0] + 10 * band - b.f : 0;
  }
  /** 지금 누를 수 없는 버튼은 흐리게 하고 눌리지 않게 한다 */
  const can = { pull: () => state === 'rest', shoot: () => state === 'ready', power: () => state === 'rest' };
  function lights() {
    for (const s of document.querySelectorAll('[data-epl]')) {
      const b = s.closest('button'), off = !can[s.dataset.epl]();
      if (b && b.disabled !== off) { b.disabled = off; b.style.opacity = off ? 0.4 : ''; }
    }
  }
  const label = (id, text) => `<span data-epl="${id}">${text}</span>`;

  return {
    title: '',
    get items() {
      return [
        { type: 'actions', items: [{ id: 'pull', label: label('pull', '당기기') }, { id: 'shoot', label: label('shoot', '쏘기'), hot: true }] },
        { type: 'seg', id: 'power', label: '고무줄 세기', wide: true, options: POWER.map(([k, t]) => [k, label('power', t)]) },
        { type: 'bar', id: 'rate', label: '빠르기', col: 'ca', min: 0.5, max: 4, step: 0.5, fmt: (x) => `${(Math.round(x * 2) / 2).toFixed(1)}배` },
        { type: 'bar', id: 'arm', label: '도는 팔', col: 'cb', min: 0, max: 360, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'len', label: '당긴 길이', col: 'ca', min: 0, max: 70, step: 0.5, fmt: (x) => `${Math.round(x)} mm` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'rate') { live.rate = x; return; }
      if (!can[id]?.()) return;
      if (id === 'power') { v.power = String(x); task = move(); return 'rebuild'; }
      if (id === 'pull') { band = +v.power; state = 'pull'; task = pull(); }
      if (id === 'shoot') { state = 'shoot'; task = shoot(); }
    },
    update(dt) {
      let rest = Math.min(dt, 0.1) * live.rate, moved = !on;
      on = true;
      while (task && rest > 1e-9) {
        const step = Math.min(1 / 60, rest);
        rest -= step;
        moved = true;
        const done = task(step);
        show();                                         // 비행기를 거는 자리는 방금 당긴 고무줄에서 읽는다
        if (!done) continue;
        task = null;
        if (state === 'pull') state = 'ready';
        if (state === 'shoot') state = 'rest';
      }
      if (moved) show();
      lights();
      return moved;
    },
    live,
    stats: () => [['상태', state], ['세기', band.toFixed(1)]],
    busy: () => !!task,
    exit() {
      Object.assign(v, zero, { power: '1' });
      Object.assign(live, zero);
      arm = 0;
      band = 1;
      plane = task = null;
      state = 'rest';
      on = false;
      e.reset();
    },
  };
}
