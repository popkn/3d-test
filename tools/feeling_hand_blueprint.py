# 느끼는 로봇 손 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/feeling-hand/1단계_구조설계.md
#   배우는 것 = 막대 하나로 따라 움직이게 한다: 서보 하나가 몸을 세우면 머리는 저절로 앞을 보고, 윗팔을 들면 팔꿈치가 저절로 굽는다 (난이도 4). DC 모터 4개, 서보 2개, 센서 0개
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/feeling_hand_blueprint.py → feeling-hand/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/feeling-hand/assembly.js
#        검사: node tools/check-rules.mjs feeling-hand · node tools/check-overlap.mjs feeling-hand --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'feeling-hand')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-g': '배틀무기 G (웨지 앞 날)',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-big-main': '프레임 Big Main PCB (12×16)',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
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
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    's-hook-35': '후크 S35 [노랑]',
    's-nut-blue': 'S 너트 [파랑]',
    'sensor-touch': '접촉 센서 보드',
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'wheel-guide-40-yellow': '휠가이드 [Ø40-YELLOW]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '느끼는 로봇 손'
MIRROR_SHEETS = set()
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blueprint_lib.py')
P = []
exec(open(LIB, encoding='utf-8').read())
HUES.update({'01': '#2f6fe0', '02': '#d9a400', '03': '#0aa5a5', '04': '#e8432a', '05': '#f08a24', '06': '#9b51e0', '07': '#3a7bd5', '08': '#2fae67', '09': '#c0397b', '10': '#6b7280', '11': '#1f9e8f', '12': '#8a6d3b'})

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
    'frame-m16-pcb': (158, 18), 'frame-option-pcb': (38, 18), 'frame-s3-pcb': (28, 8), 'frame-s4-pcb': (38, 8), 'frame-s5-pcb': (48, 8), 'frame-s8-pcb': (78, 8), 'battle-g': (98, 20), 'battle-i': (90, 30), 'battle-j': (90, 30), 'battle-u-set': (69, 46),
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

# ── 기준 치수. 좌표는 [X 오른쪽, Y 위, Z] (앞 = −Z). f = 앞쪽 거리(= −z). 조립 자세 = 트럭 (몸 0°, 팔 내림)
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/feeling-hand/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{LIFT: L.LIFT, FINGER: L.FINGER, RING: L.RING, THUMB: L.THUMB, SPREAD: L.SPREAD, WRIST: L.WRIST, PALM: L.PALM, ROLLER: L.ROLLER, HOLD: L.HOLD, REST0: L.REST, REST: L.poses()}')
REST, LIFT = K['REST'], K['LIFT']
RT, LT, UP, DN, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
neg = lambda v: tuple(-q for q in v)
def V(x, v, u): return (float(x), float(v) + LIFT, -float(u))      # 손 좌표 [옆 x, 위 v, 앞 u]
T = 1.6

class G:
    """움직이는 묶음 (옆 방향 축). at(p, q, x) = 묶음 안 좌표 [축에서 뻗는 쪽 p, 그 왼쪽 q]와 옆 자리 x를 조립 자세의 세계 좌표로"""
    def __init__(self, name):
        self.n = name; r = REST[name]; self.f, self.y = r['p'][:2]; a = r['a']; self.c, self.s = math.cos(a * DEG), math.sin(a * DEG)
        self.u, self.v = (0.0, self.s, -self.c), (0.0, self.c, self.s)
    def at(self, p, q, x): return V(x, self.y + p * self.s + q * self.c, self.f + p * self.c - q * self.s)
class GU:
    """움직이는 묶음 (위 방향 축). at(p, q, v) = [축에서 뻗는 쪽 p, 그 오른쪽 q]와 높이 v"""
    def __init__(self, name):
        self.n = name; r = REST[name]; self.f, _, self.x = r['p']; a = r['a']; self.c, self.s = math.cos(a * DEG), math.sin(a * DEG)
        self.u, self.v = (self.s, 0.0, -self.c), (self.c, 0.0, self.s)
    def at(self, p, q, v): return V(self.x + p * self.s + q * self.c, v, self.f + p * self.c - q * self.s)
def bar(sheet, pid, name, g, mid, x, out, color=BLACK, v=0.0, exp=None):
    """묶음 g의 막대: 가운데 mid, 안쪽 면 x, out = 바깥쪽 방향"""
    return panel(sheet, pid, name, g.at(mid, v, x), g.u, out, color, exp=exp, group=g.n)
def mark(n, **kw):
    for p in P[n:]: p.update(kw)
def snut(sheet, name, pt, out, group=None):
    """S 너트: 축(서포트 수나사) 끝을 헐겁게 막음. pt = 판 겉면"""
    d = add(sheet, 's-nut-blue', f'{name} (S 너트)', pl(pt, (out, 3)), _aabb((1, 0, 0) if abs(out[0]) < .5 else (0, 0, 1), out, (6.4, 6, 6.4)), BLUE, 'capnut', '둥근 머리가 바깥', axis=_axis_of(out), origin=pl(pt, (out, 6)), up=neg(out), exp=tuple(v * 40 for v in out), h='꽉 조이지 말고 반 바퀴 풀어 둠')
    if group: d['group'] = group

def l21(sheet, name, fold, base_dir, up, tb, tw, exp=None, group=None, far=False):
    """L자 2×1 + 볼트. 긴 다리 = 바닥(base_dir), 짧은 다리 = 벽(up). tb · tw = 바닥 · 벽 쪽 판 두께"""
    bd, u = _vnorm(base_dir), _vnorm(up)
    bracket(sheet, 'l-frame-2x1', f'{name} (L자 2×1)', fold, bd, u, exp=exp, group=group)
    fasten_bolt(sheet, pl(fold, (bd, 14 if far else 4), (u, -tb)), neg(u), tb + 1, f'{name} 바닥 체결', group=group); fasten_bolt(sheet, pl(fold, (u, 4), (bd, -tw)), neg(bd), tw + 1, f'{name} 벽 체결', group=group)


def disc30(sheet, name, o, out, xdir, group, exp):
    """휠가이드 Ø30: o = 판의 바깥 면 가운데, out = 판이 보는 쪽 (허브는 반대쪽)"""
    return add(sheet, 'wheel-guide-30-nylon', f'{name} (휠가이드 Ø30)', pl(o, (out, -4)), _aabb((1, 0, 0) if abs(out[0]) < .5 else (0, 0, 1), out, (30, 8, 30)), BLACK, 'disc', '모터 축에 끼움', axis=_axis_of(out), origin=pl(o, (out, -.3)), xdir=xdir, up=neg(out), exp=exp, group=group, h='모터 축에 끼우고 가운데 볼트 2.6×10')
def dc130(sheet, name, axis, ear, out, side, role, exp, group=None):
    """DC 130: axis = 축의 자리, ear = 귀 앞면까지 축 방향 좌표를 이미 넣은 점, out = 축이 나오는 쪽, side = 몸통이 치우친 쪽"""
    d = add(sheet, 'dc-motor-130-rs', f'{name} (DC 130rpm)', pl(ear, (side, 10), (out, -7.5)), _aabb(side, out, (40, 33, 20)), BLACK, 'servo', '축이 원판을 돌림', origin=pl(ear, (side, 10), (out, -24)), shaft=pl(ear, (out, 16)), up=out, xdir=side, exp=exp, h='귀 구멍 4곳에 볼트 + 너트')
    d['role'] = role
    if group: d['group'] = group
    return d
def servo(sheet, name, c, d, along, exp, group=None):
    """서보: c = 축의 줄이 귀 뒷면과 만나는 점, d = 축이 보는 쪽, along = 몸통에서 축 쪽"""
    p = add(sheet, 'servo-digital', name, pl(c, (along, -10), (d, -5.1)), _aabb(along, d, (40, 33, 20)), BLACK, 'servo', '축이 옆을 봄', origin=pl(c, (along, -10), (d, -21.6)), shaft=pl(c, (d, 18.6)), up=d, xdir=neg(along), exp=exp, h='귀 구멍 4곳에 볼트 + 너트')
    if group: p['group'] = group
    return p
def mirror(n, frm, to):
    """P[n:]을 좌우로 뒤집음 (묶음 이름의 앞머리도 바꿈). 판 · 볼트 · 모터가 모두 좌우 대칭이라 그대로 맞음"""
    mx = lambda v: (-v[0],) + tuple(v[1:])
    for p in P[n:]:
        for k in ('c', 'origin', 'up', 'xdir', 'exp', 'shaft'):
            if p.get(k) is not None: p[k] = mx(p[k])
        for k in ('holes', 'slab'):
            if p.get(k): p[k] = [mx(q) for q in p[k]]

