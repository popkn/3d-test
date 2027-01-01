// 기본 조립 규칙 검사 (ASSEMBLY_RULES.md 0 · 1 · 2 · 3.1 · 3.2 · 3.3 · 4.2 · 10.7장)
// 1) checkRobot(parts, name): 기본 차체 메인 프레임 2장(경고), 센서 기능 표시(경고), CPU 1개, 모터 수(움직이는 모터 2개 이상) · 연결 자리, 5×13 프레임 · 경첩 수, 없는 부품 · 규격 이름, 배틀 무기 400rpm, 전륜 모터 구동
// 2) checkHoleAlignment(placements, partConnectors, tol): 규칙 4.2 — 부품별 조립 가능 구멍(mountHoles) 외 체결 금지 (볼트 · 너트 · 서포트 나사)
// 3) checkShaftAlignment(placements, tol): 모터 · 서보의 출력축과 허브 중심이 한 줄인지
// 4) checkDynamicCollisions(poses): 규칙 10.7 — 동작·이동 반경 전 구간 3D 충돌(관통) 0건 검증
export const LIMITS = { cpu: 1, motorPerCpu: 6, controlPerCpu: 4, alwaysPerCpu: 2, perDriveBoard: 4, stock: { 'dc-motor-130-rs': 4, 'dc-motor-400-rs': 2, 'motor-drive-set': 1 } };
const DC = new Set(['dc-motor-130-rs', 'dc-motor-130-dual', 'dc-motor-400-rs']);
const WHEELS = new Set(['wheel-80-buggy-set', 'wheel-50-set', 'wheel-set-130', 'wheel-50-v2', 'wheel-buggy-80']);
// 규칙 7.1: 기능에 꼭 필요한 것만 다는 센서 · 입출력 보드
export const IO_BOARDS = new Set(['sensor-touch', 'sensor-ir-tr', 'sensor-sound', 'sensor-color', 'led-board-red-s', 'led-board-green-s', 'led-board-orange-s', 'buzzer-board-s', 'rgb-led-bright', 'melody-board']);
// 규칙 3.1 · 3.2: 가진 수가 적은 부품 — 보통 2~3개, 꼭 필요할 때만 4개. 규칙 전에 설계한 로봇은 예외 (3.1.4 · 3.2.4)
export const SCARCE = {
  usual: 3, max: 4, exempt: new Set(['elephant', 'excavator', 'turtle', 'engine']),
  parts: { 'frame-5x13-pcb': ['5×13 프레임', '3.1'], 'hinge-3x3': ['경첩', '3.2'] },
};
// 규칙 3.3: 이름에 "8×12 PCB"처럼 규격을 적을 때 실제 부품과 같아야 하는 프레임. 4×12 프레임은 없는 부품
const FRAME_SIZE = { 'frame-main-pcb': '8×12', 'frame-main-plastic': '8×12', 'frame-half-pcb': '6×8', 'frame-m-pcb': '4×8', 'frame-5x13-pcb': '5×13', 'frame-big-main': '12×16' };
const NO_SUCH_SIZE = '4×12';
const FASTENER_IDS = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'cap-nut-m3', 's-nut-blue']);
const BOLT_HOLE_TYPES = new Set(['M3', 'H4.2', 'TAP', 'TAP_M3', 'HEXNUT', 'M3_NUT', 'M26']);

// 규칙 3.5: 소5 · 소7 · 소8은 모두 소7이라 부르고 길이(mm)로 구별한다
const S7_LENGTH = { 'frame-s5-pcb': 48, 'frame-s7-pcb': 68, 'frame-s8-pcb': 78, 'frame-s5-plastic': 50, 'frame-s8-plastic': 80 };

// 사용자가 갖고 있지 않은 부품 (규칙 3.3.2). 목록에는 있어도 로봇에 쓰지 않는다
export const NOT_OWNED = new Set(['bt-wireless-board2']);

