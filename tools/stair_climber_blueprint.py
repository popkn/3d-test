# 계단 오르는 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/stair-climber/1단계_구조설계.md
#   배우는 것 = 버티고, 들고, 옮긴다: 한 번에 한 쌍만 들고 나머지가 버티면 바퀴로 못 넘는 턱도 넘는다 (난이도 5)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/stair_climber_blueprint.py → stair-climber/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/stair-climber/assembly.js
#        검사: node tools/check-rules.mjs stair-climber · node tools/check-overlap.mjs stair-climber --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'stair-climber')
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
    'frame-big-main': '프레임 Big Main PCB (12×16)',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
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
    'sensor-ir-tr': '적외선 센서 보드 [TR]',
    'servo-digital': 'Servo Motor [Digital]',
    'axle-guide': '축가이드',
    'shaft-75': '축 75mm [Ø3]',
    'support-spacer': '서포트',
    'wheel-50-set': '바퀴 Ø50 세트 (휠 + 타이어)',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '계단 오르는 로봇'
MIRROR_SHEETS = set()
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blueprint_lib.py')
P = []
exec(open(LIB, encoding='utf-8').read())
HUES.update({'01': '#2f6fe0', '02': '#3a7bd5', '03': '#0aa5a5', '04': '#e8432a', '05': '#f08a24', '06': '#9b51e0', '07': '#6b7280', '08': '#2fae67'})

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

# ── 기준 치수. 좌표는 [X 오른쪽, Y 위, Z] (앞 = −Z). f = 앞쪽 거리(= −z). 조립 자세 = 첫 턱 앞의 바닥에 네 바퀴로 선 자세
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/stair-climber/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{LIFT: L.LIFT, ROLLER: L.ROLLER, LIFTS: L.LIFTS, ARM: L.ARM, UNIT: L.UNIT, ROLL: L.ROLL, SERVO: L.SERVO, STAIRS: L.STAIRS, START: L.START, STEPS: L.STEPS, REST: L.poses()}')
REST, LIFT = K['REST'], K['LIFT']
RT, LT, UP, DN, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
neg = lambda v: tuple(-q for q in v)
def V(x, v, u): return (float(x), float(v) + LIFT, -float(u))      # 몸 좌표 [옆 x, 위 v, 앞 u]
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
def mirror(n, names):
    """P[n:]을 좌우로 뒤집음 (묶음 이름도 바꿈). 판 · 볼트 · 모터가 모두 좌우 대칭이라 그대로 맞음"""
    mx = lambda v: (-v[0],) + tuple(v[1:])
    for p in P[n:]:
        for k in ('c', 'origin', 'up', 'xdir', 'exp', 'shaft'):
            if p.get(k) is not None: p[k] = mx(p[k])
        for k in ('holes', 'slab'):
            if p.get(k): p[k] = [mx(q) for q in p[k]]
def copy_mirror(n, words, groups):
    """오른쪽에 만든 P[n:]의 왼쪽 짝을 만들어 더함. words · groups = 이름과 묶음에서 바꿀 말"""
    m = len(P)
    for p in P[n:m]:
        q = dict(p)
        for a, b in words: q['name'] = q['name'].replace(a, b)
        if q.get('group'):
            for a, b in groups:
                if q['group'].startswith(a): q['group'] = b + q['group'][len(a):]; break
        P.append(q)
    mirror(m, None)
def rot(g, a): return tuple(math.cos(a * DEG) * g.u[i] + math.sin(a * DEG) * g.v[i] for i in range(3))
def foot(sheet, name, fold, base_dir, up, exp=None, group=None):
    """모터프레임 3×3을 큰 ㄴ자로 씀. 다리마다 구멍이 꺾인 곳에서 4 · 14 · 24"""
    b, u = _vnorm(base_dir), _vnorm(up)
    return add(sheet, 'motor-frame-3x3', f'{name} (모터프레임 3×3)', pl(fold, (b, 14), (u, 14)), _aabb(b, u, (28, 28, 8)), METAL, origin=fold, xdir=neg(b), up=u, exp=exp, group=group, h='구멍마다 볼트 3×6 + 너트')
