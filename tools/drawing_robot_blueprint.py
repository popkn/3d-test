# 그림 그리는 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/drawing-robot/1단계_구조설계.md
#   배우는 것 = 두 서보의 각도를 짝지으면 펜이 평면의 어느 곳으로든 간다 (다섯 막대 링크, 중학교 2학년). 서보 2개, 바퀴 · 센서 없음
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/drawing_robot_blueprint.py → drawing-robot/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/drawing-robot/assembly.js
#        검사: node tools/check-rules.mjs drawing-robot · node tools/check-overlap.mjs drawing-robot --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'drawing-robot')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-g': '배틀무기 G [흰색]',
    'battle-i': '배틀무기 I [흰색]',
    'battle-j': '배틀무기 J [흰색]',
    'battle-s': '배틀무기 S',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    's-hook-35': '후크 S35 [노랑]',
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

ROBOT_NAME = '그림 그리는 로봇'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'battle-i': (90, 30), 'battle-j': (90, 30), 'battle-g': (98, 20), 'frame-s3-pcb': (28, 8), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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

# ── 기준 치수 (세계 좌표: X 오른쪽, Y 위, 앞(종이 쪽) = −Z)
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
LEG = 25.0                  # 받침 판 아랫면
FL = LEG + 1.6              # 26.6 받침 윗면. 허리 구멍 줄: FL + 4 + 10k
CF, CT = FL + 78, FL + 79.6         # 104.6 · 106.2 가슴 바닥 (서보가 매달린 판) 아랫면 · 윗면
HY = CF - 35 - 23.4         # 46.2 서보 허브 아랫면 = 팔 1층의 윗면. 층은 1.6씩 내려감
SF, ST = CT + 78, CT + 79.6         # 184.2 · 185.8 어깨 판
NF, NT = ST + 10, ST + 11.6         # 195.8 · 197.4 머리 바닥
HT = NT + 58                # 255.4 머리 윗면
ZF, ZB = -79.0, 39.0        # 가슴 앞 · 뒤 면
SX, SZ = 20.0, -60.0        # 서보 축 (±20, −60)
RA, ROD, EX = 60.0, 90.0, 20.6      # 서보 팔 · 긴 막대 · 가운데 관절에서 펜까지
BOX = (-30.0, 30.0, 85.0, 145.0)    # 그리는 네모: x · 서보 축에서 앞으로 나간 거리 d
L0, R0 = -60.0, 40.0        # 서보에 넣는 값 = 팔 각도 + 이 값 (왼 · 오른)
def meet(a, ra, b, rb, side):
    dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy)
    k = (ra * ra - rb * rb + d * d) / (2 * d); h = math.sqrt(ra * ra - k * k)
    return (a[0] + (k * dx - side * h * dy) / d, a[1] + (k * dy + side * h * dx) / d)
def arms(p):
    """펜이 (x, d)에 있을 때의 자세. 각도는 오른쪽 0°, 앞 90°"""
    e1 = meet((-SX, 0), RA, p, ROD + EX, 1); f = ROD / (ROD + EX)
    j = (e1[0] + (p[0] - e1[0]) * f, e1[1] + (p[1] - e1[1]) * f); e2 = meet((SX, 0), RA, j, ROD, -1)
    l = math.degrees(math.atan2(e1[1], e1[0] + SX)); r = math.degrees(math.atan2(e2[1], e2[0] - SX))
    return dict(pen=p, l=l + 360 if l < -90 else l, r=r, e1=e1, j=j, e2=e2)
def pen(l, r):
    """팔 각도가 l · r일 때 펜의 자리 (x, d)"""
    e1 = (-SX + RA * math.cos(l * DEG), RA * math.sin(l * DEG)); e2 = (SX + RA * math.cos(r * DEG), RA * math.sin(r * DEG))
    j = meet(e1, ROD, e2, ROD, 1); f = (ROD + EX) / ROD
    return (e1[0] + (j[0] - e1[0]) * f, e1[1] + (j[1] - e1[1]) * f)
K0 = arms((0.0, 115.0))     # 조립 자세: 네모 가운데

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
def eye(sheet, name, c, along, zf, stacks, e, group=None, d=None):
    """노란 눈무늬: 서포트 10 두 개 위에 노란 휠가이드 + 검은 휠가이드. c = 가운데 (x, y), stacks = 두 구멍의 판 두께, d = 앞(기본) 또는 뒤"""
    d = d or FR; q = -d[2]
    for s, t in zip((-10.0, 10.0), stacks):
        p = (c[0] + along[0] * s, c[1] + along[1] * s)
        add_spacer(sheet, (*p, zf), d, 10, f'{name} 기둥', nut_face=(*p, zf + t * q), exp=pl(e, (d, 10)), group=group)
        fasten_bolt(sheet, (*p, zf - 16 * q), d, 6.0, f'{name} 체결', nut=False, bolt_id=M10, group=group)
    disc(sheet, 'wheel-guide-40-yellow', f'{name} (휠가이드 40 노랑)', (*c, zf - 10 * q), d, along, YELLOW, pl(e, (d, 22)), group=group)
    disc(sheet, 'wheel-guide-30-nylon', f'{name} 가운데 (휠가이드 Ø30)', (*c, zf - 13 * q), d, along, BLACK, pl(e, (d, 34)), group=group)

