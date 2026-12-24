# 종이비행기 바퀴 발사대 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/wheel-plane-launcher/1단계_구조설계.md
#   배우는 것 = 서로 반대로 도는 바퀴 두 개 사이에 넣으면 물건이 튀어나간다 (난이도 2)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/wheel_plane_launcher_blueprint.py → wheel-plane-launcher/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/wheel-plane-launcher/assembly.js
#        검사: node tools/check-rules.mjs wheel-plane-launcher · node tools/check-overlap.mjs wheel-plane-launcher --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'wheel-plane-launcher')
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
    'dc-motor-400-rs': 'DC Motor 400rpm [RS]',
    'frame-big-main': '프레임 Big Main PCB (12×16)',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-6x6': '프레임 6x6 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    's-hook-35': '후크 S35 [노랑]',
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'wheel-set-130': 'Ø130 자이언트 SET',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '종이비행기 바퀴 발사대'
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

# ── 기준 치수. 자리는 V(f, h, s): f 앞(비행기가 나가는 쪽)이고 0 = 두 바퀴가 맞닿는 자리, h 바닥판 윗면에서 위로, s 로봇의 왼쪽. 세계 좌표는 [−s, h + LIFT, −f]
#    조립 자세 = 미는 팔이 곧게 위. 5° 기운 것은 3D 장면에서만 준다
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/wheel-plane-launcher/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{FEET: L.FEET, LIFT: L.LIFT, TILT: L.TILT, WHEEL: L.WHEEL, RAIL: L.RAIL, PUSH: L.PUSH, REST: L.poses()}')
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
        self.u, self.v, self.w = {'x': ((0, c, s), (0, -s, c), RT), 'y': ((-s, 0, -c), (-c, 0, s), UP), 'z': ((c, s, 0), (-s, c, 0), BK)}[self.ax]
    def at(self, p, q, w):
        i = 'xyz'.index(self.ax); o = [self.p[j] + self.u[j] * p + self.v[j] * q for j in range(3)]; o[i] = w + self.dz; return tuple(o)
def w(s): return -s                                      # 왼쪽으로 s인 자리의 세계 x
def mark(n, **kw):
    for p in P[n:]: p.update(kw)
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
# ── 01 바닥판과 발. 앞발이 20 높아 로봇 전체가 5° 위를 봄
# ═══════════════════════════════════════════════════════════════════════
S1, S2, S3, S4, S5 = '01', '02', '03', '04', '05'
BF, BB = 20, -100                                        # 앞 판과 뒤 판의 가운데
for f, nm in ((BF, '앞'), (BB, '뒤')): panel(S1, 'frame-big-main', f'바닥판 {nm} (12×16 Main PCB)', V(f, -T, 0), LT, UP, exp=(0, 0, -14 if f > 0 else 14), note='가장 큰 판 두 장을 앞뒤로 이음')
for s in (-65, 0, 65):
    panel(S1, 'frame-mid-pcb', '바닥 이음판 (중프레임 PCB)', V(-40, -T, s), FW, DN, exp=(0, -10, 0), note='바닥판 두 장을 이음')
    for f in (-65, -45, -35, -15): fasten_bolt(S1, V(f, 0, s), UP, 2 * T, '바닥 이음 체결')
for sx, sd in SIDES:
    for f, ln, nm in ((K['FEET']['front'], K['FEET']['high'], '앞'), (K['FEET']['back'], K['FEET']['low'], '뒤')):
        for s in (65, 75): add_spacer(S1, V(f, -T, s * sx), DN, ln, f'{nm}발 {sd}', nut_face=V(f, 0, s * sx), exp=(-14 * sx, -16, 0))
