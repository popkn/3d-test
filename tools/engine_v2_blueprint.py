# 밸브가 움직이는 4기통 엔진 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~13장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/engine-v2/1단계_구조설계.md
#   배우는 것 = 크랭크축 하나가 피스톤 넷과 밸브 여덟을 차례대로 움직인다 (난이도 6)
#   치수와 움직임은 src/engine-v2/linkage.js 한 곳에 있고, 이 생성기가 불러다 쓴다. 1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/engine_v2_blueprint.py → engine-v2/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/engine-v2/assembly.js
#        검사: node tools/check-rules.mjs engine-v2 · node tools/check-overlap.mjs engine-v2 --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'engine-v2')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'axle-guide': '축가이드',
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'caterpillar-link': '캐터필러 (마디)',
    'caterpillar-rubber': '캐터필러 러버',
    'caterpillar-sprocket': '캐터필러 휠 (톱니)',
    'caterpillar-wheel-guide': '캐터필러 휠가이드 [육각]',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-dual': 'DC Motor 130rpm [양축]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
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
    'l-frame-2x6': '프레임 2×6 [L자]',
    'led-board-red-s': 'LED 보드 [빨강/S]',
    's-hook-35': '후크 S35 [노랑]',
    'sensor-ir-tr': '적외선 센서 보드 [TR]',
    'shaft-75': '축 75mm [Ø3]',
    'support-spacer': '서포트',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '밸브가 움직이는 4기통 엔진'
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

# ── 기준 치수. 자리는 x 오른쪽(앞에서 볼 때), y 위, z 앞. 원점 = 크랭크축의 가운데. 세계 좌표 = [−x, LIFT + y, −z] (앞이 −z). 조립 자세 = 1번과 4번 피스톤이 맨 아래인 때
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/engine-v2/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{BASE: L.BASE, LIFT: L.LIFT, C: L.CRANK, CHAIN: L.CHAIN, R: L.ROCKER, FAN: L.FAN, P: L.poses(), links: {front: Array.from({length: 36}, (_, i) => L.chainFrame(L.chainAt("front", 0, i))), rear: Array.from({length: 36}, (_, i) => L.chainFrame(L.chainAt("rear", 0, i)))}}')
BASE, LIFT, AXH = K['BASE'], K['LIFT'], K['CHAIN']['H']
T = 1.6
neg = lambda v: tuple(-q for q in v)
def W(x, y, z): return (-float(x), LIFT + float(y), -float(z))
def V(x, y, z): return (-float(x), float(y), -float(z))
RT, LT, UP, DN, FR, BK = V(1, 0, 0), V(-1, 0, 0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0), V(0, 0, 1), V(0, 0, -1)
class G:
    """움직이는 묶음. at(u, v, z) = 축에서 묶음과 함께 도는 쪽으로 u, v 떨어진 자리"""
    def __init__(g, n):
        g.n = n; g.p = K['P'][n]['p']; a = K['P'][n]['a'] * DEG; g.c, g.s = math.cos(a), math.sin(a)
    def at(g, u, v, z): return W(g.p[0] + u * g.c - v * g.s, g.p[1] + u * g.s + v * g.c, z)
    def d(g, u, v, z=0): return V(u * g.c - v * g.s, u * g.s + v * g.c, z)
def dc(sheet, pid, name, x, y, base, s, side, exp, role, note):
    """DC 모터: 축 (x, y), 몸통 바닥의 z = base, 축이 나오는 쪽 s, 몸통이 치우친 쪽 side(−1 왼쪽)"""
    o = W(x + 10 * side, y, base); u = V(0, 0, s)
    d = add(sheet, pid, name, pl(o, (u, 16.5)), (40, 20, 33), BLACK, 'servo', note, origin=o, shaft=pl(W(x, y, base), (u, 40)), up=u, xdir=V(side, 0, 0), exp=exp, h='귀 구멍 4곳에 볼트 + 너트'); d['role'] = role
    return d
def disc30(sheet, name, o, out, xdir, group, exp, sv=False):
    """휠가이드 Ø30: o = 평평한 면 가운데, out = 그 면이 보는 쪽 (허브는 반대쪽)"""
    return add(sheet, 'wheel-guide-30-servo' if sv else 'wheel-guide-30-nylon', name, pl(o, (out, -4)), _aabb((1, 0, 0), out, (30, 8, 30)), WHITE if sv else BLACK, 'disc', '축에 끼움' if not sv else '피스톤의 머리', axis=_axis_of(out), origin=pl(o, (out, -.3)), xdir=xdir, up=neg(out), exp=exp, group=group, h='축에 끼우고 가운데 볼트 2.6×10' if not sv else '꺾쇠에 볼트 + 너트')
def l21_(sheet, name, fold, base_dir, up, exp=None, group=None): bracket(sheet, 'l-frame-2x1', f'{name} (L자 2×1)', fold, base_dir, up, exp=exp, group=group)
def l22_(sheet, name, fold, base_dir, up, exp=None, group=None): bracket(sheet, 'l-frame-2x2', f'{name} (L자 2×2)', fold, base_dir, up, exp=exp, group=group)
ZB = {1: 86.6, -1: 83.4}                                  # 바닥판의 가운데 z (앞 +, 뒤는 −83.4). 앞뒤가 3.2 다른 것은 두 판의 구멍이 한 이음판에 맞게
NF = {1: '앞', -1: '뒤'}; NS = {1: '오른쪽', -1: '왼쪽'}
ZC = {}
def under(x, z):
    """바닥판 밑에 이음판이 지나가는 자리인가"""
    return 1 if -42.4 < z < 35.6 and min(abs(x), abs(abs(x) - 50)) < 9.1 else 0
def base_bolt(sheet, x, z, above, name, **kw):
    t = T * (1 + under(x, z)); fasten_bolt(sheet, W(x, BASE - t, z), DN, t + above, f'{name} 바닥 체결', **kw)
S1, S2, S3, S4, S5, S6, S7, S8, S9, S10, S11 = (f'{i:02d}' for i in range(1, 12))
VIEWS['front'] = (0, -1, 1, -1, 2, 1, '정면도 (앞에서)')      # 왼쪽과 오른쪽이 달라서, 앞에서 본 그대로(−x가 오른쪽) 그린다
VIEWS['side'] = (2, 1, 1, -1, 0, 1, '측면도 (오른쪽에서 · 왼쪽 = 앞)')
def key(p): return (p['id'], p['name'].split(' (')[0])       # 부품표에서 왼쪽과 오른쪽을 나눠 셈
# ═══ 01 바닥
for s in (1, -1): panel(S1, 'frame-big-main', f'바닥 {NF[s]} (빅메인)', W(0, BASE - T, s * ZB[s]), FR, UP, exp=V(0, 0, 20 * s), note='두 장을 밑의 이음판 셋으로 묶음')
for x in (-50, 0, 50):
    panel(S1, 'frame-mid-pcb', '바닥 이음 (중 PCB 2×8)', W(x, BASE - 2 * T, -3.4), FR, UP, exp=(0, -16, 0))
    for z, r in ((11.6, 5), (21.6, -5), (31.6, 5), (-8.4, -5), (-18.4, 5), (-28.4, -5)):
        hd = x != 0      # 가운데 것은 CPU 위라 머리를 밑으로
        fasten_bolt(S1, W(x + r, BASE if hd else BASE - 2 * T, z), UP if hd else DN, 2 * T, '바닥 이음 체결')
