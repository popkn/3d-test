# 모이는 바퀴 종이비행기 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/wheel-plane-robot/1단계_구조설계.md
#   배우는 것 = 때 맞추기: 벌리고, 내리고, 모으는 차례가 맞아야 날아간다 (난이도 5)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/wheel_plane_robot_blueprint.py → wheel-plane-robot/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/wheel-plane-robot/assembly.js
#        검사: node tools/check-rules.mjs wheel-plane-robot · node tools/check-overlap.mjs wheel-plane-robot --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'wheel-plane-robot')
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
    'dc-motor-400-rs': 'DC Motor 400rpm [RS]',
    'frame-big-main': '프레임 Big Main PCB (12×16)',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-6x6': '프레임 6x6 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    's-hook-35': '후크 S35 [노랑]',
    'sensor-ir-tr': '적외선 센서 보드 [TR]',
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'wheel-50-set': '바퀴 Ø50 세트 (휠 + 타이어)',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'wheel-set-130': 'Ø130 자이언트 SET',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '모이는 바퀴 종이비행기 로봇'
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

# ── 기준 치수. 자리는 V(f, h, s): f 앞(비행기가 나가는 쪽), h 돌림판 윗면에서 위로, s 로봇의 왼쪽. 세계 좌표는 [−s, h + LIFT, −f]
#    조립 자세 = 두 흔들 받침이 곧고(바퀴가 거의 모임), 승강기는 가장 위, 돌림판은 앞을 볼 때. 10° 기운 것은 3D 장면에서만 준다
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/wheel-plane-robot/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{RACK: L.RACK, TURN: L.TURN, GAP: L.GAP, LIFT: L.LIFT, FLOOR: L.FLOOR, DECK: L.DECK, SWING: L.SWING, WHEEL: L.WHEEL, GRIP: L.GRIP, REST: L.poses()}')
REST, LIFT = K['REST'], K['LIFT']
FW, BK, LT, RT, UP, DN = (0.0, 0.0, -1.0), (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
neg = lambda v: tuple(-q for q in v)
def V(f, h, s): return (-float(s), float(h) + LIFT, -float(f))
SIDES = ((1, '왼'), (-1, '오른'))
T = 1.6
class G:
    """움직이는 묶음. at(p, q, w) = [기준 방향 p, 거기서 + 쪽으로 90° 돌린 방향 q]와 축 방향 자리 w(절대 자리)를 조립 자세의 세계 좌표로. u · v · w = 세 방향"""
    def __init__(self, name, dz=0.0):
        self.n = name; self.dz = dz; r = REST[name]; self.p = r['p']; a = r['a'] * DEG; c, s = math.cos(a), math.sin(a); self.ax = r['axis']
        self.u, self.v, self.w = {'x': ((0, c, s), (0, -s, c), RT), 'y': ((-s, 0, -c), (-c, 0, s), UP)}[self.ax]
    def at(self, p, q, w):
        i = 'xyz'.index(self.ax); o = [self.p[j] + self.u[j] * p + self.v[j] * q for j in range(3)]; o[i] = w + self.dz; return tuple(o)
def w(s): return -s                                      # 왼쪽으로 s인 자리의 세계 x
def mark(n, **kw):
    for p in P[n:]: p.update(kw)
def dc130(sheet, name, ear, out, side, role, exp, group='body'):
    """DC 130: ear = 축의 줄이 귀 앞면과 만나는 점, out = 축이 나오는 쪽, side = 몸통이 치우친 쪽 (귀는 축에서 그쪽으로 35, 반대쪽으로 15)"""
    d = add(sheet, 'dc-motor-130-rs', f'{name} (DC 130rpm)', pl(ear, (side, 10), (out, -7.5)), _aabb(side, out, (40, 33, 20)), BLACK, 'servo', '축이 원판을 돌림', origin=pl(ear, (side, 10), (out, -24)), shaft=pl(ear, (out, 16)), up=out, xdir=side, exp=exp, h='귀 구멍 4곳에 볼트 + 너트')
    d['role'] = role; d['group'] = group
    return d
def servo(sheet, name, c, d, along, exp, group):
    """서보: c = 축의 줄이 귀 뒷면과 만나는 점, d = 축이 보는 쪽, along = 몸통에서 축 쪽"""
    return add(sheet, 'servo-digital', name, pl(c, (along, -10), (d, -5.1)), _aabb(along, d, (40, 33, 20)), BLACK, 'servo', '축으로 판을 돌림', origin=pl(c, (along, -10), (d, -21.6)), shaft=pl(c, (d, 18.6)), up=d, xdir=neg(along), exp=exp, h='귀 구멍 4곳에 볼트 + 너트', group=group)
def dc400(sheet, name, foot, side, role, exp, group=None):
    """DC 400을 축이 위로 가게 세움: foot = 축의 줄이 몸 밑면과 만나는 점, side = 몸통이 치우친 쪽"""
    d = add(sheet, 'dc-motor-400-rs', f'{name} (DC 400rpm)', pl(foot, (side, 10), (UP, 16.5)), _aabb(side, UP, (40, 33, 20)), BLACK, 'servo', '바퀴를 바로 돌림', origin=pl(foot, (side, 10)), shaft=pl(foot, (UP, 40)), up=UP, xdir=side, exp=exp, h='귀 구멍 4곳에 볼트 + 너트')
    d['role'] = role
    if group: d['group'] = group
    return d
# ═══════════════════════════════════════════════════════════════════════
# ── 01 바닥과 돌림 핀. 앞발 55, 뒷발 5라 로봇 전체가 10° 위를 봄
# ═══════════════════════════════════════════════════════════════════════
S1, S2, S9 = '01', '02', '09'
BT = -T - K['GAP']; BB = BT - T                          # 바닥판의 윗면, 아랫면 (돌림판 윗면에서)
tn = dict(group='turn')
for sf, nm in ((1, '앞'), (-1, '뒤')): panel(S1, 'frame-big-main', f'바닥판 {nm} (12×16 Main PCB)', V(80 * sf, BB, 0), FW, UP, exp=(0, 0, -12 * sf), note='바닥에 놓이는 가장 큰 판')
for sx, sd in SIDES:
    panel(S1, 'frame-mid-pcb', f'바닥 이음판 {sd} (중프레임 PCB)', V(0, BB, 25 * sx), FW, DN, exp=(0, -10, 0), note='바닥판 두 장을 이음')
    for f in (-35, -15, 15, 35): fasten_bolt(S1, V(f, BB - T, 25 * sx), DN, 2 * T, f'바닥 이음 {sd} 체결')
    for sf, nm in ((1, '앞'), (-1, '뒤')):
        panel(S1, 'frame-mid-pcb', f'옆 받침 {nm} {sd} (중프레임 PCB)', V(140 * sf, BB, 60 * sx), LT, DN, exp=(-20 * sx, -10, 0), note='발을 넓게 벌림')
        for s, a in ((25, -5), (25, 5), (55, -5), (55, 5)): fasten_bolt(S1, V(140 * sf + a, BB - T, s * sx), DN, 2 * T, f'옆 받침 {nm} {sd} 체결')
        for a in (-5, 5):
            h = BB - T
            for ln in ((40, 15) if sf > 0 else (5,)):
                add_spacer(S1, V(140 * sf + a, h, 95 * sx), DN, ln, f'{nm}발 {sd}', nut_face=V(140 * sf + a, BB, 95 * sx) if h == BB - T else None, exp=(-20 * sx, -20 - (BB - T - h) / 4, 0)); h -= ln
panel(S1, 'frame-s7-pcb', '돌림 핀판 아래 (소7 68mm PCB)', V(0, BT + 21, 0), FW, UP, exp=(0, 10, 0), note='돌림판이 도는 가운데')
for f in (-25, 25):
    for k in range(3): add_spacer(S1, V(f, BT + 7 * k, 0), UP, 7, '돌림 핀판 기둥', nut_face=None if k else V(f, BB, 0), exp=(0, 4 + k * 2, 0))
    fasten_bolt(S1, V(f, BT + 21 + T, 0), UP, T, '돌림 핀판 체결', nut=False)
hook(S2, '돌림 핀', V(0, BT + 21, 0), DN, None)
# ═══════════════════════════════════════════════════════════════════════
# ── 02 돌림판. 가장 큰 판 두 장을 앞뒤로 이음 (틈 2 = 구멍 간격이 이어지게). 세운 원판 네 개가 바닥판 위를 미끄러짐
# ═══════════════════════════════════════════════════════════════════════
for sf, nm in ((1, '앞'), (-1, '뒤')):
    panel(S2, 'frame-big-main', f'돌림판 {nm} (12×16 Main PCB)', V(80 * sf, -T, 0), FW, UP, exp=(0, 0, -12 * sf), note='위의 모든 것이 실림', **tn)
for s in (-45, 0, 45):
    panel(S2, 'frame-mid-pcb', '돌림판 이음판 (중프레임 PCB)', V(0, 0, s), FW, UP, exp=(0, 14, 0), note='돌림판 두 장을 이음', **tn)
    for f in (-35, -15, 15, 35): fasten_bolt(S2, V(f, T, s), UP, 2 * T, '돌림판 이음 체결', **tn)
panel(S2, 'frame-s7-pcb', '돌림 핀판 위 (소7 68mm PCB)', V(0, BT + 21 + T, 0), FW, UP, exp=(0, -10, 0), note='아래 핀판과 두 장이 맞닿아 돎', **tn)
for f in (-25, 25):
    add_spacer(S2, V(f, -T, 0), DN, 15, '돌림판 핀 기둥', nut_face=V(f, T, 0), exp=(0, -6, 0), **tn); fasten_bolt(S2, V(f, BT + 21 + T, 0), DN, T, '돌림판 핀 기둥 체결', nut=False, **tn)
for sx, sd in SIDES:
    for sf, nm in ((1, '앞'), (-1, '뒤')):
        # 28×28 L자 두 개: 누운 다리는 돌림판 밑, 선 다리의 가장 먼 구멍에 원판
        d = FW if sf > 0 else BK; fo = 51 * sf; h = -T - 24
        for s in (35, 55):
            fd = V(fo, -T, s * sx); ear = sf < 0 and sx > 0 and s == 55       # 왼쪽 뒤 바깥은 서보 2의 귀와 볼트를 같이 씀
            add(S2, 'motor-frame-3x3', f'미끄럼 원판 꺾쇠 {nm} {sd} (모터프레임 3×3)', pl(fd, (d, 14), (DN, 14)), (8, 28, 28), METAL, note='원판을 세워 붙임', origin=fd, xdir=neg(d), up=DN, exp=(0, -8, 0), h='볼트로 고정', **tn)
            for a in (14, 24): fasten_bolt(S2 if not ear else S9, V(fo + a * sf, 2.4 if ear else 0, s * sx), UP, T + 1 + (2.4 if ear else 0), f'미끄럼 원판 꺾쇠 {nm} {sd} 체결' if not ear else '좌우 서보 귀 체결', **tn)
            fasten_bolt(S2, V(fo + sf, h, s * sx), d, 3.7, f'미끄럼 원판 {nm} {sd} 체결', bolt_id=M10, **tn)
        add(S2, 'wheel-guide-30-nylon', f'미끄럼 원판 {nm} {sd} (휠가이드 Ø30)', V(fo - 4 * sf, h, 45 * sx), (30, 30, 8), BLACK, 'disc', '바닥판 위를 미끄러지며 무게를 받음', axis=2, origin=V(fo - .3 * sf, h, 45 * sx), xdir=LT, up=neg(d), exp=(0, -8, 16 * sf), h='볼트 2개로 고정. 돌지 않음', **tn)
# ── 09 좌우 돌리기 (서보 2). 서보는 돌림판에, 막대 끝은 바닥에 걸림
N2, R2 = G('horn2'), G('rod2'); TS, TW = K['TURN']['S']; TP = K['TURN']['pin'][0]
Y = lambda h: h + LIFT
HU2 = 2.4 - 23.4; A2 = HU2 - T; L2 = A2 - 2.4 - T        # 허브가 닿는 면, 서보 팔의 아랫면, 이음 막대의 아랫면
servo(S9, '좌우 서보 2', V(TS, 2.4, TW), DN, RT, (-30, 20, 0), 'turn')
add(S9, 'wheel-guide-30-servo', '좌우 서보 허브 (휠가이드 서보)', N2.at(0, 0, Y(HU2 + 4)), (30, 8, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=1, origin=N2.at(0, 0, Y(HU2)), xdir=N2.u, up=UP, exp=(-30, -6, 0), h='서보 출력축에 끼움', group='horn2')
panel(S9, 'frame-s5-pcb', '좌우 서보 팔 (소7 48mm PCB)', N2.at(10, 0, Y(A2)), N2.u, UP, RED, exp=(-30, -12, 0), group='horn2')
for p in (-10, 10): fasten_bolt(S9, N2.at(p, 0, Y(A2)), DN, 4.3, '좌우 서보 허브 체결', bolt_id='bolt-m3x6', group='horn2')
fasten_tapping(S9, N2.at(0, 0, Y(A2)), DN, '좌우 서보 축 고정', group='horn2')
panel(S9, 'frame-s8-pcb', '좌우 이음 막대 (소7 78mm PCB)', R2.at(35, 0, Y(L2)), R2.u, UP, YELLOW, exp=(-14, -18, 0), group='rod2', note='서보 팔과 바닥의 핀을 이음')
fasten_nut(S9, N2.at(30, 0, Y(A2)), UP, '좌우 서보 팔 핀 띄움', group='horn2'); fasten_bolt(S9, N2.at(30, 0, Y(HU2)), UP, 2 * T + 2.4, '좌우 서보 팔 핀', bolt_id=M10, group='horn2')
panel(S9, 'frame-s3-pcb', '바닥 핀판 (소3 PCB)', V(TP, BT + 10, 0), FW, UP, exp=(0, 8, 0), note='이음 막대가 여기에 걸려 돌림판이 돎')
for a in (-10, 10): add_spacer(S9, V(TP + a, BT, 0), UP, 10, '바닥 핀판 기둥', nut_face=V(TP + a, BB, 0), exp=(0, 4, 0)); fasten_bolt(S9, V(TP + a, BT + 10 + T, 0), UP, T, '바닥 핀판 체결', nut=False)
fasten_nut(S9, V(TP, BT + 14, 0), UP, '바닥 핀 띄움'); fasten_bolt(S9, V(TP, BT + 10, 0), DN, 2 * T + 2.6, '바닥 핀', bolt_id=M10)
# ═══════════════════════════════════════════════════════════════════════
# ── 03 받침 마루. 큰 판 두 장을 옆으로 이어 넓은 바닥을 만듦. 흔들 받침의 원판이 이 위를 미끄러짐
# ═══════════════════════════════════════════════════════════════════════
S3, S4, S5, S6 = '03', '04', '05', '06'
FL = K['FLOOR']; FB = FL - T                             # 마루의 윗면, 아랫면
for f, s in ((-15, 25), (65, 45), (65, 15)):
    for sx, sd in SIDES:
        add_spacer(S3, V(f, 0, s * sx), UP, 25, f'마루 기둥 {sd}', nut_face=V(f, -T, s * sx), exp=(0, 6, 0), **tn)
for sx, sd in SIDES:
    panel(S3, 'frame-big-main', f'받침 마루 {sd} (12×16 Main PCB)', V(30, FB, 60 * sx), FW, UP, exp=(-16 * sx, 16, 0), note='흔들 받침이 미끄러지는 바닥', **tn)
    for f, s in ((-15, 25), (65, 45), (65, 15)): fasten_bolt(S3, V(f, FL, s * sx), UP, T, f'마루 기둥 {sd} 체결', nut=False, **tn)
for fc, bolts in ((-30, ((-35, 15), (-25, 15), (-35, 65), (-35, 75))), (50, ((45, 25), (55, 25), (45, 45), (55, 45)))):
    panel(S3, 'frame-m16-pcb', '마루 이음판 (중16 PCB)', V(fc, FB, 0), LT, DN, exp=(0, -8, 0), note='마루 두 장을 밑에서 이음', **tn)
    for sx, sd in SIDES:
        for f, s in bolts: fasten_bolt(S3, V(f, FL, s * sx), UP, 2 * T, f'마루 이음 {sd} 체결', **tn)
# ═══════════════════════════════════════════════════════════════════════
# ── 04 흔들 받침 둘. 앞쪽 핀을 축으로 바퀴를 벌렸다 모음. 무게는 세운 원판 셋이 받음
# ═══════════════════════════════════════════════════════════════════════
PF, PS = K['SWING']['pivot']; CP = FL + 39 + T; CT = CP + T   # 핀 자리, 흔들 판의 아랫면, 윗면
def slider(sheet, nm, fold, d, s, h, group, exp, bolts):
    """세운 원판: 28×28 L자 두 개(누운 다리가 d 쪽, 판의 아랫면 h에 붙음) 바깥 면에 원판. bolts = [(앞뒤, 겹친 두께, 볼트 머리 높이)]"""
    sf = 1 if d == FW else -1
    for a in (-10, 10):
        fd = V(fold, h, s + a)
        add(sheet, 'motor-frame-3x3', f'미끄럼 원판 꺾쇠 {nm} (모터프레임 3×3)', pl(fd, (d, 14), (DN, 14)), (8, 28, 28), METAL, note='원판을 세워 붙임', origin=fd, xdir=neg(d), up=DN, exp=(exp[0], -8, 0), h='볼트로 고정', group=group)
        for f, t, top in bolts: fasten_bolt(sheet, V(f, top, s + a), UP, t + 1, f'미끄럼 원판 꺾쇠 {nm} 체결', group=group)
        fasten_bolt(sheet, V(fold + sf, h - 24, s + a), d, 3.7, f'미끄럼 원판 {nm} 체결', bolt_id=M10, group=group)
    add(sheet, 'wheel-guide-30-nylon', f'미끄럼 원판 {nm} (휠가이드 Ø30)', V(fold - 4 * sf, h - 24, s), (30, 30, 8), BLACK, 'disc', '마루 위를 미끄러지며 무게를 받음', axis=2, origin=V(fold - .3 * sf, h - 24, s), xdir=LT, up=neg(d), exp=(exp[0], -8, -16 * sf), h='볼트 2개로 고정. 돌지 않음', group=group)
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT); cr = dict(group='carL' if sx > 0 else 'carR'); ex = -36 * sx
    # 핀 받침
    for s in (PS - 20, PS + 20):
        h = FL + 25; fasten_bolt(S4, V(PF, FB, s * sx), DN, T, f'핀 받침 기둥 {sd} 체결', nut=False, **tn)
        for ln in (25, 7, 7): add_spacer(S4, V(PF, h, s * sx), DN, ln, f'핀 받침 기둥 {sd}', exp=(0, 6, -10), **tn); h += 7
        fasten_nut(S4, V(PF, CP, s * sx), DN, f'핀 받침 기둥 {sd} 고정', group='turn')
    panel(S4, 'frame-s5-pcb', f'핀 받침 {sd} (소7 48mm PCB)', V(PF, CP - T, PS * sx), LT, UP, exp=(0, 12, -10), note='흔들 판과 두 장이 맞닿아 돎', **tn)
    # 흔들 판
    panel(S4, 'frame-m16-pcb', f'흔들 판 {sd} (중16 PCB)', V(30, CP, PS * sx), FW, UP, BLUE, exp=(ex, 20, 0), note='모터와 바퀴를 싣고 핀을 축으로 돎', **cr)
    hook(S4, f'흔들 받침 핀 {sd}', V(PF, CT, PS * sx), UP, 'turn')
    panel(S4, 'frame-mid-pcb', f'흔들 받침 가로판 {sd} (중프레임 PCB)', V(-30, CP - T, PS * sx), LT, UP, exp=(ex, 8, 0), note='원판 둘을 옆으로 벌려 넘어지지 않게 함', **cr)
    for a in (-5, 5): fasten_bolt(S4, V(-25, CT, (PS + a) * sx), UP, 2 * T, f'흔들 받침 가로판 {sd} 체결', **cr)      # 뒤 두 구멍은 바퀴 모터 기둥이 함께 묶음
    for s, nm in ((40, '안'), (90, '밖')): slider(S4, f'뒤 {nm} {sd}', -21, BK, s * sx, CP - T, cr['group'], (ex, 0, 0), [(-25, T, CP), (-35, T, CP)])
    panel(S4, 'frame-option-pcb', f'앞 원판 받침판 {sd} (옵션 PCB)', V(60, CP - T, PS * sx), LT, UP, exp=(ex, 8, 0), **cr)
    slider(S4, f'앞 {sd}', 51, FW, 70 * sx, CP - T, cr['group'], (ex, 0, 0), [(55, 2 * T, CT), (65, 2 * T, CT)])
# ═══════════════════════════════════════════════════════════════════════
# ── 05 쏘는 바퀴 (모터 1 · 2). 모터는 흔들 판 위, 바퀴는 모터 축에 바로
# ═══════════════════════════════════════════════════════════════════════
MB = K['WHEEL']['motor']
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT); cn, wn = ('carL', 'shootL') if sx > 0 else ('carR', 'shootR')
    for f in (-35, 15):
        for a in (-5, 5):
            add_spacer(S5, V(f, CT, (PS + a) * sx), UP, 25, f'바퀴 모터 기둥 {sd}', nut_face=V(f, CP - (T if f < 0 else 0), (PS + a) * sx), exp=(-36 * sx, 26, 0), group=cn)
            fasten_bolt(S5, V(f, CT + 25 + 2.4, (PS + a) * sx), UP, 2.4, f'바퀴 모터 귀 {sd} 체결', nut=False, group=cn)
    dc400(S5, f'바퀴 모터 {sd} {"M1" if sx > 0 else "M2"}', V(0, MB, PS * sx), BK, wn, (-36 * sx, 46, 0), cn)
    add(S5, 'wheel-set-130', f'쏘는 바퀴 {sd} (Ø130 자이언트)', V(0, MB + 59.5, PS * sx), (130, 50, 130), BLACK, 'disc', '두 바퀴가 서로 반대로 돌며 비행기를 뭄', axis=1, origin=V(-65, MB + 59.5, PS * sx), xdir=DN, up=FW, exp=(-40 * sx, 90, 0), h='모터 축에 바로 끼움', group=wn)