S1 = '01'
for q, tag in ((-1.0, '앞'), (1.0, '뒤')):
    panel(S1, 'frame-main-pcb', f'받침 {tag} (메인 PCB 8×12)', (0, LEG, 40 * q), RT, UP, exp=(0, 0, 20 * q))
    for sx in (-1, 1): add_spacer(S1, (55.0 * sx, LEG, 75 * q), DN, 25, '발', nut_face=(55.0 * sx, FL, 75 * q), exp=(0, -24, 0))
for sx, sd in SIDES:
    panel(S1, 'frame-mid-pcb', f'받침 앞뒤 이음 판 {sd} (중프레임 PCB)', (50 * sx, FL, 0), BK, UP, exp=(20 * sx, 16, 0), note='앞뒤 메인을 위에서 이음')
    for z in (-25.0, -15.0, 15.0, 25.0): fasten_bolt(S1, (55 * sx, FL + 1.6, z), UP, 3.2, f'받침 이음 {sd} 체결')
    add_spacer(S1, (55.0 * sx, LEG, -35), DN, 25, '발', nut_face=(55.0 * sx, FL + 1.6, -35), exp=(0, -24, 0))
    add(S1, 'battery-case-4aa', f'배터리 {sd} (배터리케이스 AA 4개)', (30 * sx, LEG - 14.4, 30), (58, 18.8, 79.6), BLACK, note='받침 밑 뒤쪽. 앞으로 나간 팔과 균형을 맞춤',
        origin=(30 * sx, LEG - 5, 30), xdir=BK, up=DN, exp=(0, -40, 0), h='귀 구멍 4곳을 서포트 5에 볼트 3×6')
    for x in (15.0 * sx, 45.0 * sx):
        for z in (-5.0, 65.0):
            add_spacer(S1, (x, LEG, z), DN, 5, '배터리 기둥', nut_face=(x, FL + (1.6 if z < 0 and abs(x) > 40 else 0), z), exp=(0, -14, 0))
            fasten_bolt(S1, (x, LEG - 7.5, z), DN, 2.5, f'배터리 {sd} 귀 체결', nut=False)
add(S1, 'bt-module', '블루투스 (블루투스 모듈)', (5, FL + 9.75, 56), (48, 9.5, 28), BLUE, note='허리 뒤',
    origin=(5, FL + 5, 56), xdir=RT, up=UP, exp=(0, 26, 20), use='조종: 스마트폰 블루투스로 그릴 모양 고르기', h='서포트 5 위에 볼트 3×6')
for x in (-5.0, 15.0):
    add_spacer(S1, (x, FL, 45), UP, 5, '블루투스 받침', nut_face=(x, LEG, 45), exp=(0, 14, 10))
    fasten_bolt(S1, (x, FL + 6.6, 45), UP, 1.6, '블루투스 체결', nut=False)
panel(S1, 'battle-g', '받침 앞 띠 (배틀무기 G)', (0, LEG - 9, -79), RT, FR, WHITE, exp=(0, 0, -30))
panel(S1, 'battle-g', '받침 뒤 띠 (배틀무기 G)', (0, LEG - 9, 79), RT, BK, WHITE, exp=(0, 0, 30))
for x in (-35.0, 35.0):
    corner(S1, '받침 앞 띠', (x, LEG, -79), BK, DN, [F], [N], exp=(0, 0, -14)); corner(S1, '받침 뒤 띠', (x, LEG, 79), FR, DN, [F], [N], exp=(0, 0, 14))
for sx, sd in SIDES:
    panel(S1, 'frame-m16-pcb', f'종이 자리 막대 {sd} (중16 PCB)', (59 * sx, LEG - 9, -120), BK, (sx, 0.0, 0.0), exp=(24 * sx, 0, -40), note='두 막대 사이에 종이를 밀어 넣어 늘 같은 자리에 둠')
    for z in (-65.0, -55.0, -45.0): corner(S1, f'종이 자리 막대 {sd}', (59 * sx, LEG, z), (-sx, 0.0, 0.0), DN, [F], [N], exp=(8 * sx, 0, 0))

# ═══════════════════════════════════════════════════════════════════════
# ── 02 두 팔 (서보 2 · 막대 4 · 펜 집게)
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
W = lambda p, y: (p[0], y, SZ - p[1])          # 링크 좌표 (x, d) → 세계 좌표
def bar(pid, name, a, b, y, first, **kw):
    """두 점 a → b (x, d)를 잇는 띠. first = 띠 가운데에서 a 구멍까지, y = 윗면"""
    d = math.dist(a, b); u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    panel(S2, pid, name, W((a[0] + u[0] * first, a[1] + u[1] * first), y), (u[0], 0.0, -u[1]), DN, **kw)
    return lambda s, y: W((a[0] + u[0] * s, a[1] + u[1] * s), y)