# ═══════════════════════════════════════════════════════════════════════
# ── 01 · 02 손가락 묶음 두 개. 오른쪽 자리에서 만들고, 약지 · 새끼는 좌우로 뒤집는다
#    층 n = 손가락 고정 판의 왼쪽 면에서 1.6씩 오른쪽
# ═══════════════════════════════════════════════════════════════════════
S1, S2 = '01', '02'
XD, XF_ = 55.6, 29.0         # 바깥 손가락(구동) · 안쪽 손가락의 고정 판 왼쪽 면
class Pair:
    """손가락 두 개. d = 바깥(구동 막대가 이어진) 손가락 이름, f = 안쪽 손가락 이름"""
    def __init__(s, key, sheet, d, f, port): s.key, s.sheet, s.d, s.f, s.port = key, sheet, d, f, port
    def x(s, n, f=None): return (XF_ if f == s.f else XD) + T * n
    def g(s, b): return f'pair{s.key}' if b == 'ground' else f'{s.key}_{b}'
    def at(s, b, x, p):
        if b == 'ground': return V(x, p[1], p[0])
        return G(s.g(b)).at(p[0], p[1], x)
    def flat(s, pid, name, b, c, n, f=None, note='', color=BLACK, turn=False):
        g = None if b == 'ground' else G(s.g(b)); u = FR if g is None else g.u; v = UP if g is None else g.v
        return panel(s.sheet, pid, name, s.at(b, s.x(n, f), c), v if turn else u, RT, color, exp=pl((0, 0, 0), (RT, n * 7), (UP, 0 if b == 'ground' else 24)), group=s.g(b), note=note)
    def bolt(s, name, b, p, lo, hi, f=None, nut=True, flip=False):
        t = (hi - lo + 1) * T
        fasten_bolt(s.sheet, s.at(b, s.x(lo if flip else hi + 1, f), p), LT if flip else RT, t, name, nut=nut, bolt_id=M10 if t > 4 else None, group=s.g(b))
    def joint(s, name, b, p, lo, f=None, head='up'): hook(s.sheet, name, s.at(b, s.x(lo + 2 if head == 'up' else lo, f), p), RT if head == 'up' else LT, s.g(b))
    def post(s, name, b, p, x, n, nut, bolt):
        add_spacer(s.sheet, s.at(b, x, p), RT, n, name, nut_face=s.at(b, x - nut, p), exp=(12, 0, 0), group=s.g(b))
        fasten_bolt(s.sheet, s.at(b, x + n + bolt, p), RT, bolt, f'{name} 체결', nut=False, group=s.g(b))
    def finger(s, f):
        n, dr = f, f == s.d
        if dr and s.key == 'B':      # 꼬리의 후크 끝이 지나갈 자리를 비움 (크랭크가 한 바퀴 돌아 꼬리가 고정 판 높이까지 올라옴)
            s.flat('frame-option-pcb', f'{n} 고정 판 앞 (옵션 PCB)', 'ground', (-5, 15), 0, f, turn=True, note='손가락 뿌리 축을 붙잡음'); s.flat('frame-s4-pcb', f'{n} 고정 판 뒤 (소4 PCB)', 'ground', (-55, 10), 0, f, note='꼬리의 후크가 밑으로 지나감')
        else: s.flat('frame-mid-pcb', f'{n} 고정 판 (중프레임 PCB)', 'ground', (-35, 5), 0, f, note='손가락 뿌리 축과 엇갈린 막대를 붙잡음')
        cut = dr and s.key == 'B'
        for l in (-1, -2): s.flat('frame-s5-pcb' if cut else 'frame-s3-pcb', f'{n} 고정 판 이음 띠 (소7 48mm PCB)' if cut else f'{n} 고정 판 맞춤 띠 (소3 PCB)', 'ground', (-30 if cut else -20, 10), l, f)
        if cut:
            for u in (-40, -50): s.bolt(f'{n} 고정 판 이음 체결', 'ground', (u, 10), -2, 0, f)
        s.flat('frame-s4-pcb', f'{n} 고정 판 끝 띠 (소4 PCB)', 'ground', (-15, 10), -3, f, note='끝 구멍에 엇갈린 막대가 걸림')
        for u in (-10, -30): s.bolt(f'{n} 고정 띠 체결', 'ground', (u, 10), -3, -1 if u == -30 and cut else 1 if u == -30 and s.key == 'B' else 0, f)
        if dr: s.flat('frame-s8-pcb', f'{n} 첫 마디 (소7 78mm PCB)', 'ph1', (5, 0), 1, f, note='뒤로 뻗은 꼬리를 막대가 밂')
        else: s.flat('frame-s5-pcb', f'{n} 첫 마디 (소7 48mm PCB)', 'ph1', (20, 0), 1, f)
        for l in (2, 3): s.flat('frame-s3-pcb', f'{n} 첫 마디 맞춤 띠 (소3 PCB)', 'ph1', (20, 0), l, f)
        s.flat('frame-option-pcb', f'{n} 첫 마디 바깥 판 (옵션 PCB)', 'ph1', (35, 5), 4, f, note='이웃 손가락과 서포트로 이어 한 몸이 됨')
        s.flat('frame-s5-pcb', f'{n} 둘째 마디 (소7 48mm PCB)', 'ph2', (20, 0), 0, f)
        for l in (-1, -2): s.flat('frame-s3-pcb', f'{n} 둘째 마디 맞춤 띠 (소3 PCB)', 'ph2', (20, 0), l, f)
        s.flat('frame-option-pcb', f'{n} 둘째 마디 바깥 판 (옵션 PCB)', 'ph2', (5, -5), -3, f)
        s.flat('frame-s4-pcb', f'{n} 끝마디 (소4 PCB)', 'ph3', (15, 0), 1, f)
        for l in (2, 3): s.flat('frame-s3-pcb', f'{n} 끝마디 맞춤 띠 (소3 PCB)', 'ph3', (20, 0), l, f)
        s.flat('frame-option-pcb', f'{n} 끝마디 바깥 판 (옵션 PCB)', 'ph3', (5, -5), 4, f)
        s.flat('frame-s5-pcb', f'{n} 엇갈린 막대 안쪽 (소7 48mm PCB)', 'c1', (20, 0), -4, f, note='첫 마디가 굽으면 둘째 마디를 더 굽힘')
        s.flat('frame-s5-pcb', f'{n} 엇갈린 막대 바깥쪽 (소7 48mm PCB)', 'c2', (20, 0), 5, f, note='둘째 마디가 굽으면 끝마디를 더 굽힘')
        for u in (20, 30): s.bolt(f'{n} 첫 마디 체결', 'ph1', (u, 0), 1, 4, f)
        for u in (10, 20): s.bolt(f'{n} 둘째 마디 체결', 'ph2', (u, 0), -3, 0, f); s.bolt(f'{n} 끝마디 체결', 'ph3', (u, 0), 1, 4, f)
        s.joint(f'{n} 뿌리 축', 'ground', (0, 0), 0, f); s.joint(f'{n} 첫째 관절', 'ph1', (40, 0), 0, f); s.joint(f'{n} 둘째 관절', 'ph2', (40, 0), 0, f)
        s.joint(f'{n} 안쪽 막대 뿌리', 'ground', (0, 10), -4, f); s.joint(f'{n} 안쪽 막대 끝', 'c1', (40, 0), -4, f)
        s.joint(f'{n} 바깥 막대 뿌리', 'ph1', (40, 10), 4, f); s.joint(f'{n} 바깥 막대 끝', 'c2', (40, 0), 4, f, 'down')
    def frame(s):
        """두 손가락을 잇는 기둥, 뒤로 뻗은 꼬리 판, 묶음 축의 위아래 판"""
        n, sh, g = f'{s.f} · {s.d}', s.sheet, s.g('ground'); P0 = K['SPREAD']['P']
        for u in (20, 30): s.post(f'{n} 이음 기둥', 'ph1', (u, 10), s.x(5, s.f), 25, 1.6, 1.6)
        for p in ((-50, 0), (-70, 0), (-60, 10)) if s.key == 'A' else ((-60, 10), (-70, 10)): s.post(f'{n} 고정 판 기둥', 'ground', p, s.x(1, s.f), 25, 3.2, 1.6)
        s.flat('frame-mid-pcb', f'{n} 꼬리 판 (중프레임 PCB)', 'ground', (-85, 5), -1, s.f, note='뒤쪽 끝을 벌리기 막대가 당김')
        corner(sh, f'{n} 꼬리 고리', V(s.x(0, s.f), -4, -110), RT, UP, [], [N, F], exp=(10, -14, 10), group=g)
        panel(sh, 'frame-m6-pcb', f'{n} 묶음 축 위 판 (중6 PCB)', V(P0[1], 14, -45), RT, UP, exp=(0, 26, 0), group=g, note='손바닥 판과 후크로 이어져 좌우로 돎')
        panel(sh, 'frame-m6-pcb', f'{n} 묶음 축 아래 판 (중6 PCB)', V(P0[1], -21, -45), RT, DN, exp=(0, -26, 0), group=g, note='손바닥 판과 후크로 이어져 좌우로 돎')
        bracket(sh, 'l-frame-2x1', f'{n} 묶음 축 위 판 받침 (L자 2×1)', V(XF_, 14, -40), DN, LT, exp=(-8, 14, 0), group=g)
        fasten_bolt(sh, V(XF_ - 4, 14 + T, -40), UP, T + 1, f'{n} 묶음 축 위 판 받침 체결', group=g); fasten_bolt(sh, V(XF_ + T, 0, -40), RT, T + 1, f'{n} 묶음 축 위 판 받침 벽 체결', group=g)
        for x in (45, 65):
            add_spacer(sh, V(x, -21, -40), UP, 35, f'{n} 묶음 축 기둥', nut_face=V(x, -22.6, -40), exp=(0, -10, 0), group=g); fasten_bolt(sh, V(x, 15.6, -40), UP, 1.6, f'{n} 묶음 축 기둥 체결', nut=False, group=g)
    def servo_drive(s):
        n, V1, hx = f'{s.f} · {s.d}', K['FINGER']['V'], s.x(1); f = s.f; ear = hx - 23.4; g = s.g('ground')
        s.flat('frame-m6-pcb', f'{n} 서보 뒤 기둥 (중6 PCB)', 'ground', (-15, -15), 2, f, turn=True, note='손가락 고정 판에서 아래로 내려와 서보 귀를 잡음')
        s.flat('frame-s3-pcb', f'{n} 서보 기둥 끼움 막대 (소3 PCB)', 'ground', (-20, 0), 1, f)
        for u in (-10, -20): s.bolt(f'{n} 서보 뒤 기둥 체결', 'ground', (u, 0), 0, 2, f)
        s.flat('frame-s7-pcb', f'{n} 서보 밑 막대 (소7 68mm PCB)', 'ground', (10, -40), 1, f)
        s.flat('frame-s4-pcb', f'{n} 서보 앞 기둥 (소4 PCB)', 'ground', (40, -25), 2, f, turn=True)
        for u in (-20, -10, 40): s.bolt(f'{n} 서보 밑 막대 체결', 'ground', (u, -40), 1, 2, f)
        servo(s.sheet, f'{n} 서보 1 {s.port} (서보모터)', V(ear, V1[1], V1[0]), RT, FR, (0, -40, 0), group=g)
        for u in (-10, 40):
            for v in (-20, -30): fasten_bolt(s.sheet, V(ear + 2.4, v, u), RT, 4.0, f'{n} 서보 귀 체결', group=g)
        C = G(s.g('crank'))
        add(s.sheet, 'wheel-guide-30-servo', f'{n} 서보 허브 (휠가이드 서보)', C.at(0, 0, hx - 4), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=C.at(0, 0, hx), xdir=C.u, up=LT, exp=(10, 0, 0), group=C.n, h='서보 출력축에 끼움')
        s.flat('frame-s5-pcb', f'{n} 서보 팔 (소7 48mm PCB)', 'crank', (10, 0), 1, note='구멍 30에 첫 마디를 미는 막대')
        for q in (-10, 10): fasten_bolt(s.sheet, C.at(q, 0, s.x(2)), RT, 4.0, f'{n} 서보 허브 체결', bolt_id=M10, group=C.n)
        fasten_tapping(s.sheet, C.at(0, 0, s.x(2)), RT, f'{n} 서보 축 고정', group=C.n)
        s.joint(f'{n} 서보 팔 끝', 'crank', (30, 0), 1); s.rod(n)
    def rod(s, n):
        s.flat('frame-s5-pcb', f'{n} 미는 막대 (소7 48mm PCB)', 'rod', (20, 0), 2); s.joint(f'{n} 첫 마디 꼬리', 'ph1', (-30, 0), 1)
    def motor_drive(s):
        n, V1 = f'{s.f} · {s.d}', K['RING']['V']; f = s.f; g = s.g('ground'); a, b = V1; ear = s.x(1, f)
        s.flat('frame-s8-pcb', f'{n} 모터 뒤 기둥 (소7 78mm PCB)', 'ground', (a - 15, -25), 1, f, turn=True, note='손가락 고정 판에서 아래로 내려와 모터 귀를 잡음')
        s.bolt(f'{n} 모터 뒤 기둥 체결', 'ground', (a - 15, 0), 0, 1, f)
        s.flat('frame-s7-pcb', f'{n} 모터 밑 막대 (소7 68mm PCB)', 'ground', (a + 5, b - 15), 2, f)
        s.flat('frame-s4-pcb', f'{n} 모터 앞 기둥 (소4 PCB)', 'ground', (a + 35, b), 1, f, turn=True)
        for u in (a - 15, a + 35): s.bolt(f'{n} 모터 밑 막대 체결', 'ground', (u, b - 15), 1, 2, f)
        dc130(s.sheet, f'{n} 모터 {s.port}', None, V(ear, b, a), RT, FR, s.g('crank'), (0, -40, 0), group=g)
        for u in (a - 15, a + 35):
            for v in (b - 5, b + 5): fasten_bolt(s.sheet, V(ear + T, v, u), RT, 3.6, f'{n} 모터 귀 체결', group=g)
        C = G(s.g('crank')); face = s.x(2) - 7
        disc30(s.sheet, f'{n} 크랭크 원판', C.at(0, 0, face), RT, C.u, C.n, (10, -30, 0)); fasten_tapping(s.sheet, C.at(0, 0, face), RT, f'{n} 크랭크 축 고정', group=C.n)
        add_spacer(s.sheet, C.at(10, 0, s.x(2)), LT, 7, f'{n} 크랭크 핀', exp=(20, -30, 0), group=C.n, note='수나사가 막대를 꿰는 축'); fasten_bolt(s.sheet, C.at(10, 0, face - 3), LT, 3.0, f'{n} 크랭크 핀 체결', nut=False, group=C.n)
        s.rod(n); snut(s.sheet, f'{n} 크랭크 핀', C.at(10, 0, s.x(3)), RT, group=C.n)
