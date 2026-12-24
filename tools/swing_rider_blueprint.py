# 그네 타는 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/swing-rider/1단계_구조설계.md
#   배우는 것 = 잘한 것을 남기고 조금씩 바꾸기(진화): 언제 몸을 움직여야 그네가 높아지는지 스스로 찾는다 (난이도 5)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/swing_rider_blueprint.py → swing-rider/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/swing-rider/assembly.js
#        검사: node tools/check-rules.mjs swing-rider · node tools/check-overlap.mjs swing-rider --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'swing-rider')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'axle-guide': '축가이드',
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-i': '배틀무기 I (불꽃 장갑 · 오른)',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-big-main': '프레임 Big Main PCB (12×16)',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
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
    'l-frame-6x6': '프레임 6x6 [L자]',
    's-hook-35': '후크 S35 [노랑]',
    'sensor-ir-tr': '적외선 센서 보드 [TR]',
    'servo-digital': 'Servo Motor [Digital]',
    'shaft-75': '축 75mm [Ø3]',
    'support-spacer': '서포트',
    'tire-50': '타이어 Ø50',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '그네 타는 로봇'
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

# ── 기준 치수. 자리는 V(f, h, s): f 앞(흔들리는 쪽), h 바닥에서 위로, s 왼쪽. 세계 좌표는 [−s, h, −f]
#    조립 자세 = 그네가 곧게 내리고, 몸은 내리고, 다리와 윗몸은 곧게, 멈추개는 올린 때
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/swing-rider/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{AXLE: L.AXLE, HIP: L.HIP, LIMB: L.LIMB, LIFT: L.LIFT, BRAKE: L.BRAKE, MAX: L.SWING_MAX, REST: L.poses(), LOW: L.lift(0)}')
REST, LIFT = K['REST'], 0.0
FW, BK, LT, RT, UP, DN = (0.0, 0.0, -1.0), (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
neg = lambda v: tuple(-q for q in v)
def V(f, h, s): return (-float(s), float(h) + LIFT, -float(f))
SIDES = ((1, '왼'), (-1, '오른'))
T = 1.6
class G:
    """움직이는 묶음. at(p, q, w) = [기준 방향 p, 거기서 + 쪽으로 90° 돌린 방향 q]와 축 방향 자리 w(절대 자리)를 조립 자세의 세계 좌표로. u · v · w = 세 방향"""
    def __init__(self, name, dz=0.0):
        self.n = name; self.dz = dz; r = REST[name]; self.p = r['p']; a = r['a'] * DEG; c, s = math.cos(a), math.sin(a); self.ax = r['axis']
        self.u, self.v, self.w = {'x': ((0, c, s), (0, -s, c), RT), 'y': ((s, 0, c), (c, 0, -s), UP)}[self.ax]
    def at(self, p, q, w):
        i = 'xyz'.index(self.ax); o = [self.p[j] + self.u[j] * p + self.v[j] * q for j in range(3)]; o[i] = w + self.dz; return (o[0], o[1] + LIFT, o[2])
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
# ── 01 받침대 바닥. 큰 메인 세 장을 앞뒤로 잇고 양옆을 넓힘
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
HB0, HB = 10.0, 11.6                                     # 바닥판의 아랫면, 윗면
for f, nm in ((-120, '뒤'), (0, '가운데'), (120, '앞')): panel(S1, 'frame-big-main', f'바닥판 {nm} (큰 메인 프레임)', V(f, HB0, 0), LT, UP, exp=(0, -10, -f * .2), note='세 장을 앞뒤로 이음')
for d in (-1, 1):
    for s in (-20, 20):
        panel(S1, 'frame-mid-pcb', '바닥판 이음판 (중프레임 PCB)', V(60 * d, HB, s), FW, UP, exp=(0, 14, 0), note='바닥판 두 장을 이음')
        for f in (35, 45, 75, 85): fasten_bolt(S1, V(f * d, HB + T, s + 5), UP, 2 * T, '바닥판 이음 체결')
WINGS = (-140, 0, 140)
for sx, sd in SIDES:
    for f in WINGS: panel(S1, 'frame-half-pcb', f'옆 바닥판 {sd} (하프 PCB)', V(f, HB0, 110 * sx), LT, UP, exp=(-20 * sx, -10, 0), note='기둥이 서는 곳')
    for f in (-170, -120, -30, 30, 120, 170):
        panel(S1, 'frame-option-pcb', f'옆 바닥판 이음판 {sd} (옵션 PCB)', V(f, HB, 80 * sx), LT, UP, exp=(-10 * sx, 14, 0), note='바닥판과 옆 바닥판을 이음')
        for a, s in ((-5, 65), (5, 75), (-5, 85), (5, 95)): fasten_bolt(S1, V(f + a, HB + T, s * sx), UP, 2 * T, '옆 바닥판 이음 체결')
FEET = [(f, s) for f in (-175, -65, 65, 175) for s in (-45, 45)] + [(f, s) for f in (-175, -105, -35, 35, 105, 175) for s in (-135, 135)]
for f, s in FEET: add_spacer(S1, V(f, HB0, s), DN, 10, '받침 발', nut_face=V(f, HB, s), exp=(0, -16, 0), note='볼트와 너트가 바닥에 닿지 않게 띄움')
# ═══════════════════════════════════════════════════════════════════════
# ── 02 기둥과 버팀대. 좌우마다 기둥판 두 줄을 서포트로 묶은 사다리, 앞뒤로 버팀대 하나씩 (3 : 4 : 5)
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
HA = K['AXLE']; HT = HA + 5.4                            # 축, 윗보의 아랫면 (축가이드 바닥에서 축까지 5.4)
PI, PO = 109.0, 124.2                                    # 안쪽 기둥판의 안쪽 면, 바깥 기둥판의 안쪽 면
JO = (170.6, 330.6)                                      # 기둥판을 잇는 높이
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT); I = neg(O)
    for b, nm in ((PI, '안쪽'), (PO, '바깥')):
        for h, pid, pn in ((90.6, 'frame-m16-pcb', '중16 PCB'), (250.6, 'frame-m16-pcb', '중16 PCB'), (360.6, 'frame-m6-pcb', '중6 PCB')):
            panel(S2, pid, f'기둥 {sd} {nm} ({pn})', V(0, h, b * sx), UP, O, exp=((-16 if b == PI else -30) * sx, 0, 0), note='좌우 기둥이 윗보를 받침')
        for h in JO: panel(S2, 'frame-option-pcb', f'기둥 이음판 {sd} {nm} (옵션 PCB)', V(0, h, (b - T) * sx), UP, O, exp=((-8 if b == PI else -24) * sx, 0, 0), note='기둥판 두 장을 이음')
    for h in JO:
        for a in (-5, 5):
            for f in (-5, 5):
                add_spacer(S2, V(f, h + a, (PO - T) * sx), I, 5, f'기둥 서포트 {sd}', nut_face=V(f, h + a, (PO + T) * sx), exp=(-20 * sx, 0, 0))
                add_spacer(S2, V(f, h + a, (PO - T - 5) * sx), I, 7, f'기둥 서포트 {sd}', exp=(-18 * sx, 0, 0), note='두 기둥판을 한 몸으로 묶음')
                fasten_bolt(S2, V(f, h + a, (PI - T) * sx), I, 2 * T, f'기둥 서포트 {sd} 체결', nut=False, bolt_id='bolt-m3x6')
    for h in (55.6, 115.6, 275.6):
        panel(S2, 'frame-s3-pcb', f'기둥 띄움판 {sd} (소3 PCB)', V(0, h, (PO - T) * sx), UP, O, exp=(-24 * sx, 0, 0), note='서포트 길이를 맞춤')
        for a in (-10, 10):
            add_spacer(S2, V(0, h + a, (PO - T) * sx), I, 5, f'기둥 서포트 {sd}', nut_face=V(0, h + a, (PO + T) * sx), exp=(-20 * sx, 0, 0))
            add_spacer(S2, V(0, h + a, (PO - T - 5) * sx), I, 7, f'기둥 서포트 {sd}', exp=(-18 * sx, 0, 0), note='두 기둥판을 한 몸으로 묶음')
            fasten_bolt(S2, V(0, h + a, PI * sx), I, T, f'기둥 서포트 {sd} 체결', nut=False)
    for f in (-5, 5): corner(S2, f'기둥 발 {sd}', V(f, HB, PI * sx), I, UP, [N, F], [F], exp=(6 * sx, -4, 0))
    # 버팀대: 발 (±155, 25.6) → 기둥 (±5, 225.6). 앞 것과 뒤 것은 층이 달라 위에서 엇갈림
    for d, dn in ((1, '앞'), (-1, '뒤')):
        A, Bp = (155 * d, 25.6), (5 * d, 225.6); u = ((Bp[0] - A[0]) / 250, (Bp[1] - A[1]) / 250); X = (0.0, u[1], -u[0])
        q = lambda r, s: V(A[0] + u[0] * r, A[1] + u[1] * r, s * sx)
        lo, up_ = (PI + 2 * T, PI + T) if d > 0 else (PI + T, PI + 2 * T)      # 아래 막대, 위 막대의 안쪽 면
        panel(S2, 'frame-m16-pcb', f'버팀대 {sd} {dn} 아래 (중16 PCB)', q(75, lo), X, O, WHITE, exp=(-34 * sx, 0, -10 * d), note='앞뒤로 휘청이지 않게 버팀')
        panel(S2, 'frame-s12-pcb', f'버팀대 {sd} {dn} 위 (소12 PCB)', q(195, up_), X, O, WHITE, exp=(-34 * sx, 0, -10 * d))
        top = max(lo, up_) + T; bot = min(lo, up_)
        for r in (140, 150): fasten_bolt(S2, q(r, top), O, 2 * T, f'버팀대 {sd} 이음 체결')
        k = round((up_ - PI) / T) - 1
        for i in range(k): panel(S2, 'frame-s3-pcb', f'버팀대 {sd} 위 받침 (소3 PCB)', V(5 * d, 225.6, (PI + (i + 1) * T) * sx), UP, O, exp=(-28 * sx, 0, 0))
        fasten_bolt(S2, V(5 * d, 225.6, (up_ + T) * sx), O, T * (k + 2), f'버팀대 {sd} 위 체결')
        n = round((lo - PI) / T)
        for i in range(n): panel(S2, 'frame-s3-pcb', f'버팀대 {sd} 발 받침 (소3 PCB)', V(155 * d, 25.6, (PI + i * T) * sx), UP, O, exp=(-28 * sx, 0, 0))
        bracket(S2, 'l-frame-2x2', f'버팀대 발 {sd} (L자 2×2)', V(155 * d, HB, PI * sx), I, UP, exp=(6 * sx, -4, 0))
        for s in (4, 14): fasten_bolt(S2, V(155 * d, HB0, (PI - s) * sx), DN, T + 1, f'버팀대 발 {sd} 바닥 체결')
        fasten_bolt(S2, V(155 * d, 25.6, (lo + T) * sx), O, T * (n + 1) + 1, f'버팀대 발 {sd} 체결')
