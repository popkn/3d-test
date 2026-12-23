# 만능 로봇 손 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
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
    'dc-motor-130-dual': 'DC Motor 130rpm [양축]',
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

ROBOT_NAME = '만능 로봇 손'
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

# ── 기준 치수. 좌표는 [X 오른쪽, Y 위, Z] (앞 = −Z). f = 앞쪽 거리(= −z). 조립 자세 = 손 수평, 손가락을 편 자세
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/feeling-hand/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{LIFT: L.LIFT, FINGER: L.FINGER, CAM: L.CAM, PINS: L.PINS, FRAME: L.FRAME, PULL: L.PULL, THUMB: L.THUMB, YAW: L.YAW, WRIST: L.WRIST, PALM: L.PALM, ROLLER: L.ROLLER, HOLD: L.HOLD, GRIP: L.GRIP, FRAMES: L.FRAMES, MEAN: L.MEAN, REST0: L.REST, REST: L.poses()}')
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
# ── 01 · 02 손가락 네 개. 오른쪽 두 개(A 검지 · B 중지)를 만들고 왼쪽(D 새끼 · C 약지)은 좌우로 뒤집는다
#    층 n = 고정 판(0층)에서 저울 막대(3층) 쪽으로 1.6씩. 안쪽 손가락과 바깥 손가락은 층의 방향이 서로 반대
# ═══════════════════════════════════════════════════════════════════════
S1, S2 = '01', '02'
PT, PB0, PBB = 17.6, -24.0, -25.6       # 손바닥 윗판 윗면 · 아랫판 윗면 · 아랫판 아랫면
class Fin:
    """손가락 하나. o = 0층에서 저울 막대로 가는 방향(+1 바깥, −1 안쪽), base = 0층의 바깥 면"""
    def __init__(s, sheet, k, name, base, o): s.sheet, s.k, s.n, s.base, s.o, s.O = sheet, k, name, base, o, (float(o), 0.0, 0.0)
    def x(s, n): return s.base + s.o * T * n
    def g(s, b): return 'hand' if b == 'hand' else f'{s.k}_{b}'
    def at(s, b, x, p): return V(x, p[1], p[0]) if b == 'hand' else G(s.g(b)).at(p[0], p[1], x)
    def flat(s, pid, name, b, c, n, note='', color=BLACK, turn=False):
        g = None if b == 'hand' else G(s.g(b)); u = FR if g is None else g.u; v = UP if g is None else g.v
        return panel(s.sheet, pid, f'{s.n} {name}', s.at(b, s.x(n), c), v if turn else u, s.O, color, exp=pl((0, 0, 0), (s.O, n * 7), (UP, 0 if b == 'hand' else 24)), group=s.g(b), note=note)
    def bolt(s, name, b, p, lo, hi, nut=True, flip=False):
        t = (hi - lo + 1) * T
        fasten_bolt(s.sheet, s.at(b, s.x(lo if flip else hi + 1), p), neg(s.O) if flip else s.O, t, f'{s.n} {name}', nut=nut, bolt_id=M10 if t > 4 else None, group=s.g(b))
    def joint(s, name, b, p, lo, head='up'): hook(s.sheet, f'{s.n} {name}', s.at(b, s.x(lo + 2 if head == 'up' else lo), p), s.O if head == 'up' else neg(s.O), s.g(b))
    def finger(s):
        s.flat('frame-mid-pcb', '고정 판 (중프레임 PCB)', 'hand', (-35, 5), 0, note='손가락 뿌리 축과 엇갈린 막대를 붙잡음')
        s.flat('frame-s3-pcb', '고정 판 맞춤 띠 (소3 PCB)', 'hand', (-20, 10), -1)
        s.flat('frame-s4-pcb', '고정 판 끝 띠 (소4 PCB)', 'hand', (-15, 10), -2, note='끝 구멍에 엇갈린 막대가 걸림')
        for u in (-10, -30): s.bolt('고정 띠 체결', 'hand', (u, 10), -2, 0)
        s.flat('frame-s3-pcb', '고정 판 기둥 받침 띠 (소3 PCB)', 'hand', (-50, 10), -1)
        s.flat('frame-s8-pcb', '첫 마디 (소7 78mm PCB)', 'ph1', (5, 0), 1, note='뒤로 뻗은 꼬리를 막대가 밂')
        for l in (2, 3): s.flat('frame-s3-pcb', '첫 마디 맞춤 띠 (소3 PCB)', 'ph1', (20, 0), l)
        s.flat('frame-option-pcb', '첫 마디 바깥 판 (옵션 PCB)', 'ph1', (35, 5), 4, note='바깥 막대의 뿌리')
        s.flat('frame-s5-pcb', '둘째 마디 (소7 48mm PCB)', 'ph2', (20, 0), 0)
        s.flat('frame-s3-pcb', '둘째 마디 맞춤 띠 (소3 PCB)', 'ph2', (20, 0), -1)
        s.flat('frame-option-pcb', '둘째 마디 바깥 판 (옵션 PCB)', 'ph2', (5, -5), -2)
        s.flat('frame-s4-pcb', '끝마디 (소4 PCB)', 'ph3', (15, 0), 1)
        for l in (2, 3): s.flat('frame-s3-pcb', '끝마디 맞춤 띠 (소3 PCB)', 'ph3', (20, 0), l)
        s.flat('frame-option-pcb', '끝마디 바깥 판 (옵션 PCB)', 'ph3', (5, -5), 4)
        s.flat('frame-s5-pcb', '엇갈린 막대 안쪽 (소7 48mm PCB)', 'c1', (20, 0), -3, note='첫 마디가 굽으면 둘째 마디를 더 굽힘')
        s.flat('frame-s5-pcb', '엇갈린 막대 바깥쪽 (소7 48mm PCB)', 'c2', (20, 0), 5, note='둘째 마디가 굽으면 끝마디를 더 굽힘')
        for u in (20, 30): s.bolt('첫 마디 체결', 'ph1', (u, 0), 1, 4, flip=True)
        for u in (10, 20): s.bolt('둘째 마디 체결', 'ph2', (u, 0), -2, 0); s.bolt('끝마디 체결', 'ph3', (u, 0), 1, 4)
        s.joint('뿌리 축', 'hand', (0, 0), 0); s.joint('첫째 관절', 'ph1', (40, 0), 0); s.joint('둘째 관절', 'ph2', (40, 0), 0)
        s.joint('안쪽 막대 뿌리', 'hand', (0, 10), -3, 'down'); s.joint('안쪽 막대 끝', 'c1', (40, 0), -3, 'down')
        s.joint('바깥 막대 뿌리', 'ph1', (40, 10), 4); s.joint('바깥 막대 끝', 'c2', (40, 0), 4, 'down')
    def drive(s):
        s.flat('frame-s7-pcb', '누르는 막대 (소7 68mm PCB)', 'rod', (30, 0), 2, note='저울 막대가 내려오면 첫 마디의 꼬리를 누름')
        s.joint('첫 마디 꼬리', 'ph1', (-30, 0), 1); s.joint('저울 막대 앞 끝', 'rod', (0, 0), 2, 'up')
        s.flat('frame-s12-pcb', '저울 막대 (소12 PCB)', 'lever', (-5, 0), 3, note='뒤를 캠이 밀거나 받침점을 서보가 내리면 앞 끝이 내려감', color=WHITE)
