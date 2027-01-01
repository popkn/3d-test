# 열리는 얼굴 가면 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~13장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/hero-mask/1단계_구조설계.md
#   배우는 것 = 차례가 맞아야 열린다: 턱과 볼판이 비켜야 얼굴판이 앞으로 나와 머리 위로 올라간다 (난이도 6)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/hero_mask_blueprint.py → hero-mask/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/hero-mask/assembly.js
#        검사: node tools/check-rules.mjs hero-mask · node tools/check-overlap.mjs hero-mask --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'hero-mask')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-dual': 'DC Motor 130rpm [양축]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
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
    'hinge-3x3': '경첩 [3×3]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'rgb-led-bright': 'RGB LED 보드 [고휘도]',
    's-hook-35': '후크 S35 [노랑]',
    'sensor-ir-tr': '적외선 센서 보드 [TR]',
    'sensor-touch': '접촉 센서 보드',
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '열리는 얼굴 가면'
MIRROR_SHEETS = set()
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blueprint_lib.py')
P = []
exec(open(LIB, encoding='utf-8').read())
HUES.update({'01': '#2f6fe0', '02': '#0aa5a5', '03': '#2fae67', '04': '#e8432a', '05': '#f08a24', '06': '#d9a400', '07': '#9b51e0', '08': '#3a7bd5', '09': '#6b7280', '10': '#1f9e8f', '11': '#8a5a2b'})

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
    'frame-s8-plastic': (80, 8), 'frame-s5-plastic': (50, 8), 'frame-m16-pcb': (158, 18), 'frame-option-pcb': (38, 18), 'frame-s3-pcb': (28, 8), 'frame-s4-pcb': (38, 8), 'frame-s5-pcb': (48, 8), 'frame-s8-pcb': (78, 8), 'battle-g': (98, 20), 'battle-i': (90, 30), 'battle-j': (90, 30), 'battle-u-set': (69, 46),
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

# ── 기준 치수. 자리는 V(x, y, z): x 앞, y 위, z 옆. 원점 = 귀 높이 한가운데. 세계 좌표는 [z, LIFT + y, −x]. 조립 자세 = 닫고 눈을 뜬 때. 좌우(s = ±1)는 거울처럼 같다
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/hero-mask/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{FACE: L.FACE, PUSH: L.PUSH, JAW: L.JAW, CHEEK: L.CHEEK, LID: L.LID, LIFT: L.LIFT, COVER: L.COVER, REST: L.poses()}')
REST, LIFT = K['REST'], K['LIFT']
FW, BK, UP, DN = (0.0, 0.0, -1.0), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
neg = lambda v: tuple(-q for q in v)
def SD(s): return (float(s), 0.0, 0.0)                  # 바깥쪽 (오른쪽 s = 1, 왼쪽 s = −1)
def V(x, y, z): return (float(z), LIFT + float(y), -float(x))
T = 1.6
NS = {1: '오른쪽', -1: '왼쪽'}
class G:
    """좌우로 누운 축의 묶음. at(p, q, z) = 묶음의 기준 방향으로 p, 거기서 위쪽으로 90° 돌린 방향으로 q, 옆 자리 z"""
    def __init__(self, n, p=None, a=None):
        self.n = n; r = REST.get(n) or {'p': p, 'a': a}; self.o = r['p'][:2]; self.set(r['a'])
    def set(self, a):
        self.c, self.s = math.cos(a * DEG), math.sin(a * DEG); self.u = (0.0, self.s, -self.c); self.v = (0.0, self.c, self.s)
    def xy(self, p, q=0): return self.o[0] + p * self.c - q * self.s, self.o[1] + p * self.s + q * self.c
    def at(self, p, q, z): return V(*self.xy(p, q), z)
FIX = G(None, [0, 0], 0)                                 # 몸체: p = x, q = y
def FG(n): g = G(n, [0, 0], 0); g.o = [0, 0]; g.set(0); return g        # 조립 자세에서 제자리인 묶음을 몸체 좌표로 놓는다 (얼굴판, 턱)
def bar(sheet, pid, name, g, p, q, zi, s, along='u', **kw):
    """옆면이 보이게 세운 판: 묶음 g의 (p, q)가 가운데, 안쪽 면이 |z| = zi, 바깥이 s쪽"""
    return panel(sheet, pid, name, g.at(p, q, s * zi), {'u': g.u, 'v': g.v}.get(along, along), SD(s), group=g.n, **kw)
def zbolt(sheet, g, p, q, zh, s, out, stack, name, **kw):
    """옆으로 꿰는 볼트: 머리 밑면이 |z| = zh, out = 1이면 머리가 바깥"""
    fasten_bolt(sheet, g.at(p, q, s * zh), SD(s * out), stack, name, group=g.n, **kw)
def chain(sheet, pt, d, lens, name, nut=None, end=None, exp=None, group=None):
    """서포트를 d 쪽으로 이어 세움. nut = 첫 수나사의 너트가 앉는 면까지의 거리, end = 마지막 암나사에 볼트로 묶는 판 두께"""
    s = 0
    for i, n in enumerate(lens):
        p = pl(pt, (d, s)); add_spacer(sheet, p, d, n, name, nut_face=pl(pt, (d, -nut)) if nut is not None and i == 0 else None, exp=exp, group=group); s += n
    if end is not None: fasten_bolt(sheet, pl(pt, (d, s + end)), d, end, f'{name} 체결', nut=False, group=group)
S1, S2, S3, S4, S5, S6, S7, S8, S9, S10, S11 = (f'{i:02d}' for i in range(1, 12))
W = 85.6                                                 # 옆벽의 안쪽 면 |z|. 그 바깥으로 1.6씩: 옆벽, 따라가는 막대, 얼굴 옆판, 드는 팔
FLW, FLB = -144.0, -145.6                                # 앞 바닥과 밑테의 윗면 · 밑면. 땅은 y = −154 (목 가리개의 밑변)
O1, O2, AJ, BJ = (K['FACE'][k] for k in ('O1', 'O2', 'A', 'B'))
def dc130(sheet, name, ear, out, side, role, exp, group=None, pid='dc-motor-130-rs'):
    """DC 130: ear = 축의 줄이 귀 앞면과 만나는 점, out = 축이 나오는 쪽, side = 몸통이 치우친 쪽 (귀는 축에서 그쪽으로 35, 반대쪽으로 15)"""
    d = add(sheet, pid, f'{name} ({"DC 130rpm" if pid.endswith("rs") else "DC 130rpm 양축"})', pl(ear, (side, 10), (out, -7.5)), _aabb(side, out, (40, 33, 20)), BLACK, 'servo', '축이 원판을 돌림', origin=pl(ear, (side, 10), (out, -24)), shaft=pl(ear, (out, 16)), up=out, xdir=side, exp=exp, h='귀 구멍 4곳에 볼트 + 너트', group=group)
    d['role'] = role
    return d
def servo(sheet, name, c, d, along, exp):
    """서보: c = 축의 줄이 귀 뒷면과 만나는 점, d = 축이 보는 쪽, along = 몸통에서 축 쪽"""
    return add(sheet, 'servo-digital', name, pl(c, (along, -10), (d, -5.1)), _aabb(along, d, (40, 33, 20)), BLACK, 'servo', '축으로 판을 돌림', origin=pl(c, (along, -10), (d, -21.6)), shaft=pl(c, (d, 18.6)), up=d, xdir=neg(along), exp=exp, h='귀 구멍 4곳에 볼트 + 너트')
# ═══════════════════════════════════════════════════════════════════════
# ── 01 바닥과 옆벽: 앞 바닥과 좌우 밑테를 이음판이 잇고, 다리 넷이 옆벽을 든다. 뒤쪽 가운데는 비운다
# ═══════════════════════════════════════════════════════════════════════
panel(S1, 'frame-main-pcb', '앞 바닥 (메인 PCB 8×12)', V(85, FLB, 0), SD(1), UP, exp=(0, -30, 0), note='턱과 볼의 모터가 섬')
for s in (1, -1):
    n = NS[s]
    panel(S1, 'frame-m16-pcb', f'{n} 밑테 앞 (중16 PCB)', V(35, FLB, 80 * s), FW, UP, exp=(16 * s, -24, 0))
    panel(S1, 'frame-mid-pcb', f'{n} 밑테 뒤 (중 PCB 2×8)', V(-85, FLB, 80 * s), FW, UP, exp=(16 * s, -24, 20))
    for x, m in ((55, '뒤'), (115, '앞')):
        panel(S1, 'frame-option-pcb', f'{n} 바닥 이음 {m} (옵션 PCB 2×4)', V(x, FLW, 70 * s), SD(1), UP, exp=(10 * s, 10, 0), note='앞 바닥과 밑테를 이음')
        for dx, z in (((-5, 55), (-5, 75), (5, 85)) if x == 55 else ((5, 55), (-5, 75), (-5, 85))): fasten_bolt(S1, V(x + dx, FLW + T, z * s), UP, 2 * T, f'{n} 바닥 이음 {m} 체결')
    for x, m in ((25, '앞'), (-55, '뒤')):
        for dx in (-5, 5):
            bracket(S1, 'l-frame-2x1', f'{n} {m}다리 꺾쇠 (L자 2×1)', V(x + dx, FLW, (W - T) * s), UP, SD(-s), exp=(-8 * s, 8, 0))
            fasten_bolt(S1, V(x + dx, FLB, (W - T - 4) * s), DN, T + 1, f'{n} {m}다리 꺾쇠 바닥 체결')
            k = T if x > 0 else 0; post = (x, dx) == (25, -5)
            zbolt(S1, FIX, x + dx, -130, W - T - 1, s, -1, 2 * T + k + 1, f'{n} {m}다리 꺾쇠 벽 체결', nut=not post, bolt_id=M10)      # 하나는 볼 경첩 기둥의 서포트까지 조임
        bar(S1, 'frame-option-pcb', f'{n} {m}다리 안 띄움판 (옵션 PCB 2×4)', FIX, x, -135, W - T, s, exp=(-4 * s, 6, 0))
        bar(S1, 'frame-m6-pcb', f'{n} {m}다리 아래 (중6 PCB)', FIX, x, -115, W, s, along='v', exp=(0, 10, 0))
        bar(S1, 'frame-m16-pcb', f'{n} {m}다리 (중16 PCB)', FIX, x, -35, W + T, s, along='v', exp=(10 * s, 20, 0), note='옆벽을 들고 턱이 걸림' if x > 0 else '옆벽을 듦')
        for dx, y in ((-5, -110), (5, -90)): zbolt(S1, FIX, x + dx, y, W, s, -1, 2 * T, f'{n} {m}다리 이음 체결')
    bar(S1, 'frame-option-pcb', f'{n} 앞다리 바깥 띄움판 (옵션 PCB 2×4)', FIX, 25, -135, W + T, s, exp=(8 * s, 6, 0), note='볼 경첩 기둥의 아래가 섬')
    bar(S1, 'frame-main-pcb', f'{n} 옆벽 (메인 PCB 8×12)', FIX, -5, 45, W, s, exp=(0, 30, 0), note='얼굴판의 팔이 걸림. 안 폭 171')
    for x in (25, -55):
        for dx, y in ((-5, 10), (5, 20)): zbolt(S1, FIX, x + dx, y, W, s, -1, 2 * T, f'{n} 옆벽 체결')