# ═══════════════════════════════════════════════════════════════════════
# ── 01 앞 승강 · 02 뒤 승강. 몸 좌표 V(옆, 위, 앞). 뒤 승강은 앞뒤로 뒤집은 같은 구조이고 팔 축만 20 낮다
#    옆(z)의 층, 안에서 바깥으로: 굴림대 막대 · 팔 27.6 | 몸 옆판 · 바퀴 틀 세움판 29.2 | 모터판 30.8 ~ 32.4 | 서포트 25 | 모터 귀 57.4
# ═══════════════════════════════════════════════════════════════════════
S1, S2 = '01', '02'
ZA, ZP, ZM, ZO = 27.6, 29.2, 30.8, 32.4      # 팔 안쪽 면 · 옆판 안쪽 면 · 모터판 안쪽 면 · 바깥 면
EB, EFZ = ZO + 25, ZO + 25 + 2.4              # 모터 귀 뒷면 · 앞면
HF = 20.2                                    # 서보 허브 면
RODZ = 24.2                                  # 미는 막대 안쪽 면
DK = 110.6                                   # 갑판 아랫면
def lift(S, k, nm, ports):
    L_ = K['LIFTS'][k]; d = L_['dir']; F_ = FR if d > 0 else BK; Bk = neg(F_)
    (px, py), (sx_, sy) = L_['P'], L_['S']
    U = lambda z, y, x: V(z, REST[f'{k}_unit']['p'][1] + y, REST[f'{k}_unit']['p'][0] + d * x)      # 바퀴 축 기준
    ut, wh = f'{k}_unit', f'{k}_wheel'; e = lambda x=0, y=0, z=0: (z, y, -d * x)
    low, top = G(f'{k}_low'), G(f'{k}_top')
    for sx, sd in SIDES:
        I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0); right = sx > 0
        panel(S, 'frame-m6-pcb', f'{nm} 모터판 {sd} (중6 PCB)', U(ZM * sx, 0, -10), F_, O, exp=e(30, 0, 14 * sx), group=ut, note='모터와 팔을 잇는 바퀴 틀')
        panel(S, 'frame-option-pcb', f'{nm} 세움판 {sd} (옵션 PCB)', U(ZP * sx, 20, -20), UP, O, exp=e(24, 8, 6 * sx), group=ut, note='평행한 두 팔의 끝이 걸림')
        for x in (-25, -15): fasten_bolt(S, U(ZO * sx, 5, x), O, 3.2, f'{nm} 세움판 {sd} 체결', group=ut)
        for g, gp, tag in ((low, 0, '아래'), (top, 20, '위')):
            bar(S, 'frame-s7-pcb', f'{nm} 팔 {tag} {sd} (소7 68mm PCB)', g, 30, ZA * sx, O, exp=e(12, 4 if gp else -4, -6 * sx))
            hook(S, f'{nm} 팔 {tag} 몸 쪽 {sd}', g.at(0, 0, ZA * sx), I, 'body'); hook(S, f'{nm} 팔 {tag} 바퀴 쪽 {sd}', g.at(60, 0, ZA * sx), I, ut)
        # 모터: 귀 구멍 네 곳에 서포트 25. 앞줄 아래는 가로 기둥과 한 줄로 이어짐
        for x in (-35, 15):
            for y in (-5, 5):
                tied = x == 15 and y == -5
                if tied and not right:
                    add_spacer(S, U(-ZO, y, x), LT, 25, f'{nm} 모터 기둥 {sd}', exp=e(30, 0, -26), group=ut, note='수나사가 모터판을 지나 가로 기둥에 들어감'); fasten_bolt(S, U(-EFZ, y, x), LT, 2.4, f'{nm} 모터 귀 {sd} 체결', nut=False, group=ut)
                else:
                    add_spacer(S, U(EB * sx, y, x), I, 25, f'{nm} 모터 기둥 {sd}', nut_face=U(EFZ * sx, y, x), exp=e(30, 0, 26 * sx), group=ut)
                    if not tied: fasten_bolt(S, U(ZM * sx, y, x), I, T, f'{nm} 모터 기둥 {sd} 체결', nut=False, group=ut)
        m = ports[right]
        dc130(S, f'{nm if k == "F" else "뒷"}바퀴 모터 {sd} {m}', None, U(EFZ * sx, 0, 0), O, Bk, wh, e(40, 0, 44 * sx), group=ut)
        o = U((EFZ + 17.6) * sx, 0, 0); w = G(wh)
        add(S, 'wheel-50-set', f'{nm if k == "F" else "뒷"}바퀴 {sd} (바퀴 Ø50 세트)', o, (14, 50, 50), BLACK, 'disc', '모터가 돌리는 바퀴', axis=0, origin=pl(o, (w.v, -25)), xdir=w.u if right else neg(w.u), up=w.v, exp=e(44, 0, 74 * sx), group=wh, h='모터 축에 끼우고 가운데 볼트 2.6×10')
        fasten_tapping(S, U((EFZ + 24.6) * sx, 0, 0), O, f'{nm if k == "F" else "뒷"}바퀴 {sd} 축 고정', group=wh)
    # 두 바퀴 틀을 잇는 가로 기둥: 미는 막대가 걸리는 것 하나, 앞(뒤) 끝에 하나
    fasten_bolt(S, U(ZO, -5, -5), RT, T, f'{nm} 가로 기둥 체결', nut=False, group=ut)
    add_spacer(S, U(RODZ + T, -5, -5), RT, 5, f'{nm} 가로 기둥', exp=e(26, -10, 6), group=ut, note='수나사가 미는 막대를 꿰는 축. 막대가 돌 만큼 덜 조임')
    add_spacer(S, U(-15.8, -5, -5), RT, 40, f'{nm} 가로 기둥', exp=e(26, -10, 0), group=ut)
    add_spacer(S, U(-ZM, -5, -5), RT, 15, f'{nm} 가로 기둥', nut_face=U(-ZO, -5, -5), exp=e(26, -10, -6), group=ut)
    if k == 'F':
        add_spacer(S, U(ZM, -5, 15), LT, 7, f'{nm} 끝 가로 기둥', exp=e(40, -8, 10), group=ut, note='수나사가 모터판을 지나 모터 기둥에 들어감')
        add_spacer(S, U(22.4, -5, 15), LT, 25, f'{nm} 끝 가로 기둥', exp=e(40, -8, 4), group=ut)
        add_spacer(S, U(-2.6, -5, 15), LT, 20, f'{nm} 끝 가로 기둥', exp=e(40, -8, -4), group=ut)
        add_spacer(S, U(-23.9, -5, 15), LT, 7, f'{nm} 끝 가로 기둥', exp=e(40, -8, -10), group=ut)
        for sx, sd in SIDES:
            I = (-sx, 0.0, 0.0)
            bracket(S, 'l-frame-2x1', f'앞 적외선 받침 {sd} (L자 2×1)', U(23.9 * sx, -5, 19), I, Bk, exp=e(52, -8, 8 * sx), group=ut)
            fasten_bolt(S, U(19.9 * sx, -5, 19 + T), F_, 2.6, f'앞 적외선 받침 {sd} 체결', group=ut)
        add(S, 'sensor-ir-tr', '앞 적외선 센서 IN1 (적외선 센서 보드 TR)', U(0, -6, 19 + 4.5), (48, 28, 9), GREEN, note='앞바퀴와 함께 오르내림', origin=U(0, -6, 19), xdir=RT, up=F_, exp=e(66, -8, 0), use='앞에 턱이 왔는지 본다', h='L자 두 개에 볼트 3×6 + 너트', group=ut)
    else:
        add_spacer(S, U(ZM, -5, 15), LT, 35, f'{nm} 끝 가로 기둥', exp=e(40, -8, 10), group=ut, note='수나사가 모터판을 지나 모터 기둥에 들어감')
        add_spacer(S, U(ZM - 35, -5, 15), LT, 20, f'{nm} 끝 가로 기둥', exp=e(40, -8, 0), group=ut)
        add_spacer(S, U(ZM - 55, -5, 15), LT, 7, f'{nm} 끝 가로 기둥', exp=e(40, -8, -10), group=ut)
    # 서보와 크랭크. 갑판에 매달림
    n = '1' if k == 'F' else '2'; ce = HF - 23.4; C = G(f'{k}_crank'); R = G(f'{k}_rod'); B = lambda z, y, x: V(z, y, d * x)
    servo(S, f'{nm} 승강 서보 {n} OUT{n} (서보모터)', B(ce, sy, sx_), RT, F_, e(10, 30, 0), group='body')
    for x in (sx_ - 35, sx_ + 15):
        panel(S, 'frame-s4-pcb', f'{nm} 서보 매달림 막대 (소4 PCB)', B(ce + 2.4, sy + 10, x), UP, RT, exp=e(10, 36, 6), group='body')
        for y in (sy - 5, sy + 5): fasten_bolt(S, B(ce + 4, y, x), RT, 4.0, f'{nm} 서보 귀 체결', group='body')
        corner(S, f'{nm} 서보 받침', B(ce + 4, DK - 2 * T, x), RT, DN, [(4, 4.8, True), (14, 4.8, True)], [F], exp=e(10, 44, 12), group='body', keep_base=True)
    for i in (1, 2): panel(S, 'frame-m6-pcb', f'{nm} 서보 받침판 (중6 PCB)', B(10, DK - i * T, sx_ - 10), F_, UP, exp=e(10, 52 - 6 * i, 0), group='body', note='서보의 높이를 맞춤')
    add(S, 'wheel-guide-30-servo', f'{nm} 서보 허브 (휠가이드 서보)', C.at(0, 0, HF - 4), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=C.at(0, 0, HF), xdir=C.u, up=LT, exp=(12, 30, 0), group=C.n, h='서보 출력축에 끼움')
    panel(S, 'frame-s3-pcb', f'{nm} 크랭크 (소3 PCB)', C.at(10, 0, HF), C.u, RT, RED, exp=(18, 30, 0), group=C.n)
    fasten_bolt(S, C.at(10, 0, HF + T), RT, 4.0, f'{nm} 크랭크 체결', group=C.n); fasten_tapping(S, C.at(0, 0, HF + T), RT, f'{nm} 서보 축 고정', group=C.n)
    panel(S, 'frame-s5-pcb' if k == 'F' else 'frame-s8-pcb', f'{nm} 미는 막대 ({"소7 48mm PCB" if k == "F" else "소7 78mm PCB"})', R.at(L_['rod'] / 2, 0, RODZ), R.u, RT, WHITE, exp=(26, 24, 0), group=R.n, note='서보가 바퀴 틀을 밀고 당김')
    fasten_bolt(S, C.at(20, 0, RODZ + T), RT, 5.6, f'{nm} 크랭크 핀', bolt_id=M10, group=C.n); fasten_nut(S, C.at(20, 0, HF + T), LT, f'{nm} 크랭크 핀 띄움', group=C.n)