Y1, Y2, Y3 = HY, HY - 1.6, HY - 3.2     # 막대 세 층의 윗면
for sx, sd, a, e, g in ((-1.0, '왼', K0['l'], K0['e1'], 'armL'), (1.0, '오른', K0['r'], K0['e2'], 'armR')):
    X = SX * sx; o = (X, 0.0); D = (math.cos(a * DEG), 0.0, -math.sin(a * DEG))
    add(S2, 'servo-digital', f'{sd} 어깨 서보 OUT{1 if sx < 0 else 2} (서보모터)', (X, HY + 28.5, SZ + 10), (20, 33, 40), BLACK, 'servo', '축이 아래를 봄',
        origin=(X, HY + 45, SZ + 10), shaft=(X, HY + 4.8, SZ), up=DN, xdir=FR, exp=(10 * sx, 0, -30), h='귀 구멍 4곳을 서보 기둥에 볼트 3×6')
    for x in (X - 5, X + 5):
        for z in (SZ - 15, SZ + 35):
            add_spacer(S2, (x, CF, z), DN, 35, f'서보 기둥 {sd}', nut_face=(x, CT, z), exp=(0, 16, 0))
            fasten_bolt(S2, (x, HY + 21.0, z), DN, 2.4, f'서보 귀 {sd} 체결', nut=False)
    add(S2, 'wheel-guide-30-servo', f'서보 허브 {sd} (휠가이드 서보)', (X, HY + 4, SZ), (30, 8, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=1, origin=(X, HY, SZ), xdir=D, up=UP, exp=(10 * sx, -10, -40), group=g, h='서보 출력축에 끼움')
    if sx < 0: at = bar('frame-s8-pcb', '왼 서보 팔 (소7 78mm PCB)', o, e, Y1, 25, exp=(-14, -20, -40), group=g, note='축에서 끝 구멍까지 60')
    else:
        at = bar('frame-s7-pcb', '오른 서보 팔 (소7 68mm PCB)', o, e, Y1, 20, exp=(14, -20, -40), group=g, note='끝을 한 층 낮춰 두 긴 막대가 위아래로 겹치게 함')
        bar('frame-s4-pcb', '오른 서보 팔 끝 (소4 PCB)', o, e, Y2, 45, exp=(14, -30, -40), group=g, note='축에서 끝 구멍까지 60')
        for s in (30, 50): fasten_bolt(S2, at(s, Y1), UP, 3.2, '오른 서보 팔 이음 체결', group=g)
    for s in (-10, 10): fasten_bolt(S2, at(s, Y2), DN, 4.0, f'서보 허브 {sd} 체결', bolt_id=M10, group=g)
    fasten_tapping(S2, W(o, Y2), DN, f'서보 축 고정 {sd}', group=g)
rl = bar('frame-s12-pcb', '왼 긴 막대 (소12 PCB)', K0['e1'], K0['j'], Y2, 45, exp=(-10, -34, -60), group='rodL', note='팔꿈치에서 90에 가운데 관절, 끝에 펜 집게')
rr = bar('frame-s12-pcb', '오른 긴 막대 (소12 PCB)', K0['e2'], K0['j'], Y3, 35, exp=(10, -48, -60), group='rodR', note='팔꿈치에서 90에 가운데 관절')
hook(S2, '왼 팔꿈치 (후크 S35)', W(K0['e1'], Y1), UP, 'armL')
hook(S2, '오른 팔꿈치 (후크 S35)', W(K0['e2'], Y2), UP, 'armR')
hook(S2, '가운데 관절 (후크 S35)', W(K0['j'], Y2), UP, 'rodL')
RD = tuple((b - a) / 100 for a, b in zip(rl(0, 0), rl(100, 0))); RB = tuple(-v for v in RD); RS = (-RD[2], 0.0, RD[0])
for v, y0, tag in ((UP, Y2, '위'), (DN, Y3, '아래')):
    q = v[1]; e = (0, 14 * q - 34, -80)
    bracket(S2, 'l-frame-2x1', f'펜 집게 받침 {tag} (L자 2×1)', rl(104, y0), v, RB, exp=e, group='rodL')
    y = y0 + 14 * q; A = lambda s, w: tuple(a + b * w for a, b in zip(rl(s, y), RS))
    panel(S2, 'frame-s3-pcb', f'펜 집게 안쪽 {tag} (소3 PCB)', A(104, 0), RS, RD, exp=(0, e[1], -92), group='rodL')
    fasten_bolt(S2, A(105.6, 0), RD, 2.6, f'펜 집게 {tag} 체결', group='rodL')
    for w in (-10, 10):
        add_spacer(S2, A(105.6, w), RD, 10, f'펜 집게 기둥 {tag}', nut_face=A(104, w), exp=(0, e[1], -100), group='rodL', note='두 띠 사이 10에 펜을 끼움')
        fasten_bolt(S2, A(117.2, w), RD, 1.6, f'펜 집게 바깥 {tag} 체결', nut=False, group='rodL')
    panel(S2, 'frame-s3-pcb', f'펜 집게 바깥 {tag} (소3 PCB)', A(115.6, 0), RS, RD, exp=(0, e[1], -114), group='rodL')
fasten_bolt(S2, rl(100, Y2 + 1), UP, 3.6, '펜 집게 받침 체결', group='rodL')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 허리 · 가슴 바닥
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
for sx, sd in SIDES:
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0)
    panel(S3, 'frame-half-pcb', f'허리 옆판 {sd} (반판 PCB 6×8)', (29 * sx, FL + 39, 10), BK, O, exp=(24 * sx, 0, 0))
    for z in (-15.0, 5.0, 25.0, 35.0): corner(S3, f'허리 밑 {sd}', (29 * sx, FL, z), I, UP, [F], [N], exp=(8 * sx, -8, 0))
    for z in (-15.0, 5.0, 15.0):
        corner(S3, f'가슴 바닥 {sd}', (29 * sx, CF, z), I, DN, [F], [N], exp=(8 * sx, 8, 0))
    for y in (34, 54): corner(S3, f'허리 뒤 {sd}', (29 * sx, FL + y, ZB), FR, I, [F], [N], exp=(8 * sx, 0, 10))
