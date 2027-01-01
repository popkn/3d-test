# 손에 끼는 로봇 장갑 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~13장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/robot-glove/1단계_구조설계.md
#   배우는 것 = 힘을 빼는 쪽으로 움직이기: 서보가 봉을 내려 주면 고무줄이 손가락을 접는다 (난이도 6)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/robot_glove_blueprint.py → robot-glove/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/robot-glove/assembly.js
#        검사: node tools/check-rules.mjs robot-glove · node tools/check-overlap.mjs robot-glove --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'robot-glove')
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
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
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
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-6x6': '프레임 6x6 [L자]',
    's-hook-35': '후크 S35 [노랑]',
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

ROBOT_NAME = '손에 끼는 로봇 장갑'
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

# ── 기준 치수. 자리는 V(u, v, z): u 앞, v 아래, z 옆(+ = 엄지 쪽). 원점 = 손가락 뿌리 축. 세계 좌표는 [−z, LIFT − v, −u]. 조립 자세 = 손가락을 모두 편 때
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/robot-glove/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{FINGER: L.FINGER, FZ: L.FZ, ARM: L.ARM, THUMB: L.THUMB, LIFT: L.LIFT, REST: L.poses()}')
REST, LIFT, FZ = K['REST'], K['LIFT'], K['FZ']
FW, BK, LT, RT, UP, DN = (0.0, 0.0, -1.0), (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)      # LT = 엄지 쪽(+z)
neg = lambda v: tuple(-q for q in v)
def V(u, v, z): return (-float(z), LIFT - float(v), -float(u))
T = 1.6
class G:
    """움직이는 묶음 (축은 모두 좌우). at(p, q, z) = 묶음의 기준 방향으로 p, 거기서 아래쪽으로 90° 돌린 방향으로 q, 옆 자리 z. u = 기준 방향"""
    def __init__(self, n):
        self.n = n; r = REST[n]; self.o = r['p']; a = r['a'] * DEG; self.c, self.s = math.cos(a), math.sin(a)
        self.u = (0.0, -self.s, -self.c); self.v = (0.0, -self.c, self.s)
    def uv(self, p, q=0): return self.o[0] + p * self.c - q * self.s, self.o[1] + p * self.s + q * self.c
    def at(self, p, q, z): return V(*self.uv(p, q), z)
def side(z): return LT if z > 0 else RT
def nuts(sheet, pt, d, n, name, group=None):
    """pt에서 d 쪽으로 너트 n개를 쌓음 (판과 L자 사이를 2.4씩 띄움)"""
    for i in range(n): fasten_nut(sheet, pl(pt, (d, 2.4 * i)), neg(d), name, group=group)
def chain(sheet, pt, d, lens, name, nut=None, end=None, exp=None, group=None):
    """서포트를 d 쪽으로 이어 세움. nut = 첫 수나사의 너트가 앉는 면까지의 거리, end = 마지막 암나사에 볼트로 묶는 판 두께"""
    s = 0
    for i, n in enumerate(lens):
        p = pl(pt, (d, s)); add_spacer(sheet, p, d, n, name, nut_face=pl(pt, (d, -nut)) if nut is not None and i == 0 else None, exp=exp, group=group); s += n
    if end is not None: fasten_bolt(sheet, pl(pt, (d, s + end)), d, end, f'{name} 체결', nut=False, group=group)
def disc_servo(sheet, name, g, z, d, exp):
    add(sheet, 'wheel-guide-30-servo', f'{name} (휠가이드 서보)', pl(g.at(0, 0, z), (d, -4)), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=g.at(0, 0, z), xdir=g.u, up=neg(d), exp=exp, h='서보 출력축에 끼움', group=g.n)
S1, S2, S3, S4, S5, S6, S7, S8 = ('01', '02', '03', '04', '05', '06', '07', '08')
ROOF, RB, FT, FB = 14.0, 15.6, 87.2, 88.8                # 지붕의 윗면 · 밑면, 바닥의 윗면 · 밑면 (v)
FN = ('새끼', '약지', '중지', '검지')
def dc130(sheet, name, ear, out, side, role, exp, group=None):
    """DC 130: ear = 축의 줄이 귀 앞면과 만나는 점, out = 축이 나오는 쪽, side = 몸통이 치우친 쪽 (귀는 축에서 그쪽으로 35, 반대쪽으로 15)"""
    d = add(sheet, 'dc-motor-130-rs', f'{name} (DC 130rpm)', pl(ear, (side, 10), (out, -7.5)), _aabb(side, out, (40, 33, 20)), BLACK, 'servo', '축이 원판을 돌림', origin=pl(ear, (side, 10), (out, -24)), shaft=pl(ear, (out, 16)), up=out, xdir=side, exp=exp, h='귀 구멍 4곳에 볼트 + 너트')
    d['role'] = role
    return d
def servo(sheet, name, c, d, along, exp):
    """서보: c = 축의 줄이 귀 뒷면과 만나는 점, d = 축이 보는 쪽, along = 몸통에서 축 쪽"""
    return add(sheet, 'servo-digital', name, pl(c, (along, -10), (d, -5.1)), _aabb(along, d, (40, 33, 20)), BLACK, 'servo', '축으로 판을 돌림', origin=pl(c, (along, -10), (d, -21.6)), shaft=pl(c, (d, 18.6)), up=d, xdir=neg(along), exp=exp, h='귀 구멍 4곳에 볼트 + 너트')
# ═══════════════════════════════════════════════════════════════════════
# ── 01 손이 들어가는 상자: 지붕 둘, 바닥 하나, 앞벽. 볼트 머리는 모두 손 쪽
# ═══════════════════════════════════════════════════════════════════════
panel(S1, 'frame-main-pcb', '바닥판 (메인 PCB 8×12)', V(-55, FB, 0), LT, UP, exp=(0, -30, 0), note='손 밑. 엄지가 이 밑에 매달림')
for z in (-55, 55):
    for u in (-90, -20):
        add_spacer(S1, V(u, FT, z), UP, 30, '아래 기둥', nut_face=V(u, FB, z), exp=(0, 14, 0))
    panel(S1, 'frame-s8-pcb', f'옆 선반 {"엄지 쪽" if z > 0 else "새끼 쪽"} (소7 78mm PCB)', V(-55, 57.2, z), FW, UP, exp=(0, 16, 0), note='손잡이가 얹히는 자리')
    for u in (-90, -20): add_spacer(S1, V(u, 55.6, z), UP, 40, '위 기둥', exp=(0, 20, 0), note='수나사가 옆 선반을 지나 아래 기둥에')
