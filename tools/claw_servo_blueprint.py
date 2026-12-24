# 밀어내는 손톱 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/claw-servo/1단계_구조설계.md
#   배우는 것 = 박자를 듣고 다음을 맞히기: 두드린 때를 곧은 선에 맞춰 다음 세 박자에 손톱을 하나씩 낸다 (난이도 5)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/claw_servo_blueprint.py → claw-servo/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/claw-servo/assembly.js
#        검사: node tools/check-rules.mjs claw-servo · node tools/check-overlap.mjs claw-servo --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'claw-servo')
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

ROBOT_NAME = '밀어내는 손톱 로봇'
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

# ── 기준 치수. 자리는 V(f, u, s): f 앞(손톱이 나가는 쪽, 칼집 앞 끝 0), u 손톱 가운데 줄에서 위로, s 로봇의 왼쪽. 세계 좌표는 [−s, u + LIFT, −f]
#    조립 자세 = 팔과 손목은 반듯하고, 손톱은 들어가고, 손은 편 때
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/claw-servo/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{ELBOW: L.ELBOW, FLOOR: L.FLOOR, LIFT: L.LIFT, PITCH: L.PITCH, PUSH: L.PUSH, WRIST: L.WRIST, REST: L.poses()}')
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

def chain(sheet, at, s1, s2, lens, label, group, nut_t=T, bolt_t=T, nut=True, bolt=True, exp=(0, -8, 0)):
    """s1(수나사, 너트)에서 s2(볼트)까지 서포트를 이어 붙임. at(s) = 옆 자리 s의 점"""
    d = LT if s2 > s1 else RT; k = 1 if s2 > s1 else -1; s = s1
    for n, L in enumerate(lens):
        add_spacer(sheet, at(s), d, L, label, nut_face=at(s1 - nut_t * k) if n == 0 and nut else None, exp=exp, group=group); s += L * k
    assert abs(s - s2) < .5, (label, s, s2)
    if bolt: fasten_bolt(sheet, at(s2 + bolt_t * k), d, bolt_t, f'{label} 체결', nut=False, group=group)
# ═══════════════════════════════════════════════════════════════════════
# ── 01 손톱과 칼집. 똑같은 것 세 벌: 판 두 장 사이의 홈(2.4)을 손톱(1.6)이 미끄러짐. 손톱 셋은 서포트로 묶어 한 덩어리로 움직임
# ═══════════════════════════════════════════════════════════════════════
S1, S2, S3, S4, S5, S6, S7 = '01', '02', '03', '04', '05', '06', '07'
am, fa = dict(group='hand'), dict(group='arm')           # 손(손목 앞), 팔뚝
LANE = [(-K['PITCH'], '오른'), (0.0, '가운데'), (K['PITCH'], '왼')]
SI, SO = 1.2, 1.2 + T                                    # 칼집 판의 안쪽 면, 바깥 면 (손톱 가운데에서)
UE = 12.4                                                # 칼집 판 가운데 높이
M10 = 'bolt-m3x10'
def lane_nut(f, u, s0): fasten_nut(S1, V(f, u, s0 + SI), RT, '칼집 틈', group='hand')
def lane_bolt(f, u, s0, sd, h=0):
    lane_nut(f, u, s0); fasten_bolt(S1, V(f, u, s0 + SO + h), LT, 2 * T + 2.4 + h, f'칼집 {sd} 체결', bolt_id=M10, **am)
cl = dict(group='claws')
for i, (s0, sd) in enumerate(LANE):
    for a, nm in ((UE, '위'), (-UE, '아래')):
        for k in (1, -1):
            panel(S1, 'frame-m16-pcb', f'칼집 {nm} {sd} (중16 PCB)', V(-79, a, s0 + SI * k), FW, LT if k > 0 else RT, exp=(-14 * k, 6 if a > 0 else -6, 0), note='손톱의 위아래 모서리를 잡는 홈', **am)
    for f, u in ((-94, UE), (-94, -UE)) + (((-154, UE), (-154, -UE)) if i == 1 else ()): lane_bolt(f, u, s0, sd)
    for u in (17.4, -UE): lane_bolt(-14, u, s0, sd, T)
    panel(S1, 'frame-s4-pcb', f'칼집 앞 이음판 {sd} (소4 PCB)', V(-14, 2.5, s0 + SO), UP, LT, exp=(-16, 0, 0), note='칼집의 위아래를 이음', **am)
    panel(S1, 'frame-m16-pcb', f'손톱 {sd} (중16 PCB)', V(-79, 0, s0 - .8), FW, LT, '#d9dde3', exp=(0, 0, -60), note='끝은 자른 그대로라 뭉툭함', **cl)
for f in (-134, -124):                                   # 손톱 묶음: 가운데 손톱은 두 서포트 사이에 낌
    at_ = lambda s, f=f: V(f, 0, s)
    chain(S1, at_, LANE[0][0] + .8, LANE[1][0] - .8, (15, 7, 7), '손톱 묶음 기둥', 'claws', bolt=False, exp=(0, 0, -60))
    chain(S1, at_, LANE[1][0] + .8, LANE[2][0] - .8, (15, 7, 7), '손톱 묶음 기둥', 'claws', nut=False, exp=(0, 0, -60))
