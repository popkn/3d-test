import * as THREE from 'three';

// 날개 넓은 A4 글라이더. 키트 부품이 아니라 소모품이라 조립 데이터, 부품표, 부품 개수에는 넣지 않는다 (규칙 10.9.6). 바퀴로 쏘는 두 로봇이 함께 쓴다
// 자리: 뒤끝, 날개 밑면, 가운데 = [0, 0, 0], 앞 = −z. 길이 135, 날개폭 237, 몸통은 날개 밑으로 30

export const GLIDER = { length: 135, span: 237, keel: 30, fold: 15, nose: [22, 14], cg: 80 };

export function createGlider(color = 0xffffff) {
  const { length: L, span, keel, fold, nose } = GLIDER, half = span / 2, v = [], e = [];
  const p = (f, h, s) => [-s, h, -f];
  const quad = (a, b, c, d) => v.push(...a, ...b, ...c, ...a, ...c, ...d);
  const line = (a, b) => e.push(...a, ...b);
  for (const k of [-1, 1]) {
    const q = (f, h) => p(f, h, k * (0.3 + 0.9 * (h + keel) / keel));          // 두 겹 몸통은 위로 갈수록 조금 벌어짐
    const w = (f, s, up = 0) => p(f, 0.4 + up + 0.05 * (s - 1.2), k * s);       // 날개 끝이 조금 위로
    // 몸통: 앞 아래를 비스듬히 자름
    quad(q(0, -keel), q(L - nose[0], -keel), q(L - nose[0], 0), q(0, 0));
    quad(q(L - nose[0], -keel), q(L, -keel + nose[1]), q(L, 0), q(L - nose[0], 0));
    quad(w(0, 1.2), w(L, 1.2), w(L, half), w(0, half));
    quad(w(L - fold, 1.2, 0.9), w(L, 1.2, 0.9), w(L, half, 0.9), w(L - fold, half, 0.9));       // 앞쪽을 여러 번 접은 무거운 띠
    quad(w(L, 1.2), w(L, 1.2, 0.9), w(L, half, 0.9), w(L, half)); quad(w(L - fold, 1.2), w(L - fold, 1.2, 0.9), w(L - fold, half, 0.9), w(L - fold, half));
    line(w(L - fold, 1.2, 1), w(L - fold, half, 1)); line(w(0, half, 0.1), w(L, half, 0.1)); line(w(0, 1.2, 0.1), w(0, half, 0.1)); line(w(L, 1.2, 1), w(L, half, 1));
    line(w(0, 1.2, 0.1), w(L, 1.2, 1));
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
  geo.computeVertexNormals();
  const mesh = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color, roughness: 0.85, side: THREE.DoubleSide }));
  mesh.castShadow = true;
  mesh.name = 'paper-glider';
  const creases = new THREE.BufferGeometry();                                  // 접은 자리와 가장자리
  creases.setAttribute('position', new THREE.Float32BufferAttribute(e, 3));
  mesh.add(new THREE.LineSegments(creases, new THREE.LineBasicMaterial({ color: 0x9aa7b8 })));
  return mesh;
}