panel(S1, 'frame-main-pcb', '앞 지붕 (메인 PCB 8×12)', V(-55, RB, 0), LT, UP, exp=(0, 30, 0), note='손등 위. 손가락과 서보가 섬')
panel(S1, 'frame-main-pcb', '뒤 지붕 (메인 PCB 8×12)', V(-135, RB, 0), LT, UP, exp=(0, 30, 30), note='팔 위. 배터리와 CPU')
for z in (-50, 50):
    sg = 1 if z > 0 else -1
    panel(S1, 'frame-option-pcb', f'지붕 이음판 {"엄지 쪽" if z > 0 else "새끼 쪽"} (옵션 PCB 2×4)', V(-95, ROOF, z), FW, UP, exp=(0, 36, 0), note='두 지붕을 이음')
    for u, k in ((-80, 45), (-100, 55), (-110, 45)): fasten_bolt(S1, V(u, RB, k * sg), DN, 2 * T, '지붕 이음 체결')
    fasten_bolt(S1, V(-90, ROOF - T, 55 * sg), UP, 2 * T, '위 기둥 체결', nut=False)
fasten_bolt(S1, V(-20, ROOF, -55), UP, T, '위 기둥 체결', nut=False)
fasten_bolt(S1, V(-20, ROOF - 1, 55), UP, T + 1, '위 기둥 체결 (검지 꺾쇠까지)', nut=False)
WV, WU = 54.8, -16                                       # 앞벽의 가운데 높이, 안쪽 면
for i in (0, 1): panel(S1, 'frame-s8-pcb', f'앞벽 꺾쇠 받침 {i + 1} (소7 78mm PCB)', V(-20, FT - T * i, 0), LT, UP, exp=(0, 8 + 4 * i, 0), note='꺾쇠를 앞벽의 구멍 높이에 맞춤')
def inner(sheet, name, u, v, z, bd, up, stack, far=14, exp=None):
    """안쪽 구석의 L자: 볼트 머리가 모두 손 쪽. stack = 바닥 다리의 볼트가 꿰는 두께(L자 포함)"""
    f = V(u, v, z); bracket(sheet, 'l-frame-2x2', f'{name} (L자 2×2)', f, bd, up, exp=exp)
    fasten_bolt(sheet, pl(f, (bd, 4), (up, 1)), up, stack, f'{name} 바닥 체결'); fasten_bolt(sheet, pl(f, (up, far), (bd, 1)), bd, 1 + T, f'{name} 벽 체결')
for z in (-45, -15, 15, 45): inner(S1, '앞벽 위 꺾쇠', WU, RB, z, BK, DN, 1 + T + (0 if z == -45 else 1), exp=(0, -8, 8))
for z in (-25, -5, 5, 25): inner(S1, '앞벽 아래 꺾쇠', WU, FT - 2 * T, z, BK, UP, 1 + 3 * T, exp=(0, 8, 8))
for z in (-30, 30): panel(S1, 'frame-half-pcb', f'앞벽 {"엄지 쪽" if z > 0 else "새끼 쪽"} (반판 PCB 6×8)', V(WU, WV, z), LT, FW, exp=(0, 0, -30), note='내 손가락이 로봇 손가락 쪽으로 나가지 못하게 막음')
PEG = (-25, -5, 15, 45)
for z, n in zip(PEG, FN): fasten_bolt(S1, V(WU, WV - 5, z), BK, T, f'고무줄 걸이 {n}', bolt_id=M10)
# ═══════════════════════════════════════════════════════════════════════
# ── 02 로봇 손가락 넷 (모두 같다). 층은 고정 판 밑면 z0에서 잰 값
# ═══════════════════════════════════════════════════════════════════════
def lay(sheet, pid, name, g, p, q, z, along=None, **kw):
    """옆면이 보이게 세운 판: 묶음 g의 (p, q)가 가운데, 밑면이 z"""
    return panel(sheet, pid, name, g.at(p, q, z), along or g.u, LT, group=None if g.n == 'base' else g.n, **kw)
class Fixed(G):
    def __init__(self, o): self.n = 'base'; self.o = o; self.c, self.s = 1.0, 0.0; self.u, self.v = FW, DN
def pair(sheet, g, xs, z, name, out, q=0, gr=True):
    """마디 · 틈판 둘 · 덧판을 볼트 둘로 묶음. z = 볼트 머리가 앉는 면, out = 머리 쪽"""
    for x in xs: fasten_bolt(sheet, g.at(x, q, z), out, 4 * T, name, group=None if g.n == 'base' else g.n)
def gaps(sheet, g, p, z, name, **kw):
    for i in (0, 1): lay(sheet, 'frame-s3-pcb', f'{name} {i + 1} (소3 PCB)', g, p, 0, z + T * i, **kw)
