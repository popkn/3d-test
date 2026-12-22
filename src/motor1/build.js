import * as THREE from 'three';
import { MECHS as ONE } from './mechs.js';
import { MULTI } from './multi.js';
import { mergeStatic } from '../assembly/merge.js';
import { BARS, DISC, MOTOR_POSTS, PITCH, R, barEnds, camPosts, barLen, benchesOf, lvlY, motorPt, motorsOf, onBench, pinLvl, pinOf, realAngles, solve } from './engine.js';

// 모터 1~6개 메커니즘을 실제 부품 모델로 조립하고, 힘의 종류마다 색을 칠한다. 위치 · 층은 engine.js 검사와 같은 값을 쓴다.
export const FORCE = {
  spin: { dot: '🔴', color: 0xe5392f },    // 돌리는 힘
  push: { dot: '🟡', color: 0xf0b41c },    // 밀고 당기는 힘
  push2: { dot: '🟠', color: 0xf07a1c },   // 두 번째로 이어지는 밀고 당기는 힘
  swing: { dot: '🔵', color: 0x2f7be6 },   // 흔드는 힘
  slide: { dot: '🟣', color: 0x8b4fd6 },   // 마지막에 나오는 움직임
  guide: { dot: '🟢', color: 0x2ba56b },   // 길을 잡는 힘
};

export const MECHS = [...ONE.map((m) => ({ ...m, n: 1, out: [m.out] })), ...MULTI];
export const BY_CODE = Object.fromEntries(MECHS.map((m) => [m.code, m]));
const SINGLE = { id: 'one', name: '돌리기', rate: [1], phase: [0] };
export const playsOf = (m) => m.plays || [SINGLE];
// 고른 박자(play)로 바탕 각이 t일 때 모터마다의 실제 각
export const playAngles = (m, play, t) => realAngles(m, play.rate.map((k, i) => k * t + play.phase[i]));
// 모든 모터가 처음 자리로 돌아올 때까지 바탕 각 (배수가 1/4 단위라 길어야 네 바퀴)
export const period = (play) => [1, 2, 4].find((k) => play.rate.every((x) => Number.isInteger(x * k))) * 360;

export const PART_IDS = [
  'frame-big-main', ...Object.keys(BARS), 'dc-motor-130-rs', 'wheel-guide-30-nylon', 'support-spacer',
  's-hook-35', 's-nut-blue', 'bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'wheel-guide-40-yellow',
];
const FAST = /^(bolt|nut|s-nut|s-hook)/;

export const stepsText = (m) => m.steps.map(([f, t], i) => `${FORCE[f].dot} ${i + 1}. ${t}`).join(' → ');

const Yup = new THREE.Vector3(0, 1, 0);
const mats = {};
const flatMat = (key, color, rough = 0.5) => (mats[key] ??= new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: 0 }));
const forceMat = (f) => flatMat(f, FORCE[f].color);
const overlay = (color) => new THREE.MeshBasicMaterial({ color, toneMapped: false, depthTest: false, transparent: true });

function badge(no, color) {
  const c = document.createElement('canvas');
  c.width = c.height = 96;
  const g = c.getContext('2d');
  g.beginPath(); g.arc(48, 48, 44, 0, 7); g.fillStyle = '#fff'; g.fill();
  g.beginPath(); g.arc(48, 48, 37, 0, 7); g.fillStyle = `#${new THREE.Color(color).getHexString()}`; g.fill();
  g.fillStyle = '#fff'; g.font = '700 52px sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText(no, 48, 51);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, depthTest: false, toneMapped: false }));
  s.scale.setScalar(11);
  s.renderOrder = 20;
  return s;
}

