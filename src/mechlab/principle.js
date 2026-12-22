import * as THREE from 'three';

// 원리 보기: 모터 힘이 프레임으로 전달되는 순서를 색 · 번호 · 화살표로 보여 준다 (서보 30종 · 모터 15종 공용).
//   돌리는 곳(빨강) → 전하는 프레임(노랑) → 움직이는 프레임(파랑) → 길을 잡는 프레임(초록)
export const ROLE = {
  drive: { color: 0xe5392f },
  carry: { color: 0xf0a01c },
  out: { color: 0x2f7be6 },
  guide: { color: 0x2ba56b },
};

// kin.type → 링크 역할(순서는 solveMech의 links와 같음) · 설명. 링크에 없는 칸은 'out'
// steps의 {M}은 "서보가 왔다 갔다" 또는 "모터가 한 방향으로 계속" 으로 바뀐다.
const T = {
  rocker4: { links: ['carry', 'out'], steps: ['{M} 돌아요', '프레임이 밀고 당겨요', '긴 팔이 좌우로 흔들려요'] },
  hammer360: { links: ['carry', 'out'], steps: ['{M} 돌아요', '프레임이 밀고 당겨요', '긴 팔이 위아래로 흔들려요'] },
  wedge4: { links: ['carry'], steps: ['{M} 돌아요', '긴 프레임이 당겨요', '경첩 판이 들려요'] },
  parallel4: { by: { CQ: 'out', PQ: 'guide' }, steps: ['{M} 돌아요', null, '윗판이 기울지 않고 움직여요', '길이가 같은 팔이 각도를 맞춰요'] },
  parallel360: { links: ['carry', 'carry', 'guide', 'out'], steps: ['{M} 돌아요', '프레임이 팔을 흔들어요', '윗판이 기울지 않고 움직여요', '길이가 같은 팔이 각도를 맞춰요'] },
  dualGripperTier: { links: ['carry', 'out', 'carry', 'out'], steps: ['{M} 돌아요', '두 프레임이 양쪽으로 밀고 당겨요', '집게가 벌어지고 오므려져요'] },
  parallelGripperTier: {
    links: ['carry', 'out', 'carry', 'out', 'guide', 'out', 'guide', 'out'],
    steps: ['{M} 돌아요', '두 프레임이 양쪽으로 밀고 당겨요', '집게가 벌어지고 오므려져요', '나란한 팔이 집게 끝을 똑바로 잡아요'],
  },
  flappingWingTier: { links: ['carry', 'out', 'carry', 'out'], steps: ['{M} 돌아요', '두 프레임이 밀고 당겨요', '양 날개가 퍼덕여요'] },
  flappingWing1: { links: ['carry', 'carry', 'out', 'out'], steps: ['{M} 돌아요', '두 프레임이 밀고 당겨요', '양 날개가 퍼덕여요'] },
  slider: { links: ['carry'], steps: ['{M} 돌아요', '프레임이 밀고 당겨요', '레일 사이를 똑바로 오가요'] },
  offsetSlider: { links: ['carry'], steps: ['{M} 돌아요', '프레임이 비스듬히 밀고 당겨요', '갈 때와 올 때 빠르기가 달라요'] },
  dualSliderTier: { links: ['carry', 'carry'], steps: ['{M} 돌아요', '두 프레임이 반대쪽으로 밀어요', '양쪽이 함께 벌어지고 모여요'] },
  dualSlider1: { links: ['carry', 'carry'], steps: ['{M} 돌아요', '두 프레임이 힘을 나눠 전해요', '양쪽이 레일 사이를 오가요'] },
  vTwin90Tier: { links: ['carry', 'carry'], steps: ['{M} 돌아요', '두 프레임이 직각으로 나뉘어요', '가로와 세로로 번갈아 오가요'] },
  vTwin90: { links: ['carry', 'carry'], steps: ['{M} 돌아요', '두 프레임이 직각으로 나뉘어요', '가로와 세로로 번갈아 오가요'] },
  dragLink: { links: ['drive', 'carry', 'out'], steps: ['{M} 돌아요', '프레임이 끌고 가요', '한 바퀴 안에서 빨라졌다 느려져요'] },
  hoeken360: { links: ['out', 'guide'], steps: ['{M} 돌아요', null, '끝이 거의 곧게 갔다가 둥글게 돌아와요', '가운데를 잡아 길을 만들어요'] },
  toggle: { links: ['carry', 'carry', 'out'], steps: ['{M} 돌아요', '꺾인 두 프레임을 펴요', '끝까지 펴지면 밀어도 버텨요'] },
  wattLine: { links: ['drive', 'out', 'guide'], steps: ['{M} 돌아요', null, '가운데가 레일 없이 거의 곧게 가요', '반대쪽 팔이 휘는 만큼 되돌려요'] },
  scissor: { links: ['drive', 'carry'], steps: ['{M} 돌아요', '프레임이 X자 아래를 좁히고 넓혀요', 'X자가 겹쳐 길게 늘어나요'] },
  walkingLeg: { links: ['out', 'guide'], steps: ['{M} 돌아요', null, '발끝이 걷듯이 움직여요', '무릎을 잡아 발 모양을 만들어요'] },
  dualWalk360: { links: ['out', 'guide', 'out', 'guide'], steps: ['{M} 돌아요', null, '두 발이 걷듯이 움직여요', '무릎을 잡아 발 모양을 만들어요'] },
  dualStageTier: { links: ['carry', 'carry', 'out'], steps: ['{M} 돌아요', '프레임 두 개로 힘을 나눠요', '하나는 열고 하나는 밀어요'] },
  dualStage90Tier: { links: ['carry', 'carry', 'out'], steps: ['{M} 돌아요', '프레임 두 개로 힘을 나눠요', '하나는 열고 하나는 밀어요'] },
  scoop6: { links: ['carry', 'out', 'guide', 'out'], steps: ['{M} 돌아요', '프레임이 큰 팔을 밀어요', '팔과 삽이 함께 움직여요', '나란한 팔이 삽 각도를 바꿔요'] },
  dwellPress6: { links: ['carry', 'guide', 'carry', 'out'], steps: ['{M} 돌아요', '프레임이 위에서 눌러요', '아래로 눌렀다가 올라가요', '가운데를 잡아 길을 만들어요'] },
  ratchet3d: { links: ['carry', 'carry', 'out'], steps: ['{M} 돌아요', '시소 프레임이 앞뒤로 흔들려요', '톱니를 한 칸씩 밀어 돌려요'] },
};