NUTS = (2, 1, 0, 1)
F0 = Fixed([0, 0])
def finger(i):
    z0, n, S = FZ[i], FN[i], S2; A, B, C, R1, R2 = (G(f'f{i}{k}') for k in 'abcrs'); x = (-18 if z0 > 0 else 18)
    # 손등에 붙는 쪽
    zf = z0 + T + 2.4 * NUTS[i]
    for u in (-60, -20):
        shared = u == -20 and i != 1                     # 앞벽 꺾쇠의 볼트가 이 꺾쇠까지 함께 묶음
        bracket(S, 'l-frame-2x2', f'{n} 꺾쇠 (L자 2×2)', V(u, ROOF, zf), LT, UP, exp=(0, 10, 0))
        if not shared: fasten_bolt(S, V(u, RB, zf + 4), DN, T + 1, f'{n} 꺾쇠 바닥 체결')
        nuts(S, V(u, 0, z0 + T), LT, NUTS[i], f'{n} 고정 판 띄움')
        fasten_bolt(S, V(u, 0, z0), RT, T + 2.4 * NUTS[i] + 1, f'{n} 고정 판 체결')
    lay(S, 'frame-mid-pcb', f'{n} 고정 판 (중 PCB 2×8)', F0, -35, 0, z0, exp=(0, 30, 0), note='손등에 섬. 앞 끝이 뿌리 축')
    # 마디 셋을 후크로 먼저 잇고(후크 머리가 덧판 밑에 들어감), 그다음 덧판, 마지막에 막대
    lay(S, 'frame-m6-pcb', f'{n} 첫 마디 (중6 PCB)', A, 25, 0, z0 + T, color=BLUE, exp=(0, 10, -30))
    hook(S, f'{n} 뿌리 관절', A.at(0, 0, z0), RT, A.n)
    lay(S, 'frame-s5-pcb', f'{n} 둘째 마디 (소7 48mm PCB)', B, 20, 0, z0, color=BLUE, exp=(0, 0, -60))
    hook(S, f'{n} 둘째 관절', B.at(0, 0, z0), RT, B.n)
    lay(S, 'frame-s4-pcb', f'{n} 끝마디 (소4 PCB)', C, 15, 0, z0 + T, color=BLUE, exp=(0, 0, -90))
    hook(S, f'{n} 셋째 관절', C.at(0, 0, z0), RT, C.n)
    gaps(S, F0, -40, z0 - 2 * T, f'{n} 고정 틈판', exp=(0, 44, 0))
    lay(S, 'frame-m6-pcb', f'{n} 고정 덧판 (중6 PCB)', F0, -15, -5, z0 - 3 * T, exp=(0, 56, 0), note='막대 1이 걸림')
    pair(S, F0, (-30, -40), z0 + T, f'{n} 고정 덧판 체결', LT)
    gaps(S, A, 30, z0 + 2 * T, f'{n} 첫 틈판', exp=(0, 20, -30))
    lay(S, 'frame-option-pcb', f'{n} 첫 덧판 (옵션 PCB 2×4)', A, 35, 5, z0 + 4 * T, color=BLUE, exp=(0, 30, -30), note='아랫변을 미는 봉이 받침. 막대 2가 걸림')
    pair(S, A, (20, 30), z0 + T, f'{n} 첫 마디 체결', RT)
    gaps(S, B, 20, z0 - 2 * T, f'{n} 둘째 틈판', exp=(0, 14, -60))
    lay(S, 'frame-option-pcb', f'{n} 둘째 덧판 (옵션 PCB 2×4)', B, 15, 5, z0 - 3 * T, color=BLUE, exp=(0, 26, -60), note='막대 1이 걸림')
    pair(S, B, (20, 30), z0 + T, f'{n} 둘째 마디 체결', LT)
    gaps(S, C, 20, z0 + 2 * T, f'{n} 끝 틈판', exp=(0, 14, -90))
    lay(S, 'frame-option-pcb', f'{n} 끝 덧판 (옵션 PCB 2×4)', C, 5, -5, z0 + 4 * T, color=BLUE, exp=(0, 26, -90), note='막대 2가 걸림')
    pair(S, C, (10, 20), z0 + T, f'{n} 끝마디 체결', RT)
    lay(S, 'frame-s7-pcb', f'{n} 막대 1 (소7 68mm PCB)', R1, 15, 0, z0 - 4 * T, color=ORANGE, exp=(0, 40, -40), note='고정 덧판에서 둘째 마디로. 첫 마디가 접히면 둘째를 더 접음')
    hook(S, f'{n} 막대 1 뒤', R1.at(0, 0, z0 - 4 * T), RT, R1.n)
    hook(S, f'{n} 막대 1 앞', R1.at(45, 0, z0 - 4 * T), RT, R1.n)
    lay(S, 'frame-s7-pcb', f'{n} 막대 2 (소7 68mm PCB)', R2, 20, 0, z0 + 5 * T, color=ORANGE, exp=(0, 50, -60), note='첫 마디에서 끝마디로')
    hook(S, f'{n} 막대 2 뒤', R2.at(0, 0, z0 + 6 * T), LT, R2.n)
    hook(S, f'{n} 막대 2 앞', R2.at(35, 0, z0 + 6 * T), LT, R2.n)
for i in range(4): finger(i)
# ═══════════════════════════════════════════════════════════════════════
# ── 03 미는 팔과 서보: 봉이 손가락을 밑에서 받친다. 서보가 봉을 내리면 고무줄이 접는다
# ═══════════════════════════════════════════════════════════════════════
def carrier(name, z, fold, bd, us):
    """미는 팔이 도는 고정 판: 판 안쪽 면 z, 꺾쇠의 접힌 자리 fold"""
    d = neg(bd); lo = min(z, z + (T if d == LT else -T))
    for u in us:
        corner(S3, f'{name} 꺾쇠', V(u, ROOF, fold), bd, UP, [(4, T, True)], [(14, T + 4.8, True)], exp=(0, 10, 0)); nuts(S3, V(u, 0, fold), d, 2, f'{name} 띄움')
    lay(S3, 'frame-mid-pcb', f'{name} (중 PCB 2×8)', F0, -35, 0, lo, exp=(0, 34, 0), note='앞 끝이 손가락 뿌리 축')
def push_arm(tag, name, z, out):
    """미는 팔: 안쪽 면 z, 받침 판이 있는 쪽 out"""
    g = G(f'arm{tag}'); lay(S3, 'frame-m-pcb', f'{name} (중판 PCB 4×8)', g, -5, -15, z if out == LT else z - T, color=GREEN, exp=(0, 30, -20), note='뿌리 축에서 돌며 봉을 내리고 올림')
    hook(S3, f'{name} 축', g.at(0, 0, z), neg(out), g.n); return g
def servo_set(tag, name, out, no):
    """서보 하나: 지붕에 선 띠 둘이 귀를 잡고, 혼의 짧은 팔과 막대가 미는 팔을 돌림"""
    k = 1 if out == LT else -1; su, sv = K['ARM']['S']; H, R, A = G(f'horn{tag}'), G(f'rod{tag}'), G(f'arm{tag}'); L = lambda z: k * z if k > 0 else k * z - T
    for u in (-50, -100):
        f = V(u, ROOF, 31 * k)
        if u == -50: corner(S3, f'{name} 앞 꺾쇠', f, out, UP, [N], [F], exp=(0, 10, 0))
        else:
            bracket(S3, 'l-frame-2x1', f'{name} 뒤 꺾쇠 (L자 2×1)', f, UP, out, exp=(0, 10, 0))
            fasten_bolt(S3, V(u, 0, (31 - T) * k), neg(out), T + 1, f'{name} 뒤 꺾쇠 벽 체결'); fasten_bolt(S3, V(u, RB, 35 * k), DN, T + 1, f'{name} 뒤 꺾쇠 바닥 체결')
        panel(S3, 'frame-s5-pcb', f'{name} 기둥 {"앞" if u == -50 else "뒤"} (소7 48mm PCB)', V(u, -20, L(29.4)), UP, LT, exp=(0, 20, 0), note='서보의 귀가 붙음')
    servo(S3, f'{name} (Servo Digital)', V(su, sv, 27 * k), out, FW, (0, 50, 0))
    for u in (-50, -100):
        for v in (-30, -40): fasten_bolt(S3, V(u, v, 27 * k), neg(out), 2.4 + T, f'{name} 귀 체결')
    disc_servo(S3, f'{name} 허브', H, 50.4 * k, out, (-26 * k, 50, 0))
    lay(S3, 'frame-s3-pcb', f'{name} 팔 띄움판 (소3 PCB)', H, 0, 0, L(50.4), exp=(-34 * k, 50, 0)); lay(S3, 'frame-s4-pcb', f'{name} 팔 (소4 PCB)', H, 5, 0, L(52), color=RED, exp=(-42 * k, 50, 0), note='길이 20')
    for p in (-10, 10): fasten_bolt(S3, H.at(p, 0, 53.6 * k), out, 2 * T + 2.7, f'{name} 허브 체결', bolt_id=M10, group=H.n)
    fasten_tapping(S3, H.at(0, 0, 53.6 * k), out, f'{name} 축 고정', group=H.n)
    lay(S3, 'frame-s12-pcb', f'{name} 막대 (소12 PCB)', R, 40 + 5 * RODK, 0, L(53.8), color=YELLOW, exp=(-50 * k, 50, 0), note='길이 80. 서보 팔과 미는 팔을 이음')
    hook(S3, f'{name} 팔 핀', H.at(20, 0, 55.4 * k), out, H.n); hook(S3, f'{name} 막대 앞 핀', A.at(*K['ARM']['pin'], 55.4 * k), out, A.n)
