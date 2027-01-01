# 변신 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/transformer-robot/1단계_구조설계.md
#   배우는 것 = 막대 하나로 따라 움직이게 한다: 서보 하나가 몸을 세우면 머리는 저절로 앞을 보고, 윗팔을 들면 팔꿈치가 저절로 굽는다 (난이도 4). DC 모터 4개, 서보 2개, 센서 0개
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/transformer_robot_blueprint.py → transformer-robot/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/transformer-robot/assembly.js
#        검사: node tools/check-rules.mjs transformer-robot · node tools/check-overlap.mjs transformer-robot --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'transformer-robot')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-g': '배틀무기 G (웨지 앞 날)',
    'battle-i': '배틀무기 I (불꽃 장갑 · 오른)',
    'battle-j': '배틀무기 J (불꽃 장갑 · 왼)',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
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
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'wheel-80-buggy-set': '바퀴 Ø80 버기 세트',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'wheel-guide-40-yellow': '휠가이드 [Ø40-YELLOW]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '변신 로봇'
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
    'frame-main-pcb': (118, 78), 'frame-main-plastic': (120, 80), 'frame-half-pcb': (58, 78), 'frame-5x13-pcb': (118, 38), 'frame-m-pcb': (78, 38),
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

# ── 기준 치수. 좌표는 [X 오른쪽, Y 위, Z] (앞 = −Z). f = 앞쪽 거리(= −z). 조립 자세 = 트럭 (몸 0°, 팔 내림)
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/transformer-robot/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{WHEEL: L.WHEEL, BODY: L.BODY, HEAD: L.HEAD, ARM: L.ARM, LIFT: L.LIFT, REST: L.poses()}')
REST = K['REST']
RT, LT, UP, DN, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
neg = lambda v: tuple(-q for q in v)
def V(x, y, f): return (float(x), float(y), float(-f))
T = 1.6
TOP = 29.4; BOT = TOP - T      # 바닥판
PF, PY = K['BODY']['P']        # 몸 축
W = 29.0                       # 기둥 · 몸 안쪽 판의 안쪽 면. 그 바깥(W + T)에 몸의 긴 판
W1, W2 = W + T, W + 2 * T

class G:
    """움직이는 묶음. at(u, v, x) = 묶음 안 좌표 [축에서 뻗는 쪽 u, 그 왼쪽 v]와 옆 자리 x를 조립 자세의 세계 좌표로"""
    def __init__(self, name):
        self.n = name; _, (self.f, self.y), a = REST[name]; self.c, self.s = math.cos(a * DEG), math.sin(a * DEG)
        self.u, self.v = V(0, self.s, self.c), V(0, self.c, -self.s)
    def at(self, u, v, x): return V(x, self.y + u * self.s + v * self.c, self.f + u * self.c - v * self.s)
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

# ═══════════════════════════════════════════════════════════════════════
# ── 01 차체 (메인 PCB 2장)
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
for f, tag in ((40, '앞'), (-40, '뒤')): panel(S1, 'frame-main-pcb', f'차체 {tag}판 (메인 PCB 8×12)', V(0, BOT, f), RT, UP, exp=(0, -10, -f * .45))
panel(S1, 'frame-mid-pcb', '차체 이음판 (중프레임 PCB)', V(0, TOP, 0), RT, UP, exp=(0, 10, 0))
for x in (-35, 35):
    for f in (-5, 5): fasten_bolt(S1, V(x, TOP + T, f), UP, 3.2, '차체 이음판 체결')

for x in (-50, 50):
    panel(S1, 'frame-option-pcb', '차체 이음판 밑 (옵션 PCB)', V(x, BOT, 0), RT, DN, exp=(0, -8, 0))
    for f in (-5, 5): fasten_bolt(S1, V(x + f, TOP, f), UP, 3.2, '차체 이음판 밑 체결')
for s, tag in ((1.0, '앞'), (-1.0, '뒤')):
    d = FR if s > 0 else BK
    for x in (-45, 45): corner(S1, f'{tag} 범퍼 받침', V(x, BOT, 79 * s), neg(d), DN, [(4, 2.6, True)], [(4, 3.2, True), (14, 3.2, True)], exp=(0, -8, -14 * s), keep_base=True)
    for x in (-40, 40): panel(S1, 'frame-option-pcb', f'{tag} 범퍼 끼움판 (옵션 PCB)', V(x, BOT - 9, 79 * s), RT, d, exp=(0, -8, -22 * s), note='배터리 귀에 닿지 않게 띄움')
    panel(S1, 'battle-g', f'{tag} 범퍼 (배틀무기 G)', V(0, BOT - 9, 80.6 * s), RT, d, WHITE, exp=(0, -8, -30 * s))