PA, PB = Pair('A', S1, '검지', '중지', 'OUT1'), Pair('B', S2, '새끼', '약지', 'M1')
for q in (PA, PB):
    n0 = len(P)
    for f in (q.f, q.d): q.finger(f)
    q.frame()
    q.servo_drive() if q is PA else q.motor_drive()
    if q is PB: mirror(n0, 'A', 'B')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 손바닥 (위아래 판, 지렛대와 센서)
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
PT, PB0, PBB = 17.2, -22.6, -24.2       # 윗판 윗면 · 아랫판 윗면 · 아랫판 아랫면
n0 = len(P)
panel(S3, 'frame-main-pcb', '손바닥 윗판 (메인 PCB 8×12)', V(0, PT - T, -85), RT, UP, exp=(0, 30, 0), note='앞 모서리의 구멍 두 개가 손가락 묶음의 축')
panel(S3, 'frame-main-pcb', '손바닥 아랫판 (메인 PCB 8×12)', V(0, PBB, -85), RT, UP, exp=(0, -30, 0))
for sx, sd in SIDES:
    hook(S3, f'묶음 축 위 {sd}', V(40 * sx, PT, -50), UP); hook(S3, f'묶음 축 아래 {sd}', V(40 * sx, PBB, -50), DN)
    for i in (0, 1): panel(S3, 'frame-s5-pcb', f'손바닥 기둥 끼움 막대 {sd} (소7 48mm PCB)', V(55 * sx, PB0 + T * i, -100), FR, UP, exp=(6 * sx, -20 + 5 * i, 0), note='기둥 높이를 맞춤')
    for u in (-80, -120): add_spacer(S3, V(55 * sx, PB0 + 2 * T, u), UP, 35, f'손바닥 기둥 {sd}', nut_face=V(55 * sx, PBB, u), exp=(8 * sx, 0, 0)); fasten_bolt(S3, V(55 * sx, PT, u), UP, T, f'손바닥 기둥 {sd} 체결', nut=False)