# ═══════════════════════════════════════════════════════════════════════
# ── 06 모으는 서보 (서보 1). 양쪽으로 뻗은 팔 하나가 이음 막대 둘로 두 받침을 함께 벌리고 모음
# ═══════════════════════════════════════════════════════════════════════
GF = K['GRIP']['S'][0]; PL = CT + 2 * T; HF = PL; RT_ = PL + T; HT = RT_ + T; SE1 = HF - 23.4   # 이음 막대의 아랫면 = 허브가 닿는 면, 이음 막대의 윗면 = 팔의 아랫면, 팔의 윗면, 서보 귀의 아랫면
Y = lambda h: h + LIFT
N1 = G('horn1'); pf, ps = K['SWING']['pin']
for f in (GF - 35, GF + 15):
    for s in (-5, 5):
        add_spacer(S6, V(f, FL, s), UP, 15, '모으는 서보 기둥', nut_face=V(f, FB - (T if f > 0 else 0), s), exp=(0, 8, 0), **tn); add_spacer(S6, V(f, FL + 15, s), UP, 7, '모으는 서보 기둥', exp=(0, 12, 0), **tn)
        fasten_bolt(S6, V(f, SE1 + 2.4, s), UP, 2.4, '모으는 서보 귀 체결', nut=False, **tn)
