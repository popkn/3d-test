// 볼트 검사(check-overlap.mjs --bolts)에서 쓰는 목록: 관절 핀과 그 핀이 꿰는 판의 짝. 이 짝은 겹쳐도 된다. 브라우저 안에서 돈다.
// 무한궤도(사슬)의 마디는 로봇이 한 덩어리로 모으므로(tp) 차례에서 건너뛴다
export const PAIRS = async ({ cfg }) => {
  const THREE = await import('three'); const D = await import(cfg.data), M = await import(cfg.mod);
  const conn = (await import('/src/catalog/connectors.js')).default;
  const e = await M[cfg.fn]((id) => import(`/src/catalog/parts/${id}/model.js`), cfg.arg);
  const A = [...D.default.filter((a) => a.tp === undefined), ...(D.EXPERIMENT || []).map((x) => ({ ...x, X: 1 }))];
  const V = (a) => new THREE.Vector3(...a);
  const per = {}, L = []; let ex = 0;
  for (const a of A) { let h; if (a.X) h = e.extra?.[ex++]; else { per[a.s] ??= 0; do h = e.order[a.s][per[a.s]++]; while (h?.userData.id === 'caterpillar-link'); } if (!h) { L.push('no holder ' + a.n); continue; } a.h = h; if (h.userData.name !== a.n) L.push('MISMATCH ' + a.n); }
  e.reset(); if (cfg.exp) { e.setExperiment(true); } e.root.updateMatrixWorld(true);
  const P = A.filter((a) => a.h), G = (a) => a.group || '-';
  for (const a of P) { a.inv = a.h.matrixWorld.clone().invert(); const p = new THREE.Vector3().setFromMatrixPosition(a.h.matrixWorld); if (0 && a.o && p.distanceTo(V(a.o)) > 0.05 && !a.swap && !a.X) L.push(`rest≠data ${a.n} ${p.distanceTo(V(a.o)).toFixed(2)}`); }
  for (const a of P) { a.vis = a.h.visible; const m = a.h.matrixWorld, up0 = V(a.up || [0, 1, 0]);
    if (a.o) { const q = new THREE.Quaternion().setFromRotationMatrix(m); if (a.xdir) a.wx = new THREE.Vector3(1, 0, 0).applyQuaternion(q); a.wu = new THREE.Vector3(0, 1, 0).applyQuaternion(q); const o0 = V(a.o), wo = new THREE.Vector3().setFromMatrixPosition(m);
      const X0 = a.xdir ? V(a.xdir) : null; const d = V(a.c).sub(o0); a.wo = wo; a.wc = wo.clone().addScaledVector(a.wu, d.dot(up0)); if (X0) { const Z0 = new THREE.Vector3().crossVectors(X0, up0), wz = new THREE.Vector3().crossVectors(a.wx, a.wu); a.wc.addScaledVector(a.wx, d.dot(X0)).addScaledVector(wz, d.dot(Z0)); } } }
  const FID = /^(bolt|nut|cap-nut|support-spacer|s-hook)/;
  const pins = P.filter((a) => a.vis && FID.test(a.id)), solids = P.filter((a) => a.vis && !FID.test(a.id));
  for (const a of pins) {
    a.ax = a.wu ? a.wu.clone() : a.up ? V(a.up).normalize() : new THREE.Vector3(...[0, 1, 2].map((i) => +(i === (a.axis ?? 1))));
    const cc = a.wc || V(a.c); let lo, hi;
    if (a.id === 'support-spacer') { const b = a.wo.clone(); lo = 0; hi = a.length + 6; a.p0 = b; }
    else { a.p0 = cc; const len = a.id === 's-hook-35' ? 8 : a.id.startsWith('nut') ? 2.4 : a.id === 'cap-nut-m3' ? 5 : a.id === 'bolt-m3x6' ? 7.5 : 11.5; lo = -len / 2; hi = len / 2; }
    a.lo = lo; a.hi = hi;
  }
  for (const s of solids) {
    const def = conn[s.id]; s.H = [];
    if (!def || !s.o) { if (s.group) L.push('no conn ' + s.id); continue; }
    const u = s.wu, x = s.wx || new THREE.Vector3(1, 0, 0).applyQuaternion(s.h.getWorldQuaternion(new THREE.Quaternion())), z = new THREE.Vector3().crossVectors(x, u), off = def.off || [0, 0, 0];
    for (const c of def.c) { let [px, py, pz] = c.p.map((v, i) => v - off[i]); const ca = c.a || [0, 1, 0];
      s.H.push({ p: s.wo.clone().addScaledVector(x, px).addScaledVector(u, py).addScaledVector(z, pz), n: new THREE.Vector3().addScaledVector(x, ca[0]).addScaledVector(u, ca[1]).addScaledVector(z, ca[2]), t: c.t, th: def.thick || 1.6 }); }
  }
  // pin–solid and pin–pin contacts
  const E = [];
  for (const b of pins) {
    for (const s of solids) for (const h of s.H) {
      if (h.t === 'SERVO' || Math.abs(h.n.dot(b.ax)) < 0.95) continue;
      const d = h.p.clone().sub(b.p0), t = d.dot(b.ax), r = d.addScaledVector(b.ax, -t).length();
      if (r < 1.7 && t > b.lo - 2 && t < b.hi + 2) E.push({ a: b, b: s, h, r });
    }
    for (const c of pins) if (c !== b && P.indexOf(c) > P.indexOf(b) && Math.abs(c.ax.dot(b.ax)) > 0.98) {
      const f = (x, k) => x.p0.clone().addScaledVector(x.ax, x[k]); const o = f(c, 'lo').sub(b.p0), t1 = o.dot(b.ax), r = o.clone().addScaledVector(b.ax, -t1).length(), t2 = f(c, 'hi').sub(b.p0).dot(b.ax);
      if (r < 0.8 && Math.max(t1, t2) > b.lo - 0.4 && Math.min(t1, t2) < b.hi + 0.4) E.push({ a: b, b: c, r });
    }
  }
  // stacks = connected pins; hyperedge
  const par = new Map(P.map((p) => [p, p])); const find = (x) => { while (par.get(x) !== x) x = par.get(x); return x; };
  for (const q of E) if (!q.h) par.set(find(q.a), find(q.b));
  const stacks = new Map(); for (const b of pins) { const k = find(b); (stacks.get(k) || stacks.set(k, { pins: [], sol: new Map() }).get(k)).pins.push(b); }
  for (const q of E) if (q.h) stacks.get(find(q.a)).sol.set(q.b, q.h);
  const J = [];
  for (const s of stacks.values()) { const gs = new Set([...s.pins, ...s.sol.keys()].map(G)); if (gs.size > 1) J.push(s); }

  const flat = [...Object.values(e.order).flat(), ...(e.extra || [])]; const ix = new Map(flat.map((h, i) => [h, i])); const out = [];
  for (const s of J) { const m = [...s.pins, ...s.sol.keys()].map((x) => ix.get(x.h)); for (const a of m) for (const b of m) if (a !== b) out.push(`${a}|${b}`); }
  return out; };
