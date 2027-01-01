// 볼트 · 너트 · 서포트 · 캡너트끼리 부딪히는지 본다 (데이터의 자세 하나, 까닭을 말할 것).
// check-overlap은 같은 묶음 안의 조임 부품을 보지 않는다. L자 안쪽 모서리의 머리와 너트가 자주 걸린다 (규칙 12장)
// 사용법: node tools/check-fasteners.mjs <로봇> [로봇 …]
for(const id of process.argv.slice(2)){
const P=(await import(`../src/${id}/assembly.js`)).default;
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],ad=(a,b,k)=>a.map((v,i)=>v+b[i]*k);
const C=[];for(const p of P){const L={'bolt-m3x6':6,'bolt-m3x10':10,'bolt-m3x15':15}[p.id];
 if(L){C.push([p,ad(p.o,p.up,L),p.up,1.7,3]);C.push([p,p.o,p.up,L,1.4])}
 else if(p.id==='nut-m3')C.push([p,p.o,p.up,2.4,2.9]);else if(p.id==='support-spacer')C.push([p,p.o,p.up,p.length,3.2],[p,ad(p.o,p.up,p.length),p.up,6,1.4]);
 else if(p.id==='cap-nut-m3')C.push([p,p.o,p.up,6,2.9]);}
const pts=(c)=>{const u=c[2],t=Math.abs(u[0])<.8?[1,0,0]:[0,1,0];let a=[u[1]*t[2]-u[2]*t[1],u[2]*t[0]-u[0]*t[2],u[0]*t[1]-u[1]*t[0]];const l=Math.hypot(...a);a=a.map(v=>v/l);const b=[u[1]*a[2]-u[2]*a[1],u[2]*a[0]-u[0]*a[2],u[0]*a[1]-u[1]*a[0]];const o=[];
 for(let h=.25;h<c[3]-.2;h+=.5)for(const r of [0,c[4]*.5,c[4]-.25])for(let k=0;k<12;k++){const g=k*Math.PI/6;o.push(ad(ad(ad(c[1],u,h),a,r*Math.cos(g)),b,r*Math.sin(g)))}return o};
const ins=(q,c)=>{const d=q.map((v,i)=>v-c[1][i]),h=dot(d,c[2]);if(h<.25||h>c[3]-.25)return 0;return Math.hypot(...ad(d,c[2],-h))<c[4]-.25};
const S=new Set();C.forEach(c=>c.p=pts(c));
for(let i=0;i<C.length;i++)for(let j=i+1;j<C.length;j++){const a=C[i],b=C[j];if(a[0]===b[0]||Math.hypot(...a[1].map((v,k)=>v-b[1][k]))>60)continue;
 if(Math.abs(dot(a[2],b[2]))>.99){const d=ad(b[1],a[1],-1),e=ad(d,a[2],-dot(d,a[2]));if(Math.hypot(...e)<.3&&(a[4]<2||b[4]<2))continue}
 if(a.p.some(q=>ins(q,b))||b.p.some(q=>ins(q,a)))S.add(a[0].n+'  ↔  '+b[0].n)}
console.log(`${id}: 조임 부품끼리 부딪히는 곳 ${S.size}곳`);for(const s of S)console.log(' ',s);}
