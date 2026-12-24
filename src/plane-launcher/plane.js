import * as THREE from 'three';

// 종이비행기와 고무줄. 둘 다 키트 부품이 아니라 소모품이라 조립 데이터, 부품표, 부품 개수에는 넣지 않는다 (규칙 10.9.6)
// 비행기의 자리: 홈의 앞 벽 = [0, 0, 0], 앞 = −z, 몸통 밑 = 높이 0. A5 화살 비행기 (길이 210)

export const PLANE = { nose: 129, tail: -81, keel: 22, wing: 46, notch: [8, 5] };
const SLOPE = Math.tan(Math.PI / 8);                            // 종이를 두 번 접은 앞 변의 기울기

export function createPlane(color = 0xffffff) {
  const { nose, tail, keel, wing, notch } = PLANE, v = [];
  const p = (f, h, s) => [-s, h, -f];
  const tri = (a, b, c) => v.push(...a, ...b, ...c);
  const f1 = nose - keel / SLOPE, f2 = nose - (keel + wing) / SLOPE;   // 날개가 시작하는 자리, 가장 넓어지는 자리
  for (const k of [-1, 1]) {
    const q = (f, h) => p(f, h, k * (0.4 + 1.6 * h / keel));     // 두 겹 몸통은 위로 갈수록 조금 벌어짐
    // 몸통: 홈의 뒤, 홈 위, 홈의 앞, 뾰족한 앞
    const quad = (a, b, c, d) => { tri(a, b, c); tri(a, c, d); };
    quad(q(tail, 0), q(-notch[0], 0), q(-notch[0], keel), q(tail, keel));
    quad(q(-notch[0], notch[1]), q(0, notch[1]), q(0, keel), q(-notch[0], keel));
    quad(q(0, 0), q(f1, 0), q(f1, keel), q(0, keel));
    tri(q(f1, 0), p(nose, 0, 0), q(f1, keel));
    // 날개: 끝이 조금 위로
    const w = (f, s) => p(f, keel + 0.05 * s, k * (2 + s));
    tri(w(f1, 0), w(f2, 0), w(f2, wing)); quad(w(f2, 0), w(tail, 0), w(tail, wing), w(f2, wing));
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
  geo.computeVertexNormals();
  const mesh = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color, roughness: 0.85, side: THREE.DoubleSide }));
  mesh.castShadow = true;
  mesh.name = 'paper-plane';
  return mesh;
}

/** 고무줄 하나: 두 기둥에 걸고, 두 손가락이 두 가닥을 함께 당김. set(기둥 z, 손가락 z, 손가락 사이의 반). wrap = 기둥을 감는 반지름 */
export function createBand({ side, finger, height, wrap = 3.9 }) {
  const mat = new THREE.MeshStandardMaterial({ color: 0xd9a066, roughness: 0.6 });
  const mesh = new THREE.Mesh(new THREE.BufferGeometry(), mat);
  mesh.castShadow = true; mesh.name = 'rubber-band';
  const R = wrap;
  let drawn = '';
  function set(post, tip, half = finger) {
    const key = `${post.toFixed(2)}|${tip.toFixed(2)}|${half.toFixed(2)}`;
    if (key === drawn) return;                                  // 그대로면 다시 만들지 않음
    drawn = key;
    const pts = [], pulled = Math.abs(tip - post) > 0.01;
    for (const k of [1, -1]) {                                    // k = 1: 오른쪽 기둥을 돌아 뒤 가닥, -1: 왼쪽 기둥을 돌아 앞 가닥
      for (let i = 0; i <= 8; i++) { const a = Math.PI * i / 8; pts.push([k * (side + R * Math.sin(a)), post - k * R * Math.cos(a)]); }
      if (pulled) for (const x of [k * half, -k * half]) pts.push([x, tip + k * 0.8]);
    }
    const P = pts.map(([x, z]) => new THREE.Vector3(x, height, z)), path = new THREE.CurvePath();
    P.forEach((q, i) => path.add(new THREE.LineCurve3(q, P[(i + 1) % P.length])));
    mesh.geometry.dispose();
    mesh.geometry = new THREE.TubeGeometry(path, 160, 0.75, 6, true);
  }
  return { mesh, set };
}
