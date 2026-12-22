import { buildPlayingCat, EXPLODE } from '../src/playing-cat/assemble.js';
import { SHEETS, TRACK } from '../src/playing-cat/assembly.js';
import { CAM, EAR, FOOT, PAW, TAIL, play } from '../src/playing-cat/linkage.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'playing-cat', name: '연주하는 고양이', mods: 10 };

const SPEED = { cam: 150, tail: 125, foot: 165 };     // 모터마다 다른 빠르기 (°/s). 캠축은 1분에 60바퀴보다 느려야 앞발이 제 무게로 다 내려온다
const EAR_BEAT = 1.8;       // 귀가 한 번 갔다 오는 시간 (초)
const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const { need: NEED, sensor: MM, paw: PAW_G } = TRACK.key;     // 센서 자리마다 건반을 누르는 데 드는 힘 (g) · 축에서 센서까지 (mm) · 앞발의 힘 (g)
const SENSORS = ['0', '10', '20'];                    // 센서를 처음 자리에서 옮기는 거리 (mm)
const earAt = (t) => EAR.max * Math.sin((t / EAR_BEAT) * Math.PI * 2);

export async function makeAdapter(ctx) {
  const e = await buildPlayingCat(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();      // '10'이 맨 앞으로 오지 않게 번호 순서로
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.7, 0.45, -1], fit: 1.3, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '캠축 모터 1', match: /^캠 왼 모터 M1/ },
      { port: 'M2', label: '캠축 모터 2 (M1과 반대로 연결)', match: /^캠 오른 모터 M2/ },
      { port: 'M3', label: '꼬리 모터', match: /^꼬리 모터 M3/ },
      { port: 'M4', label: '뒷발 모터', match: /^뒷발 모터 M4/ },
      { port: 'OUT1', label: '귀 서보', match: /^귀 서보 OUT1/ },
      { port: 'OUT2', label: '부저', match: /^부저 \(/ },
      { port: 'IN1', label: '접촉 센서 (왼쪽 건반)', match: /^건반 왼 접촉 센서/ },
      { port: 'IN2', label: '접촉 센서 (오른쪽 건반)', match: /^건반 오른 접촉 센서/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '가운데 배터리케이스 → CPU 전원', match: /^가운데 배터리 \(/ },
      { port: '전원', label: '앞 배터리케이스 → CPU 전원', match: /^앞 배터리 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'ear', afterHolder: last('06'), focusPt: new V3(0, EAR.servo[1], 0),
        name: '★ 귀 시험: 서보 하나가 두 귀를 서로 반대로 돌린다', short: '06 · ★ 귀 시험',
      },
      {
        id: 'cam', afterHolder: last('07'), focusPt: new V3(0, (CAM.axis[1] + PAW.S[1]) / 2, -PAW.S[0]),
        name: '★ 앞발과 고개 시험: 캠축이 한 바퀴 돌면 두 앞발이 번갈아 건반을 친다', short: '07 · ★ 앞발과 고개 시험',
      },
      {
        id: 'foot', afterHolder: last('08'), focusPt: new V3(100, FOOT.S[1], 0),
        name: '★ 뒷발 시험: 앞으로 빠르게 차고 천천히 돌아온다', short: '08 · ★ 뒷발 시험',
      },
      {
        id: 'tail', afterHolder: last('09'), focusPt: new V3(0, TAIL.F[1], 90),
        name: '★ 꼬리 시험: 잠깐 쉬었다가 북을 친다', short: '09 · ★ 꼬리 시험',
      },
      {
        id: 'all', afterHolder: last('10'), focusPt: new V3(0, PAW.S[1], 0),
        name: '★ 연주 시험: 앞발, 고개, 꼬리, 뒷발, 귀를 함께 움직인다', short: '10 · ★ 연주 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      testing = id;
      const turn = (k) => (id === k || id === 'all' ? phase * 360 : 0);
      e.setCam(turn('cam'));
      e.setTail(turn('tail'));
      e.setFoot(turn('foot'));
      e.setEars(EAR.max * Math.sin((turn('ear') * Math.PI) / 180));
    },
  });
  // 첫 구도에 가장 크게 움직인 자세까지 들어오게 하고, 아래쪽 조작 패널에 받침이 가리지 않게 구도를 올린다
  for (let d = 0; d < 360; d += 45) {
    e.setCam(d);
    e.setTail(d);
    e.setFoot(d);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -300, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = catFn(e);
  return ad;
}

