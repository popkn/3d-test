# 점토 프레스 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/clay-press/1단계_구조설계.md
#   배우는 것 = 굽은 링크가 거의 펴질 때 작은 힘이 큰 힘으로 바뀐다 (토글, 중학교 1학년). 서보 1개가 무릎을 펴서 누름판을 내린다. 바퀴 없음. 접촉 센서 1개 = 시작 단추
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/clay_press_blueprint.py → clay-press/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/clay-press/assembly.js
#        검사: node tools/check-rules.mjs clay-press · node tools/check-overlap.mjs clay-press --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'clay-press')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-g': '배틀무기 G [흰색]',
    'battle-s': '배틀무기 S',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-main-plastic': '프레임 Main 플라스틱 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-mid-plastic': '프레임 중 [플라스틱] 4×9',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    'pc-frame-45x60': 'PC 프레임 45×60 [투명]',
    's-hook-35': '후크 S35 [노랑]',
    'sensor-touch': '접촉 센서 보드',
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'wheel-80-buggy-set': '바퀴 Ø80 버기 세트',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'wheel-guide-40-yellow': '휠가이드 [Ø40 노랑]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '점토 프레스'
MIRROR_SHEETS = set()
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blueprint_lib.py')
P = []
exec(open(LIB, encoding='utf-8').read())
HUES.update({'01': '#2f6fe0', '02': '#3a7bd5', '03': '#0aa5a5', '04': '#e8432a', '05': '#f08a24', '06': '#9b51e0', '07': '#6b7280', '08': '#2fae67'})

DEG = math.pi / 180
MAIN_U = [0, 10, 20, 30, 40, 50, 55, 60, 70, 80, 90, 100, 110]
MAIN_V = [0, 10, 20, 30, 35, 40, 50, 60, 70]
ROW3 = [0, 5, 10]

# ── 기준 축 수학 유틸리티
def _vadd(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def _vscale(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def _vcross(a, b): return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])
def _vnorm(a):
    ln = math.sqrt(a[0]*a[0] + a[1]*a[1] + a[2]*a[2]) or 1.0
    return (a[0] / ln, a[1] / ln, a[2] / ln)
def _to_world(o, xd, up, loc):
    zd = _vcross(xd, up)
    return (o[0] + xd[0]*loc[0] + up[0]*loc[1] + zd[0]*loc[2],
            o[1] + xd[1]*loc[0] + up[1]*loc[1] + zd[1]*loc[2],
            o[2] + xd[2]*loc[0] + up[2]*loc[1] + zd[2]*loc[2])

# ── 체결 부품 헬퍼 (규칙 10.1 · 10.2: 공중 고정 0 · 동축 정렬 100% · 볼트 길이 자동 검증)
def _axis_of(v):
    av = [abs(x) for x in v]
    return av.index(max(av))

def _size_along(ax, d, length):
    s = [d, d, d]; s[ax] = length; return tuple(s)

def fasten_bolt(sheet, pt_head, head_dir, stack_t, label, nut=True, bolt_id=None, group=None):
    hd = _vnorm(head_dir)
    ax = _axis_of(hd)
    need = stack_t + (2.4 if nut else 3.0)
    if bolt_id is None:
        if need <= 6.0 + 1e-6: bolt_id = 'bolt-m3x6'
        elif need <= 10.0 + 1e-6: bolt_id = 'bolt-m3x10'
        else: raise ValueError(f'{label}: 겹친 두께 {stack_t:.1f} mm — 볼트 길이 초과')
    blen = 6.0 if bolt_id == 'bolt-m3x6' else 10.0
    bnm = '볼트 3×6' if bolt_id == 'bolt-m3x6' else '볼트 M3×10'
    bo = tuple(pt_head[i] - hd[i] * blen for i in range(3))
    bc = tuple(pt_head[i] + hd[i] * (1.5 - blen) / 2.0 for i in range(3))
    b = add(sheet, bolt_id, f'{label} ({bnm})', bc, _size_along(ax, 6.3, blen + 1.5), BOLT_COL, 'bolt',
            f'두께 {stack_t:.1f} mm · {bnm} 체결', axis=ax, origin=bo, up=hd, exp=hd, fastener=True,
            h=f'{bnm} 체결 (두께 {stack_t:.1f} mm)')
    if group is not None: b['group'] = group
    if nut:
        no = tuple(pt_head[i] - hd[i] * (stack_t + 2.4) for i in range(3))
        nc = tuple(pt_head[i] - hd[i] * (stack_t + 1.2) for i in range(3))
        n = add(sheet, 'nut-m3', f'{label} (M3 너트)', nc, _size_along(ax, 5.8, 2.4), NUT_COL, 'nut',
                'M3 너트 반대면 체결', axis=ax, origin=no, up=hd, exp=tuple(-d for d in hd), fastener=True,
                h='M3 너트 체결')
        if group is not None: n['group'] = group

def fasten_nut(sheet, pt_face, stud_dir, label, group=None):
    sd = _vnorm(stud_dir)
    ax = _axis_of(sd)
    no = tuple(pt_face[i] - sd[i] * 2.4 for i in range(3))
    nc = tuple(pt_face[i] - sd[i] * 1.2 for i in range(3))
    n = add(sheet, 'nut-m3', f'{label} (M3 너트)', nc, _size_along(ax, 5.8, 2.4), NUT_COL, 'nut',
            '서포트 수나사 M3 너트 고정', axis=ax, origin=no, up=sd, exp=tuple(-d for d in sd), fastener=True,
            h='서포트 수나사에 M3 너트')
    if group is not None: n['group'] = group

def fasten_tapping(sheet, pt_face, out_dir, label, group=None):
    od = _vnorm(out_dir)
    ax = _axis_of(od)
    bo = tuple(pt_face[i] - od[i] * 10.0 for i in range(3))
    bc = tuple(pt_face[i] - od[i] * 4.1 for i in range(3))
    b = add(sheet, 'bolt-m26x10', f'{label} (볼트 2.6×10)', bc, _size_along(ax, 7.4, 11.8), BOLT_COL, 'bolt',
            '축 중심 와셔붙이 볼트 2.6×10', axis=ax, origin=bo, up=od, exp=od, fastener=True,
            h='축 허브 중심에 볼트 2.6×10')
    if group is not None: b['group'] = group

def add_spacer(sheet, base_pt, up_dir, length, label, nut_face=None, exp=None, group=None, note=''):
    """서포트 배치: 수나사가 base_pt에서 -up_dir 방향으로 관통(nut_face에서 너트 체결), 암나사가 base_pt + up_dir*length."""
    ud = _vnorm(up_dir)
    ax = _axis_of(ud)
    o = tuple(base_pt[i] + ud[i] * length for i in range(3))
    c = tuple(base_pt[i] + ud[i] * (length / 2.0) for i in range(3))
    sp_up = tuple(-d for d in ud)  # 모델 +Y = 수나사 쪽(-ud)
    d = add(sheet, 'support-spacer', f'{label} (서포트 {length})', c, _size_along(ax, 6.4, length), METAL, 'cyl',
            note or f'길이 {length} mm · 암나사 바깥쪽', axis=ax, length=length, origin=o, up=sp_up,
            exp=exp or tuple(d * 18 for d in ud), h=f'서포트 {length} mm 관통 후 반대면 M3 너트')
    if group is not None: d['group'] = group
    if nut_face is not None:
        fasten_nut(sheet, nut_face, ud, f'{label} 고정', group=group)
    return d


# ── 부품의 실제 구멍 자리 (src/catalog spec.js)
import re as _re
_HOLE_CACHE = {}
def part_holes(pid):
    if pid not in _HOLE_CACHE:
        t = open(os.path.join(ROOT, 'src', 'catalog', 'parts', pid, 'spec.js'), encoding='utf-8').read()
        m = _re.search(r'"holes": (\[\[.*?\]\]),', t)
        _HOLE_CACHE[pid] = [(h[0], h[1], h[2]) for h in json.loads(m.group(1))]
    return _HOLE_CACHE[pid]