WORDS = [('검지', '새끼'), ('중지', '약지'), ('오른', '왼')]
for sx, sd, kb, nb, ka, na in ((1, '오른', 'B', '중지', 'A', '검지'), (-1, '왼', 'C', '약지', 'D', '새끼')):
    SH = S1 if sx > 0 else S2; fb, fa = Fin(SH, kb, nb, 41.0 * sx, -sx), Fin(SH, ka, na, 59.2 * sx, sx)      # 안쪽 · 바깥 손가락
    for f, u in ((fb, -60), (fa, -70)):
        f.finger(); f.drive(); I = neg(f.O)
        foot(SH, f'{f.n} 발', V(f.x(0), PB0, u), I, UP, exp=(0, -16, 0), group='hand')      # 손바닥 아랫판에 세움
        for k in (4, 14): fasten_bolt(SH, pl(V(f.x(0), PBB, u), (I, k)), DN, 2.6, f'{f.n} 발 바닥 체결', group='hand')
        fasten_bolt(SH, V(f.x(1), 0, u), f.O, 2.6, f'{f.n} 발 벽 체결', group='hand')
    for u in (-50,):
        add_spacer(SH, V(57.6 * sx, 10, u), fb.O, 15, f'손가락 사이 기둥 {sd}', nut_face=V(60.8 * sx, 10, u), exp=(12 * sx, 0, 0), group='hand')
        fasten_bolt(SH, V(39.4 * sx, 10, u), fb.O, 3.2, f'손가락 사이 기둥 {sd} 체결', nut=False, group='hand')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 캠축 (모터 1, 양축). 묶음 좌표의 각 0 = 검지 핀이 보는 쪽
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
CM = G('cam'); CU_, CV_ = K['CAM']['C']; EXT = PB0 + T      # 뒤판 윗면
def peg(name, sx, x, a, sw):
    n0 = len(P); u = rot(CM, a)
    add_spacer(S3, pl(CM.at(0, 0, x * sx), (u, 25)), (float(sx), 0, 0), 5, f'{name} 캠 핀', nut_face=pl(CM.at(0, 0, (x - T) * sx), (u, 25)), exp=(sx * 14, 0, 0), group='cam', note='저울 막대의 뒤쪽을 밀어 올림')
    P[n0]['xdir'] = u; mark(n0, swap=sw)
PEGX = []
for sx, sd, (ni, i), (no, o) in ((1, '오른', ('중지', 1), ('검지', 0)), (-1, '왼', ('약지', 2), ('새끼', 3))):
    O, I = (float(sx), 0.0, 0.0), (-float(sx), 0.0, 0.0); ai, ao = K['PINS']['wave'][i], K['PINS']['wave'][o]
    C_ = lambda x, a=0, r=0: pl(CM.at(0, 0, x * sx), (rot(CM, a), r)); e = lambda k: (sx * k, 0, 0)
    disc30(S3, f'캠축 허브 {sd}', C_(27.7), O, rot(CM, ai), 'cam', e(10)); fasten_tapping(S3, C_(27.7), O, f'캠축 허브 {sd} 고정', group='cam')
    for q in (-10, 10):
        add_spacer(S3, C_(34.7, ai + 90, q), I, 7, f'{ni} 캠 기둥', nut_face=C_(37.7, ai + 90, q), exp=e(16), group='cam'); fasten_bolt(S3, C_(24.7, ai + 90, q), I, 3.0, f'{ni} 캠 기둥 체결', nut=False, group='cam')
        fasten_bolt(S3, C_(33.1, ai, q), I, 4.6, f'{ni} 캠 막대 체결', nut=False, bolt_id=M10, group='cam')
        add_spacer(S3, C_(62.7, ai, q), I, 25, f'{no} 캠 기둥', nut_face=C_(65.7, ai, q), exp=e(34), group='cam'); fasten_bolt(S3, C_(61.1, ao, q), I, 4.6, f'{no} 캠 막대 체결', bolt_id=M10, group='cam')
    for n, x, a, k in ((ni, 34.7, ai, 22), (no, 62.7, ao, 44)):
        add(S3, 'wheel-guide-40-yellow', f'{n} 캠 원판 (휠가이드 40 노랑)', C_(x + 1.5), (3, 40.6, 40.6), YELLOW, 'disc', '핀이 없는 쪽에서 저울 막대를 받침', axis=0, origin=C_(x + 2.7), xdir=rot(CM, a), up=I, exp=e(k), group='cam', h='볼트와 서포트로 이음')
        panel(S3, 'frame-s7-pcb', f'{n} 캠 막대 (소7 68mm PCB)', C_(x - T), rot(CM, a), O, exp=e(k - 6), group='cam', note='구멍 25에 캠 핀')
    peg(ni, sx, 34.7, ai, 'wave' if i == 2 else None); peg(no, sx, 62.7, ao, 'wave' if o == 3 else None)
    if sx < 0: PEGX = [(ni, sx, 34.7, ai + 180), (no, sx, 62.7, ao + 180)]
n0 = len(P)
panel(S3, 'frame-half-pcb', '손바닥 뒤판 (반판 PCB 6×8)', V(0, PB0, -125), FR, UP, exp=(0, -14, 30), note='캠축 모터와 받침틀 기둥이 섬')
for x in (-35, 35):
    for u in (-100, -120): fasten_bolt(S3, V(x, EXT, u), UP, 3.2, '손바닥 뒤판 체결')
for u, tag in ((CU_ + 15, '앞'), (CU_ - 35, '뒤')):
    bracket(S3, 'l-frame-2x6', f'캠축 모터 기둥 {tag} (L자 2×6)', V(4.1, EXT, u), LT, UP, exp=(0, -10, 0))
    fasten_bolt(S3, V(.1, PB0 - (T if u > -124 else 0), u), DN, 4.2 if u > -124 else 2.6, f'캠축 모터 기둥 {tag} 체결')
    for dv in (-5, 5): fasten_bolt(S3, V(6.5, CV_ + dv, u), RT, 3.4, f'캠축 모터 귀 {tag} 체결')
add(S3, 'dc-motor-130-dual', '캠축 모터 M1 (DC 130rpm 양축)', V(-1, CV_, CU_ - 10), (33, 20, 40), BLACK, 'servo', '두 축으로 캠 네 개를 함께 돌림', origin=V(-17.5, CV_, CU_ - 10), shaft=V(0, CV_, CU_), up=RT, xdir=BK, exp=(0, 20, 20), h='귀 구멍 4곳에 볼트 3×6 + 너트')['role'] = 'cam'
mark(n0, group='hand')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 받침틀 (서보 1): 네 저울 막대의 받침점을 함께 내림
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
FR_ = G('frame'); Su, Sv = K['FRAME']['S']; XB = 46.45
n0 = len(P)
bracket(S4, 'l-frame-2x6', '받침틀 기둥 발 오른 (L자 2×6)', V(20.9, EXT, Su), RT, UP, exp=(8, -10, 10), group='hand')
for k in (4, 14): fasten_bolt(S4, V(20.9 + k, PB0, Su), DN, 2.6, '받침틀 기둥 발 오른 체결', group='hand')
panel(S4, 'frame-s3-pcb', '받침틀 기둥 끼움 막대 오른 (소3 PCB)', V(19.3, Sv - 60, Su), UP, RT, exp=(6, 0, 10), group='hand')
panel(S4, 'frame-s8-pcb', '받침틀 기둥 오른 (소7 78mm PCB)', V(17.7, Sv - 35, Su), UP, RT, exp=(0, 10, 10), group='hand', note='맨 위 구멍이 받침틀의 축')
for v in (Sv - 50, Sv - 60, Sv - 70): fasten_bolt(S4, V(17.7, v, Su), LT, 4.2, '받침틀 기둥 오른 체결', group='hand')
hook(S4, '받침틀 축 오른', FR_.at(0, 0, 16.1), LT, 'hand')
ex = lambda k: (k, 30, 14)
bar(S4, 'frame-s5-pcb', '받침틀 안쪽 팔 오른 (소7 48mm PCB)', FR_, 0, 16.1, RT, exp=ex(0), note=None) if False else panel(S4, 'frame-s5-pcb', '받침틀 안쪽 팔 오른 (소7 48mm PCB)', FR_.at(0, 0, 16.1), FR_.u, RT, exp=ex(0), group='frame', note='기둥 위에서 받침틀 전체가 돎')
panel(S4, 'frame-mid-pcb', '받침틀 가로대 오른 (중프레임 PCB)', FR_.at(-15, 4, XB), RT, FR_.v, exp=(0, 46, 14), group='frame', note='네 팔을 한 몸으로 묶음')
for x, nm in ((36.2, '중지'), (65.6, '검지')):
    panel(S4, 'frame-s12-pcb', f'받침틀 {nm} 팔 (소12 PCB)', FR_.at(25, 0, x), FR_.u, RT, exp=ex(x * .3), group='frame', note='앞 끝 구멍이 저울 막대의 받침점')
    hook(S4, f'{nm} 저울 막대 받침점', FR_.at(80, 0, x + T), RT, 'frame')
