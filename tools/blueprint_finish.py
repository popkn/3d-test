# 간단한 로봇(난이도 1)의 도면 마무리: 조립 차례 · 무게 · 규칙 표 · 도면(svg) · BLUEPRINT.md · blueprint.html · src/<id>/assembly.js
# 생성기가 먼저 정할 것: PARTS_SHEETS {번호: 제목}, WIRING, CHANGES, RULES_OWN(값) → 규칙 줄, FUNCTIONS(장면 함수 설명), MOTION [(머리, [줄])], META, LEARN, (있으면) ORDER(p) → 조립 차례 값
# ── 조립 차례: 도면마다 낮은 것을 먼저, 볼트와 너트는 저마다 조이는 부품 바로 뒤에
def _with_fasteners(parts):
    """볼트와 너트를, 닿아 있는 부품 가운데 가장 나중에 놓이는 것 바로 뒤로 옮긴다. 너트는 제 볼트보다 앞서지 않는다"""
    touch = lambda a, b: all(abs(a['c'][i] - b['c'][i]) < (a['s'][i] + b['s'][i]) / 2 + 0.3 for i in range(3))
    body = [p for p in parts if not p.get('fastener')]; screws = [p for p in parts if p.get('fastener')]
    at = {id(f): max((i for i, p in enumerate(body) if touch(f, p)), default=len(body) - 1) for f in screws}
    for f in screws:
        if f['id'].startswith('nut'): at[id(f)] = max([at[id(f)]] + [at[id(g)] for g in screws if not g['id'].startswith('nut') and touch(f, g)])
    return [q for i, p in enumerate(body) for q in [p] + [f for f in screws if at[id(f)] == i]]
P.sort(key=globals().get('ORDER') or (lambda p: (p['sheet'], p['c'][1] - p['s'][1] / 2)))
P[:] = [q for sh in dict.fromkeys(p['sheet'] for p in P) for q in _with_fasteners([p for p in P if p['sheet'] == sh])]

# ── 무게 · 무게중심
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 6, 'battle-j': 6, 'battle-s': 9, 'battle-t': 3.5, 'battle-u': 9, 'battle-u-set': 27, 'battle-v': 5,
    'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'nut-m3': 0.4, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'dc-motor-400-rs': 42, 'servo-digital': 44,
    'frame-5x13-pcb': 14, 'frame-big-main': 57, 'frame-main-pcb': 28, 'frame-half-pcb': 14, 'frame-m-pcb': 9, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-mid-pcb': 5, 'frame-mid-plastic': 7,
    'frame-option-pcb': 2.2, 'frame-option-plastic': 2.5, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2,
    'l-frame-120-2x2': 2.0, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 5, 'motor-frame-3x3': 3, 'pc-frame-45x60': 5, 'led-board-orange-s': 6, 'led-board-red-s': 6,
    'wheel-50-set': 14, 'wheel-80-buggy-set': 45, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
def mass_center(parts):
    g = sum(part_mass(p) for p in parts)
    return (g, *(sum(p['c'][i] * part_mass(p) for p in parts) / g for i in range(3)))