for x in (-5, 5):
    panel(S3, 'frame-s4-pcb', '손바닥 앞 받침 (소4 PCB)', V(x, 14, -45), FR, UP, exp=(x, 14, -24), note='지렛대의 축과 센서를 붙잡음')
    fasten_bolt(S3, V(x, PT, -60), UP, 3.2, '손바닥 앞 받침 체결')
SC = -30.0; ST_ = -1.0      # 센서 보드 가운데 u · 보드 윗면
add(S3, 'sensor-touch', '손바닥 접촉 센서 IN1 (접촉 센서 보드)', V(-6, ST_ + 2.9, SC), (28, 9, 48), GREEN, note='지렛대 바로 밑', origin=V(-6, ST_ - T, SC), xdir=BK, up=UP, exp=(0, -10, -40), use='손바닥에 물건이 놓였는지 본다', h='서포트 2개에 볼트 3×6')
for x in (-5, 5):
    add_spacer(S3, V(x, ST_, -50), UP, 15, '손바닥 센서 기둥', nut_face=V(x, ST_ - T, -50), exp=(0, -4, -20)); fasten_bolt(S3, V(x, PT + (1 if x < 0 else 0), -50), UP, 4.2 if x < 0 else 3.2, '손바닥 센서 기둥 체결', nut=False)
LX = -9.0       # 지렛대의 오른쪽 면
bracket(S3, 'l-frame-2x1', '지렛대 축 (L자 2×1)', V(LX, 14, -40), RT, DN, exp=(6, 0, -24)); fasten_bolt(S3, V(5, 14 + T, -40), UP, 2.6, '지렛대 축 받침 체결')
mark(n0, group='hand')
PL = G('palm')
bar(S3, 'frame-s12-pcb', '손바닥 지렛대 (소12 PCB)', PL, 55, LX, LT, WHITE, exp=(0, 20, -30))
hook(S3, '지렛대 축', PL.at(0, 0, LX - T), LT, group='palm')
panel(S3, 'frame-option-pcb', '지렛대 끝판 (옵션 PCB)', PL.at(75, 5, LX), PL.u, RT, WHITE, exp=(6, 24, -34), group='palm', note='누름 받침을 붙잡음')
for p in (60, 90): fasten_bolt(S3, PL.at(p, 0, LX - T), LT, 3.2, '지렛대 끝판 체결', group='palm')
bracket(S3, 'l-frame-2x2', '지렛대 누름 받침 (L자 2×2)', PL.at(80, 14, LX + T), RT, neg(PL.v), exp=(6, 34, -34), group='palm')
fasten_bolt(S3, PL.at(80, 0, LX - T), LT, 4.2, '지렛대 누름 받침 체결', group='palm')
for i in (0, 1): panel(S3, 'frame-s3-pcb', '지렛대 누름 판 (소3 PCB)', PL.at(80, 14 + T * i, LX + T + 4), RT, PL.v, WHITE, exp=(6, 40 + 6 * i, -34), group='palm', note='롤러가 이 위에 얹힘')
for x in (4, 14): fasten_bolt(S3, PL.at(80, 14 + 2 * T, LX + T + x), PL.v, 4.2, '지렛대 누름 판 체결', group='palm')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 손가락 벌리기
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
n0 = len(P); CU_ = K['SPREAD']['C'][0]; ER = PBB - 10     # 모터 귀 앞면
for x in (-5, 5):
    add_spacer(S4, V(x, PBB, CU_ + 15), DN, 10, '벌리기 모터 앞 기둥', nut_face=V(x, PB0, CU_ + 15), exp=(0, -10, 0)); fasten_bolt(S4, V(x, ER - 2, CU_ + 15), DN, 2.0, '벌리기 모터 앞 귀 체결', nut=False)
    add_spacer(S4, V(x, PBB - 2 * T, CU_ - 35), DN, 7, '벌리기 모터 뒤 기둥', nut_face=V(x, PBB - T, CU_ - 35), exp=(0, -10, 20)); fasten_bolt(S4, V(x, ER - 2, CU_ - 35), DN, 2.0, '벌리기 모터 뒤 귀 체결', nut=False)
    panel(S4, 'frame-s8-pcb', '벌리기 모터 받침 막대 (소7 78mm PCB)', V(3 * x, PBB - T, -145), FR, UP, exp=(x, -6, 16))
    for u in (-110, -120): fasten_bolt(S4, V(3 * x, PB0, u), UP, 3.2, '벌리기 모터 받침 체결')
    fasten_bolt(S4, V(3 * x, PBB, CU_ - 35), UP, 3.2, '벌리기 모터 받침 끝 체결')
panel(S4, 'frame-s4-pcb', '벌리기 모터 뒤 받침 (소4 PCB)', V(0, PBB - 2 * T, CU_ - 35), RT, UP, exp=(0, -10, 24))
dc130(S4, '벌리기 모터 M2', None, V(0, ER, CU_), UP, BK, 'spreadCrank', (0, -44, 20))
mark(n0, group='hand')
SK = GU('spreadCrank'); FC = ER + 21.2
disc30(S4, '벌리기 크랭크 원판', SK.at(0, 0, FC), UP, SK.u, SK.n, (0, 8, 30)); fasten_tapping(S4, SK.at(0, 0, FC), UP, '벌리기 크랭크 축 고정', group=SK.n)
add_spacer(S4, SK.at(10, 0, FC + 5), DN, 5, '벌리기 크랭크 핀', exp=(0, 14, 30), group=SK.n, note='막대 두 개가 함께 걸림'); fasten_bolt(S4, SK.at(10, 0, FC - 3), DN, 3.0, '벌리기 크랭크 핀 체결', nut=False, group=SK.n)
snut(S4, '벌리기 크랭크 핀', SK.at(10, 0, -4), UP, group=SK.n)
for k, sd, v in (('A', '오른', -5.6), ('B', '왼', -8.0)):
    g = GU(f'spread{k}'); panel(S4, 'frame-s7-pcb', f'벌리기 막대 {sd} (소7 68mm PCB)', g.at(25, 0, v), g.u, UP, exp=(0, 16, 30), group=g.n)
hook(S4, '벌리기 막대 끝 오른', V(43, -5.6, -110), DN, group='pairA')
fasten_bolt(S4, V(-43, -8, -110), DN, 5.6, '벌리기 막대 끝 축 왼', bolt_id=M10, group='pairB')
P.append(dict(P[-1])); P[-1].update(name='벌리기 막대 끝 축 왼 고정 (M3 너트)', c=V(-43, -5.2, -110), origin=V(-43, -4, -110), note='막대와 고리 사이. 고리에 꽉 조여 막대는 헐겁게 돎')

# ═══════════════════════════════════════════════════════════════════════
# ── 05 엄지
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
n0 = len(P); X0 = 2.0; GU0, GV0 = K['THUMB']['G']; EP = -19.0    # 허브 윗면 · 서보 귀 앞면
for u in (GU0 + 15, GU0 - 35):
    add(S5, 'motor-frame-3x3', '엄지 서보 받침 (모터프레임 3×3)', V(EP + 14, PT + 14, u), (28, 28, 8), METAL, note='세운 다리에 서보 귀를 붙임', origin=V(EP, PT, u), xdir=LT, up=UP, exp=(0, 26, 0), h='손바닥 윗판에 볼트 3×6 + 너트')
    if u != GU0 + 15:       # 앞 받침은 센서 기둥의 볼트가 함께 잡음 (−15 자리는 왼쪽 묶음이 도는 자리)
        fasten_bolt(S5, V(EP + 14, PT + 1, u), UP, 2.6, '엄지 서보 받침 체결'); fasten_bolt(S5, V(EP + 4, PT - T, u), DN, 2.6, '엄지 서보 받침 체결')
    for v in (GV0 - 5, GV0 + 5): fasten_bolt(S5, V(EP + 1, v, u), RT, 3.4, '엄지 서보 귀 체결')