const ORDER = ['drive', 'carry', 'out', 'guide'];
const DOT = { drive: '🔴', carry: '🟡', out: '🔵', guide: '🟢' };

// 쓰는 역할만 1부터 차례로 번호를 매긴다 (전하는 프레임이 없으면 움직이는 프레임이 2번)
export function principleSteps(spec) {
  const servo = spec.robot === 'servo';
  return T[spec.kin.type].steps
    .map((s, i) => s && { role: ORDER[i], text: s.replace('{M}', servo ? '서보가 왔다 갔다' : '모터가 한 방향으로 계속') })
    .filter(Boolean)
    .map((s, i) => ({ ...s, no: String(i + 1) }));
}

export function principleText(spec) {
  return principleSteps(spec).map((s) => `${DOT[s.role]} ${s.no}. ${s.text}`).join(' → ');
}

const DEG = Math.PI / 180;
const mats = {};
const roleMat = (r) => (mats[r] ??= new THREE.MeshStandardMaterial({ color: ROLE[r].color, roughness: 0.5, metalness: 0 }));
const ghostMat = () => (mats.ghost ??= new THREE.MeshStandardMaterial({ color: 0xd3d0c9, roughness: 0.9, metalness: 0 }));
const postMat = () => (mats.post ??= new THREE.MeshStandardMaterial({ color: 0xa9a69f, roughness: 0.8, metalness: 0 }));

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

const flat = (color) => new THREE.MeshBasicMaterial({ color, toneMapped: false, depthTest: false, transparent: true });

// 평면(u, v) + 바깥쪽 높이 h → 화면 좌표. H = 누운 판, V = 세운 판
const at = (V, u, v, h) => (V ? new THREE.Vector3(u, v, -h) : new THREE.Vector3(u, h, v));

