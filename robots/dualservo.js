import * as THREE from 'three';
import { buildServoLab, SERVOLAB_PART_IDS } from '../src/servolab/assemble.js';
import { MECHS2, GROUPS2 } from '../src/servolab/mechs2.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'dualservo', name: '손 서보 2개 메커니즘', mods: GROUPS2.length, fnOnly: true };

const DOT = { drive: '🔴', drive2: '🟣', carry: '🟡', out: '🔵', guide: '🟢', sum: '🟠', fix: '⚪' };

export async function makeAdapter(ctx) {
  const lab = await buildServoLab(loadPart, ctx.onProgress, MECHS2);
  const first = MECHS2[0];
  lab.select(first.code);
  lab.root.updateMatrixWorld(true);
  const f0 = lab.frame();
  const state = { group: first.group, code: first.code, mode: 'both', a1: 0, a2: 0, auto: true, slow: false, why: true };
  let m = first, phase = 0, at = 0;
  const reframe = () => { if (ctx?.view) { const f = lab.frame(); ctx.view.frame(f.box, f.opts); } };
  const apply = (d) => { const r = lab.setAngles(d); state.a1 = r.d[0] - m.range[0]; state.a2 = r.d[1] - m.range2[0]; return r; };
  const pick = (code) => {
    m = lab.select(code);
    state.code = code;
    state.group = m.group;
    phase = at = 0;
    apply(m.rest);
    reframe();
  };
  apply(m.rest);

  const ad = {
    root: lab.root,
    N: 1,
    rate: 1,
    hasBolts: false,
    fnOnly: true,
    frameOpts: f0.opts,
    full: f0.box,
    count: MECHS2.length,
    mods: GROUPS2.map((g, i) => ({ no: String(i + 1), name: g.name, short: g.name })),
    pose() {},
    setExplode() {},
    setHidden() {},
    stepName: () => `손 동작 메커니즘 (서보 2개) ${MECHS2.length}종`,
    stepShort: () => '손 서보 2개 메커니즘',
    modOfStep: () => 0,
    focus: () => f0.box.getCenter(new THREE.Vector3()),
  };

  const NOTE = { one: ['🔴 서보 1만 돌리면: ', 0], two: ['🟣 서보 2만 돌리면: ', 1] };
  ad.fn = {
    get title() { return m.name; },
    get items() {
      const n = NOTE[state.mode];
      return [
        { type: 'seg', id: 'group', label: '종류', wide: true, options: GROUPS2.map((g) => [g.id, g.name]) },
        { type: 'seg', id: 'code', label: '메커니즘', wide: true, options: MECHS2.filter((x) => x.group === state.group).map((x) => [x.code, x.short]) },
        { type: 'seg', id: 'mode', label: '움직이는 서보', wide: true, options: [['one', '서보 1만'], ['two', '서보 2만'], ['both', '둘 다']] },
        { type: 'note', text: !state.why ? m.use : n ? n[0] + m.only[n[1]] : m.steps.map((s, i) => `${DOT[s.role]} ${i + 1}. ${s.text}`).join(' → ') },
        { type: 'toggles', items: [{ id: 'auto', label: '자동 왕복' }, { id: 'slow', label: '슬로우' }, { id: 'why', label: '원리 보기' }] },
        { type: 'bar', id: 'a1', label: '서보 1 각도', min: 0, max: m.range[1] - m.range[0], step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'a2', label: '서보 2 각도', min: 0, max: m.range2[1] - m.range2[0], step: 1, fmt: (x) => `${Math.round(x)}°` },
      ];
    },
    v: state,
    live: state,
    set(id, val) {
      if (id === 'group') {
        if (val !== state.group) pick(MECHS2.find((x) => x.group === val).code);
        return 'rebuild';
      }
      if (id === 'code') { pick(val); return 'rebuild'; }
      if (id === 'mode') { state.mode = val; state.auto = true; phase = at = 0; return 'rebuild'; }
      if (id === 'a1' || id === 'a2') {
        state.auto = false;
        const d = [m.range[0] + state.a1, m.range2[0] + state.a2];
        d[id === 'a1' ? 0 : 1] = Number(val) + (id === 'a1' ? m.range[0] : m.range2[0]);
        apply(d);
        return;
      }
      state[id] = val;
      if (id === 'why') { lab.setPrinciple(!!val); reframe(); return 'rebuild'; }
    },
    update(dt) {
      if (!state.auto) return false;
      const k = state.slow ? 1 / 3 : 1;
      if (state.mode === 'both') {
        const path = lab.play();
        at = (at + dt * 24 * k) % path.length;
        const i = Math.floor(at), f = at - i, a = path[i].d, b = path[(i + 1) % path.length].d;
        apply(a.map((x, j) => x + (b[j] - x) * f));
      } else {
        // 나머지 서보는 처음 자리에 두고 하나만 왔다 갔다. 처음 자리에서 출발한다
        const j = state.mode === 'one' ? 0 : 1, [lo, hi] = j ? m.range2 : m.range;
        if (!phase) phase = Math.acos(1 - (2 * (m.rest[j] - lo)) / (hi - lo)) || 1e-6;
        phase += dt * 1.5 * k;
        const d = [...m.rest];
        d[j] = lo + (hi - lo) * (0.5 - 0.5 * Math.cos(phase));
        apply(d);
      }
      return true;
    },
    stats() {
      const { last } = lab.getActive();
      return [['서보 1', `${state.a1.toFixed(0)}°`], ['서보 2', `${state.a2.toFixed(0)}°`], ...(last?.stat || []), ['쓰임', m.use]];
    },
    busy: () => state.auto,
    exit() { state.auto = true; state.slow = false; state.mode = 'both'; pick(first.code); },
  };
  return ad;
}
