import { buildRig } from '../assembly/rig.js';
import ASSEMBLY, { TRACK } from './assembly.js';

// 거리 청소차 조립 (도면: tools/street_sweeper_blueprint.py)
// 움직이는 것: 바퀴 넷(왼쪽 둘 · 오른쪽 둘이 함께), 앞의 둥근 솔 둘(서로 반대로 돌아 가운데로 쓸어 모음), 지붕의 주황 불
const WHEELS = ['wheelFL', 'wheelRL', 'wheelFR', 'wheelRR'];

export async function buildStreetSweeper(loadPart, onProgress, opts) {
  const rig = await buildRig(ASSEMBLY, TRACK, loadPart, onProgress, opts);
  const { pivots } = rig;
  const drive = [['왼 앞 모터', -1], ['왼 뒤 모터', -1], ['오른 앞 모터', 1], ['오른 뒤 모터', 1]].map(([n, side]) => ({ spin: rig.spin(n), side }));
  const brush = [rig.spin('왼 솔 모터'), rig.spin('오른 솔 모터')];
  const lamp = rig.handles('알림 불').led.userData;
  let rolled = [0, 0], swept = 0;

  // 바퀴: dl · dr = 왼쪽 · 오른쪽이 굴러간 거리(mm, + = 앞으로)
  function setWheels(dl, dr) {
    rolled = [dl, dr];
    for (const k of WHEELS) pivots[k].rotation.x = -(k.endsWith('R') ? dr : dl) / TRACK.wheelR;
    for (const d of drive) d.spin.rotation.y = -(d.side > 0 ? dr : dl) / TRACK.wheelR * d.side;
    rig.moved();
  }
  // 솔이 돈 각(rad). 두 솔 모두 앞쪽 가장자리가 가운데로 움직인다
  function setBrush(a) {
    swept = a;
    pivots.brushL.rotation.y = -a;
    pivots.brushR.rotation.y = a;
    brush[0].rotation.y = a;                 // 모터는 거꾸로 매달려 있어 부호가 반대
    brush[1].rotation.y = -a;
    rig.moved();
  }
  const setLamp = (on) => lamp.setLevel(on ? 1 : 0);
  const turnFor = (deg) => { const d = TRACK.halfTrack * deg * Math.PI / 180; return [d, -d]; };
  function reset() { setWheels(0, 0); setBrush(0); setLamp(false); rig.clear(); }

  reset();
  return { ...rig, setWheels, setBrush, setLamp, turnFor, reset, getWheels: () => [...rolled], getBrush: () => swept };
}