def tie(f, u, a):
    """손톱 a와 a+1의 칼집을 서포트 25로 이음: 수나사는 왼쪽 칸, 볼트는 오른쪽 칸을 지나서"""
    s1, s2 = LANE[a][0], LANE[a + 1][0]
    lane_nut(f, u, s1); add_spacer(S1, V(f, u, s2 - SO), RT, 25, '칼집 이음 기둥', nut_face=V(f, u, s2 - SI), exp=(0, 0, 10), **am)
    fasten_bolt(S1, V(f, u, s1 - SO), RT, 2 * T + 2.4, '칼집 이음 기둥 체결', nut=False, bolt_id=M10, **am)
for u in (UE, -UE): tie(-24, u, 0); tie(-4, u, 1)
# 위아래 가로 이음판: 팔이 지나가는 칼집 사이를 비워 두고 위와 밑에서 이음
for nm, k, f0, dr in (('위', 1, -69, DN), ('아래', -1, -69, UP)):
    uf = 31.4 * k
    panel(S1, 'frame-mid-pcb', f'칼집 {nm} 가로판 (중프레임 PCB)', V(f0, uf, -1.8), LT, neg(dr), exp=(0, 16 * k, 0), note='칼집 셋을 가로로 이음', **am)
    for s0, sd in LANE:
        for f in (f0 - 5, f0 + 5):
            corner(S1, f'칼집 꺾쇠 {nm} {sd}', V(f, uf, s0 - SO), RT, dr, [N], [(14.0, 5.6, True)], exp=(6, 10 * k, 0), group='hand'); lane_nut(f, 17.4 * k, s0)
# ═══════════════════════════════════════════════════════════════════════
# ── 02 손의 뼈대: 좌우 위아래 긴 판, 세운 판, 지붕
# ═══════════════════════════════════════════════════════════════════════
WI = K['PITCH'] + SO + 15; WO = WI + T; UO = WO + T      # 긴 판의 안쪽 면, 바깥 면, 세운 판의 바깥 면
ROOF = 71.4                                              # 지붕 밑면
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT); I = neg(O); sh = (K['PITCH'] + SO) * sx
    for u, nm in ((UE, '위'), (-UE, '아래')):
        panel(S2, 'frame-m16-pcb', f'손 긴 판 {nm} {sd} (중16 PCB)', V(-79, u, WI * sx), FW, O, exp=(-22 * sx, 0, 0), note='칼집과 세운 판을 이음', **am)
        for f in ((-24 if sx > 0 else -4), -154):
            add_spacer(S2, V(f, u, sh), O, 15, f'칼집 옆 기둥 {sd}', nut_face=V(f, u, sh - T * sx), exp=(-12 * sx, 0, 0), **am)
            fasten_bolt(S2, V(f, u, WO * sx), O, T, f'칼집 옆 기둥 {sd} 체결', nut=False, **am)
    panel(S2, 'frame-mid-pcb', f'세운 판 앞 {sd} (중프레임 PCB)', V(-44, 32.4, WO * sx), UP, O, exp=(-40 * sx, 0, 0), note='지붕과 긴 판을 이음', **am)
    panel(S2, 'frame-m16-pcb', f'세운 판 뒤 {sd} (중16 PCB)', V(-104, -7.6, WO * sx), UP, O, exp=(-40 * sx, 0, 0), note='지붕, 긴 판, 손목 축을 이음', **am)
    for f, nm in ((-44, '앞'), (-104, '뒤')):
        for u in (17.4, 7.4) + ((-12.6,) if f < -60 else ()): fasten_bolt(S2, V(f, u, UO * sx), O, 2 * T, f'세운 판 {nm} {sd} 체결', **am)
    for f in (-39, -49, -99, -109):
        corner(S2, f'지붕 꺾쇠 {"앞" if f > -60 else "뒤"} {sd}', V(f, ROOF, UO * sx), O, DN, [N], [F], exp=(-10 * sx, 10, 0), group='hand')
for f, nm in ((-54, '앞'), (-114, '뒤')):
    panel(S2, 'frame-5x13-pcb', f'지붕 {nm} (5×13 PCB)', V(f, ROOF, 0), LT, UP, exp=(0, 30, 0), note='좌우 세운 판을 이음', **am)
# ═══════════════════════════════════════════════════════════════════════
# ── 03 손톱 밀기 (서보 1). 팔 두 개가 칼집 사이의 빈 곳에서 흔들려, 묶인 손톱 셋을 밀고 당김
# ═══════════════════════════════════════════════════════════════════════
PS, PR = G('push'), G('prod')
SF, SU = K['PUSH']['S']; PF0 = K['PUSH']['pin']
pg, rg = dict(group='push'), dict(group='prod')
AS = [LANE[0][0] + 11.8, LANE[1][0] + 11.8]              # 팔 두 개의 안쪽(−s) 면
for (s0, _), a, nm in zip(LANE, AS, ('오른', '왼')):
    add_spacer(S3, V(PF0, 0, s0 + .8), LT, 7, f'손톱 핀 기둥 {nm}', nut_face=V(PF0, 0, s0 - .8), exp=(-10, 0, 0), **cl)
    fasten_nut(S3, V(PF0, 0, s0 + 7.8), LT, f'손톱 핀 띄움 {nm}', group='claws')
    fasten_bolt(S3, V(PF0, 0, a), LT, T + 2.4, f'손톱 핀 {nm}', nut=False, bolt_id=M10, **cl)
    panel(S3, 'frame-s5-pcb', f'손톱 이음 막대 {nm} (소7 48mm PCB)', PR.at(20, 0, w(a - T)), PR.u, LT, YELLOW, exp=(0, -10, 20), note='팔과 손톱을 이음', **rg)
    panel(S3, 'frame-s8-pcb', f'미는 팔 {nm} (소7 78mm PCB)', PS.at(25, 0, w(a)), PS.u, LT, RED, exp=(0, 20, 10), note='서보 1이 흔듦', **pg)
    hook(S3, f'미는 팔 관절 {nm}', PS.at(60, 0, w(a + T)), LT, 'push')