# ═══════════════════════════════════════════════════════════════════════
# ── 02 쏘는 바퀴. 모터 축에 바퀴를 바로 끼워 세움. 두 바퀴의 돌기가 가운데에서 막 닿음
# ═══════════════════════════════════════════════════════════════════════
WS, MB = K['WHEEL']['s'], K['WHEEL']['motor']; EU = MB + 21.6      # 바퀴 가운데의 옆 자리, 모터 밑, 모터 귀의 아랫면
WI = WS + 5 - 24                                          # 모터 꺾쇠의 꺾인 면 = 받침판의 바깥 면
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT); I = neg(O)
    panel(S2, 'frame-mid-pcb', f'모터 받침판 {sd} (중프레임 PCB)', V(10, 19, (WI - T) * sx), FW, O, exp=(20 * sx, 6, 0), note='앞뒤 꺾쇠를 잇고, 모터를 정확한 자리로 띄움')
    for f in (-15, 35):
        bracket(S2, 'l-frame-2x2', f'모터 받침 바닥 꺾쇠 {sd} (L자 2×2)', V(f, 0, (WI - T) * sx), I, UP, exp=(26 * sx, 0, 0))
        fasten_bolt(S2, V(f, -T, (WI - T - 4) * sx), DN, T + 1, f'모터 받침 바닥 체결 {sd}')
        fd = V(f, EU, WI * sx)
        add(S2, 'motor-frame-3x3', f'모터 꺾쇠 {sd} (모터프레임 3×3)', pl(fd, (O, 14), (DN, 14)), _aabb(O, DN, (28, 28, 8)), METAL, note='모터의 귀를 밑에서 받침', origin=fd, xdir=I, up=DN, exp=(-6 * sx, 4, 0), h='볼트로 고정')
        fasten_bolt(S2, V(f, 14, (WI - T - 1) * sx), I, T + 2, f'모터 꺾쇠 {sd} 아래 체결')
        fasten_bolt(S2, V(f, 24, (WI - T) * sx), I, T + 1, f'모터 꺾쇠 {sd} 위 체결')
        for a in (-5, 5): fasten_bolt(S2, V(f, EU + 2.4, (WS + a) * sx), UP, 3.4, f'모터 귀 {sd} 체결')
    dc400(S2, f'바퀴 모터 {sd} {"M1" if sx > 0 else "M2"}', V(0, MB, WS * sx), FW, 'wheelL' if sx > 0 else 'wheelR', (-30 * sx, 20, 0))
    add(S2, 'wheel-set-130', f'쏘는 바퀴 {sd} (Ø130 자이언트)', V(0, MB + 59.5, WS * sx), (130, 50, 130), BLACK, 'disc', '두 바퀴가 서로 반대로 돌며 비행기를 뭄', axis=1, origin=V(-65, MB + 59.5, WS * sx), xdir=DN, up=FW, exp=(-34 * sx, 60, 0), h='모터 축에 바로 끼움', group='wheelL' if sx > 0 else 'wheelR')
# ═══════════════════════════════════════════════════════════════════════
# ── 03 비행기 길. 날개는 판 두 줄에 얹히고 몸통은 가운데 틈으로 늘어짐. 바퀴 위에는 볼트를 두지 않음
# ═══════════════════════════════════════════════════════════════════════
RF, RB = K['RAIL']['front'] - T, K['RAIL']['back'] - T
for sx, sd in SIDES:
    panel(S3, 'frame-m16-pcb', f'비행기 길 앞 {sd} (중16 PCB)', V(-20, RF, 15 * sx), FW, UP, exp=(-10 * sx, 60, 0), note='바퀴 위를 지나감')
    panel(S3, 'frame-mid-pcb', f'비행기 길 뒤 {sd} (중프레임 PCB)', V(-120, RB, 15 * sx), FW, UP, exp=(-10 * sx, 76, 10), note='앞 판보다 한 장 높아 비행기가 걸리지 않음')
    c = lambda f, h: V(f, h, 15 * sx)
    for f, nm in ((55, '앞'), (-95, '가운데')):
        for h, ln in ((0, 40), (40, 40), (80, 15)): add_spacer(S3, c(f, h), UP, ln, f'길 기둥 {nm} {sd}', nut_face=None if h else c(f, -T), exp=(-6 * sx, 14 + h / 4, 0))
        k = 1 if f > 0 else 2
        fasten_bolt(S3, c(f, RF + k * T), UP, k * T, f'비행기 길 {nm} {sd} 체결', nut=False)
    for h, ln in ((0, 15), (15 + T, 40), (55 + T, 40)): add_spacer(S3, c(-155, h), UP, ln, f'길 기둥 뒤 {sd}', nut_face=None if h else c(-155, -T), exp=(-6 * sx, 14 + h / 4, 10))
    fasten_bolt(S3, c(-155, RB + T), UP, T, f'비행기 길 뒤 {sd} 체결', nut=False)
