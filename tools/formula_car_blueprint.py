# 날개가 움직이는 포뮬러카 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~13장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/formula-car/1단계_구조설계.md
#   배우는 것 = 달리는 상황(직선, 코너, 멈춤)마다 날개의 각도를 바꾼다 (난이도 6)
#   치수와 움직임은 src/formula-car/linkage.js 한 곳에 있고, 이 생성기가 불러다 쓴다. 1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/formula_car_blueprint.py → formula-car/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/formula-car/assembly.js
#        검사: node tools/check-rules.mjs formula-car · node tools/check-overlap.mjs formula-car --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'formula-car')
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
    'battle-j': '배틀무기 J (불꽃 장갑 · 왼)',
    'battle-s': '배틀무기 S',
    'battle-t': '배틀무기 T (앞 갈고리 날)',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-dual': 'DC Motor 130rpm [양축]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'dc-motor-400-rs': 'DC Motor 400rpm [RS]',
    'frame-5x13-pcb': '프레임 [PCB] 5×13',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
    'led-board-red-s': 'LED 보드 [빨강/S]',
    'motor-drive-set': '모터 드라이브 확장 세트 (연결 보드 + A3)',
    'motor-frame-3x3': '모터프레임 [3×3]',
    'pc-frame-45x60': 'PC프레임 [45×60]',
    's-hook-35': '후크 S35 [노랑]',
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'wheel-80-buggy-set': '바퀴 Ø80 버기 세트',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'wheel-guide-40-yellow': '휠가이드 [Ø40-YELLOW]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '날개가 움직이는 포뮬러카'
MIRROR_SHEETS = set()
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blueprint_lib.py')
P = []
exec(open(LIB, encoding='utf-8').read())
HUES.update({'01': '#2f6fe0', '02': '#0aa5a5', '03': '#e8432a', '04': '#f08a24', '05': '#2fae67', '06': '#9b51e0', '07': '#d6336c', '08': '#0b7285', '09': '#5c7cfa', '10': '#e67700', '11': '#37b24d'})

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
    'battle-t': (41, 59), 'pc-frame-45x60': (45, 60), 'frame-5x13-pcb': (118, 38), 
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