TOTAL_G, CG_X, CG_Y, CG_Z = mass_center(P)
EXT = [(min(p['c'][a] - p['s'][a] / 2 for p in P), max(p['c'][a] + p['s'][a] / 2 for p in P)) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))
DCS = sum(v for k, v in bom.items() if k.startswith('dc-motor')); SERVOS = bom['servo-digital']
MOTION_NO, LAST_NO = f'{len(PARTS_SHEETS) + 1:02d}', f'{len(PARTS_SHEETS) + 2:02d}'
SHEET_INFO = OrderedDict([('00', ('전체 조립도', None)), *((k, (v, k)) for k, v in PARTS_SHEETS.items()), (MOTION_NO, ('움직임 · 프로그램', None)), (LAST_NO, ('포트 배정 · 검증표', None))])
spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
ELECTRIC = ('battery-case', 'servo', 'cpu-board', 'bt-module', 'sensor', 'dc-motor', 'led-board')
frame_count = sum(1 for p in struct_parts if not p['id'].startswith(ELECTRIC))
assert bom['cpu-board-8m'] == 1 and DCS <= 6 and SERVOS <= 2 and bom['frame-5x13-pcb'] <= 4 and bom['hinge-3x3'] <= 3 and not bom['cap-nut-m3'], '정해진 부품 수를 넘음'
RULES = [
    ('1.1 CPU · 2 모터', f'CPU 보드 1개 · DC {DCS}개 · 서보 {SERVOS}개', True),
    ('3.1 5×13 프레임 · 3.2 경첩', f"{bom['frame-5x13-pcb']}개 · {bom['hinge-3x3']}개", True),
    *RULES_OWN(),
    ('무게', f'{TOTAL_G:.0f} g (건전지 포함). 무게중심 높이 {CG_Y:.0f}, 앞으로 {-CG_Z:.0f}', True),
    ('10.8 · 10.9', '3D에 전선 없음. 로봇 부품만', True),
]
STEPS = []
for no, title in PARTS_SHEETS.items():
    STEPS.append((no, title, f'구조 부품 {sum(1 for p in sheet_parts(no) if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sheet_parts(no) if p.get('fastener')))))
OVERALL_NOTES = [f'{ROBOT_NAME} · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개', f'약 {TOTAL_G:.0f} g', LEARN]

def make_motion():
    sv = Svg(1000, 110 + sum(50 + 21 * len(ls) for _, ls in MOTION))
    title_block(sv, MOTION_NO, '움직임 · 프로그램', LEARN)
    y = 96
    for head, lines in MOTION:
        sv.text(40, y, head, 12.2, '#1d2230', 700); y += 24
        for s_ in lines: sv.text(52, y, s_, 10.4); y += 21
        y += 22
    return sv.out()

def make_wiring():
    W, H = 1260, 300 + 27 * len(RULES) + 24 * len(WIRING) + 38 * len(CHANGES)
    sv = Svg(W, H)
    title_block(sv, LAST_NO, '포트 배정 · 검증표', f'CPU 1 · DC {DCS} · 서보 {SERVOS} · {TOTAL_G:.0f} g')
    ox, y = 50, 96
    sv.text(ox, y, '① 자동 검증', 12.2, '#1d2230', 700); y += 16
    for r, v, ok in RULES:
        sv.add(f'<rect x="{ox}" y="{y}" width="1160" height="25" fill="#f7f9fc" stroke="#d5dde8"/>')
        sv.text(ox + 10, y + 17, ('✔ ' if ok else '✘ ') + r, 10.2, GREEN if ok else RED, 700)
        sv.text(ox + 300, y + 17, v, 9.8)
        y += 27
    y += 22
    sv.text(ox, y, '② CPU 포트 (규칙 10.8: 3D 전선 없음)', 12.2, '#1d2230', 700); y += 14
    sv.add(f'<rect x="{ox}" y="{y}" width="1160" height="22" fill="#1d2230"/>')
    for x, t in ((60, '포트'), (160, '부품'), (520, '자리 · 역할')): sv.text(x, y + 15, t, 10, '#fff', 700)
    y += 22
    for i, w in enumerate(WIRING):
        if i % 2 == 0: sv.add(f'<rect x="{ox}" y="{y}" width="1160" height="24" fill="#eef2f7"/>')
        sv.add(f'<rect x="58" y="{y + 4}" width="58" height="16" rx="3" fill="{YELLOW}"/>')
        sv.text(87, y + 15, w[0], 9.0, '#1d2230', 700, 'middle')
        sv.text(160, y + 15, w[1], 10.0, '#1d2230', 700)
        sv.text(520, y + 15, w[3], 9.6)
        y += 24
    y += 24
    sv.text(ox, y, '③ 설계하며 고친 점', 12.2, '#1d2230', 700); y += 16
    for i, (k, b, c) in enumerate(CHANGES):
        if i % 2 == 0: sv.add(f'<rect x="{ox}" y="{y}" width="1160" height="36" fill="#eef2f7"/>')
        sv.text(ox + 10, y + 15, f'{k} · {b}', 9.8, '#1d2230', 700)
        sv.text(ox + 10, y + 30, c[:118], 8.9, '#2fae67', 600)
        y += 38
    return sv.out()

def make_md(all_items):
    o = []; a = o.append
    def table(head, rows):
        a('| ' + ' | '.join(head) + ' |'); a('|' + '---|' * len(head))
        for r in rows: a('| ' + ' | '.join(str(v) for v in r) + ' |')
        a('')
    script = f'tools/{ROBOT_ID.replace("-", "_")}_blueprint.py'
    a(f'# {ROBOT_NAME} 설계도면'); a('')
    a(f'1단계 설계서(`/mnt/project-files/{ROBOT_ID}/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md)를 따릅니다.'); a('')
    a(f'다시 만들기: `python3 {script}` · 검사: `node tools/check-rules.mjs {ROBOT_ID}` · `node tools/check-overlap.mjs {ROBOT_ID} --sweep`'); a('')
    a('단위는 mm이고 x 오른쪽, y 위, 앞 = −z, 원점은 바닥의 로봇 가운데입니다.'); a('')
    a('## 1. 설계하며 고친 점'); a(''); table(('항목', '처음', '지금'), CHANGES)
    a('## 2. 개요'); a('')
    table(('항목', '값'), [('배우는 것', LEARN), ('크기', f'폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm'), ('무게', f'{TOTAL_G:.0f} g (건전지 포함)'), ('부품 수', f'뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종)')])
    a('## 3. 장면을 움직이는 함수'); a('')
    for f in FUNCTIONS: a('- ' + f)
    a('- 움직이는 묶음: ' + ' · '.join(f'`{k}`' for k in PIVOTS)); a('')
    a('## 4. 검증'); a(''); table(('항목', '결과', '판정'), [(r, v, '✔' if ok else '✘') for r, v, ok in RULES])
    a('## 5. 도면'); a('')
    for no, (title, grp) in SHEET_INFO.items(): a(f'### 도면 {no} · {title}'); a(''); a(f'![도면 {no}](sheets/{no}.svg)'); a('')
    a('## 6. 부품 배치'); a('')
    for no, title in PARTS_SHEETS.items():
        a(f'### {no} {title}'); a('')
        table(('번호', '부품', 'id', '중심 (X, Y, Z)', '크기', '메모'), [(all_items.get(no, {}).get(key(p), ('·',))[0], p['name'], f"`{p['id']}`", '({:g}, {:.1f}, {:.1f})'.format(*p['c']), '{:.1f} × {:.1f} × {:.1f}'.format(*p['s']), p['note']) for p in sheet_parts(no) if not p.get('fastener')])
    a('## 7. 조립 순서'); a(''); table(('도면', '파트', '체결 부품'), [(sh, nm, ', '.join(f'{NAMES[k]} × {v}' for k, v in d.items()) or '—') for sh, nm, _, d in STEPS])
    a('## 8. 포트'); a(''); table(('포트', '부품', '역할'), [(w[0], w[1], w[3]) for w in WIRING])
    a('## 9. 부품표 (BOM)'); a('')
    rows = []
    for pid, n in sorted(bom.items(), key=lambda kv: (kv[0].startswith(('bolt', 'nut')), kv[0])):
        rows.append((f'`{pid}`', NAMES[pid] + (' (' + ' · '.join(f'{k} mm × {v}' for k, v in sorted(spacers.items())) + ')' if pid == 'support-spacer' else ''), n))
    table(('부품 id', '이름', '수량'), rows + [('', '**합계**', f'**{sum(bom.values())}**')])
    return '\n'.join(o)

os.makedirs(SHEETS, exist_ok=True)
def _write(path, text): open(path, 'w', encoding='utf-8').write(text)
all_items = {}
_write(os.path.join(SHEETS, '00.svg'), make_overall())
for no in PARTS_SHEETS:
    svg, all_items[no] = make_sheet(no)
    _write(os.path.join(SHEETS, f'{no}.svg'), svg)
_write(os.path.join(SHEETS, f'{MOTION_NO}.svg'), make_motion())
_write(os.path.join(SHEETS, f'{LAST_NO}.svg'), make_wiring())
_write(os.path.join(OUT, 'BLUEPRINT.md'), make_md(all_items))

html = ['<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">',
        f'<title>{ROBOT_NAME} 설계도면</title><style>body{{margin:0;background:#e9edf3;font-family:"Noto Sans KR",sans-serif}}nav{{position:sticky;top:0;background:#1d2230;padding:10px 16px;display:flex;gap:8px;flex-wrap:wrap;z-index:1}}'
        'nav a{color:#fff;text-decoration:none;font-size:13px;padding:4px 8px;border-radius:4px;background:#2f3a52}section{padding:16px}section svg{width:100%;height:auto;background:#fff;box-shadow:0 1px 4px rgba(0,0,0,.15)}</style></head><body><nav>']
for no, (title, grp) in SHEET_INFO.items():
    html.append(f'<a href="#s{no}">{no} {title}</a>')
html.append('</nav>')
for no in SHEET_INFO:
    html.append(f'<section id="s{no}">' + open(os.path.join(SHEETS, f'{no}.svg'), encoding='utf-8').read() + '</section>')
html.append('</body></html>')
open(os.path.join(OUT, 'blueprint.html'), 'w', encoding='utf-8').write('\n'.join(html))

def _r3(v): return [round(float(x), 3) for x in v]
def _pack(p):
    d = {'s': p['sheet'], 'id': p['id'], 'n': p['name'], 'c': _r3(p['c']), 'z': _r3(p['s']), 'o': _r3(p['origin'])}
    if p.get('h'): d['h'] = p['h']
    for k in ('up', 'xdir', 'exp'):
        if p.get(k) is not None: d[k] = [round(float(x), 5) for x in p[k]] if k != 'exp' else _r3(p[k])
    for k in ('length', 'axis', 'fastener', 'group', 'use', 'role', 'bend', 'bendBy', 'swap'):
        if p.get(k) is not None: d[k] = p[k]
    return d
asm = [_pack(p) for p in P]

meta = {
    'version': 1, **META, 'pivots': PIVOTS,
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0}
os.makedirs(os.path.join(ROOT, 'src', ROBOT_ID), exist_ok=True)
_js = lambda v: json.dumps(v, ensure_ascii=False)
_write(os.path.join(ROOT, 'src', ROBOT_ID, 'assembly.js'), '\n'.join((
    f'// {ROBOT_NAME} 조립 데이터 — tools/{ROBOT_ID.replace("-", "_")}_blueprint.py가 자동 생성 (직접 고치지 말 것)',
    'export const SHEETS = ' + _js(PARTS_SHEETS) + ';',
    'export const BOM = ' + _js(dict(bom)) + ';',
    'export const BOM_TOTAL = ' + str(sum(bom.values())) + ';',
    'export const SPACERS = ' + _js({str(k): v for k, v in sorted(spacers.items())}) + ';',
    'export const TRACK = ' + _js(meta) + ';',
    'export const EXPERIMENT = [];',
    'export default ' + _js(asm) + ';')) + '\n')
print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · 무게중심 {CG_X:.0f}, {CG_Y:.0f}, {CG_Z:.0f}')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