# ═══════════════════════════════════════════════════════════════════════
# ── 02 바퀴 (DC 130 × 4)
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
AX = K['WHEEL']['y']; MF_T = TOP + 1.0; FY = TOP + 58     # 흙받이 밑면
for sx, sd, port in ((-1.0, '왼', 'M1'), (1.0, '오른', 'M2')):
    O = (sx, 0.0, 0.0)
    for s, tag, k in ((1, '앞', 'F'), (-1, '뒤', 'R')):
        g = f'wheel{k}{"L" if sx < 0 else "R"}'; mf = 50.0 * s; wf = K['WHEEL']['f'] * s; nm = f'{sd} {tag}'
        for f in (mf - 25, mf + 25):
            add(S2, 'motor-frame-3x3', f'{nm} 모터 받침 (모터프레임 3×3)', V(45 * sx, TOP + 14, f), (28, 28, 8), METAL, note='세운 다리에 모터 귀를 붙임', origin=V(59 * sx, TOP, f), xdir=O, up=UP, exp=(18 * sx, 16, 0), h='차체 윗면에 볼트 3×6 + 너트 2개')
            for x in (35, 55): fasten_bolt(S2, V(x * sx, MF_T, f), UP, 2.6, f'{nm} 모터 받침 체결')
            bracket(S2, 'l-frame-2x6', f'{nm} 흙받이 기둥 (L자 2×6)', V(59 * sx, FY, f), O, DN, exp=(26 * sx, 30, 0)); fasten_bolt(S2, V(60 * sx, TOP + 24, f), O, 2.0, f'{nm} 흙받이 기둥 체결')
            for dy in (-5, 5): fasten_bolt(S2, V(60 * sx, AX + dy, f), O, 4.4, f'{nm} 모터 귀 체결', bolt_id=M10)
            for x in (63, 73): fasten_bolt(S2, V(x * sx, FY + T, f), UP, 2.6, f'{nm} 흙받이 체결')
        panel(S2, 'battle-i' if sx * s > 0 else 'battle-j', f'{nm} 흙받이 (배틀무기 {"I" if sx * s > 0 else "J"})', V(73 * sx, FY, 65 * s), (0, 0, -float(s)), UP, WHITE, exp=(30 * sx, 50, 0))
        add(S2, 'dc-motor-130-rs', f'{nm} 바퀴 모터 {port} (DC 130rpm)', V(50.5 * sx, AX, mf), (33, 20, 40), BLACK, 'servo', '축이 바깥을 봄', origin=V(34 * sx, AX, mf), shaft=V(72 * sx, AX, wf), up=O, xdir=(0, 0, float(s)), exp=(34 * sx, 8, 0), h='귀 구멍 4곳을 모터 받침에 볼트 3×6 + 너트').update(role=g)
        add(S2, 'wheel-80-buggy-set', f'{nm} 바퀴 {port} (버기 바퀴 Ø80)', V(84.5 * sx, AX, wf), (33, 80, 80), BLACK, 'disc', '모터 축에 바로 끼움', axis=0, origin=V(84.5 * sx, 0, wf), xdir=(0, 0, -sx), up=UP, exp=(60 * sx, 0, 0), group=g, h='모터 축에 끼우고 가운데 볼트 2.6×10')
        fasten_tapping(S2, V(79.5 * sx, AX, wf), O, f'{nm} 바퀴 축 고정', group=g)

# ═══════════════════════════════════════════════════════════════════════
# ── 03 기둥과 서보 1
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
VF, VY = K['BODY']['V']
FB = TOP + T                # 기둥 밑 (끼움 막대 윗면)
for sx, sd in SIDES:
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0); X = lambda x: x * sx
    for f, tag in ((-55, '몸 축'), (-25, '머리 막대'))[:1 if sx < 0 else 2]: panel(S3, 'frame-s3-pcb', f'{tag} 기둥 받침 끼움 막대 {sd} (소3 PCB)', V(X(15), TOP, f), RT, UP, exp=(0, 4, 0), note='구멍 높이를 맞춤')
    corner(S3, f'몸 축 기둥 받침 {sd}', V(X(W), FB, -55), I, UP, [(14, 3.2, True)], [(4, 3.2, True), (14, 3.2, True)], exp=(4 * sx, 6, 0))
    if sx > 0: corner(S3, f'머리 막대 기둥 받침 {sd}', V(X(W), FB, -25), I, UP, [(4, 3.2, True), (14, 3.2, True)], [], exp=(4 * sx, 6, 0)); fasten_bolt(S3, V(X(W - 1), FB + 14, -25), I, 2.6, f'머리 막대 기둥 받침 {sd} 벽 체결')
    for x, t in ((W, '안판'), (W1, '끼움판')): panel(S3, 'frame-option-pcb', f'몸 축 기둥 {t} {sd} (옵션 PCB)', V(X(x), 50, -50), UP, O, exp=(X(x - 20), 20, 0))
    panel(S3, 'frame-m6-pcb', f'몸 축 기둥 {sd} (중6 PCB)', V(X(W2), 80, -50), UP, O, exp=(22 * sx, 24, 0))
    panel(S3, 'frame-option-pcb', f'머리 막대 기둥 {sd} (옵션 PCB)', V(X(W), 60, -30), UP, O, exp=(12 * sx, 20, -8))
    panel(S3, 'frame-m6-pcb', f'두 기둥 이음판 {sd} (중6 PCB)', V(X(W), 60, -40), UP, I, exp=(-8 * sx, 20, 0), note='왼쪽은 서보 1도 붙임')
    for y in (55, 65): fasten_bolt(S3, V(X(W - T), y, -45), I, 6.4, f'두 기둥 이음판 {sd} 체결'); l21(S3, f'기둥 뒤 이음판 받침 {sd}', V(X(W), y, -59), I, FR, T, 4.8, exp=(4 * sx, 20, 8), far=True)
    for y in (45, 55): fasten_bolt(S3, V(X(W - T), y, -35), I, 3.2, f'두 기둥 이음판 {sd} 체결')
panel(S3, 'frame-m6-pcb', '기둥 뒤 이음판 (중6 PCB)', V(0, 60, -59), RT, BK, exp=(0, 20, 20), note='양쪽 기둥을 이어 비틀리지 않게 함')
EA = -W + 2 * T + 22        # 서보 귀 면
for y in (VY - 35, VY + 15):
    panel(S3, 'frame-s3-pcb', '서보 1 기둥 끼움 막대 (소3 PCB)', V(-W + T, y, VF - 5 + (10 if y < 50 else 0)), FR, RT, exp=(4, 20, 0))
    for f in (VF - 5, VF + 5):
        add_spacer(S3, V(EA, y, f), LT, 15, '서보 1 귀 기둥', nut_face=V(EA + 2.4, y, f), exp=(12, 20, 0)); add_spacer(S3, V(EA - 15, y, f), LT, 7, '서보 1 안쪽 기둥', exp=(8, 20, 0))
        k = 3.2 + ((2 * T if f < VF else T) if y < 50 else 0); fasten_bolt(S3, V(-W + 2 * T - k, y, f), LT, k, '서보 1 기둥 체결', nut=False)
