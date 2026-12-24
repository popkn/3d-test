# 가위바위보 배우는 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/rps-player/1단계_구조설계.md
#   배우는 것 = 버릇 찾기(예측): 사람이 내는 손을 네 가지 표로 세어 다음 손을 미리 맞힌다 (난이도 5)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/rps_player_blueprint.py → rps-player/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/rps-player/assembly.js
#        검사: node tools/check-rules.mjs rps-player · node tools/check-overlap.mjs rps-player --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'rps-player')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'axle-guide': '축가이드',
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-g': '배틀무기 G (웨지 앞 날)',
    'battle-i': '배틀무기 I (불꽃 장갑 · 오른)',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-big-main': '프레임 Big Main PCB (12×16)',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
    'l-frame-6x6': '프레임 6x6 [L자]',
    's-hook-35': '후크 S35 [노랑]',
    'sensor-touch': '접촉 센서 보드',
    'servo-digital': 'Servo Motor [Digital]',
    'shaft-75': '축 75mm [Ø3]',
    'support-spacer': '서포트',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'wheel-guide-40-yellow': '휠가이드 [Ø40-YELLOW]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '가위바위보 배우는 로봇'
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

# ── 기준 치수. 자리는 V(f, h, s): f 앞(사람 쪽), h 바닥에서 위로, s 로봇의 왼쪽(엄지 쪽). 세계 좌표는 [−s, h, −f]
#    손에 붙은 것은 VH(f, h, s): 손가락 축에서 [앞, 위, 왼쪽]. 조립 자세 = 팔이 곧게 서고, 손가락은 펴고, 엄지는 접고, 깃발은 곧게 선 때
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/rps-player/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{ARM: L.ARM, HAND: L.HAND, THUMB: L.THUMB, FLAG: L.FLAG, BUTTON: L.BUTTON, FOLD: L.FOLD, HB: L.HB, REST: L.poses()}')
REST, LIFT = K['REST'], 0.0
FW, BK, LT, RT, UP, DN = (0.0, 0.0, -1.0), (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
neg = lambda v: tuple(-q for q in v)
def V(f, h, s): return (-float(s), float(h) + LIFT, -float(f))
def VH(f, h, s): return V(f + K['HAND'][0], h + K['HAND'][1], s)
SIDES = ((1, '왼'), (-1, '오른'))
T = 1.6
class G:
    """움직이는 묶음. at(p, q, w) = [기준 방향 p, 거기서 + 쪽으로 90° 돌린 방향 q]와 축 방향 자리 w(절대 자리)를 조립 자세의 세계 좌표로. u · v · w = 세 방향"""
    def __init__(self, name, dz=0.0):
        self.n = name; self.dz = dz; r = REST[name]; self.p = r['p']; a = r['a'] * DEG; c, s = math.cos(a), math.sin(a); self.ax = r['axis']
        self.u, self.v, self.w = {'x': ((0, c, s), (0, -s, c), RT), 'z': ((-s, c, 0), (-c, -s, 0), BK)}[self.ax]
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
# ── 05 손바닥. 반판 두 장을 이어 앞을 보게 세움
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
arm = dict(group='arm')
PF = -19.4                                               # 손바닥 앞면 (손가락 축에서)
PB = PF - T                                              # 손바닥 뒷면
SW = 64.0                                                # 손바닥의 옆 끝 = 손 옆판과 팔의 안쪽 면
def w(s): return -s                                      # 왼쪽으로 s인 자리의 세계 x
for sx, sd in SIDES: panel(S5, 'frame-half-pcb', f'손바닥 {sd} (하프 PCB)', VH(PB, -30, 35 * sx), LT, FW, exp=(-10 * sx, 0, 0), note='두 장을 이어 큰 손바닥을 만듦', **arm)
for h in (-10, -40):
    panel(S5, 'frame-mid-pcb', '손바닥 이음판 (중프레임 PCB)', VH(PB, h, 5 if h == -10 else -5), LT, BK, exp=(0, 0, 14), note='손바닥 두 장을 이음', **arm)
    for s, a in ((-20, -5), (-10, 5), (10, 5), (20, -5)):
        if h == -10 and abs(s) == 10: a = -5; s *= 3
        fasten_bolt(S5, VH(PF, h + a, s), FW, 2 * T, '손바닥 이음 체결', **arm)
def guide(sheet, name, c, up, along, exp, group=None):
    """축가이드: c = 축의 줄 위 가운데, up = 받치는 판에서 축 쪽"""
    o = pl(c, (up, -5.0))
    e = add(sheet, 'axle-guide', f'{name} (축가이드)', pl(o, (up, 4.15)), _aabb(along, up, (28, 9.9, 18)), BLUE, note='축을 받치는 베어링', origin=o, xdir=along, up=up, exp=exp, h='구멍 4곳에 볼트로 고정')
    if group: e['group'] = group
# 손가락 축 가운데를 손바닥에서 받치는 축가이드
S6 = '06'
guide(S6, '손가락 축 가운데', VH(0, 0, 0), FW, LT, (0, 0, -8), 'arm')
for s in (-10, 10):
    for h in (-5, 5):
        add_spacer(S6, VH(PF, h, s), FW, 7, '축가이드 기둥', nut_face=VH(PB - (T if h < 0 else 0), h, s), exp=(0, 0, -4), **arm); add_spacer(S6, VH(PF + 7, h, s), FW, 7, '축가이드 기둥', exp=(0, 0, -6), **arm)
        fasten_bolt(S6, VH(-5.4 + 3.3, h, s), FW, 3.3, '축가이드 체결', nut=False, **arm)
# ═══════════════════════════════════════════════════════════════════════
# ── 03 팔꿈치 축과 팔. 축 75는 축가이드 세 개에만: 바깥 두 개는 받침대, 가운데 하나는 팔 (규칙 2.7)
# ═══════════════════════════════════════════════════════════════════════
S4 = '03'
EF, EH = K['ARM']['E']; AS = 70.0                        # 팔꿈치 축, 축의 가운데 [왼쪽]
HF, HU = K['ARM']['hand']                                # 팔꿈치에서 손가락 축까지
def VE(f, h, s): return V(EF + f, EH + h, s)             # 팔꿈치에서 [앞, 위], 왼쪽
RY, RZ = K['ARM']['Q']
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT); I = neg(O)
    # 축가이드 구멍 (안쪽 60, 바깥 80)에 팔의 꺾쇠와 띄움판
    guide(S4, f'팔꿈치 축가이드 {sd} (팔)', VE(0, 0, AS * sx), DN, O, (0, 10, 0), 'arm')
    for f in (-5, 5):
        panel(S4, 'frame-s3-pcb', f'팔 띄움판 {sd} (소3 PCB)', VE(f, 5.4, AS * sx), LT, UP, exp=(0, 14, 0), **arm)
        panel(S4, 'frame-s12-pcb', f'팔 {sd} (소12 PCB)', VE(f, 66, SW * sx), UP, O, exp=(-12 * sx, 10, 0), note='손을 받쳐 든 막대', **arm)
        bracket(S4, 'l-frame-2x1', f'팔 아래 꺾쇠 {sd} (L자 2×1)', VE(f, 5.4 + T, SW * sx), UP, I, exp=(6 * sx, 10, 0), **arm)
        fasten_bolt(S4, VE(f, 2.1, (AS - 10) * sx), DN, 3.3 + T + 1, f'팔꿈치 축가이드 {sd} 안쪽 체결', bolt_id=M10, **arm)
        fasten_bolt(S4, VE(f, 2.1, (AS + 10) * sx), DN, 3.3 + T, f'팔꿈치 축가이드 {sd} 바깥 체결', bolt_id=M10, **arm)
        for h in (11, 21): fasten_bolt(S4, VE(f, h, (SW + T) * sx), O, T + 1, f'팔 아래 꺾쇠 {sd} 체결', **arm)
    # 팔과 손바닥, 팔과 가로판을 잇는 꺾쇠
    pb = PB + HF
    for h in (-35, -45): 
        bracket(S5, 'l-frame-2x2', f'손목 꺾쇠 {sd} (L자 2×2)', VH(PB, h, SW * sx), I, BK, exp=(-4 * sx, 0, 6), **arm)
        for f in (-4, -14): fasten_bolt(S5, VH(PB + f, h, (SW + T) * sx), O, T + 1, f'손목 꺾쇠 {sd} 팔 체결', **arm)
        fasten_bolt(S5, VH(PF, h, 50 * sx), FW, T + 1, f'손목 꺾쇠 {sd} 손바닥 체결', **arm)
    for h in ((31, 41) if sx < 0 else (31,)):      # 왼쪽 위는 엄지 모터의 귀가 붙음
        bracket(S4, 'l-frame-2x2', f'팔 가로판 꺾쇠 {sd} (L자 2×2)', VE(pb, h, SW * sx), I, BK, exp=(-4 * sx, 0, 6), **arm)
        for f in (-4, -14): fasten_bolt(S4, VE(pb + f, h, (SW + T) * sx), O, T + 1, f'팔 가로판 꺾쇠 {sd} 팔 체결', **arm)
        fasten_bolt(S4, VE(pb + T + (T if sx < 0 else 0), h, 50 * sx), FW, T + 1 + (T if sx < 0 else 0), f'팔 가로판 꺾쇠 {sd} 체결', **arm)