export function buildOne(spec, mods, merge = true) {
  const root = new THREE.Group();
  const holders = [];   // 겹침 검사(tools/check-motor1.mjs)용 부품 목록
  // up: 부품의 위쪽 방향(+1 위 / −1 아래), rot: Y축 둘레 각
  const put = (parent, id, n, [x, y, z], { up = 1, len, rot = 0, own = 'static' } = {}) => {
    const m = mods[id].build();
    m.object3d.traverse((o) => { if (o !== m.object3d && o.userData?.noBounds) o.visible = false; });
    if (len) m.handles.setLength(len);
    const g = new THREE.Group();
    g.add(m.object3d);
    g.position.set(x, y, z);
    if (up < 0) g.rotation.x = Math.PI; else g.rotation.y = rot;
    g.userData = { id, name: n, own, fastener: /^(bolt|nut|s-nut)/.test(id) };
    parent.add(g);
    holders.push(g);
    return g;
  };
  const post = (x, z, own) => {
    put(root, 'bolt-m3x6', '기둥 볼트', [x, 11, z], { up: -1, own });
    put(root, 'support-spacer', '기둥 (서포트 25)', [x, 6.6, z], { len: 25, own });
    put(root, 'support-spacer', '기둥 (서포트 25)', [x, 31.6, z], { len: 25, own });
  };
  const barAt = (parent, part, n, at, dir, y, own) => {
    const h = barLen(part) / 2;
    return put(parent, part, n, [at[0] + dir[0] * h, y, at[1] + dir[1] * h], { rot: -Math.atan2(dir[1], dir[0]), own });
  };

  // 벤치 (여러 장이면 틈을 소3 막대로 잇는다)
  const benches = benchesOf(spec), motors = motorsOf(spec), used = [];
  for (const m of motors) for (const [d, e] of MOTOR_POSTS) used.push(motorPt(spec.ground[m.s], m.dir, d, e));
  for (const s of spec.supports) for (const d of s.posts) used.push([s.at[0] + s.dir[0] * d, s.at[1] + s.dir[1] * d]);
  for (const r of spec.rails || []) for (const x of r.gates) for (const h of r.posts || [0, 15]) used.push([x, r.z - r.side * 7.5 + r.side * h]);
  for (const [bx, bz] of benches) {
    for (const x of [-75, 75]) for (const z of [-55, 55]) {
      put(root, 'support-spacer', '벤치 다리 (서포트 5)', [bx + x, 0, bz + z], { len: 5 });
      put(root, 'nut-m3', '벤치 다리 너트', [bx + x, 6.6, bz + z]);
    }
    put(root, 'frame-big-main', '바닥판 (빅 메인)', [bx, 5, bz]);
    for (const [dx, dz] of [[1, 0], [0, 1]]) {
      if (!benches.some(([x, z]) => x === bx + dx * PITCH[0] && z === bz + dz * PITCH[1])) continue;
      const at = (v, d) => (dx ? [bx + 75 + d, bz + v] : [bx + v, bz + 55 + d]);
      const free = (dx ? [-45, 45, -35, 35, -25, 25, -15, 15, -5, 5] : [-65, 65, -55, 55, -45, 45, -35, 35, -25, 25, -15, 15, -5, 5])
        .filter((v) => [0, 10, 20].every((d) => onBench(spec, at(v, d)) && used.every((u) => Math.hypot(u[0] - at(v, d)[0], u[1] - at(v, d)[1]) > 7.5)));
      for (const v of [free.find((x) => x < 0), free.find((x) => x > 0)]) {
        used.push(at(v, 0), at(v, 10), at(v, 20));   // 네 장이 만나는 곳에서 잇는 막대끼리 겹치지 않게
        barAt(root, 'frame-s3-pcb', '바닥판 잇는 막대 (소3)', at(v, 0), [dx, dz], 6.6, 'join');
        for (const d of [0, 10]) {
          const [x, z] = at(v, d);
          put(root, 'bolt-m3x6', '잇는 볼트', [x, 11 - 1.6, z], { up: -1, own: 'join' });
          put(root, 'nut-m3', '잇는 너트', [x, 8.2, z], { own: 'join' });
        }
      }
    }
  }
  // 모터
  for (const m of motors) {
    const S = spec.ground[m.s];
    for (const [d, e] of MOTOR_POSTS) {
      const [x, z] = motorPt(S, m.dir, d, e);
      put(root, 'bolt-m3x6', '모터 기둥 볼트', [x, 11, z], { up: -1 });
      put(root, 'support-spacer', '모터 기둥 (서포트 25)', [x, 6.6, z], { len: 25 });
      put(root, 'nut-m3', '모터 기둥 너트', [x, 34, z]);
    }
    const [x, z] = motorPt(S, m.dir, 10, 0);
    put(root, 'dc-motor-130-rs', 'DC 모터', [x, 10, z], { rot: -Math.atan2(m.dir[1], m.dir[0]) });
  }
  // 받침
  for (const s of spec.supports) {
    barAt(root, s.part, `받침 ${s.id}`, s.at, s.dir, lvlY(0), s.id);
    for (const d of s.posts) {
      const x = s.at[0] + s.dir[0] * d, z = s.at[1] + s.dir[1] * d;
      post(x, z, s.id);
      put(root, 'nut-m3', '받침 너트', [x, lvlY(1), z], { own: s.id });
    }
  }
  // 레일: 받침 막대 + 양옆 서포트 5 mm(벽) + 덮개
  for (const x of spec.rail?.gates || []) {
    const { z, side } = spec.rail, z0 = z - side * 7.5;
    barAt(root, 'frame-s7-pcb', '레일 받침', [x, z0], [0, side], lvlY(0), 'rail');
    barAt(root, 'frame-s7-pcb', '레일 덮개', [x, z0], [0, side], lvlY(1) + 5, 'rail');
    for (const q of [z0, z0 + side * 15]) {
      post(x, q, 'rail');
      put(root, 'support-spacer', '레일 벽 (서포트 5)', [x, lvlY(1), q], { len: 5, own: 'rail' });
      put(root, 'nut-m3', '레일 너트', [x, lvlY(1) + 6.6, q], { own: 'rail' });
    }
  }
  // 레일 여러 줄 (engine.js spec.rails): 받침 막대의 posts 구멍에 기둥, 0 · 15 구멍에 벽, 벽 위에 덮개
  for (const { z, side, gates, posts = [0, 15] } of spec.rails || []) for (const x of gates) {
    const z0 = z - side * 7.5;
    barAt(root, 'frame-s7-pcb', '레일 받침', [x, z0], [0, side], lvlY(0), 'rail');
    barAt(root, 'frame-s7-pcb', '레일 덮개', [x, z0], [0, side], lvlY(1) + 5, 'rail');
    for (const h of posts) {
      post(x, z0 + side * h, 'rail');
      if (h !== 0 && h !== 15) put(root, 'nut-m3', '레일 기둥 너트', [x, lvlY(1), z0 + side * h], { own: 'rail' });
    }
    for (const h of [0, 15]) {
      const q = z0 + side * h;
      if (!posts.includes(h)) put(root, 'bolt-m3x6', '레일 벽 볼트', [x, lvlY(0) + 6, q], { up: -1, own: 'rail' });
      put(root, 'support-spacer', '레일 벽 (서포트 5)', [x, lvlY(1), q], { len: 5, own: 'rail' });
      put(root, 'nut-m3', '레일 너트', [x, lvlY(1) + 6.6, q], { own: 'rail' });
    }
  }
  const statics = [...root.children];

  // 크랭크: 원판 + 소4 막대 + 가운데 볼트 + M3 볼트 2 + 핀(서포트 5) + 핀 끝 S너트
  const cranks = motors.map((m) => {
    const crank = new THREE.Group(), own = m.id, up = m.tall ? 1.6 : 0;
    crank.position.set(spec.ground[m.s][0], 0, spec.ground[m.s][1]);
    root.add(crank);
    const nPin = spec.bars.filter((b) => pinOf(b).includes(m.c)).length;
    put(crank, 'wheel-guide-30-nylon', '휠가이드 Ø30', [0, DISC - 0.3, 0], { up: -1, own });
    if (m.cam) {
      // 편심 캠: 원판 구멍 2곳에 서포트 5 (아래 너트) → 그 위에 큰 원판 Ø40 (허브는 위로) + 볼트
      put(crank, 'bolt-m26x10', '가운데 볼트', [0, DISC - 10, 0], { own });
      for (const [x, z] of camPosts(m.cam.at)) {
        put(crank, 'support-spacer', '원판 받침 (서포트 5)', [x, DISC + 5, z], { up: -1, len: 5, own });
        put(crank, 'nut-m3', '원판 받침 너트', [x, 47.8, z], { own });
        put(crank, 'bolt-m3x6', '편심 볼트', [x, DISC + 2, z], { own });
      }
      put(crank, 'wheel-guide-40-yellow', '편심 원판 (휠가이드 Ø40)', [m.cam.at[0], DISC + 7.7, m.cam.at[1]], { up: -1, own });
      return crank;
    }
    barAt(crank, 'frame-s4-pcb', '크랭크 막대 (소4)', [-10, 0], [1, 0], DISC, own);
    if (m.tall) barAt(crank, 'frame-s4-pcb', '크랭크 막대 둘째 장 (소4)', [-10, 0], [1, 0], DISC + 1.6, own);
    put(crank, 'bolt-m26x10', '가운데 볼트', [0, DISC + 1.6 + up - 10, 0], { own });
    for (const d of [-10, 10]) {
      put(crank, 'bolt-m3x10', '크랭크 볼트', [d, DISC + 1.6 + up - 10, 0], { own });
      put(crank, 'nut-m3', '크랭크 너트', [d, 47.8, 0], { own });
    }
    if (m.slotPin) {
      // 홈에 넣는 핀: 긴 서포트를 수나사가 아래로 가게 세우고 크랭크 막대 밑에서 너트 (머리 위는 매끈)
      put(crank, 'support-spacer', `크랭크 핀 (서포트 ${m.slotPin})`, [R, DISC + 1.6 + up + m.slotPin, 0], { up: -1, len: m.slotPin, own });
      put(crank, 'nut-m3', '핀 아래 너트', [R, DISC - 2.4, 0], { own });
      return crank;
    }
    put(crank, m.tall ? 'bolt-m3x10' : 'bolt-m3x6', '핀 볼트', [R, DISC + (m.tall ? 10 : 6), 0], { up: -1, own });
    put(crank, 'support-spacer', '크랭크 핀 (서포트 5)', [R, DISC + 1.6 + up, 0], { len: 5, own });
    put(crank, 's-nut-blue', '핀 끝 S너트', [R, lvlY(pinLvl(m) + nPin) + 6, 0], { up: -1, own });
    return crank;
  });

  const bars = spec.bars.map((b) => ({ b, g: put(root, b.part, b.name || b.id, [0, 0, 0], { own: b.id }) }));
  const hooks = spec.hooks.map((h) => ({ h, g: put(root, 's-hook-35', `후크 ${h.p}`, [0, 0, 0], { own: h.join.join('+') }) }));
  // 볼트 + 너트로 조인 곳 (engine.js spec.bolts): 머리는 위 막대 위, 너트는 아래 막대 밑
  const bolts = (spec.bolts || []).map((b) => {
    const [up, low] = b.join.map((id) => spec.bars.find((x) => x.id === id).lvl), own = b.join.join('+');
    return { b, head: put(root, 'bolt-m3x6', `볼트 ${b.p}`, [0, 0, 0], { own }), nut: put(root, 'nut-m3', `너트 ${b.p}`, [0, 0, 0], { own }), y: [lvlY(up) + 1.6 - 6, lvlY(low) - 2.4] };
  });

  // ── 색 · 번호 · 화살표 ──
  const swaps = [];
  const paint = (o, mat) => o.traverse((m) => { if (m.isMesh) swaps.push([m, m.material, Array.isArray(m.material) ? m.material.map(() => mat) : mat]); });
  for (const s of statics) {
    const id = s.userData.id;
    if (id !== 'dc-motor-130-rs') paint(s, id === 'frame-big-main' ? flatMat('ghost', 0xd3d0c9, 0.9) : flatMat('post', 0xa9a69f, 0.8));
  }
  cranks.forEach((k) => k.children.forEach((c) => { if (!FAST.test(c.userData.id)) paint(c, forceMat('spin')); }));
  bars.forEach(({ b, g }) => paint(g, spec.roles[b.id] ? forceMat(spec.roles[b.id]) : flatMat('post', 0xa9a69f, 0.8)));   // 역할이 없는 막대 = 고정 판

  const TOP = lvlY(4) + 6;
  const marks = new THREE.Group();
  marks.userData.noBounds = true;
  root.add(marks);
  const outColor = FORCE[spec.steps.at(-1)[0]].color;
  // 끝점이 여럿이면 저마다 프레임 색, 두 프레임이 만나는 점이면 마지막 움직임 색
  const colorOf = (p) => { const f = spec.roles[spec.bars.find((b) => b.a === p || b.b === p)?.id]; return f && spec.out.length > 1 && !spec.hooks.some((h) => h.p === p) ? FORCE[f].color : outColor; };
  const numbers = spec.steps.map(([f], i) => {
    const s = badge(String(i + 1), FORCE[f].color);
    s.userData.out = i > 0 && !Object.values(spec.roles).includes(f);   // 프레임이 아니라 끝점에 붙는 번호
    marks.add(s);
    return { s, bar: bars.filter(({ b }) => spec.roles[b.id] === f).sort((p, q) => barLen(q.b.part) - barLen(p.b.part))[0]?.b };
  });
  const cone = (c) => new THREE.Mesh(new THREE.ConeGeometry(4, 8, 16).translate(0, 4, 0), overlay(c));
  const RR = 27, ARC = 1.3;
  const spins = motors.map((m, i) => {
    const spin = new THREE.Group(), tip = cone(FORCE.spin.color), [x, z] = spec.ground[m.s];
    tip.position.set(RR * Math.cos(ARC), RR * Math.sin(ARC), 0);
    tip.rotation.z = ARC;
    spin.add(new THREE.Mesh(new THREE.TorusGeometry(RR, 1.3, 8, 40, ARC), overlay(FORCE.spin.color)), tip);
    spin.position.set(x, TOP, z);
    spin.rotation.x = Math.PI / 2;
    marks.add(spin);
    if (i) { const s = badge('1', FORCE.spin.color); s.position.set(x, TOP, z); marks.add(s); }   // 모터마다 1번
    return spin;
  });
  const outs = spec.out.map((p) => {
    const c = colorOf(p), arrow = new THREE.Group(), head = cone(c);
    const shaft = new THREE.Mesh(new THREE.CylinderGeometry(1.3, 1.3, 1, 12).translate(0, 0.5, 0), overlay(c));
    arrow.add(shaft, head);
    marks.add(arrow);
    return { p, c, arrow, shaft, head, line: null };
  });
  const order = () => marks.traverse((o) => { if (o.isMesh) o.renderOrder = 15; });

  // 박자를 고르면 끝점이 지나가는 길을 새로 그린다
  let play, vmax = 1;
  const ptsAt = (t) => solve(spec, playAngles(spec, play, t));
  const speeds = (t) => { const a = ptsAt(t - 1), b = ptsAt(t + 1); return outs.map(({ p }) => [(b[p][0] - a[p][0]) / 2, (b[p][1] - a[p][1]) / 2]); };
  function setPlay(id) {
    play = playsOf(spec).find((x) => x.id === id) || playsOf(spec)[0];
    const T = period(play), path = [];
    for (let t = 0; t < T; t += 3) path.push(ptsAt(t));
    vmax = 1e-6;
    for (let t = 0; t < T; t += 6) for (const v of speeds(t)) vmax = Math.max(vmax, Math.hypot(...v));
    for (const o of outs) {
      if (o.line) { marks.remove(o.line); o.line.geometry.dispose(); o.line = null; }
      const line = path.map((q) => new THREE.Vector3(q[o.p][0], TOP - 3, q[o.p][1]));
      if (new THREE.Box3().setFromPoints(line).getSize(new THREE.Vector3()).length() < 1) continue;   // 멈춘 끝점
      o.line = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(line, true), line.length * 2, 0.5, 5, true), overlay(o.c));
      marks.add(o.line);
    }
    order();
  }

  function setAngle(t, dir = 1) {
    const degs = playAngles(spec, play, t), pts = solve(spec, degs);
    cranks.forEach((c, i) => { c.rotation.y = -degs[i] * Math.PI / 180; });
    for (const { b, g } of bars) {
      const [p, q] = barEnds(b, pts);
      g.position.set((p[0] + q[0]) / 2, lvlY(b.lvl), (p[1] + q[1]) / 2);
      g.rotation.y = -Math.atan2(q[1] - p[1], q[0] - p[0]);
    }
    for (const { h, g } of hooks) g.position.set(pts[h.p][0], lvlY(h.lvl) + 1.6, pts[h.p][1]);
    for (const { b, head, nut, y } of bolts) { head.position.set(pts[b.p][0], y[0], pts[b.p][1]); nut.position.set(pts[b.p][0], y[1], pts[b.p][1]); }
    const S0 = spec.ground[motors[0].s];
    for (const { s, bar } of numbers) {
      let p = bar ? null : S0;
      if (bar) {
        const [a, b] = [pts[bar.a], pts[bar.b]];
        const near = (q) => motors.some((m) => Math.hypot(q[0] - spec.ground[m.s][0], q[1] - spec.ground[m.s][1]) < 16);
        for (const k of [0.5, 0.8, 0.65, 0.35, 0.95]) { p = [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k]; if (!near(p)) break; }
      } else if (s.userData.out) p = pts[spec.out[0]];
      s.position.set(p[0], TOP, p[1]);
    }
    motors.forEach((m, i) => { const k = play.rate[i] * dir * (m.flip ? -1 : 1); spins[i].visible = k !== 0; spins[i].scale.y = Math.sign(k) || 1; });
    speeds(t).forEach((v, i) => {
      const o = outs[i], k = Math.hypot(...v) / vmax;
      o.arrow.visible = k > 0.05;
      if (!o.arrow.visible) return;
      const L = 4 + 22 * k;
      o.arrow.position.set(pts[o.p][0], TOP, pts[o.p][1]);
      o.arrow.quaternion.setFromUnitVectors(Yup, new THREE.Vector3(v[0] * dir, 0, v[1] * dir).normalize());
      o.shaft.scale.y = L;
      o.head.position.y = L;
    });
  }
  // 고정 부품은 재질마다 한 덩어리로 합친다 (색을 켠 것 · 끈 것 한 벌씩, 처음 쓸 때 만든다)
  const still = {}, plain = statics.filter((s) => { let ok = true; s.traverse((m) => { if (Array.isArray(m.material)) ok = false; }); return ok; });
  const stillOf = (on) => {
    if (still[on]) return still[on];
    const g = new THREE.Group();
    root.add(g);
    plain.forEach((s) => g.add(s));
    still[on] = mergeStatic(g);
    root.remove(g);
    root.add(still[on]);
    return still[on];
  };
  function setColor(on) {
    marks.visible = on;
    for (const [m, a, b] of swaps) m.material = on ? b : a;
    if (!merge) return;
    stillOf(on);
    for (const k of [true, false]) if (still[k]) still[k].visible = k === on;
  }

  // 카메라: 움직이는 부분이 세로 화면 폭에 차고, 아래 조작판에 가리지 않게 위쪽에 놓는다
  function frame() {
    const box = new THREE.Box3();
    for (const pl of playsOf(spec)) for (let d = 0; d < period(pl); d += 10) {
      const pts = solve(spec, playAngles(spec, pl, d));
      for (const m of motors) box.expandByPoint(new THREE.Vector3(pts[m.c][0], 60, pts[m.c][1]));
      for (const b of spec.bars) for (const e of barEnds(b, pts)) box.expandByPoint(new THREE.Vector3(e[0], 60, e[1]));
    }
    box.expandByScalar(12);
    const dir = new THREE.Vector3(0.05, 1.5, 0.6).normalize(), t = Math.tan(17.5 * Math.PI / 180);
    const size = box.getSize(new THREE.Vector3()), right = Yup.clone().cross(dir).normalize(), up = dir.clone().cross(right);
    const ext = (a) => Math.abs(a.x) * size.x + Math.abs(a.y) * size.y + Math.abs(a.z) * size.z;
    const asp = Math.min(1.8, innerWidth / Math.max(1, innerHeight));
    const dist = Math.max(ext(right) / 2 / (t * asp), ext(up) / 2 / (t * 0.42)) + ext(dir) / 2;
    box.translate(up.multiplyScalar(-dist * t * 0.33));
    return { box, opts: { dir: dir.toArray(), fit: dist * Math.sin(17.5 * Math.PI / 180) / (size.length() / 2), minDist: 20 } };
  }
  setPlay();
  setAngle(0);
  return { root, holders, statics, setAngle, setPlay, setColor, frame, setDegs: (degs) => { play = { rate: degs.map(() => 0), phase: degs }; setAngle(0); } };
}

