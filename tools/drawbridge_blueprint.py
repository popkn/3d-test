# 도개교 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/drawbridge/1단계_구조설계.md
#   배우는 것 = 링크와 자동 제어 (초등 6학년). 서보 1개의 팔 위 끝과 아래 끝이 두 상판을 함께 올린다. 적외선 센서 1개
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/drawbridge_blueprint.py → drawbridge/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/drawbridge/assembly.js
#        검사: node tools/check-rules.mjs drawbridge · node tools/check-overlap.mjs drawbridge --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'drawbridge')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-g': '배틀무기 G [흰색]',
    'battle-u': '배틀무기 U [흰색]',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-main-plastic': '프레임 Main 플라스틱 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-option-plastic': '프레임 옵션 [플라스틱] 2×4',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
    's-hook-35': '후크 S35 [노랑]',
    's-nut-blue': 'S 너트 [파랑]',
    'sensor-ir-tr': '적외선 센서 보드 [TR]',
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '도개교 로봇'
MIRROR_SHEETS = set()
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blueprint_lib.py')
P = []
exec(open(LIB, encoding='utf-8').read())
HUES.update({'01': '#2f6fe0', '02': '#3a7bd5', '03': '#0aa5a5', '04': '#e8432a', '05': '#f08a24', '06': '#9b51e0', '07': '#c79a00', '08': '#6b7280', '09': '#2fae67'})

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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'frame-s5-pcb': (48, 8), 'battle-g': (98, 20), 'frame-s3-pcb': (28, 8), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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
# ── 기준 치수 (세계 좌표: X = 찻길 방향, Y 위, 배는 −Z에서 +Z로 지나감)
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
ENDS = ((-1.0, '앞'), (1.0, '뒤'))
LEG = 25.0                  # 바닥 판 아랫면
FL = LEG + 1.6              # 26.6 바닥 윗면
YS = FL + 39                # 65.6 서보 축 (L자 2×6의 34 · 44 구멍 가운데)
PX, PY = 65.0, FL + 94      # 상판 회전축 (±65, 120.6)
LK = PY + 14                # 134.6 상판 · 찻길 바닥 아랫면
AR = 30.0                   # 서보 팔 구멍까지
LVX, LVY = 30.0, 30.0       # 레버 구멍: 회전축에서 바깥으로 · 아래로
RODS = {'L': 70.0, 'R': 80.0}
SV_MIN, SV_MAX, REST = -60.0, 30.0, -60.0
ZH = -12.4                  # 휠가이드 면 = 서보 팔 뒷면
ZA = ZH - 1.6               # -14.0 팔 앞면. 레버도 같은 층 (ZA ~ ZH)
ZL = -19.0                  # 상판 L자의 바깥 면 (회전축 서포트가 닿는 면)
ZW = 29.0                   # 땅 옆벽의 안쪽 면 |z|
RIB = FL + 75               # 101.6 물길 받침 띠 아랫면 (서포트 40 + 35)
RV = RIB + 1.6              # 103.2 물길 판 아랫면
RT_ = RV + 1.6              # 104.8 물길 윗면
SENS = (-65.0, -105.0, -155.0)      # 센서를 달 수 있는 세 자리 (z)
def arm_pin(k, a):
    """서보 a°(위 끝이 오른쪽으로 기운 각)일 때 막대가 걸리는 팔 구멍 (x, y). L = 위 끝, R = 아래 끝"""
    s = 1.0 if k == 'L' else -1.0
    return s * AR * math.sin(a * DEG), YS + s * AR * math.cos(a * DEG)
def leaf(k, a):
    """상판이 들린 각 (°)"""
    sx = -1.0 if k == 'L' else 1.0
    p = arm_pin(k, a); dx, dy = sx * p[0] - PX, p[1] - PY; d = math.hypot(dx, dy); r = math.hypot(LVX, LVY)      # 오른쪽 상판 모양으로 뒤집음
    A = math.atan2(dy, dx) + math.acos((r * r + d * d - RODS[k] ** 2) / (2 * r * d))
    return (math.atan2(-LVY, LVX) - A) / DEG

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

def bend(sheet, name, fold, base_dir, up, base, wall, exp=None, group=None):
    """120° L자 + 볼트 (탭 구멍이라 너트 없음). base · wall = [(모서리에서 구멍까지, 볼트 머리가 앉는 쪽 판 두께)]. 돌려주는 값 = 꺾인 다리 방향, 바깥 면 방향"""
    bd, u = _vnorm(base_dir), _vnorm(up)
    w = tuple(-0.5 * bd[i] + S60 * u[i] for i in range(3)); n = tuple(-S60 * bd[i] - 0.5 * u[i] for i in range(3))
    bracket(sheet, 'l-frame-120-2x2', f'{name} (120도 L자)', fold, bd, u, exp=exp, group=group)
    for s, t in base: fasten_bolt(sheet, tuple(fold[i] + bd[i] * s - u[i] * t for i in range(3)), tuple(-v for v in u), t + 1.0, f'{name} 체결', nut=False, group=group)
    for s, t in wall: fasten_bolt(sheet, tuple(fold[i] + w[i] * s + n[i] * t for i in range(3)), n, t + 1.0, f'{name} 체결', nut=False, group=group)
    return w, n
def pl(o, *vs): return tuple(o[i] + sum(v[i] * k for v, k in vs) for i in range(3))
M10 = 'bolt-m3x10'
def s_nut(sheet, pt, out, name, group=None):
    """S 너트: 열린 쪽이 pt에 닿고 둥근 머리가 out 쪽. 수나사가 헐겁게 돌 만큼만 조인다"""
    d = add(sheet, 's-nut-blue', f'{name} (S 너트)', tuple(pt[i] + out[i] * 3 for i in range(3)), (6.4, 6.4, 6), BLUE, 'capnut', '둥근 머리가 바깥', axis=_axis_of(out),
            origin=tuple(pt[i] + out[i] * 6 for i in range(3)), up=tuple(-v for v in out), exp=tuple(v * 1.0 for v in out), fastener=True, h='수나사에 끝까지 돌려 끼우되 상판은 돌아가게 둠')
    if group is not None: d['group'] = group

