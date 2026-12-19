// 조립도 SVG 용량 줄이기 (4단계 최적화). sheets.mjs 다음에 돌린다.
// 사용법: node app/scripts/slim-sheets.mjs [로봇 id ...]   (없으면 전부)
// 앱은 조립도를 <img>로 보여 주므로 마우스 툴팁(<title>)은 보이지 않는다. 보이는 그림은 바꾸지 않는다.
//  1) 부품 이름 툴팁 <title> 지우기 (svg 맨 위 제목은 남김)
//  2) fill="none"인 도형의 fill-opacity 지우기 (그려지는 채움이 없음)
//  3) 태그 사이 줄바꿈 · 공백 지우기
import { readFileSync, writeFileSync, readdirSync, statSync } from 'node:fs';
import { resolve, dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const dir = resolve(dirname(fileURLToPath(import.meta.url)), '../robots/sheets');
const only = process.argv.slice(2);

//  4) 숫자 끝 ".0" 지우기, 기본값 rx="0" 지우기
//  6) 글자 속 맨 & · < 를 &amp; · &lt; 로 (안 고치면 그 도면은 휴대폰에서 아예 안 그려짐)
//  5) 여러 번 반복되는 색 · 선 묶음(fill · fill-opacity · stroke · stroke-width)을 CSS 클래스 하나로
const PAINT = /\s(fill|fill-opacity|stroke|stroke-width)="([^"]*)"/g;

function classify(svg) {
  if (/<style[\s>]|\sclass="/.test(svg)) return svg;   // 이미 클래스를 쓰는 도면은 건드리지 않음
  const key = (attrs) => [...attrs.matchAll(PAINT)].map((m) => `${m[1]}:${m[2]}`).join(';');
  const count = new Map();
  for (const m of svg.matchAll(/<(rect|circle|ellipse|polygon|polyline|path|line)\b([^>]*)>/g)) {
    const k = key(m[2]);
    if (k) count.set(k, (count.get(k) || 0) + 1);
  }
  const names = new Map();
  for (const [k, n] of [...count].sort((a, b) => b[1] - a[1])) if (n >= 3) names.set(k, 'c' + names.size.toString(36));
  if (!names.size) return svg;
  const body = svg.replace(/<(rect|circle|ellipse|polygon|polyline|path|line)\b([^>]*)>/g, (m, tag, attrs) => {
    const name = names.get(key(attrs));
    return name ? `<${tag} class="${name}"${attrs.replace(PAINT, '')}>` : m;
  });
  const css = [...names].map(([k, n]) => `.${n}{${k}}`).join('');
  return body.replace(/(<svg\b[^>]*>)/, `$1<style>${css}</style>`);
}

export function slim(svg) {
  return classify(svg
    .replace(/&(?![a-zA-Z]+;|#\d+;|#x[0-9a-fA-F]+;)/g, '&amp;')
    .replace(/<(?=[\s\d=(±])/g, '&lt;')
    .replace(/(\s(?:x|y|x1|x2|y1|y2|cx|cy|r|rx|ry|width|height)="-?\d+)\.0"/g, '$1"')
    .replace(/\srx="0"/g, ''))
    .replace(/(<(?:rect|circle|ellipse|polygon|polyline|path|line|g)\b[^>]*?)>\s*<title>[^<]*<\/title>\s*<\/(rect|circle|ellipse|polygon|polyline|path|line)>/g, '$1/>')
    .replace(/<title>[^<]*<\/title>/g, (m, i) => (i < 400 ? m : ''))
    .replace(/(<[a-z]+\b[^>]*\bfill="none"[^>]*?)\s+fill-opacity="[^"]*"/g, '$1')
    .replace(/(<[a-z]+\b[^>]*?)\s+fill-opacity="[^"]*"([^>]*\bfill="none")/g, '$1$2')
    .replace(/>\s+</g, '><');
}

let before = 0, after = 0;
for (const id of readdirSync(dir)) {
  const d = join(dir, id);
  if (!statSync(d).isDirectory() || (only.length && !only.includes(id))) continue;
  let b = 0, a = 0;
  for (const f of readdirSync(d).filter((f) => f.endsWith('.svg'))) {
    const p = join(d, f), s = readFileSync(p, 'utf8'), t = slim(s);
    b += Buffer.byteLength(s); a += Buffer.byteLength(t);
    if (t !== s) writeFileSync(p, t);
  }
  before += b; after += a;
  console.log(`${id}: ${(b / 1024).toFixed(0)} KB → ${(a / 1024).toFixed(0)} KB`);
}
console.log(`전체: ${(before / 1024).toFixed(0)} KB → ${(after / 1024).toFixed(0)} KB`);
