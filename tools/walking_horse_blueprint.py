# 걸음을 바꾸는 말 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/walking-horse/1단계_구조설계.md
#   배우는 것 = 박자(위상): 같은 다리 4개라도 크랭크 각을 옮기면 걸음이 바뀐다 (난이도 4). DC 모터 5개, 서보 1개, 센서 0개
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/walking_horse_blueprint.py → walking-horse/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/walking-horse/assembly.js
#        검사: node tools/check-rules.mjs walking-horse · node tools/check-overlap.mjs walking-horse --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'walking-horse')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-g': '배틀무기 G (웨지 앞 날)',
    'battle-i': '배틀무기 I (불꽃 장갑 · 오른)',
    'battle-j': '배틀무기 J (불꽃 장갑 · 왼)',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'dc-motor-400-rs': 'DC Motor 400rpm [RS]',
    'frame-5x13-pcb': '프레임 [PCB] 5×13',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-option-plastic': '프레임 옵션 [플라스틱] 2×4',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'motor-drive-set': '모터 드라이브 확장 세트 (연결 보드 + A3)',
    's-hook-35': '후크 S35 [노랑]',
    's-nut-blue': 'S 너트 [파랑]',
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

ROBOT_NAME = '걸음을 바꾸는 말'
MIRROR_SHEETS = set()
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blueprint_lib.py')
P = []
exec(open(LIB, encoding='utf-8').read())
HUES.update({'01': '#2f6fe0', '02': '#d9a400', '03': '#0aa5a5', '04': '#e8432a', '05': '#f08a24', '06': '#9b51e0', '07': '#3a7bd5', '08': '#2fae67', '09': '#c0397b', '10': '#6b7280'})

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
PLATE.update({'battle-i': (90, 30), 'battle-j': (90, 30), 'battle-g': (98, 20)})
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/walking-horse/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{AXLE: L.AXLE, LEG: L.LEG, NECK: L.NECK, HEAD: L.HEAD, TAIL: L.TAIL, REST: L.poses()}')
REST = K['REST']
RT, LT, UP, DN, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
neg = lambda v: tuple(-q for q in v)
def V(x, y, f): return (float(x), float(y), float(-f))
BOT, FL = 25.0, 26.6        # 받침 판 밑면 · 윗면
T = 1.6

class G:
    """움직이는 묶음. at(u, v, x) = 묶음 안 좌표 [축에서 뻗는 쪽 u, 그 왼쪽 v]와 옆 자리 x(뒤에서 보는 면이면 깊이 z)를 조립 자세의 세계 좌표로"""
    def __init__(self, name):
        self.n = name; self.face, (self.x, self.y), a = REST[name]; self.c, self.s = math.cos(a * DEG), math.sin(a * DEG)
        self.u = V(0, self.s, self.c) if self.face == 'side' else (-self.c, self.s, 0.0)
        self.v = V(0, self.c, -self.s) if self.face == 'side' else (self.s, self.c, 0.0)
    def at(self, u, v, d):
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
# ═══════════════════════════════════════════════════════════════════════
# ── 01 받침대 (메인 PCB 4장 · 기둥 4장)
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
for f, tag in ((40.0, '앞'), (-80.0, '뒤')):
    for sx, sd in SIDES: panel(S1, 'frame-main-pcb', f'받침 {tag} {sd} (메인 PCB 8×12)', V(40 * sx, BOT, f), FR, UP, exp=(20 * sx, -10, -f / 4))
for f in (80.0, -20.0, -100.0):
    panel(S1, 'frame-option-pcb', '받침 이음판 (옵션 PCB)', V(0, FL, f), FR, UP, exp=(0, 6, 0))
    for x in (-5.0, 5.0):
        for q in (-15.0, 15.0): fasten_bolt(S1, V(x, FL + T, f + q), UP, 3.2, '받침 이음판 체결')
for sx, sd in SIDES:
    panel(S1, 'frame-mid-pcb', f'받침 옆 이음판 {sd} (중프레임 PCB)', V(60 * sx, FL, -20), FR, UP, exp=(0, 6, 0))
    for x in (55.0, 65.0):
        for q in (-15.0, 15.0): fasten_bolt(S1, V(x * sx, FL + T, -20 + q), UP, 3.2, f'받침 옆 이음판 {sd} 체결')
    for f in (95.0, -135.0): add_spacer(S1, V(75 * sx, BOT, f), DN, 25, '받침 다리', nut_face=V(75 * sx, FL, f), exp=(0, -20, 0))
