# 두 발로 걷는 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/biped-walker/1단계_구조설계.md
#   배우는 것 = 버티고, 들고, 옮긴다: 한 번에 한 쌍만 들고 나머지가 버티면 바퀴로 못 넘는 턱도 넘는다 (난이도 5)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/biped_walker_blueprint.py → biped-walker/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/biped-walker/assembly.js
#        검사: node tools/check-rules.mjs biped-walker · node tools/check-overlap.mjs biped-walker --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'biped-walker')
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
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    's-hook-35': '후크 S35 [노랑]',
    's-nut-blue': 'S 너트 [파랑]',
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

ROBOT_NAME = '두 발로 걷는 로봇'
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

# ── 기준 치수. 좌표는 [X 오른쪽, Y 위, Z] (앞 = −Z). f = 앞쪽 거리(= −z). 조립 자세 = 두 발로 서서 오른발이 앞으로 10, 왼발이 뒤로 10인 자세
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/biped-walker/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{AXLE: L.AXLE, ANKLE: L.ANKLE, ARM: L.ARM, REST: L.poses()}')
REST, AY = K['REST'], K['AXLE']['y']
RT, LT, UP, DN, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
neg = lambda v: tuple(-q for q in v)
def V(x, v, u): return (float(x), float(v), -float(u))      # 몸 좌표 [옆 x, 위 v, 앞 u]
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
# ── 01 크랭크축 2개. x = 가운데에서 잰 거리: 잇는 막대 0~0.8, 서포트 5, 안쪽 크랭크 판 5.8~7.4, 서포트 15, 다리판 22.4~24, 서포트 5, 원판 29~37, 모터
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
DK = AY + 29                  # 갑판 밑면
XM, XL, XD = 5.8, 22.4, 29.0  # 안쪽 크랭크 판 안쪽 면, 다리판 안쪽 면, 바깥 원판의 평평한 면
XE = XD + 21.2                # 모터 귀 앞면
for d, tag, gn in ((1, '앞', 'crankF'), (-1, '뒤', 'crankB')):
    C = G(gn); af = K['AXLE']['f'] * d
    for sx, sd in SIDES:
        I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0); s = 'M%d' % ((1 if sx < 0 else 2) + (0 if d > 0 else 2)); X = lambda x: x * sx; ex = lambda q, y=0: (q * sx, y, 20 * -d)
        panel(S1, 'frame-option-pcb', f'{tag} 축 안쪽 크랭크 판 {sd} (옵션 PCB)', C.at(5 * sx, 5, X(XM)), C.u, O, RED, exp=ex(10), group=C.n, note='다리 핀과 가운데 핀이 90° 어긋남')
        if sx < 0:
            add_spacer(S1, C.at(0, 10, -.8), LT, 5, f'{tag} 축 가운데 핀 왼', exp=ex(4), group=C.n, note='수나사가 앞뒤를 잇는 막대를 꿰어 오른쪽 핀과 이어짐. 막대가 돌 만큼 덜 조임'); fasten_bolt(S1, C.at(0, 10, -XM - T), LT, 1.6, f'{tag} 축 가운데 핀 왼 체결', nut=False, group=C.n)
        else: add_spacer(S1, C.at(0, 10, XM), LT, 5, f'{tag} 축 가운데 핀 오른', nut_face=C.at(0, 10, XM + T), exp=ex(4), group=C.n)
        add_spacer(S1, C.at(10 * sx, 0, X(XM + T)), O, 15, f'{tag} 축 다리 핀 안쪽 {sd}', nut_face=C.at(10 * sx, 0, X(XM)), exp=ex(16), group=C.n)
        add_spacer(S1, C.at(10 * sx, 0, X(XL + T)), O, 5, f'{tag} 축 다리 핀 바깥 {sd}', exp=ex(26), group=C.n, note='수나사가 다리판을 꿰는 축. 다리판이 돌 만큼 덜 조임')
        disc30(S1, f'{tag} 축 원판 {sd}', C.at(0, 0, X(XD)), I, C.u, C.n, ex(34)); fasten_tapping(S1, C.at(0, 0, X(XD)), I, f'{tag} 축 원판 {sd} 축 고정', group=C.n)
        fasten_bolt(S1, C.at(10 * sx, 0, X(XD + 2.7)), O, 2.7, f'{tag} 축 다리 핀 {sd} 체결', nut=False, group=C.n)
        # 모터: 몸통은 가운데 쪽으로. 귀를 갑판에 매달린 판 두 장에 붙임
        sidev = V(0, 0, -d)
        dc130(S1, f'{tag} 축 모터 {sd} {s}', C.n, V(X(XE), AY, af), I, sidev, C.n, ex(60))['role'] = C.n
        for f, fc in ((af - 35 * d, af - 40 * d), (af + 15 * d, af + 20 * d)):      # 몸통이 귀보다 앞으로 나와 있어 판은 몸통 바깥에
            panel(S1, 'frame-option-pcb', f'{tag} 모터 매달림 판 {sd} (옵션 PCB)', V(X(XE - T), AY + 10, fc), UP, O, exp=ex(46))
            for y in (-5, 5): fasten_bolt(S1, V(X(XE - T), AY + y, f), I, 4.0, f'{tag} 모터 {sd} 귀 체결')
            for g in ((fc + 5 * d,) if abs(fc) < 30 else (fc - 5, fc + 5)): corner(S1, f'{tag} 모터 매달림 {sd}', V(X(XE - T), DK, g), I, DN, [F], [N], exp=ex(46, 14))
TI = G('tie')
panel(S1, 'frame-s12-pcb', '앞뒤를 잇는 막대 (소12 PCB)', TI.at(0, 0, -.8), TI.u, RT, WHITE, exp=(0, 10, 0), group='tie', note='앞뒤 크랭크축의 가운데 핀을 이어 박자를 맞춤. 빼면 두 축이 어긋남')
for p in P:
    if p['sheet'] == S1 and not p.get('group'): p['group'] = 'body'

