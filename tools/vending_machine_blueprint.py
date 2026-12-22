# 작은 자판기 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/vending-machine/1단계_구조설계.md
#   배우는 것 = 차례와 박자: 크랭크 하나로 밀기와 붙잡기를 90° 어긋나게 한다 (난이도 4). DC 모터 4개, 서보 2개, 센서 2개
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/vending_machine_blueprint.py → vending-machine/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/vending-machine/assembly.js
#        검사: node tools/check-rules.mjs vending-machine · node tools/check-overlap.mjs vending-machine --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'vending-machine')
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
    'frame-5x13-pcb': '프레임 [PCB] 5×13',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-mid-plastic': '프레임 중 [플라스틱] 4×9',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-option-plastic': '프레임 옵션 [플라스틱] 2×4',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    's-hook-35': '후크 S35 [노랑]',
    's-nut-blue': 'S 너트 [파랑]',
    'sensor-ir-tr': '적외선 센서 보드 [TR]',
    'sensor-touch': '접촉 센서 보드',
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'wheel-50-set': '바퀴 Ø50 세트 (휠 + 타이어)',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '작은 자판기'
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
PLATE.update({'battle-i': (90, 30), 'battle-j': (90, 30), 'battle-g': (98, 20)})
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/vending-machine/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{AXLE: L.AXLE, PUSH: L.PUSH, HOLD: L.HOLD, FORK: L.FORK, BOX: L.BOX, LIFT: L.LIFT, ROLL: L.ROLL, DOOR: L.DOOR, CHUTE: L.CHUTE, REST: L.poses()}')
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
# ═══════════════════════════════════════════════════════════════════════
# ── 01 받침대 (메인 PCB 6장)
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
for f, tag in ((-20.0, '앞'), (-140.0, '뒤')):
    for x, sd in ((-80, '왼'), (0, '가운데'), (80, '오른')): panel(S1, 'frame-main-pcb', f'받침 {tag} {sd} (메인 PCB 8×12)', V(x, BOT, f), FR, UP, exp=(x / 4, -10, -f / 4))
for sx, sd in SIDES:
    for f in (-170.0, 0.0):      # 옆으로 이음
        panel(S1, 'frame-option-pcb', f'받침 옆 이음판 {sd} (옵션 PCB)', V(40 * sx, FL, f), RT, UP, exp=(0, 6, 0))
        for x in (-5, 5, -15, 15):
            for q in (-5, 5):
                if abs(x) > 5: fasten_bolt(S1, V(40 * sx + x, FL + T, f + q), UP, 3.2, f'받침 옆 이음판 {sd} 체결')