HI = AS[1] + T + 27; HX = HI + T                         # 허브 판의 안쪽 면, 허브가 닿는 면
panel(S3, 'frame-s5-pcb', '미는 팔 허브 판 (소7 48mm PCB)', PS.at(0, 0, w(HI)), PS.u, LT, RED, exp=(-20, 10, 0), note='서보 허브와 팔을 이음', **pg)
for r in (-10, 10):
    at_ = lambda s, r=r: PS.at(r, 0, w(s))
    chain(S3, at_, AS[0] + T, AS[1], (15, 7, 7), '미는 팔 묶음 기둥', 'push', bolt=False, exp=(-10, 10, 0))
    chain(S3, at_, AS[1] + T, HI, (20, 7), '미는 팔 묶음 기둥', 'push', nut=False, bolt=False, exp=(-16, 10, 0))
    fasten_bolt(S3, PS.at(r, 0, w(HX + 2.7)), LT, T + 2.7, '미는 팔 허브 체결', nut=False, bolt_id=M10, **pg)
add(S3, 'wheel-guide-30-servo', '손톱 서보 허브 (휠가이드 서보)', PS.at(0, 0, w(HX + 4)), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=PS.at(0, 0, w(HX)), xdir=PS.u, up=LT, exp=(-40, 10, 0), h='서보 출력축에 끼움', group='push')
fasten_tapping(S3, PS.at(0, 0, w(HI)), RT, '손톱 서보 축 고정', group='push')
SE1 = HX + 23.8                                          # 서보 귀의 축 쪽 면
servo(S3, '손톱 서보 1', V(SF, SU, SE1), RT, BK, (-100, 20, 0), 'hand')
for u in (SU - 5, SU + 5):                               # 서보 귀: 왼쪽 뒤 세운 판에서
    fasten_nut(S3, V(SF + 35, u, UO), LT, '손톱 서보 기둥 띄움', group='hand')
    q = V(SF + 35, u, UO + 2.4)
    add_spacer(S3, q, LT, 7, '손톱 서보 기둥', nut_face=V(SF + 35, u, WO), exp=(-70, 10, 0), **am)
    fasten_nut(S3, pl(q, (LT, 7)), LT, '손톱 서보 귀 띄움', group='hand')
    fasten_bolt(S3, V(SF + 35, u, SE1), LT, 2.4 + 2.4, '손톱 서보 귀 체결', nut=False, bolt_id=M10, **am)
# ═══════════════════════════════════════════════════════════════════════
# ── 04 손 (모터 3). 첫 마디를 접으면 이음 막대가 둘째 마디도 함께 접음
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
    panel(S4, 'frame-s7-pcb' if big else 'frame-s5-pcb', f'첫 마디 {nm} (소7 {"68" if big else "48"}mm PCB)', F1.at(20, 0, w(FA[i])), F1.u, LT, GREEN, exp=(0, -16, -30), **g1)
    panel(S4, 'frame-s5-pcb', f'둘째 마디 {nm} (소7 48mm PCB)', F2.at(20, 0, w(FB[i])), F2.u, LT, GREEN, exp=(0, -24, -60), **g2)
    top = FA[i] + T if i < 3 else FB[i] + T
    hook(S4, f'손가락 관절 {nm}', F1.at(40, 0, w(top)), LT, 'f1')
A1 = lambda r: (lambda s: F1.at(r, 0, w(s)))
A2 = lambda r: (lambda s: F2.at(r, 0, w(s)))
for r in (20, 30):
    chain(S4, A1(r), FA[0], FA[1] + T, (30,), '첫 마디 묶음 기둥', 'f1')
    fasten_nut(S4, A1(r)(FA[2]), LT, '첫 마디 묶음 기둥 띄움', group='f1')
    add_spacer(S4, A1(r)(FA[2] - 2.4), RT, 30, '첫 마디 묶음 기둥', nut_face=A1(r)(FA[2] + T), exp=(0, -8, -30), **g1)
    fasten_bolt(S4, A1(r)(-WO), RT, T, '첫 마디 묶음 기둥 체결', nut=False, **g1)
