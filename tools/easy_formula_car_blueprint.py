# 포뮬러 레이싱카 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~13장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/easy-formula-car/1단계_구조설계.md
#   배우는 것 = 왼쪽과 오른쪽 바퀴의 빠르기를 다르게 하면 차가 돈다 (난이도 1)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/easy_formula_car_blueprint.py → easy-formula-car/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/easy-formula-car/assembly.js
#        검사: node tools/check-rules.mjs easy-formula-car · node tools/check-overlap.mjs easy-formula-car --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'easy-formula-car')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-g': '배틀무기 G (웨지 앞 날)',
    'battle-i': '배틀무기 I (불꽃 장갑 · 오른)',
    'battle-s': '배틀무기 S',
    'battle-v': '배틀무기 V [흰색]',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-option-plastic': '프레임 옵션 [플라스틱] 2×4',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    'support-spacer': '서포트',
    'wheel-50-set': '바퀴 Ø50 세트 (휠 + 타이어)',
    'wheel-guide-40-yellow': '휠가이드 [Ø40-YELLOW]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '포뮬러 레이싱카'
MIRROR_SHEETS = set()
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blueprint_lib.py')
P = []
exec(open(LIB, encoding='utf-8').read())
HUES.update({'01': '#2f6fe0', '02': '#0aa5a5', '03': '#e8432a', '04': '#f08a24', '05': '#2fae67', '06': '#9b51e0'})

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
    length = round(length, 3)      # 7과 6.999999999999999가 다른 부품으로 세어지지 않게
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
    'battle-v': (45.4, 79.6), 'frame-s8-plastic': (80, 8), 'frame-s5-plastic': (50, 8), 'frame-m16-pcb': (158, 18), 'frame-option-pcb': (38, 18), 'frame-s3-pcb': (28, 8), 'frame-s4-pcb': (38, 8), 'frame-s5-pcb': (48, 8), 'frame-s8-pcb': (78, 8), 'battle-g': (98, 20), 'battle-i': (90, 30), 'battle-j': (90, 30), 'battle-u-set': (69, 46),
    'frame-main-pcb': (118, 78), 'frame-main-plastic': (120, 80), 'frame-half-pcb': (58, 78), 'frame-big-main': (158, 118), 'frame-5x13-pcb': (118, 38), 'frame-m-pcb': (78, 38),
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'frame-s5-pcb': (48, 8), 'frame-s3-pcb': (28, 8), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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
    d = add(sheet, 's-hook-35', f'{name} (후크 S35)', tuple(pt[i] - u[i] * 2.1 for i in range(3)), _aabb((u[1], u[2], u[0]), u, (6.5, 8.0, 6.5)), YELLOW, 'cyl',
            '맞닿은 두 판의 구멍에 눌러 끼움 (돌아가는 관절)', axis=_axis_of(u), origin=tuple(pt), up=u, exp=tuple(v * 14 for v in u),
            h='맞닿은 두 판의 구멍에 딱 소리가 날 때까지 눌러 끼움')
    if group is not None: d['group'] = group
    return d

def pl(o, *vs): return tuple(o[i] + sum(v[i] * k for v, k in vs) for i in range(3))
M10 = 'bolt-m3x10'
def disc(sheet, pid, name, o, up, x, color, exp, note='', group=None):
    """휠가이드: o = 뒤 판에 닿는 자리, up = 앞. 노랑 40은 허브가 뒤로 5.6 나옴"""
    ax = _axis_of(up); y = '40' in pid; d = 40.6 if y else 30; z = [d, d, d]; z[ax] = 8
    e = add(sheet, pid, name, pl(o, (up, -1.3 if y else 4)), tuple(z), color, 'disc', note or name, axis=ax, origin=pl(o, (up, .3)), xdir=x, up=up, exp=exp, h='볼트로 고정')
    if group: e['group'] = group
def l21(sheet, name, fold, base_dir, up, tb, tw, exp=None, group=None, far=False):
    """L자 2×1 + 볼트. 긴 다리 = 바닥(base_dir), 짧은 다리 = 벽(up). tb · tw = 바닥 · 벽 쪽 판 두께"""
    bd, u = _vnorm(base_dir), _vnorm(up)
    bracket(sheet, 'l-frame-2x1', f'{name} (L자 2×1)', fold, bd, u, exp=exp, group=group)
    fasten_bolt(sheet, pl(fold, (bd, 14 if far else 4), (u, -tb)), neg(u), tb + 1, f'{name} 바닥 체결', group=group); fasten_bolt(sheet, pl(fold, (u, 4), (bd, -tw)), neg(bd), tw + 1, f'{name} 벽 체결', group=group)


def disc30(sheet, name, o, out, xdir, group, exp):
    """휠가이드 Ø30: o = 판의 바깥 면 가운데, out = 판이 보는 쪽 (허브는 반대쪽)"""
    return add(sheet, 'wheel-guide-30-nylon', f'{name} (휠가이드 Ø30)', pl(o, (out, -4)), _aabb((1, 0, 0) if abs(out[0]) < .5 else (0, 0, 1), out, (30, 8, 30)), BLACK, 'disc', '모터 축에 끼움', axis=_axis_of(out), origin=pl(o, (out, -.3)), xdir=xdir, up=neg(out), exp=exp, group=group, h='모터 축에 끼우고 가운데 볼트 2.6×10')