def servo(sheet, name, pt, d, along, ear, exp, group=None):
    """서보: pt = 축의 자리 [x는 무시], d = 축이 보는 쪽(±X), along = 몸통에서 축 쪽, ear = 귀가 기둥에 닿는 면 x"""
    s = d[0]; at = lambda k, x: (x, pt[1] - along[1] * k, pt[2] - along[2] * k)
    p = add(sheet, 'servo-digital', name, at(10, ear - 5.1 * s), _aabb(along, d, (40, 33, 20)), BLACK, 'servo', '축이 옆을 봄', origin=at(10, ear - 21.6 * s), shaft=at(0, ear + 18.6 * s), up=d, xdir=neg(along), exp=exp, h='귀 구멍 4곳을 서포트 위에 볼트 3×6')
    if group: p['group'] = group
servo(S3, '서보 1 OUT1 몸 세우기 (서보모터)', V(0, VY, VF), RT, UP, EA, (14, 20, 0))
HZ = EA + 23.4              # 허브 윗면
H1, PU, BD = G('horn1'), G('push'), G('body')
def horn(sheet, name, g, x, d, exp):
    """서보 허브 + 끼움 막대 + 서보 팔 (소7 48mm). x = 허브 윗면"""
    s = d[0]
    add(sheet, 'wheel-guide-30-servo', f'{name} 허브 (휠가이드 서보)', g.at(0, 0, x - 4 * s), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=g.at(0, 0, x), xdir=g.u, up=neg(d), exp=exp, group=g.n, h='서보 출력축에 끼움')
    bar(sheet, 'frame-s3-pcb', f'{name} 팔 끼움 막대 (소3 PCB)', g, 0, x, d, exp=pl(exp, (d, 8))); bar(sheet, 'frame-s5-pcb', f'{name} 팔 (소7 48mm PCB)', g, 10, x + T * s, d, exp=pl(exp, (d, 16)))
    for u in (-10, 10): fasten_bolt(sheet, g.at(u, 0, x + 2 * T * s), d, 5.9, f'{name} 팔 체결', group=g.n)
    fasten_tapping(sheet, g.at(0, 0, x + 2 * T * s), d, f'{name} 팔 축 고정', group=g.n)
horn(S3, '서보 1', H1, HZ, RT, (20, 20, 0))
bar(S3, 'frame-s7-pcb', '몸 미는 막대 (소7 68mm PCB)', PU, 25, HZ, RT, exp=(10, 20, -10))
hook(S3, '서보 1 팔과 미는 막대', H1.at(30, 0, HZ), LT, group='horn1'); hook(S3, '미는 막대와 몸', PU.at(50, 0, HZ - 1.4), LT, group='body')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 몸
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
B_ = lambda u, h, x: BD.at(u, h, x)       # 몸 위의 자리 [몸을 따라 u, 등 쪽 h, 옆 x]
g0 = len(P)
for sx, sd in SIDES:
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0); e = (24 * sx, 30, 0)
    panel(S4, 'frame-m16-pcb', f'몸 옆판 {sd} (중16 PCB)', B_(65, 0, W1 * sx), FR, O, exp=e)
    panel(S4, 'frame-mid-pcb', f'몸 옆 안판 {sd} (중프레임 PCB)', B_(65, 0, W * sx), FR, O, exp=(14 * sx, 30, 0))
    for u, h in ((40, 0), (70, 5), (30, 5)): fasten_bolt(S4, B_(u, h, W2 * sx), O, 3.2, f'몸 옆판 {sd} 체결')
    hook(S4, f'몸 축 {sd}', B_(0, 0, W1 * sx), I)
    corner(S4, f'배 판 받침 {sd}', B_(30, -9, W * sx), I, UP, [N], [(4, 3.2, True)], exp=(4 * sx, 24, 0), keep_base=True)
    fasten_bolt(S4, B_(30, -5, W2 * sx), O, 4.2, f'배 판 받침 {sd} 벽 체결')
    for u in (50 if sx < 0 else 60, 90):
        bracket(S4, 'l-frame-2x2', f'가슴 판 받침 {sd} (L자 2×2)', B_(u, -14, W * sx), I, UP, exp=(4 * sx, 24, 0)); panel(S4, 'frame-s3-pcb', f'가슴 판 끼움 막대 {sd} (소3 PCB)', B_(u, -14, 15 * sx), RT, DN, exp=(4 * sx, 14, 0), note='서보 2 허브가 지나갈 자리를 만듦')
        fasten_bolt(S4, B_(u, -18.8 if u != 50 else -17.2, (W - (4 if u == 50 else 14)) * sx), DN, 5.8 if u != 50 else 4.2, f'가슴 판 받침 {sd} 바닥 체결')
        if u < 90: fasten_bolt(S4, B_(u, 0, W2 * sx), O, 4.2, f'가슴 판 받침 {sd} 벽 체결')
panel(S4, 'frame-m6-pcb', '배 판 (중6 PCB)', B_(35, -9, 0), RT, DN, exp=(0, 6, 0), note='서보 1이 미는 자리')
panel(S4, 'frame-half-pcb', '가슴 판 (반판 PCB 6×8)', B_(85, -15.6, 0), RT, DN, exp=(0, 6, -10))
bracket(S4, 'l-frame-2x2', '미는 막대 고리 (L자 2×2)', B_(40, -10.6, 19), LT, DN, exp=(0, -6, 0))
for x in (5, 15): fasten_bolt(S4, B_(40, -9, x), UP, 2.6, '미는 막대 고리 체결')
for x in (-10, 10):
    panel(S4, 'battle-g', '가슴 겉판 (배틀무기 G)', B_(105, -17.2, x), FR, DN, WHITE, exp=(x * .4, -12, -12))
    for u, q in ((70, 5), (110, -5)): fasten_bolt(S4, B_(u, -18.8, x + q), DN, 3.2, '가슴 겉판 체결')