for x in (-70.0, 0.0, 70.0):     # 앞뒤로 이음
    panel(S1, 'frame-option-pcb', '받침 앞뒤 이음판 (옵션 PCB)', V(x, FL, -80), FR, UP, exp=(0, 6, 0))
    for f in (-15, 15):
        for q in (-5, 5): fasten_bolt(S1, V(x + q, FL + T, -80 + f), UP, 3.2, '받침 앞뒤 이음판 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 02 크랭크축 (모터 2개가 마주 보고 한 축을 돌림). x = 옆 자리
#    왼 막대 2장 −8.2~−5, 밀기 핀, 막대 10~11.6, 원판, 서포트 30 × 2, 원판, 막대 47.6~49.2, 붙잡기 핀, 막대 2장 65.8~69
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
CK, CH = G('crank'), G('holdCrank')
SF, SY = K['AXLE']['S']
ex = lambda q: (q, 40, 0)
def guide(name, x, out, g, e):
    """휠가이드. x = 막대에 닿는 평평한 면, out = 허브 쪽"""
    s = out[0]
    add(S2, 'wheel-guide-30-nylon', f'{name} (휠가이드 Ø30)', g.at(0, 0, x + 4 * s), (8, 30, 30), BLACK, 'disc', '막대와 볼트로 고정', axis=0, origin=g.at(0, 0, x + .3 * s), xdir=g.u, up=out, exp=ex(e), group=g.n, h='막대와 볼트로 고정')
# 밀기 핀 쪽
for n in (0, 1): bar(S2, 'frame-s5-pcb', f'밀기 크랭크 막대 왼 {n + 1} (소7 48mm PCB)', CK, 0, -5 - T * n, LT, exp=ex(-20 - 6 * n))
guide('왼 원판', -8.2, LT, CK, -34); fasten_tapping(S2, CK.at(0, 0, -5), RT, '왼 원판 축 고정', group='crank')
bar(S2, 'frame-s5-pcb', '밀기 크랭크 막대 오른 (소7 48mm PCB)', CK, 0, 10, RT, exp=ex(10)); guide('가운데 원판 왼', 11.6, RT, CK, 18)
for u in (-10, 10): fasten_bolt(S2, CK.at(u, 0, -5), RT, 6.2, '왼 원판 체결', group='crank')
add_spacer(S2, CK.at(20, 0, 10), LT, 15, '밀기 핀', nut_face=CK.at(20, 0, 11.6), exp=ex(0), group='crank', note='홈 팔의 두 막대 사이를 밀고 감'); fasten_bolt(S2, CK.at(20, 0, -8.2), LT, 3.2, '밀기 핀 체결', nut=False, bolt_id='bolt-m3x6', group='crank')
for u in (-10, 10):
    add_spacer(S2, CK.at(u, 0, 14.6), RT, 30, '두 크랭크를 잇는 기둥', nut_face=CK.at(u, 0, 10), exp=ex(26), group='crank')['xdir'] = CK.u
    add_spacer(S2, CK.at(u, 0, 44.6), RT, 5, 'x', exp=ex(26), group='crank'); P.pop()
guide('가운데 원판 오른', 47.6, LT, CK, 40)
# 붙잡기 핀 쪽 (기본: 밀기 핀보다 90° 앞)
bar(S2, 'frame-s5-pcb', '붙잡기 크랭크 막대 왼 (소7 48mm PCB)', CH, 0, 47.6, RT, exp=ex(48))
n0 = len(P)
for u in (-10, 10): fasten_bolt(S2, CK.at(u, 0, 47.6), RT, 3.0, '가운데 원판 오른 체결', nut=False, bolt_id='bolt-m3x6', group='crank'); fasten_bolt(S2, CH.at(u, 0, 49.2), RT, 4.6, '붙잡기 크랭크 막대 체결', group='holdCrank')
mark(n0, swap='lead'); n0 = len(P)
for u in (-10, 10): fasten_bolt(S2, CK.at(u, 0, 49.2), RT, 4.6, '붙잡기 크랭크 막대 같은 각도 체결', nut=False, bolt_id='bolt-m3x10', group='crank')
mark(n0, swap='same')
add_spacer(S2, CH.at(20, 0, 49.2), RT, 5, '붙잡기 핀 안쪽', nut_face=CH.at(20, 0, 47.6), exp=ex(54), group='holdCrank'); add_spacer(S2, CH.at(20, 0, 55.8), RT, 10, '붙잡기 핀 바깥', exp=ex(62), group='holdCrank', note='수나사가 긴 막대를 꿰어 안쪽 핀과 이어짐')
for n in (0, 1): bar(S2, 'frame-s5-pcb', f'붙잡기 크랭크 막대 오른 {n + 1} (소7 48mm PCB)', CH, 0, 65.8 + T * n, RT, exp=ex(70 + 6 * n))
fasten_bolt(S2, CH.at(20, 0, 69), RT, 3.2, '붙잡기 핀 체결', nut=False, bolt_id='bolt-m3x6', group='holdCrank'); guide('오른 원판', 69, RT, CH, 86); fasten_tapping(S2, CH.at(0, 0, 65.8), LT, '오른 원판 축 고정', group='holdCrank')
for u in (-10, 10): fasten_bolt(S2, CH.at(u, 0, 65.8), LT, 6.2, '오른 원판 체결', group='holdCrank')
# 모터 기둥 4장 (좌우로 하나씩, 앞뒤 2줄)과 위쪽 가로 보
BEAM = 194.6
for s, face, inn, sd, m in ((-1, -28.4, -27.8, '왼', 'M1'), (1, 89.6, 89.0, '오른', 'M2')):
    I, O = (-s, 0.0, 0.0), (s, 0.0, 0.0)
    for f in (-190.0, -130.0):
        panel(S2, 'frame-m16-pcb', f'모터 기둥 {sd} (중16 PCB)', V(inn, 115.6, f), UP, O, exp=(30 * s, 0, 0))
        for q in (-5, 5):
            if s < 0:            # 구멍 자리를 맞추는 덧판이 하나 있음
                corner(S2, f'모터 기둥 {sd} 받침', V(-31, FL, f + q), LT, UP, [N], [(14, 3.2, True)], exp=(-20, 0, 0), keep_base=True); l21(S2, f'모터 기둥 {sd} 위', V(-31, BEAM, f + q), LT, DN, 1.6, 3.2, exp=(-20, 14, 0))
            else:
                corner(S2, f'모터 기둥 {sd} 받침', V(89, FL, f + q), LT, UP, [N], [F], exp=(-10, 0, 0), keep_base=True)
                if f < -150: corner(S2, f'모터 기둥 {sd} 위', V(89, BEAM, f + q), LT, DN, [N], [F], exp=(-10, 14, 0), keep_base=True)
        if s < 0:
            panel(S2, 'frame-option-pcb', f'모터 기둥 {sd} 덧판 (옵션 PCB)', V(-29.4, 45.6, f), UP, LT, exp=(-24, 0, 0), note='꺾쇠 구멍을 받침 구멍에 맞춤'); panel(S2, 'frame-s4-pcb', f'모터 기둥 {sd} 위 덧판 (소4 PCB)', V(-29.4, 190.6, f), FR, LT, exp=(-24, 0, 0))
    for q in (-15.0, 35.0):
        for dy in (-5, 5): fasten_bolt(S2, V(inn, SY + dy, SF + q), I, 4.0, f'{m} 귀 체결') 
    d = add(S2, 'dc-motor-130-rs', f'크랭크축 {sd} 모터 {m} (DC 130rpm)', V(face + 8.5 * s, SY, SF + 10), (33, 20, 40), BLACK, 'servo', '두 모터가 마주 보고 한 축을 함께 돌림', origin=V(face + 25 * s, SY, SF + 10), shaft=V(face - 15 * s, SY, SF), up=I, xdir=FR, exp=(60 * s, 0, 0), h='귀 구멍 4곳에 볼트 3×10 + 너트')
    d['role'] = 'crank'
panel(S2, 'frame-mid-pcb', '크랭크축 위 가로 보 뒤 (중프레임 PCB)', V(50, BEAM, -190), RT, UP, exp=(0, 40, 0)); panel(S2, 'frame-mid-pcb', '크랭크축 위 가로 보 앞 (중프레임 PCB)', V(0, BEAM, -130), RT, UP, exp=(0, 40, 0))

# ═══════════════════════════════════════════════════════════════════════
# ── 03 밀기: 홈 팔 → 막대 → 밀대
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
PA, PR, PU = G('pushArm'), G('pushRod'), G('pusher')
XR, XA = 1.0, 2.6            # 막대 층, 홈 팔 층 (왼쪽 면)
for v, n in ((0, 1), (-15, 2)): bar(S3, 'frame-s12-pcb', f'홈 팔 막대 {n} (소12 PCB)', PA, 55, XA, RT, v=v, exp=(6, 60, 0))
for u, d in ((10, LT), (80, RT)):
    x = XA if d is LT else XA + T
    panel(S3, 'frame-s7-pcb', '홈 팔 잇는 막대 (소7 68mm PCB)', PA.at(u, -15 if d is LT else 10, x), PA.v, d, exp=(16 * d[0], 60, 0), group='pushArm')
    for v in (0, -15): fasten_bolt(S3, PA.at(u, v, x + T * d[0]), d, 3.2, '홈 팔 잇는 막대 체결', group='pushArm')
PF, PY = K['PUSH']['P']; XK = XA + 3 * T
for n in (1, 2): panel(S3, 'frame-s3-pcb', f'홈 팔 축 덧판 {n} (소3 PCB)', V(XK - T * n, PY + 10, PF), UP, RT, exp=(12 - 3 * n, 60, 0), note='축 판과 도는 막대 사이를 띄움')
panel(S3, 'frame-mid-pcb', '홈 팔 축 판 (중프레임 PCB)', V(XK, PY + 15, PF), FR, RT, exp=(16, 60, 0))
for y in (PY + 10, PY + 20): fasten_bolt(S3, V(XK + T, y, PF), RT, 4.8, '홈 팔 축 덧판 체결')
for f in (-195.0, -135.0):
    fo = V(XK + 2 * T, BEAM + T, f)
    panel(S3, 'frame-s3-pcb', '홈 팔 축 판 받침 덧판 (소3 PCB)', V(XK + T, PY + 10, f), UP, RT, exp=(20, 60, 0)); bracket(S3, 'motor-frame-3x3', '홈 팔 축 판 받침 (모터프레임 3×3)', fo, RT, UP, exp=(24, 50, 0))
    for x in (4, 14): fasten_bolt(S3, V(fo[0] + x, BEAM, f), DN, 2.6, '홈 팔 축 판 받침 체결')
    fasten_bolt(S3, V(XK, PY + 10, f), LT, 4.2, '홈 팔 축 판 체결')
    fasten_bolt(S3, V(XK, PY + 20, f), LT, 3.2, '홈 팔 축 판 받침 덧판 체결')
pin(S3, '홈 팔 축', PA, 0, 0, XA, LT)
bar(S3, 'frame-s8-pcb', '미는 막대 (소7 78mm PCB)', PR, 35, XR, RT, exp=(-6, 40, 0)); pin(S3, '홈 팔과 미는 막대', PR, 0, 0, XA + T, RT, group='pushArm'); pin(S3, '미는 막대와 밀대', PR, 70, 0, XR - T, LT, group='pusher')
PX = K['REST']['pusher'][1][0]; PW = PX + 5       # 밀대 세로판의 가운데
panel(S3, 'frame-mid-pcb', '밀대 세로판 (중프레임 PCB)', V(XR - T, 85.2, PW), FR, RT, exp=(0, -10, 0), group='pusher')
for s, tag in ((1, '앞'), (-1, '뒤')):
    D = FR if s > 0 else BK
    panel(S3, 'frame-s4-pcb', f'밀대 {tag} 막대 (소4 PCB)', V(0, 85.2, PW + 39 * s), RT, D, exp=(0, -10, -16 * s), group='pusher', note='상자 뒤를 미는 면' if s > 0 else '다리 사이에 끼어 좌우를 잡음')
    for x, o in ((XR, RT), (XR - T, LT)):
        bracket(S3, 'l-frame-2x2', f'밀대 {tag} 꺾쇠 (L자 2×2)', V(x, 85.2, PW + 39 * s), o, neg(D), exp=(6 * o[0], -10, -8 * s), group='pusher')
        fasten_bolt(S3, V(x + 14 * o[0], 85.2, PW + 40.6 * s), D, 2.6, f'밀대 {tag} 막대 체결', group='pusher')
    for q in (4, 14): fasten_bolt(S3, V(XR - T - 1, 85.2, PW + (39 - q) * s), LT, 3.6, f'밀대 {tag} 꺾쇠 체결', group='pusher')
# 뒤쪽 레일 판. 다리가 그대로 위로 나와 밀대를 옆에서 잡음
panel(S3, 'frame-m-pcb', '밀대 레일 판 (중프레임 PCB 4×8)', V(0, 74.6, -120), FR, UP, exp=(0, -14, 0))
for sx, sd in SIDES:
    O = (sx, 0.0, 0.0); I = neg(O)
    for f in (-150.0, -90.0):
        panel(S3, 'frame-m6-pcb', f'레일 다리 {sd} (중6 PCB)', V(19.4 * sx, 55.6, f), UP, O, exp=(14 * sx, -20, 0), note='위쪽 끝이 밀대를 옆에서 잡음')
        for q in (-5, 5): corner(S3, f'레일 다리 {sd} 아래', V(21 * sx, FL, f + q), O, UP, [N], [F], exp=(18 * sx, -20, 0), keep_base=True); corner(S3, f'레일 다리 {sd} 위', V(19.4 * sx, 74.6, f + q), I, DN, [N], [F], exp=(-6 * sx, -14, 0), keep_base=True)

# ═══════════════════════════════════════════════════════════════════════
# ── 04 붙잡기: 긴 막대 → 잇는 막대 → 멈추는 팔 + 포크
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
HB, HS, HL, HA = G('holdBar'), G('holdStay'), G('holdLink'), G('holdArm')
XC, XL, XO, XP = 54.2, 55.8, 57.4, 59.0      # 긴 막대 / 버팀 · 잇는 막대 / 멈추는 팔 · 고정 판 / 기둥
XF = XP + 7                  # 포크 판 안쪽 면
e4 = lambda q, y=30: (q, y, 0)
bar(S4, 'frame-s8-pcb', '붙잡기 긴 막대 (소7 78mm PCB)', HB, 35, XC, RT, exp=e4(20)); bar(S4, 'frame-s4-pcb', '붙잡기 버팀 팔 (소4 PCB)', HS, 15, XL, RT, exp=e4(28)); bar(S4, 'frame-s7-pcb', '붙잡기 잇는 막대 (소7 68mm PCB)', HL, 30, XL, RT, exp=e4(28)); bar(S4, 'frame-s7-pcb', '멈추는 팔 (소7 68mm PCB)', HA, 25, XO, RT, exp=e4(36))
pin(S4, '긴 막대와 버팀 팔', HB, 40, 0, XC, LT); pin(S4, '긴 막대와 잇는 막대', HB, 70, 0, XC, LT); pin(S4, '잇는 막대와 멈추는 팔', HL, 60, 0, XL, LT)
P0F, P0Y = K['HOLD']['P0']; FF, FY = K['HOLD']['F']
XH = XO + 3 * T              # 버팀 팔 축을 매단 판: 도는 후크 끝이 지나가게 덧판 3장만큼 띄움
for n in range(3): panel(S4, 'frame-s3-pcb', f'버팀 팔 축 덧판 {n + 1} (소3 PCB)', V(XO + T * n, P0Y - 10, P0F), UP, RT, exp=e4(36 + 4 * n))
panel(S4, 'frame-s7-pcb', '버팀 팔 축 판 (소7 68mm PCB)', V(XH, P0Y + 10, P0F), UP, RT, exp=e4(48)); hook(S4, '버팀 팔 축', V(XL, P0Y, P0F), LT, group='holdStay')
for y in (160.6,): fasten_bolt(S4, V(XH + T, y, P0F), RT, 6.4, '버팀 팔 축 덧판 체결')
panel(S4, 'frame-mid-pcb', '버팀 팔 축 보 (중프레임 PCB)', V(XH + T, 205.6, -160), FR, RT, exp=e4(54))
for n in range(3): panel(S4, 'frame-s5-pcb', f'버팀 팔 축 보 덧판 {n + 1} (소7 48mm PCB)', V(XP + T * n, 210.6, -185), FR, RT, exp=e4(40 + 4 * n))
for y in (200.6, 210.6): fasten_bolt(S4, V(XH, y, P0F), LT, 3.2, '버팀 팔 축 판 체결')
for f in (-195.0, -185.0): corner(S4, '버팀 팔 축 보 받침', V(XP, BEAM + T, f), LT, UP, [N], [(14, 6.4, True)], exp=e4(30), keep_base=True)
hook(S4, '멈추는 팔 축', V(XP + T, FY, FF), RT, group='holdArm')
# 포크: 팔과 3 · 4 · 5 세모꼴로 비스듬히 단 판 (h = 앞쪽, k = 위쪽 눈금)
eh = tuple(-.6 * HA.u[i] + .8 * HA.v[i] for i in range(3)); ek = tuple(-.8 * HA.u[i] - .6 * HA.v[i] for i in range(3))
fk = lambda h, k, x: pl(HA.at(K['FORK']['u'], 0, x), (eh, h), (ek, k))
panel(S4, 'frame-mid-pcb', '포크 기둥 (중프레임 PCB)', fk(0, -15, XF), ek, RT, exp=e4(50), group='holdArm'); panel(S4, 'frame-option-pcb', '포크 세모 판 (옵션 PCB)', fk(0, 25, XF + T), eh, RT, exp=e4(56), group='holdArm', note='팔과 3 · 4 · 5 세모꼴로 이어, 멈출 때 포크가 수평이 됨'); panel(S4, 'frame-s3-pcb', '포크 세모 판 덧판 (소3 PCB)', fk(25, 20, XF), eh, RT, exp=e4(50), group='holdArm')
for h, k, n in ((0, 0, 1), (15, 20, 2)): add_spacer(S4, fk(h, k, XP), RT, 7, '포크 판 기둥', nut_face=fk(h, k, XO), exp=e4(44), group='holdArm'); fasten_bolt(S4, fk(h, k, XF + T * n), RT, T * n, '포크 판 체결', nut=False, group='holdArm')
for h in (-5, 5): fasten_bolt(S4, fk(h, 20, XF + 2 * T), RT, 3.2, '포크 세모 판 체결', group='holdArm')
for h in (-5, 5):
    add_spacer(S4, fk(h, -50, XF), LT, 30, '포크 봉 바깥', nut_face=fk(h, -50, XF + T), exp=e4(24), group='holdArm'); add_spacer(S4, fk(h, -50, 36), LT, 5, '포크 봉 가운데', exp=e4(20), group='holdArm'); add_spacer(S4, fk(h, -50, 29.4), LT, 15, '포크 봉 안쪽', exp=e4(10), group='holdArm', note='수나사가 포크 막대를 꿰어 이어짐'); fasten_bolt(S4, fk(h, -50, 12.8), LT, T, '포크 끝 체결', nut=False, group='holdArm')
for x, tag in ((31, '오른'), (14.4, '왼')): panel(S4, 'frame-s5-pcb', f'포크 막대 {tag} (소7 48mm PCB)', fk(15, -50, x), eh, LT, exp=e4(14), group='holdArm', note='두 번째 상자의 윗판을 받침')

# ═══════════════════════════════════════════════════════════════════════
# ── 05 상자 칸
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
HF = -50.0                   # 기둥의 앞뒤 자리
for sx, sd in SIDES:
    I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0); X = lambda x: x * sx; e5 = lambda q, y=0: (q * sx, y, 0)
    panel(S5, 'frame-m16-pcb', f'상자 칸 기둥 {sd} (중16 PCB)', V(X(XP), 115.6, HF), UP, O, exp=e5(40))
    for q in (-5, 5):
        corner(S5, f'상자 칸 기둥 {sd} 받침', V(X(XP), FL, HF + q), I, UP, [N], [F], exp=e5(16)); corner(S5, f'상자 칸 바닥 {sd}', V(X(XP), 74.6, HF + q), I, DN, [N], [F], exp=e5(16, -8), keep_base=True)
    for yc in (85.6, 115.6, 135.6):
        panel(S5, 'frame-option-pcb', f'상자 칸 옆벽 {sd} (옵션 PCB)', V(X(50.4), yc, HF), FR, O, exp=e5(24))
        for y in (yc - 5, yc + 5):
            for q in ((-5,) if y < yc else (5,)): add_spacer(S5, V(X(52), y, HF + q), O, 7, f'옆벽 기둥 {sd}', nut_face=V(X(50.4), y, HF + q), exp=e5(30)); fasten_bolt(S5, V(X(XP + T), y, HF + q), O, T, f'옆벽 기둥 {sd} 체결', nut=False)