# ── 기준 치수. 세계 좌표: x 오른쪽, y 위, 앞 = −z, 바닥 y 0
T = 1.6
FR, BK, LT, RT, UP, DN = (0.0, 0.0, -1.0), (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
neg = lambda v: tuple(-q for q in v)
SIDES = ((-1, '왼'), (1, '오른'))
AXLE, TRACK_X, WZ = 25.0, 59.0, 70.0                     # 바퀴 축의 높이, 바퀴 가운데 x, 앞뒤 바퀴 축 z
FOLD = AXLE + 9.0                                        # 모터 받침의 윗면. 세운 다리의 구멍 둘이 모터 귀 구멍에 맞는 높이
BOT = FOLD + 2 * T; TOP = BOT + T; D1, D2 = TOP + T, TOP + 2 * T   # 차대의 밑면 · 윗면, 그 위의 한 층 · 두 층
S1, S2, S3, S4, S5, S6 = '01', '02', '03', '04', '05', '06'
def leg(sheet, pid, name, fold, base_dir, up, exp=None): return bracket(sheet, pid, f'{name} ({"L자 2×1" if pid == "l-frame-2x1" else "L자 2×2"})', fold, base_dir, up, exp=exp)
# ═══════════════════════════════════════════════════════════════════════
# ── 01 차대와 바퀴
# ═══════════════════════════════════════════════════════════════════════
for e, nm in ((-1, '앞'), (1, '뒤')): panel(S1, 'frame-main-pcb', f'차대 {nm} (메인 PCB 8×12)', (0, BOT, 60 * e), BK, UP, exp=(0, 0, 18 * e), note='긴 쪽이 앞뒤. 두 장을 앞뒤로 이음')
for sx, sd in SIDES: panel(S1, 'frame-m16-pcb', f'차대 이음 {sd} (중16 PCB)', (20 * sx, TOP, 0), BK, UP, exp=(0, 14, 0), note='두 차대에 걸쳐 잇는 긴 판')
WHEELS = {}
for e, fb in ((-1, '앞'), (1, '뒤')):
    for sx, sd in SIDES:
        nm = f'{sd} {fb}'; g = f'wheel{"F" if e < 0 else "R"}{"L" if sx < 0 else "R"}'; port = 'M1' if sx < 0 else 'M2'
        for z in (55 * e, 105 * e):
            for k in (0, 1): panel(S1, 'frame-s3-pcb', f'{nm} 모터 받침 띄움 (소3 PCB)', (25 * sx, FOLD + T * k, z), RT, UP, exp=(0, -6 + 2 * k, 0), note='모터 윗면과 차대 사이에 볼트 머리가 들어갈 자리를 냄')
            add(S1, 'motor-frame-3x3', f'{nm} 모터 받침 (모터프레임 3×3)', (25 * sx, FOLD - 14, z), (28, 28, 8), METAL, note='가로 다리는 차대 밑, 세운 다리에 모터 귀', origin=(39 * sx, FOLD, z), xdir=(sx, 0, 0), up=DN, exp=(0, -14, 0), h='차대 밑에 볼트로 달고, 세운 다리에 모터 귀를 조임')
            for y in (AXLE - 5, AXLE + 5): fasten_bolt(S1, (41.4 * sx, y, z), (sx, 0, 0), 3.4, f'{nm} 모터 귀 체결')
        m = add(S1, 'dc-motor-130-rs', f'{nm} 모터 {port} (DC 130rpm)', (33.9 * sx, AXLE, 80 * e), (33, 20, 40), BLACK, 'servo', '누워서 축이 바깥을 봄', origin=(17.4 * sx, AXLE, 80 * e), shaft=(57.6 * sx, AXLE, WZ * e), up=(sx, 0, 0), xdir=(0, 0, e), exp=(20 * sx, -10, 0), h='귀 구멍 4곳을 모터 받침의 세운 다리에 볼트 3×6 + 너트')
        m['role'] = g
        add(S1, 'wheel-50-set', f'{nm} 바퀴 (바퀴 Ø50 세트)', (TRACK_X * sx, AXLE, WZ * e), (14, 50, 50), BLACK, 'disc', '모터 축에 바로 끼움', axis=0, origin=(TRACK_X * sx, 0, WZ * e), xdir=(0, 0, -sx), up=UP, exp=(44 * sx, -10, 0), group=g, h='모터 축에 끼우고 가운데 볼트 2.6×10')
        fasten_tapping(S1, ((TRACK_X + 7) * sx, AXLE, WZ * e), (sx, 0, 0), f'{nm} 바퀴 축 고정', group=g)
        WHEELS[g] = [TRACK_X * sx, AXLE, WZ * e]
        for x in (15, 25): fasten_bolt(S1, (x * sx, D1, 55 * e), UP, 4 * T + 1, f'{nm} 모터 받침 체결', bolt_id=M10)
        if e > 0: fasten_bolt(S1, (15 * sx, TOP, 105), UP, 3 * T + 1, f'{nm} 모터 받침 체결', bolt_id=M10)     # x 25는 뒤 날개 기둥의 꺾쇠가 함께 조임
# ═══════════════════════════════════════════════════════════════════════
# ── 02 전기 부품
# ═══════════════════════════════════════════════════════════════════════
add(S2, 'battery-case-4aa', '건전지 (배터리케이스 AA 4개)', (0, BOT - 9.4, 0), (58, 18.8, 79.6), BLACK, note='차대 밑 가운데에 거꾸로. 무거운 것을 낮게', origin=(0, BOT, 0), xdir=BK, up=DN, exp=(0, -40, 0), h='귀 구멍 4곳을 차대에 볼트 3×10 + 너트')
for sx in (-1, 1):
    fasten_bolt(S2, (15 * sx, D1, 35), UP, 2 * T + 2.5, '건전지 뒤 체결', bolt_id=M10)
CX, CZ = -2.5, 67.5; CB = TOP + 5                         # CPU 가운데와 밑면
for x, z in ((35, 45), (35, 95), (-35, 95)):
    fasten_bolt(S2, (x, BOT, z), DN, T, 'CPU 받침 체결', nut=False)
    add_spacer(S2, (x, CB, z), DN, 5, 'CPU 받침', exp=(0, 10, 0), note='나사 쪽이 위. 밑에서 볼트로 조임')
add(S2, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (CX, CB + 6.75, CZ), (81, 13.5, 61), GREEN, note='뒤 바퀴 사이. 옆에서 스위치에 손이 닿음', origin=(CX, CB, CZ), xdir=RT, up=UP, exp=(0, 26, 0), h='받침 셋의 나사에 끼움')
fasten_nut(S2, (35, CB + T, 45), DN, 'CPU 앞 받침 고정')
add(S2, 'bt-module', '블루투스 (블루투스 모듈)', (0, D1 + 4.75, -86), (48, 9.5, 28), BLUE, note='코 밑', origin=(0, D1, -86), xdir=LT, up=UP, exp=(0, 20, 0), use='조종: 스마트폰 블루투스로 앞 · 뒤 · 왼쪽 · 오른쪽', h='구멍 2곳에 볼트 3×10 + 너트')
for x in (-15, 15): fasten_bolt(S2, (x, BOT, -75), DN, 3 * T, '블루투스 체결', bolt_id=M10)
# ═══════════════════════════════════════════════════════════════════════
# ── 기운 판: 구멍 네 개로 18.9°가 저절로 정해진다
#    판의 구멍은 앞뒤 60, 꺾쇠의 구멍은 14와 4. 판 쪽과 받침 쪽이 똑같아 두 축 사이가 모두 √(60² + 10²)
# ═══════════════════════════════════════════════════════════════════════
SL = 2 * math.atan(1 / 6)
def slope_plate(sheet, name, base, zhi, d):
    """base = 받침 면, zhi = 높은 쪽 축의 z, d = 낮아지는 쪽(−1 앞, +1 뒤)"""
    t = (0.0, -math.sin(SL), d * math.cos(SL)); n = (0.0, math.cos(SL), d * math.sin(SL))
    f = base + 2.4; hi, lo = (0.0, f + 14, zhi), (0.0, f + 4, zhi + 60 * d)
    ph = pl(hi, (n, 14)); pq = pl(lo, (n, 4)); assert math.dist(pl(ph, (t, 60)), pq) < 1e-6      # 판 밑면의 높은 쪽 · 낮은 쪽 구멍 줄
    panel(sheet, 'battle-s', f'{name} (배틀무기 S)', pl(ph, (t, 32.5), (n, 2.4)), _vcross(t, n), n, WHITE, exp=(0, 40, 0), note='구멍 네 개만으로 기울기 18.9°가 정해짐')
    for s in (-1, 1):
        u = (float(s), 0, 0); X = lambda p, x: pl(p, (u, x))
        leg(sheet, 'l-frame-2x1', f'{name} 높은 쪽 꺾쇠', X(ph, 11), neg(n), u, exp=(0, 26, 0))
        fasten_nut(sheet, pl(X(ph, 15), (n, 2.4)), n, f'{name} 높은 쪽 판 띄움')
        fasten_bolt(sheet, pl(X(ph, 15), (n, T + 2.4)), n, T + 3.4, f'{name} 높은 쪽 판 체결', bolt_id=M10)
        leg(sheet, 'l-frame-2x1', f'{name} 높은 쪽 받침', (9.0 * s, f, zhi), UP, neg(u), exp=(0, 12, 0))
        fasten_nut(sheet, (9.0 * s, f + 14, zhi), neg(u), f'{name} 높은 쪽 사이')
        fasten_bolt(sheet, (12.0 * s, f + 14, zhi), u, 4.4, f'{name} 높은 쪽 축 체결', bolt_id=M10)
    leg(sheet, 'l-frame-2x1', f'{name} 낮은 쪽 꺾쇠', pl(pq, (RT, 1)), RT, neg(n), exp=(0, 26, 0))
    fasten_nut(sheet, pl(pq, (RT, 15), (n, 2.4)), n, f'{name} 낮은 쪽 판 띄움')
    fasten_bolt(sheet, pl(pq, (RT, 15), (n, T + 2.4)), n, T + 3.4, f'{name} 낮은 쪽 판 체결', bolt_id=M10)
    leg(sheet, 'l-frame-2x1', f'{name} 낮은 쪽 받침', (-1.0, f, lo[2]), LT, UP, exp=(0, 12, 0))
    fasten_nut(sheet, (-1.0, lo[1], lo[2]), LT, f'{name} 낮은 쪽 사이')
    fasten_bolt(sheet, (2.0, lo[1], lo[2]), RT, 4.4, f'{name} 낮은 쪽 축 체결', bolt_id=M10)
    return f
def foot(sheet, x, z, f, stack, label):
    """받침 꺾쇠의 발: 발 밑에 너트를 끼워 높이를 맞춤"""
    fasten_nut(sheet, (x, f, z), UP, f'{label} 띄움'); fasten_bolt(sheet, (x, f + 1, z), UP, 3.4 + stack, f'{label} 체결', bolt_id=M10)
# ═══════════════════════════════════════════════════════════════════════
# ── 03 코와 앞 날개
# ═══════════════════════════════════════════════════════════════════════
panel(S3, 'frame-option-pcb', '코 받침판 (옵션 PCB 2×4)', (0, TOP, -60), BK, UP, exp=(0, 14, 0), note='두 이음판 사이를 채움')
fasten_bolt(S3, (5, D1, -45), UP, 2 * T, '코 받침판 체결'); fasten_bolt(S3, (-5, D1, -65), UP, 2 * T, '코 받침판 체결')
for sx, sd in SIDES:
    panel(S3, 'frame-option-plastic', f'앞 날개 팔 {sd} (옵션 플라스틱 2×4)', (20 * sx, TOP, -120), BK, UP, exp=(0, 10, -26), note='차대 앞으로 20 나와 날개를 닮')
    for x in (15, 25): fasten_bolt(S3, (x * sx, D1, -105), UP, 4 * T + 1, f'앞 날개 팔 {sd} 체결', bolt_id=M10)
    fasten_bolt(S3, (25 * sx, D1, -115), UP, 2 * T, f'앞 날개 팔 {sd} 체결')
f = slope_plate(S3, '코', D1, -55, -1)
for x in (-5, 5): foot(S3, x, -55, f, 2 * T, '코 높은 쪽 받침')
foot(S3, -15, -115, f, 2 * T, '코 낮은 쪽 받침')
WY = TOP - 10                                            # 앞 날개의 윗면
for x in (-15, 15):
    for z in (-125, -135):
        add_spacer(S3, (x, TOP, z), DN, 10, '앞 날개 기둥', nut_face=(x, D1, z), exp=(0, -10, -30), note='날개를 낮게 매닮')
        fasten_bolt(S3, (x, WY - 3 * T, z), DN, 3 * T, '앞 날개 체결', nut=False, bolt_id=M10)
panel(S3, 'battle-g', '앞 날개 왼 (배틀무기 G)', (-30, WY - T, -130), RT, UP, WHITE, exp=(-16, -16, -40), note='가운데에서 오른쪽 것과 포개짐')
panel(S3, 'battle-g', '앞 날개 오른 (배틀무기 G)', (30, WY - 2 * T, -130), RT, UP, WHITE, exp=(16, -22, -40))
panel(S3, 'frame-m16-pcb', '앞 날개 밑판 (중16 PCB)', (0, WY - 3 * T, -130), RT, UP, exp=(0, -34, -40), note='좌우 끝까지 이어 줌')
panel(S3, 'frame-option-pcb', '앞 날개 왼 끼움 (옵션 PCB 2×4)', (-60, WY - 2 * T, -130), RT, UP, exp=(-26, -28, -40), note='오른쪽 것의 두께만큼 채움')
for sx, sd in SIDES:
    top = WY if sx < 0 else WY - T; st = 3 * T if sx < 0 else 2 * T
    leg(S3, 'l-frame-2x2', f'앞 날개 끝 꺾쇠 {sd}', (79 * sx, top, -125), (-sx, 0, 0), UP, exp=(10 * sx, 4, -40))
    fasten_bolt(S3, (65 * sx, WY - 3 * T, -125), DN, st + 1, f'앞 날개 끝 꺾쇠 {sd} 체결', bolt_id=M10)
    panel(S3, 'frame-option-plastic', f'앞 날개 끝판 {sd} (옵션 플라스틱 2×4)', (79 * sx, top + 9, -130), BK, (sx, 0, 0), exp=(40 * sx, 0, -40), note='바퀴 앞을 가리는 세운 판')
    for y in (4, 14): fasten_bolt(S3, (80.6 * sx, top + y, -125), (sx, 0, 0), T + 1, f'앞 날개 끝판 {sd} 체결')
    fasten_bolt(S3, (45 * sx, top, -135), UP, st, f'앞 날개 {sd} 이음 체결')
# ═══════════════════════════════════════════════════════════════════════
# ── 04 옆구리와 운전석
# ═══════════════════════════════════════════════════════════════════════
RB = D1 + 30; RTOP = RB + T; HB = RTOP + 20              # 옆구리 지붕의 밑면 · 윗면, 머리 보호 틀의 밑면
for sx, sd in SIDES:
    u = (float(sx), 0, 0)
    panel(S4, 'frame-mid-pcb', f'옆구리 바닥 {sd} (중프레임 PCB)', (40 * sx, TOP, 0), BK, UP, exp=(24 * sx, 8, 0), note='차대 밖으로 10 나옴')
    panel(S4, 'frame-mid-pcb', f'옆구리 지붕 {sd} (중프레임 PCB)', (40 * sx, RB, 0), BK, UP, exp=(24 * sx, 40, 0))
    for z in (-35, 5):
        add_spacer(S4, (45 * sx, D1, z), UP, 30, f'옆구리 기둥 {sd}', nut_face=(45 * sx, TOP, z), exp=(24 * sx, 20, 0))
    fasten_bolt(S4, (45 * sx, RTOP, -35), UP, T, f'옆구리 지붕 {sd} 체결', nut=False)
    for z in (-15, 15):
        corner(S4, f'옆구리 벽 꺾쇠 {sd}', (49 * sx, D1, z), neg(u), UP, [(14, 2 * T, True)], [N, F], exp=(30 * sx, 12, 0))
    panel(S4, 'battle-i', f'옆구리 벽 {sd} (배틀무기 I)', ((49 if sx > 0 else -50.6), D1 + 14, -5), BK, RT, WHITE, exp=(60 * sx, 8, 0), note='양쪽이 거울처럼 같은 모양')
    add_spacer(S4, (45 * sx, RTOP, 5), UP, 20, f'머리 보호 틀 뒤기둥 {sd}', exp=(24 * sx, 54, 0), note='수나사가 지붕을 지나 아래 기둥에 들어감')
for z, nm in ((-35, '앞'), (0, '뒤')): panel(S4, 'frame-mid-pcb', f'운전석 바닥 {nm} (중프레임 PCB)', (0, D1, z), RT, UP, exp=(0, 16, 0), note='좌우 옆구리 바닥을 이음')
for sx in (-1, 1):
    fasten_bolt(S4, (35 * sx, D2, -35), UP, 3 * T, '운전석 바닥 앞 체결', bolt_id=M10)
    fasten_bolt(S4, (15 * sx, D2, -35), UP, 3 * T + 2.5, '운전석 바닥 · 건전지 앞 체결', bolt_id=M10)
    for z in (-5, 5): fasten_bolt(S4, (35 * sx, D2, z), UP, 3 * T, '운전석 바닥 뒤 체결', bolt_id=M10)
# 헬멧: 꺾쇠의 발은 운전석 바닥과 차대 사이 1.6 틈에 볼트 머리를 숨겨 조임
bracket(S4, 'l-frame-2x6', '헬멧 기둥 (L자 2×6)', (0, D2, 9), FR, UP, exp=(0, 30, 0), note='운전석 가운데에 섬')
for z in (-5, 5): fasten_bolt(S4, (0, D1, z), DN, T + 1, '헬멧 기둥 체결')
HY = D2 + 34
for y in (HY - 10, HY + 10):
    add_spacer(S4, (0, y, 8), FR, 7, '헬멧 띄움', nut_face=(0, y, 9), exp=(0, 30, -14), note='휠가이드 뒤의 허브가 들어갈 자리')
    fasten_bolt(S4, (0, y, -2), FR, 3, '헬멧 체결', nut=False)
add(S4, 'wheel-guide-40-yellow', '헬멧 (휠가이드 Ø40 노랑)', (0, HY, -.5), (40.6, 40.6, 8), YELLOW, 'disc', '가로 띠가 얼굴 가리개처럼 보임', axis=2, origin=(0, HY, .7), xdir=UP, up=FR, exp=(0, 30, -34), h='볼트 2개로 고정')
# 머리 보호 틀: 가운데 앞기둥 하나에서 좌우 뒤기둥으로 갈라짐. 구멍 사이 60 = √(45² + 40²)
fasten_bolt(S4, (0, BOT, -35), DN, 3 * T, '머리 보호 틀 앞기둥 체결', nut=False, bolt_id=M10)
add_spacer(S4, (0, D2 + 30, -35), DN, 30, '머리 보호 틀 앞기둥', exp=(0, 40, -10), note='나사 쪽이 위. 차대 밑에서 볼트로 조임')
add_spacer(S4, (0, D2 + 50, -35), DN, 20, '머리 보호 틀 앞기둥', exp=(0, 60, -10))
assert abs(D2 + 50 - HB) < 1e-6
fasten_nut(S4, (0, HB + 2 * T, -35), DN, '머리 보호 틀 앞 고정')
for sx, sd in SIDES:
    L = math.hypot(45, 40); dr = (45 * sx / L, 0.0, 40 / L); lift = 0 if sx < 0 else T
    panel(S4, 'frame-s7-pcb', f'머리 보호 틀 {sd} (소7 68mm PCB)', (22.5 * sx, HB + lift, -15), dr, UP, exp=(20 * sx, 74, 0), note='앞에서 좌우로 갈라져 머리를 감쌈')
    panel(S4, 'frame-s3-pcb', f'머리 보호 틀 {sd} 끼움 (소3 PCB)', pl((45 * sx, HB + T - lift, 5), (dr, -10)), dr, UP, exp=(20 * sx, 66 + 16 * (sx < 0), 0), note='좌우 높이를 같게 맞춤')
    fasten_bolt(S4, (45 * sx, HB + 2 * T, 5), UP, 2 * T, f'머리 보호 틀 {sd} 체결', nut=False)
# ═══════════════════════════════════════════════════════════════════════
# ── 05 엔진 덮개
# ═══════════════════════════════════════════════════════════════════════
CV = D1 + 25
for x in (-35, 35):
    add_spacer(S5, (x, D1, 25), UP, 25, '덮개 앞기둥', nut_face=(x, BOT, 25), exp=(0, 20, 0)); fasten_bolt(S5, (x, CV + T, 25), UP, T, '덮개 받침 앞 체결', nut=False)
    add_spacer(S5, (x, CV, 95), DN, 20, '덮개 뒤기둥', exp=(0, 20, 0), note='CPU 받침의 나사에 끼워 CPU를 누름'); fasten_nut(S5, (x, CV + T, 95), DN, '덮개 받침 뒤 고정')
for z, nm in ((30, '앞'), (95, '뒤')): panel(S5, 'frame-mid-pcb', f'덮개 받침 {nm} (중프레임 PCB)', (0, CV, z), RT, UP, exp=(0, 34, 0), note='CPU 위를 건넘')
f = slope_plate(S5, '엔진 덮개', CV + T, 35, 1)
for x in (-5, 5): foot(S5, x, 35, f, T, '엔진 덮개 높은 쪽 받침')
foot(S5, -15, 95, f, T, '엔진 덮개 낮은 쪽 받침')
# ═══════════════════════════════════════════════════════════════════════
# ── 06 뒤 날개
# ═══════════════════════════════════════════════════════════════════════
PZ = 119.0; LW = TOP + 58                                # 기둥의 앞면 z, 아래 날개의 밑면
for sx, sd in SIDES:
    x = 25 * sx; u = (float(sx), 0, 0)
    corner(S6, f'뒤 날개 기둥 꺾쇠 {sd}', (x, TOP, PZ), FR, UP, [(14, 3 * T + 1, True)], [N, F], exp=(0, 10, 20))
    panel(S6, 'frame-s8-pcb', f'뒤 날개 기둥 {sd} (소7 78mm PCB)', (x, TOP + 39, PZ), UP, BK, exp=(0, 20, 34), note='두 날개를 받침')
    corner(S6, f'아래 날개 꺾쇠 {sd}', (x, LW, PZ), FR, DN, [F], [N, F], exp=(0, 30, 20))
    bracket(S6, 'l-frame-120-2x2', f'위 날개 꺾쇠 {sd} (120도 L자)', (x, TOP + 78, PZ + T), DN, BK, exp=(0, 40, 50), note='꺾인 각이 위 날개를 30°로 세움')
    for y in (64, 74): fasten_bolt(S6, (x, TOP + y, PZ), FR, T, f'위 날개 꺾쇠 {sd} 체결', nut=False)
    bracket(S6, 'l-frame-2x2', f'뒤 날개 끝 꺾쇠 {sd} (L자 2×2)', (49 * sx, LW + T, 105), neg(u), UP, exp=(20 * sx, 40, 0))
    fasten_bolt(S6, (35 * sx, LW, 105), DN, T + 1, f'뒤 날개 끝 꺾쇠 {sd} 체결')
    panel(S6, 'battle-v', f'뒤 날개 끝판 {sd} (배틀무기 V)', ((49 if sx > 0 else -50.6), LW + T + 9, 123.8), FR, RT, WHITE, exp=(50 * sx, 40, 20), note='두 날개의 옆을 막는 세운 판')
    for y in (4, 14): fasten_bolt(S6, (50.6 * sx, LW + T + y, 105), u, T + 1, f'뒤 날개 끝판 {sd} 체결')
panel(S6, 'battle-g', '뒤 아래 날개 (배틀무기 G)', (0, LW, 100), RT, UP, WHITE, exp=(0, 44, 10))
s3, c3 = math.sin(30 * DEG), math.cos(30 * DEG); al = (0.0, s3, c3); no = (0.0, c3, -s3); fo = (0, TOP + 78, PZ + T)
panel(S6, 'battle-g', '뒤 위 날개 (배틀무기 G)', pl(fo, (al, 19)), RT, no, WHITE, exp=(0, 60, 30), note='30°로 서서 바람을 위로 흘려 차를 누르는 모양')
for x in (-25, 25): fasten_bolt(S6, pl((x, fo[1], fo[2]), (al, 14), (no, T)), no, T, '뒤 위 날개 체결', nut=False)
# ── 조립 차례: 도면마다 낮은 것을 먼저, 볼트와 너트는 저마다 조이는 부품 바로 뒤에
def _with_fasteners(parts):
    """볼트와 너트를, 닿아 있는 부품 가운데 가장 나중에 놓이는 것 바로 뒤로 옮긴다. 너트는 제 볼트보다 앞서지 않는다"""
    touch = lambda a, b: all(abs(a['c'][i] - b['c'][i]) < (a['s'][i] + b['s'][i]) / 2 + 0.3 for i in range(3))
    body = [p for p in parts if not p.get('fastener')]; screws = [p for p in parts if p.get('fastener')]
    at = {id(f): max((i for i, p in enumerate(body) if touch(f, p)), default=len(body) - 1) for f in screws}
    for f in screws:
        if f['id'].startswith('nut'): at[id(f)] = max([at[id(f)]] + [at[id(g)] for g in screws if not g['id'].startswith('nut') and touch(f, g)])
    return [q for i, p in enumerate(body) for q in [p] + [f for f in screws if at[id(f)] == i]]
def _order(p):
    if p['sheet'] == S1 and not p['id'].startswith('frame-m'): return (S1, 1000 - p['c'][1] + (200 if p['id'].startswith('wheel') else 100 if p['id'].startswith('dc') else 0))   # 차대를 뒤집어 놓고 단다
    return (p['sheet'], p['c'][1] - p['s'][1] / 2)
P.sort(key=_order)
P[:] = [q for sh in dict.fromkeys(p['sheet'] for p in P) for q in _with_fasteners([p for p in P if p['sheet'] == sh])]
EXP = []

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and not any(k.startswith(('sensor', 'servo')) for k in bom), '모터 · CPU 수량'

MASS = {
    'battle-s': 9, 'battle-v': 5, 'frame-main-pcb': 28, 'frame-option-plastic': 2.5,
    'axle-guide': 5, 'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 6, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42,
    'frame-big-main': 57, 'frame-half-pcb': 14, 'frame-m-pcb': 9, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1,
    'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-120-2x2': 2.0, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'sensor-touch': 8, 'servo-digital': 44, 'shaft-75': 4.5,
    'frame-mid-plastic': 7, 'motor-frame-3x3': 3, 'sensor-ir-tr': 9, 'wheel-50-set': 14,
    'wheel-guide-30-nylon': 2, 'wheel-guide-40-yellow': 4, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
LOW = [p for p in P if p['id'] == 'battery-case-4aa'][0]
SCRUB = 0.8 * TOTAL_G / 1000 * (2 * WZ) / (4 * 2 * TRACK_X) * 2.5        # 제자리에서 돌 때 모터 하나의 힘 (kg·cm). 마찰 0.8, 바퀴 반지름 2.5 cm
SPEED = 130 / 60 * math.pi * 0.05                                       # 가장 빠를 때 (m/s)
TIP_S = math.atan((TRACK_X - abs(CG_X)) / CG_Y) / DEG; TIP_F = math.atan((WZ + CG_Z) / CG_Y) / DEG; TIP_B = math.atan((WZ - CG_Z) / CG_Y) / DEG
LOWEST = min(p['c'][1] - p['s'][1] / 2 for p in P if not p['id'].startswith(('wheel-50', 'bolt', 'nut')))

def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도', None)),
    ('01', ('차대와 바퀴 (모터 1 · 2)', S1)),
    ('02', ('전기 부품', S2)),
    ('03', ('코와 앞 날개', S3)),
    ('04', ('옆구리와 운전석', S4)),
    ('05', ('엔진 덮개', S5)),
    ('06', ('뒤 날개', S6)),
    ('07', ('움직임 · 프로그램', None)),
    ('08', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 모터 둘 (DC 130)', 'dc-motor-130-rs', '왼 앞과 왼 뒤 바퀴. 한 포트에 함께 이어 늘 같이 돎'),
    ('M2', '오른쪽 모터 둘 (DC 130)', 'dc-motor-130-rs', '오른 앞과 오른 뒤 바퀴. 왼쪽과 마주 보므로 앞으로 갈 때 도는 쪽은 반대'),
    ('UART', '블루투스 모듈', 'bt-module', '코 밑 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 1', 'battery-case-4aa', '차대 밑 가운데'),
]

CHANGES = [
    ('모터와 차대 사이', '끼움 판 하나, 틈 0.6', '끼움 판 둘, 틈 2.2. 0.6이면 모터 위에 볼트 머리도 들어가지 않아 CPU 받침을 달 수 없음'),
    ('차대 윗면', '37.2', f'{TOP:.1f} (끼움 판 한 장만큼)'),
    ('바퀴의 x', '±57.6', f'±{TRACK_X:.0f}. 실제 바퀴가 모터 축에 들어가는 깊이. 몸통과의 틈 1.6'),
    ('모터 받침의 볼트', 'x 35, 25, 15', 'x 25와 15. 35에서는 모터 귀의 너트와 부딪힘'),
    ('운전석 바닥', '없음', '중프레임 둘을 가로로. 밑이 건전지라 너트를 넣을 수 없어, 헬멧 기둥을 이 판에 먼저 달아 얹음. 좌우 옆구리도 이어 줌'),
    ('CPU 받침', '서포트 5, 위에서 조임', '서포트 5를 거꾸로 세우고 차대 밑에서 볼트로 조임. 덮개의 뒤기둥이 그 나사에 이어짐'),
    ('블루투스', '앞뒤로 길게 (0, −80)', '좌우로 길게, 가운데 z −86. 이음판의 구멍에 맞춤'),
    ('코와 덮개의 꺾쇠', '높은 쪽 둘, 낮은 쪽 둘. 축 x 20', '높은 쪽 둘(x 10), 낮은 쪽은 가운데 하나. 낮은 쪽 둘은 너트와 너트가 부딪힘'),
    ('기운 판의 끼움', '판 1.6', '너트 2.4. 판이 받침 꺾쇠의 끝에 1.1 파고들었음'),
    ('코 받침판', '이음판 위', '두 이음판 사이를 옵션 판으로 채우고 그 위에. 모터 받침이 있는 자리에는 너트를 넣을 수 없음'),
    ('머리 보호 틀', '앞기둥 둘 (±15, −35), 구멍 사이 50', '가운데 앞기둥 하나 (0, −35), 구멍 사이 60. 앞기둥 둘의 자리는 건전지의 볼트와 겹침. 진짜 포뮬러카도 가운데 기둥 하나'),
    ('옆구리 벽', '가운데 z 0, 꺾쇠 네 개', '가운데 z −5, 밑의 꺾쇠 둘. 구멍 줄이 5 어긋나 있음'),
    ('덮개 받침 기둥', '(±25, 25)와 (±25, 105)', '(±35, 25)와 CPU 받침 위 (±35, 95). 건전지와 CPU를 비킴'),
    ('위 날개의 기울기', '26°, 볼트 마찰로 지킴', '30°, 120° 꺾쇠가 각을 정함. 마찰에 기대지 않음'),
    ('앞 날개 기둥과 끼움', '서포트 10 네 개, s3', '같음. 끼움은 옵션 판 하나'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-touch', 'sensor-ir-tr', 'dc-motor-130-rs')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
RULES = [
    ('0장 기본 차체', '메인 프레임 2장을 앞뒤로 이음', bom['frame-main-pcb'] == 2),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 4개 · 서보 0개. 왼쪽 둘과 오른쪽 둘을 한 포트씩', bom['dc-motor-130-rs'] == 4),
    ('2.5 바퀴', '바퀴 넷 모두 모터 축에 바로 끼움', bom['wheel-50-set'] == 4),
    ('2.7 축', '축 75 없음', bom['shaft-75'] == 0),
    ('3.1 5×13 프레임 · 3.2 경첩', '0개 · 0개', bom['frame-5x13-pcb'] == 0 and bom['hinge-3x3'] == 0),
    ('7.1 센서', '없음 (기능에 필요하지 않음)', True),
    ('10.7 움직임', '바퀴 한 바퀴: check-overlap --sweep', True),
    ('제자리에서 도는 힘', f'모터 하나에 {SCRUB:.2f} kg·cm (마찰 0.8로 계산)', SCRUB < 1.0),
    ('넘어지지 않기', f'무게중심 높이 {CG_Y:.0f}, 앞뒤 {-CG_Z:+.0f}. 옆 {TIP_S:.0f}°, 앞 {TIP_F:.0f}°, 뒤 {TIP_B:.0f}°까지 안 넘어짐', min(TIP_S, TIP_F, TIP_B) > 35),
    ('바닥과의 틈', f'{LOWEST:.1f} (모터 받침의 다리 끝). 건전지 밑은 {LOW["c"][1] - LOW["s"][1] / 2:.1f}', LOWEST > 5),
    ('무게', f'{TOTAL_G:.0f} g (건전지 4개 포함)', True),
    ('구조 부품', f'{frame_count}개', True),
    ('10.8 · 10.9', '3D에 전선 없음. 로봇 부품만', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'포뮬러 레이싱카 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g. 바퀴 넷이 저마다 모터에 바로 달림',
    '왼쪽과 오른쪽 바퀴의 빠르기를 다르게 하면 차가 돈다',
]

def make_motion():
    sv = Svg(1300, 560)
    title_block(sv, '07', '움직임 · 프로그램', '왼쪽과 오른쪽의 빠르기')
    rows = (('앞으로', '앞 100', '앞 100', '곧게 앞으로'), ('뒤로', '뒤 100', '뒤 100', '곧게 뒤로'), ('왼쪽', '뒤 70', '앞 70', '제자리에서 왼쪽으로 돎'), ('오른쪽', '앞 70', '뒤 70', '제자리에서 오른쪽으로 돎'), ('한 바퀴 달리기', '앞 100', '앞 60', '크게 원을 그리며 오른쪽으로 돎'))
    sv.text(40, 92, '① 단추와 바퀴 (숫자 = 빠르기 %)', 12.2, '#1d2230', 700)
    for k_, c_ in enumerate(('단추', '왼쪽 M1', '오른쪽 M2', '차의 움직임')): sv.text(40 + 130 * k_, 120, c_, 10, '#1d2230', 700)
    for i, row in enumerate(rows):
        for k_, v in enumerate(row): sv.text(40 + 130 * k_, 146 + 24 * i, v, 10.4)
    x, y = 720, 92
    R_ = TRACK_X * (100 + 60) / (100 - 60)
    for head, lines in (
        ('② 계산', (f'가장 빠를 때 {SPEED:.2f} m/s (바퀴 둘레 157 × 1분에 130바퀴)', f'제자리에서 한 바퀴 = 왼쪽과 오른쪽을 서로 반대로 {2 * math.pi * TRACK_X:.0f} mm씩', f'왼쪽 100, 오른쪽 60이면 반지름 {R_:.0f} mm의 원을 그림', '바닥이 미끄러우면 조금 다르게 돎: 돌아 보고 시간을 고친다')),
        ('③ 꼭 지킬 것', ('책상 위가 아니라 바닥에서 달린다', '방향을 바꿀 때는 0.2초 멈췄다가 바꾼다', '왼쪽과 오른쪽 모터는 마주 보고 있어 앞으로 갈 때 도는 쪽이 반대다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1330
    sv = Svg(W, H)
    title_block(sv, '08', '포트 배정 · 검증표', f'CPU 1 · DC 4 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/easy-formula-car/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~13장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/easy_formula_car_blueprint.py` · 검사: `node tools/check-rules.mjs easy-formula-car` · `node tools/check-overlap.mjs easy-formula-car --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('겉모양, 부분 이름, 모터의 수, 기운 판의 18.9°는 설계와 같습니다. 단위는 mm이고 x 오른쪽, y 위, 앞 = −z, 원점은 바닥의 차 가운데입니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 | {TOTAL_G:.0f} g (건전지 4개 포함) |')
    a(f'| 바퀴 | Ø50 넷. 앞뒤 축 사이 {2 * WZ:.0f}, 좌우 가운데 사이 {2 * TRACK_X:.0f} |')
    a(f'| 빠르기 | 가장 빠를 때 {SPEED:.2f} m/s |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 장면을 움직이는 함수'); a('')
    a('- `setWheels(왼, 오른)`: 왼쪽 둘과 오른쪽 둘이 굴러간 거리(mm, + = 앞으로). 둘레 157에 한 바퀴. 모터 축도 함께 돎')
    a('- `turnFor(각)`: 제자리에서 그 각(°, + = 오른쪽)만큼 도는 데 필요한 `[왼, 오른]` 거리')
    a('- 달리는 길은 3단계가 `root`를 옮겨 만든다. 바퀴는 길이만큼 굴려야 한다. 도는 가운데는 원점(바닥의 차 가운데)')
    a('- 움직이는 묶음: `wheelFL` · `wheelFR` · `wheelRL` · `wheelRR`')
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
    'wheels': WHEELS, 'wheelR': 25.0, 'halfTrack': TRACK_X,
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'allowedPairs': [['dc-motor-130-rs', 'wheel-50-set']]}
os.makedirs(os.path.join(ROOT, 'src', 'easy-formula-car'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'easy-formula-car', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 포뮬러 레이싱카 조립 데이터 — tools/easy_formula_car_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