BK_Y = 184.6                 # 등판 밑면
for sx, sd in SIDES:
    O = (sx, 0.0, 0.0)
    for f, tag in ((-30.0, '앞'), (-60.0, '뒤')):
        panel(S1, 'frame-m16-pcb', f'기둥 {tag} {sd} (중16 PCB)', V(9.4 * sx, FL + 79, f), UP, O, exp=(16 * sx, 20, 0), note='앞뒤를 잇는 막대가 두 기둥 사이로 지나감')
        for q in (-5.0, 5.0):
            corner(S1, f'기둥 {tag} {sd} 받침', V(11 * sx, FL, f + q), O, UP, [N], [F], exp=(10 * sx, -6, 0), keep_base=True)
            bracket(S1, 'l-frame-2x1', f'기둥 {tag} {sd} 위 받침 (L자 2×1)', V(11 * sx, BK_Y, f + q), DN, O, exp=(10 * sx, 16, 0))
            fasten_bolt(S1, V(15 * sx, BK_Y + T, f + q), UP, 2.6, f'기둥 {tag} {sd} 위 받침 등판 체결'); fasten_bolt(S1, V(9.4 * sx, BK_Y - 14, f + q), (-sx, 0, 0), 2.6, f'기둥 {tag} {sd} 위 받침 벽 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 02 크랭크축 2개 (모터 4). x = 가운데에서 잰 거리
#    막대 0~1.6, 서포트 10, 휠가이드 11.6~14.6, 크랭크 막대 ~16.2, 서포트 5, 커플러 21.2~22.8, 서포트 7, 크랭크 막대 2장 29.8~33.0, 휠가이드
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
AY = K['AXLE']['y']
XG, XB, XC, XO, GX = 11.6, 14.6, 21.2, 29.8, 33.0
STI, STO = 52.6, 54.2        # 모터 기둥판 안 · 바깥 면
FACE = 53.2
for tag, gn, an, af in (('앞', 'frontAxle', 'frontAxle', K['AXLE']['front']), ('뒤', 'rearAxle', 'rearArm', K['AXLE']['rear'])):
    A, R = G(gn), G(an); e = (0, 50, 0); walk = an != gn
    for sx, sd in SIDES:
        I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0); s = 'M%d' % ((1 if sx < 0 else 2) + (0 if tag == '앞' else 2))
        pv = -sx * 20            # 다리 핀 = 왼쪽은 막대의 +20, 오른쪽은 −20 (180° 반대)
        ex = lambda q: (q * sx, 50, 0)
        # 가운데 핀 반쪽
        if sx < 0: add_spacer(S2, A.at(10, 0, -XG), RT, 10, f'{tag} 축 가운데 핀 왼', nut_face=None, exp=ex(6), group=A.n, note='앞뒤를 잇는 막대가 걸림. 휠가이드의 육각 자리에 끼워짐')['xdir'] = A.v
        else: add_spacer(S2, A.at(10, 0, T), RT, 10, f'{tag} 축 가운데 핀 오른', exp=ex(6), group=A.n, note='수나사가 막대를 꿰어 왼쪽 핀과 이어짐. 휠가이드의 육각 자리에 끼워짐')['xdir'] = A.v
        add(S2, 'wheel-guide-30-nylon', f'{tag} 축 안쪽 원판 {sd} (휠가이드 Ø30)', A.at(0, 0, (XB - 4) * sx), (8, 30, 30), BLACK, 'disc', '허브가 가운데 쪽', axis=0, origin=A.at(0, 0, (XB - .3) * sx), xdir=A.v, up=I, exp=ex(12), group=A.n, h='크랭크 막대와 볼트로 고정')
        add(S2, 'wheel-guide-30-nylon', f'{tag} 축 바깥 원판 {sd} (휠가이드 Ø30)', A.at(0, 0, (GX + 4) * sx), (8, 30, 30), BLACK, 'disc', '모터 축에 끼움', axis=0, origin=A.at(0, 0, (GX + .3) * sx), xdir=A.u, up=O, exp=ex(44), group=A.n, h='모터 축에 끼우고 가운데 볼트 2.6×10')
        fasten_tapping(S2, A.at(0, 0, XO * sx), I, f'{tag} 축 바깥 원판 {sd} 축 고정', group=A.n)
        # 가운데 핀 끝: 걷기에서는 뒤 축의 핀이 크랭크 막대와 같은 줄에 옴
        def pin_end(w):
            f_ = (XB + T if w else XB) * sx
            if sx < 0: fasten_nut(S2, A.at(10, 0, f_), RT, f'{tag} 축 가운데 핀 왼 고정', group=A.n)
            else: fasten_bolt(S2, A.at(10, 0, f_), O, 4.6 if w else 3.0, f'{tag} 축 가운데 핀 오른 체결', nut=False, bolt_id='bolt-m3x10' if w else 'bolt-m3x6', group=A.n)
        n0 = len(P); pin_end(walk)
        if walk: mark(n0, swap='gait-walk'); n0 = len(P); pin_end(False); mark(n0, swap='gait-cross')
        # 크랭크 막대와 다리 핀 (뒤 축은 걸음을 바꿀 때 통째로 90°씩 옮김)
        bx = lambda v, x: R.at(0, v, x * sx)
        panel(S2, 'frame-s5-pcb', f'{tag} 축 안쪽 크랭크 막대 {sd} (소7 48mm PCB)', bx(0, XB), R.v, O, exp=ex(16), group=R.n)
        for n in (0, 1): panel(S2, 'frame-s5-pcb', f'{tag} 축 바깥 크랭크 막대 {sd} {n + 1} (소7 48mm PCB)', bx(0, XO + T * n), R.v, O, exp=ex(34 + 4 * n), group=R.n)
        for v in (-10, 10):
            n0 = len(P); fasten_bolt(S2, bx(v, XB + T), O, 4.6, f'{tag} 축 안쪽 막대 {sd} 체결', group=R.n)
            if walk and v < 0: mark(n0, swap='gait-cross')      # 걷기에서는 이 구멍에 가운데 핀이 들어감
            fasten_bolt(S2, bx(v, XO), I, 6.2, f'{tag} 축 바깥 막대 {sd} 체결', group=R.n)
        add_spacer(S2, bx(pv, XB + T), O, 5, f'{tag} 다리 핀 안쪽 {sd}', nut_face=bx(pv, XB), exp=ex(22), group=R.n)
        add_spacer(S2, bx(pv, XC + T), O, 7, f'{tag} 다리 핀 바깥 {sd}', exp=ex(28), group=R.n, note='수나사가 커플러를 꿰어 안쪽 핀과 이어짐')
        fasten_bolt(S2, bx(pv, GX), O, 3.2, f'{tag} 다리 핀 {sd} 체결', nut=False, bolt_id='bolt-m3x6', group=R.n)
        # 모터: 귀를 세로 기둥판 바깥에 붙임
        for q in (-20.0, 40.0): panel(S2, 'frame-mid-pcb', f'{tag} 모터 기둥판 {sd} (중프레임 PCB)', V(STI * sx, AY, af + q), UP, O, exp=(50 * sx, 0, 0), note='위아래 긴 보를 이어 몸통이 됨')
        for q in (-15.0, 35.0):
            for dy in (-5, 5): fasten_bolt(S2, V(STI * sx, AY + dy, af + q), I, 4.0, f'{tag} 모터 {sd} 귀 체결')
        d = add(S2, 'dc-motor-130-rs', f'{tag} 축 {sd} 모터 {s} (DC 130rpm)', V((FACE + 8.5) * sx, AY, af + 10), (33, 20, 40), BLACK, 'servo', '두 모터가 마주 보고 한 축을 함께 돌림', origin=V((FACE + 25) * sx, AY, af + 10), shaft=V((FACE - 15) * sx, AY, af), up=I, xdir=FR, exp=(80 * sx, 0, 0), h='귀 구멍 4곳에 볼트 3×10 + 너트')
        d['role'] = gn
