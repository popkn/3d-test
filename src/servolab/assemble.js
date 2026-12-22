import * as THREE from 'three';
import { MECHS } from './mechs.js';
import { compile, solveAll, solveAt, startPose, walk, playPath, poseAt, toWorld, layerY, armBolts, T, SHEETS } from './plane.js';
import { ROLE as BASE } from '../mechlab/principle.js';

// 서보 메커니즘 (1개: mechs.js · 2개: mechs2.js): 목록의 판 · 관절 목록을 실제 부품 모델로 세우고, plane.js가 푼 위치로 움직인다.
export const SERVOLAB_PART_IDS = [
  'frame-big-main', ...Object.values(SHEETS).map((s) => s.id),
  'support-spacer', 'servo-digital', 'wheel-guide-30-servo', 's-hook-35',
  'bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3',
];
export const STAND_PART_IDS = [...SERVOLAB_PART_IDS, 'l-frame-6x6'];   // 세운 틀(m.stand)이 있는 목록에 쓴다
// 힘의 역할 색: 기본 4가지 + 힘을 나누는 막대(보라) · 둘째 서보(보라) · 두 힘이 만나는 막대(주황) · 움직이지 않는 판(회색)
const ROLE = { ...BASE, share: { color: 0x8b46d9 }, drive2: { color: 0x8b46d9 }, sum: { color: 0xef6c1a }, fix: { color: 0x7d7a74 } };
export const LOAD_COLOR = 0x8d6e54;   // 잡히는 물체

const DEG = Math.PI / 180;
const UP = new THREE.Vector3(0, 1, 0);
const mats = new Map();
const flatMat = (color, basic) => {
  const k = `${color}${basic}`;
  if (!mats.has(k)) mats.set(k, basic ? new THREE.MeshBasicMaterial({ color, toneMapped: false, depthTest: false, transparent: true }) : new THREE.MeshStandardMaterial({ color, roughness: 0.5, metalness: 0 }));
  return mats.get(k);
};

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
  s.scale.setScalar(12);
  s.renderOrder = 20;
  return s;
}

