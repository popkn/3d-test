import { buildWalkingHorse, EXPLODE } from '../src/walking-horse/assemble.js';
import { SHEETS } from '../src/walking-horse/assembly.js';
import { AXLE, GAITS, HEAD, NECK, TAIL } from '../src/walking-horse/linkage.js';
import { detailAdapter, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'walking-horse', name: '걸음을 바꾸는 말', mods: 8 };

const RPM = 30;             // 크랭크축이 처음에 도는 빠르기 (1분에 몇 바퀴)
const DRIFT = 0.08;         // 잇는 막대를 뺐을 때 뒤 축 모터가 앞 축보다 더 빠른 비율 (같은 모델이라도 조금 다르다)
const TAIL_SPEED = 110;     // 꼬리 크랭크 빠르기 (°/s)
const TURN_BEAT = 4;        // 고개가 양쪽을 한 번씩 보는 시간 (초)
const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const GAIT_NAMES = { walk: '걷기', trot: '속보', pace: '측대보' };

export async function makeAdapter(ctx) {
  const e = await buildWalkingHorse(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-1, 0.45, -0.95], fit: 1.3, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '앞 축 모터 1', match: /^앞 축 왼 모터 M1/ },
      { port: 'M2', label: '앞 축 모터 2 (M1과 반대로 연결)', match: /^앞 축 오른 모터 M2/ },
      { port: 'M3', label: '뒤 축 모터 1', match: /^뒤 축 왼 모터 M3/ },
      { port: 'M4', label: '뒤 축 모터 2 (M3과 반대로 연결)', match: /^뒤 축 오른 모터 M4/ },
      { port: 'OUT1', label: '고개 서보', match: /^고개 서보 OUT1/ },
      { port: '확장', label: '모터 확장 보드', match: /^모터 확장 보드 \(/ },
      { port: '확장 보드', label: '꼬리 모터', match: /^꼬리 모터 M5/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '왼쪽 배터리케이스 → CPU 전원', match: /^배터리 왼 \(/ },
      { port: '전원', label: '오른쪽 배터리케이스 → CPU 전원', match: /^배터리 오른 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'legs', afterHolder: last('04'), focusPt: new V3(0, AXLE.y, -(AXLE.front + AXLE.rear) / 2),
        name: '★ 다리 시험: 크랭크축 두 개가 함께 돌며 네 다리로 걷는다', short: '04 · ★ 다리 시험',
      },
      {
        id: 'neck', afterHolder: last('05'), focusPt: new V3(0, NECK.axis[1], -NECK.axis[0]),
        name: '★ 목 시험: 앞 축이 돌면 목이 걸음에 맞춰 끄덕인다', short: '05 · ★ 목 시험',
      },
      {
        id: 'head', afterHolder: last('06'), focusPt: new V3(0, NECK.axis[1] + NECK.top + HEAD.servo[1], -NECK.axis[0]),
        name: '★ 고개 시험: 서보가 고개를 양쪽으로 돌린다', short: '06 · ★ 고개 시험',
      },
      {
        id: 'tail', afterHolder: last('07'), focusPt: new V3(0, TAIL.P[1], 160),
        name: '★ 꼬리 시험: 한쪽으로 천천히, 반대쪽으로 빠르게 턴다', short: '07 · ★ 꼬리 시험',
      },
      {
        id: 'all', afterHolder: last('08'), focusPt: new V3(0, AXLE.y, 0),
        name: '★ 걸음 시험: 다리, 목, 고개, 꼬리를 함께 움직인다', short: '08 · ★ 걸음 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      testing = id;
      const turn = (...ids) => (ids.includes(id) || id === 'all' ? phase * 360 : 0);
      e.setCam(turn('legs', 'neck'));
      e.setTail(turn('tail'));
      e.setTurn(HEAD.max * Math.sin((turn('head') * Math.PI) / 180));
    },
  });
  // 첫 구도에 가장 크게 움직인 자세까지 들어오게 하고, 아래쪽 조작 패널에 받침이 가리지 않게 구도를 올린다
  for (let d = 0; d < 360; d += 45) {
    e.setCam(d);
    e.setTail(d);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -300, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = horseFn(e);
  return ad;
}