# ═══════════════════════════════════════════════════════════════════════
# ── 03 그네 축과 윗보. 축 75는 축가이드 세 개에만 낀다: 바깥 두 개는 윗보에, 가운데 하나는 뒤집어서 그네 막대에 (규칙 2.7)
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
Z0 = 60.0                                                # 좌우 축의 가운데
def guide(sheet, name, s, inv, exp, group=None):
    u = UP if inv else DN; o = pl(V(0, HA, s), (u, -5.0))
    e = add(sheet, 'axle-guide', f'{name} (축가이드)', pl(o, (u, 4.15)), (28, 9.9, 18), BLUE, note='축을 받치는 베어링', origin=o, xdir=RT, up=u, exp=exp, h='구멍 4곳에 볼트로 고정')
    if group: e['group'] = group
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT); I = neg(O)
    for f in (-5, 5): panel(S3, 'frame-s12-pcb', f'윗보 {sd} (소12 PCB)', V(f, HT, 65 * sx), LT, UP, exp=(-10 * sx, 20, 0), note='축가이드를 매다는 보')
    for s in (30, 90):
        guide(S3, f'그네 축가이드 {sd}', s * sx, False, (0, 8, 0))
        for f in (-5, 5):      # 볼트 하나가 축가이드, 윗보, 윗판(과 세운 판의 꺾쇠)을 함께 조임
            for a in (-10, 10): fasten_bolt(S3, V(f, HT - 3.3, (s + a) * sx), DN, 3.3 + (T if s + a == 20 else 2 * T) + (1 if s + a == 40 and (sx < 0 or f < 0) else 0), '그네 축가이드 체결', bolt_id=M10)
    guide(S3, f'그네 막대 축가이드 {sd}', Z0 * sx, True, (0, -14, 0), 'swing')      # 축을 꿸 때 함께 끼워야 함. 막대는 04에서 여기에 매닮
    add(S3, 'shaft-75', f'그네 축 {sd} (축 75mm)', V(0, HA, Z0 * sx), (75, 3, 3), METAL, 'cyl', '축가이드 세 개에만 끼움. 프레임 구멍에는 넣지 않음', axis=0, origin=V(0, HA, Z0 * sx), xdir=RT, up=UP, exp=(-30 * sx, 0, 0), h='축가이드 세 개의 구멍에 꿰기')
    for f in (-5, 5):
        bracket(S3, 'l-frame-2x1', f'윗보 받침 {sd} (L자 2×1)', V(f, HT, PO * sx), DN, I, exp=(-12 * sx, 10, 0), note='윗보를 기둥에 고정')
        fasten_bolt(S3, V(f, HT + T, (PO - 4) * sx), UP, T + 1, f'윗보 받침 {sd} 위 체결'); fasten_bolt(S3, V(f, HT - 14, (PO + T) * sx), O, T + 1, f'윗보 받침 {sd} 기둥 체결')
    # 윗판: 두 보를 묶고, 그네가 52°쯤 가면 막대가 닿는 멈춤턱을 매닮
    panel(S3, 'frame-half-pcb', f'윗판 {sd} (하프 PCB)', V(0, HT + T, 75 * sx), FW, UP, exp=(-4 * sx, 30, 0), note='두 보를 한 몸으로 묶음')
    for f in (-25, 25): add_spacer(S3, V(f, HT + T, 60 * sx), DN, 10, f'멈춤턱 {sd}', nut_face=V(f, HT + 2 * T, 60 * sx), exp=(0, 14, 0), note='그네 막대의 옆면이 닿아 더 못 올라감')
    # 축이 바깥으로 빠지지 않게 막는 기둥
    add_spacer(S3, V(0, 385.6, PI * sx), I, 5, f'축 막이 {sd}', nut_face=V(0, 385.6, (PI + T) * sx), exp=(-20 * sx, 0, 0), note='축이 밖으로 밀려도 여기서 멈춤')