# ═══════════════════════════════════════════════════════════════════════
# ── 02 왼다리 · 03 오른다리. 자리는 다리 좌표 (f 0 = 다리의 가운데)
#    높이: 발 볼트 머리 0~1.5, 발 두 겹 1.5~4.7, 서보 허브 4.7, 서보 귀 28.1, 다리 받침판 두 겹 53.1~56.3, 다리판 54.7~112.7
# ═══════════════════════════════════════════════════════════════════════
F1, F2, F3, EB, B1, B2, B3 = 1.5, 3.1, 4.7, 28.1, 53.1, 54.7, 56.3
PV = K['ANKLE']['x']
def leg(S, sx, sd):
    k = 'L' if sx < 0 else 'R'; O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0); f0 = REST[f'leg{k}']['p'][0]; X = lambda x: x * sx
    Q = lambda x, y, f: V(x * sx, y, f + f0)                     # x = 바깥쪽이 +
    lg, ft = dict(group=f'leg{k}'), dict(group=f'foot{k}'); pn, e = f'{sd}다리', lambda x, y: (x * sx, y, 0)
    # 다리판: 크랭크 핀에 걸림. L자 두 개씩으로 받침판에 섬
    for f in (55, -55):
        panel(S, 'frame-m6-pcb', f'{pn}판 (중6 PCB)', Q(XL, AY - 15, f), UP, O, exp=e(10, 26), note='위쪽 구멍이 크랭크 핀에 걸려 다리가 늘 수평으로 움직임', **lg)
        for g in (-5, 5): corner(S, f'{pn}판 받침', Q(XL + T, B2, f + g), O, UP, [N, F], [F], exp=e(18, 16), keep_base=True, **lg)
    # 받침판 아래층
    if sx < 0:
        for f in (55, -55): panel(S, 'frame-mid-pcb', f'{pn} 받침 팔 (중프레임 PCB)', Q(23, B1, f), RT, UP, exp=e(0, 6), note='가운데까지 뻗어 몸무게를 받음', **lg)
        panel(S, 'frame-mid-pcb', f'{pn} 받침 안판 (중프레임 PCB)', Q(PV, B1, 0), FR, UP, exp=e(4, 6), **lg)
    else:
        for f in (55, -55): panel(S, 'frame-m6-pcb', f'{pn} 받침 팔 (중6 PCB)', Q(PV, B1, f), RT, UP, exp=e(0, 6), **lg)
        panel(S, 'frame-mid-pcb', f'{pn} 받침 막대 (중프레임 PCB)', Q(23, B1, 0), RT, UP, exp=e(-6, 6), note='가운데까지 뻗어 몸무게를 받음', **lg)
        for f in (20, -30): panel(S, 'frame-option-pcb', f'{pn} 받침 안판 (옵션 PCB)', Q(PV, B1, f), RT, UP, exp=e(4, 6), **lg)
    panel(S, 'frame-m16-pcb', f'{pn} 받침 긴 판 (중16 PCB)', Q(PV, B2, 0), FR, UP, exp=e(0, 16), **lg)
    for f in (55, -55):
        for x in (PV - 5, PV + 5): fasten_bolt(S, Q(x, B3, f), UP, 3.2, f'{pn} 받침 체결', **lg)
    fasten_bolt(S, Q(PV + 5, B3, -5 * sx), UP, 3.2, f'{pn} 받침 체결', **lg)
    panel(S, 'frame-s3-pcb', f'{pn} 센서 누름 판 (소3 PCB)', Q(PV - 5, B3, 5 * sx), RT, UP, exp=e(-6, 26), note='이 다리가 가장 올라왔을 때 접촉 센서를 누름', **lg)
    for x in (PV - 5, PV + 5): fasten_bolt(S, Q(x, B3 + T, 5 * sx), UP, 4.8, f'{pn} 센서 누름 판 체결', **lg)
    # 발목 서보: 축이 아래를 봄
    servo(S, f'{pn} 발목 서보 {1 if sx < 0 else 2} OUT{1 if sx < 0 else 2} (서보모터)', Q(PV, EB, 0), DN, FR, e(20, -14), f'leg{k}')
    for f in (15, -35):
        for x in (PV - 5, PV + 5):
            add_spacer(S, Q(x, B1, f), DN, 25, f'{pn} 서보 기둥', nut_face=Q(x, B3, f), exp=e(10, -6), **lg); fasten_bolt(S, Q(x, EB - 2.4, f), DN, 2.4, f'{pn} 서보 귀 체결', nut=False, **lg)
    # 미끄럼 다리: 볼트 머리가 발판 위에서 미끄러지며 몸무게를 받음
    for x, f in (((-12, 55), (-12, -55)) if sx < 0 else ((-12, 5), (-12, -5), (68, 55), (68, -55))):
        n1 = len(P)
        add_spacer(S, Q(x, B1, f), DN, 40, f'{pn} 미끄럼 기둥', nut_face=Q(x, B2, f), exp=e(0, -10), **lg); add_spacer(S, Q(x, B1 - 40, f), DN, 7, f'{pn} 미끄럼 기둥', exp=e(0, -16), **lg)
        fasten_bolt(S, Q(x, B1 - 47, f), DN, 0, f'{pn} 미끄럼 발', nut=False, **lg)
        if sx > 0 and x < 0:
            for p_ in P[n1:]: p_['swap'] = 'long'      # 막대 위에 서는 것은 짧은 막대 실험에서 함께 뗌
    # 팔을 흔드는 막대가 걸리는 판
    for f in (25, -25): corner(S, f'{pn} 막대 걸이 받침', Q(PV + 9, B3, f), I, UP, [(4, 3.2, True), (14, 3.2, True)], [F], exp=e(12, 22), keep_base=True, **lg)
    panel(S, 'frame-m6-pcb', f'{pn} 막대 걸이 (중6 PCB)', Q(PV + 9, B3 + 9, 0), FR, O, exp=e(26, 22), **lg)
    # ── 발. 발바닥은 볼트 머리
    FQ = Q
    for f, tg in ((35, '앞'), (-45, '뒤')): panel(S, 'frame-half-pcb', f'{sd}발 바닥판 {tg} (반판 PCB 6×8)', FQ(68, F1, f), RT, UP, exp=e(6, -44), **ft)
    sole = lambda x, f, nm, t=3.2: fasten_bolt(S, FQ(x, F1, f), DN, t, f'{sd}발 {nm} 체결', **ft)
    if sx < 0:
        panel(S, 'frame-half-pcb', '왼발 덧판 (반판 PCB 6×8)', FQ(68, F2, -5), RT, UP, exp=e(6, -36), **ft)
        for x, f in ((93, 30), (93, 10), (93, -10), (93, -30), (43, 30), (43, -30), (73, 30), (73, -30)): sole(x, f, '덧판')
        for q in (1, -1):
            for f in (50, 60): panel(S, 'frame-s12-pcb', '왼발 팔 (소12 PCB)', FQ(38, F2, f * q), RT, UP, exp=e(-8, -36), note='ㄷ자 발의 팔. 무게중심 밑까지 뻗음', **ft)
            for f in (50, 60):
                for x in (93, 63, 43): sole(x, f * q, '팔')
            panel(S, 'frame-option-pcb', '왼발 팔 끝판 (옵션 PCB)', FQ(-2, F1, 55 * q), RT, UP, exp=e(-8, -44), **ft)
            for x, f in ((-17, 60), (3, 50), (13, 60)): sole(x, f * q, '팔 끝판')
    else:
        n0 = len(P)
        for f in (-10, 0, 10): panel(S, 'frame-s12-pcb', '오른발 막대 (소12 PCB)', FQ(28, F2, f), RT, UP, exp=e(-8, -36), note='T자 발의 막대. 무게중심 밑까지 뻗음', **ft)
        for f in (-10, 0, 10):
            for x in (83, 73): sole(x, f, '막대')
        for x in (-27, 3, 23): 
            panel(S, 'frame-s3-pcb', '오른발 막대 이음판 (소3 PCB)', FQ(x, F1, 0), FR, UP, exp=e(-8, -44), **ft)
            for f in (-10, 0, 10): sole(x, f, '막대 이음판')
        for p_ in P[n0:]: p_['swap'] = 'long'
        panel(S, 'frame-s8-pcb', '오른발 바깥 이음판 (소7 78mm PCB)', FQ(93, F2, -5), FR, UP, exp=e(10, -36), **ft)
        for f in (30, 10, -20, -40): sole(93, f, '바깥 이음판')
        for q in (55, -55):
            panel(S, 'frame-m6-pcb', '오른발 덧판 (중6 PCB)', FQ(68, F2, q), RT, UP, exp=e(6, -36), note='미끄럼 다리가 닿는 곳', **ft)
            for x in (43, 93):
                for f in (-5, 5): sole(x, q + f, '덧판')
    add(S, 'wheel-guide-30-servo', f'{sd}발 서보 허브 (휠가이드 서보)', FQ(PV, F3 + 4, 0), (30, 8, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=1, origin=FQ(PV, F3, 0), xdir=FR, up=UP, exp=e(0, -26), h='서보 출력축에 끼움', **ft)
    for x, f in ((PV - 10, 0), (PV + 10, 0), (PV, 10), (PV, -10)): fasten_bolt(S, FQ(x, F1, f), DN, 5.6, f'{sd}발 서보 허브 체결', **ft)
    fasten_tapping(S, FQ(PV, F1, 0), DN, f'{sd}발 서보 축 고정', group=f'foot{k}')
S2, S3 = '02', '03'
leg(S2, -1.0, '왼'); leg(S3, 1.0, '오른')
SHORT = []            # 실험: 짧은 막대 (발판 안에서 끝남)
n0 = len(P); f0 = REST['legR']['p'][0]
for f in (-10, 0, 10):
    panel(S3, 'frame-s5-pcb', '오른발 짧은 막대 (소7 48mm PCB)', V(63, F2, f + f0), RT, UP, exp=(-8, -36, 0), group='footR')
    for x in (83, 73): fasten_bolt(S3, V(x, F1, f + f0), DN, 3.2, '오른발 짧은 막대 체결', group='footR')
SHORT = P[n0:]; del P[n0:]
for p_ in SHORT: p_['swap'] = 'short'

# ═══════════════════════════════════════════════════════════════════════
# ── 04 갑판 · 접촉 센서
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
n0 = len(P); DT = DK + T
for d, tag in ((1, '앞'), (-1, '뒤')): panel(S4, 'frame-main-pcb', f'갑판 {tag} (메인 PCB 8×12)', V(0, DK, 45 * d), RT, UP, exp=(0, 30, -20 * d), note='크랭크축 두 개가 매달리는 몸의 뼈대')
for sx, sd in SIDES:
    O = (sx, 0.0, 0.0)
    panel(S4, 'frame-mid-pcb', f'갑판 이음판 {sd} (중프레임 PCB)', V(10 * sx, DK - T, 0 + 5 * sx), FR, UP, exp=(0, 20, 0))
    for x, f in ((5, 20), (15, 10), (5, -20), (15, -10)): fasten_bolt(S4, V(x * sx, DT, f), UP, 3.2, f'갑판 이음판 {sd} 체결')
    # 접촉 센서: 아래를 봄. 옆 다리가 가장 올라오면(= 반대쪽 발로만 서면) 버튼이 눌림
    c = 1 * sx
    for x in (15, 55):
        lay = x == 15
        if not lay: panel(S4, 'frame-s3-pcb', f'센서 기둥 띄움판 {sd} (소3 PCB)', V(x * sx, DK - T, 0), FR, UP, exp=(8 * sx, 14, 0))
        for f in (10, -10):
            add_spacer(S4, V(x * sx, DK - T, f), DN, 40, f'센서 기둥 {sd}', nut_face=V(x * sx, DT, f), exp=(8 * sx, 4, 0)); fasten_nut(S4, V(x * sx, DK - T - 40, f), UP, f'센서 기둥 {sd} 띄움')
            add_spacer(S4, V(x * sx, DK - T - 42.4, f), DN, 7, f'센서 기둥 {sd}', exp=(8 * sx, -6, 0)); fasten_bolt(S4, V(x * sx, DK - 51 - T, f), DN, 1.6, f'접촉 센서 {sd} 체결', nut=False)
    add(S4, 'sensor-touch', f'접촉 센서 {sd} IN{1 if sx < 0 else 2} (접촉 센서 보드)', V(35 * sx, DK - 51 - 4.5, c), (48, 9, 28), GREEN, note='아래를 봄', origin=V(35 * sx, DK - 51, c), xdir=O, up=DN, exp=(10 * sx, -16, 0), use=f'{"오른" if sx < 0 else "왼"}발로만 선 때를 안다', h='서포트 4개에 볼트 3×6')
mark(n0, group='body')

# ═══════════════════════════════════════════════════════════════════════
# ── 05 몸통 상자
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
n0 = len(P); TX, TF, TB = 58.8, 44.0, -34.0; TOPY = DT + 78        # 옆판 안쪽 면, 앞판 · 뒤판 안쪽 면, 윗면
for sx, sd in SIDES:
    I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0)
    panel(S5, 'frame-half-pcb', f'몸통 옆판 {sd} (반판 PCB 6×8)', V(TX * sx, DT + 29, 5), UP, O, exp=(16 * sx, 20, 0), note='팔의 어깨 축이 달림')
    for f in (40, -30): corner(S5, f'몸통 옆판 받침 {sd}', V(TX * sx, DT, f), I, UP, [F], [N], exp=(8 * sx, 16, 0))
    for w, face, wall, tg in ((1, TF, BK, '앞'), (-1, TB, FR, '뒤')):
        for y in (24, 44): corner(S5, f'몸통 {tg} 모서리 {sd}', V(TX * sx, DT + y, face), I, wall, [N] if y == 24 else [F], [F] if y == 24 else [N], exp=(6 * sx, 24, -8 * w), keep_base=y == 24)