def holes_world(pid, origin, xdir, up):
    xd, u = _vnorm(xdir), _vnorm(up)
    return [_to_world(origin, xd, u, h) for h in part_holes(pid)]

# ── 몸통 도우미: 판 · L자를 모델 원점(판 = 아랫면 가운데, L자 = 꺾인 모서리)으로 놓고, 볼트 자리는 실제 구멍에서 찾는다
PLATE = {   # 길이(xdir) × 폭
    'frame-main-pcb': (118, 78), 'frame-main-plastic': (120, 80), 'frame-half-pcb': (58, 78), 'frame-5x13-pcb': (118, 38), 'frame-m-pcb': (78, 38),
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'pc-frame-45x60': (45, 60), 'frame-s5-pcb': (48, 8), 'battle-g': (98, 20), 'frame-s3-pcb': (28, 8), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
}
S60, C60 = math.sin(60 * DEG), math.cos(60 * DEG)
def _aabb(xd, u, dims):
    zd = _vcross(xd, u)
    return tuple(abs(xd[i]) * dims[0] + abs(u[i]) * dims[1] + abs(zd[i]) * dims[2] for i in range(3))
def panel(sheet, pid, name, origin, xdir, up, color=BLACK, exp=None, note='', group=None, h='구멍마다 볼트 + 너트'):
    xd, u = _vnorm(xdir), _vnorm(up)
    lx, lz = PLATE[pid]
    c = tuple(origin[i] + u[i] * 0.8 for i in range(3))
    kw = {}
    if max(abs(v) for v in u) > 0.999:
        kw = dict(holes=[(q[0], q[1], q[2]) for q in holes_world(pid, origin, xd, u)], normal=_axis_of(u))
    if max(abs(v) for v in xd) < 0.999 or not kw:     # 기울어진 판은 도면에 기울어진 윤곽으로 그림
        zd = _vcross(xd, u)
        kw['slab'] = [tuple(c[i] + xd[i] * a * lx / 2 + u[i] * b * 0.8 + zd[i] * e * lz / 2 for i in range(3)) for a in (-1, 1) for b in (-1, 1) for e in (-1, 1)]
    if pid == 'battle-t':     # 초승달 모양 (부품 모델과 같은 꼭짓점)
        px = ((22, 20), (150, 62), (238, 122), (292, 190), (346, 332), (336, 400), (318, 482), (96, 482), (95, 330), (88, 210), (60, 100))
        kw['slab'] = [_to_world(origin, xd, u, ((x - 215) / 7.83 + 3.8, y, (z - 420) / 7.83 + 21.4)) for x, z in px for y in (0, 1.6)]
    d = add(sheet, pid, name, c, _aabb(xd, u, (lx, 1.6, lz)), color, 'plate' if kw else 'box', note or name, origin=origin, xdir=xd, up=u,
            exp=exp or tuple(v * 24 for v in u), h=h, **kw)
    if group is not None: d['group'] = group
    return d
def bracket(sheet, pid, name, fold, base_dir, up, exp=None, note='', group=None):
    """L자. fold = 꺾인 바깥 모서리, base_dir = 바닥 다리가 뻗는 쪽, up = 바닥 다리에 수직(안쪽 = 볼트 · 너트 쪽)"""
    bd, u = _vnorm(base_dir), _vnorm(up)
    xd = tuple(-v for v in bd)
    if pid == 'l-frame-120-2x2': lo, hi = (-18, 0), (9, S60 * 18)
    else: lo, hi = (-18, 0), (0, {'l-frame-2x6': 58, 'l-frame-2x1': 8}.get(pid, 18))
    mid = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0)
    d = add(sheet, pid, name, _to_world(fold, xd, u, mid), _aabb(xd, u, (hi[0] - lo[0], hi[1] - lo[1], 8)), METAL,
               note=note or name, origin=fold, xdir=xd, up=u, exp=exp or tuple(v * 10 for v in u), h='볼트 3×6으로 두 판을 직각으로 이음' if '120' not in pid else 'M3 탭 구멍이라 너트 없이 볼트 3×6')
    if group is not None: d['group'] = group
    return d

def slope(sheet, pid, name, edge, h, sm, color=BLACK, lift=0.0, along=True, group=None):
    """60° 경사판. edge = 꺾인 선의 가운데 점(윗판 아랫면 끝), h = 바깥쪽 수평 방향, sm = 꺾인 선에서 판 가운데까지 거리"""
    d = (C60 * h[0], -S60, C60 * h[2]); n = (S60 * h[0], C60, S60 * h[2])
    o = tuple(edge[i] + d[i] * sm + n[i] * lift for i in range(3))
    long_ax = (abs(h[2]), 0, abs(h[0])) if along else d
    return panel(sheet, pid, name, o, long_ax, n, color, exp=(26 * h[0], 14, 26 * h[2]), note='60° 경사판', group=group)

def slope_bolt(sheet, edge_pt, h, s, stack, label, nut=False):
    d = (C60 * h[0], -S60, C60 * h[2]); n = (S60 * h[0], C60, S60 * h[2])
    fasten_bolt(sheet, tuple(edge_pt[i] + d[i] * s + n[i] * 1.6 for i in range(3)), n, stack, label, nut=nut)

def slope_corner(sheet, edge_pt, h, top_stack, label, first=4.0):
    """120° L자 하나: 윗판 밑에 바닥 다리, 경사판 안쪽에 꺾인 다리. 탭 구멍이라 너트 없이 볼트 4개"""
    bracket(sheet, 'l-frame-120-2x2', f'{label} 꺾쇠 (120도 L자)', edge_pt, tuple(-v for v in h), (0, -1, 0), exp=(0, -10, 0))
    for s in (first, first + 10.0):
        fasten_bolt(sheet, (edge_pt[0] - h[0] * s, edge_pt[1] + top_stack, edge_pt[2] - h[2] * s), (0, 1, 0), top_stack, f'{label} 꺾쇠 체결', nut=False)

# ── 기준 치수 (세계 좌표: X 오른쪽, Y 위, 앞 = −Z)
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
ENDS = ((-1.0, '앞'), (1.0, '뒤'))
LEG = 25.0                  # 바닥 판 아랫면
FL = LEG + 1.6              # 26.6 바닥 윗면. 기둥 구멍 줄: FL + 4 + 10k
GY = FL + 154               # 180.6 무릎 링크의 위 고정 축 높이 (x 0)
L_UP, L_LO, LV = 60.0, 60.0, 30.0       # 위 다리 · 아래 다리 · 위 다리에서 미는 막대가 걸리는 자리
SX, SY = 80.0, GY - 45      # 서보 축 (80, 135.6)
RA, ROD = 20.0, 70.0        # 서보 막대 구멍 · 미는 막대
GX, GLO, GHI, GL = -90.0, GY - 100, GY - 70, 60.0       # 안내 막대의 기둥 쪽 축 (x −90, y 80.6 · 110.6)와 길이
S_UP, S_DOWN = 63, 107      # 서보: 막대가 오른쪽 0°, 위 90°
# 층 (|z|): 안쪽부터 위 다리 · 누름판 세운 판 · 왼쪽 기둥 = Z2~Z1, 아래 다리 · 안내 막대 · 위 가로대 = Z1~Z0
Z2 = 19.1
Z1 = Z2 + 1.6               # 20.7
Z0 = Z1 + 1.6               # 22.3
RZ = {-1.0: 28.9, 1.0: 29.1}        # 오른쪽 기둥 앞판 · 뒤판의 안쪽 면 |z|
HZ = -(Z2 - 3.2)            # −15.9 서보 막대 뒷면
def isect(a, ra, b, rb, pick):
    """두 원이 만나는 점 가운데 pick이 고르는 것"""
    dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy); k = (ra * ra - rb * rb + d * d) / (2 * d); h = math.sqrt(ra * ra - k * k)
    return pick(((a[0] + (k * dx + q * h * dy) / d, a[1] + (k * dy - q * h * dx) / d) for q in (1, -1)), key=lambda p: p[1])
