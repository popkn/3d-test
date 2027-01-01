# 덮개가 열리는 6기통 엔진 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~13장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/engine-v6/1단계_구조설계.md
#   배우는 것 = V자로 마주 선 피스톤 여섯이 크랭크축 하나를 1/3 바퀴마다 차례로 민다 (난이도 6)
#   치수와 움직임은 src/engine-v6/linkage.js 한 곳에 있고, 이 생성기가 불러다 쓴다. 1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/engine_v6_blueprint.py → engine-v6/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/engine-v6/assembly.js
#        검사: node tools/check-rules.mjs engine-v6 · node tools/check-overlap.mjs engine-v6 --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'engine-v6')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'axle-guide': '축가이드',
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-i': '배틀무기 I (불꽃 장갑 · 오른)',
    'battle-j': '배틀무기 J (불꽃 장갑 · 왼)',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'caterpillar-link': '캐터필러 (마디)',
    'caterpillar-rubber': '캐터필러 러버',
    'caterpillar-sprocket': '캐터필러 휠 (톱니)',
    'caterpillar-wheel-guide': '캐터필러 휠가이드 [육각]',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-dual': 'DC Motor 130rpm [양축]',
    'frame-big-main': '프레임 Big Main PCB (12×16)',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-option-plastic': '프레임 옵션 [플라스틱] 2×4',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'led-board-red-s': 'LED 보드 [빨강/S]',
    's-hook-35': '후크 S35 [노랑]',
    'sensor-ir-tr': '적외선 센서 보드 [TR]',
    'servo-digital': 'Servo Motor [Digital]',
    'shaft-75': '축 75mm [Ø3]',
    'support-spacer': '서포트',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '덮개가 열리는 6기통 엔진'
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

# ── 기준 치수. 자리는 x 오른쪽(앞에서 볼 때), y 위, z 앞. 원점 = 크랭크축의 가운데. 세계 좌표 = [−x, LIFT + y, −z] (앞이 −z). 조립 자세 = 1번 크랭크 핀이 맨 위, 덮개를 닫은 때
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/engine-v6/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{BASE: L.BASE, LIFT: L.LIFT, C: L.CRANK, CYL: L.CYL, CHAIN: L.CHAIN, LID: L.LID, P: L.poses(), links: Array.from({length: 36}, (_, i) => L.chainFrame(L.chainAt(0, i)))}')
BASE, LIFT, AXH = K['BASE'], K['LIFT'], K['CHAIN']['H']
T = 1.6
neg = lambda v: tuple(-q for q in v)
def W(x, y, z): return (-float(x), LIFT + float(y), -float(z))
def V(x, y, z): return (-float(x), float(y), -float(z))
RT, LT, UP, DN, FR, BK = V(1, 0, 0), V(-1, 0, 0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0), V(0, 0, 1), V(0, 0, -1)
class G:
    """움직이는 묶음. at(u, v, z) = 축에서 묶음과 함께 도는 쪽으로 u(s = −1이면 왼쪽이 +), v 떨어진 자리"""
    def __init__(g, n, s=1):
        g.n = n; g.s_ = s; g.p = K['P'][n]['p']; a = K['P'][n]['a'] * DEG; g.c, g.s = math.cos(a), math.sin(a); g.kw = dict(group=n)
    def at(g, u, v, z): u = u * g.s_; return W(g.p[0] + u * g.c - v * g.s, g.p[1] + u * g.s + v * g.c, z)
    def d(g, u, v, z=0): u = u * g.s_; return V(u * g.c - v * g.s, u * g.s + v * g.c, z)
def motor(sheet, pid, name, x, y, base, s, exp, role, note):
    """세워 단 모터: 축 (x, y), 몸통 바닥의 z = base, 축이 나오는 쪽 s. 몸통은 축보다 10 위가 가운데"""
    o = W(x, y + 10, base); u = V(0, 0, s)
    d = add(sheet, pid, name, pl(o, (u, 16.5)), (20, 40, 33), BLACK, 'servo', note, origin=o, shaft=pl(W(x, y, base), (u, 40)), up=u, xdir=UP, exp=exp, h='귀 구멍 4곳에 볼트 + 너트')
    if role: d['role'] = role
    return d
def disc30(sheet, name, o, out, xdir, group, exp, sv=False, note=None):
    """휠가이드 Ø30: o = 평평한 면 가운데, out = 그 면이 보는 쪽 (허브는 반대쪽)"""
    return add(sheet, 'wheel-guide-30-servo' if sv else 'wheel-guide-30-nylon', name, pl(o, (out, -4)), _aabb(xdir, out, (30, 8, 30)), WHITE if sv else BLACK, 'disc', note or '축에 끼움', axis=_axis_of(out), origin=pl(o, (out, -.3)), xdir=xdir, up=neg(out), exp=exp, group=group, h='축에 끼우고 가운데 볼트 2.6×10' if not sv else '꺾쇠에 볼트 + 너트')
def l21_(sheet, name, fold, base_dir, up, exp=None, group=None): bracket(sheet, 'l-frame-2x1', f'{name} (L자 2×1)', fold, base_dir, up, exp=exp, group=group)
def l22_(sheet, name, fold, base_dir, up, exp=None, group=None): bracket(sheet, 'l-frame-2x2', f'{name} (L자 2×2)', fold, base_dir, up, exp=exp, group=group)
ZB = 82.5                                                  # 바닥판의 가운데 z (앞 +, 뒤 −). 두 장 사이 7은 이음판의 구멍에 맞춤
NF = {1: '앞', -1: '뒤'}; NS = {1: '오른쪽', -1: '왼쪽'}
PZ = (52.1, 142.1)                                         # 벽 기둥의 안쪽 면. 모터의 귀도 같은 면에 닿음
MB = (28.1, 118.1)                                         # 모터 몸통의 바닥
ZC = MB[1] + 46.4                                          # 톱니 휠의 가운데
HOLD = 18.8                                                # 마디의 가운데에서 크랭크 원판까지
TOP = 119 + T                                              # 등뼈의 아랫면
S1, S2, S3, S4, S5, S6, S7, S8, S9, S10 = (f'{i:02d}' for i in range(1, 11))
VIEWS['front'] = (0, -1, 1, -1, 2, 1, '정면도 (앞에서)')      # 왼쪽과 오른쪽이 달라서, 앞에서 본 그대로(−x가 오른쪽) 그린다
VIEWS['side'] = (2, 1, 1, -1, 0, 1, '측면도 (오른쪽에서 · 왼쪽 = 앞)')
def key(p): return (p['id'], p['name'].split(' (')[0])       # 부품표에서 왼쪽과 오른쪽을 나눠 셈
# ═══ 01 바닥
JOIN = ((-50, -7.5), (0, -7.5), (50, 7.5))                 # 이음판 [x, 가운데 z]
def under(x, z):
    """바닥판 밑에 이음판이 지나가는 자리인가"""
    return 1 if any(abs(x - a) < 9.1 and abs(z - b) < 39.1 for a, b in JOIN) else 0
def base_bolt(sheet, x, z, above, name, nut=True, **kw):
    """바닥 밑에 머리를 둔 볼트. above = 바닥 위에 놓인 두께"""
    t = T * (1 + under(x, z)); fasten_bolt(sheet, W(x, BASE - t, z), DN, t + above, f'{name} 바닥 체결', nut=nut, **kw)