// 기능 조작: 펼침 = 연주 · 움직임마다 켜고 끄기 · 실험 두 가지 · 접힘 = 조절바
function catFn(e) {
  const MOVES = { cam: '앞발', tail: '꼬리', foot: '뒷발', ear: '귀' };
  const start = { cam: false, tail: false, foot: false, ear: false, sensor: '0', same: 'no', turn: 0, tilt: 0, force: NEED[0], keys: 0 };
  const v = { ...start };
  const live = { turn: 0, tilt: 0, force: NEED[0], keys: 0 };
  const now = { cam: 0, tail: 0, foot: 0 };            // 모터가 돈 각 (°)
  const down = { L: false, R: false };                 // 지금 눌린 건반
  const buzzer = e.order['10'].filter((h) => h.userData.id === 'buzzer-board-s');
  let beat = 0, dirty = true;                          // beat: 귀 박자 (초)

  const playing = () => Object.keys(MOVES).some((k) => v[k]);
  const glow = () => {                                 // 눌린 건반과 소리 나는 부저를 밝힌다
    for (const k of ['L', 'R']) setHighlight(e.pivots[`key${k}`], down[k]);
    for (const h of buzzer) setHighlight(h, down.L || down.R);
  };
  function press() {
    const [L, R] = [0, 2].map((i) => play(i, now.cam, v.same === 'yes', Number(v.sensor)).pressed);
    if (L === down.L && R === down.R) return;
    Object.assign(down, { L, R });
    glow();
  }

  return {
    title: '',
    get items() {
      return [
        { type: 'actions', items: [{ id: 'play', label: playing() ? '멈추기' : '연주', hot: true }] },
        { type: 'toggles', items: Object.entries(MOVES).map(([id, label]) => ({ id, label })) },
        { type: 'seg', id: 'sensor', label: `센서 자리: 필요한 힘 ${live.force} g · 앞발 힘 ${PAW_G} g`, wide: true, options: SENSORS.map((s, i) => [s, `${MM[i]} mm`]) },
        { type: 'seg', id: 'same', label: '앞발 원판 각도', wide: true, options: [['no', '반대로'], ['yes', '똑같이']] },
        { type: 'bar', id: 'turn', label: '캠축', col: 'ca', min: 0, max: 360, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'tilt', label: '귀', col: 'cb', min: -EAR.max, max: EAR.max, step: 1, fmt: (x) => `${Math.round(x) || 0}°` },
        { type: 'bar', id: 'keys', label: '눌린 건반', col: 'ca', min: 0, max: 2, step: 1, fmt: (x) => `${x}개` },
        { type: 'bar', id: 'force', label: '필요한 힘', col: 'cb', min: 0, max: 70, step: 1, fmt: (x) => `${x} g` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'keys' || id === 'force') return;      // 보여 주기만 한다
      dirty = true;
      if (id === 'turn') {                              // 캠축을 손으로 돌린다
        const was = v.cam;
        v.cam = false;
        now.cam = x;
        return was ? 'rebuild' : undefined;
      }
      if (id === 'tilt') {
        const was = v.ear;
        v.ear = false;
        beat = 0;
        live.tilt = x;
        return was ? 'rebuild' : undefined;
      }
      if (id === 'play') {
        const go = !playing();
        for (const k of Object.keys(MOVES)) v[k] = go;
      } else if (id === 'sensor') {
        v.sensor = String(x);
        live.force = NEED[SENSORS.indexOf(v.sensor)];
        e.setSensor(Number(x));
      } else if (id === 'same') {
        v.same = x;
        e.setSame(x === 'yes');
      } else {
        v[id] = !!x;
      }
      return 'rebuild';
    },
    update(dt) {
      if (!playing() && !dirty) return false;
      dirty = false;
      for (const k of Object.keys(now)) if (v[k]) now[k] = (now[k] + SPEED[k] * dt) % 360;
      if (v.ear) {
        beat += dt;
        live.tilt = earAt(beat);
      }
      e.setCam(now.cam);
      e.setTail(now.tail);
      e.setFoot(now.foot);
      e.setEars(live.tilt);
      press();
      live.turn = now.cam;
      live.keys = down.L + down.R;
      for (const k of Object.keys(live)) v[k] = live[k];
      return true;
    },
    live,
    stats: () => [
      ['캠축', `${Math.round(live.turn)}°`],
      ['눌린 건반', `${live.keys}개`],
      ['필요한 힘', `${live.force} g (앞발 ${PAW_G} g)`],
    ],
    busy: playing,
    exit() {
      Object.assign(v, start);
      Object.assign(live, { turn: 0, tilt: 0, force: NEED[0], keys: 0 });
      Object.assign(now, { cam: 0, tail: 0, foot: 0 });
      Object.assign(down, { L: false, R: false });
      beat = 0;
      dirty = true;
      glow();
      e.reset();
    },
  };
}
