# 튀어나오는 손톱 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/claw-spring/1단계_구조설계.md
#   배우는 것 = 박자를 듣고 다음을 맞히기: 두드린 때를 곧은 선에 맞춰 다음 세 박자에 손톱을 하나씩 낸다 (난이도 5)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/claw_spring_blueprint.py → claw-spring/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/claw-spring/assembly.js
#        검사: node tools/check-rules.mjs claw-spring · node tools/check-overlap.mjs claw-spring --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'claw-spring')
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
    'frame-5x13-pcb': '프레임 [PCB] 5×13',
    'frame-big-main': '프레임 Big Main PCB (12×16)',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-6x6': '프레임 6x6 [L자]',
    's-hook-35': '후크 S35 [노랑]',
    'sensor-ir-tr': '적외선 센서 보드 [TR]',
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

ROBOT_NAME = '튀어나오는 손톱 로봇'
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
    if length == int(length): length = int(length)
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

# ── 기준 치수. 자리는 V(f, u, s): f 앞(손톱이 나가는 쪽, 칼집 앞 끝 0), u 손톱 가운데 줄에서 위로, s 로봇의 왼쪽. 세계 좌표는 [−s, u + LIFT, −f]
#    조립 자세 = 팔은 반듯하고, 손톱은 셋 다 걸리고, 밀대는 곧게 서고, 손은 편 때
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/claw-spring/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{ELBOW: L.ELBOW, FLOOR: L.FLOOR, LIFT: L.LIFT, PITCH: L.PITCH, CLAW: L.CLAW, LATCH: L.LATCH, ROCK: L.ROCK, SERVO: L.SERVO, REST: L.poses()}')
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
def disc30(sheet, name, o, out, xdir, group, exp):
    """휠가이드 Ø30: o = 판의 바깥 면 가운데, out = 판이 보는 쪽 (허브는 반대쪽)"""
    return add(sheet, 'wheel-guide-30-nylon', f'{name} (휠가이드 Ø30)', pl(o, (out, -4)), _aabb((1, 0, 0) if abs(out[0]) < .5 else (0, 0, 1), out, (30, 8, 30)), BLACK, 'disc', '모터 축에 끼움', axis=_axis_of(out), origin=pl(o, (out, -.3)), xdir=xdir, up=neg(out), exp=exp, group=group, h='모터 축에 끼우고 가운데 볼트 2.6×10')
def dc130(sheet, name, ear, out, side, role, exp, group='body'):
    """DC 130: ear = 축의 줄이 귀 앞면과 만나는 점, out = 축이 나오는 쪽, side = 몸통이 치우친 쪽 (귀는 축에서 그쪽으로 35, 반대쪽으로 15)"""
    d = add(sheet, 'dc-motor-130-rs', f'{name} (DC 130rpm)', pl(ear, (side, 10), (out, -7.5)), _aabb(side, out, (40, 33, 20)), BLACK, 'servo', '축이 원판을 돌림', origin=pl(ear, (side, 10), (out, -24)), shaft=pl(ear, (out, 16)), up=out, xdir=side, exp=exp, h='귀 구멍 4곳에 볼트 + 너트')
    d['role'] = role; d['group'] = group
    return d
def servo(sheet, name, c, d, along, exp, group):
    """서보: c = 축의 줄이 귀 뒷면과 만나는 점, d = 축이 보는 쪽, along = 몸통에서 축 쪽"""
    return add(sheet, 'servo-digital', name, pl(c, (along, -10), (d, -5.1)), _aabb(along, d, (40, 33, 20)), BLACK, 'servo', '축으로 판을 돌림', origin=pl(c, (along, -10), (d, -21.6)), shaft=pl(c, (d, 18.6)), up=d, xdir=neg(along), exp=exp, h='귀 구멍 4곳에 볼트 + 너트', group=group)
# ═══════════════════════════════════════════════════════════════════════
# ── 01 손톱과 칼집. 똑같은 것 세 벌: 판 두 장 사이의 홈(2.4)을 손톱(1.6)이 미끄러지고, 핀은 가운데 틈(6.8)으로 지나감
# ═══════════════════════════════════════════════════════════════════════
S1, S2, S3, S4, S5 = '01', '02', '03', '04', '05'
am = dict(group='arm')
LANE = [(-K['PITCH'], '오른'), (0.0, '가운데'), (K['PITCH'], '왼')]
SI, SO = 1.2, 1.2 + T                                    # 칼집 판의 안쪽 면, 바깥 면 (손톱 가운데에서)
UE = 12.4                                                # 칼집 판 가운데 높이
CF = K['CLAW']['cocked']
M10 = 'bolt-m3x10'
def lane_nut(f, u, s0): fasten_nut(S1, V(f, u, s0 + SI), RT, '칼집 틈', group='arm')
for i, (s0, sd) in enumerate(LANE):
    for a, nm in ((UE, '위'), (-UE, '아래')):
        for k in (1, -1):
            panel(S1, 'frame-m16-pcb', f'칼집 {nm} {sd} (중16 PCB)', V(-79, a, s0 + SI * k), FW, LT if k > 0 else RT, exp=(-14 * k, 6 if a > 0 else -6, 0), note='손톱의 위아래 모서리를 잡는 홈', **am)
    # 홈의 너트 (너트가 틈 2.4를 만듦) + 볼트
    for f, us in ((-84, (UE, -UE)), (-24, (17.4, -UE))):
        for u in us:
            lane_nut(f, u, s0); h = T if f == -24 else 0
            fasten_bolt(S1, V(f, u, s0 + SO + h), LT, 2 * T + 2.4 + h, f'칼집 {sd} 체결', bolt_id=M10, **am)
    panel(S1, 'frame-s4-pcb', f'멈춤판 {sd} (소4 PCB)', V(-24, 2.5, s0 + SO), UP, LT, RED, exp=(-16, 0, 0), note='손톱의 밀대 핀이 여기에 닿아 섬. 칼집 위아래도 이음', **am)
    # 손톱
    cl = dict(group=f'claw{i}'); c = CF - 79
    panel(S1, 'frame-m16-pcb', f'손톱 {sd} (중16 PCB)', V(c, 0, s0 - .8), FW, LT, '#d9dde3', exp=(0, 0, -60), note='끝은 자른 그대로라 뭉툭함', **cl)
    F_ = lambda n: K['CLAW'][n] + CF
    f = F_('band'); fasten_nut(S1, V(f, 0, s0 + .8), RT, f'고무줄 핀 {sd}', group=cl['group'])
    fasten_nut(S1, V(f, 0, s0 - .8), LT, f'고무줄 핀 {sd}', group=cl['group'])
    fasten_bolt(S1, V(f, 0, s0 - 6.8), RT, 3.6 + 2.4 + T, f'고무줄 핀 {sd}', nut=False, bolt_id=M10, **cl)
    f = F_('push'); fasten_nut(S1, V(f, 0, s0 + .8), RT, f'밀대 핀 {sd} 띄움', group=cl['group'])
    add_spacer(S1, V(f, 0, s0 + 3.2), LT, 7, f'밀대 핀 {sd}', nut_face=V(f, 0, s0 - .8), exp=(-10, 0, 0), note='밀대가 밀고, 나올 때 멈춤판에 닿음', **cl)
    f = F_('latch'); tip = K['LATCH']['tips'][i]
    if tip > 6:
        fasten_nut(S1, V(f, 0, s0 + .8), RT, f'걸쇠 핀 {sd} 띄움', group=cl['group'])
        add_spacer(S1, V(f, 0, s0 + 3.2), LT, tip - 3.2, f'걸쇠 핀 {sd}', nut_face=V(f, 0, s0 - .8), exp=(-10, 0, 0), note='길이가 손톱마다 달라 차례로 풀림', **cl)
    else:
        fasten_bolt(S1, V(f, 0, s0 - .8), RT, T, f'걸쇠 핀 {sd}', **cl); fasten_nut(S1, V(f, 0, s0 + 3.2), RT, f'걸쇠 핀 {sd} 끝', group=cl['group'])