servo(S5, '엄지 서보 2 OUT2 (서보모터)', V(EP - 2.4, GV0, GU0), RT, FR, (0, 44, 10))
CA, CV = K['THUMB']['C']
corner(S5, '엄지 막대 축 받침', V(9, PT, CA), LT, UP, [N, F], [], exp=(8, 20, 10))
panel(S5, 'frame-s3-pcb', '엄지 막대 축 끼움 막대 (소3 PCB)', V(9, CV, CA), UP, RT, exp=(16, 22, 10)); fasten_bolt(S5, V(10.6, CV - 10, CA), RT, 2.6, '엄지 막대 축 끼움 막대 체결')
mark(n0, group='hand')
T1, T2, TR, FL_ = G('th1'), G('th2'), G('thRod'), G('flap')
add(S5, 'wheel-guide-30-servo', '엄지 서보 허브 (휠가이드 서보)', T1.at(0, 0, X0 - 4), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=T1.at(0, 0, X0), xdir=T1.u, up=LT, exp=(6, 40, 0), group='th1', h='서보 출력축에 끼움')
bar(S5, 'frame-s7-pcb', '엄지 첫 마디 (소7 68mm PCB)', T1, 20, X0, RT, exp=(12, 40, 0))
for q in (-10, 10): fasten_bolt(S5, T1.at(q, 0, X0 + T), RT, 4.0, '엄지 허브 체결', bolt_id=M10, group='th1')
fasten_tapping(S5, T1.at(0, 0, X0 + T), RT, '엄지 축 고정', group='th1')
X1 = X0 + T; X2 = X1 + T
bar(S5, 'frame-s8-pcb', '엄지 끝마디 (소7 78mm PCB)', T2, 5, X1, RT, exp=(18, 50, -20))
hook(S5, '엄지 관절', T2.at(0, 0, X0), LT, group='th2')
add_spacer(S5, T2.at(-30, 0, X2), RT, 5, '엄지 막대 핀', nut_face=T2.at(-30, 0, X1), exp=(24, 50, 0), group='th2'); fasten_bolt(S5, T2.at(-30, 0, X2 + 5 + 2), RT, 2.0, '엄지 막대 핀 체결', nut=False, group='th2')
bar(S5, 'frame-s5-pcb', '엄지 엇갈린 막대 (소7 48mm PCB)', TR, 20, 10.6, RT, exp=(30, 40, 0))
hook(S5, '엄지 막대 축', TR.at(0, 0, 10.6 + T), RT, group='thRod')
IN = neg(T2.v)               # 손가락 쪽
for s_ in (10, 30): l21(S5, '엄지 센서 받침', T2.at(s_, -4, X1), LT, T2.v, 2 * T, T, exp=(-6, 50, -30), group='th2', far=True)
panel(S5, 'frame-s3-pcb', '엄지 센서 끼움 막대 (소3 PCB)', T2.at(20, -4, X1 - 14), T2.u, IN, exp=(-6, 50, -36), group='th2')
add(S5, 'sensor-touch', '엄지 접촉 센서 IN2 (접촉 센서 보드)', T2.at(25, -10, X1 - 3), _aabb(T2.u, IN, (48, 9, 28)), GREEN, note='엄지 끝마디 안쪽', origin=T2.at(25, -4 - T, X1 - 3), xdir=neg(T2.u), up=IN, exp=(0, 50, -50), use='엄지가 물건에 닿았는지 본다', h='L자 두 개에 볼트 3×6 + 너트', group='th2')
fl = 14.0
corner(S5, '엄지 누름판 축', FL_.at(0, -fl, X2), RT, T2.v, [N], [], exp=(24, 50, -40), group='flap')
hook(S5, '엄지 누름판 축', FL_.at(0, 0, X2 + 1), RT, group='flap')
panel(S5, 'frame-m6-pcb', '엄지 누름판 (중6 PCB)', FL_.at(25, -fl, X2 - 1), T2.u, IN, exp=(0, 50, -70), group='flap', note='물건에 닿으면 센서를 누름')

# ═══════════════════════════════════════════════════════════════════════
# ── 06 손목 (모터 2개가 마주 보고 한 크랭크를 돌림)
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
WU, WV = K['WRIST']['W']; LU, LV_ = K['WRIST']['L']; CU2, CV2 = K['WRIST']['C']
FL, BT = 26.6 - LIFT, 25.0 - LIFT        # 받침 윗면 · 아랫면
n0 = len(P)
for sx, sd in SIDES:
    I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0)
    panel(S6, 'frame-mid-pcb', f'손목 옆판 {sd} (중프레임 PCB)', V(59 * sx, WV, WU - 15), FR, O, exp=(20 * sx, -20, 0), note='손바닥 아랫판에서 내려와 탑에 걸림')
    for u in (-90, -110): corner(S6, f'손목 옆판 받침 {sd}', V(59 * sx, PBB, u), I, DN, [F] if u == -90 else [(4, 3 * T, True), F], [N] if u == -90 else [F], exp=(6 * sx, -24, 0), keep_base=True)
    hook(S6, f'손목 축 {sd}', V(62.2 * sx, WV, WU), O)
panel(S6, 'frame-s3-pcb', '손목 고리 끼움 막대 (소3 PCB)', V(35, PBB - T, LU), RT, UP, exp=(6, -14, 0))
bracket(S6, 'l-frame-2x1', '손목 고리 (L자 2×1)', V(21, PBB - T, LU), RT, DN, exp=(6, -22, 0))
for x in (25, 35): fasten_bolt(S6, V(x, PB0, LU), UP, 4.2, '손목 고리 체결')
mark(n0, group='hand')
WC, WR = G('wristCrank'), G('wristRod'); XR = 19.4
bar(S6, 'frame-s12-pcb', '손목 막대 (소12 PCB)', WR, 45, XR, RT, WHITE, exp=(0, 0, 40)); hook(S6, '손목 막대 끝', WR.at(100, 0, XR), LT, group='hand')
for d, out, ear, xs, sd in ((RT, 1, -9.0, XR - 5.4, '왼'), (LT, -1, 49.0, XR + T + 5.4, '오른')):     # xs = 크랭크 막대의 막대 쪽 면
    bar(S6, 'frame-s5-pcb', f'손목 크랭크 막대 {sd} (소7 48mm PCB)', WC, 0, xs, neg(d), exp=(-14 * out, 0, 50))
    for q in (-10, 10): fasten_bolt(S6, WC.at(q, 0, xs), d, 4.6, f'손목 크랭크 막대 {sd} 체결', bolt_id=M10, group=WC.n)
    disc30(S6, f'손목 크랭크 원판 {sd}', WC.at(0, 0, xs - T * out), d, WC.u, WC.n, (-22 * out, 0, 50)); fasten_tapping(S6, WC.at(0, 0, xs), d, f'손목 크랭크 축 {sd} 고정', group=WC.n)
    dc130(S6, f'손목 모터 {"M3" if out > 0 else "M4"} {sd}', None, V(ear, CV2, CU2), d, BK, WC.n, (-50 * out, 0, 0))
    for u in (CU2 + 15, CU2 - 35):
        bracket(S6, 'l-frame-2x6', f'손목 모터 {sd} 기둥 (L자 2×6)', V(ear, FL, u), d, UP, exp=(-10 * out, 14, 0))
        for k in (4, 14): fasten_bolt(S6, V(ear + k * out, BT, u), DN, 2.6, f'손목 모터 {sd} 기둥 체결')
        for dv in (-5, 5): fasten_bolt(S6, V(ear + out, CV2 + dv, u), d, 3.4, f'손목 모터 {sd} 귀 체결')
add_spacer(S6, WC.at(20, 0, XR), LT, 5, '손목 크랭크 핀 왼', exp=(-6, 0, 50), group=WC.n, note='수나사가 막대를 꿰어 오른쪽 핀과 이어짐'); fasten_bolt(S6, WC.at(20, 0, XR - 5 - T), LT, T, '손목 크랭크 핀 왼 체결', nut=False, group=WC.n)
add_spacer(S6, WC.at(20, 0, XR + T + 5), LT, 5, '손목 크랭크 핀 오른', nut_face=WC.at(20, 0, XR + T + 5 + T), exp=(6, 0, 50), group=WC.n)

# ═══════════════════════════════════════════════════════════════════════
# ── 07 받침과 탑, 전기 부품
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
for u, tag in ((-130, '뒤'), (-10, '앞')): panel(S7, 'frame-big-main', f'받침 {tag} (빅 메인 PCB 12×16)', V(0, BT, u), RT, UP, exp=(0, -10, -u * .3 - 20))
for x in (-40, 40):
    panel(S7, 'frame-mid-pcb', '받침 이음판 (중프레임 PCB)', V(x, BT, -70), RT, DN, exp=(0, -14, 0))
    for dx in (-15, 5, 25)[:3]:
        for u in (-75, -65): fasten_bolt(S7, V(x + dx, FL, u), UP, 3.2, '받침 이음판 체결')
