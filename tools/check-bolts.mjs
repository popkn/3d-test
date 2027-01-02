// 볼트 검사 (규칙 4.2): 볼트 · 서포트 수나사 · 후크가 지나는 판마다 그 자리에 구멍이 있는지 본다. check-rules는 볼트의 가운데가 든 판만 본다.
// 사용법: node tools/check-bolts.mjs <로봇>
// 결과는 오류가 아니라 "눈으로 확인할 곳"이다. 구멍이 표에 없는 부품(ㅁ자 프레임의 빈 가운데 등)은 나올 수 있다.
import { pathToFileURL, fileURLToPath } from 'node:url';
import { resolve, dirname } from 'node:path';
import c from '../src/catalog/connectors.js';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..'), robot = process.argv[2];
if (!robot) { console.error('사용법: node tools/check-bolts.mjs <로봇>'); process.exit(2); }
const P = (await import(pathToFileURL(resolve(root, `src/${robot}/assembly.js`)).href)).default;
if (P.some((a) => !a.o || !a.up)) { console.log(`${robot}: 기준점(o · up)이 없는 옛 조립 데이터라 검사할 수 없음`); process.exit(0); }
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],cr=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],add=(a,b,k)=>a.map((v,i)=>v+b[i]*k),sub=(a,b)=>a.map((v,i)=>v-b[i]);
const plates=P.filter(p=>!p.fastener&&/^(frame|battle|l-frame|hinge|cpu|bt-|sensor|battery|dc-|servo)/.test(p.id)&&c[p.id]&&p.up&&p.xdir);
let bad=0;
for(const b of P){const L={'bolt-m3x6':6,'bolt-m3x10':10,'bolt-m3x15':15}[b.id];let a,u,l;
 if(L){a=b.o;u=b.up;l=L}else if(b.id==='support-spacer'){a=add(b.o,b.up,b.length);u=b.up;l=6}else if(b.id==='s-hook-35'){a=add(b.o,b.up,-6);u=b.up;l=6}else continue;
 for(const s of plates){const zd=cr(s.xdir,s.up),d=c[s.id],hs=d.c.filter(h=>h.t==='M3');
  for(const face of (/^l-/.test(s.id)?['y','x']:['y'])){
   const n=face==='y'?s.up:s.xdir; if(Math.abs(dot(u,n))<.99)continue;
   const p0=sub(a,s.o),p1=sub(add(a,u,l),s.o),h0=dot(p0,n),h1=dot(p1,n);
   let lo=0,hi=d.thick;if(face==='x'){lo=-1;hi=0} if(/dc-|servo/.test(s.id)){lo=21.6;hi=24}
   if(Math.max(h0,h1)<lo+.3||Math.min(h0,h1)>hi-.3)continue;
   const t=face==='y'?[dot(p0,s.xdir),dot(p0,zd)]:[dot(p0,s.up),dot(p0,zd)];
   if(s.id.startsWith('battery')&&Math.abs(t[1])>31.5)continue;let w=face==='y'?[d.size[0]/2,d.size[2]/2]:[0,0],o=face==='y'?[d.off[0],d.off[2]]:[0,0];
   if(/^l-/.test(s.id)){const len=face==='y'?[-18,0]:[0,s.id==='l-frame-2x1'?8:s.id==='l-frame-2x6'?58:18];if(t[0]<len[0]-1||t[0]>len[1]+1||Math.abs(t[1])>5)continue}
   else if(Math.abs(t[0]-o[0])>w[0]+1||Math.abs(t[1]-o[1])>w[1]+1)continue;
   if(/^l-/.test(s.id)){const H=face==='y'?[-4,-14]:(s.id==='l-frame-2x1'?[4]:s.id==='l-frame-2x6'?[4,14,24,34,44,54]:[4,14]);const W=s.id==='l-frame-6x6'?[-5,0,5]:[0],e=Math.min(...H.flatMap(h=>W.map(w=>Math.hypot(t[0]-h,t[1]-w))));if(e>.8){bad++;console.log('✘',b.n,'↔',s.n,e.toFixed(1))}continue}
   const e=Math.min(...hs.map(h=>Math.hypot(t[0]-h.p[0]+(s.id.startsWith('battery')?d.off[0]:0),t[1]-h.p[2]-(s.id.startsWith('battery')?21.4:s.id==='battle-u-set'?3.1:0))));
   if(e>(s.id.startsWith('battery')?1.2:.8)){if(s.id==='frame-m-pcb'&&Math.abs(t[0])<33&&Math.abs(t[1])<13)continue;bad++;console.log('✘',b.n,'↔',s.n,e.toFixed(1))}
 }}}
console.log(`${robot}: 구멍 없는 판을 지나는 곳 ${bad}곳`);