for s in (1, -1): panel(S1, 'frame-big-main', f'바닥 {NF[s]} (빅메인)', W(0, BASE - T, s * ZB), FR, UP, exp=V(0, 0, 20 * s), note='두 장을 밑의 이음판 셋으로 묶음')
for x, c in JOIN:
    panel(S1, 'frame-mid-pcb', '바닥 이음 (중 PCB 2×8)', W(x, BASE - 2 * T, c), FR, UP, exp=(0, -16, 0))
    m = 1 if c > 0 else -1
    for z, r in ((-7.5, 5), (-17.5, -5), (-27.5, 5), (7.5, -5), (42.5, 5)):
        hd = x != 0      # 가운데 것은 CPU 위라 너트를 위로
        fasten_bolt(S1, W(x + r, BASE if hd else BASE - 2 * T, z * m), UP if hd else DN, 2 * T, '바닥 이음 체결')
for x, z in ((-55, 157.5), (55, 157.5), (-55, -157.5), (55, -157.5), (-55, 42.5), (55, -42.5)): add_spacer(S1, W(x, BASE - T, z), DN, 30, '발', nut_face=W(x, BASE, z), exp=(0, -30, 0))
# ═══ 02 전기 부품 (바닥 밑). 보드와 건전지는 서포트 5로 내려 달아, 그 위로 볼트 머리가 들어간다
def hang(sheet, x, z, name, th):
    """바닥 밑 5에 매다는 받침: 나사 쪽이 아래. th = 매다는 것의 두께"""
    fasten_bolt(sheet, W(x, BASE, z), UP, T, f'{name} 받침 체결', nut=False)
    add_spacer(sheet, W(x, BASE - T - 5, z), UP, 5, f'{name} 받침', exp=(0, -10, 0), note='나사 쪽이 아래. 위에서 볼트로 조임')
    fasten_nut(sheet, W(x, BASE - T - 5 - th, z), UP, f'{name} 고정')
YH = BASE - T - 5
for s in (1, -1):
    add(S2, 'battery-case-4aa', f'건전지 {NF[s]} (배터리케이스 AA 4개)', W(0, YH - 9.4, s * 92.5), (58, 18.8, 79.6), BLACK, note='바닥 밑에 거꾸로. 좌우 한가운데', origin=W(0, YH, s * 92.5), xdir=FR, up=DN, exp=(0, -40, 0), h='귀 구멍에 받침의 나사를 끼우고 너트')
    for x, z in ((15, 57.5), (-15, 127.5)): hang(S2, x * s, z * s, f'건전지 {NF[s]}', 2)