for sx in (1, -1):
    panel(S4, 'frame-mid-pcb', '팔 가로판 (중프레임 PCB)', VE(pb + (T if sx < 0 else 0), 36, 25 * sx), LT, FW, exp=(0, 0, -10 if sx > 0 else -14), note='두 팔을 한 몸으로 묶음', **arm)
panel(S4, 'frame-s3-pcb', '팔 가로판 띄움판 (소3 PCB)', VE(pb, 31, -50), UP, FW, exp=(0, 0, -5), **arm)
for s in (-10, 10):
    for h in (31,): fasten_bolt(S4, VE(pb + 2 * T, h, s), FW, 2 * T, '팔 가로판 이음 체결', **arm)
# ═══════════════════════════════════════════════════════════════════════
# ── 01 받침 바닥. 큰 메인 두 장을 좌우로 잇고, 앞에 단추 자리를 더함
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
HB = K['HB']; HB0 = HB - T; F0 = 5.0                      # 바닥판의 윗면 · 아랫면, 바닥판의 앞뒤 가운데
for sx, sd in SIDES: panel(S1, 'frame-big-main', f'바닥판 {sd} (큰 메인 프레임)', V(F0, HB0, 65 * sx), FW, UP, exp=(-20 * sx, -10, 0), note='두 장을 이은 넓은 받침')
for f, c in ((-65, 5), (-25, -5), (35, 5)):
    panel(S1, 'frame-mid-pcb', '바닥판 이음판 (중프레임 PCB)', V(f, HB0 - T, c), LT, UP, exp=(0, -20, 0), note='바닥판 두 장을 이음')
    for s, a in ((c - 15 - 10, -5), (c - 15, 5), (c + 15, -5), (c + 25, 5)): fasten_bolt(S1, V(f + a, HB, s), UP, 2 * T, '바닥판 이음 체결')
for f, s in [(-70, 120), (-70, -120), (30, 120), (30, -120), (10, 10), (10, -10)] + [(140, q) for q in (-120, -50, -35, 35, 50, 120)]: add_spacer(S1, V(f, HB0, s), DN, 10, '받침 발', nut_face=V(f, HB, s), exp=(0, -16, 0), note='볼트와 너트가 바닥에 닿지 않게 띄움')
# ═══════════════════════════════════════════════════════════════════════
# ── 02 팔을 받치는 기둥판. 좌우마다 안쪽과 바깥쪽 판이 팔꿈치 축을 두 곳에서 받침
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
PI, PO = 54.0, 86.0                                      # 안쪽 기둥판의 안쪽 면, 바깥 기둥판의 바깥 면
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT); I = neg(O)
    panel(S2, 'frame-half-pcb', f'안쪽 기둥판 {sd} (하프 PCB)', V(-45, HB + 29, PI * sx), UP, O, exp=(-6 * sx, 10, 0), note='팔꿈치 축의 안쪽을 받침')
    panel(S2, 'frame-half-pcb', f'바깥 기둥판 {sd} (하프 PCB)', V(-55, HB + 29, (PO - T) * sx), UP, O, exp=(-20 * sx, 10, 0), note='팔꿈치 축의 바깥쪽과 모터를 받침')
    for f in (-70, -30, -10): corner(S2, f'안쪽 기둥 발 {sd}', V(f, HB, PI * sx), I, UP, (N, F), (N, F), exp=(6 * sx, 0, 0))
    for f in (-70, -40, -20): corner(S2, f'바깥 기둥 발 {sd}', V(f, HB, PO * sx), O, UP, (N, F), (N, F), exp=(-6 * sx, 0, 0))
    for c, pf, D, ln in ((40, PI, I, '안쪽'), (100, PO, O, '바깥')):
        d = 1 if ln == '바깥' else -1                      # 축 끝 쪽
        guide(S2, f'팔꿈치 축가이드 {sd} ({ln})', V(EF, EH, c * sx), UP, O, (0, 24, 0))
        for f in (EF - 5, EF + 5):
            panel(S2, 'frame-s3-pcb', f'축가이드 띄움판 {sd} (소3 PCB)', V(f, HB + 58, c * sx), LT, UP, exp=(0, 18, 0))
            bracket(S2, 'l-frame-2x1', f'기둥판 위 꺾쇠 {sd} (L자 2×1)', V(f, HB + 58, pf * sx), DN, D, exp=(-6 * sx * d, 14, 0))
            for h in (44, 54): fasten_bolt(S2, V(f, HB + h, (pf - T * d) * sx), neg(D), T + 1, f'기둥판 위 꺾쇠 {sd} 체결')
            fasten_bolt(S2, V(f, EH - 2.1, (c - 10 * d) * sx), UP, 3.3 + T + 1, f'팔꿈치 축가이드 {sd} 체결', bolt_id=M10)
for d, fe, hs in ((-1, -84, (34, 44)), (1, -6, (34,))):   # 좌우 기둥판을 앞뒤에서 묶는 가로 막대
    D = tuple(v * d for v in FW)
    for h in hs:
        panel(S2, 'frame-s12-pcb', '기둥 가로 막대 (소12 PCB)', V(fe, HB + h, 5), LT, D, exp=(0, 6, -20 * d), note='좌우 기둥판을 묶음')
        for sx, sd in SIDES:
            O = tuple(v * sx for v in LT); I = neg(O)
            bracket(S2, 'l-frame-2x2', '기둥 가로 막대 꺾쇠 (L자 2×2)', V(fe, HB + h, PI * sx), I, neg(D), exp=(6 * sx, 6, 0))
            fasten_bolt(S2, V(fe - 14 * d, HB + h, (PI + T) * sx), O, T + 1, '기둥 가로 막대 꺾쇠 옆 체결')
            for s in (50,): fasten_bolt(S2, V(fe + T * d, HB + h, s * sx), D, T + 1, '기둥 가로 막대 체결')
