# 세 손 큐브 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~13장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/cube-solver-v2/1단계_구조설계.md
#   배우는 것 = 집게 세 개가 번갈아 잡고 돌리면 큐브의 여섯 면을 모두 돌릴 수 있다 (난이도 5)
#   치수와 움직임은 src/cube-solver-v2/linkage.js 한 곳에 있고, 이 생성기가 불러다 쓴다. 1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/cube_solver_v2_blueprint.py → cube-solver-v2/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/cube-solver-v2/assembly.js
#        검사: node tools/check-rules.mjs cube-solver-v2 · node tools/check-overlap.mjs cube-solver-v2 --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'cube-solver-v2')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    's-hook-35': '후크 S35 [노랑]',
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '세 손 큐브 로봇'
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

# ── 기준 치수. 자리는 x 왼쪽(앞에서 볼 때), y 위, z 뒤. 원점 = 잡힌 큐브의 가운데. 세계 좌표 = [x, LIFT + y, z]. 조립 자세 = 세 집게가 모두 큐브를 잡은 때
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/cube-solver-v2/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{S: L.SIDE, D: L.DOWN, BASE: L.BASE, LIFT: L.LIFT, CAR: L.CAR, UP: L.LIFTED, L0: L.side(0, true), R0: L.side(0, false), B0: L.down(0), REST: L.poses()}')
BASE, LIFT = K['BASE'], K['LIFT']
T = 1.6
neg = lambda v: tuple(-q for q in v)
def W(x, y, z): return (float(x), LIFT + float(y), float(z))
RT, LT, UP, DN, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
M10 = 'bolt-m3x10'
def pl(o, *vs): return tuple(o[i] + sum(v[i] * k for v, k in vs) for i in range(3))
class Fr:
    """옆 몸의 좌표(−x쪽 기준)를 세계로. s = 1 오른쪽 몸 그대로, −1 세로축으로 180° 돌린 왼쪽 몸"""
    def __init__(f, s): f.s = s; f.n = '오른쪽' if s > 0 else '왼쪽'; f.k = 'R' if s > 0 else 'L'
    def p(f, x, y, z): return W(f.s * x, y, f.s * z)
    def d(f, x, y, z): return (float(f.s * x), float(y), float(f.s * z))
class Jaw:
    """집게의 좌표. u = 큐브 가운데에서 집게 축을 따라 멀어지는 쪽, v = 좁은 쪽, w = 긴 쪽"""
    def __init__(j, name, grp, pt, dr): j.n, j.g, j.p, j.d = name, grp, pt, dr
def dc(sheet, pid, name, ear, out, side, exp, role=None, group=None):
    """DC 130과 서보 (귀와 몸통의 크기가 같음): ear = 축의 줄이 귀 앞면과 만나는 점, out = 축이 나오는 쪽, side = 몸통이 치우친 쪽 (귀는 축에서 그쪽으로 35, 반대쪽으로 15)"""
    sv = pid == 'servo-digital'
    d = add(sheet, pid, f'{name} ({"디지털 서보" if sv else "DC 130rpm"})', pl(ear, (side, 10), (out, -7.5)), _aabb(side, out, (40, 33, 20)), BLACK, 'servo', '축으로 집게를 돌림' if sv else '축이 원판을 돌림', origin=pl(ear, (side, 10), (out, -24)), shaft=pl(ear, (out, 16)), up=out, xdir=side, exp=exp, h='귀 구멍 4곳에 볼트 + 너트', group=group)
    if role: d['role'] = role
    return d
def disc30(sheet, name, o, out, xdir, group, exp, sv=False):
    """휠가이드 Ø30: o = 원판의 평평한 면 가운데, out = 그 면이 보는 쪽 (허브는 반대쪽)"""
    return add(sheet, 'wheel-guide-30-servo' if sv else 'wheel-guide-30-nylon', f'{name} (휠가이드 Ø30{" 서보용" if sv else ""})', pl(o, (out, -4)), _aabb((1, 0, 0) if abs(out[0]) < .5 else (0, 0, 1), out, (30, 8, 30)), BLACK, 'disc', '축에 끼움', axis=_axis_of(out), origin=pl(o, (out, -.3)), xdir=xdir, up=neg(out), exp=exp, group=group, h='축에 끼우고 가운데 볼트 2.6×10')
def l21_(sheet, name, fold, base_dir, up, exp=None, group=None): bracket(sheet, 'l-frame-2x1', f'{name} (L자 2×1)', fold, base_dir, up, exp=exp, group=group)
def l22_(sheet, name, fold, base_dir, up, exp=None, group=None): bracket(sheet, 'l-frame-2x2', f'{name} (L자 2×2)', fold, base_dir, up, exp=exp, group=group)
def under(x, z):
    """바닥판 밑에 이음판이 지나가는 자리인가"""
    if 1 < z < 79 and any(abs(x - c) < 9.1 for c in (-100, -20, 20, 100)): return 1
    if abs(x) < 19 and (-39 < z < -21 or -19 < z < -1): return 1
    return 1 if abs(x) < 39 and 101 < z < 119 else 0
def base_bolt(sheet, x, z, above, name, **kw):
    """바닥판을 밑에서 꿰는 볼트. above = 바닥판 위에 얹힌 두께"""
    t = T * (1 + under(x, z)); fasten_bolt(sheet, W(x, BASE - t, z), DN, t + above, f'{name} 바닥 체결', **kw)
S1, S2, S3, S4, S5, S6, S7, S8, S9, S10, S11 = (f'{i:02d}' for i in range(1, 12))
NX = {-1: '오른쪽', 1: '왼쪽'}                            # 앞에서 볼 때
VIEWS['front'] = (0, -1, 1, -1, 2, 1, '정면도 (앞에서)')      # 이 로봇은 왼쪽과 오른쪽이 달라서, 앞에서 본 그대로(−x가 오른쪽) 그린다
VIEWS['side'] = (2, 1, 1, -1, 0, 1, '측면도 (오른쪽에서 · 왼쪽 = 앞)')
def key(p): return (p['id'], p['name'].split(' (')[0])       # 부품표에서 왼쪽과 오른쪽을 나눠 셈
# ═══ 01 바닥
for x in (-60, 60):
    for z, nm in ((0, '앞'), (80, '뒤')): panel(S1, 'frame-main-pcb', f'바닥 {NX[x // 60]} {nm} (메인 PCB 8×12)', W(x, BASE - T, z), RT, UP, exp=(x / 4, 0, (z - 40) / 2), note='네 장을 밑의 이음판으로 묶음')
