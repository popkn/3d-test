import * as THREE from 'three';
import { buildServoLab, STAND_PART_IDS } from '../src/servolab/assemble.js';
import { MECHS3, GROUPS3 } from '../src/servolab/mechs3.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'servomech', name: '서보 메커니즘', mods: GROUPS3.length, fnOnly: true };

const DOT = { drive: '🔴', drive2: '🟣', carry: '🟡', out: '🔵', guide: '🟢', sum: '🟠', fix: '⚪' };
const NOTE = { one: ['🔴 서보 1만 돌리면: ', 0], two: ['🟣 서보 2만 돌리면: ', 1] };

export async function makeAdapter(ctx) {
  const lab = await buildServoLab(loadPart, ctx.onProgress, MECHS3, STAND_PART_IDS);
  const first = MECHS3[0];
  let m = lab.select(first.code), phase = 0, at = 0;
  const state = { group: first.group, code: first.code, mode: 'both', a1: 0, a2: 0, auto: true, slow: false, why: true };
  const reframe = () => { if (ctx?.view) { const f = lab.frame(); ctx.view.frame(f.box, f.opts); } };
  // 서보 1개: a1 = 0°에서 시작하는 값 (rev면 각도가 줄어드는 쪽이 앞) · 서보 2개: a1, a2 = 각 범위의 시작부터 잰 값
  const turnOne = (a, dir) => { state.a1 = a; lab.setAngle(m.rev ? m.range[1] - a : m.range[0] + a, m.rev ? -dir : dir); };
  const turnTwo = (d) => { const r = lab.setAngles(d); state.a1 = r.d[0] - m.range[0]; state.a2 = r.d[1] - m.range2[0]; };
  const home = () => { phase = at = 0; if (m.servo2) turnTwo(m.rest); else turnOne(0, 1); };
  const pick = (code) => { m = lab.select(code); state.code = code; state.group = m.group; home(); reframe(); };
  home();
  lab.root.updateMatrixWorld(true);
  const f0 = lab.frame();

  return {
    root: lab.root,
    N: 1,
    rate: 1,
    hasBolts: false,
    fnOnly: true,
    frameOpts: f0.opts,
    full: f0.box,
    count: MECHS3.length,
    mods: GROUPS3.map((g, i) => ({ no: String(i + 1), name: g.name, short: g.name })),
    pose() {},
    setExplode() {},
    setHidden() {},
    stepName: () => `서보로 할 수 있는 움직임 ${MECHS3.length}종`,
    stepShort: () => '서보 메커니즘',
    modOfStep: () => 0,
    focus: () => f0.box.getCenter(new THREE.Vector3()),
    fn: {
      get title() { return m.name; },
      get items() {
        const n = m.servo2 && NOTE[state.mode], bar = (id, label, [lo, hi]) => ({ type: 'bar', id, label, min: 0, max: hi - lo, step: 1, fmt: (x) => `${Math.round(x)}°` });
        return [
          { type: 'seg', id: 'group', label: '종류', wide: true, options: GROUPS3.map((g) => [g.id, g.name]) },
          { type: 'seg', id: 'code', label: '메커니즘', wide: true, options: MECHS3.filter((x) => x.group === state.group).map((x) => [x.code, x.short]) },
          m.servo2 && { type: 'seg', id: 'mode', label: '움직이는 서보', wide: true, options: [['one', '서보 1만'], ['two', '서보 2만'], ['both', '둘 다']] },
          { type: 'note', text: !state.why ? m.use : n ? n[0] + m.only[n[1]] : m.steps.map((s, i) => `${DOT[s.role]} ${i + 1}. ${s.text}`).join(' → ') },
          { type: 'toggles', items: [{ id: 'auto', label: '자동 왕복' }, { id: 'slow', label: '슬로우' }, { id: 'why', label: '원리 보기' }] },
          bar('a1', m.servo2 ? '서보 1 각도' : '서보 각도', m.range),
          m.servo2 && bar('a2', '서보 2 각도', m.range2),
        ].filter(Boolean);
      },
      v: state,
      live: state,
      set(id, val) {
        if (id === 'group') {
          if (val !== state.group) pick(MECHS3.find((x) => x.group === val).code);
          return 'rebuild';
        }
        if (id === 'code') { pick(val); return 'rebuild'; }
        if (id === 'mode') { state.mode = val; state.auto = true; phase = at = 0; return 'rebuild'; }
        if (id === 'a1' || id === 'a2') {
          state.auto = false;
          if (!m.servo2) { turnOne(Number(val), Number(val) < state.a1 ? -1 : 1); return; }
          turnTwo([m.range[0] + (id === 'a1' ? Number(val) : state.a1), m.range2[0] + (id === 'a2' ? Number(val) : state.a2)]);
          return;
        }
        state[id] = val;
        if (id === 'why') { lab.setPrinciple(!!val); reframe(); return 'rebuild'; }
      },
      update(dt) {
        if (!state.auto) return false;
        const k = state.slow ? 1 / 3 : 1;
        if (!m.servo2) {
          phase += dt * 1.5 * k;
          turnOne((0.5 - 0.5 * Math.cos(phase)) * (m.range[1] - m.range[0]), Math.sin(phase) < 0 ? -1 : 1);
        } else if (state.mode === 'both') {
          const path = lab.play();
          at = (at + dt * 24 * k) % path.length;
          const i = Math.floor(at), a = path[i].d, b = path[(i + 1) % path.length].d;
          turnTwo(a.map((x, j) => x + (b[j] - x) * (at - i)));
        } else {
          const j = state.mode === 'one' ? 0 : 1, [lo, hi] = j ? m.range2 : m.range, d = [...m.rest];
          if (!phase) phase = Math.acos(1 - (2 * (m.rest[j] - lo)) / (hi - lo)) || 1e-6;   // 처음 자리에서 출발
          phase += dt * 1.5 * k;
          d[j] = lo + (hi - lo) * (0.5 - 0.5 * Math.cos(phase));
          turnTwo(d);
        }
        return true;
      },
      stats() {
        const stat = lab.getActive().last?.stat || [];
        return [...(m.servo2 ? [['서보 1', `${state.a1.toFixed(0)}°`], ['서보 2', `${state.a2.toFixed(0)}°`]] : [['서보', `${state.a1.toFixed(0)}°`]]), ...stat, ['쓰임', m.use]];
      },
      busy: () => state.auto,
      exit() { state.auto = true; state.slow = false; state.mode = 'both'; pick(first.code); },
    },
  };
}