for x in (-5.0, 5.0):
    corner(S3, '허리 뒤 밑', (x, FL, ZB), FR, UP, [F], [N], exp=(0, -8, 10)); corner(S3, '허리 뒤 위', (x, CF, ZB), FR, DN, [F], [N], exp=(0, 8, 10))
panel(S3, 'frame-half-pcb', '허리 뒤판 (반판 PCB 6×8)', (0, FL + 39, ZB), RT, BK, exp=(0, 0, 30))
panel(S3, 'frame-m6-pcb', '허리 앞판 (중6 PCB)', (0, FL + 19, -19), RT, FR, exp=(0, 0, -16))
for sx, sd in SIDES: corner(S3, f'허리 앞 {sd}', (29 * sx, FL + 24, -19), BK, (-sx, 0.0, 0.0), [F], [N], exp=(8 * sx, 0, -8))
panel(S3, 'frame-main-pcb', '가슴 바닥 (메인 PCB 8×12)', (0, CF, -20), BK, UP, exp=(0, 20, 0), note='앞쪽에 서보 두 개를 매닮')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 가슴 · CPU
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
for x, z in ((-25.0, -45.0), (25.0, -45.0), (25.0, 25.0)):
    add_spacer(S4, (x, CT, z), UP, 10, 'CPU 받침', nut_face=(x, CF, z), exp=(0, 8, 0))
    fasten_bolt(S4, (x, CT + 11.6, z), UP, 1.6, 'CPU 체결', nut=False)
add(S4, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (-2.5, CT + 16.75, -7.5), (61, 13.5, 81), WHITE, note='가슴 속',
    origin=(-2.5, CT + 10, -7.5), xdir=BK, up=UP, exp=(0, 34, 0), h='받침 3개에 볼트 3×6')
for sx, sd in SIDES:
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0)
    for z, t in ((-50.0, '앞'), (10.0, '뒤')): panel(S4, 'frame-half-pcb', f'가슴 옆판 {sd} {t} (반판 PCB 6×8)', (39 * sx, CT + 39, z), BK, O, exp=(30 * sx, 0, 0))
    panel(S4, 'battle-g', f'허리띠 {sd} (배틀무기 G)', (40.6 * sx, CT + 9, -30), BK, O, WHITE, exp=(44 * sx, 0, 0))
    fasten_bolt(S4, (42.2 * sx, CT + 14, -45), O, 3.2, f'허리띠 {sd} 체결')
    for z in (-65.0, -35.0, -5.0, 35.0):
        corner(S4, f'가슴 옆판 밑 {sd}', (39 * sx, CT, z), I, UP, [F], [(4.0, 3.2 if z < 0 else 1.6, True)], exp=(10 * sx, -6, 0))
        corner(S4, f'어깨 {sd}', (39 * sx, SF, z), I, DN, [F], [N], exp=(10 * sx, 10, 0))
    for y in (24, 54):
        panel(S4, 'frame-s4-pcb', f'가슴 옆판 이음 띠 {sd} (소4 PCB)', (39 * sx, CT + y, -20), BK, I, exp=(12 * sx, 0, 0))
        for z in (-35.0, -25.0, -15.0, -5.0): fasten_bolt(S4, (40.6 * sx, CT + y, z), O, 3.2, f'가슴 옆판 이음 {sd} 체결')
    for y in (24, 34): corner(S4, f'가슴 앞판 {sd}', (39 * sx, CT + y, ZF), BK, I, [F], [N], exp=(8 * sx, 0, -10))
    for y in (34, 44): corner(S4, f'가슴 뒤판 {sd}', (39 * sx, CT + y, ZB), FR, I, [F], [N], exp=(8 * sx, 0, 10))
    panel(S4, 'frame-s4-pcb', f'가슴 앞판 이음 띠 {sd} (소4 PCB)', (25 * sx, CT + 59, ZF), UP, BK, exp=(0, 0, -14))
    for y in (44, 54, 64, 74): fasten_bolt(S4, (25 * sx, CT + y, ZF - 1.6), FR, 3.2, f'가슴 앞판 이음 {sd} 체결')