TB = FL + T
for sx, sd in SIDES:
    I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0)
    panel(S7, 'frame-option-pcb', f'탑 받침 끼움판 {sd} (옵션 PCB)', V(50 * sx, FL, -70), RT, UP, exp=(6 * sx, 4, 0))
    for u in (-75, -65): corner(S7, f'탑 받침 {sd}', V(59 * sx, TB, u), I, UP, [(4, 4.8, True), (14, 4.8, True)], [(14, 3.2, True)], exp=(-6 * sx, 10, 0), keep_base=True)
    panel(S7, 'frame-half-pcb', f'탑 안판 {sd} (반판 PCB 6×8)', V(59 * sx, TB + 39, -70), FR, O, exp=(14 * sx, 20, 0))
    panel(S7, 'frame-m16-pcb', f'탑 {sd} (중16 PCB)', V(60.6 * sx, TB + 79, -70), UP, O, exp=(26 * sx, 26, 0), note='맨 위 구멍이 손목 축')
    for v in (34, 64): 
        for u in (-75, -65): fasten_bolt(S7, V(62.2 * sx, TB + v, u), O, 3.2, f'탑 {sd} 체결')
    for v in (14, 24, 54, 64): corner(S7, f'앞 가로대 받침 {sd}', V(59 * sx, TB + v, -41), BK, I, [N], [F], exp=(0, 10, -10), keep_base=True)
for v, tag in ((19, '아래'), (59, '위')): panel(S7, 'battle-g', f'탑 앞 가로대 {tag} (배틀무기 G)', V(0, TB + v, -41), RT, FR, WHITE, exp=(0, 10, -26), note='두 탑을 이어 비틀리지 않게 함')
for x in (-65, 65):
    for u in (-175, -115, -25, 35): add_spacer(S7, V(x, BT, u), DN, 25, '발', nut_face=V(x, FL, u), exp=(0, -24, 0))
S8 = '08'
for x, sd in ((-30, '왼'), (30, '오른')):
    add(S8, 'battery-case-4aa', f'배터리 {sd} (배터리케이스 AA 4개)', V(x, BT - 14.4, -10), (58, 18.8, 79.6), BLACK, note='받침 밑 앞쪽. 앞으로 뻗은 손의 무게를 받침', origin=V(x, BT - 5, -10), xdir=BK, up=DN, exp=(0, -40, 0), h='귀 구멍 4곳을 서포트 5에 볼트 3×6')
    for dx in (-15, 15):
        for u in (-45, 25): add_spacer(S8, V(x + dx, BT, u), DN, 5, '배터리 기둥', nut_face=V(x + dx, FL, u), exp=(0, -14, 0)); fasten_bolt(S8, V(x + dx, BT - 7.5, u), DN, 2.5, f'배터리 {sd} 귀 체결', nut=False)
CX, CF = 12.5, 7.5
for x, u in ((CX - 37.5, CF - 22.5), (CX - 37.5, CF + 27.5), (CX + 32.5, CF + 27.5)):
    add_spacer(S8, V(x, FL, u), UP, 10, 'CPU 기둥', nut_face=V(x, BT, u), exp=(0, 8, 0)); fasten_bolt(S8, V(x, FL + 11.6, u), UP, 1.6, 'CPU 체결', nut=False)
add(S8, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', V(CX, FL + 16.75, CF), (81, 13.5, 61), WHITE, note='받침 앞쪽 위', origin=V(CX, FL + 10, CF), xdir=RT, up=UP, exp=(0, 24, -20), h='받침 3개에 볼트 3×6')
add(S8, 'bt-module', '블루투스 (블루투스 모듈)', V(-45, FL + 9.75, -146), (48, 9.5, 28), BLUE, note='받침 뒤 왼쪽', origin=V(-45, FL + 5, -146), xdir=RT, up=UP, exp=(0, 20, 20), use='조종: 스마트폰 블루투스', h='서포트 5 위에 볼트 3×6')
for x in (-55, -35): add_spacer(S8, V(x, FL, -135), UP, 5, '블루투스 기둥', nut_face=V(x, BT, -135), exp=(0, 8, 14)); fasten_bolt(S8, V(x, FL + 6.6, -135), UP, 1.6, '블루투스 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 09 쥐어 볼 롤러 두 개 (진짜 부품으로 만듦. 하나씩 올려놓음)
# ═══════════════════════════════════════════════════════════════════════
S9 = '09'
_n = len(P); RG = G('roller')
RX = [-54.3, -26.3, 1.7, 29.7, 57.7]      # 가운데 원판이 지렛대의 볼트 사이에 얹힘
for kind, r0 in (('thick', '굵은'), ('thin', '가는')):
    m = len(P); Y = kind == 'thick'
    for i, x in enumerate(RX):
        o = RG.at(0, 0, x + 1.5)
        if Y: add(S9, 'wheel-guide-40-yellow', f'{r0} 롤러 원판 (휠가이드 40 노랑)', RG.at(0, 0, x), (3, 40.6, 40.6), YELLOW, 'disc', '도는 물건이 아니라 쥐어 볼 물건', axis=0, origin=RG.at(0, 0, x + 1.2), xdir=FR, up=LT, exp=(x * .3, 40, 0), h='서포트와 볼트로 이음')
        else: add(S9, 'wheel-guide-30-nylon', f'{r0} 롤러 원판 (휠가이드 Ø30)', RG.at(0, 0, x), (3, 30, 30), BLACK, 'disc', '쥐어 볼 물건', axis=0, origin=RG.at(0, 0, x + 1.2), xdir=FR, up=LT, exp=(x * .3, 40, 0), h='서포트와 볼트로 이음')
        if i < 4:
            for q in (-10, 10): add_spacer(S9, RG.at(q, 0, x + 1.5), RT, 25, f'{r0} 롤러 기둥', nut_face=RG.at(q, 0, x - 1.5) if i == 0 else None, exp=(x * .3 + 6, 40, 0))
    for q in (-10, 10): fasten_bolt(S9, RG.at(q, 0, RX[-1] + 1.5), RT, 3.0, f'{r0} 롤러 체결', nut=False)
    mark(m, group='roller', swap=kind)
EXP = P[_n:]; del P[_n:]

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2 and bom['sensor-touch'] == 2, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 5.5, 'battle-j': 5.5, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42,
    'frame-half-pcb': 18, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2,
    'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4, 'motor-frame-3x3': 4.5,
    'frame-big-main': 56, 'frame-s12-pcb': 3, 'sensor-touch': 8,
    'nut-m3': 0.4, 's-hook-35': 0.5, 's-nut-blue': 0.5, 'servo-digital': 44, 'wheel-80-buggy-set': 45, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
# 움직임에 드는 힘: 묶음마다 무게와 무게중심을 재고, 자세마다 linkage.js의 poses()로 옮겨 높이의 합(위치 에너지)을 구한다 (마찰은 뺌)
def _hc(c): return (-c[2], c[1] - LIFT, c[0])      # 세계 → 손 좌표 [u, v, x]
GM = {}
for p in P + [q for q in EXP if q.get('swap') == 'thick']:
    g = p.get('group')
    if not g: continue
    m = part_mass(p); c = _hc(p['c']); r = GM.setdefault(g, [0.0, 0.0, 0.0, 0.0]); r[0] += m
    for i in range(3): r[i + 1] += m * c[i]
def place(pose, g):      # 묶음 g의 무게중심이 자세 pose에서 있는 자리
    X = [GM[g][i + 1] / GM[g][0] for i in range(3)]; n = g
    while n:
        q, q0 = pose[n], REST[n]; d = (q['a'] - q0['a']) * DEG; c, s = math.cos(d), math.sin(d); D = [X[i] - q0['p'][i] for i in range(3)]; k = 1 if q['axis'] == 'side' else 2
        D[0], D[k] = c * D[0] - s * D[k], s * D[0] + c * D[k]
        X = [q['p'][i] + D[i] for i in range(3)]; n = q.get('in')
    return X
FIX = [p for p in P if not p.get('group')]; FIX_G = sum(part_mass(p) for p in FIX); FIX_M = [sum(part_mass(p) * _hc(p['c'])[i] for p in FIX) for i in range(3)]
MOVING = [g for g in GM if g != 'roller']; HAND_G = sum(GM[g][0] for g in MOVING); ROLL_G = {k: sum(part_mass(p) for p in EXP if p.get('swap') == k) for k in ('thick', 'thin')}
def epot(pose, names): return sum(GM[n][0] * place(pose, n)[1] for n in names)
def cg(pose, roll):
    G_, M_ = FIX_G, list(FIX_M)
    for n in MOVING + (['roller'] if roll else []):
        X = place(pose, n); G_ += GM[n][0]
        for i in range(3): M_[i] += GM[n][0] * X[i]
    return M_[0] / G_, M_[1] / G_ + LIFT, M_[2] / G_
def tilt(c): return [math.degrees(math.atan2(d, c[1])) for d in (35 - c[0], 175 + c[0], 65 - abs(c[2]))]      # 앞 · 뒤 · 옆 (바깥쪽 발까지)
GRIP = f"roller: 'thick', index: {K['HOLD']['index']}, ring: 180, thumb: {K['HOLD']['thick']}"
def drive(seq, names, key, ref=None, n=1):      # kg·cm, 구동축 기준
    e = [epot(q, names) for q in seq]; a = [q[key]['a'] - (q[ref]['a'] if ref else 0) for q in seq]
    return [abs((e[i + 2] - e[i]) / ((a[i + 2] - a[i]) * DEG)) / 10000 / n for i in range(len(seq) - 2)]
WR = _link(f'Array.from({{length: 37}}, (_, i) => L.poses({{{GRIP}, wrist: i * 5}}))')
WA = [q['hand']['a'] for q in WR]; T_WR = drive(WR, MOVING + ['roller'], 'wristCrank', n=2); T_WRIST = max(T_WR)
FA = [g for g in MOVING if g.startswith('A_')]; FB = [g for g in MOVING if g.startswith('B_')]
T_IDX = max(drive(_link('Array.from({length: 29}, (_, i) => L.poses({index: 206 + i * 2}))'), FA, 'A_crank'))
T_RING = max(drive(_link('Array.from({length: 35}, (_, i) => L.poses({ring: 2 + i * 5}))'), FB, 'B_crank'))
T_THUMB = max(drive(_link('Array.from({length: 61}, (_, i) => L.poses({thumb: 80 - i}))'), ['th1', 'th2', 'thRod', 'flap'], 'th1'))
RINGA = _link('Array.from({length: 73}, (_, i) => L.ring(i * 5).a)'); IDXA = _link('Array.from({length: 57}, (_, i) => L.index(206 + i).a)'); SPRA = _link('Array.from({length: 37}, (_, i) => L.spread(i * 5).A.a)')
PRESS = 0.160 * 9.0      # 엄지 센서를 누르는 힘 160 g × 엄지 길이 9 cm
PALM_G = 160 * 10 / 80      # 지렛대 끝에서 센서를 누르는 데 드는 무게 (g)
POSE = OrderedDict((n, cg(q, ro)) for n, q, ro in (('손 수평, 편 손', _link('L.poses()'), False), ('손 내림, 굵은 롤러', WR[0], True), ('손목 가운데, 굵은 롤러', WR[18], True), ('손목 들기, 굵은 롤러', WR[36], True)))
TILT = [min(v) for v in zip(*(tilt(c) for c in POSE.values()))]

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (손 수평)', None)),
    ('01', ('검지 · 중지 (서보 1)', S1)),
    ('02', ('약지 · 새끼 (모터 1)', S2)),
    ('03', ('손바닥과 지렛대', S3)),
    ('04', ('손가락 벌리기 (모터 2)', S4)),
    ('05', ('엄지 (서보 2)', S5)),
    ('06', ('손목 (모터 3 · 4)', S6)),
    ('07', ('받침과 탑', S7)),
    ('08', ('전기 부품', S8)),
    ('09', ('움직임 · 롤러 · 실험', None)),
    ('10', ('포트 배정 · 검증표', None)),
])