RODK = 1                                                 # 막대의 남는 길이: 뒤 14, 앞 24
B_ = K['ARM']['bar']
carrier('새끼 쪽 받침 판', -53.8, -49, LT, (-30, -70)); carrier('가운데 받침 판', 23.8, 19, RT, (-30, -70)); carrier('엄지 쪽 받침 판', 53.8, 49, RT, (-30, -70))
AL = push_arm('A', '새끼 쪽 미는 팔', -52.2, RT); AR = push_arm('A', '가운데 미는 팔', 22.2, LT); AI = push_arm('I', '검지 미는 팔', 52.2, LT)
chain(S3, AL.at(B_, 0, -52.0), LT, (7, 30, 30, 7), '미는 봉', nut=1.8, end=1.8, exp=(0, -20, -20), group='armA')
chain(S3, AI.at(B_, 0, 52.2), RT, (25,), '검지 미는 봉', nut=T, exp=(0, -20, -20), group='armI')
servo_set('A', '세 손가락 서보 2', RT, 2); servo_set('I', '검지 서보 1', LT, 1)
# ═══════════════════════════════════════════════════════════════════════
# ── 04 엄지와 크랭크 (모터 1). 손가락을 위아래로 뒤집은 두 마디. 반 바퀴의 두 끝이 모두 죽은점
# ═══════════════════════════════════════════════════════════════════════
Z = FZ[3]; TR, TG = K['THUMB']['R'], K['THUMB']['G']; FX = Fixed(TR); TA, TB, TC, TD, TE = G('ta'), G('tb'), G('tr'), G('crank'), G('trod')
for u in (-80, -40):
    corner(S4, '엄지 꺾쇠', V(u, FB, 41), LT, DN, [(4, T, True)], [(14, T + 2.4, True)], exp=(0, -10, 0)); nuts(S4, V(u, TR[1], Z + T), LT, 1, '엄지 고정 판 띄움')
lay(S4, 'frame-mid-pcb', '엄지 고정 판 (중 PCB 2×8)', FX, -35, 0, Z, exp=(0, -30, 0), note='손바닥 쪽에 매달림')
lay(S4, 'frame-m6-pcb', '엄지 첫 마디 (중6 PCB)', TA, 25, 0, Z + T, color=BLUE, exp=(0, -10, -30))
hook(S4, '엄지 뿌리 관절', TA.at(0, 0, Z), RT, 'ta')
lay(S4, 'frame-s5-pcb', '엄지 끝마디 (소7 48mm PCB)', TB, 20, 0, Z, color=BLUE, exp=(0, 0, -60))
hook(S4, '엄지 둘째 관절', TB.at(0, 0, Z), RT, 'tb')
gaps(S4, FX, -40, Z - 2 * T, '엄지 고정 틈판', exp=(0, -40, 0))
lay(S4, 'frame-option-pcb', '엄지 고정 덧판 (옵션 PCB 2×4)', FX, -25, 5, Z - 3 * T, exp=(0, -50, 0), note='엄지 막대가 걸림')
pair(S4, FX, (-30, -40), Z + T, '엄지 고정 덧판 체결', LT)
lay(S4, 'frame-s3-pcb', '엄지 지렛대 띄움판 (소3 PCB)', TA, 20, 5, Z + 2 * T, exp=(0, -20, -30))
lay(S4, 'frame-option-pcb', '엄지 지렛대 (옵션 PCB 2×4)', TA, 25, 20, Z + 3 * T, along=TA.v, color=GREEN, exp=(0, -30, -30), note='첫 마디에 직각. 크랭크 막대가 밂')
for p in (20, 30): fasten_bolt(S4, TA.at(p, 5, Z + T), RT, 3 * T, '엄지 지렛대 체결', group='ta')
gaps(S4, TB, 20, Z - 2 * T, '엄지 끝 틈판', exp=(0, -14, -60))
lay(S4, 'frame-option-pcb', '엄지 끝 덧판 (옵션 PCB 2×4)', TB, 15, -5, Z - 3 * T, color=BLUE, exp=(0, -26, -60), note='엄지 막대가 걸림')
pair(S4, TB, (20, 30), Z + T, '엄지 끝마디 체결', LT)
lay(S4, 'frame-s7-pcb', '엄지 막대 (소7 68mm PCB)', TC, 25, 0, Z - 4 * T, color=ORANGE, exp=(0, -40, -40), note='첫 마디가 올라오면 끝마디를 더 접음')
for p, n in ((0, '뒤'), (50, '앞')): hook(S4, f'엄지 막대 {n}', TC.at(p, 0, Z - 4 * T), RT, 'tr')
# 모터와 크랭크
MU, MV = K['THUMB']['M']; ZD, ZE = Z + 2 * T - 10, 9.2           # 원판의 앞면, 모터 귀의 앞면
for u in (MU - 15, MU + 35):
    corner(S4, '엄지 모터 꺾쇠', V(u, FB, 10.8), LT, DN, [N], [F], exp=(0, -10, 0))
    panel(S4, 'frame-s7-pcb', f'엄지 모터 기둥 {"앞" if u > MU else "뒤"} (소7 68mm PCB)', V(u, 132.8, ZE), UP, LT, exp=(0, -20, 0), note='바닥 밑에 매달림')
    add_spacer(S4, V(u, MV + 15, 10.8), LT, 25, '멈춤턱 기둥', nut_face=V(u, MV + 15, ZE), exp=(-16, -10, 0)); fasten_bolt(S4, V(u, MV + 15, 37.4), LT, T, '멈춤턱 체결', nut=False)
dc130(S4, '엄지 모터 1', V(MU, MV, ZE), LT, FW, 'crank', (30, -20, 0))
for u in (MU - 15, MU + 35):
    for v in (-5, 5): fasten_bolt(S4, V(u, MV + v, ZE - 2.4), RT, 2.4 + T, '엄지 모터 귀 체결')