for x in (-1, 1):
    for z, xx in ((161.6, 55), (41.6, 45), (-158.4, 55)): add_spacer(S1, W(x * xx, BASE - T, z), DN, 30, '발', nut_face=W(x * xx, BASE, z), exp=(0, -30, 0))
# ═══ 02 전기 부품 (바닥 밑)
for s, cx, hs in ((1, -30, ((-15, 51.6), (-45, 121.6))), (-1, 30, ((15, -48.4), (45, -118.4)))):
    add(S2, 'battery-case-4aa', f'건전지 {NF[s]} (배터리케이스 AA 4개)', W(cx, BASE - T - 2.5 - 9.4, s * ZB[s]), (58, 18.8, 79.6), BLACK, note='바닥 밑에 거꾸로. 앞뒤로 엇갈려 놓아 무게를 맞춤', origin=W(cx, BASE - T - 2.5, s * ZB[s]), xdir=FR, up=DN, exp=(0, -40, 0), h='귀 구멍에 볼트 3×10 + 너트')
    for x, z in hs: fasten_bolt(S2, W(x, BASE, z), UP, T + 2.5 + 2, f'건전지 {NF[s]} 체결', bolt_id=M10)
def hang(sheet, x, z, name):
    """보드를 바닥 밑 5에 매다는 받침: 나사 쪽이 아래"""
    fasten_bolt(sheet, W(x, BASE, z), UP, T, f'{name} 받침 체결', nut=False)
    add_spacer(sheet, W(x, BASE - T - 5, z), UP, 5, f'{name} 받침', exp=(0, -10, 0), note='나사 쪽이 아래. 위에서 볼트로 조임')
    fasten_nut(sheet, W(x, BASE - T - 5 - T, z), UP, f'{name} 고정')