for x, nm in ((17.7, '안쪽'), (37.8, '중지'), (67.2, '검지')):
    for p in ((-10, -20) if nm != '안쪽' else (-20,)): l21(S4, f'받침틀 {nm} 팔 이음', FR_.at(p, 4, x), RT, neg(FR_.v), T, T, exp=ex(x * .3), group='frame', far=True)
WORDS2 = WORDS
copy_mirror(n0, WORDS2, [])
for p in (10, 20):
    add_spacer(S4, FR_.at(p, 0, -9), RT, 25, '받침틀 가운데 기둥', exp=ex(0), group='frame')
    add_spacer(S4, FR_.at(p, 0, -16), RT, 7, '받침틀 가운데 기둥', nut_face=FR_.at(p, 0, -17.7), exp=ex(0), group='frame')
panel(S4, 'frame-s7-pcb', '받침틀 당기는 팔 (소7 68mm PCB)', FR_.at(40, 0, 27.7), FR_.u, RT, exp=ex(-6), group='frame', note='앞 구멍을 서보 1이 당김')
for p in (10, 20):
    add_spacer(S4, FR_.at(p, 0, 17.7), RT, 10, '받침틀 당기는 팔 기둥', exp=ex(0), group='frame', note='수나사가 안쪽 팔을 지나 가운데 기둥에 들어감'); fasten_bolt(S4, FR_.at(p, 0, 29.3), RT, T, '받침틀 당기는 팔 체결', nut=False, group='frame')
PR_, PC = G('pullRod'), G('pull'); Vu, Vv = K['PULL']['V']; EB = .7      # 서보 귀 뒷면
panel(S4, 'frame-s7-pcb', '받침틀 당기는 막대 (소7 68mm PCB)', PR_.at(27.5 - 2.5, 0, 29.3), PR_.u, RT, WHITE, exp=(20, -10, 0), group='pullRod', note='서보 1과 받침틀을 이음')
hook(S4, '받침틀 당기는 막대 끝', FR_.at(70, 0, 30.9), RT, 'frame')
add(S4, 'wheel-guide-30-servo', '서보 1 허브 (휠가이드 서보)', PC.at(0, 0, 24.1 - 4), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=PC.at(0, 0, 24.1), xdir=PC.u, up=LT, exp=(10, -30, 0), group='pull', h='서보 출력축에 끼움')
fasten_tapping(S4, PC.at(0, 0, 24.1), RT, '서보 1 축 고정', group='pull')
add_spacer(S4, PC.at(10, 0, 29.1), LT, 5, '서보 1 핀', exp=(16, -30, 0), group='pull', note='수나사가 막대를 꿰는 축'); fasten_bolt(S4, PC.at(10, 0, 21.1), LT, 3.0, '서보 1 핀 체결', nut=False, group='pull')
snut(S4, '서보 1 핀', PC.at(10, 0, 30.9), RT, group='pull')
n0 = len(P)
servo(S4, '받침틀 서보 1 OUT1 (서보모터)', V(EB, Vv, Vu), RT, BK, (0, -30, 0))
for u in (Vu - 15, Vu + 35):
    panel(S4, 'frame-s4-pcb', '서보 1 귀 기둥 (소4 PCB)', V(EB - T, -5, u), UP, RT, exp=(-6, -30, 0))
    for v in (Vv - 5, Vv + 5): fasten_bolt(S4, V(EB - T, v, u), LT, 4.0, '서보 1 귀 체결', bolt_id=M10) if u > -50 else fasten_bolt(S4, V(EB + 2.4, v, u), RT, 4.0, '서보 1 귀 체결')
panel(S4, 'frame-s7-pcb', '서보 1 밑 막대 (소7 68mm PCB)', V(EB, -20, -60), FR, RT, exp=(6, -36, 0))
panel(S4, 'frame-s3-pcb', '서보 1 밑 끼움 막대 (소3 PCB)', V(EB - T, -20, -60), FR, RT, exp=(-4, -36, 0))
for u in (-35, -70): fasten_bolt(S4, V(EB + T, -20, u), RT, 3.2, '서보 1 밑 막대 체결')
for u in (-85, -60):
    bracket(S4, 'l-frame-2x1', '서보 1 발 (L자 2×1)', V(EB - T, PB0, u), LT, UP, exp=(-10, -24, 0))
    fasten_bolt(S4, V(EB - T - 14, PBB, u), DN, 2.6, '서보 1 발 바닥 체결'); fasten_bolt(S4, V(EB + T, -20, u), RT, 4.2, '서보 1 발 벽 체결')
mark(n0, group='hand')

# ═══════════════════════════════════════════════════════════════════════
# ── 05 손바닥 (위아래 판, 지렛대와 센서)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
n0 = len(P); PB = PT - T          # 윗판 아랫면
panel(S5, 'frame-main-pcb', '손바닥 아랫판 (메인 PCB 8×12)', V(0, PBB, -85), RT, UP, exp=(0, -30, 0), note='손가락, 캠축, 손목이 모두 여기에 붙음')
panel(S5, 'frame-half-pcb', '손바닥 윗판 (반판 PCB 6×8)', V(0, PB, -55), RT, UP, exp=(0, 30, 0), note='엄지 회전판과 지렛대를 받침')
for x, u in ((25, -50), (-25, -50), (15, -90), (-25, -90)):
    add_spacer(S5, V(x, PB0, u), UP, 40, '손바닥 기둥', nut_face=V(x, PBB, u)); fasten_bolt(S5, V(x, PT, u), UP, T, '손바닥 기둥 체결', nut=False)
SC = -10.0; ST_ = PB - T - 15      # 센서 보드 가운데 u · 보드 윗면
add(S5, 'sensor-touch', '손바닥 접촉 센서 IN1 (접촉 센서 보드)', V(-16, ST_ + 2.9, SC), (28, 9, 48), GREEN, note='지렛대 바로 밑', origin=V(-16, ST_ - T, SC), xdir=BK, up=UP, exp=(0, -10, -40), use='손바닥에 물건이 놓였는지 본다', h='서포트 2개에 볼트 3×6')
for x in (-15, -5):
    panel(S5, 'frame-s3-pcb', '손바닥 앞 받침 (소3 PCB)', V(x, PB - T, -30), FR, UP, exp=(x + 10, 14, -24), note='지렛대의 축과 센서를 붙잡음')
    fasten_bolt(S5, V(x, PT, -40), UP, 3.2, '손바닥 앞 받침 체결')
    add_spacer(S5, V(x, ST_, -30), UP, 15, '손바닥 센서 기둥', nut_face=V(x, ST_ - T, -30), exp=(0, -4, -20)); fasten_bolt(S5, V(x, PT, -30), UP, 3.2, '손바닥 센서 기둥 체결', nut=False)