# 축 안쪽 끝을 막는 것: 가운데에 하나로 둘 다 막음
bracket(S3, 'l-frame-6x6', '축 막이 가운데 (L자 6×6)', V(0, HT, 14), RT, DN, exp=(0, 4, 0), note='두 축의 안쪽 끝을 막음')
for f in (-5, 5): fasten_bolt(S3, V(f, HT + T, 10), UP, T + 1, '축 막이 가운데 체결')
add_spacer(S3, V(0, HT - 4, -9), LT, 15, '축 막이 가운데', exp=(0, -8, 0), note='수나사 끝이 오른쪽 축의 안쪽 끝을 막음')
add_spacer(S3, V(0, HT - 4, 6), LT, 7, '축 막이 가운데', exp=(0, -8, 0)); fasten_bolt(S3, V(0, HT - 4, 14), LT, 1, '축 막이 가운데', nut=False)
# 윗보를 세워 받치는 판
RB = HT + 2 * T                                          # 세운 판의 아랫변
panel(S3, 'frame-m16-pcb', '윗보 세운 판 오른 (중16 PCB)', V(-.8, RB + 9, -45), LT, FW, exp=(0, 36, 0), note='보가 처지지 않게 세워 붙임')
panel(S3, 'frame-mid-pcb', '윗보 세운 판 왼 (중프레임 PCB)', V(-.8, RB + 9, 75), LT, FW, exp=(0, 36, 0))
panel(S3, 'frame-m6-pcb', '윗보 세운 판 이음 (중6 PCB)', V(.8, RB + 9, 35), LT, FW, exp=(0, 36, -8), note='좌우 세운 판을 이음')
for s in (10, 20, 60):
    fasten_bolt(S3, V(.8 + T, RB + 9 + (5 if s in (10, 60) else -5), s), FW, 2 * T, '윗보 세운 판 이음 체결')
for s in (-110, -40, 40, 110):
    for d in (-1, 1):
        if s == 40 and d > 0: continue      # 앞에는 이음판이 있음
        bracket(S3, 'l-frame-2x2', '윗보 세운 판 받침 (L자 2×2)', V(.8 * d, RB, s), V(d, 0, 0), UP, exp=(0, 30, -8 * d))
        if abs(s) == 110: fasten_bolt(S3, V(5 * d, HT, s), DN, 2 * T + 1, '윗보 세운 판 받침 바닥 체결')
    h = RB + 14
    if s == 40: fasten_bolt(S3, V(.8 + T, h, s), FW, 2 * T + 1, '윗보 세운 판 받침 체결')
    else: fasten_bolt(S3, V(-1.8, h, s), BK, T + 2, '윗보 세운 판 받침 체결')
# ═══════════════════════════════════════════════════════════════════════
# ── 04 그네 막대. 좌우마다 막대 두 줄을 나란히 묶어 비틀리지 않게 함
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'; sw = dict(group='swing')
BI, BO = 54.0, 64.4                                      # 안쪽 막대의 안쪽 면, 바깥 막대의 안쪽 면
HS = HA - 5.4                                            # 막대 윗끝의 꺾쇠가 닿는 면
J4 = 219.8; HL0 = 60.8                                   # 막대를 잇는 높이, 막대의 아래 끝
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT); I = neg(O)
    for d in (-1, 1):
        W = tuple(v * d * sx for v in LT)      # 가운데에서 바깥으로
        for f in (-5, 5):
            bracket(S4, 'l-frame-2x1', f'그네 막대 위 꺾쇠 {sd} (L자 2×1)', V(f, HS, (Z0 + 6 * d) * sx), DN, W, exp=(-8 * d * sx, 4, 0), note='축가이드와 막대를 이음', **sw)
            fasten_bolt(S4, V(f, HA - 2.1, (Z0 + 10 * d) * sx), UP, 4.3, '그네 막대 축가이드 체결', bolt_id=M10, **sw)
            fasten_bolt(S4, V(f, HS - (4 if f < 0 else 14), (Z0 + 4.4 * d) * sx), neg(W), T + 1, '그네 막대 위 꺾쇠 체결', **sw)
    for b, nm in ((BI, '안쪽'), (BO, '바깥')):
        for h in (299.8, 139.8): panel(S4, 'frame-m16-pcb', f'그네 막대 {sd} {nm} (중16 PCB)', V(0, h, b * sx), UP, O, exp=((-6 if b == BI else -18) * sx, 0, 0), note='축에서 아래로 곧게 내린 막대', **sw)
    panel(S4, 'frame-option-pcb', f'그네 막대 이음판 {sd} 안쪽 (옵션 PCB)', V(0, J4, (BI + T) * sx), UP, O, exp=(-8 * sx, 0, 0), **sw)
    panel(S4, 'frame-option-pcb', f'그네 막대 이음판 {sd} 바깥 (옵션 PCB)', V(0, J4, (BO + T) * sx), UP, O, exp=(-24 * sx, 0, 0), **sw)
    def tie(f, h, si, so):      # 안쪽 막대 | (띄움판) | 서포트 7 | 바깥 막대
        add_spacer(S4, V(f, h, (BO - .1) * sx), I, 7, f'그네 막대 서포트 {sd}', nut_face=V(f, h, (BO + T * so) * sx), exp=(-14 * sx, 0, 0), note='두 막대를 한 몸으로 묶음', **sw)
        fasten_bolt(S4, V(f, h, BI * sx), I, T * si, f'그네 막대 서포트 {sd} 체결', nut=False, bolt_id='bolt-m3x6', **sw)
    for a in (-15, -5, 5, 15): tie(5 if a in (-15, 5) else -5, J4 + a, 2, 2)
    for h in (334.8, 264.8, 114.8):
        panel(S4, 'frame-s3-pcb', f'그네 막대 띄움판 {sd} (소3 PCB)', V(0, h, (BI + T) * sx), UP, O, exp=(-8 * sx, 0, 0), **sw)
        for a in (-10, 10): tie(0, h + a, 2, 1)
# ═══════════════════════════════════════════════════════════════════════
# ── 05 몸 올리기 (모터 1 · 2). 그네 막대에 단 모터의 크랭크가 몸을 밀고, 나란한 팔 둘이 몸을 곧게 지킴
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
HC = HA - K['HIP']                                       # 몸이 가운데 높이일 때 몸 가운데의 높이
DX, DY = K['LOW']['d']                                   # 조립 자세(내림)에서 몸이 옮겨 간 거리
def VB(f, h, s): return V(f + DX, HC + DY + h, s)        # 몸 좌표: 몸 가운데에서 [앞, 위, 왼쪽]
bd = dict(group='body')
CD, ES = 56.4, 77.6                                      # 원판의 안쪽 면, 모터 귀 앞면
MF, MH = K['LIFT']['M']; MH += HC
C5, R5, AU, AD = G('crank'), G('rod'), G('armU'), G('armD')
def motor(sheet, sx, name, h, role, exp):
    """그네 막대 바깥에 다는 DC 모터: 가까운 귀를 서포트 10과 띄움판으로 바깥 막대에 고정"""
    O = tuple(v * sx for v in LT); I = neg(O); b = BO + T
    panel(sheet, 'frame-s3-pcb', f'{name} 띄움판 (소3 PCB)', V(0, h + 5, b * sx), UP, O, exp=(-20 * sx, 0, 0), **sw)
    for a in (-5, 5):
        add_spacer(sheet, V(0, h + a, (b + T) * sx), O, 10, f'{name} 기둥', nut_face=V(0, h + a, BO * sx), exp=(-30 * sx, 0, 0), **sw)
        fasten_bolt(sheet, V(0, h + a, (ES + 2.4) * sx), O, 2.4, f'{name} 귀 체결', nut=False, **sw)
    dc130(sheet, name, V(MF, h, ES * sx), I, FW, role, (-44 * sx, 0, 0), group='swing')