// catalogIds: 부품 목록 id (Set). 넘기면 목록에 없는 부품도 오류로 잡는다 (규칙 3.3.1)
export function checkRobot(parts, name = '로봇', catalogIds = null) {
  const errors = [], warnings = [];
  // 규칙 3.3: 없는 부품 · 실제와 다른 규격 이름
  const missing = catalogIds ? [...new Set(parts.map((p) => p.pid).filter((pid) => !catalogIds.has(pid)))] : [];
  if (missing.length) errors.push(`${name}: 부품 목록에 없는 부품 ${missing.join(', ')} (규칙 3.3.1)`);
  const notOwned = [...new Set(parts.map((p) => p.pid).filter((pid) => NOT_OWNED.has(pid)))];
  if (notOwned.length) errors.push(`${name}: 갖고 있지 않은 부품 ${notOwned.join(', ')} (규칙 3.3.2)`);
  const wrongSize = new Set();
  for (const p of parts) {
    for (const [, a, b] of String(p.name || '').matchAll(/(\d+) ?[×x] ?(\d+)/g)) {
      const size = `${a}×${b}`, real = FRAME_SIZE[p.pid];
      if (size === NO_SUCH_SIZE || (real && size !== real)) wrongSize.add(`${p.pid} "${p.name}"${real ? ` → ${real}` : ''}`);
    }
  }
  for (const p of parts) {
    const m = String(p.name || '').match(/(?<![가-힣])소 ?([578])(?!\d)(?: (\d+)mm)?/), len = S7_LENGTH[p.pid];
    if (m && (m[1] !== '7' || (len && Number(m[2]) !== len))) errors.push(`${name}: "${p.name}" → 소7 ${len || 'OO'}mm로 적기 (규칙 3.5)`);
  }
  for (const w of wrongSize) errors.push(`${name}: 실제와 다른 규격 이름 ${w} (규칙 3.3.3)`);
  const n = (pid) => parts.filter((p) => p.pid === pid).length;
  // 규칙 0: 창작 로봇 기본 차체 = 메인 프레임 2장 이어 붙이기 (빅 메인도 허용 → 경고만)
  const mains = n('frame-main-pcb') + n('frame-main-plastic'), big = n('frame-big-main');
  const joiners = n('frame-mid-pcb') + n('frame-option-pcb');
  if (mains < 2 && big === 0) warnings.push(`${name}: 메인 프레임 ${mains}장 — 기본 차체는 메인 프레임 2장을 이어 붙인 판 (규칙 0.1)`);
  if (mains >= 2 && joiners === 0) warnings.push(`${name}: 메인 프레임 ${mains}장을 잇는 이음 판(중프레임 PCB 1장 또는 옵션프레임 PCB 2장)이 없음 (규칙 0.7)`);
  const cpu = n('cpu-board-8m'), drive = n('motor-drive-set');
  // 규칙 7.1.2: 센서 · 입출력 보드는 쓰는 기능(use)을 한 줄로 적어야 함 — 없으면 쓸데없는 부품으로 보고 경고
  const unused = parts.filter((p) => IO_BOARDS.has(p.pid) && !String(p.use || '').trim());
  if (unused.length) warnings.push(`${name}: 기능(use)이 없는 센서 · 입출력 보드 ${unused.length}개 (${[...new Set(unused.map((p) => p.pid))].join(', ')}) — 꼭 필요한 것만 달기 (규칙 7.1)`);
  // 규칙 7.1.1a: 센서를 장식 · 디자인 용도로 쓰지 않는다 (오류)
  const DECOR = /장식|디자인|꾸밈|무늬|얼굴|눈 ?모양|decor|design/i;
  for (const p of parts) if (p.pid.startsWith('sensor-') && DECOR.test(String(p.use || ''))) errors.push(`${name}: ${p.pid} — 센서를 장식 · 디자인 용도로 쓰지 않음: "${p.use}" (규칙 7.1.1a)`);
  const motors = parts.filter((p) => DC.has(p.pid));
  const wheels = parts.filter((p) => WHEELS.has(p.pid) && p.role !== 'idler');
  if (cpu !== 1) errors.push(`${name}: CPU 보드 ${cpu}개 — 로봇 1대당 1개 (규칙 1.1)`);
  for (const [pid, max] of Object.entries(LIMITS.stock)) if (n(pid) > max) errors.push(`${name}: ${pid} ${n(pid)}개 — 키트 수량 ${max}개 초과 (규칙 2.3)`);
  if (!SCARCE.exempt.has(name)) {
    for (const [pid, [label, rule]] of Object.entries(SCARCE.parts)) {
      const k = n(pid);
      if (k > SCARCE.max) errors.push(`${name}: ${label} ${k}개 — 최대 ${SCARCE.max}개 (규칙 ${rule})`);
      else if (k > SCARCE.usual) warnings.push(`${name}: ${label} ${k}개 — 보통 2~3개, 꼭 필요할 때만 4개 (규칙 ${rule})`);
    }
  }
  const weapon = motors.filter((m) => m.role === 'weapon');
  for (const m of weapon) if (m.pid !== 'dc-motor-400-rs') errors.push(`${name}: ${m.name || m.pid} — 배틀 무기는 400 rpm 모터에 장착 (규칙 2.4.1)`);
  // 규칙 2.5: 모든 바퀴는 모터 직접 구동 필수 (헛바퀴 금지)
  const nonWeaponMotors = motors.length - weapon.length;
  if (wheels.length > 0 && nonWeaponMotors < wheels.length) {
    errors.push(`${name}: 바퀴 ${wheels.length}개 대비 구동 DC 모터 ${nonWeaponMotors}개 — 모든 바퀴는 모터 구동 필수, 헛바퀴 금지 (규칙 2.5)`);
  }
  const always = motors.filter((m) => m.role === 'always' || m.role === 'weapon').length;
  const control = motors.length - always;
  // 규칙 2.6: DC 모터는 세지 않다 — 로봇을 움직이는 모터는 2개 이상 (무기 · 늘 도는 가벼운 장치는 세지 않음)
  if (control === 1) errors.push(`${name}: 로봇을 움직이는 DC 모터 1개 — 힘이 모자라므로 2개 이상 (규칙 2.6)`);
  // 계속 회전 자리 2개를 넘친 것은 조작 자리를 쓴다고 본다
  const alwaysOnCpu = Math.min(always, LIMITS.alwaysPerCpu);
  const controlNeed = control + (always - alwaysOnCpu);
  const controlCap = LIMITS.controlPerCpu + drive * LIMITS.perDriveBoard;
  if (controlNeed > controlCap) errors.push(`${name}: 조작 모터 ${controlNeed}개 — 연결 가능 ${controlCap}개 (CPU 4${drive ? ` + 확장 보드 ${drive * 4}` : ''}) (규칙 2.1 · 2.2)`);
  if (drive && controlNeed <= LIMITS.controlPerCpu) warnings.push(`${name}: 확장 보드가 없어도 모터를 모두 연결할 수 있음`);
  const summary = `CPU ${cpu} · DC 모터 ${motors.length} (조작 ${control} · 계속 회전 ${always})${wheels.length ? ` · 바퀴 ${wheels.length}(전원 구동)` : ''}${drive ? ` · 확장 보드 ${drive}` : ''}`;
  return { errors, warnings, summary };
}

