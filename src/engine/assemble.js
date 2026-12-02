import * as THREE from 'three';
import { STATIC_PARTS, ENG, ENGINE_PART_IDS, SHEETS } from './assembly.js';

// 로보로보 7호 직렬 2기통 4행정 OHC 엔진 로봇 (ROBO-ENGINE I2-OHC)
// 하부: DC 모터 × 2 + Ø30 크랭크 디스크 × 2 + 80mm 커플링 타이밍 바(L1) + 커넥팅로드 × 2(L2) + 수직 피스톤 × 2(L1)
// 상부: 서보 모터 × 2 + 서보가이드(Hole A 고정) + 5절 연동 OHC 밸브 브릿지 + 점화/상태 LED 3기
const DEG = Math.PI / 180;
const UP_Y = new THREE.Vector3(0, 1, 0);

export { ENGINE_PART_IDS, SHEETS };

function ci(x1, y1, r1, x2, y2, r2, sgn = 1) {
  const dx = x2 - x1, dy = y2 - y1;
  const d = Math.hypot(dx, dy);
  if (d < 1e-9 || d > r1 + r2 + 1e-5 || d < Math.abs(r1 - r2) - 1e-5) return [x1, y1];
  const a = (r1 * r1 - r2 * r2 + d * d) / (2 * d);
  const h = Math.sqrt(Math.max(0, r1 * r1 - a * a));
  return [x1 + (a * dx) / d - (sgn * h * dy) / d, y1 + (a * dy) / d + (sgn * h * dx) / d];
}

function valveLift(phaseDeg) {
  const p = ((phaseDeg % 720) + 720) % 720;
  if (p >= 180 && p <= 360) return Math.pow(Math.sin(((p - 180) * Math.PI) / 180), 1.4) * 0.9;
  if (p > 360 && p <= 540) return Math.pow(Math.sin(((p - 360) * Math.PI) / 180), 1.4) * 1.0;
  return 0;
}

function strokeLabel(phaseDeg) {
  const p = ((phaseDeg % 720) + 720) % 720;
  if (p < 180) return '폭발';
  if (p < 360) return '배기';
  if (p < 540) return '흡입';
  return '압축';
}

export function solveEngine(deg720) {
  const th = (90 - deg720) * DEG;
  const { crankY: cy, crankX1, crankX2, crankR: R, coupleL, cylX1, cylX2, rodL: L, ohcY, ohcX1, ohcX2, ohcR, ohcL } = ENG;
  const A1 = [crankX1 + R * Math.cos(th), cy + R * Math.sin(th)];
  const A2 = [crankX2 + R * Math.cos(th), cy + R * Math.sin(th)];
  const B1 = [cylX1 + R * Math.cos(th), cy + R * Math.sin(th)];
  const B2 = [cylX2 + R * Math.cos(th), cy + R * Math.sin(th)];
  const dy = Math.sqrt(Math.max(0, L * L - (B1[0] - cylX1) ** 2));
  const H1 = [cylX1, B1[1] + dy];
  const H2 = [cylX2, B2[1] + dy];

  const p1 = ((deg720 % 720) + 720) % 720;
  const p2 = ((deg720 + 360) % 720 + 720) % 720;
  const lift1 = valveLift(p1);
  const lift2 = valveLift(p2);

  const s1Deg = 92 - 34 * lift1;
  const s2Deg = 88 + 34 * lift2;
  const a1 = s1Deg * DEG;
  const a2 = s2Deg * DEG;
  const S1 = [ohcX1, ohcY];
  const S2 = [ohcX2, ohcY];
  const V1 = [S1[0] + ohcR * Math.cos(a1), S1[1] + ohcR * Math.sin(a1)];
  const V2 = [S2[0] + ohcR * Math.cos(a2), S2[1] + ohcR * Math.sin(a2)];
  const C_cam = ci(V1[0], V1[1], ohcL, V2[0], V2[1], ohcL, +1);

  const spark1 = (p1 < 22 || p1 > 698) ? 1 : 0;
  const spark2 = (p2 < 22 || p2 > 698) ? 1 : 0;

  const err = Math.max(
    Math.abs(Math.hypot(A2[0] - A1[0], A2[1] - A1[1]) - coupleL),
    Math.abs(Math.hypot(H1[0] - B1[0], H1[1] - B1[1]) - L),
    Math.abs(Math.hypot(H2[0] - B2[0], H2[1] - B2[1]) - L),
    Math.abs(Math.hypot(C_cam[0] - V1[0], C_cam[1] - V1[1]) - ohcL),
    Math.abs(Math.hypot(C_cam[0] - V2[0], C_cam[1] - V2[1]) - ohcL),
  );

  return {
    deg720, crankRad: th, s1Deg, s2Deg, a1, a2, lift1, lift2,
    stroke1: strokeLabel(p1), stroke2: strokeLabel(p2),
    spark1, spark2,
    pts: { S1_c: [crankX1, cy], S2_c: [crankX2, cy], A1, A2, B1, B2, H1, H2, S1_v: S1, S2_v: S2, V1, V2, C_cam },
    err,
  };
}