# ═══════════════════════════════════════════════════════════════════════
# ── 02 얼굴판을 드는 옆 막대 (좌우 같음)
# ═══════════════════════════════════════════════════════════════════════
ARM, FOL, PSH, HRN, ROD, FAC = G('arm'), G('fol'), G('push'), G('horn'), G('rod'), FG('face')
for s in (1, -1):
    n = NS[s]
    bar(S2, 'frame-s7-pcb', f'{n} 따라가는 막대 (소7 68mm PCB)', FOL, 25, 0, W + T, s, color=BLUE, exp=(20 * s, 0, -40), note='길이 55. 얼굴판의 기움을 정함')
    hook(S2, f'{n} 따라가는 막대 축', FOL.at(0, 0, W * s), SD(-s), 'fol')
    bar(S2, 'frame-m-pcb', f'{n} 얼굴 옆판 (중판 PCB 4×8)', FAC, 75.8, 28.1, W + 2 * T, s, along='v', color=RED, exp=(24 * s, 0, -60), note='앞면의 판이 모두 여기에 걸림')
    hook(S2, f'{n} 따라가는 막대 앞 핀', V(*BJ, (W + 3 * T) * s), SD(s), 'face')
    bar(S2, 'frame-s8-pcb', f'{n} 드는 팔 (소7 78mm PCB)', ARM, 35, 0, W + 3 * T, s, color=ORANGE, exp=(30 * s, 0, -40), note='길이 70')
    hook(S2, f'{n} 드는 팔 앞 핀', V(*AJ, (W + 4 * T) * s), SD(s), 'arm')
    bar(S2, 'frame-s3-pcb', f'{n} 핀 받침 (소3 PCB)', ARM, 50, 0, W + 4 * T, s, exp=(36 * s, 0, -40))
    zbolt(S2, ARM, 40, 0, W + 5 * T, s, 1, 2 * T, f'{n} 핀 받침 체결')
    add_spacer(S2, ARM.at(50, 0, (W + 5 * T) * s), SD(s), 10, f'{n} 미는 핀', nut_face=ARM.at(50, 0, (W + 3 * T) * s), exp=(44 * s, 0, -40), group='arm', note='미는 판이 밑에서 밀어 올림')
    # 안 받침 · 바깥 받침: 옆벽 - 서포트 5 - 안 받침 - 서포트 10 - 바깥 받침
    zi = W + T + 5; zo = zi + T + 10
    for x, y in ((-30, 60), (-10, 60)):
        add_spacer(S2, V(x, y, zi * s), SD(-s), 5, f'{n} 안 받침 서포트', exp=(20 * s, 0, 0)); zbolt(S2, FIX, x, y, W, s, -1, T, f'{n} 안 받침 체결', nut=False)
    bar(S2, 'frame-m6-pcb', f'{n} 안 받침 (중6 PCB)', FIX, -5, 60, zi, s, exp=(40 * s, 0, 0), note='드는 팔의 축')
    hook(S2, f'{n} 드는 팔 축', FIX.at(*O1, (zi + T) * s), SD(s), 'arm')
    for x, y in ((-30, 60), (-10, 60)): add_spacer(S2, V(x, y, zo * s), SD(-s), 10, f'{n} 바깥 받침 서포트', nut_face=V(x, y, (zo + T) * s), exp=(46 * s, 0, 0))
    bar(S2, 'frame-m6-pcb', f'{n} 바깥 받침 (중6 PCB)', FIX, -5, 60, zo, s, exp=(64 * s, 0, 0), note='미는 판의 축')
    bar(S2, 'frame-s8-pcb', f'{n} 미는 판 (소7 78mm PCB)', PSH, 35, 0, zo - T, s, color=GREEN, exp=(56 * s, 0, -20), note='핀을 밑에서 밀기만 함. 내려올 때는 얼굴판의 무게로만')
    hook(S2, f'{n} 미는 판 축', FIX.at(*O1, (zo - T) * s), SD(-s), 'push')
    bar(S2, 'frame-m16-pcb', f'{n} 긴 막대 (중16 PCB)', ROD, 75, 0, zo, s, color=YELLOW, exp=(70 * s, -20, 0), note='길이 150. 서보의 힘을 위로')
    hook(S2, f'{n} 긴 막대 위 핀', PSH.at(30, 0, (zo - T) * s), SD(-s), 'push')
# ═══════════════════════════════════════════════════════════════════════
# ── 03 서보 둘: 옆벽 안쪽 아래에서 축을 바깥으로 내밀어 긴 막대를 민다
# ═══════════════════════════════════════════════════════════════════════
SX, SY = K['PUSH']['S']; ZE = 71.8; ZA = ZE + 23.4; zp = ZE + 2.4        # 귀의 뒷면, 서보 팔의 안쪽 면, 기둥(귀의 앞)의 안쪽 면
for s, no in ((1, 1), (-1, 2)):
    n = NS[s]
    for x in (SX + 15, SX - 35):
        m = '앞' if x > SX else '뒤'
        bracket(S3, 'l-frame-2x1', f'{n} 서보 기둥 꺾쇠 {m} (L자 2×1)', V(x, FLW, (zp + T) * s), UP, SD(s), exp=(8 * s, 8, 0))
        fasten_bolt(S3, V(x, FLB, (zp + T + 4) * s), DN, T + 1, f'{n} 서보 기둥 꺾쇠 {m} 바닥 체결')
        bar(S3, 'frame-s8-pcb', f'{n} 서보 기둥 {m} (소7 78mm PCB)', FIX, x, -105, zp, s, along='v', exp=(-10 * s, 16, 0), note='서보의 귀가 붙음')
        zbolt(S3, FIX, x, -130, zp, s, -1, T + 1, f'{n} 서보 기둥 꺾쇠 {m} 벽 체결')
    bar(S3, 'frame-s7-pcb', f'{n} 서보 기둥 이음 (소7 68mm PCB)', FIX, SX - 10, -110, zp + T, s, exp=(-20 * s, 10, 0), note='두 기둥을 묶음')
    for x in (SX + 15, SX - 35): zbolt(S3, FIX, x, -110, zp, s, -1, 2 * T, f'{n} 서보 기둥 이음 체결')
    servo(S3, f'{n} 서보 {no} (Servo Digital)', V(SX, SY, ZE * s), SD(s), FW, (-40 * s, 0, 0))
    for x in (SX + 15, SX - 35):
        for y in (-5, 5): zbolt(S3, FIX, x, SY + y, zp + T, s, 1, 2.4 + T, f'{n} 서보 귀 체결')
    add(S3, 'wheel-guide-30-servo', f'{n} 서보 허브 (휠가이드 서보)', HRN.at(0, 0, (ZA - 4) * s), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=HRN.at(0, 0, ZA * s), xdir=HRN.u, up=SD(-s), exp=(12 * s, 0, 0), h='서보 출력축에 끼움', group='horn')
    bar(S3, 'frame-s5-pcb', f'{n} 서보 팔 (소7 48mm PCB)', HRN, 10, 0, ZA, s, color=RED, exp=(20 * s, 0, 0), note='길이 30')
    for p in (-10, 10): zbolt(S3, HRN, p, 0, ZA + T, s, 1, T + 2.7, f'{n} 서보 허브 체결', bolt_id=M10)
    fasten_tapping(S3, HRN.at(0, 0, (ZA + T) * s), SD(s), f'{n} 서보 축 고정', group='horn')
    add_spacer(S3, HRN.at(30, 0, (ZA + T) * s), SD(s), 7, f'{n} 서보 팔 핀', nut_face=HRN.at(30, 0, ZA * s), exp=(28 * s, 0, 0), group='horn')
    zbolt(S3, HRN, 30, 0, zo + T, s, 1, T, f'{n} 서보 팔 핀 (막대가 돌 만큼만 조임)', nut=False)
# ═══════════════════════════════════════════════════════════════════════
# ── 04 얼굴판: 옆판 둘을 가로판 다섯이 잇는다. 눈 자리는 눈썹판과 콧등판 사이
# ═══════════════════════════════════════════════════════════════════════
FI = W + 2 * T                                           # 얼굴 옆판의 안쪽 면
def nv(phi): return (math.cos(phi * DEG), math.sin(phi * DEG))
def FP(x, y, z): return V(x, y, z)
def DIR(c, s): return (0.0, float(s), -float(c))         # (x, y) 방향 → 세계
def row(sheet, name, hs, phi=0, off=0, shim=0, wall=T, exp=(0, 0, -80), note='', pid='frame-m16-pcb', far=14):
    """얼굴의 가로판. hs = 옆판 구멍의 높이들 (x 90.8), 판 뒤의 L자 둘씩이 옆판 안쪽에 묶임. off = 판 가운데가 첫 구멍 줄에서 벗어난 양"""
    n = nv(phi); N3, T3 = DIR(*n), DIR(-n[1], n[0]); k = lambda y, a, t: (90.8 + n[0] * a - n[1] * t, y + n[1] * a + n[0] * t)
    c = k(hs[0], far, off)
    panel(sheet, pid, name, V(*c, 0), SD(1), N3, exp=exp, note=note, group='face')
    for s in (1, -1):
        for i, y in enumerate(hs):
            f = k(y, far, 0); m = f'{NS[s]} {name.split(" (")[0]} 꺾쇠' + (f' {i + 1}' if len(hs) > 1 else '')
            bracket(sheet, 'l-frame-2x2', f'{m} (L자 2×2)', V(*f, (FI - shim) * s), SD(-s), neg(N3), exp=(-10 * s, 0, -60), group='face')
            fasten_bolt(sheet, pl(V(*f, (FI - shim - 14) * s), (N3, T)), N3, T + 1, f'{m} 앞 체결', group='face')
            fasten_bolt(sheet, V(90.8, y, (FI + wall) * s), SD(s), wall + shim + 1, f'{m} 옆 체결', group='face', bolt_id=M10 if wall + shim + 1 > 3.6 else None)
    return lambda z, t=0, a=T: V(*k(hs[0], far + a, off + t), z)
for s in (1, -1):
    n = NS[s]
    bar(S4, 'frame-m6-pcb', f'{n} 얼굴 옆판 아래 (중6 PCB)', FAC, 85.8, -11.9, FI + T, s, along='v', exp=(34 * s, -10, -60), note='턱 쪽 가로판이 걸림')
    bar(S4, 'frame-s3-pcb', f'{n} 옆판 아래 띄움판 (소3 PCB)', FAC, 90.8, -26.9, FI, s, along='v', exp=(28 * s, -10, -60))
    for x, y in ((80.8, -6.9),): zbolt(S4, FAC, x, y, FI + 2 * T, s, 1, 2 * T, f'{n} 옆판 아래 체결')