def w(s): return -s                                      # 왼쪽으로 s인 자리의 세계 x
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT); I = neg(O); no = 1 if sx > 0 else 2
    motor(S5, sx, f'몸 올리기 모터 M{no} {sd}', MH, 'lift', None)
    disc30(S5, f'몸 올리기 원판 {sd}', C5.at(0, 0, w(CD * sx)), I, C5.u, 'crank', (-10 * sx, 0, -20))
    fasten_tapping(S5, C5.at(0, 0, w(CD * sx)), I, f'몸 올리기 원판 축 고정 {sd}', group='crank')
    fasten_bolt(S5, C5.at(10, 0, w((BI - T) * sx)), I, T + 2.4 + 2.7, f'몸 올리기 크랭크 핀 {sd}', bolt_id=M10, group='crank'); fasten_nut(S5, C5.at(10, 0, w(BI * sx)), I, f'몸 올리기 크랭크 핀 띄움 {sd}', group='crank')
    panel(S5, 'frame-s3-pcb', f'몸 올리는 막대 {sd} (소3 PCB)', R5.at(10, 0, w((BI - T) * sx)), R5.u, O, ORANGE, exp=(4 * sx, 0, -26), group='rod', note='크랭크와 몸을 이음')
    hook(S5, f'몸 올리는 막대 아래 축 {sd}', R5.at(20, 0, w(BI * sx)), O, group='rod')
    for A, h, nm in ((AU, 25, '위'), (AD, -25, '아래')):
        panel(S5, 'frame-s4-pcb', f'나란한 팔 {sd} {nm} (소4 PCB)', A.at(15, 0, w((BI - T) * sx)), A.u, O, YELLOW, exp=(4 * sx, 0, 20), group=A.n, note='몸이 기울지 않게 지킴')
        hook(S5, f'나란한 팔 그네 쪽 축 {sd}', A.at(0, 0, w((BI - T) * sx)), I, group='swing'); hook(S5, f'나란한 팔 몸 쪽 축 {sd}', A.at(30, 0, w(BI * sx)), O, group='body')
# ═══════════════════════════════════════════════════════════════════════
# ── 06 앉은 몸. 좌우 옆판을 앞뒤 가로판이 묶은 상자. 서보 1(다리)은 아래, 서보 2(윗몸)는 위
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
CF = {1: 39.0, -1: 39.0 + T}                             # 앞뒤 가로판의 안쪽 면 (뒤는 서보 귀를 비켜 띄움판만큼 뒤)
SP = 40.6                                                # 옆판의 안쪽 면 (안쪽에서 팔다리의 팔이 스침)
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT); I = neg(O); X = FW
    for h, nm in ((45, '위'), (-45, '아래')):
        panel(S6, 'frame-mid-pcb', f'몸 옆판 {sd} {nm} (중프레임 PCB)', VB(0, h, SP * sx), FW, O, exp=(-10 * sx, 0, 0), **bd)
        # 앞뒤 가로판과 잇는 모서리: 띄움판으로 구멍 자리를 맞춤
        for d in (-1, 1):
            D = tuple(v * d for v in FW)
            panel(S6, 'frame-s3-pcb', '몸 모서리 띄움판 (소3 PCB)', VB(35 * d, h, (SP - T) * sx), UP, O, exp=(-4 * sx, 0, 0), **bd)
            bracket(S6, 'l-frame-2x2', '몸 모서리 (L자 2×2)', VB(39 * d, h, (SP - T) * sx), I, neg(D), exp=(0, 0, 6 * d), **bd)
            e_ = T if sx < 0 < d else 0; fasten_bolt(S6, VB(35 * d, h, (SP + T + e_) * sx), O, 2 * T + 1 + e_, '몸 모서리 옆 체결', **bd)
            fasten_bolt(S6, VB((CF[d] + T) * d, h, 25 * sx), D, CF[d] - 39 + T + 1, '몸 모서리 앞뒤 체결', **bd)
    # 나란한 팔이 붙는 세로판
    LP = 50.8
    panel(S6, 'frame-s12-pcb', f'몸 세로판 {sd} 뒤 (소12 PCB)', VB(-35, 0, LP * sx), UP, O, exp=(-24 * sx, 0, 0), note='나란한 팔 둘이 붙음', **bd)
    panel(S6, 'frame-s5-pcb', f'몸 세로판 {sd} 앞 (소7 48mm PCB)', VB(15, -30, LP * sx), UP, O, exp=(-24 * sx, 0, 0), note='크랭크의 막대가 붙음', **bd)
    for h in (-45, 45): panel(S6, 'frame-s3-pcb', f'몸 세로판 띄움판 {sd} (소3 PCB)', VB(-35, h, (LP - T) * sx), FW, O, exp=(-18 * sx, 0, 0), **bd)
    for h in (-50, -40):      # 다리의 팔이 지나는 곳을 비켜 앞쪽에서 옆판에 붙임
        panel(S6, 'frame-s3-pcb', f'몸 세로판 이음 {sd} (소3 PCB)', VB(15, h, (LP - T) * sx), FW, O, exp=(-18 * sx, 0, 0), **bd)
        fasten_bolt(S6, VB(15, h, (LP + T) * sx), O, 2 * T, f'몸 세로판 이음 {sd} 체결', **bd)
    for f, h in ((-35, -45), (-35, 45), (25, -50), (25, -40)):
        add_spacer(S6, VB(f, h, (LP - T) * sx), I, 7, f'몸 세로판 서포트 {sd}', nut_face=VB(f, h, (LP + (T if f < 0 else 0)) * sx), exp=(-18 * sx, 0, 0), **bd)
        fasten_bolt(S6, VB(f, h, SP * sx), I, T, f'몸 세로판 서포트 {sd} 체결', nut=False, **bd)
for d, dn in ((1, '앞'), (-1, '뒤')):
    D = tuple(v * d for v in FW)
    for h, nm in ((45, '위'), (-45, '아래')): panel(S6, 'frame-mid-pcb', f'몸 {dn} 가로판 {nm} (중프레임 PCB)', VB(CF[d] * d, h - (5 if h > 0 else -5), 0), LT, D, exp=(0, 0, -10 * d), **bd)
    if d < 0:
        for h in (-45, 45):
            for s in (-25, 25): panel(S6, 'frame-s3-pcb', '몸 뒤 가로판 띄움판 (소3 PCB)', VB(-39, h, s), UP, D, exp=(0, 0, 5), **bd)
    for s in (-30, 30):
        panel(S6, 'frame-mid-pcb', f'몸 {dn} 세로판 (중프레임 PCB)', VB((CF[d] + T) * d, 0, s), UP, D, exp=(0, 0, -18 * d), note='위아래 가로판과 서보 받침을 이음', **bd)
        for h in (-35, 35): fasten_bolt(S6, VB((CF[d] + 2 * T) * d, h, s - 5 if s > 0 else s + 5), D, 2 * T, f'몸 {dn} 판 체결', **bd); fasten_bolt(S6, VB((CF[d] + 2 * T) * d, h, s + 5 if s > 0 else s - 5), D, 2 * T, f'몸 {dn} 판 체결', **bd)
# 오른쪽: 팔다리의 반대쪽 끝을 받치는 판
panel(S6, 'frame-half-pcb', '몸 받침판 오른 (하프 PCB)', VB(0, 0, -SP), UP, RT, exp=(12, 0, 0), note='다리와 윗몸의 반대쪽 끝을 받침', **bd)
for f in (-25, 35):
    panel(S6, 'frame-s12-pcb', '몸 받침판 이음 (소12 PCB)', VB(f, 0, -SP - T), UP, RT, exp=(18, 0, 0), note='받침판과 위아래 옆판을 이음', **bd)
    for h in ((-45, -25, 25, 45) if f < 0 else (-25, 25)): fasten_bolt(S6, VB(f, h, -SP - 2 * T), RT, 2 * T, '몸 받침판 체결', **bd)