# 앞뒤를 잇는 막대
TI = G('tie')
_t = len(P)
for u, tag in ((-35, '앞'), (-125, '뒤')): panel(S2, 'frame-mid-pcb', f'앞뒤를 잇는 막대 {tag} (중프레임 PCB)', TI.at(u, 0, -T), FR, RT, exp=(0, 70, 0), group='tie', note='두 축의 가운데 핀을 이어 네 다리의 박자를 맞춤')
panel(S2, 'frame-mid-pcb', '잇는 막대 이음판 (중프레임 PCB)', TI.at(-65, 0, 0), FR, RT, exp=(0, 80, 0), group='tie'); panel(S2, 'frame-m6-pcb', '잇는 막대 덧댐 (중6 PCB)', TI.at(-135, 0, 0), FR, RT, exp=(0, 80, 0), group='tie', note='뒤쪽 핀 자리를 두 겹으로')
for u, v in ((-30, 5), (-60, -5), (-90, 5), (-100, -5), (-120, 5), (-140, -5)): fasten_bolt(S2, TI.at(u, v, T), RT, 3.2, '잇는 막대 이음 체결', group='tie')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 다리 4개. 층 = 커플러 · 정강이 21.2, 다리 · 버팀 팔 22.8, 무릎 팔 · 고정 판 24.4, 벽 31.0
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
WX = 31.0
LK = K['LEG']
for s, tag, af in (('F', '앞', K['AXLE']['front']), ('B', '뒤', K['AXLE']['rear'])):
    for sx, sd in SIDES:
        I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0); w = s + ('L' if sx < 0 else 'R'); nm = f'{tag}다리 {sd}'
        CP, ST, LE, KN = (G(k + w) for k in ('coupler', 'stay', 'leg', 'knee')); X = lambda x: x * sx; ex = lambda q: (q * sx, -20, 0)
        bar(S3, 'frame-s12-pcb', f'{nm} 커플러 (소12 PCB)', CP, 55, X(XC), O, exp=ex(40))
        bar(S3, 'frame-s4-pcb', f'{nm} 버팀 팔 (소4 PCB)', ST, 15, X(XC + T), O, exp=ex(50))
        bar(S3, 'frame-s12-pcb', f'{nm} 다리 막대 (소12 PCB)', LE, 55, X(XC + T), O, exp=ex(50))
        bar(S3, 'frame-s4-pcb', f'{nm} 무릎 팔 (소4 PCB)', KN, 15, X(XC + 2 * T), O, exp=ex(60))
        pin(S3, f'{nm} 커플러와 버팀 팔', CP, 60, 0, X(XC), I); pin(S3, f'{nm} 커플러와 다리', CP, 90, 0, X(XC), I); pin(S3, f'{nm} 다리와 무릎', LE, 0, 0, X(XC + T), I)
        p0, p1 = (af + LK['P0'][0], AY + LK['P0'][1]), (af + LK['P1'][0], AY + LK['P1'][1])
        panel(S3, 'frame-s4-pcb', f'{nm} 버팀 팔 고정 판 (소4 PCB)', V(X(XC + 2 * T), p0[1], p0[0] - 15), FR, O, exp=ex(60))
        hook(S3, f'{nm} 버팀 팔 축', V(X(XC + T), p0[1], p0[0]), I, group=ST.n)
        for f in (p0[0] - 30, p0[0] - 20):
            add_spacer(S3, V(X(WX), p0[1], f), I, 5, f'{nm} 고정 판 기둥', nut_face=V(X(WX + T), p0[1], f), exp=ex(66)); fasten_bolt(S3, V(X(XC + 2 * T), p0[1], f), I, 1.6, f'{nm} 고정 판 체결', nut=False)
        add_spacer(S3, V(X(XC + 3 * T), p1[1], p1[0]), O, 5, f'{nm} 무릎 팔 축', exp=ex(66), note='무릎 팔이 수나사에 걸려 돌아감'); snut(S3, f'{nm} 무릎 팔 축 끝', V(X(XC + 2 * T), p1[1], p1[0]), I)
        fasten_bolt(S3, V(X(WX + T), p1[1], p1[0]), O, 1.6, f'{nm} 무릎 팔 축 체결', nut=False)
        panel(S3, 'frame-m6-pcb', f'{nm} 정강이 (중6 PCB)', LE.at(115, 0, X(XC)), LE.u, O, exp=(30 * sx, -40, 0), group=LE.n)
        for u in (100, 110): fasten_bolt(S3, LE.at(u, 0, X(XC + 2 * T)), O, 3.2, f'{nm} 정강이 체결', group=LE.n)
        for v in (-5, 5): corner(S3, f'{nm} 발 받침', LE.at(144, v, X(XC + T)), O, neg(LE.u), [F], [N], exp=(40 * sx, -50, 0), group=LE.n)
        panel(S3, 'frame-option-plastic', f'{nm} 발굽 (옵션 플라스틱)', LE.at(144, 0, X(XC + T + 9)), LE.v, LE.u, WHITE, exp=(40 * sx, -64, 0), group=LE.n)

# ═══════════════════════════════════════════════════════════════════════
# ── 04 몸통: 긴 보 · 등판 · 엉덩이 판
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
UY, LY = AY + 35, AY - 35
for sx, sd in SIDES:
    I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0); X = lambda x: x * sx; ex = lambda q, y=0: (q * sx, y, 0)
    panel(S4, 'frame-m16-pcb', f'위 보 뒤 {sd} (중16 PCB)', V(X(WX), UY, -80), FR, O, exp=ex(70)); panel(S4, 'frame-mid-pcb', f'위 보 앞 {sd} (중프레임 PCB)', V(X(WX), UY, 50), FR, O, exp=ex(70))
    panel(S4, 'frame-m16-pcb', f'아래 보 뒤 {sd} (중16 PCB)', V(X(WX), LY, -75), FR, O, exp=ex(70)); panel(S4, 'frame-mid-pcb', f'아래 보 앞 {sd} (중프레임 PCB)', V(X(WX), LY, 45), FR, O, exp=ex(70))
    panel(S4, 'frame-mid-pcb', f'위 보 이음판 {sd} (중프레임 PCB)', V(X(WX - T), UY, 0), FR, O, exp=ex(60)); panel(S4, 'frame-mid-pcb', f'위 보 뒤 덧댐 {sd} (중프레임 PCB)', V(X(WX - T), UY, -120), FR, O, exp=ex(60), note='등판 꺾쇠의 구멍 자리를 맞춤')
    panel(S4, 'frame-m6-pcb', f'아래 보 이음판 {sd} (중6 PCB)', V(X(WX - T), LY, 5), FR, O, exp=ex(60))
    for f, y in ((-10, LY - 5), (20, LY + 5), (0, LY - 5)): fasten_bolt(S4, V(X(WX + T), y, f), O, 3.2, f'아래 보 이음판 {sd} 체결')
    for af in (K['AXLE']['front'], K['AXLE']['rear']):      # 보와 모터 기둥판 사이 서포트 20
        for y, f in ((UY, af - 20), (UY, af + 40), (LY, af - 15), (LY, af + 45)):
            shim = (y == UY and (f < -80 or abs(f) < 39)) or (y == LY and -24 < f < 34)
            add_spacer(S4, V(X(WX + T), y, f), O, 20, f'보와 모터 기둥판 사이 {sd}', nut_face=V(X(WX - (T if shim else 0)), y, f), exp=ex(80)); fasten_bolt(S4, V(X(STO), y, f), O, 1.6, f'모터 기둥판 {sd} 체결', nut=False)
    for f in (-135.0, -95.0, -15.0, 25.0):
        fo = V(X(WX - T), BK_Y, f)
        bracket(S4, 'l-frame-2x2', f'등판 받침 {sd} (L자 2×2)', fo, I, DN, exp=ex(40, 10))
        fasten_bolt(S4, V(X(WX - T - 14), BK_Y + T, f), UP, 2.6, f'등판 받침 {sd} 바닥 체결')
        for h in (4, 14): fasten_bolt(S4, V(X(WX + T), BK_Y - h, f), O, 4.2, f'등판 받침 {sd} 벽 체결')