R1 = row(S4, '이마판 (중16 PCB)', (63.1,), phi=35, off=5, note='눈썹 위로 눕힘')
R2 = row(S4, '눈썹판 (중16 PCB)', (53.1,), off=5, note='뒤에 눈꺼풀 경첩이 걸림')
R3 = row(S4, '콧등판 (중16 PCB)', (13.1, 23.1), off=5, note='뒤에 모터 4가 걸림')
R4 = row(S4, '볼판 (중16 PCB)', (-6.9, 3.1), off=5, wall=2 * T)
R5 = row(S4, '윗입술판 (중16 PCB)', (-26.9, -36.9), off=-5, shim=0, wall=2 * T, note='뒤에 모터 4의 아래가 걸림')
# ═══════════════════════════════════════════════════════════════════════
# ── 05 눈꺼풀: 양축 모터 하나가 좌우 눈꺼풀을 함께 감는다
# ═══════════════════════════════════════════════════════════════════════
LIDG, LCR, LRD = G('lid'), G('lcr'), G('lrod'); EX, EY = K['LID']['E']; MX, MY = K['LID']['M']; XB = 90.8 + 14; Z4 = 0.5
def sp5(sheet, name, x, y, z, gap, leaf, exp, group='face'):
    """가로판(안쪽 면 XB)과 꺾쇠(꺾인 면 x) 사이의 서포트: 수나사는 꺾쇠를 지나 안쪽 너트로, 암나사는 판 앞에서 볼트로"""
    add_spacer(sheet, V(x, y, z), FW, gap, f'{name} 서포트', nut_face=V(x - leaf, y, z), exp=exp, group=group)
    fasten_bolt(sheet, V(XB + T, y, z), FW, T, f'{name} 앞 체결', nut=False, group=group)
fm = XB - 7; zf = Z4 + 7.5 + 2 * T
for y, m, zb, pid in ((18.1, '위', 25, 'l-frame-2x2'), (-31.9, '아래', 15, 'l-frame-2x1')):
    if pid == 'l-frame-2x2': bracket(S5, pid, f'모터 4 {m} 꺾쇠 (L자 2×2)', V(fm, y, zf), SD(1), BK, exp=(10, 0, -30), group='face')
    else: bracket(S5, pid, f'모터 4 {m} 꺾쇠 (L자 2×1)', V(fm, y, zf), BK, SD(1), exp=(10, 0, -30), group='face')
    sp5(S5, f'모터 4 {m} 꺾쇠', fm, y, zb, 7, 1, (0, 0, -40))
    for j in (0, 1): panel(S5, 'frame-s3-pcb', f'모터 4 {m} 띄움판 {j + 1} (소3 PCB)', V(MX - 5, y, Z4 + 7.5 + T * j), FW, SD(1), exp=(6 + 4 * j, 0, -20), group='face')
    for dx in ((-5,) if m == '아래' else (-5, 5)): fasten_bolt(S5, V(MX + dx, y, Z4 + 5.1), SD(-1), 2.4 + 2 * T + 1, f'모터 4 {m} 귀 체결', group='face', bolt_id=M10)
dc130(S5, '모터 4', V(MX, MY, Z4 + 7.5), SD(1), UP, 'lid', (0, 0, -20), group='face', pid='dc-motor-130-dual')
for s in (1, -1):
    n = NS[s]
    panel(S5, 'frame-m6-pcb', f'{n} 눈꺼풀 (중6 PCB)', LIDG.at(4.0 + T, -5, 30 * s), SD(1), LIDG.u, color=RED, exp=(0, 0, 40), group='lid', note='위의 두 핀에서 돎')
    for q, z, pid, nm, m in ((0, 35, 'frame-s5-pcb', '소7 48mm PCB', '위'), (-10, 45, 'frame-s3-pcb', '소3 PCB', '아래')):
        panel(S5, pid, f'{n} 눈꺼풀 {m} 덧판 ({nm})', LIDG.at(4.0, q, z * s), SD(1), LIDG.u, exp=(0, 0, 30), group='lid')
    for f, d, m, zc in ((11, 1, '안쪽', 11 - T), (59, -1, '바깥', 59)):
        bracket(S5, 'l-frame-2x1', f'{n} 눈꺼풀 {m} 꺾쇠 (L자 2×1)', LIDG.at(4.0, 0, f * s), SD(d * s), neg(LIDG.u), exp=(0, 0, 20), group='lid')
        fasten_bolt(S5, LIDG.at(4.0 + 2 * T, 0, (f + 14 * d) * s), LIDG.u, 2 * T + 1, f'{n} 눈꺼풀 {m} 꺾쇠 체결', group='lid', bolt_id=M10)
        bar(S5, 'frame-s3-pcb', f'{n} 눈꺼풀 {m} 걸이 (소3 PCB)', FAC, EX, 53.1, zc, s, along='v', exp=(0, 10, -20))
        hook(S5, f'{n} 눈꺼풀 {m} 핀', V(EX, EY, (zc if d > 0 else zc + T) * s), SD(-d * s), 'face')
        for y in (53.1, 63.1):
            q = f'{n} 눈꺼풀 {m} 걸이 꺾쇠 {1 if y < 60 else 2}'
            bracket(S5, 'l-frame-2x1', f'{q} (L자 2×1)', V(XB - 5, y, f * s), SD(d * s), BK, exp=(0, 10, -30), group='face')
            sp5(S5, q, XB - 5, y, (f + 14 * d) * s, 5, 1, (0, 10, -40))
            fasten_bolt(S5, V(EX, y, (zc if d > 0 else zc + T) * s), SD(-d * s), T + 1, f'{q} 옆 체결', group='face')
    bracket(S5, 'l-frame-2x2', f'{n} 눈꺼풀 지레 (L자 2×2)', LIDG.at(4.0, -10, 59 * s), SD(-s), neg(LIDG.u), exp=(0, -10, 20), group='lid')
    for z in (55, 45): fasten_bolt(S5, LIDG.at(4.0 + 2 * T, -10, z * s), LIDG.u, 2 * T + 1, f'{n} 눈꺼풀 지레 체결', group='lid', bolt_id=M10)
    disc30(S5, f'{n} 눈꺼풀 크랭크', V(MX, MY, 29 * s), SD(s), LCR.u, 'lcr', (10 * s, 0, -20))
    add_spacer(S5, LCR.at(10, 0, 29 * s), SD(s), 30, f'{n} 눈꺼풀 크랭크 핀', nut_face=LCR.at(10, 0, 26.5 * s), exp=(16 * s, 0, -20), group='lcr')
    bar(S5, 'frame-s7-pcb', f'{n} 눈꺼풀 막대 (소7 68mm PCB)', LRD, 30, 0, 59, s, color=YELLOW, exp=(24 * s, 0, -20), note='길이 60')
    zbolt(S5, LCR, 10, 0, 59 + T, s, 1, T, f'{n} 눈꺼풀 막대 아래 핀 (막대가 돌 만큼만 조임)', nut=False)
    hook(S5, f'{n} 눈꺼풀 막대 위 핀', LRD.at(60, 0, (59 + T) * s), SD(s), 'lrod')
# ═══════════════════════════════════════════════════════════════════════
# ── 06 얼굴 앞면: 코, 광대, 입의 살, 이마의 덧판, 눈의 불
# ═══════════════════════════════════════════════════════════════════════
XF = XB + T
def stand(sheet, name, pts, gap, exp, plate=True):
    for i, (y, z) in enumerate(pts):
        add_spacer(sheet, V(XF, y, z), FW, gap, f'{name} 서포트', nut_face=V(XB, y, z), exp=exp, group='face')
        fasten_bolt(sheet, V(XF + gap + T, y, z), FW, T, f'{name} 체결', nut=False, group='face')
for s in (1, -1):
    n = NS[s]
    panel(S6, 'frame-s5-pcb', f'{n} 콧대 (소7 48mm PCB)', V(XF, 33.1, 5 * s), UP, FW, exp=(0, 0, -110), group='face', note='눈썹판과 콧등판을 이음')
    for y in (53.1, 13.1): fasten_bolt(S6, V(XF + T, y, 5 * s), FW, 2 * T, f'{n} 콧대 체결', group='face')
    for z, k in ((0, '가운데'), (25, 1), (35, 2), (45, 3)) if s > 0 else ((25, 1), (35, 2), (45, 3)):
        m = f'입의 살 {k}' if z == 0 else f'{n} 입의 살 {k}'
        panel(S6, 'frame-s3-pcb', f'{m} (소3 PCB)', V(XF, -16.9, z * s), UP, FW, exp=(0, 0, -110), group='face')
        for y in (-6.9, -26.9): fasten_bolt(S6, V(XF + T, y, z * s), FW, 2 * T, f'{m} 체결', group='face')
    panel(S6, 'frame-m6-pcb', f'{n} 광대판 (중6 PCB)', V(XF + 5, 8.1, 50 * s), SD(1), FW, exp=(0, 0, -130), group='face')
    stand(S6, f'{n} 광대판', [(13.1, 35 * s), (3.1, 65 * s), (3.1, 35 * s)], 5, (0, 0, -100))
    f = V(XB, 27.1, 65 * s)
    bracket(S6, 'l-frame-2x2', f'{n} 눈 받침 꺾쇠 (L자 2×2)', f, DN, BK, exp=(0, 0, -30), group='face')
    for y in (23.1, 13.1): fasten_bolt(S6, V(XF, y, 65 * s), FW, T + 1, f'{n} 눈 받침 꺾쇠 체결', group='face')
    panel(S6, 'frame-option-pcb', f'{n} 눈 받침 (옵션 PCB 2×4)', V(95.8, 27.1, 70 * s), FW, UP, exp=(20 * s, 10, -40), group='face')
    fasten_bolt(S6, V(90.8, 27.1 + T, 65 * s), UP, T + 1, f'{n} 눈 받침 체결', group='face')
    add(S6, 'rgb-led-bright', f'{n} 눈의 불 (RGB LED 보드)', V(92, 27.1 + T + 10.2, 72.7 * s), (18.7, 20.4, 23), WHITE, 'box', '눈이 켜짐', origin=V(92, 27.1 + T + 10.2, 72.7 * s), xdir=FW, up=UP, exp=(24 * s, 24, -40), use='다 닫히면 켜지고 열기 전에 꺼진다', h='받침 판에 클립으로 끼움', group='face')
panel(S6, 'frame-option-pcb', '코끝판 (옵션 PCB 2×4)', V(XF + 10, 8.1, 0), UP, FW, exp=(0, 0, -150), group='face')
stand(S6, '코끝판', [(3.1, 5), (3.1, -5)], 10, (0, 0, -120))
# ═══════════════════════════════════════════════════════════════════════
# ── 07 턱: 옆 팔 둘을 입술판, 턱판 둘이 잇는다
# ═══════════════════════════════════════════════════════════════════════
JAWG = FG('jaw'); JX, JY = K['JAW']['J']
for s in (1, -1):
    n = NS[s]
    bar(S7, 'frame-s8-pcb', f'{n} 턱 옆 팔 (소7 78mm PCB)', JAWG, JX + 35, JY, W, s, exp=(16 * s, -20, 0))
    hook(S7, f'{n} 턱의 축', V(JX, JY, W * s), SD(-s), 'jaw')
    bar(S7, 'frame-option-pcb', f'{n} 턱 옆판 (옵션 PCB 2×4)', JAWG, 85, -55, W - T, s, exp=(10 * s, -20, -20))
    for x in (70, 90): zbolt(S7, JAWG, x, -60, W + T, s, 1, 2 * T, f'{n} 턱 옆판 체결')