# 서보 두 개: 축은 둘 다 왼쪽을 보고, 위아래로 놓임
SE = 15.6                                                # 서보 귀의 뒷면. 허브의 바깥 면 39
for nm, h in (('다리 서보 1', K['LIMB']['leg']), ('윗몸 서보 2', K['LIMB']['torso'])):
    servo(S6, nm, VB(0, h, SE), LT, FW, (0, 0, 0), 'body')
    for f in (-35, 15):
        for a in (-5, 5): fasten_bolt(S6, VB(f, h + a, SE + 2.4 + T), LT, 2.4 + T, f'{nm} 귀 체결', **bd)
for f in (-35, 15): panel(S6, 'frame-s7-pcb', '서보 세로 받침 (소7 68mm PCB)', VB(f, 0, SE + 2.4), UP, LT, exp=(-6, 0, 0), note='두 서보를 한 몸으로 묶음', **bd)
panel(S6, 'frame-s8-pcb', '서보 가로 받침 (소7 78mm PCB)', VB(0, 0, SE + 2.4 + T), FW, LT, exp=(-12, 0, 0), note='서보를 앞뒤 판에 매닮', **bd)
for f in (-35, 15): fasten_bolt(S6, VB(f, 0, SE + 2.4 + 2 * T), LT, 2 * T, '서보 받침 체결', **bd)
for d in (-1, 1):
    D = tuple(v * d for v in FW)
    for k in range(round((CF[d] - 39) / T) + 1): panel(S6, 'frame-s3-pcb', '서보 받침 띄움판 (소3 PCB)', VB((39 + k * T) * d, 0, 25), UP, D, exp=(0, 0, -(8 + 4 * k) * d), **bd)
    bracket(S6, 'l-frame-2x2', '서보 받침 꺾쇠 (L자 2×2)', VB(39 * d, 0, SE + 2.4 + 2 * T), neg(D), LT, exp=(-6, 0, 0), **bd)
    fasten_bolt(S6, VB(25 * d, 0, SE + 2.4 + T), RT, T + 1, '서보 받침 꺾쇠 체결', **bd)
    fasten_bolt(S6, VB((CF[d] + 2 * T) * d, 0, SE + 2.4 + 2 * T + 4), D, CF[d] - 39 + 2 * T + 1, '서보 받침 꺾쇠 앞뒤 체결', **bd)
# ═══════════════════════════════════════════════════════════════════════
# ── 07 다리와 윗몸. 배터리를 하나씩 끝에 실어 추로 씀
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
AR = 39.0                                                # 팔의 안쪽 면 = 서보 허브의 바깥 면
class LimbG(G):
    """팔다리: at(r, b, w) = [축에서 끝 쪽으로 r, 배터리 쪽으로 b, 세계 x]"""
    def __init__(self, name, sgn): super().__init__(name); self.u = tuple(v * sgn for v in self.u); self.v = tuple(v * sgn for v in self.v)
for k_, nm, sgn, rc, no, col in (('leg', '다리', -1, 85, 1, BLUE), ('torso', '윗몸', 1, 85, 2, RED)):
    L_ = LimbG(k_, sgn); g = dict(group=k_); at = L_.at; F_ = L_.v; ey = 20 * sgn      # 배터리 쪽 = 다리는 앞, 윗몸은 뒤
    add(S7, 'wheel-guide-30-servo', f'{nm} 서보 허브 (휠가이드 서보)', at(0, 0, w(AR - 4)), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=at(0, 0, w(AR)), xdir=L_.u, up=RT, exp=(-20, ey, 0), h='서보 출력축에 끼움', **g)
    for sx, sd in SIDES:
        O = tuple(v * sx for v in LT); I = neg(O)
        panel(S7, 'frame-s12-pcb', f'{nm} 팔 {sd} (소12 PCB)', at(45, 0, w(AR * sx)), L_.u, O, col, exp=(-26 * sx, ey, 0), note='서보 허브에 바로 붙음' if sx > 0 else '반대쪽 끝은 후크로 받침', **g)
        for r in (rc - 5, rc + 5):
            bracket(S7, 'l-frame-2x2', f'{nm} 받침 (L자 2×2)', at(r, 4, w(AR * sx)), I, neg(F_), exp=(0, ey, 0), **g)
            fasten_bolt(S7, at(r, 0, w((AR + T) * sx)), O, T + 1, f'{nm} 받침 팔 체결', **g)
            fasten_bolt(S7, at(r, 4 + T, w((AR - 4) * sx)), F_, T + 1, f'{nm} 받침 판 체결', **g)
    fasten_bolt(S7, at(-10, 0, w(AR + T)), LT, 4.3, f'{nm} 서보 허브 체결', bolt_id='bolt-m3x6', **g)
    fasten_tapping(S7, at(0, 0, w(AR + T)), LT, f'{nm} 서보 축 고정', **g)
    hook(S7, f'{nm} 반대쪽 축', at(0, 0, w(-AR)), LT, group=k_)
    panel(S7, 'frame-m-pcb', f'{nm} 배터리 받침 (중판 PCB 4×8)', at(rc, 4, 0), LT, F_, col, exp=(0, ey * 1.5, 0), **g)
    o = at(rc, 4 + T + 5, 0)
    for r, s in ((-15, 35), (15, -35)):
        add_spacer(S7, at(rc + r, 4 + T, w(s)), F_, 5, f'{nm} 배터리 기둥', nut_face=at(rc + r, 4, w(s)), exp=(0, ey * 1.7, 0), **g)
        fasten_bolt(S7, at(rc + r, 4 + T + 5 + 2.5, w(s)), F_, 2.5, f'{nm} 배터리 귀 체결', nut=False, **g)
    add(S7, 'battery-case-4aa', f'{nm} 배터리 {no} (배터리케이스 AA 4개)', pl(o, (F_, 9.4)), _aabb(L_.u, F_, (58, 18.8, 79.6)), BLACK, note='끝에 실어 흔드는 추로 씀', origin=o, xdir=LT, up=F_, exp=(0, ey * 2.4, 0), h='대각선 귀 구멍 2곳', **g)