panel(S4, 'frame-half-pcb', '가슴 앞판 (반판 PCB 6×8)', (0, CT + 29, ZF), UP, FR, exp=(0, 0, -30))
panel(S4, 'frame-mid-pcb', '가슴 앞판 위 (중프레임 PCB)', (0, CT + 69, ZF), RT, FR, exp=(0, 10, -30))
for y in (19, 59): panel(S4, 'frame-m-pcb', '가슴 뒤판 (중프레임 4×8 PCB)', (0, CT + y, ZB), RT, BK, exp=(0, 0, 36))
for x in (-5.0, 5.0): corner(S4, '가슴 앞판 밑', (x, CT, ZF), BK, UP, [F], [N], exp=(0, 0, -12))
for x in (-15.0, 15.0):
    corner(S4, '가슴 뒤판 밑', (x, CT, ZB), FR, UP, [F], [N], exp=(0, 0, 12))
    for y in (14, 74):
        add_spacer(S4, (x, CT + y, ZF - 1.6), FR, 5, '셔츠 기둥', nut_face=(x, CT + y, ZF), exp=(0, 0, -44))
        fasten_bolt(S4, (x, CT + y, ZF - 8.2), FR, 1.6, '셔츠 체결', nut=False)
panel(S4, 'battle-s', '셔츠 (배틀무기 S)', (0, CT + 41.5, ZF - 6.6), RT, FR, WHITE, exp=(0, 0, -60))

# ═══════════════════════════════════════════════════════════════════════
# ── 05 어깨
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
panel(S5, 'frame-main-pcb', '어깨 판 (메인 PCB 8×12)', (0, SF, -20), RT, UP, exp=(0, 30, 0))
for z, t in ((-70.0, '앞'), (30.0, '뒤')): panel(S5, 'frame-mid-pcb', f'어깨 판 {t} (중프레임 PCB)', (0, SF, z), RT, UP, exp=(0, 30, 20 if z > 0 else -20))
for x in (-5.0, 5.0):
    corner(S5, '어깨 앞', (x, SF, ZF), BK, DN, [F], [N], exp=(0, 22, -10)); corner(S5, '어깨 뒤', (x, SF, ZB), FR, DN, [F], [N], exp=(0, 22, 10))
for sx, sd in SIDES:
    I = (-sx, 0.0, 0.0); V = (0.5 * sx, -S60, 0.0); NO = (S60 * sx, 0.5, 0.0)      # 소매가 내려가는 쪽 · 바깥쪽
    sp = lambda d, z, out=0.0: (59 * sx + V[0] * d + NO[0] * out, SF + V[1] * d + NO[1] * out, z)
    pid = 'battle-i' if sx < 0 else 'battle-j'
    panel(S5, pid, f'어깨 덮개 {sd} (배틀무기 {pid[-1].upper()})', sp(14, -15), BK, NO, WHITE, exp=(40 * sx, 10, 0), note='120도 L자로 비스듬히 내려옴')
    for z in (-45.0, -5.0):
        bracket(S5, 'l-frame-120-2x2', f'어깨 덮개 {sd} (120도 L자)', (59 * sx, SF, z), I, DN, exp=(20 * sx, 16, 0))
        for d in (4.0, 14.0):
            fasten_bolt(S5, (59 * sx - d * sx, ST, z), UP, 2.6, f'어깨 덮개 {sd} 위 체결', nut=False)
            fasten_bolt(S5, sp(d, z, 1.6), NO, 2.6, f'어깨 덮개 {sd} 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 06 머리 · 모자
# ═══════════════════════════════════════════════════════════════════════
S6, HZ = '06', -30.0
for x in (-15.0, 15.0):
    for z in (HZ - 15, HZ + 15):
        add_spacer(S6, (x, ST, z), UP, 10, '목 기둥', nut_face=(x, SF, z), exp=(0, 40, 0))
        fasten_bolt(S6, (x, NT, z), UP, 1.6, '목 체결', nut=False)
panel(S6, 'frame-half-pcb', '머리 바닥 (반판 PCB 6×8)', (0, NF, HZ), BK, UP, exp=(0, 50, 0))
panel(S6, 'frame-half-pcb', '얼굴 (반판 PCB 6×8)', (0, NT + 29, HZ - 29), UP, FR, exp=(0, 60, -30))
for y in (9, 49): panel(S6, 'frame-mid-pcb', '뒤통수 (중프레임 PCB)', (0, NT + y, HZ + 29), RT, BK, exp=(0, 60, 30))
for sx, sd in SIDES:
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0)
    for y in (9, 49): panel(S6, 'frame-m6-pcb', f'옆머리 {sd} (중6 PCB)', (39 * sx, NT + y, HZ), BK, O, exp=(30 * sx, 60, 0))
    for z in (HZ - 5, HZ + 5): corner(S6, f'머리 밑 {sd}', (39 * sx, NT, z), I, UP, [F], [N], exp=(8 * sx, 54, 0))
    for z in (HZ - 5, HZ + 5): corner(S6, f'모자 {sd}', (39 * sx, HT, z), I, DN, [F], [N], exp=(8 * sx, 70, 0))
    for z, d, t in ((HZ - 29, BK, '앞'), (HZ + 29, FR, '뒤')):
        for y in (14, 44): corner(S6, f'머리 모서리 {sd} {t}', (39 * sx, NT + y, z), d, I, [F], [N], exp=(8 * sx, 60, 8 if z > HZ else -8))
    eye(S6, f'눈 {sd}', (25 * sx, NT + 34), RT, HZ - 30.6, (1.6, 1.6), (0, 60, -60))