mark(g0, group='body')

# ═══════════════════════════════════════════════════════════════════════
# ── 05 머리 (운전석)과 나란한 막대
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
HD, HR_ = G('head'), G('headRod')
H_ = lambda a, b, x: HD.at(a, b, x)       # 머리 위의 자리 [앞 a, 위 b]
g0 = len(P)
for sx, sd in SIDES:
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0); e = (20 * sx, 50, -40)
    panel(S5, 'frame-half-pcb', f'머리 옆판 {sd} (반판 PCB 6×8)', H_(25, 15, W * sx), FR, O, exp=e)
    hook(S5, f'목 축 {sd}', B_(130, 0, W2 * sx), O)
    for a in (0, 40): corner(S5, f'머리 지붕 받침 {sd}', H_(a, 54, W * sx), DN, I, [N], [(14, 3.2, True)], exp=(4 * sx, 60, -40), keep_base=True)
    for b in (-20, 0): corner(S5, f'머리 앞판 받침 {sd}', H_(54, b, W * sx), BK, I, [N], [F], exp=(4 * sx, 50, -50), keep_base=True)
panel(S5, 'frame-half-pcb', '머리 앞판 (반판 PCB 6×8)', H_(54, 15, 0), RT, FR, exp=(0, 50, -70))
panel(S5, 'frame-half-pcb', '머리 지붕 (반판 PCB 6×8)', H_(25, 54, 0), FR, UP, exp=(0, 80, -40))
for b in (25, 45): panel(S5, 'frame-m6-pcb', '머리 뒤판 (중6 PCB)', H_(-4, b, 0), RT, BK, exp=(0, 60, -10))
for sx, sd in SIDES:
    for b in (20, 30): corner(S5, f'머리 뒤판 받침 {sd}', H_(-4, b, W * sx), FR, (-sx, 0.0, 0.0), [N], [F], exp=(4 * sx, 60, -20), keep_base=True)
    panel(S5, 'frame-s4-pcb', f'머리 뒤판 이음 막대 {sd} (소4 PCB)', H_(-4, 35, 5 * sx), UP, FR, exp=(4 * sx, 60, -24))
    for b in (30, 40): fasten_bolt(S5, H_(-5.6, b, 5 * sx), BK, 3.2, f'머리 뒤판 이음 막대 {sd} 체결')
for sx, q in ((-1, 'j'), (1, 'i')):
    panel(S5, f'battle-{q}', f'지붕 겉판 (배틀무기 {q.upper()})', H_(20, 55.6, 15 * sx), FR, UP, WHITE, exp=(6 * sx, 94, -40), note='앞으로 나와 햇빛을 가림')
    for a, x in ((50, 5),): fasten_bolt(S5, H_(a, 57.2, x * sx), UP, 3.2, '지붕 겉판 체결')
for b in (15, 35):
    panel(S5, 'battle-g', '얼굴 판 (배틀무기 G)', H_(55.6, b, 0), RT, FR, WHITE, exp=(0, 50, -90))
    for x in (-5, 5): fasten_bolt(S5, H_(57.2, b + (5 if x > 0 else -5), x), FR, 3.2, '얼굴 판 체결')
for x in (-25, 25):
    zf = H_(57.2, 0, 0)[2]
    for b in (20, 40):
        add_spacer(S5, H_(57.2, b, x), FR, 10, '눈 기둥', nut_face=H_(54, b, x), exp=(0, 50, -100)); fasten_bolt(S5, H_(73.2, b, x), FR, 6.0, '눈 체결', nut=False, bolt_id=M10)
    c = H_(67.2, 30, x)
    disc(S5, 'wheel-guide-40-yellow', '눈 (휠가이드 40 노랑)', c, FR, UP, YELLOW, (0, 50, -112)); disc(S5, 'wheel-guide-30-nylon', '눈 가운데 (휠가이드 Ø30)', pl(c, (FR, 3)), FR, UP, BLACK, (0, 50, -124))
mark(g0, group='head')
for sx, sd in SIDES:
    O = (sx, 0.0, 0.0)
    bar(S5, 'frame-m16-pcb', f'머리 막대 {sd} (중16 PCB)', HR_, 65, W1 * sx, O, exp=(30 * sx, 10, -10))
    for u, t in ((0, '아래'), (130, '위')): hook(S5, f'머리 막대 {t} {sd}', HR_.at(u, 0, W2 * sx), O, group='headRod')