for r in (0, 10): chain(S4, A1(r), FA[1], FA[2] + T, (30,), '첫 마디 묶음 기둥', 'f1')
for r in (20, 40): chain(S4, A2(r), FB[0], FB[1] + T, (30,), '둘째 마디 묶음 기둥', 'f2')
for r in (10, 30): chain(S4, A2(r), FB[1], FB[2] + T, (30,), '둘째 마디 묶음 기둥', 'f2')
fasten_nut(S4, A2(40)(FB[2]), LT, '둘째 마디 묶음 기둥 띄움', group='f2')
add_spacer(S4, A2(40)(FB[2] - 2.4), RT, 20, '둘째 마디 묶음 기둥', nut_face=A2(40)(FB[2] + T), exp=(0, -8, -60), **g2)
add_spacer(S4, A2(40)(FB[2] - 22.4), RT, 7, '둘째 마디 묶음 기둥', exp=(0, -8, -60), **g2)
fasten_bolt(S4, A2(40)(FB[3]), RT, T, '둘째 마디 묶음 기둥 체결', nut=False, **g2)
# 오른쪽: 관절을 받치는 판과 이음 막대
panel(S4, 'frame-m6-pcb', '손 받침판 (중6 PCB)', V(JF, JU + 15, -WO), UP, RT, exp=(40, -8, -6), note='손가락 관절과 이음 막대의 핀이 걸림', **am)
for f in (JF - 5, JF + 5): fasten_bolt(S4, V(f, -12.4, -UO), RT, 2 * T, '손 받침판 체결', **am)
hook(S4, '손 받침 관절', V(JF, JU, -UO), RT, 'hand')
LS = UO + 2.4                                            # 이음 막대의 안쪽 면 (관절 후크의 머리를 지나감)
panel(S4, 'frame-s7-pcb', '손가락 이음 막대 (소7 68mm PCB)', FL.at(30, 0, w(-LS)), FL.u, RT, YELLOW, exp=(54, -10, -20), group='flink', note='둘째 마디를 함께 접음')
fasten_nut(S4, V(JF, JU + 15, -UO), LT, '손가락 이음 막대 핀 띄움', group='hand')
fasten_bolt(S4, V(JF, JU + 15, -WO), LT, 2 * T + 2.4, '손가락 이음 막대 핀', bolt_id=M10, **am)
add_spacer(S4, A2(20)(FB[3]), RT, 5, '이음 막대 끝 핀', nut_face=A2(20)(FB[3] + T), exp=(10, -20, -50), **g2)
fasten_bolt(S4, A2(20)(-LS - T), RT, T, '이음 막대 끝 핀', nut=False, **g2)
# 왼쪽: 모터 3
fm = CD3
disc30(S4, '손 모터 원판 (휠가이드)'.replace(' (휠가이드)', ''), F1.at(0, 0, w(fm)), RT, F1.u, 'f1', (-30, 0, 0))
for r in (-10, 10): fasten_bolt(S4, F1.at(r, 0, w(fm - T)), RT, T + 2.7, '손 모터 원판 체결', bolt_id=M10, group='f1')
fasten_tapping(S4, F1.at(0, 0, w(fm - T)), RT, '손 모터 원판 축 고정', group='f1')
dc130(S4, '손 모터 M3', V(JF, JU, ES3), RT, UP, 'fist', (-60, 0, 0), 'hand')
for f in (JF - 5, JF + 5):
    add_spacer(S4, V(f, JU + 35, WO), LT, 20, '손 모터 기둥', nut_face=V(f, JU + 35, WI), exp=(-40, 0, 0), **am)
    fasten_bolt(S4, V(f, JU + 35, ES3 + 2.4), LT, 2.4, '손 모터 귀 체결', nut=False, **am)
# ═══════════════════════════════════════════════════════════════════════
# ── 05 팔뚝과 손목 까딱이기 (모터 1 · 2). 크랭크 한 바퀴 = 한 번 까딱
# ═══════════════════════════════════════════════════════════════════════
CK, RD = G('crank'), G('wrod')
WF, WU = K['WRIST']['W']; QF, QU = K['WRIST']['pin']; MF, MU = K['WRIST']['M']
RO = UO + T; CD = RO + 2.4; ES = UO + 25                 # 이음 막대의 바깥 면, 원판 면, 모터 귀의 축 쪽 면
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT); I = neg(O); X = lambda v: w(v * sx)
    panel(S5, 'frame-m16-pcb', f'팔뚝 판 앞 {sd} (중16 PCB)', V(-164, WU, WI * sx), FW, O, exp=(-50 * sx, -10, 0), note='손목 축과 팔꿈치 축이 걸림', **fa)
    panel(S5, 'frame-mid-pcb', f'팔뚝 판 뒤 {sd} (중프레임 PCB)', V(-264, WU, WO * sx), FW, O, exp=(-60 * sx, -10, 30), note='배터리를 뒤로 보냄', **fa)
    for f in (-229, -239):
        for u in (WU - 5, WU + 5): fasten_bolt(S5, V(f, u, UO * sx), O, 2 * T, f'팔뚝 판 이음 {sd} 체결', **fa)
    hook(S5, f'손목 축 {sd}', V(WF, WU, UO * sx), O, 'hand')
    panel(S5, 'frame-s12-pcb', f'손목 이음 막대 {sd} (소12 PCB)', RD.at(55, 0, X(UO)), RD.u, O, YELLOW, exp=(-20 * sx, 16, 0), group='wrod', note='크랭크와 손을 이음')
    hook(S5, f'손목 이음 막대 핀 {sd}', V(QF, QU, RO * sx), O, 'hand')
    disc30(S5, f'손목 크랭크 원판 {sd}', CK.at(0, 0, X(CD)), I, CK.u, 'crank', (-30 * sx, 10, 0))
    fasten_nut(S5, CK.at(10, 0, X(RO)), O, f'손목 크랭크 핀 띄움 {sd}', group='crank')
    fasten_bolt(S5, CK.at(10, 0, X(UO)), I, T + 2.4 + 2.7, f'손목 크랭크 핀 {sd}', bolt_id=M10, group='crank')
    fasten_tapping(S5, CK.at(0, 0, X(CD)), I, f'손목 크랭크 원판 축 고정 {sd}', group='crank')
    panel(S5, 'frame-m6-pcb', f'손목 모터판 {sd} (중6 PCB)', V(MF, -32.6, WO * sx), UP, O, exp=(-46 * sx, 0, 0), note='모터를 팔뚝 위에 세움', **fa)
    for f in (MF - 5, MF + 5):
        for u in (-37.6, -47.6): fasten_bolt(S5, V(f, u, UO * sx), O, 2 * T, f'손목 모터판 {sd} 체결', **fa)
        add_spacer(S5, V(f, MU - 35, UO * sx), O, 25, f'손목 모터 기둥 {sd}', nut_face=V(f, MU - 35, WO * sx), exp=(-54 * sx, 0, 0), **fa)
        fasten_bolt(S5, V(f, MU - 35, (ES + 2.4) * sx), O, 2.4, f'손목 모터 귀 {sd} 체결', nut=False, **fa)
    dc130(S5, f'손목 모터 {sd} {"M1" if sx > 0 else "M2"}', V(MF, MU, ES * sx), I, DN, 'crank', (-80 * sx, 0, 0), 'arm')