function buildRig(m, mods) {
  const c = compile(m);
  if (c.errors.length) throw new Error(`${m.code}: ${c.errors.join(' / ')}`);
  const two = !!m.servo2;
  const sol = two ? null : solveAll(c);
  const root = new THREE.Group();
  const outer = m.stand ? new THREE.Group().add(root) : root;
  const groups = {};      // 몸 이름 → 움직이는 묶음
  const paint = [];       // [mesh, 원래 재질, 색 재질]
  const add = (parent, id, pos, { up = 1, ry = 0, length } = {}) => {
    const mod = mods[id].build();
    mod.object3d.traverse((o) => { if (o !== mod.object3d && o.userData?.noBounds) o.visible = false; });
    if (length) mod.handles.setLength(length);
    const g = new THREE.Group();
    g.userData = { id };
    g.add(mod.object3d);
    g.rotation.set(up < 0 ? Math.PI : 0, up < 0 ? 0 : ry, 0);
    g.position.set(...pos);
    parent.add(g);
    return g;
  };
  const tint = (g, color) => g.traverse((o) => {
    if (o.isMesh) paint.push([o, o.material, Array.isArray(o.material) ? o.material.map(() => flatMat(color)) : flatMat(color)]);
  });
  const bolt = (parent, p, lo, hi, plate = 0) => {
    const len = (hi - lo + 1) * T + plate + 2.4 <= 6 ? 'bolt-m3x6' : 'bolt-m3x10';
    // 부품 모델의 볼트는 나사 끝이 원점, 머리 아랫면이 길이만큼 위
    add(parent, len, [p[0], layerY(hi) + T - (len === 'bolt-m3x6' ? 6 : 10), p[1]]);
    add(parent, 'nut-m3', [p[0], layerY(lo) - plate - 2.4, p[1]]);
  };

  // 세운 틀: u → 위, 층 높이 → 앞, v → 오른쪽. 땅판(빅 메인)에 L자 프레임 2개로 세운다
  function standUp(u0, v0) {
    const floor = u0 - 79, q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(new THREE.Vector3(0, 1, 0), new THREE.Vector3(1, 0, 0), new THREE.Vector3(0, 0, -1)));
    // (up, f, v) = 땅판 윗면에서 위로 · 벽 뒷면에서 앞으로 · 옆으로
    const put = (id, up, f, v, opt) => { const g = add(root, id, [floor + up, 5 + f, v0 + v], opt); g.quaternion.copy(opt?.up < 0 ? q.clone().multiply(new THREE.Quaternion(1, 0, 0, 0)) : q); return g; };
    tint(put('frame-big-main', -1.6, 21, 0), 0xd3d0c9);
    for (const f of [-54, 96]) for (const v of [-55, 55]) { tint(put('support-spacer', -6.6, f, v, { length: 5 }), 0xa9a69f); put('nut-m3', 0, f, v); }
    for (const side of [-40, 40]) {
      tint(put('l-frame-6x6', 0, 0, side), 0xa9a69f);
      for (const d of [-5, 5]) {
        put('bolt-m3x6', 1 - 6, -14, side + d);                              // 땅판 쪽
        put('nut-m3', -1.6 - 2.4, -14, side + d);
        add(root, 'bolt-m3x6', [floor + 14, 0.6, v0 + side + d]);            // 벽 쪽 (앞에서 끼운다)
        add(root, 'nut-m3', [floor + 14, 1.6, v0 + side + d]);
      }
    }
    outer.children[0].quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, 0, 1), new THREE.Vector3(1, 0, 0)));
    outer.children[0].position.set(-v0, 6.6 - floor, -26);
    root.updateMatrix();
  }

  // ── 바닥판 · 다리 · 기둥 · 서보 (움직이지 않음)
  const [bx, bz] = c.base;
  tint(add(root, 'frame-big-main', [bx, 5, bz]), 0xd3d0c9);
  if (m.stand) standUp(bx, bz);
  else for (const [x, z] of [[-75, -55], [-75, 55], [75, -55], [75, 55]]) {
    tint(add(root, 'support-spacer', [bx + x, 0, bz + z], { length: 5 }), 0xa9a69f);
    add(root, 'nut-m3', [bx + x, 6.6, bz + z]);
  }
  for (const { p, hi } of c.stacks) {
    // 서포트를 뒤집어 세운다: 아래 수나사는 바닥판을 지나 너트로, 위 암나사는 볼트로
    tint(add(root, 'support-spacer', [p[0], 31.6, p[1]], { up: -1, length: 25 }), 0xa9a69f);
    add(root, 'nut-m3', [p[0], 2.6, p[1]]);
    tint(add(root, 'support-spacer', [p[0], 51.6, p[1]], { up: -1, length: 20 }), 0xa9a69f);
    const len = (hi + 1) * T > 3.5 ? 10 : 6;
    add(root, len === 6 ? 'bolt-m3x6' : 'bolt-m3x10', [p[0], layerY(hi) + T - len, p[1]]);
  }
  for (const v of c.servos) {
    add(root, 'servo-digital', [v.c[0], 10, v.c[1]], { ry: -v.rot });
    for (const e of v.ears) {
      tint(add(root, 'support-spacer', [e[0], 6.6, e[1]], { length: 25 }), 0xa9a69f);
      add(root, 'bolt-m3x6', [e[0], 11, e[1]], { up: -1 });
      add(root, 'nut-m3', [e[0], 34, e[1]]);
    }
  }

  // ── 몸마다 판과 고정 볼트
  for (const b of Object.values(c.bodies)) {
    const g = new THREE.Group();
    root.add(g);
    groups[b.name] = g;
    const color = b.name === 'ground' ? 0xa9a69f : ROLE[b.role].color;
    for (const s of b.sheets) tint(add(g, s.id, [s.c[0], layerY(s.L), s.c[1]], { ry: -s.a }), color);
    for (const f of b.fix) bolt(g, f.p, f.lo, f.hi);
  }
  for (const { body } of c.servos) {
    const g = groups[body];
    tint(add(g, 'wheel-guide-30-servo', [0, 52.9, 0], { up: -1 }), ROLE[c.bodies[body].role].color);
    add(g, 'bolt-m26x10', [0, layerY(1) + T - 10, 0]);
    for (const p of armBolts(c, body)) bolt(g, p, 1, 1, 2.7);
  }

  // ── 후크: 한쪽 몸에 붙어 같이 움직인다
  for (const j of c.joints) {
    const y = j.head === 'up' ? layerY(j.lo) + 2 * T : layerY(j.lo);
    add(groups[j.A], 's-hook-35', [j.pa[0], y, j.pa[1]], { up: j.head === 'up' ? 1 : -1 });
  }

  // ── 잡히는 물체 (보여 주기용)
  const loads = (m.loads || []).map((l) => {
    const mesh = new THREE.Mesh(new THREE.CylinderGeometry(l.r, l.r, l.h || 20, 48), new THREE.MeshStandardMaterial({ color: LOAD_COLOR, roughness: 0.8 }));
    mesh.position.set(l.at?.[0] ?? 0, layerY(l.L ?? 1), l.at?.[1] ?? 0);
    mesh.castShadow = true;
    // 물체가 같이 움직이면 pos(몸 위치들) => [u, v, 도는 각(라디안)], 구르는 것이 보이게 윗면에 줄을 긋는다
    if (l.pos) {
      const bar = new THREE.Mesh(new THREE.BoxGeometry(l.r * 1.7, 0.6, 2.4), flatMat(0xf4ead9));
      bar.position.y = (l.h || 20) / 2 + 0.2;
      mesh.add(bar);
    }
    root.add(mesh);
    return { mesh, l };
  });

  // ── 원리 표시: 번호 · 도는 방향 · 끝이 움직이는 방향 · 지나간 길
  const TOP = layerY(6) + 4;
  const marks = new THREE.Group();
  marks.userData.noBounds = true;
  root.add(marks);
  const P3 = (p, y = TOP) => new THREE.Vector3(p[0], y, p[1]);
  const tips = m.tips;   // [{ body, p }]
  const line = (pts, opacity = 0.55) => marks.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: ROLE.out.color, transparent: true, opacity, depthTest: false })));
  // 서보 2개: 지금 모양에서 이어 가며 푼다. play = 두 서보가 함께 움직이는 길 [[서보1, 서보2] 각도 …]
  let cur = two ? walk(c, startPose(c).q, [m.init.deg, m.init.deg2], m.rest).q : null, curD = two ? [...m.rest] : null;
  const play = two ? playPath(c, m, cur) : null;
  const tipAt = (t, d) => toWorld((two ? d : poseAt(c, sol, d))[t.body], t.p);
  for (const t of tips) {
    if (two) line(play.map((s) => P3(tipAt(t, s.q))));
    else {
      const pts = [];
      for (let d = m.range[0]; d <= m.range[1]; d += 2) pts.push(P3(tipAt(t, d)));
      line(pts);
    }
  }
  const badges = m.steps.map((s, i) => {
    const b = badge(String(i + 1), ROLE[s.role].color);
    marks.add(b);
    return { b, at: s.at };
  });
  const spins = c.servos.map((v) => {
    const spin = new THREE.Group(), color = ROLE[c.bodies[v.body].role].color;
    const r = 24, arc = 1.5;
    const ring = new THREE.Mesh(new THREE.TorusGeometry(r, 1.4, 8, 40, arc), flatMat(color, true));
    const tip = new THREE.Mesh(new THREE.ConeGeometry(4.2, 8.5, 16), flatMat(color, true));
    tip.position.set(r * Math.cos(arc + 0.12), r * Math.sin(arc + 0.12), 0);
    tip.rotation.z = arc + 0.12;
    ring.renderOrder = tip.renderOrder = 15;
    spin.add(ring, tip);
    spin.position.copy(P3(v.hub));
    marks.add(spin);
    return spin;
  });
  const speed = (t, d) => {
    const a = Math.max(m.range[0], d - 1), b = Math.min(m.range[1], d + 1);
    const p = tipAt(t, a), q = tipAt(t, b);
    return [(q[0] - p[0]) / (b - a), (q[1] - p[1]) / (b - a)];
  };
  const arrows = tips.map((t) => {
    const g = new THREE.Group();
    const shaft = new THREE.Mesh(new THREE.CylinderGeometry(1.4, 1.4, 1, 12).translate(0, 0.5, 0), flatMat(ROLE.out.color, true));
    const head = new THREE.Mesh(new THREE.ConeGeometry(4.2, 8.5, 16).translate(0, 4, 0), flatMat(ROLE.out.color, true));
    shaft.renderOrder = head.renderOrder = 15;
    g.add(shaft, head);
    marks.add(g);
    let max = 1e-6;
    if (two) play.forEach((s, i) => { const n = play[(i + 1) % play.length], a = tipAt(t, s.q), b = tipAt(t, n.q); max = Math.max(max, Math.hypot(b[0] - a[0], b[1] - a[1])); });
    else for (let d = m.range[0]; d <= m.range[1]; d += 3) max = Math.max(max, Math.hypot(...speed(t, d)));
    return { g, shaft, head, t, max };
  });

  let on = false;
  const place = (q) => {
    for (const [n, g] of Object.entries(groups)) {
      if (n === 'ground') continue;
      g.position.set(q[n][0], 0, q[n][1]);
      g.rotation.y = -q[n][2];
    }
    for (const { mesh, l } of loads) if (l.pos) { const [u, v, a = 0] = l.pos(q); mesh.position.x = u; mesh.position.z = v; mesh.rotation.y = -a; }
  };
  const mark = (q, dirs, vel) => {
    for (const { b, at } of badges) b.position.copy(P3(toWorld(q[at[0]], at[1]), TOP + 2));
    // 각도가 커지는 쪽 = 위에서 볼 때 (u → v) 방향
    spins.forEach((spin, i) => {
      spin.visible = !!dirs[i];
      spin.rotation.set(Math.PI / 2, 0, 0);
      spin.scale.set(1, dirs[i] < 0 ? -1 : 1, 1);
    });
    for (const a of arrows) {
      const v = vel(a.t), k = Math.min(1, Math.hypot(...v) / a.max);
      a.g.visible = k > 0.06;
      if (!a.g.visible) continue;
      const len = 6 + 20 * k;
      a.g.position.copy(P3(toWorld(q[a.t.body], a.t.p)));
      a.g.quaternion.setFromUnitVectors(UP, new THREE.Vector3(v[0], 0, v[1]).normalize());
      a.shaft.scale.y = len;
      a.head.position.y = len;
    }
  };
  function setAngle(deg, dir = 1) {
    const q = poseAt(c, sol, deg);
    place(q);
    if (on) mark(q, [dir], (t) => speed(t, deg).map((x) => x * dir));
    return { q, stat: m.stat ? m.stat(q, deg) : null };
  }
  // 서보 2개: to = [각도1, 각도2]. 서로 부딪혀 막아 둔 자리(allow)면 갈 수 있는 데까지만 간다
  function setAngles(to) {
    const from = curD, ok = m.allow || (() => true);
    const n = Math.max(1, Math.ceil(Math.max(Math.abs(to[0] - from[0]), Math.abs(to[1] - from[1]))));
    for (let i = 1; i <= n; i++) {
      const d = from.map((v, k) => v + ((to[k] - v) * i) / n);
      if (!ok(...d)) break;
      cur = solveAt(c, d[0], cur, d[1]).q;
      curD = d;
    }
    place(cur);
    if (on) {
      const dir = curD.map((v, k) => (Math.abs(v - from[k]) < 0.02 ? 0 : v - from[k])), len = Math.hypot(...dir) || 1;
      const next = solveAt(c, curD[0] + dir[0] / len, cur, curD[1] + dir[1] / len).q;
      mark(cur, dir.map(Math.sign), (t) => { const a = tipAt(t, cur), b = tipAt(t, next); return len === 1 && !dir[0] && !dir[1] ? [0, 0] : [b[0] - a[0], b[1] - a[1]]; });
    }
    return { q: cur, d: curD, stat: m.stat ? m.stat(cur, ...curD) : null };
  }
  function setPrinciple(v) {
    on = v;
    marks.visible = v;
    for (const [o, a, b] of paint) o.material = v ? b : a;
  }
  // 카메라: 움직이는 부분 전체가 들어오게 (손끝이 화면 위쪽)
  function frame(why) {
    const box = new THREE.Box3();
    if (why) {
      const poses = two ? play.filter((_, i) => i % 5 === 0).map((s) => s.q) : [];
      if (!two) for (let d = m.range[0]; d <= m.range[1]; d += 5) poses.push(poseAt(c, sol, d));
      for (const q of poses) {
        for (const b of Object.values(c.bodies)) for (const s of b.sheets) for (const h of s.holes) box.expandByPoint(P3(toWorld(q[b.name], h), 54));
      }
      box.expandByScalar(12);
    } else box.set(new THREE.Vector3(bx - 80, 0, bz - 60), new THREE.Vector3(bx + 80, 60, bz + 60)).expandByPoint(P3(tipAt(tips[0], two ? play[0].q : m.range[0])));
    const dir = new THREE.Vector3(...(why ? [-0.45, 1.5, 0] : [-0.9, 1.1, 0.35])).normalize();
    if (m.stand) { box.applyMatrix4(root.matrix); dir.set(...(why ? [0.22, 0.2, 1.5] : [0.75, 0.45, 1.2])).normalize(); }
    const size = box.getSize(new THREE.Vector3()), r = size.length() / 2;
    const right = UP.clone().cross(dir).normalize(), up = dir.clone().cross(right);
    const ext = (a) => Math.abs(a.x) * size.x + Math.abs(a.y) * size.y + Math.abs(a.z) * size.z;
    const asp = Math.min(1.8, innerWidth / Math.max(1, innerHeight)), t = Math.tan(17.5 * DEG);
    const dist = Math.max(ext(right) / 2 / (t * asp), ext(up) / 2 / (t * (two ? 0.4 : 0.46))) + ext(dir) / 2;   // 아래 절반은 조작판
    box.translate(up.multiplyScalar(-dist * t * (two ? 0.42 : 0.34)));
    return { box, opts: { dir: dir.toArray(), fit: (dist * Math.sin(17.5 * DEG)) / r, minDist: 20 } };
  }
  setPrinciple(false);
  if (two) setAngles(m.rest); else setAngle(m.rest);
  return { root: outer, setAngle, setAngles, play, setPrinciple, frame, loads };
}