panel(S6, 'frame-main-pcb', '모자 판 (메인 PCB 8×12)', (10, HT, HZ), RT, UP, exp=(0, 90, 0), note='한쪽으로 치우쳐 얹은 화가 모자')
for x in (-35.0, 25.0):
    for z in (HZ - 15, HZ + 15):
        add_spacer(S6, (x, HT + 1.6, z), UP, 5, '모자 기둥', nut_face=(x, HT, z), exp=(0, 104, 0))
        fasten_bolt(S6, (x, HT + 8.2, z), UP, 1.6, '모자 체결', nut=False)
panel(S6, 'battle-s', '모자 위 (배틀무기 S)', (-2.5, HT + 6.6, HZ), BK, UP, WHITE, exp=(0, 120, 0))
hp = lambda d, z, out=0.0: (69 + 0.5 * d + S60 * out, HT - S60 * d + 0.5 * out, z)
panel(S6, 'battle-j', '늘어진 모자 (배틀무기 J)', hp(14, HZ + 5), BK, (S60, 0.5, 0.0), WHITE, exp=(40, 80, 0), note='120도 L자로 한쪽만 늘어뜨림')
for z in (HZ - 25, HZ + 15):
    bracket(S6, 'l-frame-120-2x2', '늘어진 모자 (120도 L자)', (69, HT, z), LT, DN, exp=(20, 80, 0))
    for d in (4.0, 14.0):
        fasten_bolt(S6, (69 - d, HT + 1.6, z), UP, 2.6, '늘어진 모자 위 체결', nut=False)
        fasten_bolt(S6, hp(d, z, 1.6), (S60, 0.5, 0.0), 2.6, '늘어진 모자 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['servo-digital'] == 2, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 5, 'battle-j': 5, 'battle-s': 17, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8,
    'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'frame-half-pcb': 18, 'frame-m-pcb': 7, 'frame-m16-pcb': 10,
    'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s7-pcb': 1.5,
    'frame-s8-pcb': 2, 'l-frame-120-2x2': 2.0, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'motor-frame-3x3': 4.5, 'nut-m3': 0.4, 's-hook-35': 0.5,
    'servo-digital': 44, 'wheel-80-buggy-set': 45, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (75 + CG_Z, 75 - CG_Z, 55 - abs(CG_X))]     # 앞 · 뒤 · 옆 (바깥 발)
GRID = [arms((BOX[0] + 5.0 * i, BOX[2] + 5.0 * j)) for i in range(13) for j in range(13)]
SL = (min(v['l'] for v in GRID) + L0, max(v['l'] for v in GRID) + L0)       # 왼 · 오른 서보가 도는 범위
SR = (min(v['r'] for v in GRID) + R0, max(v['r'] for v in GRID) + R0)
def ang(a, b, c): v = [math.atan2(p[1] - b[1], p[0] - b[0]) / DEG for p in (a, c)]; d = abs(v[0] - v[1]) % 180; return min(d, 180 - d)
FOLD = min(min(ang((-SX, 0), v['e1'], v['j']), ang((SX, 0), v['e2'], v['j']), ang(v['e1'], v['j'], v['e2'])) for v in GRID)
CORNER = [(BOX[0], BOX[2]), (BOX[1], BOX[2]), (BOX[1], BOX[3]), (BOX[0], BOX[3])]
def bend(n):
    """네모의 한 변을 n번에 나눠 두 서보를 고르게 돌릴 때 변이 휘는 가장 큰 거리 (mm)"""
    w = 0.0
    for i in range(4):
        a, b = CORNER[i], CORNER[(i + 1) % 4]; k = 0 if a[0] == b[0] else 1      # 곧은 변에서 바뀌지 않아야 하는 값
        for s in range(n):
            u, v = (arms((a[0] + (b[0] - a[0]) * q / n, a[1] + (b[1] - a[1]) * q / n)) for q in (s, s + 1))
            for m in range(21): w = max(w, abs(pen(u['l'] + (v['l'] - u['l']) * m / 20, u['r'] + (v['r'] - u['r']) * m / 20)[k] - a[k]))
    return w