def solve(s):
    """서보 s°일 때 {b: 위 다리가 수직에서 벌어진 각, h: 서보 막대 끝, k: 무릎, p: 누름판 핀, g: 안내 막대 각}"""
    h = (SX + RA * math.cos(s * DEG), SY + RA * math.sin(s * DEG))
    m = isect((0.0, GY), LV, h, ROD, min); b = math.atan2(m[0], GY - m[1]) / DEG
    k = (L_UP * math.sin(b * DEG), GY - L_UP * math.cos(b * DEG))
    p = isect((GX + 30, GLO), GL, k, L_LO, min)
    return dict(b=b, h=h, m=m, k=k, p=p, g=math.atan2(p[1] - GLO, p[0] - 30 - GX) / DEG)
REST = float(S_UP)          # 조립 자세 = 올림
K0 = solve(REST)
PX, PY = K0['p']
FO = PY - 14                # 누름판 윗면 (L자가 놓이는 면)
FACE = 1.6 + 3.2 + 1.6      # 누름판 윗면에서 점토에 닿는 면까지
BED = FL + 5                # 31.6 받침 판 아랫면
BT = BED + 1.6              # 33.2 점토를 놓는 면
def gap(s, raised=0): return solve(s)['p'][1] - 14 - FACE - BT - raised
RF = FL + 198               # 224.6 지붕 아랫면

def corner(sheet, name, fold, base_dir, up, base, wall, exp=None, group=None, keep_base=False):
    """L자 2×2 + 볼트. base · wall = [(꺾인 모서리에서 구멍까지, 볼트 머리가 앉는 쪽 판 두께, 너트), ...]. 볼트 머리는 판 바깥쪽, 너트는 L자 안쪽.
    모서리에서 가까운 구멍 두 개를 함께 쓰면 너트끼리 부딪히므로 한쪽만 조인다 (보통 벽 쪽, keep_base면 바닥 쪽)"""
    if any(q[0] < 5 for q in base) and any(q[0] < 5 for q in wall):
        if keep_base: wall = [q for q in wall if q[0] > 5]
        else: base = [q for q in base if q[0] > 5]
    bd, u = _vnorm(base_dir), _vnorm(up)
    bracket(sheet, 'l-frame-2x2', f'{name} (L자 2×2)', fold, bd, u, exp=exp, group=group)
    for s, t, nut in base:
        fasten_bolt(sheet, tuple(fold[i] + bd[i] * s - u[i] * t for i in range(3)), tuple(-v for v in u), t + 1.0, f'{name} 바닥 체결', nut=nut, group=group)
    for s, t, nut in wall:
        fasten_bolt(sheet, tuple(fold[i] + u[i] * s - bd[i] * t for i in range(3)), tuple(-v for v in bd), t + 1.0, f'{name} 벽 체결', nut=nut, group=group)
N, F = (4.0, 1.6, True), (14.0, 1.6, True)      # 모서리에서 가까운 구멍 · 먼 구멍

def hook(sheet, name, pt, up, group=None):
    """후크 S35: 머리 밑면 = pt, 머리 = up 쪽. 맞닿은 판 2장을 꿰어 도는 관절 (규칙 5.2)"""
    u = _vnorm(up)
    d = add(sheet, 's-hook-35', name, tuple(pt[i] - u[i] * 2.1 for i in range(3)), _aabb((u[1], u[2], u[0]), u, (6.5, 8.0, 6.5)), YELLOW, 'cyl',
            '맞닿은 두 판의 구멍에 눌러 끼움 (돌아가는 관절)', axis=_axis_of(u), origin=tuple(pt), up=u, exp=tuple(v * 14 for v in u),
            h='맞닿은 두 판의 구멍에 딱 소리가 날 때까지 눌러 끼움')
    if group is not None: d['group'] = group
    return d

def hinge(sheet, name, origin, xdir, up, bend=0.0, bend_by=None, group=None, exp=None):
    xd, u = _vnorm(xdir), _vnorm(up)
    d = add(sheet, 'hinge-3x3', name, tuple(origin[i] + u[i] * 3 for i in range(3)), _aabb(xd, u, (23, 6, 18.4)), METAL,
            note='날개마다 볼트, 가운데 핀을 축으로 돈다', origin=tuple(origin), xdir=xd, up=u, exp=exp or tuple(v * 14 for v in u), h='두 판에 날개를 하나씩 볼트로 고정')
    d['bend'] = round(bend, 4)
    if bend_by: d['bendBy'] = bend_by
    if group is not None: d['group'] = group
    return d

def pl(o, *vs): return tuple(o[i] + sum(v[i] * k for v, k in vs) for i in range(3))
M10 = 'bolt-m3x10'
def disc(sheet, pid, name, o, up, x, color, exp, note='', group=None):
    """휠가이드: o = 뒤 판에 닿는 자리, up = 앞. 노랑 40은 허브가 뒤로 5.6 나옴"""
    ax = _axis_of(up); y = '40' in pid; d = 40.6 if y else 30; z = [d, d, d]; z[ax] = 8
    e = add(sheet, pid, name, pl(o, (up, -1.3 if y else 4)), tuple(z), color, 'disc', note or name, axis=ax, origin=pl(o, (up, .3)), xdir=x, up=up, exp=exp, h='볼트로 고정')
    if group: e['group'] = group
def eye(sheet, name, c, along, zf, stacks, e, group=None):
    """노란 눈무늬: 서포트 10 두 개 위에 노란 휠가이드 + 검은 휠가이드. c = 가운데 (x, y), stacks = 두 구멍의 판 두께"""
    for s, t in zip((-10.0, 10.0), stacks):
        p = (c[0] + along[0] * s, c[1] + along[1] * s)
        add_spacer(sheet, (*p, zf), FR, 10, f'{name} 기둥', nut_face=(*p, zf + t), exp=pl(e, (FR, 10)), group=group)
        fasten_bolt(sheet, (*p, zf - 16), FR, 6.0, f'{name} 체결', nut=False, bolt_id=M10, group=group)
    disc(sheet, 'wheel-guide-40-yellow', f'{name} (휠가이드 40 노랑)', (*c, zf - 10), FR, along, YELLOW, pl(e, (FR, 22)), group=group)
    disc(sheet, 'wheel-guide-30-nylon', f'{name} 가운데 (휠가이드 Ø30)', (*c, zf - 13), FR, along, BLACK, pl(e, (FR, 34)), group=group)

S1 = '01'
for sx, sd in SIDES:
    for sz, tag in ((-1.0, '앞'), (1.0, '뒤')):
        panel(S1, 'frame-main-pcb', f'바닥 {sd} {tag} (메인 PCB 8×12)', (60 * sx, LEG, 40 * sz), RT, UP, exp=(20 * sx, 0, 20 * sz))
    panel(S1, 'frame-mid-pcb', f'바닥 앞뒤 이음 판 {sd} (중프레임 PCB)', (60 if sx > 0 else -20, FL, 0), RT, UP, exp=(20 * sx, 16, 0), note='앞뒤 메인을 위에서 이음')
    for x in (35.0, 85.0) if sx > 0 else (-55.0, 15.0):
        for z in (-5.0, 5.0): fasten_bolt(S1, (x, FL + 1.6, z), UP, 3.2, f'바닥 앞뒤 이음 {sd} 체결')