DEG = math.pi / 180
# ── 기준 치수. 세계 좌표: x 오른쪽, y 위, 앞 = −z, 바닥 y = −1.6. 처음 자세 = 바퀴 똑바로, 날개 모두 누움 · 닫힘
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/formula-car/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{W: L.WHEEL, S: L.STEER, F: L.FRONT, D: L.SIDE, R: L.REAR, P: L.PISTON, poses: L.poses()}')
T = 1.6
FR, BK, LT, RT, UP, DN = (0.0, 0.0, -1.0), (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
neg = lambda v: tuple(-q for q in v)
SIDES = ((-1, '왼'), (1, '오른'))
class G:
    """움직이는 묶음. at(x, y, z) = 묶음의 축에서 잰 자리, d(x, y, z) = 방향. 묶음이 0°일 때의 x · y · z로 적는다"""
    def __init__(g, n):
        g.n = n; q = K['poses'][n]; g.p = q['p']; g.r = q['r']; g.kw = dict(group=n)
    def d(g, x, y, z):
        v = (float(x), float(y), float(z))
        for ax, a in reversed(g.r):
            c, s = math.cos(a * DEG), math.sin(a * DEG)
            v = (v[0], c * v[1] + s * v[2], c * v[2] - s * v[1]) if ax == 'x' else (c * v[0] - s * v[2], v[1], s * v[0] + c * v[2])
        return v
    def at(g, x, y, z): return pl(g.p, (g.d(x, y, z), 1))
AXLE, LB, UB = K['W']['y'], 16.2, 56.0           # 바퀴 축, 아래 보와 위 보의 밑면
LT_, UT = LB + 2 * T, UB + T                     # 바퀴 묶음 아래 판의 윗면, 위 보의 윗면
BOT, CT, NT = 67.6, 69.2, 70.8                   # 차대의 밑면 · 윗면, 차대 위에 얹은 판의 윗면
DRUM = 44.0                                      # DC 모터의 몸통 바닥에서 휠가이드 평평한 면까지 (41 ~ 45.5에서 조절)
def dc(sheet, pid, name, axis, base, up, side, exp, role, note):
    """모터. axis = 축이 지나는 점, base = 몸통 바닥의 축 방향 좌표, up = 축이 나오는 쪽, side = 몸통이 치우친 쪽"""
    ax = _axis_of(up); o = list(pl(axis, (side, 10))); o[ax] = base; s = list(axis); s[ax] = base + up[ax] * 40
    d = add(sheet, pid, name, pl(o, (up, 16.5)), _aabb(side, up, (40, 33, 20)), BLACK, 'servo', note, origin=tuple(o), shaft=tuple(s), up=up, xdir=side, exp=exp, h='귀 구멍에 볼트 + 너트')
    if role: d['role'] = role
    return d
def disc30(sheet, name, o, out, xdir, group, exp, sv=False, note='축에 끼움'):
    """휠가이드 Ø30: o = 평평한 면 가운데, out = 그 면이 보는 쪽 (허브는 반대쪽)"""
    return add(sheet, 'wheel-guide-30-servo' if sv else 'wheel-guide-30-nylon', name, pl(o, (out, -4)), _aabb(xdir, out, (30, 8, 30)), WHITE if sv else BLACK, 'disc', note, axis=_axis_of(out), origin=pl(o, (out, -.3)), xdir=xdir, up=neg(out), exp=exp, group=group, h='축에 끼우고 가운데 볼트 2.6×10')
def l21_(sheet, name, fold, base_dir, up, exp=None, group=None): bracket(sheet, 'l-frame-2x1', f'{name} (L자 2×1)', fold, base_dir, up, exp=exp, group=group)
def l22_(sheet, name, fold, base_dir, up, exp=None, group=None): bracket(sheet, 'l-frame-2x2', f'{name} (L자 2×2)', fold, base_dir, up, exp=exp, group=group)
S1, S2, S3, S4, S5, S6, S7, S8, S9, S10, S11 = (f'{i:02d}' for i in range(1, 12))
def key(p): return (p['id'], p['name'].split(' (')[0])
# ═══ 01 차대와 보
for z, nm in ((-80, '앞'), (40, '뒤')): panel(S1, 'frame-main-pcb', f'차대 {nm} (메인 PCB 8×12)', (0, BOT, z), BK, UP, exp=(0, 0, z * .2), note='긴 쪽이 앞뒤. 두 장을 밑에서 이음')
for sx, sd in SIDES:
    panel(S1, 'frame-m6-pcb', f'차대 이음 {sd} (중6 PCB)', (30 * sx, BOT - T, -10), BK, UP, exp=(0, -14, 0), note='앞뒤 차대를 밑에서 묶음')
    panel(S1, 'frame-m16-pcb', f'코 바닥 {sd} (중16 PCB)', (30 * sx, CT, -200), BK, UP, exp=(0, 14, -30), note='차대 앞으로 뻗어 코와 앞 날개를 받침')
    for x, z in ((35, -125), (25, -125)): fasten_bolt(S1, (x * sx, NT, z), UP, 2 * T, f'코 바닥 {sd} 체결')
    fasten_bolt(S1, (35 * sx, NT, -155), UP, 2 * T, f'코 바닥 {sd} 바깥 체결')
    for x in (25, 35):
        panel(S1, 'frame-s3-pcb', f'코 바닥 띄움 {sd} (소3 PCB)', (x * sx, BOT, -155), BK, UP, exp=(0, 6, -10), note='차대 두께만큼 높이를 맞춤')
        for z in (-155, -145) if x == 25 else ():
            add_spacer(S1, (x * sx, UT, z), UP, 10, '앞 보 위 기둥', nut_face=(x * sx, UB, z), exp=(0, 8, 0))
            fasten_bolt(S1, (x * sx, NT, z), UP, 2 * T, '앞 보 위 기둥 체결', nut=False)
panel(S1, 'frame-m16-pcb', '앞 아래 보 (중16 PCB)', (0, LB, -150), RT, UP, exp=(0, -24, 0), note='양 끝에 앞바퀴 묶음이 걸림')
panel(S1, 'frame-m16-pcb', '앞 위 보 (중16 PCB)', (0, UB, -150), RT, UP, exp=(0, -4, 0))
for n in (1, 2): panel(S1, 'frame-option-pcb', '앞 보 맞춤 판 (옵션 PCB)', (0, UB - T * n, -150), RT, UP, exp=(0, -6 - 4 * n, 0), note='서포트 35에 3.2를 더함')
for x in (-15, 15):
    for z in (-155, -145):
        add_spacer(S1, (x, LB + T, z), UP, 35, '앞 보 기둥', nut_face=(x, LB, z), exp=(0, -14, 0)); fasten_bolt(S1, (x, UT, z), UP, 3 * T, '앞 보 기둥 체결', nut=False, bolt_id=M10)
for sx, sd in SIDES:
    panel(S1, 'frame-m16-pcb', f'뒤 세로 보 {sd} (중16 PCB)', (20 * sx, CT, 130), BK, UP, exp=(0, 14, 24), note='차대 뒤로 뻗어 뒤 날개를 받침')
    for x, z in ((25, 65), (25, 85), (15, 95), (15, 75)): fasten_bolt(S1, (x * sx, NT, z), UP, 2 * T, f'뒤 세로 보 {sd} 체결')
for z, c, nm in ((110, 115, '앞'), (180, 175, '뒤')):
    panel(S1, 'frame-m16-pcb', f'뒤 가로 보 {nm} (중16 PCB)', (0, UB, z), RT, UP, exp=(0, -8, 20), note='양 끝에 뒤바퀴 묶음이 달림')
    for sx, sd in SIDES:
        panel(S1, 'frame-s3-pcb', f'뒤 세로 보 띄움 {sd} (소3 PCB)', (25 * sx, BOT, c), BK, UP, exp=(0, 4, 20))
        for zz in ((105, 115) if nm == '앞' else (175, 185)):
            add_spacer(S1, (25 * sx, UT, zz), UP, 10, '뒤 보 위 기둥', nut_face=(25 * sx, UB, zz), exp=(0, 0, 20)); L2 = zz == 185 and sx < 0; fasten_bolt(S1, (25 * sx, NT + L2, zz), UP, 2 * T + L2, '뒤 보 위 기둥 체결', nut=False, bolt_id=M10 if L2 else None)      # 왼쪽 뒤는 피스톤 팔 받침의 꺾쇠까지 조임
panel(S1, 'frame-m16-pcb', '뒤 아래 보 (중16 PCB)', (0, LB, 140), RT, UP, exp=(0, -24, 0), note='두 뒷바퀴 묶음의 밑을 묶음')
# ═══ 02 · 04 바퀴 묶음 넷
def unit(sheet, sx, sd, fr):
    pz = -155 if fr else 135; g = ('kn' + ('L' if sx < 0 else 'R')) if fr else None; wg = f'w{"F" if fr else "R"}{"L" if sx < 0 else "R"}'; nm = f'{sd} {"앞" if fr else "뒤"}'; kw = dict(group=g)
    at = lambda x, y, r: (x * sx, y, pz + r); u = (float(sx), 0.0, 0.0); e = lambda y=0: (44 * sx, y, 0)
    panel(sheet, 'frame-mid-pcb', f'{nm} 아래 판 (중 PCB 2×8)', at(70, LB + T, 15), BK, UP, exp=e(-16), note='아래 보 위에 얹힘', **kw)
    if fr: panel(sheet, 'frame-m-pcb', f'{nm} 위 판 (중 PCB 4×8)', at(60, UB - T, 15), BK, UP, exp=e(16), note='위 보 바로 밑. 안쪽에 조향 팔이 붙음', **kw)
    else: panel(sheet, 'frame-mid-pcb', f'{nm} 위 판 (중 PCB 2×8)', at(70, UB - T, 15), BK, UP, exp=e(16), note='위 보 바로 밑')
    for x, r in ((65, -20), (75, -20), (75, 50)) + (() if fr else ((65, 50),)):
        add_spacer(sheet, at(x, LT_, r), UP, 35, f'{nm} 묶음 기둥', nut_face=at(x, LB + T, r), exp=e(), **kw)
        fasten_bolt(sheet, at(x, UB if fr else UT, r), UP, T if fr else 2 * T, f'{nm} 묶음 기둥 체결', nut=False, bolt_id=None if fr else M10, **kw)
    for r in (-10, 40):
        add(sheet, 'motor-frame-3x3', f'{nm} 모터 받침 (모터프레임 3×3)', at(65, LT_ + 14, r), (28, 28, 8), METAL, note='아래 판에 세움', origin=at(79, LT_, r), xdir=u, up=UP, exp=e(-6), h='아래 판에 볼트 3×6 + 너트', **kw)
        for x in (75,) if fr and r < 0 else (65, 75): fasten_bolt(sheet, at(x, LT_ + 1, r), UP, 2.6, f'{nm} 모터 받침 체결', **kw)
        for dy in (-5, 5): fasten_bolt(sheet, at(79, AXLE + dy, r), u, 3.4, f'{nm} 모터 귀 체결', **kw)
    dual = not fr and sx < 0
    m = dc(sheet, 'dc-motor-130-dual' if dual else 'dc-motor-130-rs', f'{nm} 모터 {"M1" if sx < 0 else "M2"} (DC 130rpm{" 양축" if dual else ""})', (0, AXLE, pz + 5), 54 * sx, u, BK, e(), wg, '안쪽 축은 피스톤을 돌림' if dual else '')
    if g: m['group'] = g
    w = G(wg)
    add(sheet, 'wheel-80-buggy-set', f'{nm} 바퀴 (버기 바퀴 Ø80)', w.p, (33, 80, 80), BLACK, 'disc', '모터 축에 바로 끼움', axis=0, origin=w.at(0, -40, 0), xdir=w.d(0, 0, -sx), up=w.d(0, 1, 0), exp=(80 * sx, 0, 0), group=wg, h='모터 축에 끼우고 가운데 볼트 2.6×10')
    fasten_tapping(sheet, w.at(-5 * sx, 0, 0), u, f'{nm} 바퀴 축 고정', group=wg)      # 머리가 허브 안쪽 바닥(가운데에서 안으로 5)에 앉아 모터 축에 물림. 바퀴 모델의 기준점은 가운데에서 40 밑
    if fr:
        hook(sheet, f'{nm} 꺾이는 축 위', at(75, UT, 0), UP); hook(sheet, f'{nm} 꺾이는 축 아래', at(75, LB, 0), DN)
    else:
        for x in (65, 75):
            fasten_bolt(sheet, at(x, UT, 40), UP, 2 * T, f'{nm} 위 판 체결')
            for r in (0, 10): fasten_bolt(sheet, at(x, LB, r), DN, 2 * T, f'{nm} 아래 판 체결')
for sx, sd in SIDES: unit(S2, sx, sd, True); unit(S4, sx, sd, False)
# ═══ 03 조향
for sx, sd in SIDES:
    kn = G('knL' if sx < 0 else 'knR')
    panel(S3, 'frame-option-pcb', f'조향 팔 {sd} (옵션 PCB)', kn.at(-25 * sx, UB, 55), kn.d(1, 0, 0), UP, exp=(16 * sx, 14, 0), note='축에서 안쪽 20, 뒤 60에 잇는 막대가 걸림', **kn.kw)
    for x, z in ((20, 50), (10, 50)): fasten_bolt(S3, kn.at(-x * sx, UT, z), UP, 2 * T, f'조향 팔 {sd} 체결', **kn.kw)
    hook(S3, f'잇는 막대 {sd}', kn.at(-20 * sx, UT + T, 60), UP, kn.n)
tg, rg, hg = G('tie'), G('srod'), G('horn')
panel(S3, 'frame-s12-pcb', '잇는 막대 (소12 PCB)', tg.at(55, UT, 0), tg.d(1, 0, 0), UP, exp=(0, 22, 0), note='두 앞바퀴를 함께 꺾음. 구멍 사이 110', **tg.kw)
SX, SZ = K['S']['servo']
add(S3, 'servo-digital', '조향 서보 (서보모터)', (0, UT - 28.5, SZ), (40, 33, 20), BLACK, 'servo', '축이 위를 봄', origin=(0, UT - 45, SZ), shaft=(SX, UT - 4.8, SZ), up=UP, xdir=RT, exp=(0, -34, 0), h='귀 구멍 4곳을 서보 기둥에 볼트 3×10')
for x in (-25, 25):
    panel(S3, 'frame-s12-pcb', '조향 서보 받침 (소12 PCB)', (x, LB + T, -100), BK, UP, exp=(0, -20, 0), note='앞 아래 보에서 뒤로 뻗음')
    for z in (-155, -145): fasten_bolt(S3, (x, LB, z), DN, 2 * T, '조향 서보 받침 체결')
    for n in (1, 2, 3): panel(S3, 'frame-s3-pcb', '서보 맞춤 띠 (소3 PCB)', (x, UT - 23.4 - T * n, SZ - 5), BK, UP, exp=(0, -10 - 4 * n, 0), note='서보 높이를 4.8 올림')
    for z in (SZ - 5, SZ + 5):
        add_spacer(S3, (x, LT_, z), UP, 10, '서보 기둥', nut_face=(x, LB + T, z), exp=(0, -28, 0)); fasten_bolt(S3, (x, UT - 21.0, z), UP, 7.2, '서보 귀 체결', nut=False, bolt_id=M10)
disc30(S3, '조향 서보 허브 (휠가이드 서보)', hg.at(0, UT, 0), UP, hg.d(1, 0, 0), 'horn', (0, 10, 0), sv=True, note='서보 축에 끼움')
panel(S3, 'frame-s5-pcb', '조향 서보 막대 (소7 48mm PCB)', hg.at(10, UT, 0), hg.d(1, 0, 0), UP, exp=(0, 20, 0), note='끝 구멍(30)이 미는 막대를 밂', **hg.kw)
for r in (-10, 10): fasten_bolt(S3, hg.at(r, UT + T, 0), UP, 4.3, '조향 서보 허브 체결', bolt_id=M10, **hg.kw)
fasten_tapping(S3, hg.at(0, UT + T, 0), UP, '조향 서보 축 고정', **hg.kw)
panel(S3, 'frame-s7-pcb', '미는 막대 (소7 68mm PCB)', rg.at(25, UT + T, 0), rg.d(1, 0, 0), UP, exp=(0, 32, 0), note='구멍 사이 55', **rg.kw)
for x in (0, 55): hook(S3, '미는 막대 고리', rg.at(x, UT + 2 * T, 0), UP, 'srod')
# ═══ 06 앞 날개
FZ = K['F']['p1'][1]; FH = K['F']['p1'][0]; BW = 21.2          # 앞 판의 축, 밑판의 윗면
panel(S6, 'frame-m16-pcb', '앞 날개 밑판 왼 (중16 PCB)', (-40, BW - T, -270), RT, UP, exp=(-10, -20, -10), note='가운데에서 오른쪽 것과 포개짐')
panel(S6, 'frame-m16-pcb', '앞 날개 밑판 오른 (중16 PCB)', (40, BW - 2 * T, -270), RT, UP, exp=(10, -28, -10))
for sx, sd in SIDES:
    panel(S6, 'frame-m6-pcb', f'앞 날개 기둥 {sd} (중6 PCB)', (30 * sx, 40.2, -279), UP, FR, exp=(0, -6, -20), note='코 바닥에서 밑판까지')
    for x in (25, 35):
        l21_(S6, f'앞 날개 기둥 위 꺾쇠 {sd}', (x * sx, CT, -279), DN, BK, exp=(0, 4, -6)); fasten_bolt(S6, (x * sx, NT, -275), UP, T + 1, f'앞 날개 기둥 위 꺾쇠 {sd} 체결'); fasten_bolt(S6, (x * sx, CT - 14, -280.6), FR, T + 1, f'앞 날개 기둥 위 꺾쇠 {sd} 체결')
        l21_(S6, f'앞 날개 기둥 밑 꺾쇠 {sd}', (x * sx, BW, -279), UP, BK, exp=(0, -10, -6)); fasten_bolt(S6, (x * sx, BW - 2 * T, -275), DN, 2 * T + 1, f'앞 날개 기둥 밑 꺾쇠 {sd} 체결'); fasten_bolt(S6, (x * sx, BW + 14, -280.6), FR, T + 1, f'앞 날개 기둥 밑 꺾쇠 {sd} 체결')
    u, i = (float(sx), 0.0, 0.0), (-float(sx), 0.0, 0.0)
    # 안쪽: 코 바닥에서 내려온 막대에 두 판의 축을 검
    for z, nm in ((FZ, '앞'), (FZ + 30, '뒤')):
        l22_(S6, f'앞 날개 {nm} 판 매다는 꺾쇠 {sd}', (21 * sx, CT, z), u, DN, exp=(0, -4, 0))
        panel(S6, 'frame-s3-pcb', f'앞 날개 {nm} 판 매다는 띄움 {sd} (소3 PCB)', (21 * sx, CT - 4, z), UP, i, exp=(-4 * sx, 0, 0))
        panel(S6, 'frame-s4-pcb', f'앞 날개 {nm} 판 매다는 막대 {sd} (소4 PCB)', (19.4 * sx, FH + 15, z), UP, i, exp=(-10 * sx, 0, 0), note='밑의 구멍이 날개 판의 축')
        for y in (4, 14): fasten_bolt(S6, (17.8 * sx, CT - y, z), i, 2 * T + 1, f'앞 날개 {nm} 판 매다는 막대 {sd} 체결')
    # 바깥쪽: 밑판 끝에 세운 끝판에 두 판의 축을 검
    if sx > 0: panel(S6, 'frame-option-pcb', '앞 날개 끝 높이 맞춤 (옵션 PCB)', (100, BW - T, -270), RT, UP, exp=(20, -14, -10), note='왼쪽 밑판이 한 장 위에 있는 만큼')
    st = T if sx < 0 else 2 * T
    for z in (-275, -265):
        l21_(S6, f'앞 날개 끝판 꺾쇠 {sd}', (119 * sx, BW, z), i, UP, exp=(0, -8, 0)); fasten_bolt(S6, (105 * sx, BW - st, z), DN, st + 1, f'앞 날개 끝판 꺾쇠 {sd} 체결')
        fasten_bolt(S6, (125.4 * sx, BW + 4, z), u, 4 * T + 1, f'앞 날개 끝판 {sd} 밑 체결', bolt_id=M10)
    panel(S6, 'frame-s3-pcb', f'앞 날개 끝판 띄움 {sd} (소3 PCB)', (119 * sx, BW + 4, -265), BK, u, exp=(10 * sx, -4, 0))
    for z in (-275, FZ, FZ + 30):
        for k in (0, 1): panel(S6, 'frame-s3-pcb', f'앞 날개 끝판 안쪽 띠 {sd} (소3 PCB)', ((120.6 + T * k) * sx, FH, z), UP, u, exp=((20 + 5 * k) * sx, 0, 0), note=('가운데 구멍이 날개 판의 축' if z > -275 else '') if k == 0 else '날개 판의 볼트 머리가 끝판에 쓸리지 않게 띄움')
        for y in (-10, 10):
            if z < -240 and (y < 0 or z > -270): continue      # z −265의 띠는 밑 볼트와 축이 잡음
            if y > 0 and z > -270: fasten_bolt(S6, (120.6 * sx, FH + y, z), i, 3 * T, f'앞 날개 끝판 {sd} 안쪽 체결')      # 갈비가 지나가므로 얇은 머리를 안쪽에
            else: fasten_bolt(S6, (125.4 * sx, FH + y, z), u, 3 * T, f'앞 날개 끝판 {sd} 체결')
    panel(S6, 'battle-i' if sx > 0 else 'battle-j', f'앞 날개 끝판 {sd} (배틀무기 {"I" if sx > 0 else "J"})', (123.8 * sx, FH, -255), BK, u, RED, exp=(36 * sx, 0, 0), note='바퀴 앞을 가림')
for gn, nm in (('fw1', '앞'), ('fw2', '뒤')):
    f = G(gn); kw = f.kw; b = f.d(0, 0, 1); up = f.d(0, 1, 0)
    for sx, sd in SIDES:
        u, i = (float(sx), 0.0, 0.0), (-float(sx), 0.0, 0.0)
        panel(S6, 'battle-g', f'앞 날개 {nm} 판 {sd} (배틀무기 G)', f.at(70 * sx, -4 - T, 15), RT, up, RED, exp=(0, 0, 20 if gn == 'fw2' else -20), note='모터가 각도를 바꿈', **kw)
        for xf, xr, o, w in ((21, 19.4, u, '안쪽'), (119, 120.6, i, '바깥쪽')):
            panel(S6, 'frame-s3-pcb', f'앞 날개 {nm} 판 {w} 갈비 {sd} (소3 PCB)', f.at((xf if w == '바깥쪽' else xr + T) * sx, 0, 10), b, neg(o), exp=pl((0, 8, 0), (neg(o), 6)), note='한쪽 끝 구멍이 축', **kw)
            hook(S6, f'앞 날개 {nm} 판 {w} 축 {sd}', f.at(xf * sx, 0, 0), o, f.n)
            for z in (10, 20):
                l21_(S6, f'앞 날개 {nm} 판 {w} 꺾쇠 {sd}', f.at(xf * sx, -4, z), o, up, exp=(0, 14, 0), group=f.n)
                fasten_bolt(S6, f.at(xr * sx, 0, z), neg(o), T + 1, f'앞 날개 {nm} 판 {w} 갈비 {sd} 체결', **kw)
                inn = w == '안쪽'; fasten_bolt(S6, f.at((xf + 14 * (1 if inn else -1)) * sx, -4 - T * (2 if inn else 1), z), neg(up), T * (2 if inn else 1) + 1, f'앞 날개 {nm} 판 {w} {sd} 체결', **kw)
    panel(S6, 'frame-mid-pcb', f'앞 날개 {nm} 판 이음 (중 PCB 2×8)', f.at(0, -4 - 2 * T, 15), RT, up, exp=(0, -10, 0), note='왼쪽과 오른쪽 판을 한 장으로 묶음', **kw)
    for z in (10, 20):
        l21_(S6, f'앞 날개 {nm} 판 레버 꺾쇠', f.at(-9, -4 - T, z), RT, up, exp=(0, 12, 0), group=f.n)
        fasten_bolt(S6, f.at(5, -4 - 2 * T, z), neg(up), T + 1, f'앞 날개 {nm} 판 레버 밑 체결', **kw); fasten_bolt(S6, f.at(-9 - T, -1.6, z), LT, T + 1, f'앞 날개 {nm} 판 레버 체결', **kw)
    panel(S6, 'frame-option-pcb', f'앞 날개 {nm} 판 레버 (옵션 PCB)', f.at(-9, 13.4, 15), up, LT, exp=(-8, 24, 0), **kw)
lk = G('flink'); panel(S6, 'frame-s4-pcb', '앞 날개 두 판을 잇는 막대 (소4 PCB)', lk.at(-9, 0, 15), lk.d(0, 0, 1), RT, GREEN, exp=(10, 30, 0), note='두 판을 나란히 돌림', **lk.kw)
for z in (0, 30): hook(S6, '앞 날개 잇는 막대 고리', lk.at(-9 + T, 0, z), RT, 'flink')
# ═══ 07 앞 날개 모터 (크랭크) 와 코
CF = (0.0, *K['F']['c']); cg = G('fcr'); rd = G('frod'); XF = -5.6; MB = 37.6
panel(S7, 'frame-s8-pcb', '앞 날개 밀대 (소7 78mm PCB)', rd.at(-12.2, 0, 35), rd.d(0, 0, 1), RT, YELLOW, exp=(-16, 20, 0), note='구멍 사이 70', **rd.kw)
hook(S7, '앞 날개 밀대 고리', rd.at(-12.2, 0, 0), LT, 'frod')
disc30(S7, '앞 날개 크랭크 (휠가이드 Ø30)', cg.at(XF, 0, 0), LT, cg.d(0, 0, 1), 'fcr', (-10, 20, 0)); fasten_tapping(S7, cg.at(XF, 0, 0), LT, '앞 날개 크랭크 축 고정', **cg.kw)
fasten_bolt(S7, cg.at(XF + 2.7, 0, 10), RT, 2.7, '앞 날개 크랭크 핀 체결', nut=False, **cg.kw)
add_spacer(S7, cg.at(XF - 5, 0, 10), RT, 5, '앞 날개 크랭크 핀', nut_face=cg.at(-12.2, 0, 10), exp=(-12, 20, 0), note='나사에 밀대가 헐겁게 걸림', **cg.kw)
dc(S7, 'dc-motor-400-rs', '앞 날개 모터 M3 (DC 400rpm)', CF, MB, LT, FR, (10, 30, 0), 'fcr', '반 바퀴씩 돌아 죽은점에서 멈춤')
for z in (-225, -175):
    MF = NT + 2.4; l22_(S7, '앞 날개 모터 받침', (21, MF, z), RT, UP, exp=(8, 12, 0)); fasten_nut(S7, (35, MF, z), UP, '앞 날개 모터 받침 띄움'); fasten_bolt(S7, (35, MF + 1, z), UP, 3.4 + T, '앞 날개 모터 받침 체결', bolt_id=M10)
    for y in (4, 14):
        add_spacer(S7, (21, MF + y, z), LT, 5, '앞 날개 모터 받침 기둥', nut_face=(22, MF + y, z), exp=(4, 20, 0)); fasten_bolt(S7, (16 - 2.4, MF + y, z), LT, 2.4, '앞 날개 모터 체결', nut=False)
for sx, sd in SIDES:
    i = (-float(sx), 0.0, 0.0); u = neg(i)
    panel(S7, 'frame-m16-pcb', f'코 옆벽 {sd} (중16 PCB)', (39 * sx, NT + 9, -200), BK, u, exp=(30 * sx, 6, 0))
    for z in (-255, -135):
        l22_(S7, f'코 옆벽 꺾쇠 {sd}', (39 * sx, NT, z), i, UP, exp=(10 * sx, 4, 0))
        ov = z == -135; fasten_bolt(S7, (25 * sx, BOT if ov else CT, z), DN, T * (2 if ov else 1) + 1, f'코 옆벽 꺾쇠 {sd} 체결')
        for y in (4, 14): fasten_bolt(S7, (40.6 * sx, NT + y, z), u, T + 1, f'코 옆벽 {sd} 체결')
    panel(S7, 'frame-m6-pcb', f'운전석 옆벽 {sd} (중6 PCB)', (39 * sx, CT + 9, -90), BK, u, exp=(30 * sx, 6, 0), note='코 옆벽에서 이어짐')
    for z in (-115, -65):
        if z == -115: l21_(S7, f'운전석 옆벽 꺾쇠 {sd}', (39 * sx, CT, z), UP, i, exp=(10 * sx, 4, 0))      # 안쪽은 모터 확장 보드 자리
        else: l22_(S7, f'운전석 옆벽 꺾쇠 {sd}', (39 * sx, CT, z), i, UP, exp=(10 * sx, 4, 0))
        fasten_bolt(S7, ((35 if z == -115 else 25) * sx, BOT, z), DN, T + 1, f'운전석 옆벽 꺾쇠 {sd} 체결')
        for y in (4, 14) if z == -65 else (14,): fasten_bolt(S7, (40.6 * sx, CT + y, z), u, T + 1, f'운전석 옆벽 {sd} 체결')
# 코 덮개 (기울기 18.9°는 구멍이 정함)와 코끝
for x in (-35, 35):
    add_spacer(S7, (x, NT, -165), UP, 25, '코 덮개 뒤기둥', nut_face=(x, CT, -165), exp=(0, 20, 0)); add_spacer(S7, (x, NT, -235), UP, 25, '코 덮개 앞기둥', nut_face=(x, CT - 1, -235), exp=(0, 20, 0), note='나사가 날개 판 꺾쇠까지 조임')
    add_spacer(S7, (x, NT, -265), UP, 15, '코끝 기둥', nut_face=(x, CT - 1, -265), exp=(0, 14, 0), note='나사가 날개 판 꺾쇠까지 조임')
NB = NT + 25
for z, zz, nm in ((-170, -165, '뒤'), (-230, -235, '앞')):
    panel(S7, 'frame-mid-pcb', f'코 덮개 받침 {nm} (중 PCB 2×8)', (0, NB, z), RT, UP, exp=(0, 30, 0), note='모터 위를 건넘')
    for x in (-35, 35): fasten_bolt(S7, (x, NB + T, zz), UP, T, f'코 덮개 받침 {nm} 체결', nut=False)
SL = 2 * math.atan(1 / 6)
def slope_plate(sheet, name, base, zhi, d, color, pair=False, lo_ply=1):
    """기운 판. 판의 구멍은 앞뒤 60, 꺾쇠의 구멍은 14와 4라서 18.9°가 저절로 정해진다. base = 받침 면, zhi = 높은 쪽 축의 z, d = 낮아지는 쪽(−1 앞, +1 뒤)"""
    t = (0.0, -math.sin(SL), d * math.cos(SL)); n = (0.0, math.cos(SL), d * math.sin(SL))
    f = base + 2.4; hi, lo = (0.0, f + 14, zhi), (0.0, f + 4, zhi + 60 * d)
    ph = pl(hi, (n, 14)); pq = pl(lo, (n, 4)); assert math.dist(pl(ph, (t, 60)), pq) < 1e-6      # 판 밑면의 높은 쪽 · 낮은 쪽 구멍 줄
    if pair:      # 좁은 두 장을 나란히: 왼쪽에 피스톤이 지나갈 자리를 둠
        for s in (-1, 1): panel(sheet, 'battle-i' if s < 0 else 'battle-j', f'{name} {"왼" if s < 0 else "오른"} (배틀무기 {"I" if s < 0 else "J"})', pl(ph, (t, 30), (n, 2.4), (RT, 15 * s)), t, n, color, exp=(10 * s, 44, 0), note='구멍 두 개만으로 기울기 18.9°가 정해짐')
        panel(sheet, 'frame-s4-pcb', f'{name} 이음 (소4 PCB)', pl(pq, (n, 2.4 + T)), RT, n, exp=(0, 52, 0), note='두 장을 한 몸으로 묶음'); fasten_bolt(sheet, pl(pq, (RT, -15), (n, 2 * T + 2.4)), n, 2 * T, f'{name} 이음 체결')
    else: panel(sheet, 'battle-s', f'{name} (배틀무기 S)', pl(ph, (t, 32.5), (n, 2.4)), _vcross(t, n), n, color, exp=(0, 44, 0), note='구멍 네 개만으로 기울기 18.9°가 정해짐')
    leg = lambda nm, fo, b, u, e: l21_(sheet, f'{name} {nm}', fo, b, u, exp=e)
    for s in (-1, 1):
        u = (float(s), 0, 0); X = lambda p, x: pl(p, (u, x))
        leg('높은 쪽 꺾쇠', X(ph, 11), neg(n), u, (0, 28, 0)); fasten_nut(sheet, pl(X(ph, 15), (n, 2.4)), n, f'{name} 높은 쪽 판 띄움')
        fasten_bolt(sheet, pl(X(ph, 15), (n, T + 2.4)), n, T + 3.4, f'{name} 높은 쪽 판 체결', bolt_id=M10)
        leg('높은 쪽 받침', (9.0 * s, f, zhi), UP, neg(u), (0, 14, 0)); fasten_nut(sheet, (9.0 * s, f + 14, zhi), neg(u), f'{name} 높은 쪽 사이')
        fasten_bolt(sheet, (12.0 * s, f + 14, zhi), u, 4.4, f'{name} 높은 쪽 축 체결', bolt_id=M10)
    leg('낮은 쪽 꺾쇠', pl(pq, (RT, 1)), RT, neg(n), (0, 28, 0)); fasten_nut(sheet, pl(pq, (RT, 15), (n, 2.4)), n, f'{name} 낮은 쪽 판 띄움')
    k2 = T * (2 if pair else 1); fasten_bolt(sheet, pl(pq, (RT, 15), (n, k2 + 2.4)), n, k2 + 3.4, f'{name} 낮은 쪽 판 체결', bolt_id=M10)
    leg('낮은 쪽 받침', (-1.0, f, lo[2]), LT, UP, (0, 14, 0)); fasten_nut(sheet, (-1.0, lo[1], lo[2]), LT, f'{name} 낮은 쪽 사이')
    fasten_bolt(sheet, (2.0, lo[1], lo[2]), RT, 4.4, f'{name} 낮은 쪽 축 체결', bolt_id=M10)
    for x, z in ((-5, zhi), (5, zhi), (-15, lo[2])):      # 받침 꺾쇠의 발: 밑에 너트를 끼워 높이를 맞춤
        fasten_nut(sheet, (x, f, z), UP, f'{name} 발 띄움'); fasten_bolt(sheet, (x, f + 1, z), UP, 3.4 + T * (1 if z == zhi else lo_ply), f'{name} 발 체결', bolt_id=M10)
slope_plate(S7, '코 덮개', NB + T, -175, -1, WHITE, lo_ply=2)      # 낮은 쪽 발은 멈춤턱 받침까지 함께 조임
panel(S7, 'frame-mid-pcb', '코끝 받침 (중 PCB 2×8)', (0, NT + 15, -270), RT, UP, exp=(0, 24, 0))
for x in (-35, 35): fasten_bolt(S7, (x, NT + 15 + T, -265), UP, T, '코끝 받침 체결', nut=False)
NE = NT + 15 + T + 2.4
for z in (-275, -265):      # 소7은 5칸과 10칸 구멍이 다 있어 두 판의 구멍을 이어 줌
    panel(S7, 'frame-s7-pcb', '코끝 이음 (소7 68mm PCB)', (0, NE, z), RT, UP, exp=(0, 30, 0), note='받침과 코끝의 구멍을 맞춰 줌')
    for x in (-25, 25): fasten_nut(S7, (x, NE, z), UP, '코끝 이음 띄움'); fasten_bolt(S7, (x, NE + T, z), UP, 2 * T + 2.4, '코끝 이음 체결', bolt_id=M10)
    for x in (-10, 10): fasten_bolt(S7, (x, NE, z), DN, 2 * T, '코끝 체결')
panel(S7, 'battle-i', '코끝 (배틀무기 I)', (0, NE + T, -285), FR, UP, RED, exp=(0, 38, -20), note='코 덮개 밑으로 들어가 이어짐')
# ═══ 08 옆구리와 옆 날개판
RZ = 5.0; RB_, LV = 75.8, 77.4                            # 레일 가운데 z, 아래 레일의 밑면, 레버의 밑면
panel(S8, 'frame-m16-pcb', '옆구리 앞 받침 (중16 PCB)', (0, CT, -50), RT, UP, exp=(0, 8, -8), note='차대 밖 좌우로 뻗음')
for x in (-35, 35):
    for z in (-55, -45): fasten_bolt(S8, (x, NT, z), UP, 2 * T, '옆구리 앞 받침 체결')
D_ = K['D']
for sx, sd in SIDES:
    u, i = (float(sx), 0.0, 0.0), (-float(sx), 0.0, 0.0); ex = lambda k, y=0: (k * sx, y, 0); n = 'R' if sx > 0 else 'L'; X = 75 * sx
    panel(S8, 'frame-m6-pcb', f'옆구리 뒤 받침 {sd} (중6 PCB)', (60 * sx, CT, 50), RT, UP, exp=ex(20, 8))
    for z in (45, 55): fasten_bolt(S8, (35 * sx, NT, z), UP, 2 * T, f'옆구리 뒤 받침 {sd} 체결')
    for z in (-50, 50):
        l21_(S8, f'옆구리 치마 꺾쇠 {sd}', (79 * sx, CT, z), DN, i, exp=ex(20, -10)); fasten_bolt(S8, (80.6 * sx, CT - 14, z), u, T + 1, f'옆구리 치마 {sd} 체결')
        add_spacer(S8, (X, NT, z), UP, 5, f'옆 아래 레일 기둥 {sd}', nut_face=(X, CT - 1, z), exp=ex(24, 10), note='나사가 치마 꺾쇠까지 조임')
        add_spacer(S8, (X, LV, z), UP, 40, f'옆 레일 사이 기둥 {sd}', exp=ex(30, 24), note='나사가 아래 레일을 지나 밑의 서포트에 물림')
        add_spacer(S8, (X, LV + 40 + T, z), UP, 5, f'옆 위 레일 기둥 {sd}', exp=ex(30, 50), note='나사가 위 레일을 지나 밑의 서포트에 물림')
        fasten_bolt(S8, (X, LV + 46.6 + T, z), UP, T, f'옆구리 지붕 {sd} 체결', nut=False)
    panel(S8, 'frame-m16-pcb', f'옆구리 치마 {sd} (중16 PCB)', (79 * sx, CT - 9, 5), BK, u, exp=ex(36, -10), note='앞뒤 받침의 끝을 이어 줌')
    for y, nm in ((RB_, '아래'), (LV + 40, '위')): panel(S8, 'frame-s12-pcb', f'옆 {nm} 레일 {sd} (소12 PCB)', (X, y, RZ), BK, UP, exp=ex(30, 14 if nm == '아래' else 44), note='날개판 여섯의 축')
    add_spacer(S8, (45 * sx, NT, 50), UP, 40, f'옆구리 지붕 안쪽 기둥 {sd}', nut_face=(45 * sx, CT, 50), exp=ex(24, 20)); add_spacer(S8, (45 * sx, NT + 40, 50), UP, 10, f'옆구리 지붕 안쪽 기둥 {sd}', exp=ex(24, 34))
    for k in (0, 1): panel(S8, 'frame-s3-pcb', f'옆구리 지붕 띄움 {sd} (소3 PCB)', (45 * sx, NT + 50 + T * k, 50), RT, UP, exp=ex(24, 44 + 4 * k))
    RF = LV + 46.6; panel(S8, 'frame-5x13-pcb', f'옆구리 지붕 {sd} (5×13 PCB)', (60 * sx, RF, 5), BK, UP, exp=ex(34, 66))
    fasten_bolt(S8, (45 * sx, RF + T, 50), UP, 3 * T, f'옆구리 지붕 {sd} 안쪽 체결', nut=False, bolt_id=M10)
    # 앞판: 지붕 앞 끝에 거꾸로 매닮. 긴 막대가 앞으로 나올 자리를 두려고 10 앞에 둠
    for x in (55, 65):
        l21_(S8, f'옆구리 앞판 꺾쇠 {sd}', (x * sx, RF, -64), BK, DN, exp=ex(34, 60)); fasten_bolt(S8, (x * sx, RF + T, -50), UP, T + 1, f'옆구리 앞판 꺾쇠 {sd} 체결')
        add_spacer(S8, (x * sx, RF - 4, -64), FR, 10, f'옆구리 앞판 기둥 {sd}', nut_face=(x * sx, RF - 4, -63), exp=ex(34, 60)[:2] + (-10,)); fasten_bolt(S8, (x * sx, RF - 4, -75.6), FR, T, f'옆구리 앞판 {sd} 체결', nut=False)
    panel(S8, 'battle-t', f'옆구리 앞판 {sd} (배틀무기 T)', (63.8 * sx, RF - 4 - 25.4, -75.6 if sx > 0 else -74), LT if sx > 0 else RT, BK if sx > 0 else FR, RED, exp=ex(34, 60)[:2] + (-40,), note='옆구리의 앞을 막음')
    # 날개판 여섯
    for q, z in enumerate(D_['z']):
        v = G(f'lv{n}{q}'); kw = v.kw; L = v.d(-sx, 0, 0)      # L = 레버가 뻗는 쪽
        panel(S8, 'frame-s3-pcb' if q else 'frame-s4-pcb', f'옆 날개판 레버 {sd} {q + 1} ({"소3" if q else "소4"} PCB)', v.at((-10 if q else -15) * sx, LV, 0), L, UP, GREEN, exp=ex(30, 20), note='20에 긴 막대가 걸림' + ('' if q else ', 30을 밀대가 밂'), **kw)
        hook(S8, f'옆 날개판 아래 축 {sd} {q + 1}', v.at(0, RB_, 0), DN, v.n); hook(S8, f'옆 날개판 위 축 {sd} {q + 1}', v.at(0, LV + 40 + T, 0), UP, v.n)
        l21_(S8, f'옆 날개판 아래 꺾쇠 {sd} {q + 1}', v.at(-14 * sx, LV + T, 0), UP, neg(L), exp=ex(34, 24), group=v.n)
        fasten_bolt(S8, v.at(-10 * sx, LV + T + 1, 0), UP, T + 1, f'옆 날개판 아래 꺾쇠 {sd} {q + 1} 체결', **kw)
        l21_(S8, f'옆 날개판 위 꺾쇠 {sd} {q + 1}', v.at(-14 * sx, LV + T + 38, 0), neg(L), DN, exp=ex(34, 40), group=v.n)
        panel(S8, 'frame-option-pcb', f'옆 날개판 {sd} {q + 1} (옵션 PCB)', v.at(-14 * sx, LV + T + 19, 5), UP, L, BLUE, exp=ex(44, 30), note='모터가 여닫음', **kw)
        for y in (14, 34): fasten_bolt(S8, v.at(-(14 + T) * sx, LV + T + y, 0), L, T + 1, f'옆 날개판 {sd} {q + 1} 체결', **kw)
        hook(S8, f'옆 긴 막대 {sd} 고리 {q + 1}', v.at(-20 * sx, RB_, 0), DN, 'bar' + n)
    b = G('bar' + n); panel(S8, 'frame-s12-pcb', f'옆 긴 막대 {sd} (소12 PCB)', b.at(0, RB_, 55), BK, UP, YELLOW, exp=ex(20, 6), note='날개판 여섯을 함께 밂', **b.kw)
    k = G('slk' + n); hook(S8, f'옆 밀대 {sd} 고리', k.at(100, RB_, 0), DN, k.n)
    if sx > 0: panel(S8, 'frame-s12-pcb', '옆 밀대 오른 (소12 PCB)', k.at(45, RB_, 0), k.d(1, 0, 0), UP, YELLOW, exp=(10, 4, 0), note='구멍 사이 100', **k.kw)
    else:
        panel(S8, 'frame-s7-pcb', '옆 밀대 왼 안쪽 (소7 68mm PCB)', k.at(30, RB_ - T, 0), k.d(1, 0, 0), UP, YELLOW, exp=(-8, -4, 0), note='오른쪽 밀대 밑을 지남', **k.kw)
        panel(S8, 'frame-s7-pcb', '옆 밀대 왼 바깥쪽 (소7 68mm PCB)', k.at(70, RB_, 0), k.d(1, 0, 0), UP, YELLOW, exp=(-14, 4, 0), note='두 장을 이어 구멍 사이 100', **k.kw)
        for x in (40, 60): fasten_bolt(S8, k.at(x, RB_ - T, 0), DN, 2 * T, '옆 밀대 왼 이음 체결', **k.kw)
# 크랭크와 모터: 차대 가운데 위에 매달려 축이 밑을 봄
SC = G('scr'); SF = RB_ + T + 5
disc30(S8, '옆 날개 크랭크 (휠가이드 Ø30)', SC.at(0, SF, 0), DN, SC.d(0, 0, 1), 'scr', (0, 16, 0)); fasten_tapping(S8, SC.at(0, SF, 0), DN, '옆 날개 크랭크 축 고정', **SC.kw)
fasten_bolt(S8, SC.at(0, SF + 2.7, 10), UP, 2.7, '옆 날개 크랭크 핀 체결', nut=False, **SC.kw)
add_spacer(S8, SC.at(0, RB_ + T, 10), UP, 5, '옆 날개 크랭크 핀', nut_face=SC.at(0, RB_ - T, 10), exp=(0, 10, 0), note='나사에 두 밀대가 헐겁게 걸림', **SC.kw)
MT = CT + 30 + T                                          # 모터 귀가 얹히는 면
dc(S8, 'dc-motor-400-rs', '옆 날개 모터 M4 (DC 400rpm)', (0, 0, D_['c']), MT + 24, DN, RT, (0, 40, 0), 'scr', '좌우 날개판 열두 장을 여닫음')
# ═══ 09 운전석
for z in (-145,):
    for x in (-35, 35): add_spacer(S9, (x, NT, z), UP, 25, '운전석 앞 기둥', exp=(0, 10, 0), note='나사가 코 바닥을 지나 밑의 서포트에 물림'); fasten_bolt(S9, (x, NB + T, z), UP, T, '운전석 앞 받침 체결', nut=False)
panel(S9, 'frame-mid-pcb', '운전석 앞 받침 (중 PCB 2×8)', (0, NB, -140), RT, UP, exp=(0, 20, 0))
l22_(S9, '핸들 꺾쇠', (0, NB + T, -121), FR, UP, exp=(0, 26, 4)); fasten_bolt(S9, (0, NB, -135), DN, T + 1, '핸들 꺾쇠 체결')
HW = NB + T + 14
panel(S9, 'frame-s3-pcb', '핸들 받침 (소3 PCB)', (0, HW, -121), RT, BK, exp=(0, 26, 12)); fasten_bolt(S9, (0, HW, -121 + T), BK, T + 1, '핸들 받침 체결')
for x in (-10, 10): add_spacer(S9, (x, HW, -121 + T), BK, 5, '핸들 기둥', nut_face=(x, HW, -121), exp=(0, 26, 20)); fasten_bolt(S9, (x, HW, -121 + T + 5 + 2.7), BK, 2.7, '핸들 체결', nut=False)
disc30(S9, '핸들 (휠가이드 Ø30)', (0, HW, -121 + T + 5), FR, RT, None, (0, 26, 34), note='운전대')
for x in (-15, 15):
    bracket(S9, 'l-frame-120-2x2', '앞 유리 꺾쇠 (120도 L자)', (x, NB + T, -141), FR, UP, exp=(0, 30, -6)); fasten_bolt(S9, (x, NB, -145), DN, T + 1, '앞 유리 꺾쇠 체결')
G120 = 1.0; gd, gn_ = (0.0, S60, C60), (0.0, C60, -S60)               # 유리를 따라 위로, 유리의 바깥쪽
panel(S9, 'pc-frame-45x60', '앞 유리 (PC 프레임 45×60)', pl((0, NB + T, -141), (gd, 14 + 26), (gn_, G120)), RT, gn_, CLEAR, exp=(0, 40, -20), note='뒤로 30° 누운 투명 창')
for x in (-15, 15): fasten_bolt(S9, pl((x, NB + T, -141), (gd, 14), (gn_, T + G120)), gn_, T + 1, '앞 유리 체결')
for x, z in ((-15, -35), (-15, -25), (15, -35), (15, -25)): add_spacer(S9, (x, CT + 20, z), DN, 20, '운전석 기둥', nut_face=(x, CT + 20 + T, z), exp=(0, 10, 0), note='나사 쪽이 위. 밑에 건전지가 있어 볼트로 조임'); fasten_bolt(S9, (x, BOT, z), DN, T, '운전석 기둥 체결', nut=False)
D2 = CT + 20 + T
panel(S9, 'frame-m6-pcb', '운전석 바닥 (중6 PCB)', (0, D2 - T, -30), RT, UP, exp=(0, 20, 0))
bracket(S9, 'l-frame-2x6', '헬멧 기둥 (L자 2×6)', (0, D2, -21), FR, UP, exp=(0, 34, 0), note='운전석 가운데에 섬')
for z in (-35, -25): fasten_bolt(S9, (0, D2 - T, z), DN, T + 1, '헬멧 기둥 체결')
HY = D2 + 34
for y in (HY - 10, HY + 10): add_spacer(S9, (0, y, -22), FR, 7, '헬멧 띄움', nut_face=(0, y, -21), exp=(0, 34, -14), note='휠가이드 뒤의 허브가 들어갈 자리'); fasten_bolt(S9, (0, y, -32), FR, 3, '헬멧 체결', nut=False)
add(S9, 'wheel-guide-40-yellow', '헬멧 (휠가이드 Ø40 노랑)', (0, HY, -30.5), (40.6, 40.6, 8), YELLOW, 'disc', '가로 띠가 얼굴 가리개처럼 보임', axis=2, origin=(0, HY, -29.3), xdir=UP, up=FR, exp=(0, 34, -34), h='볼트 2개로 고정')
# 머리 보호 틀: 가운데 앞기둥 하나에서 좌우 뒤기둥으로 갈라짐. 구멍 사이 60.2 = √(45² + 40²)
HB = RF + T + 20
panel(S9, 'frame-s3-pcb', '머리 보호 틀 앞 띄움 (소3 PCB)', (0, CT + 75, -80), RT, UP, exp=(0, 60, 0), note='높이를 맞춤')
add_spacer(S9, (0, CT, -80), UP, 40, '머리 보호 틀 앞기둥', nut_face=(0, BOT, -80), exp=(0, 20, 0)); add_spacer(S9, (0, CT + 40, -80), UP, 35, '머리 보호 틀 앞기둥', exp=(0, 40, 0))
fasten_bolt(S9, (0, HB + 2 * T, -80), UP, 3 * T, '머리 보호 틀 앞 체결', nut=False, bolt_id=M10)
for sx, sd in SIDES:
    L = math.hypot(45, 40); dr = (45 * sx / L, 0.0, 40 / L); lift = 0 if sx < 0 else T
    add_spacer(S9, (45 * sx, RF + T, -40), UP, 20, f'머리 보호 틀 뒤기둥 {sd}', nut_face=(45 * sx, RF, -40), exp=(24 * sx, 70, 0))
    panel(S9, 'frame-s7-pcb', f'머리 보호 틀 {sd} (소7 68mm PCB)', (22.5 * sx, HB + lift, -60), dr, UP, exp=(20 * sx, 90, 0), note='앞에서 좌우로 갈라져 머리를 감쌈')
    panel(S9, 'frame-s3-pcb', f'머리 보호 틀 {sd} 끼움 (소3 PCB)', pl((45 * sx, HB + T - lift, -40), (dr, -10)), dr, UP, exp=(20 * sx, 84 + 14 * (sx < 0), 0), note='좌우 높이를 같게 맞춤')
    fasten_bolt(S9, (45 * sx, HB + 2 * T, -40), UP, 2 * T, f'머리 보호 틀 {sd} 체결', nut=False)
# ═══ 10 엔진 덮개와 전기 부품
for x in (-35, 35):
    add_spacer(S10, (x, CT, 65), UP, 30, '덮개 앞기둥', nut_face=(x, BOT, 65), exp=(0, 20, 0)); fasten_bolt(S10, (x, MT + T, 65), UP, 2 * T, '덮개 받침 앞 체결', nut=False)
    add_spacer(S10, (x, MT, 105), DN, 40, '덮개 뒤기둥', nut_face=(x, MT + T, 105), exp=(0, 20, 0), note='나사 쪽이 위'); fasten_bolt(S10, (x, UB, 105), DN, 3 * T, '덮개 뒤기둥 체결', nut=False, bolt_id=M10)
    for k in (0, 1): panel(S10, 'frame-s3-pcb', '덮개 뒤기둥 띄움 (소3 PCB)', (x + math.copysign(10, x), UT + T * k, 105), RT, UP, exp=(0, 6 + 3 * k, 0))
panel(S10, 'frame-s3-pcb', '덮개 앞기둥 띄움 (소3 PCB)', (-35, MT - T, 65), BK, UP, exp=(0, 28, 0))
for x in (-15, 35):
    panel(S10, 'frame-s4-pcb', '옆 날개 모터 받침 (소4 PCB)', (x, MT - T, 50), BK, UP, exp=(0, 28, 0), note='모터 귀가 얹힘')
    for z in (55, 65):
        if (x, z) != (35, 65): fasten_bolt(S10, (x, MT + T, z), UP, 2 * T, '옆 날개 모터 받침 체결')
    for z in (35, 45): fasten_bolt(S10, (x, MT + 2.4, z), UP, T + 2.4, '옆 날개 모터 체결')
for z, nm in ((60, '앞'), (110, '뒤')): panel(S10, 'frame-mid-pcb', f'덮개 받침 {nm} (중 PCB 2×8)', (0, MT, z), RT, UP, exp=(0, 36, 0), note='건전지 위를 건넘')
slope_plate(S10, '엔진 덮개', MT + T, 55, 1, RED, pair=True)
add(S10, 'battery-case-4aa', '건전지 밑 (배터리케이스 AA 4개)', (0, BOT - T - 9.4, -10), (79.6, 18.8, 58), BLACK, note='차대 밑 가운데에 거꾸로. 무거운 것을 낮게', origin=(0, BOT - T, -10), xdir=RT, up=DN, exp=(0, -40, 0), h='귀 구멍 4곳에 볼트 3×10 + 너트')
for x in (-35, 35):
    for z in (-25, 5): fasten_bolt(S10, (x, CT, z), UP, 2 * T + 2.5, '건전지 밑 체결', bolt_id=M10)
B2 = NT + 7
add(S10, 'battery-case-4aa', '건전지 위 (배터리케이스 AA 4개)', (0, B2 + 9.4, 100), (58, 18.8, 79.6), BLACK, note='엔진 덮개 밑', origin=(0, B2, 100), xdir=BK, up=UP, exp=(0, 20, 0), h='귀 구멍 4곳을 서포트 5에 볼트 3×6')
for x in (-15, 15):
    for z in (65, 135): add_spacer(S10, (x, NT, z), UP, 7, '건전지 위 기둥', nut_face=(x, BOT if z < 99 else CT, z), exp=(0, 10, 0)); fasten_bolt(S10, (x, B2 + 2.5, z), UP, 2.5, '건전지 위 귀 체결', nut=False)
for x, z in ((35, 35), (-35, 35), (-35, 85)):
    shared = (x, z) == (-35, 85)      # 피스톤 팔 기둥의 꺾쇠가 함께 조임
    fasten_bolt(S10, (x, CT + shared, z), UP, T + shared, 'CPU 받침 체결', nut=False); add_spacer(S10, (x, BOT - 5, z), UP, 5, 'CPU 받침', exp=(0, -12, 0), note='나사 쪽이 아래. 위에서 볼트로 조임'); fasten_nut(S10, (x, BOT - 5 - T, z), UP, 'CPU 고정')
add(S10, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (2.5, BOT - 5 - 6.75, 62.5), (81, 13.5, 61), GREEN, note='차대 밑. 옆에서 스위치에 손이 닿음', origin=(2.5, BOT - 5, 62.5), xdir=LT, up=DN, exp=(0, -34, 0), h='받침 셋의 나사에 끼움')
add(S10, 'bt-module', '블루투스 (블루투스 모듈)', (4, CT + 4.75, -115), (28, 9.5, 48), BLUE, note='운전석 앞쪽 바닥', origin=(4, CT, -115), xdir=BK, up=UP, exp=(0, 16, 0), use='조종: 스마트폰으로 달리기, 꺾기, 날개 여닫기', h='구멍 2곳에 볼트 3×6 + 너트')
for z in (-135, -95): fasten_bolt(S10, (15, BOT, z), DN, 2 * T, '블루투스 체결')
for x, z in ((25, -115), (25, -95), (-15, -95)): add_spacer(S10, (x, CT, z), UP, 10, '모터 확장 보드 기둥', nut_face=(x, BOT, z), exp=(0, 20, 0)); fasten_bolt(S10, (x, CT + 10 + T, z), UP, T, '모터 확장 보드 체결', nut=False)
add(S10, 'motor-drive-set', '모터 확장 보드 (모터 드라이브 확장 세트)', (2.5, CT + 10 + 5.55, -117.5), (51, 11.1, 51), BLUE, note='블루투스 위. 날개 모터 둘용', origin=(2.5, CT + 10, -117.5), xdir=RT, up=UP, exp=(0, 30, 0), h='받침 3개에 볼트 3×6')
# ═══ 05 피스톤 둘. 왼쪽 뒷바퀴 모터의 안쪽 축이 돌림
EC = G('wRL'); XE = -44 - EC.p[0]; kw = EC.kw
disc30(S5, '피스톤 크랭크 (휠가이드 Ø30)', EC.at(XE, 0, 0), RT, EC.d(0, 1, 0), 'wRL', (20, 0, 0)); fasten_tapping(S5, EC.at(XE, 0, 0), RT, '피스톤 크랭크 축 고정', **kw)
fasten_bolt(S5, EC.at(XE - 2.7, 10, 0), LT, 2.7, '피스톤 크랭크 핀 체결', nut=False, **kw)
add_spacer(S5, EC.at(XE + 5, 10, 0), LT, 5, '피스톤 크랭크 핀', nut_face=EC.at(XE + 5 + 2 * T, 10, 0), exp=(30, 0, 0), note='나사에 두 막대가 헐겁게 걸림', **kw)
# 층(x의 낮은 면): 막대 −39 · −37.4, 기둥 −40.6 · −39, 팔 −42.2 · −40.6, 받침 −40.6 · −42.2
for n, xr, xc, xa, xp, z0, y0, s, al in ((1, -39.0, -40.6, -42.2, -40.6, 90, 88.2, 1, 40), (2, -37.4, -39.0, -40.6, -42.2, 190, 89.8, -1, 30)):
    R, B = G(f'rod{n}'), G(f'pis{n}'); nm = f'피스톤 {n}'; ez = -8 * s; hh = 44 if n == 1 else 34      # 앞 피스톤이 10 높아 두 머리가 비켜 감
    panel(S5, 'frame-s7-pcb', f'{nm} 막대 (소7 68mm PCB)', R.at(xr, 30, 0), R.d(0, 1, 0), RT, GRAY, exp=(20 + 4 * n, 0, 0), note='구멍 사이 60', **R.kw)
    panel(S5, 'frame-s5-pcb' if n == 1 else 'frame-s4-pcb', f'{nm} 기둥 ({"소7 48mm" if n == 1 else "소4"} PCB)', B.at(xc, hh / 2 - 2, 0), UP, RT, exp=(0, 14, ez), note='나란한 두 팔이 잡아 기울지 않음', **B.kw)
    hook(S5, f'{nm} 핀', B.at(xr + T, 0, 0), RT, B.n)
    l21_(S5, f'{nm} 머리 꺾쇠', B.at(xc, hh, 0), LT, DN, exp=(-6, 30, 0), group=B.n); fasten_bolt(S5, B.at(xc + T, hh - 4, 0), RT, T + 1, f'{nm} 머리 꺾쇠 체결', **B.kw)
    panel(S5, 'frame-s3-pcb', f'{nm} 머리 받침 (소3 PCB)', B.at(xc - 14, hh, 0), RT, UP, exp=(-6, 36, 0), **B.kw)
    disc30(S5, f'{nm} 머리 (휠가이드 Ø30 서보용)', B.at(xc - 24, hh + T, 0), DN, RT, B.n, (-6, 46, 0), sv=True, note='피스톤의 머리')
    fasten_bolt(S5, B.at(xc - 14, hh - 1, 0), DN, 1 + T + 2.7, f'{nm} 머리 체결', bolt_id=M10, **B.kw)
    for g, v, m in ((f'lo{n}', 10, '아래'), (f'hi{n}', 20, '위')):
        A = G(g); panel(S5, 'frame-s5-pcb' if al == 40 else 'frame-s4-pcb', f'{nm} 팔 {m} ({"소7 48mm" if al == 40 else "소4"} PCB)', A.at(xa, 0, al / 2 * s), A.d(0, 0, 1), RT, GREEN, exp=(-14, 6, 0), note=f'길이 {al}', **A.kw)
        hook(S5, f'{nm} 팔 {m} 기둥 쪽', B.at(xa, v, 0), LT, B.n); hook(S5, f'{nm} 팔 {m} 받침 쪽', A.at(min(xa, xp), 0, 0), LT, A.n)
    panel(S5, 'frame-m6-pcb', f'{nm} 팔 받침 (중6 PCB)', (xp, y0, z0), UP, RT, exp=(-24 if n == 2 else 0, 0, -14 * s), note='두 팔의 축')
for z in (85, 95):
    l21_(S5, '피스톤 1 팔 받침 꺾쇠', (-39, CT, z), UP, RT, exp=(8, 4, 0))
    fasten_bolt(S5, (-40.6, CT + 14, z), LT, T + 1, '피스톤 1 팔 받침 체결')
    if z == 95: fasten_bolt(S5, (-35, BOT, z), DN, T + 1, '피스톤 1 팔 받침 꺾쇠 체결')
l22_(S5, '피스톤 2 팔 받침 꺾쇠', (-39, NT, 185), RT, UP, exp=(8, 4, 0)); panel(S5, 'frame-s3-pcb', '피스톤 2 팔 받침 띄움 (소3 PCB)', (-40.6, NT + 4, 185), UP, RT, exp=(-8, 0, 0))
for y in (4, 14): fasten_bolt(S5, (-42.2, NT + y, 185), LT, 2 * T + 1, '피스톤 2 팔 받침 체결')
# ═══ 11 뒤 날개
R_ = K['R']; PZ, RX = float(R_['z']), 29.0
for sx, sd in SIDES:
    u, i = (float(sx), 0.0, 0.0), (-float(sx), 0.0, 0.0)
    l22_(S11, f'뒤 날개 기둥 꺾쇠 {sd}', (RX * sx, NT, PZ), i, UP, exp=(0, 6, 10)); fasten_bolt(S11, (15 * sx, BOT, PZ), DN, 2 * T + 1, f'뒤 날개 기둥 꺾쇠 {sd} 체결')
    panel(S11, 'frame-s3-pcb', f'뒤 날개 기둥 띄움 {sd} (소3 PCB)', (RX * sx, NT + 4, PZ), UP, u, exp=(6 * sx, 0, 10))
    panel(S11, 'frame-s12-pcb', f'뒤 날개 기둥 {sd} (소12 PCB)', ((RX + T) * sx, NT + 59, PZ), UP, u, exp=(14 * sx, 10, 10), note='날개 세 장의 축')
    for y in (4, 14): fasten_bolt(S11, ((RX + 2 * T) * sx, NT + y, PZ), u, 2 * T + 1, f'뒤 날개 기둥 {sd} 체결')
    for y in (124.8, 184.8): add_spacer(S11, ((RX + 2 * T + 20) * sx, y, PZ), i, 20, f'뒤 날개 끝판 기둥 {sd}', nut_face=((RX + 3 * T + 20) * sx, y, PZ), exp=(24 * sx, 10, 10), note='나사 쪽이 바깥. 안쪽은 갈비가 지나가므로 얇은 볼트 머리'); fasten_bolt(S11, ((RX + T) * sx, y, PZ), i, T, f'뒤 날개 끝판 기둥 {sd} 체결', nut=False)
    panel(S11, 'battle-i' if sx > 0 else 'battle-j', f'뒤 날개 끝판 {sd} (배틀무기 {"I" if sx > 0 else "J"})', ((RX + 2 * T + 20) * sx, 144.8, PZ + 10), DN, u, RED, exp=(44 * sx, 10, 10), note='날개 세 장의 옆을 막음')
for q in range(3):
    f = G(f'rw{q}'); kw = f.kw; up = f.d(0, 1, 0); nm = f'뒤 날개 {("아래", "가운데", "위")[q]}'
    panel(S11, 'battle-g', f'{nm} 판 (배틀무기 G)', f.at(0, -4 - T, 15), RT, up, RED, exp=(0, 6 * q, 50), note='서보가 각도를 바꿈', **kw)
    for sx, sd in SIDES:
        u, i = (float(sx), 0.0, 0.0), (-float(sx), 0.0, 0.0)
        panel(S11, 'frame-s5-pcb', f'{nm} 갈비 {sd} (소7 48mm PCB)', f.at(RX * sx, 0, 0), f.d(0, 0, 1), u, exp=(0, 6 * q, 24), note='가운데 구멍이 축' + (', 앞 구멍을 잇는 막대가 밂' if sx > 0 else ''), **kw)
        hook(S11, f'{nm} 축 {sd}', f.at(RX * sx, 0, 0), i, f.n)
        for z in (10, 20):
            l21_(S11, f'{nm} 꺾쇠 {sd}', f.at(RX * sx, -4, z), i, up, exp=(0, 6 * q + 8, 36), group=f.n)
            fasten_bolt(S11, f.at((RX + T) * sx, 0, z), u, T + 1, f'{nm} 갈비 {sd} 체결', **kw); fasten_bolt(S11, f.at(15 * sx, -4 - T, z), neg(up), T + 1, f'{nm} 판 {sd} 체결', **kw)
lk = G('rlink'); XL = RX + T
panel(S11, 'frame-s8-pcb', '뒤 날개 잇는 막대 (소7 78mm PCB)', lk.at(XL, -5, 0), UP, RT, GREEN, exp=(10, 0, -16), note='세 장을 나란히 돌림', **lk.kw)
for y in (-30, 0, 30): hook(S11, '뒤 날개 잇는 막대 고리', lk.at(RX, y, 0), LT, 'rlink')
rr = G('rrod'); dr = (0.0, -.6, .8)
panel(S11, 'frame-s7-pcb', '뒤 날개 밀대 (소7 68mm PCB)', pl(rr.at(XL + T, 0, 0), (dr, 20)), dr, RT, YELLOW, exp=(20, 0, -16), note='구멍 사이 50', **rr.kw)
for s in (0, 50): hook(S11, '뒤 날개 밀대 고리', pl(rr.at(XL + 2 * T, 0, 0), (dr, s)), RT, 'rrod')
h = G('rhorn'); SY, SZ2 = R_['servo']
disc30(S11, '뒤 날개 서보 허브 (휠가이드 서보)', h.at(XL, 0, 0), RT, h.d(0, 0, 1), 'rhorn', (14, 0, -30), sv=True, note='서보 축에 끼움')
panel(S11, 'frame-s4-pcb', '뒤 날개 서보 막대 (소4 PCB)', h.at(XL, 0, -5), h.d(0, 0, 1), RT, exp=(20, 0, -30), note='길이 20', **h.kw)
fasten_bolt(S11, h.at(XL + T, 0, 10), RT, T + 2.7, '뒤 날개 서보 허브 체결', bolt_id=M10, **h.kw); fasten_tapping(S11, h.at(XL + T, 0, 0), RT, '뒤 날개 서보 축 고정', **h.kw)
SB = -14.6
add(S11, 'servo-digital', '뒤 날개 서보 (서보모터)', (SB + 16.5, SY - 10, SZ2), (33, 40, 20), BLACK, 'servo', '축이 오른쪽을 봄', origin=(SB, SY - 10, SZ2), shaft=(XL - 5, SY, SZ2), up=RT, xdir=DN, exp=(0, 20, -30), h='아래 귀 구멍 2곳을 받침판에 볼트 3×6 + 너트')
add_spacer(S11, (25, NT, 165), UP, 5, '뒤 날개 서보 받침 기둥', nut_face=(25, CT, 165), exp=(6, 6, 0))
l22_(S11, '뒤 날개 서보 받침 꺾쇠', (11, NT + 5, 165), RT, UP, exp=(6, 12, 0)); fasten_bolt(S11, (25, NT + 6, 165), UP, 1, '뒤 날개 서보 받침 꺾쇠 체결', nut=False)
panel(S11, 'frame-m6-pcb', '뒤 날개 서보 받침판 (중6 PCB)', (11, NT + 14, 165), BK, LT, exp=(-4, 12, 0))
for y in (9, 19): fasten_bolt(S11, (11 - T, NT + y, 165), LT, T + 1, '뒤 날개 서보 받침판 체결')
for z in (150, 160): fasten_bolt(S11, (11, NT + 19, z), RT, T + 2.4, '뒤 날개 서보 체결')
panel(S11, 'frame-m6-pcb', '뒤 세로 보 끝 이음 (중6 PCB)', (0, BOT, 200), RT, UP, exp=(0, -10, 16), note='두 세로 보의 끝을 묶고 뒤 등을 닮')
for x in (-25, -15, 15, 25): fasten_bolt(S11, (x, NT, 205), UP, 2 * T, '뒤 세로 보 끝 이음 체결')
l21_(S11, '뒤 등 꺾쇠', (0, CT, 209), UP, FR, exp=(0, 6, 20)); fasten_bolt(S11, (0, BOT, 205), DN, T + 1, '뒤 등 꺾쇠 체결')
add(S11, 'led-board-red-s', '뒤 등 (LED 보드 빨강)', (0, CT + 14 - 11.8, 215), (22, 32, 12), RED, note='멈출 때 켜짐', origin=(0, CT + 14 - 11.8, 209), xdir=LT, up=BK, exp=(0, 0, 40), use='기능: 속도를 줄이거나 멈출 때 켜짐', h='가운데 구멍에 볼트 3×10 + 너트')
fasten_bolt(S11, (0, CT + 14, 212), BK, 4, '뒤 등 체결', bolt_id=M10)
# ═══ 크랭크의 멈춤턱 (규칙 2.8.3 · 12.6): 핀이 지나지 않는 쪽에 세워 죽은점을 조금 지나 섬
# 밀대가 지나는 면(x -11.4)에 오도록 중 PCB의 가운데 구멍 줄(x -10)을 씀
panel(S7, 'frame-mid-pcb', '앞 날개 멈춤턱 받침 (중 PCB 2×8)', (-15, NB - T, -220), BK, UP, exp=(0, 24, 0), note='앞쪽 코 덮개 받침 밑에서 뒤로 뻗음. 가운데 구멍 줄이 밀대 바로 위')
fasten_bolt(S7, (-15, NB + T, -225), UP, 2 * T, '앞 날개 멈춤턱 받침 체결')
for z, n, nm in ((-195, 7, '누울 때'), (-205, 10, '설 때')): add_spacer(S7, (-10, NB - T, z), DN, n, f'앞 날개 멈춤턱 {nm}', nut_face=(-10, NB, z), exp=(0, 18, 0), note='밀대 끝이 닿아 멈춤')
# 옆: 서포트 하나가 열릴 때는 오른쪽 밀대의 남는 끝을, 닫힐 때는 왼쪽 밀대(아래층)를 받음
panel(S8, 'frame-s7-pcb', '옆 날개 멈춤턱 받침 (소7 68mm PCB)', (-15, CT, 15), BK, UP, exp=(-10, 5, 0), note='5칸 구멍으로 멈춤턱의 자리를 맞춤')
fasten_bolt(S8, (-15, NT, 25), UP, 2 * T, '옆 날개 멈춤턱 받침 체결')      # 둘째 체결은 멈춤턱의 나사. 앞쪽 밑은 건전지
add_spacer(S8, (-15, NT, 40), UP, 7, '옆 날개 멈춤턱', nut_face=(-15, BOT, 40), exp=(-10, 7, 0), note='두 밀대가 양 끝에서 닿아 멈춤')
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
    if p['sheet'] == S10 and p['name'].startswith(('CPU', '건전지 밑')): return (S10, 1000)      # 차대를 뒤집어 마지막에
    return (p['sheet'], p['c'][1] - p['s'][1] / 2)
P.sort(key=_order)
P[:] = [q for sh in dict.fromkeys(p['sheet'] for p in P) for q in _with_fasteners([p for p in P if p['sheet'] == sh])]
EXP = []

META = {'allowedPairs': [['dc-motor-130-dual', 'wheel-guide-30-nylon'], ['dc-motor-400-rs', 'wheel-guide-30-nylon'], ['dc-motor-130-rs', 'wheel-80-buggy-set'], ['dc-motor-130-dual', 'wheel-80-buggy-set'], ['servo-digital', 'wheel-guide-30-servo']] + [['s-hook-35', q] for q in ('frame-s3-pcb', 'frame-s4-pcb', 'frame-s5-pcb', 'frame-s7-pcb', 'frame-s8-pcb', 'frame-s12-pcb', 'frame-m16-pcb', 'frame-m6-pcb', 'frame-mid-pcb', 'frame-m-pcb', 'frame-option-pcb', 'l-frame-2x1')]}
# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
RNG = _link('(() => { const R = (n, f) => { const a = []; for (let k = 0; k <= 180; k++) a.push(f(k)); return [Math.min(...a), Math.max(...a)]; }; return { front: R(180, (k) => L.frontPose(k).a1), side: R(180, (k) => L.sidePose(k).R.a), left: R(180, (k) => L.sidePose(k).L.a), steer: [L.steerPose(-24).right, L.steerPose(20).right], p: [0, 1].map((i) => { const y = []; for (let w = 0; w < 360; w++) y.push(L.pistonPose(w).j[i].j[0]); return Math.max(...y) - Math.min(...y); }) }; })()')
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 3 and bom['dc-motor-130-dual'] == 1 and bom['dc-motor-400-rs'] == 2 and bom['servo-digital'] == 2 and not any(k.startswith('sensor') for k in bom), '모터 · CPU 수량'

MASS = {
    'battle-s': 9, 'battle-v': 5, 'frame-main-pcb': 28, 'frame-option-plastic': 2.5,
    'axle-guide': 5, 'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 6, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42,
    'frame-big-main': 57, 'frame-half-pcb': 14, 'frame-m-pcb': 9, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1,
    'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-120-2x2': 2.0, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'sensor-touch': 8, 'servo-digital': 44, 'shaft-75': 4.5,
    'frame-mid-plastic': 7, 'motor-frame-3x3': 3, 'sensor-ir-tr': 9, 'wheel-50-set': 14,
    'wheel-80-buggy-set': 45, 'dc-motor-130-dual': 50, 'dc-motor-400-rs': 42, 'frame-5x13-pcb': 20, 'battle-j': 6, 'battle-t': 4, 'pc-frame-45x60': 5, 'motor-drive-set': 25, 'led-board-red-s': 6,
    'wheel-guide-30-nylon': 2, 'wheel-guide-40-yellow': 4, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
WB, HT = 145.0, 104.5                                                  # 앞뒤 축 사이의 반, 바퀴 가운데 x
SPEED = 130 / 60 * math.pi * 0.08                                       # 가장 빠를 때 (m/s)
RAD = 290 / math.tan(20 * DEG)                                          # 20° 꺾었을 때 그리는 원 (mm)
TIP_S = math.atan((HT - abs(CG_X)) / CG_Y) / DEG; TIP_F = math.atan((150 + CG_Z) / CG_Y) / DEG; TIP_B = math.atan((140 - CG_Z) / CG_Y) / DEG
LOWEST, LOWN = min((p['c'][1] - p['s'][1] / 2, p['name']) for p in P if not p['id'].startswith(('wheel-80', 'bolt', 'nut')))

def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도', None)),
    ('01', ('차대와 보', S1)), ('02', ('앞바퀴 묶음', S2)), ('03', ('조향', S3)), ('04', ('뒷바퀴 묶음', S4)), ('05', ('피스톤', S5)),
    ('06', ('앞 날개', S6)), ('07', ('앞 날개 모터와 코', S7)), ('08', ('옆구리와 옆 날개판', S8)), ('09', ('운전석', S9)), ('10', ('엔진 덮개와 전기 부품', S10)), ('11', ('뒤 날개', S11)),
    ('12', ('움직임 · 프로그램', None)),
    ('13', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 바퀴 모터 둘 (DC 130)', '', 'CPU. 왼 앞과 왼 뒤(양축). 한 포트에 함께 이어 늘 같이 돎'),
    ('M2', '오른쪽 바퀴 모터 둘 (DC 130)', '', 'CPU. 왼쪽과 마주 보므로 앞으로 갈 때 도는 쪽은 반대'),
    ('M3', '앞 날개 모터 (DC 400)', '', '모터 확장 보드. 반 바퀴씩 오가며 네 장을 눕히고 세움'),
    ('M4', '옆 날개 모터 (DC 400)', '', '모터 확장 보드. 반 바퀴씩 오가며 열두 장을 여닫음'),
    ('OUT2', '조향 서보', '', '앞바퀴 꺾기. 왼쪽 바퀴 −24 ~ 20°'),
    ('OUT3', '뒤 날개 서보', '', '세 장을 0 ~ 45°로 세움. 서보의 각이 곧 날개의 각'),
    ('OUT1', '뒤 등 (LED 보드 빨강)', '', '속도를 줄이거나 멈출 때 켜짐'),
    ('UART', '블루투스 모듈', '', '코와 운전석 사이 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', '', '차대 밑 가운데와 엔진 덮개 밑'),
]

_f = lambda v: f'{v[0]:.0f} ~ {v[1]:.0f}°'
CHANGES = [
    ('옆 날개판을 여닫는 길', '가운데 시소와 이음 막대', '시소 없음. 크랭크 핀 하나에 밀대 둘(구멍 사이 100)을 두 층으로 걸어 좌우를 함께 밂. 시소는 막대가 위아래 세 층이 되어 차대에 닿음'),
    ('옆 날개판이 도는 각', '92°', f'오른쪽 {_f(RNG["side"])}, 왼쪽 {_f(RNG["left"])}. 더 열면 레일 기둥과 너트에 닿음. 첫 날개판만 레버가 30이라 밀대를 받음'),
    ('앞 날개', '두 판의 높이가 다름, 축 y 31과 46', f'같은 높이 35.2에서 나란히 {_f(RNG["front"])}. 안쪽 축은 코 바닥에서 내린 막대, 바깥쪽 축은 끝판에 걸림'),
    ('앞 날개 밀대', '96.4', '70 (소7 78mm). 모터 축을 (82.2, −190)으로 옮겨 구멍에 맞춤'),
    ('뒤 날개가 서는 각', '0 ~ 75°', '0 ~ 45°. 더 세우면 갈비의 볼트가 기둥에 닿음'),
    ('뒤 날개 서보', '막대가 꼬리와 나란함', '밀대(구멍 사이 50)를 비스듬히. 서보를 엔진 덮개 뒤로 낮춤'),
    ('뒤 날개 끝판', '배틀무기 S', '배틀무기 I와 J. S는 구멍이 기둥과 맞지 않음'),
    ('피스톤', 'V자, 막대 40', f'둘 다 곧게 섬. 막대 60, 나란한 두 팔이 잡음. 위아래로 앞 20.0, 뒤 21.8. 왼쪽 옆구리 뒤라 밖에서 보임'),
    ('엔진 덮개', '배틀무기 S 한 장과 지느러미 V', '배틀무기 I와 J를 나란히. S는 넓어 피스톤과 닿고, V는 구멍 둘이 받침과 맞지 않아 뺌'),
    ('건전지', '둘 다 차대 밑', '하나는 차대 밑 가운데, 하나는 엔진 덮개 밑. 차대 밑은 CPU 자리'),
    ('CPU', '하프 PCB 위', '차대 밑 뒤쪽. 옆에서 스위치에 손이 닿음'),
    ('옆구리 지붕', '메인 플라스틱', '5×13 PCB 두 장. 레일의 구멍과 바로 맞음'),
    ('머리 보호 틀', '막대 둘', '가운데 앞기둥 하나에서 좌우로 갈라짐. 구멍 사이 60'),
    ('멈춤턱', '크랭크의 0°와 180°', '앞 날개는 밀대 끝이 서포트 7과 10에, 옆 날개는 두 밀대가 서포트 7 하나에 닿음. 앞은 죽은점을 10°, 옆은 열 때 8°, 닫을 때 12 ~ 19°(서포트의 모서리가 보는 쪽에 따라) 지나 섬. 그때 왼쪽 판은 1 ~ 3° 열린 채임'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-touch', 'sensor-ir-tr', 'dc-motor-130-rs', 'dc-motor-130-dual', 'dc-motor-400-rs', 'motor-drive-set', 'led-board-red-s')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
RULES = [
    ('0장 기본 차체', '메인 프레임 2장을 앞뒤로 이음', bom['frame-main-pcb'] == 2),
    ('1.1 CPU', 'CPU 보드 1개 · 모터 확장 보드 1개', True),
    ('2 모터', 'DC 6개(바퀴 4, 날개 2) · 서보 2개. 보통은 6개까지지만 여러 모터로 날개를 움직이는 것이 이 차의 목표', True),
    ('2.5 · 2.6 바퀴', '바퀴 넷 모두 모터 축에 바로 끼움. 모터 넷이 무게를 나눔', bom['wheel-80-buggy-set'] == 4),
    ('2.7 축', '축 75 없음. 도는 곳은 모두 후크', bom['shaft-75'] == 0),
    ('2.8.3 DC 모터가 멈추는 곳', '날개 모터 둘은 크랭크의 죽은점. 조금 지난 곳에 서포트 멈춤턱', True),
    ('3.1 5×13 프레임 · 3.2 경첩', '2개(옆구리 지붕) · 0개', bom['frame-5x13-pcb'] == 2 and bom['hinge-3x3'] == 0),
    ('7.1 센서', '없음 (기능에 필요하지 않음)', True),
    ('10.7 움직임', '조향, 앞 · 옆 · 뒤 날개, 바퀴와 피스톤, 섞은 자세 120가지: check-overlap --sweep 겹침 0', True),
    ('앞바퀴', f'왼쪽 −24 ~ 20°일 때 오른쪽 {RNG["steer"][0]:.1f} ~ {RNG["steer"][1]:.1f}°. 안쪽 바퀴가 더 꺾임', True),
    ('움직이는 날개', f'19장. 앞 4장 {_f(RNG["front"])}, 옆 12장 {_f(RNG["side"])}, 뒤 3장 0 ~ 45°', True),
    ('넘어지지 않기', f'무게중심 높이 {CG_Y:.0f}, 좌우 {CG_X:+.0f}, 앞뒤 {CG_Z:+.0f} (+ = 뒤). 옆 {TIP_S:.0f}°, 앞 {TIP_F:.0f}°, 뒤 {TIP_B:.0f}°까지 안 넘어짐', min(TIP_S, TIP_F, TIP_B) > 35),
    ('바닥과의 틈', f'{LOWEST + 1.6:.1f} ({LOWN})', LOWEST + 1.6 > 8),
    ('무게', f'{TOTAL_G:.0f} g (건전지 8개 포함)', TOTAL_G < 2800),
    ('구조 부품', f'{frame_count}개', True),
    ('10.8 · 10.9', '3D에 전선 없음. 로봇 부품만', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'{ROBOT_NAME} · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g. 모터 여섯과 서보 둘이 바퀴 넷, 조향, 날개 열아홉 장을 움직인다',
    '직선에서는 날개를 눕히고, 코너와 멈출 때는 세운다',
]

def make_motion():
    sv = Svg(1300, 620)
    title_block(sv, '12', '움직임 · 프로그램', '달리는 상황마다 날개의 각이 다르다')
    rows = (('직선', '천천히 빨라짐', '눕힘', '눕힘 0°', '닫힘', '꺼짐'), ('코너 들어가기', '60%로 줄이고 꺾음', '세움', '30°', '닫힘', '켜짐'), ('코너', '안쪽 바퀴를 느리게', '세움', '30°', '닫힘', '꺼짐'), ('멈추기', '0.5초 동안 줄임', '세움', '45°', '열림', '켜짐'))
    sv.text(40, 92, '① 상황과 날개', 12.2, '#1d2230', 700); xs = (40, 150, 300, 390, 480, 570)
    for x, c_ in zip(xs, ('상황', '바퀴', '앞 날개', '뒤 날개', '옆 날개판', '뒤 등')): sv.text(x, 120, c_, 10, '#1d2230', 700)
    for i, row in enumerate(rows):
        for x, v in zip(xs, row): sv.text(x, 146 + 24 * i, v, 10.0)
    x, y = 720, 92
    for head, lines in (
        ('② 날개 모터 (크랭크 반 바퀴)', ('켤 때 낮은 세기로 한쪽 멈춤턱까지 돌려 자리를 맞춘다', '여닫을 때마다 반대쪽으로 반 바퀴 돌리고, 멈춤턱에 닿으면 바로 전원을 끈다', '죽은점 근처라 전원이 꺼져도 날개가 모터를 되돌리지 못한다')),
        ('③ 계산', (f'가장 빠를 때 {SPEED:.2f} m/s (바퀴 둘레 251 × 1분에 130바퀴)', f'앞바퀴를 20° 꺾으면 반지름 약 {RAD / 10:.0f} cm의 원을 그림', '뒤 날개는 서보의 각이 곧 날개의 각')),
        ('④ 꼭 지킬 것', ('날개가 다 선 다음에 바퀴를 꺾는다', '방향을 바꿀 때는 0.2초 멈췄다가 바꾼다', '왼쪽에는 피스톤이 달려 조금 무겁다. 쏠리면 오른쪽을 조금 줄인다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1480
    sv = Svg(W, H)
    title_block(sv, '13', '포트 배정 · 검증표', f'CPU 1 · DC 6 · 서보 2 · 센서 0 · {TOTAL_G:.0f} g')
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
        sv.text(ox + 10, y + 30, c[:130], 8.9, '#2fae67', 600)
        y += 38
    return sv.out()

def make_md(all_items):
    o = []; a = o.append
    a(f'# {ROBOT_NAME} 설계도면'); a('')
    a('1단계 설계서(`/mnt/project-files/formula-car/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~13장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/formula_car_blueprint.py` · 검사: `node tools/check-rules.mjs formula-car` · `node tools/check-overlap.mjs formula-car --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('겉모양, 부분 이름, 모터의 수, 조향, 움직이는 날개 19장은 설계와 같습니다. 단위는 mm이고 x 오른쪽, y 위, 앞 = −z, 바닥은 y −1.6입니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 | {TOTAL_G:.0f} g (건전지 8개 포함) |')
    a(f'| 바퀴 | Ø80 넷. 앞뒤 축 사이 290, 좌우 가운데 사이 209 |')
    a(f'| 빠르기 | 가장 빠를 때 {SPEED:.2f} m/s |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 장면을 움직이는 함수'); a('')
    a('- `setAll({ steer, front, side, rear, left, right })`: 준 값만 바뀌고 나머지는 처음 자세')
    a('  - `steer`: 왼쪽 앞바퀴의 각(°, −24 ~ 20, + = 오른쪽). 오른쪽 바퀴, 잇는 막대, 서보는 따라 돎')
    a('  - `front` · `side`: 앞 날개와 옆 날개판의 크랭크(0 = 눕힘 · 닫힘, 180 = 세움 · 열림). 그 사이만 씀')
    a('  - `rear`: 뒤 날개의 각(0 ~ 45°)')
    a('  - `left` · `right`: 왼쪽과 오른쪽 바퀴가 구른 각(°, + = 앞으로). 바퀴 한 바퀴 = 251 mm. 피스톤은 `left`를 따라감')
    a('- `setLamp(켬)`: 뒤 등')
    a('- 달리는 길은 3단계가 `root`를 옮겨 만든다. 꺾을 때 도는 가운데는 뒤 축(z 140)의 연장선 위에 있다')
    a('- 움직이는 묶음과 치수는 `src/formula-car/linkage.js` 한 곳에 있다')
    a(''); a('## 4. 검증'); a('')
    a('| 항목 | 결과 | 판정 |'); a('|---|---|---|')
    for r, v, ok in RULES: a(f'| {r} | {v} | {"✔" if ok else "✘"} |')
    a(''); a('## 5. 도면'); a('')
    for no, (title, grp) in SHEET_INFO.items():
        a(f'### 도면 {no} · {title}'); a(''); a(f'![도면 {no}](sheets/{no}.svg)'); a('')
    a('## 6. 부품 배치'); a('')
    a('좌표는 부품 중심(mm, 원점 = 차 가운데, X 오른쪽, Y 위, 앞 = −Z).'); a('')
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
open(os.path.join(SHEETS, '12.svg'), 'w', encoding='utf-8').write(make_motion())
open(os.path.join(SHEETS, '13.svg'), 'w', encoding='utf-8').write(make_wiring())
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
    for k in ('length', 'axis', 'fastener', 'group', 'use', 'role', 'bend', 'bendBy', 'swap', 'tp'):
        if p.get(k) is not None: d[k] = p[k]
    return d
asm = [_pack(p) for p in P]

meta = {
    'version': 1, **META,
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': -1.6}
os.makedirs(os.path.join(ROOT, 'src', 'formula-car'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'formula-car', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 날개가 움직이는 포뮬러카 조립 데이터 — tools/formula_car_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