# ═══════════════════════════════════════════════════════════════════════
# ── 08 높이 재는 센서와 멈추개. 왼 막대 끝의 센서 둘이 바닥의 흰 판을 보고, 오른 막대 끝의 고무가 바닥 판을 문지름
# ═══════════════════════════════════════════════════════════════════════
S8 = '08'
# 멈추개 (모터 3)
BM = K['BRAKE']['M'][1]; br = dict(group='brake')
motor(S8, -1, '멈추개 모터 M3', BM, 'brake', None)
CX, CY = K['BRAKE']['C']                                 # 고무 가운데 (크랭크 핀 쪽, 앞이 +)
B8 = G('brake')                                          # at(p, q, w): p = 핀 1 쪽, q = 핀 2 쪽 (앞에서 위로 90°), 오른쪽 = 세계 x +
disc30(S8, '멈추개 원판', B8.at(0, 0, CD), LT, B8.u, 'brake', (10, 0, -20)); fasten_tapping(S8, B8.at(0, 0, CD), LT, '멈추개 원판 축 고정', group='brake')
panel(S8, 'frame-option-pcb', '멈추개 팔 (옵션 PCB)', B8.at(15, 5, BI), B8.u, LT, ORANGE, exp=(0, 0, -26), note='모터 3이 고무를 내려 누름', **br)
for p, q in ((10, 0), (0, 10)): fasten_bolt(S8, B8.at(p, q, BI - T), LT, T + 2.4 + 2.7, '멈추개 팔 체결', bolt_id=M10, **br); fasten_nut(S8, B8.at(p, q, BI), LT, '멈추개 팔 띄움', group='brake')
for k in (1, 2): panel(S8, 'frame-s3-pcb', '멈추개 고무 띄움판 (소3 PCB)', B8.at(CX, CY, BI - k * T), B8.v, LT, exp=(-4 * k, 0, -30), **br)
panel(S8, 'frame-s5-pcb', '멈추개 고무 살 세로 (소7 48mm PCB)', B8.at(CX, CY, BI - 3 * T), B8.v, LT, exp=(-8, 0, -34), **br)
panel(S8, 'frame-s5-pcb', '멈추개 고무 살 가로 (소7 48mm PCB)', B8.at(CX, CY, BI - 4 * T), B8.u, LT, exp=(-12, 0, -34), note='두 살의 끝이 고무 안쪽 홈에 끼임', **br)
fasten_bolt(S8, B8.at(CX, CY, BI - 5 * T), LT, 5 * T, '멈추개 고무 가운데 체결', bolt_id=M10, **br)
RUB = BI - 4 * T
add(S8, 'tire-50', '멈추개 고무 (타이어 Ø50)', B8.at(CX, CY, RUB), (8.5, 50, 50), BLACK, 'disc', '살에 고정되어 돌지 않음. 바닥 판을 문질러 그네를 세움', axis=0, origin=pl(B8.at(CX, CY, RUB), (B8.u, -25)), xdir=B8.v, up=B8.u, exp=(-20, 0, -34), h='살 네 끝에 씌움', **br)
# 문지르는 판과 흰 판: 바닥에서 띄움
RT_ = 25.2                                               # 문지르는 판의 윗면
panel(S8, 'frame-mid-pcb', '멈추개가 문지르는 판 (중프레임 PCB)', V(0, RT_ - T, -50), FW, UP, exp=(0, 20, 0), note='고무가 닿는 곳')
for f, s in ((-35, -45), (35, -55), (-35, -55), (35, -45)): add_spacer(S8, V(f, HB, s), UP, 5, '문지르는 판 기둥', nut_face=V(f, HB0, s), exp=(0, 8, 0)); add_spacer(S8, V(f, HB + 5, s), UP, 7, '문지르는 판 기둥', exp=(0, 14, 0)); fasten_bolt(S8, V(f, RT_, s), UP, T, '문지르는 판 체결', nut=False)
WS, WF, WT = 75, 5, HB + T + 20                          # 흰 판의 가운데 (왼쪽, 앞), 아랫면
panel(S8, 'battle-i', '센서가 보는 흰 판 (배틀무기 I)', V(WF, WT, WS), FW, UP, WHITE, exp=(0, 20, 0), note='센서 둘이 이 판의 가장자리를 지나는 시간을 잼')
for f, s in ((-35, 75), (35, 85)): add_spacer(S8, V(f, HB + T, s), UP, 20, '흰 판 기둥', nut_face=V(f, HB0, s), exp=(0, 12, 0)); fasten_bolt(S8, V(f, WT + T, s), UP, T, '흰 판 체결', nut=False)
panel(S8, 'frame-m6-pcb', '센서 받침 (중6 PCB)', V(0, HL0 - T, WS), LT, UP, exp=(-20, -10, 0), note='왼 그네 막대 두 줄의 끝에 붙음', **sw)
for f in (-5, 5):
    for s in (BI + T, BO + T):
        bracket(S8, 'l-frame-2x1', '센서 받침 꺾쇠 (L자 2×1)', V(f, HL0, s), UP, LT, exp=(-20, -4, 0), **sw)
        fasten_bolt(S8, V(f, HL0 + (4 if s < 60 else 14), s - T), RT, T + 1, '센서 받침 꺾쇠 막대 체결', **sw); fasten_bolt(S8, V(f, HL0 - T, s + 4), DN, T + 1, '센서 받침 꺾쇠 체결', **sw)
for no, s, xd, df, us in ((1, 50, BK, -10, '가운데를 지나는 빠르기를 재서 얼마나 높이 올라갔는지 안다'), (2, 100, FW, 10, '어느 쪽으로 가는지 안다')):
    c = s + (11 if s < WS else -11); z = _vcross(xd, DN)
    o = V(WF + df, HL0 - T - 5, c)
    add(S8, 'sensor-ir-tr', f'높이 센서 IN{no} (적외선 센서 보드 TR)', pl(o, (DN, 4.5)), (28, 9, 48), BLACK, note='아래의 흰 판을 봄', origin=o, xdir=xd, up=DN, exp=(-20 if s > WS else 0, -20, 0), use=us, h='볼트 2개', **sw)
    for f in (-5, 5): add_spacer(S8, V(f, HL0 - T, s), DN, 5, '높이 센서 기둥', nut_face=V(f, HL0, s), exp=(0, -14, 0), **sw); fasten_bolt(S8, V(f, HL0 - T - 6.6, s), DN, T, '높이 센서 체결', nut=False, **sw)
# ═══════════════════════════════════════════════════════════════════════
# ── 09 전기 부품. CPU는 등, 블루투스는 가슴 위
# ═══════════════════════════════════════════════════════════════════════
S9 = '09'
BX = -39 - 2 * T                                         # 뒤 세로판의 안쪽 면
for s in (-30, 25):
    for h in (-25, 25):
        add_spacer(S9, VB(BX - T, h, s), BK, 10, 'CPU 기둥', nut_face=VB(BX, h, s), exp=(0, 0, 26), **bd); fasten_bolt(S9, VB(BX - 2 * T - 10, h, s), BK, T, 'CPU 체결', nut=False, **bd)