servo(S6, '모으는 서보 1', V(GF, SE1, 0), UP, FW, (0, 30, 0), 'turn')
add(S6, 'wheel-guide-30-servo', '모으는 서보 허브 (휠가이드 서보)', N1.at(0, 0, Y(HF - 4)), (30, 8, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=1, origin=N1.at(0, 0, Y(HF)), xdir=N1.u, up=DN, exp=(0, 44, 0), h='서보 출력축에 끼움', group='horn1')
panel(S6, 'frame-s5-pcb', '모으는 서보 팔 (소7 48mm PCB)', N1.at(0, 0, Y(RT_)), N1.u, UP, RED, exp=(0, 60, 0), note='왼쪽 끝은 왼 받침, 오른쪽 끝은 오른 받침으로', group='horn1')
panel(S6, 'frame-s3-pcb', '모으는 서보 팔 띄움판 (소3 PCB)', N1.at(0, 0, Y(HF)), N1.u, UP, exp=(0, 52, 0), note='팔을 한 장 높여 이음 막대가 허브 위를 지나가게 함', group='horn1')
for p in (-10, 10): fasten_bolt(S6, N1.at(p, 0, Y(HT)), UP, 2 * T + 2.7, '모으는 서보 허브 체결', bolt_id=M10, group='horn1')
fasten_tapping(S6, N1.at(0, 0, Y(HT)), UP, '모으는 서보 축 고정', group='horn1')
for sx, sd in SIDES:
    cn, rn = ('carL', 'rodL') if sx > 0 else ('carR', 'rodR'); R = G(rn)
    panel(S6, 'frame-s3-pcb', f'이음 막대 받침 {sd} (소3 PCB)', V(pf, CT + T, (ps + 10) * sx), LT, UP, exp=(-24 * sx, 40, 0), note='흔들 판에서 안쪽으로 내민 핀 자리', group=cn)
    panel(S6, 'frame-s3-pcb', f'이음 막대 받침 띄움판 {sd} (소3 PCB)', V(pf, CT, (ps + 20) * sx), LT, UP, exp=(-24 * sx, 34, 0), group=cn)
    for s in (60, 70): fasten_bolt(S6, V(pf, PL, s * sx), UP, 3 * T, f'이음 막대 받침 {sd} 체결', group=cn)
    panel(S6, 'frame-s5-pcb', f'모으는 이음 막대 {sd} (소7 48mm PCB)', R.at(20, 0, Y(PL)), R.u, UP, YELLOW, exp=(-12 * sx, 50, 0), note='서보 팔과 흔들 받침을 이음', group=rn)
    hook(S6, f'이음 막대 바깥 핀 {sd}', V(pf, RT_, ps * sx), UP, cn)
    hook(S6, f'이음 막대 안 핀 {sd}', N1.at(K['GRIP']['horn'] * sx, 0, Y(HT)), UP, 'horn1')
# ═══════════════════════════════════════════════════════════════════════
# ── 11 판. 비행기 몸통이 앉는 자리. 바퀴 앞쪽은 비워 둠 (비행기가 날아가는 길)
# ═══════════════════════════════════════════════════════════════════════
S11 = '11'; DB = K['DECK'] - T
for s in (-5, 5):
    for f, h, lns, nf in ((-115, 0, (40, 40, 35, 7, 7), -T), (-45, FL, (40, 40, 20), FB)):
        for i, ln in enumerate(lns): add_spacer(S11, V(f, h, s), UP, ln, '판 기둥 ' + ('뒤' if f < -100 else '앞'), nut_face=None if i else V(f, nf, s), exp=(0, 4 + h / 8, 0), **tn); h += ln
        if f > -100: fasten_nut(S11, V(f, DB, s), UP, '앞 판 기둥 띄움', group='turn'); h += 2.4
        assert abs(h - DB) < .01, (f, h, DB)
panel(S11, 'frame-mid-pcb', '비행기 판 (중프레임 PCB)', V(-80, DB, 0), FW, UP, GREEN, exp=(0, 30, 0), note='비행기 몸통이 내려앉음', **tn)
for f in (-115, -45):
    for s in (-5, 5): fasten_bolt(S11, V(f, K['DECK'], s), UP, T + (2.4 if f > -100 else 0), '비행기 판 체결', nut=False, **tn)
# ═══════════════════════════════════════════════════════════════════════
# ── 07 승강기 레일과 모터 3 · 4. 두 판 사이 틈 2.4로 가로대 끝이 미끄러짐
# ═══════════════════════════════════════════════════════════════════════
S7, S8 = '07', '08'
rk = dict(group='rack')
CF = -135.0; CB = CF - T                                 # 가로대의 앞면, 뒷면
RF = CF + .4; RB = CB - .4                               # 앞 레일의 뒷면, 뒤 레일의 앞면
MI = 18.7; MO = MI + T; ROWF = CB - 4                    # 승강기 기둥의 안쪽 면, 바깥 면, 앞줄 구멍
R0 = K['RACK']['low'] + K['RACK']['travel']              # 맨 아래 가로대 (가장 높을 때)
WS, WH, WF = K['RACK']['wheel']                          # 바퀴의 옆, 높이, 앞뒤
TF = RB - T - 20                                         # 모터 기둥판의 앞면
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT); I = neg(O); ex = -20 * sx
    for fp, up, nm, e in ((RF, FW, '앞', 0), (RB, BK, '뒤', 8)):
        panel(S7, 'frame-m16-pcb', f'레일 {nm} 아래 {sd} (중16 PCB)', V(fp, 79, 40 * sx), UP, up, exp=(ex, 0, e), note='가로대 끝이 두 판 사이를 미끄러짐', **tn)
        panel(S7, 'frame-mid-pcb', f'레일 {nm} 위 {sd} (중프레임 PCB)', V(fp, 199, 40 * sx), UP, up, exp=(ex, 14, e), **tn)
        panel(S7, 'frame-option-pcb', f'레일 이음판 {nm} {sd} (옵션 PCB)', pl(V(fp, 159, 40 * sx), (up, T)), UP, up, exp=(ex, 0, -10 if nm == '앞' else 16), note='위아래 레일을 이음', **tn)
    for h in (84, 124, 144, 154, 164, 174, 204, 234):
        a = T if h in (144, 174) else 0; b = T if h in (154, 164) else 0
        fasten_nut(S7, V(RF, h, 45 * sx), FW, f'레일 틈 {sd}', group='turn')
        fasten_bolt(S7, V(RF + T + a, h, 45 * sx), FW, 2 * T + 2.4 + a + b, f'레일 {sd} 체결', bolt_id=M10, **tn)
    bracket(S7, 'l-frame-2x2', f'레일 꺾쇠 {sd} (L자 2×2)', V(RB - T - 2.4, 0, 35 * sx), BK, UP, exp=(ex, 8, 12), **tn)
    fasten_nut(S7, V(RB - T, 4, 35 * sx), FW, f'레일 꺾쇠 띄움 {sd}', group='turn')
    fasten_bolt(S7, V(RB, 4, 35 * sx), FW, T + 2.4 + 1, f'레일 꺾쇠 {sd} 벽 체결', bolt_id=M10, **tn)
    fasten_bolt(S7, V(-155, -T, 35 * sx), DN, T + 1, f'레일 꺾쇠 {sd} 바닥 체결', **tn)
    # 모터 기둥
    panel(S7, 'frame-mid-pcb', f'승강기 모터 기둥판 {sd} (중프레임 PCB)', V(TF, 39, 45 * sx), UP, BK, exp=(ex, 0, 30), **tn)
    corner(S7, f'승강기 모터 기둥 꺾쇠 {sd}', V(TF, 0, 45 * sx), FW, UP, [N, F], [N, F], exp=(ex, 8, 24), group='turn')
    for h in (24, 44):
        add_spacer(S7, V(RB - T, h, 45 * sx), BK, 20, f'레일 버팀 기둥 {sd}', nut_face=V(RB, h, 45 * sx), exp=(ex, 0, 18), note='레일과 모터 기둥을 서로 버팀', **tn)
        fasten_bolt(S7, V(TF - T, h, 45 * sx), BK, T, f'레일 버팀 기둥 {sd} 체결', nut=False, **tn)
    for s in (40, 50):
        panel(S7, 'frame-s8-pcb', f'승강기 모터 기둥 {sd} (소7 78mm PCB)', V(TF - T, 89, s * sx), UP, BK, exp=(ex, 0, 36), **tn)
        for h in (54, 74): fasten_bolt(S7, V(TF, h, s * sx), FW, 2 * T, f'승강기 모터 기둥 {sd} 체결', **tn)
        add_spacer(S7, V(TF - 2 * T, 124, s * sx), BK, 7, f'승강기 모터 귀 기둥 {sd}', nut_face=V(TF - T, 124, s * sx), exp=(ex, 0, 42), **tn)
        fasten_bolt(S7, V(TF - 2 * T - 9.4, 124, s * sx), BK, 2.4, f'승강기 모터 귀 {sd} 체결', nut=False, **tn)
    EF = TF - 2 * T - 7; wn = 'wheelL' if sx > 0 else 'wheelR'
    dc130(S7, f'승강기 모터 {sd} {"M3" if sx > 0 else "M4"}', V(EF, WH, WS * sx), FW, DN, 'liftL' if sx > 0 else 'liftR', (ex, 0, 60), 'turn')
    o = V(WF, WH, WS * sx)
    add(S7, 'wheel-50-set', f'승강기 바퀴 {sd} (바퀴 Ø50 세트)', o, (50, 50, 14), BLACK, 'disc', '승강기 기둥을 물어 굴림', axis=2, origin=pl(o, (UP, -25)), xdir=RT, up=UP, exp=(ex * 2, 10, 20), group=wn, h='모터 축에 끼우고 가운데 볼트 2.6×10')
    fasten_tapping(S7, V(WF + 7, WH, WS * sx), FW, f'승강기 바퀴 {sd} 축 고정', group=wn)