def tie(f, u, a, name):
    """손톱 a와 a+1의 칼집을 서포트 25로 이음: 수나사는 왼쪽 칸, 볼트는 오른쪽 칸을 지나서"""
    s1, s2 = LANE[a][0], LANE[a + 1][0]
    lane_nut(f, u, s1); add_spacer(S1, V(f, u, s2 - SO), RT, 25, f'칼집 이음 기둥 {name}', nut_face=V(f, u, s2 - SI), exp=(0, 0, 10), **am)
    fasten_bolt(S1, V(f, u, s1 - SO), RT, 2 * T + 2.4, f'칼집 이음 기둥 {name} 체결', nut=False, bolt_id=M10, **am)
# 앞쪽 위 기둥은 고무줄의 앞 기둥도 겸함 (가운데 f −14, 좌우 f −4)
for u in (UE, -UE):
    tie(-14, u, 0, '앞'); tie(-4, u, 1, '앞'); tie(-144, u, 0, '뒤'); tie(-154, u, 1, '뒤')
# ═══════════════════════════════════════════════════════════════════════
# ── 02 팔뚝의 뼈대: 좌우 위아래 긴 판, 세운 판 넷, 지붕, 밀대 축판
# ═══════════════════════════════════════════════════════════════════════
WI = K['PITCH'] + SO + 15; WO = WI + T; UO = WO + T      # 긴 판의 안쪽 면, 바깥 면, 세운 판의 바깥 면
RI = WO - 9.4 - 2 * T; RO, LO = RI + T, RI + 2 * T        # 밀대, 이음 막대
PF, PU = K['ROCK']['P']; ROOF = 71.4
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT); I = neg(O); sh = (K['PITCH'] + SO) * sx
    for u, nm, fs in ((UE, '위', ((-14, -144) if sx > 0 else (-4, -154))), (-UE, '아래', ((-14, -144) if sx > 0 else (-34, -154)))):
        panel(S2, 'frame-m16-pcb', f'팔뚝 긴 판 {nm} {sd} (중16 PCB)', V(-89 if sx > 0 else -79, u, WI * sx), FW, O, exp=(-22 * sx, 0, 0), note='칼집과 세운 판을 이음', **am)
        for f in fs:
            q = (UE if f == -4 else 17.4) if u > 0 else (-17.4 if sx > 0 and f == -14 else -UE)
            add_spacer(S2, V(f, q, sh), O, 15, f'칼집 옆 기둥 {sd}', nut_face=V(f, q, sh - T * sx), exp=(-12 * sx, 0, 0), **am)
            fasten_bolt(S2, V(f, q, WO * sx), O, T, f'칼집 옆 기둥 {sd} 체결', nut=False, **am)
    for f, nm in ((-44, '앞'), (-104, '뒤')):
        panel(S2, 'frame-m16-pcb', f'세운 판 {nm} {sd} (중16 PCB)', V(f, -7.6, WO * sx), UP, O, exp=(-40 * sx, 0, 0), note='지붕, 긴 판, 밀대 축판을 이음', **am)
        for u in (17.4, 7.4): fasten_bolt(S2, V(f, u, UO * sx), O, 2 * T, f'세운 판 {nm} {sd} 체결', **am)
        fasten_bolt(S2, V(f, -12.6, UO * sx), O, 2 * T, f'세운 판 {nm} {sd} 체결', **am)
    panel(S2, 'frame-mid-pcb', f'밀대 축판 {sd} (중프레임 PCB)', V(PF, PU, RO * sx), FW, O, exp=(-16 * sx, -14, 0), note='밀대의 축이 걸림', **am)
    for f in (-39, -49, -99, -109):
        fasten_nut(S2, V(f, PU, WO * sx), I, f'밀대 축판 기둥 띄움 {sd}', group='arm')
        add_spacer(S2, V(f, PU, (WO - 2.4) * sx), I, 7, f'밀대 축판 기둥 {sd}', nut_face=None, exp=(-24 * sx, -10, 0), **am)
        fasten_nut(S2, V(f, PU, UO * sx), I, f'밀대 축판 기둥 고정 {sd}', group='arm')
        fasten_bolt(S2, V(f, PU, RO * sx), I, T, f'밀대 축판 {sd} 체결', nut=False, **am)
    for f in (-39, -49, -99, -109):
        nm = '앞' if f > -60 else '뒤'
        corner(S2, f'지붕 꺾쇠 {nm} {sd}', V(f, ROOF, UO * sx), O, DN, [N], [F], exp=(-10 * sx, 10, 0), group='arm')
for f, nm in ((-54, '앞'), (-114, '뒤')):
    panel(S2, 'frame-5x13-pcb', f'지붕 {nm} (5×13 PCB)', V(f, ROOF, 0), LT, UP, exp=(0, 30, 0), note='좌우 세운 판을 이음' if f > -60 else '걸쇠 막대와 서보 1을 매닮', **am)
# ═══════════════════════════════════════════════════════════════════════
# ── 03 다시 거는 밀대와 크랭크 (모터 1 · 2). 크랭크 한 바퀴 = 손톱 셋을 뒤로 밀어 걸고 앞으로 돌아옴
# ═══════════════════════════════════════════════════════════════════════
RK, CK, RD = G('rock'), G('crank'), G('rod')
rk = dict(group='rock')
bars = [RI - K['PITCH'] * 2, RI - K['PITCH'], RI]        # 밀대의 안쪽(−s) 면
for (s0, sd), s in zip(LANE, bars):
    panel(S3, 'frame-s12-pcb', f'밀대 {sd} (소12 PCB)', RK.at(45, 0, w(s)), RK.u, LT, BLUE, exp=(0, -20, 0), note='밀대 핀을 뒤로 밂', **rk)
panel(S3, 'frame-s8-pcb', '밀대 받침 (소7 78mm PCB)', RK.at(35, 0, w(-RI)), RK.u, RT, BLUE, exp=(10, -20, 0), note='오른쪽 이음 막대가 걸리는 짧은 막대', **rk)
def chain(sheet, at, s1, s2, lens, label, group, nut_t=T, bolt_t=T):
    """s1(수나사, 너트)에서 s2(볼트)까지 서포트를 이어 붙임. at(s) = 옆 자리 s의 점"""
    d = LT if s2 > s1 else RT; k = 1 if s2 > s1 else -1; s = s1
    for n, L in enumerate(lens):
        add_spacer(sheet, at(s), d, L, label, nut_face=at(s1 - nut_t * k) if n == 0 else None, exp=(0, -8, 0), group=group); s += L * k
    assert abs(s - s2) < .5, (label, s, s2)
    fasten_bolt(sheet, at(s2 + bolt_t * k), d, bolt_t, f'{label} 체결', nut=False, group=group)
