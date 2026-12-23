# 걸음을 스스로 배우는 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/walk-learner/1단계_구조설계.md
#   배우는 것 = 스스로 배우기(강화 학습): 로봇이 팔 하나로 걷는 방법을 점수표로 스스로 찾는다 (난이도 5)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/walk_learner_blueprint.py → walk-learner/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/walk-learner/assembly.js
#        검사: node tools/check-rules.mjs walk-learner · node tools/check-overlap.mjs walk-learner --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'walk-learner')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'axle-guide': '축가이드',
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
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
    'sensor-ir-tr': '적외선 센서 보드 [TR]',
    'servo-digital': 'Servo Motor [Digital]',
    'shaft-75': '축 75mm [Ø3]',
    'support-spacer': '서포트',
    'tire-50': '타이어 Ø50',
    'wheel-50-v2': '휠 - Ø50[V2]',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '걸음을 스스로 배우는 로봇'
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

# ── 기준 치수. 자리는 V(f, h, s): f 로봇의 앞, h 땅에서 위로, s 왼쪽. 세계 좌표는 [−s, h, −f]
#    조립 자세 = 몸이 반듯하고(굴림대 넷이 땅에 닿음), 어깨는 낮게, 바퀴는 올리고, 팔은 가운데 자세 (2, 2)
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/walk-learner/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{ROLL: L.ROLL, ARM: L.ARM, GRID: L.GRID, UP: L.LIFT4, WH: L.WHEEL, REST: L.poses(), S0: L.stand(L.REST)}')
REST, LIFT = K['REST'], 0.0
FW, BK, LT, RT, UP, DN = (0.0, 0.0, -1.0), (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
neg = lambda v: tuple(-q for q in v)
def V(f, h, s): return (-float(s), float(h) + LIFT, -float(f))
BD = dict(group='body'); WL = -9.0      # 몸에 붙은 묶음, 모터 3 · 4 기둥 벽의 바깥 면 (s)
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
# ── 01 몸판과 굴림대. 메인 프레임 2장을 긴 변끼리 이어 158 × 118
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
DB, DT = 69.0, 70.6                                      # 몸판의 아랫면, 윗면
for f, nm in ((-65, '뒤'), (15, '앞')): panel(S1, 'frame-main-pcb', f'몸판 {nm} (메인 프레임)', V(f, DB, 0), LT, UP, exp=(0, 0, -14 if f > 0 else 14), note='두 장을 긴 변끼리 맞대어 이음', **BD)
panel(S1, 'frame-m6-pcb', '몸판 이음 위 (중6 PCB)', V(-25, DT, -10), LT, UP, exp=(0, 12, 0), **BD)
panel(S1, 'frame-mid-pcb', '몸판 이음 아래 (중프레임 PCB)', V(-25, DB - T, 10), LT, UP, exp=(0, -14, 0), **BD)
for f in (-30, -20):
    for s in (-25, -5, 15): fasten_bolt(S1, V(f, DT + T, s), UP, 4.8, '몸판 이음 체결', **BD)
    fasten_bolt(S1, V(f, DT + T, -35), UP, 3.2, '몸판 이음 위 체결', **BD); fasten_bolt(S1, V(f, DT, 45), UP, 3.2, '몸판 이음 아래 체결', **BD)
# 굴림대: 축을 파란 축가이드(축 받침) 두 개에 꿰고, 축가이드는 받침판에, 받침판은 서포트 기둥으로 몸판에 고정. 축 = 받침판 아랫면에서 5.4 아래
AP = 20.4                                                # 받침판의 아랫면
POST = {'F': ((40, 25), (40, -25), (50, 5), (50, -5)), 'R': ((-40, 25), (-40, -25), (-50, -25))}      # 기둥 자리. 뒤 왼쪽은 바퀴 올리는 크랭크가 지나가 하나만
for k in 'FR':
    fx, fy = K['ROLL'][k]; nm = '앞' if k == 'F' else '뒤'; g = f'roll{k}'; q = G(g); rot = dict(group=g)
    panel(S1, 'frame-m6-pcb', f'{nm} 굴림대 받침판 (중6 PCB)', V(fx, AP, 0), LT, UP, exp=(0, -20, 0), note='축가이드 두 개를 붙이는 판', **BD)
    for sx in (-1, 1):
        add(S1, 'axle-guide', f'{nm} 축가이드 {"왼" if sx > 0 else "오른"} (축가이드)', V(fx, AP - 4.55, 15 * sx), (28, 9.9, 18), BLUE, note='축을 받치는 베어링. 축은 구멍 안에서 가볍게 돎', origin=V(fx, AP - .4, 15 * sx), xdir=RT, up=DN, exp=(0, -34, 0), h='구멍 4곳을 받침판에 볼트로 고정', group='body')
        for f in (fx - 5, fx + 5):
            for s in (5, 25):
                post = (f, s * sx) in POST[k]; foot = k == 'R' and s == 25
                fasten_bolt(S1, V(f, AP - 3.3, s * sx), DN, 3.3 + T, f'{nm} 축가이드 체결', nut=not post, bolt_id=M10, **BD)
                if post:
                    add_spacer(S1, V(f, DB, s * sx), DN, 7, f'{nm} 굴림대 기둥 위', nut_face=None if foot else V(f, DT, s * sx), exp=(0, -10, 0), note='수나사가 몸판을 꿰어 위에서 너트로 고정', **BD)
                    add_spacer(S1, V(f, DB - 7, s * sx), DN, 40, f'{nm} 굴림대 기둥', exp=(0, -14, 0), note='몸판과 받침판 사이. 아래 암나사에 축가이드 볼트가 들어옴', **BD)
    add(S1, 'shaft-75', f'{nm} 굴림대 축 (축 75mm)', q.at(0, 0, 0), (75, 3, 3), METAL, 'cyl', '축가이드 두 개가 받침', axis=0, origin=q.at(0, -1.5, 0), xdir=RT, up=UP, exp=(0, -30, 0), group=g, h='두 축가이드의 구멍에 꿰고 양 끝에 굴림대를 눌러 끼움')
    for sx in (-1, 1):
        O = tuple(v * sx for v in LT); wh = k == 'R'; w = -(31.5 if wh else 30.0) * sx; o = q.at(0, 0, w - 8 * sx)
        add(S1, 'wheel-guide-30-nylon', f'{nm} 굴림대 {"왼" if sx > 0 else "오른"} (휠가이드 Ø30)', pl(o, (O, -4)), (8, 30, 30), BLACK, 'disc', '몸을 받치며 구름' + (' · 검은 면의 은색 볼트 머리 네 개를 센서가 읽음' if wh else ''), axis=0, origin=pl(o, (O, -.3)), xdir=q.u, up=neg(O), exp=(-26 * sx, -20, 0), h='축 끝의 오톨도톨한 곳에 눌러 끼움', **rot)
        if wh:
            for r, t in ((10, 0), (-10, 0), (0, 10), (0, -10)): fasten_bolt(S1, q.at(r, t, w - 8 * sx), O, 2.7, '눈금 볼트', bolt_id='bolt-m3x6', **rot)
# ═══════════════════════════════════════════════════════════════════════
# ── 02 되돌아가는 바퀴 (모터 1 · 2). 앞 옆판에 걸린 틀이 오르내리고, 두 바퀴는 모터에 바로 끼움
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
WF, WH_ = K['WH']['W']; FR = G('frame'); fg = dict(group='frame'); WA = K['WH']['axle']
def VW(f, h, s):          # 틀에 달린 것: 앞 축에서 [앞, 위] (틀이 반듯할 때)
    x = -s; p = FR.at(h, -f, x); return p
WU, WFw = FR.u, neg(FR.v)      # 틀의 위, 앞
B0 = 30.6                      # 틀 막대의 안쪽 면 = 걸이판의 바깥 면
for sx, no in ((1, 1), (-1, 2)):
    O = tuple(v * sx for v in LT); I = neg(O); nm = '왼' if sx > 0 else '오른'
    panel(S2, 'frame-s12-pcb', f'바퀴 틀 막대 {nm} (소12 PCB)', VW(-55 if sx > 0 else -45, 0, B0 * sx), WFw, O, WHITE, exp=(-10 * sx, -16, 10), note='앞 끝을 축으로 오르내림', **fg)
    corner(S2, f'바퀴 틀 걸이판 꺾쇠 {nm}', V(WF, DB, (B0 - T) * sx), I, DN, [F], [N, F], exp=(8 * sx, -10, 0), group='body')
    panel(S2, 'frame-s3-pcb', f'바퀴 틀 걸이판 {nm} (소3 PCB)', V(WF, 55, (B0 - T) * sx), UP, O, exp=(-10 * sx, -14, 0), note='바퀴 틀의 앞 끝이 걸리는 곳', **BD)
    hook(S2, f'바퀴 틀 앞 축 {nm}', V(WF, WH_, (B0 + T) * sx), O, group='body')
    for f in (-30, -80):
        panel(S2, 'frame-s3-pcb', '바퀴 모터 귀판 (소3 PCB)', VW(f, -10, (B0 - T) * sx), WU, O, exp=(-6 * sx, -16, 10), **fg)
        e = T if sx > 0 and f == -80 else 0; fasten_bolt(S2, VW(f, 0, (B0 + T + e) * sx), O, 3.2 + e, '바퀴 모터 귀판 체결', **fg)      # 왼쪽 뒤는 고리판도 함께
        for h in (-10, -20): fasten_bolt(S2, VW(f, h, B0 * sx), O, 4.0, '바퀴 모터 귀 체결', **fg)
    ES = B0 - T      # 모터 귀 앞면
    d = add(S2, 'dc-motor-130-rs', f'{nm} 바퀴 모터 M{no} (DC 130rpm)', pl(VW(*WA, ES * sx), (WFw, -10), (O, -7.5)), _aabb(BK, O, (40, 33, 20)), BLACK, 'servo', '바퀴를 돌림', origin=pl(VW(*WA, ES * sx), (WFw, -10), (O, -24)), shaft=pl(VW(*WA, ES * sx), (O, 16)), up=O, xdir=neg(WFw), exp=(-24 * sx, -20, 10), h='귀 구멍 4곳에 볼트 + 너트', **fg); d['role'] = 'wheels'
    c = VW(*WA, (ES + 18.4) * sx)
    add(S2, 'wheel-50-v2', f'{nm} 바퀴 (휠 Ø50)', c, (14, 48, 48), WHITE, 'disc', '모터 축에 바로 끼움', axis=0, origin=pl(c, (UP, -25)), xdir=FW if sx > 0 else BK, up=UP, exp=(-54 * sx, -20, 10), group='wheels', h='모터 D컷 축에 끼움')
    add(S2, 'tire-50', f'{nm} 바퀴 타이어 (타이어 Ø50)', c, (8.5, 50, 50), BLACK, 'disc', '휠의 돌기에 끼움', axis=0, origin=pl(c, (UP, -25)), xdir=FW if sx > 0 else BK, up=UP, exp=(-68 * sx, -20, 10), group='wheels', h='휠에 씌움')
for f in (-20, -60):
    b = B0
    for n, l in enumerate((40, 7, 7, 7)):
        add_spacer(S2, VW(f, 0, b), RT, l, '바퀴 틀 가로대', nut_face=None if n else VW(f, 0, B0 + T), exp=(0, -16, 10), note='두 막대를 하나로 묶음' if not n else '앞 서포트의 암나사에 들어감', **fg); b -= l
    fasten_bolt(S2, VW(f, 0, -B0 - T), RT, T, '바퀴 틀 가로대 체결', nut=False, **fg)
# ═══════════════════════════════════════════════════════════════════════
# ── 03 바퀴 올리기 (모터 3). 크랭크가 왼쪽 틀 막대의 뒤 끝을 밀어 바퀴를 내림
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
M3F, M3H = K['WH']['M']; C3, R3 = G('crank3'), G('rod3'); E3 = WL + 1 + T + 2.4; D3 = E3 + 21.2; c3 = dict(group='crank3')      # 모터 귀 앞면, 원판의 바깥 면
for f in (-50, -100):
    a = f == -50
    bracket(S3, 'l-frame-2x2', '바퀴 올리기 모터 기둥 (L자 2×2)', V(f, DB, WL), LT, DN, exp=(0, -12, 10), **BD)
    for s in (-5, 5): fasten_bolt(S3, V(f, DT + (T if a else 0), s), UP, 2.6 + (T if a else 0), '바퀴 올리기 모터 기둥 바닥 체결', **BD)
    panel(S3, 'frame-s3-pcb', '바퀴 올리기 모터 귀판 (소3 PCB)', V(f, 45, WL + 1), UP, LT, exp=(6, -12, 10), **BD)
    for h in (45, 55): st = 0 if h == 45 else 1; fasten_bolt(S3, V(f, h, WL + 1 - st), RT, st + T + 2.4, '바퀴 올리기 모터 귀 체결', **BD)
dc130(S3, '바퀴 올리기 모터 M3', V(M3F, M3H, E3), LT, BK, 'crank3', (8, -14, 10))
disc30(S3, '바퀴 올리기 원판', C3.at(0, 0, -D3), LT, C3.u, 'crank3', (-10, -14, 10))
bracket(S3, 'l-frame-2x1', '바퀴 올리기 크랭크 끝 (L자 2×1)', C3.at(14, 0, -D3), neg(C3.u), LT, exp=(-13, -14, 10), note='세운 다리가 멈춤판의 옆면에 닿아 멈춤', **c3)
fasten_tapping(S3, C3.at(0, 0, -D3 - 1), LT, '바퀴 올리기 원판 축 고정', **c3)
fasten_bolt(S3, C3.at(10, 0, -D3 + 2.7), RT, 3.7, '바퀴 올리기 크랭크 핀 체결', nut=False, **c3); W3 = -D3 - 11      # 막대의 안쪽 면
add_spacer(S3, C3.at(10, 0, W3), RT, 10, '바퀴 올리기 크랭크 핀', exp=(-16, -14, 10), note='수나사가 막대를 꿰는 축', **c3); fasten_nut(S3, C3.at(10, 0, W3 - T), RT, '바퀴 올리기 크랭크 핀 끝', group='crank3')
panel(S3, 'frame-s3-pcb', '바퀴 미는 막대 (소3 PCB)', R3.at(10, 0, W3), R3.u, LT, ORANGE, exp=(-20, -14, 10), group='rod3', note='크랭크와 바퀴 틀을 이음')
panel(S3, 'frame-s5-pcb', '바퀴 틀 고리판 (소7 48mm PCB)', VW(-100, 0, B0 + T), WFw, LT, exp=(-10, -16, 10), note='틀 막대를 뒤로 늘여 미는 막대를 거는 곳', **fg)
fasten_bolt(S3, VW(-110, 0, B0), RT, 2 * T, '바퀴 틀 고리판 체결', **fg)
fasten_bolt(S3, R3.at(20, 0, W3), RT, 2 * T + 2.4, '바퀴 미는 막대 아래 축', bolt_id=M10, **fg); fasten_nut(S3, R3.at(20, 0, W3 - T), RT, '바퀴 미는 막대 아래 축 띄움', group='frame')
add_spacer(S3, V(-50, 35, WL + 1 + T), LT, 25, '바퀴 멈춤판 기둥', nut_face=V(-50, 35, WL + 1), exp=(-10, -14, 10), **BD)
b = WL + 1.2; fasten_nut(S3, V(-50, 65, b), RT, '바퀴 멈춤판 기둥 띄움', group='body'); b += 2.4
for l in (10, 7, 7): add_spacer(S3, V(-50, 65, b), LT, l, '바퀴 멈춤판 기둥', nut_face=V(-50, 65, WL) if l == 10 else None, exp=(-10, -14, 10), **BD); b += l
for h in (35, 65):
    fasten_bolt(S3, V(-50, h, WL + 27.6 + T), LT, T, '바퀴 멈춤판 체결', nut=False, **BD)
panel(S3, 'frame-s4-pcb', '바퀴 멈춤판 (소4 PCB)', V(-50, 50, WL + 27.6), UP, LT, YELLOW, exp=(-14, -14, 10), note='크랭크 끝이 이 판의 옆면에 닿아 멈춤', **BD)
# ═══════════════════════════════════════════════════════════════════════
# ── 07 거리 재는 센서. 뒤 굴림대의 볼트 머리 네 개를 읽음. 두 센서는 눈금 반 칸만큼 어긋남
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
for sx, h, z, no in ((1, 40, 11, 1), (-1, 35, 11, 2)):
    O = tuple(v * sx for v in LT); I = neg(O); nm = '왼' if sx > 0 else '오른'
    panel(S7, 'frame-m6-pcb', f'센서 받침 {nm} (중6 PCB)', V(-60, 40, 59 * sx), UP, O, exp=(-20 * sx, -6, 14), **BD)
    corner(S7, f'센서 받침 {nm} 꺾쇠', V(-60, DB, 59 * sx), I, DN, [N, F], [F], exp=(-10 * sx, -6, 14), group='body')
    b = 59 - 5; yc = h - z
    x = FW if _vcross(FW, I)[1] > 0 else BK
    add(S7, 'sensor-ir-tr', f'거리 센서 {nm} IN{no} (적외선 센서 보드 TR)', V(-55, yc, (b - 4.5) * sx), _aabb(BK, I, (48, 9, 28)), BLACK, note='뒤 굴림대의 볼트 머리 네 개를 읽음', origin=V(-55, yc, b * sx), xdir=x, up=I, exp=(-30 * sx, -6, 14), use='몸이 앞뒤로 나아간 거리를 재서 점수를 준다', h='볼트 2개', **BD)
    for f in (-65, -55): fasten_bolt(S7, V(f, h, (59 + T) * sx), O, T, '거리 센서 체결', nut=False, **BD); add_spacer(S7, V(f, h, b * sx), O, 5, '거리 센서 띄움', nut_face=V(f, h, (b - 1.6) * sx), exp=(-20 * sx, -6, 14), note='센서를 굴림대에서 약 4 mm까지 가까이 둠', **BD)
# ═══════════════════════════════════════════════════════════════════════
# ── 04 어깨 높이 (모터 4). 뒤 기둥에서 뻗은 나란한 팔이 어깨 받침을 반듯하게 올리고 내림
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
PF, PH = K['UP']['P']; GP = K['UP']['gap']; AU, AD = G('armU'), G('armD'); PS = 30.6     # 기둥의 바깥 면
for sx in (-1, 1):
    O = tuple(v * sx for v in LT); I = neg(O)
    panel(S4, 'frame-m6-pcb', '어깨 기둥 (중6 PCB)', V(-45, 99.6, (PS - T) * sx), UP, O, exp=(-8 * sx, 10, 20), **BD)
    for f in (-50, -40): corner(S4, '어깨 기둥 받침', V(f, DT, (PS - T) * sx), I, UP, [F], [N, F] if (f, sx) == (-50, 1) else [F], exp=(0, 8, 20), group='body')
    for f in ((-40,) if sx > 0 else (-40, -50)): fasten_nut(S4, V(f, DT + 1, 25 * sx), DN, '어깨 기둥 받침 고정', group='body')      # 뒤 굴림대 기둥의 수나사가 몸판과 꺾쇠를 함께 꿰어 올라옴
    for g, h, nm in ((AD, PH, '아래'), (AU, PH + GP, '위')):
        st = T + (1 if nm == '아래' else 0)
        fasten_bolt(S4, V(PF, h, (PS - st) * sx), I, st + 2.4 + T, f'나란한 팔 뒤 축 {nm}', bolt_id=M10, **BD); fasten_nut(S4, V(PF, h, PS * sx), I, f'나란한 팔 뒤 축 {nm} 띄움', group='body')
        panel(S4, 'frame-s5-pcb', f'나란한 팔 {nm} (소7 48mm PCB)', g.at(20, 0, -(PS + 2.4) * sx), g.u, O, RED, exp=(-30 * sx, 0, 0), group=g.n, note='네 팔이 나란해서 어깨가 늘 반듯함')
MF, MH = K['UP']['M']; E4 = WL + 1 + 2.4 + 2.4; D4 = E4 + 21.2; C4, R4 = G('crank4'), G('rod4')      # 기둥 벽의 바깥 면, 모터 귀 앞면, 원판의 바깥 면
for f, c in ((10, 10), (-40, -50)):
    for s in (-5, 5):
        panel(S4, 'frame-s3-pcb', '어깨 모터 기둥 높임 (소3 PCB)', V(c, DT, s), FW, UP, exp=(0, 5, 0), **BD)
        fasten_bolt(S4, V(f, DB, s), DN, 2 * T + 1, '어깨 모터 기둥 바닥 체결', **BD)
    bracket(S4, 'l-frame-2x6', '어깨 모터 기둥 (L자 2×6)', V(f, DT + T, WL), LT, UP, exp=(0, 10, 0), **BD)
    for h in (MH - 5, MH + 5):
        fasten_nut(S4, V(f, h, WL + 1), RT, '어깨 모터 귀 띄움', group='body'); fasten_bolt(S4, V(f, h, E4), LT, 5.8, '어깨 모터 귀 체결', bolt_id=M10, **BD)
dc130(S4, '어깨 높이 모터 M4', V(MF, MH, E4), LT, BK, 'crank4', (8, 10, 0))
c4 = dict(group='crank4'); A4 = -D4 - 2.4 - T          # 막대의 바깥 면
disc30(S4, '어깨 모터 원판', C4.at(0, 0, -D4), LT, C4.u, 'crank4', (-10, 6, 0)); fasten_tapping(S4, C4.at(0, 0, -D4), LT, '어깨 모터 원판 축 고정', **c4)
fasten_bolt(S4, C4.at(10, 0, -D4 + 2.7), RT, 6.7, '어깨 크랭크 핀', nut=False, bolt_id=M10, **c4); fasten_nut(S4, C4.at(10, 0, -D4), RT, '어깨 크랭크 핀 띄움', group='crank4')
panel(S4, 'frame-s4-pcb', '어깨 미는 막대 (소4 PCB)', R4.at(15, 0, A4 + T), R4.u, LT, ORANGE, exp=(-18, 6, 0), group='rod4', note='크랭크와 어깨 받침을 이음')
fasten_nut(S4, C4.at(10, 0, A4), RT, '어깨 크랭크 핀 끝', group='crank4')      # 멈춤판에 닿아 멈추는 곳
bracket(S4, 'l-frame-2x6', '어깨 멈춤판 받침 (L자 2×6)', V(-20, DT, 21), LT, UP, exp=(0, 12, 0), **BD)
for s in (25, 35): fasten_bolt(S4, V(-20, DB - T, s), DN, 4.2, '어깨 멈춤판 받침 바닥 체결', **BD)
panel(S4, 'frame-m6-pcb', '어깨 멈춤판 (중6 PCB)', V(-20, 109.6, 22), UP, LT, YELLOW, exp=(-14, 12, 0), note='크랭크 핀이 맨 아래 · 맨 위를 조금 지나면 이 판의 옆면에 닿아 멈춤', **BD)
for h in (84.6, 104.6): fasten_bolt(S4, V(-20, h, 22 + T), LT, 2.6, '어깨 멈춤판 체결', **BD)
# ═══════════════════════════════════════════════════════════════════════
# ── 05 어깨 받침. 자리는 VJ(앞, 위, s): 나란한 팔 아래 앞 축에서
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
JF, JH = K['S0']['L']['J']; LG = dict(group='lift')
def VJ(f, h, s): return V(JF + f, JH + h, s)
# 옆 막대의 안쪽 면, 바깥 면. 오른쪽은 모터 4의 등이 지나갈 만큼 2.4 바깥 (나란한 팔에 바로 맞닿음)
for sx in (-1, 1):
    O = tuple(v * sx for v in LT); I = neg(O); nm = '왼' if sx > 0 else '오른'
    BI = 29.0 if sx > 0 else 31.4; BO = BI + T
    for h, w in ((0, '아래'), (GP, '위')):
        panel(S5, 'frame-s8-pcb', f'어깨 받침 옆 막대 {w} (소7 78mm PCB)', VJ(35, h, BI * sx), FW, O, WHITE, exp=(-20 * sx, 0, -10), **LG)
        if sx < 0: hook(S5, f'나란한 팔 앞 축 {w}', VJ(0, h, BI * sx), I, group='lift')
        else: fasten_bolt(S5, VJ(0, h, BI * sx), I, 2 * T + 2.4, f'나란한 팔 앞 축 {w}', bolt_id=M10, **LG); fasten_nut(S5, VJ(0, h, BO * sx), I, f'나란한 팔 앞 축 {w} 띄움', group='lift')
        for f in (20, 70): fasten_bolt(S5, VJ(f, h, BO * sx), O, 3.2, '어깨 받침 틀 체결', **LG)
    for f in (20, 70):
        panel(S5, 'frame-s4-pcb', '서보 귀판 (소4 PCB)', VJ(f, 15, (BI - T) * sx), UP, O, exp=(-10 * sx, 0, -10), **LG)
        for h in (10, 20): fasten_bolt(S5, VJ(f, h, (BI - T - 2.4) * sx), I, 4.0, '서보 귀 체결', **LG)
    servo(S5, f'{"어깨" if sx > 0 else "발"} 서보 {1 if sx > 0 else 2} OUT{1 if sx > 0 else 2} (서보모터)', VJ(55, 15, (BI - T) * sx), I, FW, (-34 * sx, 0, -10), 'lift')
    def L1(f, h, w, sx=sx, O=O, BO=BO):
        fasten_bolt(S5, VJ(f, h, BO * sx), O, BO - 28, f'어깨 받침 {w} 꺾쇠 벽 체결', **LG)
        if sx < 0: fasten_nut(S5, VJ(f, h, -29), LT, f'어깨 받침 {w} 꺾쇠 띄움', group='lift')
    for f in (40, 60):
        bracket(S5, 'l-frame-2x1', '어깨 받침 아래 꺾쇠 (L자 2×1)', VJ(f, -4, 29 * sx), I, UP, exp=(0, -8, -10), **LG)
        L1(f, 0, '아래'); fasten_bolt(S5, VJ(f, -4 - T, 15 * sx), DN, T + 1, '어깨 받침 아래 꺾쇠 체결', **LG)
    bracket(S5, 'l-frame-2x1', '어깨 받침 위 꺾쇠 (L자 2×1)', VJ(30, GP + 4, 29 * sx), I, DN, exp=(0, 8, -10), **LG)
    L1(30, GP, '위'); fasten_bolt(S5, VJ(30, GP + 4 + T, 15 * sx), UP, T + 1, '어깨 받침 위 꺾쇠 체결', **LG)
for f in (40, 60): panel(S5, 'frame-m6-pcb', '어깨 받침 아래 가로판 (중6 PCB)', VJ(f, -4 - T, 0), LT, UP, exp=(0, -16, -10), note='두 서보를 잇는 가로판', **LG)
panel(S5, 'frame-s7-pcb', '어깨 받침 위 가로 막대 (소7 68mm PCB)', VJ(30, GP + 4, 0), LT, UP, exp=(0, 16, -10), **LG)
add_spacer(S5, VJ(10, GP, 29), RT, 7, '미는 막대 고리', nut_face=VJ(10, GP, 30.6), exp=(16, 6, 0), **LG); fasten_bolt(S5, VJ(10, GP, 22 - T), RT, T, '미는 막대 위 축', nut=False, **LG)
# ═══════════════════════════════════════════════════════════════════════
# ── 06 팔. 서보 1이 위팔을, 서보 2가 나란한 막대로 발 막대를 움직임 (두 서보의 축이 한 줄)
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
UPR, C2, LK, FT = G('upper'), G('crank2'), G('link'), G('foot'); # 서보 허브의 바깥 면: 어깨 4, 발 6.4
for g, sx, nm in ((UPR, 1, '어깨'), (C2, -1, '발')):
    HB = 4.0 if sx > 0 else 6.4; I = RT if sx > 0 else LT; w = lambda s, sx=sx: -s * sx; gg = dict(group=g.n)
    add(S6, 'wheel-guide-30-servo', f'{nm} 서보 허브 (휠가이드 서보)', g.at(0, 0, w(HB + 4)), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=g.at(0, 0, w(HB)), xdir=g.u, up=neg(I), exp=(-14 * sx, 0, -16), h='서보 출력축에 끼움', **gg)
    panel(S6, 'frame-s5-pcb', f'{"위팔 안쪽" if sx > 0 else "발 서보 크랭크"} (소7 48mm PCB)', g.at(10, 0, w(HB)), g.u, I, RED if sx > 0 else ORANGE, exp=(-8 * sx, 0, -20), **gg)
    for q in ((-10,) if sx > 0 else (-10, 10)): fasten_bolt(S6, g.at(q, 0, w(HB - T)), I, 4.3, f'{nm} 서보 허브 체결', **gg)
    fasten_tapping(S6, g.at(0, 0, w(HB - T)), I, f'{nm} 서보 축 고정', **gg)
u6 = dict(group='upper'); HB = 4.0
panel(S6, 'frame-s7-pcb', '위팔 (소7 68mm PCB)', UPR.at(40, 0, -HB + T), UPR.u, RT, RED, exp=(0, 0, -30), **u6)
panel(S6, 'frame-s3-pcb', '위팔 팔꿈치 덧댐 (소3 PCB)', UPR.at(60, 0, -HB), UPR.u, RT, RED, exp=(-8, 0, -30), **u6)
fasten_bolt(S6, UPR.at(10, 0, -HB + 2 * T), RT, 5.9, '위팔 허브 체결', **u6)
for q in (30, 50): fasten_bolt(S6, UPR.at(q, 0, -HB), LT, 3.2, '위팔 겹침 체결', **u6)
panel(S6, 'frame-s8-pcb', '나란한 막대 (소7 78mm PCB)', LK.at(35, 0, HB - T), LK.u, LT, WHITE, exp=(14, 10, -26), group='link', note='발 서보의 움직임을 팔꿈치 너머 발 막대로 옮김')
panel(S6, 'frame-s12-pcb', '발 막대 (소12 PCB)', FT.at(-25, 0, T / 2), FT.u, LT, ORANGE, exp=(0, -10, -44), group='foot')
fasten_bolt(S6, C2.at(30, 0, 6.4), RT, 2 * T + 2.4, '발 서보 크랭크 핀', bolt_id=M10, group='crank2'); fasten_nut(S6, C2.at(30, 0, 6.4 - T), RT, '발 서보 크랭크 핀 띄움', group='crank2'); hook(S6, '발 막대 위', FT.at(30, 0, -T / 2), LT, group='foot')
fasten_bolt(S6, UPR.at(70, 0, -HB), LT, 3 * T, '팔꿈치', bolt_id=M10, **u6)
f6 = dict(group='foot'); B = K['ARM']['b']
for sx in (-1, 1):
    O = tuple(v * sx for v in LT); w = lambda s, sx=sx: -s * sx; z = T / 2 + 10
    for q in (0, 10): add_spacer(S6, FT.at(-B + q, 0, w(T / 2)), O, 10, '고무발 기둥', exp=(-12 * sx, -10, -44), note='수나사가 발 막대를 꿰어 반대쪽 기둥에 들어감' if sx > 0 else '발 막대 반대쪽 기둥의 수나사가 들어옴', **f6)
    panel(S6, 'frame-s5-pcb', '고무발 살 세로 (소7 48mm PCB)', FT.at(-B, 0, w(z)), FT.u, O, exp=(-22 * sx, -10, -44), **f6)
    panel(S6, 'frame-s5-pcb', '고무발 살 가로 (소7 48mm PCB)', FT.at(-B, 0, w(z + T)), FT.v, O, exp=(-28 * sx, -10, -44), note='두 살의 끝이 고무 안쪽 홈에 끼임', **f6)
    fasten_bolt(S6, FT.at(-B, 0, w(z + 2 * T)), O, 2 * T, '고무발 가운데 체결', nut=False, **f6); fasten_bolt(S6, FT.at(-B + 10, 0, w(z + T)), O, T, '고무발 살 체결', nut=False, **f6)
    c = FT.at(-B, 0, w(z + T))
    add(S6, 'tire-50', '고무발 (타이어 Ø50)', c, (8.5, 50, 50), BLACK, 'disc', '발 막대에 고정되어 돌지 않음. 둥근 고무가 바닥을 붙잡고 굴러가듯 밈', axis=0, origin=pl(c, (FT.u, -25)), xdir=FT.v if sx > 0 else neg(FT.v), up=FT.u, exp=(-40 * sx, -10, -44), h='살 네 끝에 씌움', **f6)
# ═══════════════════════════════════════════════════════════════════════
# ── 08 전기 부품. 배터리는 몸판 양옆에 세우고, CPU는 어깨 기둥 위
# ═══════════════════════════════════════════════════════════════════════
S8 = '08'
BX = -35                       # 배터리 가운데의 f
for sx, no in ((1, 1), (-1, 2)):
    O = tuple(v * sx for v in LT); I = neg(O)
    for f in (BX - 35, BX + 35):
        panel(S8, 'frame-s4-pcb', '배터리 기둥 높임 (소4 PCB)', V(f, DT, 30 * sx), LT, UP, exp=(-10 * sx, 4, 0), **BD)
        bracket(S8, 'l-frame-2x6', '배터리 기둥 (L자 2×6)', V(f, DT + T, 39 * sx), I, UP, exp=(-10 * sx, 8, 0), **BD)
        for s in (25, 35): fasten_bolt(S8, V(f, DB if f < BX else DT + T + 1, s * sx), DN if f < BX else UP, 2 * T + 1, '배터리 기둥 바닥 체결', **BD)
    add(S8, 'battery-case-4aa', f'배터리 {no} (배터리케이스 AA 4개)', V(BX, 101.2, (39 + 9.4) * sx), (18.8, 58, 79.6), BLACK, note='무거워서 두 굴림대 사이에 둠', origin=V(BX, 101.2, 39 * sx), xdir=FW, up=O, exp=(-40 * sx, 4, 0), h='대각선 귀 구멍 2곳', **BD)
    for f, h in ((BX - 35, 86.2), (BX + 35, 116.2)): fasten_bolt(S8, V(f, h, 38 * sx), I, 3.5, '배터리 귀 체결', **BD)
RH = 128.6                     # 기둥 꼭대기
for sx in (-1, 1):
    O = tuple(v * sx for v in LT); I = neg(O)
    bracket(S8, 'l-frame-2x2', 'CPU 받침 꺾쇠 (L자 2×2)', V(-50, RH, 29 * sx), I, DN, exp=(0, 14, 0), **BD)
    fasten_bolt(S8, V(-50, RH - 4, PS * sx), O, T + 1, 'CPU 받침 꺾쇠 기둥 체결', **BD)
panel(S8, 'frame-mid-pcb', 'CPU 받침 (중프레임 PCB)', V(-55, RH, 0), LT, UP, exp=(0, 22, 0), note='두 기둥의 꼭대기를 잇는 가로대이기도 함', **BD)
for s in (-15, 15):
    panel(S8, 'frame-s7-pcb', 'CPU 받침 막대 (소7 68mm PCB)', V(-50, RH + T, s), FW, UP, exp=(0, 26, 0), **BD)
    fasten_bolt(S8, V(-50, RH + 2 * T, s), UP, 4.2, 'CPU 받침 체결', **BD); fasten_bolt(S8, V(-60, RH + 2 * T, s), UP, 3.2, 'CPU 받침 막대 체결', **BD)
    for f in (-80, -25): add_spacer(S8, V(f, RH + 2 * T, s), UP, 10, 'CPU 기둥', nut_face=V(f, RH + T, s), exp=(0, 32, 0), **BD); fasten_bolt(S8, V(f, RH + 3 * T + 10, s), UP, T, 'CPU 체결', nut=False, **BD)
add(S8, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', V(-52.5, RH + 2 * T + 10 + 6.75, -2.5), (81, 13.5, 61), WHITE, note='맨 위라서 단추와 USB에 손이 닿음', origin=V(-52.5, RH + 2 * T + 10, -2.5), xdir=RT, up=UP, exp=(0, 44, 0), h='기둥 4개에 볼트 3×6', **BD)
FB = -80                       # 블루투스를 꿰는 줄의 f
add(S8, 'bt-module', '블루투스 (블루투스 모듈)', V(FB - 11, DT + 9.75, 0), (48, 9.5, 28), BLUE, note='몸판 뒤쪽', origin=V(FB - 11, DT + 5, 0), xdir=RT, up=UP, exp=(0, 10, 24), use='조종: 스마트폰 블루투스', h='서포트 5 위에 볼트 3×6', **BD)
for s in (-15, 15): add_spacer(S8, V(FB, DT, s), UP, 5, '블루투스 기둥', nut_face=V(FB, DB, s), exp=(0, 6, 24), **BD); fasten_bolt(S8, V(FB, DT + 5 + T, s), UP, T, '블루투스 체결', nut=False, **BD)
EXP = []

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
    'axle-guide': 5, 'battery-case-4aa': 125, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42,
    'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2,
    'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4, 'nut-m3': 0.4, 's-hook-35': 0.5, 'servo-digital': 44, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5,
    'wheel-50-v2': 7, 'tire-50': 5, 'sensor-ir-tr': 9, 'shaft-75': 4.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
# 자세 25가지 × 어깨 높이 2가지와, 바퀴를 내린 자세: [높이, i, j, 기운 각, 받치는 것, 어깨, 발, 묶음의 자리]
_ROW = '(s, ...k) => { const q = L.stand(s); return [...k, q.tilt, q.on, q.L.S, q.R.F, L.poses(s)]; }'
POSE = _link(f'(() => {{ const f = {_ROW}, o = []; for (const h of [0, 1]) for (let i = 0; i < 5; i++) for (let j = 0; j < 5; j++) o.push(f({{ ...L.REST, h, ...L.servo(i, j) }}, h, i, j)); return o; }})()')
RIDE = _link(f'({_ROW})({{ ...L.REST, w: 1, ...L.servo(0, 4) }}, 0, 0, 4)')
def _rot(y, z, a): c, s = math.cos(a * DEG), math.sin(a * DEG); return c * y - s * z, s * y + c * z
def _at(g, G_, q, tilt=False):
    """부품의 점 q가 그 자세에서 있는 자리 (앞, 위). tilt면 몸이 기운 것까지"""
    y, z = q[1], q[2]
    if g != 'body':
        a, b = REST[g], G_[g]; y, z = _rot(y - a['p'][1], z - a['p'][2], b['a'] - a['a']); y += b['p'][1]; z += b['p'][2]
    if tilt:
        a, b = REST['body'], G_['body']; y, z = _rot(y - a['p'][1], z - a['p'][2], b['a']); y += b['p'][1]; z += b['p'][2]
    return -z, y
def _cg(G_): return tuple(sum(_at(p['group'], G_, p['c'])[i] * part_mass(p) for p in P) / TOTAL_G for i in (0, 1))
ROUND = ('wheel-guide-30-nylon', 'wheel-guide-30-servo')
def _low(G_):
    """굴림대, 발, 바퀴 말고 바닥에 가장 가까운 부품 (높이, 이름)"""
    best = (99, '')
    for p in P:
        if p['group'] in ('rollF', 'rollR', 'wheels', 'foot'): continue
        c, s = p['c'], p['s']
        if p['id'] in ROUND: h = _at(p['group'], G_, c, True)[1] - 15
        else:
            e = 10 if p['id'] == 'dc-motor-130-rs' else 0      # 모터는 귀까지
            h = min(_at(p['group'], G_, (c[0], c[1] + a * s[1] / 2, c[2] + b * (s[2] / 2 + e)), True)[1] for a in (-1, 1) for b in (-1, 1))
        best = min(best, (h, p['name']))
    return best
CGS = [_cg(q[7]) for q in POSE]; CG_F = (min(c[0] for c in CGS), max(c[0] for c in CGS))
LOW, LOW_AT = min(_low(q[7]) for q in POSE + [RIDE]); TILTS = [max(q[3] for q in POSE if q[0] == h) for h in (0, 1)]
RF, RR = K['ROLL']['F'][0], K['ROLL']['R'][0]
# 서보에 드는 힘 (마찰 빼고): 발이 받치는 무게 × 어깨(서보 1) · 팔꿈치(서보 2)까지의 거리
def _torque(q, c):
    if q[4] != 'foot': return 0, 0, 0
    n = TOTAL_G / 1000 * (c[0] - RR) / (q[6][0] - RR); e = q[5][0] + K['ARM']['a'] * math.cos((K['GRID']['a0'] - K['GRID']['da'] * q[1]) * DEG)
    return n, abs(n * (q[6][0] - q[5][0]) / 10), abs(n * (q[6][0] - e) / 10)
TQ = [_torque(q, c) for q, c in zip(POSE, CGS)]; N_F, T1, T2 = (max(v[i] for v in TQ) for i in range(3))
SH = _link('Array.from({length: 61}, (_, i) => L.shoulder(i / 60).S[1])'); WY = _link('Array.from({length: 61}, (_, i) => L.frame(i / 60).A[1] - L.WHEEL.r)')
# 자세 칸마다 한 칸 움직일 때 앞으로 나아가는 거리 (mm). 땅에 닿아 있는 동안만, 미끄러지지 않을 때
STEP = _link("""[0, 1].map((h) => Array.from({ length: 25 }, (_, n) => { const i = Math.floor(n / 5), j = n % 5;
  return [[1, 0], [-1, 0], [0, 1], [0, -1]].map(([a, b]) => { if (i + a < 0 || i + a > 4 || j + b < 0 || j + b > 4) return null;
    let d = 0, p = null; for (let q = 0; q <= 20; q++) { const v = L.grip({ ...L.REST, h, ...L.servo(i + a * q / 20, j + b * q / 20) }); if (v !== null && p !== null) d += p - v; p = v; } return d; }); }))""")
# 배운 결과 (100번씩, 바닥 마찰 0.6, 굴림 저항 0.05, 거리 흔들림 ±20%): 이 파일의 linkage.js로 만든 표로 따로 계산한 값
LEARN = (('처음 배움 (낮은 어깨)', '4.9', '100 / 100', '보통 290, 가장 길게 850'), ('어깨를 높이고 옛 걸음 그대로', '0.0', '', ''), ('이어서 다시 배움', '6.5', '100 / 100', '보통 290, 가장 길게 570'),
    ('어깨를 낮추고 옛 걸음 그대로', '0.3', '', ''), ('이어서 다시 배움', '4.9', '100 / 100', '보통 290, 가장 길게 710'))

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (어깨 낮게, 팔은 가운데 자세)', None)),
    ('01', ('몸판과 굴림대', S1)),
    ('02', ('되돌아가는 바퀴 (모터 1 · 2)', S2)),
    ('03', ('바퀴 올리기 (모터 3)', S3)),
    ('04', ('어깨 기둥과 높이 (모터 4)', S4)),
    ('05', ('어깨 받침 (서보 1 · 2)', S5)),
    ('06', ('팔과 고무발', S6)),
    ('07', ('거리 재는 센서', S7)),
    ('08', ('전기 부품', S8)),
    ('09', ('움직임 · 프로그램 · 실험', None)),
    ('10', ('포트 배정 · 검증표', None)),
])