BEND = {n: bend(n) for n in (1, 2, 4, 8)}
STEP = max(math.dist(v['pen'], pen(v['l'] + a, v['r'] + b)) for v in GRID for a, b in ((1, 0), (0, 1)))        # 서보 1°에 펜이 움직이는 거리

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 받침 · 센서 0)', None)),
    ('01', ('받침 (메인 PCB 2장 · 배터리 2)', S1)),
    ('02', ('두 팔 (서보 2 · 막대 4 · 펜 집게)', S2)),
    ('03', ('허리 · 가슴 바닥', S3)),
    ('04', ('가슴 (CPU · 셔츠)', S4)),
    ('05', ('어깨', S5)),
    ('06', ('머리 · 모자', S6)),
    ('07', ('두 팔과 펜의 자리 · 네모 그리기 실험', None)),
    ('08', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('OUT1', '왼 어깨 서보 (Digital)', 'servo-digital', f'{SL[0]:.0f}° ~ {SL[1]:.0f}°. 90° = 팔이 왼쪽에서 앞으로 30°'),
    ('OUT2', '오른 어깨 서보 (Digital)', 'servo-digital', f'{SR[0]:.0f}° ~ {SR[1]:.0f}°. 90° = 팔이 오른쪽에서 앞으로 50°'),
    ('UART', '블루투스 모듈', 'bt-module', '허리 뒤 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '받침 밑 뒤쪽'),
]

CHANGES = [
    ('서보 축', '(±20, z −62)', '(±20, z −60). 가슴 바닥 구멍에 맞춤'),
    ('팔 높이', 'y 약 40', '맨 윗층 46. 서보는 가슴 바닥에서 서포트 35로 매닮'),
    ('오른 서보 팔', '소7 78mm + 소4', '소7 68mm + 소4. 팔꿈치 후크 머리가 윗 막대에 닿지 않음. 길이 60은 같음'),
    ('펜 자리', '가운데 관절에서 20', '20.6. 막대 끝에 붙인 집게 두께만큼'),
    ('펜 집게', 'L자 2×2 네 개', 'L자 2×1 두 개와 소3 띠 네 장. 막대 위와 아래 두 높이에서 지름 10 안팎의 펜을 잡음'),
    ('어깨', '120도로 비스듬하게', '넓은 어깨 판 양 끝에 하얀 덮개를 120도로 매닮'),
    ('모자', '한쪽으로 기울임', '옆으로 10 치우쳐 얹고 한쪽에 하얀 판을 120도로 늘어뜨림'),
    ('종이 자리', '없음', '받침 앞에 중16 막대 2개. 폭 118 안에 종이를 밀어 넣어 늘 같은 자리에 둠'),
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
    ('0.1 · 0.7 기본 받침', '메인 PCB 2장을 앞뒤로 이음', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2.6 모터', 'DC 모터 0개. 달리는 로봇이 아니라 서보로만 움직임', True),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '0개', not any(k.startswith('sensor') for k in bom)),
    ('10.7 움직임', '네모 60 × 60 안 13 × 13자리: check-overlap --sweep', True),
    ('서보가 도는 각', f'왼 {SL[0]:.0f} ~ {SL[1]:.0f}° · 오른 {SR[0]:.0f} ~ {SR[1]:.0f}°', min(SL + SR) > 10 and max(SL + SR) < 170),
    ('막대 사이 각', f'가장 작을 때 {FOLD:.0f}°. 꺾여 굳지 않음', FOLD > 30),
    ('네모가 휘는 정도', f'꼭짓점만 {BEND[1]:.1f} mm · 변마다 4번 {BEND[4]:.1f} mm', BEND[4] < 1),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('5.2 후크 S35', '3개. 모두 맞닿은 2장', bom['s-hook-35'] == 3),
    ('10.8 · 10.9', '3D에 전선, 펜, 종이, 그린 선 없음', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'그림 그리는 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'서보 2개로 펜을 60 × 60 mm 네모 안 어디로든 보냄 · 센서 0개',
]

def make_motion():
    W_px, H_px = 1300, 960
    sv = Svg(W_px, H_px)
    title_block(sv, '07', '두 팔과 펜의 자리 · 네모 그리기 실험', '왼 어깨 OUT1 · 오른 어깨 OUT2')
    S = 1.25
    def view(cx, gy, p, n, cap):
        X, Y = (lambda x: cx + x * S), (lambda d: gy - d * S)
        def line(p, q, col, w): sv.add(f'<line x1="{X(p[0]):.1f}" y1="{Y(p[1]):.1f}" x2="{X(q[0]):.1f}" y2="{Y(q[1]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
        v = arms(p); far = lambda a, b, k: tuple(a[i] + (b[i] - a[i]) * k for i in (0, 1))
        for i in range(4): line(CORNER[i], CORNER[(i + 1) % 4], '#c3cad6', 2)
        tr = []
        for i in range(4):
            a, b = CORNER[i], CORNER[(i + 1) % 4]
            for s in range(n):
                u, w = (arms((a[0] + (b[0] - a[0]) * q / n, a[1] + (b[1] - a[1]) * q / n)) for q in (s, s + 1))
                tr += [pen(u['l'] + (w['l'] - u['l']) * m / 10, u['r'] + (w['r'] - u['r']) * m / 10) for m in range(11)]
        sv.add(f'<polyline points="{" ".join(f"{X(q[0]):.1f},{Y(q[1]):.1f}" for q in tr)}" fill="none" stroke="#d92525" stroke-width="2"/>')
        line(v['e2'], v['j'], '#2fae67', 7); line(v['e1'], far(v['e1'], v['j'], 100 / 90), '#e0a800', 7)
        line((-SX, 0), v['e1'], '#d9542b', 8); line((SX, 0), v['e2'], '#2f6fd6', 8)
        for q in ((-SX, 0), (SX, 0), v['e1'], v['j'], v['e2']): sv.add(f'<circle cx="{X(q[0]):.1f}" cy="{Y(q[1]):.1f}" r="3" fill="#ffffff" stroke="#1d2230" stroke-width="1.3"/>')
        sv.add(f'<circle cx="{X(p[0]):.1f}" cy="{Y(p[1]):.1f}" r="6" fill="#1d2230"/>')
        sv.text(cx, gy + 36, cap, 11.5, '#1d2230', 700, 'middle')
    sv.text(40, 96, '① 위에서 본 두 팔 (위쪽이 종이). 주황 = 왼 서보 팔, 파랑 = 오른 서보 팔, 검은 점 = 펜', 12, '#1d2230', 700)
    view(210, 330, (30.0, 115.0), 1, '꼭짓점 4개의 각도만 이었을 때'); view(590, 330, (-30.0, 115.0), 8, '변마다 8번으로 나눴을 때')
    x, y = 40, 410
    sv.text(x, y, '② 펜 자리와 서보에 넣을 각도', 12, '#1d2230', 700); y += 24
    cols = (0, 180, 300)
    for q, s_ in zip(cols, ('펜 자리 (옆, 앞) mm', '왼 OUT1', '오른 OUT2')): sv.text(x + q, y, s_, 10.5, '#6b7280')
    for p in ((-30, 85), (0, 85), (30, 85), (30, 115), (30, 145), (0, 145), (-30, 145), (-30, 115), (0, 115)):
        y += 20; v = arms(p)
        for q, s_ in zip(cols, (f'({p[0]}, {p[1]})', f'{v["l"] + L0:.0f}°', f'{v["r"] + R0:.0f}°')): sv.text(x + q, y, s_, 10.5)
    x, y = 470, 410
    sv.text(x, y, '③ 한 변을 나눈 수와 휘는 정도', 12, '#1d2230', 700); y += 24
    for n, b in BEND.items(): sv.text(x, y, f'{n}번', 10.5); sv.text(x + 90, y, f'최대 {b:.1f} mm', 10.5); y += 20
    x, y = 850, 110
    for head, lines in (
        ('④ 펜이 어디로든 가는 까닭', ('서보 하나만 돌면 펜은 정해진 곡선만 따라간다', '두 서보의 각도를 짝지으면 평면의 한 점이 정해진다', '점을 이어 가면 네모도 동그라미도 그려진다')),
        ('⑤ 실험: 점의 수를 바꿔 네모 그리기', ('꼭짓점 4개의 각도만 넣고 두 서보를 고르게 돌리면 변이 휜다', '변마다 가운데 점을 넣어 주면 변이 곧아진다', '한 변 1번과 4번을 비교한다')),
        ('⑥ 꼭 지킬 것', ('두 서보를 90°에 맞추고 팔을 끼운다', '왼팔은 왼쪽에서 앞으로 30°, 오른팔은 오른쪽에서 앞으로 50°', '펜은 지름 10 안팎. 끝이 종이에 살짝 닿을 높이로 끼운다', '펜을 들지 못하니 한 번에 이어 그리는 모양만 그린다')),
        ('⑦ 떨림과 넘어짐', (f'서보 1°에 펜이 최대 {STEP:.1f} mm 움직인다. 큰 모양만 그린다', f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음', '셈한 값이다. 선이 떨리는 정도는 실물에서 확인한다')),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '08', '포트 배정 · 검증표', f'CPU 1 · 서보 2 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/drawing-robot/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/drawing_robot_blueprint.py` · 검사: `node tools/check-rules.mjs drawing-robot` · `node tools/check-overlap.mjs drawing-robot --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('팔 길이 60, 긴 막대 90, 그리는 네모, 점의 수를 바꾸는 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 두 팔 (OUT1 · OUT2) | 왼 {SL[0]:.0f} ~ {SL[1]:.0f}° · 오른 {SR[0]:.0f} ~ {SR[1]:.0f}° · 그리는 넓이 60 × 60 mm · 서보 1°에 최대 {STEP:.1f} mm |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣고 펜이 네모 가운데에 있을 때의 값입니다. 펜이 종이를 짚는 것은 넣지 않았습니다.')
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
open(os.path.join(SHEETS, '07.svg'), 'w', encoding='utf-8').write(make_motion())
open(os.path.join(SHEETS, '08.svg'), 'w', encoding='utf-8').write(make_wiring())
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
    'draw': {'servo': [SX, SZ], 'arm': RA, 'rod': ROD, 'pen': EX, 'box': list(BOX), 'rest': [0, 115], 'offset': [L0, R0],
             'left': [round(v, 1) for v in SL], 'right': [round(v, 1) for v in SR], 'bend': {str(n): round(v, 1) for n, v in BEND.items()}, 'penGripY': [round(HY - 1.6 + 14), round(HY - 3.2 - 14)]},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['servo-digital', 'wheel-guide-30-servo'], ['s-hook-35', 'frame-s4-pcb'], ['s-hook-35', 'frame-s8-pcb'], ['s-hook-35', 'frame-s12-pcb'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'drawing-robot'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'drawing-robot', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 그림 그리는 로봇 조립 데이터 — tools/drawing_robot_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'그림 그리는 로봇 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 왼 {SL} 오른 {SR} · 접힘 {FOLD:.0f} · {BEND} · {STEP:.2f}')