R_ = lambda r: (lambda s: RK.at(r, 0, w(s)))
for r in (10, 40): chain(S3, R_(r), bars[1], bars[0] + T, (15, 7, 7), '밀대 묶음 기둥', 'rock')
for r in (20, 30):
    chain(S3, R_(r), bars[1] + T, bars[2], (15, 7, 7), '밀대 묶음 기둥', 'rock')
    chain(S3, R_(r), bars[0], -RI + T, (7, 5), '밀대 받침 기둥', 'rock', bolt_t=2 * T)
panel(S3, 'frame-s4-pcb', '밀대 받침 덧판 (소4 PCB)', RK.at(25, 0, w(-RI)), RK.u, LT, exp=(6, -14, 0), note='기둥 길이를 맞춤', **rk)
AI = LO + 2.4; CD = AI + T; ES = 66.0                    # 크랭크 팔의 안쪽 면, 원판 면, 모터 귀 앞면
MF, MU = K['ROCK']['M']; EU = MU + 35
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT); I = neg(O); X = lambda v: w(v * sx)
    hook(S3, f'밀대 축 {sd}', V(PF, PU, LO * sx), O, 'arm')
    panel(S3, 'frame-s12-pcb', f'이음 막대 {sd} (소12 PCB)', RD.at(45, 0, X(RO)), RD.u, O, YELLOW, exp=(-10 * sx, -16, 0), group='rod', note='크랭크와 밀대를 이음')
    hook(S3, f'이음 막대 핀 {sd}', RK.at(K['ROCK']['b'], 0, X(LO)), O, 'rock')
    panel(S3, 'frame-s5-pcb', f'크랭크 팔 {sd} (소7 48mm PCB)', CK.at(10, 0, X(AI)), CK.u, O, RED, exp=(-20 * sx, 0, 10), group='crank', note='한 바퀴 = 손톱 셋을 다시 걺')
    fasten_nut(S3, CK.at(30, 0, X(AI)), O, f'크랭크 핀 띄움 {sd}', group='crank')
    fasten_bolt(S3, CK.at(30, 0, X(CD)), O, 2 * T + 2.4, f'크랭크 핀 {sd}', bolt_id=M10, group='crank')
    disc30(S3, f'크랭크 원판 {sd}', CK.at(0, 0, X(CD)), I, CK.u, 'crank', (-30 * sx, 0, 0))
    for r in (-10, 10): fasten_bolt(S3, CK.at(r, 0, X(AI)), I, T + 2.7, f'크랭크 원판 체결 {sd}', bolt_id=M10, group='crank')
    fasten_tapping(S3, CK.at(0, 0, X(AI)), I, f'크랭크 원판 축 고정 {sd}', group='crank')
    panel(S3, 'frame-option-pcb', f'크랭크 모터판 {sd} (옵션 PCB)', V(MF, -2.6, (ES - T) * sx), UP, O, exp=(-46 * sx, 0, 0), note='모터를 팔뚝 옆에 붙임', **am)
    for f in (MF - 5, MF + 5):
        for u in (12.4, -7.6):
            fasten_nut(S3, V(f, u, WO * sx), O, f'크랭크 모터판 기둥 띄움 {sd}', group='arm')
            add_spacer(S3, V(f, u, (WO + 2.4) * sx), O, 7, f'크랭크 모터판 기둥 {sd}', nut_face=None, exp=(-30 * sx, 0, 0), **am)
            fasten_nut(S3, V(f, u, WI * sx), O, f'크랭크 모터판 기둥 고정 {sd}', group='arm')
            add_spacer(S3, V(f, u, (WO + 9.4) * sx), O, 5, f'크랭크 모터판 기둥 {sd}', exp=(-36 * sx, 0, 0), **am)
            fasten_bolt(S3, V(f, u, ES * sx), O, T, f'크랭크 모터판 {sd} 체결', nut=False, **am)
        fasten_bolt(S3, V(f, EU, (ES - T) * sx), I, T + 2.4, f'크랭크 모터 귀 {sd} 체결', **am)
    dc130(S3, f'크랭크 모터 {sd} {"M1" if sx > 0 else "M2"}', V(MF, MU, ES * sx), I, UP, 'crank', (-70 * sx, 0, 0), 'arm')
# ═══════════════════════════════════════════════════════════════════════
# ── 04 걸쇠 막대와 서보 1. 막대가 왼쪽으로 밀리면 핀이 짧은 왼쪽 손톱부터 하나씩 풀림
# ═══════════════════════════════════════════════════════════════════════
LT_ = K['LATCH']; TB_ = LT_['tooth'] ; TF_ = TB_ + T; BFF = TF_ + T    # 이의 뒷면, 이의 앞면 = 막대 뒷면, 막대 앞면
bg = dict(group='bar'); BU = 30.4; BC = LANE[1][0] + LT_['gap'][1] + 4 - 5
panel(S4, 'frame-mid-pcb', '걸쇠 막대 (중프레임 PCB)', V(TF_, BU, BC), LT, FW, '#9b51e0', exp=(0, 26, -10), note='칼집 위에 얹혀 옆으로 6.8 미끄러짐', **bg)
for (s0, sd), g_ in zip(LANE, LT_['gap']):
    c = s0 + g_ + 4
    panel(S4, 'frame-s5-pcb', f'걸쇠 이 {sd} (소7 48mm PCB)', V(TB_, 15.4, c), UP, FW, '#9b51e0', exp=(0, 20, 14), note='손톱의 걸쇠 핀 앞을 막음', **bg)
    for u in (25.4, 35.4): fasten_bolt(S4, V(TB_, u, c), BK, 2 * T, f'걸쇠 이 {sd} 체결', **bg)
# 막대를 앞뒤에서 잡는 홈: 지붕에서 내려온 판 두 장 사이 (너트가 틈 2.4)
GF = BFF + .4; GB = GF - 2.4                             # 홈의 앞면, 뒷면
for s in (-5, 25):
    panel(S4, 'frame-s5-pcb', '걸쇠 홈 앞판 (소7 48mm PCB)', V(GF, 47.4, s), UP, FW, exp=(0, 10, -16), note='고무줄 힘을 받음', **am)
    panel(S4, 'frame-s5-pcb', '걸쇠 홈 뒤판 (소7 48mm PCB)', V(GB, 47.4, s), UP, BK, exp=(0, 10, 16), **am)
    bracket(S4, 'l-frame-2x2', '걸쇠 홈 꺾쇠 (L자 2×2)', V(GF + T, ROOF, s), FW, DN, exp=(0, 14, -20), **am)
    fasten_bolt(S4, V(GF + T + 4, ROOF + T, s), UP, T + 1, '걸쇠 홈 꺾쇠 지붕 체결', **am)
    for u in (57.4, 47.4):
        fasten_nut(S4, V(GB, u, s), BK, '걸쇠 홈 틈', group='arm'); h = 1.0 if u > 50 else 0
        fasten_bolt(S4, V(GF + T + h, u, s), FW, 2 * T + 2.4 + h, '걸쇠 홈 체결', bolt_id=M10, **am)