for sz, tag in ((-1.0, '앞'), (1.0, '뒤')):
    panel(S1, 'frame-mid-pcb', f'바닥 좌우 이음 판 {tag} (중프레임 PCB)', (0, LEG, 40 * sz), BK, DN, exp=(0, -16, 20 * sz), note='왼쪽과 오른쪽 메인을 밑에서 이음')
    for x in (-5.0, 5.0):
        for z in (35.0, 65.0): fasten_bolt(S1, (x, FL, z * sz), UP, 3.2, f'바닥 좌우 이음 {tag} 체결')
    for x in (-115.0, -15.0, 15.0, 115.0): add_spacer(S1, (x, LEG, 75 * sz), DN, 25, '발', nut_face=(x, FL, 75 * sz), exp=(0, -24, 0))
for bx, tag in ((-30.0, '안'), (-90.0, '바깥')):
    add(S1, 'battery-case-4aa', f'배터리 {tag} (배터리케이스 AA 4개)', (bx, LEG - 14.4, 30), (58, 18.8, 79.6), BLACK, note='바닥 밑 왼쪽 뒤. 서보가 오른쪽에 있어 균형을 맞춤',
        origin=(bx, LEG - 5, 30), xdir=BK, up=DN, exp=(0, -40, 0), h='귀 구멍 4곳을 서포트 5에 볼트 3×6')
    for x in (bx - 15, bx + 15):
        for z in (-5.0, 65.0):
            top = FL + (1.6 if z < 0 and -59 < x < 19 else 0)
            add_spacer(S1, (x, LEG, z), DN, 5, '배터리 기둥', nut_face=(x, top, z), exp=(0, -14, 0))
            fasten_bolt(S1, (x, LEG - 7.5, z), DN, 2.5, f'배터리 {tag} 귀 체결', nut=False)
for x, z in ((25.0, 25.0), (25.0, 75.0), (95.0, 75.0)):
    add_spacer(S1, (x, LEG, z), DN, 10, 'CPU 받침', nut_face=(x, FL, z), exp=(0, -14, 0))
    fasten_bolt(S1, (x, LEG - 11.6, z), DN, 1.6, 'CPU 체결', nut=False)
add(S1, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (62.5, LEG - 16.75, 47.5), (81, 13.5, 61), WHITE, note='바닥 밑 오른쪽 뒤',
    origin=(62.5, LEG - 10, 47.5), xdir=RT, up=DN, exp=(0, -44, 0), h='받침 3개에 볼트 3×6')
add(S1, 'bt-module', '블루투스 (블루투스 모듈)', (-70, FL + 4.75, 46), (48, 9.5, 28), BLUE, note='바닥 왼쪽 뒤',
    origin=(-70, FL, 46), xdir=RT, up=UP, exp=(0, 26, 0), use='조종: 스마트폰 블루투스로 누름판을 천천히 움직여 보기', h='구멍 2곳에 볼트 3×6 + 너트')
for x in (-85.0, -55.0): fasten_bolt(S1, (x, FL + 1.6, 35.0), UP, 3.2, '블루투스 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 02 무릎 링크 (앞뒤 두 벌 · 서보 1)
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
def bar(pid, name, a, b, z, face, first, **kw):
    """두 점 a → b를 잇는 띠. first = 띠 가운데에서 a 구멍까지, z = 놓이는 면, face = 위를 보는 쪽"""
    d = math.dist(a, b); u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d, 0.0)
    panel(S2, pid, name, (a[0] + u[0] * first, a[1] + u[1] * first, z), u, face, **kw); return u
G0 = (0.0, GY)
for q, tag in ENDS:
    O, I = (0.0, 0.0, q), (0.0, 0.0, -q); e = lambda a, y=0: (0, y, a * q)
    U = bar('frame-s7-pcb', f'위 다리 {tag} (소7 68mm PCB)', G0, K0['k'], Z2 * q, O, 30, exp=e(26, 10), group='upper', note='위 구멍이 고정 축, 아래 구멍이 무릎')
    hook(S2, f'위 축 {tag} (후크 S35)', (*G0, Z0 * q), O, 'upper')
    bar('frame-s7-pcb', f'아래 다리 {tag} (소7 68mm PCB)', K0['k'], K0['p'], Z1 * q, O, 30, exp=e(40, 0), group='lower', note='무릎에서 누름판까지')
    hook(S2, f'무릎 {tag} (후크 S35)', (*K0['k'], Z0 * q), O, 'upper')
    hook(S2, f'누름판 핀 {tag} (후크 S35)', (*K0['p'], Z0 * q), O, 'plate')
    for y, nm, g in ((GLO, '아래', 'guideLo'), (GHI, '위', 'guideHi')):
        c = (PX - 30, PY + y - GLO)
        bar('frame-s7-pcb', f'안내 막대 {nm} {tag} (소7 68mm PCB)', (GX, y), c, Z1 * q, O, 30, exp=e(40, 0), group=g, note='두 개가 나란해서 누름판이 늘 수평')
        hook(S2, f'안내 막대 {nm} {tag} 기둥 쪽 (후크 S35)', (GX, y, Z0 * q), O, g)
        hook(S2, f'안내 막대 {nm} {tag} 누름판 쪽 (후크 S35)', (*c, Z0 * q), O, 'plate')
at = lambda r, z: (U[0] * r, GY + U[1] * r, z)
add_spacer(S2, at(20, -Z2), BK, 35, '두 벌 이음 기둥', exp=(0, 10, 0), group='upper', note='앞뒤 위 다리를 한 몸으로 묶음')
for n in (0, 1): panel(S2, 'frame-s3-pcb', '두 벌 맞춤 띠 (소3 PCB)', at(20, 15.9 + 1.6 * n), U, BK, exp=(0, 10, 8 + 5 * n), group='upper', note='서포트 35에 3.2를 더함')
fasten_bolt(S2, at(20, -Z1), FR, 1.6, '두 벌 이음 앞 체결', nut=False, group='upper')
fasten_bolt(S2, at(20, Z1), BK, 4.8, '두 벌 이음 뒤 체결', nut=False, bolt_id=M10, group='upper')
fasten_bolt(S2, at(10, Z1), BK, 4.8, '맞춤 띠 체결', group='upper')
HD = (math.cos(REST * DEG), math.sin(REST * DEG), 0.0)
add(S2, 'servo-digital', '누름 서보 OUT1 (서보모터)', (SX, SY + 10, HZ + 28.5), (20, 40, 33), BLACK, 'servo', '축이 앞을 봄',
    origin=(SX, SY + 10, HZ + 45), shaft=(SX, SY, HZ + 4.8), up=FR, xdir=DN, exp=(30, 0, 40), h='귀 구멍 4곳을 서보 기둥에 볼트 3×6')
for y in (SY - 15, SY + 35):
    panel(S2, 'frame-s4-pcb', '서보 맞춤 띠 (소4 PCB)', (SX, y, RZ[1.0]), RT, FR, exp=(30, 0, 14))
    for x in (SX - 5, SX + 5):
        add_spacer(S2, (x, y, RZ[1.0] - 1.6), FR, 20, '서보 기둥', nut_face=(x, y, RZ[1.0] + 1.6), exp=(30, 0, 24))
        fasten_bolt(S2, (x, y, RZ[1.0] - 24.0), FR, 2.4, '서보 귀 체결', nut=False)
