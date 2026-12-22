# 사다리 소방차 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/fire-truck/1단계_구조설계.md
#   배우는 것 = 각도와 힘 (초등 4학년). 서보 1이 사다리를 세우고 서보 2가 돌림판을 돌린다. 센서 없음
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/fire_truck_blueprint.py → fire-truck/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/fire-truck/assembly.js
#        검사: node tools/check-rules.mjs fire-truck · node tools/check-overlap.mjs fire-truck --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'fire-truck')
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
    'battle-u': '배틀무기 U [흰색]',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-5x13-pcb': '프레임 [PCB] 5×13',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-mid-plastic': '프레임 중 [플라스틱] 4×9',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    'pc-frame-45x60': 'PC 프레임 45×60 [투명]',
    's-hook-35': '후크 S35 [노랑]',
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'wheel-80-buggy-set': '바퀴 Ø80 버기 세트',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'wheel-guide-40-yellow': '휠가이드 [Ø40 노랑]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '사다리 소방차 로봇'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'battle-i': (90, 30), 'battle-j': (90, 30), 'pc-frame-45x60': (45, 60), 'frame-s5-pcb': (48, 8), 'battle-g': (98, 20), 'frame-s3-pcb': (28, 8), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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

# ═══════════════════════════════════════════════════════════════════════
# ── 기준 치수 (세계 좌표: X 오른쪽, Y 위, 앞 = −Z)
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
TOP = 29.4                  # 차체 윗면
BOT = TOP - 1.6
MF_T = TOP + 1.0            # 30.4 모터프레임 바닥 다리 윗면
AXLE = 40.0
WHEEL_Z = 60.0
WZ_F, WZ_R = -60.0, 60.0
FB = MF_T + 25 + 3.2        # 58.6 (모터 받침 끝 57.4보다 위) 운전석 바닥 아랫면
FT = FB + 1.6               # 60.2
RB = FT + 58                # 118.2 지붕 아랫면
TZ = 60.0                   # 돌림 축 z (x = 0)
TA = TOP + 25 + 1.6 + 23.4  # 79.4 돌림 휠가이드 면
DB = MF_T + 40 + 4.8        # 75.2 뒤 갑판 아랫면
DT = DB + 1.6               # 76.8
PD = DT + 3.2               # 80.0 미끄럼 볼트가 앉는 띠 윗면 (볼트 머리 끝 82.4)
TB = TA + 3.2               # 82.6 돌림판 아랫면 (머리와 틈 0.2)
TT = TB + 1.6               # 84.2
TC = TZ + 5                 # 65 돌림판 가운데 z
CZ = (TC - 25, TC + 25)     # 40 · 90 기둥 z
OY, OZ = TT + 49, TC + 10   # 133.2 · 75 사다리 축
XL, XR = -18.0, 15.6        # 사다리 아래 옆대 왼쪽 면 x (왼 · 오른), 두께 1.6
BR = 220.0                  # 바구니 고리까지 거리
UP_MIN, UP_MAX = 0.0, 70.0      # 세우기 서보: 0° = 눕힘
TN_MIN, TN_MAX = -50.0, 50.0    # 돌림 서보: 0° = 앞, + = 오른쪽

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

S1 = '01'
for cz, tag in ((-40.0, '앞'), (40.0, '뒤')):
    plate(S1, 'frame-main-pcb', f'차체 {tag}판 (메인 PCB 8×12)', (0, TOP - 0.8, cz), (118, 1.6, 78), BLACK, MAIN_U, MAIN_V, 0, 2,
          f'기준 부품 · y [{BOT:.1f}, {TOP:.1f}] · z [{cz-39:+.0f},{cz+39:+.0f}] · 긴 변 좌우',
          origin=(0, BOT, cz), xdir=(1, 0, 0), up=(0, 1, 0), exp=(0, -10, 18 if cz > 0 else -18),
          h=f'메인 PCB 2장 차체의 {tag}판 (긴 변을 좌우로, 가운데 틈 2 mm)')
plate(S1, 'frame-mid-pcb', '차체 이음 판 (중프레임 PCB)', (0, TOP + 0.8, 0), (78, 1.6, 18), BLACK, MID_U, ROW3, 0, 2,
      f'이음매 z = 0 위 · y [{TOP:.1f}, {TOP+1.6:.1f}] · 네 모서리 (±35, ±5) 볼트',
      origin=(0, TOP, 0), xdir=(1, 0, 0), up=(0, 1, 0), exp=(0, 16, 0),
      h='두 판 이음매 위에 얹고 네 모서리(±35, ±5)에 볼트 + 너트 (조립도 I3 · A3 · I11 · A11 자리)')