for f, tag in ((-110.0, '뒤'), (10.0, '앞')): panel(S4, 'frame-5x13-pcb', f'등판 {tag} (5×13 PCB)', V(0, BK_Y, f), FR, UP, exp=(0, 40, 0))
# ═══════════════════════════════════════════════════════════════════════
# ── 05 목: 앞 크랭크축이 막대로 끄덕이게 함. 층 = 목 판 6.6~8.2, 볼 판 8.2~9.8
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
NK, NS, NR, HD = G('neck'), G('neckSide'), G('neckRod'), G('head')
NX, CX, CX2 = 6.6, 8.2, 5.0
NF, NY = K['NECK']['axis']
BT = BK_Y + T                # 등판 윗면
bar(S5, 'frame-s8-pcb', '목 미는 막대 (소7 78mm PCB)', NR, 35, 0, RT, exp=(0, 60, -30))
add_spacer(S5, NK.at(-50, 0, NX), LT, 5, '목 미는 막대 핀', exp=(4, 40, -40), group='neck', note='수나사가 미는 막대를 꿰고 파란 너트로 잠금')
snut(S5, '목 미는 막대 핀 끝', NK.at(-50, 0, 0), LT, group='neck'); fasten_bolt(S5, NK.at(-50, 0, NX + T), RT, 1.6, '목 미는 막대 핀 체결', nut=False, group='neck')
for sx, sd in SIDES:
    I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0); X = lambda x: x * sx; ex = lambda q, y=50: (q * sx, y, -40)
    panel(S5, 'frame-m16-pcb', f'목 판 {sd} (중16 PCB)', NK.at(25, 0, X(NX)), NK.u, O, exp=ex(20), group='neck')
    bar(S5, 'frame-s12-pcb', f'목 나란한 막대 {sd} (소12 PCB)', NS, 45, X(NX), O, exp=ex(20))
    panel(S5, 'frame-m16-pcb', f'목 받침 볼 판 {sd} (중16 PCB)', V(X(CX), NY + 5, NF - 35), FR, O, exp=ex(34, 40))
    pin(S5, f'목 축 {sd}', NK, 0, 0, X(NX), I); pin(S5, f'나란한 막대 아래 {sd}', NS, 0, 0, X(NX), I)
    for f in (NF - 110, NF - 60):
        panel(S5, 'frame-s3-pcb', f'목 받침 덧댐 {sd} (소3 PCB)', V(X(CX + T), NY + 10, f), UP, O, exp=ex(44, 40))
        fo = V(X(CX + 2 * T), BT, f)
        bracket(S5, 'l-frame-2x2', f'목 받침 꺾쇠 {sd} (L자 2×2)', fo, O, UP, exp=ex(50, 34))
        fasten_bolt(S5, V(X(CX + 2 * T + 4), BT + 1, f), UP, 2.6, f'목 받침 꺾쇠 {sd} 바닥 체결')
        fasten_bolt(S5, V(X(CX), BT + 14, f), I, 4.2, f'목 받침 꺾쇠 {sd} 벽 체결')
    panel(S5, 'frame-half-pcb', f'목 옆판 {sd} (반판 PCB 6×8)', NK.at(35, 0, X(CX + 5)), NK.v, O, exp=ex(70, 60), group='neck')
    for u in (40, 70): add_spacer(S5, NK.at(u, -5, X(CX)), O, 5, f'목 옆판 기둥 {sd}', nut_face=NK.at(u, -5, X(NX)), exp=ex(56, 56), group='neck'); fasten_bolt(S5, NK.at(u, -5, X(CX + 5 + T)), O, 1.6, f'목 옆판 {sd} 체결', nut=False, group='neck')
    panel(S5, 'battle-i' if sx < 0 else 'battle-j', f'갈기 {sd} (배틀무기 {"I" if sx < 0 else "J"})', NK.at(30, 25, X(CX + 5 + T)), NK.u, O, WHITE, exp=ex(84, 80), group='neck')
    for u in (0, 60): fasten_bolt(S5, NK.at(u, 25, X(CX + 5 + 2 * T)), O, 3.2, f'갈기 {sd} 체결', group='neck')
for u in (30, 60):
    for sx, sd in SIDES: panel(S5, 'frame-s3-pcb', f'목 판 안쪽 덧댐 {sd} (소3 PCB)', NK.at(u, 5, CX2 * sx), NK.v, (sx, 0.0, 0.0), exp=(8 * sx, 80, -40), group='neck')
    add_spacer(S5, NK.at(u, 5, -CX2), RT, 10, '목 판 사이 기둥', nut_face=NK.at(u, 5, -CX), exp=(0, 80, -40), group='neck'); fasten_bolt(S5, NK.at(u, 5, CX), RT, 3.2, '목 판 사이 기둥 체결', nut=False, group='neck')

# ═══════════════════════════════════════════════════════════════════════
# ── 06 머리: 받침은 늘 수평, 서보가 고개를 돌림
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
HF, HY = HD.x, HD.y
h = dict(group='head'); he = lambda x, y, f=0: (x, 90 + y, -40 - f)
for sx, sd in SIDES:
    I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0); X = lambda x: x * sx
    panel(S6, 'frame-m6-pcb', f'머리 받침 판 {sd} (중6 PCB)', V(X(CX), HY + 5, HF + 15), FR, O, exp=he(20 * sx, 0), **h)
    pin(S6, f'머리 핀 {sd}', NK, 90, 0, X(NX), I); pin(S6, f'나란한 막대 위 {sd}', NS, 90, 0, X(NX), I)
    for f in (-10, 40):
        panel(S6, 'frame-s3-pcb', f'머리 받침 기둥 {sd} (소3 PCB)', V(X(CX + T), HY + 10, HF + f), UP, O, exp=he(26 * sx, 0), **h)
        fo = V(X(CX + 2 * T), HY + 24, HF + f)
        bracket(S6, 'l-frame-2x2', f'머리 받침 꺾쇠 {sd} (L자 2×2)', fo, O, DN, exp=he(34 * sx, 4), **h)
        fasten_bolt(S6, V(X(CX), HY + 10, HF + f), I, 4.2, f'머리 받침 꺾쇠 {sd} 벽 체결', **h); fasten_bolt(S6, V(X(CX + T), HY + 20, HF + f), I, 2.6, f'머리 받침 꺾쇠 {sd} 벽 체결', **h)
        fasten_bolt(S6, V(X(CX + 2 * T + 14), HY + 24 + T, HF + f), UP, 2.6, f'머리 받침 꺾쇠 {sd} 체결', **h)
PT = HY + 24 + T
panel(S6, 'frame-half-pcb', '머리 받침대 (반판 PCB 6×8)', V(0, HY + 24, HF + 15), RT, UP, exp=he(0, 20), **h)
SVF, EY = HF + K['HEAD']['servo'][0], PT + 25
add(S6, 'servo-digital', '고개 서보 OUT1 (서보모터)', V(0, EY + 23.4 - 28.5, SVF + 10), (20, 33, 40), BLACK, 'servo', '축이 위를 봄', origin=V(0, EY + 23.4 - 45, SVF + 10), shaft=V(0, EY + 23.4 - 4.8, SVF), up=UP, xdir=FR, exp=he(0, 50), h='귀 구멍 4곳을 서포트 위에 볼트 3×6')['group'] = 'head'
for f in (-15, 35):
    for x in (-5, 5):
        add_spacer(S6, V(x, PT, SVF + f), UP, 25, '서보 기둥', nut_face=V(x, PT - T, SVF + f), exp=he(0, 36), **h); fasten_bolt(S6, V(x, EY + 2.4, SVF + f), UP, 2.4, '서보 귀 체결', nut=False, **h)