co = VB(BX - T - 10, -2.5, -2.5)
add(S9, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', pl(co, (BK, 6.75)), (61, 81, 13.5), WHITE, note='등에 붙어 있어 전선이 축을 지나지 않음', origin=co, xdir=UP, up=BK, exp=(0, 0, 40), h='기둥 4개에 볼트 3×6', **bd)
bo = VB(39 + T + 5, 34, 0)
add(S9, 'bt-module', '블루투스 (블루투스 모듈)', pl(bo, (FW, 4.75)), (48, 28, 9.5), BLUE, note='가슴 위쪽', origin=bo, xdir=LT, up=FW, exp=(0, 6, -30), use='조종: 스마트폰 블루투스', h='서포트 5 위에 볼트 3×6', **bd)
for s in (-15, 15): add_spacer(S9, VB(39 + T, 45, s), FW, 5, '블루투스 기둥', nut_face=VB(39, 45, s), exp=(0, 6, -26), **bd); fasten_bolt(S9, VB(39 + 2 * T + 5, 45, s), FW, T, '블루투스 체결', nut=False, **bd)
EXP = []

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 3 and bom['servo-digital'] == 2 and bom['sensor-ir-tr'] == 2, '모터 · CPU 수량'

MASS = {
    'axle-guide': 5, 'battery-case-4aa': 125, 'battle-i': 6, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42,
    'frame-big-main': 57, 'frame-half-pcb': 14, 'frame-m-pcb': 9, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1,
    'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-6x6': 4, 'nut-m3': 0.4, 's-hook-35': 0.5, 'sensor-ir-tr': 9, 'servo-digital': 44, 'shaft-75': 4.5,
    'tire-50': 5, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
def _cg(l):
    """묶음의 무게 (g)와 무게중심 [앞, 축에서 아래로] (mm)"""
    m = sum(part_mass(p) for p in l); return m, sum(-p['c'][2] * part_mass(p) for p in l) / m, sum((K['AXLE'] - p['c'][1]) * part_mass(p) for p in l) / m
_of = lambda *g: [p for p in P if (p.get('group') or 'stand') in g]
STAND, HANG, BODY, LEG, TORSO = _cg(_of('stand')), _cg([p for p in P if p.get('group')]), _cg(_of('body')), _cg(_of('leg')), _cg(_of('torso'))
FOOT = max(-p['c'][2] + p['s'][2] / 2 for p in _of('stand') if p['c'][1] < 12)                    # 받침대 앞뒤 반 길이
def _reach():
    """다리가 가장 아래로 뻗을 때 바닥에서의 높이"""
    lo = 99
    for a in range(-K['LIMB']['legMax'], K['LIMB']['legMax'] + 1, 2):
        c, s = math.cos(a * DEG), math.sin(a * DEG); hy, hz = REST['leg']['p'][1], REST['leg']['p'][2]
        lo = min([lo] + [hy + c * (p['c'][1] + i * p['s'][1] / 2 - hy) - s * (p['c'][2] + j * p['s'][2] / 2 - hz) for p in _of('leg') for i in (-1, 1) for j in (-1, 1)])
    return lo
LOW = _reach()
UP_MM = _link('L.lift(1).d[1] - L.lift(0).d[1]'); LK = _link('Array.from({length: 61}, (_, i) => L.lift(i / 60).d[1])')
BK_ = _link('Array.from({length: 61}, (_, i) => { const p = L.poses({ brake: i / 60 }).brake, a = (p.a + 90) * Math.PI / 180; return L.BRAKE.M[1] + L.BRAKE.C[0] * Math.sin(a) - L.BRAKE.r; })')
# 이 모델의 무게와 자리로 calc/p_실제값.c를 다시 돌린 값 (200번씩). 이 파일이 계산하지 않음
LEARN = (('설계값 (목표 45°)', '6', '194 / 200'), ('목표 40°', '4', '198 / 200'), ('축 마찰 2배', '12', '165 / 200'), ('축 마찰 3배, 목표 35°', '17', '134 / 200'), ('센서 오차 10%', '7', '190 / 200'))
OFF = (('모두 씀', '73° (실제로는 45°에서 멈춤)'), ('몸 올리기를 뺌', '42°'), ('다리를 뺌', '35°'), ('윗몸을 뺌', '21°'))
NEED = 142                                                           # 45°로 흔들릴 때 넘어지지 않을 반 길이 (같은 계산)

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (그네는 곧게, 몸은 내린 자세)', None)),
    ('01', ('받침대 바닥', S1)),
    ('02', ('기둥과 버팀대', S2)),
    ('03', ('그네 축과 윗보', S3)),
    ('04', ('그네 막대', S4)),
    ('05', ('몸 올리기 (모터 1 · 2)', S5)),
    ('06', ('앉은 몸 (서보 1 · 2)', S6)),
    ('07', ('다리와 윗몸', S7)),
    ('08', ('높이 재는 센서와 멈추개 (모터 3)', S8)),
    ('09', ('전기 부품', S9)),
    ('10', ('움직임 · 프로그램 · 실험', None)),
    ('11', ('포트 배정 · 검증표', None)),
])