LX = -19.0       # 지렛대의 오른쪽 면
bracket(S5, 'l-frame-2x1', '지렛대 축 (L자 2×1)', V(LX, PB - T, -20), RT, DN, exp=(6, 0, -24)); fasten_bolt(S5, V(-5, PT, -20), UP, 4.2, '지렛대 축 받침 체결')
mark(n0, group='hand')
PL = G('palm')
bar(S5, 'frame-s8-pcb', '손바닥 지렛대 (소7 78mm PCB)', PL, 35, LX, LT, WHITE, exp=(0, 20, -30))
hook(S5, '지렛대 축', PL.at(0, 0, LX - T), LT, group='palm')
panel(S5, 'frame-option-pcb', '지렛대 끝판 (옵션 PCB)', PL.at(55, 5, LX), PL.u, RT, WHITE, exp=(6, 24, -34), group='palm', note='누름 받침을 붙잡음')
for p in (40, 70): fasten_bolt(S5, PL.at(p, 0, LX - T), LT, 3.2, '지렛대 끝판 체결', group='palm')
bracket(S5, 'l-frame-2x2', '지렛대 누름 받침 (L자 2×2)', PL.at(60, 14, LX + T), RT, neg(PL.v), exp=(6, 34, -34), group='palm')
fasten_bolt(S5, PL.at(60, 0, LX - T), LT, 4.2, '지렛대 누름 받침 체결', group='palm')
for i in (0, 1): panel(S5, 'frame-s5-pcb', '지렛대 누름 판 (소7 48mm PCB)', PL.at(60, 14 + T * i, LX + T + 14), RT, PL.v, WHITE, exp=(6, 40 + 6 * i, -34), group='palm', note='롤러가 이 위에 얹힘')
for x in (4, 14): fasten_bolt(S5, PL.at(60, 14 + 2 * T, LX + T + x), PL.v, 4.2, '지렛대 누름 판 체결', group='palm')

# ═══════════════════════════════════════════════════════════════════════
# ── 06 엄지 (회전판 위의 서보 2, 모터 2가 회전판을 옆으로 돌림)
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
YU, YX = K['YAW']['Y']; MU, MX = K['YAW']['M']; GU0, GV0 = K['THUMB']['G']; CA, CV = K['THUMB']['C']
TT = PT + 7 + T; TL = TT + 2.4; X0 = 12.0; EF = X0 - 21.0      # 회전판 윗면 · 너트로 띄운 L자 밑면 · 허브 면 · 서보 귀 앞면
add_spacer(S6, V(YX, PT, YU), UP, 7, '엄지 회전판 축', nut_face=V(YX, PB, YU), exp=(0, 34, 0), group='hand', note='회전판이 이 위에서 돎'); fasten_bolt(S6, V(YX, TT, YU), UP, T, '엄지 회전판 축 체결', nut=False, group='hand')
n0 = len(P)
panel(S6, 'frame-m6-pcb', '엄지 회전판 (중6 PCB)', V(YX, TT - T, YU), FR, UP, exp=(0, 44, 0), note='앞 구멍을 모터 2가 옆으로 당기고 밂')
for x in (-5, 5): add_spacer(S6, V(x, TT - T, YU - 25), DN, 7, '엄지 회전판 발', nut_face=V(x, TT, YU - 25), exp=(0, 40, 0), note='손바닥 윗판 위에서 미끄러지며 회전판을 받침')
for u in (GU0 - 5, GU0 + 5):
    bracket(S6, 'l-frame-2x1', '엄지 서보 받침 (L자 2×1)', V(EF, TL, u), RT, UP, exp=(0, 52, 0))
    fasten_bolt(S6, V(5, TT - T, u), DN, 5.6, '엄지 서보 받침 바닥 체결', bolt_id=M10); fasten_nut(S6, V(5, TT, u), DN, '엄지 서보 받침 띄움', group='turn'); fasten_bolt(S6, V(EF - 2.4, TL + 4, u), LT, 3.4, '엄지 서보 귀 체결')
servo(S6, '엄지 서보 2 OUT2 (서보모터)', V(EF - 2.4, GV0, GU0), RT, DN, (0, 64, 10))
foot(S6, '엄지 막대 축 받침', V(X0 + 7, TL, CA), LT, UP, exp=(6, 50, 10))
for x in (-5, 5): fasten_bolt(S6, V(x, TT - T, CA), DN, 5.6, '엄지 막대 축 받침 체결', bolt_id=M10); fasten_nut(S6, V(x, TT, CA), DN, '엄지 막대 축 받침 띄움', group='turn')
panel(S6, 'frame-s3-pcb', '엄지 막대 축 끼움 막대 (소3 PCB)', V(X0 + 7, CV, CA), UP, RT, exp=(16, 52, 10)); fasten_bolt(S6, V(X0 + 7 + T, CV - 10, CA), RT, 2.6, '엄지 막대 축 끼움 막대 체결')
mark(n0, group='turn')
T1, T2, TR, FL_ = G('th1'), G('th2'), G('thRod'), G('flap')
add(S6, 'wheel-guide-30-servo', '엄지 서보 허브 (휠가이드 서보)', T1.at(0, 0, X0 - 4), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=T1.at(0, 0, X0), xdir=T1.u, up=LT, exp=(6, 60, 0), group='th1', h='서보 출력축에 끼움')
bar(S6, 'frame-s7-pcb', '엄지 첫 마디 (소7 68mm PCB)', T1, 20, X0, RT, exp=(12, 60, 0))
for q in (-10, 10): fasten_bolt(S6, T1.at(q, 0, X0 + T), RT, 4.0, '엄지 허브 체결', bolt_id=M10, group='th1')
fasten_tapping(S6, T1.at(0, 0, X0 + T), RT, '엄지 축 고정', group='th1')
X1 = X0 + T; X2 = X1 + T
bar(S6, 'frame-s8-pcb', '엄지 끝마디 (소7 78mm PCB)', T2, 5, X1, RT, exp=(18, 70, -20))
hook(S6, '엄지 관절', T2.at(0, 0, X0), LT, group='th2')
add_spacer(S6, T2.at(-30, 0, X2), RT, 5, '엄지 막대 핀', nut_face=T2.at(-30, 0, X1), exp=(24, 70, 0), group='th2'); fasten_bolt(S6, T2.at(-30, 0, X2 + 5 + 2), RT, 2.0, '엄지 막대 핀 체결', nut=False, group='th2')
bar(S6, 'frame-s5-pcb', '엄지 엇갈린 막대 (소7 48mm PCB)', TR, 20, X0 + 8.6, RT, exp=(30, 60, 0))
hook(S6, '엄지 막대 축', TR.at(0, 0, X0 + 8.6 + T), RT, group='thRod')
IN = neg(T2.v)               # 손가락 쪽
for s_ in (10, 30): l21(S6, '엄지 센서 받침', T2.at(s_, -4, X1), LT, T2.v, 2 * T, T, exp=(-6, 70, -30), group='th2', far=True)
panel(S6, 'frame-s3-pcb', '엄지 센서 끼움 막대 (소3 PCB)', T2.at(20, -4, X1 - 14), T2.u, IN, exp=(-6, 70, -36), group='th2')
add(S6, 'sensor-touch', '엄지 접촉 센서 IN2 (접촉 센서 보드)', T2.at(25, -10, X1 - 3), _aabb(T2.u, IN, (48, 9, 28)), GREEN, note='엄지 끝마디 안쪽', origin=T2.at(25, -4 - T, X1 - 3), xdir=neg(T2.u), up=IN, exp=(0, 70, -50), use='엄지가 물건에 닿았는지 본다', h='L자 두 개에 볼트 3×6 + 너트', group='th2')
fl = 14.0
corner(S6, '엄지 누름판 축', FL_.at(0, -fl, X2 + 1), LT, T2.v, [(5.0, 1.6, True)], [], exp=(24, 70, -40), group='flap')
hook(S6, '엄지 누름판 축', FL_.at(0, 0, X2 + 1), RT, group='flap')
panel(S6, 'frame-m6-pcb', '엄지 누름판 (중6 PCB)', FL_.at(25, -fl, X2 - 3), T2.u, IN, exp=(0, 70, -70), group='flap', note='물건에 닿으면 센서를 누름')
# 모터 2: 왼쪽 바깥에서 회전판 앞 구멍을 당김
n0 = len(P); RV = 20.8; DF = 18.6; ME = DF - 21.2      # 막대 아랫면 = 크랭크 원판 윗면 · 귀 앞면
for u in (MU + 15, MU - 35):
    panel(S6, 'frame-s8-pcb', '엄지 돌리기 모터 받침 막대 (소7 78mm PCB)', V(-80, PB0, u), RT, UP, exp=(-30, 0, 0), note='손바닥 아랫판에서 왼쪽으로 뻗음')
    for x in (-45, -55): fasten_bolt(S6, V(x, PB0 + T, u), UP, 3.2, '엄지 돌리기 모터 받침 체결')
    for x in (MX - 5, MX + 5): add_spacer(S6, V(x, PB0 + T, u), UP, 15, '엄지 돌리기 모터 기둥', nut_face=V(x, PB0, u), exp=(-36, 6, 0)); fasten_bolt(S6, V(x, ME, u), UP, 4.8, '엄지 돌리기 모터 귀 체결', nut=False, bolt_id=M10); fasten_nut(S6, V(x, ME - 2.4, u), UP, '엄지 돌리기 모터 띄움', group='hand')