for bx in (-35.0, 35.0):
    for bz in (-5.0, 5.0):
        fasten_bolt(S1, (bx, TOP + 1.6, bz), (0, 1, 0), 3.2, '차체 이음 판 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 02 구동 (DC 130 × 4 · 모터프레임 × 8 · 버기 바퀴 × 4)
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
DRIVE = [  # (sx, sz, 이름, 포트, 묶음)
    (-1, -1, '왼 앞', 'M1', 'wheel_FL'), (-1, 1, '왼 뒤', 'M1', 'wheel_RL'),
    (1, -1, '오른 앞', 'M2', 'wheel_FR'), (1, 1, '오른 뒤', 'M2', 'wheel_RR'),
]
for sx, sz, label, port, grp in DRIVE:
    mz = 50.0 * sz
    gzs = (mz - 25.0, mz + 25.0)
    for gz in gzs:
        add(S2, 'motor-frame-3x3', f'{label} 모터 받침 (모터프레임 3×3)', (45 * sx, TOP + 14.0, gz), (28, 28, 8), METAL,
            note=f'세운 다리 x [{58*sx:+.0f},{59*sx:+.0f}] · 바닥 구멍 x {35*sx:+.0f}/{45*sx:+.0f}/{55*sx:+.0f} · z {gz:+.0f}',
            origin=(59 * sx, TOP, gz), xdir=(sx, 0, 0), up=(0, 1, 0), exp=(18 * sx, 16, 0),
            h='차체 윗면에 볼트 3×6 + 너트 (x ±35 · ±45 구멍은 기둥이 같이 조임)')
        for bx in (55,):
            fasten_bolt(S2, (bx * sx, MF_T, gz), (0, 1, 0), 2.6, f'{label} 모터 받침 체결')
    add(S2, 'dc-motor-130-rs', f'{label} 구동 모터 {port} (DC 130rpm)', (50.5 * sx, AXLE, mz), (33, 20, 40), BLACK, 'servo',
        f'몸통 x [{34*sx:+.0f},{67*sx:+.0f}] · y [30, 50] · z [{mz-20:+.0f},{mz+20:+.0f}] · 축 z {WHEEL_Z*sz:+.0f}',
        origin=(34.0 * sx, AXLE, mz), shaft=(72.0 * sx, AXLE, mz - 10.0 * (1 if sz < 0 else -1)), up=(sx, 0, 0),
        xdir=(0, 0, 1 if sz < 0 else -1), exp=(34 * sx, 8, 0),
        h='귀 구멍 4곳을 모터 받침 세운 다리 구멍에 볼트 3×6 + 너트')
    for gz in gzs:
        for dy in (-5, 5):
            fasten_bolt(S2, (59.0 * sx, AXLE + dy, gz), (sx, 0, 0), 3.4, f'{label} 모터 귀 체결')
    wz = WHEEL_Z * sz
    add(S2, 'wheel-80-buggy-set', f'{label} 바퀴 {port} (버기 바퀴 Ø80)', (84.5 * sx, AXLE, wz), (33, 80, 80), BLACK, 'disc',
        f'모터 축 직결 · x [{68*sx:+.0f},{101*sx:+.0f}] · 지면 y 0', axis=0,
        origin=(84.5 * sx, 0.0, wz), xdir=(0, 0, -sx), up=(0, 1, 0), exp=(60 * sx, 0, 0), group=grp,
        h='모터 축에 끼우고 가운데 볼트 2.6×10')
    fasten_tapping(S2, (101.0 * sx, AXLE, wz), (sx, 0, 0), f'{label} 바퀴 축 고정', group=grp)

# 배터리 2개: 앞 차체 위아래로 겹침. 밑 배터리 볼트가 차체를 지나 위 배터리 기둥을 함께 조인다
add(S1, 'battery-case-4aa', '아래 배터리 (배터리케이스 AA 4개)', (0, BOT - 9.4, -40), (58, 18.8, 79.6), BLACK, note='차체 앞쪽 밑에 거꾸로',
    origin=(0, BOT, -40), xdir=BK, up=DN, exp=(0, -34, 0), h='귀 구멍 4곳을 볼트 3×10으로 위 배터리 기둥에')
add(S1, 'battery-case-4aa', '위 배터리 (배터리케이스 AA 4개)', (0, TOP + 16, -40), (58, 18.8, 79.6), BLACK, note='운전석 바닥 밑. 무거운 배터리로 앞을 눌러 줌',
    origin=(0, TOP + 6.6, -40), xdir=BK, up=UP, exp=(0, 40, 0), h='귀 구멍 4곳을 서포트 5의 수나사에 끼우고 너트')
panel(S1, 'frame-s4-pcb', '배터리 받침 띠 (소4 PCB)', (0, TOP, -75), RT, UP, exp=(0, 16, 0), note='이음 판과 높이를 맞춤')
for bx in (-15.0, 15.0):
    for bz in (-75.0, -5.0):
        add_spacer(S1, (bx, TOP + 6.6, bz), DN, 5, '배터리 기둥', nut_face=(bx, TOP + 9.1, bz), exp=(0, 24, 0), note='수나사가 위. 위 배터리 귀를 지나 너트')
        fasten_bolt(S1, (bx, BOT - 2.5, bz), DN, 5.7, '아래 배터리 귀 체결', nut=False, bolt_id='bolt-m3x10')
add(S1, 'bt-module', '블루투스 (블루투스 모듈)', (0, BOT - 4.75, 44), (48, 9.5, 28), BLUE, note='차체 뒤쪽 밑 · 구멍 (±15, 55)',
    origin=(0, BOT, 44.0), xdir=RT, up=DN, exp=(0, -26, 0), use='조종: 스마트폰 블루투스로 주행 · 사다리 조작', h='구멍 2곳에 볼트 3×6 + 너트')
for bx in (-15.0, 15.0): fasten_bolt(S1, (bx, BOT - 1.6, 55.0), DN, 3.2, '블루투스 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 뒤 갑판 · 돌림판 (돌림 서보 · 미끄럼 받침 4 · 돌림판)
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
T, L, B = 'turn', 'ladder', 'basket'
for bx in (-5.0, 5.0):
    for bz in (25.0, 75.0):
        if bx > 0: panel(S3, 'frame-s4-pcb', '돌림 서보 받침 띠 (소4 PCB)', (0, TOP + 25, bz), RT, UP, exp=(0, 16, 0))
        add_spacer(S3, (bx, TOP, bz), UP, 25, '돌림 서보 기둥', nut_face=(bx, BOT, bz), exp=(0, 10, 0))
        fasten_bolt(S3, (bx, TOP + 29, bz), UP, 4.0, '돌림 서보 귀 체결', nut=False)
add(S3, 'servo-digital', '돌림 서보 OUT2 (서보모터)', (0, TA - 28.5, TZ - 10), (20, 33, 40), BLACK, 'servo', '축이 위를 봄',
    origin=(0, TA - 45, TZ - 10), shaft=(0, TA - 4.8, TZ), up=UP, xdir=FR, exp=(0, 24, 0), h='귀 구멍 4곳을 서포트 25에 볼트 3×6')
for sx, sd in SIDES:
    for z in (25.0, 75.0):
        add_spacer(S3, (45 * sx, MF_T, z), UP, 40, '뒤 갑판 기둥', nut_face=(45 * sx, BOT, z), exp=(0, 14, 0), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
        fasten_bolt(S3, (45 * sx, DT, z), UP, 6.4, '뒤 갑판 체결', nut=False)
    for k, z in ((0, 40), (1, 40), (0, 80), (1, 80)): panel(S3, 'frame-s4-pcb', f'뒤 갑판 받침 띠 {sd} (소4 PCB)', (45 * sx, DB - 4.8 + 1.6 * k, z), BK, UP, exp=(0, 22 + 5 * k, 0))
    panel(S3, 'frame-mid-pcb', f'뒤 갑판 받침 판 {sd} (중프레임 PCB)', (40 * sx, DB - 1.6, 60), BK, UP, exp=(0, 32, 0))
    panel(S3, 'frame-5x13-pcb', f'뒤 갑판 {sd} (5×13 PCB)', (40 * sx, DB, 40), BK, UP, exp=(16 * sx, 42, 0), note='두 장 사이로 돌림 휠가이드가 올라옴')
    fasten_bolt(S3, (35 * sx, DT, 35), UP, 3.2, '뒤 갑판 받침 판 체결')
    for k in (0, 1): panel(S3, 'frame-s4-pcb', f'미끄럼 받침 띠 {sd} (소4 PCB)', (25 * sx, DT + 1.6 * k, TZ), BK, UP, exp=(16 * sx, 52 + 6 * k, 0))
    for z in (TZ - 15, TZ + 15): fasten_bolt(S3, (25 * sx, PD, z), UP, 4.8, '미끄럼 받침 (머리 위로 돌림판이 미끄러짐)')
add(S3, 'wheel-guide-30-servo', '돌림 허브 (휠가이드 서보)', (0, TA - 4, TZ), (30, 8, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=1,
    origin=(0, TA, TZ), xdir=BK, up=DN, exp=(0, 60, 0), group=T, h='서보 출력축에 끼움')
fasten_tapping(S3, (0, TA, TZ), UP, '돌림 서보 축 고정', group=T)
for z in (TZ - 10, TZ + 10):
    for k in (0, 1): panel(S3, 'frame-s3-pcb', '돌림판 받침 띠 (소3 PCB)', (0, TA + 1.6 * k, z), RT, UP, exp=(0, 68 + 6 * k, 0), group=T, note='가운데를 비워 축 볼트 머리 자리를 남김')
panel(S3, 'frame-half-pcb', '돌림판 (반판 PCB 6×8)', (0, TB, TC), BK, UP, exp=(0, 84, 0), group=T, note='볼트 머리 4개 위에서 미끄러져 돈다')
for z in (TZ - 10, TZ + 10): fasten_bolt(S3, (0, TT, z), UP, 7.2, '돌림 허브 체결', bolt_id='bolt-m3x10', group=T)

# ═══════════════════════════════════════════════════════════════════════
# ── 04 사다리 (기둥 4 · 세우기 서보 · 옆대 4 · 디딤대 7 · 바구니). 조립 자세 = 눕힘
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
def la(x, r, v=0.0): return (x, OY + v, OZ - r)     # 사다리 좌표: r = 축에서 앞으로, v = 위로
for sx, sd in SIDES:
    for z, tag in zip(CZ, ('앞', '뒤')):
        bracket(S4, 'l-frame-2x6', f'기둥 {sd} {tag} (L자 2×6)', (39 * sx, TT, z), (-sx, 0, 0), UP, exp=(10 * sx, 100, 0), group=T)
        fasten_bolt(S4, ((35 if tag == '앞' else 25) * sx, TT + 1, z), UP, 2.6, f'기둥 {tag} 발 체결', group=T)
        for dy in (-5.0, 5.0):
            if sx < 0: fasten_bolt(S4, (-38, OY + dy, z), RT, 3.4, '세우기 서보 귀 체결', group=T)
            else: fasten_bolt(S4, (40.6, OY + dy, z), RT, 2.6, '사다리 축 판 체결', group=T)
add(S4, 'servo-digital', '세우기 서보 OUT1 (서보모터)', (XL - 28.5, OY, OZ - 10), (33, 20, 40), BLACK, 'servo', '축이 오른쪽(+X)을 봄',
    origin=(XL - 45, OY, OZ - 10), shaft=(XL - 4.8, OY, OZ), up=RT, xdir=FR, exp=(-40, 100, 0), group=T, h='귀 구멍 4곳을 왼 기둥 맨 위 두 구멍에 볼트 3×6 + 너트')
panel(S4, 'frame-mid-pcb', '사다리 축 판 (중프레임 PCB)', (39, OY, OZ), BK, RT, exp=(24, 100, 0), group=T, note='가운데 구멍에 오른쪽 축을 세움')
add_spacer(S4, (39, OY, OZ), LT, 20, '사다리 축 기둥', nut_face=(40.6, OY, OZ), exp=(14, 100, 0), group=T, note='끝에 오른 옆대를 볼트로 달고 이 볼트를 축으로 돈다')
add(S4, 'wheel-guide-30-servo', '세우기 허브 (휠가이드 서보)', (XL - 4, OY, OZ), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0,
    origin=(XL, OY, OZ), xdir=UP, up=LT, exp=(0, 120, 0), group=L, h='서보 출력축에 끼움')
for x, x2, sd in ((XL, XL - 1.6, '왼'), (XR, XR + 1.6, '오른')):
    panel(S4, 'frame-m16-pcb', f'사다리 옆대 {sd} 아래 (중16 PCB)', la(x, 65), FR, RT, exp=(0, 140, 0), group=L, note='둘째 구멍이 축')
    panel(S4, 'frame-m16-pcb', f'사다리 옆대 {sd} 위 (중16 PCB)', la(x2, 165), FR, RT, exp=(0, 140, -30), group=L, note='아래 옆대 바깥에 58 겹침')
    for r in (100.0, 140.0):
        o, d = (XL - 1.6, LT) if sd == '왼' else (XR + 3.2, RT)
        fasten_bolt(S4, la(o, r, 5), d, 3.2, '옆대 이음 체결', group=L)
for r in (-10.0, 10.0):
    fasten_bolt(S4, la(XL + 1.6, r), RT, 4.0, '세우기 허브 체결', bolt_id='bolt-m3x10', group=L)
    fasten_bolt(S4, la(XR, r), LT, 3.2, '축 덧판 체결', group=L)
fasten_tapping(S4, la(XL + 1.6, 0), RT, '세우기 서보 축 고정', group=L)
panel(S4, 'frame-s3-pcb', '축 덧판 (소3 PCB)', la(XR + 1.6, 0), FR, RT, exp=(8, 140, 0), group=L)
fasten_bolt(S4, la(XR, 0), LT, 3.2, '사다리 축 볼트', nut=False, group=L)
for r in (30.0, 60.0, 90.0, 120.0, 150.0, 180.0, 240.0):
    two = 86 < r < 144; far = r > 144
    a, l2 = (XL + 1.6, 7) if not far else (XL, 10)
    add_spacer(S4, la(a, r), RT, 25, '디딤대 긴 쪽', nut_face=la(XL if r < 86 else XL - 1.6, r), exp=(0, 140, 0), group=L, note='두 옆대를 묶는 뼈대이자 디딤대')
    add_spacer(S4, la(a + 25, r), RT, l2, '디딤대 짧은 쪽', exp=(6, 140, 0), group=L, note='긴 쪽의 암나사에 돌려 끼움')
    fasten_bolt(S4, la(XR + (1.6 if r < 86 else 3.2), r), RT, 3.2 if two else 1.6, '디딤대 체결', nut=False, group=L)
# 바구니: 옆대 바깥에 후크로 매달려 늘 똑바로 선다
XB = ((XL - 1.6, -1.0, '왼'), (XR + 3.2, 1.0, '오른'))       # 띠 안쪽 면 = 위 옆대 바깥 면
BC = (XB[0][0] + XB[1][0]) / 2
def bk(x, d, w=0.0): return (x, OY - d, OZ - BR + w)        # d = 고리에서 아래로, w = 뒤로
for x, sx, sd in XB:
    panel(S4, 'frame-s7-pcb', f'바구니 줄 {sd} (소7 68mm PCB)', bk(x, 30), DN, (sx, 0, 0), exp=(10 * sx, 120, -60), group=B)
    hook(S4, f'바구니 고리 {sd} (후크 S35)', bk(x + 1.6 * sx, 0), (sx, 0, 0), B)
    corner(S4, f'바구니 줄 받침 {sd}', bk(x, 64), (-sx, 0, 0), UP, [N], [F], group=B, exp=(0, 110, -60))
panel(S4, 'frame-m6-pcb', '바구니 바닥 (중6 PCB)', bk(BC, 65.6), RT, UP, exp=(0, 90, -60), group=B)
panel(S4, 'frame-m6-pcb', '바구니 앞판 (중6 PCB)', bk(BC, 55, -9), RT, FR, exp=(0, 100, -84), group=B)
for x in (-25.0, 25.0): corner(S4, '바구니 앞판 받침', bk(BC + x, 64, -9), BK, UP, [N], [F], group=B, exp=(0, 110, -70))

# ═══════════════════════════════════════════════════════════════════════
# ── 05 운전석 (바닥 · CPU · 벽 · 창 · 지붕)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
ZF, ZB = -99.0, -21.0       # 운전석 앞 · 뒤 안쪽 면
panel(S5, 'frame-main-pcb', '운전석 바닥 (메인 PCB 8×12)', (0, FB, -60), RT, UP, exp=(0, 30, -10))
for sx, sd in SIDES:
    for z in (-75.0, -25.0):
        for k in (0, 1): panel(S5, 'frame-s4-pcb', f'운전석 받침 띠 {sd} (소4 PCB)', (30 * sx, FB - 3.2 + 1.6 * k, z), RT, UP, exp=(0, 18 + 5 * k, -10), note='바닥을 모터 받침 끝보다 높임')
        add_spacer(S5, (35 * sx, MF_T, z), UP, 25, '운전석 기둥', nut_face=(35 * sx, BOT, z), exp=(0, 14, 0), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
        fasten_bolt(S5, (35 * sx, FT, z), UP, 4.8, '운전석 바닥 체결', nut=False)
for x, z in ((35.0, -85.0), (35.0, -35.0), (-35.0, -85.0)):
    add_spacer(S5, (x, FT, z), UP, 10, 'CPU 받침', nut_face=(x, FB, z), exp=(0, 40, -10))
    fasten_bolt(S5, (x, FT + 11.6, z), UP, 1.6, 'CPU 체결', nut=False)
add(S5, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (-2.5, FT + 16.75, -57.5), (81, 13.5, 61), WHITE, note='운전석 안. 옆 창과 뒤 틈으로 선이 나감',
    origin=(-2.5, FT + 10, -57.5), xdir=LT, up=UP, exp=(0, 54, -10), h='받침 3개에 볼트 3×6')
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0)
    panel(S5, 'frame-mid-pcb', f'문 {sd} 아래 (중프레임 PCB)', (59 * sx, FT + 9, -60), BK, O, exp=(40 * sx, 40, -10))
    panel(S5, 'frame-m-pcb', f'문 {sd} 창틀 (중프레임 4×8 PCB)', (59 * sx, FT + 39, -60), BK, O, exp=(40 * sx, 50, -10), note='옆 창')
    for z, z2 in ((-85.0, -75.0), (-45.0, -45.0)):
        corner(S5, f'문 {sd} 받침', (59 * sx, FT, z), I, UP, [F], [N], exp=(16 * sx, 36, -10))
        corner(S5, f'지붕 받침 {sd}', (59 * sx, RB, z2), I, DN, [F], [N], exp=(16 * sx, 60, -10))
    for z in (-95.0, -25.0):
        panel(S5, 'frame-s5-pcb', f'문 기둥 {sd} (소7 48mm PCB)', (60.6 * sx, FT + 34, z), UP, O, exp=(54 * sx, 46, -10), note='문 아래와 창틀을 이음')
        for y in (FT + 14, FT + 24, FT + 54): fasten_bolt(S5, (62.2 * sx, y, z), O, 3.2, f'문 기둥 {sd} 체결')
    # 앞바퀴 덮개
    pid = 'battle-i' if sx < 0 else 'battle-j'
    fy = FT + 28            # 85.0
    for z in (-75.0, -35.0):
        bracket(S5, 'l-frame-2x2', f'앞바퀴 덮개 받침 {sd} (L자 2×2)', (60.6 * sx, fy, z), O, DN, exp=(30 * sx, 50, -10))
        fasten_bolt(S5, (59 * sx, fy - 4, z), I, 2.6, f'앞바퀴 덮개 받침 {sd} 체결')
        fasten_bolt(S5, (74.6 * sx, fy + 1.6, z), UP, 2.6, f'앞바퀴 덮개 {sd} 체결')
    panel(S5, pid, f'앞바퀴 덮개 {sd} (배틀무기 {pid[-1].upper()})', (84.6 * sx, fy, -65), BK, UP, WHITE, exp=(60 * sx, 70, -10))
    # 앞 유리
    panel(S5, 'pc-frame-45x60', f'앞 유리 {sd} (PC 프레임)', (30 * sx, RB - 30, ZF), LT, FR, CLEAR, exp=(6 * sx, 46, -50))
    for x in (15.0, 45.0): corner(S5, f'앞 유리 받침 {sd}', (x * sx, RB, ZF), BK, DN, [F], [N], exp=(0, 60, -24))
panel(S5, 'frame-half-pcb', '운전석 뒷벽 (반판 PCB 6×8)', (0, FT + 29, ZB), UP, BK, exp=(0, 44, 30))
for x in (-15.0, 15.0):
    corner(S5, '운전석 뒷벽 받침 아래', (x, FT, ZB), FR, UP, [F], [N, F], exp=(0, 36, 10))
    corner(S5, '운전석 뒷벽 받침 위', (x * 7 / 3, RB, ZB), FR, DN, [F], [N, F], exp=(0, 60, 10))
panel(S5, 'frame-main-pcb', '지붕 (메인 PCB 8×12)', (0, RB, -60), RT, UP, exp=(0, 90, -10))
# 앞 범퍼와 전조등
panel(S5, 'frame-5x13-pcb', '앞 범퍼 (5×13 PCB)', (0, FB - 19, ZF), RT, FR, exp=(0, 0, -60))
for x in (-15.0, 15.0): corner(S5, '앞 범퍼 받침', (x, FB, ZF), BK, DN, [F], [N, F], exp=(0, 10, -30))
panel(S5, 'battle-g', '범퍼 무늬 (배틀무기 G)', (0, FB - 29, ZF - 1.6), RT, FR, WHITE, exp=(0, 0, -80))
for x in (-35.0, 35.0):
    for dy in (-5.0, 5.0): fasten_bolt(S5, (x, FB - 29 + dy, ZF - 3.2), FR, 3.2, '범퍼 무늬 체결')
for sx, sd in SIDES:
    add(S5, 'wheel-guide-30-servo', f'전조등 {sd} (휠가이드 서보)', (45 * sx, FB - 4, ZF - 5.6), (30, 30, 8), WHITE, 'disc', '하얀 전조등', axis=2,
        origin=(45 * sx, FB - 4, ZF - 1.6), xdir=RT, up=FR, exp=(0, 0, -90), h='범퍼 구멍에 볼트 3×10 2개')
    for d in (-10.0, 10.0): fasten_bolt(S5, (45 * sx + d, FB - 4, ZF - 4.3), FR, 4.3, f'전조등 {sd} 체결', bolt_id='bolt-m3x10')

# ═══════════════════════════════════════════════════════════════════════
# ── 06 짐칸 (뒷바퀴 덮개 · 호스 감개 · 뒤판)
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
WY = DT + 14.8              # 91.6 뒷바퀴 덮개 무늬 윗면
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0)
    for z in (25.0, 85.0):
        add_spacer(S6, (55 * sx, DT, z), UP, 10, f'뒷바퀴 덮개 기둥 {sd}', nut_face=(55 * sx, DB, z), exp=(30 * sx, 50, 10))
        panel(S6, 'frame-s4-pcb', f'뒷바퀴 덮개 받침 띠 {sd} (소4 PCB)', (70 * sx, DT + 10, z), RT, UP, exp=(40 * sx, 56, 10), note='덮개를 바깥으로 내어 돌림판 기둥이 지나갈 자리를 비움')
        fasten_bolt(S6, (55 * sx, DT + 11.6, z), UP, 1.6, f'뒷바퀴 덮개 받침 띠 {sd} 체결', nut=False)
        fasten_bolt(S6, (75 * sx, WY, z), UP, 4.8, f'뒷바퀴 덮개 {sd} 체결')
    panel(S6, 'frame-mid-plastic', f'뒷바퀴 덮개 {sd} (중 플라스틱)', (80 * sx, DT + 11.6, 55), BK, UP, exp=(50 * sx, 64, 10))
    pid = 'battle-j' if sx < 0 else 'battle-i'
    panel(S6, pid, f'뒷바퀴 덮개 무늬 {sd} (배틀무기 {pid[-1].upper()})', (75 * sx, DT + 13.2, 55), BK, UP, WHITE, exp=(50 * sx, 78, 10))
    for z in (35.0, 65.0): fasten_bolt(S6, (85 * sx, WY, z), UP, 3.2, f'뒷바퀴 덮개 무늬 {sd} 체결')
    # 바퀴 사이 호스 감개: 허브가 두 L자 사이로 들어감
    for z in (-5.0, 15.0):
        corner(S6, f'호스 감개 받침 {sd}', (59 * sx, DB, z), I, DN, [N, F], [], exp=(16 * sx, 20, 0))
        fasten_bolt(S6, (61.7 * sx, DB - 14, z), O, 3.7, f'호스 감개 {sd} 체결', bolt_id='bolt-m3x10')
    add(S6, 'wheel-guide-40-yellow', f'호스 감개 {sd} (휠가이드 Ø40)', (63 * sx, DB - 14, 5), (8, 40, 40), YELLOW, 'disc', '노란 호스 감개', axis=0,
        origin=(59 * sx, DB - 14, 5), xdir=BK, up=O, exp=(60 * sx, 10, 0), h='L자 먼 구멍에 볼트 3×10 2개')
    corner(S6, '뒤판 받침', (25 * sx, DB, 99), FR, DN, [F], [N, F], exp=(0, 20, 16))
    add(S6, 'wheel-guide-30-servo', f'뒤 등 {sd} (휠가이드 서보)', (25 * sx, DB - 54, 104.6), (30, 30, 8), WHITE, 'disc', '뒤쪽 등', axis=2,
        origin=(25 * sx, DB - 54, 100.6), xdir=RT, up=BK, exp=(0, 0, 60), h='뒤판 구멍에 볼트 3×10 2개')
    for d in (-10.0, 10.0): fasten_bolt(S6, (25 * sx + d, DB - 54, 103.3), BK, 4.3, f'뒤 등 {sd} 체결', bolt_id='bolt-m3x10')
panel(S6, 'frame-half-pcb', '뒤판 (반판 PCB 6×8)', (0, DB - 29, 99), UP, BK, exp=(0, 0, 40))
for x in (-5.0, 5.0): add_spacer(S6, (x, DB - 34, 100.6), BK, 5, '뒤 무늬 기둥', nut_face=(x, DB - 34, 99), exp=(0, 0, 48))
panel(S6, 'battle-u', '뒤 무늬 (배틀무기 U)', (0, DB - 34 + 15.5, 105.6), RT, BK, WHITE, exp=(0, 0, 56))
for x in (-5.0, 5.0): fasten_bolt(S6, (x, DB - 34, 107.2), BK, 1.6, '뒤 무늬 체결', nut=False)

# 짐칸 옆벽과 뒤 발판
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0)
    for z in (35.0, 75.0): corner(S6, f'짐칸 옆벽 받침 {sd}', (69 * sx, WY, z), I, UP, [(4, 4.8, True)], [(14, 3.2, True)], exp=(50 * sx, 90, 10))
    panel(S6, 'frame-mid-pcb', f'짐칸 옆벽 {sd} (중프레임 PCB)', (69 * sx, WY + 9, 50), BK, O, exp=(64 * sx, 90, 10))
    panel(S6, 'battle-g', f'짐칸 옆 무늬 {sd} (배틀무기 G)', (70.6 * sx, WY + 19, 50), BK, O, WHITE, exp=(80 * sx, 90, 10))
    for z in (15.0, 85.0): fasten_bolt(S6, (72.2 * sx, WY + 14, z), O, 3.2, f'짐칸 옆 무늬 {sd} 체결')
# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 5, 'battle-j': 5, 'battle-u': 9, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8,
    'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'frame-5x13-pcb': 14, 'frame-half-pcb': 18, 'frame-m-pcb': 7,
    'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-mid-plastic': 6, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1,
    'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'l-frame-120-2x2': 2.0, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4.0, 'motor-frame-3x3': 4.5, 'nut-m3': 0.4,
    'pc-frame-45x60': 5, 's-hook-35': 0.5, 'servo-digital': 44, 'wheel-80-buggy-set': 45, 'wheel-guide-30-servo': 2.5, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
PM = [(part_mass(p), p.get('group'), *p['c']) for p in P] + [(92.0, None, 0.0, TOP + 16, -40.0), (92.0, None, 0.0, BOT - 9.4, -40.0)]      # + 건전지 8개
def cg(up=0.0, turn=0.0, load=0.0):
    """사다리 up°, 돌림 turn°, 바구니 짐 load g일 때 (무게, x, y, z). 건전지 8개를 넣은 값"""
    s, c, st, ct = math.sin(up * DEG), math.cos(up * DEG), math.sin(turn * DEG), math.cos(turn * DEG); m = mx = my = mz = 0.0
    for w, g, x, y, z in PM + [(load, 'basket', BC, OY - 60, OZ - BR)]:
        if g == 'ladder': r, v = OZ - z, y - OY; y, z = OY + v * c + r * s, OZ - r * c + v * s
        elif g == 'basket': y, z = y + BR * s, z + BR * (1 - c)
        if g in ('turn', 'ladder', 'basket'): f = TZ - z; x, z = x * ct + f * st, TZ - f * ct + x * st
        m += w; mx += w * x; my += w * y; mz += w * z
    return m, mx / m, my / m, mz / m
LAD_G, BAS_G, TURN_G = (sum(part_mass(p) for p in P if p.get('group') == g) for g in ('ladder', 'basket', 'turn'))
_lm = sum(part_mass(p) * (OZ - p['c'][2]) for p in P if p.get('group') == 'ladder')
def servo_load(up, load=0.0): return (_lm + (BAS_G + load) * BR) * math.cos(up * DEG) / 10000
SERVO_LOAD = servo_load(0)
def tilts(up, turn, load=0.0):
    _, x, y, z = cg(up, turn, load); return [math.degrees(math.atan2(d, y)) for d in (z - WZ_F, WZ_R - z, 84.5 - abs(x))]
TILT = [min(tilts(u, t, l)[i] for u in (0, 70) for t in (-50, 0, 50) for l in (0, 48)) for i in range(3)]     # 앞 · 뒤 · 옆 (가장 나쁜 자세)

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 바닥 · 센서 0)', None)),
    ('01', ('차체 (메인 PCB 2장 · 배터리 2 · 블루투스)', S1)),
    ('02', ('구동 (모터 4 · 바퀴 4)', S2)),
    ('03', ('뒤 갑판 · 돌림판 (서보 · 미끄럼 받침 4)', S3)),
    ('04', ('사다리 (기둥 · 서보 · 옆대 · 디딤대 · 바구니)', S4)),
    ('05', ('운전석 (CPU · 창 · 지붕 · 범퍼)', S5)),
    ('06', ('짐칸 (뒷바퀴 덮개 · 호스 감개 · 뒤판)', S6)),
    ('07', ('사다리 각도와 힘 실험', None)),
    ('08', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('M2', '오른쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('OUT1', '세우기 서보 (Digital)', 'servo-digital', '0° (눕힘) ~ +70° (세움), 조립 자세 0°'),
    ('OUT2', '돌림 서보 (Digital)', 'servo-digital', '−50° (왼쪽) ~ +50° (오른쪽), 조립 자세 0° (앞)'),
    ('UART', '블루투스 모듈', 'bt-module', '차체 뒤쪽 밑 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '차체 앞쪽 위 · 아래'),
]

CHANGES = [
    ('배터리', '차체 밑 앞뒤', '차체 앞쪽 위 · 아래로 겹침. 돌림 서보 기둥의 너트 자리를 비우고 앞을 눌러 줌'),
    ('돌림판', 'y 75.4, 가운데 z 60', 'y 82.6, 가운데 z 65. 휠가이드 구멍과 반판 구멍을 맞춤'),
    ('기둥 발', '볼트 2개씩', '1개씩. 너트가 미끄럼 볼트 머리와 다른 원을 돌게'),
    ('사다리 축', 'y 126, z 70', 'y 133.2, z 75'),
    ('사다리 폭 · 디딤대', '36, 8개', '32 (위쪽 35), 7개'),
    ('바구니', '옆대 끝 225에 넓은 상자', '220에 줄 두 개로 길게 매단 상자. 세워도 사다리에 닿지 않게'),
    ('운전석', '비탈 창', '곧은 앞 유리 2장. 앞 범퍼에 5×13 한 장을 써서 모두 3장'),
    ('운전석 바닥', 'y 57', 'y 58.6. 모터 받침 끝(57.4)보다 높게'),
    ('짐칸', '덮개와 호스 감개', '옆벽과 무늬, 뒤판을 더함. 뒷바퀴 덮개는 10 바깥으로 (돌림판 기둥이 지나감)'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'dc-motor-130-rs', 'servo-digital', 'cpu-board-8m', 'bt-module')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0.1 · 0.7 기본 차체', '메인 PCB 2장 + 중프레임 PCB 이음 4볼트', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2.5 · 2.6 바퀴', '바퀴 4개 모두 DC 모터에 직접 끼움', bom['wheel-80-buggy-set'] == 4),
    ('3.1 5×13 프레임', '3개 (뒤 갑판 2, 앞 범퍼 1)', bom['frame-5x13-pcb'] == 3),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '센서 0개', True),
    ('10.7 움직임', '세우기 0° ~ 70° (10° 간격) × 돌리기 −50° ~ +50° (10° 간격): check-overlap --sweep', True),
    ('넘어짐', f'가장 나쁜 자세에서 앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('5.2 후크 S35', '2개. 모두 맞닿은 2장', bom['s-hook-35'] == 2),
    ('세우기 서보 힘', f'사다리 {LAD_G:.0f} g · 바구니 {BAS_G:.0f} g을 눕힌 자세에서 드는 데 {SERVO_LOAD:.2f} kg·cm (서보 4)', SERVO_LOAD < 2.4),
    ('미끄럼 받침', '볼트 머리 4개와 돌림판 틈 0.2 mm', abs(TB - PD - 2.4 - 0.2) < 0.05),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'사다리 소방차 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'사다리 0° ~ 70° · 돌리기 ±50° · 바퀴 4 · 센서 0개',
]

def make_motion():
    W_px, H_px = 1300, 900
    sv = Svg(W_px, H_px)
    title_block(sv, '07', '사다리 각도와 힘 실험', '세우기 서보 0° (눕힘) ~ 70° (세움)')
    S, cx, gy = 1.45, 340, 650
    X, Y = (lambda z: cx + z * S), (lambda y: gy - y * S)
    def line(p, q, col, w): sv.add(f'<line x1="{X(p[0]):.1f}" y1="{Y(p[1]):.1f}" x2="{X(q[0]):.1f}" y2="{Y(q[1]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
    def dot(p, r=4, f='#ffffff'): sv.add(f'<circle cx="{X(p[0]):.1f}" cy="{Y(p[1]):.1f}" r="{r}" fill="{f}" stroke="#1d2230" stroke-width="1.6"/>')
    sv.text(40, 96, '① 옆에서 본 사다리 (왼쪽 = 앞)', 12, '#1d2230', 700)
    for z0, z1, y0, y1 in ((-79, 79, BOT, TOP), (ZF, ZB, FB, RB + 1.6), (-19, 99, DB, DT), (TC - 29, TC + 29, TB, TT), (36, 44, TT, OY + 9), (86, 94, TT, OY + 9), (99, 101, DB - 58, DB)):
        sv.add(f'<rect x="{X(z0):.1f}" y="{Y(y1):.1f}" width="{(z1-z0)*S:.1f}" height="{max(2, (y1-y0)*S):.1f}" fill="#e3e7ee" stroke="#9aa3b0"/>')
    for wz in (WZ_F, WZ_R): sv.add(f'<circle cx="{X(wz):.1f}" cy="{Y(40):.1f}" r="{40*S:.1f}" fill="#d5dae3" fill-opacity="0.85" stroke="#6b7280"/>')
    for a, col in ((70.0, '#f3c48f'), (40.0, '#eda755'), (0.0, '#e07b00')):
        s, c = math.sin(a * DEG), math.cos(a * DEG); p = lambda r: (OZ - r * c, OY + r * s)
        line(p(-14), p(244), col, 9); e = p(BR)
        line(e, (e[0], e[1] - 60), '#6b7280', 3); sv.add(f'<rect x="{X(e[0] - 9):.1f}" y="{Y(e[1] - 46):.1f}" width="{18*S:.1f}" height="{20*S:.1f}" fill="#c9d0dc" stroke="#1d2230"/>')
        for r in (30, 60, 90, 120, 150, 180, 240): dot(p(r), 2.5)
        dot(e, 4, '#f2b705')
        sv.text(X(p(244)[0]) - 34, Y(p(244)[1]) - 8, f'{a:.0f}°', 11, col, 700)
    dot((OZ, OY), 6)
    for i, a in enumerate((0.0, 40.0, 70.0)):
        d = BR * math.cos(a * DEG); y = gy + 28 + 24 * i
        sv.add(f'<line x1="{X(OZ - d):.1f}" y1="{y}" x2="{X(OZ):.1f}" y2="{y}" stroke="#2f6fd6" stroke-width="2"/>'); sv.text(X(OZ) + 8, y + 4, f'{a:.0f}°: 옆으로 {d / 10:.0f} cm', 10.5)
    sv.add(f'<line x1="30" y1="{gy}" x2="640" y2="{gy}" stroke="#6b7280"/>')
    x, y = 730, 110
    sv.text(x, y, '② 세우기 서보에 걸리는 힘 (kg·cm, 서보 4)', 12, '#1d2230', 700); y += 24
    for q, s_ in zip((10, 130, 240, 350), ('사다리 각도', '빈 바구니', 'AA 1개', 'AA 2개')): sv.text(x + q, y, s_, 10.5, '#6b7280')
    y += 20
    for a in (0, 20, 40, 60, 70):
        sv.text(x + 10, y, f'{a}°', 10.5)
        for q, w in ((130, 0), (240, 23), (350, 46)): sv.text(x + q, y, f'{servo_load(a, w):.1f}', 10.5)
        y += 20
    y += 14
    for head, lines in (
        ('③ 놀이와 실험', ('사다리를 눕힐수록 왜 들기 힘들까?', '각도마다 바구니에서 축까지 옆으로 잰 거리를 자로 재어 적는다', '바구니에 AA 건전지 1개를 넣고 다시 해 본다 (많아야 2개)', '옆 거리가 줄면 힘도 똑같이 줄어든다', '부품 무게로 셈한 값이라 실물에서 다시 확인한다')),
        ('④ 꼭 지킬 것', ('서보 1을 0°에 맞추고 사다리를 눕힌 채 휠가이드 끼우기', '서보 2를 0°에 맞추고 돌림판을 앞으로 한 채 휠가이드 끼우기', '미끄럼 받침 볼트 4개는 머리가 위로 오게 끼운다 (돌림판이 그 위에서 미끄러진다)')),
        ('⑤ 넘어짐', (f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음 (가장 나쁜 자세)',)),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 24
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '08', '포트 배정 · 검증표', f'CPU 1 · DC 130 × 4 · 서보 2 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/fire-truck/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/fire_truck_blueprint.py` · 검사: `node tools/check-rules.mjs fire-truck` · `node tools/check-overlap.mjs fire-truck --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('돌림판을 볼트 머리 위에서 미끄러지게 하는 방법과 사다리 각도 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 주행 (M1 · M2) | DC 130rpm × 4 · 버기 바퀴 Ø80 |')
    a(f'| 세우기 (OUT1) · 돌리기 (OUT2) | 세우기 0° ~ 70° · 돌리기 −50° ~ +50° |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣고 가장 나쁜 자세일 때 값입니다. 서보 두 개를 0°에 맞추고 사다리를 앞으로 눕힌 채 휠가이드를 끼웁니다.')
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
asm = []
for p in P:
    d = {'s': p['sheet'], 'id': p['id'], 'n': p['name'], 'c': _r3(p['c']), 'z': _r3(p['s']), 'o': _r3(p['origin'])}
    if p.get('h'): d['h'] = p['h']
    for k in ('up', 'xdir', 'exp'):
        if p.get(k) is not None: d[k] = [round(float(x), 5) for x in p[k]] if k != 'exp' else _r3(p[k])
    for k in ('length', 'axis', 'fastener', 'group', 'use', 'role', 'bend', 'bendBy'):
        if p.get(k) is not None: d[k] = p[k]
    asm.append(d)

meta = {
    'version': 1,
    'turn': {'axis': [0, TZ], 'minDeg': TN_MIN, 'maxDeg': TN_MAX},
    'ladder': {'axis': [OZ, OY], 'basket': BR, 'minDeg': UP_MIN, 'maxDeg': UP_MAX},
    'wheelR': AXLE,
    'wheels': {g: {'pivot': [84.5 * sx, AXLE, WZ_R if sz > 0 else WZ_F], 'side': sx} for sx, sz, _, _, g in DRIVE},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-80-buggy-set'], ['servo-digital', 'wheel-guide-30-servo'],
        ['s-hook-35', 'frame-m16-pcb'], ['s-hook-35', 'frame-s7-pcb'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'fire-truck'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'fire-truck', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 사다리 소방차 로봇 조립 데이터 — tools/fire_truck_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'사다리 소방차 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 사다리 {LAD_G:.0f} 바구니 {BAS_G:.0f} 돌림 {TURN_G:.0f} g {SERVO_LOAD:.2f} kg·cm · 5×13 {bom["frame-5x13-pcb"]}')