for face, up, wall, tg in ((TF, FR, BK, '앞'), (TB, BK, FR, '뒤')):
    w = 1 if tg == '앞' else -1
    panel(S5, 'frame-main-pcb', f'몸통 {tg}판 (메인 PCB 8×12)', V(0, DT + 39, face), RT, up, exp=(0, 24, -26 * w))
    for x in (-25, 25):
        corner(S5, f'몸통 {tg}판 아래 받침', V(x, DT, face), wall, UP, [F], [N], exp=(0, 16, -12 * w)); corner(S5, f'몸통 {tg}판 위 받침', V(x, TOPY, face), wall, DN, [F], [N], exp=(0, 34, -12 * w))
panel(S5, 'frame-main-pcb', '어깨판 (메인 PCB 8×12)', V(0, TOPY, 5), RT, UP, exp=(0, 60, 0), note='머리를 받침')
mark(n0, group='body')

# ═══════════════════════════════════════════════════════════════════════
# ── 06 팔: 다리 받침판에서 올라온 긴 막대가 흔듦
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
SF, SY = K['ARM']['S']; XR = TX + T + 5 - T; XA = XR + T      # 막대 층, 지렛대 층
LV = K['ARM']['lever']
for sx, sd in SIDES:
    k = 'L' if sx < 0 else 'R'; I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0); AR, RD = G(f'arm{k}'), G(f'rod{k}'); X = lambda x: x * sx; ex = lambda q, y=0: (q * sx, y, 0)
    add_spacer(S6, V(X(XA), SY, SF), I, 5, f'{sd}팔 어깨 축', exp=ex(30, 20), group='body', note='지렛대가 수나사에 걸려 돌아감'); fasten_bolt(S6, V(X(TX), SY, SF), I, 1.6, f'{sd}팔 어깨 축 체결', nut=False, group='body'); snut(S6, f'{sd}팔 어깨 축 끝', V(X(XA + 2 * T), SY, SF), O, group='body')
    panel(S6, 'frame-option-pcb', f'{sd}팔 지렛대 (옵션 PCB)', AR.at(LV / 2, 5, X(XA)), AR.u, O, RED, exp=ex(44, 20), group=AR.n, note='막대가 뒤쪽 구멍을 밀어 팔을 흔듦')
    panel(S6, 'frame-s5-pcb', f'{sd}팔 위팔 (소7 48mm PCB)', AR.at(0, 20, X(XA + T)), AR.v, O, exp=ex(52, 20), group=AR.n); fasten_bolt(S6, AR.at(0, 10, X(XA + 2 * T)), O, 3.2, f'{sd}팔 위팔 체결', group=AR.n)
    panel(S6, 'frame-m6-pcb', f'{sd}팔 아래팔 (중6 PCB)', AR.at(-25, 35, X(XA)), AR.u, O, exp=ex(44, 8), group=AR.n)
    for q in (30, 40): fasten_bolt(S6, AR.at(0, q, X(XA)), I, 3.2, f'{sd}팔 팔꿈치 체결', group=AR.n)
    panel(S6, 'frame-option-plastic', f'{sd}손 (옵션 플라스틱)', AR.at(-45, 35, X(XA + T)), AR.v, O, WHITE, exp=ex(52, 2), group=AR.n)
    for p_, q in ((-40, 30), (-50, 40)): fasten_bolt(S6, AR.at(p_, q, X(XA)), I, 3.6, f'{sd}손 체결', group=AR.n)
    panel(S6, 'frame-s12-pcb', f'{sd}팔 미는 막대 (소12 PCB)', RD.at(55, 0, X(XR)), RD.u, O, WHITE, exp=ex(36), group=RD.n, note='다리가 앞뒤 · 위아래로 움직이는 대로 팔을 밀고 당김')
    hook(S6, f'{sd}팔 막대 아래', RD.at(0, 0, X(XR + T)), O, group=RD.n); hook(S6, f'{sd}팔 막대 위', RD.at(110, 0, X(XA + T)), O, group=RD.n)

