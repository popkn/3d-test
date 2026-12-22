import * as THREE from 'three';
import { buildMotor1, stepsText, playsOf, MECHS, BY_CODE } from '../src/motor1/build.js';
import { loadPart } from 'virtual:parts';

const COUNTS = [1, 2, 3, 4, 5, 6].map((n) => [String(n), `${n}개`]);
const KINDS = [['base', '기본 움직임'], ['hand', '손 움직임']];
const kindOf = (m) => ('BD'.includes(m.code[0]) ? 'hand' : 'base');
export const meta = { id: 'motorlab', name: '손 모터 메커니즘', mods: COUNTS.length, fnOnly: true };

export async function makeAdapter(ctx) {
  const lab = await buildMotor1(loadPart, ctx.onProgress);
  const first = MECHS[0].code;
  const start = lab.frame();
  const state = { group: '1', kind: 'base', code: first, play: playsOf(MECHS[0])[0].id, t: 0, deg: 0, rpm: 30, run: true, rev: false, why: true };

  const ad = {
    root: lab.root, N: 1, rate: 1, hasBolts: false, fnOnly: true,
    full: start.box, frameOpts: start.opts, count: lab.count,
    mods: COUNTS.map(([id, name]) => ({ no: id, name: `모터 ${name}`, short: `모터 ${name}` })),
    pose() {}, setExplode() {}, setHidden() {},
    stepName: () => '모터 1~6개로 움직이는 메커니즘',
    stepShort: () => '손 모터 메커니즘',
    modOfStep: () => 0,
    focus: () => start.box.getCenter(new THREE.Vector3()),
  };

  const show = (code) => {
    state.code = code;
    state.group = String(BY_CODE[code].n);
    state.kind = kindOf(BY_CODE[code]);
    state.play = playsOf(BY_CODE[code])[0].id;
    lab.select(code);
    lab.setPlay(state.play);
    state.t = state.deg = 0;
    lab.setAngle(0, state.rev ? -1 : 1);
    const f = lab.frame();
    ctx?.view?.frame(f.box, f.opts);
  };

  ad.fn = {
    get title() { const m = BY_CODE[state.code]; return `${m.name} · ${m.what}`; },
    get items() {
      const m = BY_CODE[state.code], plays = playsOf(m), same = MECHS.filter((x) => String(x.n) === state.group);
      const kinds = same.length > 4 ? KINDS : [];   // 종류가 많으면 기본 · 손으로 한 번 더 나눈다
      const list = kinds.length ? same.filter((x) => kindOf(x) === state.kind) : same;
      return [
        { type: 'seg', id: 'group', label: '모터 수', wide: true, options: COUNTS },
        ...(kinds.length ? [{ type: 'seg', id: 'kind', label: '종류', wide: true, options: kinds }] : []),
        { type: 'seg', id: 'code', label: m.what, wide: true, options: list.map((x) => [x.code, x.name]) },
        ...(plays.length > 1 ? [{ type: 'seg', id: 'play', label: '박자', wide: true, options: plays.map((x) => [x.id, x.name]) }] : []),
        { type: 'note', text: `${stepsText(m)} ✋ ${m.hand} 써요.` },
        { type: 'toggles', items: [{ id: 'run', label: '돌리기' }, { id: 'rev', label: '반대로' }, { id: 'why', label: '힘 색깔' }] },
        { type: 'bar', id: 'deg', label: '모터 각도 (손으로 돌리기)', min: 0, max: 360, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'rpm', label: '모터 속도', min: 5, max: 130, step: 5, fmt: (x) => `${Math.round(x)} rpm` },
      ];
    },
    v: state,
    live: state,
    set(id, val) {
      if (id === 'group') { show(MECHS.find((m) => String(m.n) === val).code); return 'rebuild'; }
      if (id === 'kind') { show(MECHS.find((m) => String(m.n) === state.group && kindOf(m) === val).code); return 'rebuild'; }
      if (id === 'code') { show(val); return 'rebuild'; }
      if (id === 'play') { state.play = val; state.t = state.deg = 0; lab.setPlay(val); lab.setAngle(0, state.rev ? -1 : 1); return; }
      if (id === 'deg') { state.run = false; state.deg = Number(val) % 360; state.t = Math.floor(state.t / 360) * 360 + state.deg; lab.setAngle(state.t, state.rev ? -1 : 1); return; }
      if (id === 'rpm') { state.rpm = Number(val); return; }
      state[id] = !!val;
      if (id === 'why') lab.setColor(state.why);
      if (id === 'rev') lab.setAngle(state.t, state.rev ? -1 : 1);
    },
    update(dt) {
      if (!state.run) return false;
      const dir = state.rev ? -1 : 1;
      state.t = (state.t + dir * state.rpm * 6 * dt + 1440) % 1440;   // 1440° = 박자가 달라도 처음으로 돌아오는 네 바퀴
      state.deg = state.t % 360;
      lab.setAngle(state.t, dir);
      return true;
    },
    busy: () => state.run,
    exit() { Object.assign(state, { rpm: 30, run: true, rev: false, why: true }); lab.setColor(true); show(first); },
  };
  return ad;
}