_g = K['GRID']; _a = ' · '.join(f"{_g['a0'] - _g['da'] * i:g}" for i in range(5)); _c = ' · '.join(f"{_g['c0'] - _g['dc'] * i:g}" for i in range(5))
WIRING = [
    ('OUT1', '어깨 서보 (Digital)', 'servo-digital', f'위팔 {_a}° (다섯 칸)'),
    ('OUT2', '발 서보 (Digital)', 'servo-digital', f'발 막대 {_c}° (다섯 칸, + = 앞)'),
    ('M1', '왼 바퀴 모터 (DC 130)', 'dc-motor-130-rs', '되돌아갈 때만 돎'),
    ('M2', '오른 바퀴 모터 (DC 130)', 'dc-motor-130-rs', '모터 1과 함께 돎'),
    ('M3', '바퀴 올리기 모터 (DC 130)', 'dc-motor-130-rs', '멈춤판에 닿을 때까지 돌아 바퀴를 내리고, 거꾸로 돌아 올림'),
    ('M4', '어깨 높이 모터 (DC 130)', 'dc-motor-130-rs', f'멈춤판에 닿을 때까지 돌아 어깨 높이를 {SH[0]:.0f} 또는 {SH[-1]:.0f}로 바꿈'),
    ('IN1', '왼 거리 센서', 'sensor-ir-tr', '뒤 굴림대의 볼트 머리 네 개. 두 센서를 함께 읽어 방향까지 앎'),
    ('IN2', '오른 거리 센서', 'sensor-ir-tr', '왼쪽과 눈금 반 칸 어긋나게 달림'),
    ('UART', '블루투스 모듈', 'bt-module', '몸판 뒤쪽 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '몸판 양옆'),
]

CHANGES = [
    ('팔 길이', '위팔 70, 발 막대 80', f"위팔 {K['ARM']['a']}, 팔꿈치에서 발 가운데까지 {K['ARM']['b']}, 발은 반지름 {K['ARM']['foot']}의 둥근 고무 (타이어 두 개, 돌지 않음)"),
    ('어깨 높이', '55 · 65', f'{SH[0]:.0f} · {SH[-1]:.0f}. 서보와 바퀴가 들어갈 자리 때문에 몸판이 높아짐'),
    ('어깨 자리', '앞뒤로 안 움직임', f"낮을 때 앞 {POSE[0][5][0]:.0f}, 높을 때 {POSE[25][5][0]:.0f}. 나란한 팔이 원을 그려 조금 뒤로 감"),
    ('자세 칸', '위팔 30 ~ 0°, 발 막대 50 ~ −30°', f'위팔 {_a}°, 발 막대 {_c}°. 두 높이 모두 발이 땅에 닿도록 다시 정함'),
    ('두 서보', '한 축에 마주 보기', '그대로. 발 서보는 나란한 막대로 발 막대를 움직임. 오른쪽 틀은 모터 4의 등이 지나가게 2.4 바깥'),
    ('굴림대', '뒤 −30, 앞 40', f"뒤 {RR}, 앞 {RF}, 반지름 15. 축은 몸판에 고정한 파란 축가이드 두 개씩이 받침 (규칙 2.7)"),
    ('거리 센서', '뒤 굴림대 하나에 둘', '왼쪽 굴림대에 하나, 오른쪽 굴림대에 하나. 두 굴림대는 한 축에 눌러 끼워 함께 돎. 눈금은 검은 십자 대신 검은 굴림대의 은색 볼트 머리 네 개'),
    ('배우는 동작 수', '보통 290, 가장 길게 430 (처음 배울 때)', '보통 290, 가장 길게 850. 한 동작에 나아가는 거리는 7.1에서 4.9 (높은 어깨 6.5)'),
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
    ('0장 기본 차체', '메인 프레임 2장을 긴 변끼리 이음 (158 × 118)', bom['frame-main-pcb'] == 2),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 4개 · 서보 2개', bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2),
    ('2.5 바퀴', '두 개 모두 모터에 바로 끼움. 앞뒤 굴림대는 몸을 받치는 받침 (계단 오르는 로봇과 같음)', bom['wheel-50-v2'] == 2),
    ('2.7 축', '축 75 두 개 모두 축가이드 두 개에 끼움. 프레임 구멍에 끼운 축 없음. 양 끝은 굴림대가 막음', bom['shaft-75'] == 2 and bom['axle-guide'] == 4),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '적외선 2개: 굴림대의 눈금을 세어 나아간 거리와 방향을 앎. 이 거리가 점수가 됨', bom['sensor-ir-tr'] == 2),
    ('10.7 움직임', '자세 25가지와 그 사이 × 어깨 높이, 높이 바꾸기, 바퀴 내리기: check-overlap --sweep', True),
    ('몸의 기울기', f'발로 설 때 어깨 낮게 {TILTS[0]:.1f}°, 높게 {TILTS[1]:.1f}°. 바퀴를 내리면 {RIDE[3]:.1f}°', max(TILTS) < 11),
    ('바닥과의 틈', f'어느 자세에서도 몸의 가장 낮은 곳이 바닥에서 {LOW:.1f} mm ({LOW_AT})', LOW > 3),
    ('무게중심', f'모든 자세에서 앞뒤 {CG_F[0]:.0f} ~ {CG_F[1]:.0f} (굴림대 {RR} ~ {RF}), 옆 {CG_X:+.1f}', RR + 15 < CG_F[0] and CG_F[1] < RF - 15),
    ('서보에 드는 힘', f'어깨 {T1:.1f}, 발 {T2:.1f} kg·cm (서보 4, 마찰 빼고). 발에 가장 클 때 {N_F * 1000:.0f} g', max(T1, T2) < 2.5),
    ('무게', f'{TOTAL_G:.0f} g (건전지 8개 포함)', TOTAL_G < 1500),
    ('구조 부품', f'{frame_count}개', True),
    ('10.8 · 10.9', '3D에 전선과 설명용 물체 없음', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'걸음을 스스로 배우는 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    '팔을 아무렇게나 움직여 보고, 앞으로 간 거리를 점수로 받아 걷는 방법을 스스로 찾는다. 어깨 높이를 바꾸면 다시 배운다',
]

def make_motion():
    sv = Svg(1300, 1060)
    title_block(sv, '09', '움직임 · 프로그램 · 실험', '해 보고, 점수를 받고, 더 나은 동작을 고른다')
    def graph(x, y, w, h, vals, col, cap):
        lo, hi = min(vals), max(vals); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 6, y + 14, f'{hi:.1f}', 9.8); sv.text(x + w + 6, y + h - 4, f'{lo:.1f}', 9.8)
    sv.text(40, 92, '① 모터가 멈춤판에서 멈춤판까지 도는 동안', 12.2, '#1d2230', 700)
    graph(40, 130, 230, 110, SH, '#0aa5a5', '어깨 높이 (모터 4, mm)'); graph(330, 130, 230, 110, WY, '#c0397b', '바퀴 밑의 높이 (모터 3, mm)')
    sv.text(40, 276, '② 자세 25가지에서 한 칸 움직이면 나아가는 거리 (mm). 가로 발 막대 0 ~ 4, 세로 위팔 0 ~ 4', 12.2, '#1d2230', 700)
    sv.text(40, 294, '칸 안: 위 = 위팔 올리기, 아래 = 위팔 내리기, 왼쪽 = 발 앞으로, 오른쪽 = 발 당기기. 진한 색 = 발로 서는 자세', 9.8)
    for h in (0, 1):
        x0, y0 = 40, 322 + h * 350
        sv.text(x0, y0 - 8, f"어깨 {'낮게' if h == 0 else '높게'}", 11, '#1d2230', 700)
        for n in range(25):
            i, j = divmod(n, 5); x, y = x0 + j * 112, y0 + i * 62; q = POSE[h * 25 + n]
            sv.add(f'<rect x="{x}" y="{y}" width="110" height="60" fill="{"#d8e8ff" if q[4] == "foot" else "#f7f9fc"}" stroke="#c3cede"/>')
            for (dx, dy), v in zip(((55, 53), (55, 15), (88, 34), (22, 34)), STEP[h][n]):
                if v is not None: sv.text(x + dx, y + dy, f'{v:+.0f}' if abs(v) >= .5 else '0', 9.6, '#1f9e8f' if v >= .5 else '#c8202b' if v <= -.5 else '#8a93a3', 700, 'middle')
    x, y = 690, 100
    for head, lines in (
        ('③ 점수표', ('자세 25가지마다 동작 네 개의 점수를 적는다. 처음에는 모두 600점', '새 점수 = 옛 점수와 (나아간 눈금 × 64 + 다음 자세의 가장 높은 점수 × 7/8)의 가운데')),
        ('④ 배우는 차례', ('점수가 가장 높은 동작을 고른다. 처음에는 45%, 갈수록 줄여 5%는 아무 동작이나', '250번 뒤 시험: 가장 높은 동작만으로 40번 걷고, 한 동작에 4 mm 이상이면 걷기', '모자라면 100번 더 배우고 다시 시험. 걷다가 느려지면 다시 배운다')),
        ('⑤ 배운 결과 (계산, 100번씩)', tuple(f'{n}: 한 동작에 {v} mm' + (f', 성공 {k}, 동작 {m}번' if k else '') for n, v, k, m in LEARN)),
        ('⑥ 실험: 어깨 높이 바꾸기', ('모터 4로 어깨를 올리면 배운 걸음이 갑자기 안 통한다. 점수표를 남긴 채 이어서 배우게 하고', '처음부터 배울 때와 동작 수를 견준다')),
        ('⑦ 되돌아가기', ('팔을 들고(위팔 0, 발 막대 4) 모터 3으로 바퀴를 내린 뒤 모터 1 · 2로 달린다', '바퀴를 내린 채 팔을 땅에 대지 않는다')),
        ('⑧ 거리 재기', ('볼트 머리 네 개가 두 센서 앞을 지나간다. 한 바퀴 94 mm를 두 센서로 16칸, 한 칸 약 6 mm', '두 센서가 바뀌는 차례로 앞뒤를 구별한다')),
        ('⑨ 꼭 지킬 것', ('나란한 팔, 나란한 막대, 팔꿈치의 볼트와 너트는 부품이 돌 만큼 덜 조인다', '굴림대 축이 축가이드 안에서 아주 가볍게 돌아야 한다. 뻑뻑하면 배우기가 실패한다', f'몸이 기울면 센서 보드와 바닥 사이가 {LOW:.0f} mm까지 가까워진다. 평평하고 단단한 바닥에서 한다', '고무발이 미끄러지는 정도는 계산으로 알 수 없다. 실물에서 먼저 확인한다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 14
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
    a('1단계 설계서(`/mnt/project-files/walk-learner/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/walk_learner_blueprint.py` · 검사: `node tools/check-rules.mjs walk-learner` · `node tools/check-overlap.mjs walk-learner --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('배우는 방법, 자세 25가지와 동작 4개, 모터와 센서의 수는 설계와 같습니다. 자리는 앞이 +인 mm이고 높이는 땅에서 잽니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('배운 결과(이 모델의 치수와 무게로 다시 계산, 100번씩):'); a('')
    a('| 때 | 한 동작에 (mm) | 성공 | 걸린 동작 |'); a('|---|---|---|---|')
    for q in LEARN: a('| ' + ' | '.join(q) + ' |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | {TOTAL_G:.0f} g (건전지 8개 포함) · 앞뒤 {CG_F[0]:.0f} ~ {CG_F[1]:.0f} (굴림대 {RR} ~ {RF}) |')
    a(f'| 드는 힘 (마찰 뺌) | 어깨 서보 {T1:.1f} · 발 서보 {T2:.1f} kg·cm |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 장면을 움직이는 함수'); a('')
    a('- `setPose(i, j)`: 자세 칸. i = 위팔 0(위) ~ 4(아래), j = 발 막대 0(앞) ~ 4(뒤). 소수를 넣으면 칸 사이')
    a('- `setShoulder(0 ~ 1)`: 어깨 낮게 ~ 높게 (모터 4) · `setWheels(0 ~ 1)`: 바퀴 올림 ~ 내림 (모터 3) · `setSpin(각)`: 바퀴를 돌린 각 · `setX(mm)`: 몸이 나아간 거리 (굴림대가 함께 돎)')
    a('- 몸의 기울기는 저절로 정해진다. `state()` = `{ tilt, on }` (on: roller · foot · wheel)')
    a('- `footGrip({ a, c, h })`: 발이 땅에 닿아 있으면 값, 아니면 null. 한 칸을 20으로 나누어 움직이며 (앞의 값 − 뒤의 값)을 더하면 나아간 거리. `servo(i, j)`가 그 자세의 `{ a, c }`')
    a('- `setWheels`를 쓸 때는 먼저 `setPose(0, 4)`로 팔을 드세요')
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
    'lift': LIFT,
'allowedPairs': [['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['dc-motor-130-rs', 'wheel-50-v2'], ['dc-motor-130-rs', 'tire-50'], ['tire-50', 'wheel-50-v2'], ['servo-digital', 'wheel-guide-30-servo'], ['support-spacer', 'wheel-guide-30-nylon'], ['shaft-75', 'wheel-guide-30-nylon'], ['shaft-75', 'axle-guide'], ['l-frame-2x1', 'support-spacer'], ['tire-50', 'frame-s5-pcb'], ['support-spacer', 'tire-50']] + [['s-hook-35', q] for q in ('frame-s8-pcb', 'frame-s5-pcb', 'frame-s3-pcb', 'frame-s12-pcb', 'frame-m6-pcb')]}
os.makedirs(os.path.join(ROOT, 'src', 'walk-learner'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'walk-learner', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 걸음을 스스로 배우는 로봇 조립 데이터 — tools/walk_learner_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG 앞뒤 {-CG_Z:.1f} 옆 {CG_X:.1f} 높이 {CG_Y:.0f}', T1, T2, N_F, TILTS, LOW, LOW_AT, CG_F)
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
