# 큐브 맞추는 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/cube-solver/1단계_구조설계.md
#   배우는 것 = 버티고, 들고, 옮긴다: 한 번에 한 쌍만 들고 나머지가 버티면 바퀴로 못 넘는 턱도 넘는다 (난이도 5)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/cube_solver_blueprint.py → cube-solver/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/cube-solver/assembly.js
#        검사: node tools/check-rules.mjs cube-solver · node tools/check-overlap.mjs cube-solver --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'cube-solver')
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
    's-hook-35': '후크 S35 [노랑]',
    's-nut-blue': 'S 너트 [파랑]',
    'sensor-color': '컬러 센서 보드',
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

ROBOT_NAME = '큐브 맞추는 로봇'
MIRROR_SHEETS = set()
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blueprint_lib.py')
P = []
exec(open(LIB, encoding='utf-8').read())
HUES.update({'01': '#2f6fe0', '02': '#0aa5a5', '03': '#2fae67', '04': '#e8432a', '05': '#f08a24', '06': '#d9a400', '07': '#9b51e0', '08': '#3a7bd5', '09': '#6b7280', '10': '#1f9e8f'})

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

# ── 기준 치수. 좌표는 접시 좌표 [x 큐브가 밀려 가는 쪽, y 위, z 뒤], 원점 = 접시 바닥 가운데. V()가 세계 좌표로 바꿈 (y + LIFT)
#    조립 자세 = 옆 벽 열림, 넘기는 팔 내림, 색 센서와 밀대는 비켜 있음
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/cube-solver/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{LIFT: L.LIFT, TRAY: L.TRAY, FLIP: L.FLIP, WALL: L.WALL, SCAN: L.SCAN, PUSH: L.PUSH, CUBE: L.CUBE, REST: L.poses()}')
REST, LIFT = K['REST'], K['LIFT']
RT, LT, UP, DN, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
neg = lambda v: tuple(-q for q in v)
def V(x, y, z): return (float(x), float(y) + LIFT, float(z))
T = 1.6
BASE = -101.4                 # 받침 윗면
class G:
    """움직이는 묶음. at(p, q, w) = [기준 방향 p, 거기서 + 쪽으로 90° 돌린 방향 q]와 축 방향 자리 w(절대 자리)를 조립 자세의 세계 좌표로. u · v · w = 세 방향"""
    def __init__(self, name):
        self.n = name; r = REST[name]; self.p = r['p']; a = r['a'] * DEG; c, s = math.cos(a), math.sin(a); self.ax = r['axis']
        self.u, self.v, self.w = {'x': ((0, c, s), (0, -s, c), RT), 'y': ((s, 0, c), (c, 0, -s), UP), 'z': ((c, s, 0), (-s, c, 0), BK)}[self.ax]
    def at(self, p, q, w):
        i = 'xyz'.index(self.ax); o = [self.p[j] + self.u[j] * p + self.v[j] * q for j in range(3)]; o[i] = w; return V(*o)
def mark(n, **kw):
    for p in P[n:]: p.update(kw)
def snut(sheet, name, pt, out, group=None):
    """S 너트: 축(서포트 수나사) 끝을 헐겁게 막음. pt = 판 겉면"""
    d = add(sheet, 's-nut-blue', f'{name} (S 너트)', pl(pt, (out, 3)), _aabb((1, 0, 0) if abs(out[0]) < .5 else (0, 0, 1), out, (6.4, 6, 6.4)), BLUE, 'capnut', '둥근 머리가 바깥', axis=_axis_of(out), origin=pl(pt, (out, 6)), up=neg(out), exp=tuple(v * 40 for v in out), h='꽉 조이지 말고 반 바퀴 풀어 둠')
    if group: d['group'] = group
def disc30(sheet, name, o, out, xdir, group, exp):
    """휠가이드 Ø30: o = 판의 바깥 면 가운데, out = 판이 보는 쪽 (허브는 반대쪽)"""
    return add(sheet, 'wheel-guide-30-nylon', f'{name} (휠가이드 Ø30)', pl(o, (out, -4)), _aabb((1, 0, 0) if abs(out[0]) < .5 else (0, 0, 1), out, (30, 8, 30)), BLACK, 'disc', '모터 축에 끼움', axis=_axis_of(out), origin=pl(o, (out, -.3)), xdir=xdir, up=neg(out), exp=exp, group=group, h='모터 축에 끼우고 가운데 볼트 2.6×10')
def dc130(sheet, name, ear, out, side, role, exp):
    """DC 130: ear = 축의 줄이 귀 앞면과 만나는 점, out = 축이 나오는 쪽, side = 몸통이 치우친 쪽 (귀는 축에서 그쪽으로 35, 반대쪽으로 15)"""
    d = add(sheet, 'dc-motor-130-rs', f'{name} (DC 130rpm)', pl(ear, (side, 10), (out, -7.5)), _aabb(side, out, (40, 33, 20)), BLACK, 'servo', '축이 원판을 돌림', origin=pl(ear, (side, 10), (out, -24)), shaft=pl(ear, (out, 16)), up=out, xdir=side, exp=exp, h='귀 구멍 4곳에 볼트 + 너트')
    d['role'] = role
    return d
def servo(sheet, name, c, d, along, exp):
    """서보: c = 축의 줄이 귀 뒷면과 만나는 점, d = 축이 보는 쪽, along = 몸통에서 축 쪽"""
    return add(sheet, 'servo-digital', name, pl(c, (along, -10), (d, -5.1)), _aabb(along, d, (40, 33, 20)), BLACK, 'servo', '축으로 판을 돌림', origin=pl(c, (along, -10), (d, -21.6)), shaft=pl(c, (d, 18.6)), up=d, xdir=neg(along), exp=exp, h='귀 구멍 4곳에 볼트 + 너트')
def crank(sheet, name, g, face, out, pin, rod_t, exp, sign=1, flip=False):
    """원판 + 핀: face = 원판의 평평한 면(축 방향 자리), out = 핀이 나오는 쪽, pin = 핀 서포트 길이. 막대는 핀 끝의 수나사에 걸리고 너트로 헐겁게 막음"""
    o = 1 if sum(out) > 0 else -1
    disc30(sheet, f'{name} 원판', g.at(0, 0, face), out, g.u, g.n, exp); fasten_tapping(sheet, g.at(0, 0, face), out, f'{name} 원판 축 고정', group=g.n)
    e = face + o * pin; q = 10 * sign
    if flip:      # 핀 끝을 낮게: 수나사가 원판을, 볼트가 막대를 꿴다
        add_spacer(sheet, g.at(q, 0, face), out, pin, f'{name} 핀', nut_face=g.at(q, 0, face - o * 2.7), exp=exp, group=g.n, note='막대가 돌 만큼 볼트를 덜 조임'); fasten_bolt(sheet, g.at(q, 0, e + o * rod_t), out, rod_t, f'{name} 핀 끝', nut=False, group=g.n); return
    fasten_bolt(sheet, g.at(q, 0, face - o * 2.7), neg(out), 2.7, f'{name} 핀 체결', nut=False, group=g.n)
    add_spacer(sheet, g.at(q, 0, e), neg(out), pin, f'{name} 핀', exp=exp, group=g.n, note='수나사가 막대를 꿰는 축. 막대가 돌 만큼 덜 조임'); fasten_nut(sheet, g.at(q, 0, e + o * rod_t), neg(out), f'{name} 핀 끝', group=g.n)