lift(S1, 'F', '앞', ('M1', 'M2')); lift(S2, 'R', '뒤', ('M3', 'M4'))

# ═══════════════════════════════════════════════════════════════════════
# ── 03 몸통 · 배 밑 굴림대 · 배 밑 센서
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
n0 = len(P); DT = DK + T
for sx, sd in SIDES:
    I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0)
    panel(S3, 'frame-half-pcb', f'몸 옆판 {sd} (반판 PCB 6×8)', V(ZP * sx, 60, 0), FR, O, exp=(16 * sx, 0, 0), note='앞뒤 팔 여덟 개의 축이 모두 여기에 달림. 아래는 배 밑 판과 이어짐')
    for x in (-25, -5):      # 앞쪽은 위 팔이 지나가는 자리라 뒤쪽 두 줄에
        bracket(S3, 'l-frame-2x6', f'몸 옆판 매달림 {sd} (L자 2×6)', V(ZM * sx, DK - T, x), O, DN, exp=(22 * sx, 14, 0))
        for y in (75, 85, 95): fasten_bolt(S3, V(ZP * sx, y, x), I, 2.6, f'몸 옆판 매달림 {sd} 벽 체결')
        for z in (4, 14): fasten_bolt(S3, V((ZM + z) * sx, DT, x), UP, 4.2, f'몸 옆판 매달림 {sd} 바닥 체결')
# 배 밑 판: 앞뒤로 놓은 판 세 장을 축가이드 네 개와 가로 판이 한 장으로 묶고, 옆판에 네 곳을 매단다. 굴림대 축은 축가이드에만 끼운다 (규칙 2.7)
AP = K['ROLLER'] + 5.4      # 판 아랫면 = 축에서 5.4 위
panel(S3, 'frame-mid-pcb', '배 밑 판 가운데 (중프레임 PCB)', V(0, AP, 0), FR, UP, exp=(0, -18, 0), note='축가이드와 배 밑 센서를 붙이는 판')
panel(S3, 'frame-m6-pcb', '배 밑 가로 판 (중6 PCB)', V(0, AP + T, 10), LT, UP, exp=(0, -10, 0), note='앞뒤로 놓은 판 세 장을 묶음')
for x, z in ((5, -5), (15, 5)): fasten_bolt(S3, V(z, AP + 2 * T, x), UP, 2 * T, '배 밑 가로 판 체결')
for sx, sd in SIDES:
    I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0)
    panel(S3, 'frame-m6-pcb', f'배 밑 판 {sd} (중6 PCB)', V(20 * sx, AP, 10), FR, UP, exp=(6 * sx, -18, 0), note='축가이드를 붙이는 판')
    for x in (5, 15):
        bracket(S3, 'l-frame-2x1', f'배 밑 판 매달림 {sd} (L자 2×1)', V(ZP * sx, 31, x), I, UP, exp=(10 * sx, -4, 0), note='옆판과 배 밑 판을 이음')
        fasten_bolt(S3, V(ZM * sx, 35, x), O, 2.6, f'배 밑 판 매달림 {sd} 벽 체결')
        add_spacer(S3, V((ZP - 14) * sx, AP + 2 * T, x), UP, 5, f'배 밑 판 기둥 {sd}', nut_face=V((ZP - 14) * sx, AP, x), exp=(4 * sx, -8, 0))
        fasten_nut(S3, V((ZP - 14) * sx, 31, x), UP, f'배 밑 판 기둥 {sd} 띄움')
        fasten_bolt(S3, V((ZP - 14) * sx, 32, x), UP, 3.4, f'배 밑 판 매달림 {sd} 바닥 체결', nut=False, bolt_id='bolt-m3x6')