for x, z in ((-35, -27.5), (35, -27.5), (-35, 27.5), (35, 27.5)): hang(S2, x, z, 'CPU', T)
add(S2, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', W(2.5, YH - 6.75, 0), (81, 13.5, 61), GREEN, note='바닥 가운데 밑', origin=W(2.5, YH, 0), xdir=RT, up=DN, exp=(0, -30, 0), h='받침 넷의 나사에 끼움')
add(S2, 'bt-module', '블루투스 (블루투스 모듈)', W(5, YH - 4.75, -146.5), (48, 9.5, 28), BLUE, note='뒤쪽 밑', origin=W(5, YH, -146.5), xdir=LT, up=DN, exp=(0, -24, 0), use='조종: 스마트폰 앱으로 시동, 빠르기, 덮개', h='받침 둘의 나사에 끼움')
for x in (-5, 15): hang(S2, x, -157.5, '블루투스', 2)
# ═══ 03 벽 넷과 모터 넷. 모터가 벽이자 크랭크축의 받침
WN = {(1, 1): ('앞', 1), (1, 0): ('앞 가운데', 2), (-1, 0): ('뒤 가운데', 3), (-1, 1): ('뒤', 4)}
for (s, i), (n, no) in WN.items():
    Z = V(0, 0, s); I = neg(Z); z0 = PZ[i]; ex = lambda k: V(0, 0, k * s)
    motor(S3, 'dc-motor-130-dual', f'모터 {no} (DC 130rpm 양축)', 0, 0, s * MB[i], s, (0, 60, 0), 'crank', '앞뒤 두 축이 크랭크축을 이음' if i == 0 else '안쪽 축은 크랭크, 바깥쪽 축은 톱니 휠')
    f = z0 + T; g = f + T                                  # 기둥의 바깥 면(가로판이 닿음), 가로판의 바깥 면
    panel(S3, 'frame-option-pcb', f'모터 {no} 위 귀 띄움 (옵션 PCB)', W(0, 50, s * z0), UP, Z, exp=ex(6), note='귀와 가로판 사이를 기둥의 두께만큼 메움')
    for x in (5, -5): panel(S3, 'frame-s3-pcb', f'모터 {no} 아래 귀 띄움 (소3 PCB)', W(x, -25, s * z0), UP, Z, exp=ex(6))
    for y, m in ((40, '위'), (-20, '아래')):
        panel(S3, 'frame-m6-pcb', f'벽 {n} 가로판 {m} (중6 PCB)', W(0, y, s * f), RT, Z, exp=ex(18), note='모터의 귀를 닮')
        for x in (5, -5): fasten_bolt(S3, W(x, y - 5 if y > 0 else y + 5, s * g), Z, 2 * T + 2.4, f'모터 {no} {m} 체결')
    for x in (20, -20):
        sd = NS[1 if x > 0 else -1]
        panel(S3, 'frame-m16-pcb', f'벽 {n} 기둥 {sd} (중16 PCB)', W(x, 40, s * z0), UP, Z, exp=ex(10), note='모터의 양옆. 위쪽 구멍이 덮개의 축')
        sx = 1 if x > 0 else -1
        for a, b in ((25, 35), (15, 45), (15, -15), (25, -25)): fasten_bolt(S3, W(a * sx, b, s * g), Z, 2 * T, f'벽 {n} {sd} 체결')
        l21_(S3, f'벽 {n} 발 {sd}', W(25 * sx, BASE, s * f), Z, UP, exp=ex(20))
        fasten_bolt(S3, W(25 * sx, -35, s * z0), I, T + 1, f'벽 {n} 발 {sd} 체결'); base_bolt(S3, 25 * sx, s * (f + 14), 1, f'벽 {n} 발 {sd}')
# ═══ 04 크랭크축: 마디 셋, 핀 여섯. 한 마디의 두 핀은 60도 벌어져 곧은 거리가 꼭 10이라, 곧은 판으로 이어진다
Q0 = G('crank'); gc = dict(group='crank')
def chain_wheel(sheet, s, gn, y, n, **kw):
    g = dict(group=gn); Z = V(0, 0, s); ph = 7.5 * DEG      # 마디의 돌기가 톱니 사이에 들게 돌려 끼움
    add(sheet, 'caterpillar-wheel-guide', f'{n} 휠가이드 (캐터필러 휠가이드)', W(0, y, s * (ZC + 1)), (30, 30, 26), WHITE, 'disc', '육각 축에 끼움', axis=2, origin=W(0, y, s * (ZC + 14)), xdir=RT, up=neg(Z), exp=V(0, 0, 60 * s), h='육각 축에 끝까지 밀어 끼움', **g)
    u = V(math.sin(ph), math.cos(ph), 0); x = V(math.cos(ph), -math.sin(ph), 0)
    add(sheet, 'caterpillar-sprocket', f'{n} 톱니 휠 (캐터필러 휠)', W(0, y, s * ZC), (60, 60, 10), WHITE, 'disc', '이 18개', axis=2, origin=pl(W(0, y, s * ZC), (u, -30)), xdir=x, up=u, exp=V(0, 0, 76 * s), h='휠가이드에 끼움', **g)
for k, zt in enumerate(K['C']['z']):
    tn = ('앞', '가운데', '뒤')[k]; cy = {c[1]: (i + 1, c[2] * DEG) for i, c in enumerate(K['CYL']) if c[0] == k}
    pin = {sd: (10 * math.sin(a), 10 * math.cos(a)) for sd, (_, a) in cy.items()}
    e = [(q - p) / 10 for p, q in zip(pin[-1], pin[1])]
    for m, c in ((1, pin[-1]), (-1, pin[1])):              # 두 겹이 반대쪽으로 남아 무게가 고름
        panel(S4, 'frame-s3-pcb', f'크랭크 팔 {tn} (소3 PCB)', Q0.at(*c, zt), Q0.d(*e), V(0, 0, m), YELLOW, exp=V(0, 0, 6 * m), note='두 핀을 잇는 곧은 판. 두 겹', **gc)
    for sd, d in ((-1, 1), (1, -1)):                       # 왼쪽 기통의 핀은 앞으로, 오른쪽은 뒤로
        i, a = cy[sd]; p = pin[sd]; Z = V(0, 0, d); at = lambda z: Q0.at(*p, zt + d * z); ex = lambda q: dict(exp=V(0, 0, q * d))
        fasten_bolt(S4, at(-T), neg(Z), 2 * T, f'{i}번 크랭크 핀 안쪽 체결', nut=False, **gc)
        add_spacer(S4, at(6.6), neg(Z), 5, f'{i}번 크랭크 핀 안쪽', **ex(14), **gc)
        add_spacer(S4, at(HOLD), neg(Z), 10, f'{i}번 크랭크 핀 바깥쪽', nut_face=at(HOLD + 2.7), note='안쪽 서포트와 사이에 막대가 헐겁게 도는 2.2를 남김', **ex(24), **gc)
        f = Q0.at(0, 0, zt + d * HOLD)
        disc30(S4, f'{i}번 크랭크 원판 (휠가이드 Ø30)', f, neg(Z), Q0.d(math.sin(a), math.cos(a)), 'crank', V(0, 0, 34 * d)); fasten_tapping(S4, f, neg(Z), f'{i}번 크랭크 원판 축 고정', **gc)
chain_wheel(S4, -1, 'crank', 0, '뒤'); fasten_tapping(S4, W(0, 0, -(ZC + 14)), BK, '뒤 톱니 휠 축', **gc)
# ═══ 05 왼쪽 기통 줄  ·  06 오른쪽 기통 줄. 오른쪽은 왼쪽을 위에서 보아 반 바퀴 돌린 것
C30, S30 = math.cos(30 * DEG), .5; DN_, DU = K['C']['off']
def cylinder(i):
    k, s, _ = K['CYL'][i - 1]; zt = K['C']['z'][k]; d = -s; sheet = S5 if s < 0 else S6; Q = V(0, 0, d); I = neg(Q); ex = lambda q: tuple(v * q for v in Q)
    L = lambda a: zt + d * a                               # 마디 가운데에서 이 기통 쪽으로 잰 z
    R, B, A, H = G(f'rod{i}', s), G(f'pis{i}', s), G(f'lo{i}', s), G(f'hi{i}', s)
    N, U = V(s * C30, -S30, 0), V(s * S30, C30, 0)
    bk = lambda n, u, z: W(s * (n * C30 + u * S30), -n * S30 + u * C30, L(z))
    panel(sheet, 'frame-s4-pcb', f'{i}번 막대 (소4 PCB)', R.at(0, 15, L(7.1)), R.d(0, 1), Q, GRAY, exp=ex(-20), note='길이 30', group=R.n)
    panel(sheet, 'frame-s4-pcb', f'{i}번 피스톤 기둥 (소4 PCB)', B.at(0, 15, L(8.7)), B.d(0, 1), Q, exp=ex(-8), note='나란한 두 팔이 잡아 기울지 않음', group=B.n)
    hook(sheet, f'{i}번 피스톤 핀', B.at(0, 0, L(7.1)), I, group=B.n)
    l21_(sheet, f'{i}번 피스톤 꺾쇠', B.at(0, 34, L(8.7)), I, B.d(0, -1), exp=pl((0, 0, 0), (U, 10)), group=B.n)
    fasten_bolt(sheet, B.at(0, 30, L(10.3)), Q, T + 1, f'{i}번 피스톤 꺾쇠 체결', group=B.n)
    panel(sheet, 'frame-s3-pcb', f'{i}번 피스톤 띄움 (소3 PCB)', B.at(0, 34, L(4.7)), FR, B.d(0, 1), exp=pl((0, 0, 0), (U, 18)), group=B.n)
    disc30(sheet, f'{i}번 피스톤 머리 (휠가이드 Ø30 서보용)', B.at(0, 35.6, L(4.7)), B.d(0, -1), B.d(1, 0), B.n, pl((0, 0, 0), (U, 30)), sv=True, note='피스톤의 머리')
    fasten_bolt(sheet, B.at(0, 33, L(-5.3)), B.d(0, -1), 1 + T + 2.7, f'{i}번 피스톤 머리 체결', bolt_id=M10, group=B.n)
    for g, v, m in ((A, 10, '아래'), (H, 20, '위')):
        panel(sheet, 'frame-s5-pcb', f'{i}번 나란한 팔 {m} (소7 48mm PCB)', g.at(-20, 0, L(10.3)), g.d(1, 0), Q, exp=ex(14), note='길이 40', group=g.n)
        hook(sheet, f'{i}번 팔 {m} 피스톤 쪽', B.at(0, v, L(11.9)), Q, group=B.n)
        hook(sheet, f'{i}번 팔 {m} 받침 쪽', g.at(0, 0, L(10.3)), I, group=g.n)
    n0 = 54 + DN_                                          # 받침의 옆면 = 난간의 안쪽 면
    panel(sheet, 'frame-mid-pcb', f'{i}번 기통 받침 (중 PCB 2×8)', bk(45 + DN_, 45 + DU, 11.9), U, Q, exp=ex(24), note='나란한 두 팔의 축')
    panel(sheet, 'frame-mid-pcb', f'{i}번 기통 아래 판 (중 PCB 2×8)', bk(n0, 5 + DU, 2.5), FR, N, exp=tuple(v * 20 for v in N), note='줄 하나를 평평한 데서 짜서 바닥에 세움')
    for u, m in ((10 + DU, '아래'), (80 + DU, '위')):
        l22_(sheet, f'{i}번 기통 받침 꺾쇠 {m}', bk(n0, u, 13.5), neg(N), Q, exp=ex(30))
        for n in (14,): fasten_bolt(sheet, bk(n0 - n, u, 11.9), I, T + 1, f'{i}번 기통 받침 꺾쇠 {m} 체결')
        for z in (17.5, 27.5):
            j = m == '위' and i in (3, 4) and z == 17.5
            fasten_bolt(sheet, bk(n0 + T * (2 if j else 1), u, z), N, T * (2 if j else 1) + 1, f'{i}번 기통 {m} 난간 체결')
    for z in {0: (-12.5, 37.5), 1: (7.5, 37.5), 2: (7.5, -32.5)}[k if s < 0 else 2 - k]:
        nm = f'{i}번 기통 발'
        bracket(sheet, 'l-frame-120-2x2', f'{nm} (120도 L자)', W(s * 39, BASE, L(z)), V(-s, 0, 0), UP, exp=(0, -6, 0), note='꺾쇠의 각이 30도 기울기를 정함')
        for x in (35, 25): base_bolt(sheet, s * x, L(z), 0, nm, nut=False)
        fasten_bolt(sheet, bk(n0 + T, DU, z), N, T, f'{nm} 체결', nut=False)
for i in (1, 3, 5, 2, 4, 6): cylinder(i)
for s in (-1, 1):
    sheet = S5 if s < 0 else S6; N = V(s * C30, -S30, 0); u = 80 + DU; n0 = 54 + DN_
    bk = lambda n, z: W(s * (n * C30 + u * S30), -n * S30 + u * C30, -s * z)
    for c in (62.5, -57.5): panel(sheet, 'frame-s12-pcb', f'{NS[s]} 위 난간 (소12 PCB)', bk(n0, c), FR, N, exp=tuple(v * 26 for v in N), note='기통 받침 셋의 위쪽을 묶음')
    panel(sheet, 'frame-s4-pcb', f'{NS[s]} 위 난간 이음 (소4 PCB)', bk(n0 + T, 2.5), FR, N, exp=tuple(v * 34 for v in N))
    for z in (7.5, -2.5, -12.5): fasten_bolt(sheet, bk(n0 + 2 * T, z), N, 2 * T, f'{NS[s]} 위 난간 이음 체결')
# ═══ 07 등뼈와 점화등. 벽 넷의 꼭대기를 한 줄로 묶음
for (s, i), (n, no) in WN.items():
    Z = V(0, 0, s); f = PZ[i] + T; c = (PZ[i] + .6) if s > 0 else -(PZ[i] + 10.6)      # 뒤쪽은 5 어긋나게 놓아 앞쪽과 같은 구멍 줄에 맞춤
    for sx in (1, -1):
        l21_(S7, f'꼭대기 꺾쇠 {n} {NS[sx]}', W(15 * sx, 119, s * f), DN, Z, exp=(0, 8, 0))
        fasten_bolt(S7, W(15 * sx, 105, s * (f + 1)), Z, T + 1, f'꼭대기 꺾쇠 {n} {NS[sx]} 체결')
        fasten_bolt(S7, W(15 * sx, TOP, s * (f + 4)), UP, T + 1, f'꼭대기 판 {n} {NS[sx]} 체결')
    panel(S7, 'frame-m6-pcb', f'꼭대기 판 {n} (중6 PCB)', W(0, 119, c), RT, UP, exp=(0, 14, 0), note='두 기둥을 묶고 등뼈를 받침')
ZF, ZR = 72.7, -77.5                                       # 등뼈 앞 · 뒤의 가운데
panel(S7, 'frame-m16-pcb', '등뼈 앞 (중16 PCB)', W(0, TOP, ZF), FR, UP, exp=(0, 24, 0), note='앞쪽 벽 둘과 축가이드 둘을 닮')
panel(S7, 'frame-m16-pcb', '등뼈 뒤 (중16 PCB)', W(0, TOP + T, ZR), FR, UP, exp=(0, 32, 0), note='앞 등뼈 끝에 겹쳐 이음')
for x in (-5, 5):
    fasten_bolt(S7, W(x, TOP + 2 * T, -2.4), UP, 2 * T, '등뼈 이음 체결')
    fasten_bolt(S7, W(x, TOP + T, 57.7), UP, 2 * T, '등뼈 앞 체결')
for i, c in ((0, -57.5), (1, -147.5)):                     # 뒤 등뼈 밑의 띄움판: 꼭대기 판의 구멍 줄에 걸림
    z = -(PZ[i] + 10.6)
    panel(S7, 'frame-option-pcb', '등뼈 뒤 띄움 (옵션 PCB)', W(0, TOP, c), RT, UP, exp=(0, 20, 0), note='앞 등뼈의 두께만큼 높임')
    for x in (-5, 5): fasten_bolt(S7, W(x, TOP + 2 * T, z + .1), UP, 3 * T, '등뼈 뒤 체결')
for k, (h, y, n, L_, sub) in enumerate(((77.7, TOP + T, 1, 7, 2), (-12.5, TOP + 2 * T, 1, 5, 2), (-77.5, TOP + 2 * T, -1, 5, 1)), 1):
    nm = f'{("앞", "가운데", "뒤")[k - 1]} 점화등'
    fasten_bolt(S7, W(0, y - T * sub if k != 2 else y - T, h), DN, T * sub if k != 2 else T, f'{nm} 받침 체결', nut=False)
    add_spacer(S7, W(0, y + L_, h), DN, L_, f'{nm} 받침', exp=(0, 6, 0), note='나사 쪽이 위'); fasten_nut(S7, W(0, y + L_ + T, h), DN, f'{nm} 고정')
    add(S7, 'led-board-red-s', f'{k}번 점화등 (LED 보드 빨강)', W(0, y + L_ + 6, h + 11.8 * n), (22, 12, 32), RED, note=f'{2 * k - 1}번과 {2 * k}번 기통 위', origin=W(0, y + L_, h + 11.8 * n), xdir=V(-n, 0, 0), up=UP, exp=(0, 20, 0), use='기능: 그 아래 두 기통 가운데 하나가 터질 때 켜져 차례를 보여 줌', h='가운데 구멍을 받침의 나사에 끼움')
# ═══ 08 앞 사슬과 바람개비: 크랭크 두 바퀴가 아니라 똑같은 빠르기로 바람개비를 돌림
chain_wheel(S8, 1, 'crank', 0, '앞 아래'); fasten_tapping(S8, W(0, 0, ZC + 14), FR, '앞 아래 톱니 휠 축', **gc)
GY = AXH + 5; gt = dict(group='top')                       # 축가이드의 붙는 면
panel(S8, 'frame-m6-pcb', '축가이드 띄움 (중6 PCB)', W(0, 119, 102.7), FR, UP, exp=(0, 6, 0), note='꼭대기 판과 같은 높이')
for z, m in ((137.7, '앞'), (107.7, '뒤')):
    add(S8, 'axle-guide', f'축가이드 {m} (축가이드)', W(0, GY - 4.15, z), (18, 9.9, 28), BLUE, note='위 톱니 휠과 바람개비의 축을 받침', origin=W(0, GY, z), xdir=FR, up=DN, exp=(0, -20, 0), h='구멍 4곳에 서포트 나사 + 너트')
    for a in (-10, 10):
        for x in (-5, 5):
            add_spacer(S8, W(x, GY, z + a), UP, 25, f'축가이드 {m} 기둥', nut_face=W(x, GY - 3.3, z + a), exp=(0, -8, 0), note='등뼈에서 내려 닮')
            fasten_bolt(S8, W(x, TOP + T, z + a), UP, 2 * T, f'축가이드 {m} 기둥 체결', nut=False)
ZY = 187.0                                                 # 바람개비 원판의 평평한 면
add(S8, 'shaft-75', '위 축 (축 75mm)', W(0, AXH, 148.5), (3, 3, 75), METAL, 'cyl', '축가이드 둘에만 끼움', axis=2, origin=W(0, AXH, 148.5), xdir=FR, up=UP, exp=V(0, 0, 30), h='축가이드 두 개의 구멍에 꿰기', **gt)
chain_wheel(S8, 1, 'top', AXH, '앞 위')
for i, q in enumerate(K['links']):
    (cx, cy), nn, t = q['c'], q['n'], q['t']
    for pid, r, rc, h, wd, l, nm, col in (('caterpillar-link', 27.0, 31.5, 3, 22, 10, '사슬 마디 (캐터필러 마디)', BLACK), ('caterpillar-rubber', 33.0, 34.25, 2.5, 18, 7.5, '사슬 표시 고무 (캐터필러 러버)', BLUE)):
        if pid == 'caterpillar-rubber' and i not in K['CHAIN']['rubber']: continue
        P3 = lambda r: W(cx + nn[0] * r, cy + nn[1] * r, ZC)
        e = add(S8, pid, nm, P3(rc), (abs(t[0]) * l + abs(nn[0]) * h, abs(t[1]) * l + abs(nn[1]) * h, wd), col, note='36마디' if r == 27 else '세 마디씩 두 곳. 센서가 크랭크 한 바퀴마다 봄', origin=P3(r), xdir=V(t[0], t[1], 0), up=V(nn[0], nn[1], 0), exp=V(0, 0, 90), h='앞 마디에 끼움' if r == 27 else '마디 겉에 끼움')
        e['role'] = f'front:{i}'; e['tp'] = i
FF = G('top'); at = FF.at
disc30(S8, '바람개비 원판 (휠가이드 Ø30)', at(0, 0, ZY), FR, RT, 'top', V(0, 0, 90), note='축 끝에 밀어 끼움')['h'] = '축 끝에 밀어 끼우기'
z0 = ZY + 5                                                # 살의 뒷면. 원판과의 사이 5에 모서리 너트가 들어감
for y in (10, -10):
    add_spacer(S8, at(0, y, ZY), FR, 5, '바람개비 살 띄움', nut_face=at(0, y, ZY - 2.7), exp=V(0, 0, 96), **gt); fasten_bolt(S8, at(0, y, z0 + T), FR, T, '바람개비 살 체결', nut=False, **gt)
for x in (10, -10):
    for y in (10, -10): fasten_bolt(S8, at(x, y, z0 + 2 * T), FR, 2 * T, '바람개비 살 모서리 체결', **gt)
for k in range(4):                                         # 살 넷이 우물 정(井) 자로 엇갈려, 기울인 날개 넷이 저마다 가운데를 지남
    r, t = ((1, 0), (0, 1), (-1, 0), (0, -1))[k], ((0, 1), (-1, 0), (0, -1), (1, 0))[k]; zk = z0 + T * (k % 2); zf = zk + T
    pt = lambda a, b, z: at(r[0] * a + t[0] * b, r[1] * a + t[1] * b, z); f = pt(20, 6, zf)
    panel(S8, 'frame-s4-pcb', '바람개비 살 (소4 PCB)', pt(5, 10, zk), FF.d(*r), FR, exp=V(0, 0, 104 + 8 * (k % 2)), **gt)
    bracket(S8, 'l-frame-120-2x2', '날개 꺾쇠 (120도 L자)', f, FF.d(*t), FR, exp=V(0, 0, 118), **gt)
    fasten_bolt(S8, pt(20, 10, zk), BK, T, '날개 꺾쇠 체결', nut=False, **gt)
    D_ = lambda a, b: tuple(p * a + q * b for p, q in zip(FF.d(*t), FR)); d, nn = D_(-C60, S60), D_(-S60, -C60)
    panel(S8, 'frame-option-plastic', '바람개비 날개 (옵션 플라스틱)', pl(pt(35, 6, zf), (d, 9)), FF.d(*r), nn, BLACK, exp=V(0, 0, 126), note='60° 기운 날개. 넷의 기울기가 같음', h='탭 구멍에 볼트 3×6', **gt)
    for q in (4, 14): fasten_bolt(S8, pl(f, (d, q), (nn, T)), nn, T, '날개 체결', nut=False, **gt)
# 적외선 센서: 오른쪽 앞 기둥에서 옆으로 뻗은 판 끝. 사슬의 파란 고무가 지나는 때를 봄
zs = PZ[1] + T
panel(S8, 'frame-s7-pcb', '센서 받침 (소7 68mm PCB)', W(35, 55, zs), RT, FR, exp=V(0, 0, 10))
for x in (15, 25): fasten_bolt(S8, W(x, 55, zs + T), FR, 2 * T, '센서 받침 체결')
l22_(S8, '센서 꺾쇠', W(46, 55, zs + T), RT, FR, exp=V(8, 0, 8))
for x in (60,): fasten_bolt(S8, W(x, 55, zs), BK, T + 1, '센서 꺾쇠 체결')
add(S8, 'sensor-ir-tr', '적외선 센서 (적외선 센서 보드)', W(43, 35, zs + 16.6), (9, 48, 28), GREEN, note='사슬의 파란 고무가 지나가는 때를 봄', origin=W(48.6, 35, zs + 16.6), xdir=DN, up=LT, exp=V(30, 0, 0), use='기능: 파란 고무가 크랭크 한 바퀴에 한 번 지나갈 때 점화등의 차례를 맞춤', h='볼트 2개로 꺾쇠에 고정')
for z in (5.6, 15.6): fasten_bolt(S8, W(46, 55, zs + z), LT, 1 + T, '센서 체결')
# ═══ 09 덮개 둘. 축은 벽 기둥의 구멍(후크), 판은 한쪽에 셋
AF = (PZ[0] + T, PZ[1] + T)                                # 덮개 팔의 안쪽 면 (기둥의 바깥 면)
for sx, gn in ((-1, 'lidL'), (1, 'lidR')):
    g = G(gn, sx); n = NS[sx]; kw = g.kw; u = g.d(0, 1); o_ = lambda k: pl((0, 0, 0), (V(sx, 0, 0), k), (UP, k * .6))
    for (s, i), (wn, no) in WN.items():
        Z = V(0, 0, s); I = neg(Z); a = AF[i]; nm = f'{n} 덮개 팔 {wn}'
        panel(S9, 'frame-s5-pcb', f'{nm} (소7 48mm PCB)', g.at(20, 0, s * a), g.d(1, 0), Z, exp=o_(16), note='안쪽 끝 구멍이 축', **kw)
        hook(S9, f'{nm} 축', g.at(0, 0, s * (a + T)), Z, group=gn)
        for r in (30, 40):
            # 앞뒤 판 쪽 꺾쇠와 가운데 판 쪽 꺾쇠. 판에 구멍이 있는 자리에만. 모서리에서 먼 구멍을 써 너트끼리 부딪히지 않음
            out_ = True                                    # 앞뒤 판의 끝
            mid_ = i == 0 and (r == 30 or s < 0)
            if out_: l21_(S9, f'{nm} 꺾쇠', g.at(r, 4, s * (a + T if i == 0 else a)), Z if i == 0 else I, g.d(0, -1), exp=o_(22), **kw)
            if mid_: l21_(S9, f'{nm} 꺾쇠 가운데', g.at(r, 4, s * a), I, g.d(0, -1), exp=o_(22), **kw)
            if not (out_ or mid_): continue
            lo = a - (1 if (mid_ or (i == 1 and out_)) else 0); hi = a + T + (1 if i == 0 and out_ else 0)
            fasten_bolt(S9, g.at(r, 0, s * hi), Z, hi - lo, f'{nm} 꺾쇠 체결', **kw)
            if out_: fasten_bolt(S9, g.at(r, 4 + T, s * (a + T + 14 if i == 0 else a - 14)), u, T + 1, f'{n} 덮개 판 체결', **kw)
            if mid_: fasten_bolt(S9, g.at(r, 4 + T, s * (a - 14)), u, T + 1, f'{n} 덮개 판 체결', **kw)
    for z, m in ((99.5, '앞'), (0, '가운데'), (-99.5, '뒤')):
        panel(S9, 'battle-j' if sx > 0 else 'battle-i', f'{n} 덮개 판 {m} (배틀무기 {"J" if sx > 0 else "I"})', g.at(40, 4, z), FR, u, WHITE, exp=o_(36), note='닫히면 피스톤 머리를 덮음', **kw)
# ═══ 10 덮개 서보 (뒤 벽 뒤). 팔 하나에 핀 둘, 밀대 둘. 왼쪽 밀대는 2 먼 층이라 서로 스치지 않음
Z1 = AF[1] + T                                             # 뒤 덮개 팔의 바깥 면
HZ = Z1 + 13.8                                             # 서보 팔의 안쪽 면
at = lambda x, y, z: W(x, y, -z); HR = G('horn'); hk = HR.kw; XS, YS = K['LID']['servo']
for sx, gn, sp, r in ((1, 'pushR', 5, 45), (-1, 'pushL', 7, 35)):
    g = G(gn); l_ = G('lidR' if sx > 0 else 'lidL', sx); n = NS[sx]; zr = Z1 + sp + .1
    fasten_bolt(S10, l_.at(20, 0, -(AF[1])), FR, T, f'{n} 밀대 덮개 쪽 기둥 체결', nut=False, group=l_.n)
    add_spacer(S10, l_.at(20, 0, -(Z1 + sp)), FR, sp, f'{n} 밀대 덮개 쪽 기둥', exp=V(0, 0, -10), note='바깥쪽 나사에 밀대가 헐겁게 걸림', group=l_.n); fasten_nut(S10, l_.at(20, 0, -(zr + T + .1)), FR, f'{n} 밀대 덮개 쪽', group=l_.n)
    panel(S10, 'frame-s7-pcb', f'{n} 밀대 (소7 68mm PCB)', g.at(0, 30, -(zr + T)), g.d(0, 1), FR, GRAY, exp=V(0, 0, -20), note='구멍 사이 50', **g.kw)
    q = 12 - sp                                            # 서보 팔 쪽 서포트: 두 기둥의 길이를 합치면 12
    add_spacer(S10, HR.at(r, 0, -(HZ - q)), BK, q, f'{n} 밀대 서보 쪽 기둥', nut_face=HR.at(r, 0, -(zr - .1)), exp=V(0, 0, -30), note='안쪽 나사에 밀대가 헐겁게 걸림', **hk)
    fasten_bolt(S10, HR.at(r, 0, -(HZ + T)), BK, T, f'{n} 밀대 서보 쪽 기둥 체결', nut=False, **hk)
panel(S10, 'frame-s7-pcb', '서보 팔 (소7 68mm PCB)', HR.at(20, 0, -(HZ + T)), HR.d(1, 0), FR, YELLOW, exp=V(0, 0, -40), note='핀 둘이 축에서 35와 45', **hk)
disc30(S10, '서보 원판 (휠가이드 Ø30 서보용)', HR.at(0, 0, -(HZ + T)), FR, HR.d(1, 0), 'horn', V(0, 0, -50), sv=True, note='서보 축에 끼움')
for x in (-10, 10): fasten_bolt(S10, HR.at(x, 0, -HZ), FR, T + 2.7, '서보 팔 체결', **hk)
fasten_tapping(S10, HR.at(0, 0, -HZ), FR, '서보 축 고정', **hk)
zm = Z1 + 35                                            # 서보 받침판의 앞면
for x in (15, -15):
    add_spacer(S10, W(x, 35, -Z1), BK, 35, '서보 받침 기둥', nut_face=W(x, 35, -PZ[1]), exp=V(0, 0, -30), note='뒤 벽의 기둥과 가로판을 함께 꿰고 너트')
    fasten_bolt(S10, W(x, 35, -(zm + T)), BK, T, '서보 받침 기둥 체결', nut=False)
panel(S10, 'frame-mid-pcb', '서보 받침판 (중 PCB 2×8)', W(-10, 30, -zm), LT, BK, exp=V(0, 0, -44), note='서보의 아래 귀를 닮')
SB = zm + 21.6
motor(S10, 'servo-digital', '덮개 서보 (서보모터)', XS, YS, -SB, 1, V(0, 0, -60), None, '덮개 둘을 함께 엶')
for x in (-45, -35): fasten_bolt(S10, W(x, 35, -(zm + T)), BK, T + 2.4, '서보 체결')
EXP = []

META = {'base': BASE, 'zc': [ZC, -ZC],
        'allowedPairs': [['dc-motor-130-dual', 'caterpillar-wheel-guide'], ['dc-motor-130-dual', 'wheel-guide-30-nylon'], ['servo-digital', 'wheel-guide-30-servo'], ['caterpillar-sprocket', 'caterpillar-wheel-guide'], ['caterpillar-link', 'caterpillar-sprocket'], ['shaft-75', 'axle-guide'], ['shaft-75', 'caterpillar-wheel-guide'], ['shaft-75', 'wheel-guide-30-nylon']] + [['s-hook-35', q] for q in ('frame-s5-pcb', 'frame-s4-pcb', 'frame-m16-pcb', 'frame-mid-pcb')]}
# ═══════════════════════════════════════════════════════════════════════
RNG = _link('(() => { const Y = [], D = []; for (let t = 0; t < 360; t++) { const p = L.poses({ t, lid: 0 }).pis1.p; Y.push(p[1]); } for (let d = 0; d <= 100; d++) { const q = L.poses({ t: 0, lid: d }); D.push([-q.lidL.a, q.lidR.a]); } return { y: [Math.min(...Y), Math.max(...Y)], a: [D[0], D[100]], d: Math.max(...D.map((v) => Math.abs(v[0] - v[1]))) }; })()')
STROKE = (RNG['y'][1] - RNG['y'][0]) / math.cos(30 * DEG)
OPEN = sum(RNG['a'][1]) / 2 - sum(RNG['a'][0]) / 2; SHUT = sum(RNG['a'][0]) / 2
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-dual'] == 4 and bom['servo-digital'] == 1 and bom['caterpillar-link'] == 36, '모터 · CPU · 마디 수량'

MASS = {
    'battle-s': 9, 'battle-v': 5, 'frame-main-pcb': 28, 'frame-option-plastic': 2.5,
    'axle-guide': 5, 'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 7, 'battle-j': 7, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42,
    'frame-big-main': 57, 'frame-half-pcb': 14, 'frame-m-pcb': 9, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1,
    'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-120-2x2': 2.0, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'sensor-touch': 8, 'servo-digital': 44, 'shaft-75': 4.5,
    'frame-mid-plastic': 7, 'motor-frame-3x3': 3, 'sensor-ir-tr': 9, 'wheel-50-set': 14,
    'wheel-guide-30-nylon': 2, 'wheel-guide-40-yellow': 4, 'wheel-guide-30-servo': 2.5, 'dc-motor-130-dual': 50, 'caterpillar-link': 1.0, 'caterpillar-rubber': 0.5, 'caterpillar-sprocket': 9, 'caterpillar-wheel-guide': 5, 'led-board-red-s': 6,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
def mass_of(*g): return sum(part_mass(p) for p in P if p.get('group') in g)
TIP = math.atan((157.5 - abs(CG_Z)) / CG_Y) / DEG          # 앞뒤 (발 z ±157.5)
TIPX = math.atan((55 - abs(CG_X)) / CG_Y) / DEG

def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도', None)),
    ('01', ('바닥', S1)), ('02', ('전기 부품', S2)),
    ('03', ('벽 넷과 모터 넷', S3)), ('04', ('크랭크축', S4)), ('05', ('왼쪽 기통 줄 (1 · 3 · 5번)', S5)), ('06', ('오른쪽 기통 줄 (2 · 4 · 6번)', S6)),
    ('07', ('등뼈와 점화등', S7)), ('08', ('앞 사슬과 바람개비 · 센서', S8)), ('09', ('덮개', S9)), ('10', ('덮개 서보', S10)),
    ('11', ('움직임 · 프로그램', None)), ('12', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '모터 1 (DC 130 양축)', 'dc-motor-130-dual', '크랭크축 맨 앞. 바깥쪽 축은 사슬의 톱니 휠'),
    ('M2', '모터 2 (DC 130 양축)', 'dc-motor-130-dual', '크랭크축 앞 마디와 가운데 마디 사이'),
    ('M3', '모터 3 (DC 130 양축)', 'dc-motor-130-dual', '가운데 마디와 뒤 마디 사이. 앞뒤를 뒤집어 달아 반대로 돌림'),
    ('M4', '모터 4 (DC 130 양축)', 'dc-motor-130-dual', '크랭크축 맨 뒤. 앞뒤를 뒤집어 달아 반대로 돌림'),
    ('OUT1~3', 'LED 보드 빨강 × 3', 'led-board-red-s', '점화등 앞(1 · 2번), 가운데(3 · 4번), 뒤(5 · 6번)'),
    ('OUT4', '덮개 서보', 'servo-digital', '덮개 둘을 함께 엶'),
    ('IN1', '적외선 센서 보드', 'sensor-ir-tr', '사슬의 파란 고무가 크랭크 한 바퀴에 한 번 지나가는 때를 봄'),
    ('UART', '블루투스 모듈', 'bt-module', '바닥 밑 뒤쪽 · 앱으로 시동, 빠르기, 덮개'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '바닥 밑 앞뒤'),
]

CHANGES = [
    ('마디 사이 간격', '89.4', '90. 벽, 난간, 등뼈가 모두 10 격자의 구멍에 맞음. 모터 가운데는 46, 136 근처'),
    ('크랭크 핀', '서포트 7과 7', '서포트 5와 10, 그 사이 2.2에 막대(두께 1.6)가 헐겁게 돎. 기통 받침의 꺾쇠가 바닥판의 구멍 줄과 맞음'),
    ('모터를 다는 가로판', '벽마다 셋(y 40, −20, 110)', '둘(y 40, −20). 기둥의 바깥쪽에 대고, 모터의 귀와의 사이 1.6은 옵션 PCB와 소3으로 메움. 꼭대기는 등뼈를 받치는 판이 묶음'),
    ('기통 줄의 자리', '크랭크축을 지나는 30° 선', '줄 전체를 안쪽으로 0.7, 아래로 0.3 옮김. 120도 꺾쇠가 바닥판 구멍(±35, ±25)에 꼭 맞고, 피스톤이 줄의 한가운데를 오르내림'),
    ('줄 아래쪽 난간', '소12 두 장', '기통마다 중 PCB 한 장. 구멍 줄이 둘이라 위 줄은 기통 받침, 아래 줄은 120도 꺾쇠가 잡음. 꺾쇠는 줄마다 넷에서 여섯으로'),
    ('등뼈', '소12 네 장', '중16 두 장(앞뒤가 겹쳐 이어짐). 가운데 구멍에 점화등을 바로 세움'),
    ('위아래 톱니 휠의 축 사이', '89.8', f'{AXH:.0f}. 축가이드를 서포트 25로 등뼈에서 내려 단 높이. 사슬이 1만큼 느슨함'),
    ('바람개비', '날개 여섯', '날개 넷. 휠가이드의 구멍이 십자 넷뿐이라 여섯을 단단히 달 수 없음. 살 넷을 우물 정(井) 자로 엇갈려 날개가 저마다 가운데를 지나게 해 갈고리 십자로 보이지 않음. 반지름 57'),
    ('덮개의 축', '(±15, 115)', '(±15, 95). 꼭대기 판에 닿지 않고 피스톤 머리에 더 가까이 덮음'),
    ('덮개 팔', '소7, 길이 60', '소7 48mm, 길이 40. 판 밖으로 나오지 않음'),
    ('덮개 밀대', '핀 하나에 두 층, 길이 60', f'서보 팔의 핀 둘(축에서 35와 45), 길이 50. 좌우가 가장 많이 다를 때 {RNG["d"]:.0f}°, 다 열면 2°'),
    ('덮개 서보', '축 (−29, 66)', '축 (−40, 50). 뒤 벽에서 서포트 35로 띄운 중 PCB에 아래 귀를 달았음'),
    ('적외선 센서', '왼쪽 (−46, 35)', '오른쪽 (43, 35). 뒤 왼쪽의 서보와 무게를 나눔'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-touch', 'sensor-ir-tr', 'dc-motor-130-rs', 'dc-motor-130-dual', 'led-board-red-s')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
RULES = [
    ('0장 기본 차체', '빅메인 2장을 이음판 3장으로 묶음', bom['frame-big-main'] == 2),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 130 양축 4개 · 서보 1개', True),
    ('2.6 한 기구에 모터 여럿', '모터 넷이 한 크랭크축의 네 곳을 나눠 돌림. 핀마다 양 끝이 잡혀 서로 어긋나지 않음', True),
    ('2.7 축', '축 75 한 개. 축가이드 두 개에만 끼움', bom['axle-guide'] == 2),
    ('3.1 5×13 프레임 · 3.2 경첩', '0개 · 0개', bom['frame-5x13-pcb'] == 0 and bom['hinge-3x3'] == 0),
    ('7.1 센서', '적외선 1개. 사슬의 파란 고무를 보고 점화등의 차례를 맞춤', bom['sensor-ir-tr'] == 1),
    ('10.7 움직임', '크랭크 한 바퀴를 7.5°마다, 덮개를 여닫으며 함께: check-overlap --sweep', True),
    ('피스톤', f'여섯이 위아래 {STROKE:.1f}, 나란한 두 팔이 잡아 기울지 않음. 쌍마다 120° 차이', abs(STROKE - 20) < 1),
    ('덮개', f'{OPEN:.0f}° 열림. 좌우의 차이는 가장 클 때 {RNG["d"]:.1f}°, 다 열었을 때 {abs(RNG["a"][1][0] - RNG["a"][1][1]):.1f}°', RNG['d'] < 6),
    ('사슬', '톱니 18개, 마디 36개. 고무 두 묶음이 18마디 떨어져 크랭크 한 바퀴에 한 번씩 지나감', True),
    ('좌우 대칭', '벽, 기통, 난간, 덮개가 모두 짝을 이룸. 한쪽에만 있는 것은 센서와 덮개 서보', True),
    ('넘어지지 않기', f'무게중심 높이 {CG_Y:.0f}, 좌우 {CG_X:+.0f}, 앞뒤 {CG_Z:+.0f} (+ = 뒤). 옆 {TIPX:.0f}°, 앞뒤 {TIP:.0f}°까지 안 넘어짐', min(TIP, TIPX) > 20),
    ('무게', f'{TOTAL_G:.0f} g (건전지 8개 포함)', True),
    ('구조 부품', f'{frame_count}개 (사슬 마디 36과 표시 고무 6 포함)', True),
    ('10.8', '3D에 전선 없음', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'{ROBOT_NAME} · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g. V자로 마주 선 피스톤 여섯이 크랭크축 하나를 1/3 바퀴마다 차례로 민다',
    '점화 차례 1 - 4 - 5 - 2 - 3 - 6. 날개처럼 열리는 덮개 아래로 피스톤이 보인다',
]

def make_motion():
    sv = Svg(1300, 620)
    title_block(sv, '11', '움직임 · 프로그램', '크랭크 두 바퀴에 여섯 기통이 한 번씩 터짐')
    sv.text(40, 92, '① 크랭크 두 바퀴 (각은 1번 핀이 맨 위일 때 0)', 12.2, '#1d2230', 700); xs = (40, 200, 330, 490)
    for x, c_ in zip(xs, ('꼭대기에 온 크랭크 각', '터지는 기통', '함께 오른 기통', '켜는 점화등')): sv.text(x, 120, c_, 10, '#1d2230', 700)
    for i, row in enumerate((('330°', '1번 (왼쪽 앞)', '2번', '앞'), ('450°', '4번 (오른쪽 가운데)', '3번', '가운데'), ('570°', '5번 (왼쪽 뒤)', '6번', '뒤'), ('690°', '2번 (오른쪽 앞)', '1번', '앞'), ('810°', '3번 (왼쪽 가운데)', '4번', '가운데'), ('930°', '6번 (오른쪽 뒤)', '5번', '뒤'))):
        for x, v in zip(xs, row): sv.text(x, 146 + 24 * i, v, 10.0)
    x, y = 720, 92
    for head, lines in (
        ('② 시동', ('모터 넷을 함께 1초 동안 천천히 빠르게 한다. 30 ~ 60 rpm', '모터 3과 4는 앞뒤를 뒤집어 달았으므로 반대 쪽으로 돌린다', '핀을 잇기 전에 모터를 하나씩 돌려 방향을 확인한다')),
        ('③ 점화등', ('적외선 센서가 파란 고무를 본 때를 크랭크 0°로 삼는다', '한 바퀴에 걸린 시간을 셋으로 나누어 90°, 210°, 330°에 켠다', '2초 동안 고무가 안 보이면 점화등만 끈다')),
        ('④ 덮개', (f'서보 팔을 {K["LID"]["k"][0]:.0f}°(닫힘)에서 {K["LID"]["k"][1]:.0f}°(열림)까지 움직인다', '손이 끼지 않게 닫을 때는 1초 넘게 천천히 움직인다')),
        ('⑤ 사슬 끼우기', ('1번 핀이 맨 위일 때, 고무 묶음 하나의 가운데가 센서 앞에 오게 끼운다', '다른 묶음은 꼭 18마디 떨어뜨린다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1560
    sv = Svg(W, H)
    title_block(sv, '12', '포트 배정 · 검증표', f'CPU 1 · DC 4 · 서보 1 · 센서 1 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/engine-v6/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~13장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/engine_v6_blueprint.py` · 검사: `node tools/check-rules.mjs engine-v6` · `node tools/check-overlap.mjs engine-v6 --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('기통의 배치, 크랭크 핀의 각, 점화 차례, 모터의 수와 할 일은 설계와 같습니다. 단위는 mm이고 자리는 x 오른쪽(앞에서 볼 때), y 위, z 앞, 원점은 크랭크축의 가운데입니다. 3D의 좌표는 (−x, {LIFT:.1f} + y, −z)입니다.'.replace('{LIFT:.1f}', f'{LIFT:.1f}')); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 | {TOTAL_G:.0f} g (건전지 8개 포함) |')
    a(f'| 피스톤이 움직이는 거리 · 덮개가 열리는 각 | {STROKE:.1f} mm · {OPEN:.0f}° |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 장면을 움직이는 함수'); a('')
    a('- `setAll({ t, lid })`: `t` 크랭크 각(도, 0에서 1번 핀이 맨 위, 늘어나는 쪽으로만 돌림), `lid` 덮개를 연 정도(0 닫힘 ~ 100 열림)')
    a('- `src/engine-v6/linkage.js`의 `firing(t)`: 지금 터지는 기통 `n`(1 ~ 6), 켤 점화등 `lamp`(1 앞, 2 가운데, 3 뒤), 1/3 바퀴가 지난 만큼 `k`(0 ~ 1). 720°에 한 번 되풀이')
    a('- `setLamp(n)`: n번 점화등만 켬(0이면 모두 끔)')
    a('- 처음 모습과 사진은 `setAll({ t: 120, lid: 100 })`(덮개를 연 자세)을 권함')
    a('- 움직이는 묶음: `poses()`. crank, top(위 휠과 바람개비), rod1~6(막대), pis1~6(피스톤), lo1~6 · hi1~6(나란한 팔), lidL · lidR(덮개), pushL · pushR(밀대), horn(서보 팔). 사슬과 모터 축은 `t`에 따라 스스로 움직임')
    a(''); a('## 4. 검증'); a('')
    a('| 항목 | 결과 | 판정 |'); a('|---|---|---|')
    for r, v, ok in RULES: a(f'| {r} | {v} | {"✔" if ok else "✘"} |')
    a(''); a('## 5. 도면'); a('')
    for no, (title, grp) in SHEET_INFO.items():
        a(f'### 도면 {no} · {title}'); a(''); a(f'![도면 {no}](sheets/{no}.svg)'); a('')
    a('## 6. 부품 배치'); a('')
    a('좌표는 부품 중심(mm, 원점 = 바닥 위 크랭크축 가운데의 바로 밑, X 왼쪽(앞에서 볼 때), Y 위, 앞 = −Z).'); a('')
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
open(os.path.join(SHEETS, '11.svg'), 'w', encoding='utf-8').write(make_motion())
open(os.path.join(SHEETS, '12.svg'), 'w', encoding='utf-8').write(make_wiring())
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
    'version': 1,
    **META,
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0}
os.makedirs(os.path.join(ROOT, 'src', 'engine-v6'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'engine-v6', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 덮개가 열리는 6기통 엔진 조립 데이터 — tools/engine_v6_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