// 규칙 0.8: 메인 프레임 인쇄 구멍 이름(A~I 줄 · 1~13 열) → frame-main-pcb 로컬 좌표 { x, z } (윗면 y = 1.6)
export const MAIN_FRAME_COLS = [-55, -45, -35, -25, -15, -5, 0, 5, 15, 25, 35, 45, 55];
export const MAIN_FRAME_ROWS = [-35, -25, -15, -5, 0, 5, 15, 25, 35];
export function mainFrameHole(label) {
  const m = /^([A-I])(\d{1,2})$/.exec(String(label).trim().toUpperCase());
  const col = m ? Number(m[2]) : 0;
  if (!m || col < 1 || col > 13) throw new Error(`메인 프레임 구멍 이름 오류: ${label} (A~I + 1~13)`);
  return { x: MAIN_FRAME_COLS[col - 1], y: 1.6, z: MAIN_FRAME_ROWS[m[1].charCodeAt(0) - 65] };
}
// 규칙 0.3: 2장 차체에서 두 메인 프레임 중심 간격 (z 방향, 긴 변끼리 나란히)
export const MAIN_FRAME_PAIR_PITCH = 80;

// 로컬 커넥터 좌표를 월드 좌표로 변환 (o + xdir*px + up*py + zdir*pz)
function partBasis(a) {
  const up = a.up || [0, 1, 0];
  let xd = a.xdir || null;
  if (!xd) {
    const ref = Math.abs(up[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0];
    // xd = ref x up
    const cx = ref[1] * up[2] - ref[2] * up[1];
    const cy = ref[2] * up[0] - ref[0] * up[2];
    const cz = ref[0] * up[1] - ref[1] * up[0];
    const len = Math.hypot(cx, cy, cz) || 1;
    xd = [cx / len, cy / len, cz / len];
  }
  const zd = [
    xd[1] * up[2] - xd[2] * up[1],
    xd[2] * up[0] - xd[0] * up[2],
    xd[0] * up[1] - xd[1] * up[0],
  ];
  return { xd, up, zd };
}

function worldHolesOf(a, connMap) {
  const def = connMap?.[a.id];
  if (!def) return null;
  const holes = (def.c || []).filter((pt) => BOLT_HOLE_TYPES.has(pt.t));
  if (!holes.length) return [];
  const o = a.o || [a.c[0], a.c[1] - (a.z?.[1] || 0) / 2, a.c[2]];
  const { xd, up, zd } = partBasis(a);
  // 연결점 좌표는 off만큼 밀려 있다 (L자 · 모터프레임: 모델 원점 = 꺾인 모서리) → 모델 좌표 = p - off
  const off = def.off || [0, 0, 0];
  // 접힌 경첩: +X 쪽 날개의 구멍은 핀(0, 3)을 축으로 bend°만큼 돌아가 있다
  const bend = a.bend ? a.bend * Math.PI / 180 : 0, cb = Math.cos(bend), sb = Math.sin(bend);
  return holes.map((pt) => {
    let px = pt.p[0] - off[0], py = pt.p[1] - off[1];
    const pz = pt.p[2] - off[2];
    if (bend && px > 0) [px, py] = [px * cb - (py - 3) * sb, 3 + px * sb + (py - 3) * cb];
    return [
      o[0] + xd[0] * px + up[0] * py + zd[0] * pz,
      o[1] + xd[1] * px + up[1] * py + zd[1] * pz,
      o[2] + xd[2] * px + up[2] * py + zd[2] * pz,
    ];
  });
}

// 비스듬히 놓인 부품 · 볼트(경사 장갑)는 축 방향 상자(AABB)가 실제보다 커서, 부품 좌표로 다시 본다
const tilted = (v) => !!v && Math.max(...v.map(Math.abs)) < 0.999;
function axisDistance(b, h) {
  const l = Math.hypot(...b.up), d = [0, 1, 2].map((i) => h[i] - b.c[i]);
  const t = d.reduce((m, v, i) => m + v * b.up[i] / l, 0);
  return Math.hypot(...d.map((v, i) => v - t * b.up[i] / l));
}
const L_FRAME = /^l-frame-\d+x\d+$/;
function outsideRealShape(b, s, connMap) {
  if (L_FRAME.test(s.id) && s.o) {   // 90° L자는 두 다리만 있고 그 사이는 비어 있다. 원점 = 모서리, 다리 두께 1 mm
    const { xd, up } = partBasis(s), half = (b.id === 'bolt-m3x10' ? 5 : 3) + 2;
    const at = (v) => v[0] * (b.c[0] - s.o[0]) + v[1] * (b.c[1] - s.o[1]) + v[2] * (b.c[2] - s.o[2]);
    if (Math.abs(at(xd)) > half - 1e-6 && Math.abs(at(up)) > half - 1e-6) return true;
  }
  if (WHEELS.has(s.id)) {   // 바퀴는 둥글다 (축은 데이터의 axis, 없으면 X)
    const r = [0, 1, 2].filter((i) => i !== (s.axis ?? 0));
    return Math.hypot(...r.map((i) => b.c[i] - s.c[i])) > Math.max(...r.map((i) => s.z[i])) / 2 + 1;
  }
  if (s.id === 'tire-50') {   // 타이어 안은 비어 있다 (입구 Ø45). 축 = 가장 얇은 쪽
    const k = s.z.indexOf(Math.min(...s.z)), r = Math.hypot(...[0, 1, 2].filter((i) => i !== k).map((i) => b.c[i] - s.c[i]));
    if (r < 22.5 - 3.5) return true;
  }
  if (s.id === 'wheel-guide-40-yellow' && s.o && s.up) {   // Ø40은 허브가 판의 아래쪽(−up). 판과 나란한 볼트가 판 뒤, 허브 바깥에 있으면 빈 곳이다
    const d = [0, 1, 2].map((i) => b.c[i] - s.o[i]), h = d[0] * s.up[0] + d[1] * s.up[1] + d[2] * s.up[2];
    const bu = b.up || [0, 1, 2].map((i) => (i === (b.axis ?? 1) ? 1 : 0));
    if (Math.abs(bu[0] * s.up[0] + bu[1] * s.up[1] + bu[2] * s.up[2]) < 0.01 && h < -3 && Math.sqrt(Math.max(0, d[0] ** 2 + d[1] ** 2 + d[2] ** 2 - h * h)) > 5 + 6) return true;
  }
  if (s.id === 'caterpillar-wheel-guide' && s.o && s.up) {   // 궤도 휠가이드는 층마다 굵기가 다르다 [여기까지의 높이, 반지름]. 볼트가 차지하는 높이에서 가장 굵은 곳보다 바깥이면 빈 곳이다
    const d = [0, 1, 2].map((i) => b.c[i] - s.o[i]), h = d[0] * s.up[0] + d[1] * s.up[1] + d[2] * s.up[2];
    const half = { 'bolt-m3x6': 3.8, 'bolt-m3x10': 5.8 }[b.id] ?? 1.2;
    let r = 0, lo = 0;
    for (const [hi, q] of [[3, 15], [4.5, 15], [15, 10.7], [19, 12], [20, 12], [26, 6.5]]) { if (h + half > lo && h - half < hi) r = Math.max(r, q); lo = hi; }
    if (Math.sqrt(Math.max(0, d[0] ** 2 + d[1] ** 2 + d[2] ** 2 - h * h)) > r + 3.4) return true;
  }
  const size = connMap?.[s.id]?.size;
  // 휠가이드: 판은 2.7 mm뿐이고 그 뒤는 가는 허브(반지름 5)라, 판 뒤쪽 허브 바깥은 빈 곳이다
  if (s.id.startsWith('wheel-guide-30') && s.o && s.up) {
    const d = [0, 1, 2].map((i) => b.c[i] - s.o[i]);
    const h = d[0] * s.up[0] + d[1] * s.up[1] + d[2] * s.up[2];
    if (h > 2.7 + (b.id === 'nut-m3' ? 2.4 : 4) && Math.sqrt(Math.max(0, d[0] ** 2 + d[1] ** 2 + d[2] ** 2 - h * h)) > 5 + 4) return true;
  }
  if ((!tilted(s.up) && !tilted(s.xdir)) || s.bend || !size || !s.o) return false;
  const { xd, up, zd } = partBasis(s), off = connMap[s.id].off || [0, 0, 0];
  const d = [0, 1, 2].map((i) => b.c[i] - s.o[i]);
  const dot = (v) => v[0] * d[0] + v[1] * d[1] + v[2] * d[2];
  // 볼트가 판의 수직 방향으로 차지하는 반 길이: 가운데가 판 밖이어도 몸통은 판을 지난다. 판과 나란한 볼트는 굵기(반지름 1.5)만 남는다
  const bu = b.up || [0, 1, 2].map((i) => (i === (b.axis ?? 1) ? 1 : 0)), across = Math.min(1, Math.abs(bu[0] * up[0] + bu[1] * up[1] + bu[2] * up[2]) / Math.hypot(...bu));
  const half = (b.id === 'bolt-m3x10' ? 5 : 3) * across + 1.5 * Math.sqrt(1 - across * across);
  return Math.abs(dot(xd) + off[0]) > size[0] / 2 + 1 || Math.abs(dot(zd) + off[2]) > size[2] / 2 + 1
    || dot(up) + off[1] < -half - 1 || dot(up) + off[1] > size[1] + half + 1;
}

// 규칙 4.2: 서포트의 수나사도 볼트처럼 판의 실제 구멍을 지나야 한다. 나사는 몸통 끝(o + up × 길이)에서 up 쪽으로 6 mm 나온다
const STUD = 6;
const PLATE = /^(frame|battle|pc-frame)-/;
function checkSpacerStuds(placements, structs, holeCache, connMap, tol) {
  const errors = [];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const plates = structs.filter((s) => PLATE.test(s.id) && s.o && connMap?.[s.id]?.size && holeCache.get(s)?.length);
  for (const b of placements) {
    if (b.id !== 'support-spacer' || !b.o || !b.up || !b.length) continue;
    const l = Math.hypot(...b.up), u = b.up.map((v) => v / l);
    const base = b.o.map((v, i) => v + u[i] * b.length);
    for (const s of plates) {
      const { xd, up, zd } = partBasis(s), { size, off = [0, 0, 0] } = connMap[s.id];
      if (Math.abs(dot(u, up)) < 0.99) continue;
      const d = base.map((v, i) => v - s.o[i]);
      if (Math.abs(dot(d, xd) + off[0]) > size[0] / 2 || Math.abs(dot(d, zd) + off[2]) > size[2] / 2) continue;
      const y = dot(d, up), tip = y + STUD * Math.sign(dot(u, up));
      if (Math.max(y, tip) < 0.3 || Math.min(y, tip) > size[1] - 0.3) continue;   // 나사가 판을 지나지 않음
      const best = Math.min(...holeCache.get(s).map((h) => axisDistance({ c: base, up: u }, h)));
      if (best > tol) errors.push(`규칙 4.2 위반: '${b.n}'의 나사가 '${s.n}'(${s.id})의 구멍 없는 위치를 지남 (최근접 구멍 오차 ${best.toFixed(1)} mm)`);
    }
  }
  return errors;
}

// 규칙 4.2: 모든 볼트·너트·캡너트는 겹치는 구조 부품의 실제 조립 가능 구멍(mountHoles)에만 체결되어야 한다
export function checkHoleAlignment(placements, connMap, tol = 1.8) {
  const errors = [];
  const structs = placements.filter((a) => !a.fastener && !FASTENER_IDS.has(a.id) && a.id !== 'support-spacer' && a.id !== 's-hook-35');
  const bolts = placements.filter((a) => (a.fastener || FASTENER_IDS.has(a.id)) && a.id !== 'bolt-m26x10');
  const holeCache = new Map();
  for (const s of structs) holeCache.set(s, worldHolesOf(s, connMap));

  for (const b of bolts) {
    const [bx, by, bz] = b.c;
    const ax = b.axis ?? 1; // 0=X, 1=Y, 2=Z
    for (const s of structs) {
      const [sx, sy, sz] = s.c;
      const [wx, wy, wz] = s.z || [0, 0, 0];
      // 볼트 중심이 구조 부품의 AABB(여유 1 mm) 안에 들어가는지 검사
      if (Math.abs(bx - sx) > wx / 2 + 1 || Math.abs(by - sy) > wy / 2 + 1 || Math.abs(bz - sz) > wz / 2 + 1) continue;
      const wh = holeCache.get(s);
      if (!wh) continue;
      if (outsideRealShape(b, s, connMap)) continue;
      if (wh.length === 0) {
        errors.push(`규칙 4.2 위반: '${s.n}'(${s.id})은 볼트 체결 구멍이 없는 부품인데 '${b.n}'(${b.id})가 배치됨`);
        continue;
      }
      // 볼트 축에 수직인 평면(2D) 거리로 가장 가까운 실제 구멍 검사
      let best = Infinity;
      for (const h of wh) {
        const d2 = tilted(b.up) ? axisDistance(b, h)
          : ax === 0 ? Math.hypot(by - h[1], bz - h[2])
          : ax === 1 ? Math.hypot(bx - h[0], bz - h[2])
            : Math.hypot(bx - h[0], by - h[1]);
        if (d2 < best) best = d2;
      }
      if (best > tol) {
        errors.push(`규칙 4.2 위반: '${b.n}'(${b.id})가 '${s.n}'(${s.id})의 구멍 없는 위치에 체결됨 (최근접 구멍 오차 ${best.toFixed(1)} mm)`);
      }
    }
  }
  errors.push(...checkSpacerStuds(placements, structs, holeCache, connMap, tol));
  return { errors, ok: errors.length === 0 };
}

// 규칙 10.7: 동작·이동 반경 전 구간 3D AABB 충돌 검사
// poses: [{ label, moving: [{ name, min:[x,y,z], max:[x,y,z] }], targets: [{ name, min:[x,y,z], max:[x,y,z] }] }]
export function checkDynamicCollisions(poses, margin = 0.2) {
  const errors = [];
  for (const pose of poses) {
    for (const m of pose.moving) {
      for (const t of pose.targets) {
        if (m.name === t.name) continue;
        const ox = Math.min(m.max[0], t.max[0]) - Math.max(m.min[0], t.min[0]);
        const oy = Math.min(m.max[1], t.max[1]) - Math.max(m.min[1], t.min[1]);
        const oz = Math.min(m.max[2], t.max[2]) - Math.max(m.min[2], t.min[2]);
        if (ox > margin && oy > margin && oz > margin) {
          errors.push(`규칙 10.7 위반 [${pose.label}]: 가동부 '${m.name}'와 '${t.name}'가 이동 반경에서 충돌 (겹침 ${ox.toFixed(1)}×${oy.toFixed(1)}×${oz.toFixed(1)} mm)`);
        }
      }
    }
  }
  return { errors, ok: errors.length === 0 };
}

// 모터 · 서보의 출력축과 거기 끼운 허브(휠가이드 · 바퀴)의 중심이 한 줄인지. 몸통을 반대로 놓아도 귀 구멍은 맞아서 구멍 검사로는 걸리지 않는다
const SHAFT_X = -10, SHAFT_TOP = 37, HUB_IDS = /^wheel-(guide-|50-|80-|set-)/;      // 모델 좌표의 출력축 자리 (src/kit/motorCase.js)
// 바퀴는 데이터에 적힌 중심(c)이 아니라 실제로 그려지는 모델의 중심(기준점 o에서 up으로 h)을 잰다. c만 보면 기준점을 잘못 놓은 바퀴를 놓친다
// seat = 가운데 볼트의 머리가 앉는 자리 (바퀴 가운데에서 바깥쪽으로)
const WHEEL_HUB = { 'wheel-80-buggy-set': { h: 40, seat: -5 }, 'wheel-buggy-80': { h: 40, seat: -5 }, 'wheel-50-set': { h: 25, seat: 7 }, 'wheel-50-v2': { h: 25, seat: 7 } };
const hubCenter = (a) => (WHEEL_HUB[a.id] && a.o && a.up ? a.o.map((v, i) => v + WHEEL_HUB[a.id].h * a.up[i]) : a.c);
export function checkShaftAlignment(placements, tol = 0.5) {
  const errors = [], sub = (a, b) => a.map((v, i) => v - b[i]), dot = (a, b) => a.reduce((s, v, i) => s + v * b[i], 0);
  const hubs = placements.filter((a) => HUB_IDS.test(a.id) && a.c);
  for (const m of placements) {
    if (!/^(servo-digital|dc-motor-)/.test(m.id) || !m.o || !m.xdir || !m.up) continue;
    const top = m.o.map((v, i) => v + SHAFT_X * m.xdir[i] + SHAFT_TOP * m.up[i]);
    let near = null;
    for (const h of hubs) {
      const d = sub(hubCenter(h), top), along = dot(d, m.up), off = Math.sqrt(Math.max(0, dot(d, d) - along * along));
      if (Math.abs(along) < 15 && off < 30 && (!near || off < near.off)) near = { off, name: h.n };
    }
    if (near && near.off > tol) errors.push(`출력축 어긋남: '${m.n}'(${m.id})의 축이 '${near.name}'의 중심에서 ${near.off.toFixed(1)} mm 떨어짐 (몸통을 반대로 놓았는지 확인)`);
  }
  return { errors, ok: errors.length === 0 };
}

// 규칙 5.3.2: 바퀴의 가운데 볼트(2.6×10)가 바퀴와 한 줄이고 머리가 허브에 앉는지. 떠 있는 볼트를 찾는다
export function checkWheelBolt(placements) {
  const warnings = [], sub = (a, b) => a.map((v, i) => v - b[i]), dot = (a, b) => a.reduce((s, v, i) => s + v * b[i], 0);
  const bolts = placements.filter((a) => a.id === 'bolt-m26x10' && a.o && a.up);
  for (const w of placements) {
    const hub = WHEEL_HUB[w.id];
    if (!hub || !w.o || !w.up) continue;
    const c = hubCenter(w);
    for (const b of bolts) {
      if (Math.abs(dot(b.up, w.up)) > 0.1) continue;                  // 바퀴 축과 나란한 볼트만
      const d = sub(b.o.map((v, i) => v + 10 * b.up[i]), c), along = dot(d, b.up), off = Math.sqrt(Math.max(0, dot(d, d) - along * along));
      if (off > 12 || Math.abs(along) > 25) continue;
      if (off > 0.5) warnings.push(`'${b.n}'이(가) '${w.n}'의 가운데에서 ${off.toFixed(1)} mm 벗어남 (규칙 5.3.2)`);
      if (Math.abs(along - hub.seat) > 0.6) warnings.push(`'${b.n}'의 머리가 '${w.n}'의 허브에서 ${Math.abs(along - hub.seat).toFixed(1)} mm 떠 있음 (규칙 5.3.2)`);
    }
  }
  return { warnings, ok: warnings.length === 0 };
}

// 규칙 2.7: 축(shaft-75)은 프레임 구멍에 들어가지 않는다. 축이 판 · L자 · 모터프레임을 지나면 알린다
const AXLE_FRAME = /^(frame-|l-frame-|motor-frame-|nut-frame-|pc-frame-|hinge-)/;
export function checkAxleThroughFrame(placements, connMap) {
  const warnings = [];
  const frames = placements.filter((a) => AXLE_FRAME.test(a.id) && a.c && a.z);
  for (const s of placements) {
    if (s.id !== 'shaft-75' || !s.c || !s.z) continue;
    const ax = s.z.indexOf(Math.max(...s.z)), side = [0, 1, 2].filter((i) => i !== ax);
    for (const f of frames) {
      if (Math.abs(f.c[ax] - s.c[ax]) > (f.z[ax] + s.z[ax]) / 2) continue;
      const straight = !tilted(f.xdir) && !tilted(f.up);   // 비스듬한 판은 상자가 실제보다 커서 구멍으로만 본다
      const flat = straight && f.z[ax] <= 2.5 && side.every((i) => Math.abs(f.c[i] - s.c[i]) < f.z[i] / 2);
      const hole = (worldHolesOf(f, connMap) || []).some((h) => Math.hypot(...side.map((i) => h[i] - s.c[i])) < 1.6 && Math.abs(h[ax] - s.c[ax]) < s.z[ax] / 2);
      if (flat || hole) warnings.push(`'${s.n}'이(가) '${f.n}'(${f.id})을(를) 지남 — 축은 프레임 구멍에 들어가지 않으므로 축가이드에 끼우기 (규칙 2.7)`);
    }
  }
  return { warnings, ok: warnings.length === 0 };
}