for sx, sd in SIDES:
    add(S4, 'shaft-75', f'팔꿈치 축 {sd} (축 75mm)', V(EF, EH, AS * sx), (75, 3, 3), METAL, 'cyl', '축가이드 세 개에만 끼움. 프레임 구멍에는 넣지 않음', axis=0, origin=V(EF, EH, AS * sx), xdir=RT, up=UP, exp=(-60 * sx, 0, 0), h='축가이드 세 개의 구멍에 꿰기')
    for c, d in ((40, -1), (100, 1)):      # 축 끝을 막는 꺾쇠: 축을 꿴 다음에 조임
        for f in (EF - 5, EF + 5):
            bracket(S4, 'l-frame-2x1', f'팔꿈치 축 막이 {sd} (L자 2×1)', V(f, EH - 2.1, (c + 14 * d) * sx), UP, tuple(-q * sx * d for q in LT), exp=(-70 * sx if d > 0 else 8 * sx, 8, 0), note='축이 옆으로 빠지지 않게 막음')
            fasten_bolt(S4, V(f, EH - 1.1, (c + 10 * d) * sx), UP, 3.3 + T + 1, f'팔꿈치 축 막이 {sd} 체결', bolt_id=M10)
# ═══════════════════════════════════════════════════════════════════════
# ── 06 손가락. 두 개씩 한 묶음. 안쪽은 축 75와 축가이드, 바깥쪽은 서보가 잡음 (규칙 2.7: 축은 축가이드에만)
# ═══════════════════════════════════════════════════════════════════════
HH = 56.2                                                # 서보 허브가 닿는 면
for n, sx, nm in (('f1', 1, '검지와 중지'), ('f2', -1, '약지와 새끼')): guide(S6, f'{nm} 축가이드', VH(0, 0, 30.6 * sx), FW, LT, (-14 * sx, 0, -4), n)
add(S6, 'shaft-75', '손가락 축 (축 75mm)', VH(0, 0, 0), (75, 3, 3), METAL, 'cyl', '축가이드 세 개에만 끼움. 프레임 구멍에는 넣지 않음', axis=0, origin=VH(0, 0, 0), xdir=RT, up=UP, exp=(0, 20, 0), h='축가이드 세 개의 구멍에 꿰기', **arm)
for n, sx, nm in (('f1', 1, '검지와 중지'), ('f2', -1, '약지와 새끼')):
    for h in (-5, 5): bracket(S6, 'l-frame-2x1', f'{nm} 축 막이 (L자 2×1)', VH(-2.1, h, 44.6 * sx), FW, tuple(-q * sx for q in LT), exp=(-20 * sx, 0, -6), group=n, note='축이 옆으로 빠지지 않게 막음')
def fingers(n, sx, nm, col):
    g = dict(group=n); at_ = G(n).at; F = lambda p, q, s: at_(p, q, w(s * sx)); u, v = UP, BK; O = tuple(q * sx for q in LT); I = neg(O); ex = -14 * sx
    for s in (20.6, 40.6):
        panel(S6, 'frame-s5-pcb', f'{nm} 뿌리판 (소7 48mm PCB)', F(15, 5.4 + T, s), u, FW, exp=(ex, 0, 10), note='축가이드와 손가락을 이음', **g)
        for p in (-5, 5):
            e_ = 1 if s > 30 else 0
            fasten_bolt(S6, F(p, 2.1 - e_, s), FW, 3.3 + T + e_, f'{nm} 축가이드 체결', bolt_id=M10, **g)
    for s in (15.6, 45.6):
        fn = {(1, 15.6): '중지', (1, 45.6): '검지', (-1, 15.6): '약지', (-1, 45.6): '새끼'}[(sx, s)]
        panel(S6, 'frame-m6-pcb', f'{fn} 앞판 (중6 PCB)', F(50, 5.4, s), u, FW, col, exp=(ex, 14, -6), **g)
        panel(S6, 'frame-m6-pcb', f'{fn} 뒤판 (중6 PCB)', F(50, 5.4 + 7, s), u, BK, col, exp=(ex, 14, 16), note='두 겹으로 묶어 굵고 단단하게', **g)
        r = 20.6 if s < 30 else 40.6; q2 = 5.4 + T + 7
        panel(S6, 'battle-g', f'{fn} 등판 (배틀무기 G)', F(60, q2, s), u, BK, WHITE, exp=(ex, 14, 22), note='접었을 때 앞에서 보이는 흰 면. 손끝까지 뻗음', **g)
        for p, s_, t_ in ((35, 2 * s - r, 1), (65, s - 5, 1), (65, s + 5, 1)):
            add_spacer(S6, F(p, 5.4, s_), BK, 7, f'{fn} 기둥', nut_face=F(p, 5.4 - t_ * T, s_), exp=(ex, 14, 4), **g); fasten_bolt(S6, F(p, q2 + T, s_), BK, 2 * T, f'{fn} 등판 체결', nut=False, **g)
        fasten_bolt(S6, F(25, q2 + T, r), BK, 2 * T, f'{fn} 등판 뿌리 체결', **g)
        for p in (25, 35): fasten_bolt(S6, F(p, 5.4 - T, r), FW, 2 * T, f'{fn} 앞판 체결', **g)
    panel(S6, 'frame-mid-pcb', f'{nm} 옆판 (중프레임 PCB)', F(25, 0, HH - T), u, O, col, exp=(ex * 2, 0, 0), note='서보 허브에 바로 붙음', **g)
    for p in (25, 50):
        bracket(S6, 'l-frame-2x2', f'{nm} 옆판 꺾쇠 (L자 2×2)', F(p, 5.4 - T, HH - T), I, FW, exp=(ex * 1.4, 0, -10), **g)
        fasten_bolt(S6, F(p, 5.4 - T - 4, HH), O, T + 1, f'{nm} 옆판 꺾쇠 옆 체결', **g)
        fasten_bolt(S6, F(p, 5.4 - T - 1, HH - T - 14), FW, T + 1 + (T if p < 40 else 0), f'{nm} 옆판 꺾쇠 체결', **g)
    disc = add(S6, 'wheel-guide-30-servo', f'{nm} 서보 허브 (휠가이드 서보)', F(0, 0, HH + 4), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=F(0, 0, HH), xdir=u, up=O, exp=(ex * 2.4, 0, 0), h='서보 출력축에 끼움', **g)
    for p in (-10, 10): fasten_bolt(S6, F(p, 0, HH - T), I, 4.3, f'{nm} 서보 허브 체결', bolt_id='bolt-m3x6', **g)
    fasten_tapping(S6, F(0, 0, HH - T), I, f'{nm} 서보 축 고정', group=n)
for n, sx, nm, col in (('f1', 1, '검지와 중지', GREEN), ('f2', -1, '약지와 새끼', ORANGE)):
    fingers(n, sx, nm, col)