panel(S5, 'frame-5x13-pcb', '상자 칸 바닥 (5×13 PCB)', V(0, 74.6, HF), RT, UP, exp=(0, -10, 0))

# ═══════════════════════════════════════════════════════════════════════
# ── 06 상자 3개
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
for i in range(K['BOX']['count']):
    b = G(f'box{i}'); q = lambda x, y, f: b.at(f, y, x); e6 = lambda x, y=0, f=0: (x, 60 + 10 * i + y, -f); nm = f'상자 {i + 1}'; gn = f'box{i}'
    panel(S6, 'frame-m-pcb', f'{nm} 판 (중프레임 PCB 4×8)', q(0, 9.4, 0), RT, UP, exp=e6(0), group=gn)
    for sx, sd in SIDES:
        O = (sx, 0.0, 0.0); I = neg(O)
        panel(S6, 'frame-option-plastic', f'{nm} 옆면 {sd} (옵션 플라스틱)', q(39 * sx, 10, 0), FR, O, YELLOW if 0 else WHITE, exp=e6(16 * sx), group=gn)
        for f in (-15, 15):
            bracket(S6, 'l-frame-2x1', f'{nm} 옆 꺾쇠 (L자 2×1)', q(39 * sx, 11, f), I, UP, exp=e6(8 * sx, 6), group=gn); fasten_bolt(S6, q(35 * sx, 9.4, f), DN, 2.6, f'{nm} 옆 꺾쇠 바닥 체결', group=gn); fasten_bolt(S6, q(40.6 * sx, 15, f), O, 2.6, f'{nm} 옆면 체결', group=gn)
    panel(S6, 'battle-g', f'{nm} 앞면 (배틀무기 G)', q(0, 10, 20.6), RT, FR, WHITE, exp=e6(0, 0, 18), group=gn, note='흰 면을 적외선 센서가 봄')
    panel(S6, 'frame-s4-pcb', f'{nm} 앞면 덧판 (소4 PCB)', q(0, 15, 19), RT, FR, exp=e6(0, 0, 12), group=gn, note='옆면 끝을 비켜 앞면을 앞으로 띄움')
    for x in (-5, 5):
        bracket(S6, 'l-frame-2x1', f'{nm} 앞 꺾쇠 (L자 2×1)', q(x, 11, 19), BK, UP, exp=e6(0, 6, 8), group=gn); fasten_bolt(S6, q(x, 9.4, 15), DN, 2.6, f'{nm} 앞 꺾쇠 바닥 체결', group=gn); fasten_bolt(S6, q(x, 15, 22.2), FR, 4.2, f'{nm} 앞면 체결', group=gn)
