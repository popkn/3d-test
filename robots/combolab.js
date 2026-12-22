import * as THREE from 'three';
import { buildCombo, stepsText } from '../src/combo/build.js';
import { MECHS, GROUPS } from '../src/combo/mechs.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'combolab', name: '모터 + 서보 메커니즘', mods: GROUPS.length, fnOnly: true };

export async function makeAdapter(ctx) {
  const lab = await buildCombo(loadPart, ctx.onProgress);
  let m = lab.select(MECHS[0].code), t = 0, act = {}, say = '';
  const state = { servos: String(m.servos), code: m.code, auto: true, slow: false, why: true, spin: true };
  const servos = () => Object.entries(m.drives).filter(([, d]) => d.type === 'servo');
  const f0 = lab.frame();
  const reframe = () => { if (ctx?.view) { const f = lab.frame(); ctx.view.frame(f.box, f.opts); } };
  // 서보 조절바는 0°에서 시작하는 값으로 보여 준다
  const sync = () => { for (const [n, d] of servos()) state[n] = act[n] - d.range[0]; };
  const play = () => { const f = lab.showDemo(t); act = { ...f.act }; say = f.say || ''; sync(); };
  const hold = () => lab.show({ act, obj: null }, null);
  const pick = (code) => { m = lab.select(code); state.code = code; state.servos = String(m.servos); state.auto = true; t = 0; play(); reframe(); };
  play();

  const ad = {
    root: lab.root, N: 1, rate: 1, hasBolts: false, fnOnly: true,
    full: f0.box, frameOpts: f0.opts, count: MECHS.length,
    mods: GROUPS.map(([n, name]) => ({ no: String(n), name, short: name })),
    pose() {}, setExplode() {}, setHidden() {},
    stepName: () => `모터와 서보를 함께 쓰는 메커니즘 ${MECHS.length}종`,
    stepShort: () => '모터 + 서보 메커니즘',
    modOfStep: () => 0,
    focus: () => f0.box.getCenter(new THREE.Vector3()),
  };
  ad.fn = {
    get title() { return `${m.short} · 서보 ${m.servos}개 + 모터 ${m.motors}개`; },
    get items() {
      return [
        { type: 'seg', id: 'servos', label: '서보 수', wide: true, options: GROUPS.map(([n, name]) => [String(n), name]) },
        { type: 'seg', id: 'code', label: `모터 수 · ${m.short}`, wide: true, options: MECHS.filter((x) => String(x.servos) === state.servos).map((x) => [x.code, `${x.motors}개`]) },
        { type: 'note', text: state.why ? stepsText(m) : m.use },
        { type: 'toggles', items: [{ id: 'auto', label: '자동' }, { id: 'spin', label: '모터' }, { id: 'slow', label: '슬로우' }, { id: 'why', label: '힘 색깔' }] },
        ...servos().map(([n, d]) => ({ type: 'bar', id: n, label: d.label, min: 0, max: Math.round(d.range[1] - d.range[0]), step: 1, fmt: (x) => `${Math.round(x)}°` })),
      ];
    },
    v: state,
    live: state,
    set(id, val) {
      if (id === 'servos') { if (val !== state.servos) pick(MECHS.find((x) => String(x.servos) === String(val)).code); return 'rebuild'; }
      if (id === 'code') { pick(val); return 'rebuild'; }
      if (id in m.drives) {   // 손으로 서보 돌리기: 자동을 멈추고 물체를 치운다
        const [lo, hi] = m.drives[id].range;
        state.auto = false;
        act[id] = Math.max(lo, Math.min(hi, lo + Number(val)));
        state[id] = act[id] - lo;
        say = '손으로 돌려 보는 중';
        hold();
        return;
      }
      state[id] = !!val;
      if (id === 'auto') { if (state.auto) { t = 0; play(); } else say = '손으로 돌려 보는 중'; }
      if (id === 'why') { lab.setPrinciple(state.why); if (state.auto) play(); else hold(); return 'rebuild'; }
    },
    update(dt) {
      const k = Math.min(dt, 0.1) * (state.slow ? 0.35 : 1);
      if (state.auto) { t = (t + k) % m.demo.T; play(); return true; }
      if (!state.spin) return false;
      const v = 120, step = {};
      for (const [n, d] of Object.entries(m.drives)) step[n] = act[n] + (d.type === 'motor' ? v * k * (lab.dirs()[n] ?? 1) : 0);
      act = step;
      lab.show({ act, obj: null }, Object.fromEntries(Object.entries(m.drives).map(([n, d]) => [n, act[n] + (d.type === 'motor' ? v * 0.05 * (lab.dirs()[n] ?? 1) : 0)])));
      return true;
    },
    stats: () => [['지금', say], ['쓰임', m.use]],
    busy: () => state.auto || state.spin,
    exit() { Object.assign(state, { slow: false, why: true, spin: true }); pick(MECHS[0].code); lab.setPrinciple(true); play(); },
  };
  return ad;
}