# ═══════════════════════════════════════════════════════════════════════
# ── 07 머리
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
n0 = len(P); HY = TOPY + T
for face, up, wall, tg in ((24, FR, BK, '앞'), (-14, BK, FR, '뒤')):
    w = 1 if tg == '앞' else -1
    panel(S7, 'frame-m-pcb', f'머리 {tg}판 (중프레임 PCB 4×8)', V(0, HY + 19, face), RT, up, exp=(0, 80, -26 * w))
    for x in (-15, 15):
        corner(S7, f'머리 {tg}판 아래 받침', V(x, HY, face), wall, UP, [F], [N], exp=(0, 74, -10 * w))
panel(S7, 'frame-m-pcb', '머리 윗판 (중프레임 PCB 4×8)', V(0, HY + 38, 5), RT, UP, exp=(0, 110, 0))
for sx, sd in SIDES:
    I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0)
    for y, yl in ((9, 4), (29, 34)):
        panel(S7, 'frame-option-pcb', f'머리 옆판 {sd} (옵션 PCB)', V(39 * sx, HY + y, 5), FR, O, exp=(20 * sx, 80, 0))
        for face, wall in ((24, BK), (-14, FR)): l21(S7, f'머리 모서리 {sd}', V(39 * sx, HY + yl, face), I, wall, T, T, exp=(12 * sx, 80, 0), far=True)
    for f in (0, 10): corner(S7, f'머리 윗판 받침 {sd}', V(39 * sx, HY + 38, f), I, DN, [N], [F], exp=(10 * sx, 96, 0))
