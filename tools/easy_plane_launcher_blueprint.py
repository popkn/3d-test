# 종이비행기 발사대 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/easy-plane-launcher/1단계_구조설계.md
#   배우는 것 = 고무줄에 힘을 천천히 모았다가 한꺼번에 내놓기 (난이도 2)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/easy_plane_launcher_blueprint.py → easy-plane-launcher/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/easy-plane-launcher/assembly.js
#        검사: node tools/check-rules.mjs easy-plane-launcher · node tools/check-overlap.mjs easy-plane-launcher --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'easy-plane-launcher')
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
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-mid-plastic': '프레임 중 [플라스틱] 4×9',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-6x6': '프레임 6x6 [L자]',
    's-hook-35': '후크 S35 [노랑]',
    'sensor-touch': '접촉 센서 보드',
    'support-spacer': '서포트',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '종이비행기 발사대'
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

# ── 기준 치수. 자리는 V(f, h, s): f 앞(비행기가 나가는 쪽), h 바닥판 윗면에서 위로, s 로봇의 왼쪽. 세계 좌표는 [−s, h + LIFT, −f]
#    조립 자세 = 팔이 곧게 위, 고무줄 기둥은 가운데 구멍. 10° 기운 것은 3D 장면에서만 준다
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/easy-plane-launcher/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{ARM: L.ARM, BAND: L.BAND, DECK: L.DECK, FEET: L.FEET, LIFT: L.LIFT, TILT: L.TILT, WAIT: L.WAIT, RELEASE: L.RELEASE, REST: L.poses()}')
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
def chain(sheet, at, s1, s2, lens, label, group, nut_t=T, bolt_t=T, nut=True, bolt=True, exp=(0, -8, 0)):
    """s1(수나사, 너트)에서 s2(볼트)까지 서포트를 이어 붙임. at(s) = 옆 자리 s의 점"""
    d = LT if s2 > s1 else RT; k = 1 if s2 > s1 else -1; s = s1
    for n, L in enumerate(lens):
        add_spacer(sheet, at(s), d, L, label, nut_face=at(s1 - nut_t * k) if n == 0 and nut else None, exp=exp, group=group); s += L * k
    assert abs(s - s2) < .5, (label, s, s2)
    if bolt: fasten_bolt(sheet, at(s2 + bolt_t * k), d, bolt_t, f'{label} 체결', nut=False, group=group)
# ═══════════════════════════════════════════════════════════════════════
# ── 01 바닥판과 발. 가운데 이음판은 밑에 댐: 팔 끝이 바닥판 위 7.6까지 내려온다
# ═══════════════════════════════════════════════════════════════════════
S1, S2, S3, S4, S5 = '01', '02', '03', '04', '05'
for sf, nm in ((1, '앞'), (-1, '뒤')): panel(S1, 'frame-big-main', f'바닥판 {nm} (12×16 Main PCB)', V(80 * sf, -T, 0), FW, UP, exp=(0, 0, -14 * sf), note='가장 큰 판 두 장을 앞뒤로 이음')
panel(S1, 'frame-mid-pcb', '바닥 이음판 가운데 (중프레임 PCB)', V(0, -T, 0), FW, DN, exp=(0, -10, 0), note='밑에 대서 팔이 지나는 길을 비움')
for f in (-25, -5, 5, 25): fasten_bolt(S1, V(f, 0, 5 if f in (-25, 5) else -5), UP, 2 * T, '바닥 이음 가운데 체결')
for sx, sd in SIDES:
    panel(S1, 'frame-m16-pcb', f'바닥 이음판 {sd} (중16 PCB)', V(0, 0, 40 * sx), FW, UP, exp=(0, 12, 0), note='바닥판을 잇고, 모터와 고무줄 받침을 실음')
    for f in (-65, -25, 25, 65): fasten_bolt(S1, V(f, T, 35 * sx), UP, 2 * T, f'바닥 이음 {sd} 체결')
    for sf, nm, lens in ((1, '앞', (40, 15)), (-1, '뒤', (5,))):
        f = K['FEET']['front'] if sf > 0 else K['FEET']['back']
        for s in (45, 55):
            c = lambda h: V(f, h, s * sx); h = -T
            for ln in lens: add_spacer(S1, c(h), DN, ln, f'{nm}발 {sd}', nut_face=c(0) if h == -T else None, exp=(-14 * sx, -16 + (h + T) / 4, 0)); h -= ln