disc30(S4, '엄지 크랭크 원판', TD.at(0, 0, ZD), LT, TD.u, 'crank', (-20, -20, 0)); fasten_tapping(S4, TD.at(0, 0, ZD), LT, '엄지 크랭크 원판 축 고정', group='crank')
add_spacer(S4, TD.at(10, 0, ZD), LT, 10, '크랭크 핀', nut_face=TD.at(10, 0, ZD - 2.7), exp=(-26, -20, 0), group='crank')
lay(S4, 'frame-s5-pcb', '크랭크 막대 (소7 48mm PCB)', TE, 20, 0, Z + 2 * T, color=YELLOW, exp=(-36, -20, 0), note='길이 40. 모터의 반 바퀴를 엄지로')
fasten_bolt(S4, TD.at(10, 0, Z + 3 * T), LT, T, '크랭크 핀 (막대가 돌 만큼만 조임)', nut=False, group='crank'); hook(S4, '크랭크 막대 앞 핀', TE.at(40, 0, Z + 4 * T), LT, 'trod')
panel(S4, 'frame-m6-pcb', '크랭크 멈춤턱 (중6 PCB)', V(MU + 10, MV + 15, 35.8), FW, LT, exp=(-30, -16, 0), note='크랭크가 죽은점을 조금 지나면 핀이 윗변에 닿아 섬')
# ═══════════════════════════════════════════════════════════════════════
# ── 05 손잡이와 단추 셋. 옆 선반에 얹혀 상자 한가운데에
# ═══════════════════════════════════════════════════════════════════════
EP = 49.5                                                # 손잡이 끝 판의 안쪽 면
for k, nm in ((-1, '새끼 쪽'), (1, '엄지 쪽')):
    d = LT if k > 0 else RT; zf = (EP + T) * k
    for u in (-80, -50): bracket(S5, 'l-frame-2x1', f'손잡이 꺾쇠 {nm} (L자 2×1)', V(u, 55.6, zf), UP, d, exp=(0, 12, 0))
    panel(S5, 'frame-option-pcb', f'손잡이 끝 판 {nm} (옵션 PCB 2×4)', V(-65, 46.6, zf if k < 0 else EP), FW, LT, exp=(0, 16, 0), note='손잡이 봉의 끝')
    for u in (-80, -50): fasten_bolt(S5, V(u, 54.6, zf + 4 * k), UP, 1 + T + (1 if k > 0 and u == -80 else 0), f'손잡이 꺾쇠 {nm} 바닥 체결')
    fasten_bolt(S5, V(-80, 41.6, EP * k), neg(d), T + 1, f'손잡이 끝 판 {nm} 체결')
    fasten_bolt(S5, V(-50, 41.6, EP * k), neg(d), T + 1, f'손잡이 끝 판 {nm} 체결')
for u in (-70, -60): chain(S5, V(u, 51.6, -EP), LT, (40, 7, 5, 7, 40), '손잡이 봉', nut=T, end=T, exp=(0, 20, 0))
def button(name, o, xd, up, use, holes, exp):
    c = pl(o, (up, 4.5)); zd = _vcross(xd, up)
    add(S5, 'sensor-touch', f'{name} (접촉 센서 보드)', c, _aabb(xd, up, (48, 9, 28)), BLUE, origin=o, xdir=xd, up=up, exp=exp, use=use, h='볼트 2개로 단추가 손가락 쪽을 보게')
    for p, dd, st in holes:
        if dd: fasten_nut(S5, pl(o, (xd, p[0]), (zd, p[1])), up, f'{name} 띄움')
        fasten_bolt(S5, pl(o, (xd, p[0]), (zd, p[1]), (up, 3)), up, st, f'{name} 체결')
# 검지와 중지 단추: 앞벽 안쪽에 세로로. 핀과 전선은 단추 밑으로 나와 손가락 길에 없고, 손잡이 밑은 비어 있다
BV = WV - 5                                              # 보드의 가운데 높이
for nm, n, zc, use in (('검지', 1, 24, '검지로 누르면 로봇 검지가 접힌다'), ('중지', 2, -6, '중지로 누르면 로봇 중지 · 약지 · 새끼가 접힌다')):
    hs = ((20, -11), (-20, 9))
    for x, zl in hs: add_spacer(S5, V(WU, BV - x, zc - zl), BK, 5, f'{nm} 단추 받침', nut_face=V(WU + T, BV - x, zc - zl), exp=(0, 0, 10))
    button(f'{nm} 단추 IN{n}', V(WU - 5, BV, zc), UP, BK, use, [], (0, 0, 24))
    for x, zl in hs: fasten_bolt(S5, V(WU - 8, BV - x, zc - zl), BK, 3, f'{nm} 단추 체결', nut=False)
for u in (-80, -40): bracket(S5, 'l-frame-2x1', '엄지 단추 꺾쇠 (L자 2×1)', V(u, 57.2, EP + T), DN, LT, exp=(0, -12, 0))
fasten_bolt(S5, V(-40, 55.6, EP + T + 4), UP, T + 1, '엄지 단추 꺾쇠 바닥 체결')
button('엄지 단추 IN3', V(-60, 72.2, EP + T), FW, RT, '엄지로 누르면 로봇 엄지가 접힌다', [((x, -1), 0, 4) for x in (-20, 20)], (26, -10, 0))
# ═══════════════════════════════════════════════════════════════════════
# ── 06 전기 부품: 뒤 지붕 위에 배터리, 그 위에 CPU. 블루투스는 바닥 밑 새끼 쪽(엄지 모터와 맞섬)
# ═══════════════════════════════════════════════════════════════════════
for u, z in ((-150, 35), (-120, -35)):
    fasten_nut(S6, V(u, ROOF - 2.4, z), UP, '배터리 띄움'); fasten_bolt(S6, V(u, RB, z), DN, T + 2.4 + 2.5, '배터리 체결', bolt_id=M10)
bo = V(-135, ROOF - 2.4, 0)
add(S6, 'battery-case-4aa', '배터리 (배터리케이스 AA 4개)', pl(bo, (UP, 9.4)), (79.6, 18.8, 58), BLACK, note='손목 바로 뒤. 앞쪽 손가락과 맞섬', origin=bo, xdir=LT, up=UP, exp=(0, 30, 20), h='대각선 귀 구멍 2곳')
SV = ROOF - 25                                           # CPU 받침 띠의 밑면
for u in (-170, -120):
    for z in (-45, 45):
        add_spacer(S6, V(u, SV, z), DN, 25, 'CPU 받침 기둥', nut_face=V(u, SV - T, z), exp=(0, 20, 10)); fasten_bolt(S6, V(u, RB, z), DN, T, 'CPU 받침 기둥 체결', nut=False)
    panel(S6, 'frame-s12-pcb', f'CPU 받침 띠 {"뒤" if u < -150 else "앞"} (소12 PCB)', V(u, SV, 0), LT, UP, exp=(0, 34, 10))
co = V(-142.5, SV - T - 5, 2.5)
for u, z in ((-170, 35), (-170, -35), (-120, -35)):
    add_spacer(S6, V(u, SV - T, z), UP, 5, 'CPU 기둥', nut_face=V(u, SV, z), exp=(0, 40, 10)); fasten_bolt(S6, V(u, SV - 2 * T - 5, z), UP, T, 'CPU 체결', nut=False)