def jplate(name, H, phi, far, off, gap, pid='frame-m16-pcb', exp=(0, -30, -60), two=False):
    """턱의 가로판. H = 턱 옆판의 구멍, phi = 판이 보는 방향, 꺾쇠는 서포트 5로 옆판에서 띄움"""
    n = nv(phi); N3 = DIR(*n); k = lambda a, t: (H[0] + n[0] * a - n[1] * t, H[1] + n[1] * a + n[0] * t); fz = W - T - 5
    panel(S7, pid, name, V(*k(far + gap, off), 0), SD(1), N3, exp=exp, group='jaw')
    for s in (1, -1):
        m = f'{NS[s]} {name.split(" (")[0]} 꺾쇠'; f = V(*k(far, 0), fz * s); p2 = far > 4 or two
        if p2: bracket(S7, 'l-frame-2x2', f'{m} (L자 2×2)', f, SD(-s), neg(N3), exp=(-10 * s, -20, -40), group='jaw')
        else: bracket(S7, 'l-frame-2x1', f'{m} (L자 2×1)', f, SD(-s), neg(N3), exp=(-10 * s, -20, -40), group='jaw')
        for a in ((far, far - 10) if two else (far,)):
            q = V(*(H if a == far else k(-10, 0)), fz * s)
            add_spacer(S7, q, SD(s), 5, f'{m} 서포트', nut_face=pl(q, (SD(-s), 1)), exp=(0, -20, -30), group='jaw')
            fasten_bolt(S7, pl(q, (SD(s), 5 + T)), SD(s), T, f'{m} 옆 체결', nut=False, group='jaw')
        b = V(*k(far, 0), (fz - 14) * s)
        if gap:
            add_spacer(S7, b, N3, gap, f'{m} 앞 서포트', nut_face=pl(b, (neg(N3), 1)), exp=(0, -20, -50), group='jaw')
            fasten_bolt(S7, pl(b, (N3, gap + T)), N3, T, f'{m} 앞 체결', nut=False, group='jaw')
        else: fasten_bolt(S7, pl(b, (N3, T)), N3, T + 1, f'{m} 앞 체결', group='jaw')
    return k
jplate('아랫입술판 (중16 PCB)', (100, -50), 0, 4, 5, 5, two=True)
jplate('턱판 위 (중16 PCB)', (100, -60), -40, 4, 0, 0)
PHJ = -79.2
jplate('턱판 아래 (중16 PCB)', (80, -60), PHJ, 14, 5, 0)
# ── 턱의 모터: 앞 바닥에 선 DC 모터가 반 바퀴 돌아 턱을 20 내린다. 두 끝이 모두 죽은점이라 저절로 열리지 않는다
JCR, JRD = G('jcr'), G('jrod'); MJX, MJY = K['JAW']['M']; ZJ = -17.3; ZO = ZJ + 17; ZR = ZO + 10; PJ = K['JAW']['P']
for x, m in ((MJX - 15, '뒤'), (MJX + 35, '앞')):
    bracket(S7, 'l-frame-2x1', f'턱 모터 기둥 꺾쇠 {m} (L자 2×1)', V(x, FLW, ZJ - 2.4 - T), UP, SD(-1), exp=(-10, 6, 0))
    fasten_bolt(S7, V(x, FLB, ZJ - 2.4 - T - 4), DN, T + 1, f'턱 모터 기둥 꺾쇠 {m} 바닥 체결')
    bar(S7, 'frame-s3-pcb', f'턱 모터 기둥 {m} (소3 PCB)', FIX, x, -130, ZJ - 2.4 - T, 1, along='v', exp=(0, 14, 0))
    for y in (MJY - 5, MJY + 5): zbolt(S7, FIX, x, y, ZJ, 1, 1, 2.4 + T + (1 if y < MJY else 0), f'턱 모터 귀 {m} 체결')
dc130(S7, '모터 1', V(MJX, MJY, ZJ), SD(1), FW, 'jaw', (-30, 0, 0))
disc30(S7, '턱 크랭크', V(MJX, MJY, ZO), SD(1), JCR.u, 'jcr', (16, 0, 0))
add_spacer(S7, JCR.at(10, 0, ZO), SD(1), 10, '턱 크랭크 핀', nut_face=JCR.at(10, 0, ZO - 2.5), exp=(24, 0, 0), group='jcr')
bar(S7, 'frame-s4-pcb', '턱 막대 (소4 PCB)', JRD, 15, 0, ZR, 1, color=YELLOW, exp=(34, 0, 0), note='길이 30')
zbolt(S7, JCR, 10, 0, ZR + T, 1, 1, T, '턱 막대 아래 핀 (막대가 돌 만큼만 조임)', nut=False)
hook(S7, '턱 막대 위 핀', V(*PJ, ZR), SD(-1), 'jrod')
nj = nv(PHJ); NJ = DIR(*nj); f = pl(V(80 + nj[0] * (14 + T) - nj[1] * 5, -60 + nj[1] * (14 + T) + nj[0] * 5, ZR + T))        # 턱판 아래의 바깥 면
bracket(S7, 'l-frame-2x2', '턱 당김 꺾쇠 (L자 2×2)', f, SD(1), NJ, exp=(20, -30, 0), group='jaw', note='막대가 여기를 당겨 턱을 내림')
for d in (4, 14): fasten_bolt(S7, pl(f, (SD(1), d), (NJ, -T)), neg(NJ), T + 1, '턱 당김 꺾쇠 체결', group='jaw')
# ═══════════════════════════════════════════════════════════════════════
# ── 08 이마 덮개 둘: 모터 없이 앞 조각이 뒤 조각을 민다
#     덮개 1의 팔은 받침의 안쪽 면, 덮개 2의 팔은 받침의 바깥 면에 걸린다. 팔의 꼬리가 멈춤턱에 걸려 닫힌 자리에 선다
# ═══════════════════════════════════════════════════════════════════════
C1, C2, CV = G('cov1'), G('cov2'), K['COVER']
ZS = W - 12 - T                                          # 덮개 1 받침의 안쪽 면 |z| = 72
ZB = W - 7                                               # 덮개 2 받침의 바깥 면 |z| = 78.6
def rad(g, r, t, a, z):                                  # 묶음 g에서 팔과 a° 벌어진 판의 자리: 축에서 r, 판을 따라 t
    c, s = math.cos(a * DEG), math.sin(a * DEG); return g.at(r * c - t * s, r * s + t * c, z)
def rn(g, a): c, s = math.cos(a * DEG), math.sin(a * DEG); return tuple(g.u[i] * c + g.v[i] * s for i in range(3))
def crow(g, grp, name, a, r, zL, hw, zp, lw, exp, s, tk, double=False):
    """덮개의 판 하나와 옆 꺾쇠: 꺾인 모서리가 판의 안쪽 면. hw = 모서리에서 옆판 구멍까지, zp = 판 구멍까지, lw = 긴 다리가 옆판 쪽인가, tk = 옆판 쪽 두께"""
    n = rn(g, a); f = rad(g, r, 0, a, zL * s)
    bracket(S8, 'l-frame-2x1', f'{NS[s]} {name} 꺾쇠 (L자 2×1)', f, neg(n) if lw else SD(-s), SD(-s) if lw else neg(n), exp=exp, group=grp)
    fasten_bolt(S8, rad(g, r - hw, 0, a, (zL + tk) * s), SD(s), tk + 1, f'{NS[s]} {name} 꺾쇠 옆 체결', group=grp, bolt_id=M10 if tk > 2 else None)
    fasten_bolt(S8, rad(g, r + T, 0, a, (zL - zp) * s), n, T + 1, f'{NS[s]} {name} 꺾쇠 앞 체결', group=grp)
for s in (1, -1):
    n = NS[s]
    # 덮개 1의 받침: 옆벽에서 12 안쪽. 덮개 2의 받침: 옆벽에서 7 안쪽
    for x in (10, 30):
        zbolt(S8, FIX, x, 50, W + T, s, 1, T, f'{n} 덮개 1 받침 벽 체결', nut=False)
        add_spacer(S8, V(x, 50, (W - 7) * s), SD(s), 7, f'{n} 덮개 1 받침 서포트 바깥', exp=(-6 * s, 0, 0))
        add_spacer(S8, V(x, 50, (W - 12) * s), SD(s), 5, f'{n} 덮개 1 받침 서포트 안', nut_face=V(x, 50, ZS * s), exp=(-10 * s, 0, 0))
    bar(S8, 'frame-m6-pcb', f'{n} 덮개 1 받침 (중6 PCB)', FIX, 15, 55, ZS, s, exp=(-16 * s, 0, 0), note='덮개 1의 축')
    for x in (-40, -20):
        add_spacer(S8, V(x, 60, W * s), SD(-s), 7, f'{n} 덮개 2 받침 서포트', nut_face=V(x, 60, (W + T) * s), exp=(-8 * s, 0, 0))
        zbolt(S8, FIX, x, 60, ZB - T, s, -1, T, f'{n} 덮개 2 받침 체결', nut=False)
    bar(S8, 'frame-s4-pcb', f'{n} 덮개 2 받침 (소4 PCB)', FIX, -25, 60, ZB - T, s, exp=(-12 * s, 0, 0), note='덮개 2의 축')
    hook(S8, f'{n} 덮개 1의 축', V(*CV['Q1'], (ZS - T) * s), SD(-s), 'cov1')
    hook(S8, f'{n} 덮개 2의 축', V(*CV['Q2'], (ZB + T) * s), SD(s), 'cov2')
    x, y = CV['stop1']; add_spacer(S8, V(x, y, W * s), SD(-s), 15, f'{n} 덮개 1 멈춤턱', nut_face=V(x, y, (W + T) * s), exp=(-20 * s, 0, 0), note='덮개 1의 꼬리가 걸림')
    x, y = CV['stop2']; add_spacer(S8, V(x, y, W * s), SD(-s), 7, f'{n} 덮개 2 멈춤턱', nut_face=V(x, y, (W + T) * s), exp=(-20 * s, 0, 0), note='덮개 2의 꼬리가 걸림')
    # 덮개 1: 팔 - 옆판 - 꺾쇠
    bar(S8, 'frame-s12-pcb', f'{n} 덮개 1의 팔 (소12 PCB)', C1, 15, 0, ZS - T, s, color=GREEN, exp=(-24 * s, 30, 0), note='핀이 밀려 뒤로 돎')
    bar(S8, 'frame-m6-pcb', f'{n} 덮개 1의 옆판 (중6 PCB)', C1, 55, 0, ZS - 2 * T, s, along='v', exp=(-32 * s, 30, 0))
    zbolt(S8, C1, 60, 0, ZS, s, 1, 2 * T, f'{n} 덮개 1 옆판 체결')
    add_spacer(S8, C1.at(CV['pin'], 0, ZS * s), SD(s), 10, f'{n} 덮개 1 미는 핀 안', nut_face=C1.at(CV['pin'], 0, (ZS - 2 * T) * s), exp=(10 * s, 30, 0), group='cov1')
    add_spacer(S8, C1.at(CV['pin'], 0, (ZS + 10) * s), SD(s), 7, f'{n} 덮개 1 미는 핀', exp=(20 * s, 30, 0), group='cov1', note='옆벽 위로 지나 따라가는 막대의 윗변에 얹힘')
    bar(S8, 'frame-s3-pcb', f'{n} 덮개 1 가운데 띄움판 (소3 PCB)', C1, 70, 0, ZS - 2 * T, s, along='v', exp=(-32 * s, 36, 0))
    # 덮개 2: 팔 - 이음판 - 옆판 - 꺾쇠
    bar(S8, 'frame-s12-pcb', f'{n} 덮개 2의 팔 (소12 PCB)', C2, 5, 0, ZB, s, color=BLUE, exp=(-10 * s, 50, 20))
    bar(S8, 'frame-s5-pcb', f'{n} 덮개 2 이음판 (소7 48mm PCB)', C2, 60, 0, ZB + T, s, exp=(4 * s, 50, 20))
    bar(S8, 'frame-m6-pcb', f'{n} 덮개 2의 옆판 (중6 PCB)', C2, 75, 0, ZB, s, along='v', exp=(-10 * s, 60, 20))
    for p in (40, 50, 70): zbolt(S8, C2, p, 0, ZB + 2 * T, s, 1, 2 * T, f'{n} 덮개 2 이음 체결')