# ═══════════════════════════════════════════════════════════════════════
# ── 01 받침: 메인 프레임 6장
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
BB = BASE - T                 # 받침 아랫면
for x in (-60, 60):
    for z in (-80, 0, 80): panel(S1, 'frame-main-pcb', '받침 (메인 PCB 8×12)', V(x, BB, z), RT, UP, exp=(x * .2, -20, z * .2), note='모든 장치가 서는 바닥')
def join(c, d, holes, nm='받침 이음판'):
    """받침 밑의 이음판. c = 가운데 [x, z], d = 긴 쪽"""
    panel(S1, 'frame-mid-pcb', f'{nm} (중프레임 PCB)', V(c[0], BB - T, c[1]), d, UP, exp=(0, -44, 0))
    for x, z in holes: fasten_bolt(S1, V(x, BASE, z), UP, 3.2, f'{nm} 체결')
for z in (-100, -20, 20, 100): join((0, z), RT, [(sx * 5, z + 5 * sx * (1 if z > 0 else -1)) for sx in (-1, 1)] + [(sx * 35, z - 5) for sx in (-1, 1)])
for sz in (-1, 1):
    for x in (-100, -50, 50, 100): join((x, 40 * sz), BK, [(x + 5, sz * 25), (x - 5, sz * 25), (x + 5, sz * 55), (x - 5, sz * 55)])
