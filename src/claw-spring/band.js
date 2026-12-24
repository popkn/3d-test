import * as THREE from 'three';

// 고무줄. 키트 부품이 아니라 소모품이라 조립 데이터, 부품표, 부품 개수에는 넣지 않는다
// 칼집을 잇는 서포트(앞 기둥)와 손톱의 고무줄 핀에 건 고리 하나 (두 가닥). 늘어나면 가늘어진다
const R1 = 3.8, R2 = 2.2, N = 10;                                // 앞 기둥, 고무줄 핀에 감는 반지름
/** post = 앞 기둥 [앞뒤, 높이], u0 = 손톱 가운데 줄의 높이, s = 옆 자리 */
export function createBand({ s, post, u0 }) {
  const mesh = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshStandardMaterial({ color: 0xd9a066, roughness: 0.6 }));
  mesh.castShadow = true; mesh.name = 'rubber-band';
  let drawn = null;
  /** pin = 고무줄 핀의 앞뒤 자리 */
  function set(pin) {
    if (drawn !== null && Math.abs(pin - drawn) < 0.01) return;   // 그대로면 다시 만들지 않음
    drawn = pin;
    const df = post[0] - pin, d = Math.hypot(df, post[1]), dir = Math.atan2(post[1], df), k = Math.acos((R1 - R2) / d), P = [];
    const arc = (f, u, r, from, to) => { for (let i = 0; i <= N; i++) { const a = from + (to - from) * i / N; P.push(new THREE.Vector3(-s, u0 + u + r * Math.sin(a), -(f + r * Math.cos(a)))); } };
    arc(post[0], post[1], R1, dir - k, dir + k); arc(pin, 0, R2, dir + k, dir + 2 * Math.PI - k);      // 두 원의 바깥 접선으로 이어진 고리
    const path = new THREE.CurvePath();
    P.forEach((q, i) => { const n = P[(i + 1) % P.length]; if (q.distanceTo(n) > 1e-6) path.add(new THREE.LineCurve3(q, n)); });
    mesh.geometry.dispose();
    mesh.geometry = new THREE.TubeGeometry(path, 160, 0.6 * Math.sqrt(100 / d), 6, true);
  }
  return { mesh, set };
}