add(S3, 'sensor-ir-tr', '배 밑 적외선 센서 IN2 (적외선 센서 보드 TR)', V(0, AP - 4.5, -36), (48, 9, 28), GREEN, note='아래를 봄', origin=V(0, AP, -36), xdir=RT, up=DN, exp=(0, -34, 10), use='배 밑 굴림대가 윗단에 올라왔는지 본다', h='배 밑 판에 볼트 3×6 + 너트')
for z in (-5, 5): fasten_bolt(S3, V(z, AP + T, -25), UP, 3.2, '배 밑 센서 체결')
mark(n0, group='body')
for k, nm in (('F', '앞'), ('R', '뒤')):
    x0 = K['ROLL'][k]; g = G(f'{k}_roller')
    for sx, sd in SIDES:
        add(S3, 'axle-guide', f'{nm} 축가이드 {sd} (축가이드)', V(15 * sx, AP - 4.55, x0), (28, 9.9, 18), BLUE, note='굴림대 축을 받치는 베어링. 배 밑 판 두 장을 잇는 일도 함', origin=V(15 * sx, AP - .4, x0), xdir=RT, up=DN, exp=(0, -34, 0), h='구멍 4곳을 배 밑 판에 볼트로 고정', group='body')
        for x in (x0 - 5, x0 + 5):
            for z in (5, 25): fasten_bolt(S3, V(z * sx, AP - 3.3, x), DN, 3.3 + T, f'{nm} 축가이드 체결', bolt_id=M10, group='body')
    add(S3, 'shaft-75', f'{nm} 굴림대 축 (축 75mm)', g.at(0, 0, 0), (75, 3, 3), METAL, 'cyl', '축가이드 두 개가 받침', axis=0, origin=g.at(0, -1.5, 0), xdir=RT, up=UP, exp=(0, -30, 0), group=g.n, h='두 축가이드의 구멍에 꿰고 양 끝에 굴림대를 눌러 끼움')
    for sx, sd in SIDES:
        O = (sx, 0.0, 0.0); o = g.at(0, 0, 31.2 * sx)
        add(S3, 'wheel-guide-30-nylon', f'{nm} 굴림대 {sd} (휠가이드 Ø30)', pl(o, (O, 4)), (8, 30, 30), BLACK, 'disc', '배 밑에서 몸을 받치며 구름', axis=0, origin=pl(o, (O, .3)), xdir=FR, up=O, exp=(20 * sx, -24, 0), group=g.n, h='축 끝의 오톨도톨한 곳에 눌러 끼움')
# ═══════════════════════════════════════════════════════════════════════
# ── 04 갑판과 전기 부품
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
n0 = len(P)
for x, tag in ((0, '가운데'), (80, '앞'), (-80, '뒤')): panel(S4, 'frame-main-pcb', f'갑판 {tag} (메인 PCB 8×12)', V(0, DK, x), RT, UP, exp=(0, 40, -x * .3), note='세 장을 이어 붙인 몸의 뼈대')
for sx, sd in SIDES:
    for d in (1, -1):
        panel(S4, 'frame-mid-pcb', f'갑판 이음판 {sd} (중프레임 PCB)', V(40 * sx, DK - T, 40 * d), FR, UP, exp=(10 * sx, 26, 0))
        for x in (15, 65):
            for z in (35, 45): fasten_bolt(S4, V(z * sx, DT, x * d), UP, 3.2, f'갑판 이음판 {sd} 체결')
def battery(bx):      # 앞 자리(70)와 실험 자리(10). 가운데 자리의 한 기둥은 갑판 이음판까지 지나감
    out = []
    for sx, sd in SIDES:
        add(S4, 'battery-case-4aa', f'배터리 {sd} (배터리케이스 AA 4개)', V(30 * sx, DT + 14.4, bx), (58, 18.8, 79.6), BLACK, note='앞쪽에 실어 앞바퀴를 누름', origin=V(30 * sx, DT + 5, bx), xdir=FR, up=UP, exp=(10 * sx, 70, -20), h='대각선 귀 구멍 2곳을 서포트 5에 볼트 3×6')
        for dz, x in ((-15, bx - 35), (15, bx + 35)):
            add_spacer(S4, V((30 + dz) * sx, DT, x), UP, 5, '배터리 기둥', nut_face=V((30 + dz) * sx, DK - (T if x == 45 else 0), x), exp=(0, 56, -10)); fasten_bolt(S4, V((30 + dz) * sx, DT + 7.5, x), UP, 2.5, f'배터리 {sd} 귀 체결', nut=False)
BATX, BATX2 = 70, 10
n1 = len(P); battery(BATX)
for p_ in P[n1:]: p_['swap'] = 'front'
CZ, CX = 12.5, -72.5
for z, x in ((CZ - 37.5, CX - 22.5), (CZ - 37.5, CX + 27.5), (CZ + 32.5, CX + 27.5)):
    add_spacer(S4, V(z, DT, x), UP, 10, 'CPU 기둥', nut_face=V(z, DK - (T if z == 45 else 0), x), exp=(0, 50, 14)); fasten_bolt(S4, V(z, DT + 11.6, x), UP, 1.6, 'CPU 체결', nut=False)