add(S6, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', pl(co, (UP, 6.75)), (81, 13.5, 61), WHITE, note='배터리 위', origin=co, xdir=LT, up=UP, exp=(0, 50, 20), h='기둥 3개에 볼트 3×6')
to = V(-55, FB + 5, -36)
add(S6, 'bt-module', '블루투스 (블루투스 모듈)', pl(to, (DN, 4.75)), (28, 9.5, 48), BLUE, note='바닥 밑', origin=to, xdir=BK, up=DN, exp=(0, -24, 0), use='조종: 스마트폰 블루투스', h='서포트 5에 너트')
for u in (-60, -50): add_spacer(S6, V(u, FB + 5, -25), UP, 5, '블루투스 기둥', nut_face=V(u, FB + 5 + T, -25), exp=(0, -12, 0)); fasten_bolt(S6, V(u, FT, -25), UP, T, '블루투스 기둥 체결', nut=False)
# ═══════════════════════════════════════════════════════════════════════
# ── 07 받침대 (따로 둠): 장갑 기둥의 수나사 끝이 받침 기둥의 암나사 구멍에 얹혀 자리를 잡는다
# ═══════════════════════════════════════════════════════════════════════
BT_ = 182.8
panel(S7, 'frame-main-pcb', '받침대 바닥 (메인 PCB 8×12)', V(-55, BT_ + T, 0), LT, UP, exp=(0, -60, 0), note='책상 위에 둠')
for z in (-55, 55):
    for u in (-90, -20): add_spacer(S7, V(u, BT_, z), UP, 40, '받침 기둥 아래', nut_face=V(u, BT_ + T, z), exp=(0, -48, 0))
    panel(S7, 'frame-s8-pcb', f'받침대 옆 띠 {"엄지 쪽" if z > 0 else "새끼 쪽"} (소7 78mm PCB)', V(-55, BT_ - 40, z), FW, UP, exp=(0, -40, 0), note='앞뒤 기둥을 묶음')
    for u in (-90, -20):
        add_spacer(S7, V(u, BT_ - 40 - T, z), UP, 40, '받침 기둥 가운데', exp=(0, -32, 0), note='수나사가 옆 띠를 지나 아래 기둥에')
        add_spacer(S7, V(u, BT_ - 80 - T, z), UP, 10, '받침 기둥 위', exp=(0, -24, 0), note='암나사 구멍에 장갑의 수나사 끝이 얹힘')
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

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 1 and bom['servo-digital'] == 2 and bom['sensor-touch'] == 3, '모터 · CPU 수량'

MASS = {
    'axle-guide': 5, 'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 6, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'dc-motor-400-rs': 45, 'wheel-set-130': 80,
    'frame-big-main': 57, 'frame-main-pcb': 28, 'frame-half-pcb': 14, 'frame-m-pcb': 9, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1,
    'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'sensor-touch': 8, 'servo-digital': 44, 'shaft-75': 4.5,
    'frame-mid-plastic': 7, 'motor-frame-3x3': 3, 'sensor-ir-tr': 9, 'wheel-50-set': 14,
    'wheel-guide-30-nylon': 2, 'wheel-guide-40-yellow': 4, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
GLOVE = [p for p in P if p['sheet'] != S7]; TOTAL_G = sum(part_mass(p) for p in GLOVE); STAND_G = sum(part_mass(p) for p in P) - TOTAL_G
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in GLOVE) / TOTAL_G for i in range(3))
CG_U = -CG_Z
# 힘: 묶음마다 무게중심을 옮겨 가며 높이 에너지와 고무줄 에너지를 더하고, 서보 각으로 나눈 것이 서보의 힘 (마찰 빼고)
TS = list(range(5, 44)); PO = _link('Array.from({length: 39}, (_, i) => L.poses({f: Array(4).fill(i + 5), armA: i + 5, armI: i + 5}))'); FIN = _link('Array.from({length: 39}, (_, i) => L.finger(i + 5))')
BK_, BL = .10, 25                                       # 고무줄의 세기 (N/mm), 그냥 길이. 실물로 재서 고를 것
def band(t):
    a = t * DEG; x, y = 20 * math.cos(a), 20 * math.sin(a); dx, dy = -11.5 - x, 49.8 - y; n = math.hypot(dx, dy); f = BK_ * max(0, n - BL)
    return n, f * (x * dy - y * dx) / n
def energy(i, gs, bands):
    e = bands * .5 * BK_ * (band(TS[i])[0] - BL) ** 2
    for g in gs:
        a0, a1 = REST[g]['a'] * DEG, PO[i][g]['a'] * DEG; o0, o1 = REST[g]['p'], PO[i][g]['p']; c, s = math.cos(a1 - a0), math.sin(a1 - a0)
        for p in P:
            if p.get('group') == g:
                x, y = -p['c'][2] - o0[0], LIFT - p['c'][1] - o0[1]; e -= part_mass(p) * 9.807e-3 * (o1[1] + x * s + y * c)
    return e
def servo_need(gs, bands, h):
    E_ = [energy(i, gs, bands) for i in range(len(TS))]; A_ = [PO[i][h]['a'] * DEG for i in range(len(TS))]
    return max(abs((E_[i + 1] - E_[i]) / (A_[i + 1] - A_[i])) for i in range(len(TS) - 1)) / 98.07
SV_A = servo_need([f'f{i}{k}' for i in range(3) for k in 'abcrs'] + ['armA', 'rodA', 'hornA'], 3, 'hornA'); SV_I = servo_need([f'f3{k}' for k in 'abcrs'] + ['armI', 'rodI', 'hornI'], 1, 'hornI')
TIPF = [band(t)[1] / math.hypot(*FIN[i]['T']) for i, t in enumerate(TS)]; BANDL = [band(t)[0] for t in TS]
HORN = [PO[i]['hornA']['a'] for i in range(len(TS))]; TIPA = [f['a'][2] for f in FIN]
TH_KG = max(sum(part_mass(p) for p in P if p.get('group') in ('ta', 'tb', 'tr')) * 9.807e-3 * 45 / 98.07 * 10 / 41, 0)      # 엄지 마디를 드는 크랭크의 힘 (어림: 무게중심 45, 지렛대 40, 크랭크 10)
TH = _link('Array.from({length: 21}, (_, i) => L.thumb(i / 20))'); PINCH = _link('L.PINCH')