for x in (-100, -20, 20, 100):
    panel(S1, 'frame-mid-pcb', '바닥 앞뒤 이음 (중 PCB 2×8)', W(x, BASE - 2 * T, 40), BK, UP, exp=(0, -16, 0))
    for z in (35, 45): fasten_bolt(S1, W(x + (5 if x > 0 else -5), BASE, z), UP, 2 * T, '바닥 앞뒤 이음 체결')
    for z in (25, 55): fasten_bolt(S1, W(x - (5 if x > 0 else -5), BASE, z), UP, 2 * T, '바닥 앞뒤 이음 체결')
for z in (-30, -10):
    panel(S1, 'frame-option-pcb', '바닥 좌우 이음 (옵션 PCB)', W(0, BASE - 2 * T, z), RT, UP, exp=(0, -16, 0))
    for s in (-1, 1): fasten_bolt(S1, W(s * 15, BASE, z - 5), UP, 2 * T, '바닥 좌우 이음 체결'); fasten_bolt(S1, W(s * 5, BASE, z + 5), UP, 2 * T, '바닥 좌우 이음 체결')
panel(S1, 'frame-mid-pcb', '바닥 뒤 이음 (중 PCB 2×8)', W(0, BASE - 2 * T, 110), RT, UP, exp=(0, -16, 0))
for s in (-1, 1):
    for x, z in ((25, 105), (35, 115)): fasten_bolt(S1, W(s * x, BASE, z), UP, 2 * T, '바닥 뒤 이음 체결')
for x, z in ((-115, -35), (115, -35), (-115, 115), (115, 115), (-35, 75), (35, 75)):
    add_spacer(S1, W(x, BASE - T, z), DN, 25, '발', nut_face=W(x, BASE, z), exp=(0, -30, 0))
# ═══ 02 전기 부품
for s, nm in ((-1, '오른쪽'), (1, '왼쪽')):
    add(S2, 'battery-case-4aa', f'건전지 {nm} (배터리케이스 AA 4개)', W(60 * s, BASE - T - 2.5 - 9.4, 0), (58, 18.8, 79.6), BLACK, note='바닥 밑에 거꾸로. 무거운 것을 낮게', origin=W(60 * s, BASE - T - 2.5, 0), xdir=BK, up=DN, exp=(0, -40, 0), h='귀 구멍에 볼트 3×10 + 너트')
    for x, z in ((15, 35), (-15, -35)): fasten_bolt(S2, W(60 * s + x * s, BASE, z), UP, T + 2.5 + 2, f'건전지 {nm} 체결', bolt_id=M10)
CX, CZ = 77.5, 77.5
for x, z in ((115, 55), (115, 105), (45, 105)):
    fasten_bolt(S2, W(x, BASE - T, z), DN, T, 'CPU 받침 체결', nut=False)
    add_spacer(S2, W(x, BASE + 5, z), DN, 5, 'CPU 받침', exp=(0, 10, 0), note='나사 쪽이 위. 밑에서 볼트로 조임')
    fasten_nut(S2, W(x, BASE + 5 + T, z), DN, 'CPU 고정')