function hideDemo(obj) {
  obj.traverse((o) => { if (o !== obj && o.userData?.noBounds) o.visible = false; });
}

const _X = new THREE.Vector3(), _Y = new THREE.Vector3(), _Z = new THREE.Vector3(), _M = new THREE.Matrix4();
function setBasis(obj, xdir, up) {
  _X.set(xdir[0], xdir[1], xdir[2]).normalize();
  _Y.set(up[0], up[1], up[2]).normalize();
  _Z.crossVectors(_X, _Y).normalize();
  _M.makeBasis(_X, _Y, _Z);
  obj.quaternion.setFromRotationMatrix(_M);
}

function makePart(mods, pid, name, o, xdir, up, length, extra = {}) {
  const m = mods[pid].build();
  hideDemo(m.object3d);
  if (pid === 'support-spacer' && length && m.handles?.setLength) m.handles.setLength(length);
  const g = new THREE.Group();
  g.userData = { id: pid, name, fastener: !!extra.fastener, axis: extra.ax || up || [0, 0, -1] };
  g.add(m.object3d);
  if (xdir && up) {
    setBasis(g, xdir, up);
  } else if (up) {
    const Y = new THREE.Vector3(up[0], up[1], up[2]).normalize();
    if (Y.y < -0.9999) g.quaternion.setFromAxisAngle(new THREE.Vector3(1, 0, 0), Math.PI);
    else g.quaternion.setFromUnitVectors(UP_Y, Y);
  }
  if (o) g.position.set(o[0], o[1], o[2]);
  return { g, handles: m.handles || null };
}

function placeBarV(holder, pA, pB, layer, h0, zBase = ENG.zDatum) {
  const dx = pB[0] - pA[0], dy = pB[1] - pA[1];
  const len = Math.hypot(dx, dy) || 1;
  const ux = dx / len, uy = dy / len;
  holder.position.set(pA[0] - h0 * ux, pA[1] - h0 * uy, zBase - 1.6 * (layer - 1));
  setBasis(holder, [ux, uy, 0], [0, 0, -1]);
}

function placeHookV(holder, pt, topLayer, zBase = ENG.zDatum) {
  holder.position.set(pt[0], pt[1], zBase - 1.6 * topLayer);
  setBasis(holder, [1, 0, 0], [0, 0, -1]);
}

function setLedGlow(ledHandle, level) {
  if (!ledHandle) return;
  if (typeof ledHandle.setLit === 'function') { ledHandle.setLit(level); return; }
  ledHandle.traverse((o) => {
    if (o.isMesh && o.material && 'emissiveIntensity' in o.material) {
      o.material.emissiveIntensity = level > 0.05 ? 0.35 + level * 2.2 : 0.05;
    }
  });
}