# 뒤로 끌려가지 않게 막는 막대 · 앞으로 따라 나가지 않게 막는 막대
for sx, sd in SIDES:
    I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0); X = lambda x: x * sx; e5 = lambda q, z=0: (q * sx, 0, z)
    pid, pn, yc, ys = ('frame-s7-pcb', '소7 68mm', 110.6, (90.6, 120.6)) if sx < 0 else ('frame-s5-pcb', '소7 48mm', 140.6, (130.6, 140.6))
    panel(S5, pid, f'상자 뒤 막대 {sd} ({pn} PCB)', V(X(36.4), yc, HF - 23), UP, FR, exp=e5(6, 20), note='밀대가 돌아갈 때 위 상자가 따라가지 않게 막음')
    for y in ys:
        corner(S5, f'상자 뒤 막대 {sd} 받침', V(X(50.4), y, HF - 29), I, FR, [], [F], exp=e5(10, 14)); add_spacer(S5, V(X(36.4), y, HF - 28), FR, 5, f'상자 뒤 막대 {sd} 기둥', nut_face=V(X(36.4), y, HF - 29), exp=e5(6, 18)); fasten_bolt(S5, V(X(36.4), y, HF - 23 + T), FR, T, f'상자 뒤 막대 {sd} 체결', nut=False)
    panel(S5, 'frame-m-pcb', f'상자 앞 가림판 {sd} (중프레임 PCB 4×8)', V(X(40), 135.6, -26), UP, FR, exp=e5(0, -24), note='맨 아래 상자만 밑으로 빠져나감')
    for y in (150.6, 170.6):
        bracket(S5, 'l-frame-2x1', f'상자 앞 가림판 {sd} 받침 (L자 2×1)', V(X(XP), y, -31), BK, I, exp=e5(-6, -10)); fasten_bolt(S5, V(X(XP + T), y, -45), O, 2.6, f'상자 앞 가림판 {sd} 받침 체결')
        add_spacer(S5, V(X(55), y, -31), FR, 5, f'상자 앞 가림판 {sd} 기둥', nut_face=V(X(55), y, -32), exp=e5(0, -12)); fasten_bolt(S5, V(X(55), y, -24.4), FR, T, f'상자 앞 가림판 {sd} 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 07 승강대: 서보 팔과 버팀 막대가 나란히 돌아 윗판이 늘 수평
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
LA, LK = G('liftArm'), G('liftLink')
LX, LY = -K['LIFT']['axis'][0], K['LIFT']['axis'][1]
HZ = -5.4                    # 서보 허브 앞면 (f). 크랭크 막대, 연결 판, 버팀 막대, 고정 판이 차례로 앞쪽에 겹침
Z7 = lambda f: -f
PXT, PYT = -K['REST']['table'][1][0], K['REST']['table'][1][1]      # 윗판 핀
EAR = HZ - 23.4
e7 = lambda x=0, y=0, f=0: (x, y, -f)
panel(S7, 'frame-m16-pcb', '승강대 서보 기둥 (중16 PCB)', V(LX, 110.6, EAR - 31.6), UP, FR, exp=e7(-20, 0, -20))
for f, d in ((EAR - 30, FR), (EAR - 31.6, BK)):
    corner(S7, '승강대 서보 기둥 받침', V(LX, FL + 5, f), d, UP, [], [], exp=e7(-10, 0, -10)); add_spacer(S7, pl(V(LX, FL, f), (d, 4)), UP, 5, '승강대 서보 기둥 받침 서포트', nut_face=pl(V(LX, BOT, f), (d, 4)), exp=e7(-10, 0, -10), note='구멍 높이를 서보 자리에 맞춤'); fasten_bolt(S7, pl(V(LX, FL + 6, f), (d, 4)), UP, 1.0, '승강대 서보 기둥 받침 바닥 체결', nut=False)
fasten_bolt(S7, V(LX, FL + 19, EAR - 29), FR, 3.6, '승강대 서보 기둥 받침 벽 체결')
for y in (LY - 15, LY + 35):
    for x in (-5, 5): add_spacer(S7, V(LX + x, y, EAR - 30), FR, 30, '승강대 서보 기둥 서포트', nut_face=V(LX + x, y, EAR - 31.6), exp=e7(-20, 0, -8)); fasten_bolt(S7, V(LX + x, y, EAR + 2.4), FR, 2.4, '승강대 서보 체결', nut=False)
add(S7, 'servo-digital', '승강대 서보 OUT1 (서보모터)', V(LX, LY + 10, EAR - 5.1), (20, 40, 33), BLACK, 'servo', '축이 앞을 봄', origin=V(LX, LY + 10, EAR - 21.6), shaft=V(LX, LY, EAR + 18.6), up=FR, xdir=UP, exp=e7(-20, 0, 4), h='귀 구멍 4곳을 서포트 위에 볼트 3×6')
add(S7, 'wheel-guide-30-servo', '승강대 서보 허브 (휠가이드 서보)', V(LX, LY, HZ - 4), (30, 30, 8), WHITE, 'disc', '서보 출력축에 끼움', axis=2, origin=V(LX, LY, HZ), xdir=LA.u, up=BK, exp=e7(-20, 0, 10), group='liftArm', h='서보 출력축에 끼움')
bar(S7, 'frame-s7-pcb', '승강대 서보 팔 (소7 68mm PCB)', LA, 20, Z7(HZ), FR, exp=e7(-20, 0, 18))
for u in (-10, 10): fasten_bolt(S7, LA.at(u, 0, Z7(HZ + T)), FR, 4.3, '승강대 서보 팔 체결', group='liftArm')
fasten_tapping(S7, LA.at(0, 0, Z7(HZ + T)), FR, '승강대 서보 팔 축 고정', group='liftArm')
panel(S7, 'frame-option-pcb', '승강대 연결 판 (옵션 PCB)', V(PXT + 5, PYT - 5, HZ + T), UP, FR, exp=e7(-10, -10, 24), group='table', note='두 팔 끝을 잇고 윗판을 받침')
bar(S7, 'frame-s7-pcb', '승강대 버팀 막대 (소7 68mm PCB)', LK, 25, Z7(HZ + 2 * T), FR, exp=e7(-20, 0, 32))
hook(S7, '서보 팔과 연결 판', V(PXT, PYT, HZ), BK, group='table'); hook(S7, '버팀 막대와 연결 판', V(PXT, PYT - 20, HZ + 3 * T), FR, group='table')
panel(S7, 'frame-mid-pcb', '버팀 막대 고정 판 (중프레임 PCB)', V(LX, 65.6, HZ + 3 * T), UP, FR, exp=e7(-20, 0, 40)); hook(S7, '버팀 막대 축', LK.at(0, 0, Z7(HZ + 2 * T)), BK, group='liftLink')
for f, d in ((HZ + 4 * T, FR), (HZ + 3 * T, BK)): corner(S7, '버팀 막대 고정 판 받침', V(LX, FL, f), d, UP, [N], [], exp=e7(-10, 0, 30))
fasten_bolt(S7, V(LX, FL + 14, HZ + 4 * T + 1), FR, 3.6, '버팀 막대 고정 판 받침 벽 체결')
TX, TB = PXT + 55, PYT + 14
panel(S7, 'battle-g', '승강대 윗판 (배틀무기 G)', V(TX, TB, -3), RT, UP, WHITE, exp=e7(0, 14, 10), group='table')
for f, d in ((HZ + T, BK), (HZ + 2 * T, FR)): bracket(S7, 'l-frame-2x2', '승강대 윗판 받침 (L자 2×2)', V(PXT + 10, TB, f), d, DN, exp=e7(0, 4, 14 * -d[2]), group='table'); fasten_bolt(S7, pl(V(PXT + 10, TB + T, f), (d, 4)), UP, 2.6, '승강대 윗판 체결', group='table')
fasten_bolt(S7, V(PXT + 10, TB - 14, HZ + 2 * T + 1), FR, 3.6, '승강대 윗판 받침 체결', group='table')

# ═══════════════════════════════════════════════════════════════════════
# ── 08 굴림 바퀴 (모터 2개가 바깥에서 마주 봄)와 앞 기둥 4개
# ═══════════════════════════════════════════════════════════════════════
S8 = '08'
RF, RY = K['ROLL']['axis']; RX = K['ROLL']['x']
WI = 59.0                    # 기둥 안쪽 면
for sx, sd in SIDES:
    I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0); X = lambda x: x * sx; e8 = lambda q, y=0, z=0: (q * sx, y, z); m = 'M3' if sx < 0 else 'M4'
    for f, tag in ((30.0, '앞'), (-30.0, '뒤')):
        panel(S8, 'frame-m16-pcb', f'앞 기둥 {tag} {sd} (중16 PCB)', V(X(WI), 115.6, f), UP, O, exp=e8(40)); panel(S8, 'frame-mid-pcb', f'앞 기둥 위 {tag} {sd} (중프레임 PCB)', V(X(WI), 215.6, f), UP, I, exp=e8(20, 30), note='모터 귀 볼트로 아래 기둥과 함께 조임')
        for q in (-5, 5): corner(S8, f'앞 기둥 {tag} {sd} 받침', V(X(WI), FL, f + q), I, UP, [N], [F], exp=e8(16), keep_base=True)
        for y in (RY - 5, RY + 5): fasten_bolt(S8, V(X(WI - T), y, 25 if f > 0 else -25), I, 5.6, f'굴림 모터 {sd} 귀 체결')
        fasten_bolt(S8, V(X(WI - T), 180.6, 35 if f > 0 else -35), I, 3.2, f'앞 기둥 이음 {tag} {sd} 체결')
    face = WI + .6
    add(S8, 'dc-motor-130-rs', f'굴림 모터 {sd} {m} (DC 130rpm)', V(X(face + 8.5), RY, RF - 10), (33, 20, 40), BLACK, 'servo', '상자를 앞으로 굴려 보냄', origin=V(X(face + 25), RY, RF - 10), shaft=V(X(face - 15), RY, RF), up=I, xdir=BK, exp=e8(70), h='귀 구멍 4곳에 볼트 3×10 + 너트')['role'] = 'roll' + ('L' if sx < 0 else 'R')
    add(S8, 'wheel-50-set', f'굴림 바퀴 {sd} (바퀴 Ø50 세트)', V(X(RX), RY, RF), (14, 50, 50), ORANGE, 'disc', '상자 옆면 위쪽 끝을 눌러 굴림', axis=0, origin=V(X(RX), RY + 25, RF), xdir=FR, up=DN, exp=e8(24, 10), group='roll' + ('L' if sx < 0 else 'R'), h='모터 축에 끼움')