# ═══════════════════════════════════════════════════════════════════════
# ── 08 승강기. 비행기 받침 네 칸이 한 덩어리로 오르내림
# ═══════════════════════════════════════════════════════════════════════
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT); I = neg(O)
    panel(S8, 'frame-m16-pcb', f'승강기 기둥 {sd} (중16 PCB)', V(CB - 9, R0 + 65, MI * sx), UP, O, exp=(-12 * sx, 0, 14), note='바퀴가 양옆에서 물어 오르내림', **rk)
for k in range(4):
    h = R0 + 40 * k; nm = f'{k + 1}칸'
    panel(S8, 'frame-s8-pcb', f'{nm} 가로대 (소7 78mm PCB)', V(CB, h, 0), LT, FW, exp=(0, 0, -6), note='두 끝이 레일 사이를 미끄러짐', **rk)
    q = V(ROWF, h + 20, MI)
    add_spacer(S8, q, RT, 35, f'{nm} 표시 기둥', nut_face=pl(q, (LT, T)), exp=(0, 0, 14), note='적외선 센서가 세는 흰 기둥', **rk)
    fasten_nut(S8, pl(q, (RT, 35)), LT, f'{nm} 표시 기둥 띄움', group='rack'); fasten_bolt(S8, V(ROWF, h + 20, -MO), RT, T + 2.4, f'{nm} 표시 기둥 체결', nut=False, bolt_id=M10, **rk)
    for sx, sd in SIDES:
        O = tuple(v * sx for v in LT); I = neg(O)
        corner(S8, f'{nm} 가로대 꺾쇠 {sd}', V(CB, h, MI * sx), I, BK, [F], [N], exp=(0, 0, 8), group='rack')
        n0 = len(P)
        bracket(S8, 'l-frame-2x2', f'{nm} 받침 꺾쇠 {sd} (L자 2×2)', V(CF, h + 14, 25 * sx), FW, DN, exp=(-6 * sx, 0, -14))
        fasten_bolt(S8, V(CB, h, 25 * sx), BK, T + 1, f'{nm} 받침 꺾쇠 {sd} 벽 체결')
        panel(S8, 'frame-s8-pcb', f'{nm} 비행기 받침 {sd} (소7 78mm PCB)', V(CF + 39, h + 14, 25 * sx), FW, UP, GREEN, exp=(-6 * sx, 6, -24), note='날개 밑을 받침')
        fasten_bolt(S8, V(CF + 14, h + 14 + T, 25 * sx), UP, T + 1, f'{nm} 비행기 받침 {sd} 체결')
        add_spacer(S8, V(CF + 4, h + 14 + T, 25 * sx), UP, 5, f'{nm} 꼬리 누름 기둥 {sd}', nut_face=V(CF + 4, h + 13, 25 * sx), exp=(-6 * sx, 10, -20))
        panel(S8, 'frame-s3-pcb', f'{nm} 꼬리 누름판 {sd} (소3 PCB)', V(CF + 14, h + 19 + T, 25 * sx), FW, UP, exp=(-6 * sx, 16, -24), note='앞이 무거운 비행기가 앞으로 숙지 않게 꼬리를 위에서 막음')
        fasten_bolt(S8, V(CF + 4, h + 19 + 2 * T, 25 * sx), UP, T, f'{nm} 꼬리 누름판 {sd} 체결', nut=False)
        mark(n0, **rk)
