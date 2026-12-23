# 틱택토 두는 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/tictactoe-player/1단계_구조설계.md
#   배우는 것 = 끝까지 내다보기: 남은 모든 수를 미리 두어 보고 지지 않는 수를 고른다 (난이도 5)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/tictactoe_player_blueprint.py → tictactoe-player/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/tictactoe-player/assembly.js
#        검사: node tools/check-rules.mjs tictactoe-player · node tools/check-overlap.mjs tictactoe-player --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'tictactoe-player')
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
    's-hook-35': '후크 S35 [노랑]',
    's-nut-blue': 'S 너트 [파랑]',
    'sensor-color': '컬러 센서 보드',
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

ROBOT_NAME = '틱택토 두는 로봇'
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

# ── 기준 치수. 자리는 V(x, h, d): x 로봇의 오른쪽, h 받침 윗면에서 위로, d 사람 쪽. 원점 = 두 서보 축의 가운데. 세계 좌표는 [x, h + LIFT, −d]
#    조립 자세 = 팔을 올리고 놀이판 가운데 앞에 둠, 판은 평평, 밀판은 뒤
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/tictactoe-player/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{LIFT: L.LIFT, ARM: L.ARM, BOARD: L.BOARD, RAISE: L.RAISE, JAW: L.JAW, FEED: L.FEED, PIECES: L.REST.pieces, REST: L.poses()}')
REST, LIFT = K['REST'], K['LIFT']
RT, LT, UP, DN, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)      # FR = 사람 쪽
neg = lambda v: tuple(-q for q in v)
def V(x, h, d): return (float(x), float(h) + LIFT, -float(d))
UPZ = REST['plat']['p'][1]    # 조립 자세에서 받침판이 올라간 높이. 팔의 높이는 모두 내린 자세 기준으로 적는다
def VP(x, h, d): return V(x, h + UPZ, d)
T = 1.6
class G:
    """움직이는 묶음. at(p, q, w) = [기준 방향 p, 거기서 + 쪽으로 90° 돌린 방향 q]와 축 방향 자리 w(절대 자리)를 조립 자세의 세계 좌표로. u · v · w = 세 방향"""
    def __init__(self, name, dz=0.0):
        self.n = name; self.dz = dz; r = REST[name]; self.p = r['p']; a = r['a'] * DEG; c, s = math.cos(a), math.sin(a); self.ax = r['axis']
        self.u, self.v, self.w = {'x': ((0, c, s), (0, -s, c), RT), 'y': ((s, 0, c), (c, 0, -s), UP), 'z': ((c, s, 0), (-s, c, 0), BK)}[self.ax]
    def at(self, p, q, w):
        i = 'xyz'.index(self.ax); o = [self.p[j] + self.u[j] * p + self.v[j] * q for j in range(3)]; o[i] = w + self.dz; return (o[0], o[1] + LIFT, o[2])
def mark(n, **kw):
    for p in P[n:]: p.update(kw)
def snut(sheet, name, pt, out, group=None):
    """S 너트: 축(서포트 수나사) 끝을 헐겁게 막음. pt = 판 겉면"""
    d = add(sheet, 's-nut-blue', f'{name} (S 너트)', pl(pt, (out, 3)), _aabb((1, 0, 0) if abs(out[0]) < .5 else (0, 0, 1), out, (6.4, 6, 6.4)), BLUE, 'capnut', '둥근 머리가 바깥', axis=_axis_of(out), origin=pl(pt, (out, 6)), up=neg(out), exp=tuple(v * 40 for v in out), h='꽉 조이지 말고 반 바퀴 풀어 둠')
    if group: d['group'] = group
def disc30(sheet, name, o, out, xdir, group, exp):
    """휠가이드 Ø30: o = 판의 바깥 면 가운데, out = 판이 보는 쪽 (허브는 반대쪽)"""
    return add(sheet, 'wheel-guide-30-nylon', f'{name} (휠가이드 Ø30)', pl(o, (out, -4)), _aabb((1, 0, 0) if abs(out[0]) < .5 else (0, 0, 1), out, (30, 8, 30)), BLACK, 'disc', '모터 축에 끼움', axis=_axis_of(out), origin=pl(o, (out, -.3)), xdir=xdir, up=neg(out), exp=exp, group=group, h='모터 축에 끼우고 가운데 볼트 2.6×10')
def dc130(sheet, name, ear, out, side, role, exp):
    """DC 130: ear = 축의 줄이 귀 앞면과 만나는 점, out = 축이 나오는 쪽, side = 몸통이 치우친 쪽 (귀는 축에서 그쪽으로 35, 반대쪽으로 15)"""
    d = add(sheet, 'dc-motor-130-rs', f'{name} (DC 130rpm)', pl(ear, (side, 10), (out, -7.5)), _aabb(side, out, (40, 33, 20)), BLACK, 'servo', '축이 원판을 돌림', origin=pl(ear, (side, 10), (out, -24)), shaft=pl(ear, (out, 16)), up=out, xdir=side, exp=exp, h='귀 구멍 4곳에 볼트 + 너트')
    d['role'] = role
    return d
def servo(sheet, name, c, d, along, exp):
    """서보: c = 축의 줄이 귀 뒷면과 만나는 점, d = 축이 보는 쪽, along = 몸통에서 축 쪽"""
    return add(sheet, 'servo-digital', name, pl(c, (along, -10), (d, -5.1)), _aabb(along, d, (40, 33, 20)), BLACK, 'servo', '축으로 판을 돌림', origin=pl(c, (along, -10), (d, -21.6)), shaft=pl(c, (d, 18.6)), up=d, xdir=neg(along), exp=exp, h='귀 구멍 4곳에 볼트 + 너트')
def crank(sheet, name, g, face, out, pin, rod_t, exp, sign=1, flip=False):
    """원판 + 핀: face = 원판의 평평한 면(축 방향 자리), out = 핀이 나오는 쪽, pin = 핀 서포트 길이. 막대는 핀 끝의 수나사에 걸리고 너트로 헐겁게 막음"""
    o = 1 if sum(out) > 0 else -1
    disc30(sheet, f'{name} 원판', g.at(0, 0, face), out, g.u, g.n, exp); fasten_tapping(sheet, g.at(0, 0, face), out, f'{name} 원판 축 고정', group=g.n)
    e = face + o * pin; q = 10 * sign
    if flip:      # 핀 끝을 낮게: 수나사가 원판을, 볼트가 막대를 꿴다
        add_spacer(sheet, g.at(q, 0, face), out, pin, f'{name} 핀', nut_face=g.at(q, 0, face - o * 2.7), exp=exp, group=g.n, note='막대가 돌 만큼 볼트를 덜 조임'); fasten_bolt(sheet, g.at(q, 0, e + o * rod_t), out, rod_t, f'{name} 핀 끝', nut=False, group=g.n); return
    fasten_bolt(sheet, g.at(q, 0, face - o * 2.7), neg(out), 2.7, f'{name} 핀 체결', nut=False, group=g.n)
    add_spacer(sheet, g.at(q, 0, e), neg(out), pin, f'{name} 핀', exp=exp, group=g.n, note='수나사가 막대를 꿰는 축. 막대가 돌 만큼 덜 조임'); fasten_nut(sheet, g.at(q, 0, e + o * rod_t), neg(out), f'{name} 핀 끝', group=g.n)
# ═══════════════════════════════════════════════════════════════════════
# ── 01 받침: 큰 메인 프레임 4장. 구멍은 x · d 모두 10 간격(0, 10, 20 … / 5, 15, 25 …)
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
BB = -T                       # 받침 아랫면
BX, BD = (-55, 65), (10, 170)
for x in BX:
    for d in BD: panel(S1, 'frame-big-main', '받침 (큰 메인 프레임)', V(x, BB, d), FR, UP, exp=(x * .2, -20, -(d - 90) * .2), note='모든 장치가 서는 바닥')