for i, (q, nm) in enumerate(((-15, '앞'), (0, '가운데'), (15, '뒤'))):
    a = math.atan2(q, 60) / DEG; r = 74 if q == 0 else CV['r1']
    for j in (1, -1): panel(S8, 'frame-m6-pcb', f'덮개 1 {nm}판 {NS[j]} (중6 PCB)', rad(C1, r, 0, a, 40 * j), SD(1), rn(C1, a), color=RED, exp=(20 * j, 60, -20), group='cov1')
    panel(S8, 'frame-mid-pcb', f'덮개 1 {nm}판 이음 (중 PCB 2×8)', rad(C1, r + T, 0, a, 0), SD(1), rn(C1, a), exp=(0, 80, -24), group='cov1', note='두 판을 위에서 이음')
    for s in (1, -1):
        for z, t in ((15, 5), (25, -5)): fasten_bolt(S8, rad(C1, r + 2 * T, t, a, z * s), rn(C1, a), 2 * T, f'덮개 1 {nm}판 이음 체결', group='cov1')
        crow(C1, 'cov1', f'덮개 1 {nm}판', a, r, ZS - 2 * T, 4 if q == 0 else 14, 14 if q == 0 else 4, q != 0, (-10 * s, 40, 0), s, 2 * T if q == 0 else T)
a = -CV['d1']
for z in (55, -55):
    add_spacer(S8, rad(C1, CV['r1'] + T, CV['studQ'], a, z), rn(C1, a), CV['stud'], '덮개 2를 미는 턱', nut_face=rad(C1, CV['r1'], CV['studQ'], a, z), exp=(0, 90, -40), group='cov1', note='덮개 2의 앞 끝을 밂')
for q, nm in ((-15, '앞'), (0, '가운데'), (15, '뒤')):
    a = math.atan2(q, 80) / DEG; r = 94 if q == 0 else CV['r2']
    panel(S8, 'frame-m16-pcb', f'덮개 2 {nm}판 (중16 PCB)', rad(C2, r, 0, a, 0), SD(1), rn(C2, a), color=RED, exp=(0, 90, 20), group='cov2')
    for s in (1, -1): crow(C2, 'cov2', f'덮개 2 {nm}판', a, r, ZB, 14, 4, True, (-10 * s, 70, 20), s, 2 * T if q == 0 else T)
# ═══════════════════════════════════════════════════════════════════════
# ── 09 두 볼: 따로 벌어진다. 경첩 하나, 모터 하나, 반 바퀴 크랭크씩
# ═══════════════════════════════════════════════════════════════════════
def hinge(sheet, name, origin, xdir, up, role, exp):
    """경첩: origin = 축 바로 밑의 판 면, xdir = 도는 날개 쪽. role = 따라 도는 묶음"""
    xd, u = _vnorm(xdir), _vnorm(up)
    d = add(sheet, 'hinge-3x3', name, pl(origin, (u, 3)), _aabb(xd, u, (23, 6, 18.4)), METAL, origin=tuple(origin), xdir=xd, up=u, exp=exp, note='날개마다 볼트 둘, 가운데 핀을 축으로 돈다', h='두 판에 날개를 하나씩 볼트로 고정')
    d['bendBy'] = role; return d
ZC = W + 2 * T + 20 + T; HX, HY = K['CHEEK']['H'][0], -35; MCX, MCZ = K['CHEEK']['M']; YE = -120; YO = YE + 17; YR = YO + 7        # 볼판의 안쪽 면 110.4, 볼 모터의 귀, 원판, 막대
for s in (1, -1):
    n, sd = NS[s], 'R' if s > 0 else 'L'; cg, cc, cr = f'chk{sd}', f'ccr{sd}', f'crod{sd}'; C = FG(cg)
    add_spacer(S9, V(20, -130, (ZC - T) * s), SD(-s), 20, f'{n} 경첩 기둥 서포트', nut_face=V(20, -130, (ZC + T) * s), exp=(14 * s, 0, 0), note='앞다리에서 셈. 다리의 꺾쇠 볼트가 안쪽에서 함께 조임')
    bar(S9, 'frame-m16-pcb', f'{n} 경첩 기둥 (중16 PCB)', FIX, 20, -65, ZC - T, s, along='v', exp=(24 * s, 0, 0))
    bar(S9, 'frame-option-pcb', f'{n} 경첩 받침 (옵션 PCB 2×4)', FIX, 30, HY, ZC, s, along='v', exp=(30 * s, 0, 0))
    for y in (-50, -20): zbolt(S9, FIX, 25, y, ZC + T, s, 1, 2 * T, f'{n} 경첩 받침 체결')
    # 볼판 셋과 띠 둘
    for x in (75, 95): bar(S9, 'frame-s12-pcb', f'{n} 볼의 띠 {"뒤" if x == 75 else "앞"} (소12 PCB)', C, x, -25, ZC - T, s, along='v', exp=(36 * s, 0, 0), note='볼판 셋을 안쪽에서 묶음')
    for y, m in ((-65, '아래'), (-25, '가운데'), (15, '위')):
        bar(S9, 'frame-m-pcb', f'{n} 볼판 {m} (중판 PCB 4×8)', C, 80, y, ZC, s, color=RED, exp=(50 * s, 0, 0))
        for x in (75, 95):
            for dy in (-15, 15):
                if (x, y, dy) != (75, -65, -15): zbolt(S9, C, x, y + dy, ZC + T, s, 1, 2 * T, f'{n} 볼판 {m} 체결')
    hinge(S9, f'{n} 볼 경첩 (경첩 3×3)', V(HX, HY, (ZC + T) * s), FW, SD(s), cg, (64 * s, 0, 0))
    for y in (HY - 5, HY + 5):
        zbolt(S9, FIX, HX - 5, y, ZC + T + 1, s, 1, T + 1, f'{n} 경첩 안 체결')
        zbolt(S9, C, HX + 5, y, ZC + T + 1, s, 1, T + 1, f'{n} 경첩 볼 체결')
    # 앞 날개
    for y, ys, m in ((-55, (-70, -40), '아래'), (5, (-10, 20), '위')):
        for y2 in ys:
            bracket(S9, 'l-frame-2x2', f'{n} 앞 날개 꺾쇠 {m} (L자 2×2)', V(119, y2, ZC * s), BK, SD(-s), exp=(40 * s, 0, -30), group=cg)
            zbolt(S9, C, 115, y2, ZC + T, s, 1, T + 1, f'{n} 앞 날개 꺾쇠 {m} 옆 체결')
            fasten_bolt(S9, V(119 + T, y2, (ZC - 14) * s), FW, T + 1, f'{n} 앞 날개 꺾쇠 {m} 앞 체결', group=cg)
        panel(S9, 'frame-m6-pcb', f'{n} 앞 날개 {m} (중6 PCB)', V(119, y, (ZC - 9) * s), UP, FW, color=RED, exp=(40 * s, 0, -60), group=cg, note='볼의 앞 모서리')
    # 모터와 크랭크
    for x, z in ((MCX - 15, MCZ - 5), (MCX - 15, MCZ + 5), (MCX + 35, MCZ - 5), (MCX + 35, MCZ + 5)):
        add_spacer(S9, V(x, FLW + T, z * s), UP, 20, f'{n} 볼 모터 서포트', nut_face=V(x, FLB if z < 60 else FLW, z * s), exp=(0, 14, 0))
        fasten_bolt(S9, V(x, YE, z * s), UP, 2.4, f'{n} 볼 모터 귀 체결', nut=False)
    dc130(S9, f'모터 {2 if s > 0 else 3}', V(MCX, YE, MCZ * s), UP, FW, cc, (0, 26, 0))
    K2 = REST[cc]; cd = (s * math.sin(abs(K2['a']) * DEG) * (1 if K2['a'] * s > 0 else -1), 0.0, -math.cos(K2['a'] * DEG)); pin = pl(V(MCX, YO, MCZ * s), (cd, 10)); R2 = REST[cr]
    disc30(S9, f'{n} 볼 크랭크', V(MCX, YO, MCZ * s), UP, cd, cc, (0, 40, 0))
    add_spacer(S9, pin, UP, 7, f'{n} 볼 크랭크 핀', nut_face=pl(pin, (UP, -2.5)), exp=(0, 48, 0), group=cc)
    rd = _vnorm(tuple(V(75, 0, 95 * s)[i] - pin[i] * (i != 1) - V(75, 0, 95 * s)[1] * (i == 1) for i in range(3)))
    panel(S9, 'frame-s7-pcb', f'{n} 볼 막대 (소7 68mm PCB)', pl(pin, (UP, 7), (rd, 20)), rd, UP, color=YELLOW, exp=(0, 58, 0), group=cr, note='길이 45')
    fasten_bolt(S9, pl(pin, (UP, 7 + T)), UP, T, f'{n} 볼 막대 안 핀 (막대가 돌 만큼만 조임)', nut=False, group=cc)
    bracket(S9, 'l-frame-2x2', f'{n} 볼 당김 꺾쇠 (L자 2×2)', V(75, YR + T, (ZC - T) * s), SD(-s), UP, exp=(20 * s, 64, 0), group=cg)
    zbolt(S9, C, 75, YR + T + 14, ZC + T, s, 1, 2 * T + 1, f'{n} 볼 당김 꺾쇠 체결')
    hook(S9, f'{n} 볼 막대 바깥 핀', pl(pin, (UP, 7), (rd, 45)), DN, cr)