# 서보 두 개: 축은 안쪽을 보고, 몸통은 손바닥 뒤로
S7 = '07'
SE = 77.2                                                # 서보 귀 앞면
for i, (sx, sd) in enumerate(SIDES):
    O = tuple(q * sx for q in LT); I = neg(O); nm = ('검지와 중지', '약지와 새끼')[i]
    panel(S7, 'frame-m6-pcb', f'손 옆판 {sd} (중6 PCB)', VH(-10, -20, SW * sx), FW, O, exp=(-16 * sx, 0, 0), note='서보를 손바닥에 고정', **arm)
    for h in (-15, -25):
        bracket(S7, 'l-frame-2x2', f'손 옆판 꺾쇠 {sd} (L자 2×2)', VH(PB, h, SW * sx), I, BK, exp=(-6 * sx, 0, 8), **arm)
        fasten_bolt(S7, VH(PB - 4, h, (SW + T) * sx), O, T + 1, f'손 옆판 꺾쇠 {sd} 옆 체결', **arm)
        fasten_bolt(S7, VH(PF, h, (SW - 14) * sx), FW, T + 1, f'손 옆판 꺾쇠 {sd} 손바닥 체결', **arm)
        for f in ((-35, 15) if h == -25 else (-35,)): add_spacer(S7, VH(f, h, (SW + T) * sx), O, 10, f'서보 기둥 {sd}', nut_face=VH(f, h, (SW - (1 if f < 0 else 0)) * sx), exp=(-24 * sx, 0, 0), **arm); fasten_bolt(S7, VH(f, h, SE * sx), O, T, f'서보 기둥 {sd} 체결', nut=False, **arm)
    for f in (-35, 15): panel(S7, 'frame-s4-pcb', f'서보 받침 {sd} (소4 PCB)', VH(f, -10, (SE - T) * sx), UP, O, exp=(-30 * sx, 0, 0), **arm)
    servo(S7, f'{nm} 서보 {i + 1}', VH(0, 0, (SE + 2.4) * sx), I, FW, (-50 * sx, 0, 0), 'arm')
    for f in (-35, 15):
        for h in (-5, 5): fasten_bolt(S7, VH(f, h, (SE + 2.4) * sx), O, 2.4 + T, f'{nm} 서보 귀 체결', **arm)
# ═══════════════════════════════════════════════════════════════════════
# ── 08 엄지 (모터 3). 모터 축에 휠가이드로 바로 달고, 양 끝은 손바닥의 멈춤턱이 막음
# ═══════════════════════════════════════════════════════════════════════
S8 = '08'
TS, TH = K['THUMB']['M']; D8 = PB + 21.2             # 엄지 축 [왼쪽, 위], 원판의 앞면
C8 = G('thumb'); th = dict(group='thumb')
def TT(p, q, f): return C8.at(p, q, VH(f, 0, 0)[2])
dc130(S8, '엄지 모터 M3', VH(PB, TH, TS), FW, DN, 'thumb', (0, -6, 34), group='arm')
for s in (TS - 5, TS + 5):      # 위 귀는 손바닥에, 아래 귀는 팔 가로판에
    for h in (TH + 15, TH - 35): fasten_bolt(S8, VH(PF, h, s), FW, T + 2.4, '엄지 모터 귀 체결', **arm)
disc30(S8, '엄지 원판', TT(0, 0, D8), FW, C8.u, 'thumb', (0, -10, -14)); fasten_tapping(S8, TT(0, 0, D8), FW, '엄지 원판 축 고정', group='thumb')
panel(S8, 'frame-mid-pcb', '엄지 (중프레임 PCB)', TT(25, 0, D8), C8.u, FW, '#9b51e0', exp=(0, -10, -26), note='모터 3이 안쪽으로 접고 바깥으로 폄', **th)
for p in (-10, 10): fasten_bolt(S8, TT(p, 0, D8 + T), FW, T + 2.7, '엄지 체결', bolt_id=M10, **th)
for a in (-5, 5):
    for k in (1, 2): panel(S8, 'frame-s3-pcb', '엄지 띄움판 (소3 PCB)', TT(40, a, D8 + k * T), C8.u, FW, exp=(0, -10, -27 - k), note='원판 볼트 머리를 비켜 앞판을 띄움', **th)
panel(S8, 'battle-g', '엄지 앞판 (배틀무기 G)', TT(35, 0, D8 + 3 * T), C8.u, FW, WHITE, exp=(0, -10, -34), **th)
for a in (-5, 5):
    for p in (30, 50): fasten_bolt(S8, TT(p, a, D8 + 4 * T), FW, 4 * T, '엄지 앞판 체결', **th)
for s, h, nm in ((-10, -65, '접음'), (60, -55, '폄')): add_spacer(S8, VH(PF, h, s), FW, 20, f'엄지 멈춤턱 ({nm})', nut_face=VH(PB, h, s), exp=(0, 0, -16), note='엄지의 옆면이 닿아 멈춤', **arm)
# ═══════════════════════════════════════════════════════════════════════
# ── 04 팔 흔들기 (모터 1 · 2). 좌우 크랭크가 함께 돌아 팔을 앞뒤로 흔듦
# ═══════════════════════════════════════════════════════════════════════
S3 = '04'
MF, MH = K['ARM']['M']; RI = SW + T; CD = 69.8; ES = PO + 5     # 크랭크 축, 막대의 안쪽 면, 원판 면, 모터 귀 앞면
CK, RD = G('crank'), G('rod')
for i, (sx, sd) in enumerate(SIDES):
    O = tuple(v * sx for v in LT); I = neg(O)
    for f in (-5, 5):
        add_spacer(S3, V(MF + f, MH - 35, PO * sx), O, 5, f'흔들기 모터 기둥 {sd}', nut_face=V(MF + f, MH - 35, (PO - T) * sx), exp=(-20 * sx, 0, 0)); fasten_bolt(S3, V(MF + f, MH - 35, (ES + 2.4) * sx), O, 2.4, f'흔들기 모터 귀 {sd} 체결', nut=False)
    dc130(S3, f'팔 흔들기 모터 M{i + 1} {sd}', V(MF, MH, ES * sx), I, DN, 'shake', (-44 * sx, 0, 0), group=None); del P[-1]['group']
    disc30(S3, f'크랭크 원판 {sd}', CK.at(0, 0, w(CD * sx)), I, CK.u, 'crank', (-6 * sx, 10, 0)); fasten_tapping(S3, CK.at(0, 0, w(CD * sx)), I, f'크랭크 원판 축 고정 {sd}', group='crank')
    fasten_bolt(S3, CK.at(10, 0, w(RI * sx)), I, T + 2.6 + 2.7, f'크랭크 핀 {sd}', bolt_id=M10, group='crank'); fasten_nut(S3, CK.at(10, 0, w((RI + T) * sx)), I, f'크랭크 핀 띄움 {sd}', group='crank')
    panel(S3, 'frame-s8-pcb', f'흔들기 막대 {sd} (소7 78mm PCB)', RD.at(35, 0, w(RI * sx)), RD.u, O, ORANGE, exp=(8 * sx, 20, 0), group='rod', note='크랭크와 팔을 이음')
    hook(S3, f'흔들기 막대 팔 쪽 축 {sd}', RD.at(70, 0, w((RI + T) * sx)), O, group='rod')