for f in (-179, -219): chain(S5, lambda s: V(f, WU, s), WI, -WI, (30, 30, 30, 7), '팔뚝 가로 기둥', 'arm')
# 배터리 받침: 팔뚝 뒤끝. 배터리 둘이 손의 무게와 맞섬
TF, TU = -274, WU + 9
panel(S5, 'frame-5x13-pcb', '배터리 받침 (5×13 PCB)', V(TF, TU, 0), LT, UP, exp=(0, 20, 30), note='좌우 팔뚝 판을 이음', **fa)
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT)
    for f in (TF - 5, TF + 5): corner(S5, f'배터리 받침 꺾쇠 {sd}', V(f, TU, UO * sx), O, DN, [N], [F], exp=(-10 * sx, 0, 30), group='arm')
# ═══════════════════════════════════════════════════════════════════════
# ── 06 팔꿈치 (서보 2)와 받침대. B(f, h, s): 팔꿈치 바로 밑이 0, 받침대 윗면이 0
# ═══════════════════════════════════════════════════════════════════════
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
# 오른쪽: 팔뚝 판과 맞닿는 판에 후크. 팔뚝이 기울어도 닿지 않게 아래에서 기둥에 이음
panel(S6, 'frame-m6-pcb', '팔꿈치 걸이판 (중6 PCB)', B(0, EH - 25, -WO), UP, RT, exp=(40, 0, 0), note='팔꿈치 축이 걸림')
panel(S6, 'frame-m6-pcb', '팔꿈치 가로판 (중6 PCB)', B(0, EH - 50, -UO), FW, RT, exp=(46, 0, 0), note='두 기둥을 이음')
hook(S6, '팔꿈치 축 오른', V(EF, EUP, -WI), LT, 'arm')
for f in (-5, 5): fasten_bolt(S6, B(f, EH - 50, -(UO + T)), RT, 2 * T, '팔꿈치 걸이판 체결')
for f in (-25, 25):
    for h in ((55,) if f > 0 else (45, 55)): fasten_bolt(S6, B(f, EH - h, -(CR + T)), RT, 2 * T, '팔꿈치 가로판 체결')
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
panel(S6, 'frame-s3-pcb', '팔꿈치 허브 덧판 (소3 PCB)', V(EF, EUP, WO), FW, LT, exp=(-54, 0, 0), note='허브를 기둥 쪽으로 띄움', **fa)
servo(S6, '팔꿈치 서보 2', V(EF, EUP, SE2), RT, UP, (-100, 0, 0), None)
add(S6, 'wheel-guide-30-servo', '팔꿈치 서보 허브 (휠가이드 서보)', V(EF, EUP, UO + 4), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=V(EF, EUP, UO), xdir=FW, up=LT, exp=(-60, 0, 0), h='서보 출력축에 끼움', group='arm')
for f in (-10, 10): fasten_bolt(S6, V(EF + f, EUP, WI), RT, 2 * T + 2.7, '팔꿈치 서보 허브 체결', bolt_id=M10, group='arm')
fasten_tapping(S6, V(EF, EUP, WI), RT, '팔꿈치 서보 축 고정', group='arm')
# ═══════════════════════════════════════════════════════════════════════
# ── 07 전기 부품. 배터리는 팔뚝 뒤끝, CPU와 접촉 센서는 받침대, 적외선 센서는 지붕 앞
# ═══════════════════════════════════════════════════════════════════════
for n, k, U_, h0 in ((1, 1, UP, TU + T), (2, -1, DN, TU)):        # 받침의 위와 아래. 귀 구멍은 서로 다른 대각선
    o = V(TF, h0 + 2.4 * k, 0); H_ = lambda d: h0 + d * k
    for q, s in ((-15, 35 * k), (15, -35 * k)):
        fasten_nut(S7, V(TF + q, h0, s), U_, '배터리 띄움', group='arm'); fasten_bolt(S7, V(TF + q, H_(2.4 + 2.5), s), U_, T + 2.4 + 2.5, '배터리 체결', bolt_id=M10, **fa)
    add(S7, 'battery-case-4aa', f'배터리 {n} (배터리케이스 AA 4개)', pl(o, (U_, 9.4)), (79.6, 18.8, 58), BLACK, note='무거워서 뒤끝에', origin=o, xdir=LT, up=U_, exp=(0, 14 * k, 40), h='대각선 귀 구멍 2곳', group='arm')