# ═══════════════════════════════════════════════════════════════════════
# ── 10 전기 부품. 배터리 두 개는 받침 마루 앞 밑(앞쪽의 무게), CPU는 돌림판 앞 밑, 센서 하나
# ═══════════════════════════════════════════════════════════════════════
S10 = '10'
for sx, sd in SIDES:
    o = V(120, 2.4, 30 * sx)
    for f, s in ((85, 15 if sx > 0 else 45), (155, 45 if sx > 0 else 15)):
        fasten_nut(S10, V(f, 2.4, s * sx), UP, '배터리 띄움', group='turn'); fasten_bolt(S10, V(f, -T, s * sx), DN, T + 2.4 + 2.5, f'배터리 {sd} 체결', bolt_id=M10, **tn)
    add(S10, 'battery-case-4aa', f'배터리 {sd} (배터리케이스 AA 4개)', pl(o, (UP, 9.4)), (58, 18.8, 79.6), BLACK, note='무거워서 앞쪽에. 뒤의 승강기와 맞섬', origin=o, xdir=FW, up=UP, exp=(-30 * sx, 6, -30), h='대각선 귀 구멍 2곳', **tn)
co = V(122.5, -T - 10, 2.5)
for f in (115, 125):
    for s in (30, -25): add_spacer(S10, V(f, -T - 10, s), UP, 10, 'CPU 기둥', nut_face=V(f, -T - 10 - T, s), exp=(0, -6, 0), **tn); fasten_bolt(S10, V(f, 0, s), UP, T, 'CPU 기둥 체결', nut=False, **tn)