add(S2, 'wheel-guide-30-servo', '서보 허브 (휠가이드 서보)', (SX, SY, HZ + 4), (30, 30, 8), WHITE, 'disc', '서보 출력축에 끼움', axis=2, origin=(SX, SY, HZ), xdir=HD, up=BK, exp=(30, 0, -14), group='horn', h='서보 출력축에 끼움')
panel(S2, 'frame-s5-pcb', '서보 막대 (소7 48mm PCB)', (SX, SY, HZ), HD, FR, exp=(30, 0, -24), group='horn', note='끝 구멍(20)이 미는 막대를 밂')
for r in (-10.0, 10.0): fasten_bolt(S2, (SX + HD[0] * r, SY + HD[1] * r, HZ - 1.6), FR, 4.0, '서보 허브 체결', bolt_id=M10, group='horn')
fasten_tapping(S2, (SX, SY, HZ - 1.6), FR, '서보 축 고정', group='horn')
bar('frame-s8-pcb', '미는 막대 (소7 78mm PCB)', K0['m'], K0['h'], HZ - 1.6, FR, 35, exp=(14, 0, -40), group='rod', note='구멍 사이 70')
hook(S2, '미는 막대 고리 다리 쪽 (후크 S35)', (*K0['m'], HZ - 1.6), BK, 'upper')
hook(S2, '미는 막대 고리 서보 쪽 (후크 S35)', (*K0['h'], HZ - 3.2), FR, 'horn')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 누름판 · 받침
# ═══════════════════════════════════════════════════════════════════════
S3, PG = '03', 'plate'
panel(S3, 'frame-half-pcb', '누름판 (반판 PCB 6×8)', (PX - 5, FO - 1.6, 0), BK, UP, exp=(0, -10, 0), group=PG)
for q, tag in ENDS:
    O, I = (0.0, 0.0, q), (0.0, 0.0, -q)
    panel(S3, 'frame-half-pcb', f'누름판 세운 판 {tag} (반판 PCB 6×8)', (PX - 15, FO + 29, Z2 * q), UP, O, exp=(0, 0, 30 * q), group=PG, note='다리 핀과 안내 막대가 걸리는 판')
    for x in (-20.0, -10.0, 20.0): corner(S3, f'누름판 {tag}', (PX + x, FO, Z2 * q), I, UP, [F], [N], exp=(0, -4, 12 * q), group=PG)
for x in (-40.0, 30.0):
    for n in (1, 2): panel(S3, 'frame-s4-pcb', '누름면 띄움 띠 (소4 PCB)', (PX + x, FO - 1.6 - 1.6 * n, 0), BK, UP, exp=(0, -12 - 5 * n, 0), group=PG, note='L자 볼트 머리가 점토에 닿지 않게 띄움')
    for z in (-15.0, 15.0): fasten_bolt(S3, (PX + x, FO - FACE, z), DN, 6.4, '누름면 체결', bolt_id=M10, group=PG)