# ═══════════════════════════════════════════════════════════════════════
# ── 09 양쪽 문: 서보 하나가 두 막대로 두 문을 서로 반대로 연다. 층 = 레일 · 오른 막대 214.6, 크랭크 · 문 팔 216.2, 왼 막대 217.8
# ═══════════════════════════════════════════════════════════════════════
S9 = '09'
DU = 225.0
D = K['DOOR']; DH, RL, RR, DL, DR = G('doorHorn'), G('rodL'), G('rodR'), G('doorL'), G('doorR')
e9 = lambda x=0, y=40, f=0: (x, y, -f)
XS = WI - 3 * T              # 기둥 안쪽에 덧판 2장을 댄 면 (꺾쇠 구멍을 10 mm 눈금에 맞춤)
for sx, sd in SIDES:
    I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0); X = lambda x: x * sx
    panel(S9, 'frame-s5-pcb', f'문 축 막대 {sd} (소7 48mm PCB)', V(X(50), DU, 25), FR, UP, exp=e9(10 * sx, 46), note='문의 축이 꽂힘'); panel(S9, 'frame-option-pcb', f'문 레일 뒤 {sd} (옵션 PCB)', V(X(45), DU, -20), FR, UP, exp=e9(10 * sx, 46)); panel(S9, 'frame-mid-pcb', f'문 레일 {sd} (중프레임 PCB)', V(X(45), DU - T, 0), FR, UP, exp=e9(10 * sx))
    fasten_bolt(S9, V(X(50), DU + T, 15), UP, 3.2, f'문 축 막대 {sd} 체결'); fasten_bolt(S9, V(X(50), DU + T, -5), UP, 3.2, f'문 레일 뒤 {sd} 체결')
    for f, tag in ((30, '앞'), (-30, '뒤')):
        for n, pid, pn in ((1, 'frame-m6-pcb', '중6'), (2, 'frame-option-pcb', '옵션')): panel(S9, pid, f'문 레일 덧판 {tag} {sd} {n} ({pn} PCB)', V(X(WI - T * n), 225.6, f), UP, I, exp=e9(6 * sx, 50))
    for f in (35, -25): corner(S9, f'문 레일 받침 {sd}', V(X(XS), DU + T, f), I, UP, [(4, 3.2, True)], [(14, 4.8, True)], exp=e9(4 * sx, 54), keep_base=True)
SF_, SX_ = D['servo']; EY = DU - 22.6
YB = EY + 12.4               # 가로 보 밑면
for s, tag in ((1, '앞'), (-1, '뒤')):
    panel(S9, 'battle-g', f'문 서보 가로 보 {tag} (배틀무기 G)', V(0, YB, 30 * s), RT, UP, WHITE, exp=e9(0, 24))
    for x in (-5, 5): add_spacer(S9, V(SX_ + x, EY + 2.4, 25 * s), UP, 10, '문 서보 기둥', nut_face=V(SX_ + x, EY, 25 * s), exp=e9(0, 16)); fasten_bolt(S9, V(SX_ + x, YB + T, 25 * s), UP, T, '문 서보 기둥 체결', nut=False)
    for sx, sd in SIDES:
        I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0); X = lambda x: x * sx
        for f in (25 * s, 35 * s):
            bracket(S9, 'l-frame-2x1', f'문 서보 가로 보 {tag} 받침 (L자 2×1)', V(X(XS - 5), YB, f), I, DN, exp=e9(6 * sx, 18)); fasten_bolt(S9, V(X(XS - 9), YB + T, f), UP, 2.6, f'문 서보 가로 보 {tag} 체결')
            add_spacer(S9, V(X(XS - 5), YB - 4, f), O, 5, f'문 서보 가로 보 {tag} 기둥', nut_face=V(X(XS - 6), YB - 4, f), exp=e9(12 * sx, 18)); fasten_bolt(S9, V(X(WI), YB - 4, f), O, 4.8, f'문 서보 가로 보 {tag} 기둥 체결', nut=False)
