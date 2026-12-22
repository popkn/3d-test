import * as THREE from 'three';

// 움직이는 곳이 없는 부품(볼트 · 서포트)의 메시를 재질마다 하나로 합친다.
// 볼트 하나가 메시 15개라 볼트가 수백 개인 로봇은 휴대폰이 한 화면에 수천 번을 그려야 한다. 모양과 재질은 그대로다.

const isShown = (o, top) => {
  for (let p = o; p !== top; p = p.parent) if (!p.visible) return false;
  return true;
};

function mergeGeometries(meshes, toTop) {
  const geos = meshes.map((m) => {
    const g = m.geometry.index ? m.geometry.toNonIndexed() : m.geometry.clone();
    return g.applyMatrix4(new THREE.Matrix4().multiplyMatrices(toTop, m.matrixWorld));
  });
  const out = new THREE.BufferGeometry();
  for (const name of Object.keys(geos[0].attributes)) {
    const { itemSize } = geos[0].attributes[name];
    const all = new Float32Array(geos.reduce((n, g) => n + g.attributes[name].count * itemSize, 0));
    let at = 0;
    for (const g of geos) { all.set(g.attributes[name].array, at); at += g.attributes[name].count * itemSize; }
    out.setAttribute(name, new THREE.BufferAttribute(all, itemSize));
  }
  geos.forEach((g) => g.dispose());
  return out;
}

// 합친 새 그룹을 돌려준다. 숨긴 메시는 뺀다
export function mergeStatic(top) {
  top.updateMatrixWorld(true);
  const toTop = top.matrixWorld.clone().invert();
  const sets = new Map();
  top.traverse((m) => {
    if (!m.isMesh || !isShown(m, top)) return;
    if (Array.isArray(m.material)) throw new Error('재질이 여러 개인 메시는 합칠 수 없음');
    const key = [m.material.uuid, m.castShadow, m.receiveShadow, m.renderOrder, Object.keys(m.geometry.attributes).sort()].join('|');
    if (!sets.has(key)) sets.set(key, []);
    sets.get(key).push(m);
  });
  const g = new THREE.Group();
  g.position.copy(top.position);
  g.quaternion.copy(top.quaternion);
  g.scale.copy(top.scale);
  for (const meshes of sets.values()) {
    const [first] = meshes;
    const mesh = new THREE.Mesh(mergeGeometries(meshes, toTop), first.material);
    mesh.castShadow = first.castShadow;
    mesh.receiveShadow = first.receiveShadow;
    mesh.renderOrder = first.renderOrder;
    g.add(mesh);
  }
  return g;
}