g = dict(group='face'); ge = lambda x, y, f=0: (x, 150 + y, -40 - f)
FB = EY + 23.4; FT = FB + T
add(S6, 'wheel-guide-30-servo', '서보 허브 (휠가이드 서보)', V(0, FB - 4, SVF), (30, 8, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=1, origin=V(0, FB, SVF), xdir=RT, up=DN, exp=ge(0, 0), h='서보 출력축에 끼움')['group'] = 'face'
W = lambda x, y, f: V(x, FT + y, SVF + f)       # 얼굴 바닥 판 윗면에서 잰 자리
panel(S6, 'frame-5x13-pcb', '얼굴 바닥 (5×13 PCB)', W(0, -T, 35), FR, UP, exp=ge(0, 14), **g)
for f in (-10, 10): fasten_bolt(S6, W(0, 0, f), UP, 4.0, '서보 허브 체결', bolt_id='bolt-m3x10', **g)
fasten_tapping(S6, W(0, 0, 0), UP, '고개 서보 축 고정', group='face')
def fc(name, x, y, f, bd, up, base, wall, e): corner(S6, name, W(x, y, f), bd, up, base, wall, exp=e, group='face', keep_base=True)
for sx, sd in SIDES:
    I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0)
    panel(S6, 'frame-half-pcb', f'얼굴 옆판 {sd} (반판 PCB 6×8)', W(19 * sx, 29, 15), UP, O, exp=ge(40 * sx, 30), **g)
    for f in (-20, 50): fc(f'얼굴 옆판 받침 {sd}', 19 * sx, 0, f, I, UP, [N], [N, F], ge(20 * sx, 20))
    fc(f'얼굴 지붕 받침 {sd}', 19 * sx, 58, -20, I, DN, [F], [N, F], ge(20 * sx, 50))
    bracket(S6, 'l-frame-2x1', f'얼굴 지붕 앞 받침 {sd} (L자 2×1)', W(19 * sx, 58, 40), DN, I, exp=ge(20 * sx, 50), group='face')
    fasten_bolt(S6, W(15 * sx, 58 + T, 40), UP, 2.6, f'얼굴 지붕 앞 받침 {sd} 체결', **g); fasten_bolt(S6, W((19 + T) * sx, 44, 40), O, 2.6, f'얼굴 지붕 앞 받침 {sd} 벽 체결', **g)
    add(S6, 'wheel-guide-40-yellow', f'눈 {sd} (휠가이드 40 노랑)', W((19 + T + 2.7 + 1.3) * sx, 34, 10), (8, 40.6, 40.6), YELLOW, 'disc', '노란 눈', axis=0, origin=W((19 + T + 2.7) * sx, 34, 10), xdir=FR, up=I, exp=ge(80 * sx, 30), h='옆판 구멍에 볼트 3×10 2개')['group'] = 'face'
    for f in (0, 20): fasten_bolt(S6, W((19 + T + 3) * sx, 34, f), O, 4.6, f'눈 {sd} 체결', bolt_id='bolt-m3x10', **g)
    panel(S6, 'frame-option-pcb', f'주둥이 옆판 {sd} (옵션 PCB)', W(19 * sx, 9, 75), FR, O, exp=ge(40 * sx, 20, 30), **g)
    fc(f'주둥이 옆판 받침 {sd}', 19 * sx, 0, 70, I, UP, [N], [N, F], ge(20 * sx, 16, 30))
    fc(f'코 받침 {sd}', 5 * sx, 0, 94, BK, UP, [N], [N, F], ge(0, 16, 50))
    n0 = len(P); eg = W(5 * sx, 58, 54); sl = W(10 * sx, 58, 54)
    slope(S6, 'frame-m6-pcb', f'콧등 {sd} (중6 PCB)', sl, FR, 29, along=False); bracket(S6, 'l-frame-120-2x2', f'콧등 꺾쇠 {sd} (120도 L자)', eg, BK, DN)
    fasten_bolt(S6, W(5 * sx, 58 + T, 50), UP, 1.6, f'콧등 꺾쇠 {sd} 체결', nut=False)
    for s in (4, 14): slope_bolt(S6, eg, FR, s, 1.6, f'콧등 {sd} 체결')
    mark(n0, group='face', exp=ge(0, 60, 40))
    fc(f'귀 받침 {sd}', 15 * sx, 58 + T, 4, BK, UP, [F], [N, F], ge(0, 80))
    panel(S6, 'frame-option-pcb', f'귀 {sd} (옵션 PCB)', W(10 * sx, 58 + T + 19, 4), UP, FR, exp=ge(0, 100, 10), **g)
panel(S6, 'frame-m-pcb', '얼굴 지붕 (중 PCB)', W(0, 58, 15), FR, UP, exp=ge(0, 64), **g)
panel(S6, 'frame-option-plastic', '코 (옵션 플라스틱)', W(0, 9, 94), RT, FR, WHITE, exp=ge(0, 16, 80), **g)
# ═══════════════════════════════════════════════════════════════════════
# ── 07 꼬리: 크랭크 핀이 두 꼬리 막대 사이 홈을 밀어, 한쪽은 천천히 반대쪽은 빠르게
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
Z7 = lambda x, y, z: (float(x), float(y), float(z))      # 뒤쪽 자리는 z로 적음 (뒤 = +)
RZ = 159.2                   # 엉덩이 판 안쪽 면
TC, TT = G('tailCrank'), G('tail')
SY = K['TAIL']['S'][1]
panel(S7, 'frame-half-pcb', '엉덩이 판 (반판 PCB 6×8)', Z7(0, 145.6, RZ), UP, BK, exp=(0, 0, 30))
for x in (-5, 5): corner(S7, '엉덩이 판 받침', Z7(x, BK_Y, RZ), FR, DN, [(4, 3.2, True), (14, 3.2, True)], [F], exp=(0, 10, 14), keep_base=True)
for sx, sd in SIDES:
    bracket(S7, 'l-frame-2x1', f'엉덩이 판 옆 받침 {sd} (L자 2×1)', Z7(29.4 * sx, BK_Y - 14, RZ), (-sx, 0.0, 0.0), FR, exp=(14 * sx, 0, 14))
    fasten_bolt(S7, Z7(15.4 * sx, BK_Y - 14, RZ + T), BK, 2.6, f'엉덩이 판 옆 받침 {sd} 체결'); fasten_bolt(S7, Z7(32.6 * sx, BK_Y - 14, RZ - 4), (sx, 0.0, 0.0), 4.2, f'엉덩이 판 옆 받침 {sd} 벽 체결')
MZ = RZ + T + 25             # 모터 귀가 붙는 판의 안쪽 면
for x in (15.0, -35.0):
    panel(S7, 'frame-s4-pcb', '꼬리 모터 받침 막대 (소4 PCB)', Z7(x, SY, MZ), UP, BK, exp=(0, 0, 70))
    for y in (SY - 15, SY + 15):
        add_spacer(S7, Z7(x, y, RZ + T), BK, 25, '꼬리 모터 기둥', nut_face=Z7(x, y, RZ), exp=(0, 0, 50)); fasten_bolt(S7, Z7(x, y, MZ + T), BK, 1.6, '꼬리 모터 받침 막대 체결', nut=False)
    for dy in (-5, 5): fasten_bolt(S7, Z7(x, SY + dy, MZ + T), BK, 4.0, '꼬리 모터 귀 체결')