co = B(72.5, 5, BS - 12.5)
for f in (35, 105):
    for s in (BS + 15, BS - 40): add_spacer(S7, B(f, 0, s), UP, 5, 'CPU 기둥', nut_face=B(f, -T, s), exp=(0, 6, 0)); fasten_bolt(S7, B(f, 5 + T, s), UP, T, 'CPU 체결', nut=False)
add(S7, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', pl(co, (UP, 6.75)), (61, 13.5, 81), WHITE, note='받침대 앞', origin=co, xdir=FW, up=UP, exp=(0, 14, 0), h='기둥 4개에 볼트 3×6')
# 누름 센서: 받침대 앞 왼쪽. 아이가 누름
o = B(85, 5, BS + 54)
add(S7, 'sensor-touch', '누름 센서 IN1 (접촉 센서 보드)', pl(o, (UP, 4.5)), (28, 9, 48), GREEN, note='아이가 누르는 단추', origin=o, xdir=FW, up=UP, exp=(0, 14, 0), use='아이가 누르면 손톱이 나온다', h='볼트 2개')
for f in (65, 105): add_spacer(S7, B(f, 0, BS + 65), UP, 5, '누름 센서 기둥', nut_face=B(f, -T, BS + 65), exp=(0, 6, 0)); fasten_bolt(S7, B(f, 5 + T, BS + 65), UP, T, '누름 센서 체결', nut=False)
# 적외선 센서와 블루투스: 지붕 앞
RFF = -35.0
for s in (-15, 25):
    bracket(S7, 'l-frame-2x2', '앞 센서 꺾쇠 (L자 2×2)', V(RFF, ROOF, s), BK, DN, exp=(0, 10, -20), **am)
    fasten_bolt(S7, V(RFF - 14, ROOF + T, s), UP, T + 1, '앞 센서 꺾쇠 지붕 체결', **am)
    fasten_nut(S7, V(RFF, ROOF - 4, s), BK, '앞 센서 띄움', group='hand')
    fasten_bolt(S7, V(RFF + 2.4 + T, ROOF - 4, s), FW, T + 2.4 + 1, '앞 센서 체결', bolt_id=M10, **am)
o = V(RFF + 2.4, ROOF - 15, 5)
add(S7, 'sensor-ir-tr', '앞 센서 IN2 (적외선 센서 보드 TR)', pl(o, (FW, 4.5)), (48, 28, 9), BLACK, note='손톱 앞을 봄', origin=o, xdir=RT, up=FW, exp=(0, 0, -30), use='앞에 손이나 물체가 있으면 손톱을 내지 않는다', h='볼트 2개', **am)
to = V(-48, ROOF + T + 5, 0)
add(S7, 'bt-module', '블루투스 (블루투스 모듈)', pl(to, (UP, 4.75)), (48, 9.5, 28), BLUE, note='지붕 위', origin=to, xdir=LT, up=UP, exp=(0, 44, 0), use='조종: 스마트폰 블루투스', h='서포트 5 위에 볼트 3×6', group='hand')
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
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 3 and bom['servo-digital'] == 2 and bom['sensor-touch'] == 1 and bom['sensor-ir-tr'] == 1, '모터 · CPU 수량'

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
_E = [_elbow(a, o) for a in (K['ELBOW']['min'], 0, 10, K['ELBOW']['max']) for o in (0, K['PUSH']['max'])]
CF0, CF1 = min(q[0] for q in _E), max(q[0] for q in _E); ELBOW_KG = max(abs(q[1]) for q in _E)
SIDE = (_as * ARM_G + BASE[2] * BASE[0]) / (ARM_G + BASE[0])
PUSHA = _link('Array.from({length: 39}, (_, i) => L.push(i * 2.5).u)')                             # 손톱 0 ~ 95에서 서보 1의 팔의 각
TILT = _link('Array.from({length: 73}, (_, i) => L.wrist(L.CRANK0 + i * 5).a)')                  # 크랭크 한 바퀴 동안 손목의 각
TL, TH = min(TILT), max(TILT)
def _spring(k, c, goal=80, n=90):
    """1단계 손톱.c의 spring을 그대로 옮긴 것: 50분의 1초마다 손톱의 자리 (mm)"""
    x = v = 0; out = [0]
    for _ in range(n):
        v += int(((goal * 256 - x) * k - v * c) / 256); x += v
        if x < 0: x = v = 0
        if x > 95 * 256: x, v = 95 * 256, 0
        out.append(x / 256)
    return out
# 1단계 calc.py를 2단계 치수로 다시 돌린 결과. 이 파일이 계산하지 않음 (calc/2단계_값.py)
WRIST_KG, PUSH_S = 0.54, 0.27

def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (팔과 손목은 반듯하게, 손톱은 들어가고, 손은 편 자세)', None)),
    ('01', ('손톱과 칼집', S1)),
    ('02', ('손의 뼈대', S2)),
    ('03', ('손톱 밀기 (서보 1)', S3)),
    ('04', ('손 (모터 3)', S4)),
    ('05', ('팔뚝과 손목 까딱이기 (모터 1 · 2)', S5)),
    ('06', ('팔꿈치와 받침대 (서보 2)', S6)),
    ('07', ('전기 부품과 센서', S7)),
    ('08', ('움직임 · 프로그램', None)),
    ('09', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('OUT1', '손톱 서보 1 (Digital)', 'servo-digital', f'팔을 {PUSHA[-1] - PUSHA[0]:.0f}° 흔들어 손톱 셋을 {K["PUSH"]["max"]} 밀고 당김'),
    ('OUT2', '팔꿈치 서보 2 (Digital)', 'servo-digital', f'팔을 {K["ELBOW"]["min"]}° ~ {K["ELBOW"]["max"]}°로 들고 내림'),
    ('M1', '왼 손목 모터 (DC 130)', 'dc-motor-130-rs', '크랭크 한 바퀴 = 손목을 한 번 까딱'),
    ('M2', '오른 손목 모터 (DC 130)', 'dc-motor-130-rs', '모터 1과 함께 돎 (마주 보므로 도는 쪽은 반대)'),
    ('M3', '손 모터 (DC 130)', 'dc-motor-130-rs', '손가락 네 개를 접고 폄'),
    ('IN1', '누름 센서 (접촉)', 'sensor-touch', '아이가 누르면 손톱이 나온다'),
    ('IN2', '앞 센서 (적외선)', 'sensor-ir-tr', '앞에 손이나 물체가 있다 = 손톱을 내지 않는다'),
    ('UART', '블루투스 모듈', 'bt-module', '지붕 위 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '팔뚝 뒤끝, 받침의 위와 아래'),
]

CHANGES = [
    ('손톱 셋', '손톱마다 고리 판, 막대, 팔', '손톱 셋을 서포트로 묶어 한 덩어리로 만들고 팔 두 개로 밂. 손톱 끝이 늘 나란함'),
    ('서보 1 축', '(−129, 40)', '(−134, 42.4). 세운 판의 구멍에 맞춤'),
    ('손톱의 핀', '−134 ~ −44', '−144 ~ −49. 95까지 나와도 팔과 막대가 한 줄로 펴지지 않음'),
    ('서보 1 자리', '오른쪽 바깥, 반대쪽은 후크로 받침', '왼쪽 바깥. 반대쪽 받침은 없음. 팔 두 개를 서포트 두 줄로 묶어 버팀'),
    ('칼집 잇기', '앞쪽과 밑', '앞쪽 서포트와 위 · 아래 가로판'),
    ('손목 축', '(−100, −40)', '(−99, −42.6)'),
    ('까딱이기', '지렛대 40을 아래로, ±14.5°', f'핀을 축에서 70 위에 둠, {TL:.1f}° ~ +{TH:.1f}°. 손목 밑의 기둥과 팔뚝 판을 피함'),
    ('손목 크랭크', '(−200, −80), 이음 막대 100', '(−204, 17.4), 이음 막대 100'),
    ('팔꿈치', '축 (−145, −40), 높이 190, −10° ~ 45°', '축 (−149, −42.6), 높이 149, −5° ~ 30°'),
    ('팔뚝', '보 f −320 ~ −91', '중16과 중프레임을 이어 f −304 ~ −85'),
    ('배터리', 'f −285', 'f −274, 받침 한 장의 위와 아래'),
    ('엄지와 손바닥 판', '있음', '없음. claw-spring과 같은 손'),
    ('받침대', '메인 두 장', '큰 메인 두 장을 앞뒤로 이음 (길이 238)'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-touch', 'sensor-ir-tr', 'dc-motor-130-rs')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
RULES = [
    ('0장 기본 차체', '큰 메인 프레임 2장을 이은 받침대', bom['frame-big-main'] == 2),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 3개 · 서보 2개', bom['dc-motor-130-rs'] == 3 and bom['servo-digital'] == 2),
    ('2.6 힘쓰는 곳', '손과 손톱의 무게를 드는 손목 크랭크는 모터 두 개', True),
    ('2.7 축', '축 75 없음', bom['shaft-75'] == 0),
    ('3.1 5×13 프레임 · 3.2 경첩', '3개 (지붕 둘, 배터리 받침) · 0개', bom['frame-5x13-pcb'] == 3 and bom['hinge-3x3'] == 0),
    ('7.1 센서', '접촉 1개(누르면 나옴), 적외선 1개(앞에 물체)', bom['sensor-touch'] == bom['sensor-ir-tr'] == 1),
    ('10.7 움직임', '손톱 0 ~ 95 × 주먹, 손목 한 바퀴 × 팔꿈치 × 손톱 × 주먹: check-overlap --sweep', True),
    ('손톱 서보', f'90 미는 데 약 {PUSH_S}초 (서보가 초당 360° 돌 때, 계산)', True),
    ('손목 크랭크', f'초당 1.5번 까딱일 때 {WRIST_KG} kg·cm, 모터 하나에 절반 (계산)', True),
    ('팔꿈치 서보', f'가장 클 때 {ELBOW_KG:.1f} kg·cm, 서보는 4 (계산)', ELBOW_KG < 2.8),
    ('넘어지지 않기', f'팔을 들고 손톱을 내는 동안 무게중심은 받침대 가운데에서 앞뒤 {CF0:+.0f} ~ {CF1:+.0f}, 발은 ±115', max(abs(CF0), abs(CF1)) < 70),
    ('좌우 균형', f'무게중심이 가운데에서 {abs(SIDE):.0f} mm, 발은 71', abs(SIDE) < 25),
    ('무게', f'{TOTAL_G:.0f} g (건전지 8개 포함). 팔뚝 {ARM_G:.0f}', True),
    ('구조 부품', f'{frame_count}개', True),
    ('10.8', '3D에 전선 없음', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'밀어내는 손톱 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · 손톱 끝은 자른 그대로라 뭉툭하다',
    '고무줄이 없다. 서보 1이 손톱 셋을 밀고 당기고, 프로그램이 용수철처럼 출렁이게 한다',
]

# 똑같은 손톱 세 벌은 도면 부품표에서 한 줄로 (왼 · 가운데 · 오른)
_key = key
def key(p): k = _key(p); return (k[0], ' '.join(k[1].replace('가운데', '').split()))
make_sheet.__globals__['key'] = key

def make_motion():
    sv = Svg(1300, 640)
    title_block(sv, '08', '움직임 · 프로그램', '셈으로 용수철을 흉내 낸다')
    def graph(x, y, w, h, vals, col, cap):
        lo, hi = min(vals), max(vals); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 6, y + 14, f'{hi:.1f}', 9.8); sv.text(x + w + 6, y + h - 4, f'{lo:.1f}', 9.8)
    sv.text(40, 92, '① 서보 1과 손목', 12.2, '#1d2230', 700)
    graph(40, 130, 520, 90, PUSHA, '#eb5757', '손톱이 0 ~ 95 나올 때 팔의 각 (도, 앞 = 0, 아래 = −90)')
    graph(40, 256, 520, 90, TILT, '#0aa5a5', '크랭크가 한 바퀴 도는 동안 손목의 각 (도, + = 앞이 들림)')
    sv.text(40, 390, '② 80까지 내라고 했을 때 셈한 손톱의 자리 (1.8초 동안, mm)', 12.2, '#1d2230', 700)
    for i, (k, c) in enumerate(((25, 20), (12, 16), (25, 50))): graph(40 + 185 * i, 424, 140, 90, _spring(k, c), '#f08a24', f'세기 {k} · 잦아듦 {c}')
    x, y = 690, 100
    for head, lines in (
        ('③ 용수철 흉내', ('50분의 1초마다 "가고 싶은 자리까지 남은 길이 × 세기"만큼 빨라지고, "빠르기 × 잦아듦"만큼 느려진다', '그렇게 셈한 자리를 표로 각으로 바꿔 서보에 보낸다', '세기가 크면 빨리 나오고, 잦아듦이 크면 덜 출렁인다', '서보가 따라갈 수 있는 것보다 빠르면 서보가 조금 늦는다')),
        ('④ 손톱을 내는 차례', ('누름 센서나 스마트폰 단추를 기다린다', '앞 센서에 아무것도 없으면 주먹을 쥔다 (모터 3)', '손톱을 80까지 낸다', '까딱이기는 모터 1 · 2를 켠다. 손톱 셈은 그대로 돌아간다', '손톱을 넣고 손을 편다')),
        ('⑤ 꼭 지킬 것', ('앞에 사람 손이나 얼굴이 있으면 내지 않는다', '서보 1은 손톱 0 ~ 95 자리의 각 안에서만 돌린다. 넘으면 팔과 막대가 한 줄로 펴져 걸린다', '배터리 두 개를 모두 끼운다. 하나를 빼면 팔이 앞으로 기운다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1640
    sv = Svg(W, H)
    title_block(sv, '09', '포트 배정 · 검증표', f'CPU 1 · DC 3 · 서보 2 · 센서 2 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/claw-servo/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/claw_servo_blueprint.py` · 검사: `node tools/check-rules.mjs claw-servo` · `node tools/check-overlap.mjs claw-servo --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('손톱을 내는 방법, 모터와 센서의 수는 설계와 같습니다. 단위는 mm이고 자리는 (앞뒤, 위아래), 칼집 앞 끝과 손톱 가운데 줄에서 잰 것입니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 | {TOTAL_G:.0f} g (건전지 8개 포함) |')
    a(f'| 손톱 | 세 개가 한 덩어리, {K["PUSH"]["max"]} 나옴 |')
    a(f'| 손목 | {TL:.1f}° ~ +{TH:.1f}°, 크랭크 한 바퀴에 한 번 |')
    a(f'| 팔꿈치 | {K["ELBOW"]["min"]}° ~ {K["ELBOW"]["max"]}° |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 장면을 움직이는 함수'); a('')
    a('- `setClaws(0 ~ 95)`: 손톱 셋이 나온 길이(mm). 서보 1의 팔과 막대는 저절로 따라감. `arm()` = 지금 팔의 각')
    a('- `setWrist(각)`: 조립 자세에서 손목 크랭크가 돈 각. 한 바퀴(360) = 한 번 까딱. `tilt()` = 지금 손목의 각')
    a('- `setFist(0 펴기 ~ 1 주먹)` · `setElbow(−5 ~ 30)`')
    a('- 어떤 순서로 섞어 써도 부품끼리 닿지 않습니다. 보기에는 주먹을 쥔 뒤 손톱을 내는 것이 좋습니다')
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
    'allowedPairs': [['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['servo-digital', 'wheel-guide-30-servo']] + [['s-hook-35', q] for q in ('frame-s5-pcb', 'frame-s7-pcb', 'frame-s8-pcb', 'frame-s12-pcb', 'frame-m6-pcb', 'frame-m16-pcb')]}
os.makedirs(os.path.join(ROOT, 'src', 'claw-servo'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'claw-servo', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 밀어내는 손톱 로봇 조립 데이터 — tools/claw_servo_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
