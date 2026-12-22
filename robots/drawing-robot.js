import { buildDrawingRobot, EXPLODE } from '../src/drawing-robot/assemble.js';
import { SHEETS, TRACK } from '../src/drawing-robot/assembly.js';
import { servoAlong, squarePoints } from '../src/drawing-robot/linkage.js';
import { detailAdapter, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'drawing-robot', name: '그림 그리는 로봇', mods: 6 };

const D = TRACK.draw;
const [X0, X1, D0, D1] = D.box;                         // 펜이 갈 수 있는 네모 (mm)
const PEN_SPEED = 50;       // 펜을 옮기는 빠르기 (mm/s)
const SIDE_TIME = 2;        // 네모 한 변을 그리는 시간 (초)
const TEST_RATE = 0.12;     // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ROUND = { r: 25, n: 48, time: 7 };                // 동그라미: 반지름 (mm) · 이은 점의 수 · 그리는 시간 (초)

function circlePoints() {
  const [cx, cd] = [(X0 + X1) / 2, (D0 + D1) / 2];
  return Array.from({ length: ROUND.n + 1 }, (_, i) => {
    const a = (i / ROUND.n) * Math.PI * 2;
    return [cx + ROUND.r * Math.cos(a), cd + ROUND.r * Math.sin(a)];
  });
}
// 그릴 그림: 네모 한 변을 나눈 칸 수 (실험) 또는 동그라미. 점과 점 사이는 두 서보가 고르게 돈다
const square = (n, more) => ({
  label: `${n}칸`, points: squarePoints(n, D), time: SIDE_TIME * 4,
  note: `${n === 1 ? '꼭짓점 4개만 이으면' : `한 변을 ${n}칸으로 나누면`} 선이 최대 ${D.bend[n]} mm 휘어요(계산값). ${more}`,
});
const PICTURES = {
  1: square(1, '두 서보를 고르게 돌려도 펜은 곧게 가지 않아요. 칸을 늘리면 어떻게 될까요?'),
  2: square(2, '중간 점 하나만 더 맞춰도 훨씬 곧아져요.'),
  4: square(4, '촘촘히 나눌수록 두 서보의 짝이 잘 맞아요.'),
  8: square(8, '실제 로봇은 관절이 조금 헐거워서 4칸과 비슷해 보일 수 있어요.'),
  round: { label: '동그라미', points: circlePoints(), time: ROUND.time, note: `점 ${ROUND.n}개를 이어 반지름 ${ROUND.r} mm 동그라미를 그려요. 펜을 들 수 없어서 한 번에 이어 그려요.` },
};

export async function makeAdapter(ctx) {
  const e = await buildDrawingRobot(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.45, 0.75, -1], fit: 1.45, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'OUT1', label: '왼 어깨 서보', match: /^왼 어깨 서보 OUT1/ },
      { port: 'OUT2', label: '오른 어깨 서보', match: /^오른 어깨 서보 OUT2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '왼쪽 배터리케이스 → CPU 전원', match: /^배터리 왼 \(/ },
      { port: '전원', label: '오른쪽 배터리케이스 → CPU 전원', match: /^배터리 오른 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'arms', afterHolder: last('02'), focusPt: new V3(0, 40, D.servo[1] - D.rest[1]),
        name: '★ 두 팔 시험: 서보 두 개가 짝을 맞춰 펜 집게를 네모로 움직인다', short: '02 · ★ 두 팔 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) e.setPen(...D.rest);
      testing = id;
      if (id) e.setArms(...servoAlong(PICTURES[8].points, phase, D));
    },
  });
  // 첫 구도에 팔을 뻗은 자세까지 들어오게 하고, 아래쪽 조작 패널에 팔이 가리지 않게 구도를 올린다
  for (const p of [[X0, D0], [X1, D0], [X0, D1], [X1, D1]]) {
    e.setPen(...p);
    ad.full.union(partBounds(e.root));
  }
  ad.full.expandByPoint(new V3(0, -200, 0));
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = drawFn(e);
  return ad;
}

// 기능 조작: 펼침 = 칸 수 실험 · 그림 칸 · 그리기 · 접힘 = 조절바
// 펜, 종이, 그린 선은 3D에 만들지 않는다 (규칙 10.9). 조작 패널의 작은 그림 칸에만 보여 준다.
// 그림 칸은 앞에서 로봇을 볼 때의 방향이다: 로봇의 오른쪽(+x)이 그림의 왼쪽, 로봇에서 먼 쪽이 그림의 아래
const PAD = 5;                                          // 그림 칸의 여백 (mm)
const PEN_ID = 'drawing-robot-pen', LINE_ID = 'drawing-robot-line';
const onPaper = ([x, d]) => [(X1 - x + PAD).toFixed(1), (d - D0 + PAD).toFixed(1)];