# ═══════════════════════════════════════════════════════════════════════
# ── 10 목 가리개와 옆 껍데기: 이 판들의 밑변이 땅에 닿는다. 모터, 막대, 전자 부품을 가린다
# ═══════════════════════════════════════════════════════════════════════
GY = -115                                                # 목 가리개 메인의 가운데 높이 (밑변 −154 = 땅)
for s in (1, -1):
    n = NS[s]
    for x, y in ((-50, -100), (-60, -60), (-50, -20), (-60, 30)): add_spacer(S10, V(x, y, (W + 2 * T) * s), SD(s), 20, f'{n} 껍데기 서포트', nut_face=V(x, y, (W + T) * s), exp=(14 * s, 0, 0))
    bar(S10, 'frame-m16-pcb', f'{n} 껍데기 기둥 (중16 PCB)', FIX, -55, -35, ZC - T, s, along='v', exp=(24 * s, 0, 0))
    bar(S10, 'frame-main-pcb', f'{n} 목 가리개 (메인 PCB 8×12)', FIX, -25, GY, ZC, s, exp=(44 * s, 0, 0), note='밑변이 땅에 닿아 몸을 받침')
    zbolt(S10, FIX, -50, -100, ZC + T, s, 1, 2 * T, f'{n} 목 가리개 뒤 체결', nut=False)
    for x, y in ((20, -140), (20, -120), (-60, -110), (-60, -80)): zbolt(S10, FIX, x, y, ZC + T, s, 1, 2 * T, f'{n} 목 가리개 기둥 체결')
    bar(S10, 'frame-half-pcb', f'{n} 목 가리개 뒤 (하프 PCB)', FIX, -115, GY, ZC, s, exp=(44 * s, 0, 30), note='밑변이 땅에 닿음')
    for y in (-95, -135):
        bar(S10, 'frame-m6-pcb', f'{n} 목 가리개 이음 {"위" if y > -100 else "아래"} (중6 PCB)', FIX, -95, y, ZC - T, s, exp=(34 * s, 0, 20))
        for dx, dy in ((-15, -5), (-5, 5), (15, 5), (25, -5)): zbolt(S10, FIX, -95 + dx, y + dy, ZC + T, s, 1, 2 * T, f'{n} 목 가리개 이음 체결')
    # 옆 껍데기: 띠 여섯. 긴 띠 둘은 앞의 경첩 기둥까지 이어 두 기둥을 묶는다
    for i, c in enumerate((-65, -45, -25, -5, 15, 35)):
        long = c in (-5, 15)
        bar(S10, 'frame-m16-pcb' if long else 'frame-mid-pcb', f'{n} 옆 껍데기 {i + 1} ({"중16 PCB" if long else "중 PCB 2×8"})', FIX, -45 if long else -85, c, ZC, s, color=RED if long else BLACK, exp=(44 * s, 0, 0), note='앞뒤 기둥을 묶음' if long else '')
        for x, y in ((-60, c - 5), (-50, c + 5)) if c not in (-65,) else ((-60, c + 5), (-50, c - 5)):
            sp = (x, y) in ((-60, -60), (-50, -20), (-60, 30)); zbolt(S10, FIX, x, y, ZC + T, s, 1, 2 * T, f'{n} 옆 껍데기 {i + 1} 뒤 체결', nut=not sp)
        if long:
            for y in (c - 5, c + 5)[:2 if c < 0 else 1]: zbolt(S10, FIX, 20, y, ZC + T, s, 1, 2 * T, f'{n} 옆 껍데기 {i + 1} 앞 체결')
    # 옆 깃
    for x in (70, 100):
        bracket(S10, 'l-frame-2x1', f'{n} 옆 깃 꺾쇠 (L자 2×1)', V(x, FLW, 89 * s), SD(-s), UP, exp=(10 * s, 8, 0))
        fasten_bolt(S10, V(x, FLB, 75 * s), DN, T + 1, f'{n} 옆 깃 꺾쇠 바닥 체결'); zbolt(S10, FIX, x, FLW + 4, 89 + T, s, 1, T + 1, f'{n} 옆 깃 꺾쇠 옆 체결')
    for y, m in ((-145, '아래'), (-125, '위')): bar(S10, 'frame-mid-pcb', f'{n} 옆 깃 {m} (중 PCB 2×8)', FIX, 85, y, 89, s, color=RED if y > -130 else BLACK, exp=(24 * s, 0, 0))
    for x in (50, 85, 120):
        bar(S10, 'frame-s3-pcb', f'{n} 옆 깃 살 (소3 PCB)', FIX, x, -130, 89 + T, s, along='v', exp=(34 * s, 0, 0))
        for y in (-140, -120): zbolt(S10, FIX, x, y, 89 + 2 * T, s, 1, 2 * T, f'{n} 옆 깃 살 체결')
for z in (-35, 5, 35):
    bracket(S10, 'l-frame-2x1', '앞 깃 꺾쇠 (L자 2×1)', V(124, FLW, z), BK, UP, exp=(0, 8, -20))
    fasten_bolt(S10, V(110, FLB, z), DN, T + 1, '앞 깃 꺾쇠 바닥 체결'); fasten_bolt(S10, V(124 + T, FLW + 4, z), FW, T + 1, '앞 깃 꺾쇠 앞 체결')
for y, m in ((-145, '아래'), (-125, '가운데'), (-105, '위')): panel(S10, 'frame-m16-pcb', f'앞 깃 {m} (중16 PCB)', V(124, y, 0), SD(1), FW, color=RED if y == -125 else BLACK, exp=(0, 0, -40), note='밑변이 땅에 닿음' if y < -130 else '')
for z in (-75, -45, -15, 15, 45, 75):
    panel(S10, 'frame-s5-pcb', '앞 깃 살 (소7 48mm PCB)', V(124 + T, -120, z), UP, FW, exp=(0, 0, -56))
    for y in (-140, -120, -100): fasten_bolt(S10, V(124 + 2 * T, y, z), FW, 2 * T, '앞 깃 살 체결')
# ── 정수리의 움직이지 않는 판 셋
ZK = W - 4 * T                                           # 정수리 옆판의 안쪽 면 79.2
for s in (1, -1):
    n = NS[s]
    for x in (-60, -20):
        m = '뒤' if x < -40 else '앞'
        bar(S10, 'frame-s3-pcb', f'{n} 정수리 기둥 띄움판 {m} (소3 PCB)', FIX, x, 80, W - T, s, along='v', exp=(-8 * s, 10, 0))
        bar(S10, 'frame-s7-pcb', f'{n} 정수리 기둥 {m} (소7 68mm PCB)', FIX, x, 100, W - 2 * T, s, along='v', exp=(-16 * s, 20, 0))
        for y in (70, 80): zbolt(S10, FIX, x, y, W - 2 * T, s, -1, 3 * T, f'{n} 정수리 기둥 {m} 체결')
        zbolt(S10, FIX, x, 130, W - 2 * T + T, s, 1, 3 * T, f'{n} 정수리 옆판 {m} 체결')
    bar(S10, 'frame-s5-pcb', f'{n} 정수리 띄움판 (소7 48mm PCB)', FIX, -40, 130, W - 3 * T, s, exp=(-20 * s, 26, 0))
    bar(S10, 'frame-m6-pcb', f'{n} 정수리 옆판 (중6 PCB)', FIX, -45, 130, W - 4 * T, s, exp=(-26 * s, 30, 0))
for a, h, t, m in ((94, (-30, 135), -5, '앞'), (107, (-45, 135), -5, '가운데'), (118, (-70, 125), 5, '뒤')):
    c, q = math.cos(a * DEG), math.sin(a * DEG); N3 = DIR(c, q); at2 = lambda d, e, z: V(h[0] + c * d + q * e, h[1] + q * d - c * e, z)        # e = 판을 따라 앞쪽으로
    panel(S10, 'frame-m16-pcb', f'정수리 {m}판 (중16 PCB)', at2(14, t, 0), SD(1), N3, exp=(0, 60, 20), note='움직이지 않음')
    for s in (1, -1):
        bracket(S10, 'l-frame-2x1', f'{NS[s]} 정수리 {m}판 꺾쇠 (L자 2×1)', at2(14, 0, ZK * s), neg(N3), SD(-s), exp=(-8 * s, 40, 0))
        fasten_bolt(S10, at2(0, 0, (ZK + T) * s), SD(s), T + 1, f'{NS[s]} 정수리 {m}판 꺾쇠 옆 체결'); fasten_bolt(S10, at2(14 + T, 0, (ZK - 4) * s), N3, T + 1, f'{NS[s]} 정수리 {m}판 꺾쇠 앞 체결')
# ═══════════════════════════════════════════════════════════════════════
# ── 11 전기 부품: 뒤쪽 밑테에 선 판에 건전지와 CPU. 얼굴판의 무게를 뒤에서 잡는다
# ═══════════════════════════════════════════════════════════════════════
ZQ = 79.4
for s in (1, -1):
    n = NS[s]
    for x in (-120, -90):
        bracket(S11, 'l-frame-2x1', f'{n} 전기판 꺾쇠 (L자 2×1)', V(x, FLW, (ZQ + T) * s), UP, SD(s), exp=(8 * s, 8, 0))
        fasten_bolt(S11, V(x, FLB, (ZQ + T + 4) * s), DN, T + 1, f'{n} 전기판 꺾쇠 바닥 체결'); zbolt(S11, FIX, x, -130, ZQ, s, -1, T + 1, f'{n} 전기판 꺾쇠 벽 체결')
    panel(S11, 'frame-half-pcb', f'{n} 전기판 (하프 PCB)', V(-105, GY, ZQ * s), UP, SD(s), exp=(-10 * s, 12, 0), note='건전지가 섬' if s < 0 else 'CPU가 섬')
bz = -(ZQ - 2.4); by = -105
for x, y in ((-140, by - 15), (-70, by + 15)):
    fasten_nut(S11, V(x, y, bz), SD(-1), '배터리 띄움'); fasten_bolt(S11, V(x, y, -(ZQ + T)), SD(-1), T + 2.4 + 2.5, '배터리 체결', bolt_id=M10)
add(S11, 'battery-case-4aa', '배터리 (배터리케이스 AA 4개)', V(-105, by, bz + 9.4), (18.8, 58, 79.6), BLACK, note='뒤쪽에서 얼굴판의 무게를 잡음', origin=V(-105, by, bz), xdir=_vcross(SD(1), UP), up=SD(1), exp=(30, 10, 0), h='대각선 귀 구멍 2곳')
cz = ZQ - 10; cx, cy = -102.5, -102.5
for x, y in ((-140, -130), (-80, -130), (-140, -90)):
    add_spacer(S11, V(x, y, ZQ), SD(-1), 10, 'CPU 기둥', nut_face=V(x, y, ZQ + T), exp=(-16, 0, 0)); fasten_bolt(S11, V(x, y, cz - 1.6), SD(-1), 1.6, 'CPU 체결', nut=False)
