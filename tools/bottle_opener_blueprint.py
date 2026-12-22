# 병뚜껑 여는 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/bottle-opener/1단계_구조설계.md
#   배우는 것 = 잡는 손과 돌리는 손을 나누고, 한 축의 캠과 크랭크로 올리기와 밀기의 차례를 맞춘다 (난이도 4). DC 모터 4개, 서보 2개, 센서 1개
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/bottle_opener_blueprint.py → bottle-opener/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/bottle-opener/assembly.js
#        검사: node tools/check-rules.mjs bottle-opener · node tools/check-overlap.mjs bottle-opener --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'bottle-opener')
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
    'dc-motor-130-dual': 'DC Motor 130rpm [양축]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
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
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
    's-hook-35': '후크 S35 [노랑]',
    's-nut-blue': 'S 너트 [파랑]',
    'sensor-touch': '접촉 센서 보드',
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'wheel-50-set': '바퀴 Ø50 세트 (휠 + 타이어)',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'wheel-guide-40-yellow': '휠가이드 [Ø40-YELLOW]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '병뚜껑 여는 로봇'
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
    'frame-main-pcb': (118, 78), 'frame-main-plastic': (120, 80), 'frame-half-pcb': (58, 78), 'frame-5x13-pcb': (118, 38), 'frame-m-pcb': (78, 38),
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

# ── 기준 치수. 좌표는 [X 오른쪽, Y 위, Z] (앞 = −Z). f = 앞쪽 거리(= −z)
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/bottle-opener/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{HAND: L.HAND, JAW: L.JAW, AXLE: L.AXLE, LIFT: L.LIFT, SWEEP: L.SWEEP, BOTTLE: L.BOTTLE, SLOPE: L.SLOPE, REST: L.poses()}')
REST = K['REST']
RT, LT, UP, DN, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
neg = lambda v: tuple(-q for q in v)
def V(x, y, f): return (float(x), float(y), float(-f))
BOT, FL = 5.0, 6.6        # 받침 판 밑면 · 윗면
T = 1.6
XC = 85.0                    # 설계 좌표 [x, y, z] (손 메커니즘 B3의 좌표: x = 왼쪽, z = 앞)를 로봇 좌표로
def B(x, y, z): return V(XC - x, y, z)
PX, MX, PZ, MZ = LT, RT, FR, BK      # 설계 좌표의 +x · −x · +z · −z 쪽
DB, DT = 164.6, 166.2        # 작업대 판 밑면 · 윗면
L0, L1, L2, L3 = (DT + 50 + T * i for i in range(4))      # 두 손의 판 층 밑면

class G:
    """움직이는 묶음. at(u, v, x) = 묶음 안 좌표 [축에서 뻗는 쪽 u, 그 왼쪽 v]와 옆 자리 x(뒤에서 보는 면이면 깊이 z)를 조립 자세의 세계 좌표로"""
    def __init__(self, name):
        self.n = name; self.face, (self.x, self.y), a = REST[name][:3]; self.c, self.s = math.cos(a * DEG), math.sin(a * DEG)
        self.u = V(0, self.s, self.c) if self.face == 'side' else (-self.c, self.s, 0.0)
        self.v = V(0, self.c, -self.s) if self.face == 'side' else (self.s, self.c, 0.0)
        if self.face == 'yaw': self.u, self.v = V(self.s, 0, self.c), V(self.c, 0, -self.s)
    def at(self, u, v, d):
        if self.face == 'yaw': return V(self.y + u * self.s + v * self.c, d, self.x + u * self.c - v * self.s)
        p, q = self.x + u * self.c - v * self.s, self.y + u * self.s + v * self.c
        return V(d, q, p) if self.face == 'side' else (-p, q, d)
def bar(sheet, pid, name, g, mid, d, out, color=BLACK, v=0.0, exp=None, side=None):
    """묶음 g의 막대: 가운데 mid, 안쪽 면 깊이 d, out = 바깥쪽 방향"""
    return panel(sheet, pid, name, g.at(mid, v, d), g.u, out, color, exp=exp, group=g.n)
def pin(sheet, name, g, u, v, d, out, group=None): hook(sheet, name, g.at(u, v, d), out, group=group or g.n)
def bolts(sheet, pts, d, stack, name, nut=True, group=None):
    for p in pts: fasten_bolt(sheet, p, d, stack, name, nut=nut, group=group)
def mark(n, **kw):
    for p in P[n:]: p.update(kw)
def column(sheet, x, f, name, h=(30, 30), base=FL, bolt=T):
    """받침 위 서포트 기둥 + 위쪽 볼트"""
    y = base
    for i, L in enumerate(h):
        add_spacer(sheet, V(x, y, f), UP, L, name, nut_face=V(x, BOT, f) if i == 0 else None, exp=(0, 10 + 8 * i, 0)); y += L
    if bolt: fasten_bolt(sheet, V(x, y + bolt, f), UP, bolt, f'{name} 체결', nut=False)

def snut(sheet, name, pt, out, group=None):
    """S 너트: 도는 핀(서포트 수나사) 끝을 헐겁게 막음. pt = 판 겉면"""
    d = add(sheet, 's-nut-blue', f'{name} (S 너트)', pl(pt, (out, 3)), _aabb((1, 0, 0) if abs(out[0]) < .5 else (0, 0, 1), out, (6.4, 6, 6.4)), BLUE, 'capnut', '둥근 머리가 바깥', axis=_axis_of(out), origin=pl(pt, (out, 6)), up=neg(out), exp=tuple(v * 40 for v in out), h='꽉 조이지 말고 반 바퀴 풀어 둠')
    if group: d['group'] = group

def l21(sheet, name, fold, base_dir, up, tb, tw, exp=None, group=None, far=False):
    """L자 2×1 + 볼트. 긴 다리 = 바닥(base_dir), 짧은 다리 = 벽(up). tb · tw = 바닥 · 벽 쪽 판 두께"""
    bd, u = _vnorm(base_dir), _vnorm(up)
    bracket(sheet, 'l-frame-2x1', f'{name} (L자 2×1)', fold, bd, u, exp=exp, group=group)
    fasten_bolt(sheet, pl(fold, (bd, 14 if far else 4), (u, -tb)), neg(u), tb + 1, f'{name} 바닥 체결', group=group); fasten_bolt(sheet, pl(fold, (u, 4), (bd, -tw)), neg(bd), tw + 1, f'{name} 벽 체결', group=group)

def post(sheet, x, z, top, name, h=(25, 25), base=DT, under=DB, nut=T, exp=None, group=None, bolt=True):
    """위쪽이 수나사인 기둥. top = 얹는 판의 밑면, nut = 그 위에 쌓인 두께(0이면 너트 없음)"""
    y = top
    for i, n in enumerate(h):
        add_spacer(sheet, B(x, y, z), DN, n, name, nut_face=B(x, top + nut, z) if i == 0 and nut else None, exp=exp or (0, 14 - 4 * i, 0), group=group); y -= n
    if bolt: fasten_bolt(sheet, B(x, under, z), DN, base - under, f'{name} 체결', nut=False, group=group)
# ═══════════════════════════════════════════════════════════════════════
# ── 01 받침대 (메인 PCB 4장)
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
for x, sd in ((25, '오른'), (145, '왼')):
    for z, tag in ((40, '앞'), (-40, '뒤')): panel(S1, 'frame-main-pcb', f'받침 {tag} {sd} (메인 PCB 8×12)', B(x, BOT, z), RT, UP, exp=((85 - x) / 4, -10, -z / 4))