# ═══════════════════════════════════════════════════════════════════════
# ── 01 받침 (메인 PCB 2장 + 옆 반판 4 + 앞 판 · 배터리 · CPU)
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
for sz, tag in ENDS:
    panel(S1, 'frame-main-pcb', f'바닥 {tag} (메인 PCB 8×12)', (0, LEG, 40 * sz), RT, UP, exp=(0, 0, 20 * sz))
    for sx, sd in SIDES:
        panel(S1, 'frame-half-pcb', f'바닥 {sd} {tag} 옆판 (반판 PCB 6×8)', (90 * sx, LEG, 40 * sz), RT, UP, exp=(26 * sx, 0, 20 * sz), note='탑과 땅이 서는 자리')
        panel(S1, 'frame-m6-pcb', f'바닥 {sd} {tag} 이음 판 (중6 PCB)', (60 * sx, LEG, 40 * sz), RT, DN, exp=(16 * sx, -20, 10 * sz), note='메인과 옆판을 밑에서 이음')
        for x in (45.0, 55.0, 65.0, 75.0): fasten_bolt(S1, (x * sx, FL, (35 if x in (45.0, 75.0) else 45) * sz), UP, 3.2, f'바닥 {sd} 이음 체결')
panel(S1, 'frame-mid-pcb', '바닥 이음 판 (중프레임 PCB)', (0, FL, 0), RT, UP, exp=(0, 20, 0), note='이음매 위에서 메인 두 장을 이음')
for x in (-35.0, 35.0):
    for z in (-5.0, 5.0): fasten_bolt(S1, (x, FL + 1.6, z), UP, 3.2, '바닥 이음 판 체결')
panel(S1, 'frame-main-plastic', '앞 바닥 (메인 플라스틱 8×12)', (0, LEG, -140), RT, UP, exp=(0, 0, -50), note='배가 들어오는 물길을 받침')
for sx, sd in SIDES:
    panel(S1, 'frame-m16-pcb', f'앞 바닥 보 {sd} (중16 PCB)', (20 * sx, FL, -100), BK, UP, exp=(0, 22, -30), note='앞 바닥을 차체에 이음')
    for x, z in ((15, -165), (25, -125), (15, -105), (25, -75), (15, -55), (25, -35)): fasten_bolt(S1, (x * sx, FL + 1.6, z), UP, 3.2, f'앞 바닥 보 {sd} 체결')
    add(S1, 'battery-case-4aa', f'배터리 {sd} (배터리케이스 AA 4개)', (30 * sx, LEG - 14.4, -30), (58, 18.8, 79.6), BLACK, note='바닥 밑에 거꾸로. 서포트 5로 띄워 너트 자리를 남김',
        origin=(30 * sx, LEG - 5, -30), xdir=BK, up=DN, exp=(0, -40, 0), h='귀 구멍 4곳을 서포트 5에 볼트 3×6')
    for x in (15.0, 45.0):
        for z in (-65.0, 5.0):
            add_spacer(S1, (x * sx, LEG, z), DN, 5, '배터리 기둥', nut_face=(x * sx, FL + (1.6 if x == 15 else 0), z), exp=(0, -14, 0))
            fasten_bolt(S1, (x * sx, LEG - 7.5, z), DN, 2.5, f'배터리 {sd} 귀 체결', nut=False)
    for x, z in ((115, -75), (115, 75), (65, 75), (65, -75), (55, -175), (55, -105)): add_spacer(S1, (x * sx, LEG, z), DN, 25, '발', nut_face=(x * sx, FL, z), exp=(0, -30, 0))
for x, z in ((-35.0, 25.0), (-35.0, 75.0), (35.0, 75.0)):
    add_spacer(S1, (x, LEG, z), DN, 10, 'CPU 받침', nut_face=(x, FL, z), exp=(0, -14, 0))
    fasten_bolt(S1, (x, LEG - 11.6, z), DN, 1.6, 'CPU 체결', nut=False)
add(S1, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (2.5, LEG - 16.75, 47.5), (81, 13.5, 61), WHITE, note='바닥 밑 뒤쪽',
    origin=(2.5, LEG - 10, 47.5), xdir=RT, up=DN, exp=(0, -44, 0), h='받침 3개에 볼트 3×6')
add(S1, 'bt-module', '블루투스 (블루투스 모듈)', (0, FL + 4.75, 56), (48, 9.5, 28), BLUE, note='물길 밑 뒤쪽',
    origin=(0, FL, 56), xdir=RT, up=UP, exp=(0, 26, 20), use='조종: 스마트폰 블루투스로 다리를 올리고 내리기', h='구멍 2곳에 볼트 3×6 + 너트')