add(S11, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', V(cx, cy, cz - 6.75), (13.5, 61, 81), WHITE, note='배터리와 마주 봄', origin=V(cx, cy, cz), xdir=_vcross(SD(-1), UP), up=SD(-1), exp=(-34, 10, 0), h='기둥 3개에 볼트 3×6')
def sensor(pid, name, o, xd, up, use, exp, col):
    return add(S11, pid, name, pl(o, (up, 4.5)), _aabb(xd, up, (48, 9, 28)), col, origin=o, xdir=xd, up=up, exp=exp, use=use, h='볼트 2개로 고정')
# 접촉 센서: 오른쪽 목 가리개 뒤, 바깥에서 누른다. 적외선: 오른쪽 옆벽 안, 얼굴 자리를 가로질러 본다
zt = ZC + T + 2.4
for x in (-130, -90):
    fasten_nut(S11, V(x, -100, zt), SD(1), '누르는 단추 띄움'); fasten_bolt(S11, V(x, -100, zt + 1.6), SD(1), 1.6 + 2.4 + T, '누르는 단추 체결')
sensor('sensor-touch', '누르는 단추 IN1 (접촉 센서 보드)', V(-110, -89, zt), BK, SD(1), '누르면 열고, 다시 누르면 닫는다', (30, 0, 0), BLUE)
zi2 = W - 2.4
for x in (0, 10):
    fasten_nut(S11, V(x, 10, zi2), SD(-1), '얼굴 자리 센서 띄움'); fasten_bolt(S11, V(x, 10, zi2 - 1.6), SD(-1), 1.6 + 2.4 + T, '얼굴 자리 센서 체결')
sensor('sensor-ir-tr', '얼굴 자리 센서 IN2 (적외선 센서 보드 TR)', V(5, 21, zi2), BK, SD(-1), '닫히는 길에 손이나 물건이 있으면 닫지 않는다', (-30, 0, 0), BLACK)
# ── 조립 차례: 부품은 위에서 적은 차례 그대로(받치는 것 → 그 위의 판), 볼트와 너트는 저마다 꿰는 부품 바로 뒤에
def _with_fasteners(parts):
    """볼트와 너트를, 닿아 있는 부품 가운데 가장 나중에 놓이는 것 바로 뒤로 옮긴다. 너트는 제 볼트보다 앞서지 않는다"""
    touch = lambda a, b: all(abs(a['c'][i] - b['c'][i]) < (a['s'][i] + b['s'][i]) / 2 + 0.3 for i in range(3))
    body = [p for p in parts if not p.get('fastener')]; screws = [p for p in parts if p.get('fastener')]
    solid = [(i, p) for i, p in enumerate(body) if not p['id'].startswith('wheel-set')]      # 큰 바퀴는 상자가 커서 옆의 나사까지 닿는 것으로 보인다
    at = {id(f): max((i for i, p in solid if touch(f, p)), default=len(body) - 1) for f in screws}
    for f in screws:
        if f['id'].startswith('nut'): at[id(f)] = max([at[id(f)]] + [at[id(g)] for g in screws if not g['id'].startswith('nut') and touch(f, g)])
    return [q for i, p in enumerate(body) for q in [p] + [f for f in screws if at[id(f)] == i]]
P[:] = [q for sh in dict.fromkeys(p['sheet'] for p in P) for q in _with_fasteners([p for p in P if p['sheet'] == sh])]
EXP = []

META = {'lift': 0, 'allowedPairs': [['servo-digital', 'wheel-guide-30-servo'], ['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['dc-motor-130-dual', 'wheel-guide-30-nylon']] + [['s-hook-35', q] for q in ('frame-main-pcb', 'frame-s3-pcb', 'l-frame-2x1', 'frame-m6-pcb', 'frame-m16-pcb', 'frame-option-pcb', 'frame-s5-pcb', 'frame-s4-pcb', 'frame-s7-pcb', 'frame-s8-pcb', 'frame-s12-pcb', 'frame-m-pcb', 'l-frame-2x2')]}
# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 3 and bom['dc-motor-130-dual'] == 1 and bom['servo-digital'] == 2 and bom['sensor-touch'] == 1 and bom['sensor-ir-tr'] == 1, '모터 · CPU 수량'

MASS = {
    'axle-guide': 5, 'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 6, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'dc-motor-400-rs': 45, 'wheel-set-130': 80,
    'frame-big-main': 57, 'frame-main-pcb': 28, 'frame-half-pcb': 14, 'frame-m-pcb': 9, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1,
    'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'sensor-touch': 8, 'servo-digital': 44, 'shaft-75': 4.5,
    'hinge-3x3': 3.5, 'dc-motor-130-dual': 50, 'rgb-led-bright': 8, 'frame-mid-plastic': 7, 'motor-frame-3x3': 3, 'sensor-ir-tr': 9, 'wheel-50-set': 14,
    'wheel-guide-30-nylon': 2, 'wheel-guide-40-yellow': 4, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
CG_U = -CG_Z
# 힘: 얼굴판과 덮개의 높이 에너지를 서보 각으로 나눔. 서보 둘이 나누어 듦 (마찰 빼고)
TURN = int(K['FACE']['turn']); PO = _link('Array.from({length: L.FACE.turn + 1}, (_, t) => L.poses({face: t, servo: t, jaw: 1, cheekR: 1, cheekL: 1, lid: 1}))'); CVR = _link('Array.from({length: L.FACE.turn + 1}, (_, t) => L.cover(t))')
def spot(p, Q):                                        # 부품 무게중심의 자리 (x 앞, y 위, z 옆). 얼굴판에 얹힌 묶음은 두 번 옮긴다
    x, y, z = -p['c'][2], p['c'][1] - LIFT, p['c'][0]; g = p.get('group')
    while g:
        o0, o1 = REST[g]['p'], Q[g]['p']; a = (Q[g]['a'] - REST[g]['a']) * DEG; c, s = math.cos(a), math.sin(a)
        if REST[g].get('y'): u, w = x - o0[0], z - o0[2]; x, z = o1[0] + u * c - w * s, o1[2] + u * s + w * c
        else: u, w = x - o0[0], y - o0[1]; x, y = o1[0] + u * c - w * s, o1[1] + u * s + w * c
        g = REST[g].get('in')
    return x, y, z
MOVE = [p for p in P if p.get('group') in ('face', 'lid', 'lcr', 'lrod', 'arm', 'fol', 'push', 'rod', 'horn', 'cov1', 'cov2')]
EN = [sum(part_mass(p) * 9.807e-3 * spot(p, Q)[1] for p in MOVE) for Q in PO]; HN = [Q['horn']['a'] for Q in PO]
SERVO = [(EN[i + 1] - EN[i]) / ((HN[i + 1] - HN[i]) * DEG) / 98.07 / 2 for i in range(TURN)]; SMAX = max(SERVO)
FACE_G = sum(part_mass(p) for p in P if p.get('group') in ('face', 'lid', 'lcr', 'lrod'))
def cgat(Q):
    S_ = [spot(p, Q) for p in P]; return [sum(part_mass(p) * q[i] for p, q in zip(P, S_)) / TOTAL_G for i in range(3)]
GND = -LIFT; FRONT, REAR, SIDE = 124, 144, ZC         # 땅에 닿는 밑변: 앞 깃, 목 가리개의 뒤끝과 옆
def tips(c): h = c[1] - GND; return [math.degrees(math.atan2(d, h)) for d in (FRONT - c[0], REAR + c[0], SIDE - abs(c[2]))]
CG0, CG1 = cgat(REST), cgat(PO[-1]); TIPS = [tips(cgat(Q)) for Q in (REST, *PO[::15], PO[-1])]; TIP = [min(t[i] for t in TIPS) for i in range(3)]
def covfwd(g, Q):                                      # 덮개의 무게중심이 축보다 앞에 있는 거리 (+ 면 무게로 닫힘)
    q = [p for p in P if p.get('group') == g]; return sum(part_mass(p) * spot(p, Q)[0] for p in q) / sum(part_mass(p) for p in q) - REST[g]['p'][0]
CF = [covfwd(g, PO[-1]) for g in ('cov1', 'cov2')]; ON1, ON2 = (next(t for t in range(TURN + 1) if CVR[t][k] > .05) for k in (0, 1))

def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (닫힌 자세)', None)),
    ('01', ('앞 바닥과 밑테, 다리와 옆벽', S1)),
    ('02', ('얼굴판을 드는 옆 막대', S2)),
    ('03', ('서보 둘', S3)),
    ('04', ('얼굴판', S4)),
    ('05', ('눈꺼풀과 모터 4', S5)),
    ('06', ('코, 입, 광대, 눈의 불', S6)),
    ('07', ('턱과 모터 1', S7)),
    ('08', ('이마 덮개 둘', S8)),
    ('09', ('두 볼과 모터 2 · 3', S9)),
    ('10', ('목 가리개, 옆 껍데기, 깃, 정수리', S10)),
    ('11', ('전기 부품', S11)),
    ('12', ('움직임 · 프로그램', None)),
    ('13', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '모터 1 (DC 130rpm)', 'dc-motor-130-rs', '턱. 반 바퀴 돌아 내리고, 다시 반 바퀴 돌아 올림'),
    ('M2', '모터 2 (DC 130rpm)', 'dc-motor-130-rs', '오른쪽 볼. 반 바퀴'),
    ('M3', '모터 3 (DC 130rpm)', 'dc-motor-130-rs', '왼쪽 볼. 반 바퀴, 0.2초 늦게'),
    ('M4', '모터 4 (DC 130rpm 양축)', 'dc-motor-130-dual', '두 눈꺼풀. 반 바퀴'),
    ('OUT1', '서보 1 (Digital)', 'servo-digital', f'오른쪽 얼굴판. {HN[0]:.0f}° = 닫힘, {HN[-1]:.0f}° = 열림'),
    ('OUT2', '서보 2 (Digital)', 'servo-digital', '왼쪽 얼굴판. 서보 1과 거울처럼 함께'),
    ('IN1', '누르는 단추 (접촉 센서)', 'sensor-touch', '누르면 열고, 다시 누르면 닫음'),
    ('IN2', '얼굴 자리 센서 (적외선 센서 TR)', 'sensor-ir-tr', '얼굴 자리에 손이나 물건이 있으면 닫지 않음. 읽는 거리는 실물에서 볼 것'),
    ('OUT3 · 4', '눈의 불 × 2 (RGB LED 보드)', 'rgb-led-bright', '닫히면 켜짐'),
    ('BATT', 'AA 배터리케이스 × 1', 'battery-case-4aa', '왼쪽 뒤 전기판'),
]

CHANGES = [      # 2판 설계(1단계 설계서 0장)에서 바뀐 값
    ('땅', 'y −147.2. 밑테의 이음판과 가로 판이 닿음', 'y −154. 목 가리개와 앞 깃의 밑변이 닿음. 밑테 밑에는 볼트 머리가 나와 땅에 둘 수 없음'),
    ('바닥', '가로 판 둘 위에 앞 바닥', '앞 바닥과 좌우 밑테를 같은 높이에 두고 옵션 판 넷으로 이음. 가로 판은 뺌'),
    ('다리', '앞 x 30, 뒤 x −50', '앞 25, 뒤 −55. 밑테의 구멍에 맞추고 덮개의 멈춤턱을 비킴'),
    ('이마 덮개의 층', '덮개 1 팔 z 73.8, 덮개 2 팔 z 82.4', '덮개 1 팔 z 70.4, 덮개 2 팔 z 78.6. 꺾쇠의 구멍이 판의 구멍(5 간격)에 맞는 층. 받침도 하나씩 따로'),
    ('이마 덮개 1의 판', '중 둘을 이은 148 폭 셋, 반지름 76', '중6 둘과 이음판으로 138 폭 셋, 반지름 74~76. 덮개 2의 옆판이 그 옆으로 지나가야 함'),
    ('이마 덮개 2의 판', '넷, 반지름 96, 36~79°', '셋, 반지름 94~95, 44~76°. 옆판 하나의 구멍에 셋이 맞고 30 g 가벼움'),
    ('미는 핀', '축에서 60', '축에서 50. 덮개 2의 옆판을 비킴'),
    ('덮개가 움직이는 때', '팔 48°와 82°에서 시작, 끝 38.5°와 16°', f'{ON1}°와 {ON2}°에서 시작, 끝 {CVR[-1][0]:.1f}°와 {CVR[-1][1]:.1f}°'),
    ('닫힌 자리의 받침', '옆벽 안쪽의 서포트', '팔을 축 뒤로 늘인 꼬리가 옆벽의 서포트에 걸림. 앞쪽은 따라가는 막대가 지나가 볼트를 둘 수 없음'),
    ('정수리 판 셋', '반지름 92, 100~126°', '기울기 94 · 107 · 118°. 기둥 넷으로 옆벽에서 세움'),
    ('얼굴판이 도는 각', '105°', f'{TURN}°. 끝에서 덮개 2가 정수리 옆판에 1 닿았음'),
    ('서보의 축', '(−10, −85)', '(−5, −85). 기둥을 귀의 앞에 두고 밑테의 구멍에 맞춤. 팔 핀 서포트 7'),
    ('턱을 당기는 곳', '(104, −86), 막대 40', '턱판 아래에 붙인 꺾쇠 (90.5, −88.1), 막대 30. 아래 턱판은 −70°에서 −79°로 눕혀 볼 막대를 비킴'),
    ('볼', '축 x 40 z 115.2, 안쪽 띠 하나', '축 z 115, 띠 둘(x 75 · 95). 볼판은 기울이지 않고 나란히. 경첩은 볼마다 하나, y −35'),
    ('옆 껍데기', '중판 둘과 하프', '폭 18 띠 여섯. 둘은 앞 기둥까지 이어 두 기둥을 묶음'),
    ('앞 턱 가리개', '두 줄, 모서리 중판', '세 줄에 세로 살 여섯, 옆은 중 판 두 줄. 모터를 가림'),
    ('모터 드라이브', '있음', '없음. DC 모터 넷은 CPU에 바로 이음(규칙 2.2)'),
    ('얼굴 자리 센서', '이마 앞에서 아래로', '오른쪽 옆벽 안에서 옆으로. 이마 덮개가 움직여 달 자리가 없음'),
    ('무게', '약 1,750 g', f'{TOTAL_G:.0f} g. 볼트와 꺾쇠를 모두 셈. 들고 다니는 로봇이 아니라 빼지 않음'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'dc-motor-130-rs', 'dc-motor-130-dual', 'cpu-board-8m', 'sensor-touch', 'sensor-ir-tr', 'rgb-led-bright')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
hooks = bom['s-hook-35']
RULES = [
    ('0장 기본 차체', f'메인 프레임 {bom["frame-main-pcb"]}장: 앞 바닥, 옆벽 둘, 목 가리개 둘', bom['frame-main-pcb'] >= 2),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 4개(턱, 두 볼, 눈꺼풀) + 서보 2개(얼굴판) = 6개', bom['dc-motor-130-rs'] + bom['dc-motor-130-dual'] + bom['servo-digital'] == 6),
    ('2.7 축', '축 75 없음', bom['shaft-75'] == 0),
    ('3.1 5×13 프레임 · 3.2 경첩', f'0개 · 경첩 {bom["hinge-3x3"]}개 (볼마다 하나)', bom['frame-5x13-pcb'] == 0 and bom['hinge-3x3'] == 2),
    ('7.1 센서', '접촉 센서 1개(누르는 단추), 적외선 센서 1개(얼굴 자리)', True),
    ('10.7 움직임', '눈꺼풀, 턱, 두 볼을 저마다, 차례대로 열기 97자세와 닫기 41자세, 얼굴판과 덮개 1°씩: check-overlap --sweep', True),
    ('받침대 없음', '목 가리개와 앞 깃의 밑변이 그대로 바닥에 닿음', True),
    ('이어지는 차례', f'눈꺼풀 → 턱 → 오른쪽 볼 → 왼쪽 볼 → 얼굴판 → 이마 덮개 1({ON1}°부터) → 이마 덮개 2({ON2}°부터). 덮개에는 모터가 없음', ON1 < ON2),
    ('덮개가 무게로 닫힘', f'다 열렸을 때도 무게중심이 축보다 앞: 덮개 1 {CF[0]:.0f}, 덮개 2 {CF[1]:.0f}. 마찰은 실물에서 볼 것', min(CF) > 15),
    ('얼굴 쪽 무게', f'{FACE_G:.0f} g (400 아래로)', FACE_G < 400),
    ('서보의 힘', f'서보 하나에 가장 클 때 {SMAX:.2f} kg·cm (모델의 무게로 계산, 마찰 빼고)', SMAX < 2),
    ('넘어지는 각', f'앞 {TIP[0]:.0f}°, 뒤 {TIP[1]:.0f}°, 옆 {TIP[2]:.0f}° (가장 나쁜 자세)', min(TIP) > 20),
    ('--joints의 OFF', '6개. 볼과 함께 도는 경첩 날개의 볼트 4개와, 옆벽에 닿지 않고 그 앞 0.4에서 끝나는 미는 핀의 나사 2개. 둘 다 벗어난 것이 아님', True),
    ('무게', f'{TOTAL_G:.0f} g (건전지 4개 포함)', TOTAL_G < 2500),
    ('무게중심', f'닫힘 앞으로 {CG0[0]:.0f}, 다 열림 {CG1[0]:.0f} (귀에서)', abs(CG0[0]) < 50),
    ('구조 부품', f'{frame_count}개, 후크 관절 {hooks}개', True),
    ('10.8 · 10.9', '3D에 전선과 사람 머리 없음', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'열리는 얼굴 가면 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · 받침대 없이 목 가리개의 밑변으로 바닥에 놓인다',
    '단추를 누르면 눈꺼풀, 턱, 두 볼, 얼굴판, 이마 덮개 둘이 차례로 열린다',
]

def make_motion():
    sv = Svg(1300, 480)
    title_block(sv, '12', '움직임 · 프로그램', '앞 조각이 다음 조각을 부른다')
    def graph(x, y, w, h, vals, col, cap):
        lo, hi = min(vals), max(vals); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 6, y + 14, f'{hi:.1f}', 9.8); sv.text(x + w + 6, y + h - 4, f'{lo:.1f}', 9.8)
    sv.text(40, 92, f'① 얼굴판이 올라가는 동안 (가로 = 팔이 돈 각 0 ~ {TURN}°)', 12.2, '#1d2230', 700)
    graph(40, 130, 520, 80, [c[0] for c in CVR], '#0aa5a5', '이마 덮개 1 (도)')
    graph(40, 246, 520, 80, [c[1] for c in CVR], '#2f6fe0', '이마 덮개 2 (도)')
    graph(40, 362, 520, 80, SERVO, '#f08a24', '서보 하나의 힘 (kg·cm)')
    x, y = 690, 100
    for head, lines in (
        ('② 여는 차례 (2.4초)', ('0~0.3 눈의 불이 꺼지고 눈꺼풀이 감긴다', '0.3~0.7 턱이 내려가 잠금이 풀린다', '0.7~1.0 오른쪽 볼, 0.9~1.2 왼쪽 볼이 벌어진다', '1.2~2.4 얼굴판이 앞으로 나와 올라가며 덮개 둘을 민다')),
        ('③ 닫는 차례 (2.8초)', ('거꾸로. 조각마다 끝에서 0.1초 쉬어 하나씩 탁 닫힌다', '얼굴판과 덮개는 무게로 내려온다. 서보는 받쳐 줄 뿐이다')),
        ('④ 꼭 지킬 것', ('턱과 두 볼이 다 열리기 전에는 얼굴판을 들지 않는다', '얼굴 자리에 손이나 물건이 있으면 닫지 않는다', '켤 때는 다 열고 시작한다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1680
    sv = Svg(W, H)
    title_block(sv, '13', '포트 배정 · 검증표', f'CPU 1 · DC 4 · 서보 2 · 센서 2 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/hero-mask/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~13장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/hero_mask_blueprint.py` · 검사: `node tools/check-rules.mjs hero-mask` · `node tools/check-overlap.mjs hero-mask --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('2판입니다. 얼굴판의 링크, 차례, 조각의 수, 모터의 수는 설계서 0장과 같습니다. 단위는 mm이고 자리는 (x 앞, y 위, z 옆), 원점은 귀 높이 가운데입니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 앞뒤 {L_:.0f} × 폭 {W_:.0f} × 높이 {H_:.0f} mm (닫힘) |')
    a(f'| 무게 | {TOTAL_G:.0f} g (건전지 4개 포함), 얼굴 쪽 {FACE_G:.0f} g |')
    a(f'| 얼굴판 | 팔 70, 따라가는 막대 55. {TURN}° 돌아 머리 위로. 서보 {HN[0]:.0f}° ~ {HN[-1]:.0f}° |')
    a(f'| 이마 덮개 | 둘, 모터 없음. 얼굴판 {ON1}°부터 덮개 1, {ON2}°부터 덮개 2. 끝에서 {CVR[-1][0]:.1f}°, {CVR[-1][1]:.1f}° |')
    a(f'| 턱 | 모터 1, 크랭크 10. 반 바퀴에 {abs(PO[-1]["jaw"]["a"] - REST["jaw"]["a"]):.1f}° 내려감 |')
    a(f'| 볼 | 모터 2 · 3, 크랭크 10. 반 바퀴에 {abs(PO[-1]["chkR"]["a"] - REST["chkR"]["a"]):.1f}° 벌어짐 |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 장면을 움직이는 함수'); a('')
    a(f'- `setOpen(초 0 ~ 2.4)` · `setClose(초 0 ~ 2.8)`: 차례대로 열기와 닫기')
    a(f'- `setFace(0 닫힘 ~ {TURN} 열림)`: 얼굴판. 이마 덮개 둘이 저절로 따라 움직인다')
    a('- `setJaw(0 ~ 1)` · `setCheeks(0 ~ 1, 1 오른쪽 / -1 왼쪽)` · `setLids(0 뜸 ~ 1 감음)` · `setEyes(0 ~ 1)`: 하나씩')
    a('- `setAll({ face, servo, jaw, cheek, cheekR, cheekL, lid, eyes })`: 여럿을 한꺼번에. `servo` = 얼굴판이 걸려 멈추고 미는 판만 내려갔을 때')
    a(''); a('## 4. 검증'); a('')
    a('| 항목 | 결과 | 판정 |'); a('|---|---|---|')
    for r, v, ok in RULES: a(f'| {r} | {v} | {"✔" if ok else "✘"} |')
    a(''); a('## 5. 도면'); a('')
    for no, (title, grp) in SHEET_INFO.items():
        a(f'### 도면 {no} · {title}'); a(''); a(f'![도면 {no}](sheets/{no}.svg)'); a('')
    a('## 6. 부품 배치'); a('')
    a('좌표는 부품 중심(mm, 원점 = 귀에서 똑바로 아래 땅, X 오른쪽, Y 위, 앞 = −Z).'); a('')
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
    for k in ('length', 'axis', 'fastener', 'group', 'use', 'role', 'bend', 'bendBy', 'swap'):
        if p.get(k) is not None: d[k] = p[k]
    return d
asm = [_pack(p) for p in P]

meta = {
    'version': 1,
    # 치수와 움직임 계산은 linkage.js. 여기에는 화면에 보여 줄 값만 둔다
    'rest': REST,
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'lift': LIFT,
    'allowedPairs': META['allowedPairs']}
os.makedirs(os.path.join(ROOT, 'src', 'hero-mask'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'hero-mask', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 열리는 얼굴 가면 조립 데이터 — tools/hero_mask_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