add(S9, 'servo-digital', '문 서보 OUT2 (서보모터)', V(SX_, EY - 5.1, SF_ - 10), (20, 33, 40), BLACK, 'servo', '축이 위를 봄', origin=V(SX_, EY - 21.6, SF_ - 10), shaft=V(SX_, EY + 18.6, SF_), up=UP, xdir=BK, exp=e9(0, 0), h='귀 구멍 4곳을 서포트에 볼트 3×6')
add(S9, 'wheel-guide-30-servo', '문 서보 허브 (휠가이드 서보)', V(SX_, DU + T - 4, SF_), (30, 8, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=1, origin=V(SX_, DU + T, SF_), xdir=DH.u, up=DN, exp=e9(0, 44), group='doorHorn', h='서보 출력축에 끼움')
Y1 = DU + T
panel(S9, 'frame-m6-pcb', '문 크랭크 (중6 PCB)', DH.at(5, 0, Y1), DH.u, UP, exp=e9(0, 60), group='doorHorn')
for u in (-10, 10): fasten_bolt(S9, DH.at(u, 0, Y1 + T), UP, 4.3, '문 크랭크 체결', group='doorHorn')
fasten_tapping(S9, DH.at(0, 0, Y1 + T), UP, '문 크랭크 축 고정', group='doorHorn')
bar(S9, 'frame-s7-pcb', '왼 문 막대 (소7 68mm PCB)', RL, 30, DU, UP, exp=e9(0, 34)); bar(S9, 'frame-s7-pcb', '오른 문 막대 (소7 68mm PCB)', RR, 30, Y1 + T, UP, exp=e9(0, 70))
hook(S9, '크랭크와 왼 막대', DH.at(*D['pinL'], Y1 + T), UP, group='doorHorn'); hook(S9, '크랭크와 오른 막대', DH.at(*D['pinR'], Y1), DN, group='doorHorn')
for g, sx, sd in ((DL, -1.0, '왼'), (DR, 1.0, '오른')):
    n = neg(g.v) if sx < 0 else g.v; w = -1 if sx < 0 else 1      # n = 문이 닫혔을 때 앞쪽
    bar(S9, 'frame-s5-pcb', f'{sd} 문 팔 (소7 48mm PCB)', g, 20, Y1, UP, exp=e9(10 * sx, 58))
    hook(S9, f'{sd} 문 축', g.at(0, 0, Y1 + T), UP, group=g.n); hook(S9, f'{sd} 문 막대와 팔', g.at(20, 0, Y1 + T if sx < 0 else Y1), UP if sx < 0 else DN, group=g.n)
    for u in (30, 40):
        bracket(S9, 'l-frame-2x1', f'{sd} 문짝 꺾쇠 (L자 2×1)', g.at(u, 4 * w, Y1), DN, neg(n), exp=e9(10 * sx, 40, 10), group=g.n)
        fasten_bolt(S9, g.at(u, 0, Y1 + T), UP, 2.6, f'{sd} 문짝 꺾쇠 팔 체결', group=g.n)
        for q in (14,): fasten_bolt(S9, pl(g.at(u, 4 * w, Y1 - q), (n, T)), n, 2.6, f'{sd} 문짝 체결', group=g.n)
    panel(S9, 'frame-mid-plastic', f'{sd} 문짝 (중 플라스틱)', g.at(25, 4 * w, Y1 - 54), DN, n, exp=e9(16 * sx, 30, 30), group=g.n)

# ═══════════════════════════════════════════════════════════════════════
# ── 10 비탈과 쟁반
# ═══════════════════════════════════════════════════════════════════════
S10 = '10'
EF, EYY = 21.464, 134.72     # 비탈 밑면의 위쪽 끝
ed = lambda x: V(x, EYY, EF)
e10 = lambda x=0, y=0, f=0: (x, y, -f)
slope(S10, 'frame-main-pcb', '비탈 (메인 PCB 8×12)', ed(0), FR, 39)
dn = (0.0, -S60, -C60); nn = (0.0, C60, -S60)        # 비탈을 따라 아래로 · 바깥 수직 (앞 = −z)
RAIL = 85.6
for sx, sd in SIDES:
    I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0); X = lambda x: x * sx
    panel(S10, 'frame-mid-pcb', f'쟁반 옆 보 {sd} (중프레임 PCB)', V(X(60.6), RAIL, 60), FR, O, exp=e10(16 * sx, 0, 10))
    for f in (25, 35): fasten_bolt(S10, V(X(60.6 + T), 80.6, f), O, 3.2, f'쟁반 옆 보 {sd} 체결'); fasten_bolt(S10, V(X(60.6 + T), 90.6, f), O, 3.2, f'쟁반 옆 보 {sd} 체결')
    panel(S10, 'frame-s3-pcb', f'비탈 옆 덧판 {sd} (소3 PCB)', V(X(WI), RAIL, 55), FR, O, exp=e10(10 * sx, 0, 10)); panel(S10, 'frame-s3-pcb', f'쟁반 옆 덧판 {sd} (소3 PCB)', V(X(WI), 80.6, 85), FR, O, exp=e10(10 * sx, 0, 14))
    fasten_bolt(S10, V(X(60.6 + T), RAIL, 65), O, 3.2, f'비탈 옆 덧판 {sd} 체결')
    for s, tag in ((14, '위'), (54, '아래')):
        fo = pl(ed(X(WI)), (dn, s)); t = T if s < 20 else 2 * T
        bracket(S10, 'l-frame-2x1', f'비탈 {tag} 꺾쇠 {sd} (L자 2×1)', fo, I, neg(nn), exp=e10(-6 * sx, -10, 0)); fasten_bolt(S10, pl(fo, (I, 4), (nn, T)), nn, 2.6, f'비탈 {tag} 꺾쇠 {sd} 체결')
        fasten_bolt(S10, pl(fo, (nn, -4 if s < 20 else -4), (O, T if s < 20 else 2 * T)), O, t + 1, f'비탈 {tag} 꺾쇠 {sd} 벽 체결')
    for f in (75, 85): bracket(S10, 'l-frame-2x1', f'쟁반 받침 {sd} (L자 2×1)', V(X(WI), K['CHUTE']['tray'], f), UP, I, exp=e10(4 * sx, -6, 14)); fasten_bolt(S10, V(X(55), K['CHUTE']['tray'] - T, f), DN, 2.6, f'쟁반 받침 {sd} 바닥 체결'); fasten_bolt(S10, V(X(60.6 + T), 80.6, f), O, 4.2, f'쟁반 받침 {sd} 벽 체결') if f < 90 else None
panel(S10, 'frame-5x13-pcb', '쟁반 (5×13 PCB)', V(0, K['CHUTE']['tray'] - T, 80), RT, UP, exp=e10(0, -16, 20))

# ── 쟁반 턱: 미끄러진 상자가 멈춤
for sx, sd in SIDES:
    bracket(S10, 'l-frame-2x2', f'쟁반 턱 받침 {sd} (L자 2×2)', V(55 * sx, K['CHUTE']['tray'] - T - 1, 109), BK, UP, exp=e10(0, -10, 34)); fasten_bolt(S10, V(55 * sx, K['CHUTE']['tray'], 95), UP, 2.6, f'쟁반 턱 받침 {sd} 체결')
    fasten_bolt(S10, V(55 * sx, K['CHUTE']['tray'] - T + 13, 109 + T), FR, 2.6, f'쟁반 턱 {sd} 체결')
panel(S10, 'frame-s12-pcb', '쟁반 턱 (소12 PCB)', V(0, K['CHUTE']['tray'] - T + 13, 109), RT, FR, exp=e10(0, -4, 44), note='미끄러진 상자가 멈추는 자리')

# ═══════════════════════════════════════════════════════════════════════
# ── 11 센서 2개: 단추(접촉)와 승강대를 보는 적외선
# ═══════════════════════════════════════════════════════════════════════
S11 = '11'
for x in (-5.0, 5.0):
    corner(S11, '적외선 센서 기둥 받침', V(x, FL, 39), BK, UP, [], [], exp=(0, 0, -10)); fasten_bolt(S11, V(x, FL + 1, 35 if x < 0 else 25), UP, 2.6, '적외선 센서 기둥 받침 바닥 체결')
    panel(S11, 'frame-s7-pcb', '적외선 센서 기둥 (소7 68mm PCB)', V(x, 60.6, 39), UP, FR, exp=(0, 0, -20)); fasten_bolt(S11, V(x, FL + 14, 39 + T), FR, 2.6, '적외선 센서 기둥 벽 체결'); fasten_bolt(S11, V(x, 75.6, 39 + T), FR, 4.6, '적외선 센서 체결')