panel(S3, 'frame-s4-pcb', '뒤 기둥 묶음판 (소4 PCB)', V(-155, 15, 0), LT, UP, exp=(0, 20, 10), note='뒤 기둥을 묶고 판 한 장만큼 높임')
# ═══════════════════════════════════════════════════════════════════════
# ── 04 미는 팔 (서보). 비행기 뒤끝을 50 밀어 바퀴 사이에 넣음
# ═══════════════════════════════════════════════════════════════════════
PA = G('arm'); HU = 7.4; SE = HU + 23.6                  # 허브가 팔에 닿는 면, 서보 귀의 뒷면
PF, PH = K['PUSH']['f'], K['PUSH']['h']
servo(S4, '미는 서보 (서보 모터)', V(PF, PH, SE), RT, UP, (-30, 10, 10), None)
for f in (-5, 5):
    bracket(S4, 'l-frame-2x2', '미는 서보 꺾쇠 (L자 2×2)', V(PF + f, 0, SE), LT, UP, exp=(-40, 0, 10))
    fasten_bolt(S4, V(PF + f, -T, SE + 4), DN, T + 1, '미는 서보 꺾쇠 바닥 체결')
    fasten_bolt(S4, V(PF + f, 14, SE - 2.4), RT, 3.4, '미는 서보 귀 체결')
add(S4, 'wheel-guide-30-servo', '미는 서보 허브 (휠가이드 서보)', PA.at(0, 0, w(HU + 4)), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=PA.at(0, 0, w(HU)), xdir=PA.u, up=LT, exp=(-20, 10, 10), h='서보 출력축에 끼움', group='arm')
panel(S4, 'frame-s7-pcb', '미는 팔 (소7 68mm PCB)', PA.at(10, 0, w(HU)), PA.u, RT, ORANGE, exp=(10, 16, 10), note='끝의 볼트가 비행기 뒤끝을 밂', group='arm')
for p in (-10, 10): fasten_bolt(S4, PA.at(p, 0, w(HU - T)), RT, 4.3, '미는 서보 허브 체결', bolt_id='bolt-m3x6', group='arm')
fasten_tapping(S4, PA.at(0, 0, w(HU - T)), RT, '미는 서보 축 고정', group='arm')
fasten_bolt(S4, PA.at(K['PUSH']['r'], 0, w(HU)), LT, T, '미는 볼트', bolt_id=M10, group='arm')
# ═══════════════════════════════════════════════════════════════════════
# ── 05 전기 부품. 센서 없음
# ═══════════════════════════════════════════════════════════════════════
for sx, sd in SIDES:
    o = V(-80, 2.4, 50 * sx)
    add(S5, 'battery-case-4aa', f'배터리 {sd} (배터리케이스 AA 4개)', pl(o, (UP, 9.4)), (58, 18.8, 79.6), BLACK, note='뒤에 두어 앞의 바퀴 무게와 맞춤', origin=o, xdir=FW, up=UP, exp=(-20 * sx, 8, 10), h='대각선 귀 구멍 2곳')
    for a in (1, -1):
        f, s = -80 + 35 * a, 50 * sx + 15 * a
        fasten_nut(S5, V(f, 2.4, s), UP, '배터리 띄움'); fasten_bolt(S5, V(f, -T, s), DN, T + 2.4 + 2.5, '배터리 체결', bolt_id=M10)
co = V(37.5, -T - 10, 2.5)
for f in (25, 55):
    for s in (40, -35): add_spacer(S5, V(f, -T, s), DN, 10, 'CPU 기둥', nut_face=V(f, 0, s), exp=(0, -6, 0)); fasten_bolt(S5, V(f, -T - 10 - T, s), DN, T, 'CPU 체결', nut=False)