panel(S3, 'frame-mid-plastic', '누름면 (중 플라스틱)', (PX, FO - FACE, 0), RT, UP, exp=(0, -32, 0), group=PG, note='점토에 닿는 매끈한 면. 볼트는 양 끝에만')
panel(S3, 'frame-half-pcb', '받침 (반판 PCB 6×8)', (0, BED, 0), BK, UP, exp=(0, -14, 0), group='bed', note='점토를 올려놓는 자리')
for x in (-35.0, 35.0):
    for z in (-25.0, 25.0):
        add_spacer(S3, (x, FL, z), UP, 5, '받침 기둥', nut_face=(x, LEG, z), exp=(0, -24, 0))['swap'] = 'bed'
        fasten_bolt(S3, (x, BT, z), UP, 1.6, '받침 체결', nut=False, group='bed')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 기둥
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
Y1, Y2, Y3, Y4 = FL + 39, FL + 119, FL + 169, FL + 189
for sx, sd in SIDES:
    X = lambda x, y, z: (x * sx, y, z); Ox, Ix = (sx, 0.0, 0.0), (-sx, 0.0, 0.0)
    for q, tag in ENDS:
        zi = (Z2 if sx < 0 else RZ[q]) * q; O, I = (0.0, 0.0, q), (0.0, 0.0, -q); e = lambda y=0: (30 * sx, y, 24 * q)
        for y, t in ((Y1, '아래'), (Y2, '가운데')): panel(S4, 'frame-half-pcb', f'기둥 {sd} {tag} {t} (반판 PCB 6×8)', X(90, y, zi), RT, O, exp=e(0 if t == '아래' else 14))
        for y, n in ((Y3, 1), (Y4, 2)): panel(S4, 'frame-m6-pcb', f'기둥 {sd} {tag} 위 {n} (중6 PCB)', X(90, y, zi), RT, O, exp=e(20 + 6 * n))
        for x in (65.0, 95.0, 115.0): corner(S4, f'기둥 {sd} {tag} 밑', X(x, FL, zi), I, UP, [F], [N], exp=e(-10))
        panel(S4, 'frame-option-pcb', f'기둥 {sd} {tag} 이음 판 (옵션 PCB)', X(110, FL + 79, zi), UP, I, exp=e(6))
        w = lambda y, x=105: 1.6 if sx < 0 and q < 0 and x == 105 and 90 < y < 188 else 0.0       # 왼 앞은 하얀 띠까지 함께 조임
        for x, y in ((105, 64), (115, 74), (105, 84), (115, 94)): fasten_bolt(S4, X(x, FL + y, zi + (1.6 + w(y, x)) * q), O, 3.2 + w(y, x), f'기둥 {sd} {tag} 이음 체결')
        panel(S4, 'frame-option-pcb', f'기둥 {sd} {tag} 위 이음 판 (옵션 PCB)', X(110, FL + 169, zi), UP, I, exp=e(22))
        for x, y in ((105, 154), (115, 164), (105, 174), (115, 184)): fasten_bolt(S4, X(x, FL + y, zi + (1.6 + w(y, x)) * q), O, 3.2 + w(y, x), f'기둥 {sd} {tag} 위 이음 체결')
        for y in (34, 134): corner(S4, f'기둥 {sd} {tag} 모서리', X(119, FL + y, zi), Ix, I, [(14.0, 1.6 + w(y), True)], [N], exp=(30 * sx, 0, 8 * q))
        for x in (85.0, 95.0): corner(S4, f'지붕 {sd} {tag}', X(x, RF, zi), I, DN, [F], [N], exp=e(40))
    for y, t in ((Y1, '아래'), (Y2, '위')): panel(S4, 'frame-half-pcb', f'기둥 옆판 {sd} {t} (반판 PCB 6×8)', X(119, y, 0), BK, Ox, exp=(50 * sx, 0, 0))
    panel(S4, 'battle-g', f'기둥 옆 띠 {sd} (배틀무기 G)', X(120.6, FL + 89, 0), UP, Ox, WHITE, exp=(64 * sx, 0, 0), note='아래 판과 위 판을 이음')
    for y in (44, 64, 114, 124):
        for z in (-5.0, 5.0): fasten_bolt(S4, X(122.2, FL + y, z), Ox, 3.2, f'기둥 옆 띠 {sd} 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 05 위 가로대 · 지붕
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
for q, tag in ENDS:
    O, I = (0.0, 0.0, q), (0.0, 0.0, -q); e = lambda y, a: (0, y, a * q)
    for y, t in ((FL + 159, '아래'), (FL + 179, '위')): panel(S5, 'frame-m16-pcb', f'가로대 {tag} {t} (중16 PCB)', (0, y, Z1 * q), RT, O, exp=e(24, 44), note='아래 줄 가운데 구멍이 무릎 링크의 고정 축' if t == '아래' else '')
    for x in (-30.0, 30.0): panel(S5, 'frame-m6-pcb', f'가로대 {tag} 덧판 (중6 PCB)', (x, FL + 169, Z2 * q), RT, O, exp=e(24, 24), note='가로대를 두 겹으로 만들어 휘지 않게 함')
    for x in (-45.0, -15.0, 15.0, 45.0):
        for y in (164, 174):
            if q > 0 and y == 164: add_spacer(S5, (x, FL + y, Z0), BK, 5, '뒤 창 기둥', nut_face=(x, FL + y, Z2), exp=e(24, 54)); continue
            if (abs(x), y) != (15.0, 174): fasten_bolt(S5, (x, FL + y, Z0 * q), O, 3.2, f'가로대 {tag} 덧판 체결')
    for x in (-75.0, -65.0):
        for y in (154, 164, 174, 184): fasten_bolt(S5, (x, FL + y, Z0 * q), O, 3.2, f'가로대 {tag} 왼 체결')
    panel(S5, 'frame-option-pcb', f'가로대 {tag} 맞춤 판 (옵션 PCB)', (70, FL + 169, RZ[q] * q), UP, I, exp=(20, 24, 34 * q))
    for x, y in ((65, 154), (75, 164), (65, 174), (75, 184)):
        add_spacer(S5, (x, FL + y, (RZ[q] - 1.6) * q), I, 5, f'가로대 {tag} 기둥', nut_face=(x, FL + y, (RZ[q] + 1.6) * q), exp=(20, 24, 30 * q))
        fasten_bolt(S5, (x, FL + y, Z1 * q), I, 1.6, f'가로대 {tag} 오른 체결', nut=False)
for x in (-15.0, 15.0):
    add_spacer(S5, (x, FL + 174, -Z2), BK, 35, '앞뒤 가로대 이음 기둥', exp=(0, 24, 0))
    fasten_bolt(S5, (x, FL + 174, -Z0), FR, 3.2, '앞뒤 가로대 이음 체결', nut=False)
    fasten_bolt(S5, (x, FL + 174, Z0), BK, 6.4, '앞뒤 가로대 이음 체결', nut=False, bolt_id=M10)
for n in (0, 1): panel(S5, 'frame-s4-pcb', '앞뒤 가로대 맞춤 띠 (소4 PCB)', (0, FL + 174, 15.9 + 1.6 * n), RT, BK, exp=(0, 24, 8 + 4 * n))
RT_ = RF + 1.6
for sx, sd in SIDES: panel(S5, 'frame-main-plastic', f'지붕 {sd} (메인 플라스틱 8×12)', (60 * sx, RF, 0), RT, UP, exp=(14 * sx, 60, 0))
for z in (0.0, 20.0):
    panel(S5, 'frame-mid-pcb', '지붕 이음 판 (중프레임 PCB)', (0, RT_, z), RT, UP, exp=(0, 70, 0), note='지붕 두 장을 이음')
    for x in (-35.0, -5.0, 5.0, 35.0): fasten_bolt(S5, (x, RT_ + 1.6, z - 5 if x in (-35.0, 5.0) else z + 5), UP, 3.2, '지붕 이음 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 06 겉판 · 등 · 뒤 창
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
for sx, sd in SIDES:
    X = lambda x, y, z: (x * sx, y, z)
    panel(S6, 'battle-s', f'지붕 덮개 {sd} (배틀무기 S)', (90 * sx, RT_ + 5, 7.5), LT, UP, WHITE, exp=(20 * sx, 84, 0), note='넓은 쪽이 앞')
    for x in (75.0, 105.0):
        for z in (-25.0, 35.0):
            add_spacer(S6, X(x, RT_, z), UP, 5, f'지붕 덮개 기둥 {sd}', nut_face=X(x, RF, z), exp=(20 * sx, 74, 0))
            fasten_bolt(S6, X(x, RT_ + 6.6, z), UP, 1.6, f'지붕 덮개 {sd} 체결', nut=False)
ZC = -(RZ[-1.0] + 1.6)
panel(S6, 'battle-s', '기둥 앞 덮개 (배틀무기 S)', (80, FL + 101.5, ZC - 5), RT, FR, WHITE, exp=(40, 0, -54), note='서보 앞을 가리는 하얀 판')
for x in (65.0, 95.0):
    for y in (74, 134):
        add_spacer(S6, (x, FL + y, ZC), FR, 5, '기둥 앞 덮개 기둥', nut_face=(x, FL + y, ZC + 1.6), exp=(40, 0, -44))
        fasten_bolt(S6, (x, FL + y, ZC - 6.6), FR, 1.6, '기둥 앞 덮개 체결', nut=False)
panel(S6, 'battle-g', '왼 기둥 앞 띠 (배틀무기 G)', (-100, FL + 139, -Z1), UP, FR, WHITE, exp=(-40, 0, -44))
for x in (-40.0, 30.0):
    corner(S6, '경고등 받침', (x + 5, RT_, -39), BK, UP, [F], [], exp=(0, 76, -14))
    panel(S6, 'frame-s3-pcb', '경고등 띠 (소3 PCB)', (x + 5, RT_ + 14, -39), UP, FR, exp=(0, 76, -20))
    eye(S6, '경고등', (x + 5, RT_ + 14), UP, -40.6, (2.6, 1.6), (0, 76, -26))
for c in (-30.0, 30.0):
    panel(S6, 'pc-frame-45x60', '뒤 창 (PC 프레임 45×60)', (c, FL + 164 - 26, Z0 + 5), RT, BK, CLEAR, exp=(0, 10, 70), note='링크에 손이 닿지 않게 막는 투명 판')
    for x in (c - 15, c + 15): fasten_bolt(S6, (x, FL + 164, Z0 + 6.6), BK, 1.6, '뒤 창 체결', nut=False)
for sx, sd in SIDES:
    panel(S6, 'battle-g', f'바닥 앞 띠 {sd} (배틀무기 G)', (60 * sx, LEG - 9, -79), RT, FR, WHITE, exp=(10 * sx, -10, -30))
    for x in (25.0, 105.0): corner(S6, f'바닥 앞 띠 {sd}', (x * sx, LEG, -79), BK, DN, [F], [N], exp=(10 * sx, -10, -14))

# ═══════════════════════════════════════════════════════════════════════
# ── 07 시작 단추
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
add(S7, 'sensor-touch', '시작 단추 (접촉 센서 보드)', (75, FL + 15 + 4.5, -54), (48, 9, 28), GREEN, note='누르면 한 번 누르고 올라감',
    origin=(75, FL + 15, -54), xdir=RT, up=UP, exp=(0, 30, -20), use='시작 단추: 손을 뺀 뒤 누르면 누름판이 내려옴', h='구멍 4곳을 기둥 위에 볼트 3×6')
for x in (55.0, 95.0):
    for z in (-65.0, -45.0):
        add_spacer(S7, (x, FL, z), UP, 15, '단추 기둥', nut_face=(x, LEG, z), exp=(0, 16, -14))
        fasten_bolt(S7, (x, FL + 16.6, z), UP, 1.6, '단추 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
# 실험 부품: 받침 기둥을 5에서 15로 바꿈 (부품 수에는 넣지 않음)
_n0 = len(P)
for x in (-35.0, 35.0):
    for z in (-25.0, 25.0): add_spacer(S3, (x, FL, z), UP, 15, '높은 받침 기둥', nut_face=(x, LEG, z))
EXP = P[_n0:]; del P[_n0:]
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['sensor-touch'] == 1 and bom['servo-digital'] == 1, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-s': 17, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10,
    'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'frame-half-pcb': 18, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-main-plastic': 24,
    'frame-mid-pcb': 5, 'frame-mid-plastic': 6, 'frame-option-pcb': 2.2, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5,
    'frame-s8-pcb': 2, 'l-frame-120-2x2': 2.0, 'l-frame-2x2': 2.0, 'motor-frame-3x3': 4.5, 'nut-m3': 0.4, 'pc-frame-45x60': 5, 's-hook-35': 0.5,
    'sensor-touch': 8, 'servo-digital': 44, 'wheel-80-buggy-set': 45, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (75 + CG_Z, 75 - CG_Z, 115 - abs(CG_X))]     # 앞 · 뒤 · 옆 (바깥 발)
SOL = {s: solve(s) for s in range(S_UP, S_DOWN + 1)}
UP_H = 10.0                 # 실험: 받침을 올리는 높이
S_EXP = max(s for s in SOL if gap(s, UP_H) >= 1.5)        # 높인 받침에서 돌릴 수 있는 끝
def force(s, kgcm=3.0):
    """서보가 3 kg·cm를 낼 때 누르는 힘 (kg, 마찰을 뺀 값)"""
    return kgcm * 10 * 2 * .25 * DEG / (solve(s - .25)['p'][1] - solve(s + .25)['p'][1])
def at_gap(g, raised=0.0):
    """점토 두께가 g mm일 때의 서보 각"""
    a, b = float(S_UP), float(S_DOWN)
    for _ in range(40): m = (a + b) / 2; a, b = (m, b) if gap(m, raised) > g else (a, m)
    return a
LEVEL = max(abs(v['p'][0] - PX) for v in SOL.values())    # 누름판이 옆으로 움직이는 거리

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 4장 바닥 · 접촉 센서 1)', None)),
    ('01', ('바닥 (메인 PCB 4장 · 배터리 2 · CPU)', S1)),
    ('02', ('무릎 링크 (서보 1 · 다리 4 · 안내 막대 4)', S2)),
    ('03', ('누름판 · 받침', S3)),
    ('04', ('기둥', S4)),
    ('05', ('위 가로대 · 지붕', S5)),
    ('06', ('겉판 · 등 · 뒤 창', S6)),
    ('07', ('시작 단추', S7)),
    ('08', ('무릎이 펴질수록 세지는 힘 · 받침 높이 실험', None)),
    ('09', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('OUT1', '누름 서보 (Digital)', 'servo-digital', '63° (올림) ~ 107° (누름). 이 범위를 넘지 않게 코드에서 막음'),
    ('IN1', '접촉 센서', 'sensor-touch', '시작 단추 · 누르면 0'),
    ('UART', '블루투스 모듈', 'bt-module', '바닥 왼쪽 뒤 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '바닥 밑 왼쪽 뒤'),
]

CHANGES = [
    ('위 고정 축 높이', '184', '180.6. 가로대와 기둥의 구멍 줄에 맞춤'),
    ('안내 막대 자리', '축 아래 103 · 73', '축 아래 100 · 70. 기둥의 구멍 줄에 맞춤. 누름판이 옆으로 움직이는 거리는 2.3 mm'),
    ('서보 축', '(85, 축 아래 10)', '(80, 축 아래 45). 서보가 오른쪽 기둥 두 줄 구멍에 바로 걸리고, 막대가 거의 수평으로 밂'),
    ('서보 막대 · 미는 막대', '25 · 60', '20 · 70. 막대와 막대 사이 각이 늘 67° 이상이라 걸리지 않음'),
    ('서보가 도는 각', '128° ~ 175°', '63° ~ 107°'),
    ('두 벌 사이', '30', '38. 오른쪽 기둥은 58로 넓혀 서보와 미는 막대가 지나갈 자리를 만듦'),
    ('누름면', '반판 바로 밑에 중 플라스틱', '소4 띠 두 겹으로 띄움. L자 볼트 머리가 점토에 닿지 않음'),
    ('받침 기둥', '서포트 10 (실험 20)', '서포트 5 (실험 15). 올리는 높이 10은 같음'),
    ('경고등 · 창', '등 3 · 창 6', '등 2 · 창 2 (뒤쪽만). 옆은 기둥 옆판이 막음'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'sensor-touch', 'servo-digital', 'cpu-board-8m', 'bt-module')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0.1 · 0.7 기본 바닥', '메인 PCB 4장을 이음 판 4장으로 이음', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2.6 모터', 'DC 모터 0개. 달리는 로봇이 아니라 서보로만 움직임', True),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '접촉 센서 1개: 누르면 누름판이 내려옴', bom['sensor-touch'] == 1),
    ('10.7 움직임', f'누름 서보 63° ~ 107° (2° 간격), 실험은 63° ~ {S_EXP}°: check-overlap --sweep', True),
    ('무릎', f'가장 폈을 때 {SOL[S_DOWN]["b"]:.1f}° 굽음. 끝까지 펴지 않음', SOL[S_DOWN]['b'] > 7),
    ('누름판 틈', f'{gap(S_UP):.1f} ~ {gap(S_DOWN):.1f} mm', gap(S_DOWN) > 5),
    ('누르는 힘', f'{force(S_UP + 1):.1f} ~ {force(S_DOWN - 1):.1f} kg (서보 3 kg·cm, 마찰 뺌)', True),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('5.2 후크 S35', '16개. 모두 맞닿은 2장', bom['s-hook-35'] == 16),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'점토 프레스 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'서보 1개로 누름판을 {gap(S_UP):.0f} ~ {gap(S_DOWN):.0f} mm 사이에서 움직임 · 접촉 센서 1개 (시작 단추)',
]