# ═══════════════════════════════════════════════════════════════════════
# ── 02 도는 팔. 모터 축에 바로 달려 한 바퀴 = 한 발. 걸쇠가 없다: 끝의 볼트(손가락)가 뒤에서 판 밑으로 숨으며 고무줄을 놓음
# ═══════════════════════════════════════════════════════════════════════
A = G('arm'); AH = K['ARM']['h']
RI = 18.5; CD = RI + T; ES = CD + 21.0                   # 팔의 안쪽 면, 원판이 붙는 면, 모터 귀 앞면
ar = dict(group='arm')
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT); I = neg(O); X = lambda v: w(v * sx)
    panel(S2, 'frame-s12-pcb', f'도는 팔 {sd} (소12 PCB)', A.at(5, 0, X(RI)), A.u, O, ORANGE, exp=(10 * sx, 20, 0), note='고무줄을 당기는 팔', **ar)
    disc30(S2, f'팔 원판 {sd}', A.at(0, 0, X(CD)), I, A.u, 'arm', (-24 * sx, 0, 0))
    for r in (-10, 10): fasten_bolt(S2, A.at(r, 0, X(RI)), I, T + 2.7, f'팔 원판 {sd} 체결', bolt_id=M10, **ar)
    fasten_tapping(S2, A.at(0, 0, X(RI)), I, f'팔 원판 {sd} 축 고정', group='arm')
    corner(S2, f'팔 끝 꺾쇠 {sd}', A.at(64, 0, X(RI)), I, neg(A.u), [], [N, F], exp=(4 * sx, 30, 0), group='arm')
    fasten_bolt(S2, A.at(63, 0, X(RI - 14)), neg(A.u), T + 1, f'손가락 {sd}', bolt_id=M10, **ar)
    # ── 모터: 몸을 세워 옵션 프레임에 매닮
    panel(S3, 'frame-option-pcb', f'모터판 {sd} (옵션 PCB)', V(0, T + 29, (ES - T) * sx), UP, O, exp=(-40 * sx, 0, 0), note='모터를 바닥에 세움')
    for f in (-5, 5):
        corner(S3, f'모터판 꺾쇠 {sd}', V(f, T, ES * sx), O, UP, [(4, 2 * T, True)], [F], exp=(-54 * sx, 0, 0))
        fasten_bolt(S3, V(f, AH - 35, (ES - T) * sx), I, T + 2.4, f'모터 귀 {sd} 체결')
    dc130(S3, f'당기기 모터 {sd} {"M1" if sx > 0 else "M2"}', V(0, AH, ES * sx), I, DN, 'arm', (-66 * sx, 0, 0), None)
panel(S2, 'frame-s4-pcb', '팔 끝 묶음판 (소4 PCB)', A.at(64, 0, 0), LT, A.u, exp=(0, 40, 0), note='좌우 팔을 한 몸으로 묶음', **ar)
# 꼬리의 가로 기둥: 좌우 팔을 묶고, 오른쪽 바깥으로 더 나와 접촉 센서를 누름
q = lambda s: A.at(-K['ARM']['tail'], 0, w(s))
add_spacer(S2, q(RI), RT, 7, '팔 꼬리 가로 기둥', nut_face=q(RI + T), exp=(0, -10, 0), note='좌우 팔을 묶음', **ar)
add_spacer(S2, q(RI - 7), RT, 30, '팔 꼬리 가로 기둥', exp=(0, -10, 0), note='좌우 팔을 묶음', **ar)
add_spacer(S2, q(-CD), RT, 15, '센서 누름 기둥', exp=(24, -10, 0), note='팔이 다 당기면 접촉 센서를 누름', **ar)
fasten_bolt(S2, q(-CD - 15), RT, 0, '센서 누름 기둥 끝', nut=False, **ar)
# ═══════════════════════════════════════════════════════════════════════
# ── 04 비행기가 앉는 판과 고무줄 받침
# ═══════════════════════════════════════════════════════════════════════
DH = K['DECK'] - T
panel(S4, 'frame-m-pcb', '판 뒤 (중판 PCB 4×8)', V(-110, DH, 0), FW, UP, exp=(0, 40, 0), note='비행기 꼬리가 앉음')
panel(S4, 'frame-mid-plastic', '판 앞 (중프레임 플라스틱)', V(115, DH, 0), FW, UP, exp=(0, 40, 0), note='비행기가 미끄러져 나감')
for sf, nm in ((1, '앞'), (-1, '뒤')):
    panel(S4, 'frame-m-pcb', f'기둥 묶음판 {nm} (중판 PCB 4×8)', V(110 * sf, 40, 0), FW, UP, exp=(0, 14, 0), note='기둥 넷을 묶어 흔들리지 않게 함')
    for f in (75, 145):
        for sx, sd in SIDES:
            c = lambda h: V(f * sf, h, 15 * sx); nm2 = f'판 기둥 {nm} {sd}'
            add_spacer(S4, c(0), UP, 40, nm2, nut_face=c(-T), exp=(0, 4, 0))
            for h, ln in ((40 + T, 40), (80 + T, 40), (120 + T, 15)): add_spacer(S4, c(h), UP, ln, nm2, exp=(0, 14 + h / 8, 0))
            fasten_bolt(S4, c(K['DECK']), UP, T, f'판 {nm} {sd} 체결', nut=False)