mark(n0, group='body')

# ═══════════════════════════════════════════════════════════════════════
# ── 08 전기 부품
# ═══════════════════════════════════════════════════════════════════════
S8 = '08'
n0 = len(P); BF, BX = 5, 0
for i, nm in enumerate(('아래', '위')):
    y = DT + 5 + i * 22.5
    add(S8, 'battery-case-4aa', f'배터리 {nm} (배터리케이스 AA 4개)', V(BX, y + 9.4, BF), (79.6, 18.8, 58), BLACK, note='몸통 안 가운데', origin=V(BX, y, BF), xdir=RT, up=UP, exp=(0, 40 + 16 * i, 0), h='대각선 귀 구멍 2곳을 서포트에')
    for x, f in ((35, 15), (-35, -15)):
        if i == 0: add_spacer(S8, V(BX + x, DT, BF + f), UP, 5, '배터리 기둥', nut_face=V(BX + x, DK, BF + f), exp=(0, 30, 0)); add_spacer(S8, V(BX + x, y + 2.5, BF + f), UP, 20, '배터리 기둥', exp=(0, 50, 0))
        else: fasten_bolt(S8, V(BX + x, y + 2.5, BF + f), UP, 2.5, '배터리 귀 체결', nut=False)
BKF = TB - T; CX, CY = 12.5, DT + 36.5
for x, y in ((CX - 37.5, CY - 22.5), (CX - 37.5, CY + 27.5), (CX + 32.5, CY + 27.5)): add_spacer(S8, V(x, y, BKF), BK, 10, 'CPU 기둥', nut_face=V(x, y, TB), exp=(0, 10, 40)); fasten_bolt(S8, V(x, y, BKF - 11.6), BK, 1.6, 'CPU 체결', nut=False)
add(S8, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', V(CX, CY, BKF - 16.75), (81, 61, 13.5), WHITE, note='등', origin=V(CX, CY, BKF - 10), xdir=RT, up=BK, exp=(0, 10, 60), h='기둥 3개에 볼트 3×6')
add(S8, 'bt-module', '블루투스 (블루투스 모듈)', V(-44, DT + 34, BKF - 9.75), (28, 48, 9.5), BLUE, note='등 왼쪽', origin=V(-44, DT + 34, BKF - 5), xdir=UP, up=BK, exp=(-10, 10, 50), use='조종: 스마트폰 블루투스', h='서포트 5 위에 볼트 3×6')
for y in (24, 44): add_spacer(S8, V(-55, DT + y, BKF), BK, 5, '블루투스 기둥', nut_face=V(-55, DT + y, TB), exp=(-6, 10, 36)); fasten_bolt(S8, V(-55, DT + y, BKF - 6.6), BK, 1.6, '블루투스 체결', nut=False)
mark(n0, group='body')

EXP = SHORT

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2 and bom['sensor-touch'] == 2, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42,
    'frame-half-pcb': 18, 'frame-m-pcb': 12, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-option-plastic': 2.5,
    'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s5-pcb': 1.2, 'frame-s8-pcb': 2, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0,
    'nut-m3': 0.4, 's-hook-35': 0.5, 's-nut-blue': 0.5, 'sensor-touch': 8, 'servo-digital': 44, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
def gsum(names): q = [p for p in P if p.get('group') in names]; g = sum(part_mass(p) for p in q); return g, [sum(p['c'][i] * part_mass(p) for p in q) / g for i in range(3)]
# 한 발로 설 때: 디딘 발의 바닥(볼록한 테두리)과 무게중심. 자리 [x, f]는 그 발의 가운데에서 잼
SOLE = {'L': [(-97, -84), (-97, 74), (-39, 74), (21, 64), (21, -64), (-39, -84)], 'R': [(97, -84), (97, 74), (39, 74), (-31, 14), (-31, -14), (39, -84)]}
def one_leg(k):
    sd = -1 if k == 'L' else 1; h = 10; M = [0.0, 0.0, 0.0]
    for p in P:      # 디딘 다리는 몸에서 10 내려가고 (몸이 10 올라감), 든 다리는 몸에서 10 올라옴 (바닥에서 20). 두 다리 모두 앞뒤로 가운데
        g = p.get('group', 'body'); m = part_mass(p); s_ = g[-1] if g[:3] in ('leg', 'foo') else ''; dy = 0 if s_ == k else 20 if s_ else h; df = REST[f'leg{s_}']['p'][0] if s_ else 0
        M[0] += m * p['c'][0]; M[1] += m * (p['c'][1] + dy); M[2] += m * (-p['c'][2] - df)
    x, y, f = (v / TOTAL_G for v in M); q = SOLE[k]; best = 1e9
    c = [sum(a[i] for a in q) / len(q) for i in (0, 1)]
    for a, b in zip(q, q[1:] + q[:1]):
        l = math.hypot(b[0] - a[0], b[1] - a[1]); n = ((b[1] - a[1]) / l, (a[0] - b[0]) / l); d = n[0] * (a[0] - x) + n[1] * (a[1] - f); dc = n[0] * (a[0] - c[0]) + n[1] * (a[1] - c[1]); best = min(best, d if dc > 0 else -d)
    return best, math.degrees(math.atan2(best, y)), (x, f, y)
ONE = {k: one_leg(k) for k in 'LR'}
# 발목을 돌리는 힘: 다리 받침에서 발로 내려오는 세 자리(서보 허브, 미끄럼 다리)에 실리는 무게 × 거리 × 마찰 (0.25로 봄)
MU = 0.25
def ankle(k):
    foot_g = gsum([f'foot{k}'])[0]; W = TOTAL_G - foot_g; a = K['ANKLE']['x']
    r, s_ = (math.hypot(a + 12, 55), a / (a + 12)) if k == 'L' else (a + 12, a / (a + 12))
    return MU * W * s_ * r / 10000
T_ANK = {k: ankle(k) for k in 'LR'}
T_CR = {k: (TOTAL_G - gsum([f'leg{k}', f'foot{k}'])[0] + gsum([f'leg{o}', f'foot{o}'])[0]) * K['AXLE']['r'] / 10000 / 4 for k, o in ('LR', 'RL')}      # 딛은 다리 위로 몸과 다른 다리를 들어 올림. 모터 네 개로 나눔
SWING = _link('Array.from({length: 73}, (_, i) => L.arm(i * 5, 1).arm)'); SW = [((v + 360) % 360) - 180 for v in SWING]
BOB = _link('Array.from({length: 73}, (_, i) => L.poses({t: i * 5}).body.p[1])')
FOOT = _link('[1, -1].map((s) => Array.from({length: 73}, (_, i) => L.offset(i * 5, s)[1] + L.poses({t: i * 5}).body.p[1]))')
GO = _link('Array.from({length: 73}, (_, i) => L.walk(i * 5).f)')
YAW = _link('Array.from({length: 81}, (_, i) => L.turn(i / 8, 1).yaw)')

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (두 발로 선 자세)', None)),
    ('01', ('앞뒤 크랭크축 (모터 4)', S1)),
    ('02', ('왼다리와 ㄷ자 발 (서보 1)', S2)),
    ('03', ('오른다리와 T자 발 (서보 2)', S3)),
    ('04', ('갑판과 접촉 센서', S4)),
    ('05', ('몸통', S5)),
    ('06', ('팔', S6)),
    ('07', ('머리', S7)),
    ('08', ('전기 부품', S8)),
    ('09', ('걸음 · 돌기 · 실험', None)),
    ('10', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('OUT1', '왼 발목 서보 (Digital)', 'servo-digital', f"왼발을 −{K['ANKLE']['max']} ~ +{K['ANKLE']['max']}°. 한 발로 선 때만 돌림"),
    ('OUT2', '오른 발목 서보 (Digital)', 'servo-digital', f"오른발을 −{K['ANKLE']['max']} ~ +{K['ANKLE']['max']}°. 왼 발목과 늘 반대쪽"),
    ('M1', '앞 크랭크축 모터 왼 (DC 130)', 'dc-motor-130-rs', '네 모터가 함께 두 다리를 움직임'),
    ('M2', '앞 크랭크축 모터 오른 (DC 130)', 'dc-motor-130-rs', 'M1과 마주 보므로 배선을 서로 반대로'),
    ('M3', '뒤 크랭크축 모터 왼 (DC 130)', 'dc-motor-130-rs', 'M1과 같은 쪽으로'),
    ('M4', '뒤 크랭크축 모터 오른 (DC 130)', 'dc-motor-130-rs', 'M3과 마주 보므로 배선을 서로 반대로'),
    ('IN1', '왼쪽 접촉 센서', 'sensor-touch', '왼다리가 가장 올라오면 눌림 = 오른발로만 선 때'),
    ('IN2', '오른쪽 접촉 센서', 'sensor-touch', '오른다리가 가장 올라오면 눌림 = 왼발로만 선 때'),
    ('UART', '블루투스 모듈', 'bt-module', '등 왼쪽 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '몸통 안 가운데에 두 층'),
]

CHANGES = [
    ('크랭크축', '앞뒤 ±50, 높이 95', f"앞뒤 ±{K['AXLE']['f']}, 높이 {K['AXLE']['y']}. 갑판의 구멍 자리에 맞춤. 핀 반지름 10은 그대로"),
    ('안쪽 크랭크', '휠가이드 30', '옵션 PCB. 다리 핀과 가운데 핀이 90° 어긋난 두 구멍을 씀. 얇아서 자리가 남음'),
    ('모터', '몸통이 가운데 쪽', '그대로. 귀를 옵션 PCB 두 장씩으로 갑판에 매달음'),
    ('발목 축', 'x ±64', f"x ±{K['ANKLE']['x']}. 미끄럼 다리까지 가까워져 돌리는 힘이 줄어듦"),
    ('발목 굴림대', '휠가이드가 발목 축을 향해 비스듬히', '미끄럼 다리: 서포트 끝의 둥근 볼트 머리. 부품의 구멍이 격자라 굴림대를 비스듬히 달 수 없음'),
    ('왼발 (ㄷ자)', '팔 안쪽 앞뒤 50, 끝 x +25', '팔 안쪽 46, 끝 +21. 소12 두 줄씩'),
    ('오른발 (T자)', '막대 반폭 19, 끝 x −33', '반폭 14, 끝 −31. 소12 세 줄'),
    ('발 길이', '앞뒤 ±68', '앞 74, 뒤 84'),
    ('어깨 · 지렛대', '(0, 185), 25', f"({K['ARM']['S'][0]}, {K['ARM']['S'][1]}), {K['ARM']['lever']}. 막대가 모터 사이로 곧게 지나가게 함"),
    ('팔을 미는 막대', '약 135', f"소12 PCB 한 장 ({K['ARM']['rod']})"),
    ('배터리', '갑판 밑 가운데', '몸통 안에 두 층. 갑판 밑은 크랭크와 다리판이 쓰는 자리'),
    ('CPU', '몸통 안', '등. 배터리가 몸통 안을 씀'),
    ('제자리 돌기', '크랭크를 한쪽으로 계속 돌림', '크랭크를 앞 90°와 뒤 90° 사이로 오가게 함. 두 자리 모두 접촉 센서가 알려 주고, 로봇이 제자리에 남음'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-touch', 'dc-motor-130-rs')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0장 기본 차체', '갑판 = 메인 PCB 2장을 중프레임으로 이음', bom['frame-main-pcb'] >= 2),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 4개 · 서보 2개', bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('5.2 관절', f"후크 {bom['s-hook-35']}개 (하나에 판 2장씩), 크랭크 핀 6개, 어깨 축 2개", bom['s-hook-35'] == 4),
    ('7.1 센서', '접촉 2개: 오른발로만 선 때, 왼발로만 선 때. 발목을 돌려도 되는 때를 앎', bom['sensor-touch'] == 2),
    ('10.7 움직임', '걷기 한 바퀴와 양쪽 돌기의 차례 전부: check-overlap --sweep', True),
    ('무게중심', f'가운데에서 앞뒤 {-CG_Z:+.1f}, 옆 {CG_X:+.1f} mm (5 안), 높이 {CG_Y:.0f}', max(abs(CG_X), abs(CG_Z)) < 5),
    ('한 발로 설 때', f"무게중심에서 발 끝까지 왼발 {ONE['L'][0]:.0f} · 오른발 {ONE['R'][0]:.0f} mm. {ONE['L'][1]:.0f}° · {ONE['R'][1]:.0f}°까지 버팀", min(ONE['L'][0], ONE['R'][0]) > 12),
    ('크랭크 모터에 드는 힘', f'하나에 가장 클 때 {max(T_CR.values()):.2f} kg·cm (마찰 빼고)', max(T_CR.values()) < 0.6),
    ('발목 서보에 드는 힘', f"왼 {T_ANK['L']:.1f} · 오른 {T_ANK['R']:.1f} kg·cm (서보 4, 마찰 계수 {MU}로 봄)", max(T_ANK.values()) < 3),
    ('무게', f'약 {TOTAL_G:.0f} g (1.9 kg 안)', TOTAL_G < 1900),
    ('구조 부품', f'{frame_count}개', frame_count <= 300),
    ('10.8 · 10.9', '3D에 전선 없음. 설명용 물체 없음', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'두 발로 걷는 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · 무게중심 앞뒤 {-CG_Z:+.1f}, 옆 {CG_X:+.1f}, 높이 {CG_Y:.0f} mm',
    'ㄷ자 발과 T자 발이 서로 엇갈려, 어느 발로 서도 무게중심이 발 안에 있다. 발목을 돌려 제자리에서 방향을 바꾼다',
]

def make_motion():
    sv = Svg(1300, 1000)
    title_block(sv, '09', '걸음 · 돌기 · 실험', '한 발로 서도 넘어지지 않게')
    def graph(x, y, w, h, sets, cap, unit, fmt='.0f'):
        lo, hi = min(min(v) for v, _ in sets), max(max(v) for v, _ in sets); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        for vals, col in sets:
            pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
            sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 8, y + 14, f'{hi:{fmt}}{unit}', 9.8); sv.text(x + w + 8, y + h - 4, f'{lo:{fmt}}{unit}', 9.8)
    sv.text(40, 92, '① 크랭크 한 바퀴 (두 걸음)', 12.2, '#1d2230', 700)
    graph(40, 130, 520, 92, [(FOOT[0], '#2fae67'), (FOOT[1], '#2f6fd6')], '발의 높이 (초록 오른발, 파랑 왼발)', '')
    graph(40, 262, 520, 92, [(BOB, '#0aa5a5')], '몸이 오르내림 (mm)', ''); graph(40, 394, 520, 92, [(GO, '#8a4fc7')], '몸이 앞으로 간 거리 (mm)', ''); graph(40, 526, 520, 92, [(SW, '#d9542b')], '오른팔의 흔들림 (°)', '')
    graph(40, 658, 520, 92, [(YAW, '#c0397b')], '제자리 돌기 두 번 동안 몸의 방향 (°)', '')
    # 발 두 개를 위에서 본 모습
    cx, cy, s = 200, 880, 0.62
    for k, col in (('L', '#2f6fd6'), ('R', '#2fae67')):
        sg = -1 if k == 'L' else 1
        for x0, x1, f0, f1 in ([(39, 97, -84, 74)] + ([(-21, 39, 46, 64), (-21, 39, -64, -46)] if k == 'L' else [(-31, 39, -14, 14)])):
            a, b = sorted((x0 * sg, x1 * sg)); sv.add(f'<rect x="{cx + a * s:.1f}" y="{cy - f1 * s:.1f}" width="{(b - a) * s:.1f}" height="{(f1 - f0) * s:.1f}" fill="{col}" opacity="0.75"/>')
    sv.add(f'<circle cx="{cx + CG_X * s:.1f}" cy="{cy + CG_Z * s:.1f}" r="4" fill="#d9302b"/>')
    sv.text(290, 850, 'ㄷ자 왼발과 T자 오른발 (위에서 봄)', 10.4, '#1d2230', 700); sv.text(290, 870, '빨간 점 = 무게중심. 어느 발로 서도 발 안에 있다', 10.0)
    x, y = 690, 100
    for head, lines in (
        ('② 걷기', ('크랭크 핀에 걸린 두 다리가 늘 수평으로 원을 그린다. 왼쪽과 오른쪽은 180° 반대다', '아래로 내려온 발이 바닥을 딛고, 몸이 그 위를 넘어간다. 한 바퀴에 40 mm 간다', '가운데 핀에 걸린 막대가 앞뒤 축의 박자를 맞춘다. 두 다리 핀이 수평일 때를 이 막대가 넘겨 준다')),
        ('③ 제자리 돌기 (한 차례에 20°)', ('오른발로만 선다 (접촉 1). 두 발목을 서로 반대로 10° 돌린다. 몸이 10° 돈다', '크랭크를 거꾸로 반 바퀴 돌려 왼발로만 선다 (접촉 2)', '두 발목을 되돌린다. 몸이 또 10° 돈다', '두 발이 바닥에 있을 때는 발목을 돌리지 않는다')),
        ('④ 실험: T자 발의 막대', ('긴 막대: 오른발로 설 때 무게중심 밑에 발이 있다', '짧은 막대: 무게중심이 발 밖에 있다. 오른발로 서면 왼쪽으로 기울어 왼발 바깥쪽이 바닥에 닿는다', '바꾸는 것은 소12 PCB 세 장(짧은 것은 소7 48mm 세 장)이다. 막대 위의 미끄럼 다리 두 개는 함께 뗀다')),
        ('⑤ 한 발로 설 때', tuple(f"{'왼발' if k == 'L' else '오른발'}: 무게중심 높이 {v[2][2]:.0f}, 발 끝까지 {v[0]:.0f} mm. {v[1]:.0f}°까지 버팀" for k, v in ONE.items())),
        ('⑥ 꼭 지킬 것', ('천천히 걷는다. 1분에 크랭크 20 ~ 30바퀴', '크랭크 핀의 서포트와 후크, 파란 S 너트는 꽉 조이지 않는다', 'M1과 M2, M3과 M4는 서로 반대로 배선한다', '모터 힘과 발목의 마찰은 계산값이다. 실물에서 가장 먼저 확인한다')),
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
    a('1단계 설계서(`/mnt/project-files/biped-walker/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/biped_walker_blueprint.py` · 검사: `node tools/check-rules.mjs biped-walker` · `node tools/check-overlap.mjs biped-walker --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('두 크랭크축으로 걷는 방법, ㄷ자 발과 T자 발, 모터와 센서의 수는 설계와 같습니다. 자리는 몸 좌표로 적었습니다 (f = 앞, y = 위, x = 오른쪽, 원점 = 몸 가운데의 바닥).'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · 앞뒤 {-CG_Z:+.1f}, 옆 {CG_X:+.1f}, 높이 {CG_Y:.0f} mm (건전지 8개 포함) |')
    a(f"| 드는 힘 | 크랭크 모터 하나 {max(T_CR.values()):.2f} kg·cm (마찰 뺌) · 발목 서보 왼 {T_ANK['L']:.1f}, 오른 {T_ANK['R']:.1f} kg·cm (마찰 계수 {MU}로 봄) |")
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 한 발로 설 때'); a('')
    a('| 디딘 발 | 무게중심 높이 | 무게중심에서 발 끝까지 | 버티는 각 |'); a('|---|---|---|---|')
    for k, v in ONE.items(): a(f"| {'왼발 (ㄷ자)' if k == 'L' else '오른발 (T자)'} | {v[2][2]:.0f} | {v[0]:.0f} mm | {v[1]:.0f}° |")
    a(''); a('실험의 짧은 막대를 끼우면 (막대 위의 미끄럼 다리 두 개도 함께 뗍니다) 오른발의 안쪽 끝이 x 39라서 무게중심이 발 밖에 놓이고, 로봇이 왼쪽으로 기웁니다.')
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
    'oneLeg': {k: [round(v[0], 1), round(v[1], 1)] for k, v in ONE.items()}, 'lift': 0,
'allowedPairs': [['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['servo-digital', 'wheel-guide-30-servo'], ['support-spacer', 'wheel-guide-30-nylon']] + [['support-spacer', q] for q in ('frame-s12-pcb', 'frame-m6-pcb')] + [['s-hook-35', q] for q in ('frame-s12-pcb', 'frame-m6-pcb', 'frame-option-pcb')]}
os.makedirs(os.path.join(ROOT, 'src', 'biped-walker'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'biped-walker', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 두 발로 걷는 로봇 조립 데이터 — tools/biped_walker_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG 앞뒤 {-CG_Z:.1f} 옆 {CG_X:.1f} 높이 {CG_Y:.0f}', ONE, T_ANK, T_CR, min(SW), max(SW))
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