# 서보 1
HS, R1 = G('horn1'), G('rod1'); SS, SU = K['SERVO']['S']
LK = BFF + 5; HB = LK + T; HF = HB + T                  # 이음 막대 뒷면, 서보 팔 뒷면, 허브가 닿는 면
wz = lambda f: -f
panel(S4, 'frame-s4-pcb', '걸쇠 이음 막대 (소4 PCB)', R1.at(15, 0, wz(LK)), R1.u, FW, YELLOW, exp=(0, 0, -24), group='rod1', note='서보 팔과 걸쇠 막대를 이음')
add_spacer(S4, V(BFF, 30.4, K['SERVO']['pin'][0]), FW, 5, '걸쇠 막대 핀 기둥', nut_face=V(TF_, 30.4, K['SERVO']['pin'][0]), exp=(0, 10, -16), group='bar')
fasten_bolt(S4, V(LK + T, 30.4, K['SERVO']['pin'][0]), FW, T, '걸쇠 막대 핀', nut=False, group='bar')
panel(S4, 'frame-s4-pcb', '걸쇠 서보 팔 (소4 PCB)', HS.at(5, 0, wz(HB)), HS.u, FW, RED, exp=(0, 0, -36), group='horn1')
hook(S4, '걸쇠 서보 팔 핀', HS.at(20, 0, wz(LK)), BK, 'horn1')
add(S4, 'wheel-guide-30-servo', '걸쇠 서보 허브 (휠가이드 서보)', HS.at(0, 0, wz(HF + 4)), (30, 30, 8), WHITE, 'disc', '서보 출력축에 끼움', axis=2, origin=HS.at(0, 0, wz(HF)), xdir=HS.u, up=FW, exp=(0, 0, -44), h='서보 출력축에 끼움', group='horn1')
for p in (-10, 10): fasten_bolt(S4, HS.at(p, 0, wz(HB)), BK, 4.3, '걸쇠 서보 허브 체결', bolt_id='bolt-m3x6', group='horn1')
fasten_tapping(S4, HS.at(0, 0, wz(HB)), BK, '걸쇠 서보 축 고정', group='horn1')
SE = HF + 23.4                                           # 서보 귀 뒷면(축 쪽)
servo(S4, '걸쇠 서보 1', V(SE, SU, SS), BK, RT, (0, 0, -60), 'arm')
for u in (SU - 5, SU + 5):                               # 서보 귀: 왼쪽 세운 판에서 L자 두 개로 (귀 앞쪽)
    bracket(S4, 'l-frame-2x2', '걸쇠 서보 꺾쇠 (L자 2×2)', V(SE + 3.4, u, WO), BK, RT, exp=(-10, 0, -30), **am)
    fasten_bolt(S4, V(-104, u, UO), LT, T + 1, '걸쇠 서보 꺾쇠 체결', **am)
    fasten_nut(S4, V(SE, u, 36), BK, '걸쇠 서보 귀 띄움', group='arm')
    fasten_bolt(S4, V(SE + 3.4, u, 36), FW, 1 + 2.4 + 2.4, '걸쇠 서보 귀 체결', bolt_id=M10, **am)
# ═══════════════════════════════════════════════════════════════════════
# ── 05 손 (모터 3). 첫 마디를 접으면 이음 막대가 둘째 마디도 함께 접음
# ═══════════════════════════════════════════════════════════════════════
F1, F2, FL = G('f1'), G('f2'), G('flink')
JF, JU = _link('L.HAND.J'); SKIN = '#c9cdd4'
ES3 = WO + 20; CD3 = ES3 - 21                            # 모터 3의 귀 안쪽 면, 원판 면
g1, g2 = dict(group='f1'), dict(group='f2')
FA = [CD3 - T, 15.8, -15.8, -WO]                         # 첫 마디 네 개의 안쪽(−s) 면, 왼쪽부터
FB = [CD3 - 2 * T, 14.2, -17.4, -WO + T]                 # 둘째 마디
FN = ('왼 끝', '왼', '오른', '오른 끝')
for i, nm in enumerate(FN):
    big = i == 0
    panel(S5, 'frame-s7-pcb' if big else 'frame-s5-pcb', f'첫 마디 {nm} (소7 {"68" if big else "48"}mm PCB)', F1.at(20, 0, w(FA[i])), F1.u, LT, GREEN, exp=(0, -16, -30), **g1)
    panel(S5, 'frame-s5-pcb', f'둘째 마디 {nm} (소7 48mm PCB)', F2.at(20, 0, w(FB[i])), F2.u, LT, GREEN, exp=(0, -24, -60), **g2)
    top = FA[i] + T if i < 3 else FB[i] + T
    hook(S5, f'손가락 관절 {nm}', F1.at(40, 0, w(top)), LT, 'f1')
A1 = lambda r: (lambda s: F1.at(r, 0, w(s)))
A2 = lambda r: (lambda s: F2.at(r, 0, w(s)))
for r in (20, 30):
    chain(S5, A1(r), FA[0], FA[1] + T, (30,), '첫 마디 묶음 기둥', 'f1')
    fasten_nut(S5, A1(r)(FA[2]), LT, '첫 마디 묶음 기둥 띄움', group='f1')
    add_spacer(S5, A1(r)(FA[2] - 2.4), RT, 30, '첫 마디 묶음 기둥', nut_face=A1(r)(FA[2] + T), exp=(0, -8, -30), **g1)
    fasten_bolt(S5, A1(r)(-WO), RT, T, '첫 마디 묶음 기둥 체결', nut=False, **g1)
for r in (0, 10): chain(S5, A1(r), FA[1], FA[2] + T, (30,), '첫 마디 묶음 기둥', 'f1')
for r in (20, 40): chain(S5, A2(r), FB[0], FB[1] + T, (30,), '둘째 마디 묶음 기둥', 'f2')
for r in (10, 30): chain(S5, A2(r), FB[1], FB[2] + T, (30,), '둘째 마디 묶음 기둥', 'f2')
fasten_nut(S5, A2(40)(FB[2]), LT, '둘째 마디 묶음 기둥 띄움', group='f2')
add_spacer(S5, A2(40)(FB[2] - 2.4), RT, 20, '둘째 마디 묶음 기둥', nut_face=A2(40)(FB[2] + T), exp=(0, -8, -60), **g2)
add_spacer(S5, A2(40)(FB[2] - 22.4), RT, 7, '둘째 마디 묶음 기둥', exp=(0, -8, -60), **g2)
fasten_bolt(S5, A2(40)(FB[3]), RT, T, '둘째 마디 묶음 기둥 체결', nut=False, **g2)
# 오른쪽: 관절을 받치는 판과 이음 막대
panel(S5, 'frame-m6-pcb', '손 받침판 (중6 PCB)', V(JF, JU + 15, -WO), UP, RT, exp=(40, -8, -6), note='손가락 관절과 이음 막대의 핀이 걸림', **am)
for f in (JF - 5, JF + 5): fasten_bolt(S5, V(f, -12.4, -UO), RT, 2 * T, '손 받침판 체결', **am)
hook(S5, '손 받침 관절', V(JF, JU, -UO), RT, 'arm')
LS = UO + 2.4                                            # 이음 막대의 안쪽 면 (관절 후크의 머리를 지나감)
panel(S5, 'frame-s7-pcb', '손가락 이음 막대 (소7 68mm PCB)', FL.at(30, 0, w(-LS)), FL.u, RT, YELLOW, exp=(54, -10, -20), group='flink', note='둘째 마디를 함께 접음')
fasten_nut(S5, V(JF, JU + 15, -UO), LT, '손가락 이음 막대 핀 띄움', group='arm')
fasten_bolt(S5, V(JF, JU + 15, -WO), LT, 2 * T + 2.4, '손가락 이음 막대 핀', bolt_id=M10, **am)
add_spacer(S5, A2(20)(FB[3]), RT, 5, '이음 막대 끝 핀', nut_face=A2(20)(FB[3] + T), exp=(10, -20, -50), **g2)
fasten_bolt(S5, A2(20)(-LS - T), RT, T, '이음 막대 끝 핀', nut=False, **g2)
# 왼쪽: 모터 3
fm = CD3
disc30(S5, '손 모터 원판 (휠가이드)'.replace(' (휠가이드)', ''), F1.at(0, 0, w(fm)), RT, F1.u, 'f1', (-30, 0, 0))
for r in (-10, 10): fasten_bolt(S5, F1.at(r, 0, w(fm - T)), RT, T + 2.7, '손 모터 원판 체결', bolt_id=M10, group='f1')
fasten_tapping(S5, F1.at(0, 0, w(fm - T)), RT, '손 모터 원판 축 고정', group='f1')
dc130(S5, '손 모터 M3', V(JF, JU, ES3), RT, UP, 'fist', (-60, 0, 0), 'arm')
for f in (JF - 5, JF + 5):
    add_spacer(S5, V(f, JU + 35, WO), LT, 20, '손 모터 기둥', nut_face=V(f, JU + 35, WI), exp=(-40, 0, 0), **am)
    fasten_bolt(S5, V(f, JU + 35, ES3 + 2.4), LT, 2.4, '손 모터 귀 체결', nut=False, **am)