// 기능 조작: 펼침 = 출발 · 걸음 · 꼬리 · 고개 · 잇는 막대 빼기 · 접힘 = 조절바
function horseFn(e) {
  const start = { gait: 'walk', go: false, tail: false, head: false, untie: false, rpm: RPM, turn: 0, crank: 0, gap: GAITS.walk };
  const v = { ...start };
  const live = { rpm: RPM, turn: 0, crank: 0, gap: GAITS.walk };
  let drift = 0, tail = 0, beat = 0, dirty = true;      // drift: 뒤 축이 앞 축보다 더 돈 각 · beat: 고개 박자 (초)

  const busy = () => v.go || v.tail || v.head;

  return {
    title: '',
    get items() {
      return [
        { type: 'actions', items: [{ id: 'go', label: v.go ? '멈추기' : '출발', hot: true }] },
        { type: 'seg', id: 'gait', label: '걸음 (앞다리와 뒷다리의 각도 차이)', wide: true, options: Object.entries(GAIT_NAMES).map(([k, name]) => [k, `${name} ${GAITS[k]}°`]) },
        { type: 'toggles', items: [{ id: 'tail', label: '꼬리' }, { id: 'head', label: '고개' }] },
        { type: 'toggles', items: [{ id: 'untie', label: '앞뒤를 잇는 막대 빼기' }] },
        { type: 'bar', id: 'rpm', label: '1분에', col: 'ca', min: 10, max: 40, step: 1, fmt: (x) => `${Math.round(x)}바퀴` },
        { type: 'bar', id: 'turn', label: '고개', col: 'cb', min: -HEAD.max, max: HEAD.max, step: 1, fmt: (x) => `${Math.round(x) || 0}°` },
        { type: 'bar', id: 'crank', label: '크랭크', col: 'ca', min: 0, max: 360, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'gap', label: '각도 차이', col: 'cb', min: 0, max: 360, step: 1, fmt: (x) => `${Math.round(x)}°` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'gap') return;                         // 보여 주기만 한다
      dirty = true;
      if (id === 'rpm') {
        live.rpm = x;
        return;
      }
      if (id === 'crank') {                             // 크랭크축을 손으로 돌린다
        const was = v.go;
        v.go = false;
        live.crank = x;
        return was ? 'rebuild' : undefined;
      }
      if (id === 'turn') {
        const was = v.head;
        v.head = false;
        beat = 0;
        live.turn = x;
        return was ? 'rebuild' : undefined;
      }
      if (id === 'go') {
        v.go = !v.go;
      } else if (id === 'gait') {
        v.gait = x;
        drift = 0;                                      // 뒤 축을 다시 맞춰 단다
        e.setGait(x);
      } else if (id === 'untie') {
        v.untie = !!x;
        drift = 0;                                      // 막대를 다시 끼우려면 두 축을 나란히 맞춘다
        e.setTie(!v.untie);
      } else {
        v[id] = !!x;
      }
      return 'rebuild';
    },
    update(dt) {
      if (!busy() && !dirty) return false;
      dirty = false;
      if (v.go) {
        const step = live.rpm * 6 * dt;                 // 1분에 1바퀴 = 1초에 6°
        live.crank = (live.crank + step) % 360;
        if (v.untie) drift = (drift + step * DRIFT) % 360;
      }
      if (v.tail) tail = (tail + TAIL_SPEED * dt) % 360;
      if (v.head) {
        beat += dt;
        live.turn = HEAD.max * Math.sin((beat / TURN_BEAT) * Math.PI * 2);
      }
      e.setCam(live.crank);
      e.setDrift(drift);
      e.setTail(tail);
      e.setTurn(live.turn);
      live.gap = (GAITS[v.gait] + drift) % 360;
      for (const k of Object.keys(live)) v[k] = live[k];
      return true;
    },
    live,
    stats: () => [
      ['걸음', GAIT_NAMES[v.gait]],
      ['빠르기', `1분에 ${Math.round(live.rpm)}바퀴`],
      ['각도 차이', `${Math.round(live.gap)}°`],
    ],
    busy,
    exit() {
      Object.assign(v, start);
      Object.assign(live, { rpm: RPM, turn: 0, crank: 0, gap: GAITS.walk });
      drift = tail = beat = 0;
      dirty = true;
      e.reset();
    },
  };
}