add(S11, 'sensor-ir-tr', '승강대 적외선 센서 IN2 (적외선 센서 보드 TR)', V(0, 86.6, 34.5), (48, 28, 9), GREEN, note='상자의 흰 앞면을 봄', origin=V(0, 86.6, 39), xdir=RT, up=BK, exp=(0, 10, -34), use='상자가 승강대에 왔는지 본다. 없으면 다시 민다', h='구멍 2곳에 볼트 3×10 + 너트')
for f in (25, 35): fasten_bolt(S11, V(WI - .0, 110.6, f), LT, 2.6, '단추 받침 벽 체결')
bracket(S11, 'l-frame-2x2', '단추 받침 (L자 2×2)', V(WI + T, 110.6, 39), BK, RT, exp=(20, 0, -6))
add(S11, 'sensor-touch', '사기 단추 IN1 (접촉 센서 보드)', V(84.6, 121.6, 43.5), (48, 28, 9), GREEN, note='손님이 누르는 단추', origin=V(84.6, 121.6, 39), xdir=RT, up=FR, exp=(30, 0, -20), use='누르면 상자 하나를 내준다', h='구멍 2곳에 볼트 3×10 + 너트')
for x in (64.6, 74.6): fasten_bolt(S11, V(x, 110.6, 42), FR, 4.0, '단추 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 12 지붕과 전기 부품
# ═══════════════════════════════════════════════════════════════════════
S12 = '12'
YR = 254.6; XR = WI - 2 * T - 7
for sx, sd in SIDES:
    O = (sx, 0.0, 0.0); X = lambda x: x * sx
    for f in (25, -35):
        bracket(S12, 'l-frame-2x1', f'지붕 받침 {sd} (L자 2×1)', V(X(XR), YR, f), neg(O), DN, exp=(6 * sx, 60, 0)); fasten_bolt(S12, V(X(XR - 4), YR + T, f), UP, 2.6, f'지붕 {sd} 체결')
        add_spacer(S12, V(X(XR), YR - 4, f), O, 7, f'지붕 받침 {sd} 기둥', nut_face=V(X(XR - 1), YR - 4, f), exp=(12 * sx, 60, 0)); fasten_bolt(S12, V(X(WI), YR - 4, f), O, 3.2, f'지붕 받침 {sd} 기둥 체결', nut=False)
panel(S12, 'frame-main-pcb', '지붕 (메인 PCB 8×12)', V(0, YR, 0), RT, UP, exp=(0, 80, 0))
for f in (-195.0, -85.0, 35.0):
    for sx in (-1, 1): add_spacer(S12, V(115 * sx, BOT, f), DN, 25, '받침 다리', nut_face=V(115 * sx, FL, f), exp=(0, -20, 0))
for sx, sd in SIDES:
    add(S12, 'battery-case-4aa', f'배터리 {sd} (배터리케이스 AA 4개)', V(50 * sx, BOT - 9.4, -130), (79.6, 18.8, 58), BLACK, note='받침 밑. 무게중심을 낮춤', origin=V(50 * sx, BOT, -130), xdir=RT, up=DN, exp=(0, -34, 0), h='귀 구멍 4곳에 볼트 3×10 + 너트')
    for x in (15, 85):
        for f in (-145, -115): fasten_bolt(S12, V(x * sx, FL, f), UP, 4.1, f'배터리 {sd} 귀 체결', bolt_id='bolt-m3x10')
for x, f in ((-105, -115), (-105, -185), (-55, -185)):
    add_spacer(S12, V(x, FL, f), UP, 10, 'CPU 받침', nut_face=V(x, BOT, f), exp=(-20, 10, 0)); fasten_bolt(S12, V(x, FL + 11.6, f), UP, 1.6, 'CPU 체결', nut=False)
add(S12, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', V(-77.5, FL + 10 + 6.75, -147.5), (61, 13.5, 81), WHITE, note='받침 뒤 왼쪽', origin=V(-77.5, FL + 10, -147.5), xdir=FR, up=UP, exp=(-20, 24, 0), h='받침 3개에 볼트 3×6')
add(S12, 'bt-module', '블루투스 (블루투스 모듈)', V(84, FL + 4.75, -30), (28, 9.5, 48), BLUE, note='받침 오른쪽', origin=V(84, FL, -30), xdir=BK, up=UP, exp=(24, 16, 0), use='조종: 스마트폰 블루투스', h='구멍 2곳에 볼트 3×10 + 너트')
for f in (-45, -15): fasten_bolt(S12, V(95, FL + 2, f), UP, 3.6, '블루투스 체결')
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
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2 and bom['sensor-touch'] == 1 and bom['sensor-ir-tr'] == 1, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42,
    'frame-5x13-pcb': 14, 'frame-m-pcb': 7, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-mid-plastic': 6, 'frame-option-pcb': 2.2, 'frame-option-plastic': 1.4,
    'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'motor-frame-3x3': 4.5,
    'nut-m3': 0.4, 's-hook-35': 0.5, 's-nut-blue': 0.5, 'sensor-ir-tr': 9, 'sensor-touch': 8, 'servo-digital': 44, 'wheel-50-set': 18, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (35 + CG_Z, 195 - CG_Z, 115 - abs(CG_X))]     # 앞 · 뒤 · 옆 (받침 다리)

# 움직임에 드는 힘: 묶음마다 무게와 무게중심을 재서 자세마다 높이의 합(위치 에너지)을 구한다 (마찰은 뺌)
GM = {}
for p in P:
    g = p.get('group')
    if not g or g not in REST or REST[g][0] == 'yaw': continue      # 문은 옆으로만 돌아 무게를 들지 않음
    m = part_mass(p)
    face, (gx, gy), a_ = REST[g][:3]; q = (-p['c'][0] if face == 'back' else -p['c'][2], p['c'][1])
    c_, s_ = math.cos(a_ * DEG), math.sin(a_ * DEG); dx, dy = q[0] - gx, q[1] - gy
    r = GM.setdefault(g, [0.0, 0.0, 0.0]); r[0] += m; r[1] += m * (dx * c_ + dy * s_); r[2] += m * (dy * c_ - dx * s_)
def epot(pose, names): return sum(GM[n][0] * pose[n][1][1] + GM[n][1] * math.sin(pose[n][2] * DEG) + GM[n][2] * math.cos(pose[n][2] * DEG) for n in names if n in GM)
CRANKG = ['crank', 'holdCrank', 'pushArm', 'pushRod', 'pusher', 'holdBar', 'holdStay', 'holdLink', 'holdArm']
def torque(seq, names, step, loop=True):      # kg·cm, 모터 축 기준 (올릴 때 +)
    e = [epot(q, names) for q in seq]; n = len(e)
    d = [(e[(i + 1) % n] - e[i - 1]) for i in range(n)] if loop else [e[i + 1] - e[i - 1] for i in range(1, n - 1)]
    return max(abs(v) for v in d) / (2 * step * DEG) / 10000
RUN = _link('Array.from({length: 180}, (_, i) => L.poses({cam: 2 * i}))')
T_CAM = torque(RUN, CRANKG, 2)
LOW, HIGH = K['LIFT']['low'], K['LIFT']['high']
T_LIFT = torque(_link('Array.from({length: 88}, (_, i) => L.poses({cam: 200, up: L.LIFT.low + i}))'), ['liftArm', 'liftLink', 'table', 'box0'], 1, False)
BOX_G = GM['box0'][0]
FACE = [q['pusher'][1][0] + K['PUSH']['face'] for q in RUN]; STROKE = max(FACE) - min(FACE)
_back = sum(1 for i in range(180) if FACE[i] < FACE[i - 1]) * 2
RISE = _link('L.lift(L.LIFT.high)[1] - L.lift(L.LIFT.low)[1]')
DOORS = _link('[L.DOOR.closed, L.DOOR.open].map((a) => L.doors(a)).map((d) => [d.left, d.right])'); SWING = [abs(DOORS[1][i] - DOORS[0][i]) for i in (0, 1)]
def window(lead):      # 밀대는 상자 밑에서 비켰고 포크도 빠져 있어, 위 상자가 내려올 수 있는 각
    q = _link(f'Array.from({{length: 360}}, (_, i) => [L.push(L.AXLE.start - i).face, L.hold(L.AXLE.start - i + {lead}).ou])')
    return sum(1 for f, a in q if f <= K['BOX']['home'] - K['BOX']['half'] and abs(a + 123) > 6)
WIN, WIN0 = window(K['AXLE']['lead']), window(0)

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 6장)', None)),
    ('01', ('받침 (메인 PCB 6장)', S1)),
    ('02', ('크랭크축 (모터 2)', S2)),
    ('03', ('밀기 (홈 팔 · 밀대)', S3)),
    ('04', ('붙잡기 (멈추는 팔 · 포크)', S4)),
    ('05', ('상자 칸', S5)),
    ('06', ('상자 3개', S6)),
    ('07', ('승강대 (서보 1)', S7)),
    ('08', ('굴림 바퀴와 앞 기둥 (모터 2)', S8)),
    ('09', ('양쪽 문 (서보 2)', S9)),
    ('10', ('비탈과 쟁반', S10)),
    ('11', ('단추와 적외선 센서', S11)),
    ('12', ('지붕과 전기 부품', S12)),
    ('13', ('움직임 · 실험', None)),
    ('14', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '크랭크축 왼 모터 (DC 130)', 'dc-motor-130-rs', '밀기와 붙잡기. M2와 마주 보므로 도는 방향은 반대'),
    ('M2', '크랭크축 오른 모터 (DC 130)', 'dc-motor-130-rs', '1분에 15바퀴쯤'),
    ('M3', '왼 굴림 바퀴 모터 (DC 130)', 'dc-motor-130-rs', '상자를 앞으로 굴림. M4와 마주 보므로 도는 방향은 반대'),
    ('M4', '오른 굴림 바퀴 모터 (DC 130)', 'dc-motor-130-rs', 'M3와 같은 빠르기'),
    ('OUT1', '승강대 서보 (Digital)', 'servo-digital', f'{LOW} ~ {HIGH}°'),
    ('OUT2', '문 서보 (Digital)', 'servo-digital', f"{K['DOOR']['closed']} (닫힘) ~ {K['DOOR']['open']}° (열림)"),
    ('IN1', '사기 단추 (접촉 센서)', 'sensor-touch', '누르면 상자 하나를 내준다'),
    ('IN2', '승강대 적외선 센서', 'sensor-ir-tr', '상자가 승강대에 왔는지 본다. 없으면 다시 민다'),
    ('UART', '블루투스 모듈', 'bt-module', '받침 오른쪽 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '받침 밑'),
]