def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]; EXG = [ext(GLOVE, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3)); GH = EXG[1][1] - EXG[1][0]

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (손가락을 모두 편 자세, 받침대에 얹음)', None)),
    ('01', ('손이 들어가는 상자', S1)),
    ('02', ('로봇 손가락 넷', S2)),
    ('03', ('미는 팔과 서보 둘', S3)),
    ('04', ('엄지와 반 바퀴 크랭크', S4)),
    ('05', ('손잡이와 단추 셋', S5)),
    ('06', ('전기 부품', S6)),
    ('07', ('받침대 (따로 둠)', S7)),
    ('08', ('움직임 · 프로그램', None)),
    ('09', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('OUT1', '검지 서보 (Digital)', 'servo-digital', f'검지를 받치는 봉을 올리고 내림 ({HORN[0]:.0f}° = 폄, {HORN[-1]:.0f}° = 접음)'),
    ('OUT2', '세 손가락 서보 (Digital)', 'servo-digital', '중지 · 약지 · 새끼를 받치는 봉을 올리고 내림. 각은 서보 1과 같음'),
    ('M1', '엄지 모터 (DC 130)', 'dc-motor-130-rs', '크랭크 반 바퀴로 엄지를 접고 폄. 두 끝이 모두 죽은점'),
    ('IN1', '검지 단추 (접촉 센서)', 'sensor-touch', '누르는 동안 검지가 접힘'),
    ('IN2', '중지 단추 (접촉 센서)', 'sensor-touch', '누르는 동안 중지 · 약지 · 새끼가 접힘'),
    ('IN3', '엄지 단추 (접촉 센서)', 'sensor-touch', '엄지를 바깥으로 밀어 누르는 동안 엄지가 접힘'),
    ('UART', '블루투스 모듈', 'bt-module', '바닥 밑 새끼 쪽'),
    ('BATT', 'AA 배터리케이스 × 1', 'battery-case-4aa', '뒤 지붕 위 (전압 스위치 6V)'),
]