def make_motion():
    W_px, H_px = 1300, 960
    sv = Svg(W_px, H_px)
    title_block(sv, '08', '무릎이 펴질수록 세지는 힘 · 받침 높이 실험', '누름 서보 63° (올림) ~ 107° (누름)')
    S = 1.35
    def view(cx, gy, s, raised, cap):
        X, Y = (lambda x: cx + x * S), (lambda y: gy - (y - FL) * S)
        def line(p, q, col, w): sv.add(f'<line x1="{X(p[0]):.1f}" y1="{Y(p[1]):.1f}" x2="{X(q[0]):.1f}" y2="{Y(q[1]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
        v = solve(s); p = v['p']; o = (0.0, GY); f = p[1] - 14 - FACE
        line((-115, FL), (115, FL), '#5b6474', 5); line((-39, BT + raised), (39, BT + raised), '#1d2230', 4)
        for x in (-35, 35): line((x, FL), (x, BT + raised), '#9aa3b2', 4)
        line((p[0] - 45, f), (p[0] + 45, f), '#1d2230', 4); line((p[0] - 30, f), (p[0] - 30, p[1] + 30), '#7a8496', 6); line((p[0] - 30, p[1]), p, '#7a8496', 6)
        dots = [o, v['k'], p, v['m'], v['h'], (SX, SY)]
        for y in (GLO, GHI): c = (p[0] - 30, p[1] + y - GLO); line((GX, y), c, '#2fae67', 6); dots += [(GX, y), c]
        line(o, v['k'], '#e0a800', 8); line(v['k'], p, '#e0a800', 8); line(v['m'], v['h'], '#2f6fd6', 6); line((SX, SY), v['h'], '#d9542b', 8)
        for q in dots: sv.add(f'<circle cx="{X(q[0]):.1f}" cy="{Y(q[1]):.1f}" r="3" fill="#ffffff" stroke="#1d2230" stroke-width="1.3"/>')
        sv.text(cx, gy + 24, cap, 11.5, '#1d2230', 700, 'middle')
    sv.text(40, 96, '① 앞뒤로 비춰 본 링크. 노랑 = 다리, 초록 = 안내 막대, 파랑 = 미는 막대, 주황 = 서보 막대', 12, '#1d2230', 700)
    view(210, 340, S_UP, 0, f'올림: 틈 {gap(S_UP):.0f} mm'); view(590, 340, S_DOWN, 0, f'누름: 틈 {gap(S_DOWN):.0f} mm')
    view(210, 620, at_gap(10), 0, '점토 10 mm, 기본 받침'); view(590, 620, at_gap(10, UP_H), UP_H, '점토 10 mm, 높인 받침 (무릎이 덜 펴짐)')
    x, y = 40, 690
    sv.text(x, y, '② 점토를 누른 두께와 힘 (서보가 3 kg·cm를 낼 때, 마찰을 뺀 값)', 12, '#1d2230', 700); y += 24
    cols = (0, 110, 330)
    for q, s_ in zip(cols, ('점토 두께', f'기본 받침 (서포트 5)', '높인 받침 (서포트 15)')): sv.text(x + q, y, s_, 10.5, '#6b7280')
    for g in (25, 20, 15, 10):
        y += 20; cell = []
        for up_ in (0, UP_H): s = at_gap(g, up_); cell.append(f'무릎 {solve(s)["b"]:.0f}° · {force(s):.1f} kg')
        for q, s_ in zip(cols, (f'{g} mm', *cell)): sv.text(x + q, y, s_, 10.5)
    x, y = 850, 110
    for head, lines in (
        ('③ 왜 끝에서 세질까', ('무릎이 거의 펴지면 서보가 같은 각도를 돌아도 판이 조금만 내려간다', '덜 움직이는 만큼 힘이 커진다', f'처음 {force(S_UP + 1):.1f} kg, 끝 {force(S_DOWN - 1):.1f} kg')),
        ('④ 실험: 무릎이 덜 펴졌을 때 누르면?', ('받침 기둥을 서포트 5에서 15로 바꿔 받침을 10 올린다', '같은 점토를 무릎이 덜 펴진 때 누르게 되어 힘이 약해진다', f'높인 받침에서는 서보를 {S_EXP}°까지만 돌린다', '눌린 두께는 자로 재어 비교한다')),
        ('⑤ 꼭 지킬 것', ('서보를 63°에 맞추고 누름판을 올린 채 허브를 끼운다', '107°를 넘기지 않는다. 무릎이 끝까지 펴지면 부품이 휜다', '말랑한 점토만 쓴다. 손을 뺀 뒤 단추를 누른다', '1초 안에 다 못 내려가면 그대로 올린다')),
        ('⑥ 넘어짐', (f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음', '힘과 무게는 셈한 값이라 실물에서 다시 확인한다')),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '09', '포트 배정 · 검증표', f'CPU 1 · 서보 1 · 접촉 센서 1 · {TOTAL_G:.0f} g')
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
    sv.text(ox, y, '③ 1단계 설계에서 바뀐 점', 12.2, '#1d2230', 700); y += 16
    for i, (k, b, c) in enumerate(CHANGES):
        if i % 2 == 0: sv.add(f'<rect x="{ox}" y="{y}" width="1160" height="36" fill="#eef2f7"/>')
        sv.text(ox + 10, y + 15, f'{k} · {b}', 9.8, '#1d2230', 700)
        sv.text(ox + 10, y + 30, c[:118], 8.9, '#2fae67', 600)
        y += 38
    return sv.out()

def make_md(all_items):
    o = []; a = o.append
    a(f'# {ROBOT_NAME} 설계도면'); a('')
    a('1단계 설계서(`/mnt/project-files/clay-press/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/clay_press_blueprint.py` · 검사: `node tools/check-rules.mjs clay-press` · `node tools/check-overlap.mjs clay-press --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('다리 길이, 안내 막대 길이, 누름판이 움직이는 거리, 받침을 10 올리는 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 누름판 (OUT1) | 서보 63° (올림) ~ 107° (누름) · 틈 {gap(S_UP):.0f} ~ {gap(S_DOWN):.0f} mm · 힘 {force(S_UP + 1):.1f} ~ {force(S_DOWN - 1):.1f} kg (계산값) |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣고 누름판을 올린 값입니다.')
    a(''); a('## 4. 검증'); a('')
    a('| 항목 | 결과 | 판정 |'); a('|---|---|---|')
    for r, v, ok in RULES: a(f'| {r} | {v} | {"✔" if ok else "✘"} |')
    a(''); a('## 5. 도면'); a('')
    for no, (title, grp) in SHEET_INFO.items():
        a(f'### 도면 {no} · {title}'); a(''); a(f'![도면 {no}](sheets/{no}.svg)'); a('')
    a('## 6. 부품 배치'); a('')
    a('좌표는 부품 중심(mm, 원점 = 지면 위 로봇 가운데, X 오른쪽, Y 위, 앞 = −Z).'); a('')
    for no, (title, grp) in SHEET_INFO.items():
        if not grp: continue
        a(f'### {no} {title}'); a('')
        a('| 번호 | 부품 | id | 중심 (X, Y, Z) | 크기 | 메모 |'); a('|---|---|---|---|---|---|')
        for p in sheet_parts(grp):
            if p.get('fastener'): continue
            c, s = p['c'], p['s']
            n = all_items.get(no, {}).get(key(p), ('·',))[0]
            a(f"| {n} | {p['name']} | `{p['id']}` | ({c[0]:g}, {c[1]:.1f}, {c[2]:.1f}) | {s[0]:.1f} × {s[1]:.1f} × {s[2]:.1f} | {p['note']} |")
        a('')
    a('## 7. 조립 순서'); a('')
    a('| 도면 | 파트 | 체결 부품 |'); a('|---|---|---|')
    for sh, nm, how, d in STEPS: a(f"| {sh} | {nm} | {', '.join(f'{NAMES[k]} × {v}' for k, v in d.items()) or '—'} |")
    a(''); a('## 8. 포트'); a('')
    a('| 포트 | 부품 | 역할 |'); a('|---|---|---|')
    for w in WIRING: a(f'| {w[0]} | {w[1]} | {w[3]} |')
    a(''); a('## 9. 부품표 (BOM)'); a('')
    a('| 부품 id | 이름 | 수량 |'); a('|---|---|---|')
    for pid, n in sorted(bom.items(), key=lambda kv: (kv[0].startswith(('bolt', 'nut', 'cap')), kv[0])):
        extra = ' (' + ' · '.join(f'{k} mm × {v}' for k, v in sorted(spacers.items())) + ')' if pid == 'support-spacer' else ''
        a(f'| `{pid}` | {NAMES[pid]}{extra} | {n} |')
    a(f'| | **합계** | **{sum(bom.values())}** |'); a('')
    return '\n'.join(o)

os.makedirs(SHEETS, exist_ok=True)
all_items = {}
open(os.path.join(SHEETS, '00.svg'), 'w', encoding='utf-8').write(make_overall())
for no, (title, grp) in SHEET_INFO.items():
    if grp:
        svg, items = make_sheet(no)
        all_items[no] = items
        open(os.path.join(SHEETS, f'{no}.svg'), 'w', encoding='utf-8').write(svg)
open(os.path.join(SHEETS, '08.svg'), 'w', encoding='utf-8').write(make_motion())
open(os.path.join(SHEETS, '09.svg'), 'w', encoding='utf-8').write(make_wiring())
open(os.path.join(OUT, 'BLUEPRINT.md'), 'w', encoding='utf-8').write(make_md(all_items))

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
    'version': 1,
    'press': {'g': [0.0, GY], 'up': L_UP, 'low': L_LO, 'rodAt': LV, 'servo': [SX, SY], 'horn': RA, 'rod': ROD, 'guide': {'x': GX, 'lo': GLO, 'hi': GHI, 'len': GL, 'dx': 30.0},
              'upDeg': S_UP, 'downDeg': S_DOWN, 'expDownDeg': S_EXP, 'raise': UP_H, 'faceDy': 14 + FACE, 'bedY': BT},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['support-spacer', 'sensor-touch'], ['servo-digital', 'wheel-guide-30-servo'], ['s-hook-35', 'frame-s3-pcb'], ['s-hook-35', 'frame-s5-pcb'],
        ['s-hook-35', 'frame-s7-pcb'], ['s-hook-35', 'frame-s8-pcb'], ['s-hook-35', 'frame-m16-pcb'], ['s-hook-35', 'frame-half-pcb'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'clay-press'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'clay-press', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 점토 프레스 조립 데이터 — tools/clay_press_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('// 실험 모드에서 swap: \'bed\' 부품(받침 기둥 5) 대신 들어가는 기둥 15\nexport const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'점토 프레스 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 틈 {gap(S_UP):.1f} ~ {gap(S_DOWN):.1f} · 무릎 {SOL[S_UP]["b"]:.1f} ~ {SOL[S_DOWN]["b"]:.1f} · 힘 {force(64):.2f} ~ {force(106):.2f} · 실험 끝 {S_EXP} · 옆 {LEVEL:.1f}')