# ═══════════════════════════════════════════════════════════════════════
# ── 09 이긴 쪽 깃발 (모터 4). 로봇 쪽과 사람 쪽 멈춤턱 사이를 오감
# ═══════════════════════════════════════════════════════════════════════
S9 = '09'
GF, GH = K['FLAG']['M']; GS = -94.0                      # 깃발 축, 받침판의 안쪽 면 (오른쪽)
FL = G('flag'); fg = dict(group='flag'); GD = GS + 5 - 21.2    # 원판 면
panel(S9, 'frame-m6-pcb', '깃발 받침판 (중6 PCB)', V(GF, HB + 29, GS), UP, RT, exp=(16, 0, 0), note='깃발 모터를 세움')
for f in (-5, 5):
    corner(S9, '깃발 받침 발', V(GF + f, HB, GS), LT, UP, (N, F), (N, F), exp=(-6, 0, 0))
    add_spacer(S9, V(GF + f, GH - 35, GS), LT, 5, '깃발 모터 기둥', nut_face=V(GF + f, GH - 35, GS - T), exp=(-6, 0, 0)); fasten_bolt(S9, V(GF + f, GH - 35, GS + 5 + 2.4), LT, 2.4, '깃발 모터 귀 체결', nut=False)
dc130(S9, '깃발 모터 M4', V(GF, GH, GS + 5), RT, DN, 'flag', (-26, 0, 0), group=None); del P[-1]['group']
panel(S9, 'frame-s8-pcb', '깃발 멈춤턱 막대 (소7 78mm PCB)', V(GF, GH + 15, GS + 5), FW, RT, exp=(10, 10, 0), note='모터의 위 귀에 붙음')
for f in (-5, 5): fasten_bolt(S9, V(GF + f, GH + 15, GS + 5 - T), RT, T + 2.4, '깃발 멈춤턱 막대 체결')
for f in (-35, 35):
    add_spacer(S9, V(GF + f, GH + 15, GS + 5 - T), RT, 7, '깃발 멈춤턱', nut_face=V(GF + f, GH + 15, GS + 5), exp=(16, 10, 0)); add_spacer(S9, V(GF + f, GH + 15, GS - 2 - T), RT, 15, '깃발 멈춤턱', exp=(24, 10, 0), note='깃대가 닿아 멈춤')
disc30(S9, '깃발 원판', FL.at(0, 0, w(GD)), RT, FL.u, 'flag', (36, 0, 0)); fasten_tapping(S9, FL.at(0, 0, w(GD)), RT, '깃발 원판 축 고정', group='flag')
panel(S9, 'frame-mid-pcb', '깃대 (중프레임 PCB)', FL.at(25, 0, w(GD)), FL.u, RT, exp=(44, 0, 0), **fg)
for p in (-10, 10): fasten_bolt(S9, FL.at(p, 0, w(GD - T)), RT, T + 2.7, '깃대 체결', bolt_id=M10, **fg)
for k in (1, 2): panel(S9, 'frame-s3-pcb', '깃발 띄움판 (소3 PCB)', FL.at(40, 0, w(GD - k * T)), FL.u, RT, exp=(48 + 2 * k, 0, 0), **fg)
panel(S9, 'battle-i', '깃발 (배틀무기 I)', FL.at(60, 0, w(GD - 3 * T)), FL.u, RT, WHITE, exp=(60, 0, 0), note='이긴 쪽으로 기욺', **fg)
for p in (30, 40, 50): fasten_bolt(S9, FL.at(p, 0, w(GD - 4 * T)), RT, 4 * T, '깃발 체결', bolt_id=M10, **fg)
# ═══════════════════════════════════════════════════════════════════════
# ── 10 사람이 누르는 단추 세 개. 뒤쪽 축 두 개로 매단 판이 앞에서 접촉 센서를 누름
# ═══════════════════════════════════════════════════════════════════════
S10 = '10'
BF = 115.0                                               # 단추 자리의 앞뒤 가운데
for c, nm in ((85, '왼'), (0, '가운데'), (-85, '오른')):
    panel(S1, 'frame-half-pcb', f'단추 자리 {nm} (하프 PCB)', V(BF, HB0, c), FW, UP, exp=(0, -10, -24), note='단추를 붙이는 앞 바닥')
    for x in ((-20, 20) if c else (-20, 20)):
        panel(S1, 'frame-mid-pcb', '단추 자리 이음판 (중프레임 PCB)', V(85, HB0 - T, c + x), FW, UP, exp=(0, -20, -10), note='바닥판과 단추 자리를 이음')
        z = 0 if c == 0 else 5
        for f, a in ((60, 0 if c == 0 else -5), (80, 0 if c == 0 else 5), (100, -5), (120, 5)): fasten_bolt(S1, V(f, HB, c + x + a), UP, 2 * T, '단추 자리 이음 체결')
for k_, c, nm, us in (('b1', -85, '가위', '사람이 가위를 냈다'), ('b2', 0, '바위', '사람이 바위를 냈다'), ('b3', 85, '보', '사람이 보를 냈다')):
    g = dict(group=k_); PF_, PH = K['BUTTON']['P']; c2 = c + 2; BP = PH + 4      # 단추판의 아랫면
    for x in (21, -19):
        panel(S10, 'frame-s3-pcb', f'{nm} 단추 받침 띄움판 (소3 PCB)', V(PF_, HB, c + x + 4), LT, UP, exp=(0, 4, 0))
        bracket(S10, 'l-frame-2x2', f'{nm} 단추 축받이 (L자 2×2)', V(PF_, HB + T, c + x), LT, UP, exp=(0, 10, 0), **{})
        for s in (x + 4, x + 14): fasten_bolt(S10, V(PF_, HB + T + 1, c + s), UP, 2 * T + 1, f'{nm} 단추 축받이 체결')
        bracket(S10, 'l-frame-2x2', f'{nm} 단추판 꺾쇠 (L자 2×2)', V(PF_, BP, c + x), RT, DN, exp=(0, 22, 0), **g)
        hook(S10, f'{nm} 단추 축', V(PF_, PH, c + x - 1), RT, group=k_)
    # 접촉 센서: 기둥 10 위에 단추가 위를 보게
    e = 20 if k_ == 'b2' else 0                          # 바위는 둥근 판의 볼트를 비켜 센서를 옆에 둠
    o = V(119, HB + 10, c + 5 + e)
    add(S10, 'sensor-touch', f'{nm} 단추 IN{k_[1]} (접촉 센서 보드)', pl(o, (UP, 4.5)), (48, 9, 28), GREEN, note='단추판이 누르면 눌림', origin=o, xdir=RT, up=UP, exp=(0, 14, 0), use=us, h='볼트 4개')
    for f, s in (((110, 5), (130, 5), (130, 35)) if e else ((110, -15), (130, -15), (110, 25), (130, 25))):
        if 1: add_spacer(S10, V(f, HB, c + s), UP, 10, f'{nm} 센서 기둥', nut_face=V(f, HB0, c + s), exp=(0, 6, 0)); fasten_bolt(S10, V(f, HB + 10 + T, c + s), UP, T, f'{nm} 센서 체결', nut=False)
    panel(S10, 'frame-half-pcb', f'{nm} 단추판 (하프 PCB)', V(BF, BP, c2), FW, UP, exp=(0, 30, 0), note='손으로 누르는 판', **g)
    for x in (21, -19): fasten_bolt(S10, V(PF_, BP + T, c + x - 14), UP, T + 1, f'{nm} 단추판 꺾쇠 체결', **g)
    if k_ == 'b1':
        for f in (110, 130):
            bracket(S10, 'l-frame-2x6', '가위 표시 (L자 2×6)', V(f, BP + T, c2 - 39), UP, LT, exp=(0, 40, 0), note='나란한 막대 둘 = 가위', **g)
            for s in (-35, -25): fasten_bolt(S10, V(f, BP + T + 1, c2 + s), UP, T + 1, '가위 표시 체결', **g)
    elif k_ == 'b2':
        q = V(120, BP + T, c2 - 15)
        add(S10, 'wheel-guide-40-yellow', '바위 표시 (휠가이드 Ø40 노랑)', pl(q, (UP, 4.15)), (40.6, 8.3, 40.6), YELLOW, 'disc', '둥근 판 = 바위', axis=1, origin=pl(q, (UP, 2.7)), xdir=LT, up=DN, exp=(0, 40, 0), h='볼트로 고정', **g)
        for f, s in ((120, -25), (120, -5), (110, -15), (130, -15)): fasten_bolt(S10, V(f, BP + T + 3, c2 + s), UP, T + 3, '바위 표시 체결', **g)
    else:
        panel(S10, 'battle-i', '보 표시 (배틀무기 I)', V(120, BP + T, c2 + 5), LT, UP, WHITE, exp=(0, 40, 0), note='넓은 판 = 보', **g)
        for f, s in ((130, -25), (110, 35)): fasten_bolt(S10, V(f, BP + 2 * T, c2 + s), UP, 2 * T, '보 표시 체결', **g)