// list: 보여 줄 메커니즘 목록 (기본은 손 모터 메커니즘, 다른 화면은 그 화면의 목록을 넘긴다)
export async function buildMotor1(loadPart, onProgress, list = MECHS) {
  const byCode = list === MECHS ? BY_CODE : Object.fromEntries(list.map((m) => [m.code, m]));
  const mods = {};
  for (let i = 0; i < PART_IDS.length; i++) { mods[PART_IDS[i]] = await loadPart(PART_IDS[i]); onProgress?.((i + 1) / PART_IDS.length); }
  const root = new THREE.Group(), rigs = {};
  let code = null, colored = true;
  const rig = (c) => {
    if (!rigs[c]) { rigs[c] = buildOne(byCode[c], mods); root.add(rigs[c].root); }
    return rigs[c];
  };
  function select(c) {
    code = c;
    rig(c).setColor(colored);
    for (const [k, r] of Object.entries(rigs)) r.root.visible = k === c;
    return byCode[c];
  }
  select(list[0].code);
  return {
    root, rig, select, count: list.length,
    setPlay: (id) => rigs[code].setPlay(id),
    setAngle: (deg, dir) => rigs[code].setAngle(deg, dir),
    setColor: (on) => { colored = on; rigs[code].setColor(on); },
    frame: () => rigs[code].frame(),
  };
}

// tools/check-overlap.mjs motor-<코드> 용: 한 종류만 만든다
export const buildCheck = (loadPart, code) => buildCheckSpec(loadPart, BY_CODE[code]);
export async function buildCheckSpec(loadPart, spec) {
  const mods = {};
  for (const id of PART_IDS) mods[id] = await loadPart(id);
  const r = buildOne(spec, mods, false);
  // 모터 각의 짝을 고르게 흩어 n개 (모터가 여러 개면 모든 짝이 너무 많다)
  const count = motorsOf(spec).length;
  const samples = (n) => Array.from({ length: n }, (_, k) => {
    const v = [0.7548777, 0.5698403, 0.4301597, 0.3247180, 0.8191725, 0.6710436].slice(0, count).map((q) => ((k * q) % 1) * 360);
    return spec.sync ? v.map(() => v[0]) : v;
  });
  return { root: r.root, order: { all: r.holders }, setAngle: r.setAngle, setDegs: r.setDegs, samples, reset: () => r.setAngle(0) };
}