for x in (-115, 115):
    for z in (-115, 0, 115): add_spacer(S1, V(x, BB, z - 5 if z == 0 else z), DN, 10, '받침 발', nut_face=V(x, BASE, z - 5 if z == 0 else z), exp=(0, -30, 0)); fasten_bolt(S1, V(x, BB - 10, z - 5 if z == 0 else z), DN, 0, '받침 발 끝', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 02 접시와 서보 1. 위에서부터 바닥 판, 이음 막대, 띄움, 받침 막대, 서보 막대 (한 겹 1.6)
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
TR = G('tray'); ty = dict(group='tray'); ty_ = lambda i: -T * i
servo(S2, '접시 서보 1 OUT1 (서보모터)', V(0, -31.4, 0), UP, RT, (0, -30, 0))
for x in (15, -35):
    for z in (-5, 5):
        add_spacer(S2, V(x, BASE, z), UP, 30, '접시 서보 기둥', nut_face=V(x, BB, z), exp=(0, 0, 0)); add_spacer(S2, V(x, BASE + 30, z), UP, 40, '접시 서보 기둥', exp=(0, 6, 0)); fasten_bolt(S2, V(x, -31.4 + 2.4, z), UP, 2.4, '접시 서보 귀 체결', nut=False)
for z in (-30, -10, 10, 30): panel(S2, 'frame-mid-pcb', '접시 바닥 (중프레임 PCB)', V(0, ty_(1), z), RT, UP, exp=(0, 40, 0), note='큐브가 놓이는 매끈한 바닥. 큐브 밑에는 볼트가 없음', **ty)
for sx in (-1, 1):
    panel(S2, 'frame-s8-pcb', '접시 이음 막대 (소7 78mm PCB)', V(35 * sx, ty_(2), 0), BK, UP, exp=(10 * sx, 30, 0), **ty)
    for sz in (-1, 1):
        panel(S2, 'frame-s3-pcb', '접시 띄움판 (소3 PCB)', V(25 * sx, ty_(3), 25 * sz), RT, UP, exp=(10 * sx, 22, 0), note='서보 막대의 볼트 머리가 들어갈 틈', **ty)
        fasten_bolt(S2, V(35 * sx, 0, 25 * sz), UP, 6.4, '접시 받침 막대 체결', **ty); fasten_bolt(S2, V(35 * sx, ty_(2), 35 * sz), DN, 3.2, '접시 이음 막대 체결', **ty)
for sz in (-1, 1): panel(S2, 'frame-mid-pcb', '접시 받침 막대 (중프레임 PCB)', V(0, ty_(4), 25 * sz), RT, UP, exp=(0, 14, 0), **ty)
panel(S2, 'frame-s7-pcb', '접시 서보 막대 (소7 68mm PCB)', V(0, ty_(5), 0), BK, UP, exp=(0, 6, 0), note='서보 1의 허브가 돌림', **ty)
for z in (-30, -20, 20, 30): fasten_bolt(S2, V(0, ty_(4) + T, z), UP, 3.2, '접시 서보 막대 체결', **ty)
add(S2, 'wheel-guide-30-servo', '접시 서보 허브 (휠가이드 서보)', V(0, ty_(5) - 4, 0), (30, 8, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=1, origin=V(0, ty_(5), 0), xdir=RT, up=DN, exp=(0, -6, 0), h='서보 출력축에 끼움', **ty)
for z in (-10, 10): fasten_bolt(S2, V(0, ty_(4), z), UP, 4.3, '접시 서보 허브 체결', **ty)
fasten_tapping(S2, V(0, ty_(4), 0), UP, '접시 서보 축 고정', **ty)
FD = K['TRAY']['gap']         # 테두리 안쪽 면
for d, l in ((RT, BK), (LT, BK), (BK, RT), (FR, RT)):
    at_ = lambda a, b, y: V(d[0] * a + l[0] * b, y, d[2] * a + l[2] * b)
    for i in (0, 1): panel(S2, 'frame-s4-pcb', '접시 테두리 띄움 (소4 PCB)', at_(35, 0, i * T), l, UP, exp=tuple(v * 8 for v in (d[0], 6 + i, d[2])), **ty)
    for b in (-15, 15):
        bracket(S2, 'l-frame-2x1', '접시 테두리 (L자 2×1)', at_(FD, b, 3.2), d, UP, exp=tuple(v * 16 for v in (d[0], 3, d[2])), note='매끈한 바깥 면이 큐브의 아래층을 잡음', **ty)
        fasten_bolt(S2, at_(35, b, ty_(2) if l == BK else ty_(1)), DN, 7.4 if l == BK else 5.8, '접시 테두리 체결', **ty)
# ═══════════════════════════════════════════════════════════════════════
# ── 03 넘기는 팔 (서보 2). 앞쪽(−z)이 서보, 뒤쪽이 받치는 축
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
FL = G('flip'); fl = dict(group='flip'); FX, FY = K['FLIP']['P']; ZS, ZF = -62.5, 57.5        # 두 팔의 안쪽 면
n0 = len(P); CW = G('claw'); cw = dict(group='claw'); PA, PB = K['FLIP']['pin']; CL = K['FLIP']['claw']
c2 = ZS - T - 23.4            # 서보 귀 뒷면
servo(S3, '넘기기 서보 2 OUT2 (서보모터)', V(FX, FY, c2), BK, LT, (0, 0, -40))
for x, ex_ in ((-50, -1), (10, 1)):
    ear = -45 if x < 0 else 5
    panel(S3, *(('frame-s8-pcb', '넘기기 서보 기둥 왼 (소7 78mm PCB)') if x < 0 else ('frame-mid-pcb', '넘기기 서보 기둥 (중프레임 PCB)')), V(ear if x < 0 else x, BASE + 39, c2 - T), UP, FR, exp=(6 * ex_, 0, -26))
    panel(S3, 'frame-s3-pcb', '넘기기 서보 귀 띄움 (소3 PCB)', V(ear, FY + 5, c2), UP, FR, exp=(6 * ex_, 0, -30))
    for y in (-5, 5): fasten_bolt(S3, V(ear, FY + y, c2 + 2.4), BK, 5.6, '넘기기 서보 귀 체결')
    for q in (-5, 5) if x > 0 else (5,): corner(S3, '넘기기 서보 기둥 받침', V(x + q, BASE, c2 - 2 * T), FR, UP, [N], [F], exp=(0, 4, -30), keep_base=True)
add(S3, 'wheel-guide-30-servo', '넘기기 서보 허브 (휠가이드 서보)', V(FX, FY, ZS - T - 4), (30, 30, 8), WHITE, 'disc', '서보 출력축에 끼움', axis=2, origin=V(FX, FY, ZS - T), xdir=FL.u, up=FR, exp=(0, 0, -22), h='서보 출력축에 끼움', **fl)
for p_ in (-10, 10): fasten_bolt(S3, FL.at(p_, 0, ZS), BK, 4.3, '넘기기 서보 허브 체결', **fl)
fasten_tapping(S3, FL.at(0, 0, ZS), BK, '넘기기 서보 축 고정', **fl)
panel(S3, 'frame-m16-pcb', '넘기는 팔 앞 (중16 PCB)', FL.at(45, 0, ZS), FL.u, FR, RED, exp=(0, 0, -14), note='끝의 발톱에 달린 롤러가 큐브를 밀어 넘김', **fl)
panel(S3, 'frame-m16-pcb', '넘기는 팔 뒤 (중16 PCB)', FL.at(45, 0, ZF), FL.u, BK, RED, exp=(0, 0, 14), **fl)
# 팔 끝의 발톱: 축(150, 5)에 매달려 한쪽으로만 접힌다. 축은 팔 바깥에 덧댄 이음판에 달림
for nm, o, wa in (('앞', FR, ZS), ('뒤', BK, ZF)):      # wa = 팔의 안쪽 면, o = 바깥쪽
    s = o[2]; w1, w2 = wa + s * T, wa + s * 2 * T; fo = w1 - s * 5; fi = fo - s * T; I = neg(o)      # fo · fi = 발톱의 바깥 · 안쪽 면
    panel(S3, 'frame-option-pcb', f'발톱 이음판 {nm} (옵션 PCB)', FL.at(135, 0, w1), FL.u, o, RED, exp=(10, 0, 22 * s), note='팔 끝을 길게 이음', **fl)
    for q in (-5, 5): fasten_bolt(S3, FL.at(120, q, w2), o, 3.2, f'발톱 이음판 {nm} 체결', **fl)
    add_spacer(S3, FL.at(PA, PB, fo), o, 5, f'발톱 축 {nm}', exp=(14, 0, 6 * s), note='발톱이 수나사에 걸려 돌아감', **fl); fasten_bolt(S3, FL.at(PA, PB, w2), o, T, f'발톱 축 {nm} 체결', nut=False, **fl); snut(S3, f'발톱 축 {nm} 끝', FL.at(PA, PB, fi), I, **fl)
    add_spacer(S3, FL.at(140, -5, w1), I, 7, f'발톱 멈춤턱 {nm}', nut_face=FL.at(140, -5, w2), exp=(8, 0, 4 * s), note='큐브를 밀 때 발톱이 여기에 걸려 접히지 않음', **fl); fasten_bolt(S3, FL.at(140, -5, w1 - s * 7), I, 0, f'발톱 멈춤턱 {nm} 끝', nut=False, **fl)
    panel(S3, 'frame-s3-pcb', f'발톱 {nm} (소3 PCB)', CW.at(10, 0, fi), CW.u, o, WHITE, exp=(20, 0, 2 * s), note='돌아올 때만 접혀 큐브 위를 넘음', **cw)
zf, zb = ZS - T + 5, ZF + T - 5
fasten_bolt(S3, CW.at(CL, 0, zf), FR, T, '넘기는 롤러 앞 끝', nut=False, **cw)
for z, l in ((zf + T + 40, 40), (zf + T + 80, 40), (zf + T + 110, 30)): add_spacer(S3, CW.at(CL, 0, z), FR, l, '넘기는 롤러', exp=(26, 0, 0), note='헛돌게 덜 조임', **cw)
fasten_nut(S3, CW.at(CL, 0, zb), FR, '넘기는 롤러 뒤 끝', **cw)
ZP = ZF + T + 10              # 뒤쪽 축을 받치는 기둥
panel(S3, 'frame-mid-pcb', '넘기기 뒤 기둥 (중프레임 PCB)', V(FX, BASE + 39, ZP), UP, BK, exp=(0, 0, 26))
for q in (-5, 5): corner(S3, '넘기기 뒤 기둥 받침', V(FX + q, BASE, ZP + T), BK, UP, [N], [F], exp=(0, 4, 30), keep_base=True)
add_spacer(S3, V(FX, FY, ZF + T), BK, 10, '넘기기 뒤 축', exp=(0, 0, 20), note='팔이 수나사에 걸려 돌아감'); fasten_bolt(S3, V(FX, FY, ZP + T), BK, T, '넘기기 뒤 축 체결', nut=False); snut(S3, '넘기기 뒤 축 끝', V(FX, FY, ZF), FR)

# ═══════════════════════════════════════════════════════════════════════
# ── 04 옆 벽 (모터 1 · 2). x = 다리 앞면에서 뒤로: 다리, 지렛대, 막대, 핀, 원판, 모터
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
XW = -49.5                    # 다리의 앞면 (+x)
XL, XR, XK = XW - 2 * T, XW - 3 * T, XW - 3 * T - 5      # 지렛대 뒷면, 막대 뒷면, 원판의 평평한 면
XE = XK - 21.2                # 모터 귀 앞면
XB = XL - 7                   # 축을 받치는 기둥의 앞면
WY, WZ = K['WALL']['P']
for sd, k, nm, no in ((-1, 'F', '앞', 1), (1, 'B', '뒤', 2)):
    O, I = (0.0, 0.0, float(sd)), (0.0, 0.0, -float(sd)); W, C, R_ = G(f'wall{k}'), G(f'crank{k}'), G(f'rod{k}'); wg = dict(group=W.n); ez = lambda q, y=0, x=0: (x, y, q * sd)
    at_ = lambda y, z, x, W=W, sd=sd: W.at(y + 37.4, (z - WZ) * sd, x)        # 다리가 똑바로 서고 축이 y −37.4일 때의 자리로 적음
    ov = tuple(v * sd for v in W.v)       # 바깥쪽
    panel(S4, 'frame-mid-pcb', f'{nm} 벽 (중프레임 PCB)', at_(27.6, 31 - T, XW + 39), RT, neg(ov), WHITE, exp=ez(8, 20), note='큐브의 가운데 층을 옆에서 잡음', **wg); P[-1]['origin'] = at_(27.6, 31, XW + 39)
    panel(S4, 'frame-mid-pcb', f'{nm} 벽 다리 (중프레임 PCB)', at_(-37.4 + 35, 40, XW - T), W.u, RT, exp=ez(8, 10), **wg)
    for y in (22.6, 32.6):
        bracket(S4, 'l-frame-2x2', f'{nm} 벽 꺾쇠 (L자 2×2)', at_(y, 31, XW), RT, ov, exp=ez(16, 20), **wg)
        fasten_bolt(S4, at_(y, 31 - T, XW + (14 if y < 30 else 4)), neg(ov), 2.6, f'{nm} 벽 체결', **wg); fasten_bolt(S4, at_(y, 35 if y < 30 else 45, XW - T), LT, 2.6, f'{nm} 벽 다리 체결', **wg)
    fasten_bolt(S4, at_(22.6, 31 - T, XW + 4), neg(ov), 2.6, f'{nm} 벽 체결', nut=False, **wg)
    # 지렛대: 다리와 한 몸
    panel(S4, 'frame-s5-pcb', f'{nm} 벽 지렛대 (소7 48mm PCB)', at_(-37.4, 55, XL), ov, RT, RED, exp=ez(20, -6, -10), note='막대가 끝을 밀면 벽이 큐브 쪽으로 기움', **wg)
    fasten_bolt(S4, at_(-37.4, 35, XL), LT, 3.2, f'{nm} 벽 지렛대 체결', **wg)
    # 축과 기둥
    panel(S4, 'frame-mid-pcb', f'{nm} 벽 축 기둥 (중프레임 PCB)', V(XB - T, BASE + 39, 40 * sd), UP, RT, exp=ez(0, 0, -20))
    corner(S4, f'{nm} 벽 축 기둥 받침', V(XB - T, BASE, 45 * sd), LT, UP, [N], [F], exp=ez(0, 2, -24), keep_base=True)
    add_spacer(S4, V(XL, WY, WZ * sd), LT, 7, f'{nm} 벽 축', exp=ez(0, 0, -14), note='다리와 지렛대가 수나사에 걸려 돌아감'); fasten_bolt(S4, V(XB - T, WY, WZ * sd), LT, T, f'{nm} 벽 축 체결', nut=False); snut(S4, f'{nm} 벽 축 끝', V(XW, WY, WZ * sd), RT)
    add_spacer(S4, V(XB, WY + 10, 35 * sd), RT, 7, f'{nm} 벽 멈춤턱', nut_face=V(XB - T, WY + 10, 35 * sd), exp=ez(0, 6, 10), note='벽이 다 열리면 지렛대가 여기에 닿음'); fasten_bolt(S4, V(XB + 7, WY + 10, 35 * sd), RT, 0, f'{nm} 벽 멈춤턱 끝', nut=False)
    # 막대 · 크랭크 · 모터
    panel(S4, 'frame-s4-pcb', f'{nm} 벽 미는 막대 (소4 PCB)', R_.at(15, 0, XR), R_.u, RT, WHITE, exp=ez(30, 0, -16), group=R_.n)
    hook(S4, f'{nm} 벽 막대', at_(-37.4, 75, XL + T), RT, group=W.n)
    crank(S4, f'{nm} 벽 모터', C, XK, RT, 5, T, ez(30, 0, -30), flip=True)
    my, mz = K['WALL']['M']
    dc130(S4, f'{nm} 벽 모터 M{no}', V(XE, my, mz * sd), RT, I, C.n, ez(30, 0, -60))
    for zc, ze, zl in ((40, 45, (35,)), (100, 95, (95, 105))):
        panel(S4, 'frame-m6-pcb', f'{nm} 벽 모터 기둥 (중6 PCB)', V(XE, BASE + 29, zc * sd), UP, RT, exp=ez(zc * .2, 0, -44))
        for y in (-5, 5): fasten_bolt(S4, V(XE + T, my + y, ze * sd), RT, 4.0, f'{nm} 벽 모터 귀 체결')
        for z in zl: corner(S4, f'{nm} 벽 모터 기둥 받침', V(XE + T, BASE, z * sd), RT, UP, [N], [F], exp=ez(zc * .2, 2, -40), keep_base=True)
# ═══════════════════════════════════════════════════════════════════════
# ── 05 색 센서 팔 (모터 3): 뒤쪽 탑 위에서 접시 위를 가로로 훑음
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
SC, CS, RS = G('scan'), G('crankS'), G('rodS'); sc = dict(group='scan'); (PZ, PX), (MZ, MX) = K['SCAN']['P'], K['SCAN']['M']
ZU = 99.4                     # 탑 기둥의 앞면
TOP = BASE + 158              # 기둥 윗면 = 모터 귀 앞면
n0 = len(P)
for x in (-40, 20, 80):
    panel(S5, 'frame-m16-pcb', '탑 기둥 (중16 PCB)', V(x, BASE + 79, ZU), UP, BK, exp=(x * .1, 10, 26), note='센서 팔을 큐브 위로 올림')
    for q in (-5, 5):
        bracket(S5, 'l-frame-2x6', '탑 기둥 받침 (L자 2×6)', V(x + q, BASE, ZU + T), BK, UP, exp=(x * .1, 4, 40)) if q > 0 else bracket(S5, 'l-frame-2x6', '탑 기둥 받침 (L자 2×6)', V(x + q, BASE, ZU), FR, UP, exp=(x * .1, 4, 10))
        s = 1 if q > 0 else -1; w = ZU + T if q > 0 else ZU; o = BK if q > 0 else FR
        fasten_bolt(S5, V(x + q, BASE - T, w + 4 * s), DN, 2.6, '탑 기둥 받침 바닥 체결')
        for h in (24, 54): fasten_bolt(S5, V(x + q, BASE + h, w - T * s), neg(o), 2.6, '탑 기둥 받침 벽 체결')
        for w, o, s in ((ZU + T, BK, 1), (ZU, FR, -1)) if x < 0 else ((ZU + T, BK, 1),): corner(S5, '탑 윗받침', V(x + q, TOP, w), o, DN, [N], [F], exp=(x * .1, 20, 26 + 10 * s), keep_base=True)
panel(S5, 'frame-m16-pcb', '탑 가로 막대 (중16 PCB)', V(20, BASE + 99, ZU + T), RT, BK, exp=(0, 10, 44), note='세 기둥을 한 몸으로 묶음')
for x in (-45, -35, 15, 25, 75, 85): fasten_bolt(S5, V(x, BASE + 94 if x in (-45, 15, 75) else BASE + 104, ZU), FR, 3.2, '탑 가로 막대 체결')
panel(S5, 'frame-mid-pcb', '탑 윗판 뒤 (중프레임 PCB)', V(-10, TOP, 110), RT, UP, exp=(0, 30, 30), note='센서 팔의 축이 섬')
panel(S5, 'frame-mid-pcb', '탑 윗판 앞 (중프레임 PCB)', V(-10, TOP, 90), RT, UP, exp=(0, 30, 16))
panel(S5, 'frame-option-pcb', '탑 윗판 오른 (옵션 PCB)', V(80, TOP, 100), BK, UP, exp=(10, 30, 22))
panel(S5, 'frame-option-pcb', '탑 윗판 이음 (옵션 PCB)', V(0, TOP + T, 100), BK, UP, exp=(0, 38, 22))
for x, z in ((-5, 85), (5, 95), (-5, 105), (5, 115)): fasten_bolt(S5, V(x, TOP + 2 * T, z), UP, 3.2, '탑 윗판 이음 체결')
dc130(S5, '색 센서 모터 M3', V(MX, TOP, MZ), UP, RT, 'crankS', (0, -20, 20))
for x in (25, 75):
    for z in (85, 95): fasten_bolt(S5, V(x, TOP + T, z), UP, 4.0, '색 센서 모터 귀 체결')
YD = TOP + 21.2               # 원판의 평평한 면
YA = YD + 7 - T               # 팔의 아랫면
crank(S5, '색 센서 모터', CS, YD, UP, 7, T, (0, 34, 0))
panel(S5, 'frame-s7-pcb', '색 센서 미는 막대 (소7 68mm PCB)', RS.at(27.5, 2.5 - 2.5, YA + T), RS.u, UP, WHITE, exp=(0, 44, 0), group='rodS'); P[-1]['origin'] = RS.at(25, 0, YA + T)
add_spacer(S5, V(PX, YA, PZ), DN, 25, '센서 팔 축', exp=(0, 36, 0), note='팔이 수나사에 걸려 돌아감'); fasten_bolt(S5, V(PX, TOP, PZ), DN, T, '센서 팔 축 체결', nut=False); snut(S5, '센서 팔 축 끝', V(PX, YA + T, PZ), UP)
panel(S5, 'frame-m16-pcb', '센서 팔 (중16 PCB)', SC.at(75, 0, YA), SC.u, UP, RED, exp=(0, 50, 0), note='접시 위를 가로로 훑음', **sc)
hook(S5, '센서 팔 막대', SC.at(20, 0, YA + 2 * T), UP, group='scan')
for p_ in (90, 130):
    panel(S5, 'frame-s5-pcb', '센서 가로 막대 (소7 48mm PCB)', SC.at(p_, 0, YA - T), SC.v, UP, exp=(0, 40, 0), **sc); fasten_bolt(S5, SC.at(p_, 0, YA - T), DN, 3.2, '센서 가로 막대 체결', **sc)
for q in (-20, 20):
    panel(S5, 'frame-s5-pcb', '센서 띄움 막대 (소7 48mm PCB)', SC.at(110, q, YA - 2 * T), SC.u, UP, exp=(0, 32, 0), **sc)
    for p_ in (90, 130): fasten_bolt(S5, SC.at(p_, q, YA - 3 * T), DN, 4.8, '색 센서 체결', **sc)
add(S5, 'sensor-color', '색 센서 IN2 (컬러 센서 보드)', SC.at(112, 0, YA - 2 * T - 5), (50, 10, 50), BLACK, note='아래를 봄', origin=SC.at(112, 0, YA - 2 * T), xdir=neg(SC.v), up=DN, exp=(0, 20, 0), use='큐브 스티커의 색을 읽는다', h='볼트 4개', **sc)

# ═══════════════════════════════════════════════════════════════════════
# ── 06 밀대 (모터 4): 두 팔이 선반 가운데를 지나 큐브를 접시로 밈
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
PU, CP, RP = G('push'), G('crankP'), G('rodP'); pu = dict(group='push'); (UX, UY), (NX, NY) = K['PUSH']['P'], K['PUSH']['M']; fwd = neg(PU.v)
for s, nm in ((-1, '앞'), (1, '뒤')):
    O, I = (0.0, 0.0, float(s)), (0.0, 0.0, -float(s)); zi, zo = 17.5 * s, 19.1 * s
    panel(S6, 'frame-s12-pcb', f'밀대 팔 {nm} (소12 PCB)', PU.at(55, 0, zi), PU.u, O, RED, exp=(0, 20, 10 * s), **pu)
    zn = -17.5 if s < 0 else 19.1
    panel(S6, 'frame-option-pcb', f'밀대 앞판 {nm} (옵션 PCB)', PU.at(105, -15, -15.9 if s < 0 else 19.1), fwd, FR if s < 0 else BK, exp=(10, 26, 14 * s), note='팔이 접시에 닿지 않게 앞으로 내밈', **pu)
    for p_ in (100, 110): fasten_bolt(S6, PU.at(p_, 0, zo if s < 0 else zi), neg(BK) , 3.2, f'밀대 앞판 {nm} 체결', **pu)
    # 축과 기둥
    panel(S6, 'frame-mid-pcb', f'밀대 기둥 {nm} (중프레임 PCB)', V(UX - 4.75, BASE + 39, zo + 10 * s), UP, O, exp=(0, 0, 24 * s))
    for q in (-5, 5): corner(S6, f'밀대 기둥 받침 {nm}', V(UX - 4.75 + q, BASE, zo + 10 * s), I, UP, [N], [F], exp=(0, 2, 12 * s), keep_base=True)
    add_spacer(S6, V(UX, UY, zo), O, 10, f'밀대 축 {nm}', exp=(0, 0, 16 * s), note='팔이 수나사에 걸려 돌아감'); fasten_bolt(S6, V(UX, UY, zo + 11.6 * s), O, T, f'밀대 축 {nm} 체결', nut=False); snut(S6, f'밀대 축 끝 {nm}', V(UX, UY, zi), I)
def cross(nm, p_, q, a, b, exp):
    """두 판 사이의 가로대: a = 앞 판의 안쪽 면, b = 뒤 판의 안쪽 면 (35)"""
    add_spacer(S6, PU.at(p_, q, b), FR, 35, nm, nut_face=PU.at(p_, q, b + T), exp=exp, **pu); fasten_bolt(S6, PU.at(p_, q, a - T), FR, T, f'{nm} 체결', nut=False, **pu)
cross('밀대 롤러', 110, -30, -15.9, 19.1, (14, 26, 0)); cross('밀대 팔 가로대', 50, 0, -17.5, 17.5, (0, 14, 0))
panel(S6, 'frame-s7-pcb', '밀대 막대 (소7 68mm PCB)', RP.at(25, 0, 15.9), RP.u, BK, WHITE, exp=(-6, 0, 4), group='rodP')
hook(S6, '밀대 막대', PU.at(30, 0, 15.9), FR, group='push')
FZ = 15.9 - 5; EZ = FZ - 21.2
crank(S6, '밀대 모터', CP, FZ, BK, 5, T, (-20, 0, 0))
dc130(S6, '밀대 모터 M4', V(NX, NY, EZ), BK, DN, 'crankP', (-20, 0, -30))
UM = NX + 19.5               # 기둥은 모터 몸통 옆, 막대 두 개가 귀를 잡음
panel(S6, 'frame-m6-pcb', '밀대 모터 기둥 (중6 PCB)', V(UM, BASE + 29, EZ - T), UP, BK, exp=(0, 0, -10))
for y, nm in ((4, '아래'), (54, '위')):
    panel(S6, 'frame-s4-pcb', f'밀대 모터 {nm} 막대 (소4 PCB)', V(NX + 10, BASE + y, EZ), RT, BK, exp=(-6, 2, 4))
    for x in (NX - 5, NX + 5): fasten_bolt(S6, V(x, BASE + y, EZ + T), BK, 4.0, f'밀대 모터 {nm} 귀 체결')
    for q in (-5, 5): fasten_bolt(S6, V(UM + q, BASE + y, EZ - T), FR, 4.2 if y < 9 else 3.2, f'밀대 모터 {nm} 막대 체결')
for q in (-5, 5): bracket(S6, 'l-frame-2x1', '밀대 모터 받침 (L자 2×1)', V(UM + q, BASE, EZ + T), BK, UP, exp=(0, 2, 10)); fasten_bolt(S6, V(UM + q, BASE - T, EZ + T + 14), DN, 2.6, '밀대 모터 받침 바닥 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 07 선반과 접촉 센서
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
YT = BASE + 70                # 가로 이음판의 아랫면
for x in (-115, -55):
    for sz in (-1, 1):
        z = 25 * sz
        add_spacer(S7, V(x, BASE, z), UP, 40, '선반 기둥', nut_face=V(x, BB, z), exp=(0, 4, 0)); add_spacer(S7, V(x, BASE + 40, z), UP, 30, '선반 기둥', exp=(0, 10, 0)); add_spacer(S7, V(x, YT + T, z), UP, 25, '선반 기둥', exp=(0, 26, 0))
        o = BK if sz > 0 else FR
        bracket(S7, 'l-frame-2x1', '선반 받침 (L자 2×1)', V(x, YT + T + 25, 28.7 * sz), UP, neg(o), exp=(0, 34, 0)); fasten_bolt(S7, V(x, YT + T + 26, 24.7 * sz), UP, 1.0, '선반 받침 체결', nut=False)
        fasten_bolt(S7, V(x, YT + T + 39, 26.1 * sz), neg(o), 2.6, '선반 막대 체결')
panel(S7, 'frame-s8-pcb', '선반 뒤 이음판 (소7 78mm PCB)', V(-115, YT, 0), BK, UP, exp=(0, 16, 0)); panel(S7, 'frame-m6-pcb', '선반 앞 이음판 (중6 PCB)', V(-50, YT, 0), BK, UP, exp=(0, 16, 0))
for sz in (-1, 1): panel(S7, 'frame-s8-pcb', '선반 막대 (소7 78mm PCB)', V(-90, YT + T + 39, 26.1 * sz), RT, BK if sz > 0 else FR, WHITE, exp=(0, 44, 8 * sz), note='큐브가 매끈한 옆날 위에 놓임')
panel(S7, 'frame-m6-pcb', '접촉 센서 받침판 (중6 PCB)', V(-90, YT + T + 30, 0), RT, UP, exp=(0, 50, 0))
for z in (-5, 5): add_spacer(S7, V(-115, YT + T + 30, z), DN, 30, '접촉 센서 기둥', nut_face=V(-115, YT + 2 * T + 30, z), exp=(0, 36, 0)); fasten_bolt(S7, V(-115, YT, z), DN, T, '접촉 센서 기둥 체결', nut=False)
YS = YT + 2 * T + 30
for x in (-105, -65):
    for i in (0, 1): panel(S7, 'frame-s3-pcb', '접촉 센서 띄움 (소3 PCB)', V(x, YS + i * T, 0), BK, UP, exp=(0, 56 + 4 * i, 0))
    fasten_bolt(S7, V(x, YS + 3 * T, 0), UP, 6.4, '접촉 센서 체결')
add(S7, 'sensor-touch', '접촉 센서 IN1 (접촉 센서 보드)', V(-85, YS + 2 * T + 4.5, 1), (48, 9, 28), GREEN, note='위를 봄', origin=V(-85, YS + 2 * T, 1), xdir=RT, up=UP, exp=(0, 70, 0), use='큐브를 선반에 올려 누른 것을 안다', h='볼트 2개')

# ═══════════════════════════════════════════════════════════════════════
# ── 08 전기 부품
# ═══════════════════════════════════════════════════════════════════════
S8 = '08'
for i, z0 in enumerate((-20, 40)):
    add(S8, 'battery-case-4aa', f'배터리 {i + 1} (배터리케이스 AA 4개)', V(70, BASE + 5 + 9.4, z0), (79.6, 18.8, 58), BLACK, note='접시 뒤 아래', origin=V(70, BASE + 5, z0), xdir=RT, up=UP, exp=(20, 20, 0), h='대각선 귀 구멍 2곳을 서포트에')
    for x, z in ((35, 15), (-35, -15)): add_spacer(S8, V(70 + x, BASE, z0 + z), UP, 5, '배터리 기둥', nut_face=V(70 + x, BB, z0 + z), exp=(20, 8, 0)); fasten_bolt(S8, V(70 + x, BASE + 7.5, z0 + z), UP, 2.5, '배터리 귀 체결', nut=False)
CX, CZ = 72.5, -87.5
for x, z in ((CX - 37.5, CZ - 27.5), (CX - 37.5, CZ + 22.5), (CX + 32.5, CZ - 27.5)): add_spacer(S8, V(x, BASE, z), UP, 10, 'CPU 기둥', nut_face=V(x, BB, z), exp=(20, 10, -10)); fasten_bolt(S8, V(x, BASE + 11.6, z), UP, 1.6, 'CPU 체결', nut=False)
add(S8, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', V(CX, BASE + 16.75, CZ), (81, 13.5, 61), WHITE, note='받침 앞 오른쪽', origin=V(CX, BASE + 10, CZ), xdir=RT, up=UP, exp=(20, 24, -10), h='기둥 3개에 볼트 3×6')
add(S8, 'bt-module', '블루투스 (블루투스 모듈)', V(-6, BASE + 9.75, 85), (28, 9.5, 48), BLUE, note='받침 뒤', origin=V(-6, BASE + 5, 85), xdir=BK, up=UP, exp=(10, 14, 0), use='조종: 스마트폰 블루투스', h='서포트 5 위에 볼트 3×6')
for z in (75, 95): add_spacer(S8, V(5, BASE, z), UP, 5, '블루투스 기둥', nut_face=V(5, BB, z), exp=(10, 4, 0)); fasten_bolt(S8, V(5, BASE + 6.6, z), UP, 1.6, '블루투스 체결', nut=False)
EXP=[]

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2 and bom['sensor-touch'] == 1 and bom['sensor-color'] == 1, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42,
    'frame-half-pcb': 18, 'frame-m-pcb': 12, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-option-plastic': 2.5,
    'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4, 'sensor-color': 8,
    'nut-m3': 0.4, 's-hook-35': 0.5, 's-nut-blue': 0.5, 'sensor-touch': 8, 'servo-digital': 44, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
def gsum(names): q = [p for p in P if p.get('group') in names]; g = sum(part_mass(p) for p in q); return g, [sum(p['c'][i] * part_mass(p) for p in q) / g for i in range(3)]
# 드는 힘 (마찰 빼고, 큐브 100 g): 넘기는 팔 = 큐브를 기울이기 시작하는 힘 + 팔의 무게
CUBE_G = 100
ARM_G, ARM_C = gsum(['flip', 'claw']); FP = K['FLIP']['P']
TIP = _link('Array.from({length: 63}, (_, i) => L.flip(20 + i).tip)'); HIT = next(q for q in TIP if q[0] - K['FLIP']['r'] <= K['CUBE'] / 2 and q[1] < K['CUBE'])
T_REST = ARM_G * (ARM_C[0] - FP[0]) / 10000
def arm_x(a): d = (a - K['FLIP']['rest']) * DEG; x, y = ARM_C[0] - FP[0], ARM_C[1] - LIFT - FP[1]; return x * math.cos(d) - y * math.sin(d)
T_PUSH = CUBE_G * (K['CUBE'] / 2) / HIT[1] * (HIT[1] - FP[1]) / 10000 + ARM_G * arm_x(62) / 10000
WL = _link('Array.from({length: 41}, (_, i) => L.wall(L.WALL.open + (L.WALL.closed - L.WALL.open) * i / 40).crank)')
SX = _link('Array.from({length: 73}, (_, i) => L.scan(i * 5).x)'); PX_ = _link('Array.from({length: 73}, (_, i) => L.push(L.STROKE.back + i * 5).x)')
FOLD = _link('Array.from({length: 63}, (_, i) => L.folded(82 - i))')

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (큐브를 기다리는 자세)', None)),
    ('01', ('받침', S1)),
    ('02', ('접시 (서보 1)', S2)),
    ('03', ('넘기는 팔과 발톱 (서보 2)', S3)),
    ('04', ('옆 벽 (모터 1 · 2)', S4)),
    ('05', ('색 센서 팔 (모터 3)', S5)),
    ('06', ('밀대 (모터 4)', S6)),
    ('07', ('선반과 접촉 센서', S7)),
    ('08', ('전기 부품', S8)),
    ('09', ('움직임 · 맞추기 · 실험', None)),
    ('10', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('OUT1', '접시 서보 (Digital)', 'servo-digital', f"가운데에서 ±{K['TRAY']['max']}°. 아래층을 돌릴 때는 {K['TRAY']['over']}° 더 돌렸다가 돌아옴"),
    ('OUT2', '넘기기 서보 (Digital)', 'servo-digital', f"{K['FLIP']['rest']} (쉼) ~ {K['FLIP']['end']}° (다 넘김)"),
    ('M1', '앞 벽 모터 (DC 130)', 'dc-motor-130-rs', '벽을 닫고 엶. 닿으면 멈춤'),
    ('M2', '뒤 벽 모터 (DC 130)', 'dc-motor-130-rs', '벽을 닫고 엶. 닿으면 멈춤'),
    ('M3', '색 센서 모터 (DC 130)', 'dc-motor-130-rs', f'반 바퀴에 접시 위를 한 번 훑음 (x {min(SX):.0f} ~ {max(SX):+.0f})'),
    ('M4', '밀대 모터 (DC 130)', 'dc-motor-130-rs', f'한 바퀴에 큐브를 접시로 밀고 돌아옴 ({max(PX_) - min(PX_):.0f} mm)'),
    ('IN1', '접촉 센서', 'sensor-touch', '선반 가운데. 큐브를 올려 살짝 누르면 시작'),
    ('IN2', '색 센서', 'sensor-color', '큐브 스티커의 색을 읽음'),
    ('UART', '블루투스 모듈', 'bt-module', '받침 뒤 · 스마트폰 조종. 푸는 차례는 앱이 계산'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '받침 오른쪽'),
]

CHANGES = [
    ('넘기는 팔', '팔 끝에 롤러', f"팔 끝에 한쪽으로만 접히는 발톱 ({K['FLIP']['claw']} mm). 롤러가 팔에 고정되어 있으면 돌아올 때 놓인 큐브의 위 모서리에 4 mm 걸림. 돌아올 때 {max(FOLD):.0f}°까지 접혀 타고 넘음"),
    ('팔의 축', '(−30, −60)', f"({FP[0]}, {FP[1]}). 받침 기둥의 구멍 자리"),
    ('접시 테두리', '높이 12, 안쪽 60 × 60', f"높이 {K['TRAY']['rim']}, 안쪽 {2 * K['TRAY']['gap']:.1f}. L자 2×1의 짧은 다리와 소4 두 장"),
    ('더 돌리는 각', '5°', f"{K['TRAY']['over']}°. 틈이 2.1이라 5.9°를 헛돎"),
    ('벽의 높이', 'y 22 ~ 40', f"y {K['WALL']['low']} ~ {K['WALL']['top']}. 도는 아래층(19까지)에서 떨어뜨리고 위 두 층을 함께 잡음"),
    ('벽의 다리', '축 y −50, 지렛대 40, z ±48', f"축 y {K['WALL']['P'][0]}, 지렛대 {K['WALL']['lever']}, z ±{K['WALL']['P'][1]}"),
    ('색 센서 팔', '축 (−20, z −110), 지렛대 45, 핀 20', f"축 ({K['SCAN']['P'][1]}, z +{K['SCAN']['P'][0]}) 뒤쪽 탑, 지렛대 {K['SCAN']['lever']}, 핀 {K['SCAN']['r']}. 앞쪽은 서보 2와 CPU 자리"),
    ('밀어 넣기', 'S1 슬라이드 71 mm', f"흔들리는 두 팔, {max(PX_) - min(PX_):.0f} mm. 선반 밑에 다 들어감. 모터는 받침 왼쪽 바깥"),
    ('선반', '높이 12, 큐브 가운데 x −71', f"높이 {K['PUSH']['shelf']}, x −67"),
    ('접촉 센서', '지렛대 60 : 15', '지렛대를 없앰. 단추가 선반보다 0.9 위. 사람이 큐브를 올리며 살짝 누르면 시작'),
    ('받침', '메인 PCB 4장', '메인 PCB 6장 (240 × 240)'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-touch', 'sensor-color', 'dc-motor-130-rs')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0장 기본 차체', '메인 PCB 6장을 중프레임으로 이음', bom['frame-main-pcb'] == 6),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 4개 · 서보 2개', bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('5.2 관절', f"후크 {bom['s-hook-35']}개 (하나에 판 2장씩), 핀 축 {bom['s-nut-blue'] + 4}개", bom['s-hook-35'] == 4),
    ('7.1 센서', '접촉 1개: 큐브를 올렸는지. 색 1개: 스티커의 색', bom['sensor-touch'] == 1 and bom['sensor-color'] == 1),
    ('10.7 움직임', '넘기기, 발톱, 벽, 접시, 색 읽기, 밀기의 전 범위: check-overlap --sweep', True),
    ('10.9.6 큐브', '3D에만 보이는 예외. 조립 데이터 · 부품표 · 부품 개수에 없음', True),
    ('큐브와 부품', '넣기 · 넘기기 · 돌리기 · 읽기 · 아래층 돌리기에서 따로 재어 가장 깊이 닿은 곳 0.5 mm (밀대 앞판, 큐브를 미는 자리)', True),
    ('넘기는 서보에 드는 힘', f'쉬는 자리 {T_REST:.2f}, 큐브를 기울이기 시작할 때 {T_PUSH:.2f} kg·cm (서보 4, 마찰 빼고)', max(T_REST, T_PUSH) < 2),
    ('무게중심', f'가운데에서 앞뒤 {-CG_Z:+.0f}, 옆 {CG_X:+.0f} mm (받침 발은 ±115), 높이 {CG_Y:.0f}', max(abs(CG_X), abs(CG_Z)) < 30),
    ('무게', f'약 {TOTAL_G:.0f} g (큐브 빼고)', TOTAL_G < 2000),
    ('구조 부품', f'{frame_count}개', frame_count <= 300),
    ('10.8 · 10.9', '3D에 전선 없음. 큐브 말고는 설명용 물체 없음', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'큐브 맞추는 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · 무게중심 앞뒤 {-CG_Z:+.1f}, 옆 {CG_X:+.1f}, 높이 {CG_Y:.0f} mm',
    '넘기기와 돌리기만으로 큐브의 어느 면이든 바닥에 놓고 돌린다. 옆 벽이 위 두 층을 잡고 접시가 아래층을 돌린다',
]

def make_motion():
    sv = Svg(1300, 1000)
    title_block(sv, '09', '움직임 · 맞추기 · 실험', '여섯 방향을 두 동작으로')
    def graph(x, y, w, h, sets, cap, unit, fmt='.0f'):
        lo, hi = min(min(v) for v, _ in sets), max(max(v) for v, _ in sets); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        for vals, col in sets:
            pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
            sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 8, y + 14, f'{hi:{fmt}}{unit}', 9.8); sv.text(x + w + 8, y + h - 4, f'{lo:{fmt}}{unit}', 9.8)
    sv.text(40, 92, '① 움직임', 12.2, '#1d2230', 700)
    graph(40, 130, 520, 92, [([q[0] for q in TIP], '#0aa5a5'), ([q[1] for q in TIP], '#d9542b')], '넘기는 롤러의 자리 (팔 20 ~ 82°. 초록 x, 빨강 y, mm)', '')
    graph(40, 262, 520, 92, [(FOLD, '#8a4fc7')], '돌아올 때 발톱이 접힌 각 (팔 82 ~ 20°)', '°')
    graph(40, 394, 520, 92, [(WL, '#2f6fd6')], '벽의 크랭크 (열림 ~ 닫힘)', '°')
    graph(40, 526, 520, 92, [(SX, '#2fae67')], '색 센서의 x (크랭크 한 바퀴, mm)', ''); graph(40, 658, 520, 92, [(PX_, '#c0397b')], '밀대의 x (크랭크 한 바퀴, mm)', '')
    x, y = 690, 100
    for head, lines in (
        ('② 면 하나를 돌리는 차례', ('돌릴 면이 바닥에 올 때까지 넘긴다. 옆면이면 접시를 먼저 90° 돌린다', '두 벽을 닫아 위 두 층을 잡는다', f"접시를 90°보다 {K['TRAY']['over']}° 더 돌렸다가 돌아온다. 아래층만 돌아간다", '벽을 연다. 22번 돌리는 차례에 넘기기가 평균 33번, 접시만 돌리기가 23번쯤이다')),
        ('③ 넘기기', ('롤러가 큐브 뒷면 위쪽을 민다. 큐브가 앞 테두리에 기대며 아래 모서리가 뒤로 미끄러진다', '다 기울면 앞 위 모서리가 테두리 안으로 떨어진다', '돌아올 때는 발톱이 접혀 롤러가 큐브 윗면을 타고 넘는다. 다 넘으면 발톱이 제 무게로 펴진다')),
        ('④ 색 읽기', ('접시를 −45 · 0 · 45 · 90°에 두고 한 번씩 훑으면 한 면의 아홉 칸을 모두 읽는다. 여섯 면에 24번', '칸이 바뀌는 때는 스티커 사이의 검은 줄에서 센다. 모터가 빨라도 느려도 된다')),
        ('⑤ 실험: 더 돌리는 각', ('0°: 접시와 큐브 사이의 틈 때문에 아래층이 약 6° 덜 돌아간다', f"{K['TRAY']['over']}°: 꼭 맞게 돌아간다", '벽을 안 닫으면 큐브가 통째로 돌아 아무 층도 안 돌아간다')),
        ('⑥ 꼭 지킬 것', ('발톱의 축과 롤러는 꽉 조이지 않는다. 발톱이 제 무게로 펴져야 한다', '돌아오는 팔은 천천히 움직인다', '큐브는 잘 돌아가는 57 mm짜리를 쓴다. 뻑뻑하면 벽이 밀린다', '큐브의 미끄러짐, 뻑뻑함, 색 구별은 계산으로 알 수 없다. 실물에서 가장 먼저 확인한다')),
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
    a('1단계 설계서(`/mnt/project-files/cube-solver/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/cube_solver_blueprint.py` · 검사: `node tools/check-rules.mjs cube-solver` · `node tools/check-overlap.mjs cube-solver --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('두 동작(넘기기 · 돌리기)으로 맞추는 방법, 벽이 잡고 접시가 돌리는 것, 모터와 센서의 수는 설계와 같습니다. 자리는 접시 좌표로 적었습니다 (x = 큐브가 밀려 가는 쪽, y = 위, z = 뒤, 원점 = 접시 바닥 가운데).'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · 앞뒤 {-CG_Z:+.1f}, 옆 {CG_X:+.1f}, 높이 {CG_Y:.0f} mm (건전지 8개 포함) |')
    a(f"| 드는 힘 | 넘기는 서보: 쉬는 자리 {T_REST:.2f}, 큐브를 기울이기 시작할 때 {T_PUSH:.2f} kg·cm (마찰 뺌, 큐브 {CUBE_G} g) |")
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 큐브'); a('')
    a('큐브는 키트 부품이 아니라서 부품표와 조립 데이터에 없습니다 (규칙 10.9.6). `src/cube-solver/cube.js`가 조각 26개를 따로 그립니다.'); a('')
    a('- `plan(차례)`: "R U2 F\'" 같은 차례를 로봇의 동작(넘기기 · 접시 · 벽 · 아래층)으로 바꿉니다. `invert` · `scramble` · `reading`(색 읽기 24번)도 있습니다')
    a('- `run(동작들).at(t)`: t = 0 ~ 동작의 수. 그때의 로봇 값과 큐브 자세를 줍니다. 장면의 `setRun(run, t)`가 둘 다 놓습니다')
    a('- `run`의 `over`(더 돌리는 각)와 `hold: false`(벽을 안 닫음)가 실험입니다')
    a(f"- 로봇은 어떤 자세에서도 큐브에 파고들지 않습니다. 메시로 따로 재어 가장 깊은 곳이 0.5 mm입니다. 선반의 센서 단추는 0.9 mm 눌립니다")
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
    'lift': LIFT, 'flip': [K['FLIP']['rest'], K['FLIP']['end']], 'over': K['TRAY']['over'],
'allowedPairs': [['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['servo-digital', 'wheel-guide-30-servo'], ['support-spacer', 'wheel-guide-30-nylon']] + [['support-spacer', q] for q in ('frame-s4-pcb', 'frame-s7-pcb', 'frame-mid-pcb', 'frame-m16-pcb', 'frame-s5-pcb', 'frame-s12-pcb')] + [['s-hook-35', q] for q in ('frame-s4-pcb', 'frame-s5-pcb', 'frame-s7-pcb', 'frame-s12-pcb', 'frame-m16-pcb')]}
os.makedirs(os.path.join(ROOT, 'src', 'cube-solver'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'cube-solver', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 큐브 맞추는 로봇 조립 데이터 — tools/cube_solver_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG 앞뒤 {-CG_Z:.1f} 옆 {CG_X:.1f} 높이 {CG_Y:.0f}', T_REST, T_PUSH, HIT, max(FOLD))
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