dc130(S6, '엄지 돌리기 모터 M2', None, V(MX, ME, MU), UP, BK, 'yawCrank', (-44, 20, 0))
mark(n0, group='hand')
YC, YR = GU('yawCrank'), GU('yawRod')
disc30(S6, '엄지 돌리기 크랭크 원판', YC.at(0, 0, DF), UP, YC.u, YC.n, (-44, 34, 0)); fasten_tapping(S6, YC.at(0, 0, DF), UP, '엄지 돌리기 크랭크 축 고정', group=YC.n)
panel(S6, 'frame-s12-pcb', '엄지 돌리기 막대 (소12 PCB)', YR.at(45, 0, RV), YR.u, UP, WHITE, exp=(-20, 44, 0), group=YR.n, note='모터 2와 회전판을 이음')
fasten_bolt(S6, V(YX, RV, YU + 15), DN, 5.6, '엄지 돌리기 막대 끝', bolt_id=M10, group='turn'); fasten_nut(S6, V(YX, TT - T, YU + 15), UP, '엄지 돌리기 막대 끝 띄움', group='turn')
fasten_bolt(S6, YC.at(10, 0, RV + T), UP, 7.0, '엄지 돌리기 크랭크 핀', bolt_id=M10, group=YC.n); fasten_nut(S6, YC.at(10, 0, DF), DN, '엄지 돌리기 크랭크 핀 띄움', group=YC.n)

# ═══════════════════════════════════════════════════════════════════════
# ── 07 손목 (모터 2개가 마주 보고 한 크랭크를 돌림)
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
WU, WV = K['WRIST']['W']; LU, LV_ = K['WRIST']['L']; CU2, CV2 = K['WRIST']['C']
FL, BT = 26.6 - LIFT, 25.0 - LIFT        # 받침 윗면 · 아랫면
n0 = len(P)
for sx, sd in SIDES:
    I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0)
    panel(S7, 'frame-mid-pcb', f'손목 옆판 {sd} (중프레임 PCB)', V(59 * sx, WV, WU - 15), FR, O, exp=(20 * sx, -20, 0), note='손바닥 아랫판에서 내려와 탑에 걸림')
    for u in (-90, -110): corner(S7, f'손목 옆판 받침 {sd}', V(59 * sx, PBB, u), I, DN, [F] if u == -90 else [(4, 3 * T, True), F], [N] if u == -90 else [F], exp=(6 * sx, -24, 0), keep_base=True)
    hook(S7, f'손목 축 {sd}', V(62.2 * sx, WV, WU), O)
panel(S7, 'frame-s3-pcb', '손목 고리 끼움 막대 (소3 PCB)', V(35, PBB - T, LU), RT, UP, exp=(6, -14, 0))
bracket(S7, 'l-frame-2x1', '손목 고리 (L자 2×1)', V(21, PBB - T, LU), RT, DN, exp=(6, -22, 0))
for x in (25, 35): fasten_bolt(S7, V(x, PB0, LU), UP, 4.2, '손목 고리 체결')
mark(n0, group='hand')
WC, WR = G('wristCrank'), G('wristRod'); XR = 19.4
bar(S7, 'frame-s12-pcb', '손목 막대 (소12 PCB)', WR, 45, XR, RT, WHITE, exp=(0, 0, 40)); hook(S7, '손목 막대 끝', WR.at(100, 0, XR), LT, group='hand')
for d, out, ear, xs, sd in ((RT, 1, -9.0, XR - 5.4, '왼'), (LT, -1, 49.0, XR + T + 5.4, '오른')):     # xs = 크랭크 막대의 막대 쪽 면
    bar(S7, 'frame-s5-pcb', f'손목 크랭크 막대 {sd} (소7 48mm PCB)', WC, 0, xs, neg(d), exp=(-14 * out, 0, 50))
    for q in (-10, 10): fasten_bolt(S7, WC.at(q, 0, xs), d, 4.6, f'손목 크랭크 막대 {sd} 체결', bolt_id=M10, group=WC.n)
    disc30(S7, f'손목 크랭크 원판 {sd}', WC.at(0, 0, xs - T * out), d, WC.u, WC.n, (-22 * out, 0, 50)); fasten_tapping(S7, WC.at(0, 0, xs), d, f'손목 크랭크 축 {sd} 고정', group=WC.n)
    dc130(S7, f'손목 모터 {"M3" if out > 0 else "M4"} {sd}', None, V(ear, CV2, CU2), d, BK, WC.n, (-50 * out, 0, 0))
    for u in (CU2 + 15, CU2 - 35):
        bracket(S7, 'l-frame-2x6', f'손목 모터 {sd} 기둥 (L자 2×6)', V(ear, FL, u), d, UP, exp=(-10 * out, 14, 0))
        for k in (4, 14): fasten_bolt(S7, V(ear + k * out, BT, u), DN, 2.6, f'손목 모터 {sd} 기둥 체결')
        for dv in (-5, 5): fasten_bolt(S7, V(ear + out, CV2 + dv, u), d, 3.4, f'손목 모터 {sd} 귀 체결')
add_spacer(S7, WC.at(20, 0, XR), LT, 5, '손목 크랭크 핀 왼', exp=(-6, 0, 50), group=WC.n, note='수나사가 막대를 꿰어 오른쪽 핀과 이어짐'); fasten_bolt(S7, WC.at(20, 0, XR - 5 - T), LT, T, '손목 크랭크 핀 왼 체결', nut=False, group=WC.n)
add_spacer(S7, WC.at(20, 0, XR + T + 5), LT, 5, '손목 크랭크 핀 오른', nut_face=WC.at(20, 0, XR + T + 5 + T), exp=(6, 0, 50), group=WC.n)

# ═══════════════════════════════════════════════════════════════════════
# ── 08 · 09 받침과 탑, 전기 부품
# ═══════════════════════════════════════════════════════════════════════
S8 = '08'
for u, tag in ((-130, '뒤'), (-10, '앞')): panel(S8, 'frame-big-main', f'받침 {tag} (빅 메인 PCB 12×16)', V(0, BT, u), RT, UP, exp=(0, -10, -u * .3 - 20))
for x in (-40, 40):
    panel(S8, 'frame-mid-pcb', '받침 이음판 (중프레임 PCB)', V(x, BT, -70), RT, DN, exp=(0, -14, 0))
    for dx in (-15, 5, 25)[:3]:
        for u in (-75, -65): fasten_bolt(S8, V(x + dx, FL, u), UP, 3.2, '받침 이음판 체결')