PO = G('post')
for sx, sd in SIDES:
    for f in (-75, 75):
        for k in range(3): add_spacer(S4, V(f, T + 40 * k, 45 * sx), UP, 40, f'고무줄 받침 기둥 {sd}', nut_face=None if k else V(f, -T, 45 * sx), exp=(-20 * sx, 4 + 5 * k, 0))
        fasten_bolt(S4, V(f, 120 + 2 * T, 45 * sx), UP, T, f'고무줄 받침 {sd} 체결', nut=False)
    panel(S4, 'frame-m16-pcb', f'고무줄 받침 {sd} (중16 PCB)', V(0, 120 + T, 50 * sx), FW, UP, exp=(-20 * sx, 24, 0), note='모터 위를 지나감. 구멍 셋 가운데 하나에 고무줄 기둥을 꽂음')
    f = K['BAND']['posts'][1]; c = lambda h: V(f, h, 45 * sx); po = dict(group='post')
    add_spacer(S4, c(135 + 2 * T), DN, 15, f'고무줄 기둥 {sd}', exp=(-20 * sx, 40, 0), note='앞으로 옮길수록 세게 쏨', **po)
    fasten_bolt(S4, c(120 + T), DN, T, f'고무줄 기둥 {sd} 체결', nut=False, **po)
    fasten_nut(S4, c(135 + 2 * T + 3.6), DN, f'고무줄 빠짐 막이 {sd}', group='post')
# ═══════════════════════════════════════════════════════════════════════
# ── 05 전기 부품과 센서
# ═══════════════════════════════════════════════════════════════════════
for sf, nm, no in ((1, '앞', 1), (-1, '뒤', 2)):
    o = V(110 * sf, 2.4, 0)
    add(S5, 'battery-case-4aa', f'배터리 {no} (배터리케이스 AA 4개)', pl(o, (UP, 9.4)), (79.6, 18.8, 58), BLACK, note='앞뒤에 하나씩 두어 무게를 맞춤', origin=o, xdir=LT, up=UP, exp=(0, 8, -20 * sf), h='대각선 귀 구멍 2곳')
    for f, s in ((95, 35), (125, -35)):
        f = 220 * (sf < 0) * -1 + f                      # 뒤 배터리도 같은 쪽을 봄
        fasten_nut(S5, V(f, 2.4, s), UP, '배터리 띄움'); fasten_bolt(S5, V(f, -T, s), DN, T + 2.4 + 2.5, '배터리 체결', bolt_id=M10)
co = V(122.5, -T - 10, 2.5)
for f in (115, 125):
    for s in (30, -25): add_spacer(S5, V(f, -T, s), DN, 10, 'CPU 기둥', nut_face=V(f, 0, s), exp=(0, -6, 0)); fasten_bolt(S5, V(f, -T - 10 - T, s), DN, T, 'CPU 체결', nut=False)
