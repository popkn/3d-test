import * as THREE from 'three';
import { PART_IDS, buildOne, buildCheckSpec } from '../motor1/build.js';
import { LINKS } from './links.js';
import { SLOTS } from './slots.js';
import { LINKS_MULTI } from './links-multi.js';
import { ROTARY, ROTARY_PART_IDS } from './rotary.js';
import { ROTARY_MULTI } from './rotary-multi.js';

// "모터 메커니즘" 화면의 목록. 막대 · 홈 · 캠은 motor1 엔진, 바퀴 · 궤도는 저마다의 build(mods)로 조립한다.
const ORDER = ['S2', 'S1', 'S3', 'L1', 'L2', 'L3', 'L4', 'L6', 'R1', 'R2', 'R3', 'L7', 'W4', 'R4', 'R5', 'W1', 'T1', 'W3', 'T2', 'T3', 'W2', 'T4'];
const all = [...LINKS, ...SLOTS, ...LINKS_MULTI, ...ROTARY, ...ROTARY_MULTI];
export const LIST = ORDER.map((c) => all.find((m) => m.code === c));
export const BY_CODE = Object.fromEntries(LIST.map((m) => [m.code, m]));
export const ALL_PART_IDS = [...new Set([...PART_IDS, ...ROTARY_PART_IDS])];
// 모터 1개는 종류가 많아 셋으로 나눈다
export const KINDS = [['back', '왕복'], ['path', '길·모양'], ['drive', '힘 전달']];
export const kindOf = (m) => ('S1 S2 S3 L1'.includes(m.code) ? 'back' : 'L2 L3 L4 L6'.includes(m.code) ? 'path' : 'drive');

async function loadAll(loadPart, onProgress) {
  const mods = {};
  for (let i = 0; i < ALL_PART_IDS.length; i++) { mods[ALL_PART_IDS[i]] = await loadPart(ALL_PART_IDS[i]); onProgress?.((i + 1) / ALL_PART_IDS.length); }
  return mods;
}

export async function buildMotorMech(loadPart, onProgress) {
  const mods = await loadAll(loadPart, onProgress);
  const root = new THREE.Group(), rigs = {};
  let code = null, colored = true;
  const rig = (c) => {
    if (!rigs[c]) { const m = BY_CODE[c]; rigs[c] = m.build ? m.build(mods) : buildOne(m, mods); root.add(rigs[c].root); }
    return rigs[c];
  };
  function select(c) {
    code = c;
    rig(c).setColor(colored);
    for (const [k, r] of Object.entries(rigs)) r.root.visible = k === c;
  }
  select(LIST[0].code);
  return {
    root, select, count: LIST.length,
    setPlay: (id) => rigs[code].setPlay(id),
    setAngle: (deg, dir) => rigs[code].setAngle(deg, dir),
    setColor: (on) => { colored = on; rigs[code].setColor(on); },
    frame: () => rigs[code].frame(),
  };
}

// tools/check-overlap.mjs mech-<코드> 용 (막대 · 홈 · 캠)
export const buildCheck = (loadPart, code) => buildCheckSpec(loadPart, BY_CODE[code]);