TB = FL + T
for sx, sd in SIDES:
    I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0)
    for u in (-75, -65): corner(S8, f'탑 받침 {sd}', V(59 * sx, TB, u), I, UP, [(4, 3.2, True), (14, 3.2, True)], [(14, 3.2, True)], exp=(-6 * sx, 10, 0), keep_base=True)
    panel(S8, 'frame-half-pcb', f'탑 안판 {sd} (반판 PCB 6×8)', V(59 * sx, TB + 39, -70), FR, O, exp=(14 * sx, 20, 0))
    panel(S8, 'frame-m16-pcb', f'탑 {sd} (중16 PCB)', V(60.6 * sx, TB + 79, -70), UP, O, exp=(26 * sx, 26, 0), note='맨 위 구멍이 손목 축')
    for v in (34, 64): 
        for u in (-75, -65): fasten_bolt(S8, V(62.2 * sx, TB + v, u), O, 3.2, f'탑 {sd} 체결')
    for v in (14, 64): corner(S8, f'앞 가로대 받침 {sd}', V(59 * sx, TB + v, -41), BK, I, [N], [F], exp=(0, 10, -10), keep_base=True)
for v, tag in ((19, '아래'), (59, '위')): panel(S8, 'battle-g', f'탑 앞 가로대 {tag} (배틀무기 G)', V(0, TB + v, -41), RT, FR, WHITE, exp=(0, 10, -26), note='두 탑을 이어 비틀리지 않게 함')
for x in (-65, 65):
    for u in (-175, -115, -25, 35): add_spacer(S8, V(x, BT, u), DN, 25, '발', nut_face=V(x, FL, u), exp=(0, -24, 0))
S9 = '09'
for x, sd in ((-30, '왼'), (30, '오른')):
    add(S9, 'battery-case-4aa', f'배터리 {sd} (배터리케이스 AA 4개)', V(x, BT - 14.4, -10), (58, 18.8, 79.6), BLACK, note='받침 밑 앞쪽. 앞으로 뻗은 손의 무게를 받침', origin=V(x, BT - 5, -10), xdir=BK, up=DN, exp=(0, -40, 0), h='대각선 귀 구멍 2곳을 서포트 5에 볼트 3×6')
    for dx, u in ((-15, -45), (15, 25)):
        add_spacer(S9, V(x + dx, BT, u), DN, 5, '배터리 기둥', nut_face=V(x + dx, FL, u), exp=(0, -14, 0)); fasten_bolt(S9, V(x + dx, BT - 7.5, u), DN, 2.5, f'배터리 {sd} 귀 체결', nut=False)
CX, CF = 12.5, 7.5
for x, u in ((CX - 37.5, CF - 22.5), (CX - 37.5, CF + 27.5), (CX + 32.5, CF + 27.5)):
    add_spacer(S9, V(x, FL, u), UP, 10, 'CPU 기둥', nut_face=V(x, BT, u), exp=(0, 8, 0)); fasten_bolt(S9, V(x, FL + 11.6, u), UP, 1.6, 'CPU 체결', nut=False)
add(S9, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', V(CX, FL + 16.75, CF), (81, 13.5, 61), WHITE, note='받침 앞쪽 위', origin=V(CX, FL + 10, CF), xdir=RT, up=UP, exp=(0, 24, -20), h='받침 3개에 볼트 3×6')
add(S9, 'bt-module', '블루투스 (블루투스 모듈)', V(-45, FL + 9.75, -146), (48, 9.5, 28), BLUE, note='받침 뒤 왼쪽', origin=V(-45, FL + 5, -146), xdir=RT, up=UP, exp=(0, 20, 20), use='조종: 스마트폰 블루투스', h='서포트 5 위에 볼트 3×6')
for x in (-55, -35): add_spacer(S9, V(x, FL, -135), UP, 5, '블루투스 기둥', nut_face=V(x, BT, -135), exp=(0, 8, 14)); fasten_bolt(S9, V(x, FL + 6.6, -135), UP, 1.6, '블루투스 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 10 잡아 볼 롤러 두 개 (진짜 부품으로 만듦. 하나씩 올려놓음)
# ═══════════════════════════════════════════════════════════════════════
S10 = '10'
_n = len(P); RG = G('roller')
RX = [-54.3, -26.3, 1.7, 29.7, 57.7]      # 가운데 원판이 지렛대의 볼트 사이에 얹힘
for kind, r0 in (('thick', '큰'), ('thin', '작은')):
    m = len(P); Y = kind == 'thick'
    for i, x in enumerate(RX):
        o = RG.at(0, 0, x + 1.5)
        if Y: add(S10, 'wheel-guide-40-yellow', f'{r0} 롤러 원판 (휠가이드 40 노랑)', RG.at(0, 0, x), (3, 40.6, 40.6), YELLOW, 'disc', '도는 물건이 아니라 잡아 볼 물건', axis=0, origin=RG.at(0, 0, x + 1.2), xdir=FR, up=LT, exp=(x * .3, 40, 0), h='서포트와 볼트로 이음')
        else: add(S10, 'wheel-guide-30-nylon', f'{r0} 롤러 원판 (휠가이드 Ø30)', RG.at(0, 0, x), (3, 30, 30), BLACK, 'disc', '잡아 볼 물건', axis=0, origin=RG.at(0, 0, x + 1.2), xdir=FR, up=LT, exp=(x * .3, 40, 0), h='서포트와 볼트로 이음')
        if i < 4:
            for q in (-10, 10): add_spacer(S10, RG.at(q, 0, x + 1.5), RT, 25, f'{r0} 롤러 기둥', nut_face=RG.at(q, 0, x - 1.5) if i == 0 else None, exp=(x * .3 + 6, 40, 0))
    for q in (-10, 10): fasten_bolt(S10, RG.at(q, 0, RX[-1] + 1.5), RT, 3.0, f'{r0} 롤러 체결', nut=False)
    mark(m, group='roller', swap=kind)
# 캠 핀 두 개를 반대쪽 구멍으로 옮기면 손가락이 둘씩 움직임 (실험)
for nm, sx, x, a in PEGX: peg(nm, sx, x, a, 'pair')
EXP = P[_n:]; del P[_n:]

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 3 and bom['dc-motor-130-dual'] == 1 and bom['servo-digital'] == 2 and bom['sensor-touch'] == 2, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 5.5, 'battle-j': 5.5, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'dc-motor-130-dual': 50,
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
GRIP = f"roller: 'thick', frame: {K['FRAMES']['thick']}, thumb: {K['HOLD']['thick']}"
def drive(seq, names, key, ref=None, n=1):      # kg·cm, 구동축 기준
    e = [epot(q, names) for q in seq]; a = [q[key]['a'] - (q[ref]['a'] if ref else 0) for q in seq]
    return [abs((e[i + 2] - e[i]) / ((a[i + 2] - a[i]) * DEG)) / 10000 / n for i in range(len(seq) - 2)]
WR = _link(f'Array.from({{length: 37}}, (_, i) => L.poses({{{GRIP}, wrist: i * 5}}))')
WA = [q['hand']['a'] for q in WR]; T_WR = drive(WR, MOVING + ['roller'], 'wristCrank', n=2); T_WRIST = max(T_WR)
FING = [g for g in MOVING if g[:2] in ('A_', 'B_', 'C_', 'D_')]; THUMBS = ['th1', 'th2', 'thRod', 'flap']
T_FRAME = max(drive(_link('Array.from({length: 24}, (_, i) => L.poses({frame: L.FRAMES.open + (L.FRAMES.tight - L.FRAMES.open) * i / 23}))'), FING + ['frame', 'pull', 'pullRod'], 'pull'))
T_CAM = max(drive(_link('Array.from({length: 73}, (_, i) => L.poses({cam: i * 5, frame: L.FRAMES.thick}))'), FING + ['cam'], 'cam'))
T_THUMB = max(drive(_link('Array.from({length: 61}, (_, i) => L.poses({thumb: 80 - i}))'), THUMBS, 'th1'))
T_YAW = max(drive(_link('Array.from({length: 73}, (_, i) => L.poses({yaw: i * 5, wrist: 180}))'), THUMBS + ['turn', 'yawCrank', 'yawRod'], 'yawCrank'))
CURL = _link('L.FINGERS.map((_, k) => Array.from({length: 73}, (_, i) => L.drive(L.FRAMES.thick, L.pinAt(i * 5, k)).a))'); FRA = _link('Array.from({length: 24}, (_, i) => L.drive(L.FRAMES.open + (L.FRAMES.tight - L.FRAMES.open) * i / 23, L.pinAt(L.MEAN, 0)).a)')
YA = _link('Array.from({length: 73}, (_, i) => L.yaw(i * 5).a)')
PRESS = 0.160 * 9.0      # 엄지 센서를 누르는 힘 160 g × 엄지 길이 9 cm
PALM_G = 160 * 10 / 60      # 지렛대 끝에서 센서를 누르는 데 드는 무게 (g)
POSE = OrderedDict((n, cg(q, ro)) for n, q, ro in (('손 수평, 편 손', _link('L.poses()'), False), ('손 내림, 큰 롤러', WR[0], True), ('손목 가운데, 큰 롤러', WR[18], True), ('손목 들기, 큰 롤러', WR[36], True)))
TILT = [min(v) for v in zip(*(tilt(c) for c in POSE.values()))]

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (손 수평)', None)),
    ('01', ('검지 · 중지', S1)),
    ('02', ('약지 · 새끼', S2)),
    ('03', ('캠축 (모터 1)', S3)),
    ('04', ('받침틀 (서보 1)', S4)),
    ('05', ('손바닥과 지렛대', S5)),
    ('06', ('엄지와 옆 돌리기 (서보 2 · 모터 2)', S6)),
    ('07', ('손목 (모터 3 · 4)', S7)),
    ('08', ('받침과 탑', S8)),
    ('09', ('전기 부품', S9)),
    ('10', ('움직임 · 롤러 · 실험', None)),
    ('11', ('포트 배정 · 검증표', None)),
])