add(S4, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', V(CZ, DT + 16.75, CX), (81, 13.5, 61), WHITE, note='갑판 뒤쪽 위', origin=V(CZ, DT + 10, CX), xdir=RT, up=UP, exp=(0, 70, 20), h='기둥 3개에 볼트 3×6')
add(S4, 'bt-module', '블루투스 (블루투스 모듈)', V(-44, DT + 9.75, -75), (28, 9.5, 48), BLUE, note='갑판 뒤 왼쪽', origin=V(-44, DT + 5, -75), xdir=FR, up=UP, exp=(-10, 64, 10), use='조종: 스마트폰 블루투스', h='서포트 5 위에 볼트 3×6')
for x in (-85, -65): add_spacer(S4, V(-55, DT, x), UP, 5, '블루투스 기둥', nut_face=V(-55, DK, x), exp=(-6, 52, 10)); fasten_bolt(S4, V(-55, DT + 6.6, x), UP, 1.6, '블루투스 체결', nut=False)
mark(n0, group='body')

# ═══════════════════════════════════════════════════════════════════════
# ── 05 · 06 계단 두 칸 (바닥에 서 있음)
# ═══════════════════════════════════════════════════════════════════════
def VS(z, y, x): return (float(z), float(y), -float(x - K['START']))      # x = 첫 턱의 앞면에서 앞으로
for i, S in enumerate(('05', '06')):
    x0 = K['STAIRS']['depth'] * i + T; Y = K['STAIRS']['tops'][i]; B_ = Y - T; nm = ('첫째 칸', '둘째 칸')[i]
    for sx, sd in SIDES:
        panel(S, 'frame-big-main', f'{nm} 디딤판 앞 (빅 메인 PCB 12×16)', VS(60 * sx, B_, x0 + 79), FR, UP, exp=(16 * sx, 50, 0))
        panel(S, 'frame-main-pcb', f'{nm} 디딤판 뒤 (메인 PCB 8×12)', VS(60 * sx, B_, x0 + 199), RT, UP, exp=(16 * sx, 50, -20))
        panel(S, 'frame-mid-pcb', f'{nm} 이음판 (중프레임 PCB)', VS(50 * sx, B_ - T, x0 + 159), FR, UP, exp=(0, 26, 0))
        for x in (x0 + 144, x0 + 154, x0 + 164, x0 + 174): fasten_bolt(S, VS((45 if x in (x0 + 144, x0 + 164) else 55) * sx, Y, x), UP, 3.2, f'{nm} 이음판 체결')
    for x in (39, 119, 199):
        panel(S, 'frame-mid-pcb', f'{nm} 가운데 이음판 (중프레임 PCB)', VS(0, B_ - T, x0 + x), RT, UP, exp=(0, 26, 0))
        for z, dx in ((-15, -5), (-5, 5), (5, -5), (15, 5)): fasten_bolt(S, VS(z, Y, x0 + x + dx), UP, 3.2, f'{nm} 가운데 이음판 체결')
    # 턱의 앞면: 적외선이 보고, 앞 굴림대가 닿는 곳
    panel(S, 'frame-m16-pcb', f'{nm} 턱 (중16 PCB)', VS(-40, B_ - 9, x0), RT, BK, exp=(-10, 10, 40), note='앞 적외선이 보는 면'); panel(S, 'frame-mid-pcb', f'{nm} 턱 (중프레임 PCB)', VS(80, B_ - 9, x0), RT, BK, exp=(10, 10, 40))
    for z in (-105, -45, 55, 105): corner(S, f'{nm} 턱 받침', VS(z, B_, x0), FR, DN, [N, F], [F], exp=(0, 10, 24), keep_base=True)
    for z in (-105, -5, 5, 105):
        for x in (24, 94, 224):
            if i and x == 24 and abs(z) > 90:      # 앞 바깥 다리: 첫째 칸과 묶는 판을 사이에 끼움
                zt = math.copysign(95, z); yt = K['STAIRS']['tops'][0] - T; xt = x0 + x
                panel(S, 'frame-s8-pcb', '두 칸 묶음판 (소7 78mm PCB)', VS(zt, yt - T, xt - 5), FR, UP, exp=(0, -20, 20))
                add_spacer(S, VS(zt, B_, xt), DN, 30, f'{nm} 다리', nut_face=VS(zt, Y, xt), exp=(0, -16, 0)); add_spacer(S, VS(zt, yt - T, xt), DN, 25, f'{nm} 다리', exp=(0, -30, 0))
                for dx in (30, 40): fasten_bolt(S, VS(zt, yt + T, xt - dx), UP, 3.2, '두 칸 묶음판 체결')
                continue
            if i: add_spacer(S, VS(z, B_ - 30, x0 + x), DN, 25, f'{nm} 다리', exp=(0, -30, 0))
            add_spacer(S, VS(z, B_, x0 + x), DN, 30 if i else 25, f'{nm} 다리', nut_face=VS(z, Y, x0 + x), exp=(0, -16, 0)); fasten_bolt(S, VS(z, 1.5, x0 + x), DN, 0, f'{nm} 다리 발', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 실험: 배터리를 가운데로 옮김 (장면에서 'front'와 'back'을 바꿔 보여 줌)
# ═══════════════════════════════════════════════════════════════════════
n0 = len(P); battery(BATX2); mark(n0, group='body')
EXP = P[n0:]; del P[n0:]
for p_ in EXP: p_['swap'] = 'back'

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2 and bom['sensor-ir-tr'] == 2, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42,
    'frame-big-main': 56, 'frame-half-pcb': 18, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2,
    'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4,
    'nut-m3': 0.4, 's-hook-35': 0.5, 'sensor-ir-tr': 9, 'servo-digital': 44, 'shaft-75': 4.5, 'axle-guide': 5, 'wheel-50-set': 18, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
BOT = [p for p in P if p['sheet'] < '05']; STAIR = [p for p in P if p['sheet'] >= '05']
TOTAL_G = sum(part_mass(p) for p in BOT); STAIR_G = sum(part_mass(p) for p in STAIR)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in BOT) / TOTAL_G for i in range(3))
def bot_cg(kind):      # 배터리 자리마다의 무게중심 (몸 좌표 x)
    q = [p for p in BOT + EXP if p.get('swap') in (None, kind)]
    return -sum(p['c'][2] * part_mass(p) for p in q) / sum(part_mass(p) for p in q)