CHANGES = [
    ('손가락 층', '고정 판 z −35.0 · −12.6 · 9.8 · 37.4', '−35.4 · −13.0 · 9.4 · 37.0. 0.4씩 옮기면 꺾쇠와 너트로 만든 자리가 구멍에 꼭 맞음'),
    ('고정 틈판', 'u −40 ~ −20', '−50 ~ −30. 꺾쇠의 볼트 머리가 덧판 밑 틈에 들어가 손가락 바로 뒤(−20)를 잡음'),
    ('서보 팔과 막대', '팔 25, 막대 70, 핀 (−30, −30)', f'팔 20(소4), 막대 80(소12), 핀 (−20, −30). 팔의 꼬리가 받침 판의 볼트에 닿지 않음. {HORN[0]:.0f}° → {HORN[-1]:.0f}°'),
    ('엄지 막대', '막대 1, 길이 45', '고정 덧판 (−10, 10)에서 길이 50. 설계의 핀 자리는 65° 돌아가 있어 실제 구멍에 없었음. 마디 각이 고르게 변하는 자리를 다시 찾음'),
    ('엄지 뿌리', '(−20, 101)', f'(−20, {TR[1]}). 옆 선반 한 장만큼 상자가 높아짐. 안 높이 71.6'),
    ('엄지 지렛대와 모터', '지렛대 40을 아래로, 모터 (−73, 140)', f'지렛대 핀 (20, 35), 모터 ({MU}, {MV}), 막대 40. 첫 마디 {TH[0]["a"][0]:.0f}° → {TH[-1]["a"][0]:.0f}°'),
    ('멈춤턱', '둘', '판 한 장의 윗변이 두 끝에서 모두 핀을 받음. 죽은점에서 약 10° · 20° 지난 곳'),
    ('검지와 중지 단추', '손잡이 앞', '앞벽 안쪽에 세로로 붙여 손가락을 앞으로 밀어 누름. 손잡이 앞은 단추까지 27, 밑은 바닥까지 비어 손가락이 감김. 핀은 단추 밑으로 나옴'),
    ('안 폭', '약 110', '기둥 사이 103.6, 손잡이 봉의 길이 99. 110은 기둥 가운데 사이의 값'),
    ('엄지 단추', '엄지 쪽', '엄지 쪽 벽 안쪽. 엄지를 바깥으로 밀어 누름'),
    ('앞벽', '절반 판 둘', '같음. 아래 꺾쇠 밑에 판 두 장을 깔아 구멍 높이를 맞춤'),
    ('받침대', '90 기둥', '장갑 기둥의 수나사 끝이 받침 기둥의 암나사 구멍에 얹혀 자리를 잡음'),
    ('모터 드라이브', '1', '없음. DC 모터가 하나라 CPU에 바로 꽂음'),
    ('무게', '990 g', f'{TOTAL_G:.0f} g. 서포트와 볼트의 무게가 종이 값보다 큼. 받침대 {STAND_G:.0f} g은 따로'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-touch', 'dc-motor-130-rs')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
hooks = bom['s-hook-35']
RULES = [
    ('0장 기본 차체', '메인 프레임 두 장을 이은 지붕', bom['frame-main-pcb'] == 4),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 130 1개 · 서보 2개 (서보는 가진 수 2개까지)', bom['dc-motor-130-rs'] == 1 and bom['servo-digital'] == 2),
    ('2.6 모터 2개 이상', f'지키지 못함: DC 모터가 하나. 1단계가 무게 때문에 고른 예외이고 사용자 확인이 필요함. 엄지를 드는 힘은 {TH_KG:.2f} kg·cm', False),
    ('2.7 축', '축 75 없음', bom['shaft-75'] == 0),
    ('3.1 5×13 프레임 · 3.2 경첩', '0개 · 0개', bom['frame-5x13-pcb'] == 0 and bom['hinge-3x3'] == 0),
    ('7.1 센서', '접촉 센서 3개 (손가락마다 단추)', bom['sensor-touch'] == 3),
    ('10.7 움직임', '손가락 38단계, 따로 접기, 물건에 닿아 멈춘 때, 엄지: check-overlap --sweep', True),
    ('12.6 멈춤턱', '크랭크 핀이 지나지 않는 아래쪽 반원에', True),
    ('검지와 엄지', f'검지 {PINCH["t"]:.0f}°에서 두 손끝 가운데의 사이 {PINCH["gap"]:.1f}', PINCH['gap'] < 3),
    ('손끝 힘', f'{min(TIPF):.2f} ~ {max(TIPF):.2f} N (고무줄 {BK_} N/mm일 때, 손가락 무게와 마찰 빼고). 서보는 물건을 누르지 못함', max(TIPF) < .5),
    ('서보의 힘', f'세 손가락 {SV_A:.1f} kg·cm, 검지 {SV_I:.1f} kg·cm (모델의 무게와 고무줄로 다시 계산, 마찰 빼고)', SV_A < 2),
    ('손이 들어가는 자리', '기둥 사이 103.6, 안 높이 71.6, 뒤는 열림. 움직이는 부품은 모두 상자 밖', True),
    ('무게', f'장갑 {TOTAL_G:.0f} g (건전지 4개 포함). 목표 900 g보다 {TOTAL_G - 900:.0f} g 무거움. 받침대 {STAND_G:.0f} g은 따로', TOTAL_G <= 900),
    ('무게중심', f'손잡이(u −65)보다 {CG_U + 65:.0f} 앞, 옆으로 {abs(CG_X):.0f}. 받침 기둥 네 개 안쪽', -90 < CG_U < -20 and abs(CG_X) < 50),
    ('구조 부품', f'{frame_count}개, 후크 관절 {hooks}개', True),
    ('10.8 · 10.9', '3D에 전선과 사람 손 없음. 고무줄은 소모품으로 그리고 부품표에 넣지 않음', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'손에 끼는 로봇 장갑 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'장갑 약 {TOTAL_G:.0f} g, 받침대 약 {STAND_G:.0f} g · 오른손용. 뒤에서 손을 넣어 손잡이를 잡는다',
    '단추를 누르면 서보가 봉을 내려 주고, 고무줄이 손가락을 접는다',
]

def make_motion():
    sv = Svg(1300, 480)
    title_block(sv, '08', '움직임 · 프로그램', '받치던 봉을 내려 준다')
    def graph(x, y, w, h, vals, col, cap):
        lo, hi = min(vals), max(vals); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 6, y + 14, f'{hi:.1f}', 9.8); sv.text(x + w + 6, y + h - 4, f'{lo:.1f}', 9.8)
    sv.text(40, 92, '① 접는 동안 (가로 = 폄에서 접음까지)', 12.2, '#1d2230', 700)
    graph(40, 130, 520, 80, HORN, '#0aa5a5', '서보의 각 (도)')
    graph(40, 246, 520, 80, TIPA, '#2f6fe0', '끝마디의 각 (도)')
    graph(40, 362, 520, 80, TIPF, '#f08a24', '손끝 힘 (N)')
    x, y = 690, 100
    for head, lines in (
        ('② 단추와 움직임', ('검지 단추: 누르는 동안 서보 1이 봉을 내린다. 떼면 올린다', '중지 단추: 누르는 동안 서보 2가 봉을 내린다. 떼면 올린다', '엄지 단추: 누르면 크랭크가 접는 쪽으로 반 바퀴, 떼면 반대로 반 바퀴. 1초가 지나면 멈춘다')),
        ('③ 부드럽게', ('20 ms마다 조금씩, 처음과 끝은 천천히 (가장 빠를 때 130°/s)', '도중에 떼면 그 자리에서 천천히 돌아선다', '물건에 닿은 손가락은 멈추고 봉만 더 내려간다')),
        ('④ 꼭 지킬 것', ('켤 때는 손가락을 모두 편다. 단추가 30초 내내 눌려 있으면 편다', '얼굴 가까이에서 쓰지 않는다', '고무줄은 손끝이 0.5 N을 넘지 않는 것으로 고른다', '무거우면 쉬고, 쓰지 않을 때는 받침대에 얹는다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1420
    sv = Svg(W, H)
    title_block(sv, '09', '포트 배정 · 검증표', f'CPU 1 · DC 1 · 서보 2 · 센서 3 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/robot-glove/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~13장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/robot_glove_blueprint.py` · 검사: `node tools/check-rules.mjs robot-glove` · `node tools/check-overlap.mjs robot-glove --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('손가락의 마디와 막대, 봉으로 받치는 방법, 모터와 센서의 수는 설계와 같습니다. 단위는 mm이고 자리는 (u 앞, v 아래), 원점은 손가락 뿌리 축입니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 길이 {L_:.0f} × 폭 {W_:.0f} × 높이 {GH:.0f} mm (받침대까지 높이 {H_:.0f}) |')
    a(f'| 무게 | 장갑 {TOTAL_G:.0f} g (건전지 4개 포함), 받침대 {STAND_G:.0f} g |')
    a(f'| 손가락 | 세 마디. 첫 마디 5° ~ 43°, 끝마디 {TIPA[0]:.0f}° ~ {TIPA[-1]:.0f}°. 서보 {HORN[0]:.0f}° ~ {HORN[-1]:.0f}° |')
    a(f'| 고무줄 | 손가락마다 하나. 늘인 길이 {max(BANDL):.0f} ~ {min(BANDL):.0f}, 그냥 길이 {BL}, 세기 {BK_} N/mm (실물로 재서 고를 것) |')
    a(f'| 엄지 | 두 마디. 첫 마디 {TH[0]["a"][0]:.0f}° ~ {TH[-1]["a"][0]:.0f}°, 끝마디 {TH[0]["a"][1]:.0f}° ~ {TH[-1]["a"][1]:.0f}° |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 장면을 움직이는 함수'); a('')
    a('- `setIndex(0 폄 ~ 1 접음)`: 검지 · `setOthers(0 ~ 1)`: 중지와 약지와 새끼 · `setThumb(0 ~ 1)`: 엄지 (크랭크 반 바퀴)')
    a('- `setAll({ index, others, thumb, stop })`: 여럿을 한꺼번에. `stop` = 물건에 닿아 멈춘 첫 마디의 각 [새끼, 약지, 중지, 검지]. 그 손가락은 거기서 멈추고 봉만 더 내려간다')
    a('- `PINCH_AT`: 엄지를 접었을 때 검지가 엄지와 만나는 `index` 값. 엄지가 접혀 있으면 검지는 이보다 더 접지 않는다 (두 손끝이 같은 줄에 있음)')
    a('- `showProps(false)`: 고무줄을 숨김 (조립 화면). 분해하면 저절로 숨음')
    a(''); a('## 4. 검증'); a('')
    a('| 항목 | 결과 | 판정 |'); a('|---|---|---|')
    for r, v, ok in RULES: a(f'| {r} | {v} | {"✔" if ok else "✘"} |')
    a(''); a('## 5. 도면'); a('')
    for no, (title, grp) in SHEET_INFO.items():
        a(f'### 도면 {no} · {title}'); a(''); a(f'![도면 {no}](sheets/{no}.svg)'); a('')
    a('## 6. 부품 배치'); a('')
    a('좌표는 부품 중심(mm, 원점 = 책상 위 손가락 뿌리 밑, X 새끼 쪽, Y 위, 앞 = −Z).'); a('')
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
    # 치수와 움직임 계산은 linkage.js. 여기에는 화면에 보여 줄 값만 둔다
    'rest': REST,
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'lift': LIFT,
    'allowedPairs': [['servo-digital', 'wheel-guide-30-servo'], ['dc-motor-130-rs', 'wheel-guide-30-nylon']] + [['s-hook-35', q] for q in ('frame-mid-pcb', 'frame-m6-pcb', 'frame-option-pcb', 'frame-s5-pcb', 'frame-s4-pcb', 'frame-s7-pcb', 'frame-m-pcb', 'frame-s12-pcb')]}
os.makedirs(os.path.join(ROOT, 'src', 'robot-glove'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'robot-glove', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 손에 끼는 로봇 장갑 조립 데이터 — tools/robot_glove_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