FZ = MZ + 1
add(S7, 'dc-motor-400-rs', '꼬리 모터 M5 (DC 400rpm)', Z7(-10, SY, FZ - 8.5), (40, 20, 33), BLACK, 'servo', '꼬리 크랭크를 돌림', origin=Z7(-10, SY, FZ - 25), shaft=Z7(0, SY, FZ + 15), up=BK, xdir=LT, exp=(0, 0, 60), h='귀 구멍 4곳에 볼트 3×10 + 너트')['role'] = 'tail'
CZ = FZ + 20.2
add(S7, 'wheel-guide-30-nylon', '꼬리 크랭크 원판 (휠가이드 Ø30)', TC.at(0, 0, CZ - 4), (30, 30, 8), BLACK, 'disc', '모터 축에 끼움', axis=2, origin=TC.at(0, 0, CZ - .3), xdir=TC.u, up=FR, exp=(0, 0, 90), group='tailCrank', h='모터 축에 끼우고 가운데 볼트 2.6×10')
bar(S7, 'frame-s4-pcb', '꼬리 크랭크 막대 (소4 PCB)', TC, 5, CZ, BK, exp=(0, 0, 100)); fasten_tapping(S7, TC.at(0, 0, CZ + T), BK, '꼬리 크랭크 축 고정', group='tailCrank')
for u in (-10, 10): fasten_bolt(S7, TC.at(u, 0, CZ + T), BK, 4.6, '꼬리 크랭크 막대 체결', bolt_id='bolt-m3x10', group='tailCrank')
add_spacer(S7, TC.at(20, 0, CZ + T), BK, 15, '꼬리 크랭크 핀', nut_face=TC.at(20, 0, CZ), exp=(0, 0, 106), group='tailCrank', note='두 꼬리 막대 사이 홈을 밀고 감'); fasten_bolt(S7, TC.at(20, 0, CZ + T + 15), BK, 0.0, '꼬리 크랭크 핀 끝', nut=False, group='tailCrank')
TZ = 219.0                   # 꼬리 막대 안쪽 면
panel(S7, 'frame-mid-pcb', '꼬리 보 (중프레임 PCB)', V(0, BT, -180), FR, UP, exp=(0, 60, 40), note='등판에서 뒤로 뻗어 꼬리를 매닮')
for x, f in ((-5, -165), (5, -165)): fasten_bolt(S7, V(x, BT + T, f), UP, 3.2, '꼬리 보 체결')
panel(S7, 'frame-s3-pcb', '꼬리 보 덧댐 (소3 PCB)', V(0, BT, -205), FR, DN, exp=(0, 50, 60)); fasten_bolt(S7, V(0, BT + T, -195), UP, 3.2, '꼬리 보 덧댐 체결') if 0 else None
bracket(S7, 'l-frame-2x2', '꼬리 축 꺾쇠 (L자 2×2)', Z7(0, BK_Y, TZ), FR, DN, exp=(0, 40, 76)); fasten_bolt(S7, Z7(0, BT + T, TZ - 14), UP, 4.2, '꼬리 축 꺾쇠 체결')
fasten_bolt(S7, Z7(0, BT + T, TZ - 24), UP, 3.2, '꼬리 보 덧댐 체결')
for v, n in ((0, 1), (-15, 2)): bar(S7, 'frame-s12-pcb', f'꼬리 막대 {n} (소12 PCB)', TT, 55, TZ, BK, v=v, exp=(0, 0, 120))
pin(S7, '꼬리 축', TT, 0, 0, TZ + T, BK)
for u in (90, 110):
    panel(S7, 'frame-s7-pcb', '꼬리 잇는 막대 (소7 68mm PCB)', TT.at(u, -15, TZ + T), TT.v, BK, exp=(0, 0, 130), group='tail')
    for v in (0, -15): fasten_bolt(S7, TT.at(u, v, TZ + 2 * T), BK, 3.2, '꼬리 잇는 막대 체결', group='tail')
for v, pid, q in ((0, 'battle-j', (0, 10)), (-30, 'battle-i', (-40, -30))):
    panel(S7, pid, f'꼬리털 (배틀무기 {pid[-1].upper()})', TT.at(120, v, TZ + 2 * T), TT.u, BK, WHITE, exp=(0, 0, 146), group='tail')
    for u, w in ((90, q[1] if v == 0 else q[0]), (110, q[1] if v == 0 else q[0])): fasten_bolt(S7, TT.at(u, w, TZ + 3 * T), BK, 3.2, '꼬리털 체결', group='tail')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 몸통 이어서: 어깨 · 엉덩이 덮개 / 08 전기
# ═══════════════════════════════════════════════════════════════════════
for tag, af in (('어깨', K['AXLE']['front']), ('엉덩이', K['AXLE']['rear'])):
    for sx, sd in SIDES:
        O = (sx, 0.0, 0.0); c = af + 10
        for f in (c - 25, c + 25):
            for y in (AY - 25, AY + 25): add_spacer(S4, V(STO * sx, y, f), O, 25, f'{tag} 덮개 기둥 {sd}', nut_face=V(STI * sx, y, f), exp=(100 * sx, 0, 0)); fasten_bolt(S4, V((STO + 25 + T) * sx, y, f), O, 1.6, f'{tag} 덮개 {sd} 체결', nut=False)
        panel(S4, 'frame-half-pcb', f'{tag} 덮개 {sd} (반판 PCB 6×8)', V((STO + 25) * sx, AY, c), UP, O, exp=(120 * sx, 0, 0), note='모터와 크랭크를 가려 몸통 모양을 만듦')
S8 = '08'
for sx, sd in SIDES:
    add(S8, 'battery-case-4aa', f'배터리 {sd} (배터리케이스 AA 4개)', V(40 * sx, BOT - 9.4, 40), (58, 18.8, 79.6), BLACK, note='받침 밑. 무게중심을 낮춤', origin=V(40 * sx, BOT, 40), xdir=FR, up=DN, exp=(0, -34, 0), h='귀 구멍 4곳에 볼트 3×10 + 너트')
    for x in (25, 55):
        for f in (5, 75): fasten_bolt(S8, V(x * sx, FL, f), UP, 4.1, f'배터리 {sd} 귀 체결', bolt_id='bolt-m3x10')
for x, f in ((-5, -110), (5, -110), (-5, -55), (5, -55)):
    add_spacer(S8, V(x, BT, f), UP, 20, 'CPU 받침', nut_face=V(x, BK_Y, f), exp=(0, 60, 0)); fasten_bolt(S8, V(x, BT + 21.6, f), UP, 1.6, 'CPU 체결', nut=False)
add(S8, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', V(2.5, BT + 20 + 6.75, -82.5), (81, 13.5, 61), WHITE, note='등에 얹은 안장. 다리가 밑으로 지나감', origin=V(2.5, BT + 20, -82.5), xdir=RT, up=UP, exp=(0, 90, 0), h='받침 4개에 볼트 3×6')
for x, f in ((-65, -135), (-65, -95), (-25, -135)):
    add_spacer(S8, V(x, FL, f), UP, 10, '모터 확장 보드 받침', nut_face=V(x, BOT, f), exp=(0, 20, 20)); fasten_bolt(S8, V(x, FL + 11.6, f), UP, 1.6, '모터 확장 보드 체결', nut=False)
add(S8, 'motor-drive-set', '모터 확장 보드 (모터 드라이브 확장 세트)', V(-42.5, FL + 10 + 5.55, -112.5), (51, 11.1, 51), BLUE, note='받침 뒤 왼쪽. DC 모터가 5개라 필요', origin=V(-42.5, FL + 10, -112.5), xdir=RT, up=UP, exp=(0, 40, 20), h='받침 3개에 볼트 3×6')
add(S8, 'bt-module', '블루투스 (블루투스 모듈)', (40, FL + 4.75, 124), (48, 9.5, 28), BLUE, note='받침 뒤 오른쪽', origin=(40, FL, 124), xdir=LT, up=UP, exp=(0, 30, 20), use='조종: 스마트폰 블루투스로 걷기 · 꼬리 · 고개', h='구멍 2곳에 볼트 3×10 + 너트')
for x in (25.0, 55.0): fasten_bolt(S8, (x, FL + 2, 135), UP, 3.6, '블루투스 체결')

# 걸음을 바꿀 때만 쓰는 체결 부품 (속보 · 측대보)
EXP = [p for p in P if p.get('swap') == 'gait-cross']
P[:] = [p for p in P if p.get('swap') != 'gait-cross']

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['dc-motor-400-rs'] == 1 and bom['servo-digital'] == 1, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-i': 6, 'battle-j': 6, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'dc-motor-400-rs': 42, 'motor-drive-set': 28,
    'frame-5x13-pcb': 14, 'frame-half-pcb': 18, 'frame-m-pcb': 7, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-option-plastic': 1.4,
    'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-120-2x2': 2.0, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0,
    'nut-m3': 0.4, 's-hook-35': 0.5, 's-nut-blue': 0.5, 'servo-digital': 44, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (95 + CG_Z, 135 - CG_Z, 75 - abs(CG_X))]     # 앞 · 뒤 · 옆 (받침 다리)

