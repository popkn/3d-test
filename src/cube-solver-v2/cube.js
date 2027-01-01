// 세 손 큐브 로봇이 잡는 큐브 (규칙 10.9.6: 이 로봇의 큐브는 부품이 아닌데도 3D에 보인다). 부품표와 부품 개수에는 들어가지 않는다
// - 조각 26개의 모양과 색은 앞 로봇(src/cube-solver)의 것을 그대로 쓴다. 앞(−z)에서 볼 때 R이 오른쪽(−x), L이 왼쪽(+x)
// - 푸는 계산은 없다. 층 하나나 통째로 90° 돌린 뒤의 상태만 만든다
import * as THREE from 'three';
import { buildCube as pieces, solved } from '../cube-solver/cube.js';

export { solved };
const DEG = Math.PI / 180, CELL = 19;
const mul = (a, b) => a.map((r) => [0, 1, 2].map((j) => r[0] * b[0][j] + r[1] * b[1][j] + r[2] * b[2][j]));
const app = (a, v) => a.map((r) => r[0] * v[0] + r[1] * v[1] + r[2] * v[2]);
// 집게가 도는 방향의 90°: 양옆은 −x축 둘레, 밑은 +y축 둘레 (오른손 방향)
const Q = { x: [[1, 0, 0], [0, 0, 1], [0, -1, 0]], y: [[0, 0, 1], [0, 1, 0], [-1, 0, 0]] };
const IN = { L: (p) => p[0] === 1, R: (p) => p[0] === -1, D: (p) => p[1] === -1, all: () => true };
/** 층 'L' | 'R' | 'D' 또는 통째로('roll' 양옆 집게로, 'spin' 밑 집게로)를 집게 방향으로 90° × n 돌린 뒤의 상태 */
export function turned(s, what, n = 1) {
  const pick = IN[what] || IN.all, m = Q[what === 'D' || what === 'spin' ? 'y' : 'x'];
  let o = s; for (let i = 0; i < ((n % 4) + 4) % 4; i++) o = o.map((c) => (pick(c.p) ? { ...c, p: app(m, c.p), m: mul(m, c.m) } : c));
  return o;
}
export function buildCube() {
  const group = pieces(), M = new THREE.Matrix4(), L = new THREE.Matrix4();
  /** c = { s, layer, a, roll, spin, x, y, z } */
  group.userData.show = (c, lift) => {
    group.position.set(c.x, c.y + lift, c.z); group.rotation.set(-c.roll * DEG, c.spin * DEG, 0);
    c.s.forEach((q, i) => {
      M.set(q.m[0][0], q.m[0][1], q.m[0][2], q.p[0] * CELL, q.m[1][0], q.m[1][1], q.m[1][2], q.p[1] * CELL, q.m[2][0], q.m[2][1], q.m[2][2], q.p[2] * CELL, 0, 0, 0, 1);
      if (c.layer && IN[c.layer](q.p)) M.premultiply(c.layer === 'D' ? L.makeRotationY(c.a * DEG) : L.makeRotationX(-c.a * DEG));
      const g = group.children[i]; M.decompose(g.position, g.quaternion, g.scale);
    });
  };
  return group;
}
