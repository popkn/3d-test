import { buildPivotRobot } from '../assembly/pivotRobot.js';
import ASSEMBLY, { TRACK } from './assembly.js';

// 상어 로봇 조립 (도면: tools/shark_blueprint.py)
// 움직이는 것은 셋이다: 바퀴 넷, 윗턱(서보 OUT1에 바로 달림), 꼬리(서보 OUT2에 바로 달림)

export const EXPLODE = { '01': [0, -20, 0], '02': [0, 0, 0], '03': [0, 0, -60], '04': [0, 40, 0], '05': [0, 20, 70] };
const { jaw: JAW, tail: TAIL } = TRACK;
const clamp = (v, r) => Math.max(r.minDeg, Math.min(r.maxDeg, v));

export async function buildShark(loadPart, onProgress, opts) {
  const e = await buildPivotRobot({ ASSEMBLY, TRACK, EXPLODE }, loadPart, onProgress, opts);
  let jaw = 0, tail = 0;
  // 윗턱: 0° = 조립 자세(수평), + = 벌림. 꼬리: + = 위에서 볼 때 시계 반대쪽
  function setJaw(deg) { jaw = clamp(deg, JAW); e.turn('jaw', 'x', jaw); e.turnHorn('턱 서보', jaw); e.refresh(); return jaw; }
  function setTail(deg) { tail = clamp(deg, TAIL); e.turn('tail', 'y', tail); e.turnHorn('꼬리 서보', tail); e.refresh(); return tail; }
  function reset() { setJaw(0); setTail(0); e.settle(); }
  reset();
  return { ...e, setJaw, setTail, getJaw: () => jaw, getTail: () => tail, reset };
}