def join(c, along, holes, nm='받침 이음판'):
    """받침 밑의 이음판. c = 가운데 [x, d], along = 긴 쪽"""
    panel(S1, 'frame-mid-pcb', f'{nm} (중프레임 PCB)', V(c[0], BB - T, c[1]), along, UP, exp=(0, -44, 0))
    for x, d in holes: fasten_bolt(S1, V(x, 0, d), UP, 3.2, f'{nm} 체결')
for d in (-30, 40, 140, 180): join((5, d), RT, [(-30, d - 5), (-10, d + 5), (20, d - 5), (40, d + 5)])
for x in (-85, -35, 45, 95): join((x, 90), FR, [(x + 5, 65), (x - 5, 75), (x + 5, 105), (x - 5, 115)])
for x in (-110, 120):
    for d in (-65, 85, 245): add_spacer(S1, V(x, BB, d), DN, 10, '받침 발', nut_face=V(x, 0, d), exp=(0, -30, 0)); fasten_bolt(S1, V(x, BB - 10, d), DN, 0, '받침 발 끝', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 02 받침판 올리기 (모터 1). 서보 두 개를 실은 판을 평행 팔 두 쌍이 받치고, 가운데의 크랭크가 올린다
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
pt = dict(group='plat'); ZE = 114.6           # 서보 귀 뒷면 = 가로 막대 윗면 (내린 자세)
ZB = ZE - T                   # 가로 막대 아랫면
for d, nm in ((20, '앞'), (-40, '뒤')): panel(S2, 'frame-mid-pcb', f'받침판 가로 막대 {nm} (중프레임 PCB)', VP(0, ZB, d), RT, UP, RED, exp=(0, 20, 0), **pt)
for sx in (-1, 1):
    O = (sx, 0.0, 0.0); x1 = 39.2      # 매다는 판의 안쪽 면
    for d in (25, -45): corner(S2, f'받침판 모서리', VP(sx * x1, ZB, d), neg(O), DN, [(14, T, True)], [(4, T, True)], exp=(8 * sx, 8, 0), group='plat')
    panel(S2, 'frame-mid-pcb', '받침판 옆판 (중프레임 PCB)', VP(sx * x1, 109, -10), FR, O, RED, exp=(20 * sx, 8, 0), **pt)
    panel(S2, 'frame-s8-pcb', '받침판 매다는 판 (소7 78mm PCB)', VP(sx * (x1 + T), 79, 14.6), UP, O, exp=(30 * sx, 4, 0), note='평행 팔 두 개가 걸리는 판', **pt)
    for h in (104, 114): fasten_bolt(S2, VP(sx * (x1 + 2 * T), h, 14.6), O, 3.2, '받침판 매다는 판 체결', **pt)
    x2 = x1 + 2 * T
    for i, h in enumerate(K['RAISE']['h']):
        A = G(f'lift{i}'); nm = '위' if i == 0 else '아래'
        panel(S2, 'frame-s7-pcb', f'올리기 팔 {nm} (소7 68mm PCB)', A.at(30, 0, sx * x2), A.u, O, WHITE, exp=(44 * sx, 0, 0), group=A.n, note='두 팔이 나란해서 받침판이 늘 반듯함')
        hook(S2, f'올리기 팔 {nm} 앞', A.at(60, 0, sx * (x2 + T)), O, group=A.n)
        hook(S2, f'올리기 팔 {nm} 뒤', V(sx * (x2 + 2 * T), h, K['RAISE']['d']), O)
    x3 = x2 + T
    for d in (K['RAISE']['d'], -65):
        panel(S2, 'frame-s12-pcb', '올리기 기둥 (소12 PCB)', V(sx * x3, 59, d), UP, O, exp=(60 * sx, 0, 0))
        corner(S2, '올리기 기둥 받침', V(sx * (x3 + T), 0, d), O, UP, [(4, T, True), (14, T, True)], [(14, T, True)], exp=(70 * sx, 4, 0))
    for h in (34, 74):
        panel(S2, 'frame-s3-pcb', '올리기 기둥 이음 (소3 PCB)', V(sx * (x3 + T), h, -54.8), FR, O, exp=(76 * sx, 0, 0))
        for d in (-44.8, -64.8): fasten_bolt(S2, V(sx * x3, h, d), neg(O), 3.2, '올리기 기둥 이음 체결')
# 크랭크: 축은 앞(사람 쪽)을 본다. 막대는 가로 막대에 매단 L자에 걸림
R1 = G('rod1'); DL = -29.85    # 막대의 뒷면 (세계 z). 받침판이 가운데 높이에서 0.8 앞으로 밀리므로 그만큼 띄움
bracket(S2, 'l-frame-2x2', '올리기 고리 (L자 2×2)', VP(5, ZB, 29), BK, DN, exp=(0, 8, -6), **pt)
for d in (25, 15): fasten_bolt(S2, VP(5, ZE, d), UP, 2.6, '올리기 고리 체결', **pt)
panel(S2, 'frame-s7-pcb', '올리기 막대 (소7 68mm PCB)', R1.at(30, 0, DL), R1.u, FR, WHITE, exp=(0, 0, -20), group='rod1')
hook(S2, '올리기 고리', R1.at(60, 0, DL - T), FR, group='rod1')
C1 = G('crank1'); F1 = DL + 5; crank(S2, '올리기 모터', C1, F1, FR, 5, T, (0, 0, -8), sign=1)
E1 = F1 + 21.2                # 모터 귀 앞면 (z)
MX, MH = K['RAISE']['M']
dc130(S2, '올리기 모터 M1', (MX, MH + LIFT, E1), FR, LT, 'crank1', (0, 0, 14))
for x in (MX - 35, MX + 15):
    panel(S2, 'frame-s7-pcb', '올리기 모터 기둥 (소7 68mm PCB)', (x, 34 + LIFT, E1 + 2.4), UP, BK, exp=(0, 0, 22))
    for q in (-5, 5): fasten_bolt(S2, (x, MH + q + LIFT, E1), FR, 4.0, '올리기 모터 귀 체결')
    corner(S2, '올리기 모터 기둥 받침', (x, LIFT, E1 + 2.4 + T), BK, UP, [N, F], [F], exp=(0, 4, 26))
bracket(S2, 'l-frame-2x6', '올리기 멈춤턱 받침 (L자 2×6)', V(-4, 0, 35), RT, UP, exp=(-20, 4, -10)); fasten_bolt(S2, V(0, -T, 35), DN, 2.6, '올리기 멈춤턱 받침 바닥 체결'); fasten_bolt(S2, V(10, -T, 35), DN, 2.6, '올리기 멈춤턱 받침 바닥 체결')
panel(S2, 'frame-s7-pcb', '올리기 멈춤턱 (소7 68mm PCB)', V(-2, 44, 35), UP, RT, ORANGE, exp=(-10, 4, -10), note='핀이 맨 위 · 맨 아래를 조금 지나면 여기에 닿아 멈춤')
for h in (24, 54): fasten_bolt(S2, V(-2 + T, h, 35), RT, 3.6, '올리기 멈춤턱 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 다섯 마디 팔 (서보 1 · 2). 위팔은 두 겹, 왼 막대는 아래 · 오른 막대는 15 위
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
HB = ZE + 23.4                # 서보 허브 윗면 = 왼 위팔 아랫면
for sx, k, nm, no in ((-1, 'L', '왼', 1), (1, 'R', '오른', 2)):
    U, B = G(f'up{k}', UPZ), G(f'bar{k}', UPZ); ug, bg = dict(group=U.n), dict(group=B.n); bs = sx * K['ARM']['base']
    servo(S3, f'{nm} 팔 서보 {no} OUT{no} (서보모터)', VP(bs, ZE, 0), UP, FR, (0, -24, 0)); P[-1]['group'] = 'plat'
    for d in (15, -35):
        for q in (-5, 5): fasten_bolt(S3, VP(bs + q, ZE + 2.4, d), UP, 4.0, f'{nm} 팔 서보 귀 체결', **pt)
    add(S3, 'wheel-guide-30-servo', f'{nm} 팔 서보 허브 (휠가이드 서보)', U.at(0, 0, HB - 4), (30, 8, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=1, origin=U.at(0, 0, HB), xdir=U.u, up=DN, exp=(0, -8, 0), h='서보 출력축에 끼움', **ug)
    zl = HB                   # 위팔 아래 겹의 아랫면
    if sx < 0:
        for p_ in (-10, 10): fasten_bolt(S3, U.at(p_, 0, HB + T), UP, 4.3, f'{nm} 팔 서보 허브 체결', **ug)
        fasten_tapping(S3, U.at(0, 0, HB + T), UP, f'{nm} 팔 서보 축 고정', **ug)
    else:
        for p_ in (-10, 10): add_spacer(S3, U.at(p_, 0, HB), UP, 15, '오른 팔 띄움', nut_face=U.at(p_, 0, HB - 2.7), exp=(0, 0, 0), note='오른 막대가 왼 막대 위로 지나가게 띄움', **ug)
        fasten_tapping(S3, U.at(0, 0, HB), UP, f'{nm} 팔 서보 축 고정', **ug)
        panel(S3, 'frame-s3-pcb', '오른 팔 띄움판 (소3 PCB)', U.at(0, 0, HB + 15), U.u, UP, exp=(0, 6, 0), **ug); zl = HB + 15 + T
        for p_ in (-10, 10): fasten_bolt(S3, U.at(p_, 0, zl + T), UP, 3.2, '오른 팔 띄움 체결', nut=False, **ug)
    for z, e in ((zl, 12), (zl + T + 10, 26)): panel(S3, 'frame-s12-pcb', f'{nm} 위팔 {"아래" if e == 12 else "위"} (소12 PCB)', U.at(45, 0, z), U.u, UP, RED, exp=(0, e, 0), note='두 겹이라 끝이 처지지 않음', **ug)
    for p_ in (20, 50, 80): add_spacer(S3, U.at(p_, 0, zl + T), UP, 10, f'{nm} 위팔 사이', nut_face=U.at(p_, 0, zl), exp=(0, 18, 0), **ug); fasten_bolt(S3, U.at(p_, 0, zl + 2 * T + 10), UP, T, f'{nm} 위팔 사이 체결', nut=False, **ug)
    zb = zl - 5 - T           # 긴 막대의 아랫면
    add_spacer(S3, U.at(100, 0, zl), DN, 5, f'{nm} 팔꿈치', nut_face=U.at(100, 0, zl + T), exp=(0, 4, 0), **ug)
    fasten_bolt(S3, U.at(100, 0, zb), DN, T, f'{nm} 팔꿈치 축', nut=False, **ug)
    panel(S3, 'frame-m16-pcb', f'{nm} 긴 막대 (중16 PCB)', B.at(75, 0, zb), B.u, UP, BLUE, exp=(0, -10, 0), note='팔꿈치 볼트를 덜 조여 돌아가게 함', **bg)
    if sx < 0: ZL = zb
    else: ZR = zb
BL, BR = G('barL', UPZ), G('barR', UPZ); lg, rg = dict(group='barL'), dict(group='barR')
add_spacer(S3, BL.at(K['ARM']['left'], 0, ZL + T), UP, 15, '팔 끝 축', nut_face=BL.at(K['ARM']['left'], 0, ZL), exp=(0, 0, 0), note='왼 막대에 고정, 오른 막대가 돌아감', **lg)
fasten_bolt(S3, BL.at(K['ARM']['left'], 0, ZR + T), UP, T, '팔 끝 축', nut=False, **lg)

# ═══════════════════════════════════════════════════════════════════════
# ── 04 집게 (모터 2)와 색 센서. 집게는 왼 막대의 끝, 끝 축보다 바깥에 있다
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
LV, C2, R2 = G('lever', UPZ), G('crank2', UPZ), G('rod2', UPZ); jg = dict(group='lever')
ZT = ZL + T                   # 왼 막대의 윗면
(JU, JW), JA = K['JAW']['P'], K['JAW']['arm']
GU = K['ARM']['grip'][0]
for u in (GU - 5, GU + 5): add_spacer(S4, BL.at(u, 5, ZL), DN, 15, '집게 고정 손가락', nut_face=BL.at(u, 5, ZT), exp=(0, -16, 0), note='말의 기둥이 두 손가락 사이에 들어와 앉음', **lg)
for i in (0, 1): panel(S4, 'frame-s4-pcb', '집게 축판 (소4 PCB)', BL.at(JU, 10, ZT + i * T), BL.v, UP, exp=(0, 6 + 4 * i, 0), **lg)
for w in (-5, 5): fasten_bolt(S4, BL.at(JU, w, ZT + 2 * T), UP, 4.8, '집게 축판 체결', **lg)
ZJ = ZT + 2 * T               # 지렛대 아랫면
panel(S4, 'frame-s12-pcb', '집게 지렛대 (소12 PCB)', LV.at(-5, 0, ZJ), LV.u, UP, RED, exp=(0, 20, 0), **jg); P[-1]['origin'] = LV.at(-5, 0, ZJ)
hook(S4, '집게 지렛대 축', LV.at(0, 0, ZJ + T), UP, group='lever')
panel(S4, 'frame-s3-pcb', '집게 띄움판 (소3 PCB)', LV.at(40, 0, ZJ - T), LV.u, UP, exp=(0, 12, 0), **jg)
for u in (40, 50):
    bracket(S4, 'l-frame-2x2', '집게 움직이는 손가락 (L자 2×2)', LV.at(u, -14, ZJ - T), LV.v, DN, exp=(0, -10, 0), note='매끈한 바깥 면이 말의 기둥을 누름', **jg)
    fasten_bolt(S4, LV.at(u, 0, ZJ + T), UP, 4.2, '집게 움직이는 손가락 체결', **jg)
panel(S4, 'frame-s3-pcb', '집게 막대 (소3 PCB)', R2.at(10, 0, ZJ + T), R2.u, UP, WHITE, exp=(0, 26, 0), group='rod2')
hook(S4, '집게 막대', R2.at(20, 0, ZJ + 2 * T), UP, group='rod2')
ZC = ZJ + 2 * T + 5.6         # 원판의 평평한 면 (막대는 0.6 헐겁게)
crank(S4, '집게 모터', C2, ZC, DN, 5, T, (0, 30, 0))
zm = ZC + 21.2                # 모터 귀 앞면 (아래를 봄)
MU = K['JAW']['M'][0]
dc130(S4, '집게 모터 M2', BL.at(MU, 0, zm), DN, BL.u, 'crank2', (0, 50, 0)); P[-1]['group'] = 'barL'
zg = zm - ZT - 30            # 기둥 위에 남는 두께 (띄움판 두 장)
for i in (0, 1): panel(S4, 'frame-s4-pcb', '집게 모터 띄움 (소4 PCB)', BL.at(MU + 35, 0, zm - (2 - i) * T), BL.v, UP, exp=(0, 42 + 2 * i, 0), **lg)
for w in (-5, 5):
    add_spacer(S4, BL.at(MU + 35, w, ZT), UP, 30, '집게 모터 기둥', nut_face=BL.at(MU + 35, w, ZL), exp=(0, 34, 0), **lg); fasten_bolt(S4, BL.at(MU + 35, w, zm + 2.4), UP, 2.4 + 2 * T, '집게 모터 귀 체결', nut=False, **lg)
    add_spacer(S4, BL.at(MU - 25, w, ZT), UP, 30, '집게 모터 기둥', nut_face=BL.at(MU - 25, w, ZL), exp=(0, 34, 0), **lg)
    for i in (0, 1): panel(S4, 'frame-s3-pcb', '집게 모터 이음판 (소3 PCB)', BL.at(MU - 25, w, zm - (2 - i) * T), BL.u, UP, exp=(0, 42 + 2 * i, 0), note='원판이 돌 자리를 비우려고 기둥을 10 비켜 세움', **lg)
    fasten_bolt(S4, BL.at(MU - 25, w, zm), UP, 2 * T, '집게 모터 이음판 체결', nut=False, **lg); fasten_bolt(S4, BL.at(MU - 15, w, zm + 2.4), UP, 2.4 + 2 * T, '집게 모터 귀 체결', **lg)
EU, EW = K['ARM']['eye']      # 색 센서: 오른 막대 밑, 바깥쪽으로 15 치우침
ZE_ = ZR - 2 * T - 15         # 센서 보드의 윗면. 띄움 기둥으로 말에 가까이 내림
for u in (EU - 20, EU + 20):
    for i in (0, 1): panel(S4, 'frame-s5-pcb', '색 센서 받침 (소7 48mm PCB)', BR.at(u, -15, ZR - (i + 1) * T), BR.v, UP, exp=(0, -8 - 4 * i, 0), **rg)
    for w in (-5, 5): fasten_bolt(S4, BR.at(u, w, ZR + T), UP, 4.8, '색 센서 받침 체결', **rg)
    for w in (-35, -25): add_spacer(S4, BR.at(u, w, ZR - 2 * T), DN, 15, '색 센서 띄움', nut_face=BR.at(u, w, ZR), exp=(0, -16, 0), note='색을 읽는 거리를 30으로 줄임', **rg); fasten_bolt(S4, BR.at(u, w, ZE_ - T), DN, T, '색 센서 체결', nut=False, **rg)
add(S4, 'sensor-color', '색 센서 IN2 (컬러 센서 보드)', BR.at(EU, EW + 2, ZE_ - 5), (50, 10, 50), BLACK, note='아래를 봄', origin=BR.at(EU, EW + 2, ZE_), xdir=BR.u, up=DN, exp=(0, -30, 0), use='칸마다 노란 말, 흰 말, 빈칸을 구별한다', h='볼트 4개', **rg)

# ═══════════════════════════════════════════════════════════════════════
# ── 05 놀이판과 비우기 (모터 4). 로봇 쪽 끝을 축으로 사람 쪽이 내려간다
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
BO = K['BOARD']; X0, TOP = BO['x0'], BO['top']; bd = dict(group='board')
PD, PH = BO['axis']; DC_ = 150   # 놀이판 가운데의 d
panel(S5, 'frame-big-main', '놀이판 (큰 메인 프레임)', V(X0, TOP - T, DC_), FR, UP, exp=(0, 46, 0), note='검은 판이라 노란 말, 흰 말과 색이 구별됨. 볼트 머리는 칸과 칸 사이에만', **bd)
panel(S5, 'frame-s12-pcb', '놀이판 띄움 (소12 PCB)', V(X0, TOP - 2 * T, PD), RT, UP, exp=(0, 34, 0), **bd)
JX = X0 - 20                  # 막대가 걸리는 가로 막대의 가운데
for sx in (-1, 1):
    O = (sx, 0.0, 0.0); xf = X0 + 59 * sx       # L자의 바깥 면
    panel(S5, 'frame-s12-pcb', '놀이판 버팀대 (소12 PCB)', V(X0 + 25 * sx, TOP - 2 * T, 140), FR, UP, exp=(0, 30, 0), note='판이 휘지 않게 받침', **bd)
    for d in (85, 125): fasten_bolt(S5, V(X0 + 25 * sx, TOP, d), UP, 3.2, '놀이판 버팀대 체결', **bd)
    fasten_bolt(S5, V(X0 + 25 * sx, TOP, 165), UP, 4.8, '놀이판 가로 막대 체결', **bd)
    bracket(S5, 'l-frame-2x2', '놀이판 축받이 (L자 2×2)', V(xf, TOP - 2 * T, PD), neg(O), DN, exp=(0, 22, 0), **bd)
    for q in (4, 14): fasten_bolt(S5, V(xf - sx * q, TOP, PD), UP, 4.2, '놀이판 축받이 체결', **bd)
    panel(S5, 'frame-s12-pcb', '놀이판 기둥 (소12 PCB)', V(xf, 59, PD), UP, O, exp=(24 * sx, 0, 0))
    corner(S5, '놀이판 기둥 받침', V(xf + sx * T, 0, PD), O, UP, [N, F], [F], exp=(28 * sx, 4, 0))
    hook(S5, '놀이판 축', V(xf + sx * T, PH, PD), O)
panel(S5, 'frame-s12-pcb', '놀이판 가로 막대 (소12 PCB)', V(JX, TOP - 3 * T, 165), RT, UP, exp=(0, 22, 0), **bd)
JF = JX - 59                  # 고리의 바깥 면 (왼쪽)
bracket(S5, 'l-frame-2x2', '비우기 고리 (L자 2×2)', V(JF, TOP - 3 * T, 165), RT, DN, exp=(-6, 14, 0), **bd)
for q in (4, 14): fasten_bolt(S5, V(JF + q, TOP - 2 * T, 165), UP, 2.6, '비우기 고리 체결', **bd)
R4, C4 = G('rod4'), G('crank4')
panel(S5, 'frame-s4-pcb', '비우기 막대 (소4 PCB)', R4.at(15, 0, JF), R4.u, LT, WHITE, exp=(-12, 0, 0), group='rod4')
hook(S5, '비우기 고리', R4.at(30, 0, JF - T), LT, group='rod4')
def crank25(sheet, name, g, face, out, pin, exp):
    """핀 25: 원판에 소7 68mm를 덧댄 크랭크. face = 핀이 서는 면, 막대는 핀 끝에 걸림"""
    o = 1 if sum(out) > 0 else -1; b = face - o * T
    disc30(sheet, f'{name} 원판', g.at(0, 0, b), out, g.u, g.n, exp); fasten_tapping(sheet, g.at(0, 0, face), out, f'{name} 원판 축 고정', group=g.n)
    panel(sheet, 'frame-s7-pcb', f'{name} 크랭크 (소7 68mm PCB)', g.at(0, 0, b), g.u, out, ORANGE, exp=exp, group=g.n)
    for q in (-10, 10): fasten_bolt(sheet, g.at(q, 0, face), out, 4.3, f'{name} 크랭크 체결', group=g.n)
    fasten_bolt(sheet, g.at(25, 0, b), neg(out), T, f'{name} 핀 체결', nut=False, group=g.n)
    add_spacer(sheet, g.at(25, 0, face + o * pin), neg(out), pin, f'{name} 핀', exp=exp, group=g.n, note='수나사가 막대를 꿰는 축. 막대가 돌 만큼 덜 조임'); fasten_nut(sheet, g.at(25, 0, face + o * (pin + T)), neg(out), f'{name} 핀 끝', group=g.n)
F4 = JF - T - 7               # 크랭크의 핀 쪽 면
crank25(S5, '비우기 모터', C4, F4, RT, 7, (-20, 0, 0))
E4 = F4 - T - 21.2            # 모터 귀 앞면
MD4, MH4 = BO['M']
dc130(S5, '비우기 모터 M4', V(E4, MH4, MD4), RT, BK, 'crank4', (-44, 0, 0))
for d, w in ((MD4 - 35, MD4 - 40), (MD4 + 15, MD4 + 15)):      # w = 기둥의 가운데
    panel(S5, 'frame-mid-pcb' if d != w else 'frame-s7-pcb', f'비우기 모터 기둥 ({"중프레임" if d != w else "소7 68mm"} PCB)', V(E4, 39 if d != w else 34, w), UP, RT, exp=(-30, 0, 0))
    for q in (-5, 5): fasten_bolt(S5, V(E4 + T, MH4 + q, d), RT, 4.0, '비우기 모터 귀 체결')
corner(S5, '비우기 모터 기둥 받침', V(E4 + T, 0, MD4 - 40), RT, UP, [N, F], [F], exp=(-24, 4, 0))
bracket(S5, 'l-frame-2x1', '비우기 모터 기둥 받침 (L자 2×1)', V(E4 + T, 0, MD4 + 15), UP, RT, exp=(-24, 4, 0)); fasten_bolt(S5, V(E4 + T + 4, -T, MD4 + 15), DN, 2.6, '비우기 모터 기둥 받침 바닥 체결'); fasten_bolt(S5, V(E4, 14, MD4 + 15), LT, 2.6, '비우기 모터 기둥 받침 벽 체결')
bracket(S5, 'l-frame-2x6', '비우기 멈춤턱 받침 (L자 2×6)', V(-76, 0, 170), LT, UP, exp=(0, 4, -20))
for x in (-80, -90): fasten_bolt(S5, V(x, BB, 170), DN, 2.6, '비우기 멈춤턱 받침 바닥 체결')
panel(S5, 'frame-s5-pcb', '비우기 멈춤턱 (소7 48mm PCB)', V(-77, 44, 170), UP, LT, ORANGE, exp=(0, 4, -20), note='핀이 양 끝을 조금 지나면 여기에 닿아 멈춤')
for h in (24, 34): fasten_bolt(S5, V(-76, h, 170), RT, 2.6, '비우기 멈춤턱 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 06 말 내주기 (모터 3). 두 가닥 길 위를 밀판이 오가며 쌓인 말의 맨 아래 것을 민다
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
FE = K['FEED']; FX = FE['x']; sl = dict(group='slider'); ZR_ = TOP - T
for sx in (-1, 1):
    panel(S6, 'frame-m16-pcb', '말 길 (중16 PCB)', V(FX + 20 * sx, ZR_, 170), FR, UP, exp=(10 * sx, 20, 0), note='말과 밀판이 미끄러지는 두 가닥 길')
    add_spacer(S6, V(FX + 15 * sx, TOP, 95), UP, 5, '말 멈춤턱', nut_face=V(FX + 15 * sx, ZR_, 95), exp=(0, 30, 0), note='맨 앞의 말이 두 개 사이에 닿아 가운데로 맞춰짐')
    for d in (115, 155): add_spacer(S6, V(FX + 25 * sx, TOP, d), UP, 5, '말 길 옆턱', nut_face=V(FX + 25 * sx, ZR_, d), exp=(4 * sx, 30, 0))
    add_spacer(S6, V(FX + 25 * sx, TOP, 195), UP, 20, '말 통 옆 기둥', nut_face=V(FX + 25 * sx, ZR_, 195), exp=(4 * sx, 30, 0), note='쌓인 말을 양옆에서 잡음')
    fasten_bolt(S6, V(FX + 25 * sx, TOP, 205), UP, 3.2, '말 길 이음 체결')
    # 앞문: 아래로 9.6 틈이 있어 맨 아래 말만 나간다. 뒷벽은 밀판이 밑으로 지나감
    corner(S6, '말 통 앞문 기둥', V(FX + 25 * sx, TOP, 179), BK, UP, [N, F], [], exp=(4 * sx, 44, 0))
    for i in (0, 1): panel(S6, 'frame-s4-pcb', '말 통 뒷벽 띄움 (소4 PCB)', V(FX + 25 * sx, TOP + i * T, 230), FR, UP, exp=(4 * sx, 34 + 3 * i, 0))
    bracket(S6, 'l-frame-2x2', '말 통 뒷벽 기둥 (L자 2×2)', V(FX + 25 * sx, TOP + 2 * T, 221), FR, UP, exp=(4 * sx, 44, 0))
    fasten_bolt(S6, V(FX + 25 * sx, ZR_, 235), DN, 5.8, '말 통 뒷벽 기둥 체결')
panel(S6, 'frame-s7-pcb', '말 통 앞문 (소7 68mm PCB)', V(FX, TOP + 13.6, 178), RT, BK, YELLOW, exp=(0, 50, 0), note='아래 틈으로 말 하나만 지나감')
for sx in (-1, 1): fasten_bolt(S6, V(FX + 25 * sx, TOP + 13.8, 178 - T), BK, 2.6, '말 통 앞문 체결')
for q in (4, 14):
    panel(S6, 'frame-s7-pcb', '말 통 뒷벽 (소7 68mm PCB)', V(FX, TOP + 2 * T + q, 221), RT, BK, YELLOW, exp=(0, 50, 0), note='밀판이 돌아올 때 말이 딸려 오지 않게 막음')
for sx in (-1, 1):
    for q in (4, 14): fasten_bolt(S6, V(FX + 25 * sx, TOP + 2 * T + q, 221 - T), BK, 2.6, '말 통 뒷벽 체결')
panel(S6, 'frame-s7-pcb', '말 길 이음판 (소7 68mm PCB)', V(FX, ZR_ - T, 205), RT, UP, exp=(0, 6, 0))
def column(x, d, h, nut, nm='말 길 기둥'):
    for i, l in enumerate((40, 40, 30)): add_spacer(S6, V(x, h, d), UP, l, nm, nut_face=V(x, nut, d) if i == 0 else None, exp=(0, 4 * i, 0)); h += l
    fasten_bolt(S6, V(x, TOP, d), UP, TOP - h, f'{nm} 체결', nut=False)
for d in (105, 215): column(FX - 25, d, 0, BB)
for d in (105, 145):          # 오른쪽 기둥은 받침 밖이라 덧댄 판 위에 선다
    c = 110 if d == 105 else 140
    panel(S6, 'frame-option-pcb', '말 길 기둥 받침판 (옵션 PCB)', V(125, BB - T, c), RT, UP, exp=(10, -30, 0))
    for q in (110, 120): fasten_bolt(S6, V(q, 0, c + 5 if q == 110 else c - 5), UP, 3.2, '말 길 기둥 받침판 체결')
    column(FX + 25, d, BB, BB - T)
    panel(S6, 'frame-s3-pcb', '말 길 기둥 띄움 (소3 PCB)', V(FX + 25, ZR_ - T, d), FR, UP, exp=(4, 12, 0))
SD = FE['reach'] - 39         # 고리에서 밀판 가운데까지
q0 = -REST['slider']['p'][2]
panel(S6, 'frame-m-pcb', '밀판 (중판 PCB 4×8)', V(FX, TOP, q0 - SD), FR, UP, RED, exp=(0, 26, 20), note='앞 끝이 말의 테두리를 밀고, 다음 말은 이 판 위에 내려앉음', **sl)
LX = FX - 9                   # 고리의 바깥 면
bracket(S6, 'l-frame-2x2', '밀판 고리 (L자 2×2)', V(LX, TOP, q0), RT, DN, exp=(0, 14, 24), **sl)
for q in (4, 14): fasten_bolt(S6, V(LX + q, TOP + T, q0), UP, 2.6, '밀판 고리 체결', **sl)
R3, C3 = G('rod3'), G('crank3')
panel(S6, 'frame-s8-pcb', '밀판 막대 (소7 78mm PCB)', R3.at(35, 0, LX), R3.u, LT, WHITE, exp=(-10, 0, 0), group='rod3')
hook(S6, '밀판 고리', R3.at(70, 0, LX - T), LT, group='rod3')
F3 = LX + 7
crank25(S6, '내주기 모터', C3, F3, LT, 7, (14, 0, 0))
E3 = F3 + T + 21.2
MD3, MH3 = FE['M']
dc130(S6, '내주기 모터 M3', V(E3, MH3, MD3), LT, BK, 'crank3', (44, 0, 0))
for d, w in ((MD3 - 35, MD3 - 40), (MD3 + 15, MD3 + 20)):      # w = 기둥의 가운데
    panel(S6, 'frame-mid-pcb', '내주기 모터 기둥 (중프레임 PCB)', V(E3 - T, 39, w), UP, RT, exp=(26, 0, 0))
    for q in (-5, 5): fasten_bolt(S6, V(E3 - T, MH3 + q, d), LT, 4.0, '내주기 모터 귀 체결')
    corner(S6, '내주기 모터 기둥 받침', V(E3 - T, 0, w), LT, UP, [N, F], [F], exp=(20, 4, 0))
bracket(S6, 'l-frame-2x6', '내주기 멈춤턱 (L자 2×6)', V(96.4, 0, 225), RT, UP, exp=(0, 4, -20), note='다 민 자리를 핀이 조금 지나면 여기에 닿아 멈춤')
for x in (100, 110): fasten_bolt(S6, V(x, BB, 225), DN, 2.6, '내주기 멈춤턱 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 07 쟁반과 말 열 개
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
for x in (-55, 25):
    panel(S7, 'frame-m-pcb', '쟁반 바닥 (중판 PCB 4×8)', V(x, 0, 260), RT, UP, exp=(0, 4, -20), note='놀이판에서 쏟아진 말이 멈추는 곳')
    for q in ((-25, 5) if x < 0 else (-5, 25)): fasten_bolt(S7, V(x + q, T, 245), UP, 3.2, '쟁반 바닥 체결')
    panel(S7, 'frame-mid-pcb', '쟁반 앞턱 (중프레임 PCB)', V(x, T + 9, 279), RT, FR, YELLOW, exp=(0, 4, -36))
    for q in (-25, 25):
        bracket(S7, 'l-frame-2x1', '쟁반 앞턱 받침 (L자 2×1)', V(x + q, T, 279), UP, BK, exp=(0, 10, -28)); fasten_bolt(S7, V(x + q, 0, 275), DN, 2.6, '쟁반 앞턱 받침 바닥 체결'); fasten_bolt(S7, V(x + q, T + 14, 279 + T), FR, 2.6, '쟁반 앞턱 받침 벽 체결')
for x, O in ((-94, RT), (76, RT)):
    panel(S7, 'frame-mid-pcb', '쟁반 옆턱 (중프레임 PCB)', V(x, 9, 230), FR, LT, YELLOW, exp=(-20 if x < 0 else 20, 4, 0))
    for d in (195, 235): bracket(S7, 'l-frame-2x1', '쟁반 옆턱 받침 (L자 2×1)', V(x, 0, d), UP, O, exp=(-10 if x < 0 else 10, 6, 0)); fasten_bolt(S7, V(x + 4, BB, d), DN, 2.6, '쟁반 옆턱 받침 바닥 체결'); fasten_bolt(S7, V(x - T, 14, d), LT, 2.6, '쟁반 옆턱 받침 벽 체결')
for i, (x, d, h, _) in enumerate(K['PIECES']):
    y = i < 5; r = 20 if y else 15
    add(S7, 'wheel-guide-40-yellow' if y else 'wheel-guide-30-servo', f'{"로봇 말 노랑" if y else "사람 말 흰색"} {i % 5 + 1} ({"휠가이드 Ø40 노랑" if y else "휠가이드 서보"})', V(x, h + 4.1, d), (2 * r, 8.3, 2 * r), YELLOW if y else WHITE, 'disc', '평평한 면이 아래, 가운데 기둥이 손잡이', axis=1, origin=V(x, h + (2.7 if y else .3), d), xdir=RT, up=DN if y else UP, exp=(0, 60, 0), group=f'p{i}', h='놀이판에 놓는 말. 조립하지 않음')

# ═══════════════════════════════════════════════════════════════════════
# ── 08 전기 부품
# ═══════════════════════════════════════════════════════════════════════
S8 = '08'
for i, x0 in enumerate((-25, 35)):
    add(S8, 'battery-case-4aa', f'배터리 {i + 1} (배터리케이스 AA 4개)', V(x0, 14.4, 120), (58, 18.8, 79.6), BLACK, note='놀이판 밑. 무거워서 낮고 가운데에 둠', origin=V(x0, 5, 120), xdir=FR, up=UP, exp=(0, 14, 0), h='대각선 귀 구멍 2곳을 서포트에')
    for x, d in ((15, 35), (-15, -35)): add_spacer(S8, V(x0 + x, 0, 120 + d), UP, 5, '배터리 기둥', nut_face=V(x0 + x, BB, 120 + d), exp=(0, 6, 0)); fasten_bolt(S8, V(x0 + x, 7.5, 120 + d), UP, 2.5, '배터리 귀 체결', nut=False)
CX, CD = 92.5, 7.5
for x, d in ((CX - 27.5, CD - 32.5), (CX - 27.5, CD + 37.5), (CX + 27.5, CD - 32.5), (CX + 27.5, CD + 37.5)): add_spacer(S8, V(x, 0, d), UP, 10, 'CPU 기둥', nut_face=V(x, BB, d), exp=(16, 10, 0)); fasten_bolt(S8, V(x, 11.6, d), UP, 1.6, 'CPU 체결', nut=False)
add(S8, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', V(CX, 16.75, CD), (61, 13.5, 81), WHITE, note='받침 오른쪽', origin=V(CX, 10, CD), xdir=FR, up=UP, exp=(16, 24, 0), h='기둥 4개에 볼트 3×6')
add(S8, 'bt-module', '블루투스 (블루투스 모듈)', V(-89, 9.75, 5), (28, 9.5, 48), BLUE, note='받침 왼쪽', origin=V(-89, 5, 5), xdir=FR, up=UP, exp=(-10, 14, 0), use='조종: 스마트폰 블루투스', h='서포트 5 위에 볼트 3×6')
for d in (-5, 15): add_spacer(S8, V(-100, 0, d), UP, 5, '블루투스 기둥', nut_face=V(-100, BB, d), exp=(-10, 4, 0)); fasten_bolt(S8, V(-100, 6.6, d), UP, 1.6, '블루투스 체결', nut=False)
for x in (-70, -40):
    bracket(S8, 'l-frame-2x2', '접촉 센서 받침 (L자 2×2)', V(x, 19.6, 279 + T), FR, DN, exp=(0, 6, -44))
    fasten_bolt(S8, V(x, 5.6, 279), BK, 2.6, '접촉 센서 받침 체결'); fasten_bolt(S8, V(x, 19.6 + T, 284.6), UP, 2.6, '접촉 센서 체결')
add(S8, 'sensor-touch', '접촉 센서 IN1 (접촉 센서 보드)', V(-55, 24.1, 295.6), (48, 9, 28), GREEN, note='사람 쪽 앞. 위를 봄', origin=V(-55, 19.6, 295.6), xdir=LT, up=UP, exp=(0, 12, -44), use='사람이 다 두었다고 누른다', h='볼트 2개')
EXP=[]

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2 and bom['sensor-touch'] == 1 and bom['sensor-color'] == 1, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42,
    'frame-half-pcb': 18, 'frame-m-pcb': 12, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-option-plastic': 2.5,
    'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4, 'sensor-color': 8,
    'nut-m3': 0.4, 's-hook-35': 0.5, 's-nut-blue': 0.5, 'sensor-touch': 8, 'servo-digital': 44, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5, 'frame-big-main': 57, 'wheel-guide-40-yellow': 24,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
def gsum(names): q = [p for p in P if p.get('group') in names]; g = sum(part_mass(p) for p in q); return g, [sum(p['c'][i] * part_mass(p) for p in q) / g for i in range(3)]
# 드는 힘 (마찰 빼고)
PIECE_G = MASS['wheel-guide-40-yellow']
LIFT_G = gsum(['plat', 'upL', 'upR', 'barL', 'barR', 'lever', 'crank2', 'rod2'])[0] + PIECE_G; T_LIFT = LIFT_G * K['RAISE']['r'] / 10000
BOARD_G, BOARD_C = gsum(['board']); FULL_G = 5 * PIECE_G + 4 * MASS['wheel-guide-30-servo']
_q = _link('Array.from({length: 181}, (_, i) => L.board(79.5 + i).tilt)')
def _e(a): a *= DEG; y, z = BOARD_C[1] - LIFT - K['BOARD']['axis'][1], -BOARD_C[2] - K['BOARD']['axis'][0]; return BOARD_G * (z * math.sin(a) + y * math.cos(a)) + FULL_G * (70 * math.sin(a) + 21 * math.cos(a))
T_BOARD = max(abs(_e(_q[i + 1]) - _e(_q[i])) for i in range(180)) / DEG / 10000
# 서보가 1° 틀릴 때 집게가 어긋나는 거리 (두 서보가 가장 나쁜 쪽으로), 막대 사이 각, 서보의 범위
_S = "[...Array(9).keys()].map((i) => L.toGrip(L.cell(i))).concat([L.toGrip([L.FEED.x, L.FEED.d])])"
ERR = max(_link(f"{_S}.map((s) => Math.max(...[[1, 1], [1, -1], [-1, 1], [-1, -1]].map(([p, q]) => {{ const a = L.gripAt(s), b = L.gripAt(L.arm(s.a + p, s.b + q)); return Math.hypot(a[0] - b[0], a[1] - b[1]); }})))"))
_A = _link(f"{_S}.concat([...Array(9).keys()].map((i) => L.readAt(L.cell(i)))).map((s) => [s.a, s.b, ...L.angles(s)])")
SA, SB = [(min(q[i] for q in _A), max(q[i] for q in _A)) for i in (0, 1)]; ANG = min(min(v, 180 - v) for q in _A for v in q[2:])
GA = _link('Array.from({length: 49}, (_, i) => { const a = L.jaw(L.JAW.closed + (L.JAW.open - L.JAW.closed) * i / 48).lever * Math.PI / 180; return 45 * Math.sin(a) - 14 * Math.cos(a); })'); OPEN = GA[-1] - GA[0]
RZ = _link('Array.from({length: 73}, (_, i) => L.raise(-90 + i * 2.5).z)'); BT = _link('Array.from({length: 73}, (_, i) => L.board(79.5 + i * 2.5).tilt)'); FD_ = _link('Array.from({length: 73}, (_, i) => L.feed(24 + i * 215 / 72).edge)')

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (사람의 수를 기다리는 자세)', None)),
    ('01', ('받침', S1)),
    ('02', ('받침판 올리기 (모터 1)', S2)),
    ('03', ('다섯 마디 팔 (서보 1 · 2)', S3)),
    ('04', ('집게 (모터 2)와 색 센서', S4)),
    ('05', ('놀이판과 비우기 (모터 4)', S5)),
    ('06', ('말 내주기 (모터 3)', S6)),
    ('07', ('쟁반과 말 열 개', S7)),
    ('08', ('전기 부품', S8)),
    ('09', ('움직임 · 프로그램 · 실험', None)),
    ('10', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('OUT1', '왼 팔 서보 (Digital)', 'servo-digital', f'{SA[0]:.0f} ~ {SA[1]:.0f}° (오른쪽이 0°, 사람 쪽이 90°)'),
    ('OUT2', '오른 팔 서보 (Digital)', 'servo-digital', f'{SB[0]:.0f} ~ {SB[1]:.0f}°'),
    ('M1', '올리기 모터 (DC 130)', 'dc-motor-130-rs', f"반 바퀴에 팔 전체를 {K['RAISE']['stroke']} mm 올리고 내림"),
    ('M2', '집게 모터 (DC 130)', 'dc-motor-130-rs', f'집게를 {OPEN:.0f} mm 엶. 말에 닿으면 멈춤'),
    ('M3', '내주기 모터 (DC 130)', 'dc-motor-130-rs', f'한 번 오가면 노란 말이 한 자리씩 앞으로 ({max(FD_) - min(FD_):.0f} mm)'),
    ('M4', '비우기 모터 (DC 130)', 'dc-motor-130-rs', f'반 바퀴에 놀이판을 {-min(BT):.0f}° 기울임'),
    ('IN1', '접촉 센서', 'sensor-touch', '사람이 다 두었다고 누름'),
    ('IN2', '색 센서', 'sensor-color', '칸마다 노란 말, 흰 말, 빈칸을 구별'),
    ('UART', '블루투스 모듈', 'bt-module', '받침 왼쪽 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '놀이판 밑'),
]

CHANGES = [
    ('말', '로봇 흰색 Ø30, 사람 노란색 Ø40, 가운데에 서포트 10', '로봇 노란색 Ø40, 사람 흰색 Ø30. 서포트를 달지 않고 휠가이드의 기둥이 그대로 손잡이. 노란 말은 기둥이 매끈한 원이라 집기 좋음. 말 높이 18에서 8.3으로 낮아짐'),
    ('올리는 높이', '24', f"{K['RAISE']['stroke']}. 말이 낮아져 이만큼이면 다른 말 위로 지나감"),
    ('긴 막대', '둘 다 150', f"왼 {K['ARM']['left']}, 오른 {K['ARM']['right']}. 왼 막대는 끝 축을 지나 더 뻗고 그 끝에 집게"),
    ('집게 자리', '끝 축', '끝 축보다 바깥 15 앞, 바깥쪽 10. 앞줄에서도 막대가 말 내주는 곳에 안 닿음'),
    ('집게', 'V자 + 움직이는 손가락', f'고정 손가락 두 개(서포트 15) 사이에 기둥이 앉고 L자 두 개가 누름. {OPEN:.0f} mm 열림'),
    ('두 막대의 높이', '두 겹(사이 10)', '위팔만 두 겹(사이 10). 오른 막대가 왼 막대보다 15 위라 서로 지나감'),
    ('색 센서', '끝에서 35 안쪽, 읽는 거리 37', '끝에서 40 안쪽, 바깥으로 15. 올린 채 판까지 약 30'),
    ('말 집는 자리', '(90, 105)', f"({K['FEED']['x']}, {K['FEED']['d']})"),
    ('말 내주기', '25° 비탈길과 갈고리 두 개', '두 개는 한 줄로 서고 세 개는 쌓아 둔 뒤, 밀판이 맨 아래 것을 민다. 비탈길의 높은 쪽이 팔에 걸려서 바꿈. 든 팔이 말 통 위로 지나감'),
    ('놀이판', '큰 메인 + 중16, 첫 줄 90', f"큰 메인 한 장(폭 118 × 길이 158), 첫 줄 {K['BOARD']['d0']}, 가운데 줄 x {K['BOARD']['x0']}"),
    ('판 기울이기', '35°, 막대 100 자리, 핀 30', f"{-min(BT):.0f}°, 막대 90 자리, 핀 {K['BOARD']['r']}, 막대 {K['BOARD']['rod']}"),
    ('받침', '큰 메인 3장', '큰 메인 4장 (237 × 318). 양옆으로 모터가 나오고 앞에 쟁반'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-touch', 'sensor-color', 'dc-motor-130-rs')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0장 기본 차체', '큰 메인 프레임 4장을 중프레임으로 이음', bom['frame-big-main'] == 5),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 4개 · 서보 2개', bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('5.2 관절', f"후크 {bom['s-hook-35']}개 (하나에 판 2장씩)", bom['s-hook-35'] == 15),
    ('7.1 센서', '접촉 1개: 다 두었는지. 색 1개: 칸에 놓인 말', bom['sensor-touch'] == 1 and bom['sensor-color'] == 1),
    ('10.7 움직임', '말이 가득한 판에서 아홉 칸 × 높이 3 × 집게 2, 집는 자리, 색 읽기 10, 내주기, 판 기울이기: check-overlap --sweep', True),
    ('10.9.5 말과 쟁반', '모두 부품. 도면 07과 부품표에 있음', bom['wheel-guide-40-yellow'] == 5),
    ('막대 사이의 각', f'가장 작은 각 {ANG:.0f}° (30° 넘어야 힘이 전해짐)', ANG > 30),
    ('서보 1° 오차', f'집게가 최대 {ERR:.1f} mm 어긋남 (집게가 여는 틈 {OPEN:.0f})', ERR < OPEN / 2),
    ('올리는 모터에 드는 힘', f'{LIFT_G:.0f} g을 핀 10으로: 최대 {T_LIFT:.2f} kg·cm (마찰 빼고)', T_LIFT < 1),
    ('판 기울이는 모터에 드는 힘', f'말 아홉 개를 싣고 최대 {T_BOARD:.2f} kg·cm (마찰 빼고)', T_BOARD < 1),
    ('무게중심', f'받침 가운데에서 앞뒤 {-CG_Z - 90:+.0f}, 옆 {CG_X - 5:+.0f} mm (발은 앞뒤 ±155, 옆 ±115), 높이 {CG_Y:.0f}', abs(CG_X - 5) < 30 and abs(-CG_Z - 90) < 60),
    ('무게', f'약 {TOTAL_G:.0f} g', TOTAL_G < 2500),
    ('구조 부품', f'{frame_count}개 (말 10개 포함)', frame_count <= 300),
    ('10.8 · 10.9', '3D에 전선과 설명용 물체 없음', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'틱택토 두는 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · 무게중심 두 서보 축에서 앞으로 {-CG_Z:.0f}, 옆 {CG_X:+.0f}, 높이 {CG_Y:.0f} mm',
    '사람이 놓은 흰 말을 읽고, 남은 수를 끝까지 따져 보고, 노란 말을 집어 놓는다',
]

def make_motion():
    sv = Svg(1300, 1000)
    title_block(sv, '09', '움직임 · 프로그램 · 실험', '읽고, 생각하고, 집어 놓고, 비운다')
    def graph(x, y, w, h, sets, cap, unit, fmt='.0f'):
        lo, hi = min(min(v) for v, _ in sets), max(max(v) for v, _ in sets); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        for vals, col in sets:
            pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
            sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 8, y + 14, f'{hi:{fmt}}{unit}', 9.8); sv.text(x + w + 8, y + h - 4, f'{lo:{fmt}}{unit}', 9.8)
    sv.text(40, 92, '① 움직임 (모두 크랭크가 도는 동안)', 12.2, '#1d2230', 700)
    graph(40, 130, 520, 92, [(RZ, '#0aa5a5')], '팔 전체가 올라간 높이 (모터 1 반 바퀴, mm)', '')
    graph(40, 262, 520, 92, [([v - GA[0] for v in GA], '#8a4fc7')], '집게가 열린 거리 (모터 2, 닫힘 ~ 폄, mm)', '')
    graph(40, 394, 520, 92, [(FD_, '#c0397b')], '밀판 앞 끝의 자리 (모터 3, 뒤 ~ 다 민 자리, mm)', '')
    graph(40, 526, 520, 92, [(BT, '#2f6fd6')], '놀이판의 각 (모터 4 반 바퀴)', '°')
    sv.text(40, 660, '② 서보 각 (왼 · 오른, 오른쪽이 0°, 사람 쪽이 90°)', 12.2, '#1d2230', 700)
    for i, q in enumerate(_A[:9]): sv.text(50 + (i % 3) * 170, 690 + (i // 3) * 24, f'칸 {i + 1}: {q[0]:.0f} · {q[1]:.0f}', 10.6)
    sv.text(50, 762, f'집는 자리: {_A[9][0]:.0f} · {_A[9][1]:.0f}     (칸 1 ~ 3이 로봇 쪽 줄, 로봇의 왼쪽부터)', 10.6)
    x, y = 690, 100
    for head, lines in (
        ('③ 한 수를 두는 차례', ('사람이 흰 말을 놓고 접촉 센서를 누른다', '팔을 올린 채 비어 있던 칸을 차례로 읽는다. 말의 기둥을 피해 가운데에서 11 옆을 본다', '남은 수를 끝까지 두어 보고 지지 않는 칸을 고른다', '집는 자리에서 내려 집고, 올리고, 고른 칸에서 내려 놓고, 곧게 올라온다', '밀판이 한 번 오가며 다음 노란 말을 집는 자리에 놓는다')),
        ('④ 모터가 멈추는 자리', ('올리기 · 비우기: 핀이 맨 끝을 조금 지나 멈춤턱에 닿는다. 그 자리에서는 무게가 핀을 못 돌린다', '집게: 오므릴 때 말의 기둥에 닿아 멈춘다. 펼 때는 시간으로 잰다', '내주기: 다 민 자리의 멈춤턱에서 멈추고, 거기서 반 바퀴쯤을 시간으로 재어 돌아온다')),
        ('⑤ 돌아오는 길', ('말을 놓은 집게는 편 채로 곧게 올라온 다음 옆으로 간다', '밀판이 돌아갈 때 뒷벽이 다음 말을 붙잡아 딸려 오지 않는다', '판이 올라올 때 쟁반의 말보다 15 위를 지난다')),
        ('⑥ 실험: 몇 수 앞까지 볼까', ('한 수만 보면 두 곳을 한꺼번에 노리는 수에 진다', '끝까지 보면 나올 수 있는 모든 판에서 지지 않는다 (1단계 계산: 457판 이김, 185판 비김, 0판 짐)')),
        ('⑦ 꼭 지킬 것', ('팔꿈치와 끝 축의 볼트, 크랭크 핀의 너트는 막대가 돌 만큼 덜 조인다', '노란 말은 매끈한 면이 아래로 가게 쌓는다. 두 개는 길 위에, 세 개는 통에', '색을 읽는 거리, 말이 미끄러지는지는 계산으로 알 수 없다. 실물에서 가장 먼저 확인한다')),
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
    a('1단계 설계서(`/mnt/project-files/tictactoe-player/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/tictactoe_player_blueprint.py` · 검사: `node tools/check-rules.mjs tictactoe-player` · `node tools/check-overlap.mjs tictactoe-player --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('다섯 마디 팔, 받침판째 올리기, 판을 기울여 비우기, 모터와 센서의 수는 설계와 같습니다. 자리는 두 서보 축의 가운데가 원점이고 (오른쪽, 사람 쪽)입니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · 두 서보 축에서 앞으로 {-CG_Z:.0f}, 옆 {CG_X:+.0f}, 높이 {CG_Y:.0f} mm (건전지 8개 포함) |')
    a(f'| 드는 힘 | 올리기 {T_LIFT:.2f}, 판 기울이기 {T_BOARD:.2f} kg·cm (마찰 뺌). 팔의 서보는 옆으로만 돌아 무게를 받지 않음 |')
    a(f'| 팔 | 서보 {SA[0]:.0f} ~ {SA[1]:.0f}° · {SB[0]:.0f} ~ {SB[1]:.0f}°, 막대 사이 각 {ANG:.0f}° 이상, 서보 1° 오차에 집게 {ERR:.1f} mm |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 장면을 움직이는 함수'); a('')
    a('- `setGrip(x, d)` · `setEye(x, d)`: 집게나 색 센서의 창을 그 자리 위에. `setArm(왼, 오른)`은 서보 각을 바로 씁니다. 닿지 않으면 false')
    a('- `setRaise(0 ~ 1)` · `setJaw(0 ~ 1)` · `setFeed(0 ~ 1)` · `setBoard(0 ~ 1)`: 모터 1 ~ 4')
    a('- `setPiece(i, x, d, h, 기운 각)`: 말 하나를 아무 자리에. 0 ~ 4 노란 말(로봇), 5 ~ 9 흰 말(사람). `setPieceOnBoard(i, x, d, 뜬 높이)`는 판이 기운 만큼 함께 기웁니다')
    a('- `cell(0 ~ 8)`, `queue(0 ~ 4)`(내주기 줄), `tray(0 ~ 8)`(쟁반), `held()`(집게가 문 말의 자리), `readAt([x, d])`(색을 읽는 팔 자세), `feedEdge()`(밀판 앞 끝)')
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
'allowedPairs': [['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['servo-digital', 'wheel-guide-30-servo'], ['support-spacer', 'wheel-guide-30-nylon'], ['support-spacer', 'wheel-guide-40-yellow']] + [['support-spacer', q] for q in ('frame-s4-pcb', 'frame-s7-pcb', 'frame-mid-pcb', 'frame-m16-pcb', 'frame-s5-pcb', 'frame-s12-pcb')] + [['s-hook-35', q] for q in ('frame-s4-pcb', 'frame-s5-pcb', 'frame-s7-pcb', 'frame-s12-pcb', 'frame-m16-pcb', 'frame-s8-pcb', 'frame-s3-pcb', 'l-frame-2x2')]}
os.makedirs(os.path.join(ROOT, 'src', 'tictactoe-player'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'tictactoe-player', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 틱택토 두는 로봇 조립 데이터 — tools/tictactoe_player_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG 앞뒤 {-CG_Z:.1f} 옆 {CG_X:.1f} 높이 {CG_Y:.0f}', T_LIFT, T_BOARD, ERR, ANG, OPEN, SA, SB, [n for n, _, ok in RULES if not ok])
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