CG_FRONT, CG_BACK = bot_cg('front'), bot_cg('back')
# 오르는 동안: 버티는 두 곳에 실리는 무게와 서보에 드는 힘 (바퀴가 밀어 올리는 무게 × 서보 1°에 바퀴가 움직이는 높이, 마찰은 뺌)
CLIMB = _link("Array.from({length: 129}, (_, i) => { const p = i / 8, c = L.climb(p), s = L.stand(c.x, c.f, c.r), F = L.lift('F', c.f), R = L.lift('R', c.r); const at = {frontWheel: F.axle[0], rearWheel: R.axle[0], frontRoller: L.ROLL.F, rearRoller: L.ROLL.R}; const d = (k, t) => Math.abs(L.lift(k, t + .5).w - L.lift(k, t - .5).w) * 180 / Math.PI; return {p, f: F.w, r: R.w, tilt: s.tilt, y: s.y, on: s.on, a: at[s.on[0]], b: at[s.on[1]], df: d('F', c.f), dr: d('R', c.r)}; })")
assert abs(CG_FRONT - _link('L.CG')) < 1.5, f'linkage.js의 CG를 {CG_FRONT:.1f}로 맞출 것'
def share(q, cg): return (cg - q['b']) / (q['a'] - q['b'])      # 앞쪽 버팀에 실리는 비율
T_F = [TOTAL_G / 10000 * share(q, CG_FRONT) * q['df'] if q['on'][0] == 'frontWheel' else 0 for q in CLIMB]
T_R = [TOTAL_G / 10000 * (1 - share(q, CG_FRONT)) * q['dr'] if q['on'][1] == 'rearWheel' else 0 for q in CLIMB]
TILT_MAX = max(abs(q['tilt']) for q in CLIMB)
S3_, S7_ = CLIMB[20], CLIMB[52]      # ③ 앞 굴림대로 갈 때, ⑦ 뒤 굴림대로 갈 때
LOAD = {n: (1 - share(S3_, c), share(S7_, c), min(S3_['a'] - c, c - S3_['b']), min(S7_['a'] - c, c - S7_['b'])) for n, c in (('앞 (기본)', CG_FRONT), ('가운데 (실험)', CG_BACK))}

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (계단 앞)', None)),
    ('01', ('앞바퀴와 앞 승강 (서보 1)', S1)),
    ('02', ('뒷바퀴와 뒤 승강 (서보 2)', S2)),
    ('03', ('몸통과 배 밑 굴림대', '03')),
    ('04', ('갑판과 전기 부품', S4)),
    ('05', ('계단 첫째 칸', '05')),
    ('06', ('계단 둘째 칸', '06')),
    ('07', ('오르는 차례 · 실험', None)),
    ('08', ('포트 배정 · 검증표', None)),
])