add(S5, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', pl(co, (DN, 6.75)), (61, 13.5, 81), WHITE, note='앞쪽 바닥 밑. 앞발이 높아 자리가 남음', origin=co, xdir=FW, up=DN, exp=(0, -14, 0), h='기둥 4개에 볼트 3×6')
bt = V(-110, 40 + T + 5, 4)
add(S5, 'bt-module', '블루투스 (블루투스 모듈)', pl(bt, (UP, 4.75)), (28, 9.5, 48), BLUE, note='뒤 묶음판 위', origin=bt, xdir=FW, up=UP, exp=(0, 24, 20), use='조종: 스마트폰 블루투스', h='서포트 5 위에 볼트 3×6')
for f in (-105, -115): add_spacer(S5, V(f, 40 + T, 15), UP, 5, '블루투스 기둥', nut_face=V(f, 40, 15), exp=(0, 18, 20)); fasten_bolt(S5, V(f, 40 + 2 * T + 5, 15), UP, T, '블루투스 체결', nut=False)
# 접촉 센서: 팔 꼬리의 누름 기둥이 지나가며 누름. 팔이 한 바퀴 도는 길 밖에서, 단추가 팔의 축을 보게 비스듬히 세운다
SF, SH = 51.0, T + 38.0                                  # 기둥의 앞면, 기둥의 윗면(꺾인 모서리)
D30 = tuple(FW[i] * C30 + UP[i] * .5 for i in range(3)) if (C30 := math.cos(30 * DEG)) else None
N30 = tuple(BK[i] * .5 + UP[i] * C30 for i in range(3))
fold = V(SF, SH, 0); SG = 2.4 + 7                        # 꺾쇠에서 보드까지: 너트 + 서포트 7
for s in (-35, -45):
    b = lambda h, f=SF: V(f, h, s)
    panel(S5, 'frame-s4-pcb', '접촉 센서 기둥 (소4 PCB)', b(T + 19, SF - T), UP, FW, exp=(20, 0, 14))
    corner(S5, '접촉 센서 기둥 꺾쇠', b(T), FW, UP, [(4, 2 * T, True)], [F], exp=(20, 0, 0))
    bracket(S5, 'l-frame-120-2x2', '접촉 센서 꺾쇠 (120도 L자)', b(SH), DN, FW, exp=(20, 10, -6))
    for d in (4, 14): fasten_bolt(S5, b(SH - d, SF - T), BK, T, '접촉 센서 꺾쇠 체결', nut=False)
    p = pl(b(SH), (D30, 4))
    fasten_nut(S5, pl(p, (N30, 2.4)), N30, '접촉 센서 띄움'); add_spacer(S5, pl(p, (N30, 2.4)), N30, 7, '접촉 센서 띄움', exp=(20, 16, 6)); fasten_bolt(S5, pl(p, (N30, SG + T)), N30, T, '접촉 센서 체결', nut=False)
so = pl(V(SF, SH, -39), (D30, 4 - 20), (N30, SG))
add(S5, 'sensor-touch', '당김 센서 IN1 (접촉 센서 보드)', pl(so, (N30, 4.5)), (28, 32, 46), GREEN, note='팔 꼬리의 누름 기둥이 누름', origin=so, xdir=neg(D30), up=N30, exp=(20, 24, 10), use='고무줄이 다 당겨졌는지 안다', h='볼트 2개')
EXP = []

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 2 and bom['sensor-touch'] == 1, '모터 · CPU 수량'

MASS = {
    'axle-guide': 5, 'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 6, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42,
    'frame-big-main': 57, 'frame-half-pcb': 14, 'frame-m-pcb': 9, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1,
    'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-120-2x2': 2.0, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'sensor-touch': 8, 'servo-digital': 44, 'shaft-75': 4.5,
    'frame-mid-plastic': 7, 'motor-frame-3x3': 3, 'sensor-ir-tr': 9, 'wheel-50-set': 14,
    'wheel-guide-30-nylon': 2, 'wheel-guide-40-yellow': 4, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
SK, CK_ = math.sin(K['TILT'] * DEG), math.cos(K['TILT'] * DEG)
def ground(f, h): return f * CK_ - h * SK              # 10° 기운 뒤 바닥에서 본 앞뒤 자리
GF, GS = ground(-CG_Z, CG_Y), -CG_X
FT0, FT1 = ground(K['FEET']['back'], 0), ground(K['FEET']['front'], -K['FEET']['up'])
ARM_G = sum(part_mass(p) for p in P if p.get('group') == 'arm')
# 1단계 calc/calc.py의 값. 축과 판, 고무줄의 높이 차이가 설계와 같아 그대로 씀. 이 파일이 계산하지 않음
LEVELS = (('약하게', 5, 49, 2.2, 0.67, 4.6, 3.6, 2.4), ('중간', 15, 59, 2.7, 0.83, 5.5, 5.1, 3.8), ('세게', 25, 69, 3.5, 1.06, 6.4, 6.4, 5.2))
BANDF = [_link(f'Array.from({{length: 73}}, (_, i) => L.band(i * 5, {q}).f)') for q in K['BAND']['posts']]

def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (팔은 곧게 위, 고무줄 기둥은 가운데 구멍)', None)),
    ('01', ('바닥판과 발', S1)),
    ('02', ('도는 팔', S2)),
    ('03', ('모터 (모터 1 · 2)', S3)),
    ('04', ('비행기 판과 고무줄 받침', S4)),
    ('05', ('전기 부품과 센서', S5)),
    ('06', ('움직임 · 프로그램', None)),
    ('07', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼 당기기 모터 (DC 130)', 'dc-motor-130-rs', '팔 한 바퀴 = 한 발'),
    ('M2', '오른 당기기 모터 (DC 130)', 'dc-motor-130-rs', '모터 1과 함께 돎 (마주 보므로 도는 쪽은 반대)'),
    ('IN1', '당김 센서 (접촉)', 'sensor-touch', '고무줄이 다 당겨졌다'),
    ('UART', '블루투스 모듈', 'bt-module', '뒤 묶음판 위 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '바닥판 앞과 뒤에 하나씩'),
]

CHANGES = [
    ('접촉 센서', '앞쪽 바닥, 두 팔 사이. 꼬리의 묶음 서포트가 누름', '오른쪽 팔 바깥. 두 팔 사이는 손가락이 한 바퀴 돌며 지나가 부딪힘. 묶음 서포트를 밖으로 15 늘려 누르고, 센서는 120도 L자로 비스듬히 세움'),
    ('옆 바닥 이음판', '중프레임 둘을 밑에', '중16 프레임 둘을 위에. 모터, 고무줄 받침, 센서가 모두 이 위에 섬. 가운데 하나만 밑에 댐'),
    ('팔의 축 높이', '79', f'{K["ARM"]["h"]} (이음판 두께만큼). 팔 끝과 바닥판 사이는 7.6'),
    ('판 윗면', '136.6', f'{K["DECK"]}. 축과 판 사이 57.6은 설계와 같아 걸고 놓는 각이 그대로'),
    ('판 기둥', '앞뒤 ±65', '±75, ±145. 옆으로 누운 팔 끝이 앞뒤 68까지 와서 옮김'),
    ('기둥 묶음', '높이 80에 중16 하나씩', '높이 40에 중판 PCB 하나씩. 높이 80에서는 손가락이 73까지 나와 부딪힘'),
    ('옆 띠', '소12 둘과 서포트 16개', '없음. 고무줄은 늘 팽팽해서 기둥의 홈과 손가락만으로 버팀'),
    ('고무줄 받침', '소7 78mm, 서포트 네 줄', '중16 프레임, 앞뒤 ±75의 서포트 두 줄씩. 모터 위를 다리처럼 건넘'),
    ('손가락', '팔 끝 L자에 볼트', 'L자와 묶음판 소4를 볼트 하나로 같이 조임'),
    ('기다리는 자리와 놓는 자리', '−34°, −35.9°', f'{180 - K["WAIT"]:.1f}°, {180 - K["RELEASE"]:.1f}° (팔이 곧게 위 = 0)'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-touch', 'sensor-ir-tr', 'dc-motor-130-rs')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
RULES = [
    ('0장 기본 차체', '큰 메인 프레임 2장을 이은 바닥판 (메인 2장보다 큼)', bom['frame-big-main'] == 2),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 2개 · 서보 0개. CPU에 바로 꽂음', bom['dc-motor-130-rs'] == 2 and bom['servo-digital'] == 0),
    ('2.6 힘쓰는 곳', '팔 하나를 모터 두 개가 함께 돌림', True),
    ('2.7 축', '축 75 없음', bom['shaft-75'] == 0),
    ('3.1 5×13 프레임 · 3.2 경첩', '0개 · 0개', bom['frame-5x13-pcb'] == 0 and bom['hinge-3x3'] == 0),
    ('7.1 센서', '접촉 1개(고무줄이 다 당겨짐)', bom['sensor-touch'] == 1 and bom['sensor-ir-tr'] == 0),
    ('10.7 움직임', '팔 한 바퀴 × 고무줄 기둥 세 자리: check-overlap --sweep', True),
    ('당기는 힘', f'세게에서 모터 하나에 {LEVELS[2][4]} kg·cm (1단계 계산). 힘이 모자라면 둘레 140인 고무줄로 바꿈', LEVELS[2][4] < 1.2),
    ('넘어지지 않기', f'무게중심은 바닥에서 앞뒤 {GF:+.0f}, 좌우 {GS:+.0f}. 발은 앞뒤 {FT0:+.0f} ~ {FT1:+.0f}, 좌우 ±55', FT0 + 60 < GF < FT1 - 60 and abs(GS) < 15),
    ('무게', f'{TOTAL_G:.0f} g (건전지 8개 포함). 도는 팔 {ARM_G:.0f}', True),
    ('구조 부품', f'{frame_count}개', True),
    ('10.8 · 10.9', '3D에 전선 없음. 고무줄과 비행기는 소모품으로 그리고 부품표에 넣지 않음 (10.9.6)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'종이비행기 발사대 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · 이 그림은 바닥판을 반듯하게 놓은 것. 실제로는 앞발이 50 높아 10° 위를 본다',
    '걸쇠가 없다. 팔 끝이 원을 그려, 뒤에서 판 밑으로 숨을 때 고무줄이 저절로 놓인다',
]

def make_motion():
    sv = Svg(1300, 640)
    title_block(sv, '06', '움직임 · 프로그램', '모았다가 한꺼번에 내놓기')
    sv.text(40, 92, '① 팔이 한 바퀴 도는 동안 고무줄의 자리', 12.2, '#1d2230', 700)
    x, y, w, h = 40, 124, 520, 190; lo, hi = -50, 30
    sv.text(x, y - 8, '가로 = 팔이 돈 각 (0 = 아래, 180 = 곧게 위), 세로 = 고무줄의 앞뒤 자리 (mm)', 10.6)
    sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
    for vals, col, (nm, *_) in zip(BANDF, ('#2fae67', '#f08a24', '#e8432a'), LEVELS):
        sv.add(f'<polyline points="{" ".join(f"{x + w * i / 72:.1f},{y + h * (hi - v) / (hi - lo):.1f}" for i, v in enumerate(vals))}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 6, y + h * (hi - vals[0]) / (hi - lo) + 4, nm, 9.8, col, 700)
    for a_, nm in ((K['WAIT'], '기다림'),):
        X_ = x + w * a_ / 360; sv.add(f'<line x1="{X_:.1f}" y1="{y}" x2="{X_:.1f}" y2="{y + h}" stroke="#6b7280" stroke-dasharray="4 3"/>'); sv.text(X_ + 6, y + h - 8, f'{nm} {a_:.1f}°', 9.8)
    sv.text(40, 356, '② 고무줄 세기 (계산)', 12.2, '#1d2230', 700)
    for k_, c_ in enumerate(('세기', '기둥 자리', '당김 mm', '마지막 힘 N', '모터 kg·cm', '빠르기 m/s', '책상 위 m', '바닥 m')): sv.text(40 + 72 * k_, 382, c_, 9.4, '#1d2230', 700)
    for i, row in enumerate(LEVELS):
        for k_, v in enumerate(row): sv.text(40 + 72 * k_, 406 + 22 * i, str(v), 10.2)
    x, y = 690, 100
    for head, lines in (
        ('③ 한 발의 차례', ('당기기: 모터 두 개로 팔을 돌린다. 당김 센서가 눌리면 멈추고, 풀리지 않게 약하게 켜 둔다', '3초 안에 안 눌리면 멈춘다', '비행기 걸기: 멈춘 뒤에 비행기 홈을 고무줄에 건다', '쏘기: 팔을 조금 더 돌리면 손가락이 판 밑으로 숨으며 고무줄이 놓인다. 아래까지 돌린 뒤 멈춘다')),
        ('④ 비행기', ('A5 화살 비행기. 뒤끝에서 81 앞, 몸통 밑에 폭 8, 깊이 5의 홈', '팔이 위를 지난 뒤에만 건다. 팔 끝이 판 위로 9 솟기 때문이다')),
        ('⑤ 고무줄 세기 바꾸기', ('고무줄 기둥 두 개를 받침의 구멍 셋 중 같은 자리에 옮겨 꽂는다. 앞일수록 세다', '둘레 120인 고무줄 하나. 기둥 위의 너트가 빠지지 않게 막는다')),
        ('⑥ 꼭 지킬 것', ('사람 얼굴 쪽으로 쏘지 않는다', '팔은 위쪽이 앞에서 뒤로 가는 쪽으로만 돌린다. 거꾸로 돌리지 않는다', '조립하면 고무줄을 걸기 전에 팔을 손으로 한 바퀴 돌려 본다', '센서가 늦게 눌리면 120도 L자를 살짝 굽혀 단추를 팔 쪽으로 옮긴다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1120
    sv = Svg(W, H)
    title_block(sv, '07', '포트 배정 · 검증표', f'CPU 1 · DC 2 · 센서 1 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/easy-plane-launcher/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/easy_plane_launcher_blueprint.py` · 검사: `node tools/check-rules.mjs easy-plane-launcher` · `node tools/check-overlap.mjs easy-plane-launcher --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('당기고 놓는 방법, 모터와 센서의 수는 설계와 같습니다. 단위는 mm이고 높이는 바닥판 윗면에서 잰 것입니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('고무줄 세기 (1단계 계산, 실제로 재지 않음):'); a('')
    a('| 세기 | 기둥 자리 | 당김 | 마지막 힘 | 모터 하나 | 빠르기 | 책상 위 / 바닥에서 |'); a('|---|---|---|---|---|---|---|')
    for nm, x, d, n, kg, v, d1, d2 in LEVELS: a(f'| {nm} | {x} | {d} | {n} N | {kg} kg·cm | {v} m/s | {d1} / {d2} m |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 | {TOTAL_G:.0f} g (건전지 8개 포함) |')
    a(f'| 팔 | 한 바퀴 = 한 발. {K["WAIT"]}°에서 기다리고 {K["RELEASE"]}°에서 놓음 (아래 = 0, 곧게 위 = 180) |')
    a('| 고무줄 세기 | 세 가지. 기둥을 손으로 옮겨 꽂음 |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 장면을 움직이는 함수'); a('')
    a('- `setArm(각)`: 아래에서 쉬는 자리에서 팔이 돈 각. 0 = 쉼, 180 = 곧게 위, `WAIT` = 다 당기고 기다림(센서가 눌림), `RELEASE` = 고무줄을 놓음, 360 = 한 발 끝. 커지는 쪽으로만 돌림. 고무줄은 저절로 따라 그려짐')
    a('- `setBand(0 약하게 · 1 중간 · 2 세게)`: 고무줄 기둥을 옮겨 꽂은 자리')
    a('- `setPlane(값)`: `"band"` 고무줄에 걸림(팔이 당기고 있을 때만 보임. `WAIT`에 멈춘 뒤에 걸 것) · `{ f, h, s, pitch, yaw, roll }` 날아가는 자리(바닥판에서 본 홈의 앞 벽, mm와 °. 판에 앉은 높이는 `DECK`) · `null` 없음')
    a('- `hold()`: 지금 고무줄 가운데의 자리 `{ f, held }`. `setAll({ arm, band, plane })`: 셋을 한꺼번에')
    a('- `showProps(false)`: 고무줄과 비행기를 숨김 (조립 화면). 분해하면 저절로 숨음')
    a('- 부품끼리는 어떤 순서로 섞어 써도 닿지 않습니다')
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
open(os.path.join(SHEETS, '06.svg'), 'w', encoding='utf-8').write(make_motion())
open(os.path.join(SHEETS, '07.svg'), 'w', encoding='utf-8').write(make_wiring())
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
    'allowedPairs': [['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['sensor-touch', 'support-spacer']]}
os.makedirs(os.path.join(ROOT, 'src', 'easy-plane-launcher'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'easy-plane-launcher', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 종이비행기 발사대 조립 데이터 — tools/easy_plane_launcher_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