export async function buildEngine(loadPart, onProgress) {
  const mods = {};
  for (let i = 0; i < ENGINE_PART_IDS.length; i++) {
    const id = ENGINE_PART_IDS[i];
    mods[id] = await loadPart(id);
    if (onProgress) onProgress((i + 1) / ENGINE_PART_IDS.length);
  }

  const root = new THREE.Group();
  const order = { '01': [], '02': [], '03': [], '04': [], '05': [] };
  const push = (mod, g) => { order[mod].push(g); return g; };

  const ledHandles = { spark1: null, spark2: null, status: null };

  // 1. 정적 부품 (MOD 01, 02, 03, 05)
  for (const p of STATIC_PARTS) {
    const { g, handles } = makePart(mods, p.id, p.n, p.o, p.xdir, p.up, p.length, { fastener: p.fastener, ax: p.ax });
    root.add(g);
    push(p.mod, g);
    if (p.tag && handles?.led) ledHandles[p.tag] = handles.led;
  }

  // 2. MOD 03 동적부: 듀얼 크랭크 디스크(Ø30) + 허브 볼트 + L=5 서포트 크랭크핀 저널(허브볼트 +3.65mm 회피) + 80mm 커플링 바
  const makeCrankDisk = (sx, label) => {
    const pv = new THREE.Group();
    pv.position.set(sx, ENG.crankY, ENG.zDatum);
    root.add(pv);
    const wg = makePart(mods, 'wheel-guide-30-nylon', `${label} Ø30 크랭크 디스크`, [0, 0, 0.3], [1, 0, 0], [0, 0, 1], null, { ax: [0, 0, -1] }).g;
    const bt = makePart(mods, 'bolt-m26x10', `${label} 허브 축 볼트`, [0, 0, 10.0], null, [0, 0, -1], null, { fastener: true, ax: [0, 0, -1] }).g;
    // 규칙 5.5 크랭크핀 저널: [+10, 0] 구멍에 후면 M3×6 볼트 → 서포트 5(L=5) → 커플링 바(zCrankL1) → 전면 M3 캡너트
    const pinSp = makePart(mods, 'support-spacer', `${label} 크랭크핀 저널 (서포트 5)`, [ENG.crankR, 0, 0], null, [0, 0, -1], 5, { ax: [0, 0, -1] }).g;
    const pinBt = makePart(mods, 'bolt-m3x6', `${label} 크랭크핀 후면 볼트`, [ENG.crankR, 0, -3.3], null, [0, 0, 1], null, { fastener: true, ax: [0, 0, 1] }).g;
    const pinCap = makePart(mods, 'cap-nut-m3', `${label} 크랭크핀 캡너트`, [ENG.crankR, 0, -12.6], null, [0, 0, 1], null, { fastener: true, ax: [0, 0, -1] }).g;
    pv.add(wg, bt, pinSp, pinBt, pinCap);
    push('03', wg);
    push('03', bt);
    push('03', pinSp);
    push('03', pinBt);
    push('03', pinCap);
    return pv;
  };
  const crank1 = makeCrankDisk(ENG.crankX1, '크랭크 #1');
  const crank2 = makeCrankDisk(ENG.crankX2, '크랭크 #2');

  const coupleBar = push('03', makePart(mods, 'frame-s12-pcb', '80mm 크랭크 커플링 타이밍 바 (소12 · CRANK L1)', [0, 0, 0], [1, 0, 0], [0, 0, -1], null, { ax: [0, 0, -1] }).g);
  root.add(coupleBar);

  // 3. MOD 04 동적부: 2기통 수직 피스톤(저마찰 소3 플라스틱 · CRANK L1) + 커넥팅 로드(소5 플라스틱 · CRANK L2) + S후크 × 4 (전수 3.20mm)
  const piston1 = push('04', makePart(mods, 'frame-s3-plastic', '#1 수직 피스톤 헤드 (소3 플라스틱 · L1)', [0, 0, 0], [0, 1, 0], [0, 0, -1], null, { ax: [0, 0, -1] }).g);
  const piston2 = push('04', makePart(mods, 'frame-s3-plastic', '#2 수직 피스톤 헤드 (소3 플라스틱 · L1)', [0, 0, 0], [0, 1, 0], [0, 0, -1], null, { ax: [0, 0, -1] }).g);
  const rod1 = push('04', makePart(mods, 'frame-s5-plastic', '#1 실린더 커넥팅 로드 (소5 플라스틱 · L2)', [0, 0, 0], [1, 0, 0], [0, 0, -1], null, { ax: [0, 0, -1] }).g);
  const rod2 = push('04', makePart(mods, 'frame-s5-plastic', '#2 실린더 커넥팅 로드 (소5 플라스틱 · L2)', [0, 0, 0], [1, 0, 0], [0, 0, -1], null, { ax: [0, 0, -1] }).g);
  const hookB1 = push('04', makePart(mods, 's-hook-35', '#1 커넥팅로드 하단 핀 (후크 S35)', [0, 0, 0], [1, 0, 0], [0, 0, -1], null, { fastener: true, ax: [0, 0, -1] }).g);
  const hookB2 = push('04', makePart(mods, 's-hook-35', '#2 커넥팅로드 하단 핀 (후크 S35)', [0, 0, 0], [1, 0, 0], [0, 0, -1], null, { fastener: true, ax: [0, 0, -1] }).g);
  const hookH1 = push('04', makePart(mods, 's-hook-35', '#1 피스톤 핀 (후크 S35)', [0, 0, 0], [1, 0, 0], [0, 0, -1], null, { fastener: true, ax: [0, 0, -1] }).g);
  const hookH2 = push('04', makePart(mods, 's-hook-35', '#2 피스톤 핀 (후크 S35)', [0, 0, 0], [1, 0, 0], [0, 0, -1], null, { fastener: true, ax: [0, 0, -1] }).g);
  root.add(piston1, piston2, rod1, rod2, hookB1, hookB2, hookH1, hookH2);

  // 4. MOD 05 동적부: 프레임 연동 듀얼 서보 OHC 5절 밸브 브릿지
  const makeServoHub = (sx, shim, label) => {
    const off = -1.6 * shim;
    const pv = new THREE.Group();
    pv.position.set(sx, ENG.ohcY, ENG.zDatum + off);
    root.add(pv);
    const mg = makePart(mods, 'motor-guide', `${label} 서보 가이드 (Hole A 고정)`, [-5.0, 0, 2.8], [-1, 0, 0], [0, 0, -1], null, { ax: [0, 0, -1] }).g;
    const bt = makePart(mods, 'bolt-m26x10', `${label} 가이드 고정 볼트`, [0, 0, 8.4], null, [0, 0, -1], null, { fastener: true, ax: [0, 0, -1] }).g;
    pv.add(mg, bt);
    push('05', mg);
    push('05', bt);
    return pv;
  };
  const ohcHub1 = makeServoHub(ENG.ohcX1, 0, 'OHC 서보 #1');
  const ohcHub2 = makeServoHub(ENG.ohcX2, 1, 'OHC 서보 #2');

  const ohcArm1 = push('05', makePart(mods, 'frame-s3-plastic', 'OHC 서보 #1 캠 암 (소3 플라스틱 · L1)', [0, 0, 0], [1, 0, 0], [0, 0, -1], null, { ax: [0, 0, -1] }).g);
  const ohcArm2 = push('05', makePart(mods, 'frame-s3-plastic', 'OHC 서보 #2 캠 암 (소3 플라스틱 · L2)', [0, 0, 0], [1, 0, 0], [0, 0, -1], null, { ax: [0, 0, -1] }).g);
  const ohcLink1 = push('05', makePart(mods, 'frame-s7-pcb', 'OHC 5절 좌측 브릿지 링크 (소7 · L2)', [0, 0, 0], [1, 0, 0], [0, 0, -1], null, { ax: [0, 0, -1] }).g);
  const ohcLink2 = push('05', makePart(mods, 'frame-s7-pcb', 'OHC 5절 우측 브릿지 링크 (소7 · L3)', [0, 0, 0], [1, 0, 0], [0, 0, -1], null, { ax: [0, 0, -1] }).g);
  const hookV1 = push('05', makePart(mods, 's-hook-35', 'OHC 좌측 관절 V1 (후크 S35)', [0, 0, 0], [1, 0, 0], [0, 0, -1], null, { fastener: true, ax: [0, 0, -1] }).g);
  const hookV2 = push('05', makePart(mods, 's-hook-35', 'OHC 우측 관절 V2 (후크 S35)', [0, 0, 0], [1, 0, 0], [0, 0, -1], null, { fastener: true, ax: [0, 0, -1] }).g);
  const hookCam = push('05', makePart(mods, 's-hook-35', 'OHC 중앙 캠 브릿지 관절 C_cam (후크 S35)', [0, 0, 0], [1, 0, 0], [0, 0, -1], null, { fastener: true, ax: [0, 0, -1] }).g);
  root.add(ohcArm1, ohcArm2, ohcLink1, ohcLink2, hookV1, hookV2, hookCam);

  let curDeg = 30;
  let lastSol = null;
  function setCrankDeg(deg720, running = false) {
    curDeg = ((deg720 % 720) + 720) % 720;
    const r = solveEngine(curDeg);
    lastSol = r;
    const p = r.pts;
    const zC = ENG.zCrankL1;

    crank1.rotation.z = r.crankRad;
    crank2.rotation.z = r.crankRad;
    placeBarV(coupleBar, p.A1, p.A2, 1, -45, zC);

    piston1.position.set(p.H1[0], p.H1[1], zC);
    setBasis(piston1, [0, 1, 0], [0, 0, -1]);
    piston2.position.set(p.H2[0], p.H2[1], zC);
    setBasis(piston2, [0, 1, 0], [0, 0, -1]);

    placeBarV(rod1, p.B1, p.H1, 2, -20, zC);
    placeBarV(rod2, p.B2, p.H2, 2, -20, zC);
    placeHookV(hookB1, p.B1, 2, zC);
    placeHookV(hookB2, p.B2, 2, zC);
    placeHookV(hookH1, p.H1, 2, zC);
    placeHookV(hookH2, p.H2, 2, zC);

    ohcHub1.rotation.z = r.a1;
    ohcHub2.rotation.z = r.a2;
    placeBarV(ohcArm1, p.S1_v, p.V1, 1, -10);
    placeBarV(ohcArm2, p.S2_v, p.V2, 2, -10);
    placeBarV(ohcLink1, p.V1, p.C_cam, 2, -30);
    placeBarV(ohcLink2, p.V2, p.C_cam, 3, -30);
    placeHookV(hookV1, p.V1, 2);
    placeHookV(hookV2, p.V2, 3);
    placeHookV(hookCam, p.C_cam, 3);

    setLedGlow(ledHandles.spark1, r.spark1);
    setLedGlow(ledHandles.spark2, r.spark2);
    setLedGlow(ledHandles.status, running ? 1 : 0.25);
    return r;
  }

  setCrankDeg(30, false);

  const count = Object.values(order).reduce((s, arr) => s + arr.length, 0);
  const mechSteps = [
    { h: coupleBar, title: '360° 크랭크 커플링 타이밍 바', note: 'DC 모터 #1·#2의 Ø30 휠가이드에 L=5 서포트 크랭크핀 저널과 캡너트를 결합해 80mm 소12 타이밍 바(L1)를 허브 볼트 간섭 없이 360° 동기 회전' },
    { h: rod1, title: '2기통 커넥팅로드 · 피스톤', note: '타이밍 바 ±10 구멍에서 저마찰 ABS 커넥팅로드(L2) → 수직 피스톤(L1)으로 20mm 직선 왕복 변환 (전 S후크 3.20mm 2장 밀착)' },
    { h: ohcLink1, title: '프레임 연동 듀얼 서보 5절 OHC 밸브 브릿지', note: '서보 #1(L1)과 서보 #2(소4 1.6mm 심 · L2)를 Hole A 1볼트 고정 후 5절 폐루프 브릿지로 직결해 720° 4행정 밸브 개폐 연동' },
  ];

  return {
    root, order, count, mechSteps,
    setCrankDeg,
    getState: () => lastSol,
    reset: () => setCrankDeg(30, false),
  };
}