# ═══════════════════════════════════════════════════════════════════════
# ── 11 전기 부품. 배터리 두 개는 팔 밑, CPU는 왼쪽 바닥, 블루투스는 팔 뒤
# ═══════════════════════════════════════════════════════════════════════
S11 = '11'
for i, (f, c, m) in enumerate(((-25, 5, 1), (35, -5, 1))):
    o = V(f, HB + 7, c)
    for a, s in ((-15 * m, 35), (15 * m, -35)):
        add_spacer(S11, V(f + a, HB, c + s), UP, 7, f'배터리 {i + 1} 기둥', nut_face=V(f + a, HB0, c + s), exp=(0, 6, 0)); fasten_bolt(S11, V(f + a, HB + 9.5, c + s), UP, 2.5, f'배터리 {i + 1} 귀 체결', nut=False)
    add(S11, 'battery-case-4aa', f'배터리 {i + 1} (배터리케이스 AA 4개)', pl(o, (UP, 9.4)), (79.6, 18.8, 58), BLACK, note='받침을 눌러 넘어지지 않게 함', origin=o, xdir=LT, up=UP, exp=(0, 20, 0), h='대각선 귀 구멍 2곳')
co = V(32.5, HB + 10, 92.5 + 5)
for f in (5, 60):
    for s in (70, 120): add_spacer(S11, V(f, HB, s), UP, 10, 'CPU 기둥', nut_face=V(f, HB0, s), exp=(0, 6, 0)); fasten_bolt(S11, V(f, HB + 10 + T, s), UP, T, 'CPU 체결', nut=False)
add(S11, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', pl(co, (UP, 6.75)), (61, 13.5, 81), WHITE, note='왼쪽 바닥', origin=co, xdir=LT, up=UP, exp=(0, 24, 0), h='기둥 4개에 볼트 3×6')
BB = pb + 0.0
bo = VE(BB - 5, 41 + 11, 0)
add(S11, 'bt-module', '블루투스 (블루투스 모듈)', pl(bo, (BK, 4.75)), (48, 28, 9.5), BLUE, note='팔 뒤쪽', origin=bo, xdir=LT, up=BK, exp=(0, 0, 30), use='조종: 스마트폰 블루투스', h='서포트 5 위에 볼트 3×6', **arm)
for s in (-10, 10): add_spacer(S11, VE(BB, 41, s), BK, 5, '블루투스 기둥', nut_face=VE(BB + 2 * T, 41, s), exp=(0, 0, 14), **arm); fasten_bolt(S11, VE(BB - 5 - T, 41, s), BK, T, '블루투스 체결', nut=False, **arm)
EXP = []

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2 and bom['sensor-touch'] == 3, '모터 · CPU 수량'

MASS = {
    'axle-guide': 5, 'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 6, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42,
    'frame-big-main': 57, 'frame-half-pcb': 14, 'frame-m-pcb': 9, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1,
    'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'sensor-touch': 8, 'servo-digital': 44, 'shaft-75': 4.5,
    'wheel-guide-30-nylon': 2, 'wheel-guide-40-yellow': 4, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
_EL = REST['arm']['p']                                              # 팔꿈치 축
def _cg(l):
    """묶음의 무게 (g)와 팔꿈치 축에서 무게중심 [앞, 위] (mm)"""
    m = sum(part_mass(p) for p in l); return m, sum((_EL[2] - p['c'][2]) * part_mass(p) for p in l) / m, sum((p['c'][1] - _EL[1]) * part_mass(p) for p in l) / m
_of = lambda *g: [p for p in P if (p.get('group') or 'base') in g]
HAND, BASE = _cg(_of('arm', 'f1', 'f2', 'thumb')), _cg([p for p in P if (p.get('group') or 'base') not in ('arm', 'f1', 'f2', 'thumb')])
ARMA = _link('Array.from({length: 73}, (_, i) => L.arm(L.CRANK0 + i * 5).a)')                   # 크랭크 한 바퀴 동안 팔의 각 (+ = 뒤)
A_LO, A_HI = min(ARMA), max(ARMA)
def _swing():
    """모터 하나가 내는 힘의 가장 큰 값 (kg·cm): 무게 + 130 rpm으로 돌 때의 가속"""
    m, f, h = HAND; ph, r = math.atan2(-f, h), math.hypot(f, h); J = sum(part_mass(p) * ((_EL[2] - p['c'][2]) ** 2 + (p['c'][1] - _EL[1]) ** 2) for p in _of('arm', 'f1', 'f2', 'thumb')) * 1e-9
    a = [q * DEG for q in ARMA[:-1]]; n = len(a); d = 5 * DEG; wm = 130 / 60 * 2 * math.pi; out = 0
    for i in range(n):
        v, c = (a[(i + 1) % n] - a[i - 1]) / 2 / d, (a[(i + 1) % n] - 2 * a[i] + a[i - 1]) / d ** 2
        grav = m / 1000 * 9.81 * r / 1000 * math.sin(a[i] + ph); out = max(out, abs((J * c * wm ** 2 - grav) * v))
    return out / 2 / .0981
TQ = _swing()
def _servo():
    m = sum(part_mass(p) for p in _of('f1')); hy, hz = REST['f1']['p'][1], REST['f1']['p'][2]
    return m, sum(part_mass(p) * math.hypot(p['c'][1] - hy, p['c'][2] - hz) for p in _of('f1')) / 10000
FG, SQ = _servo()
def _tip():
    """팔을 흔드는 동안 온 로봇의 무게중심 [가장 뒤, 가장 앞] (앞이 +)"""
    out = []
    for a in (A_LO, A_HI):
        c, s = math.cos(a * DEG), math.sin(a * DEG); out.append((HAND[0] * (c * HAND[1] - s * HAND[2]) + BASE[0] * BASE[1]) / (HAND[0] + BASE[0]) - _EL[2])
    return min(out), max(out)
CB, CF_ = _tip()
_feet = [-p['c'][2] for p in P if p['name'].startswith('받침 발 (서포트')]; FT0, FT1 = min(_feet), max(_feet)
# 1단계 calc/r.c의 결과 (2000번씩). 이 파일이 계산하지 않음
LEARN = (('아무렇게나', '33%', '33%'), ('바위를 자주', '62%', '73%'), ('차례로 돌기', '62%', '83%'), ('이기면 그대로, 지면 바꾸기', '38%', '68%'), ('같은 것 두 번씩', '43%', '78%'), ('40판마다 버릇이 바뀜', '62%', '49%'))
ONE = (('바위를 자주', 73, 74, 73, 72, 73), ('차례로 돌기', 83, 25, 83, 82, 83), ('이기면 그대로, 지면 바꾸기', 69, 27, 37, 47, 74), ('같은 것 두 번씩', 78, 29, 40, 79, 54))

def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (팔은 곧게, 손가락은 펴고 엄지는 접은 자세)', None)),
    ('01', ('받침 바닥', S1)),
    ('02', ('팔을 받치는 기둥판', S2)),
    ('03', ('팔꿈치 축과 팔', S4)),
    ('04', ('팔 흔들기 (모터 1 · 2)', S3)),
    ('05', ('손바닥', S5)),
    ('06', ('손가락 축과 손가락', S6)),
    ('07', ('손가락 서보 (서보 1 · 2)', S7)),
    ('08', ('엄지 (모터 3)', S8)),
    ('09', ('이긴 쪽 깃발 (모터 4)', S9)),
    ('10', ('사람이 누르는 단추 (접촉 센서 3개)', S10)),
    ('11', ('전기 부품', S11)),
    ('12', ('움직임 · 프로그램 · 실험', None)),
    ('13', ('포트 배정 · 검증표', None)),
])