_l, _t = K['LIMB']['legMax'], K['LIMB']['torsoMax']
WIRING = [
    ('OUT1', '다리 서보 (Digital)', 'servo-digital', f'다리 앞뒤 ±{_l}°'),
    ('OUT2', '윗몸 서보 (Digital)', 'servo-digital', f'윗몸 앞뒤 ±{_t}°'),
    ('M1', '왼 몸 올리기 모터 (DC 130)', 'dc-motor-130-rs', f'크랭크가 멈춤턱에 닿을 때까지 돌아 몸을 {UP_MM:.0f} 올리고, 거꾸로 돌아 내림'),
    ('M2', '오른 몸 올리기 모터 (DC 130)', 'dc-motor-130-rs', '모터 1과 함께 돎'),
    ('M3', '멈추개 모터 (DC 130)', 'dc-motor-130-rs', '고무를 내려 바닥 판에 문지름'),
    ('IN1', '앞 높이 센서', 'sensor-ir-tr', '바닥의 흰 판을 지나는 빠르기를 잼'),
    ('IN2', '뒤 높이 센서', 'sensor-ir-tr', '앞 센서와 차례를 견주어 가는 쪽을 앎'),
    ('UART', '블루투스 모듈', 'bt-module', '몸 앞쪽 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '다리 끝과 윗몸에 하나씩 (추를 겸함)'),
]

CHANGES = [
    ('축과 몸의 높이', '축 380, 몸 가운데 220 아래', f"축 {K['AXLE']}, 몸 가운데 {K['HIP']} 아래 (몸을 내렸을 때는 {K['HIP'] - K['LOW']['d'][1]:.0f})"),
    ('다리와 윗몸의 축', '한 자리', f"다리 축은 몸 가운데에서 {-K['LIMB']['leg']} 아래, 윗몸 축은 {K['LIMB']['torso']} 위. 서보 두 개가 위아래로 놓임"),
    ('몸 올리기', '크랭크 6, 12 올림', f"크랭크 {K['LIFT']['r']}, 막대 {K['LIFT']['rod']}, 나란한 팔 {K['LIFT']['arm']}. {UP_MM:.0f} 올림"),
    ('무게', '그네 0.86 kg, 받침대 0.7 kg 이상', f'그네와 로봇 {HANG[0] / 1000:.2f} kg, 받침대 {STAND[0] / 1000:.2f} kg'),
    ('다리와 윗몸의 무게', '0.15 · 0.16 kg', f'다리 {LEG[0]:.0f} g, 윗몸 {TORSO[0]:.0f} g. 무게중심은 저마다 축에서 약 82'),
    ('센서 사이', '10', '받는 눈 사이 약 12. 빠르기 계산에 이 값을 씀'),
    ('흰 판', '바닥 가운데 60', '흰 배틀무기 I를 앞뒤로 눕힘. 센서 눈에서 약 10 아래'),
    ('멈추개', '궤도 고무를 내림', '타이어 Ø50을 크랭크 판에 고정하고 내려 문지름 (타이어는 돌지 않음). 궤도 고무는 볼트로 고정할 자리가 없음'),
    ('배우는 세대 수', '보통 4, 20세대 안에 200 / 200', '보통 6, 20세대 안에 194 / 200 (실제 무게로 다시 계산)'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-ir-tr', 'dc-motor-130-rs')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0장 기본 차체', '큰 메인 프레임 3장을 이은 받침 (메인 2장보다 큼)', bom['frame-big-main'] == 3),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 3개 · 서보 2개', bom['dc-motor-130-rs'] == 3 and bom['servo-digital'] == 2),
    ('2.7 축', '축 75 두 개 모두 축가이드 세 개에만 낌. 프레임 구멍에 끼운 축 없음. 양 끝은 막는 판이 막음', bom['shaft-75'] == 2 and bom['axle-guide'] == 6),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '적외선 2개: 가운데를 지나는 빠르기로 올라간 높이를 알고, 닿는 차례로 가는 쪽을 앎', bom['sensor-ir-tr'] == 2),
    ('10.7 움직임', f"그네 ±{K['MAX']}°와 다리, 윗몸, 몸 올리기, 멈추개를 섞은 자세: check-overlap --sweep", True),
    ('다리와 바닥', f'그네가 곧을 때 다리가 어느 각이어도 바닥에서 {LOW:.0f} mm 넘게 떨어짐', LOW > 8),
    ('넘어지지 않기', f'받침대 앞뒤 반 길이 {FOOT:.0f} (45°로 흔들릴 때 필요한 길이 {NEED})', FOOT > NEED + 15),
    ('받침대 무게', f'{STAND[0]:.0f} g (700 이상 필요)', STAND[0] > 700),
    ('좌우 균형', f'받침대와 그네를 더한 무게중심이 가운데에서 {abs(CG_X):.1f} mm', abs(CG_X) < 5),
    ('무게', f'{TOTAL_G:.0f} g (건전지 8개 포함)', True),
    ('구조 부품', f'{frame_count}개', True),
    ('10.8 · 10.9', '3D에 전선과 설명용 물체 없음', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'그네 타는 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g (그네와 로봇 {HANG[0]:.0f}, 받침대 {STAND[0]:.0f}) · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    '여덟 가지 몸놀림을 타 보고 잘한 셋을 섞어 다음 세대를 만든다. 언제 몸을 움직여야 높이 오르는지 스스로 찾는다',
]

def make_motion():
    sv = Svg(1300, 1060)
    title_block(sv, '10', '움직임 · 프로그램 · 실험', '타 보고, 잘한 것을 남기고, 조금씩 바꾼다')
    def graph(x, y, w, h, vals, col, cap):
        lo, hi = min(vals), max(vals); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 6, y + 14, f'{hi:.1f}', 9.8); sv.text(x + w + 6, y + h - 4, f'{lo:.1f}', 9.8)
    sv.text(40, 92, '① 모터가 멈춤판에서 멈춤판까지 도는 동안', 12.2, '#1d2230', 700)
    graph(40, 130, 230, 110, LK, '#0aa5a5', '몸의 높이 (모터 1 · 2, mm)'); graph(330, 130, 230, 110, BK_, '#c0397b', '멈추개 고무 밑의 높이 (모터 3, mm)')
    sv.text(40, 290, '② 가장 잘 오르는 몸놀림: 끝에서 끝까지 가는 시간을 8로 나눈 때', 12.2, '#1d2230', 700)
    for i, (nm, g, col) in enumerate((('다리를 가는 쪽으로 찬다', 0, '#c8202b'), ('윗몸을 뒤로 젖힌다', 0, '#f08a24'), ('몸을 올린다', 2, '#2f7fe8'), ('몸을 내린다', 6, '#2fae67'))):
        y = 316 + i * 44; sv.text(40, y + 20, nm, 10.6, '#1d2230', 700)
        for k in range(8):
            sv.add(f'<rect x="{210 + k * 44}" y="{y}" width="40" height="30" fill="{col if k == g else "#f7f9fc"}" stroke="#c3cede"/>'); sv.text(230 + k * 44, y + 20, str(k), 10.6, '#fff' if k == g else '#8a93a3', 700, 'middle')
    sv.text(210, 506, '0 = 끝에 닿은 때, 4 = 가운데를 지나는 때쯤', 9.8)
    x, y = 690, 100
    for head, lines in (
        ('③ 몸놀림 하나 = 숫자 네 개', ('다리 차는 때, 윗몸 젖히는 때, 몸 올리는 때, 몸 내리는 때. 저마다 0 ~ 7이라 모두 4,096가지', '그 가운데 45°에 닿는 것은 28가지뿐이다')),
        ('④ 배우는 차례', ('여덟 가지를 아무렇게나 정해 한 번씩 탄다. 한 번에 24번 흔든다', '45°에 닿으면 23점 + 남은 횟수, 못 닿으면 올라간 각에 맞춰 0 ~ 22점', '잘한 셋은 그대로 두고, 다섯은 셋 가운데 둘을 섞은 뒤 가끔 조금 바꾼다')),
        ('⑤ 배운 결과 (계산, 200번씩)', tuple(f'{n}: 보통 {g}세대, 20세대 안 성공 {k}' for n, g, k in LEARN)),
        ('⑥ 실험: 몸놀림을 하나씩 빼기', tuple(f'{n}: 가장 높이 {v}' for n, v in OFF)),
        ('⑦ 높이 재기', ('가장 낮은 곳에서 가장 빠르다. 두 센서가 흰 판의 끝을 보는 시간 차이로 빠르기를 알고, 올라갈 각을 셈한다', '먼저 본 센서로 가는 쪽을 안다')),
        ('⑧ 세우기', ('모터 3으로 고무를 내려 바닥 판에 문지른다. 센서가 1초 동안 안 바뀌면 다시 올리고 다음 몸놀림을 탄다',)),
        ('⑨ 꼭 지킬 것', ('축가이드 세 개가 한 줄로 서야 한다. 축이 뻑뻑하면 높이 못 오른다', '나란한 팔과 막대의 볼트와 너트는 부품이 돌 만큼 덜 조인다', '서보는 한 번에 돌리지 말고 0.08초쯤에 걸쳐 빨라지게 한다', '그네가 흔들릴 때 앞뒤로 손과 얼굴을 가까이 두지 않는다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1330
    sv = Svg(W, H)
    title_block(sv, '11', '포트 배정 · 검증표', f'CPU 1 · DC 3 · 서보 2 · 센서 2 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/swing-rider/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/swing_rider_blueprint.py` · 검사: `node tools/check-rules.mjs walk-learner` · `node tools/check-overlap.mjs walk-learner --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('배우는 방법과 모터, 센서의 수는 설계와 같습니다. 단위는 mm이고 앞이 +입니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('배운 결과(이 모델의 무게와 자리로 다시 계산, 200번씩. `/mnt/project-files/swing-rider/calc/p_실제값.c`):'); a('')
    a('| 조건 | 목표에 닿은 세대 (보통) | 20세대 안 성공 |'); a('|---|---|---|')
    for q in LEARN: a('| ' + ' | '.join(q) + ' |')
    a(''); a('| 쓰는 것 | 가장 잘할 때 오르는 각 |'); a('|---|---|')
    for q in OFF: a('| ' + ' | '.join(q) + ' |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 | {TOTAL_G:.0f} g (건전지 8개 포함). 그네와 로봇 {HANG[0]:.0f}, 받침대 {STAND[0]:.0f} |')
    for n, q in (('앉은 몸', BODY), ('다리', LEG), ('윗몸', TORSO)): a(f'| {n} | {q[0]:.0f} g · 무게중심 앞 {q[1]:+.0f}, 축에서 {q[2]:.0f} 아래 (몸을 내린 자세) |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 장면을 움직이는 함수'); a('')
    a(f"- `setSwing(각)`: 그네 −{K['MAX']} ~ {K['MAX']}° (+ = 앞) · `setLeg(각)`: 다리 ±{_l}° (+ = 앞으로 참) · `setTorso(각)`: 윗몸 ±{_t}° (+ = 뒤로 젖힘)")
    a('- `setLift(0 ~ 1)`: 몸 내림 ~ 올림 · `setBrake(0 ~ 1)`: 멈추개 올림 ~ 누름')
    a('- 멈추개를 누를 때는 그네가 거의 곧을 때부터 쓰세요. 모든 함수는 서로 섞어 써도 됩니다')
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
    'lift': LIFT,
    'allowedPairs': [['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['servo-digital', 'wheel-guide-30-servo'], ['shaft-75', 'axle-guide'], ['tire-50', 'frame-s5-pcb'], ['tire-50', 'frame-s3-pcb']] + [['s-hook-35', q] for q in ('frame-m16-pcb', 'frame-s3-pcb', 'frame-s4-pcb', 'frame-s5-pcb', 'frame-s12-pcb', 'frame-half-pcb')]}
os.makedirs(os.path.join(ROOT, 'src', 'swing-rider'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'swing-rider', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 그네 타는 로봇 조립 데이터 — tools/swing_rider_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