for x in (-15.0, 15.0): fasten_bolt(S1, (x, FL + 1.6, 45.0), UP, 3.2, '블루투스 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 02 서보와 팔 (팔 위 끝 = 왼쪽 상판, 아래 끝 = 오른쪽 상판)
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
for x in (-15.0, 35.0):
    bracket(S2, 'l-frame-2x6', '서보 기둥 (L자 2×6)', (x, FL, 11), BK, UP, exp=(0, 14, 10))
    for z in (15.0, 25.0): fasten_bolt(S2, (x, LEG, z), DN, 2.6, '서보 기둥 체결')
    for y in (-5.0, 5.0): fasten_bolt(S2, (x, YS + y, 8.6), FR, 3.4, '서보 귀 체결')
add(S2, 'servo-digital', '다리 서보 OUT1 (서보모터)', (10, YS, 16), (40, 20, 33), BLACK, 'servo', '축이 앞을 봄',
    origin=(10, YS, ZH + 45), shaft=(0, YS, ZH + 4.8), up=FR, xdir=RT, exp=(0, 30, 0), h='귀 구멍 4곳을 서보 기둥에 볼트 3×6 + 너트')
SA = REST * DEG; AD = (math.sin(SA), math.cos(SA), 0.0)        # 팔 방향 (위 끝 쪽)
add(S2, 'wheel-guide-30-servo', '서보 허브 (휠가이드 서보)', (0, YS, ZH + 4), (30, 30, 8), WHITE, 'disc', '서보 출력축에 끼움', axis=2, origin=(0, YS, ZH), xdir=AD, up=BK, exp=(0, 0, -20), group='rotor', h='서보 출력축에 끼움')
panel(S2, 'frame-s7-pcb', '서보 팔 (소7 68mm PCB)', (0, YS, ZH), AD, FR, exp=(0, 0, -34), group='rotor', note='위 끝은 왼쪽, 아래 끝은 오른쪽 상판을 당김')
for s in (-10.0, 10.0): fasten_bolt(S2, pl((0, YS, ZA), (AD, s)), FR, 4.0, '서보 허브 체결', bolt_id=M10, group='rotor')
fasten_tapping(S2, (0, YS, ZA), FR, '서보 축 고정', group='rotor')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 두 상판 (상판 · 난간 · 레버 · 당기는 막대)
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
for sx, sd in SIDES:
    k = 'L' if sx < 0 else 'R'; g, gr = f'leaf{k}', f'rod{k}'; O, I = (sx, 0, 0), (-sx, 0, 0)
    X = lambda x, y, z: (sx * x, y, z)
    panel(S3, 'frame-half-pcb', f'상판 {sd} (반판 PCB 6×8)', X(40, LK, 0), BK, UP, exp=(0, 60, 0), group=g, note='회전축에서 앞으로 64. 끝끼리 2 mm 떨어짐')
    for sz, tag in ENDS:
        N_, B_ = (0, 0, sz), (0, 0, -sz)            # 바깥 · 안쪽
        corner(S3, f'상판 {sd} {tag} 회전축', X(PX, LK, -ZL * sz), B_, DN, [N, F], [], exp=(0, 44, 6 * sz), group=g)
        add_spacer(S3, X(PX, PY, -ZL * sz), N_, 10, f'상판 {sd} {tag} 회전축', exp=(0, 30, 20 * sz), note='수나사가 회전축. 상판이 여기서 돈다')
        fasten_bolt(S3, X(PX, PY, (ZW + 1.6) * sz), N_, 1.6, f'상판 {sd} {tag} 회전축 체결', nut=False)
        s_nut(S3, X(PX, PY, (-ZL - (2.6 if sz < 0 else 1.0)) * sz), B_, f'상판 {sd} {tag} 회전축 막음', group=g)
        # 난간
        panel(S3, 'frame-m6-pcb', f'상판 {sd} {tag} 난간 (중6 PCB)', X(30, LK + 1.6 + 9, 29 * sz), RT, N_, exp=(0, 72, 16 * sz), group=g)
        for x in (15.0, 45.0): corner(S3, f'상판 {sd} {tag} 난간', X(x, LK + 1.6, 29 * sz), B_, UP, [F], [N, F], exp=(0, 66, 8 * sz), group=g)
    # 레버: 가로 중6 + 세로 옵션. 오른쪽은 띠 하나를 더 끼워 막대 층에 맞춤
    zv = ZA if k == 'L' else ZH
    if k == 'R': panel(S3, 'frame-s3-pcb', f'레버 {sd} 맞춤 띠 (소3 PCB)', X(PX + 30, PY, ZA), RT, BK, exp=(0, 35, -30), group=g)
    corner(S3, f'레버 {sd} 받침', X(PX - 10, LK, ZL), BK, DN, [F], [], exp=(0, 44, -6), group=g)
    panel(S3, 'frame-m6-pcb', f'레버 {sd} 가로 (중6 PCB)', X(PX + 15, PY, ZL + 1.0), RT, BK, exp=(0, 40, -30), group=g, note='상판 L자에 붙어 상판과 함께 돎')
    fasten_bolt(S3, X(PX - 10, PY, ZL), FR, 2.6, f'레버 {sd} 받침 체결', group=g)
    panel(S3, 'frame-option-pcb', f'레버 {sd} 세로 (옵션 PCB)', X(PX + 25, PY - 15, zv), UP, BK, exp=(0, 30, -30), group=g, note='막대가 걸리는 구멍: 회전축에서 바깥으로 30, 아래로 30')
    for x in (20.0, 30.0):
        fasten_bolt(S3, X(PX + x, PY, ZL + 1.0), FR, 5.6 + zv - ZA, f'레버 {sd} 체결', bolt_id=M10, group=g)
        fasten_nut(S3, X(PX + x, PY, ZA), BK, f'레버 {sd} 띄움', group=g)
    # 당기는 막대
    q = X(PX + LVX, PY - LVY, 0); p = (*arm_pin(k, REST), 0); d = tuple((p[i] - q[i]) / math.dist(p, q) for i in range(3))
    # 왼쪽 막대는 팔 뒤, 오른쪽 막대는 팔 앞에서 시작해 팔과 같은 층의 소7 48mm로 이어짐
    if k == 'L':
        panel(S3, 'frame-s8-pcb', f'막대 {sd} (소7 78mm PCB)', pl(q, (d, 35), (BK, ZH)), d, BK, exp=(0, 10, 40), group=gr, note=f'걸리는 두 구멍 사이 {RODS[k]:.0f}')
        pins = ((q, BK, ZH + 1.6, g, '레버'), (p, BK, ZH + 1.6, 'rotor', '팔'))
    else:
        panel(S3, 'frame-s7-pcb', f'막대 {sd} 앞 (소7 68mm PCB)', pl(q, (d, 50), (BK, ZA)), d, FR, exp=(0, 10, -40), group=gr, note=f'소7 48mm와 겹쳐 걸리는 두 구멍 사이 {RODS[k]:.0f}')
        panel(S3, 'frame-s5-pcb', f'막대 {sd} 뒤 (소7 48mm PCB)', pl(q, (d, 20), (BK, ZH)), d, FR, exp=(0, 10, -30), group=gr)
        for s in (20, 40): fasten_bolt(S3, pl(q, (d, s), (BK, ZA - 1.6)), FR, 3.2, f'막대 {sd} 체결', group=gr)
        pins = ((q, FR, ZA, g, '레버'), (p, FR, ZA - 1.6, 'rotor', '팔'))
    for c, f, z, gg, tag in pins: hook(S3, f'막대 {sd} {tag} 고리 (후크 S35)', pl(c, (BK, z)), f, gg)

# ═══════════════════════════════════════════════════════════════════════
# ── 04 물길 (받침 띠 · 물길 판 · 턱 · 적외선 센서)
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
for z in (-165.0, -115.0, -65.0, -55.0, 25.0, 55.0):
    panel(S4, 'frame-s12-pcb', '물길 받침 띠 (소12 PCB)', (0, RIB, z), RT, UP, exp=(0, 60, 0), note='물길 판들을 가로로 묶음')
    for x in (-25.0, 25.0) if z in (-165, -55) else (-55.0, 55.0, -25.0, 25.0): fasten_bolt(S4, (x, RT_, z), UP, 3.2, '물길 판 체결')
for x in (-35.0, 35.0):
    for z in (-165.0, -115.0, -65.0, 55.0):
        add_spacer(S4, (x, FL + 40, z), DN, 40, '물길 기둥 아래', exp=(0, 20, 0), note='밑에서 볼트, 위 수나사가 다음 기둥에 조여짐')
        fasten_bolt(S4, (x, LEG, z), DN, 1.6, '물길 기둥 체결', nut=False)
        add_spacer(S4, (x, RIB, z), DN, 35, '물길 기둥 위', nut_face=(x, RT_, z), exp=(0, 40, 0))
for z, tag in ((-120.0, '앞'), (0.0, '뒤')): panel(S4, 'frame-main-plastic', f'물길 {tag} (메인 플라스틱 8×12)', (0, RV, z), BK, UP, exp=(0, 90, 0), note='배가 지나는 물길. 물은 쓰지 않음')
for sx, sd in SIDES:
    I, O = (-sx, 0, 0), (sx, 0, 0)
    panel(S4, 'frame-m16-pcb', f'물길 {sd} 가장자리 앞 (중16 PCB)', (50 * sx, RV, -100), BK, UP, exp=(10 * sx, 90, 0))
    panel(S4, 'frame-mid-pcb', f'물길 {sd} 가장자리 뒤 (중프레임 PCB)', (50 * sx, RV, 20), BK, UP, exp=(10 * sx, 90, 0))
    panel(S4, 'frame-mid-pcb', f'물길 {sd} 턱 앞 (중프레임 PCB)', (59 * sx, RT_ + 9, -140), BK, O, exp=(24 * sx, 100, 0), note='센서를 다는 벽')
    panel(S4, 'frame-m6-pcb', f'물길 {sd} 턱 뒤 (중6 PCB)', (59 * sx, RT_ + 9, -70), BK, O, exp=(24 * sx, 100, 0))
    for z in (-165.0, -145.0, -95.0, -55.0):
        rib = z in (-165, -55)
        corner(S4, f'물길 {sd} 턱', (59 * sx, RT_, z), I, UP, [(4.0, 3.2, True), (14.0, 3.2, True)] if rib else [F], [F if rib else N], exp=(12 * sx, 98, 0))
SZ, SY = SENS[2], RT_ + 20
add(S4, 'sensor-ir-tr', '적외선 센서 (적외선 센서 보드 TR)', (59 - 9.5, SY, SZ), (9, 28, 48), GREEN, note='물길을 가로질러 봄. 세 자리로 옮겨 달 수 있음',
    origin=(59 - 5, SY, SZ), xdir=BK, up=LT, exp=(-20, 40, 0), use='다가오는 배를 알아채고 다리를 올린다', group='sensor', h='서포트 2개 위에 볼트 3×6')
for z in (-20.0, 20.0):
    add_spacer(S4, (59, RT_ + 9, SZ + z), LT, 5, '센서 받침', nut_face=(60.6, RT_ + 9, SZ + z), exp=(-10, 40, 0), group='sensor')
    fasten_bolt(S4, (59 - 6.6, RT_ + 9, SZ + z), LT, 1.6, '센서 체결', nut=False, group='sensor')

# ═══════════════════════════════════════════════════════════════════════
# ── 05 양쪽 땅 (옆벽 · 끝벽 · 찻길)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0); e = lambda x, y, z=0: (x * sx, y, z)
    for sz, tag in ENDS:
        N_, B_ = (0, 0, sz), (0, 0, -sz); nm = f'{sd} 땅 {tag}벽'
        panel(S5, 'frame-m6-pcb', f'{nm} 아래 (중6 PCB)', (90 * sx, FL + 9, ZW * sz), RT, N_, exp=e(20, 0, 14 * sz))
        panel(S5, 'frame-half-pcb', f'{nm} (반판 PCB 6×8)', (90 * sx, FL + 59, ZW * sz), RT, N_, exp=e(20, 10, 14 * sz), note='안쪽 위 구멍에 상판 회전축이 달림')
        for x in (75.0, 115.0):
            bracket(S5, 'l-frame-2x6', f'{nm} 기둥 (L자 2×6)', (x * sx, FL, ZW * sz), B_, UP, exp=e(14, 0, 4 * sz))
            for d in (4.0, 14.0): fasten_bolt(S5, (x * sx, LEG, (ZW - d) * sz), DN, 2.6, f'{nm} 기둥 체결')
            for h in (14.0, 24.0, 44.0): fasten_bolt(S5, (x * sx, FL + h, (ZW + 1.6) * sz), N_, 2.6, f'{nm} 체결')
        for x in (95.0, 115.0): corner(S5, f'{sd} 찻길 {tag} 받침', (x * sx, LK, ZW * sz), B_, DN, [N, F], [(14.0, 1.6, True)], exp=e(16, 40, 0))
    panel(S5, 'frame-half-pcb', f'{sd} 땅 끝벽 (반판 PCB 6×8)', (119 * sx, FL + 39, 0), BK, O, exp=e(50, 0))
    for z in (-5.0, 5.0): bracket(S5, 'l-frame-2x6', f'{sd} 땅 끝벽 기둥 (L자 2×6)', (119 * sx, FL, z), I, UP, exp=e(36, 0))
    for z in (-5.0, 5.0):
        for d in (4.0, 14.0): fasten_bolt(S5, ((119 - d) * sx, LEG, z), DN, 2.6, f'{sd} 땅 끝벽 기둥 체결')
        for h in (14.0, 34.0): fasten_bolt(S5, (120.6 * sx, FL + h, z), O, 2.6, f'{sd} 땅 끝벽 체결')
    for x in (100.0, 120.0): panel(S5, 'frame-mid-pcb', f'{sd} 찻길 (중프레임 PCB)', (x * sx, LK, 0), BK, UP, exp=e(18, 56), note='상판과 높이가 같음')

# ═══════════════════════════════════════════════════════════════════════
# ── 06 탑 4개와 높은 다리
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
Y1, Y2 = FL + 39, FL + 119          # 아래층 · 위층 판의 가운데 높이
TT = Y2 + 39                        # 184.6 탑 윗면
XB = Y2 + 30                        # 175.6 높은 다리 보의 가운데 높이
for sx, sd in SIDES:
    for sz, tag in ENDS:
        nm = f'{sd} {tag} 탑'; X = lambda x, y, z: (x * sx, y, z * sz); D = lambda x, z: (x * sx, 0.0, z * sz)
        e = lambda x, y, z: (30 * sx + x * sx, y, 30 * sz + z * sz)
        for zf, n, w in ((79.0, D(0, 1), '바깥'), (41.0, D(0, -1), '안')):
            for y, h in ((Y1, 0), (Y2, 50)): panel(S6, 'frame-m-pcb', f'{nm} {w}벽 (중프레임 4×8 PCB)', X(90, y, zf), UP, n, exp=e(0, h, 14 * (1 if zf > 60 else -1)), note='창이 있는 벽')
            for x in (75.0, 105.0):
                bi = tuple(-v for v in n)
                corner(S6, f'{nm} 밑', X(x, FL, zf), bi, UP, [(4.0, 3.2 if (x, zf) == (75, 41) else 1.6, True), (14.0, 1.6, True)], [F], exp=e(0, 0, 0))
        panel(S6, 'battle-g', f'{nm} 무늬 (배틀무기 G)', X(90, Y1 + 40, 80.6), UP, D(0, 1), WHITE, exp=e(0, 20, 40), note='아래층과 위층 벽을 이음')
        panel(S6, 'frame-option-pcb', f'{nm} 안벽 이음 판 (옵션 PCB)', X(90, Y1 + 40, 39.4), UP, D(0, -1), exp=e(0, 20, -30))
        for x in (85.0, 95.0):
            for y in (-5.0, 5.0):
                fasten_bolt(S6, X(x, Y1 + 40 + y, 82.2), D(0, 1), 3.2, f'{nm} 무늬 체결'); fasten_bolt(S6, X(x, Y1 + 40 + y, 37.8), D(0, -1), 3.2, f'{nm} 안벽 이음 체결')
        for xf, n, w in ((71.0, D(-1, 0), '물 쪽'), (109.0, D(1, 0), '땅 쪽')):
            for y, h in ((Y1, 0), (Y2, 50)): panel(S6, 'frame-mid-pcb', f'{nm} {w} 옆 (중프레임 PCB)', X(xf, y, 60), UP, n, exp=e(14 if xf > 90 else -14, h, 0))
            panel(S6, 'frame-option-pcb', f'{nm} {w} 이음 판 (옵션 PCB)', pl(X(xf, Y1 + 40, 60), (n, 1.6)), UP, n, exp=e(26 if xf > 90 else -26, 20, 0))
            for z, y in ((55.0, -5.0), (65.0, -5.0), (55.0, 5.0), (65.0, 5.0)): fasten_bolt(S6, pl(X(xf, Y1 + 40 + y, z), (n, 3.2)), n, 3.2, f'{nm} {w} 이음 체결')
            for zf in (79.0, 41.0):
                for y in (Y1 - 5, Y2 + 15):        # 모서리 L자: 바깥벽 · 안벽과 옆을 묶음
                    corner(S6, f'{nm} 모서리', X(xf, y, zf), tuple(-v for v in n), D(0, -1 if zf > 60 else 1), [N], [F], exp=e(0, 20 if y > Y1 else 0, 0))
        # 지붕
        for zf, inw in ((79.0, D(0, -1)), (41.0, D(0, 1))):
            for x in (85.0, 95.0): w, n = bend(S6, f'{nm} 지붕', X(x, TT, zf), DN, inw, [(4.0, 1.6)], [(4.0, 1.6), (14.0, 1.6)], exp=e(0, 70, 0))
            panel(S6, 'frame-option-plastic', f'{nm} 지붕 (옵션 플라스틱)', pl(X(90, TT, zf), (w, 9)), RT, n, exp=e(0, 90, 0))
    # 찻길 위 가로 보: 앞뒤 탑을 이음
    panel(S6, 'frame-m16-pcb', f'{sd} 문 보 (중16 PCB)', (110.6 * sx, XB, 0), BK, (sx, 0, 0), exp=(40 * sx, 60, 0), note='앞뒤 탑을 이어 찻길의 문을 만듦')
    for z, y in ((-65, -5), (-55, 5), (55, 5), (65, -5)): fasten_bolt(S6, (112.2 * sx, XB + y, z), (sx, 0, 0), 3.2, f'{sd} 문 보 체결')
for sz, tag in ENDS:
    for zf, n, w in ((80.6, sz, '바깥'), (39.4, -sz, '안')):
        O = (0, 0, n); I = (0, 0, -n)
        panel(S6, 'frame-m16-pcb', f'높은 다리 {tag} {w} 보 (중16 PCB)', (0, XB, zf * sz), RT, O, exp=(0, 70, 20 * n), note='왼쪽 탑과 오른쪽 탑을 이음')
        for x in (-75.0, 75.0):
            for y in (-5, 5): fasten_bolt(S6, pl((x, XB + y, zf * sz), (O, 1.6)), O, 3.2, f'높은 다리 {tag} {w} 보 체결')
        panel(S6, 'battle-g', f'높은 다리 {tag} {w} 무늬 (배틀무기 G)', pl((0, XB, zf * sz), (O, 1.6)), RT, O, WHITE, exp=(0, 70, 36 * n))
        panel(S6, 'frame-mid-pcb', f'높은 다리 {tag} {w} 바닥 (중프레임 PCB)', pl((0, XB - 10.6, zf * sz), (I, 9)), RT, UP, exp=(0, 60, 0))
        for x in (-25.0, 25.0): corner(S6, f'높은 다리 {tag} {w} 바닥', (x, XB - 9, zf * sz), I, UP, [N, F], [(14.0, 3.2, True)], exp=(0, 66, 0))
        for x in (-45.0, 45.0): fasten_bolt(S6, pl((x, XB + 5, zf * sz), (O, 3.2)), O, 3.2, f'높은 다리 {tag} 무늬 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 07 배 (손으로 밀거나 끈으로 당김)
# ═══════════════════════════════════════════════════════════════════════
S7, BG = '07', 'boat'
BZ, BB = -115.0, RT_ + 1.8          # 배의 가운데 z, 배 바닥 아랫면 (볼트 머리로 미끄러짐)
BT = BB + 1.6
panel(S7, 'frame-m-pcb', '배 바닥 (중프레임 4×8 PCB)', (0, BB, BZ), BK, UP, exp=(0, 150, -40), group=BG)
for sx, sd in SIDES:
    panel(S7, 'battle-g', f'배 {sd} 옆 (배틀무기 G)', (19 * sx, BT + 9, BZ), BK, (sx, 0, 0), WHITE, exp=(26 * sx, 150, -40), group=BG, note='흰 옆면이 센서의 빛을 잘 비춤')
    for z in (-15.0, 15.0): corner(S7, f'배 {sd} 옆', (19 * sx, BT, BZ + z), (-sx, 0, 0), UP, [N], [F], exp=(12 * sx, 150, -40), group=BG)
for sz, tag in ENDS:
    panel(S7, 'frame-option-pcb', f'배 {tag} (옵션 PCB)', (0, BT + 9, BZ + 39 * sz), RT, (0, 0, sz), exp=(0, 150, -40 + 26 * sz), group=BG)
    corner(S7, f'배 {tag}', (5 * sz, BT, BZ + 39 * sz), (0, 0, -sz), UP, [N], [F], exp=(0, 150, -40 + 12 * sz), group=BG)
for z in (-5.0, 5.0):
    corner(S7, '돛대 받침', (1, BT, BZ + z), RT, UP, [F], [N], exp=(0, 166, -40), group=BG)
    panel(S7, 'frame-s5-pcb', '돛대 (소7 48mm PCB)', (1, BT + 24, BZ + z), UP, LT, exp=(-6, 176, -40), group=BG, note='끝 높이가 내려온 상판보다 높아 다리를 올려야 지나감')
    fasten_bolt(S7, (-2.2, BT + 14, BZ + z), LT, 4.2, '돛 체결', bolt_id=M10, group=BG)
panel(S7, 'battle-u', '돛 (배틀무기 U)', (-0.6, BT + 14 + 15.5, BZ), FR, LT, WHITE, exp=(-20, 180, -40), group=BG, note='물길로 다가오는 배의 돛')
# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['servo-digital'] == 1 and bom['sensor-ir-tr'] == 1, '서보 · 센서 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-u': 9, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10,
    'cpu-board-8m': 35, 'frame-half-pcb': 18, 'frame-m-pcb': 7, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-main-plastic': 24,
    'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-option-plastic': 1.4, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5,
    'frame-s8-pcb': 2, 'l-frame-120-2x2': 2.0, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4.0, 'nut-m3': 0.4, 's-hook-35': 0.5, 's-nut-blue': 0.5,
    'sensor-ir-tr': 9, 'servo-digital': 44, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
BODY = [p for p in P if p.get('group') != 'boat']; BOAT_G = sum(part_mass(p) for p in P if p.get('group') == 'boat')
_M = sum(part_mass(p) for p in BODY); _cg = [sum(part_mass(p) * p['c'][i] for p in BODY) / _M for i in range(3)]      # 배를 뺀 값. 배터리케이스 125 g는 건전지 4개를 넣은 무게
TILT = [math.degrees(math.atan2(d, _cg[1])) for d in (175 + _cg[2], 75 - _cg[2], 115 - abs(_cg[0]))]     # 앞 · 뒤 · 옆 (바깥 발)
ANG = {k: {a: leaf(k, a) for a in range(-60, 31)} for k in 'LR'}
DIFF = max(abs(ANG['L'][a] - ANG['R'][a]) for a in range(-60, 31)); TOPA = min(ANG[k][30] for k in 'LR')
def _pe(k, a):
    """상판 하나의 위치 에너지 (g·mm)"""
    q, s = leaf(k, a) * DEG, 1.0 if k == 'R' else -1.0; c_, s_ = math.cos(q), math.sin(q)
    return sum(part_mass(p) * (-(p['c'][0] * s - PX) * s_ + (p['c'][1] - PY) * c_) for p in P if p.get('group') == 'leaf' + k)
SERVO_KG = max(abs(sum(_pe(k, a + .5) - _pe(k, a - .5) for k in 'LR')) / DEG for a in range(-59, 30)) / 10000
LEAF_G = sum(part_mass(p) for p in P if p.get('group') == 'leafR')
GAP = 2 * (PX - (PX - 1) * math.cos(TOPA * DEG) + 0) ; TUP = 1.5      # 올라간 두 상판 끝 사이 · 다 올라가는 시간 (초)
BOW = 49.0                 # 배 가운데에서 뱃머리까지
HIT = 29.0 + 2             # 상판 가장자리 z

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 바닥 · 센서 1)', None)),
    ('01', ('받침 (메인 PCB 2장 · 옆판 4 · 앞 바닥 · 배터리 2 · CPU)', S1)),
    ('02', ('서보와 팔', S2)),
    ('03', ('두 상판 (레버 · 막대 · 난간)', S3)),
    ('04', ('물길 · 적외선 센서', S4)),
    ('05', ('양쪽 땅 · 찻길', S5)),
    ('06', ('탑 4 · 높은 다리', S6)),
    ('07', ('배', S7)),
    ('08', ('두 상판이 함께 올라가는 까닭 · 센서 자리 실험', None)),
    ('09', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('OUT1', '다리 서보 (Digital)', 'servo-digital', '-60° (내림) ~ 30° (올림), 조립 자세 -60°'),
    ('IN1', '적외선 센서', 'sensor-ir-tr', '배를 알아채면 올리기 → 기다리기 → 내리기'),
    ('UART', '블루투스 모듈', 'bt-module', '물길 밑 뒤쪽 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '바닥 밑 앞쪽 왼 · 오른'),
]

CHANGES = [
    ('링크', '서보 축 y 58, 팔 ±25, 회전축 (±70, 105), 레버 바깥 20 · 아래 35, 막대 70 · 75', '서보 축 y 65.6, 팔 ±30, 회전축 (±65, 120.6), 레버 바깥 30 · 아래 30, 막대 70 · 80. 모두 실제 구멍 자리'),
    ('서보 각도', '-55° ~ 55° → 상판 0° ~ 60°', '-60° ~ 30° → 0° ~ 60°. 좌우 차이는 3° 안 (중간에서만 벌어지고 양 끝에서는 1° 안)'),
    ('막대', '왼쪽 소7 78mm, 오른쪽 소7 68mm + 소7 48mm', '같음. 오른쪽은 소7 68mm과 소7 48mm의 층이 달라 레버에 띠 하나를 더 끼움'),
    ('물길', '윗면 y 93, 폭 90', '윗면 y 104.8, 폭 118. 상판 밑과의 사이는 30'),
    ('센서 자리', '60 · 110 · 160', '65 · 105 · 155 (구멍 자리에 맞춤)'),
    ('탑', '36 × 36, y 27 ~ 186, 앞뒤 높은 다리', '41 × 41, y 27 ~ 195. 앞뒤 탑도 보로 이어 찻길의 문이 됨'),
    ('배', '돛대 끝이 물길에서 80, 돛 배틀무기 T 2장', '돛 끝이 물길에서 약 57, 돛 배틀무기 U 1장. 높은 다리 밑을 지나감'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'sensor-ir-tr', 'cpu-board-8m', 'bt-module')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0.1 · 0.7 기본 차체', '메인 PCB 2장 + 중프레임 PCB 이음 4볼트', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2.6 모터 힘', 'DC 모터 0개. 서보 1개가 다리를 올림', True),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '적외선 1개: 다가오는 배를 알아채고 다리를 올림', True),
    ('10.7 움직임', '서보 -60° ~ 30° (5° 간격), 배가 지나가는 자리, 센서 세 자리: check-overlap --sweep', True),
    ('두 상판', f'0° ~ {TOPA:.0f}°, 좌우 차이 {DIFF:.1f}° 안', DIFF < 4),
    ('서보 힘', f'{SERVO_KG:.2f} kg·cm (서보 4)', SERVO_KG < 2),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('5.2 후크 S35', '4개. 모두 맞닿은 2장', bom['s-hook-35'] == 4),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'도개교 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g (배 {BOAT_G:.0f} g 포함) · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'서보 1개가 두 상판을 0° ~ {TOPA:.0f}° · 센서 1개',
]