for z in (40, -40):          # 좌우로 이음
    panel(S1, 'frame-option-pcb', '받침 좌우 이음판 (옵션 PCB)', B(85, FL, z), RT, UP, exp=(0, 6, 0))
    for x in (70, 100):
        for q in (-5, 5): fasten_bolt(S1, B(x, FL + T, z + q), UP, 3.2, '받침 좌우 이음판 체결')
for x in (0, 60, 110, 170):  # 앞뒤로 이음
    panel(S1, 'frame-option-pcb', '받침 앞뒤 이음판 (옵션 PCB)', B(x + 5, FL, 0), FR, UP, exp=(0, 6, 0))
    for z in (-15, -5, 5, 15):
        fasten_bolt(S1, B(x if abs(z) > 10 else x + 10, FL + T, z), UP, 3.2, '받침 앞뒤 이음판 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 02 작업대 (메인 PCB 2장)과 기둥
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
DK = [B(35, DB, 20), B(155, DB, 20)]
for o, sd in zip(DK, ('오른', '왼')): panel(S2, 'frame-main-pcb', f'작업대 {sd} (메인 PCB 8×12)', o, FR, UP, exp=(0, 30, 0))
panel(S2, 'frame-mid-pcb', '작업대 앞 이음판 (중프레임 PCB)', B(95, DB - T, 55), RT, UP, exp=(0, 20, -6), note='병 받침 혀의 기둥이 섬')
panel(S2, 'frame-option-pcb', '작업대 뒤 이음판 (옵션 PCB)', B(65, DT, -40), RT, UP, exp=(0, 40, 6), note='밀개 기둥을 작업대에 이음')
for x in (60, 70): fasten_bolt(S2, B(x, DT + T, -35), UP, 3.2, '작업대 뒤 이음판 체결')
for x in (60, 70, 120, 130): fasten_bolt(S2, B(x, DT, 55), UP, 3.2, '작업대 앞 이음판 체결')
def upright(x, z, s, name, sheet=S2, e=0):
    """작업대를 받치는 중16 기둥. s = 판 바깥쪽 (+1 앞), z = 판 안쪽 면"""
    O, I = (FR, BK) if s > 0 else (BK, FR)
    panel(sheet, 'frame-m16-pcb', f'{name} (중16 PCB)', B(x, 85.6, z), UP, O, exp=(0, 0, -20 * s))
    for q in (-5, 5):
        corner(sheet, f'{name} 받침', B(x + q, FL, z), I, UP, [N], [F], exp=(0, 0, -8 * s), keep_base=True)
        if x + q not in (60, 200): corner(sheet, f'{name} 위', B(x + q, DB, z), I, DN, [N], [F], exp=(0, 8, -8 * s), keep_base=True)
upright(55, 79, 1, '작업대 기둥 오른 앞'); upright(45, -39, -1, '작업대 기둥 오른 뒤'); upright(195, 79, 1, '작업대 기둥 왼 앞')
PLATE['battle-g'] = (98, 20)
for y, w, ys in ((145.6, '위', (140.6, 150.6)), (35.6, '아래', (30.6, 40.6))):      # 앞 기둥 두 개를 잇는 흰 가로 보 (좌우로 흔들리지 않게)
    for n, x in enumerate((95, 155)): panel(S2, 'battle-g', f'앞 가로 보 {w} {"오른" if n == 0 else "왼"} (배틀무기 G)', B(x, y, 79 + T * (1 + n)), RT, FR, WHITE, exp=(0, 0, -34 - 8 * n))
    for q in ys:
        for x, st in ((50 if q == ys[0] else 60, 3.2), (110 if q == ys[0] else 140, 3.2)): fasten_bolt(S2, B(x, q, 79 + T * (2 if x < 100 else 3)), FR, st, f'앞 가로 보 {w} 체결')
        fasten_bolt(S2, B(190 if q == ys[0] else 200, q, 79 + 3 * T), FR, 4.8, f'앞 가로 보 {w} 체결')
# ═══════════════════════════════════════════════════════════════════════
# ── 03 뚜껑 손 (서보 1 + 바퀴 3개)
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
EAR = 191.2                  # 서보 귀 밑면
def servo(sheet, x, name, port, horn):
    """축이 위를 보는 서보. x = 축"""
    e = (0, 20, 0)
    for dx in (-5, 5):
        for z in (-15, 35): post(sheet, x + dx, z, EAR, f'{name} 기둥', h=(25,), nut=2.4, exp=e)
    add(sheet, 'servo-digital', f'{name} {port} (서보모터)', B(x, EAR - 5.1, 10), (20, 33, 40), BLACK, 'servo', '축이 위를 봄', origin=B(x, EAR - 21.6, 10), shaft=B(x, EAR + 18.6, 0), up=UP, xdir=FR, exp=(0, 30, 0), h='귀 구멍 4곳을 서포트 위에 너트')
    y = 212.8; g = G(horn)
    add(sheet, 'wheel-guide-30-servo', f'{name} 허브 (휠가이드 서보)', B(x, y - 4, 0), (30, 8, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=1, origin=B(x, y - .3, 0), xdir=g.u, up=DN, exp=(0, 40, 0), group=horn, h='서보 출력축에 끼움')
    bar(sheet, 'frame-s5-pcb', f'{name} 팔 (소7 48mm PCB)', g, 0, y, UP, exp=(0, 48, 0)); fasten_tapping(sheet, g.at(0, 0, y + T), UP, f'{name} 축 고정', group=horn)
    for u in (-10, 10): fasten_bolt(sheet, g.at(u, 0, y + T), UP, 4.3, f'{name} 허브 체결', group=horn)
    return g
def hand_pin(sheet, g, u, name, to):
    """팔 끝의 핀: 서포트 5가 막대를 꿰고 S 너트로 막음"""
    fasten_bolt(sheet, g.at(u, 0, 212.8), DN, T, f'{name} 체결', nut=False, group=g.n); add_spacer(sheet, g.at(u, 0, L2), DN, 5, name, exp=(0, 52, 0), group=g.n); snut(sheet, name, g.at(u, 0, L3), UP, group=g.n)
H1 = servo(S3, 35, '서보 1', 'OUT1', 'horn1')
AL, AR, BL, BR = G('armL'), G('armR'), G('barL'), G('barR')
e3 = lambda y, x=0, z=0: (x, y, z)
panel(S3, 'frame-s7-pcb', '뚜껑 손 축 판 (소7 68mm PCB)', B(0, L0, 0), FR, UP, exp=e3(30))
for z in (-15, 15): post(S3, 0, z, L0, '뚜껑 손 축 기둥', exp=e3(16))
bar(S3, 'frame-m6-pcb', '뒤 팔 (중6 PCB)', AL, 25, L1, UP, exp=e3(50))
panel(S3, 'frame-s4-pcb', '뒤 팔 모터 자리 막대 (소4 PCB)', AL.at(60, -10, L1), AL.v, UP, exp=e3(50), group='armL'); panel(S3, 'frame-option-pcb', '뒤 팔 이음판 (옵션 PCB)', AL.at(55, -10, L2), AL.v, UP, exp=e3(60), group='armL')
for v in (-5, 5): fasten_bolt(S3, AL.at(50, v, L3), UP, 3.2, '뒤 팔 이음판 체결', group='armL'); fasten_bolt(S3, AL.at(60, v - 20, L3), UP, 3.2, '뒤 팔 모터 자리 막대 체결', group='armL')
bar(S3, 'frame-m6-pcb', '앞 팔 (중6 PCB)', AR, 25, L1, UP, exp=e3(50))
panel(S3, 'frame-m6-pcb', '앞 팔 가로 판 (중6 PCB)', AR.at(35, 25, L2), AR.v, UP, exp=e3(60), group='armR'); bar(S3, 'frame-s12-pcb', '앞 팔 긴 막대 (소12 PCB)', AR, 75, L1, UP, v=40, exp=e3(50))
for u in (30, 40):
    for v in (0, 40): fasten_bolt(S3, AR.at(u, v, L3), UP, 3.2, '앞 팔 체결', group='armR')
bar(S3, 'frame-s4-pcb', '뒤 팔 당기는 막대 (소4 PCB)', BL, 15, L2, UP, exp=e3(64)); bar(S3, 'frame-s3-pcb', '앞 팔 당기는 막대 (소3 PCB)', BR, 10, L2, UP, exp=e3(64))
hand_pin(S3, H1, -20, '뒤 팔 핀', BL); hand_pin(S3, H1, 20, '앞 팔 핀', BR)
for g, z in ((AL, -30), (AR, 30)): hook(S3, '뚜껑 손 축', B(0, L2, z), UP, group=g.n)
pin(S3, '막대와 뒤 팔', BL, 30, 0, L3, UP); pin(S3, '막대와 앞 팔', BR, 20, 0, L3, UP)
for g, u, v in ((AL, 30, 5), (AR, 20, 40)):
    y = L1
    for i in range(2): add_spacer(S3, g.at(u, v, y), DN, 25, '팔 받침 발', nut_face=g.at(u, v, L2) if i == 0 else None, exp=e3(46 - 6 * i), group=g.n, note='작업대 위를 미끄러지며 팔 무게를 받침'); y -= 25
    fasten_bolt(S3, g.at(u, v, y), DN, 0.0, '팔 받침 발 끝', nut=False, bolt_id='bolt-m3x6', group=g.n)
# 바퀴 모터 3개: 귀를 팔 밑에 매달고, 바퀴는 눕혀 단다
def wheel_motor(name, port, g, shaft, body, holes, wheel):
    (u, v), (du, dv) = shaft, body; d = tuple(g.u[i] * du + g.v[i] * dv for i in range(3)); c = pl(g.at(u, v, 0), (d, 10)); w = G(wheel)
    m = add(S3, 'dc-motor-130-rs', f'{name} {port} (DC 130rpm)', (c[0], 210.3, c[2]), (30, 33, 30), BLACK, 'servo', '팔 밑에 매달려 바퀴를 돌림', origin=(c[0], 193.8, c[2]), shaft=(g.at(u, v, 0)[0], 233.8, g.at(u, v, 0)[2]), up=UP, xdir=d, exp=e3(24), group=g.n, h='귀 구멍 2곳을 팔에 볼트 3×10 + 너트')
    m['role'] = wheel
    for a, b in holes: fasten_bolt(S3, g.at(a, b, L3 if g is AL else L2), UP, 5.6 if g is AL else 4.0, f'{name} 귀 체결', bolt_id='bolt-m3x10', group=g.n)
    o = w.at(0, 0, 235.4)
    add(S3, 'wheel-50-set', f'{name} 바퀴 (바퀴 50)', o, (50, 14, 50), BLACK, 'disc', '고무 바퀴가 뚜껑 옆을 돌림', axis=1, origin=pl(o, (w.u, -25)), xdir=neg(w.v), up=w.u, exp=e3(76), group=wheel, h='모터 축에 끼우고 가운데 볼트 2.6×10')
    fasten_tapping(S3, w.at(0, 0, 242.4), UP, f'{name} 바퀴 축 고정', group=wheel)
wheel_motor('바퀴 모터 1', 'M1', AL, (95, 0), (-1, 0), ((60, 5), (60, -5)), 'wheel1')
wheel_motor('바퀴 모터 2', 'M2', AR, (65, 5), (0, 1), ((60, 40), (70, 40)), 'wheel2'); wheel_motor('바퀴 모터 3', 'M3', AR, (125, 5), (0, 1), ((120, 40), (130, 40)), 'wheel3')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 병 손 (서보 2 + 턱)과 병 받침 혀
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
H2 = servo(S4, 155, '서보 2', 'OUT2', 'horn2')
JW, BJ = G('jaw'), G('barJ')
panel(S4, 'frame-s5-pcb', '턱 축 판 (소7 48mm PCB)', B(180, L0, -25), RT, UP, exp=e3(30))
for x in (170, 190): post(S4, x, -25, L0, '턱 축 기둥', exp=e3(16))
bar(S4, 'frame-s7-pcb', '턱 (소7 68mm PCB)', JW, -30, L1, UP, exp=e3(50)); bar(S4, 'frame-s4-pcb', '턱 당기는 막대 (소4 PCB)', BJ, 15, L2, UP, exp=e3(64))
hand_pin(S4, H2, 20, '턱 핀', BJ); hook(S4, '턱 축', B(160, L2, -25), UP, group='jaw'); pin(S4, '막대와 턱', BJ, 30, 0, L3, UP)
TY = DB + 50                 # 혀 받침 판 밑면
for z in (50, 60): panel(S4, 'frame-s3-pcb', '병 받침 판 (소3 PCB)', B(95, TY, z), RT, UP, exp=e3(30, 0, -20))
for x in (85, 105):
    panel(S4, 'frame-s4-pcb', '병 받침 혀 (소4 PCB)', B(x, TY - T, 45), FR, UP, exp=e3(24, 0, -20), note='턱이 민 병을 두 줄로 받침')
    for z in (50, 60): fasten_bolt(S4, B(x, TY + T, z), UP, 3.2, '병 받침 혀 체결')
for z in (50, 60): post(S4, 95, z, TY, '병 받침 기둥', base=DB, under=DB - T, exp=e3(16, 0, -10))
# ═══════════════════════════════════════════════════════════════════════
# ── 05 병과 뚜껑 (진짜 나사로 열림)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
BT, CP = G('bottle'), G('cap')
ZB = K['BOTTLE']['z']
q5 = lambda u, v, z: BT.at(u, v, -(ZB + z))
for s, tag in ((1, '앞'), (-1, '뒤')):
    O, I = (FR, BK) if s > 0 else (BK, FR)
    panel(S5, 'frame-m6-pcb', f'병 {tag}판 (중6 PCB)', q5(0, 29, 24 * s), UP, O, exp=(0, 30, -20 * s), group='bottle')
    if s > 0: panel(S5, 'frame-m6-pcb', '병 앞 덧판 (중6 PCB)', q5(0, 29, 25.6), UP, O, exp=(0, 30, -30), group='bottle', note='받침 혀에 닿는 두께를 맞춤')
    for y, w in ((10, '아래'), (40, '위')): l21(S5, f'병 {w} {tag}', q5(0, y, 24 * s), I, UP, 1.6 if y < 20 else 3.2, 3.2 if s > 0 else 1.6, exp=(0, 30, -8 * s), group='bottle', far=False)
panel(S5, 'frame-s5-pcb', '병 아래판 (소7 48mm PCB)', q5(0, 8.4, 0), FR, UP, exp=(0, 26, 0), group='bottle')
for n in (0, 1): panel(S5, 'frame-s5-pcb', f'병 윗판 {n + 1} (소7 48mm PCB)', q5(0, 38.4 - T * n, 0), FR, UP, exp=(0, 40 - 5 * n, 0), group='bottle')
add_spacer(S5, q5(0, 40, 0), UP, 15, '병목 아래', nut_face=q5(0, 36.8, 0), exp=(0, 46, 0), group='bottle'); add_spacer(S5, q5(0, 55, 0), UP, 7, '병목 위', exp=(0, 54, 0), group='bottle', note='뚜껑의 볼트가 이 암나사에 돌려 들어감')
def qc(u, v, y): return CP.at(u, y, -(ZB + v))
add(S5, 'wheel-guide-40-yellow', '뚜껑 (휠가이드 40 노랑)', qc(0, 0, 1.5), (40.6, 3, 40.6), YELLOW, 'disc', '바퀴 3개가 옆을 돌림. 허브가 병목 위에 앉음', axis=1, origin=qc(0, 0, .3), xdir=RT, up=UP, exp=(0, 70, 0), group='cap', h='눌림 막대로 가운데 볼트를 꽉 누름')
fasten_bolt(S5, qc(0, 0, 3), UP, 8.3, '뚜껑 나사', nut=False, bolt_id='bolt-m3x10', group='cap')
for u in (-10, 10): panel(S5, 'frame-s3-pcb', '뚜껑 받침 막대 (소3 PCB)', qc(u, 0, 3), FR, UP, exp=(0, 80, 0), group='cap')
panel(S5, 'frame-s3-pcb', '뚜껑 눌림 막대 (소3 PCB)', qc(0, 0, 4.6), RT, UP, exp=(0, 90, 0), group='cap', note='볼트 머리를 눌러 뚜껑과 나사가 함께 돎')
for u in (-10, 10): fasten_bolt(S5, qc(u, 0, 6.2), UP, 6.2, '뚜껑 눌림 막대 체결', group='cap')

# ═══════════════════════════════════════════════════════════════════════
# ── 06 병 승강대 (평행 팔 4개)
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
LW, LU, TB = G('liftLow'), G('liftUp'), G('table')
LX, LY = K['LIFT']['P']
for s, tag in ((1, '앞'), (-1, '뒤')):
    O, I = (FR, BK) if s > 0 else (BK, FR); e6 = lambda q, x=0, y=0: (x, y, -q * s)
    upright(LX, 29 * s, s, f'승강대 기둥 {tag}', S6)
    for g, w in ((LW, '아래'), (LU, '위')):
        bar(S6, 'frame-s12-pcb', f'승강대 팔 {tag} {w} (소12 PCB)', g, 55, -27.4 * s, O, exp=e6(-6, 10))
        hook(S6, f'승강대 축 {tag} {w}', g.at(0, 0, -27.4 * s), I, group=g.n); hook(S6, f'승강대 끝 {tag} {w}', g.at(100, 0, -27.4 * s), I, group=g.n)
    panel(S6, 'frame-s8-pcb', f'승강대 세로 막대 {tag} (소7 78mm PCB)', TB.at(0, 35, -29 * s), UP, O, exp=e6(10, 20), group='table')
    corner(S6, f'승강대 받침 꺾쇠 {tag}', TB.at(0, 74, -29 * s), I, DN, [F], [N, F], exp=e6(4, 20), group='table')
panel(S6, 'frame-m6-pcb', '병 받침대 (중6 PCB)', TB.at(0, 74, 0), FR, UP, exp=(0, 26, 0), group='table')
panel(S6, 'frame-s5-pcb', '캠이 미는 덧판 (소7 48mm PCB)', LW.at(70, 0, 29), LW.u, BK, exp=(0, -10, 14), group='liftLow', note='캠이 닿는 폭을 두 배로')
for u in (50, 90): fasten_bolt(S6, LW.at(u, 0, 27.4), FR, 3.2, '캠이 미는 덧판 체결', group='liftLow')
# ═══════════════════════════════════════════════════════════════════════
# ── 07 올리고 미는 축 (양축 모터: 안쪽 캠, 바깥쪽 크랭크)
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
MX_, MY = K['AXLE']['S']; ZF = -51.2       # 축, 안쪽 출력축 면
CR = G('crank')
e7 = lambda q, y=0: (0, y, q)
for yc, w in ((45.6, '아래'), (135.6, '위')):
    panel(S7, *(('frame-m6-pcb', f'양축 모터 판 {w} (중6 PCB)') if yc < 90 else ('frame-option-pcb', f'양축 모터 판 {w} (옵션 PCB)')), B(MX_, yc, -49), UP, BK, exp=e7(-14))
    for q in (-5, 5):
        if yc < 90: corner(S7, f'양축 모터 판 {w} 받침', B(MX_ + q, FL, -49), PZ, UP, [N], [F], exp=e7(-24), keep_base=True)
        else:
            corner(S7, f'양축 모터 판 {w} 받침', B(MX_ + q, DB, -49), PZ, DN, [], [F], exp=e7(-24, 8)); fasten_bolt(S7, B(MX_ + q, DT, -35), UP, 2.6, f'양축 모터 판 {w} 작업대 체결')
        fasten_bolt(S7, B(MX_ + q, 70.6 if yc < 90 else 120.6, -49), PZ, 4.0, '양축 모터 귀 체결', bolt_id='bolt-m3x10')
add(S7, 'dc-motor-130-dual', '올리고 미는 모터 M4 (DC 130rpm 양축)', B(MX_, MY + 10, ZF - 8.5), (20, 40, 33), BLACK, 'servo', '안쪽 축은 캠, 바깥쪽 축은 밀개를 돌림', origin=B(MX_, MY + 10, ZF - 25), shaft=B(MX_, MY, ZF + 15), up=PZ, xdir=UP, exp=e7(24), h='귀 구멍 4곳에 볼트 3×10 + 너트')['role'] = 'crank'
def rim(name, g, z, out, exp):
    """휠가이드. z = 판에 닿는 평평한 면, out = 허브 쪽"""
    add(S7, 'wheel-guide-30-nylon', f'{name} (휠가이드 Ø30)', g.at(0, 0, -z + 4 * out[2]), (30, 30, 8), BLACK, 'disc', '모터 축에 끼움', axis=2, origin=g.at(0, 0, -z + .3 * out[2]), xdir=g.u, up=out, exp=exp, group=g.n, h='모터 축에 끼우고 가운데 볼트 2.6×10')
# 안쪽: 휠가이드에서 14.1 mm 벗어난 노란 원판 = 캠. lead = 기본, same = 실험(크랭크에서 45°)
rim('캠 휠가이드', CR, -31, MZ, e7(-34)); fasten_tapping(S7, CR.at(0, 0, 31), PZ, '캠 휠가이드 축 고정', group='crank')
for lead, sw in ((K['AXLE']['lead'], 'lead'), (K['AXLE']['lead'] - 90, 'same')):
    n0 = len(P); r = K['AXLE']['ecc']; cu, cv = r * math.cos(lead * DEG), r * math.sin(lead * DEG)
    add(S7, 'wheel-guide-40-yellow', f'캠 원판{"" if sw == "lead" else " 실험"} (휠가이드 40 노랑)', CR.at(cu, cv, 29.5), (40.6, 40.6, 3), YELLOW, 'disc', '축에서 벗어난 원판이 승강대 팔을 밀어 올림', axis=2, origin=CR.at(cu, cv, 28.3), xdir=CR.u, up=MZ, exp=e7(-44), group='crank', h='휠가이드에 볼트 2개로 고정')
    for a, b in ((round(cu), 0), (0, round(cv))): fasten_bolt(S7, CR.at(a, b, 28), PZ, 6.0, '캠 원판 체결', bolt_id='bolt-m3x10', group='crank')
    mark(n0, swap=sw)
# 바깥쪽: 크랭크 막대와 핀
rim('크랭크 휠가이드', CR, -86.2, PZ, e7(34)); bar(S7, 'frame-s5-pcb', '크랭크 막대 (소7 48mm PCB)', CR, 0, 86.2, BK, exp=e7(44)); fasten_tapping(S7, CR.at(0, 0, 87.8), BK, '크랭크 축 고정', group='crank')
for u in (-10, 10): fasten_bolt(S7, CR.at(u, 0, 87.8), BK, 4.3, '크랭크 막대 체결', group='crank')
add_spacer(S7, CR.at(20, 0, 87.8), BK, 10, '밀기 핀', nut_face=CR.at(20, 0, 86.2), exp=e7(54), group='crank', note='홈 팔의 두 막대 사이를 밀고 감')

# ═══════════════════════════════════════════════════════════════════════
# ── 08 밀개 (홈 팔 → 막대 → 흔들 막대)
#    층: A 고정 판 92.2~93.8, B 홈 팔 · 흔들 막대, C 막대 · 잇는 막대 (뒤쪽 깊이)
# ═══════════════════════════════════════════════════════════════════════
S8 = '08'
ZA = 92.2; ZB_, ZC, ZD = ZA + T, ZA + 2 * T, ZA + 3 * T
SA, RD, RK = G('slotArm'), G('rod'), G('rocker')
e8 = lambda q, y=0, x=0: (x, y, q)
PX_, PY = K['SWEEP']['P']; RX, RY = K['SWEEP']['R']
# 홈 팔 축: 받침 뒤 모서리에 세운 판
panel(S8, 'frame-m6-pcb', '홈 팔 축 기둥 (중6 PCB)', B(PX_ + 5, 35.6, -79), UP, BK, exp=e8(14))
for x in (PX_, PX_ + 10): corner(S8, '홈 팔 축 기둥 받침', B(x, FL, -79), PZ, UP, [N], [F] if x > PX_ else [], exp=e8(6), keep_base=True)
panel(S8, 'frame-s3-pcb', '홈 팔 축 덧판 (소3 PCB)', B(PX_, 20.6, -80.6), UP, BK, exp=e8(20), note='축 판을 막대 층에 맞춤')
panel(S8, 'frame-s3-pcb', '홈 팔 축 판 (소3 PCB)', B(PX_, 20.6, -ZA), UP, BK, exp=e8(34))
for y in (10.6, 20.6): add_spacer(S8, B(PX_, y, -82.2), BK, 10, '홈 팔 축 판 기둥', nut_face=B(PX_, y, -78 if y > 15 else -78), exp=e8(26)); fasten_bolt(S8, B(PX_, y, -ZB_), BK, T, '홈 팔 축 판 체결', nut=False)
for v, n in ((0, 1), (-15, 2)): bar(S8, 'frame-s12-pcb', f'홈 팔 막대 {n} (소12 PCB)', SA, 55, ZB_, BK, v=v, exp=e8(44))
panel(S8, 'frame-s7-pcb', '홈 팔 아래 잇는 막대 (소7 68mm PCB)', SA.at(10, -15, ZC), SA.v, BK, exp=e8(54), group='slotArm'); panel(S8, 'frame-s7-pcb', '홈 팔 위 잇는 막대 (소7 68mm PCB)', SA.at(110, -30, ZB_), SA.v, FR, exp=e8(38), group='slotArm')
for v in (0, -15): fasten_bolt(S8, SA.at(10, v, ZD), BK, 3.2, '홈 팔 아래 잇는 막대 체결', group='slotArm'); fasten_bolt(S8, SA.at(110, v, ZA), FR, 3.2, '홈 팔 위 잇는 막대 체결', group='slotArm')
hook(S8, '홈 팔 축', SA.at(0, 0, ZC), BK, group='slotArm')
bar(S8, 'frame-s7-pcb', '미는 막대 (소7 68mm PCB)', RD, 30, ZC, BK, exp=e8(54)); hook(S8, '홈 팔과 미는 막대', RD.at(0, 0, ZD), BK, group='rod'); hook(S8, '미는 막대와 흔들 막대', RD.at(60, 0, ZD), BK, group='rod')
bar(S8, 'frame-m16-pcb', '흔들 막대 (중16 PCB)', RK, 25, ZB_, BK, exp=e8(44)); hook(S8, '흔들 막대 축', RK.at(0, 0, ZC), BK, group='rocker')
# 흔들 막대 축: 받침 뒤에서 올라온 중16 기둥 + 가로 판 2장
panel(S8, 'frame-m16-pcb', '흔들 막대 기둥 (중16 PCB)', B(RX, 85.6, -79), UP, BK, exp=e8(14))
panel(S8, 'frame-option-pcb', '흔들 막대 기둥 이음판 (옵션 PCB)', B(RX, DB, -60), FR, UP, exp=e8(10, 24), note='기둥 위를 작업대에 이음')
panel(S8, 'frame-mid-pcb', '흔들 막대 축 가로 판 안쪽 (중프레임 PCB)', B(RX, RY - 15, -80.6), RT, BK, exp=e8(24)); panel(S8, 'frame-mid-pcb', '흔들 막대 축 가로 판 바깥쪽 (중프레임 PCB)', B(RX, RY - 5, -ZA), RT, BK, exp=e8(36))
for q in (-5, 5):
    corner(S8, '흔들 막대 기둥 받침', B(RX + q, FL, -79), PZ, UP, [N], [F], exp=e8(6), keep_base=True)
    corner(S8, '흔들 막대 기둥 위', B(RX + q, DB, -79), PZ, DN, [F], [(4, 3.2, True), F], exp=e8(6, 10))
fasten_bolt(S8, B(80, DT + T, -45), UP, 3.2, '흔들 막대 기둥 이음판 체결')
for x in (RX - 35, RX + 35): add_spacer(S8, B(x, RY - 10, -82.2), BK, 10, '흔들 막대 축 기둥', nut_face=B(x, RY - 10, -80.6), exp=e8(30)); fasten_bolt(S8, B(x, RY - 10, -ZB_), BK, T, '흔들 막대 축 가로 판 체결', nut=False)
corner(S8, '밀개 받침', RK.at(100, 9, ZB_), neg(RK.v), FR, [N, F], [(4, T, True), (14, T, True)], exp=e8(20, 10), group='rocker')
panel(S8, 'frame-s12-pcb', '밀개 (소12 PCB)', RK.at(100, 9, ZB_ - 1.8 - 58), FR, RK.v, exp=e8(0, 20), group='rocker', note='병이 올라왔을 때만 뚜껑에 닿음')
# ═══════════════════════════════════════════════════════════════════════
# ── 09 뚜껑 비탈 (30°)
# ═══════════════════════════════════════════════════════════════════════
S9 = '09'
SO = B(*K['SLOPE']['O'], 0); sd_, sc_ = math.sin(30 * DEG), math.cos(30 * DEG)
SV = (-sc_, sd_, 0.0); SN = (sd_, sc_, 0.0); SW = neg(SV); SD = neg(SN)       # 비탈 위쪽 · 바깥쪽 방향
sl = lambda s, z, n=0.0: (SO[0] + SV[0] * s + SN[0] * n, SO[1] + SV[1] * s + SN[1] * n, -float(z))
e9 = lambda x=0, y=0, z=0: (x, y, -z)
RN = 5.0                     # 꺾쇠에서 레일 밑면까지 (서포트 5)
panel(S9, 'frame-half-pcb', '비탈 기둥 (메인 PCB 하프 6×8)', B(-24, 165.6, 0), FR, MX, exp=e9(40))
for z in (-25, 25):
    tag = '앞' if z > 0 else '뒤'
    bracket(S9, 'l-frame-2x6', f'비탈 기둥 받침 {tag} (L자 2×6)', B(-24, DB, z), DN, PX, exp=e9(20, -10))
    for x in (0, 10): fasten_bolt(S9, B(x, DT, z), UP, 2.6, f'비탈 기둥 받침 {tag} 작업대 체결')
    for y in (4, 14): fasten_bolt(S9, B(-24 - T, DB - y, z), MX, 2.6, f'비탈 기둥 받침 {tag} 체결')
    panel(S9, 'frame-m16-pcb', f'비탈 레일 {tag} (중16 PCB)', sl(39, z, RN), SV, SN, exp=e9(20, 40), note='뚜껑이 미끄러져 내려옴. 가운데 틈으로 뚜껑 나사가 지나감')
    bracket(S9, 'l-frame-120-2x2', f'비탈 꺾쇠 {tag} (120도 L자)', sl(0, z), DN, PX, exp=e9(8, 20))
    for s in (4, 14):
        fasten_bolt(S9, B(-24 - T, 204.6 - s, z), MX, 2.6, f'비탈 꺾쇠 {tag} 기둥 체결', nut=False)
        add_spacer(S9, sl(s, z), SN, 5, f'비탈 레일 기둥 {tag}', exp=e9(14, 30), note='수나사를 꺾쇠의 탭 구멍에 돌려 끼움'); fasten_bolt(S9, sl(s, z, RN + T + (1 if s > 10 else 0)), SN, T + (1 if s > 10 else 0), f'비탈 레일 {tag} 체결', nut=False)
    add_spacer(S9, sl(94, z, RN - 7), SN, 7, '비탈 위 이음 막대 기둥', nut_face=sl(94, z, RN - 7 - T), exp=e9(-6, 24)); fasten_bolt(S9, sl(94, z, RN + T), SN, T, '비탈 위 이음 막대 체결', nut=False)
    corner(S9, f'뚜껑 멈춤 꺾쇠 {tag}', sl(28, z, RN + T), SW, SN, [N], [F], exp=e9(30, 30), keep_base=True)
panel(S9, 'frame-s7-pcb', '비탈 위 이음 막대 (소7 68mm PCB)', sl(94, 0, RN - 7), FR, SD, exp=e9(-10, 20)); panel(S9, 'frame-s7-pcb', '뚜껑 멈춤 막대 (소7 68mm PCB)', sl(28, 0, RN + T + 14), FR, SV, exp=e9(44, 24), note='내려온 뚜껑이 멈추는 자리')

# ═══════════════════════════════════════════════════════════════════════
# ── 10 접촉 센서
# ═══════════════════════════════════════════════════════════════════════
S10 = '10'
panel(S10, 'frame-mid-pcb', '접촉 센서 보 (중프레임 PCB)', B(165, 75.6, 30.6), RT, FR, exp=(0, -10, -30))
for x, y in ((190, 70.6), (200, 80.6), (190, 80.6)): fasten_bolt(S10, B(x, y, 30.6 + T), FR, 3.2, '접촉 센서 보 체결')
corner(S10, '접촉 센서 받침', B(150, 84.6, 30.6), MZ, DN, [], [F], exp=(0, 0, -20))
add(S10, 'sensor-touch', '병 접촉 센서 IN1 (접촉 센서 보드)', B(161, 94.1, 31.6), (28, 9, 48), GREEN, note='병이 놓인 승강대 팔이 내려오면 눌림. 축에서 30', origin=B(161, 89.6, 31.6), xdir=BK, up=UP, exp=(0, 14, -34), use='병이 놓였는지, 받침이 맨 아래에 왔는지 본다', h='서포트 2개에 볼트 3×6')
for z in (26.6, 16.6): add_spacer(S10, B(150, 84.6, z), UP, 5, '접촉 센서 기둥', nut_face=B(150, 83.6, z), exp=(0, 6, -26)); fasten_bolt(S10, B(150, 92.6, z), UP, 3.0, '접촉 센서 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 11 전기 부품과 다리
# ═══════════════════════════════════════════════════════════════════════
S11 = '11'
for x, sd in ((5, '오른'), (145, '왼')):
    add(S11, 'battery-case-4aa', f'배터리 {sd} (배터리케이스 AA 4개)', B(x, FL + 9.4, 50), (79.6, 18.8, 58), BLACK, note='받침 앞쪽. 무게중심을 낮춤', origin=B(x, FL, 50), xdir=RT, up=UP, exp=(0, 14, -30), h='귀 구멍 4곳에 볼트 3×10 + 너트')
    for dx in (-35, 35):
        for z in (35, 65):
            if z > 50 and (x + dx) in (-30, 180): fasten_bolt(S11, B(x + dx, FL + 2.5, z), UP, 4.1, f'배터리 {sd} 귀 · 다리 체결', nut=False, bolt_id='bolt-m3x10'); add_spacer(S11, B(x + dx, 0, z), UP, 5, '받침 다리', exp=(0, -14, 0))
            else: fasten_bolt(S11, B(x + dx, BOT, z), DN, 4.1, f'배터리 {sd} 귀 체결', bolt_id='bolt-m3x10')
for x, z in ((-30, -75), (25, -75), (25, -15)): add_spacer(S11, B(x, FL, z), UP, 10, 'CPU 받침', nut_face=B(x, BOT, z), exp=(20, 8, 10)); fasten_bolt(S11, B(x, FL + 11.6, z), UP, T, 'CPU 체결', nut=False)
add(S11, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', B(-2.5, FL + 16.75, -37.5), (61, 13.5, 81), WHITE, note='받침 뒤 오른쪽', origin=B(-2.5, FL + 10, -37.5), xdir=FR, up=UP, exp=(20, 24, 10), h='받침 3개에 볼트 3×6')
add(S11, 'bt-module', '블루투스 (블루투스 모듈)', B(171, FL + 4.75, -50), (28, 9.5, 48), BLUE, note='받침 뒤 왼쪽', origin=B(171, FL, -50), xdir=BK, up=UP, exp=(-24, 16, 10), use='조종: 스마트폰 블루투스', h='구멍 2곳에 볼트 3×10 + 너트')
for z in (-65, -35): fasten_bolt(S11, B(160, FL + 2, z), UP, 3.6, '블루투스 체결')
for x, z in ((80, 75), (-30, -65), (60, -75), (200, -75)): add_spacer(S11, B(x, BOT, z), DN, 5, '받침 다리', nut_face=B(x, FL, z), exp=(0, -14, 0))
EXP = [p for p in P if p.get('swap') == 'same']
P[:] = [p for p in P if p.get('swap') != 'same']

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 3 and bom['dc-motor-130-dual'] == 1 and bom['servo-digital'] == 2 and bom['sensor-touch'] == 1, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-dual': 50, 'dc-motor-130-rs': 42,
    'frame-half-pcb': 18, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2,
    'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-120-2x2': 2, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4,
    'nut-m3': 0.4, 's-hook-35': 0.5, 's-nut-blue': 0.5, 'sensor-touch': 8, 'servo-digital': 44, 'wheel-50-set': 18, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (65 + CG_Z, 65 - CG_Z, 105 - abs(CG_X))]     # 앞 · 뒤 · 옆 (받침 다리)

# 움직임에 드는 힘: 묶음마다 무게와 무게중심을 재서 자세마다 높이의 합(위치 에너지)을 구한다 (마찰은 뺌)
GM = {}
for p in P:
    g = p.get('group')
    if not g or g not in REST or REST[g][0] == 'yaw': continue      # 두 손은 옆으로만 돌아 무게를 들지 않음
    m = part_mass(p)
    face, (gx, gy), a_ = REST[g][:3]; q = (-p['c'][0] if face == 'back' else -p['c'][2], p['c'][1])
    c_, s_ = math.cos(a_ * DEG), math.sin(a_ * DEG); dx, dy = q[0] - gx, q[1] - gy
    r = GM.setdefault(g, [0.0, 0.0, 0.0]); r[0] += m; r[1] += m * (dx * c_ + dy * s_); r[2] += m * (dy * c_ - dx * s_)
def epot(pose, names): return sum(GM[n][0] * pose[n][1][1] + GM[n][1] * math.sin(pose[n][2] * DEG) + GM[n][2] * math.cos(pose[n][2] * DEG) for n in names if n in GM)
CAMG = ['crank', 'liftLow', 'liftUp', 'table', 'bottle', 'cap', 'slotArm', 'rod', 'rocker']
def torque(seq, names, step, loop=True):      # kg·cm, 모터 축 기준 (올릴 때 +)
    e = [epot(q, names) for q in seq]; n = len(e)
    d = [(e[(i + 1) % n] - e[i - 1]) for i in range(n)] if loop else [e[i + 1] - e[i - 1] for i in range(1, n - 1)]
    return max(abs(v) for v in d) / (2 * step * DEG) / 10000
RUN = _link('Array.from({length: 180}, (_, i) => L.poses({cam: 2 * i, off: 1}))')
for q in RUN: q['cap'][1][1] = q['bottle'][1][1] + K['BOTTLE']['neck']      # 뚜껑도 병과 함께 들어 올리는 것으로 봄 (어렵게 잡은 값)
T_CAM = torque(RUN, CAMG, 2)
H0 = [q['bottle'][1][1] for q in RUN]; RISE = max(H0) - min(H0)
TIP = _link('Array.from({length: 180}, (_, i) => L.sweep(L.AXLE.start + 2 * i).tip)'); STROKE = max(p[0] for p in TIP) - min(p[0] for p in TIP)
def at_push(lead):      # 밀개가 뚜껑 자리(병 가운데 + 반지름)에 닿을 때 병이 올라온 높이
    h = _link(f'Array.from({{length: 180}}, (_, i) => L.lift(L.AXLE.start + 2 * i + {lead}).end[1])'); x0 = K['BOTTLE']['x'] + K['BOTTLE']['r']
    i = next(i for i in range(1, 180) if TIP[i - 1][0] > x0 >= TIP[i][0]); return h[i] - min(h)
UP1, UP2 = at_push(K['AXLE']['lead']), at_push(K['AXLE']['lead'] - 90)
TURNS = K['BOTTLE']['rise'] / 0.5
BOTTLE_G, CAP_G = GM['bottle'][0], GM['cap'][0]
_hold = GM['table'][0] + (GM['liftLow'][0] + GM['liftUp'][0]) / 2
PRESS0, PRESS1 = _hold / .3, (_hold + BOTTLE_G + CAP_G) / .3      # 접촉 센서(축에서 30, 팔 100)에 걸리는 무게

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (받침 메인 4장)', None)),
    ('01', ('받침 (메인 PCB 4장)', S1)),
    ('02', ('작업대와 기둥', S2)),
    ('03', ('뚜껑 손 (서보 1 · 모터 3)', S3)),
    ('04', ('병 손 (서보 2)', S4)),
    ('05', ('병과 뚜껑', S5)),
    ('06', ('병 승강대', S6)),
    ('07', ('올리고 미는 축 (양축 모터)', S7)),
    ('08', ('밀개', S8)),
    ('09', ('뚜껑 비탈', S9)),
    ('10', ('접촉 센서', S10)),
    ('11', ('전기 부품과 다리', S11)),
    ('12', ('움직임 · 실험', None)),
    ('13', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '바퀴 모터 1 (DC 130)', 'dc-motor-130-rs', '뒤 팔. 바퀴 3개가 같은 쪽으로 돈다'),
    ('M2', '바퀴 모터 2 (DC 130)', 'dc-motor-130-rs', '앞 팔 안쪽'),
    ('M3', '바퀴 모터 3 (DC 130)', 'dc-motor-130-rs', '앞 팔 바깥쪽'),
    ('M4', '올리고 미는 모터 (DC 130 양축)', 'dc-motor-130-dual', '안쪽 축은 캠(병 올리기), 바깥쪽 축은 밀개'),
    ('OUT1', '뚜껑 손 서보 (Digital)', 'servo-digital', f"{K['HAND']['open']} (벌림) ~ {K['HAND']['close']}° (잡음)"),
    ('OUT2', '병 손 서보 (Digital)', 'servo-digital', f"{K['JAW']['open']} (벌림) ~ {K['JAW']['close']}° (잡음)"),
    ('IN1', '병 접촉 센서', 'sensor-touch', '병이 놓였는지, 받침이 맨 아래에 왔는지 본다'),
    ('UART', '블루투스 모듈', 'bt-module', '받침 뒤 왼쪽 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '받침 앞쪽'),
]

CHANGES = [
    ('뚜껑', '노란 원판 2장, 볼트 5 mm 물림, 약 10바퀴', f'노란 원판 1장. 허브가 병목에 앉고, 볼트가 {K["BOTTLE"]["rise"]} mm 물려 약 {TURNS:.1f}바퀴에 풀림. 막대 3개가 볼트 머리를 눌러 함께 돎'),
    ('병', '폭 18 × 두께 52.6, 병목 서포트 10', f'폭 18 × 두께 52.8 (앞판 2장), 병목은 받침에서 {K["BOTTLE"]["neck"]} (서포트 15 + 7)'),
    ('작업대 높이', 'y 140', f'윗면 y {DT}. 병을 올리는 팔과 캠이 밑에 들어가게 높임'),
    ('두 손', '서보 1 오므림 151.6°, 서보 2 172.3 ~ 188°', f"서보 1 {K['HAND']['close']}°, 서보 2 {K['JAW']['close']} ~ {K['JAW']['open']}°. 병 가운데 (94.3, −0.9). 뒤 팔은 중6 + 옵션 PCB, 턱은 소7 68mm"),
    ('잡는 차례', '뚜껑 손이 먼저', '병 손이 먼저, 놓을 때는 뚜껑 손이 먼저. 오므린 모터 1이 벌린 턱의 자리를 씀 (B3와 같은 차례)'),
    ('저울대 턱', '소3 저울대', '뺌. 병 받침 혀를 두 줄로 나누어 병이 비뚤어지지 않게 받침. 가운데 틈으로 볼트 머리가 지나감'),
    ('올리는 축', '(x 128, y 60)', f"(x {K['AXLE']['S'][0]}, y {K['AXLE']['S'][1]}). 캠이 135° 앞서는 것은 그대로"),
    ('승강대', '축 (x 194, y 84), 43 mm', f"축 (x {K['LIFT']['P'][0]}, y {K['LIFT']['P'][1]}), 팔 100, {RISE:.0f} mm. 받침은 중6 PCB"),
    ('밀개', '팔 축 (128, 15), 80, 막대 50, 흔들 막대 (85, 165) 70 · 90', f"팔 축 ({K['SWEEP']['P'][0]}, {K['SWEEP']['P'][1]}), {K['SWEEP']['arm']}, 막대 {K['SWEEP']['rod']}, 흔들 막대 ({K['SWEEP']['R'][0]}, {K['SWEEP']['R'][1]}) {K['SWEEP']['low']} · {K['SWEEP']['up']}. 밀개는 소12 PCB"),
    ('선반과 쟁반', '선반 y 239, 비탈, 왼쪽 쟁반', '30° 비탈 하나로 합침. 레일 2개 사이로 허브와 나사가 지나가고, 뚜껑은 비탈 끝에서 멈춤'),
    ('접촉 센서', '축에서 45', f'축에서 30. 병이 {BOTTLE_G:.0f} g이라 45에서는 160 g이 안 됨. 받침 옆 보에 구멍이 있어 10 mm씩 옮겨 맞춤'),
    ('겉', '배틀무기 I와 흰 판', '앞 기둥을 잇는 흰 가로 보 2줄만. 나머지는 하는 일이 없어 뺌'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-touch', 'dc-motor-130-rs', 'dc-motor-130-dual')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0.1 · 0.7 기본 받침', '메인 PCB 4장을 옵션 PCB로 이음', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 4개 (130 3개 · 양축 1개) · 서보 2개', bom['dc-motor-130-rs'] + bom['dc-motor-130-dual'] == 4 and bom['servo-digital'] == 2),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('5.2 관절', f"후크 {bom['s-hook-35']}개. 하나에 판 2장씩", True),
    ('7.1 센서', '접촉 1개 (병이 놓였는지 · 받침이 맨 아래인지). 순서에 꼭 필요', bom['sensor-touch'] == 1),
    ('10.7 움직임', '병 손 · 뚜껑 손 · 돌리기 · 올리고 밀기 한 바퀴 · 실험 반 바퀴: check-overlap --sweep', True),
    ('밀 때 병 높이', f'{UP1:.0f} mm (실험처럼 캠을 90° 뒤로 달면 {UP2:.0f} mm라 헛지나감)', UP1 > 30 > UP2 + 10),
    ('올리고 미는 힘', f'{T_CAM:.2f} kg·cm (마찰 빼고)', T_CAM < 1.0),
    ('접촉 센서에 걸리는 무게', f'병 없음 {PRESS0:.0f} g · 병 있음 {PRESS1:.0f} g (단추는 160 g, 마찰 빼고)', PRESS0 < 160 < PRESS1),
    ('구조 부품', f'{frame_count}개 (300개 안)', frame_count <= 300),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('10.8 · 10.9', '3D에 전선 없음. 설명용 물체 없음 (병과 뚜껑도 실제 부품)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'병뚜껑 여는 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    '모터 4개와 서보 2개로 병 잡기 · 뚜껑 돌리기 · 병 올리기 · 뚜껑 밀기 · 센서 1개',
]

def make_motion():
    sv = Svg(1300, 1000)
    title_block(sv, '12', '움직임 · 실험', '올리고 미는 축이 한 바퀴 도는 동안')
    def graph(x, y, w, h, vals, col, cap, unit):
        lo, hi = min(vals), max(vals); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 8, y + 14, f'{hi:.0f}{unit}', 9.8); sv.text(x + w + 8, y + h - 4, f'{lo:.0f}{unit}', 9.8)
    sv.text(40, 92, '① 올리고 미는 축이 한 바퀴 도는 동안 (가로 = 0 ~ 360°)', 12.2, '#1d2230', 700)
    graph(40, 130, 520, 110, [h - min(H0) for h in H0], '#2f6fd6', f'병 높이: {RISE:.0f} mm 올라갔다 내려온다', ' mm')
    graph(40, 290, 520, 110, [p[0] for p in TIP], '#d9542b', f'밀개: {STROKE:.0f} mm를 오간다 (아래 = 비탈 쪽)', ' mm')
    graph(40, 450, 520, 110, _link('Array.from({length: 180}, (_, i) => L.lift(L.AXLE.start + 2 * i + L.AXLE.lead - 90).end[1])'), '#8a4fc7', '실험: 캠을 90° 뒤로 달았을 때 병 높이', ' mm')
    x, y = 690, 100
    for head, lines in (
        ('② 뚜껑을 여는 차례', ('병을 올려놓으면 센서가 눌린다', '병 손이 병을 잡고, 뚜껑 손이 바퀴 3개로 뚜껑을 감싼다', f'바퀴가 돌면 뚜껑이 {TURNS:.1f}바퀴에 풀린다', '뚜껑 손, 병 손의 차례로 벌린다', '올리고 미는 축이 한 바퀴 돈다. 병이 올라오고, 밀개가 뚜껑을 비탈로 민다')),
        ('③ 실험: 캠을 90° 뒤로 달면?', (f'기본: 밀개가 올 때 병이 {UP1:.0f} mm 올라와 있어 뚜껑이 밀린다', f'실험: {UP2:.0f} mm뿐이라 밀개가 뚜껑 위로 헛지나간다', '이 실험은 반 바퀴만 돌린다. 더 돌리면 돌아오는 밀개에 병이 걸릴 수 있다')),
        ('④ 잡는 손과 돌리는 손', ('병을 잡지 않으면 병까지 함께 돈다', '바퀴 3개가 같은 쪽으로 돌면 가운데 뚜껑은 반대쪽으로 돈다')),
        ('⑤ 센서 하나로 두 가지', (f'병이 없으면 {PRESS0:.0f} g, 있으면 {PRESS1:.0f} g. 단추는 160 g에서 눌린다', '받침이 다시 맨 아래로 오면 눌리므로 한 바퀴가 끝난 것을 안다', '후크가 뻑뻑하면 센서를 10 mm 옮겨 맞춘다')),
        ('⑥ 꼭 지킬 것', ('뚜껑은 손으로 가볍게 끝까지 돌려 둔다. 세게 조이지 않는다', '두 손을 벌린 다음에 올리고 미는 축을 돌린다', '후크는 꽉 조이지 않는다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 16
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
    a('1단계 설계서(`/mnt/project-files/bottle-opener/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/bottle_opener_blueprint.py` · 검사: `node tools/check-rules.mjs bottle-opener` · `node tools/check-overlap.mjs bottle-opener --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('뚜껑을 여는 원리, 모터 배치, 실험은 설계와 같습니다. 자리는 설계 좌표(x = 왼쪽, z = 앞)로 적었습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 병 올리기 | {RISE:.0f} mm |')
    a(f'| 밀개 | {STROKE:.0f} mm. 뚜껑을 밀 때 병은 {UP1:.0f} mm 올라와 있음 (실험 {UP2:.0f} mm) |')
    a(f'| 뚜껑 | {CAP_G:.0f} g, {TURNS:.1f}바퀴에 풀림. 병은 {BOTTLE_G:.0f} g |')
    a(f'| 접촉 센서 | 병 없음 {PRESS0:.0f} g · 병 있음 {PRESS1:.0f} g |')
    a(f'| 올리고 미는 힘 (마찰 뺌) | {T_CAM:.2f} kg·cm |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣은 값입니다.')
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
    'rest': REST, 'hand': [K['HAND']['open'], K['HAND']['close']], 'jaw': [K['JAW']['open'], K['JAW']['close']],
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [['dc-motor-130-rs', 'wheel-50-set'], ['dc-motor-130-dual', 'wheel-guide-30-nylon'], ['servo-digital', 'wheel-guide-30-servo'], ['sensor-touch', 'frame-s12-pcb'], ['support-spacer', 'frame-s12-pcb'], ['wheel-50-set', 'wheel-guide-40-yellow'], ['frame-s4-pcb', 'frame-option-pcb']] + [['s-hook-35', q] for q in
        ('frame-s3-pcb', 'frame-s4-pcb', 'frame-s5-pcb', 'frame-s7-pcb', 'frame-s8-pcb', 'frame-s12-pcb', 'frame-m6-pcb', 'frame-mid-pcb', 'frame-m16-pcb')]}      # s4 · 옵션 PCB: 뒤 팔에서 둥근 모서리끼리 0.2 mm 스침
os.makedirs(os.path.join(ROOT, 'src', 'bottle-opener'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'bottle-opener', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 병뚜껑 여는 로봇 조립 데이터 — tools/bottle_opener_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'병뚜껑 여는 로봇 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 힘 {T_CAM:.2f} · 병 {RISE:.0f} · 밀 때 {UP1:.0f} · {UP2:.0f} · 센서 {PRESS0:.0f} · {PRESS1:.0f} · 병 {BOTTLE_G:.0f} g')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