export async function buildServoLab(loadPart, onProgress, list = MECHS, ids = SERVOLAB_PART_IDS) {
  const mods = {};
  for (let i = 0; i < ids.length; i++) {
    mods[ids[i]] = await loadPart(ids[i]);
    onProgress?.((i + 1) / ids.length);
  }
  const root = new THREE.Group();
  const rigs = {};
  let active = null, why = true, deg = 0, last = null;
  function select(code) {
    const m = list.find((x) => x.code === code);
    if (!rigs[code]) { rigs[code] = buildRig(m, mods); root.add(rigs[code].root); }   // 고를 때 만든다 (처음 열 때 가볍게)
    for (const [k, r] of Object.entries(rigs)) r.root.visible = k === code;
    active = m;
    rigs[code].setPrinciple(why);
    if (m.servo2) setAngles(m.rest); else setAngle(m.rest);
    return m;
  }
  function setAngle(d, dir = 1) {
    deg = Math.max(active.range[0], Math.min(active.range[1], d));
    last = rigs[active.code].setAngle(deg, dir);
    return last;
  }
  const setAngles = (d) => { last = rigs[active.code].setAngles(d); return last; };
  return {
    root, select, setAngle, setAngles,
    play: () => rigs[active.code].play,
    setPrinciple(v) { why = v; rigs[active.code].setPrinciple(v); if (active.servo2) setAngles(last.d); else setAngle(deg); },
    frame: () => rigs[active.code].frame(why),
    getActive: () => ({ m: active, deg, last }),
  };
}