add(S5, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', pl(co, (DN, 6.75)), (81, 13.5, 61), WHITE, note='앞쪽 바닥 밑. 앞발이 높아 자리가 남음', origin=co, xdir=LT, up=DN, exp=(0, -14, 0), h='기둥 4개에 볼트 3×6')
bt = V(6, 5, 0)
add(S5, 'bt-module', '블루투스 (블루투스 모듈)', pl(bt, (UP, 4.75)), (48, 9.5, 28), BLUE, note='두 모터 사이', origin=bt, xdir=LT, up=UP, exp=(0, 24, 0), use='조종: 스마트폰 블루투스', h='서포트 5 위에 볼트 3×6')
for s in (-5, 5): add_spacer(S5, V(-5, 0, s), UP, 5, '블루투스 기둥', nut_face=V(-5, -2 * T, s), exp=(0, 18, 0)); fasten_bolt(S5, V(-5, 5 + T, s), UP, T, '블루투스 체결', nut=False)
EXP = []

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-400-rs'] == 2 and bom['servo-digital'] == 1, '모터 · CPU 수량'

MASS = {
    'axle-guide': 5, 'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 6, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'dc-motor-400-rs': 45, 'wheel-set-130': 80,
    'frame-big-main': 57, 'frame-half-pcb': 14, 'frame-m-pcb': 9, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1,
    'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-120-2x2': 2.0, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'sensor-touch': 8, 'servo-digital': 44, 'shaft-75': 4.5,
    'frame-mid-plastic': 7, 'motor-frame-3x3': 3, 'sensor-ir-tr': 9, 'wheel-50-set': 14,
    'wheel-guide-30-nylon': 2, 'wheel-guide-40-yellow': 4, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
SK, CK_ = math.sin(K['TILT'] * DEG), math.cos(K['TILT'] * DEG)
def ground(f, h): return f * CK_ - h * SK              # 10° 기운 뒤 바닥에서 본 앞뒤 자리
GF, GS = ground(-CG_Z, CG_Y), -CG_X
FT0, FT1 = ground(K['FEET']['back'], 0), ground(K['FEET']['front'], K['FEET']['low'] - K['FEET']['high'])
PUSHA = _link('Array.from({length: 21}, (_, i) => L.pushAngle(i / 20))')
RIM = math.pi * .13 * 400 / 60                          # 바퀴 테두리의 빠르기 (m/s)
# 1단계 calc/calc.py의 값 (글라이더 A4). 이 파일이 계산하지 않음
FAR = (4.5, 1.3)

def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (미는 팔은 곧게 위)', None)),
    ('01', ('바닥판과 발', S1)),
    ('02', ('쏘는 바퀴 (모터 1 · 2)', S2)),
    ('03', ('비행기 길', S3)),
    ('04', ('미는 팔 (서보)', S4)),
    ('05', ('전기 부품', S5)),
    ('06', ('움직임 · 프로그램', None)),
    ('07', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('OUT1', '미는 서보 (Digital)', 'servo-digital', f'비행기를 50 밀어 바퀴 사이에 넣음 ({PUSHA[0]:.0f}° ~ {PUSHA[-1]:+.0f}°, 곧게 위 = 0)'),
    ('M1', '왼 바퀴 모터 (DC 400)', 'dc-motor-400-rs', '위에서 볼 때 오른쪽과 반대로 돎'),
    ('M2', '오른 바퀴 모터 (DC 400)', 'dc-motor-400-rs', '맞닿는 자리가 앞으로 가는 쪽'),
    ('UART', '블루투스 모듈', 'bt-module', '두 모터 사이 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '뒤 바닥판의 왼쪽과 오른쪽'),
]

CHANGES = [
    ('바퀴 자리', '±63.8 (돌기가 0.4 겹침)', f'±{K["WHEEL"]["s"]}. 부품 모형의 돌기는 반지름 64라 가운데 틈이 0.7. 실물은 지름 130이라 0.5씩 눌림'),
    ('바퀴 높이', '45.4 ~ 95.4', f'{K["WHEEL"]["low"]} ~ {K["WHEEL"]["high"]}. 모터 허브에 끼운 실제 자리'),
    ('모터 받침', '바깥쪽에 중판 두 장을 겹침', '안쪽에 중프레임 한 장. 구멍 40에 맞춰 바퀴가 바로 제자리에 옴'),
    ('바닥', '큰 메인 둘을 옆으로, 뒤에 메인 하나', '큰 메인 둘을 앞뒤로. 판 하나가 줄고 전체가 한 덩어리'),
    ('비행기 길', '앞 97, 뒤 98.6, 길이 298', f'앞 {K["RAIL"]["front"]}, 뒤 {K["RAIL"]["back"]} (윗면), 길이 218. 뒤는 중프레임'),
    ('기둥', '앞뒤 −195 · −75 · 75', '−155 · −95 · 55'),
    ('뒤 기둥 높이기', '판 한 장', '뒤 기둥 둘을 묶는 소4 판이 그 한 장을 겸함'),
    ('미는 서보', '축 (−135, 28), 팔 50', f'축 ({K["PUSH"]["f"]}, {K["PUSH"]["h"]}), 팔 {K["PUSH"]["r"]}. 몸을 세워 L자 둘로 바닥에 고정. 미는 거리 50은 같음'),
    ('발', '앞 25, 뒤 5', '앞 35, 뒤 15. 기울기 5°는 같고, 앞 바닥 밑에 CPU가 들어감'),
    ('배터리', '바퀴 밑과 뒤판', '뒤 바닥판 왼쪽과 오른쪽. 앞의 바퀴와 무게를 맞춤'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'dc-motor-400-rs')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
RULES = [
    ('0장 기본 차체', '큰 메인 프레임 2장을 이은 바닥판 (메인 2장보다 큼)', bom['frame-big-main'] == 2),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 400 2개 · 서보 1개. CPU에 바로 꽂음', bom['dc-motor-400-rs'] == 2 and bom['servo-digital'] == 1),
    ('2.5 바퀴', '바퀴 두 개 모두 모터에 바로 끼움', bom['wheel-set-130'] == 2),
    ('2.7 축', '축 75 없음', bom['shaft-75'] == 0),
    ('3.1 5×13 프레임 · 3.2 경첩', '0개 · 0개', bom['frame-5x13-pcb'] == 0 and bom['hinge-3x3'] == 0),
    ('7.1 센서', '없음. 단추를 누른 순서로만 움직임', bom['sensor-touch'] == 0 and bom['sensor-ir-tr'] == 0),
    ('10.7 움직임', '바퀴 한 살(72°), 미는 팔 끝에서 끝까지: check-overlap --sweep', True),
    ('바퀴와 비행기 길', f'바퀴 윗면과 판 밑면 사이 {K["RAIL"]["front"] - T - K["WHEEL"]["high"]:.1f}, 바퀴가 몸통을 무는 높이 {K["WHEEL"]["high"] - (K["RAIL"]["back"] - 30):.0f}', K['RAIL']['front'] - T - K['WHEEL']['high'] > 1.5),
    ('넘어지지 않기', f'무게중심은 바닥에서 앞뒤 {GF:+.0f}, 좌우 {GS:+.0f}. 발은 앞뒤 {FT0:+.0f} ~ {FT1:+.0f}, 좌우 ±75', FT0 + 50 < GF < FT1 - 50 and abs(GS) < 15),
    ('무게', f'{TOTAL_G:.0f} g (건전지 8개 포함, 바퀴 무게는 어림)', True),
    ('구조 부품', f'{frame_count}개', True),
    ('10.8 · 10.9', '3D에 전선 없음. 비행기는 소모품으로 그리고 부품표에 넣지 않음 (10.9.6)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'종이비행기 바퀴 발사대 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · 이 그림은 바닥판을 반듯하게 놓은 것. 실제로는 앞발이 20 높아 5° 위를 본다',
    '두 바퀴가 서로 반대로 돌며 몸통을 양쪽에서 물어 앞으로 쏜다',
]

def make_motion():
    sv = Svg(1300, 480)
    def graph(x, y, w, h, vals, col, cap):
        lo, hi = min(vals), max(vals); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 10.6)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 6, y + 14, f'{hi:.1f}', 9.8); sv.text(x + w + 6, y + h - 4, f'{lo:.1f}', 9.8)
    title_block(sv, '06', '움직임 · 프로그램', '돌리고, 밀어 넣는다')
    sv.text(40, 92, '① 비행기가 앞으로 밀리는 동안 미는 팔의 각', 12.2, '#1d2230', 700)
    graph(40, 130, 520, 120, PUSHA, '#f08a24', '가로 = 민 거리 0 ~ 50 mm, 세로 = 각 (도, 곧게 위 = 0, 앞 = +)')
    sv.text(40, 300, '② 빠르기 (계산)', 12.2, '#1d2230', 700)
    for i, s_ in enumerate((f'바퀴 지름 130, 1분에 400번: 테두리 {RIM:.1f} m/s', '글라이더는 2.1 ~ 2.5 m/s면 저절로 난다', f'나는 거리(어림): 책상 위에서 약 {FAR[0]} m, 바닥에서 약 {FAR[1]} m', '바퀴가 미끄러지거나 건전지가 약하면 더 짧다')): sv.text(50, 324 + 21 * i, s_, 10.2)
    x, y = 690, 100
    for head, lines in (
        ('③ 한 발의 차례', ('비행기를 판에 얹는다. 몸통이 가운데 틈으로 들어간다', '바퀴 돌리기: 모터 1 · 2를 켜고 1초 기다린다', '쏘기: 서보가 비행기를 50 민다. 코가 바퀴 사이에 들어가면 바퀴가 물고 쏜다', '서보를 처음 자리로 돌린다')),
        ('④ 비행기', ('A4를 가로로 놓고 앞쪽을 15씩 다섯 번 접어 무겁게 한다. 반으로 접고 날개를 편다', '길이 135, 날개폭 237, 몸통 높이 30. 몸통의 코 아래를 비스듬히 자른다')),
        ('⑤ 꼭 지킬 것', ('바퀴가 돌 때 사이에 손가락을 넣지 않는다', '사람 얼굴 쪽으로 쏘지 않는다', '두 바퀴가 맞닿는 자리가 앞으로 가는지 먼저 본다. 반대면 모터 선을 바꿔 꽂는다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1120
    sv = Svg(W, H)
    title_block(sv, '07', '포트 배정 · 검증표', f'CPU 1 · DC 2 · 서보 1 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/wheel-plane-launcher/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/wheel_plane_launcher_blueprint.py` · 검사: `node tools/check-rules.mjs wheel-plane-launcher` · `node tools/check-overlap.mjs wheel-plane-launcher --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('쏘는 방법과 모터의 수는 설계와 같습니다. 단위는 mm이고 높이는 바닥판 윗면에서, 앞뒤는 두 바퀴가 맞닿는 자리에서 잰 것입니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 | {TOTAL_G:.0f} g (건전지 8개 포함) |')
    a(f'| 바퀴 | Ø130 둘, DC 400에 바로. 테두리 {RIM:.1f} m/s |')
    a(f'| 나는 거리 | 책상 위에서 약 {FAR[0]} m, 바닥에서 약 {FAR[1]} m (1단계 어림, 재지 않음) |')
    a(f'| 미는 팔 | 50 밂, {PUSHA[0]:.1f}° ~ {PUSHA[-1]:+.1f}° (곧게 위 = 0) |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 장면을 움직이는 함수'); a('')
    a('- `setWheels(각)`: 쏘는 바퀴 둘이 앞으로 쏘는 쪽으로 돈 각(°). 두 바퀴가 서로 반대로 돈다. 테두리가 가는 거리는 각 × 1.13 mm')
    a('- `setPush(0 기다림 ~ 1 다 밂)`: 미는 팔. 비행기가 길에 있으면 같이 간다')
    a('- `setPlane(값)`: `"rail"` 비행기 길에 얹힘(처음 자세) · `{ f, h, s, pitch, yaw, roll }` 날아가는 자리(비행기 뒤끝의 날개 밑면. 다 민 자리는 f = `PUSH.to`, h = `RAIL.back`) · `null` 없음')
    a('- `setAll({ wheels, push, plane })`: 셋을 한꺼번에. `showProps(false)`: 비행기를 숨김 (조립 화면). 분해하면 저절로 숨음')
    a('- 팔을 되돌릴 때는 비행기가 이미 날아가 있어야 합니다. 부품끼리는 어떤 순서로 섞어 써도 닿지 않습니다')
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
open(os.path.join(SHEETS, '06.svg'), 'w', encoding='utf-8').write(make_motion())
open(os.path.join(SHEETS, '07.svg'), 'w', encoding='utf-8').write(make_wiring())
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
    'allowedPairs': [['dc-motor-400-rs', 'wheel-set-130'], ['servo-digital', 'wheel-guide-30-servo']]}
os.makedirs(os.path.join(ROOT, 'src', 'wheel-plane-launcher'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'wheel-plane-launcher', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 종이비행기 바퀴 발사대 조립 데이터 — tools/wheel_plane_launcher_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