function drawFn(e) {
  const start = { pic: '1', x: D.rest[0], d: D.rest[1], left: 0, right: 0 };
  const v = { ...start };
  const live = { x: start.x, d: start.d, left: 0, right: 0 };
  let on = false, job = null;                           // job: { points, time, k } 그리는 중. k < 0 = 시작점으로 가는 중
  let line = [], drawn = '';                            // 그린 선 (그림 칸 좌표)
  let goal = null;                                      // 조절바로 옮길 펜 자리

  function read(p) {
    v.x = live.x = p.x; v.d = live.d = p.d;
    v.left = live.left = p.left; v.right = live.right = p.right;
  }
  read(e.setPen(...D.rest));
  // 선에 점을 더한다 (0.4 mm보다 가까우면 건너뜀)
  function mark(p) {
    const q = onPaper(p), z = line[line.length - 1];
    if (z && Math.hypot(q[0] - z[0], q[1] - z[1]) < 0.4) return;
    if (line.length > 4000) line = [];
    line.push(q);
    drawn += `${line.length === 1 ? 'M' : 'L'}${q.join(' ')}`;
    if (line.length === 1) drawn = `M${q.join(' ')}`;
  }
  function clear() { line = []; drawn = ''; mark([live.x, live.d]); }
  clear();
  function paint() {
    if (typeof document === 'undefined') return;
    const [cx, cy] = onPaper([live.x, live.d]);
    const pen = document.getElementById(PEN_ID);
    pen?.setAttribute('cx', cx);
    pen?.setAttribute('cy', cy);
    document.getElementById(LINE_ID)?.setAttribute('d', drawn);
  }
  function paper() {
    const w = X1 - X0 + PAD * 2, h = D1 - D0 + PAD * 2, [cx, cy] = onPaper([live.x, live.d]);
    const guide = v.pic === 'round'
      ? `<circle cx="${w / 2}" cy="${h / 2}" r="${ROUND.r}"/>`
      : `<rect x="${PAD}" y="${PAD}" width="${X1 - X0}" height="${D1 - D0}"/>`;
    // 앱의 단추 높이는 44px로 고정이라, 그림 칸이 있는 동안만 이 단추를 높인다
    return `<style>[data-act="paper"]{height:124px!important}</style><svg viewBox="0 0 ${w} ${h}" width="112" height="112" role="img" aria-label="그린 그림. 누르면 지워요" style="display:block;margin:auto;fill:none">`
      + `<g stroke="currentColor" stroke-opacity=".3" stroke-width=".5" stroke-dasharray="1.6 1.6">${guide}</g>`
      + `<path id="${LINE_ID}" d="${drawn}" stroke="#e5482d" stroke-width="1.1" stroke-linejoin="round" stroke-linecap="round"/>`
      + `<circle id="${PEN_ID}" cx="${cx}" cy="${cy}" r="1.8" fill="currentColor"/></svg>`;
  }

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'pic', label: '네모 한 변을 몇 칸으로 나눌까?', wide: true, options: Object.entries(PICTURES).map(([id, x]) => [id, x.label]) },
        { type: 'actions', items: [{ id: 'paper', label: paper() }, { id: 'draw', label: '그리기', hot: true }] },
        { type: 'note', text: PICTURES[v.pic].note },
        { type: 'bar', id: 'x', label: '펜 좌우', col: 'ca', min: X0, max: X1, step: 1, fmt: (x) => `${Math.round(x)} mm` },
        { type: 'bar', id: 'd', label: '펜 앞뒤', col: 'cb', min: D0, max: D1, step: 1, fmt: (x) => `${Math.round(x)} mm` },
        { type: 'bar', id: 'left', label: '왼 서보', col: 'ca', min: D.left[0], max: D.left[1], step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'right', label: '오른 서보', col: 'cb', min: D.right[0], max: D.right[1], step: 1, fmt: (x) => `${Math.round(x)}°` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'left' || id === 'right') return;      // 서보 각도는 보여 주기만 한다
      if (id === 'paper') { clear(); paint(); return; }
      if (id === 'x' || id === 'd') {                   // 펜을 직접 옮기면 그 길도 선으로 남는다
        job = null;
        goal ||= [live.x, live.d];
        goal[id === 'x' ? 0 : 1] = x;
        return;
      }
      if (id === 'pic') v.pic = x;
      goal = null;
      job = { ...PICTURES[v.pic], k: -1 };              // 시작점으로 간 다음 새 종이에 그린다
      line = []; drawn = '';
      return 'rebuild';
    },
    update(dt) {
      let moved = false;
      if (!on) { on = true; moved = true; }
      // 펜을 곧게 옮기기 (조절바 · 시작점으로 가기)
      const to = job ? (job.k < 0 ? job.points[0] : null) : goal;
      if (to) {
        const dx = to[0] - live.x, dd = to[1] - live.d, far = Math.hypot(dx, dd), s = Math.min(far, PEN_SPEED * dt);
        read(far > s ? e.setPen(live.x + dx * s / far, live.d + dd * s / far) : e.setPen(...to));
        if (far <= s) { if (job) job.k = 0; else goal = null; }
        if (!job || job.k === 0) mark([live.x, live.d]);
        moved = true;
      } else if (job) {
        job.k = Math.min(1, job.k + dt / job.time);
        read(e.setArms(...servoAlong(job.points, job.k, D)));
        mark([live.x, live.d]);
        if (job.k === 1) job = null;
        moved = true;
      }
      if (moved) paint();
      return moved;
    },
    live,
    stats: () => [
      ['펜', `${live.x.toFixed(1)}, ${live.d.toFixed(1)} mm`],
      ['두 서보', `${Math.round(live.left)}° · ${Math.round(live.right)}°`],
      ['선', `${line.length}점`],
    ],
    busy: () => !!job || !!goal,
    exit() {
      job = goal = null;
      on = false;
      v.pic = start.pic;
      e.reset();
      read(e.setPen(...D.rest));
      clear();
    },
  };
}
