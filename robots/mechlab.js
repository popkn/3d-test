import * as THREE from 'three';
import { buildServoLab, SERVOLAB_PART_IDS } from '../src/servolab/assemble.js';
import { MECHS, GROUPS } from '../src/servolab/mechs.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'mechlab', name: '손 서보 메커니즘', mods: GROUPS.length, fnOnly: true };

const DOT = { drive: '🔴', carry: '🟡', out: '🔵', guide: '🟢', share: '🟣', fix: '⚪' };

export async function makeAdapter(ctx) {
  const lab = await buildServoLab(loadPart, ctx.onProgress);
  const first = MECHS[0];
  lab.select(first.code);
  lab.root.updateMatrixWorld(true);
  const f0 = lab.frame();
  const state = { group: first.group, code: first.code, turn: 0, auto: true, slow: false, why: true };
  let m = first, phase = 0;
  const reframe = () => { if (ctx?.view) { const f = lab.frame(); ctx.view.frame(f.box, f.opts); } };
  // 서보 각도는 0°에서 시작하는 값으로 보여 준다 (rev: 각도가 줄어드는 쪽이 앞으로 가는 메커니즘)
  const toDeg = (turn) => (m.rev ? m.range[1] - turn : m.range[0] + turn);
  const apply = (turn, dir) => { state.turn = turn; lab.setAngle(toDeg(turn), m.rev ? -dir : dir); };
  const pick = (code) => {
    m = lab.select(code);
    state.code = code;
    state.group = m.group;
    phase = 0;
    apply(0, 1);
    reframe();
  };
  apply(0, 1);

  const ad = {
    root: lab.root,
    N: 1,
    rate: 1,
    hasBolts: false,
    fnOnly: true,
    frameOpts: f0.opts,
    full: f0.box,
    count: MECHS.length,
    mods: GROUPS.map((g, i) => ({ no: String(i + 1), name: g.name, short: g.name })),
    pose() {},
    setExplode() {},
    setHidden() {},
    stepName: () => `손 동작 메커니즘 (서보 1개) ${MECHS.length}종`,
    stepShort: () => '손 서보 메커니즘',
    modOfStep: () => 0,
    focus: () => f0.box.getCenter(new THREE.Vector3()),
  };

  ad.fn = {
    get title() { return m.name; },
    get items() {
      const span = m.range[1] - m.range[0];
      return [
        { type: 'seg', id: 'group', label: '종류', wide: true, options: GROUPS.map((g) => [g.id, g.name]) },
        { type: 'seg', id: 'code', label: '메커니즘', wide: true, options: MECHS.filter((x) => x.group === state.group).map((x) => [x.code, x.short]) },
        { type: 'note', text: state.why ? m.steps.map((s, i) => `${DOT[s.role]} ${i + 1}. ${s.text}`).join(' → ') : m.use },
        { type: 'toggles', items: [{ id: 'auto', label: '자동 왕복' }, { id: 'slow', label: '슬로우' }, { id: 'why', label: '원리 보기' }] },
        { type: 'bar', id: 'turn', label: '서보 각도', min: 0, max: span, step: 1, fmt: (x) => `${Math.round(x)}°` },
      ];
    },
    v: state,
    live: state,
    set(id, val) {
      if (id === 'group') {
        if (val !== state.group) pick(MECHS.find((x) => x.group === val).code);
        return 'rebuild';
      }
      if (id === 'code') { pick(val); return 'rebuild'; }
      if (id === 'turn') {
        state.auto = false;
        apply(Number(val), Number(val) < state.turn ? -1 : 1);
        return;
      }
      state[id] = val;
      if (id === 'why') { lab.setPrinciple(!!val); reframe(); return 'rebuild'; }
    },
    update(dt) {
      if (!state.auto) return false;
      phase += dt * (state.slow ? 0.5 : 1.5);
      apply((0.5 - 0.5 * Math.cos(phase)) * (m.range[1] - m.range[0]), Math.sin(phase) < 0 ? -1 : 1);
      return true;
    },
    stats() {
      const { last } = lab.getActive();
      return [['서보', `${state.turn.toFixed(0)}°`], ...(last?.stat || []), ['쓰임', m.use]];
    },
    busy: () => state.auto,
    exit() { state.auto = true; state.slow = false; pick(first.code); },
  };
  return ad;
}