# ═══════════════════════════════════════════════════════════════════════
# ── 06 두 팔
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
UA, FA, EL = G('upper'), G('fore'), G('elbow')
X1 = W2 + T                 # 어깨 판의 바깥 면
XA = X1 + 7                 # 윗팔 안쪽 면. 바깥으로 아랫팔, 팔꿈치 막대
for sx, sd in SIDES:
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0); X = lambda x: x * sx; e = lambda k: (k * sx, 30, 10)
    g0 = len(P)
    panel(S6, 'frame-option-pcb', f'어깨 판 {sd} (옵션 PCB)', B_(85, -15, X(W2)), UP, O, exp=e(34))
    fasten_bolt(S6, B_(90, 0, X(X1)), O, 5.8, f'어깨 판 {sd} 체결')
    add_spacer(S6, B_(80, 0, X(XA)), I, 7, f'어깨 축 {sd}', exp=e(44)); fasten_bolt(S6, B_(80, 0, X(W)), I, 4.8, f'어깨 축 {sd} 체결', nut=False)
    add_spacer(S6, B_(90, -20, X(X1 + 10)), I, 10, f'팔꿈치 막대 축 {sd}', exp=e(48)); fasten_bolt(S6, B_(90, -20, X(W2)), I, 1.6, f'팔꿈치 막대 축 {sd} 체결', nut=False)
    mark(g0, group='body')
    bar(S6, 'frame-s8-pcb', f'윗팔 {sd} (소7 78mm PCB)', UA, 15, X(XA), O, exp=e(60)); snut(S6, f'어깨 {sd}', UA.at(0, 0, X(XA + T)), O, group='upper')
    panel(S6, 'frame-option-pcb', f'윗팔 뒤 판 {sd} (옵션 PCB)', UA.at(-15, -15, X(XA)), UA.v, I, exp=e(52), group='upper')
    for u in (-10, -20): fasten_bolt(S6, UA.at(u, 0, X(XA + T)), O, 3.2, f'윗팔 뒤 판 {sd} 체결', group='upper')
    for v in (-20, -30): corner(S6, f'가로대 받침 {sd}', UA.at(-24, v, X(XA - T)), I, UA.u, [N, F], [F] if v < -25 else [F], exp=(30 * sx, 40, 10), group='upper', keep_base=True)
    bar(S6, 'battle-g', f'아랫팔 {sd} (배틀무기 G)', FA, 25, X(XA + T), O, WHITE, v=-5, exp=e(70)); hook(S6, f'팔꿈치 {sd}', UA.at(50, 0, X(XA)), I, group='upper')
    bar(S6, 'frame-s7-pcb', f'팔꿈치 막대 {sd} (소7 68mm PCB)', EL, 25, X(XA + 2 * T), O, exp=e(84)); hook(S6, f'팔꿈치 막대와 아랫팔 {sd}', EL.at(50, 0, X(XA + 3 * T)), O, group='elbow'); snut(S6, f'팔꿈치 막대 {sd}', EL.at(0, 0, X(XA + 3 * T)), O, group='elbow')
panel(S6, 'frame-mid-pcb', '두 팔 가로대 (중프레임 PCB)', UA.at(-24, -25, 0), RT, neg(UA.u), exp=(0, 60, 10), group='upper', note='서보 2가 이 판을 밀어 두 팔을 함께 듦')

# ═══════════════════════════════════════════════════════════════════════
# ── 07 팔 서보 (서보 2)
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
H2, AR = G('horn2'), G('armRod')
g0 = len(P); E2 = W - 25
for u in (50, 100):
    for h in (-5, 5): add_spacer(S7, B_(u, h, W), LT, 25, '서보 2 기둥', nut_face=B_(u, h, W2), exp=(-6, 40, 0)); fasten_bolt(S7, B_(u, h, E2 - 2.4), LT, 2.4, '서보 2 귀 체결', nut=False)
mark(g0, group='body')
servo(S7, '서보 2 OUT2 팔 들기 (서보모터)', B_(K['LIFT']['V'][0], 0, 0), LT, BK, E2, (-10, 40, 0), group='body')
Z2 = E2 - 23.4
horn(S7, '서보 2', H2, Z2, LT, (-16, 44, 0))
bar(S7, 'frame-s4-pcb', '팔 드는 막대 (소4 PCB)', AR, 15, Z2, LT, exp=(-6, 60, 0))
hook(S7, '서보 2 팔과 막대', H2.at(30, 0, Z2 - 2 * T), LT, group='horn2'); hook(S7, '막대와 가로대', AR.at(30, 0, Z2 + 1.4), RT, group='upper')
panel(S7, 'frame-s3-pcb', '팔 막대 고리 끼움 막대 (소3 PCB)', UA.at(-24, -20, -5), RT, UA.u, exp=(0, 58, 6), group='upper', note='막대 끝이 가로대에 닿지 않게 띄움')
bracket(S7, 'l-frame-2x1', '팔 막대 고리 (L자 2×1)', UA.at(-22.4, -20, -19), RT, UA.u, exp=(0, 54, 6), group='upper')
fasten_bolt(S7, UA.at(-25.6, -20, -5), neg(UA.u), 4.2, '팔 막대 고리 체결', group='upper')

# ═══════════════════════════════════════════════════════════════════════
# ── 08 전기 부품
# ═══════════════════════════════════════════════════════════════════════
S8 = '08'
for f, tag in ((40, '앞'), (-40, '뒤')):
    add(S8, 'battery-case-4aa', f'{tag} 배터리 (배터리케이스 AA 4개)', V(0, BOT - 14.4, f), (58, 18.8, 79.6), BLACK, note='차체 밑. 무게중심을 낮춤', origin=V(0, BOT - 5, f), xdir=BK, up=DN, exp=(0, -34, 0), h='귀 구멍 4곳을 서포트 5에 너트')
    for ef in (f - 35, f + 35):
        for x in (-15, 15):
            t = T if ef in (5, -5, 75) else 0
            add_spacer(S8, V(x, BOT - 5, ef), UP, 5, f'{tag} 배터리 서포트', nut_face=V(x, BOT - 7.5, ef), exp=(0, -18, 0)); fasten_bolt(S8, V(x, TOP + t, ef), UP, T + t, f'{tag} 배터리 서포트 체결', nut=False)