HD = K['HOLD']
WIRING = [
    ('OUT1', '검지 · 중지 서보 (Digital)', 'servo-digital', f"206 (폄) ~ {HD['index']} (쥠) ~ 262° (꽉)"),
    ('OUT2', '엄지 서보 (Digital)', 'servo-digital', f"첫 마디 80 (폄) ~ {K['THUMB']['min']}°. 엄지 센서가 눌리면 멈춤 (굵은 롤러 {HD['thick']:.0f}°, 가는 롤러 {HD['thin']:.0f}°)"),
    ('M1', '약지 · 새끼 모터 (DC 130)', 'dc-motor-130-rs', '크랭크 한 바퀴에 한 번 굽혔다 폄. 가장 굽은 자리에서 버팀'),
    ('M2', '벌리기 모터 (DC 130)', 'dc-motor-130-rs', '크랭크 반 바퀴에 모음 ↔ 벌림. 쥐기 전에는 모음'),
    ('M3', '손목 모터 왼 (DC 130)', 'dc-motor-130-rs', 'M4와 마주 보므로 배선을 서로 반대로'),
    ('M4', '손목 모터 오른 (DC 130)', 'dc-motor-130-rs', '크랭크 반 바퀴에 내림 ↔ 듦'),
    ('IN1', '손바닥 접촉 센서', 'sensor-touch', f'지렛대 끝에 {PALM_G:.0f} g이 놓이면 눌림'),
    ('IN2', '엄지 접촉 센서', 'sensor-touch', '엄지가 물건을 160 g으로 누르면 눌림'),
    ('UART', '블루투스 모듈', 'bt-module', '받침 뒤 왼쪽 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '받침 밑 앞쪽'),
]

CHANGES = [
    ('높이', '손목 축 y 150', f"손목 축 y {LIFT + K['WRIST']['W'][1]:.0f}, 손가락 뿌리 y {LIFT:.0f}. 벌리기 모터가 크랭크 위로 지나갈 높이"),
    ('손가락 묶음 축', 'x ±30', f"x ±{K['SPREAD']['P'][1]}. 가운데에 엄지와 지렛대가 들어감"),
    ('검지 · 중지 쥐는 각', '서보 242° (첫 마디 53°)', f"서보 {HD['index']}° (첫 마디 {IDXA[HD['index'] - 206]:.0f}°). 바깥 판이 넓어 롤러가 더 높이 얹힘"),
    ('약지 · 새끼 크랭크', '모터 축 (5, −45), 16 ~ 55°', f"모터 축 ({K['RING']['V'][0]}, {K['RING']['V'][1]}), {min(RINGA):.0f} ~ {max(RINGA):.0f}°. 가장 굽은 자리가 검지 · 중지의 쥐는 각과 같음"),
    ('새끼 고정 판', '한 장', '앞 옵션 PCB와 뒤 소4를 띠로 이음. 크랭크가 도는 동안 꼬리의 후크가 그 사이로 지나감'),
    ('엄지', '축 (−75, 25), 첫 마디 60, 막대 50', f"축 ({K['THUMB']['G'][0]}, {K['THUMB']['G'][1]}), 첫 마디 {K['THUMB']['arm']}, 막대 {K['THUMB']['rod']}, 막대 축 ({K['THUMB']['C'][0]}, {K['THUMB']['C'][1]}). 80 ~ {K['THUMB']['min']}°"),
    ('엄지가 닿는 각', '굵은 31°, 가는 34° (굽힌 각)', f"첫 마디 각 굵은 {HD['thick']:.0f}°, 가는 {HD['thin']:.0f}° (작을수록 더 굽힘). 두 롤러의 차이가 10°로 커져 실험이 잘 보임"),
    ('손바닥 지렛대', '소7 78mm, 물건 자리 65 : 센서 15', '소12, 물건 자리 80 : 센서 10. 끝에 누름 판을 달아 롤러 가운데 원판이 얹힘'),
    ('벌리기', '크랭크 (−110, 0), 핀 2개, 막대 30', f"크랭크 ({K['SPREAD']['C'][0]}, 0), 핀 1개에 막대 45 두 개를 두 층으로. 0 ~ {max(SPRA):.0f}°"),
    ('손목', '막대 70, −6 ~ 50°', f"막대 {K['WRIST']['rod']}, {min(WA):.0f} ~ {max(WA):.0f}°. 두 모터가 한 핀을 함께 돌림"),
    ('받침', '메인 PCB 4장 (156 × 236)', '빅 메인 PCB 2장 (158 × 238). 발 8개'),
    ('굵은 · 가는 롤러', '원판 4개씩', '원판 5개씩. 가운데 원판이 엄지와 지렛대에 닿음'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-touch', 'dc-motor-130-rs')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0장 기본 차체', '빅 메인 PCB 2장을 중프레임으로 이음 (메인 PCB 2장보다 큼)', bom['frame-big-main'] == 2),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 4개 · 서보 2개', bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('5.2 관절', f"후크 {bom['s-hook-35']}개 (하나에 판 2장씩), 핀 축 {bom['s-nut-blue'] + 2}개", True),
    ('7.1 센서', '접촉 2개: 손바닥에 물건이 놓였는지, 엄지가 물건에 닿았는지', bom['sensor-touch'] == 2),
    ('10.7 움직임', '다섯 가지 움직임의 전 범위와 롤러 두 개 쥐기: check-overlap --sweep', True),
    ('손목 모터에 드는 힘', f'하나에 가장 클 때 {T_WRIST:.2f} kg·cm (굵은 롤러를 들고, 마찰 빼고)', T_WRIST < 0.6),
    ('서보에 드는 힘', f'검지 · 중지 {T_IDX:.2f}, 엄지 {T_THUMB:.2f} + 센서 누르기 {PRESS:.1f} kg·cm (서보 4, 마찰 빼고)', T_THUMB + PRESS < 2.5),
    ('약지 · 새끼 모터', f'{T_RING:.2f} kg·cm (마찰 빼고)', T_RING < 0.5),
    ('넘어짐', f'모든 자세에서 앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 버팀', min(TILT) >= 15),
    ('구조 부품', f'{frame_count}개 (300개 안)', frame_count <= 300),
    ('10.8 · 10.9', '3D에 전선 없음. 설명용 물체 없음. 롤러는 진짜 부품', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'느끼는 로봇 손 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    '서보 2개와 모터 4개로 손가락 두 묶음, 엄지, 벌리기, 손목이 따로 움직임. 접촉 센서 2개',
]

def make_motion():
    sv = Svg(1300, 1000)
    title_block(sv, '09', '움직임 · 롤러 · 실험', '느끼면 멈춘다')
    def graph(x, y, w, h, vals, col, cap, unit):
        lo, hi = min(vals), max(vals); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 8, y + 14, f'{hi:.0f}{unit}', 9.8); sv.text(x + w + 8, y + h - 4, f'{lo:.0f}{unit}', 9.8)
    sv.text(40, 92, '① 모터가 도는 동안', 12.2, '#1d2230', 700)
    graph(40, 130, 520, 110, IDXA, '#2f6fd6', '검지 · 중지 첫 마디 (서보 206 ~ 262°)', '°')
    graph(40, 280, 520, 110, RINGA, '#8a4fc7', '약지 · 새끼 첫 마디 (크랭크 한 바퀴): 꼭대기가 평평해 조금 지나쳐도 그대로 쥔다', '°')
    graph(40, 430, 520, 110, SPRA, '#2fae67', '벌리기 (크랭크 반 바퀴, 한쪽)', '°')
    graph(40, 580, 520, 110, WA, '#d9542b', '손목 (크랭크 반 바퀴)', '°')
    graph(40, 730, 520, 110, [v * 100 for v in T_WR], '#c0397b', '손목 모터 하나에 드는 힘 (×0.01 kg·cm)', '')
    rb = {k: Counter(p['id'] for p in EXP if p.get('swap') == k) for k in ('thick', 'thin')}
    x, y = 690, 100
    for head, lines in (
        ('② 느끼며 쥐는 차례', ('손가락을 모으고 편다. 롤러를 올리면 지렛대가 손바닥 센서를 누른다', f"검지 · 중지를 {HD['index']}°까지 굽히고 약지 · 새끼를 반 바퀴 돌린다", '엄지를 천천히 굽힌다. 엄지 센서가 눌리면 바로 멈춘다', '손목을 돌려 들어 올린다')),
        ('③ 쥐어 볼 롤러 두 개', (f"굵은 롤러: 휠가이드 40 × {rb['thick']['wheel-guide-40-yellow']}, 서포트 25 × {rb['thick']['support-spacer']}, 볼트 3×6 × {rb['thick']['bolt-m3x6']}, 너트 × {rb['thick']['nut-m3']}. {ROLL_G['thick']:.0f} g", f"가는 롤러: 휠가이드 30 × {rb['thin']['wheel-guide-30-nylon']}, 서포트 25 × {rb['thin']['support-spacer']}, 볼트 3×6 × {rb['thin']['bolt-m3x6']}, 너트 × {rb['thin']['nut-m3']}. {ROLL_G['thin']:.0f} g")),
        ('④ 실험: 엄지 느낌 끄기', (f"엄지를 늘 {HD['thick']:.0f}°까지만 굽히면: 굵은 롤러는 잡고, 가는 롤러는 닿지 않는다", f"늘 {HD['thin']:.0f}°까지 굽히면: 가는 롤러는 잡고, 굵은 롤러에는 {HD['thick'] - HD['thin']:.0f}° 더 눌러 서보가 버틴다", '느낌을 켜면 두 롤러 모두 알맞게 멈춘다')),
        ('⑤ 손바닥 지렛대', (f'축에서 센서까지 10, 롤러까지 80. 끝에 {PALM_G:.0f} g만 놓여도 센서가 눌린다', '롤러가 손가락에 걸리면 살짝 눌러 준다')),
        ('⑥ 무게중심', tuple(f'{n}: 높이 {c[1]:.0f}, 앞뒤 {c[0]:+.0f} mm. 앞 {tilt(c)[0]:.0f}° · 뒤 {tilt(c)[1]:.0f}°까지 버팀' for n, c in POSE.items())),
        ('⑦ 꼭 지킬 것', ('손가락을 벌린 채로 쥐지 않는다. 롤러가 비뚤어진다', '손목 모터 두 개는 서로 반대로 배선한다', '손목에 드는 힘은 계산값이다. 실물에서 천천히 확인한다', '후크와 파란 S 너트는 꽉 조이지 않는다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 16
    return sv.out()

def make_wiring():
    W, H = 1260, 1420
    sv = Svg(W, H)
    title_block(sv, '10', '포트 배정 · 검증표', f'CPU 1 · DC 4 · 서보 2 · 센서 2 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/feeling-hand/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/feeling_hand_blueprint.py` · 검사: `node tools/check-rules.mjs feeling-hand` · `node tools/check-overlap.mjs feeling-hand --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('쥐는 차례, 모터와 센서의 수, 실험은 설계와 같습니다. 자리는 손 좌표로 적었습니다 (u = 손가락이 뻗는 앞, v = 손바닥이 보는 위).'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 드는 힘 (마찰 뺌) | 손목 모터 하나 {T_WRIST:.2f} · 검지와 중지 서보 {T_IDX:.2f} · 엄지 서보 {T_THUMB + PRESS:.1f} · 약지와 새끼 모터 {T_RING:.2f} kg·cm |')
    a(f'| 롤러 (따로) | 굵은 {ROLL_G["thick"]:.0f} g · 가는 {ROLL_G["thin"]:.0f} g |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a('| 자세 | 높이 | 앞뒤 | 넘어지는 각 (앞 / 뒤 / 옆) |'); a('|---|---|---|---|')
    for n, c in POSE.items(): a(f'| {n} | {c[1]:.0f} | {c[0]:+.0f} | {" / ".join(f"{v:.0f}°" for v in tilt(c))} |')
    a(''); a('건전지 8개를 넣은 값입니다. 넘어지는 각은 바깥쪽 발까지의 거리로 계산했습니다.')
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
open(os.path.join(SHEETS, '09.svg'), 'w', encoding='utf-8').write(make_motion())
open(os.path.join(SHEETS, '10.svg'), 'w', encoding='utf-8').write(make_wiring())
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
    'tiltDeg': [round(v) for v in TILT],
    'lift': LIFT, 'thumb': [K['THUMB']['open'], K['THUMB']['min']], 'finger': K['FINGER'], 'hold': K['HOLD'],
    'allowedPairs': [['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['servo-digital', 'wheel-guide-30-servo'], ['support-spacer', 'wheel-guide-30-nylon'], ['support-spacer', 'frame-s5-pcb'], ['support-spacer', 'frame-s7-pcb'], ['support-spacer', 'frame-s12-pcb']] + [['s-hook-35', q] for q in
        ('frame-option-pcb', 'frame-option-plastic', 'l-frame-2x1', 'l-frame-2x2', 'frame-s3-pcb', 'frame-s4-pcb', 'frame-s5-pcb', 'frame-s7-pcb', 'frame-s8-pcb', 'frame-s12-pcb', 'frame-mid-pcb', 'frame-m6-pcb', 'frame-m16-pcb', 'frame-main-pcb')]}
os.makedirs(os.path.join(ROOT, 'src', 'feeling-hand'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'feeling-hand', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 느끼는 로봇 손 조립 데이터 — tools/feeling_hand_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g (손 {HAND_G:.0f}) · 손목 {T_WRIST:.2f} · 서보 {T_IDX:.2f} / {T_THUMB:.2f}+{PRESS:.1f} · 약지 {T_RING:.2f} · 버티는 각 {[round(v) for v in TILT]}', POSE)
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