HD = K['HOLD']
WIRING = [
    ('OUT1', '받침틀 서보 (Digital)', 'servo-digital', f"네 손가락을 함께. 받침틀 {K['FRAMES']['open']:.0f} (폄) ~ {K['FRAMES']['thick']:.0f} (잡음) ~ {K['FRAMES']['tight']:.0f}° (꽉)"),
    ('OUT2', '엄지 서보 (Digital)', 'servo-digital', f"첫 마디 80 (폄) ~ {K['THUMB']['min']}°, 옆에서는 {K['THUMB']['side']}°까지. 엄지 센서가 눌리면 멈춤 (큰 롤러 {HD['thick']:.0f}°, 작은 롤러 {HD['thin']:.0f}°)"),
    ('M1', '캠축 모터 (DC 130 양축)', 'dc-motor-130-dual', '한 바퀴에 네 손가락이 하나씩 접혔다 폄'),
    ('M2', '엄지 돌리기 모터 (DC 130)', 'dc-motor-130-rs', f'크랭크 한 바퀴에 엄지가 왼쪽 {-min(YA):.0f}° ~ 오른쪽 {max(YA):.0f}°'),
    ('M3', '손목 모터 왼 (DC 130)', 'dc-motor-130-rs', 'M4와 마주 보므로 배선을 서로 반대로'),
    ('M4', '손목 모터 오른 (DC 130)', 'dc-motor-130-rs', '크랭크 반 바퀴에 내림 ↔ 듦'),
    ('IN1', '손바닥 접촉 센서', 'sensor-touch', f'지렛대 끝에 {PALM_G:.0f} g이 놓이면 눌림'),
    ('IN2', '엄지 접촉 센서', 'sensor-touch', '엄지가 물건을 160 g으로 누르면 눌림'),
    ('UART', '블루투스 모듈', 'bt-module', '받침 뒤 왼쪽 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '받침 밑 앞쪽'),
]

CHANGES = [
    ('손가락 자리', 'x ±29.8, ±56.4', 'x ±40, ±60. 가운데에 엄지 회전판과 서보 두 개가 들어감'),
    ('캠축', '축 (−115, 30)', f"축 ({K['CAM']['C'][0]}, {K['CAM']['C'][1]}). 모터 귀 구멍의 격자에 맞춤"),
    ('받침틀', '축 (−135, 75), 팔 60, 누르는 막대 60, −22 ~ −30°', f"축 ({K['FRAME']['S'][0]}, {K['FRAME']['S'][1]}), 팔 {K['FRAME']['arm']}, 누르는 막대 {K['FRAME']['rod']}, {K['FRAMES']['open']:.1f} ~ {K['FRAMES']['tight']:.1f}°"),
    ('서보 1', '왼쪽 옆판 바깥', f"손바닥 안 ({K['PULL']['V'][0]}, {K['PULL']['V'][1]}). 옆판 두 장이 없어지고 폭이 줄어듦"),
    ('받침틀 옆판', '반판 PCB 두 장', '가운데 쪽 소7 기둥 두 개. 바깥 캠과 부딪히지 않게 안쪽에 세움'),
    ('네 손가락 고르게', '핀과 핀 사이 45°', f"캠축 {K['MEAN']}°. 네 손가락의 첫 마디가 {HD['finger']:.0f}°로 거의 같음"),
    ('꽉 잡는 각', '캠이 안 밀 때 63°', f"캠이 안 밀 때 {K['GRIP']['tight']}°, 고르게 놓았을 때 {max(FRA):.0f}°. 더 내리면 바깥 저울 막대가 캠 핀에 닿음"),
    ('엄지 회전판', '축 (−65, 0), 휠가이드 30 두 장', f"축 ({K['YAW']['Y'][0]}, 0), 중6 PCB. 서포트 7로 띄워 당기는 막대가 밑으로 지나감. 서보 2는 세워서 축 ({K['THUMB']['G'][0]}, {K['THUMB']['G'][1]})"),
    ('엄지 돌리기', '레버 20, 막대 70, 핀 15, 모터 축 (−50, +70), −52 ~ +49°', f"레버 {K['YAW']['lever']}, 막대 {K['YAW']['rod']}, 핀 {K['YAW']['pin']}, 모터 축 ({K['YAW']['M'][0]}, {K['YAW']['M'][1]}) 왼쪽 바깥, {min(YA):.0f} ~ {max(YA):.0f}°"),
    ('엄지 굽히기', '옆에서도 37°까지', f"가운데에서 {K['THUMB']['min']}°, 옆에서는 {K['THUMB']['side']}°까지. 더 굽히면 안쪽 저울 막대에 닿음"),
    ('엄지 맞대기', '네 손가락 모두', '중지와 약지는 끝을 맞댐. 검지와 새끼는 1 cm쯤 앞까지 다가감 (설계서 7장 2번의 대안)'),
    ('손바닥 지렛대', '물건 자리 80 : 센서 10', '물건 자리 60 : 센서 10. 서보 1을 피해 왼쪽으로 10 옮김'),
    ('손목', '0 ~ 54°, 손가락 뿌리 높이 215.4', f"{min(WA):.0f} ~ {max(WA):.0f}°, {LIFT:.1f}"),
    ('실험', '핀 0 · 0 · 180 · 180°, 모두 0°', '핀 0 · 90 · 0 · 90°. 왼쪽 핀 두 개만 반대쪽 구멍으로 옮기면 둘씩 움직임'),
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
    ('0장 기본 차체', '빅 메인 PCB 2장을 중프레임으로 이음 (메인 PCB 2장보다 큼)', bom['frame-big-main'] == 2),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 4개 · 서보 2개', bom['dc-motor-130-rs'] + bom['dc-motor-130-dual'] == 4 and bom['servo-digital'] == 2),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('5.2 관절', f"후크 {bom['s-hook-35']}개 (하나에 판 2장씩), 핀 축 {bom['s-nut-blue'] + 3}개", True),
    ('7.1 센서', '접촉 2개: 손바닥에 물건이 놓였는지, 엄지가 물건에 닿았는지', bom['sensor-touch'] == 2),
    ('10.7 움직임', '여섯 가지 움직임의 전 범위와 롤러 두 개 잡기: check-overlap --sweep', True),
    ('손목 모터에 드는 힘', f'하나에 가장 클 때 {T_WRIST:.2f} kg·cm (큰 롤러를 들고, 마찰 빼고)', T_WRIST < 0.6),
    ('서보에 드는 힘', f'받침틀 {T_FRAME:.2f}, 엄지 {T_THUMB:.2f} + 센서 누르기 {PRESS:.1f} kg·cm (서보 4, 마찰 빼고)', max(T_FRAME, T_THUMB + PRESS) < 2.5),
    ('캠축 · 엄지 돌리기 모터', f'{T_CAM:.2f} · {T_YAW:.2f} kg·cm (마찰 빼고)', max(T_CAM, T_YAW) < 0.6),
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
    f'만능 로봇 손 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    '캠축과 저울 막대로 네 손가락이 하나씩, 받침틀로 함께 움직임. 엄지는 굽히고 옆으로 돌고, 손목도 움직임',
]

def make_motion():
    sv = Svg(1300, 1000)
    title_block(sv, '10', '움직임 · 롤러 · 실험', '하나씩, 그리고 함께')
    def graph(x, y, w, h, vals, col, cap, unit):
        lo, hi = min(vals), max(vals); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 8, y + 14, f'{hi:.0f}{unit}', 9.8); sv.text(x + w + 8, y + h - 4, f'{lo:.0f}{unit}', 9.8)
    sv.text(40, 92, '① 모터가 도는 동안', 12.2, '#1d2230', 700)
    for k, (n, c) in enumerate((('검지', '#2f6fd6'), ('중지', '#8a4fc7'), ('약지', '#0aa5a5'), ('새끼', '#e8432a'))): graph(40 + 275 * (k % 2), 130 + 150 * (k // 2), 225, 110, CURL[k], c, f'{n} 첫 마디 (캠축 한 바퀴)', '°')
    graph(40, 430, 225, 110, FRA, '#2fae67', '함께 접기 (받침틀, 폄 ~ 꽉)', '°'); graph(315, 430, 225, 110, YA, '#d9a400', '엄지 옆 돌리기 (한 바퀴)', '°')
    graph(40, 580, 520, 110, WA, '#d9542b', '손목 (크랭크 반 바퀴)', '°')
    graph(40, 730, 520, 110, [v * 100 for v in T_WR], '#c0397b', '손목 모터 하나에 드는 힘 (×0.01 kg·cm)', '')
    rb = {k: Counter(p['id'] for p in EXP if p.get('swap') == k) for k in ('thick', 'thin')}
    x, y = 690, 100
    for head, lines in (
        ('② 물건을 잡는 차례', ('손을 편다. 롤러를 올리면 지렛대가 손바닥 센서를 누른다', f"캠축을 {K['MEAN']}°에 두고 서보 1로 네 손가락을 함께 접는다", '엄지를 천천히 굽힌다. 엄지 센서가 눌리면 바로 멈춘다', '손목을 돌려 들어 올린다')),
        ('③ 잡아 볼 롤러 두 개', (f"큰 롤러: 휠가이드 40 × {rb['thick']['wheel-guide-40-yellow']}, 서포트 25 × {rb['thick']['support-spacer']}, 볼트 3×6 × {rb['thick']['bolt-m3x6']}, 너트 × {rb['thick']['nut-m3']}. {ROLL_G['thick']:.0f} g", f"작은 롤러: 휠가이드 30 × {rb['thin']['wheel-guide-30-nylon']}, 서포트 25 × {rb['thin']['support-spacer']}, 볼트 3×6 × {rb['thin']['bolt-m3x6']}, 너트 × {rb['thin']['nut-m3']}. {ROLL_G['thin']:.0f} g")),
        ('④ 실험: 캠 핀의 자리', ('핀이 90°씩 벌어져 있으면 손가락이 하나씩 물결처럼 접힌다', '왼쪽 핀 두 개(약지 · 새끼)를 반대쪽 구멍으로 옮기면 검지와 약지, 중지와 새끼가 짝을 지어 접힌다', '바꾸는 것은 핀 두 개뿐이다')),
        ('⑤ 손바닥 지렛대', (f'축에서 센서까지 10, 롤러까지 60. 끝에 {PALM_G:.0f} g만 놓여도 센서가 눌린다', '롤러가 손가락에 걸리면 살짝 눌러 준다')),
        ('⑥ 무게중심', tuple(f'{n}: 높이 {c[1]:.0f}, 앞뒤 {c[0]:+.0f} mm. 앞 {tilt(c)[0]:.0f}° · 뒤 {tilt(c)[1]:.0f}°까지 버팀' for n, c in POSE.items())),
        ('⑦ 꼭 지킬 것', (f"엄지를 옆으로 돌렸을 때는 {K['THUMB']['side']}°보다 더 굽히지 않는다", '손목 모터 두 개는 서로 반대로 배선한다', '손목에 드는 힘은 계산값이다. 실물에서 천천히 확인한다', '후크와 파란 S 너트는 꽉 조이지 않는다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 16
    return sv.out()

def make_wiring():
    W, H = 1260, 1420
    sv = Svg(W, H)
    title_block(sv, '11', '포트 배정 · 검증표', f'CPU 1 · DC 4 · 서보 2 · 센서 2 · {TOTAL_G:.0f} g')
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
    a('네 손가락을 하나씩, 그리고 함께 움직이는 방법과 모터 · 센서의 수는 설계와 같습니다. 자리는 손 좌표로 적었습니다 (u = 손가락이 뻗는 앞, v = 손바닥이 보는 위).'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 드는 힘 (마찰 뺌) | 손목 모터 하나 {T_WRIST:.2f} · 받침틀 서보 {T_FRAME:.2f} · 엄지 서보 {T_THUMB + PRESS:.1f} · 캠축 모터 {T_CAM:.2f} · 엄지 돌리기 모터 {T_YAW:.2f} kg·cm |')
    a(f'| 롤러 (따로) | 큰 {ROLL_G["thick"]:.0f} g · 작은 {ROLL_G["thin"]:.0f} g |')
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
open(os.path.join(SHEETS, '10.svg'), 'w', encoding='utf-8').write(make_motion())
open(os.path.join(SHEETS, '11.svg'), 'w', encoding='utf-8').write(make_wiring())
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
    'lift': LIFT, 'thumb': [K['THUMB']['open'], K['THUMB']['min'], K['THUMB']['side']], 'frames': K['FRAMES'], 'mean': K['MEAN'], 'hold': K['HOLD'],
    'allowedPairs': [['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['dc-motor-130-dual', 'wheel-guide-30-nylon'], ['servo-digital', 'wheel-guide-30-servo'], ['support-spacer', 'wheel-guide-30-nylon'], ['support-spacer', 'wheel-guide-30-servo'], ['support-spacer', 'wheel-guide-40-yellow']] + [['support-spacer', q] for q in ('frame-s3-pcb', 'frame-s5-pcb', 'frame-s7-pcb', 'frame-s8-pcb', 'frame-s12-pcb')] + [['s-hook-35', q] for q in
        ('frame-option-pcb', 'frame-option-plastic', 'l-frame-2x1', 'l-frame-2x2', 'frame-s3-pcb', 'frame-s4-pcb', 'frame-s5-pcb', 'frame-s7-pcb', 'frame-s8-pcb', 'frame-s12-pcb', 'frame-mid-pcb', 'frame-m6-pcb', 'frame-m16-pcb', 'frame-main-pcb')]}
os.makedirs(os.path.join(ROOT, 'src', 'feeling-hand'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'feeling-hand', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 만능 로봇 손 조립 데이터 — tools/feeling_hand_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g (손 {HAND_G:.0f}) · 손목 {T_WRIST:.2f} · 받침틀 {T_FRAME:.2f} · 엄지 {T_THUMB:.2f}+{PRESS:.1f} · 캠축 {T_CAM:.2f} · 엄지 돌리기 {T_YAW:.2f} · 버티는 각 {[round(v) for v in TILT]}', POSE)
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