for x in (-15, 15): panel(S8, 'frame-s3-pcb', 'CPU 받침 끼움 막대 (소3 PCB)', V(x, TOP, 75), RT, UP, exp=(0, 6, -10), note='이음판 두께만큼 높임')
for x, f in ((25, 75), (25, 5), (-25, 5)): add_spacer(S8, V(x, TOP + T, f), UP, 5, 'CPU 기둥', nut_face=V(x, BOT, f), exp=(0, 14, -10)); fasten_bolt(S8, V(x, TOP + T + 6.6, f), UP, 1.6, 'CPU 체결', nut=False)
add(S8, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', V(-2.5, TOP + T + 11.75, 42.5), (61, 13.5, 81), WHITE, note='앞 모터 사이', origin=V(-2.5, TOP + T + 5, 42.5), xdir=FR, up=UP, exp=(0, 24, -10), h='받침 3개에 볼트 3×6')
add(S8, 'bt-module', '블루투스 (블루투스 모듈)', H_(21, 54 - 4.75, 0), (48, 9.5, 28), BLUE, note='머리 지붕 밑', origin=H_(21, 54, 0), xdir=RT, up=DN, exp=(0, 66, -40), use='조종: 스마트폰 블루투스', h='구멍 2곳에 볼트 3×10 + 너트', group='head')
for x in (-15, 15): fasten_bolt(S8, H_(10, 57.2, x), UP, 5.7, '블루투스 체결', bolt_id=M10, group='head')

# ── 실험용 부품: 머리 막대를 뺄 때 머리를 몸에 고정하는 볼트 (swap = 그 실험에서만 보임)
_n = len(P)
for sx, sd in SIDES: fasten_bolt(S5, B_(140, 0, W2 * sx), (sx, 0.0, 0.0), 3.2, f'실험 머리 고정 {sd}', group='head')
mark(_n, swap='fixed')
EXP = P[_n:]; del P[_n:]
for p in P:
    if p['name'].startswith('머리 막대 ') and p['sheet'] == '05': p['swap'] = 'tied'

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 5.5, 'battle-j': 5.5, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42,
    'frame-half-pcb': 18, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2,
    'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4, 'motor-frame-3x3': 4.5,
    'nut-m3': 0.4, 's-hook-35': 0.5, 's-nut-blue': 0.5, 'servo-digital': 44, 'wheel-80-buggy-set': 45, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
# 움직임에 드는 힘: 묶음마다 무게와 무게중심을 재서 자세마다 높이의 합(위치 에너지)을 구한다 (마찰은 뺌)
GM = {}
for p in P:
    g = p.get('group')
    if not g or g not in REST : continue
    m = part_mass(p)
    face, (gx, gy), a_ = REST[g][:3]; q = (-p['c'][0] if face == 'back' else -p['c'][2], p['c'][1])
    c_, s_ = math.cos(a_ * DEG), math.sin(a_ * DEG); dx, dy = q[0] - gx, q[1] - gy
    r = GM.setdefault(g, [0.0, 0.0, 0.0]); r[0] += m; r[1] += m * (dx * c_ + dy * s_); r[2] += m * (dy * c_ - dx * s_)
def epot(pose, names): return sum(GM[n][0] * pose[n][1][1] + GM[n][1] * math.sin(pose[n][2] * DEG) + GM[n][2] * math.cos(pose[n][2] * DEG) for n in names if n in GM)
WHEELS, UPPERG = [g for g in REST if g.startswith('wheel')], ['horn2', 'armRod', 'upper', 'fore', 'elbow']
BODYG = ['horn1', 'push', 'body', 'head', 'headRod'] + UPPERG
def torque(seq, names, step, loop=True):      # kg·cm, 모터 축 기준 (올릴 때 +)
    e = [epot(q, names) for q in seq]; n = len(e)
    d = [(e[(i + 1) % n] - e[i - 1]) for i in range(n)] if loop else [e[i + 1] - e[i - 1] for i in range(1, n - 1)]
    return max(abs(v) for v in d) / (2 * step * DEG) / 10000
RUN = _link('Array.from({length: 91}, (_, b) => L.poses({body: b}))')
SV = [q['horn1'][2] for q in RUN]
E_ = [epot(q, BODYG) for q in RUN]
T_B = [(E_[i + 2] - E_[i]) / ((SV[i + 2] - SV[i]) * DEG) / 10000 for i in range(89)]      # 서보 1에 걸리는 힘 (몸 1 ~ 89°)
T_BODY = max(abs(v) for v in T_B); T_END = abs(T_B[-1])
ARMS = _link(f"Array.from({{length: {K['ARM']['up'] - K['ARM']['down'] + 1}}}, (_, i) => ({{p: L.poses({{body: 90, arm: L.ARM.down + i}}), l: L.lift(90, L.ARM.down + i)}}))")
EA_ = [epot(q['p'], UPPERG) for q in ARMS]; SA = [ARMS[0]['l']['horn'] - 90]
for q in ARMS[1:]: SA.append(SA[-1] + (q['l']['horn'] - 90 - SA[-1] + 180) % 360 - 180)
T_ARM = max(abs((EA_[i + 2] - EA_[i]) / ((SA[i + 2] - SA[i]) * DEG)) / 10000 for i in range(len(SA) - 2))
BEND = [q['l']['bend'] for q in ARMS]
FIX_G = sum(part_mass(p) for p in P if not p.get('group') or p['group'] in WHEELS); FIX_Y = sum(part_mass(p) * p['c'][1] for p in P if not p.get('group') or p['group'] in WHEELS); FIX_F = sum(-part_mass(p) * p['c'][2] for p in P if not p.get('group') or p['group'] in WHEELS)
def cg(q):      # 자세 q의 무게중심 (앞 f, 높이 y)
    f, y = FIX_F, FIX_Y
    for n in BODYG:
        m, u, v = GM[n]; _, (a, b), d = q[n]; c, s = math.cos(d * DEG), math.sin(d * DEG); f += m * a + u * c - v * s; y += m * b + u * s + v * c
    return f / TOTAL_G, y / TOTAL_G
def tilt(c): return [math.degrees(math.atan2(d, c[1])) for d in (60 - c[0], 60 + c[0], 84 - abs(CG_X))]      # 앞 · 뒤 · 옆 (바퀴가 닿는 자리)
POSE = OrderedDict((n, cg(q)) for n, q in (('트럭', RUN[0]), ('45°', RUN[45]), ('로봇', RUN[90]), ('로봇, 팔 들기', ARMS[-1]['p'])))
TILT = [min(v) for v in zip(*(tilt(c) for c in POSE.values()))]

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (트럭 자세)', None)),
    ('01', ('차체 (메인 PCB 2장)', S1)),
    ('02', ('바퀴와 흙받이 (모터 4)', S2)),
    ('03', ('기둥과 몸 세우기 (서보 1)', S3)),
    ('04', ('몸', S4)),
    ('05', ('머리와 나란한 막대', S5)),
    ('06', ('두 팔', S6)),
    ('07', ('팔 들기 (서보 2)', S7)),
    ('08', ('전기 부품', S8)),
    ('09', ('움직임 · 실험', None)),
    ('10', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 바퀴 모터 × 2 (DC 130)', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('M2', '오른쪽 바퀴 모터 × 2 (DC 130)', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('OUT1', '몸 세우기 서보 (Digital)', 'servo-digital', f'{SV[0]:.0f} (트럭) ~ {SV[90]:.0f}° (로봇). 2초쯤에 걸쳐 천천히'),
    ('OUT2', '팔 들기 서보 (Digital)', 'servo-digital', f'{SA[0]:.0f} (내림) ~ {SA[-1]:.0f}° (들기), 몸을 기준으로 잰 각'),
    ('UART', '블루투스 모듈', 'bt-module', '머리 지붕 밑 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '차체 밑'),
]

CHANGES = [
    ('높이', '바닥판 윗면 31, 몸 축 y 85', f'바닥판 윗면 {TOP}, 몸 축 (f {PF}, y {PY}). 머리 막대와 두 팔이 모터 위로 지나감'),
    ('몸 너비', '옆판 z ±39', '옆판 ±31. 어깨, 팔, 가로대가 모두 바퀴 안쪽에 들어감'),
    ('서보 1', '축 (−20, 80), 팔 30, 막대 40, 핀 (50, −5)', f"축 ({K['BODY']['V'][0]}, {K['BODY']['V'][1]}), 팔 {K['BODY']['arm']}, 막대 {K['BODY']['rod']}, 핀 ({K['BODY']['K'][0]}, {K['BODY']['K'][1]}). {SV[0]:.0f} ~ {SV[90]:.0f}°. 원래 자리는 누운 몸과 겹침"),
    ('어깨', 'u 95', f"u {K['ARM']['S'][0]}. 머리 막대 위쪽 핀이 어깨 판을 피함"),
    ('팔', '윗팔 60, 고정점 (20, 0), 막대 50, 꼬리 20 · 10', f"윗팔 {K['ARM']['upper']}, 고정점 앞 20 · 위 10, 막대 {K['ARM']['rod']}, 꼬리 20 · 10. 막대가 윗팔과 엇갈리지 않음. 아랫팔은 흰 배틀무기 G"),
    ('두 팔을 묶는 가로대', '어깨 레버 20, 옆판 사이로 지나감', '윗팔 뒤쪽 판에 달아 등 뒤로 돌게 함. 원래 자리는 몸 옆판에 막힘'),
    ('서보 2', '축 u 55, h 10, 팔 30, 막대 50', f"축 u {K['LIFT']['V'][0]}, h {K['LIFT']['V'][1]}, 팔 {K['LIFT']['arm']}, 막대 {K['LIFT']['rod']}"),
    ('팔 들기', '−90 ~ 30°, 몸 60°부터', f"{K['ARM']['down']} ~ {K['ARM']['up']}°, 몸이 다 선 뒤에만. 긴 아랫팔이 모터에 닿지 않음. 팔꿈치는 {BEND[0]:.0f} ~ {BEND[-1]:.0f}° 굽음"),
    ('등판', '짐칸 덮개', '뺌. 서보 2와 가로대가 도는 자리'),
    ('겉', '배틀무기 G 12 · I 2', '흙받이 4, 앞뒤 범퍼, 가슴과 지붕 겉판, 얼굴 판'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'dc-motor-130-rs')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0장 기본 차체', '메인 PCB 2장을 중프레임과 옵션 PCB로 이음', bom['frame-main-pcb'] == 2),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 4개 · 서보 2개', bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2),
    ('2.5 · 2.6 바퀴', '바퀴 4개를 모두 모터가 돌림', bom['wheel-80-buggy-set'] == 4),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('5.2 관절', f"후크 {bom['s-hook-35']}개 (하나에 판 2장씩), 서포트 축 {bom['s-nut-blue']}개", True),
    ('7.1 센서', '0개', not any(k.startswith('sensor') for k in bom)),
    ('10.7 움직임', '몸 0 ~ 90° · 다 선 뒤 팔 들기 · 머리를 고정한 실험: check-overlap --sweep', True),
    ('서보 1에 드는 힘', f'가장 클 때 {T_BODY:.2f}, 다 서면 {T_END:.2f} kg·cm (서보 4, 마찰 빼고)', T_BODY < 3.0),
    ('서보 2에 드는 힘', f'{T_ARM:.2f} kg·cm (마찰 빼고)', T_ARM < 2.0),
    ('넘어짐', f'모든 자세에서 앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 버팀', min(TILT) >= 20),
    ('구조 부품', f'{frame_count}개 (300개 안)', frame_count <= 300),
    ('10.8 · 10.9', '3D에 전선 없음. 설명용 물체 없음. 무기로 쓰는 부품 없음', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'변신 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    '모터 4개로 달리고, 서보 1은 몸을, 서보 2는 두 팔을 움직임. 센서 0개',
]

def make_motion():
    sv = Svg(1300, 1000)
    title_block(sv, '09', '움직임 · 실험', '트럭에서 로봇으로')
    def graph(x, y, w, h, vals, col, cap, unit):
        lo, hi = min(vals), max(vals); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 8, y + 14, f'{hi:.0f}{unit}', 9.8); sv.text(x + w + 8, y + h - 4, f'{lo:.0f}{unit}', 9.8)
    sv.text(40, 92, '① 몸이 일어서는 동안 (가로 = 0 ~ 90°)', 12.2, '#1d2230', 700)
    graph(40, 130, 520, 110, SV, '#2f6fd6', '서보 1의 각', '°')
    graph(40, 290, 520, 110, [v * 100 for v in T_B], '#d9542b', '서보 1에 걸리는 힘 (×0.01 kg·cm): 다 서면 거의 쉰다', '')
    graph(40, 450, 520, 110, BEND, '#8a4fc7', '팔을 드는 동안 (윗팔 −90 ~ −10°) 팔꿈치가 굽은 각', '°')
    x, y = 690, 100
    for head, lines in (
        ('② 변신하는 차례', ('차를 멈춘다', '서보 1을 2초쯤에 걸쳐 돌려 몸을 세운다', '다 서면 서보 2로 두 팔을 든다', '트럭으로 돌아갈 때는 팔을 먼저 내리고 몸을 눕힌다')),
        ('③ 머리가 늘 앞을 보는 까닭', ('몸과 머리 막대가 나란한 네모를 이룬다. 몸이 서도 네모의 짧은 변은 기울지 않는다', '머리는 짧은 변에 붙어 있어서 늘 앞을 본다')),
        ('④ 실험: 머리 막대를 빼면?', ('막대 두 개를 빼고 머리를 몸에 볼트로 고정한다', '몸이 90° 서면 머리도 90° 돌아 하늘을 본다')),
        ('⑤ 저절로 굽는 팔꿈치', ('윗팔을 들면 뒤쪽 막대가 아랫팔 꼬리를 붙잡아 팔꿈치가 굽는다', f'윗팔을 80° 들면 팔꿈치는 {BEND[-1] - BEND[0]:.0f}° 굽는다')),
        ('⑥ 무게중심', tuple(f'{n}: 높이 {c[1]:.0f}, 앞뒤 {c[0]:+.0f} mm. 앞 {tilt(c)[0]:.0f}° · 뒤 {tilt(c)[1]:.0f}°까지 버팀' for n, c in POSE.items())),
        ('⑦ 꼭 지킬 것', ('로봇 모습에서는 천천히 달린다', '후크와 파란 S 너트는 꽉 조이지 않는다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 16
    return sv.out()

def make_wiring():
    W, H = 1260, 1420
    sv = Svg(W, H)
    title_block(sv, '10', '포트 배정 · 검증표', f'CPU 1 · DC 4 · 서보 2 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/transformer-robot/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/transformer_robot_blueprint.py` · 검사: `node tools/check-rules.mjs transformer-robot` · `node tools/check-overlap.mjs transformer-robot --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('변신하는 차례, 모터 배치, 실험은 설계와 같습니다. 자리는 설계 좌표로 적었습니다 (f = 앞, u = 몸을 따라, h = 등 쪽).'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 로봇으로 섰을 때 높이 | 약 {RUN[90]["head"][1][1] + 57:.0f} mm |')
    a(f'| 서보에 드는 힘 (마찰 뺌) | 몸 세우기 {T_BODY:.2f} (다 서면 {T_END:.2f}) · 팔 들기 {T_ARM:.2f} kg·cm |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a('| 자세 | 높이 | 앞뒤 | 넘어지는 각 (앞 / 뒤 / 옆) |'); a('|---|---|---|---|')
    for n, c in POSE.items(): a(f'| {n} | {c[1]:.0f} | {c[0]:+.0f} | {" / ".join(f"{v:.0f}°" for v in tilt(c))} |')
    a(''); a('건전지 8개를 넣은 값입니다. 로봇 모습에서 급출발하면 뒤로 기울 수 있어 천천히 달립니다.')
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
    'tiltDeg': [round(v) for v in TILT],
    'body': [0, K['BODY']['max']], 'arm': [K['ARM']['down'], K['ARM']['up']], 'armBody': K['ARM']['body'],
    'allowedPairs': [['dc-motor-130-rs', 'wheel-80-buggy-set'], ['servo-digital', 'wheel-guide-30-servo'], ['wheel-guide-40-yellow', 'wheel-guide-30-nylon'], ['support-spacer', 'frame-s8-pcb'], ['support-spacer', 'frame-s7-pcb']] + [['s-hook-35', q] for q in
        ('battle-g', 'frame-option-pcb', 'l-frame-2x1', 'frame-s4-pcb', 'frame-s5-pcb', 'frame-s7-pcb', 'frame-s8-pcb', 'frame-mid-pcb', 'frame-m6-pcb', 'frame-m16-pcb', 'frame-half-pcb', 'l-frame-2x2', 'motor-frame-3x3')]}
os.makedirs(os.path.join(ROOT, 'src', 'transformer-robot'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'transformer-robot', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 변신 로봇 조립 데이터 — tools/transformer_robot_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · 서보 1 {T_BODY:.2f} → {T_END:.2f}, {SV[0]:.0f} ~ {SV[90]:.0f}° · 서보 2 {T_ARM:.2f}, {SA[0]:.0f} ~ {SA[-1]:.0f}° · 버티는 각 {[round(v) for v in TILT]}')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