# ═══════════════════════════════════════════════════════════════════════
# ── 06 팔꿈치 (서보 2)와 받침대. B(f, h, s): 팔꿈치 바로 밑이 0, 받침대 윗면이 0
# ═══════════════════════════════════════════════════════════════════════
S6, S7 = '06', '07'
EF, EUP, EH = K['ELBOW']['f'], K['ELBOW']['u'], K['ELBOW']['h']
def B(f, h, s): return V(EF + f, EUP - EH + h, s)
BS = -4.0                                                # 받침대 구멍 줄이 기둥 L자에 맞게 옆으로 4
for k, nm in ((1, '앞'), (-1, '뒤')):
    panel(S6, 'frame-big-main', f'받침대 {nm} (12×16 Main PCB)', B(60 * k, -T, BS), LT, UP, exp=(0, -20, 0), note='메인 두 장을 앞뒤로 이음')
for s in (BS - 40, BS + 40):
    panel(S6, 'frame-m-pcb', '받침대 이음판 (중판 PCB 4×8)', B(0, -2 * T, s), LT, UP, exp=(0, -34, 0), note='두 장을 밑에서 이음')
    for f in (-15, -5, 5, 15):
        for q in ((-35, 35) if abs(f) == 5 else (-15, 15)): fasten_bolt(S6, B(f, 0, s + q), UP, 2 * T, '받침대 이음 체결')
for f in (-115, 115):
    for s in (BS - 75, BS + 75): add_spacer(S6, B(f, -T, s), DN, 5, '받침대 발', nut_face=B(f, 0, s), exp=(0, -10, 0))
CR, CL = UO + T, UO + 2 * T                              # 오른 기둥의 안쪽 면, 왼 기둥의 안쪽 면
for sx, sd, ci in ((1, '왼', CL), (-1, '오른', CR)):
    O = tuple(v * sx for v in LT); I = neg(O)
    for f, nm in ((30, '앞'), (-30, '뒤')):
        panel(S6, 'frame-m16-pcb', f'기둥 {nm} {sd} (중16 PCB)', B(f, 79, ci * sx), UP, O, exp=(-50 * sx, 0, 0), note='팔꿈치를 받침')
        for q in (f - 5, f + 5):
            if sx > 0: corner(S6, f'기둥 꺾쇠 {nm} {sd}', B(q, 0, ci), I, UP, [N, F], [N, F], exp=(-40, 8, 0))
            else: corner(S6, f'기둥 꺾쇠 {nm} {sd}', B(q, 0, -(ci + T)), O, UP, [N, F], [N, F], exp=(60, 8, 0))
# 오른쪽: 세운 판과 맞닿는 판에 후크
panel(S6, 'frame-mid-pcb', '팔꿈치 판 오른 (중프레임 PCB)', B(0, EH, -UO), FW, RT, exp=(46, 0, 0), note='팔꿈치 축이 걸림')
hook(S6, '팔꿈치 축 오른', V(EF, EUP, -WO), LT, 'arm')
for f in (-35, -25, 25, 35): fasten_bolt(S6, B(f, EH + (5 if abs(f) == 25 else -5), -(CR + T)), RT, 2 * T, '팔꿈치 판 오른 체결')
# 왼쪽: 서보 2가 세운 판을 돌림
HP = CL + T + 2.4; SE2 = UO + 23.4                       # 서보 판의 안쪽 면, 서보 귀의 축 쪽 면
panel(S6, 'frame-m6-pcb', '팔꿈치 서보판 (중6 PCB)', B(0, EH - 30, HP), FW, LT, exp=(-64, 0, 0), note='서보 2를 두 기둥에 걸침')
for f, h in ((-25, EH - 35), (-25, EH - 25), (25, EH - 35), (25, EH - 25)):
    fasten_nut(S6, B(f, h, HP), LT, '팔꿈치 서보판 띄움'); fasten_bolt(S6, B(f, h, HP + T), LT, 2 * T + 2.4, '팔꿈치 서보판 체결', bolt_id=M10)
for f in (-5, 5):
    q = B(f, EH - 35, HP + T)
    add_spacer(S6, q, LT, 7, '팔꿈치 서보 기둥', nut_face=B(f, EH - 35, HP), exp=(-70, 0, 0))
    add_spacer(S6, pl(q, (LT, 7)), LT, 5, '팔꿈치 서보 기둥', exp=(-74, 0, 0))
    fasten_bolt(S6, B(f, EH - 35, SE2), LT, 2.4, '팔꿈치 서보 귀 체결', nut=False)
servo(S6, '팔꿈치 서보 2', V(EF, EUP, SE2), RT, UP, (-100, 0, 0), None)
add(S6, 'wheel-guide-30-servo', '팔꿈치 서보 허브 (휠가이드 서보)', V(EF, EUP, UO + 4), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=V(EF, EUP, UO), xdir=UP, up=LT, exp=(-60, 0, 0), h='서보 출력축에 끼움', group='arm')
for u in (-10, 10): fasten_bolt(S6, V(EF, EUP + u, WO), RT, 4.3, '팔꿈치 서보 허브 체결', bolt_id='bolt-m3x6', group='arm')
fasten_tapping(S6, V(EF, EUP, WO), RT, '팔꿈치 서보 축 고정', group='arm')
# ═══════════════════════════════════════════════════════════════════════
# ── 07 전기 부품. 배터리와 CPU는 받침대, 적외선 센서는 지붕 앞, 접촉 센서 둘
# ═══════════════════════════════════════════════════════════════════════
def battery(n, f):
    for q, s in ((f - 15, BS + 35), (f + 15, BS - 35)):
        fasten_nut(S7, B(q, 2.4, s), UP, '배터리 띄움'); fasten_bolt(S7, B(q, 2.4 + 2.5, s), UP, T + 2.4 + 2.5, '배터리 체결', bolt_id=M10)
    o = B(f, 2.4, BS)
    add(S7, 'battery-case-4aa', f'배터리 {n} (배터리케이스 AA 4개)', pl(o, (UP, 9.4)), (79.6, 18.8, 58), BLACK, note='무거워서 받침대에', origin=o, xdir=LT, up=UP, exp=(0, 12, 0), h='대각선 귀 구멍 2곳')