def make_motion():
    W_px, H_px = 1300, 900
    sv = Svg(W_px, H_px)
    title_block(sv, '08', '두 상판이 함께 올라가는 까닭 · 센서 자리 실험', f'서보 팔 {AR:.0f} · 막대 {RODS["L"]:.0f} · {RODS["R"]:.0f} mm')
    S = 2.0
    def view(cx, gy, a, cap):
        X, Y = (lambda x: cx + x * S), (lambda y: gy - y * S)
        def line(p, q, col, w): sv.add(f'<line x1="{X(p[0]):.1f}" y1="{Y(p[1]):.1f}" x2="{X(q[0]):.1f}" y2="{Y(q[1]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
        def dot(p, r_=4): sv.add(f'<circle cx="{X(p[0]):.1f}" cy="{Y(p[1]):.1f}" r="{r_}" fill="#ffffff" stroke="#1d2230" stroke-width="1.6"/>')
        line((-119, FL), (119, FL), '#5b6474', 5); line((-59, RT_), (59, RT_), '#7ab8e8', 5)
        for s in (-1, 1): line((s * 91, LK), (s * 129, LK), '#1d2230', 5)
        line(arm_pin('L', a), arm_pin('R', a), '#1d2230', 9)
        for k, s, col in (('L', -1, '#2f6fd6'), ('R', 1, '#d9542b')):
            t = leaf(k, a) * DEG; f = lambda u, v: (s * (PX + u * math.cos(t) + v * math.sin(t)), PY - u * math.sin(t) + v * math.cos(t))
            line(f(-64, 14), f(14, 14), '#1d2230', 6); line(f(0, 14), f(0, 0), '#e0a800', 7); line(f(0, 0), f(LVX, -LVY), '#e0a800', 7); line(f(LVX, -LVY), arm_pin(k, a), col, 6)
            for q in (f(0, 0), f(LVX, -LVY), arm_pin(k, a)): dot(q)
        dot((0, YS), 6); sv.text(cx, gy + 4, cap, 11.5, '#1d2230', 700, 'middle')
    sv.text(40, 96, '① 앞 모습. 검정 = 서보 팔, 파랑 · 주황 = 막대, 노랑 = 레버', 12, '#1d2230', 700)
    view(310, 440, -60, '서보 -60°: 다리가 내려옴'); view(310, 840, 30, f'서보 30°: 양쪽이 약 {TOPA:.0f}° 올라감')
    x, y = 640, 110
    sv.text(x, y, '② 서보 각도에 따른 상판 각도', 12, '#1d2230', 700); y += 24
    cols = (0, 90, 190, 290)
    for q, s_ in zip(cols, ('서보', '왼쪽 상판', '오른쪽 상판', '차이')): sv.text(x + q, y, s_, 10.5, '#6b7280')
    y += 20
    for a in range(-60, 31, 15):
        l, r_ = ANG['L'][a], ANG['R'][a]
        for q, s_ in zip(cols, (f'{a}°', f'{l + 0.0:.0f}°'.replace('-0', '0'), f'{r_ + 0.0:.0f}°'.replace('-0', '0'), f'{abs(l - r_):.1f}°')): sv.text(x + q, y, s_, 10.5)
        y += 19
    y += 16
    sv.text(x, y, f'③ 실험: 센서를 어디에 둬야 다리가 제때 올라갈까? (다 올라가는 데 {TUP}초)', 12, '#1d2230', 700); y += 24
    cols = (0, 130, 250, 370)
    for q, s_ in zip(cols, ('배의 빠르기', *(f'센서 {-z:.0f} mm' for z in SENS))): sv.text(x + q, y, s_, 10.5, '#6b7280')
    y += 20
    for v in (50, 100):
        cells = [f'{(-z - HIT) / v:.1f}초 ' + ('지나감' if (-z - HIT) / v >= TUP + .1 else '아슬아슬' if (-z - HIT) / v >= TUP - .1 else '걸림') for z in SENS]
        for q, s_ in zip(cols, (f'1초에 {v // 10} cm', *cells)): sv.text(x + q, y, s_, 10.5)
        y += 20
    sv.text(x, y, '표의 시간 = 뱃머리가 센서 앞에 온 뒤 상판에 닿을 때까지. 거리 ÷ 빠르기', 10, '#6b7280'); y += 36
    for head, lines in (
        ('④ 왜 두 상판이 함께 올라갈까', ('팔이 돌면 위 끝과 아래 끝이 서로 반대로 움직인다', '위 끝은 왼쪽 상판을, 아래 끝은 오른쪽 상판을 당긴다', f'두 끝의 높이가 달라 막대 길이가 {RODS["L"]:.0f}과 {RODS["R"]:.0f}으로 다르다. 같은 길이로 바꾸지 말 것')),
        ('⑤ 프로그램', (f'배를 알아채기 → {TUP}초 동안 올리기 → 배가 지나갈 만큼 기다리기(약 6초) → 내리기', '배는 손으로 천천히 밀거나 끈으로 당긴다. 물은 쓰지 않는다')),
        ('⑥ 꼭 지킬 것', ('서보를 -60°에 맞추고 상판을 눕힌 채 휠가이드를 끼운다', '회전축의 S 너트는 상판이 가볍게 돌 만큼만 조인다', '오른쪽 막대는 소7 68mm과 소7 48mm를 볼트 2개로 이어 두 끝 구멍 사이를 80으로 맞춘다', '적외선 센서가 알아채는 거리는 실물로 확인한다 (배 옆면까지 약 25 mm)')),
        ('⑦ 힘과 넘어짐', (f'상판 하나 {LEAF_G:.0f} g. 서보에 드는 힘 {SERVO_KG:.2f} kg·cm (서보 4). 관절 마찰은 뺀 값', f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음. 모두 셈한 값')),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 21
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 18
        y += 10
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '09', '포트 배정 · 검증표', f'CPU 1 · 서보 1 · 센서 1 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/drawbridge/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/drawbridge_blueprint.py` · 검사: `node tools/check-rules.mjs drawbridge` · `node tools/check-overlap.mjs drawbridge --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('서보 하나로 두 상판을 올리는 방법과 센서 자리 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 다리 (OUT1) | 서보 -60° ~ 30° → 두 상판 0° ~ {TOPA:.0f}° · 좌우 차이 {DIFF:.1f}° 안 |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣고 배를 뺀 값입니다. 서보를 -60°에 맞추고 상판을 눕힌 채 휠가이드를 끼웁니다.')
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
    'bridge': {'servo': [0.0, YS], 'arm': AR, 'pivot': [PX, PY], 'lever': [LVX, -LVY], 'rods': RODS, 'minDeg': SV_MIN, 'maxDeg': SV_MAX, 'rest': REST},
    'boat': {'z': BZ, 'min': -130.0, 'max': 10.0, 'bow': BOW}, 'sensorZ': list(SENS), 'sensorRest': 2,
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['servo-digital', 'wheel-guide-30-servo'], ['s-hook-35', 'frame-s7-pcb'], ['s-hook-35', 'frame-s8-pcb'], ['s-hook-35', 'frame-s5-pcb'], ['s-hook-35', 'frame-option-pcb'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'drawbridge'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'drawbridge', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 도개교 로봇 조립 데이터 — tools/drawbridge_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'도개교 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g (배 {BOAT_G:.0f}) · 버티는 각 {[round(v) for v in TILT]} · 상판 {TOPA:.1f} 차이 {DIFF:.1f} 서보 {SERVO_KG:.2f} · 센서 {bom["sensor-ir-tr"]}')