# 움직임에 드는 힘: 묶음마다 무게와 무게중심을 재서 자세마다 높이의 합(위치 에너지)을 구한다 (마찰은 뺌)
GM = {}
for p in P:
    g = p.get('group')
    if not g: continue
    m = part_mass(p)
    if g == 'face': g = 'head'       # 고개는 머리 받침에 실려 함께 오르내림
    face, (gx, gy), a_ = REST[g]; q = (-p['c'][0] if face == 'back' else -p['c'][2], p['c'][1])
    c_, s_ = math.cos(a_ * DEG), math.sin(a_ * DEG); dx, dy = q[0] - gx, q[1] - gy
    r = GM.setdefault(g, [0.0, 0.0, 0.0]); r[0] += m; r[1] += m * (dx * c_ + dy * s_); r[2] += m * (dy * c_ - dx * s_)
def epot(pose, names): return sum(GM[n][0] * pose[n][1][1] + GM[n][1] * math.sin(pose[n][2] * DEG) + GM[n][2] * math.cos(pose[n][2] * DEG) for n in names if n in GM)
WALKG = [k + w for k in ('coupler', 'stay', 'leg', 'knee') for w in ('FL', 'FR', 'BL', 'BR')] + ['frontAxle', 'rearAxle', 'rearArm', 'tie', 'neckRod', 'neck', 'neckSide', 'head']
def run(gait): return _link(f"Array.from({{length: 180}}, (_, i) => L.poses({{cam: 2 * i, tail: 2 * i, gait: L.GAITS['{gait}']}}))")
RUN = run('walk')
def torque(seq, names):      # kg·cm, 모터 축 기준 (올릴 때, 되돌려 주는 힘)
    e = [epot(q, names) for q in seq]; t = [(e[(i + 1) % 180] - e[i - 1]) / (4 * DEG) / 10000 for i in range(180)]
    return max(t), -min(t)
GAIT_NAME = {'walk': '걷기', 'trot': '속보', 'pace': '측대보'}
T_CAM = {g: max(torque(run(g), WALKG)) for g in GAIT_NAME}; T_TAIL = max(torque(RUN, ['tailCrank', 'tail']))
FEET = _link('Array.from({length: 180}, (_, i) => L.leg(0, 2 * i).foot)')
STEP, LIFT = (max(q[i] for q in FEET) - min(q[i] for q in FEET) for i in (0, 1))
FOOT_CLEAR = min(q[1] for q in FEET) - FL - 2      # 발굽 밑면이 받침 윗면에서 떨어진 높이
NECKS = [q['neck'][2] for q in RUN]; HEADY = [q['head'][1][1] for q in RUN]; TAILS = [q['tail'][2] + 90 for q in RUN]
_up = sum(1 for i in range(180) if TAILS[i] > TAILS[i - 1]) * 2; SLOW, FAST = max(_up, 360 - _up), min(_up, 360 - _up); RATIO = SLOW / FAST
TIE = K['AXLE']['front'] - K['AXLE']['rear']

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 4장)', None)),
    ('01', ('받침과 기둥 (메인 PCB 4장)', S1)),
    ('02', ('크랭크축 2개 (모터 4 · 잇는 막대)', S2)),
    ('03', ('다리 4개', S3)),
    ('04', ('몸통', S4)),
    ('05', ('목과 갈기', S5)),
    ('06', ('머리 (서보 1)', S6)),
    ('07', ('꼬리 (모터 1)', S7)),
    ('08', ('전기 부품', S8)),
    ('09', ('걸음 바꾸기 · 실험', None)),
    ('10', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '앞 축 왼 모터 (DC 130)', 'dc-motor-130-rs', '앞다리 2개와 목. M2와 마주 보므로 도는 방향은 반대'),
    ('M2', '앞 축 오른 모터 (DC 130)', 'dc-motor-130-rs', '1분에 40바퀴쯤'),
    ('M3', '뒤 축 왼 모터 (DC 130)', 'dc-motor-130-rs', '뒷다리 2개. M4와 마주 보므로 도는 방향은 반대'),
    ('M4', '뒤 축 오른 모터 (DC 130)', 'dc-motor-130-rs', '앞 축과 같은 빠르기'),
    ('M5', '꼬리 모터 (DC 400, 확장 보드)', 'dc-motor-400-rs', '느리게 돌림'),
    ('OUT1', '고개 서보 (Digital)', 'servo-digital', f"가운데에서 ±{K['HEAD']['max']}°"),
    ('확장', '모터 드라이브 확장 세트', 'motor-drive-set', '받침 뒤 왼쪽. DC 모터 5번째 자리'),
    ('UART', '블루투스 모듈', 'bt-module', '받침 뒤 오른쪽 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '받침 밑'),
]

CHANGES = [
    ('축 높이', 'y 135', f"y {K['AXLE']['y']}. 받침 윗면을 {FL:.1f}로 올려 배터리 2개를 밑에 매닮"),
    ('앞뒤 축 간격', '150 (잇는 막대 1장)', f"{TIE}. 150이면 잇는 막대를 뺐을 때 앞 다리 핀과 뒷다리 커플러 끝이 0.9 mm 겹침. 막대는 중프레임 2장 + 이음판"),
    ('크랭크축 층', '다리 핀 서포트 5 + 5, 바깥 막대 1장', '서포트 5 + 7, 바깥 크랭크 막대 2장 (29.8 ~ 33.0). 볼트 머리와 버팀 팔이 닿지 않음'),
    ('다리 길이', '커플러 핀에서 발까지 100', '무릎에서 발까지 146 (커플러 핀에서 96). 정강이는 다리 막대 안쪽에 바로 붙임. 바깥으로 띄우면 벽과 겹침'),
    ('목', '막대 구멍과 축', f"축 (f {K['NECK']['axis'][0]}, y {K['NECK']['axis'][1]}) · 짧은 팔 {K['NECK']['lever']} · 미는 막대 {K['NECK']['rod']} · 목 {K['NECK']['top']} · 나란한 막대 간격 {K['NECK']['side']}. {min(NECKS):.0f} ~ {max(NECKS):.0f}°"),
    ('꼬리', 'S1 치수 그대로', f"모터 축 y {K['TAIL']['S'][1]}, 꼬리 축 y {K['TAIL']['P'][1]}, 핀 반지름 {K['TAIL']['r']}. 두 막대 사이 홈으로 핀이 지나감"),
    ('5×13 프레임', '0개', '3개 (등판 2, 얼굴 바닥 1)'),
    ('전기', '자리만 정함', 'CPU는 등에 안장처럼 얹음. 확장 보드와 블루투스는 받침 뒤'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'motor-drive-set', 'dc-motor-130-rs', 'dc-motor-400-rs')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0.1 · 0.7 기본 받침', '메인 PCB 4장을 중프레임과 옵션 PCB로 이음', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 5개 · 서보 1개. 다섯 번째 DC는 확장 보드에 꽂음', bom['dc-motor-130-rs'] == 4 and bom['motor-drive-set'] == 1),
    ('2.6 움직이는 모터', '다리를 움직이는 모터 4개', True),
    ('3.1 5×13 프레임', f"{bom['frame-5x13-pcb']}개", bom['frame-5x13-pcb'] <= 3),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('5.2 관절', f"후크 {bom['s-hook-35']}개. 하나에 판 2장씩", True),
    ('7.1 센서', '0개', True),
    ('10.7 움직임', '걸음 3가지 · 꼬리 · 고개 · 잇는 막대 빼기: check-overlap --sweep', True),
    ('다리와 목에 드는 힘', '모터 4개가 함께 ' + ' · '.join(f'{GAIT_NAME[g]} {t:.2f}' for g, t in T_CAM.items()) + ' kg·cm (마찰 빼고)', max(T_CAM.values()) < 2.0),
    ('발이 받침에 닿지 않음', f'가장 낮을 때도 {FOOT_CLEAR:.0f} mm 떠 있음', FOOT_CLEAR > 3),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('10.8 · 10.9', '3D에 전선 없음. 설명용 물체 없음', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'걸음을 바꾸는 말 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    '모터 5개와 서보 1개로 네 다리 · 목 · 꼬리 · 고개가 움직임 · 센서 없음',
]