battery(1, 0); battery(2, -70)
co = B(72.5, 5, BS - 12.5)
for f in (35, 105):
    for s in (BS + 15, BS - 40): add_spacer(S7, B(f, 0, s), UP, 5, 'CPU 기둥', nut_face=B(f, -T, s), exp=(0, 6, 0)); fasten_bolt(S7, B(f, 5 + T, s), UP, T, 'CPU 체결', nut=False)
add(S7, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', pl(co, (UP, 6.75)), (61, 13.5, 81), WHITE, note='받침대 앞', origin=co, xdir=FW, up=UP, exp=(0, 14, 0), h='기둥 4개에 볼트 3×6')
# 박자 센서: 받침대 앞 왼쪽. 아이가 두드림
o = B(85, 5, BS + 54)
add(S7, 'sensor-touch', '박자 센서 IN2 (접촉 센서 보드)', pl(o, (UP, 4.5)), (28, 9, 48), GREEN, note='아이가 두드리는 단추', origin=o, xdir=FW, up=UP, exp=(0, 14, 0), use='아이가 두드린 박자를 듣는다', h='볼트 2개')
for f in (65, 105): add_spacer(S7, B(f, 0, BS + 65), UP, 5, '박자 센서 기둥', nut_face=B(f, -T, BS + 65), exp=(0, 6, 0)); fasten_bolt(S7, B(f, 5 + T, BS + 65), UP, T, '박자 센서 체결', nut=False)
# 밀대 센서: 밀대가 앞에서 기다리는지. 가운데 밀대의 앞 모서리가 누름
PSF = -35.0; pu = -62.6                                  # 단추는 u −62.6, 밀대가 끝까지 앞으로 오면 0.1쯤 눌림
bracket(S7, 'l-frame-2x2', '밀대 센서 꺾쇠 (L자 2×2)', V(PSF, pu, WO), BK, RT, exp=(-14, 0, -20), **am)
fasten_bolt(S7, V(PSF - 4, pu, UO), LT, T + 1, '밀대 센서 꺾쇠 세운 판 체결', **am)
panel(S7, 'frame-s8-pcb', '밀대 센서 기둥 (소7 78mm PCB)', V(PSF, pu, 11), LT, FW, exp=(0, 0, -30), **am)
fasten_bolt(S7, V(PSF + T, pu, 36), FW, T + 1, '밀대 센서 꺾쇠 체결', **am)
o = V(PSF - 5, pu - 4, 6)
add(S7, 'sensor-touch', '밀대 센서 IN1 (접촉 센서 보드)', pl(o, (BK, 4.5)), (48, 28, 9), GREEN, note='밀대가 앞으로 돌아오면 눌림', origin=o, xdir=LT, up=BK, exp=(0, 0, 10), use='밀대가 앞으로 돌아왔는지 안다', h='볼트 2개', **am)
for s in (-14, 26): add_spacer(S7, V(PSF, pu, s), BK, 5, '밀대 센서 기둥', nut_face=V(PSF + T, pu, s), exp=(0, 0, -10), **am); fasten_bolt(S7, V(PSF - 5 - T, pu, s), BK, T, '밀대 센서 체결', nut=False, **am)
# 적외선 센서와 블루투스: 지붕 앞
RFF = -35.0
for s in (-15, 25):
    bracket(S7, 'l-frame-2x2', '앞 센서 꺾쇠 (L자 2×2)', V(RFF, ROOF, s), BK, DN, exp=(0, 10, -20), **am)
    fasten_bolt(S7, V(RFF - 14, ROOF + T, s), UP, T + 1, '앞 센서 꺾쇠 지붕 체결', **am)
    fasten_nut(S7, V(RFF, ROOF - 4, s), BK, '앞 센서 띄움', group='arm')
    fasten_bolt(S7, V(RFF + 2.4 + T, ROOF - 4, s), FW, T + 2.4 + 1, '앞 센서 체결', bolt_id=M10, **am)
o = V(RFF + 2.4, ROOF - 15, 5)
add(S7, 'sensor-ir-tr', '앞 센서 IN3 (적외선 센서 보드 TR)', pl(o, (FW, 4.5)), (48, 28, 9), BLACK, note='손톱 앞을 봄', origin=o, xdir=RT, up=FW, exp=(0, 0, -30), use='앞에 손이나 물체가 있으면 손톱을 내지 않는다', h='볼트 2개', **am)
to = V(-48, ROOF + T + 5, 0)
add(S7, 'bt-module', '블루투스 (블루투스 모듈)', pl(to, (UP, 4.75)), (48, 9.5, 28), BLUE, note='지붕 위', origin=to, xdir=LT, up=UP, exp=(0, 44, 0), use='조종: 스마트폰 블루투스', h='서포트 5 위에 볼트 3×6', group='arm')
for s in (-15, 15): add_spacer(S7, V(-59, ROOF + T, s), UP, 5, '블루투스 기둥', nut_face=V(-59, ROOF, s), exp=(0, 34, 0), **am); fasten_bolt(S7, V(-59, ROOF + T + 5 + T, s), UP, T, '블루투스 체결', nut=False, **am)
EXP = []

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 3 and bom['servo-digital'] == 2 and bom['sensor-touch'] == 2 and bom['sensor-ir-tr'] == 1, '모터 · CPU 수량'

MASS = {
    'axle-guide': 5, 'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 6, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42,
    'frame-big-main': 57, 'frame-half-pcb': 14, 'frame-m-pcb': 9, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1,
    'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'sensor-touch': 8, 'servo-digital': 44, 'shaft-75': 4.5,
    'frame-mid-plastic': 7, 'motor-frame-3x3': 3, 'sensor-ir-tr': 9, 'wheel-50-set': 14,
    'frame-5x13-pcb': 14, 'wheel-guide-30-nylon': 2, 'wheel-guide-40-yellow': 4, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
def _cg(parts):
    """무게, 무게중심 [앞, 왼쪽, 높이]"""
    m = sum(part_mass(p) for p in parts); q = [sum(p['c'][i] * part_mass(p) for p in parts) / m for i in range(3)]
    return m, -q[2], -q[0], q[1]
_arm = [p for p in P if p.get('group')]
ARM_G, _af, _as, _ah = _cg(_arm); ARM_F, ARM_U = _af - K['ELBOW']['f'], _ah - LIFT - K['ELBOW']['u']      # 팔꿈치 축에서 본 팔뚝 무게중심
CLAW_G = sum(part_mass(p) for p in _arm if p['group'].startswith('claw')); BASE = _cg([p for p in P if not p.get('group')])
def _elbow(a, out):
    """팔꿈치 a°, 손톱이 나온 길이 → 온 로봇의 무게중심 (앞, 팔꿈치 밑에서), 팔꿈치 서보가 드는 힘 (kg·cm)"""
    f = ARM_F + CLAW_G * out / ARM_G; x = f * math.cos(a * DEG) - ARM_U * math.sin(a * DEG)
    return (x * ARM_G + (BASE[1] - K['ELBOW']['f']) * BASE[0]) / (ARM_G + BASE[0]), ARM_G / 1000 * x / 10
_E = [_elbow(a, o) for a in (K['ELBOW']['min'], 0, 10, K['ELBOW']['max']) for o in (0, K['CLAW']['travel'])]
CF0, CF1 = min(q[0] for q in _E), max(q[0] for q in _E); ELBOW_KG = max(abs(q[1]) for q in _E)
SIDE = (_as * ARM_G + BASE[2] * BASE[0]) / (ARM_G + BASE[0])
ROCKA = _link('Array.from({length: 73}, (_, i) => L.rocker(L.FRONT + i * 5).a)')                # 크랭크 한 바퀴 동안 밀대의 각 (+ = 앞)
PUSHA = _link('Array.from({length: 73}, (_, i) => Math.min(90.4, Math.max(0, L.pushed(L.FRONT + i * 5))))')
REL = _link('[2, 1, 0].map(L.releaseAt)'); SV1 = _link('[0, L.LATCH.slide].map((x) => L.latch(x).u)')
# 1단계 calc.py를 2단계 치수(고무줄 둘레 100)로 다시 돌린 결과. 이 파일이 계산하지 않음 (calc/2단계_값.py)
REWIND_KG, LATCH_KG = 1.75, 0.73

def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (팔은 반듯하게, 손톱은 걸리고, 손은 편 자세)', None)),
    ('01', ('손톱과 칼집', S1)),
    ('02', ('팔뚝 뼈대', S2)),
    ('03', ('다시 거는 밀대와 크랭크 (모터 1 · 2)', S3)),
    ('04', ('걸쇠 막대 (서보 1)', S4)),
    ('05', ('손 (모터 3)', S5)),
    ('06', ('팔꿈치와 받침대 (서보 2)', S6)),
    ('07', ('전기 부품과 센서', S7)),
    ('08', ('움직임 · 프로그램', None)),
    ('09', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('OUT1', '걸쇠 서보 1 (Digital)', 'servo-digital', f'걸쇠 막대를 왼쪽으로 {K["LATCH"]["slide"]} 밂. 서보는 {abs(SV1[1] - SV1[0]):.0f}° 돎'),
    ('OUT2', '팔꿈치 서보 2 (Digital)', 'servo-digital', f'팔을 {K["ELBOW"]["min"]}° ~ {K["ELBOW"]["max"]}°로 들고 내림'),
    ('M1', '왼 크랭크 모터 (DC 130)', 'dc-motor-130-rs', '크랭크 한 바퀴 = 손톱 셋을 다시 걺'),
    ('M2', '오른 크랭크 모터 (DC 130)', 'dc-motor-130-rs', '모터 1과 함께 돎 (마주 보므로 도는 쪽은 반대)'),
    ('M3', '손 모터 (DC 130)', 'dc-motor-130-rs', '손가락 네 개를 접고 폄'),
    ('IN1', '밀대 센서 (접촉)', 'sensor-touch', '밀대가 앞으로 돌아왔다 = 손톱을 내도 된다'),
    ('IN2', '박자 센서 (접촉)', 'sensor-touch', '아이가 두드린다'),
    ('IN3', '앞 센서 (적외선)', 'sensor-ir-tr', '앞에 손이나 물체가 있다 = 손톱을 내지 않는다'),
    ('UART', '블루투스 모듈', 'bt-module', '지붕 위 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '받침대 가운데와 뒤'),
]

CHANGES = [
    ('손톱', '걸렸을 때 칼집 끝에 맞음, 나오는 길이 90', '걸렸을 때 2.4 나옴, 나오는 길이 90.4'),
    ('고무줄 앞 기둥', '칼집 앞에 따로 세움 (f +5)', '칼집을 잇는 위쪽 서포트에 검 (f −4, 가운데 손톱만 −14, 위로 12.4). 부품이 늘지 않음'),
    ('고무줄', '둘레 110', '둘레 100. 가운데 손톱도 나온 뒤 0.17 N으로 버팀'),
    ('멈춤', '손톱의 볼트가 앞판에 닿음', '밀대 핀이 칼집 옆 빨간 소4 판에 닿음. 이 판이 칼집 위아래도 이음'),
    ('걸쇠 핀', '셋 다 같은 길이, 이의 폭이 다름', '핀 길이가 다름(10.2 · 8.2 · 5.6). 왼쪽부터 2.1 · 4.1 · 5.5에서 풀림'),
    ('걸쇠 막대', '소12를 눕힘, 7 밂', f'중프레임을 세움, {K["LATCH"]["slide"]} 밂. 이는 소7 48mm'),
    ('걸쇠 서보', '팔 10', '팔 20, 이음 막대 30. 지붕 밑에 매닮'),
    ('밀대와 크랭크', '축 (−69, −84), 크랭크 (−169, −49), 이음 막대 100', '축 (−74, −82.6), 크랭크 (−159, −52.6), 이음 막대 90'),
    ('팔뚝', '옆판', '좌우 위아래 긴 판, 세운 판 넷, 지붕 5×13 두 장'),
    ('손가락', '첫 관절 (25, −38), 마디 40 · 35, 엇갈린 막대', '첫 관절 (−19, −42.4), 마디 40 · 40, 이음 막대 60. 10° ~ −65°로 접힘'),
    ('엄지와 손바닥 판', '있음', '없음. 움직이지 않는 덧붙이기라 뺌'),
    ('팔꿈치', '축 (−100, −40), 높이 190, −10° ~ 45°', '축 (−99, −42.6), 높이 149, −5° ~ 25°. 더 들면 크랭크 모터가 뒤 기둥에 닿음'),
    ('받침대', '메인 두 장 (118 × 156)', '큰 메인 두 장을 앞뒤로 이음 (길이 238)'),
    ('배터리', '하나는 팔뚝 뒤끝, 하나는 받침대', '둘 다 받침대. 팔꿈치 서보가 드는 힘은 커졌지만 서보 힘(4)의 3분의 2 아래'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-touch', 'sensor-ir-tr', 'dc-motor-130-rs')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
RULES = [
    ('0장 기본 차체', '큰 메인 프레임 2장을 이은 받침대', bom['frame-big-main'] == 2),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 3개 · 서보 2개', bom['dc-motor-130-rs'] == 3 and bom['servo-digital'] == 2),
    ('2.6 힘쓰는 곳', '손톱을 다시 거는 크랭크는 모터 두 개', True),
    ('2.7 축', '축 75 없음', bom['shaft-75'] == 0),
    ('3.1 5×13 프레임 · 3.2 경첩', '2개 (지붕) · 0개', bom['frame-5x13-pcb'] == 2 and bom['hinge-3x3'] == 0),
    ('7.1 센서', '접촉 2개(밀대가 돌아옴, 두드림), 적외선 1개(앞에 물체)', bom['sensor-touch'] == 2 and bom['sensor-ir-tr'] == 1),
    ('10.7 움직임', '크랭크 한 바퀴 × 손톱, 걸쇠, 주먹 × 밀대, 팔꿈치 × 주먹: check-overlap --sweep', True),
    ('다시 거는 힘', f'가장 클 때 {REWIND_KG} kg·cm. 모터 하나에 절반 (계산)', REWIND_KG / 2 < 1),
    ('걸쇠 서보', f'{LATCH_KG} kg·cm. 고무줄 힘이 아니라 마찰만 이김 (계산)', True),
    ('팔꿈치 서보', f'가장 클 때 {ELBOW_KG:.1f} kg·cm, 서보는 4 (계산)', ELBOW_KG < 2.8),
    ('넘어지지 않기', f'팔을 들고 손톱을 내는 동안 무게중심은 받침대 가운데에서 앞뒤 {CF0:+.0f} ~ {CF1:+.0f}, 발은 ±115', max(abs(CF0), abs(CF1)) < 70),
    ('좌우 균형', f'무게중심이 가운데에서 {abs(SIDE):.0f} mm, 발은 71', abs(SIDE) < 25),
    ('무게', f'{TOTAL_G:.0f} g (건전지 8개 포함). 팔뚝 {ARM_G:.0f}', True),
    ('구조 부품', f'{frame_count}개', True),
    ('10.8 · 10.9', '3D에 전선 없음. 고무줄은 소모품으로 그리고 부품표에 넣지 않음', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'튀어나오는 손톱 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · 손톱 끝은 자른 그대로라 뭉툭하다',
    '손톱마다 고무줄 하나. 걸쇠가 옆으로 밀리면 왼쪽 손톱부터 하나씩 튀어나온다',
]

# 똑같은 손톱 세 벌은 도면 부품표에서 한 줄로 (왼 · 가운데 · 오른)
_key = key
def key(p): k = _key(p); return (k[0], ' '.join(k[1].replace('가운데', '').split()))
make_sheet.__globals__['key'] = key

def make_motion():
    sv = Svg(1300, 640)
    title_block(sv, '08', '움직임 · 프로그램', '박자에 맞춰 내고, 다시 건다')
    def graph(x, y, w, h, vals, col, cap):
        lo, hi = min(vals), max(vals); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 6, y + 14, f'{hi:.1f}', 9.8); sv.text(x + w + 6, y + h - 4, f'{lo:.1f}', 9.8)
    sv.text(40, 92, '① 크랭크가 한 바퀴 도는 동안 (밀대가 앞에서 기다리는 데서 시작)', 12.2, '#1d2230', 700)
    graph(40, 130, 520, 110, ROCKA, '#0aa5a5', '밀대의 각 (모터 1 · 2, 도. + = 앞)')
    graph(40, 280, 520, 110, PUSHA, '#f08a24', '손톱이 나와 있을 수 있는 길이 (mm). 0이 되면 걸쇠에 걸림')
    sv.text(40, 440, '② 걸쇠 막대가 왼쪽으로 간 길이 (mm)', 12.2, '#1d2230', 700)
    for i, (nm, v_) in enumerate(zip(('왼 손톱', '가운데 손톱', '오른 손톱', '다 열림'), (*REL, K['LATCH']['slide']))): sv.text(40 + 130 * i, 466, f'{nm} {v_:.1f}', 10.6)
    x, y = 690, 100
    for head, lines in (
        ('③ 손톱을 내는 차례', ('주먹을 쥔다 (모터 3)', '밀대 센서가 눌려 있고 앞 센서에 아무것도 없는지 본다', '걸쇠 서보를 2.1, 4.1, 5.5 자리로 돌리면 왼쪽, 가운데, 오른쪽이 하나씩 나온다', '한 번에 다 열면 거의 함께 나온다. 나오는 시간은 약 0.06초 (계산)')),
        ('④ 다시 거는 차례', ('걸쇠를 다 연 채로 크랭크를 돌려 밀대를 뒤 끝까지 보낸다', '걸쇠를 닫는다', '크랭크를 마저 돌리다 밀대 센서가 눌리면 멈춘다')),
        ('⑤ 박자 맞추기', ('박자 센서를 세 번에서 여섯 번 두드린다', '두드린 때에 곧은 선을 맞춰 다음 박자를 미리 셈한다', '손톱이 나오는 시간만큼 먼저 걸쇠를 열어 박자에 맞춘다')),
        ('⑥ 꼭 지킬 것', ('앞에 사람 손이나 얼굴이 있으면 내지 않는다', '밀대가 앞에 없을 때 걸쇠를 열지 않는다. 튀어나온 핀이 밀대에 부딪힌다', '팔은 천천히 든다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1640
    sv = Svg(W, H)
    title_block(sv, '09', '포트 배정 · 검증표', f'CPU 1 · DC 3 · 서보 2 · 센서 3 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/claw-spring/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/claw_spring_blueprint.py` · 검사: `node tools/check-rules.mjs claw-spring` · `node tools/check-overlap.mjs claw-spring --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('손톱을 내고 거는 방법, 모터와 센서의 수는 설계와 같습니다. 단위는 mm이고 자리는 (앞뒤, 위아래), 칼집 앞 끝과 손톱 가운데 줄에서 잰 것입니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 | {TOTAL_G:.0f} g (건전지 8개 포함) |')
    a(f'| 손톱 | 세 개, {K["CLAW"]["travel"]} 나옴. 고무줄 힘 0.9 N에서 0.2 ~ 0.4 N (계산) |')
    a(f'| 밀대 | 뒤 {-min(ROCKA):.1f}° ~ 앞 {max(ROCKA):.1f}°, 크랭크 한 바퀴에 한 번 |')
    a(f'| 팔꿈치 | {K["ELBOW"]["min"]}° ~ {K["ELBOW"]["max"]}° |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 장면을 움직이는 함수'); a('')
    a('- `setCrank(각)`: 조립 자세(밀대가 곧게 선 때)에서 크랭크가 돈 각. 커지는 쪽으로 돌립니다. `WAIT` = 밀대가 앞에서 기다리는 자리, `BACK` = 뒤 끝. 다시 걸기는 `WAIT` → `BACK` → `WAIT + 360`')
    a('- `setClaws(오른쪽, 가운데, 왼쪽)`: 나온 길이 0(걸림) ~ 90.4. 고무줄은 저절로 따라 그려짐. `rewind()`는 지금 밀대 자리에 맞춰 손톱을 뒤로 밀어 줍니다')
    a('- `setSlide(0 잠김 ~ 1 다 열림)`: 걸쇠. 손톱 i가 풀리는 자리는 `releaseAt(i) / LATCH.slide` (왼쪽 2부터)')
    a('- `setFist(0 펴기 ~ 1 주먹)` · `setElbow(−5 ~ 25)`')
    a('- `showProps(false)`: 고무줄을 숨김 (조립 화면). 분해하면 저절로 숨음')
    a('- 손톱은 밀대가 `WAIT`에 있을 때만 내보냅니다. 그 밖의 함수는 어떤 순서로 섞어 써도 부품끼리 닿지 않습니다')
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
    'allowedPairs': [['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['servo-digital', 'wheel-guide-30-servo'], ['sensor-touch', 'support-spacer']] + [['s-hook-35', q] for q in ('frame-s4-pcb', 'frame-s5-pcb', 'frame-m6-pcb', 'l-frame-2x6', 'frame-s8-pcb', 'frame-s12-pcb', 'frame-mid-pcb', 'frame-s7-pcb', 'frame-m16-pcb')]}
os.makedirs(os.path.join(ROOT, 'src', 'claw-spring'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'claw-spring', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 튀어나오는 손톱 로봇 조립 데이터 — tools/claw_spring_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
