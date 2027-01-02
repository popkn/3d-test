import { buildRig } from '../assembly/rig.js';
import ASSEMBLY, { TRACK } from './assembly.js';

// 부엉이 조립 (도면: tools/owl_blueprint.py)
// 움직이는 것: 머리(서보 하나, 좌우), 머리에 달린 두 눈(모터 둘, 빙글빙글)
const DEG = Math.PI / 180;
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

export async function buildOwl(loadPart, onProgress, opts) {
  const rig = await buildRig(ASSEMBLY, TRACK, loadPart, onProgress, opts);
  const { pivots } = rig, neck = rig.spin('목 서보'), eyes = [rig.spin('왼 눈 모터'), rig.spin('오른 눈 모터')];
  let head = 0, turned = [0, 0];

  // 머리: + = 부엉이가 자기 오른쪽을 봄 (°)
  function setHead(deg) {
    head = clamp(deg, -TRACK.head.max, TRACK.head.max);
    pivots.head.rotation.y = -head * DEG;
    neck.rotation.y = -head * DEG;
    rig.moved();
    return head;
  }
  // 눈: 왼쪽 · 오른쪽이 돈 각 (rad, 앞에서 볼 때 + = 시계 방향)
  function setEyes(l, r) {
    turned = [l, r];
    pivots.eyeL.rotation.z = l;
    pivots.eyeR.rotation.z = r;
    eyes[0].rotation.y = -l;
    eyes[1].rotation.y = -r;
    rig.moved();
  }
  function reset() { setHead(0); setEyes(0, 0); rig.clear(); }

  reset();
  return { ...rig, setHead, setEyes, reset, getHead: () => head, getEyes: () => [...turned] };
}