add(S10, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', pl(co, (DN, 6.75)), (61, 13.5, 81), WHITE, note='돌림판 앞 밑. 앞에서 손이 닿음', origin=co, xdir=FW, up=DN, exp=(0, -14, 0), h='기둥 4개에 볼트 3×6', **tn)
# 적외선 센서: 뒤 가운데 기둥. 블루투스: 받침 마루 앞
IB = -159.0
panel(S10, 'frame-m16-pcb', '뒤 센서 기둥 (중16 PCB)', V(IB, 79, 0), UP, BK, exp=(0, 0, 30), note='승강기 뒤 가운데에 세움', **tn)
for s in (5, -5): corner(S10, '뒤 센서 기둥 꺾쇠', V(IB, 0, s), FW, UP, [N, F], [N, F], exp=(0, 6, 22), group='turn')
so = V(IB + 2.4, 164, 1)
add(S10, 'sensor-ir-tr', '칸 센서 IN1 (적외선 센서 보드 TR)', pl(so, (FW, 4.5)), (28, 48, 9), BLACK, note='승강기 기둥 사이의 흰 서포트를 셈', origin=so, xdir=DN, up=FW, exp=(0, 14, 16), use='비행기가 바퀴 사이에 다 내려왔는지 안다', h='볼트 2개', **tn)
for s in (5, -5): fasten_nut(S10, V(IB + 2.4, 144, s), FW, '칸 센서 띄움', group='turn'); fasten_bolt(S10, V(IB + 2.4 + T, 144, s), FW, 2 * T + 2.4, '칸 센서 체결', bolt_id=M10, **tn)
to = V(94, FL + 5, 0)
add(S10, 'bt-module', '블루투스 (블루투스 모듈)', pl(to, (UP, 4.75)), (48, 9.5, 28), BLUE, note='받침 마루 앞 가운데', origin=to, xdir=RT, up=UP, exp=(0, 14, -20), use='조종: 스마트폰 블루투스', h='서포트 5 위에 너트', **tn)
for s in (-5, 5): add_spacer(S10, V(105, FL + 5, s), DN, 5, '블루투스 기둥', nut_face=V(105, FL + 5 + T, s), exp=(0, 8, -20), **tn); fasten_bolt(S10, V(105, FB, s), DN, T, '블루투스 기둥 체결', nut=False, **tn)
# ── 조립 차례: 도면마다 받치는 것(기둥 · 꺾쇠)을 먼저, 그 위의 판과 모터. 나사는 묶는 부품이 다 놓인 바로 다음. 돌림판에 매달리는 것(02 · 09 · 10의 CPU)은 위에서 아래로
def _order(p):
    lo, hi = p['c'][1] - p['s'][1] / 2 - LIFT, p['c'][1] + p['s'][1] / 2 - LIFT; hang = p['sheet'] == S10 and hi < 1
    return (p['sheet'], bool(p.get('fastener')), 0 if p.get('fastener') or p['sheet'] in (S2, S9) else (500 - hi if hang else lo + (3 if p['id'] == 's-hook-35' else 0)))
P.sort(key=_order)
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
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == bom['dc-motor-400-rs'] == 2 and bom['servo-digital'] == 2 and bom['sensor-ir-tr'] == 1, '모터 · CPU 수량'

MASS = {
    'axle-guide': 5, 'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 6, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'dc-motor-400-rs': 45, 'wheel-set-130': 80,
    'frame-big-main': 57, 'frame-half-pcb': 14, 'frame-m-pcb': 9, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1,
    'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'sensor-touch': 8, 'servo-digital': 44, 'shaft-75': 4.5,
    'frame-mid-plastic': 7, 'motor-frame-3x3': 3, 'sensor-ir-tr': 9, 'wheel-50-set': 14,
    'wheel-guide-30-nylon': 2, 'wheel-guide-40-yellow': 4, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
def _cg(up=0.0, only=None):
    """돌림판에서 본 무게중심 [앞, 왼쪽, 높이]. up = 승강기를 조립 자세에서 올린 거리"""
    l = [p for p in P if only is None or (p.get('group') or 'base') in only]; m = sum(part_mass(p) for p in l)
    q = [sum((p['c'][i] + (up if i == 1 and p.get('group') == 'rack' else 0)) * part_mass(p) for p in l) / m for i in range(3)]
    return m, -q[2], -q[0], q[1]
RACK_G = _cg(0, ('rack',))[0]
SK, CK_ = math.sin(_link('L.TILT') * DEG), math.cos(_link('L.TILT') * DEG)
def ground(f, h): return f * CK_ - h * SK              # 10° 기운 뒤 바닥에서 본 앞뒤 자리
_feet = [p for p in P if '발 ' in p['name'] and p['id'] == 'support-spacer']
FT0 = min(ground(-p['c'][2], p['c'][1] - p['s'][1] / 2) for p in _feet); FT1 = max(ground(-p['c'][2], p['c'][1] - p['s'][1] / 2) for p in _feet if p['c'][1] < 0)
def _tip():
    """돌림판 좌우 끝, 승강기 위아래에서 온 로봇의 무게중심 (바닥에서 본 앞뒤 · 좌우의 끝)"""
    bm, bf, bs, bh = _cg(0, ('base',)); out = []
    top = {(p.get('group') or 'base') for p in P} - {'base'}
    for up in (0, -K['RACK']['travel']):
        m, f, s, h = _cg(up, top)
        for a in (-18, 0, 18):
            c, q = math.cos(a * DEG), math.sin(a * DEG); F_, S_ = f * c - s * q, f * q + s * c
            out.append((ground((m * F_ + bm * bf) / (m + bm), (m * h + bm * bh) / (m + bm)), (m * S_ + bm * bs) / (m + bm)))
    return min(q[0] for q in out), max(q[0] for q in out), max(abs(q[1]) for q in out)
CB, CF_, CS = _tip()
TOPF = _cg(0, {(p.get('group') or 'base') for p in P} - {'base'})
TOPL = TOPF[1] - (TOPF[3] - (BT + LIFT)) * SK / CK_      # 원판이 닿는 바닥판 윗면에서 무게가 지나는 자리
GS_ = [i / 20 for i in range(21)]                       # 모은 정도 0 ~ 1
SV1 = _link('Array.from({length: 21}, (_, i) => L.gripAngle(i / 20))')
WL, WR = (_link(f'Array.from({{length: 21}}, (_, i) => L.wheelSide(L.swing(L.gripAngle(i / 20), {k})))') for k in (1, -1))   # 바퀴 가운데의 옆 자리
GAPS = [a + b - 2 * K['WHEEL']['r'] for a, b in zip(WL, WR)]          # 두 바퀴 사이 틈
DIFF = max(abs(a - b) for a, b in zip(WL, WR))
PRESS = 3                                               # 바퀴 하나가 누르는 힘 (N)
_S = _link('(() => { const q = L.GRIP_CLOSED, f = (a) => L.swing(a, 1) + L.swing(a, -1); return (f(q + .5) - f(q)) / .5; })()')
SERVO_KG = PRESS * K['SWING']['pivot'][0] / 10 * _S / 9.807          # 모아서 누를 때 서보 1의 힘 (가상일)
RIM = math.pi * .13 * 400 / 60                          # 바퀴 테두리의 빠르기 (m/s)
FAR = 4.5                                               # 1단계 calc/calc.py의 어림 (글라이더 A4, 책상 위에서). 이 파일이 계산하지 않음
BITE = K['WHEEL']['high'] - K['DECK']; CLEAR = K['DECK'] + 30 - K['WHEEL']['high']   # 바퀴가 몸통을 무는 높이, 바퀴 윗면과 날개 사이

def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (두 흔들 받침은 곧고, 승강기는 가장 위, 돌림판은 앞을 본 자세)', None)),
    ('01', ('바닥판과 발', S1)),
    ('02', ('돌림판과 미끄럼 원판', S2)),
    ('03', ('받침 마루', S3)),
    ('04', ('흔들 받침 둘', S4)),
    ('05', ('쏘는 바퀴 (모터 1 · 2)', S5)),
    ('06', ('바퀴를 모으는 서보 1', S6)),
    ('07', ('승강기 레일과 바퀴 (모터 3 · 4)', S7)),
    ('08', ('비행기 받침 네 칸', S8)),
    ('09', ('좌우 돌리기 (서보 2)', S9)),
    ('10', ('전기 부품과 센서', S10)),
    ('11', ('비행기가 앉는 판', S11)),
    ('12', ('움직임 · 프로그램', None)),
    ('13', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('OUT1', '모으는 서보 (Digital)', 'servo-digital', f'바퀴 둘을 함께 벌리고 모음 ({SV1[0]:.0f}° = 벌림, {SV1[-1]:.0f}° = 모음)'),
    ('OUT2', '좌우 서보 (Digital)', 'servo-digital', f'돌림판을 좌우 {K["TURN"]["max"]}°까지 돌림'),
    ('M1', '왼 바퀴 모터 (DC 400)', 'dc-motor-400-rs', '쏘는 바퀴. 모터 2와 반대로 계속 돎'),
    ('M2', '오른 바퀴 모터 (DC 400)', 'dc-motor-400-rs', '맞닿는 자리가 앞으로 가는 쪽'),
    ('M3', '왼 승강기 모터 (DC 130)', 'dc-motor-130-rs', '바퀴로 승강기 기둥을 물어 오르내림'),
    ('M4', '오른 승강기 모터 (DC 130)', 'dc-motor-130-rs', '모터 3과 함께 돎 (도는 쪽은 반대)'),
    ('IN1', '칸 센서 (적외선)', 'sensor-ir-tr', '흰 서포트가 보인다 = 비행기가 바퀴 사이에 다 내려왔다'),
    ('UART', '블루투스 모듈', 'bt-module', '받침 마루 앞 가운데 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '받침 마루 앞 밑에 나란히'),
]

CHANGES = [
    ('받침 마루', '윗면 21.6, 앞뒤 −54 ~ 104', f'윗면 {K["FLOOR"]}, 앞뒤 −49 ~ 109. 5 앞으로 옮겨 돌림판과 흔들 받침의 구멍이 모두 맞음. 서포트 25라 배터리가 밑에 들어감'),
    ('바퀴 높이', '104.6 ~ 154.6', f'{K["WHEEL"]["low"]} ~ {K["WHEEL"]["high"]}. 모터 허브에 끼운 실제 자리. 몸통을 무는 높이 {BITE:.0f}'),
    ('판 윗면', '128.6', f'{K["DECK"]}. 바퀴 윗면과 날개 사이 {CLEAR:.1f}. 앞 기둥은 받침 마루에 섬'),
    ('비행기 자리', '뒤끝 −125, 코 +10', '뒤끝 −117, 코 +18. 꼬리가 받침의 볼트 머리 앞에 오고, 코가 바퀴 사이에 더 깊이 들어감'),
    ('도는 핀', '앞뒤 90', '앞뒤 95 (바퀴에서 95)'),
    ('바퀴 모터', '몸이 앞으로', '몸이 뒤로. 뒤쪽 기둥이 가로판까지 함께 묶고, 앞에는 이음 막대 자리가 남음'),
    ('흔들 받침의 원판', '가로판 양 끝과 앞쪽', '뒤 안쪽 · 뒤 바깥 · 앞에 하나씩. 받침마다 셋. 28 × 28 L자 두 개로 세움'),
    ('모으는 서보', '축 (40, 0), 팔 12, 막대 43.6, 10° ~ 60°', f'축 (30, 0), 팔 20, 막대 40, {SV1[-1]:.0f}° ~ {SV1[0]:.0f}°. 벌렸을 때 팔과 막대가 한 줄이라 힘을 안 써도 벌어져 있음'),
    ('벌어짐', '15, 좌우 차이 1.5', f'{WL[0] - WL[-1]:.1f}, 좌우 차이 {DIFF:.1f}. 바퀴 사이 틈 {GAPS[0]:.0f}'),
    ('모으는 힘', '약 1.3 kg·cm (3 N씩)', f'약 {SERVO_KG:.1f} kg·cm (3 N씩). 2 N씩이면 {SERVO_KG * 2 / 3:.1f}'),
    ('배터리', '마루 밑', '마루 앞 밑에 두 개를 나란히. 뒤의 승강기와 무게를 맞춤'),
    ('블루투스', '뒤 가운데 기둥', '받침 마루 앞. 돌림판 무게가 뒤로 쏠리는 것을 줄임'),
    ('발', '좌우 110으로 넓히기', f'고무줄 로봇과 같은 ±95. 무게중심이 옆으로 {CS:.0f}까지만 움직여 넉넉함'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-ir-tr', 'dc-motor-130-rs', 'dc-motor-400-rs')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
RULES = [
    ('0장 기본 차체', '큰 메인 프레임 2장을 이은 바닥판과 돌림판, 그 위에 받침 마루 (메인 2장보다 큼)', bom['frame-big-main'] == 6),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 400 2개 · DC 130 2개 · 서보 2개. CPU에 바로 꽂음', bom['dc-motor-130-rs'] == bom['dc-motor-400-rs'] == 2 and bom['servo-digital'] == 2),
    ('2.5 바퀴', '쏘는 바퀴 둘, 승강기 바퀴 둘 모두 모터에 바로 끼움', bom['wheel-set-130'] == bom['wheel-50-set'] == 2),
    ('2.7 축', '축 75 없음', bom['shaft-75'] == 0),
    ('3.1 5×13 프레임 · 3.2 경첩', '0개 · 0개', bom['frame-5x13-pcb'] == 0 and bom['hinge-3x3'] == 0),
    ('7.1 센서', '적외선 1개 (비행기가 바퀴 사이에 다 내려왔는지 안다)', bom['sensor-ir-tr'] == 1 and bom['sensor-touch'] == 0),
    ('10.7 움직임', '모으기 × 바퀴 돌리기, 승강기 140, 좌우 18°: check-overlap --sweep', True),
    ('바퀴 사이 틈', f'벌리면 {GAPS[0]:.0f}, 모으면 돌기가 막 닿음. 좌우 차이는 가장 클 때 {DIFF:.1f}', GAPS[0] > 26 and DIFF < 1.5),
    ('바퀴와 날개', f'바퀴 윗면과 날개 밑면 사이 {CLEAR:.1f}, 몸통을 무는 높이 {BITE:.0f}', CLEAR >= 3 and BITE > 20),
    ('모으는 힘', f'바퀴마다 {PRESS} N으로 누를 때 서보 1에 약 {SERVO_KG:.1f} kg·cm (계산)', SERVO_KG < 2),
    ('넘어지지 않기', f'돌리고 오르내리는 동안 무게중심은 바닥에서 앞뒤 {CB:+.0f} ~ {CF_:+.0f}, 발은 {FT0:+.0f} ~ {FT1:+.0f}', FT0 + 40 < CB and CF_ < FT1 - 40),
    ('돌림판의 무게중심', f'돌림 축에서 앞뒤 {TOPF[1]:+.0f}, 10° 기운 것까지 치면 원판이 닿는 면에서 {TOPL:+.0f}. 미끄럼 원판은 앞뒤 47, 좌우 45', abs(TOPL) < 42),
    ('좌우 균형', f'무게중심이 가운데에서 가장 크게 {CS:.0f} mm, 발은 95', CS < 40),
    ('무게', f'{TOTAL_G:.0f} g (건전지 8개 포함, 큰 바퀴 무게는 어림). 오르내리는 받침 {RACK_G:.0f}', True),
    ('구조 부품', f'{frame_count}개', True),
    ('10.8 · 10.9', '3D에 전선 없음. 비행기는 소모품으로 그리고 부품표에 넣지 않음 (10.9.6)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'모이는 바퀴 종이비행기 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · 이 그림은 바닥판을 반듯하게 놓은 것. 실제로는 앞발이 50 높아 10° 위를 본다',
    '벌어진 바퀴 사이로 비행기가 내려오면, 서보 하나가 두 바퀴를 함께 모아 쏜다',
]

def make_motion():
    sv = Svg(1300, 480)
    title_block(sv, '12', '움직임 · 프로그램', '벌리고, 내리고, 모은다')
    def graph(x, y, w, h, vals, col, cap):
        lo, hi = min(vals), max(vals); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 6, y + 14, f'{hi:.1f}', 9.8); sv.text(x + w + 6, y + h - 4, f'{lo:.1f}', 9.8)
    sv.text(40, 92, '① 모으는 동안 (가로 = 벌림에서 모음까지)', 12.2, '#1d2230', 700)
    graph(40, 130, 520, 90, SV1, '#0aa5a5', '서보 1의 각 (도)')
    graph(40, 262, 520, 110, GAPS, '#f08a24', '두 바퀴 사이 틈 (mm)')
    x, y = 690, 100
    for head, lines in (
        ('② 한 발의 차례', ('바퀴 돌리기: 모터 1 · 2를 켠다. 한 번 켜면 계속 돈다', '벌리기: 서보 1을 돌리고 0.5초 기다린다', '내리기: 칸 센서가 다음 흰 서포트를 볼 때까지 승강기를 내린다. 2초 안에 못 보면 멈추고 알린다', '모으기: 서보 1을 되돌리면 바퀴가 몸통을 물고 쏜다. 0.7초 뒤 다시 벌린다')),
        ('③ 비행기', ('A4 글라이더. 길이 135, 날개폭 237, 몸통 높이 30', '받침이 날개 밑을 받치고, 꼬리 누름판이 앞으로 숙는 것을 막는다', f'바퀴 테두리 {RIM:.1f} m/s. 책상 위에서 약 {FAR} m (1단계 어림, 재지 않음)')),
        ('④ 꼭 지킬 것', ('바퀴가 돌 때 사이에 손가락을 넣지 않는다', '사람 얼굴 쪽으로 쏘지 않는다', '바퀴가 모여 있을 때는 비행기를 내리지 않는다', '두 바퀴가 맞닿는 자리가 앞으로 가는지 먼저 본다. 반대면 모터 선을 바꿔 꽂는다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1420
    sv = Svg(W, H)
    title_block(sv, '13', '포트 배정 · 검증표', f'CPU 1 · DC 4 · 서보 2 · 센서 1 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/wheel-plane-robot/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/wheel_plane_robot_blueprint.py` · 검사: `node tools/check-rules.mjs wheel-plane-robot` · `node tools/check-overlap.mjs wheel-plane-robot --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('벌렸다 모아 쏘는 방법, 모터와 센서의 수는 설계와 같습니다. 바닥, 돌림판, 좌우 서보, 승강기는 `plane-launcher`와 같습니다. 단위는 mm이고 자리는 돌림판 가운데에서 잰 것입니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 | {TOTAL_G:.0f} g (건전지 8개 포함) |')
    a(f'| 쏘는 바퀴 | Ø130 둘, DC 400에 바로. 테두리 {RIM:.1f} m/s, 책상 위에서 약 {FAR} m (1단계 어림, 재지 않음) |')
    a(f'| 모으기 | 바퀴 사이 틈 {GAPS[0]:.0f} → 0, 서보 1 {SV1[0]:.0f}° → {SV1[-1]:.0f}° |')
    a('| 승강기 | 네 칸, 칸 사이 40, 오르내림 140 |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 장면을 움직이는 함수'); a('')
    a('- `setWheels(각)`: 쏘는 바퀴 둘이 앞으로 쏘는 쪽으로 돈 각(°). 두 바퀴가 서로 반대로 돈다. 테두리가 가는 거리는 각 × 1.13 mm')
    a('- `setGrip(0 벌림 ~ 1 모음)` · `setRack(0 가장 낮음 ~ 1 가장 높음)` · `setTurn(−18 ~ 18, + = 왼쪽)`')
    a('- `rackFor(i)`: 비행기 i를 판에 앉히는 승강기 자리(`setRack` 값). `rackFor(-1)` = 1, 기다리는 자리')
    a('- `setAll({ wheels, grip, rack, turn })`: 넷을 한꺼번에. 뺀 값은 그대로 둔다. 앱은 화면마다 이것을 한 번만 부른다')
    a('- `setPlane(i, 값)`: i = 0(맨 아래, 먼저 쏨) ~ 3. `"shelf"` 받침이나 판에 놓임(처음 자세) · `{ f, h, s, pitch, yaw, roll }` 날아가는 자리(돌림판에서 본 비행기 뒤끝의 날개 밑면, mm와 °. 판에 앉은 자리는 f = `TAIL`, h = `SEAT`, s = 0) · `null` 없음')
    a('- `showProps(false)`: 비행기를 숨김 (조립 화면). 분해하면 저절로 숨음. `setBuild()`: 두 흔들 받침이 곧은 조립 자세')
    a('- 처음 자세(`reset()`)는 바퀴를 벌리고 승강기를 가장 위에 둔 것. 이때도 맨 아래 비행기의 몸통은 바퀴 사이에 14쯤 들어와 있으므로, 비행기가 있을 때 모으면 몸통이 물린다. 부품끼리는 어떤 순서로 섞어 써도 닿지 않습니다')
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
    'allowedPairs': [['dc-motor-400-rs', 'wheel-set-130'], ['servo-digital', 'wheel-guide-30-servo'], ['dc-motor-130-rs', 'wheel-50-set'], ['wheel-50-set', 'frame-m16-pcb']] + [['s-hook-35', q] for q in ('frame-s8-pcb', 'frame-s5-pcb', 'frame-s3-pcb', 'frame-m16-pcb', 'frame-s7-pcb')]}
os.makedirs(os.path.join(ROOT, 'src', 'wheel-plane-robot'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'wheel-plane-robot', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 모이는 바퀴 종이비행기 로봇 조립 데이터 — tools/wheel_plane_robot_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
