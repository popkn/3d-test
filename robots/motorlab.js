import * as THREE from 'three';
import { buildMotor1, stepsText } from '../src/motor1/build.js';
import { MECHS, GROUPS, BY_CODE } from '../src/motor1/mechs.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'motorlab', name: '모터 메커니즘', mods: GROUPS.length, fnOnly: true };

export async function makeAdapter(ctx) {
  const lab = await buildMotor1(loadPart, ctx.onProgress);
  const first = MECHS[0].code;
  const start = lab.frame();
  const state = { group: 'A', code: first, deg: 0, rpm: 30, run: true, rev: false, why: true };

  const ad = {
    root: lab.root, N: 1, rate: 1, hasBolts: false, fnOnly: true,
    full: start.box, frameOpts: start.opts, count: lab.count,
    mods: GROUPS.map(([id, name]) => ({ no: id, name, short: name })),
    pose() {}, setExplode() {}, setHidden() {},
    stepName: () => '모터 하나로 움직이는 메커니즘 7종',
    stepShort: () => '모터 메커니즘',
    modOfStep: () => 0,
    focus: () => start.box.getCenter(new THREE.Vector3()),
  };

  const show = (code) => {
    state.code = code;
    state.group = BY_CODE[code].group;
    lab.select(code);
    state.deg = 0;
    lab.setAngle(0, state.rev ? -1 : 1);
    const f = lab.frame();
    ctx?.view?.frame(f.box, f.opts);
  };

  ad.fn = {
    get title() { const m = BY_CODE[state.code]; return `${m.name} · ${m.what}`; },
    get items() {
      const m = BY_CODE[state.code];
      return [
        { type: 'seg', id: 'group', label: '종류', wide: true, options: GROUPS },
        { type: 'seg', id: 'code', label: m.what, wide: true, options: MECHS.filter((x) => x.group === state.group).map((x) => [x.code, x.name]) },
        { type: 'note', text: `${stepsText(m)} ✋ ${m.hand} 써요.` },
        { type: 'toggles', items: [{ id: 'run', label: '돌리기' }, { id: 'rev', label: '반대로' }, { id: 'why', label: '힘 색깔' }] },
        { type: 'bar', id: 'deg', label: '모터 각도 (손으로 돌리기)', min: 0, max: 360, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'rpm', label: '모터 속도', min: 5, max: 130, step: 5, fmt: (x) => `${Math.round(x)} rpm` },
      ];
    },
    v: state,
    live: state,
    set(id, val) {
      if (id === 'group') { show(MECHS.find((m) => m.group === val).code); return 'rebuild'; }
      if (id === 'code') { show(val); return 'rebuild'; }
      if (id === 'deg') { state.run = false; state.deg = Number(val) % 360; lab.setAngle(state.deg, state.rev ? -1 : 1); return; }
      if (id === 'rpm') { state.rpm = Number(val); return; }
      state[id] = !!val;
      if (id === 'why') lab.setColor(state.why);
      if (id === 'rev') lab.setAngle(state.deg, state.rev ? -1 : 1);
    },
    update(dt) {
      if (!state.run) return false;
      const dir = state.rev ? -1 : 1;
      state.deg = (state.deg + dir * state.rpm * 6 * dt + 360) % 360;
      lab.setAngle(state.deg, dir);
      return true;
    },
    busy: () => state.run,
    exit() { Object.assign(state, { rpm: 30, run: true, rev: false, why: true }); lab.setColor(true); show(first); },
  };
  return ad;
}