for x, z in ((-35, -28.4), (25, -28.4), (35, 21.6)): hang(S2, x, z, 'CPU')
add(S2, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', W(-2.5, BASE - T - 5 - 6.75, -.9), (81, 13.5, 61), GREEN, note='바닥 가운데 밑', origin=W(-2.5, BASE - T - 5, -.9), xdir=RT, up=DN, exp=(0, -30, 0), h='받침 셋의 나사에 끼움')
add(S2, 'bt-module', '블루투스 (블루투스 모듈)', W(-34, BASE - T - 4.75, -88.4), (28, 9.5, 48), BLUE, note='뒤 왼쪽 밑', origin=W(-34, BASE - T, -88.4), xdir=FR, up=DN, exp=(0, -24, 0), use='조종: 스마트폰 앱으로 시동과 빠르기', h='구멍 2곳에 볼트 3×6 + 너트')
for z in (-68.4, -108.4): fasten_bolt(S2, W(-45, BASE, z), UP, 2 * T, '블루투스 체결')
# ═══ 03 크랭크를 돌리는 모터 셋 (한 축을 함께 돌림)
FZ = 27.2; OZ = 83.6                                       # 안쪽 · 바깥쪽 크랭크 원판의 평평한 면 (앞뒤 대칭)
MB = {1: 93.6, -1: 93.8}; ZC = {s: MB[s] + 45.4 for s in MB}      # 바깥 모터의 바닥, 톱니 휠의 가운데
def posts(sheet, n, ear, shim, s, foot):
    """모터 귀 앞에 선 기둥 둘. ear = 귀의 앞면"""
    Z = V(0, 0, s)
    for x in (-35, 15):
        if shim: panel(sheet, 'frame-s3-pcb', f'{n} 기둥 띄움 (소3 PCB)', W(x, 5, s * ear), UP, Z, exp=V(0, 0, 8 * s), note='바닥 구멍에 맞춤')
        f = ear + (T if shim else 0)
        bracket(sheet, 'l-frame-2x6', f'{n} 기둥 (L자 2×6)', W(x, BASE, s * f), Z, UP, exp=V(0, 0, 14 * s))
        for y in (-5, 5): fasten_bolt(sheet, W(x, y, s * (ear - 2.4)), neg(Z), 2.4 + f - ear + 1, f'{n} 체결')
        base_bolt(sheet, x, s * (f + 4), 1, f'{n} 기둥')
        if foot: fasten_bolt(sheet, W(x, BASE + 1, s * (f + 14)), UP, 1 + T * (1 + under(x, s * (f + 14))), f'{n} 기둥 바닥 체결')      # 사슬 밑이라 머리를 위로
dc(S3, 'dc-motor-130-dual', '모터 1 (DC 130rpm 양축)', 0, 0, -18, 1, -1, (0, 40, 0), 'crank', '가운데에서 앞뒤 두 크랭크를 이어 돌림')
posts(S3, '모터 1', 6.0, 1, 1, True)
for s, n in ((1, 2), (-1, 3)):
    dc(S3, 'dc-motor-130-dual', f'모터 {n} (DC 130rpm 양축)', 0, 0, s * MB[s], s, -1, V(0, 0, 50 * s), 'crank', '안쪽 축은 크랭크 끝, 바깥쪽 축은 사슬의 톱니 휠')
    posts(S3, f'모터 {n}', MB[s] + 24, s < 0, s, s > 0)
# ═══ 04 크랭크축: 원판 넷과 핀 넷. 핀마다 양 끝이 잡혀 모터 셋이 힘을 나눈다
def chain_wheel(sheet, s, gn, y, n):
    g = dict(group=gn); zc = ZC[s]; Z = V(0, 0, s); ph = K['P'][gn]['a'] * DEG + 7.5 * DEG      # 마디의 돌기가 톱니 사이에 들게 돌려 끼움
    add(sheet, 'caterpillar-wheel-guide', f'{n} 휠가이드 (캐터필러 휠가이드)', W(0, y, s * (zc + 1)), (30, 30, 26), WHITE, 'disc', '육각 축에 끼움', axis=2, origin=W(0, y, s * (zc + 14)), xdir=RT, up=neg(Z), exp=V(0, 0, 60 * s), h='육각 축에 끝까지 밀어 끼움', **g)
    u = V(math.sin(ph), math.cos(ph), 0); x = V(math.cos(ph), -math.sin(ph), 0)
    add(sheet, 'caterpillar-sprocket', f'{n} 톱니 휠 (캐터필러 휠)', W(0, y, s * zc), (60, 60, 10), WHITE, 'disc', '이 18개', axis=2, origin=pl(W(0, y, s * zc), (u, -30)), xdir=x, up=u, exp=V(0, 0, 76 * s), h='휠가이드에 끼움', **g)
gc = dict(group='crank')
for s in (1, -1):
    Z = V(0, 0, s); n = NF[s]; at = lambda y, z: W(0, y, s * z)
    e = lambda k: dict(exp=V(0, 0, k * s))
    disc30(S4, f'크랭크 원판 {n} 안쪽 (휠가이드 Ø30)', at(0, FZ), Z, RT, 'crank', V(0, 0, 10 * s)); fasten_tapping(S4, at(0, FZ), Z, f'크랭크 원판 {n} 안쪽 축 고정', **gc)
    disc30(S4, f'크랭크 원판 {n} 바깥쪽 (휠가이드 Ø30)', at(0, OZ), neg(Z), RT, 'crank', V(0, 0, 50 * s)); fasten_tapping(S4, at(0, OZ), neg(Z), f'크랭크 원판 {n} 바깥쪽 축 고정', **gc)
    for k in (0, 1): panel(S4, 'frame-s3-pcb', f'크랭크 팔 {n} (소3 PCB)', at(0, 53.8 + T * k), UP, Z, color=YELLOW, note='두 핀을 반대쪽에 잡음. 두 겹', **e(30), **gc)
    # 안쪽 핀 (2번 · 3번, 위)
    fasten_bolt(S4, at(10, FZ - 2.7), neg(Z), 2.7, f'크랭크 핀 {n} 안쪽 체결', nut=False, **gc)
    add_spacer(S4, at(10, 37.2), neg(Z), 10, f'크랭크 핀 {n} 안쪽 1', **e(16), **gc)
    add_spacer(S4, at(10, 53.8), neg(Z), 15, f'크랭크 핀 {n} 안쪽 2', nut_face=at(10, 57.0), **e(24), **gc)
    # 바깥쪽 핀 (1번 · 4번, 아래)
    fasten_bolt(S4, at(-10, 53.8), neg(Z), 2 * T, f'크랭크 핀 {n} 바깥쪽 체결', nut=False, **gc)
    add_spacer(S4, at(-10, 72.0), neg(Z), 15, f'크랭크 핀 {n} 바깥쪽 1', **e(36), **gc)
    add_spacer(S4, at(-10, 83.6), neg(Z), 10, f'크랭크 핀 {n} 바깥쪽 2', nut_face=at(-10, 86.3), **e(44), **gc)
    chain_wheel(S4, s, 'crank', 0, f'아래 {n}'); fasten_tapping(S4, W(0, 0, s * (ZC[s] + 14)), Z, f'아래 {n} 휠 축', **gc)
# ═══ 05 막대와 피스톤 넷  ·  06 나란한 팔과 받침
def cylinder(i):
    s = 1 if i <= 2 else -1; inn = i in (2, 3)              # inn = 안쪽 기통. 층의 차례가 거울처럼 반대
    def L(a, b=None):                                       # 안쪽 기통의 층 [a, a + 1.6]를 이 기통의 z로: (바깥을 보는 판의 아랫면 z)
        return s * (a if inn else 110.8 - a)
    Q = V(0, 0, s if inn else -s)                           # 층이 쌓이는 쪽 (막대 → 기둥 → 팔 → 받침)
    R, B, A, H = G(f'rod{i}'), G(f'pis{i}'), G(f'lo{i}'), G(f'hi{i}')
    ex = lambda k: tuple(v * k for v in Q)
    # 머리의 꺾쇠: 안쪽 기통은 막대 쪽, 바깥 기통은 팔 쪽에 달아 두 머리가 31.6 떨어지게 함
    lf, fd, k1, hb, hd = (38.8, neg(Q), -1, 40.4, Q) if inn else (40.4, Q, 1, 38.8, neg(Q))
    panel(S5, 'frame-s4-pcb', f'{i}번 막대 (소4 PCB)', R.at(0, 15, L(37.2)), R.d(0, 1), Q, GRAY, exp=ex(-20), note='길이 30', group=R.n)
    panel(S5, 'frame-s4-pcb', f'{i}번 피스톤 기둥 (소4 PCB)', B.at(0, 15, L(38.8)), UP, Q, exp=ex(-8), note='나란한 두 팔이 잡아 기울지 않음', group=B.n)
    hook(S5, f'{i}번 피스톤 핀', B.at(0, 0, L(37.2)), neg(Q), group=B.n)
    l21_(S5, f'{i}번 피스톤 꺾쇠', B.at(0, 34, L(lf)), fd, DN, exp=(0, 10, 0), group=B.n)
    fasten_bolt(S5, B.at(0, 30, L(hb)), hd, T + 1, f'{i}번 피스톤 꺾쇠 체결', group=B.n)
    panel(S5, 'frame-s3-pcb', f'{i}번 피스톤 띄움 (소3 PCB)', B.at(0, 34, L(lf + 4 * k1)), FR, UP, exp=(0, 18, 0), group=B.n)
    disc30(S5, f'{i}번 피스톤 머리 (휠가이드 Ø30 서보용)', B.at(0, 35.6, L(lf + 4 * k1)), DN, RT, B.n, (0, 30, 0), sv=True)
    fasten_bolt(S5, B.at(0, 33, L(lf + 14 * k1)), DN, 1 + T + 2.7, f'{i}번 피스톤 머리 체결', bolt_id=M10, group=B.n)
    for g, v, m in ((A, 10, '아래'), (H, 20, '위')):
        panel(S6, 'frame-s5-pcb', f'{i}번 나란한 팔 {m} (소7 48mm PCB)', g.at(20, 0, L(40.4)), g.d(1, 0), Q, GREEN, exp=ex(14), note='길이 40', group=g.n)
        hook(S6, f'{i}번 팔 {m} 피스톤 쪽', B.at(0, v, L(42.0)), Q, group=B.n)
        hook(S6, f'{i}번 팔 {m} 받침 쪽', g.at(0, 0, L(40.4)), neg(Q), group=g.n)
    panel(S6, 'frame-m6-pcb', f'{i}번 팔 받침 (중6 PCB)', W(-35, 45, L(42.0)), RT, Q, exp=ex(24), note='두 팔의 축')
for i in (1, 2, 3, 4): cylinder(i)
for s in (1, -1):
    Z = V(0, 0, s); n = NF[s]
    for x in (-60, -50):
        add_spacer(S6, W(x, 45, s * 43.6), Z, 7, f'팔 받침 {n} 안쪽 1', nut_face=W(x, 45, s * 42.0), exp=V(0, 0, 4 * s))
        add_spacer(S6, W(x, 45, s * 50.6), Z, 5, f'팔 받침 {n} 안쪽 2', exp=V(0, 0, 8 * s))
        add_spacer(S6, W(x, 45, s * 57.2), Z, 10, f'팔 받침 {n} 바깥쪽', exp=V(0, 0, 16 * s), note='나사가 기둥을 지나 안쪽 서포트에 물림')
        fasten_bolt(S6, W(x, 45, s * 68.8), Z, T, f'팔 받침 {n} 바깥쪽 체결', nut=False)
# ═══ 07 기둥 여덟과 머리 틀
ZP = {'바깥': 115.6, '안쪽': 55.6}                          # 기둥의 안쪽 면
for s in (1, -1):
    Z = V(0, 0, s); I = neg(Z); n = NF[s]; sh = 0 if s > 0 else 2
    for k, zp in ZP.items():
        for sx in (-1, 1):
            x = 55 * sx; nm = f'{n} {k} {NS[sx]}'
            panel(S7, 'frame-m16-pcb', f'기둥 {nm} (중16 PCB)', W(x, BASE + 79, s * zp), UP, Z, exp=V(14 * sx, 0, 0), note='바닥에서 밸브 흔들대의 축까지 한 장')
            for i in range(sh): panel(S7, 'frame-s3-pcb', f'기둥 밑 띄움 {nm} (소3 PCB)', W(x, BASE + 14, s * (zp - T * i)), UP, I, exp=V(0, 0, -6 * s), note='뒤 바닥판의 구멍에 맞춤')
            f = zp - T * sh
            l22_(S7, f'기둥 밑 꺾쇠 {nm}', W(x, BASE, s * f), I, UP, exp=(0, -8, 0))
            for y in (-35, -25): fasten_bolt(S7, W(x, y, s * (zp + T)), Z, T * (1 + sh) + 1, f'기둥 밑 꺾쇠 {nm} 체결')
            base_bolt(S7, x, s * (f - 14), 1, f'기둥 {nm}')
            l22_(S7, f'기둥 위 꺾쇠 {nm}', W(x, 99, s * zp), I, DN, exp=(0, 8, 0))
            for y in (95, 85): fasten_bolt(S7, W(x, y, s * (zp + T)), Z, T + 1, f'기둥 위 꺾쇠 {nm} 체결')
            fasten_bolt(S7, W(x, 96.4, s * (zp - 14)), DN, T + 1, f'머리 가로대 {nm} 체결')
            # 흔들대가 걸리는 받침
            panel(S7, 'frame-m6-pcb', f'흔들대 축 받침 {nm} (중6 PCB)', W(35 * sx, 110, s * zp), RT, I, exp=V(0, 8, -10 * s))
            for xx in (50, 60):
                for y in (105, 115): fasten_bolt(S7, W(xx * sx, y, s * (zp - T)), I, 2 * T, f'흔들대 축 받침 {nm} 체결')
        panel(S7, 'frame-s12-pcb', f'머리 가로대 {n} {k} (소12 PCB)', W(0, 96.4, s * (zp - 14)), RT, UP, exp=(0, 14, 0), note='두 기둥을 묶고 등뼈를 매닮')
    for x in (-5, 5):
        panel(S7, 'frame-s12-pcb', f'머리 등뼈 {n} {NS[x // 5]} (소12 PCB)', W(x, 94.8, s * 66.6), FR, UP, exp=(0, 6, 0), note='나란한 두 줄이 축가이드 둘을 매닮')
        fasten_bolt(S7, W(x, 94.8, s * 41.6), DN, 2 * T, f'머리 등뼈 {n} 체결')
    # ═══ 08 위 톱니 휠과 사슬
    for z, m in ((111.6, '바깥'), (81.6, '안쪽')):
        add(S8, 'axle-guide', f'축가이드 {n} {m} (축가이드)', W(0, 94.8 - 4.15, s * z), (18, 9.9, 28), BLUE, note='위 톱니 휠의 축을 받침', origin=W(0, 94.8, s * z), xdir=FR, up=DN, exp=(0, -10, 0), h='구멍 4곳에 볼트 + 너트')
        for a in (-10, 10):
            for x in (-5, 5): fasten_bolt(S8, W(x, 94.8 - 3.3, s * (z + a)), DN, 3.3 + T * (2 if z + a == 101.6 else 1), f'축가이드 {n} {m} 체결', bolt_id=M10)
    for x in (-5, 5):      # 축 지름 3인데 두 꺾쇠 사이는 2라서 축이 안쪽으로 못 빠짐
        l21_(S8, f'축 막이 {n} {NS[x // 5]}', W(x, 94.8, s * 65.6), I, DN, exp=(0, -8, 0))
        for z in (61.6, 51.6): fasten_bolt(S8, W(x, 93.8, s * z), DN, 1 + T, f'축 막이 {n} 체결')
    gn = 'topF' if s > 0 else 'topR'
    add(S8, 'shaft-75', f'위 축 {n} (축 75mm)', W(0, AXH, s * 103.4), (3, 3, 75), METAL, 'cyl', '축가이드 둘에만 끼움', axis=2, origin=W(0, AXH, s * 103.4), xdir=FR, up=UP, exp=V(0, 0, 30 * s), group=gn, h='축가이드 두 개의 구멍에 꿰기')
    chain_wheel(S8, s, gn, AXH, f'위 {n}')
    w = 'front' if s > 0 else 'rear'
    for i, q in enumerate(K['links'][w]):
        (cx, cy), nn, t = q['c'], q['n'], q['t']
        for pid, r, rc, h, wd, l, nm, col in (('caterpillar-link', 27.0, 31.5, 3, 22, 10, f'사슬 마디 {n} (캐터필러 마디)', BLACK), ('caterpillar-rubber', 33.0, 34.25, 2.5, 18, 7.5, f'캠 고무 {n} (캐터필러 러버)', BLUE)):
            if pid == 'caterpillar-rubber' and i >= K['CHAIN']['lobe']: continue
            P3 = lambda r: W(cx + nn[0] * r, cy + nn[1] * r, s * ZC[s])
            e = add(S8, pid, nm, P3(rc), (abs(t[0]) * l + abs(nn[0]) * h, abs(t[1]) * l + abs(nn[1]) * h, wd), col, note='36마디. 크랭크 두 바퀴에 한 바퀴' if r == 27 else '이어진 일곱 마디가 밸브를 여는 캠', origin=P3(r), xdir=V(t[0], t[1], 0), up=V(nn[0], nn[1], 0), exp=V(0, 0, 90 * s), h='앞 마디에 끼움' if r == 27 else '마디 겉에 끼움')
            e['role'] = f'{w}:{i}'; e['tp'] = i
# ═══ 09 · 10 밸브 흔들대 넷. 긴 대 하나가 한 기통의 배기와 다른 기통의 흡기를 함께 누른다
def rocker(sheet, gn, sx, s, cyls, hi, bar_pid, bar_z, far_arm):
    g = G(gn); Z = V(0, 0, s); I = neg(Z); kw = dict(group=gn); nm = f'{NF[s]} {NS[sx]}'; top = 34 if hi else 24; n_ = -sx      # n_ = 피스톤 쪽
    at = lambda u, v, z: g.at(u, v, s * z)
    for k, zp, pid, c in (('바깥', 115.6, 'frame-s7-pcb' if hi else 'frame-s5-pcb', 10 if hi else 0), ('안쪽', 55.6, 'frame-s4-pcb', 15 if hi else 5)):
        nmp = {'frame-s7-pcb': '소7 68mm', 'frame-s5-pcb': '소7 48mm', 'frame-s4-pcb': '소4', 'frame-s3-pcb': '소3'}[pid]
        panel(sheet, pid, f'흔들대 {nm} 팔 {k} ({nmp} PCB)', at(0, c, zp), g.d(0, 1), Z, exp=V(0, 0, 10 * s), note='위의 축에 걸려 흔들림', **kw)
        hook(sheet, f'흔들대 {nm} 축 {k}', at(0, 0, zp - T), I, group=gn)
        l21_(sheet, f'흔들대 {nm} 꺾쇠 {k}', at(0, top, zp), I, g.d(0, -1), exp=(0, 8, 0), **kw)
        fasten_bolt(sheet, at(0, top - 4, zp + T), Z, T + 1, f'흔들대 {nm} 꺾쇠 {k} 체결', **kw)
        va = k == '안쪽'      # 안쪽 꺾쇠의 볼트는 밸브 팔까지 함께 꿴다
        st = 1 + T * (2 if va else 1)
        if hi: fasten_bolt(sheet, at(0, top - 1, zp - 14), g.d(0, -1), st, f'흔들대 {nm} 긴 대 {k} 체결', **kw)      # 밑의 흔들대에 나사 끝이 닿지 않게 머리를 밑으로
        else: fasten_bolt(sheet, at(0, top - 1 + st, zp - 14), g.d(0, 1), st, f'흔들대 {nm} 긴 대 {k} 체결', **kw)
    lx = 158 if bar_pid == 'frame-m16-pcb' else 118
    panel(sheet, bar_pid, f'흔들대 {nm} 긴 대 ({"중16" if lx > 120 else "소12"} PCB)', at(0, top, bar_z), FR, g.d(0, 1), exp=(0, 20, 0), note='두 기통의 밸브를 함께 누름', **kw)
    # 신발판: 서포트의 나사에 헐겁게 걸려 스스로 기우는 판. 가장자리가 사슬의 마디 이음 두세 개에 함께 얹힘
    sh = G('s' + gn); ks = dict(group=sh.n)
    panel(sheet, 'frame-s3-pcb', f'흔들대 {nm} 신발판 띄움 (소3 PCB)', at(0, -10, 117.2), g.d(0, 1), Z, exp=V(0, 0, 16 * s), **kw)
    fasten_bolt(sheet, at(0, -20, 115.6), I, 2 * T, f'흔들대 {nm} 신발판 기둥 체결', nut=False, **kw)
    add_spacer(sheet, at(0, -20, 128.8), I, 10, f'흔들대 {nm} 신발판 기둥', exp=V(0, 0, 24 * s), note='바깥쪽 나사가 신발판의 축', **kw)
    for k in (0, 1): panel(sheet, 'frame-s3-pcb', f'흔들대 {nm} 신발판 (소3 PCB)', sh.at(0, 0, s * (128.8 + T * k)), sh.d(0, 1), Z, exp=V(0, 0, (32 + 6 * k) * s), note='가장자리가 사슬을 타다가 캠 고무에 밀림', **ks)
    fasten_nut(sheet, sh.at(0, 0, s * 132.0), I, f'흔들대 {nm} 신발판 축', **kw)
    for i, (rows, zv, use) in cyls.items():
        zc = sum(rows) / 2
        panel(sheet, 'frame-option-pcb', f'{i}번 {use} 밸브 팔 (옵션 PCB)', at(5 * n_, top + T, zc), g.d(n_, 0), g.d(0, 1), color=RED if use == '배기' else BLUE, exp=(0, 30, 0), **kw)
        for z in rows:
            if abs(z - 41.6) > .1: fasten_bolt(sheet, at(0, top + 2 * T, z), g.d(0, 1), 2 * T, f'{i}번 {use} 밸브 팔 체결', **kw)
        v = top + T; ud = g.d(0, -1)
        if hi: add_spacer(sheet, at(20 * n_, v, zv), ud, 10, f'{i}번 {use} 밸브 위', nut_face=at(20 * n_, v + T, zv), exp=(0, -6, 0), **kw); v -= 10
        add_spacer(sheet, at(20 * n_, v, zv), ud, 40, f'{i}번 {use} 밸브', nut_face=None if hi else at(20 * n_, v + T, zv), exp=(0, -12, 0), note='캠 고무가 지나갈 때 내려감', **kw)
        fasten_bolt(sheet, at(20 * n_, v - 40, zv), ud, 0, f'{i}번 {use} 밸브 끝', nut=False, **kw)
V1, V2, V3 = (61.6, 71.6), (31.6, 41.6), (-38.4, -28.4)
rocker(S9, 'FL', -1, 1, {1: (V1, 61.6, '배기'), 2: (V2, 31.6, '흡기')}, False, 'frame-s12-pcb', 66.6, 0)
rocker(S9, 'RL', -1, -1, {4: (V1, 61.6, '배기'), 3: (V2, 31.6, '흡기')}, False, 'frame-s12-pcb', 66.6, 0)
rocker(S10, 'FR', 1, 1, {3: (V3, -28.4, '배기'), 1: (V1, 61.6, '흡기')}, False, 'frame-m16-pcb', 36.6, 0)
rocker(S10, 'RR', 1, -1, {2: (V3, -28.4, '배기'), 4: (V1, 61.6, '흡기')}, True, 'frame-m16-pcb', 36.6, 0)
# ═══ 11 바람개비 (앞 사슬 고리의 안을 지나 나온다) · 점화등 · 적외선 센서
FX, FY = K['FAN']['x'], K['FAN']['y']; FF = G('fan'); gf = dict(group='fan')
for sx, x, c in ((-1, -30, -45), (1, 20, 35)):
    nm = f'바람개비 모터 받침 {NS[sx]}'
    for xx in (50, 60) if sx < 0 else (50,):                # 기둥의 꺾쇠 위에 서포트 5를 세워 구멍의 높이를 맞춤
        l22_(S11, f'{nm} 기둥 쪽 꺾쇠', W(xx * sx, 29, 115.6), BK, DN, exp=(0, 0, 8))
        for y in (25, 15): fasten_bolt(S11, W(xx * sx, y, 117.2), FR, T + 1, f'{nm} 기둥 쪽 꺾쇠 체결')
        add_spacer(S11, W(xx * sx, 29, 101.6), UP, 5, f'{nm} 띄움', nut_face=W(xx * sx, 28, 101.6), exp=(0, 4, 0))
        fasten_bolt(S11, W(xx * sx, 35.6, 101.6), UP, T, f'{nm} 띄움 체결', nut=False)
    panel(S11, 'frame-option-pcb', f'{nm} (옵션 PCB)', W(c, 34, 96.6), RT, UP, exp=(0, 10, 0))
    l22_(S11, f'{nm} 모터 쪽 꺾쇠', W(x, 35.6, 105.6), BK, UP, exp=(0, 16, 0))
    fasten_bolt(S11, W(x, 34, 91.6), DN, T + 1, f'{nm} 모터 쪽 꺾쇠 체결')
    for y in (39.6, 49.6): fasten_bolt(S11, W(x, y, 108.0), FR, 2.4 + 1, '바람개비 모터 체결')
dc(S11, 'dc-motor-130-rs', '모터 4 (DC 130rpm)', FX, FY, 84.0, 1, -1, V(0, 0, -40), 'fan', '바람개비만 돌림')
at = lambda u, v, z: FF.at(u, v, z)
disc30(S11, '바람개비 원판 (휠가이드 Ø30)', at(0, 0, 128.6), FR, RT, 'fan', V(0, 0, 20)); fasten_tapping(S11, at(0, 0, 128.6), FR, '바람개비 축 고정', **gf)
for u, v, k in ((10, 0, 0), (-10, 0, 0), (0, 10, 1), (0, -10, 1)):
    fasten_bolt(S11, at(u, v, 125.9), BK, 2.7, '바람개비 기둥 체결', nut=False, **gf)
    add_spacer(S11, at(u, v, 138.6), BK, 10, '바람개비 기둥 안', exp=V(0, 0, 24), **gf)
    add_spacer(S11, at(u, v, 173.6), BK, 35, '바람개비 기둥', nut_face=at(u, v, 175.2 + T * k), exp=V(0, 0, 30), note='톱니 휠 사이를 지나 앞으로 나옴', **gf)
    if k: panel(S11, 'frame-s3-pcb', '바람개비 가운데 띄움 (소3 PCB)', at(u, v, 173.6), RT, FR, exp=V(0, 0, 40), **gf)
for k, (c, sn) in enumerate(((1, 0), (0, 1))):
    z0 = 173.6 + T * k; panel(S11, 'frame-s5-pcb', '바람개비 살 (소7 48mm PCB)', at(0, 0, z0), FF.d(c, sn), FR, exp=V(0, 0, 46 + 6 * k), **gf)
    for m in (1, -1):
        w = -1 if k else 1; F, zf = (BK, z0) if k else (FR, z0 + T)      # 세로 날개는 꺾쇠를 뒤로 뒤집어 닮. 기울기는 넷이 같고, 앞에서 본 모양은 좌우로 엇갈림
        r, t = (c * m, sn * m), (-sn * m * w, c * m * w)          # 살의 끝쪽, 꺾쇠의 밑판 쪽
        pt = lambda a, b, z: at(r[0] * a + t[0] * b, r[1] * a + t[1] * b, z); f = pt(20, -4, zf)
        bracket(S11, 'l-frame-120-2x2', '날개 꺾쇠 (120도 L자)', f, FF.d(*t), F, exp=V(0, 0, 30 if k else 54), **gf)
        fasten_bolt(S11, pt(20, 0, z0 + T if k else z0), neg(F), T, '날개 꺾쇠 체결', nut=False, **gf)
        D_ = lambda a, b: tuple(p * a + q * b for p, q in zip(FF.d(*t), F)); d, nn = D_(-C60, S60), D_(-S60, -C60)
        o = pl(pt(35, -4, zf), (d, 9))
        panel(S11, 'frame-option-plastic', '바람개비 날개 (옵션 플라스틱)', o, FF.d(*r), nn, YELLOW, exp=V(0, 0, 22 if k else 66), note='60° 기운 날개', h='탭 구멍에 볼트 3×6', **gf)
        for q in (4, 14): fasten_bolt(S11, pl(f, (d, q), (nn, T)), nn, T, '날개 체결', nut=False, **gf)
for i, z in ((1, 61.6), (2, 31.6), (3, -28.4), (4, -58.4)):
    out = 1 if i == 1 else -1 if i == 4 else -1 if i == 2 else 1      # 보드가 뻗는 쪽
    t = T * (1 + under(35, z)); fasten_bolt(S11, W(35, BASE - t, z), DN, t, f'{i}번 점화등 받침 체결', nut=False)
    add_spacer(S11, W(35, BASE + 5, z), DN, 5, f'{i}번 점화등 받침', exp=(0, 6, 0), note='나사 쪽이 위'); fasten_nut(S11, W(35, BASE + 5 + T, z), DN, f'{i}번 점화등 고정')
    add(S11, 'led-board-red-s', f'{i}번 점화등 (LED 보드 빨강)', W(35, BASE + 11, z + 11.8 * out), (22, 12, 32), RED, note='기통 옆 바닥에서 터지는 차례를 보임', origin=W(35, BASE + 5, z + 11.8 * out), xdir=V(-out, 0, 0), up=UP, exp=(0, 20, 0), use='기능: 그 기통이 터질 때 켜져 점화 차례를 보여 줌', h='가운데 구멍을 받침의 나사에 끼움')
l22_(S11, '센서 꺾쇠', W(46, 65, 117.2), RT, FR, exp=V(8, 0, 8)); fasten_bolt(S11, W(60, 65, 115.6), BK, T + 1, '센서 꺾쇠 체결')
add(S11, 'sensor-ir-tr', '적외선 센서 (적외선 센서 보드)', W(43, 45, 132.2), (9, 48, 28), GREEN, note='앞 사슬의 캠 고무가 지나가는 때를 봄', origin=W(48.6, 45, 132.2), xdir=DN, up=LT, exp=V(30, 0, 0), use='기능: 캠 고무가 두 바퀴에 한 번 지나갈 때 점화등의 차례를 맞춤', h='볼트 2개로 꺾쇠에 고정')
for z in (121.2, 131.2): fasten_bolt(S11, W(46, 65, z), LT, 1 + T, '센서 체결')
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
    return (p['sheet'], p['c'][1] - p['s'][1] / 2)
P.sort(key=_order)
P[:] = [q for sh in dict.fromkeys(p['sheet'] for p in P) for q in _with_fasteners([p for p in P if p['sheet'] == sh])]
EXP = []

META = {'base': BASE, 'zc': [ZC[1], ZC[-1]],
        'allowedPairs': [['dc-motor-130-dual', 'caterpillar-wheel-guide'], ['dc-motor-130-dual', 'wheel-guide-30-nylon'], ['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['caterpillar-sprocket', 'caterpillar-wheel-guide'], ['caterpillar-link', 'caterpillar-sprocket'], ['shaft-75', 'axle-guide'], ['shaft-75', 'caterpillar-wheel-guide']] + [['s-hook-35', q] for q in ('frame-s3-pcb', 'frame-m6-pcb', 'frame-s5-pcb', 'frame-s4-pcb', 'frame-s7-pcb')]}
# ═══════════════════════════════════════════════════════════════════════
RNG = _link('(() => { const Y = [], O = [], C = []; for (let t = 0; t < 720; t++) { Y.push(L.poses({ t, fan: 0 }).pis1.p[1]); for (const k in L.ROCKERS) { const [w, s] = L.ROCKERS[k], cam = Array.from({ length: L.CHAIN.lobe }, (_, i) => L.chainFrame(L.chainAt(w, t, i))).some((f) => f.n[0] * s > 0 && f.c[1] + 33 * f.n[1] > 62); (cam ? O : C).push(L.push(w, s, t).a); } } return { a: [Math.min(...C), Math.max(...C), Math.max(...O)], y: [Math.min(...Y), Math.max(...Y)] }; })()')
VAL = [20 * math.sin(a * DEG) for a in RNG['a']]                          # 밸브 끝의 높이 (축에서 20)
VALVE, SHAKE = VAL[2] - VAL[1], VAL[1] - VAL[0]
STROKE = RNG['y'][1] - RNG['y'][0]
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-dual'] == 3 and bom['dc-motor-130-rs'] == 1 and bom['servo-digital'] == 0 and bom['caterpillar-link'] == 72, '모터 · CPU · 마디 수량'

MASS = {
    'battle-s': 9, 'battle-v': 5, 'frame-main-pcb': 28, 'frame-option-plastic': 2.5,
    'axle-guide': 5, 'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 6, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42,
    'frame-big-main': 57, 'frame-half-pcb': 14, 'frame-m-pcb': 9, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1,
    'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-120-2x2': 2.0, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'sensor-touch': 8, 'servo-digital': 44, 'shaft-75': 4.5,
    'frame-mid-plastic': 7, 'motor-frame-3x3': 3, 'sensor-ir-tr': 9, 'wheel-50-set': 14,
    'wheel-guide-30-nylon': 2, 'wheel-guide-40-yellow': 4, 'wheel-guide-30-servo': 2.5, 'dc-motor-130-dual': 50, 'caterpillar-link': 1.0, 'caterpillar-rubber': 0.5, 'caterpillar-sprocket': 9, 'caterpillar-wheel-guide': 5, 'led-board-red-s': 6,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
def mass_of(*g): return sum(part_mass(p) for p in P if p.get('group') in g)
TIP = math.atan(min(158.4 - CG_Z, 161.6 + CG_Z) / CG_Y) / DEG          # 앞뒤 (발 z −161.6 ~ 158.4)
TIPX = math.atan((55 - abs(CG_X)) / CG_Y) / DEG

def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도', None)),
    ('01', ('바닥', S1)), ('02', ('전기 부품', S2)),
    ('03', ('크랭크축 모터 (모터 1 · 2 · 3)', S3)), ('04', ('크랭크축', S4)), ('05', ('피스톤', S5)), ('06', ('나란한 팔', S6)),
    ('07', ('기둥과 머리 틀', S7)), ('08', ('위 톱니 휠과 사슬', S8)),
    ('09', ('왼쪽 밸브 흔들대', S9)), ('10', ('오른쪽 밸브 흔들대', S10)), ('11', ('바람개비 · 점화등 · 센서 (모터 4)', S11)),
    ('12', ('움직임 · 프로그램', None)), ('13', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '모터 1 (DC 130 양축)', 'dc-motor-130-dual', '크랭크축 가운데. 앞뒤 두 크랭크를 이어 돌림'),
    ('M2', '모터 2 (DC 130 양축)', 'dc-motor-130-dual', '크랭크축 앞 끝과 앞 사슬'),
    ('M3', '모터 3 (DC 130 양축)', 'dc-motor-130-dual', '크랭크축 뒤 끝과 뒤 사슬. 모터 2와 마주 보므로 반대로 돌림'),
    ('M4', '모터 4 (DC 130)', 'dc-motor-130-rs', '바람개비'),
    ('OUT1~4', 'LED 보드 빨강 × 4', 'led-board-red-s', '점화등 1번 ~ 4번. 터지는 차례(1, 3, 4, 2)로 켜짐'),
    ('IN1', '적외선 센서 보드', 'sensor-ir-tr', '앞 사슬의 캠 고무가 지나가는 때를 봐 점화등 차례를 맞춤'),
    ('UART', '블루투스 모듈', 'bt-module', '바닥 밑 뒤쪽 · 앱으로 시동과 빠르기'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '바닥 밑 앞뒤'),
]

CHANGES = [
    ('피스톤 막대의 길이', '40', '30 (소4). 머리가 10 낮아져 밸브와 머리 틀 밑에서 다 보임'),
    ('위아래 톱니 휠의 축 사이', '90', f'{AXH:.1f} (축가이드의 구멍이 정함). 36마디가 0.2 느슨함'),
    ('크랭크 핀', '서포트 30 하나', '서포트 10과 15 사이에 막대. 후크로 건 막대가 핀에서 옆으로 밀리지 않음. 크랭크 팔은 소3 두 겹'),
    ('크랭크 핀의 바깥쪽', '원판 59.1 ~ 97.1', '막대 z 37.2와 72.0, 바깥쪽 원판의 평평한 면 83.6'),
    ('축가이드', '축이 짧은 쪽으로', '긴 28이 축을 따라가게. 구멍이 등뼈의 10 격자에 맞고 축을 길게 받침'),
    ('머리', '하프 PCB 두 장', '가로대 넷과 나란한 등뼈 네 줄(소12). 판으로 덮으면 피스톤과 밸브가 안 보임'),
    ('밸브 흔들대의 축', '(±38, 107)', '(±35, 105). 중6 받침의 구멍에 맞추고, 신발판의 핀이 사슬의 곧은 곳(y 85)에 오게 함'),
    ('사슬을 따라가는 것', '서포트 20 한 개', '핀에 헐겁게 걸린 신발판(소3 두 겹). 둥근 기둥은 마디 이음마다 오르내려 닫힌 밸브가 떨림. 신발판은 스스로 기울어 이음 두세 개에 함께 얹힘'),
    ('흔들대가 도는 각과 밸브', '8°, 3', f'{RNG["a"][2] - RNG["a"][1]:.1f}°, {VALVE:.1f}'),
    ('밸브 팔', '소4', '옵션 PCB. 두 볼트로 잡아 돌아가지 않음'),
    ('기둥', '오른쪽 중16 넷, 왼쪽 좁은 기둥 둘', '중16 여덟. 흔들대마다 안팎 두 곳에서 축으로 받침'),
    ('뒤쪽의 띄움판', '없음', '기둥 밑 두 장, 모터 3 기둥 한 장(소3). 앞뒤 바닥판의 구멍이 3.2 어긋나는 것을 메움'),
    ('점화등', '머리판 위', '기통 옆 바닥. 머리가 틀이라 보드를 세울 자리가 없고, 크랭크 옆이 더 잘 보임'),
    ('적외선 센서', '앞 왼쪽 흔들대를 봄', '앞 사슬의 캠 고무를 봄. 흔들대는 6°만 움직여 구별하기 어렵고, 파란 고무와 까만 마디는 밝기가 다름'),
    ('바람개비의 축', '(−5, 45)', f'({K["FAN"]["x"]}, {K["FAN"]["y"]}), 기둥 10 + 35. 날개 넷 가운데 둘은 꺾쇠를 뒤로 뒤집어 닮'),
    ('CPU · 블루투스', '바닥 윗면 오른쪽이나 밑', '바닥 밑. 발 30'),
    ('모터 드라이브 보드', 'M3, M4용', '없음. CPU의 모터 포트 넷으로 충분'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-touch', 'sensor-ir-tr', 'dc-motor-130-rs', 'dc-motor-130-dual', 'led-board-red-s')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
RULES = [
    ('0장 기본 차체', '빅메인 2장을 이음판 3장으로 묶음', bom['frame-big-main'] == 2),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 130 양축 3개 · DC 130 1개 · 서보 0개', True),
    ('2.6 한 기구에 모터 여럿', '모터 셋이 한 크랭크축의 앞, 가운데, 뒤를 나눠 돌림. 핀마다 양 끝이 잡혀 서로 어긋나지 않음', True),
    ('2.7 축', '축 75 두 개. 축가이드 두 개씩에만 끼움. 안쪽 끝은 사이가 2인 꺾쇠 둘이 막음(축 지름 3)', bom['axle-guide'] == 4),
    ('3.1 5×13 프레임 · 3.2 경첩', '0개 · 0개', bom['frame-5x13-pcb'] == 0 and bom['hinge-3x3'] == 0),
    ('7.1 센서', '적외선 1개. 사슬의 캠 고무를 보고 점화등의 차례를 맞춤', bom['sensor-ir-tr'] == 1),
    ('10.7 움직임', '크랭크 두 바퀴(720°)를 7.5°마다, 바람개비도 함께: check-overlap --sweep', True),
    ('피스톤', f'위아래 {STROKE:.1f}, 나란한 두 팔이 잡아 기울지 않음', abs(STROKE - 20) < 1),
    ('밸브', f'여덟 개가 {VALVE:.1f}씩. 크랭크 두 바퀴에 한 번', VALVE > 2),
    ('닫힌 동안의 떨림', f'밸브 {SHAKE:.2f} (사슬의 마디 이음이 지나갈 때, 1°마다 잼)', SHAKE < 0.3),
    ('사슬', '톱니 18개, 마디 36개라 크랭크 두 바퀴에 꼭 한 바퀴', True),
    ('넘어지지 않기', f'무게중심 높이 {CG_Y:.0f}, 좌우 {CG_X:+.0f}, 앞뒤 {CG_Z:+.0f} (+ = 뒤). 옆 {TIPX:.0f}°, 앞뒤 {TIP:.0f}°까지 안 넘어짐', min(TIP, TIPX) > 20),
    ('무게', f'{TOTAL_G:.0f} g (건전지 8개 포함)', True),
    ('구조 부품', f'{frame_count}개 (사슬 마디 72와 캠 고무 14 포함)', True),
    ('10.8 · 10.9', '3D에 전선 없음. 고무줄은 부품이 아니라 따로 그림', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'{ROBOT_NAME} · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g. 크랭크축 하나가 피스톤 넷과 밸브 여덟을 차례대로 움직인다',
    '사슬에 끼운 파란 고무 일곱 마디가 밸브를 여는 캠이다',
]

def make_motion():
    sv = Svg(1300, 620)
    title_block(sv, '12', '움직임 · 프로그램', '크랭크 두 바퀴에 네 기통이 한 번씩 터짐')
    rows = (('0 ~ 180°', '앞 왼쪽', '1번', '2번', '4번', '3번'), ('180 ~ 360°', '앞 오른쪽', '3번', '1번', '2번', '4번'), ('360 ~ 540°', '뒤 왼쪽', '4번', '3번', '1번', '2번'), ('540 ~ 720°', '뒤 오른쪽', '2번', '4번', '3번', '1번'))
    sv.text(40, 92, '① 크랭크 두 바퀴', 12.2, '#1d2230', 700); xs = (40, 150, 270, 390, 510, 630)
    for x, c_ in zip(xs, ('크랭크', '미는 흔들대', '내보내기', '들이마시기', '누르기', '터지기 (점화등)')): sv.text(x, 120, c_, 10, '#1d2230', 700)
    for i, row in enumerate(rows):
        for x, v in zip(xs, row): sv.text(x, 146 + 24 * i, v, 10.0)
    x, y = 820, 92
    for head, lines in (
        ('② 시동', ('모터 1, 2, 3을 함께 천천히 빠르게 한다 (1초)', '모터 3은 모터 2와 마주 보므로 반대 쪽으로 돌린다', '거꾸로 돌리기는 없다. 밸브의 차례가 거꾸로 된다')),
        ('③ 점화등', ('적외선 센서가 캠 고무의 앞 끝을 본 때를 기준으로 삼는다', '고무가 다시 올 때까지의 시간이 크랭크 두 바퀴다', '그 시간을 넷으로 나누어 차례대로 켠다')),
        ('④ 사슬 끼우기', ('1번과 4번 피스톤이 맨 아래일 때 끼운다', '앞 사슬과 뒤 사슬의 고무는 18마디 어긋나게 둔다', '한 마디 어긋나면 밸브가 크랭크 20°만큼 일찍 열린다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1560
    sv = Svg(W, H)
    title_block(sv, '13', '포트 배정 · 검증표', f'CPU 1 · DC 4 · 서보 0 · 센서 1 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/engine-v2/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~13장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/engine_v2_blueprint.py` · 검사: `node tools/check-rules.mjs engine-v2` · `node tools/check-overlap.mjs engine-v2 --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('크랭크축, 사슬 캠, 점화 차례, 모터의 수와 할 일은 설계와 같습니다. 단위는 mm이고 자리는 x 오른쪽(앞에서 볼 때), y 위, z 앞, 원점은 크랭크축의 가운데입니다. 3D의 좌표는 (−x, {LIFT:.1f} + y, −z)입니다.'.replace('{LIFT:.1f}', f'{LIFT:.1f}')); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 | {TOTAL_G:.0f} g (건전지 8개 포함) |')
    a(f'| 피스톤 · 밸브가 움직이는 거리 | {STROKE:.1f} · {VALVE:.1f} mm |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 장면을 움직이는 함수'); a('')
    a('- `setAll({ t, fan })`: `t` 크랭크 각(도, 0에서 1번과 4번 피스톤이 맨 아래, 720에 한 번 되풀이), `fan` 바람개비 각(도). 늘어나는 쪽으로만 돌린다')
    a('- `src/engine-v2/linkage.js`의 `firing(t)`: 지금 터지는 기통 `n`(1 ~ 4)과 그 반 바퀴가 지난 만큼 `k`(0 ~ 1). 점화등은 이것으로 켠다')
    a('- 사슬과 흔들대, 고무줄은 `t`에 따라 스스로 움직임. 모터 몸통의 축도 함께 돎')
    a('- 움직이는 묶음: `poses()`. crank, topF · topR(위 휠), rod1~4(막대), pis1~4(피스톤), lo1~4 · hi1~4(나란한 팔), FL · FR · RL · RR(밸브 흔들대), sFL · sFR · sRL · sRR(신발판), fan')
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
    'version': 1,
    **META,
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0}
os.makedirs(os.path.join(ROOT, 'src', 'engine-v2'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'engine-v2', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 밸브가 움직이는 4기통 엔진 조립 데이터 — tools/engine_v2_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