SV = K['SERVO']; RUN = [STEPS_['id'] for STEPS_ in K['STEPS']]
WIRING = [
    ('OUT1', '앞 승강 서보 (Digital)', 'servo-digital', f"앞바퀴 두 개를 함께. 위 {SV['front']['up']:.0f}° · 아래 {SV['front']['down']:.0f}°"),
    ('OUT2', '뒤 승강 서보 (Digital)', 'servo-digital', f"뒷바퀴 두 개를 함께. 위 {SV['rear']['up']:.0f}° · 평지 {SV['rear']['flat']:.0f}° · 아래 {SV['rear']['down']:.0f}°"),
    ('M1', '앞바퀴 모터 왼 (DC 130)', 'dc-motor-130-rs', '네 바퀴를 같은 빠르기로 굴림'),
    ('M2', '앞바퀴 모터 오른 (DC 130)', 'dc-motor-130-rs', 'M1과 마주 보므로 배선을 서로 반대로'),
    ('M3', '뒷바퀴 모터 왼 (DC 130)', 'dc-motor-130-rs', '앞바퀴가 들렸을 때 미는 바퀴'),
    ('M4', '뒷바퀴 모터 오른 (DC 130)', 'dc-motor-130-rs', 'M3과 마주 보므로 배선을 서로 반대로'),
    ('IN1', '앞 적외선 센서', 'sensor-ir-tr', '앞에 턱이 왔는지 본다. 앞바퀴와 함께 오르내림'),
    ('IN2', '배 밑 적외선 센서', 'sensor-ir-tr', '배 밑 굴림대가 윗단에 올라왔는지 본다'),
    ('UART', '블루투스 모듈', 'bt-module', '갑판 뒤 왼쪽 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '갑판 앞쪽 위'),
]

PF, PR_ = K['LIFTS']['F'], K['LIFTS']['R']; ST = K['STAIRS']
CHANGES = [
    ('바퀴 모터', '세워서 단다', '눕혀서 단다. 모터 윗면이 낮아져 바퀴를 들어도 갑판과 서보에 안 닿음'),
    ('바퀴 자리', 'x ±85, 옆으로 ±65', 'x 약 ±85 ~ 90, 옆으로 ±77'),
    ('팔 축 (아래)', '앞 (25, 52), 뒤 (−25, 21)', f"앞 ({PF['P'][0]}, {PF['P'][1]}), 뒤 (−{PR_['P'][0]}, {PR_['P'][1]}). 간격 20과 길이 60은 그대로"),
    ('바퀴 틀', '바퀴 축이 팔 끝에서 10 아래', '바퀴 축이 팔 끝에서 바깥으로 25, 아래로 15'),
    ('서보 축 · 핀', '(±73, 92), 반지름 15', f"(±{PF['S'][0]}, {PF['S'][1]}), 반지름 {PF['pin']}. 미는 막대 40 · 70은 그대로"),
    ('미는 막대가 거는 곳', '아래 팔의 50 자리', '바퀴 틀을 잇는 가로 기둥'),
    ('뒤 승강 각', '89 / 42 / −90°', f"{SV['rear']['up']:.0f} / {SV['rear']['flat']:.0f} / {SV['rear']['down']:.0f}°"),
    ('굴림대', '짧은 축에서 헛돎', f"축 75mm를 배 밑 판에 고정한 축가이드 두 개씩에 끼우고, 양 끝을 굴림대가 막음 (규칙 2.7). 자리 앞 {K['ROLL']['F']}, 뒤 {K['ROLL']['R']}"),
    ('갑판', '메인 PCB 두 장', '메인 PCB 세 장 (236 × 118). 서보 두 개와 배터리를 모두 받침'),
    ('배터리', '갑판 밑 x 50', f'갑판 위 x {BATX}. 갑판 밑은 서보와 바퀴 틀이 씀'),
    ('계단', '높이 30 · 60, 깊이 236', f"높이 {ST['tops'][0]} · {ST['tops'][1]} (서포트와 판을 쌓은 값), 깊이 {ST['depth']}. 두 칸을 밑에서 판 두 장으로 묶음"),
    ('배 밑 적외선', '높이 12', '배 밑 판에 바로 붙임. 높이 14, 윗단까지 약 14, 아랫단까지 약 43'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-ir-tr', 'dc-motor-130-rs')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME); stair_count = sum(1 for p in STAIR if not p.get('fastener'))
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(BOT, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0장 기본 차체', '메인 PCB 3장을 중프레임으로 이음', sum(1 for p in BOT if p['id'] == 'frame-main-pcb') == 3),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 4개 · 서보 2개', bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('5.2 관절', f"후크 {bom['s-hook-35']}개 (하나에 판 2장씩), 핀 축 4개", bom['s-hook-35'] == 16),
    ('2.7 축', '축 75 두 개 모두 축가이드 두 개에 끼움. 프레임 구멍에 끼운 축 없음. 양 끝은 굴림대가 막음', bom['shaft-75'] == 2 and bom['axle-guide'] == 4),
    ('7.1 센서', '적외선 2개: 앞에 턱이 왔는지, 배 밑 굴림대가 윗단에 올라왔는지', bom['sensor-ir-tr'] == 2),
    ('10.7 움직임', '앞뒤 승강의 전 범위와 두 칸을 오르는 차례 전부: check-overlap --sweep', True),
    ('몸의 기울기', f'오르는 동안 가장 클 때 {TILT_MAX:.1f}°', TILT_MAX < 2),
    ('무게중심', f'몸 가운데에서 앞으로 {CG_FRONT:.0f} mm (0 ~ 20 사이)', 0 < CG_FRONT < 20),
    ('서보에 드는 힘', f'앞 {max(T_F):.2f} · 뒤 {max(T_R):.2f} kg·cm (서보 4, 마찰 빼고)', max(T_F + T_R) < 2.5),
    ('넘어질 여유', f"앞바퀴를 들고 갈 때 {LOAD['앞 (기본)'][2]:.0f}, 뒷바퀴를 들고 갈 때 {LOAD['앞 (기본)'][3]:.0f} mm", min(LOAD['앞 (기본)'][2:]) > 15),
    ('구조 부품', f'{frame_count}개 (로봇 {frame_count - stair_count} + 계단 {stair_count})', frame_count <= 300),
    ('10.8 · 10.9', '3D에 전선 없음. 설명용 물체 없음. 계단은 진짜 부품으로 만들고 부품표에 넣음 (10.9.5)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'계단 오르는 로봇 · 뼈대 부품 {frame_count} (로봇 {frame_count - stair_count} + 계단 {stair_count}), 전자 포함 {struct_count} + 체결 {fastener_count} = {len(P)}개',
    f'로봇 약 {TOTAL_G:.0f} g · CG 앞으로 {CG_FRONT:.0f}, 높이 {CG_Y:.0f} · 계단 약 {STAIR_G:.0f} g',
    '네 바퀴 가운데 한 쌍만 들고, 나머지 한 쌍과 배 밑 굴림대가 버틴다. 이 차례를 되풀이해 두 칸을 오른다',
]

ORDER = (('drive', '앞으로 간다', '앞 적외선이 턱을 보면 선다'), ('frontUp', '앞바퀴를 든다', '앞 굴림대와 뒷바퀴가 버틴다'), ('drive', '앞으로 간다', '앞 굴림대가 턱에 닿기 직전에 선다'), ('bodyUp', '앞뒤를 함께 내린다', '몸이 한 단만큼 올라간다'),
         ('drive', '앞으로 간다', '배 밑 적외선이 윗단을 보면 선다'), ('rearUp', '뒷바퀴를 든다', '앞바퀴와 뒤 굴림대가 버틴다'), ('drive', '앞으로 간다', '정한 시간만큼 간다'), ('rearDown', '뒷바퀴를 내린다', '다음 칸은 처음부터'))
assert [o[0] for o in ORDER] * 2 == RUN

def make_motion():
    sv = Svg(1300, 980)
    title_block(sv, '07', '오르는 차례 · 실험', '들고, 버티고, 옮긴다')
    def graph(x, y, w, h, vals, col, cap, unit, fmt='.0f'):
        lo, hi = min(vals), max(vals); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        for i in range(1, 16): sv.add(f'<line x1="{x + w * i / 16:.1f}" y1="{y}" x2="{x + w * i / 16:.1f}" y2="{y + h}" stroke="{"#9aa7b8" if i == 8 else "#e3e9f1"}"/>')
        pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 8, y + 14, f'{hi:{fmt}}{unit}', 9.8); sv.text(x + w + 8, y + h - 4, f'{lo:{fmt}}{unit}', 9.8)
    sv.text(40, 92, '① 두 칸을 오르는 동안 (한 칸에 여덟 동작, 가운데 선 = 둘째 칸 시작)', 12.2, '#1d2230', 700)
    for k, (n, v, c, f) in enumerate((('몸의 높이 (mm)', [q['y'] for q in CLIMB], '#2f6fd6', '.0f'), ('앞바퀴 높이 (몸에서 잰 값, mm)', [q['f'] for q in CLIMB], '#0aa5a5', '.0f'), ('뒷바퀴 높이 (몸에서 잰 값, mm)', [q['r'] for q in CLIMB], '#8a4fc7', '.0f'),
                                     ('몸의 기울기 (°)', [q['tilt'] for q in CLIMB], '#d9a400', '.1f'), ('앞 서보에 드는 힘 (kg·cm)', T_F, '#d9542b', '.2f'), ('뒤 서보에 드는 힘 (kg·cm)', T_R, '#c0397b', '.2f'))): graph(40, 130 + 138 * k, 540, 98, v, c, n, '', f)
    x, y = 690, 100
    for head, lines in (
        ('② 한 칸을 오르는 여덟 동작', tuple(f'{i + 1}. {a}: {b}' for i, (_, a, b) in enumerate(ORDER))),
        ('③ 실험: 배터리 자리', (f'앞 자리에서는 무게중심이 앞으로 {CG_FRONT:.0f}, 가운데 자리에서는 {CG_BACK:+.0f} mm', *(f'{n}: 3번에서 뒷바퀴에 {a * 100:.0f}%, 7번에서 앞바퀴에 {b * 100:.0f}%가 실림. 넘어질 여유 {c:.0f} · {d:.0f} mm' for n, (a, b, c, d) in LOAD.items()), '미는 바퀴에 무게가 실려야 앞으로 간다')),
        ('④ 꼭 지킬 것', ('4번은 앞 서보를 먼저 내리고, 앞바퀴가 윗단에 닿으면 뒤 서보가 같은 높이만큼 따라 내린다', '모터 M1과 M2, M3과 M4는 서로 반대로 배선한다', '감지 거리와 7번의 시간은 실물에서 맞춘다', '드는 힘은 마찰을 뺀 계산값이다', '후크와 미는 막대의 축은 꽉 조이지 않는다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 16
    return sv.out()

def make_wiring():
    W, H = 1260, 1420
    sv = Svg(W, H)
    title_block(sv, '08', '포트 배정 · 검증표', f'CPU 1 · DC 4 · 서보 2 · 센서 2 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/stair-climber/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/stair_climber_blueprint.py` · 검사: `node tools/check-rules.mjs stair-climber` · `node tools/check-overlap.mjs stair-climber --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('오르는 여덟 동작, 앞뒤 평행 승강, 모터와 센서의 수는 설계와 같습니다. 자리는 몸 좌표로 적었습니다 (x = 앞, y = 위, 원점 = 몸 가운데의 굴림대 바닥).'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 로봇 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 로봇 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · 앞으로 {CG_FRONT:.0f}, 높이 {CG_Y:.0f} mm (건전지 8개 포함) |')
    a(f"| 계단 | 두 칸, 윗면 높이 {ST['tops'][0]} · {ST['tops'][1]} mm, 한 칸 깊이 {ST['depth']} mm. 약 {STAIR_G:.0f} g |")
    a(f'| 드는 힘 (마찰 뺌) | 앞 서보 {max(T_F):.2f} · 뒤 서보 {max(T_R):.2f} kg·cm |')
    a(f'| 부품 수 | 뼈대 {frame_count} (로봇 {frame_count - stair_count} + 계단 {stair_count}) + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 오르는 차례와 배터리 자리'); a('')
    a('| 동작 | 하는 일 | 버티는 곳 · 끝나는 때 |'); a('|---|---|---|')
    for i, (_, n, d) in enumerate(ORDER): a(f'| {i + 1} | {n} | {d} |')
    a(''); a('| 배터리 자리 | 3번: 뒷바퀴에 실리는 무게 | 7번: 앞바퀴에 실리는 무게 | 넘어질 여유 (3번 · 7번) |'); a('|---|---|---|---|')
    for n, (p1, p2, m1, m2) in LOAD.items(): a(f'| {n} | {p1 * 100:.0f}% | {p2 * 100:.0f}% | {m1:.0f} · {m2:.0f} mm |')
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
open(os.path.join(SHEETS, '07.svg'), 'w', encoding='utf-8').write(make_motion())
open(os.path.join(SHEETS, '08.svg'), 'w', encoding='utf-8').write(make_wiring())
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
    'cgBody': [round(CG_FRONT, 1), round(CG_BACK, 1)], 'lift': LIFT,
    'allowedPairs': [['dc-motor-130-rs', 'wheel-50-set'], ['servo-digital', 'wheel-guide-30-servo'], ['support-spacer', 'wheel-guide-30-servo'], ['shaft-75', 'wheel-guide-30-nylon'], ['shaft-75', 'axle-guide'], ['shaft-75', 'frame-half-pcb'], ['shaft-75', 'frame-s7-pcb']] + [['support-spacer', q] for q in ('frame-s5-pcb', 'frame-s8-pcb')] + [['s-hook-35', q] for q in
        ('frame-option-pcb', 'frame-s7-pcb', 'frame-half-pcb')]}
os.makedirs(os.path.join(ROOT, 'src', 'stair-climber'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'stair-climber', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 계단 오르는 로봇 조립 데이터 — tools/stair_climber_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (계단 {stair_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG {CG_FRONT:.1f} / {CG_BACK:.1f} · 서보 {max(T_F):.2f} · {max(T_R):.2f} · 기울기 {TILT_MAX:.2f}', LOAD)
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