add(S2, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', W(CX, BASE + 5 + 6.75, CZ), (81, 13.5, 61), GREEN, note='뒤 왼쪽. 스위치와 꽂는 곳에 손이 닿음', origin=W(CX, BASE + 5, CZ), xdir=RT, up=UP, exp=(0, 30, 0), h='받침 셋의 나사에 끼움')
add(S2, 'bt-module', '블루투스 (블루투스 모듈)', W(-75, BASE + 4.75, 84), (48, 9.5, 28), BLUE, note='뒤 오른쪽. 앱이 보낸 차례를 받음', origin=W(-75, BASE, 84), xdir=LT, up=UP, exp=(0, 20, 0), use='조종: 스마트폰 앱이 큐브를 돌리는 차례를 블루투스로 보냄', h='구멍 2곳에 볼트 3×6 + 너트')
for x in (-95, -55): fasten_bolt(S2, W(x, BASE - T, 95), DN, 2 * T, '블루투스 체결')
# ═══ 03 · 04 · 05 집게 셋 (같은 모양). 큐브를 미는 가로판, 면을 감싸는 집게판 둘, 뒤의 이음 막대, 축에 끼우는 원판
JL, JR = Fr(-1), Fr(1)
EB = -K['CAR'][0] + 6                                    # 모터 귀의 뒷면 (양옆)
EBB = -(K['UP'][1] - 6 + T)                              # 모터 귀의 뒷면 (밑)
def jaw(sheet, j, eb, sv):
    g = dict(group=j.g); p, d = j.p, j.d; U, NU = d(1, 0, 0), d(-1, 0, 0)
    uf = eb - 2.4 - 17 - 2 * T - 18 - T; uc = uf + T; us = uc + 18
    panel(sheet, 'frame-m6-pcb', f'{j.n} 집게 가로판 (중6 PCB)', p(uf + T, 0, 0), d(0, 0, 1), NU, exp=pl((0, 0, 0), (NU, 30)), note='큐브의 면을 밂. 고무줄을 감아 미끄럼을 막음', **g)
    for s in (1, -1):
        out = d(0, 0, s)
        panel(sheet, 'frame-option-pcb', f'{j.n} 집게판 (옵션 PCB)', p(uc - 1, 0, 29 * s), U, out, exp=pl((0, 0, 0), (out, 24)), note='면 가운데를 폭 18로 감쌈. 다른 층이 돌아도 걸리지 않음', **g)
        v = 5 * s                                        # 앞 꺾쇠와 뒤 꺾쇠를 대각으로 어긋나게 놓는다 (같은 줄이면 서로 닿음)
        l21_(sheet, f'{j.n} 집게 앞 꺾쇠', p(uc, v, 29 * s), neg(out), U, exp=pl((0, 0, 0), (out, 8), (NU, 8)), **g)
        fasten_bolt(sheet, p(uf, v, 15 * s), NU, T + 1, f'{j.n} 집게 가로판 체결', **g)
        fasten_bolt(sheet, p(uc + 4, v, 30.6 * s), out, T + 1, f'{j.n} 집게판 체결', **g)
        l21_(sheet, f'{j.n} 집게 뒤 꺾쇠', p(us, -v, 24 * s), NU, neg(out), exp=pl((0, 0, 0), (NU, 6)), **g)
        fasten_bolt(sheet, p(us + 2 * T, -v, 20 * s), U, 1 + 2 * T, f'{j.n} 집게 뒤 꺾쇠 체결', bolt_id=M10, **g)
        fasten_bolt(sheet, p(us, 0, 10 * s), NU, 2 * T + 2.7, f'{j.n} 집게 원판 체결', bolt_id=M10, **g)
        for q in (14,):
            add_spacer(sheet, p(us - q, -v, 24 * s), out, 5, f'{j.n} 집게판 받침', nut_face=p(us - q, -v, 23 * s), exp=pl((0, 0, 0), (out, 12)), **g)
            fasten_bolt(sheet, p(us - q, -v, 30.6 * s), out, T, f'{j.n} 집게판 받침 체결', nut=False, **g)
    for i in (0, 1): panel(sheet, 'frame-m6-pcb', f'{j.n} 집게 뒤판 (중6 PCB)', p(us + T * (i + 1), 0, 5 - 10 * i), d(0, 0, 1), NU, exp=pl((0, 0, 0), (U, 8 + 6 * i)), note='두 장을 5씩 반대로 밀어 놓아 원판의 구멍과 꺾쇠의 구멍을 모두 맞춤', **g)
    disc30(sheet, f'{j.n} 집게 원판', p(us + 2 * T, 0, 0), NU, d(0, 0, 1), j.g, pl((0, 0, 0), (U, 26)), sv)
    fasten_tapping(sheet, p(us, 0, 0), NU, f'{j.n} 집게 축 고정', **g)
def side_jaw(f): return Jaw(f.n, f'grip{f.k}', lambda u, v, w: f.p(-u, v, w), lambda u, v, w: f.d(-u, v, w))
JZ = K['UP'][0] - 45                                     # 밑 묶음이 뒤로 밀린 만큼
JB = Jaw('밑', 'gripB', lambda u, v, w: W(-v, -u, w + JZ), lambda u, v, w: (float(-v), float(-u), float(w)))
jaw(S3, side_jaw(JL), EB, False); jaw(S4, side_jaw(JR), EB, True); jaw(S5, JB, EBB, True)
# ═══ 06 · 07 양옆의 받침판: 집게를 돌리는 모터가 타고, 연결판 네 개에 매달려 옆으로 움직임
XA, YA = K['CAR']; CT = YA + 4 + 2 * T                   # 윗 축의 자리, 받침판의 윗면
def carrier(sheet, f):
    g = dict(group=f.k and f'car{f.k}'); n = f.n; L = f.k == 'L'
    dc(sheet, 'dc-motor-130-rs' if L else 'servo-digital', '모터 1' if L else '서보 2', f.p(-EB + 2.4, 0, 0), f.d(1, 0, 0), f.d(0, 0, 1), (-40 * f.s, 30, 0), role=f'grip{f.k}', **g)
    for z in (-15, 35):
        add(sheet, 'motor-frame-3x3', f'{n} 모터 받침 (모터프레임 3×3)', f.p(-EB - 14, CT + 14, z), (28, 28, 8), METAL, note='세운 다리에 모터 귀', origin=f.p(-EB, CT, z), xdir=f.d(1, 0, 0), up=UP, exp=(0, 16, 0), h='받침판에 세우고, 세운 다리에 모터 귀를 조임', **g)
        for y in (-5, 5): fasten_bolt(sheet, f.p(-EB + 2.4, y, z), f.d(1, 0, 0), 3.4, f'{n} 모터 귀 체결', **g)
        for x in ((XA - 10, XA - 30) if z > 0 else (XA - 20, XA - 30)): fasten_bolt(sheet, f.p(x, CT + 1, z), UP, 1 + T, f'{n} 모터 받침 체결', **g)
    panel(sheet, 'frame-half-pcb', f'{n} 받침판 (반판 PCB 6×8)', f.p(XA - 25, CT - T, 0), f.d(1, 0, 0), UP, exp=(0, -6, 0), **g)
    for x, m, r in ((XA, '앞', 0), (XA - 40, '뒤', 1)):
        panel(sheet, 'frame-m6-pcb', f'{n} 받침판 {m} 보강판 (중6 PCB)', f.p(x - 5 * r, CT - 2 * T, 0), f.d(0, 0, 1), UP, exp=(0, -14, 0), **g)
        for s in (1, -1):
            l21_(sheet, f'{n} 윗 축 꺾쇠 {m}', f.p(x, YA + 4, 29 * s), f.d(0, 0, -s), DN, exp=(0, -24, 0), **g)
            fasten_bolt(sheet, f.p(x, CT, 15 * s), UP, 2 * T + 1, f'{n} 윗 축 꺾쇠 체결', **g)
            if r: fasten_bolt(sheet, f.p(x - 10, CT, 25 * s), UP, 2 * T, f'{n} 받침판 {m} 보강판 체결', **g)
    if not L: return
    # 왼쪽 집게의 멈춤턱 둘: 눕힌 자리(윗면)와 세운 자리(늘어뜨린 꺾쇠)
    panel(sheet, 'frame-m6-pcb', '멈춤턱 받침 (중6 PCB)', f.p(XA - 5, CT, -30), f.d(1, 0, 0), UP, exp=(0, 20, 0), note='왼쪽 집게가 0°와 90°에서 걸려 멈추는 턱을 받침', **g)
    for x, z in ((XA - 20, -25), (XA - 20, -35), (XA - 10, -35)): fasten_bolt(sheet, f.p(x, CT + T, z), UP, 2 * T, '멈춤턱 받침 체결', **g)
    XS = XA + 20
    l22_(sheet, '세운 자리 멈춤턱', f.p(XS, CT, -11), f.d(0, 0, -1), DN, exp=(0, -20, 0), **g)
    for z in (-25, -35):
        add_spacer(sheet, f.p(XS, CT + T, z), UP, 5, '눕힌 자리 멈춤턱 받침', nut_face=f.p(XS, CT - (1 if z == -25 else 0), z), exp=(0, 30, 0), **g)
        fasten_bolt(sheet, f.p(XS, CT + 5 + 3 * T, z), UP, 2 * T, '눕힌 자리 멈춤턱 체결', nut=False, bolt_id='bolt-m3x6', **g)
    for i in (0, 1): panel(sheet, 'frame-s3-pcb', '눕힌 자리 멈춤턱 (소3 PCB)', f.p(XS, CT + T + 5 + T * i, -25), f.d(0, 0, 1), UP, exp=(0, 38 + 6 * i, 0), note='집게판의 아래 모서리가 앉음', **g)
carrier(S6, JL); carrier(S7, JR)
# ═══ 08 · 09 양옆의 연결판과 크랭크
AX = BASE + K['S']['axle']; YC = BASE + K['S']['Ch']; XC = K['S']['Cx']
def side(sheet, f):
    n = f.n; L = f.k == 'L'; w = K['L0' if L else 'R0']; t = w['t'] * DEG; up = (math.sin(t), math.cos(t)); nn = (math.cos(t), -math.sin(t))
    g1 = dict(group=f'lnk{f.k}')
    at_ = lambda ox, r, q, z: f.p(ox + up[0] * r + nn[0] * q, AX + up[1] * r + nn[1] * q, z)      # 축에서 연결판을 따라 r, 큐브 쪽으로 q
    U, N = f.d(up[0], up[1], 0), f.d(nn[0], nn[1], 0)
    for x, m, g in ((-75, '앞', 'lnk'), (-115, '뒤', 'rear')):
        for s in (1, -1):
            out = f.d(0, 0, s)
            l22_(sheet, f'{n} 밑 축 꺾쇠 {m}', f.p(x, BASE, 29 * s), f.d(0, 0, -s), UP, exp=(0, -10, 0))
            for z in (25, 15): base_bolt(sheet, f.s * x, f.s * z * s, 1, f'{n} 밑 축 꺾쇠 {m}')
            panel(sheet, 'frame-s12-pcb', f'{n} 연결판 {m} (소12 PCB)', at_(x, 55, 0, 29 * s), U, out, GREEN, exp=(0, 0, 26 * f.s * s), note='두 축 사이 110. 네 개가 나란히 움직여 받침판이 기울지 않음', group=g + f.k)
            hook(sheet, f'{n} 밑 축 {m}', f.p(x, AX, 30.6 * s), out, group=g + f.k)
            hook(sheet, f'{n} 윗 축 {m}', f.p(x - XC * 0 + 110 * up[0], AX + 110 * up[1], 30.6 * s), out, group=g + f.k)
    # 앞 연결판 둘을 묶는 가로판과, 막대가 걸리는 꺾쇠
    panel(sheet, 'frame-m6-pcb', f'{n} 연결판 가로 이음 (중6 PCB)', at_(-75, 65, 4 + T, 0), f.d(0, 0, 1), N, exp=(24 * f.s, 0, 0), note='앞뒤 연결판이 함께 움직이게 묶음', **g1)
    for r in (60, 70): panel(sheet, 'frame-s4-pcb', f'{n} 가로 이음 띄움 (소4 PCB)', at_(-75, r, 4, 0), f.d(0, 0, 1), N, exp=(17 * f.s, 0, 0), note='막대의 끝이 가로 이음에 닿지 않을 자리를 냄', **g1)
    for s, r in ((1, 70), (-1, 70), (-1, 60)):
        l21_(sheet, f'{n} 가로 이음 꺾쇠', at_(-75, r, 4, 29 * s), f.d(0, 0, -s), neg(N), exp=(10 * f.s, 0, 0), **g1)
        fasten_bolt(sheet, at_(-75, r, 0, 30.6 * s), f.d(0, 0, s), T + 1, f'{n} 연결판 가로 이음 체결', **g1)
        fasten_bolt(sheet, at_(-75, r, 3, 15 * s), neg(N), 2 * T + 1, f'{n} 가로 이음 꺾쇠 체결', **g1)
    k = K['S']['shim'] if L else 0
    if L:
        panel(sheet, 'frame-s3-pcb', '왼쪽 막대 꺾쇠 띄움 (소3 PCB)', at_(-75, 60, 4, 5), f.d(0, 0, 1), neg(N), exp=(-6, 0, 0), note='사슬이 1.6만큼 늘어질 자리를 냄', **g1)
        fasten_bolt(sheet, at_(-75, 60, 4 + 2 * T, -5), N, 3 * T, '왼쪽 막대 꺾쇠 띄움 체결', **g1)
    l21_(sheet, f'{n} 막대 꺾쇠', at_(-75, 60, 4 - k, 19), f.d(0, 0, -1), neg(N), exp=(-10 * f.s, 0, 0), **g1)
    fasten_bolt(sheet, at_(-75, 60, 4 + 2 * T, 5), N, 2 * T + k + 1, f'{n} 막대 꺾쇠 체결', **g1)
    # 크랭크 모터: 세워서 아래 귀를 기둥에 조임
    lay = 2 if L else 1; ef = 1 - T * lay; Z = f.d(0, 0, 1)
    for x in (-105, -115):
        for i in range(lay): panel(sheet, 'frame-s5-pcb', f'{n} 크랭크 모터 기둥 (소7 48mm PCB)', f.p(x, BASE + 24, ef + T * i), UP, Z, exp=(0, 0, 14 * f.s), **{})
        l21_(sheet, f'{n} 크랭크 모터 기둥 꺾쇠', f.p(x, BASE, 1), UP, Z, exp=(0, -6, 8 * f.s))
        base_bolt(sheet, f.s * x, f.s * 5, 1, f'{n} 크랭크 모터 기둥')
        fasten_bolt(sheet, f.p(x, BASE + 14, ef), neg(Z), T * lay + 1, f'{n} 크랭크 모터 기둥 꺾쇠 체결')
        fasten_bolt(sheet, f.p(x, BASE + 44, ef - 2.4), neg(Z), 2.4 + T * lay, f'{n} 크랭크 모터 귀 체결')
        if lay > 1: fasten_bolt(sheet, f.p(x, BASE + 24, ef), neg(Z), 2 * T, f'{n} 크랭크 모터 기둥 두 겹 체결')
    dc(sheet, 'dc-motor-130-rs', '모터 2' if L else '모터 3', f.p(XC, YC, ef), Z, DN, (-30 * f.s, 0, 0), role=f'crk{f.k}')
    a = w['crank'] * DEG; c = (math.cos(a), math.sin(a)); gc = dict(group=f'crk{f.k}')
    zd = 15.6 if L else 1 - T + 17                        # 원판의 평평한 면
    disc30(sheet, f'{n} 크랭크', f.p(XC, YC, zd), Z, f.d(c[0], c[1], 0), f'crk{f.k}', (0, 0, 20 * f.s))
    fasten_tapping(sheet, f.p(XC, YC, zd), Z, f'{n} 크랭크 축 고정', **gc)
    px, py = w['pin']
    if L:
        add_spacer(sheet, f.p(px, py, zd), Z, 5, '왼쪽 크랭크 핀', nut_face=f.p(px, py, zd - 2.7), exp=(0, 0, 26), **gc)
        fasten_bolt(sheet, f.p(px, py, 22.2), Z, T, '왼쪽 사슬 막대 핀 (막대가 돌 만큼만 조임)', nut=False, **gc)
        r1, r2 = w['rod'] * DEG, w['rod2'] * DEG; mx, my = w['mid']; Px, Py = w['P']
        panel(sheet, 'frame-s3-pcb', '왼쪽 사슬 막대 1 (소3 PCB)', f.p((px + mx) / 2, (py + my) / 2, 20.6), f.d(math.cos(r1), math.sin(r1), 0), Z, YELLOW, exp=(0, 0, 34), note='두 마디라 당기기만 함. 조이는 것은 고무줄', group='rodL')
        panel(sheet, 'frame-s3-pcb', '왼쪽 사슬 막대 2 (소3 PCB)', f.p(mx, my, 19), f.d(math.cos(r2), math.sin(r2), 0), Z, YELLOW, exp=(0, 0, 28), note='가운데 구멍과 끝 구멍을 씀', group='rodL2')
        hook(sheet, '왼쪽 사슬 막대 이음', f.p(mx, my, 22.2), Z, group='rodL2')
        hook(sheet, '왼쪽 막대 끝 핀', f.p(Px, Py, 20.6), Z, group='lnkL')
    else:
        Px, Py = w['P']; r1 = w['rod'] * DEG
        fasten_bolt(sheet, f.p(px, py, zd - 2.7), neg(Z), 2.7 + 2.4 + T + .2, '오른쪽 크랭크 핀 (막대가 돌 만큼만 조임)', bolt_id=M10, **gc)
        fasten_nut(sheet, f.p(px, py, zd + 2.4), Z, '오른쪽 크랭크 핀 띄움', **gc)
        panel(sheet, 'frame-s4-pcb', '오른쪽 막대 (소4 PCB)', f.p((px + Px) / 2, (py + Py) / 2, 19), f.d(math.cos(r1), math.sin(r1), 0), Z, YELLOW, exp=(0, 0, -34), note='길이 30. 오른쪽 집게의 자리를 단단히 정함', group='rodR')
        hook(sheet, '오른쪽 막대 끝 핀', f.p(Px, Py, 20.6), Z, group='lnkR')
side(S8, JL); side(S9, JR)
# 왼쪽을 조이는 고무줄이 걸리는 기둥 (고무줄은 3D에만 그림)
w = K['L0']; t = w['t'] * DEG; BANDS = []
for s in (1, -1):
    q = (-75 + 40 * math.sin(t), AX + 40 * math.cos(t)); m = '앞' if s > 0 else '뒤'
    add_spacer(S8, JL.p(*q, 30.6 * s), JL.d(0, 0, s), 5, f'고무줄 걸이 {m} 위', nut_face=JL.p(*q, 29 * s), exp=JL.d(0, 0, 20 * s), group='lnkL')
    fasten_bolt(S8, JL.p(*q, 35.6 * s), JL.d(0, 0, s), 0, f'고무줄 걸이 {m} 위 마개', nut=False, group='lnkL')
    add_spacer(S8, JL.p(-35, BASE + 20, 35 * s), DN, 20, f'고무줄 걸이 {m} 아래', nut_face=None, exp=(0, 20, 0))
    fasten_nut(S8, JL.p(-35, BASE + 20, 35 * s), DN, f'고무줄 걸이 {m} 아래 마개')
    fasten_bolt(S8, JL.p(-35, BASE - T, 35 * s), DN, T, f'고무줄 걸이 {m} 아래 체결', nut=False)
    BANDS.append({'a': [round(-q[0], 3), round(q[1], 3), -33.1 * s], 'b': [35, round(BASE + 17, 3), -35 * s]})
# ═══ 10 밑 집게를 나르는 묶음
LTOP = -EBB - T; gl = dict(group='lift'); Z0 = JZ         # 꺾쇠의 윗면
dc(S10, 'servo-digital', '서보 1', W(0, LTOP + T + 2.4, Z0), UP, BK, (0, -30, 0), role='gripB', **gl)
for z in (-15, 35):
    panel(S10, 'frame-s4-pcb', '밑 서보 받침 (소4 PCB)', W(0, LTOP, z + Z0), RT, UP, exp=(0, -8, 0), note='양쪽 옆판을 이어 줌', **gl)
    for s in (-1, 1):
        l22_(S10, '밑 서보 꺾쇠', W(19 * s, LTOP, z + Z0), (float(-s), 0, 0), DN, exp=(0, -14, 0), **gl)
        fasten_bolt(S10, W(5 * s, LTOP + T + 2.4, z + Z0), UP, 2.4 + T + 1, '밑 서보 귀 체결', **gl)
        for y in (-4, -14): fasten_bolt(S10, W((19 + T * (1 if z < 0 else 2)) * s, LTOP + y, z + Z0), (float(s), 0, 0), 1 + T * (1 if z < 0 else 2), '밑 옆판 체결', **gl)
for s, m in ((-1, '오른쪽'), (1, '왼쪽')):
    X = (float(s), 0.0, 0.0)
    panel(S10, 'frame-mid-pcb', f'밑 옆판 {m} (중 PCB 2×8)', W(19 * s, LTOP - 9, Z0), BK, X, exp=(20 * s, 0, 0), **gl)
    panel(S10, 'frame-m6-pcb', f'밑 세움판 {m} (중6 PCB)', W(20.6 * s, LTOP + 1, 40 + Z0), UP, X, exp=(34 * s, 0, 0), note='연결판이 걸리는 축 두 곳', **gl)
# ═══ 11 탑과 올리고 내리는 크랭크
TZ, TY = K['D']['T']; B0 = K['B0']; lk = B0['link'] * DEG; LU = (0.0, math.sin(lk), math.cos(lk)); TB = BASE + T
def tl(y, r, x): return W(x, y + LU[1] * r, TZ + LU[2] * r)
for s, m in ((-1, '오른쪽'), (1, '왼쪽')):
    X = (float(s), 0.0, 0.0)
    panel(S11, 'frame-mid-pcb', f'탑 {m} (중 PCB 2×8)', W(20.6 * s, TB + 39, 110), UP, X, exp=(26 * s, 0, 0), note='밑 집게의 연결판이 걸리는 기둥')
    panel(S11, 'frame-s3-pcb', f'탑 밑 띄움 {m} (소3 PCB)', W(15 * s, BASE, 105), BK, UP, exp=(0, 6, 0))
    for z in (105, 115):
        pid, yc = ('frame-s3-pcb', 14) if z == 105 else ('frame-s4-pcb', 19)
        panel(S11, pid, f'탑 안쪽 덧판 {m} ({"소3" if z == 105 else "소4"} PCB)', W(19 * s, TB + yc, z), UP, X, exp=(16 * s, 0, 0))
        l21_(S11, f'탑 밑 꺾쇠 {m}', W(19 * s, TB, z), UP, (float(-s), 0, 0), exp=(-8 * s, 0, 0))
        base_bolt(S11, 15 * s, z, T + 1, f'탑 {m}')
        fasten_bolt(S11, W(22.2 * s, TB + 14, z), X, 2 * T + 1, f'탑 밑 꺾쇠 {m} 체결')
    fasten_bolt(S11, W(22.2 * s, TB + 24, 105), X, 2 * T, f'탑 안쪽 덧판 {m} 체결')
    for y in (24, 34):
        l21_(S11, f'탑 뒤판 꺾쇠 {m}', W(19 * s, TB + y, 119), (float(-s), 0, 0), FR, exp=(-8 * s, 0, 8))
        fasten_bolt(S11, W(22.2 * s, TB + y, 115), X, 2 * T + 1, f'탑 뒤판 꺾쇠 {m} 체결')
        fasten_bolt(S11, W(5 * s, TB + y, 119 + T), BK, T + 1, f'탑 뒤판 {m} 체결')
    ix = -1 if s < 0 else 1
    panel(S11, 'frame-s8-pcb', f'밑 연결판 위 {m} (소7 78mm PCB)', tl(TY, 35, 19 * s), neg(LU), X, GREEN, exp=(-8 * s, 20, 0), note='두 축 사이 70', group='lup')
    hook(S11, f'밑 연결판 위 {m} 탑 축', W(22.2 * s, TY, TZ), X, group='lup')
    hook(S11, f'밑 연결판 위 {m} 앞 축', pl(tl(TY, 70, 22.2 * s)), X, group='lup')
panel(S11, 'frame-option-pcb', '탑 뒤판 (옵션 PCB)', W(0, TB + 29, 119), RT, BK, exp=(0, 0, 24), note='두 탑을 묶음')
panel(S11, 'frame-s8-pcb', '밑 연결판 아래 (소7 78mm PCB)', tl(TY - 30, 35, 22.2), neg(LU), RT, GREEN, exp=(30, 0, 0), note='위 연결판과 나란해 집게가 기울지 않음', group='llo')
for r, m in ((0, '탑 축'), (70, '앞 축')): hook(S11, f'밑 연결판 아래 {m}', tl(TY - 30, r, 23.8), RT, group='llo')
# 모터 4: 누워서 축이 +x
YM = BASE + 29; ZM = K['D']['C'][0]
for z in (55, 105):
    panel(S11, 'frame-s4-pcb', '올리는 모터 기둥 (소4 PCB)', W(-9, BASE + 19, z), UP, LT, exp=(-16, 0, 0))
    l22_(S11, '올리는 모터 기둥 꺾쇠', W(-9, BASE, z), RT, UP, exp=(10, -6, 0))
    base_bolt(S11, 5, z, 1, '올리는 모터 기둥')
    for y in (4, 14): fasten_bolt(S11, W(-10.6, BASE + y, z), LT, T + 1, '올리는 모터 기둥 꺾쇠 체결')
    for y in (24, 34): fasten_bolt(S11, W(-6.6, BASE + y, z), RT, 2.4 + T, '올리는 모터 귀 체결')
dc(S11, 'dc-motor-130-rs', '모터 4', W(-6.6, YM, ZM), RT, BK, (-34, 10, 0), role='crkB')
a = B0['crank'] * DEG; pz, py = B0['pin']; gc = dict(group='crkB')
disc30(S11, '올리는 크랭크', W(10.4, YM, ZM), RT, (0.0, math.sin(a), math.cos(a)), 'crkB', (20, 0, 0)); fasten_tapping(S11, W(10.4, YM, ZM), RT, '올리는 크랭크 축 고정', **gc)
add_spacer(S11, W(10.4, py, pz), RT, 7, '올리는 크랭크 핀', nut_face=W(7.7, py, pz), exp=(26, 0, 0), **gc)
fasten_bolt(S11, W(19, py, pz), RT, T, '올리는 막대 아래 핀 (막대가 돌 만큼만 조임)', nut=False, **gc)
r = B0['rod'] * DEG; qz, qy = B0['P']
panel(S11, 'frame-s5-pcb', '올리는 막대 (소7 48mm PCB)', W(17.4, (py + qy) / 2, (pz + qz) / 2), (0.0, math.sin(r), math.cos(r)), RT, YELLOW, exp=(34, 0, 0), note='길이 40', group='rodB')
hook(S11, '올리는 막대 위 핀', W(20.6, qy, qz), RT, group='lup')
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

META = {'base': round(BASE, 4), 'bands': BANDS, 'face': round(EB - 2.4 - 17 - 2 * T - 18 - T, 3), 'faceB': round(EBB - 2.4 - 17 - 2 * T - 18 - T, 3), 'jz': round(JZ, 3),
        'allowedPairs': [['servo-digital', 'wheel-guide-30-servo'], ['dc-motor-130-rs', 'wheel-guide-30-nylon']] + [['s-hook-35', q] for q in ('frame-s3-pcb', 'frame-m6-pcb', 'frame-mid-pcb', 'frame-s5-pcb', 'frame-s4-pcb', 'frame-s8-pcb', 'frame-s12-pcb', 'l-frame-2x1', 'l-frame-2x2')]}
# ═══════════════════════════════════════════════════════════════════════
L1, R1, B1 = _link('[L.side(1, true), L.side(1, false), L.down(1)]')
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2 and not any(k.startswith('sensor') for k in bom), '모터 · CPU 수량'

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
def mass_of(*g): return sum(part_mass(p) for p in P if p.get('group') in g)
LIFT_KG = (mass_of('lift', 'gripB') + 100) / 1000 * 70 / 40             # 밑 크랭크의 힘 (kg·cm). 큐브 100 g, 지레 70 : 40, 핀 1 cm
BAND_KG = 0.25 * 110 / 60                                               # 왼쪽 크랭크가 고무줄 250 g을 이기는 힘
TIP = math.atan(min(39 - 4 + CG_Z, 115 - CG_Z) / CG_Y) / DEG            # 앞뒤 (발 z −35 ~ 115)
TIPX = math.atan((115 - abs(CG_X)) / CG_Y) / DEG

def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도', None)),
    ('01', ('바닥', S1)), ('02', ('전기 부품', S2)),
    ('03', ('왼쪽 집게', S3)), ('04', ('오른쪽 집게', S4)), ('05', ('밑 집게', S5)),
    ('06', ('왼쪽 받침판 (모터 1)', S6)), ('07', ('오른쪽 받침판 (서보 2)', S7)),
    ('08', ('왼쪽 연결판과 크랭크 (모터 2)', S8)), ('09', ('오른쪽 연결판과 크랭크 (모터 3)', S9)),
    ('10', ('밑 집게 받침 (서보 1)', S10)), ('11', ('탑과 올리는 크랭크 (모터 4)', S11)),
    ('12', ('움직임 · 프로그램', None)), ('13', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('OUT1', '서보 1 (디지털 서보)', 'servo-digital', '밑 집게 0 · 90 · 180°. 밑면을 돌림'),
    ('OUT2', '서보 2 (디지털 서보)', 'servo-digital', '오른쪽 집게 0 · 90 · 180°. 오른쪽 면을 돌림'),
    ('M1', '모터 1 (DC 130)', 'dc-motor-130-rs', '왼쪽 집게 0 · 90°. 양 끝에서 멈춤턱에 걸림'),
    ('M2', '모터 2 (DC 130)', 'dc-motor-130-rs', '왼쪽을 벌림 (반 바퀴). 조이는 것은 고무줄'),
    ('M3', '모터 3 (DC 130)', 'dc-motor-130-rs', '오른쪽을 벌리고 조임 (반 바퀴)'),
    ('M4', '모터 4 (DC 130)', 'dc-motor-130-rs', '밑 집게를 내리고 올림 (반 바퀴)'),
    ('UART', '블루투스 모듈', 'bt-module', '뒤 오른쪽 · 앱이 보낸 차례를 받음'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '바닥 밑 양쪽'),
]

CHANGES = [
    ('집게와 원판의 이음', '가로판에서 서포트 20 두 개', '중6 두 장을 5씩 어긋나게 겹친 뒤판과 꺾쇠. 가로판에는 ±10 구멍이 없어 원판에 바로 닿는 서포트를 달 수 없음'),
    ('집게가 큐브를 덮는 깊이', '8', f'{28.5 - (EB - 2.4 - 17 - 2 * T - 18 - 20):.1f} (한 층 19보다 얕아 다른 층에 안 걸림)'),
    ('가로판과 큐브 사이', '0.5', f'{EB - 2.4 - 17 - 2 * T - 18 - T - 28.5:.2f}. 볼트 머리 1.5가 들어가고, 남는 틈은 감은 고무줄이 채움'),
    ('연결판의 두 축 사이', '90', '110. 90이면 연결판 끝이 축 위로 14 올라와 받침판에 부딪힘'),
    ('바닥판 윗면', 'y −130.2', f'y {BASE:.1f} (연결판이 20 길어지고 지레 비율이 바뀐 만큼)'),
    ('크랭크가 미는 자리', '앞 연결판 옆면의 60 자리', '앞 연결판 둘을 묶은 가로 이음의 가운데쪽. 옆면에서는 핀이 뒤 연결판과 부딪히고, 묶으면 앞뒤가 함께 움직임'),
    ('벌어지는 거리', '30', f'오른쪽 {-R1["d"]:.1f}, 왼쪽 {-L1["d"]:.1f}'),
    ('왼쪽의 한쪽으로만 미는 핀', '핀이 연결판을 바깥으로 밂', '두 마디 막대. 팽팽해지면 당기고, 느슨하면 접혀서 고무줄이 조이게 둠. 잡은 자리에서 1.6 남음'),
    ('양옆 크랭크 모터', '눕힘', '세움. 눕히면 벌릴 때 가로 이음과 부딪힘'),
    ('크랭크 셋의 멈춤턱', '죽은점 5° 지난 자리', '없음. 죽은점에서 15° 어긋나도 핀이 0.34만 움직여 시간으로 멈춤. 14° 어긋나면 오른쪽 집게가 0.9 벌어지고 밑이 0.8 내려가며, 왼쪽 고무줄이 따라 밀어 메움'),
    ('눕힌 자리 멈춤턱', '받침판 밑, 윗면 y −9.0', '받침판 위, 윗면 y −9.2. 밑은 연결판이 지나감'),
    ('밑 연결판', '소7 68mm, 두 축 사이 60, 탑 z 105', '소7 78mm, 70, 탑 가운데 z 110 (축 115). 60이면 모터 4가 탑에 부딪힘'),
    ('밑 집게가 내려가는 거리', '30', f'{-B1["e"] + K["B0"]["e"]:.1f}. 내리면 뒤로 {B1["U"][0] - K["UP"][0]:.1f} 물러남'),
    ('모터 드라이브 보드', '뒤 왼쪽', '없음. CPU의 모터 포트 넷으로 충분'),
    ('이름의 왼쪽과 오른쪽', 'x의 +와 −', '앞에서 볼 때. 오른쪽 = −x'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-touch', 'sensor-ir-tr', 'dc-motor-130-rs')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
RULES = [
    ('0장 기본 차체', '메인 프레임 4장을 이음판 7장으로 묶음', bom['frame-main-pcb'] == 4),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 4개 · 서보 2개', bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2),
    ('2.7 축', '축 75 없음. 도는 곳은 모두 후크 관절이나 모터 축', bom['shaft-75'] == 0),
    ('3.1 5×13 프레임 · 3.2 경첩', '0개 · 0개', bom['frame-5x13-pcb'] == 0 and bom['hinge-3x3'] == 0),
    ('7.1 센서', '없음 (색은 나중에 앱이 봄)', True),
    ('10.7 움직임', '벌리기, 조이기, 층 돌리기, 되돌리기, 통째로 굴리기와 돌리기: check-overlap --sweep', True),
    ('큐브와 집게', '큐브 57을 넣고 모든 동작에서 잼. 집게판 안쪽 58.0, 눕힌 집게와 도는 밑층 사이 0.5', True),
    ('밑을 드는 힘', f'모터 4에 {LIFT_KG:.2f} kg·cm (큐브 포함)', LIFT_KG < 1.0),
    ('고무줄을 이기는 힘', f'모터 2에 {BAND_KG:.2f} kg·cm (고무줄 250 g)', BAND_KG < 1.0),
    ('넘어지지 않기', f'무게중심 높이 {CG_Y:.0f}, 좌우 {CG_X:+.0f}, 앞뒤 {CG_Z:+.0f} (+ = 뒤). 옆 {TIPX:.0f}°, 앞 {TIP:.0f}°까지 안 넘어짐', min(TIP, TIPX) > 20),
    ('무게', f'{TOTAL_G:.0f} g (건전지 8개 포함, 큐브 빼고)', True),
    ('구조 부품', f'{frame_count}개', True),
    ('10.8 · 10.9', '3D에 전선 없음. 큐브와 고무줄은 부품이 아니라 따로 그림', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'{ROBOT_NAME} · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g. 밑과 양옆의 집게 셋이 큐브를 잡고 돌린다',
    '큐브는 양옆을 벌리고 위에서 넣는다',
]

def make_motion():
    sv = Svg(1300, 620)
    title_block(sv, '12', '움직임 · 프로그램', '집게 셋이 번갈아 잡고 돌리기')
    rows = (('큐브 넣기', '벌림', '벌림', '올림 · 앞뒤 방향', '위에서 큐브를 밑 집게에 앉힘'), ('잡기', '조임 · 눕힘', '조임 · 눕힘', '올림', '세 집게가 함께 잡음'), ('오른쪽 면', '잡음', '93°까지 갔다 90°', '앞뒤 방향으로 잡음', '오른쪽 한 층만 돎'), ('왼쪽 면', '세운 턱까지', '잡음', '앞뒤 방향으로 잡음', '왼쪽 한 층만 돎'), ('밑면', '눕혀 잡음', '눕혀 잡음', '92°까지 갔다 90°', '밑 한 층만 돎'), ('통째로 굴리기', '함께 90°', '함께 90°', '내림', '윗면이나 앞면이 밑으로 옴'), ('되돌리기', '빼서 되돌림', '빼서 되돌림', '내려서 되돌림', '나머지 두 집게가 큐브를 잡고 있음'))
    sv.text(40, 92, '① 동작', 12.2, '#1d2230', 700); xs = (40, 150, 270, 400, 540)
    for x, c_ in zip(xs, ('동작', '왼쪽', '오른쪽', '밑', '큐브')): sv.text(x, 120, c_, 10, '#1d2230', 700)
    for i, row in enumerate(rows):
        for x, v in zip(xs, row): sv.text(x, 146 + 24 * i, v, 10.0)
    x, y = 800, 92
    for head, lines in (
        ('② 꼭 지킬 것', ('밑이 내려가 있으면 양옆은 둘 다 잡고 있어야 한다', '밑을 돌릴 때 잡고 있는 양옆은 눕혀 있어야 한다', '양옆을 세우거나 돌릴 때 밑은 내려가 있거나 앞뒤 방향이어야 한다')),
        ('③ 더 돌렸다 돌아오기', ('집게와 큐브 사이의 틈 때문에 양옆은 3°, 밑은 1.6° 헛돈다', '그만큼 더 갔다가 돌아오면 층이 90°에 남는다')),
        ('④ 크랭크 셋', ('반 바퀴(0.23초)씩 왔다 갔다 한다', '양 끝이 죽은점이라 모터를 꺼도 풀리지 않는다', '조금 더 가거나 덜 가도 집게의 자리는 거의 같다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1480
    sv = Svg(W, H)
    title_block(sv, '13', '포트 배정 · 검증표', f'CPU 1 · DC 4 · 서보 2 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/cube-solver-v2/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~13장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/cube_solver_v2_blueprint.py` · 검사: `node tools/check-rules.mjs cube-solver-v2` · `node tools/check-overlap.mjs cube-solver-v2 --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('큐브를 잡는 방법, 모터와 서보의 수와 할 일, 지킬 것 세 가지는 설계와 같습니다. 단위는 mm이고 앞 = −z, 오른쪽 = −x(앞에서 볼 때), y 위, 원점은 잡힌 큐브의 가운데입니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 | {TOTAL_G:.0f} g (건전지 8개 포함, 큐브 빼고) |')
    a(f'| 벌린 폭 | {2 * (W_ / 2) - L1["d"] - R1["d"]:.0f} mm |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 장면을 움직이는 함수'); a('')
    a('- `setAll({ left, right, low, turnL, turnR, turnB })`: `left` · `right` 0 잡음 ~ 1 벌림, `low` 0 올림 ~ 1 내림(크랭크 반 바퀴), `turnL` 0 눕힘 ~ 90 세움(멈춤턱 93.5), `turnR` · `turnB` 0 ~ 180(더 돌릴 때 183). 지킬 것 세 가지는 부르는 쪽이 지킨다')
    a('- `setCube({ s, layer, a, roll, spin, x, y, z })`: 큐브. `layer`는 도는 층 `L` · `R` · `D`와 그 각 `a`, `roll` 양옆이 통째로 굴린 각, `spin` 밑이 통째로 돌린 각, `y` 위로 든 거리(넣을 때)')
    a('- `src/cube-solver-v2/cube.js`의 `turned(상태, 층이나 roll · spin, 몇 번)`: 90°씩 돌린 뒤의 조각 상태. 푸는 계산은 없음')
    a('- 고무줄(왼쪽을 조이는 둘, 집게에 감은 것)은 스스로 따라 움직임')
    a('- 움직이는 묶음: `linkage.js`의 `poses()`')
    a(''); a('## 4. 검증'); a('')
    a('| 항목 | 결과 | 판정 |'); a('|---|---|---|')
    for r, v, ok in RULES: a(f'| {r} | {v} | {"✔" if ok else "✘"} |')
    a(''); a('## 5. 도면'); a('')
    for no, (title, grp) in SHEET_INFO.items():
        a(f'### 도면 {no} · {title}'); a(''); a(f'![도면 {no}](sheets/{no}.svg)'); a('')
    a('## 6. 부품 배치'); a('')
    a('좌표는 부품 중심(mm, 원점 = 바닥 위 큐브의 바로 밑, X 왼쪽(앞에서 볼 때), Y 위, 앞 = −Z).'); a('')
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
    **META,
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0}
os.makedirs(os.path.join(ROOT, 'src', 'cube-solver-v2'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'cube-solver-v2', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 세 손 큐브 로봇 조립 데이터 — tools/cube_solver_v2_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