export function attachPrinciple(rig, spec, solve) {
  const { root, statics, crank, links, sliders, extras } = rig;
  const isWedge = spec.rig === 'V_WEDGE';
  const V = spec.rig !== 'H';
  const def = T[spec.kin.type];
  const roleOf = (lk, i) => def.by?.[`${lk.a}${lk.b}`] ?? def.links?.[i] ?? (def.by ? 'drive' : 'out');

  let built = null, on = false, prev = null;
  const swaps = [];   // [mesh, 원래 재질, 원리 재질]

  // 구멍은 실제로 뚫려 있으므로 한 가지 색으로 칠해도 구멍이 보인다 (기판은 재질이 여러 개인 배열)
  const paint = (obj, mat) => obj.traverse((o) => {
    if (o.isMesh) swaps.push([o, o.material, Array.isArray(o.material) ? o.material.map(() => mat) : mat]);
  });

  function build() {
    const g = new THREE.Group();
    g.userData.noBounds = true;
    for (const s of statics) {
      const id = s.userData.id;
      if (id === spec.motorPart) continue;   // 모터는 원래 모습 그대로
      paint(s, id === 'frame-big-main' || id === 'frame-main-pcb' ? ghostMat() : postMat());
    }
    crank.children.forEach((c) => { if (!/^(bolt|nut|s-hook)/.test(c.userData.id)) paint(c, roleMat('drive')); });
    links.forEach(({ g: o, lk }, i) => paint(o, roleMat(roleOf(lk, i))));
    sliders.forEach(({ g: o }) => paint(o, roleMat(spec.kin.type === 'scissor' ? 'carry' : 'out')));
    extras.forEach((o) => paint(o, roleMat('out')));

    const b = { g, badges: [], arrow: null, spin: null };
    if (!isWedge) {
      // 번호: 역할마다 하나씩 (같은 역할이 여럿이면 가장 긴 프레임)
      const no = Object.fromEntries(principleSteps(spec).map((x) => [x.role, x.no]));
      const mk = (r) => badge(no[r], ROLE[r].color);
      b.badges.push({ s: mk('drive'), role: 'drive' });
      for (const r of ['carry', 'out', 'guide']) {
        let best = -1;
        links.forEach(({ lk }, i) => { if (roleOf(lk, i) === r && (best < 0 || lk.L > links[best].lk.L)) best = i; });
        if (best >= 0 && no[r]) b.badges.push({ s: mk(r), role: r, link: best });
        else if (r === 'out' && sliders.length) b.badges.push({ s: mk(r), role: r, slider: sliders[0].sl.p });
      }
      b.badges.forEach((x) => g.add(x.s));

      // 모터가 도는 방향 (둥근 화살표)
      const spin = new THREE.Group();
      const R = 23, arc = 1.5;
      const ring = new THREE.Mesh(new THREE.TorusGeometry(R, 1.3, 8, 40, arc), flat(ROLE.drive.color));
      const tip = new THREE.Mesh(new THREE.ConeGeometry(4, 8, 16), flat(ROLE.drive.color));
      tip.position.set(R * Math.cos(arc + 0.12), R * Math.sin(arc + 0.12), 0);
      tip.rotation.z = arc + 0.12;
      ring.renderOrder = tip.renderOrder = 15;
      spin.add(ring, tip);
      g.add(spin);
      b.spin = spin;

      // 끝이 움직이는 방향 (길이 = 빠르기)
      const arrow = new THREE.Group();
      const shaft = new THREE.Mesh(new THREE.CylinderGeometry(1.3, 1.3, 1, 12).translate(0, 0.5, 0), flat(ROLE.out.color));
      const head = new THREE.Mesh(new THREE.ConeGeometry(4, 8, 16).translate(0, 4, 0), flat(ROLE.out.color));
      shaft.renderOrder = head.renderOrder = 15;
      arrow.add(shaft, head);
      arrow.userData = { shaft, head };
      g.add(arrow);
      b.arrow = arrow;
      // 화살표 길이 기준: 한 왕복에서 가장 빠른 순간
      let max = 1e-6;
      for (let d = spec.range[0]; d < spec.range[1]; d += 3) max = Math.max(max, speed(d, 1).length());
      b.max = max;
    }
    root.add(g);
    return b;
  }

  const tierH = (tier) => (V ? 46.6 : 53.2) + tier * 11.6;
  const topTier = spec.spacerTier === 'wheel-opp' ? 2 : spec.spacerTier ? 1 : 0;
  const TOP = tierH(topTier) + 9;

  function speed(deg, dir) {
    const full = spec.robot === 'motor';
    const a = full ? deg - 1 : Math.max(spec.range[0], deg - 1);
    const c = full ? deg + 1 : Math.min(spec.range[1], deg + 1);
    const p = solve(spec, a).trace, q = solve(spec, c).trace;
    const k = dir / (c - a);
    return new THREE.Vector2((q[0] - p[0]) * k, (q[1] - p[1]) * k);
  }

  const Y = new THREE.Vector3(0, 1, 0);
  function update(r, deg, dir = 1) {
    prev = [r, deg, dir];
    if (!on || !built || isWedge) return;
    const { badges, spin, arrow, max } = built;
    const S = r.pts.S;
    for (const b of badges) {
      let p, tier = 0;
      if (b.role === 'drive') p = S;
      else if (b.slider) p = r.pts[b.slider];
      else {
        const lk = r.links[b.link], A = r.pts[lk.a], B = r.pts[lk.b];
        p = [(A[0] + B[0]) / 2, (A[1] + B[1]) / 2];
        // 모터 번호와 겹치면 프레임 끝 쪽으로 옮긴다
        if (Math.hypot(p[0] - S[0], p[1] - S[1]) < 16) p = [A[0] + (B[0] - A[0]) * 0.8, A[1] + (B[1] - A[1]) * 0.8];
        tier = lk.tier || 0;
      }
      b.s.position.copy(at(V, p[0], p[1], tierH(tier) + 8));
    }
    // V는 바깥(−Z)에서 보므로 그림이 좌우로 뒤집힌다 → 화면이 아니라 실제 좌표의 회전 방향으로 그린다
    spin.position.copy(at(V, S[0], S[1], TOP));
    spin.rotation.set(V ? 0 : Math.PI / 2, 0, 0);
    spin.scale.set(1, dir < 0 ? -1 : 1, 1);

    const v = speed(deg, dir);
    const k = v.length() / max;
    arrow.visible = k > 0.06;
    if (arrow.visible) {
      const len = 6 + 22 * k;
      arrow.position.copy(at(V, r.trace[0], r.trace[1], TOP));
      arrow.quaternion.setFromUnitVectors(Y, at(V, v.x, v.y, 0).normalize());
      arrow.userData.shaft.scale.y = len;
      arrow.userData.head.position.y = len;
    }
  }

  function setOn(v) {
    on = v;
    if (v && !built) built = build();
    if (!built) return;
    built.g.visible = v;
    for (const [m, a, b] of swaps) m.material = v ? b : a;
    if (v && prev) update(...prev);
  }

  // 카메라: 움직이는 부분이 세로 화면 폭에 꽉 차고, 아래 조작판에 가리지 않게 위쪽에 놓는다
  function frame() {
    const box = new THREE.Box3();
    if (isWedge) {
      box.set(new THREE.Vector3(-60, 0, -150), new THREE.Vector3(75, 100, 40));
    } else {
      for (let d = spec.range[0]; d <= spec.range[1]; d += 10) {
        for (const p of Object.values(solve(spec, d).pts)) box.expandByPoint(at(V, p[0], p[1], TOP - 9));
      }
      box.expandByScalar(24);
      // 끝점보다 더 길게 뻗는 날개 · 넓은 판
      if (/^(hammer360|flapping)/.test(spec.kin.type)) box.expandByVector(new THREE.Vector3(12, 25, 0));
    }
    const dir = new THREE.Vector3(...(isWedge ? [1.05, 0.55, -0.7] : V ? [0.2, 0.3, -1.3] : [0.05, 1.5, 0.6])).normalize();
    const size = box.getSize(new THREE.Vector3()), r = size.length() / 2;
    const right = new THREE.Vector3(0, 1, 0).cross(dir).normalize(), up = dir.clone().cross(right);
    const ext = (a) => Math.abs(a.x) * size.x + Math.abs(a.y) * size.y + Math.abs(a.z) * size.z;
    const asp = Math.min(1.8, innerWidth / Math.max(1, innerHeight));
    const t = Math.tan(17.5 * DEG);
    // 화면 세로의 위쪽 45%만 쓴다 (나머지는 제목 · 조작판)
    const dist = Math.max(ext(right) / 2 / (t * asp), ext(up) / 2 / (t * 0.45)) + ext(dir) / 2;
    box.translate(up.multiplyScalar(-dist * t * 0.34));
    return { box, opts: { dir: dir.toArray(), fit: (dist * Math.sin(17.5 * DEG)) / r, minDist: 20 } };
  }

  return { setOn, update, frame };
}