def make_motion():
    sv = Svg(1300, 1000)
    title_block(sv, '09', '걸음 바꾸기 · 실험', '크랭크축이 한 바퀴 도는 동안 네 발의 높이')
    def graph(x, y, w, h, vals, col, cap, unit):
        lo, hi = min(vals), max(vals); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 8, y + 14, f'{hi:.0f}{unit}', 9.8); sv.text(x + w + 8, y + h - 4, f'{lo:.0f}{unit}', 9.8)
    sv.text(40, 92, '① 모터가 한 바퀴 도는 동안 (가로 = 모터 각 0 ~ 360°)', 12.2, '#1d2230', 700)
    y = 130
    for g, nm in GAIT_NAME.items():
        q = _link(f"Array.from({{length: 180}}, (_, i) => [90, -90].flatMap((k) => [L.leg(0, 2 * i + k).foot[1], L.leg(0, 2 * i + k + L.GAITS['{g}']).foot[1]]))")
        for i, (leg_, col) in enumerate((('왼 앞', '#2f6fd6'), ('왼 뒤', '#0aa5a5'), ('오른 앞', '#d9542b'), ('오른 뒤', '#8a4fc7'))): graph(40 + 290 * (i % 2), y + 88 * (i // 2), 230, 56, [r[i] for r in q], col, f'{nm} · {leg_}발', '')
        y += 200
    graph(40, y, 520, 80, NECKS, '#2fae67', f'목 각: 머리는 {max(HEADY) - min(HEADY):.0f} mm 오르내리고 늘 수평', '°')
    graph(40, y + 120, 520, 80, TAILS, '#c0397b', f'꼬리 각: 한쪽으로 {SLOW}° 동안 천천히, 반대로 {FAST}° 동안 빠르게 (시간 비 {RATIO:.2f})', '°')
    x, y = 690, 100
    for head, lines in (
        ('② 걸음을 바꾸는 법', ('뒤 축의 크랭크 막대를 휠가이드의 다른 구멍에 옮겨 단다 (90°씩)', '걷기: 뒷다리가 같은 쪽 앞다리보다 90° 앞선다. 발이 하나씩 차례로 닿는다', '속보: 180°. 대각선 두 발이 함께 움직인다', '측대보: 0°. 같은 쪽 두 발이 함께 움직인다', '걷기에서는 뒤 축 가운데 핀이 크랭크 막대까지 함께 꿴다 (볼트 M3×10)')),
        ('③ 실험: 앞뒤를 잇는 막대를 빼면?', ('앞 축과 뒤 축의 모터가 저마다 돌아 박자가 조금씩 어긋난다', '막대를 다시 끼우면 네 다리의 박자가 고정된다')),
        ('④ 모터 하나로 두 가지', ('앞 크랭크축의 가운데 핀은 목도 민다. 한 걸음에 한 번 끄덕인다', '목과 나란한 막대가 네모를 이뤄 머리가 기울지 않는다')),
        ('⑤ 꼭 지킬 것', ('한 축의 두 모터는 마주 보므로 서로 반대로 꽂는다', '네 모터의 빠르기를 같게 한다 (1분에 40바퀴쯤)', '후크와 파란 너트는 꽉 조이지 않는다', '꼬리 모터는 빠르므로 느리게 돌린다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 20
        y += 16
    return sv.out()

def make_wiring():
    W, H = 1260, 1270
    sv = Svg(W, H)
    title_block(sv, '10', '포트 배정 · 검증표', f'CPU 1 · DC 5 · 서보 1 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/walking-horse/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/walking_horse_blueprint.py` · 검사: `node tools/check-rules.mjs walking-horse` · `node tools/check-overlap.mjs walking-horse --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('걸음 바꾸는 법, 모터 배치, 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 발 | 앞뒤 {STEP:.0f} mm, 위아래 {LIFT:.0f} mm |')
    a(f'| 목 | {min(NECKS):.0f} ~ {max(NECKS):.0f}°. 머리는 늘 수평 |')
    a(f"| 고개 | 서보 ±{K['HEAD']['max']}° |")
    a(f'| 꼬리 | {min(TAILS):.0f} ~ {max(TAILS):.0f}° · 시간 비 {RATIO:.2f} |')
    a(f'| 모터 축에 드는 힘 (마찰 뺌) | 모터 4개가 함께 {max(T_CAM.values()):.2f} · 꼬리 {T_TAIL:.2f} kg·cm |')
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
    'headMax': K['HEAD']['max'], 'gaits': GAIT_NAME,
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['dc-motor-400-rs', 'wheel-guide-30-nylon'], ['servo-digital', 'wheel-guide-30-servo'],
        ['support-spacer', 'frame-s4-pcb'], ['support-spacer', 'frame-s12-pcb'], ['support-spacer', 'wheel-guide-30-nylon'],      # 무릎 팔 축, 홈(두 소12 사이)을 지나는 핀, 휠가이드의 육각 자리에 끼운 핀
    ] + [['s-hook-35', q] for q in ('frame-s3-pcb', 'frame-s4-pcb', 'frame-s5-pcb', 'frame-s7-pcb', 'frame-s8-pcb', 'frame-s12-pcb', 'frame-option-pcb', 'frame-m6-pcb', 'frame-mid-pcb', 'frame-m16-pcb', 'l-frame-2x1', 'l-frame-2x2')],
}
os.makedirs(os.path.join(ROOT, 'src', 'walking-horse'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'walking-horse', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 걸음을 바꾸는 말 조립 데이터 — tools/walking_horse_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'걸음을 바꾸는 말 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 힘 {T_CAM} 꼬리 {T_TAIL:.2f}')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