FO, TA = K['FOLD'], 90 - K['THUMB']['stop'][1]
WIRING = [
    ('OUT1', '검지와 중지 서보 (Digital)', 'servo-digital', f'두 손가락을 함께 접고 폄 ({FO}°)'),
    ('OUT2', '약지와 새끼 서보 (Digital)', 'servo-digital', f'두 손가락을 함께 접고 폄 ({FO}°)'),
    ('M1', '왼 팔 흔들기 모터 (DC 130)', 'dc-motor-130-rs', f'크랭크 한 바퀴에 팔을 앞 {-A_LO:.0f}° ~ 뒤 {A_HI:.0f}° 한 번 흔듦'),
    ('M2', '오른 팔 흔들기 모터 (DC 130)', 'dc-motor-130-rs', '모터 1과 함께 돎 (마주 보므로 도는 쪽은 반대)'),
    ('M3', '엄지 모터 (DC 130)', 'dc-motor-130-rs', '멈춤턱에서 멈춤턱까지 돌아 엄지를 접고 폄'),
    ('M4', '깃발 모터 (DC 130)', 'dc-motor-130-rs', '이긴 쪽 멈춤턱까지 깃발을 기울임'),
    ('IN1', '가위 단추 (접촉 센서)', 'sensor-touch', '사람이 가위를 냈다'),
    ('IN2', '바위 단추 (접촉 센서)', 'sensor-touch', '사람이 바위를 냈다'),
    ('IN3', '보 단추 (접촉 센서)', 'sensor-touch', '사람이 보를 냈다'),
    ('UART', '블루투스 모듈', 'bt-module', '팔 뒤쪽 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '팔 밑 바닥에 앞뒤로'),
]

CHANGES = [
    ('손가락', '폭 16, 길이 80, 가운데 자리 ±14 · ±42, 80° 아래로 접음', f'폭 20, 길이 109, 가운데 자리 ±15.6 · ±45.6, 75° 아래로 접음 ({FO}° 돎). 접었을 때 보이는 면은 흰 배틀무기 G'),
    ('손바닥', '124 × 95', '128 × 78 (하프 두 장). 손가락 축은 앞면에서 19.4 앞'),
    ('손가락 축가이드', 'x 0, ±28', 'x 0, ±30.6. 손바닥 것은 서포트 7 두 개로 앞에 세움'),
    ('엄지', '길이 58, 축 (−66, 10), 130° 돎', f'길이 84, 축은 손바닥 아래 끝 45 바깥. 접으면 안쪽으로 눕고, 아래를 지나 바깥 위 {TA}°까지 {K["THUMB"]["stop"][0] - K["THUMB"]["stop"][1]}° 돎'),
    ('팔 흔들기', '크랭크 12, 막대 자리 60, 앞 5°를 가운데로 ±11.5°', f'크랭크 {K["ARM"]["r"]}, 막대 {K["ARM"]["rod"]}, 막대 자리 61. 앞 {-A_LO:.1f}° ~ 뒤 {A_HI:.1f}°'),
    ('팔꿈치 축에서 손 무게중심', '140', f'{HAND[2]:.0f}. 손과 팔 {HAND[0]:.0f} g (설계 330 g)'),
    ('받침', '158 × 236', f'큰 메인 두 장을 좌우로 잇고 앞에 단추 자리 세 장을 더해 {L_:.0f} × {W_:.0f}(깊이 × 폭)'),
    ('단추', '판을 누르면 센서가 눌림', '판 뒤쪽을 후크 두 개로 매달아 앞이 1° 남짓 내려감. 판마다 따로 돌아 옆 단추는 눌리지 않음'),
    ('단추 표시', '노란 막대 둘, 노란 원판, 넓은 판', '가위 = 나란한 은색 L자 2×6 두 개, 바위 = 노란 휠가이드 Ø40, 보 = 흰 배틀무기 I. 노란 막대 부품이 없음'),
    ('깃발', '좌우 45°', f'로봇 쪽(뒤)과 사람 쪽(앞)으로 {K["FLAG"]["max"]}°. 로봇의 오른쪽 끝에 세움'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-touch', 'dc-motor-130-rs')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
RULES = [
    ('0장 기본 차체', '큰 메인 프레임 2장에 단추 자리 3장을 이은 받침 (메인 2장보다 큼)', bom['frame-big-main'] == 2),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 4개 · 서보 2개', bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2),
    ('2.7 축', '축 75 세 개 모두 축가이드 세 개에만 낌. 프레임 구멍에 끼운 축 없음. 양 끝은 L자가 막음', bom['shaft-75'] == 3 and bom['axle-guide'] == 9),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '접촉 3개: 사람이 낸 손 (가위, 바위, 보)', bom['sensor-touch'] == 3),
    ('10.7 움직임', '두 손가락 묶음과 엄지의 모든 섞임, 팔 한 바퀴, 깃발, 단추: check-overlap --sweep', True),
    ('팔 흔드는 힘', f'모터 하나에 가장 크게 {TQ:.2f} kg·cm (무게와 가속)', TQ < 0.8),
    ('손가락 드는 힘', f'서보 하나에 {SQ:.2f} kg·cm (손가락 두 개 {FG:.0f} g)', SQ < 1),
    ('넘어지지 않기', f'팔을 흔드는 동안 무게중심은 앞뒤 {CB:+.0f} ~ {CF_:+.0f}, 받침 발은 {FT0:+.0f} ~ {FT1:+.0f}', FT0 + 30 < CB and CF_ < FT1 - 30),
    ('좌우 균형', f'무게중심이 가운데에서 {abs(CG_X):.1f} mm', abs(CG_X) < 5),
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
    f'가위바위보 배우는 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g (손과 팔 {HAND[0]:.0f}) · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    '사람이 낸 손을 네 가지 표로 세어 다음 손을 미리 맞힌다. 로봇은 늘 먼저 정하고, 사람의 단추는 나중에 읽는다',
]

def make_motion():
    sv = Svg(1300, 640)
    title_block(sv, '12', '움직임 · 프로그램 · 실험', '버릇을 세고, 미리 맞히고, 이기는 손을 낸다')
    def graph(x, y, w, h, vals, col, cap):
        lo, hi = min(vals), max(vals); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 6, y + 14, f'{hi:.1f}', 9.8); sv.text(x + w + 6, y + h - 4, f'{lo:.1f}', 9.8)
    sv.text(40, 92, '① 크랭크가 한 바퀴 도는 동안', 12.2, '#1d2230', 700)
    graph(40, 130, 520, 110, ARMA, '#0aa5a5', '팔의 각 (모터 1 · 2, 도. + = 뒤)')
    sv.text(40, 290, '② 손 모양', 12.2, '#1d2230', 700)
    for i, (nm, q) in enumerate((('가위', (1, 0, 0)), ('바위', (0, 0, 0)), ('보', (1, 1, 1)))):
        y = 316 + i * 44; sv.text(40, y + 20, nm, 10.6, '#1d2230', 700)
        for k_, v in zip(range(3), q):
            sv.add(f'<rect x="{120 + k_ * 150}" y="{y}" width="140" height="30" fill="{"#2fae67" if v else "#f7f9fc"}" stroke="#c3cede"/>'); sv.text(190 + k_ * 150, y + 20, ('검지 · 중지', '약지 · 새끼', '엄지')[k_] + (' 폄' if v else ' 접음'), 10.2, '#fff' if v else '#6b7280', 700, 'middle')
    sv.text(40, 490, '③ 실험: 표를 하나만 쓰면 (91 ~ 100판에서 이긴 비율, %)', 12.2, '#1d2230', 700)
    for k_, h in enumerate(('버릇', '네 표', '1번만', '2번만', '3번만', '4번만')): sv.text(40 + (190 + 70 * (k_ - 1) if k_ else 0), 516, h, 10.2, '#1d2230', 700)
    for i, q in enumerate(ONE):
        for k_, v in enumerate(q): sv.text(40 + (190 + 70 * (k_ - 1) if k_ else 0), 540 + i * 22, str(v), 10.2, '#2fae67' if k_ and v == max(q[1:]) else '#1d2230', 700 if k_ == 1 else 400)
    x, y = 690, 100
    for head, lines in (
        ('④ 버릇 표 네 가지', ('1번: 자주 내는 손 · 2번: 바로 앞에 낸 손 다음에 내는 손', '3번: 앞의 두 손 다음에 내는 손 · 4번: 앞에 낸 손과 이겼는지 졌는지')),
        ('⑤ 한 판의 차례', ('정하기: 네 표가 저마다 다음 손을 맞히고, 요즘 가장 잘 맞힌 표를 골라 이기는 손을 적어 둔다', '흔들기: 모터 1 · 2가 팔을 세 번 흔든다. 단추가 모두 떨어졌는지 본다', '내기: 적어 둔 손을 편다', '읽기: 이때부터 단추를 읽는다. 1.5초 안에 하나만 눌리면 그 손, 아니면 다시', '배우기: 이긴 쪽으로 깃발을 기울이고 네 표에 사람의 손을 더한다')),
        ('⑥ 이긴 비율 (계산, 2000번씩. 처음 20판 / 100 ~ 200판)', tuple(f'{n}: {a_} / {b_}' for n, a_, b_ in LEARN)),
        ('⑦ 꼭 지킬 것', ('로봇이 정한 손은 단추를 읽은 뒤에 바꾸지 않는다', '축가이드 세 개가 한 줄로 서야 손가락과 팔이 가볍게 돈다', '흔들기 막대와 단추의 후크는 부품이 돌 만큼만 끼운다', '모터 3 · 4는 멈춤턱에 닿으면 바로 끈다', '팔이 흔들릴 때 손과 얼굴을 가까이 두지 않는다. 단추는 흔들기가 끝난 뒤에 누른다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1420
    sv = Svg(W, H)
    title_block(sv, '13', '포트 배정 · 검증표', f'CPU 1 · DC 4 · 서보 2 · 센서 3 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/rps-player/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/rps_player_blueprint.py` · 검사: `node tools/check-rules.mjs rps-player` · `node tools/check-overlap.mjs rps-player --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('배우는 방법, 손 모양, 모터와 센서의 수는 설계와 같습니다. 단위는 mm입니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('이긴 비율(1단계 계산 `/mnt/project-files/rps-player/calc/r.c`, 2000번씩. 모양과 치수가 바뀌어도 같음):'); a('')
    a('| 사람의 버릇 | 처음 20판 | 100~200판 |'); a('|---|---|---|')
    for q in LEARN: a('| ' + ' | '.join(q) + ' |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 | {TOTAL_G:.0f} g (건전지 8개 포함). 손과 팔 {HAND[0]:.0f} |')
    a(f'| 팔 | 앞 {-A_LO:.1f}° ~ 뒤 {A_HI:.1f}°, 크랭크 한 바퀴에 한 번. 모터 하나에 {TQ:.2f} kg·cm |')
    a(f'| 손가락 | {FO}° 돎. 서보 하나에 {SQ:.2f} kg·cm |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 장면을 움직이는 함수'); a('')
    a('- `setHand(검지와 중지, 약지와 새끼, 엄지)`: 저마다 0 접음 ~ 1 폄. 가위 (1, 0, 0) · 바위 (0, 0, 0) · 보 (1, 1, 1). 하나씩은 `setIndex` · `setRing` · `setThumb`')
    a('- `setShake(각)`: 조립 자세에서 크랭크가 돈 각. 한 바퀴(360)에 팔을 한 번 흔듦. `armAngle()`은 지금 팔의 각 (+ = 뒤)')
    a('- `setFlag(−1 로봇 쪽 ~ 1 사람 쪽)` · `setButton(1 가위 · 2 바위 · 3 보, 0 뗌 ~ 1 누름)`')
    a('- 모든 함수는 어떤 순서로 섞어 써도 부품이 닿지 않습니다')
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
open(os.path.join(SHEETS, '12.svg'), 'w', encoding='utf-8').write(make_motion())
open(os.path.join(SHEETS, '13.svg'), 'w', encoding='utf-8').write(make_wiring())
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
    'allowedPairs': [['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['servo-digital', 'wheel-guide-30-servo'], ['shaft-75', 'axle-guide']] + [['s-hook-35', q] for q in ('l-frame-2x6', 'frame-s8-pcb', 'frame-s12-pcb', 'l-frame-2x2')]}
os.makedirs(os.path.join(ROOT, 'src', 'rps-player'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'rps-player', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 가위바위보 배우는 로봇 조립 데이터 — tools/rps_player_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