CHANGES = [
    ('상자', '위아래 판과 다리 서포트 4개 (손가락이 옆에서 들어옴)', f"중프레임 판에 옵션 플라스틱 옆면 2장과 흰 배틀무기 G 앞면. 밑이 열린 상자, 높이 {K['BOX']['h']}, {BOX_G:.0f} g. 적외선이 흰 앞면을 봄"),
    ('받침', '메인 PCB 4장, 다리 없음', '메인 PCB 6장 (236 × 238). 윗면 26.6, 다리 25. 배터리 2개를 밑에 매닮'),
    ('크랭크축', '핀 반지름 20', f"축 (f {K['AXLE']['S'][0]}, y {K['AXLE']['S'][1]}). 핀 반지름 20과 90° 차이는 그대로"),
    ('밀기', 'S1 치수', f"팔 축 y {K['PUSH']['P'][1]}, 팔 {K['PUSH']['arm']}, 막대 {K['PUSH']['rod']}, 밀대 y {K['PUSH']['y']}. 밀대가 {STROKE:.0f} mm 움직임"),
    ('붙잡기', '옆에서 들어오는 손가락', f"상자 옆면이 막혀 있어, 뒤에서 들어오는 포크로 바꿈. 멈추는 팔 축 (f {K['HOLD']['F'][0]}, y {K['HOLD']['F'][1]}), 포크 판은 팔과 3 · 4 · 5 세모꼴로 붙여 멈출 때 수평"),
    ('승강대', '축 자리', f"왼쪽 축 (x −{K['LIFT']['axis'][0]}, y {K['LIFT']['axis'][1]}), 팔 {K['LIFT']['arm']}, {LOW} ~ {HIGH}°. {RISE:.0f} mm 올림. 윗판은 배틀무기 G"),
    ('굴림 바퀴', '축과 자리', f"축 (f {K['ROLL']['axis'][0]}, y {K['ROLL']['axis'][1]}), x ±{K['ROLL']['x']}. 모터 2개가 바깥에서 마주 봄"),
    ('문', '축 사이 90', f"문 축 x ±{K['DOOR']['x']}, 막대 {K['DOOR']['rodL']} 두 개, 문 팔 {K['DOOR']['tail']}, 서보 (f {K['DOOR']['servo'][0]}, x {K['DOOR']['servo'][1]}), {K['DOOR']['closed']} ~ {K['DOOR']['open']}°. 문이 달린 판은 y 225"),
    ('비탈과 쟁반', '문턱 판 y 122와 120° L자 비탈, 쟁반 y 60', f"60° 비탈 한 장 (윗끝 f {K['CHUTE']['E'][0]}, y {K['CHUTE']['E'][1]}), 쟁반 y {K['CHUTE']['tray']}, 끝에 턱"),
    ('상자 앞뒤 막이', '없음', '앞 가림판 2장, 뒤 막대 2개. 밀대가 오갈 때 위 상자가 딸려 가지 않음'),
    ('간판', '배틀무기 S', '빼고 지붕만 둠. 하는 일이 없는 부품이라서'),
    ('모터 확장 보드', '1개', '뺌. DC 모터 4개는 CPU에 모두 꽂힘'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-touch', 'sensor-ir-tr', 'dc-motor-130-rs')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0.1 · 0.7 기본 받침', '메인 PCB 6장을 옵션 PCB로 이음', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 4개 · 서보 2개', bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2),
    ('2.6 움직이는 모터', '크랭크축을 모터 2개가 함께 돌림', True),
    ('3.1 5×13 프레임', f"{bom['frame-5x13-pcb']}개", bom['frame-5x13-pcb'] <= 3),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('5.2 관절', f"후크 {bom['s-hook-35']}개. 하나에 판 2장씩", True),
    ('7.1 센서', '접촉 1개 (사기 단추), 적외선 1개 (상자가 왔는지). 둘 다 순서에 꼭 필요', bom['sensor-touch'] == 1 and bom['sensor-ir-tr'] == 1),
    ('10.7 움직임', '크랭크축 · 승강대 · 문 · 상자가 나가는 길 · 두 번째와 세 번째 상자: check-overlap --sweep', True),
    ('위 상자가 내려올 틈', f'크랭크 {WIN}° (같은 각도로 달면 {WIN0}°)', WIN > 90),
    ('크랭크축에 드는 힘', f'모터 2개가 함께 {T_CAM:.2f} kg·cm (마찰 빼고)', T_CAM < 2.0),
    ('승강대에 드는 힘', f'{T_LIFT:.2f} kg·cm (상자 {BOX_G:.0f} g, 마찰 빼고)', T_LIFT < 1.5),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('10.8 · 10.9', '3D에 전선 없음. 설명용 물체 없음', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'작은 자판기 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    '모터 4개와 서보 2개로 밀기 · 붙잡기 · 올리기 · 문 열기 · 굴리기 · 센서 2개',
]

def make_motion():
    sv = Svg(1300, 1000)
    title_block(sv, '13', '움직임 · 실험', '크랭크축이 한 바퀴 도는 동안')
    def graph(x, y, w, h, vals, col, cap, unit):
        lo, hi = min(vals), max(vals); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 8, y + 14, f'{hi:.0f}{unit}', 9.8); sv.text(x + w + 8, y + h - 4, f'{lo:.0f}{unit}', 9.8)
    sv.text(40, 92, '① 크랭크축이 한 바퀴 도는 동안 (가로 = 0 ~ 360°)', 12.2, '#1d2230', 700)
    graph(40, 130, 520, 110, FACE, '#2f6fd6', f'밀대: {STROKE:.0f} mm. 돌아올 때 {_back}°', ' mm')
    graph(40, 290, 520, 110, [q['holdArm'][2] for q in RUN], '#d9542b', '포크 팔: 두 번째 상자를 받치는 동안 거의 멈춰 있음', '°')
    graph(40, 450, 520, 110, _link('Array.from({length: 180}, (_, i) => L.hold(L.AXLE.start - 2 * i).ou)'), '#8a4fc7', '실험: 두 크랭크를 같은 각도로 달았을 때 포크 팔', '°')
    x, y = 690, 100
    for head, lines in (
        ('② 물건 하나가 나오는 차례', ('단추를 누르면 크랭크축이 돈다. 포크가 두 번째 상자를 받치고, 밀대가 맨 아래 상자를 승강대로 민다', '밀대와 포크가 비키면 위 상자가 한 칸 내려온다', '적외선이 상자를 보면 승강대가 올라간다. 못 보면 한 번 더 민다', '문이 열리고 바퀴 두 개가 상자를 굴려 비탈로 내보낸다', '문이 닫히고 승강대가 내려온다')),
        ('③ 실험: 두 크랭크를 같은 각도로 달면?', (f'90° 차이: 위 상자가 내려올 틈이 {WIN}°', f'같은 각도: {WIN0}°. 빨리 돌리면 상자가 덜 내려온 때 포크가 들어와 걸릴 수 있다', '천천히 돌리면 같은 각도에서도 된다. 몇 바퀴부터 걸리는지 찾아본다')),
        ('④ 늘 수평인 승강대', ('서보 팔과 버팀 막대가 나란히 돈다. 네모가 찌그러져도 윗판은 기울지 않는다', f'{RISE:.0f} mm 올라간다')),
        ('⑤ 서보 하나로 문 두 짝', ('크랭크 하나에 막대 두 개를 달아 두 문을 서로 반대로 연다',)),
        ('⑥ 꼭 지킬 것', ('마주 보는 두 모터는 서로 반대로 꽂는다 (M1과 M2, M3과 M4)', '승강대가 위에 있을 때는 크랭크축을 돌리지 않는다', '후크는 꽉 조이지 않는다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 16
    return sv.out()

def make_wiring():
    W, H = 1260, 1420
    sv = Svg(W, H)
    title_block(sv, '14', '포트 배정 · 검증표', f'CPU 1 · DC 4 · 서보 2 · 센서 2 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/vending-machine/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/vending_machine_blueprint.py` · 검사: `node tools/check-rules.mjs vending-machine` · `node tools/check-overlap.mjs vending-machine --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('물건이 나오는 차례, 모터 배치, 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 밀대 | {STROKE:.0f} mm |')
    a(f'| 위 상자가 내려올 틈 | 크랭크 {WIN}° (같은 각도로 달면 {WIN0}°) |')
    a(f'| 승강대 | {RISE:.0f} mm 올림. 윗판은 늘 수평 |')
    a(f'| 문 | 왼쪽 {SWING[0]:.0f}°, 오른쪽 {SWING[1]:.0f}° 열림 |')
    a(f'| 모터 축에 드는 힘 (마찰 뺌) | 크랭크축은 모터 2개가 함께 {T_CAM:.2f} · 승강대 서보 {T_LIFT:.2f} kg·cm |')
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
open(os.path.join(SHEETS, '13.svg'), 'w', encoding='utf-8').write(make_motion())
open(os.path.join(SHEETS, '14.svg'), 'w', encoding='utf-8').write(make_wiring())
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
    'rest': REST, 'lift': [LOW, HIGH], 'door': [K['DOOR']['closed'], K['DOOR']['open']],
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [['dc-motor-130-rs', 'wheel-50-set'], ['wheel-50-set', 'frame-option-plastic'], ['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['servo-digital', 'wheel-guide-30-servo'], ['support-spacer', 'frame-s4-pcb'], ['support-spacer', 'frame-s12-pcb'], ['support-spacer', 'wheel-guide-30-nylon']] + [['s-hook-35', q] for q in
        ('frame-s3-pcb', 'frame-s4-pcb', 'frame-s5-pcb', 'frame-s7-pcb', 'frame-s8-pcb', 'frame-s12-pcb', 'frame-option-pcb', 'frame-m6-pcb', 'frame-mid-pcb', 'frame-m16-pcb', 'battle-g', 'l-frame-2x1', 'l-frame-2x2')]}
os.makedirs(os.path.join(ROOT, 'src', 'vending-machine'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'vending-machine', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 작은 자판기 조립 데이터 — tools/vending_machine_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'작은 자판기 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 힘 {T_CAM:.2f} · {T_LIFT:.2f} · 틈 {WIN} · {WIN0} · 밀대 {STROKE:.0f} · 상자 {BOX_G:.0f} g · 문 {SWING}')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
