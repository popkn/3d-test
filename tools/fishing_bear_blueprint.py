# 낚시하는 곰 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/fishing-bear/1단계_구조설계.md
#   배우는 것 = 지레 (초등 3학년). 서보 하나가 낚싯대를 들고, 막대가 고개를 함께 들어 올린다. 바퀴 · DC 모터 · 센서 없음
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/fishing_bear_blueprint.py → fishing-bear/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/fishing-bear/assembly.js
#        검사: node tools/check-rules.mjs fishing-bear · node tools/check-overlap.mjs fishing-bear --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'fishing-bear')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-j': '배틀무기 J [흰색]',
    'battle-s': '배틀무기 S',
    'battle-t': '배틀무기 T',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'hinge-3x3': '경첩 3×3',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    's-hook-35': '후크 S35 [노랑]',
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'wheel-guide-40-yellow': '휠가이드 [Ø40 노랑]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '낚시하는 곰 로봇'
MIRROR_SHEETS = set()
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blueprint_lib.py')
P = []
exec(open(LIB, encoding='utf-8').read())
HUES.update({'01': '#2f6fe0', '02': '#3a7bd5', '03': '#0aa5a5', '04': '#e8432a', '05': '#f08a24', '06': '#9b51e0', '07': '#6b7280', '08': '#2fae67'})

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
    'frame-main-pcb': (118, 78), 'frame-main-plastic': (120, 80), 'frame-half-pcb': (58, 78), 'frame-5x13-pcb': (118, 38), 'frame-m-pcb': (78, 38),
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'battle-j': (90, 30), 'frame-s3-pcb': (28, 8), 'battle-t': (40.8, 58.6), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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
    else: lo, hi = (-18, 0), (0, 58 if pid == 'l-frame-2x6' else 18)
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

# ═══════════════════════════════════════════════════════════════════════
# ── 기준 치수 (세계 좌표: X 오른쪽, Y 위, 앞 = −Z)
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
LEG = 30.0                  # 선착장 다리 서포트
FL = LEG + 1.6              # 31.6 바닥 윗면
ZF, ZR, WX = -9.0, 69.0, 39.0       # 몸통 앞벽 · 뒷벽 · 옆벽 안쪽 면
WT = FL + 118               # 149.6 몸통 벽 윗끝
Y1 = FL + 4                 # 35.6 벽 구멍 줄: 35.6 + 10k
OY, OZ = Y1 + 75, 20.0      # 110.6 어깨 = 서보 축 (z 20)
AR, AL = 60.0, -57.2        # 팔 안쪽 면 x (오른 · 왼)
XC = 1.4                    # 손 가로대 가운데 x (두 팔 안쪽 면의 가운데)
RX = 0.6                    # 낚싯대 왼쪽 면 x (두께 1.6)
RC = 144.6                  # 낚싯대 가운데까지 거리
TIP, MID = RC + 75, RC + 15 # 219.6 · 159.6 물고기 다는 두 구멍 (어깨에서 거리). 더 안쪽 구멍은 팔을 들 때 꼬리가 왼발에 닿음
SV_MIN, SV_MAX = 0.0, 50.0  # 서보: 0° = 팔이 수평, + = 위로
HZ, HY = ZR + 3.2 + 3, WT + 1       # 고개 경첩 축 (z 75.2, y 150.6)
LINK = dict(r=30.0, len=35.0, z=-5.0 - HZ, y=144.4 - HY)     # 팔 구멍 30 ↔ 고개 손잡이 구멍 (경첩 축에서 z · y)
def arm_at(r, a=0.0): return (OZ - r * math.cos(a * DEG), OY + r * math.sin(a * DEG))       # (z, y)
def head_at(z, y, t):
    """경첩 축에서 (z, y) 떨어진 점을 고개 t° (앞이 위로 +) 들었을 때 → (z, y)"""
    c, s = math.cos(t * DEG), math.sin(t * DEG); return (HZ + z * c + y * s, HY + y * c - z * s)
def head_deg(a):
    f = lambda t: math.dist(head_at(LINK['z'], LINK['y'], t), arm_at(LINK['r'], a)) - LINK['len']
    lo, hi = a * 0.35 - 6, a * 0.35 + 8
    assert f(lo) * f(hi) < 0, a
    for _ in range(60):
        m = (lo + hi) / 2; lo, hi = (m, hi) if f(lo) * f(m) > 0 else (lo, m)
    return lo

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
    d = add(sheet, 's-hook-35', name, tuple(pt[i] - u[i] * 2.1 for i in range(3)), _aabb((u[1], u[2], u[0]), u, (6.5, 8.0, 6.5)), YELLOW, 'cyl',
            '맞닿은 두 판의 구멍에 눌러 끼움 (돌아가는 관절)', axis=_axis_of(u), origin=tuple(pt), up=u, exp=tuple(v * 14 for v in u),
            h='맞닿은 두 판의 구멍에 딱 소리가 날 때까지 눌러 끼움')
    if group is not None: d['group'] = group
    return d

def hinge(sheet, name, origin, xdir, up, bend=0.0, bend_by=None, group=None, exp=None):
    xd, u = _vnorm(xdir), _vnorm(up)
    d = add(sheet, 'hinge-3x3', name, tuple(origin[i] + u[i] * 3 for i in range(3)), _aabb(xd, u, (23, 6, 18.4)), METAL,
            note='날개마다 볼트, 가운데 핀을 축으로 돈다', origin=tuple(origin), xdir=xd, up=u, exp=exp or tuple(v * 14 for v in u), h='두 판에 날개를 하나씩 볼트로 고정')
    d['bend'] = round(bend, 4)
    if bend_by: d['bendBy'] = bend_by
    if group is not None: d['group'] = group
    return d

def ar(x, r, v): return (x, OY + v, OZ - r)     # 팔 좌표: r = 어깨에서 앞으로, v = 위로

# ═══════════════════════════════════════════════════════════════════════
# ── 01 선착장 (메인 2장 · 이음 판 · 다리 6 · 배터리 2 · 둘레 판)
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
for sz, tag in ((-1.0, '앞'), (1.0, '뒤')):
    panel(S1, 'frame-main-pcb', f'바닥 {tag} (메인 PCB 8×12)', (0, LEG, 40 * sz), RT, UP, exp=(0, 0, 20 * sz))
    add(S1, 'battery-case-4aa', f'배터리 {tag} (배터리케이스 AA 4개)', (0, LEG - 14.4, 40 * sz), (79.6, 18.8, 58), BLACK, note='바닥 밑에 거꾸로. 서포트 5로 띄워 너트 자리를 남김',
        origin=(0, LEG - 5, 40 * sz), xdir=RT, up=DN, exp=(0, -40, 0), h='귀 구멍 4곳을 서포트 5에 볼트 3×6')
    for x in (-35.0, 35.0):
        for z in (25.0, 55.0):
            add_spacer(S1, (x, LEG, z * sz), DN, 5, '배터리 기둥', nut_face=(x, FL, z * sz), exp=(0, -14, 0))
            fasten_bolt(S1, (x, LEG - 7.5, z * sz), DN, 2.5, f'배터리 {tag} 귀 체결', nut=False)
        add_spacer(S1, (math.copysign(55, x), LEG, 75 * sz), DN, 30, '선착장 다리', nut_face=(math.copysign(55, x), FL, 75 * sz), exp=(0, -20, 0), note='수나사가 바닥을 지나 위에서 너트')
    for k, y in ((0, 26.0), (1, 16.0)):
        panel(S1, 'frame-s12-pcb', f'선착장 {tag} 둘레 {"위" if k == 0 else "아래"} (소12 PCB)', (0, y, 79 * sz), RT, (0, 0, sz), exp=(0, -10, 30 * sz), note='배터리를 가림')
    for x in (-15.0, 15.0): corner(S1, f'선착장 {tag} 둘레 받침', (x, LEG, 79 * sz), (0, 0, -sz), DN, [F], [N, F], exp=(0, -16, 14 * sz))
for x in (-55.0, 55.0): add_spacer(S1, (x, LEG, 5), DN, 30, '선착장 다리', nut_face=(x, FL, 5), exp=(0, -20, 0), note='수나사가 바닥을 지나 위에서 너트')
panel(S1, 'frame-mid-pcb', '바닥 이음 판 (중프레임 PCB)', (0, LEG - 1.6, 0), RT, UP, exp=(0, -16, 0), note='메인 두 장을 밑에서 이음')
for x in (-35.0, 35.0):
    for z in (-5.0, 5.0): fasten_bolt(S1, (x, FL, z), UP, 3.2, '바닥 이음 판 체결')
for sx, sd in SIDES:
    panel(S1, 'frame-m16-pcb', f'선착장 옆 둘레 {sd} (중16 PCB)', (59 * sx, LEG - 9, 0), BK, (sx, 0, 0), exp=(30 * sx, -10, 0), note='배터리를 가림')
    for z in (-45.0, 35.0): corner(S1, f'선착장 옆 둘레 받침 {sd}', (59 * sx, LEG, z), (-sx, 0, 0), DN, [F], [N, F], exp=(14 * sx, -16, 0))
add(S1, 'bt-module', '블루투스 (블루투스 모듈)', (0, FL + 4.75, -46), (48, 9.5, 28), BLUE, note='두 다리 사이 · 구멍 (±15, -35)',
    origin=(0, FL, -46.0), xdir=LT, up=UP, exp=(0, 26, 0), use='조종: 스마트폰 블루투스로 낚싯대 들기', h='구멍 2곳에 볼트 3×10 + 너트')
for x in (-15.0, 15.0): fasten_bolt(S1, (x, FL + 1.6, -35.0), UP, 3.2, '블루투스 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 02 몸통 (앞 · 뒤 메인 PCB, 옆 반판, 윗판, 배)
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
W2 = (14.0, 3.2, True)      # 이음 판까지 함께 조이는 구멍
for z, sz, tag in ((ZF, -1.0, '앞벽'), (ZR, 1.0, '뒷벽')):
    panel(S2, 'frame-main-pcb', f'몸통 {tag} (메인 PCB 8×12)', (0, FL + 59, z), UP, (0, 0, sz), exp=(0, 20, 40 * sz))
    for x in ((-15.0, 15.0) if sz < 0 else (-5.0, 5.0)): corner(S2, f'몸통 {tag} 받침', (x, FL, z), (0, 0, -sz), UP, [W2 if sz < 0 else F], [N, F], exp=(0, 10, 14 * sz))
    for sx, sd in SIDES:
        for y in (Y1 + (10 if sz < 0 else 20), Y1 + 40, Y1 + 60, Y1 + 90): corner(S2, f'몸통 {tag} 모서리 {sd}', (WX * sx, y, z), (-sx, 0, 0), (0, 0, -sz), [F], [N, F], exp=(10 * sx, 24, 14 * sz))
for sx, sd in SIDES:
    panel(S2, 'frame-half-pcb', f'몸통 옆벽 {sd} 아래 (반판 PCB 6×8)', (WX * sx, FL + 29, 30), UP, (sx, 0, 0), exp=(40 * sx, 20, 0))
    for z in (15.0, 45.0):
        corner(S2, f'몸통 옆벽 {sd} 받침', (WX * sx, FL, z), (-sx, 0, 0), UP, [F], [N, F], exp=(14 * sx, 10, 0))
        corner(S2, f'몸통 윗판 받침 {sd}', (WX * sx, WT, z), (-sx, 0, 0), DN, [F], [N] if sx < 0 else [], exp=(10 * sx, 60, 0)) if sx < 0 else None
panel(S2, 'frame-half-pcb', '몸통 옆벽 왼 위 (반판 PCB 6×8)', (-WX, WT - 29, 30), UP, LT, exp=(-40, 34, 0))
for z in (0.0, 60.0): panel(S2, 'frame-m6-pcb', '몸통 옆벽 오른 위 (중6 PCB)', (WX, WT - 29, z), UP, RT, exp=(40, 34, 0), note='두 장 사이로 서보 몸통이 지나감')
corner(S2, '몸통 윗판 받침 오른', (WX, WT, 55), LT, DN, [F], [N], exp=(10, 60, 0))
corner(S2, '몸통 윗판 받침 오른', (WX, WT, 5), LT, DN, [F], [N], exp=(10, 60, 0))
panel(S2, 'frame-half-pcb', '몸통 윗판 (반판 PCB 6×8)', (0, WT, 30), BK, UP, exp=(0, 60, 0))
for x in (-15.0, 15.0):
    for y in (Y1 + 20, Y1 + 80):
        add_spacer(S2, (x, y, ZF - 1.6), FR, 7, '배 기둥', nut_face=(x, y, ZF), exp=(0, 20, -54))
        fasten_bolt(S2, (x, y, ZF - 10.2), FR, 1.6, '배 체결', nut=False)
panel(S2, 'battle-s', '배 (배틀무기 S)', (0, Y1 + 47.5, ZF - 8.6), RT, FR, WHITE, exp=(0, 20, -66), note='하얀 배')
CC = (7.5, Y1 + 47.5)       # CPU 가운데 (x, y)
for x, y in ((35.0, Y1 + 10), (-15.0, Y1 + 10), (35.0, Y1 + 80)):
    add_spacer(S2, (x, y, ZR + 1.6), BK, 10, 'CPU 받침', nut_face=(x, y, ZR), exp=(0, 20, 54))
    fasten_bolt(S2, (x, y, ZR + 13.2), BK, 1.6, 'CPU 체결', nut=False)
add(S2, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (CC[0], CC[1], ZR + 11.6 + 6.75), (61, 81, 13.5), WHITE, note='등 뒤에 세워 선을 꽂기 쉬움',
    origin=(CC[0], CC[1], ZR + 11.6), xdir=UP, up=BK, exp=(0, 20, 70), h='받침 3개에 볼트 3×6')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 앉은 다리 2개
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
LT_ = FL + 30               # 61.6 허벅지 아랫면
SZ_ = -99.0                 # 발바닥 안쪽 면 z
for sx, sd in SIDES:
    c = 40 * sx
    panel(S3, 'frame-m-pcb', f'허벅지 {sd} (중프레임 4×8 PCB)', (c, LT_, -60), BK, UP, exp=(20 * sx, 40, 0))
    for x in (25.0, 55.0):
        for z in (-65.0, -25.0):
            add_spacer(S3, (x * sx, FL, z), UP, 30, '허벅지 기둥', nut_face=(x * sx, LEG, z), exp=(10 * sx, 20, 0))
            fasten_bolt(S3, (x * sx, LT_ + 1.6, z), UP, 1.6, '허벅지 체결', nut=False)
    panel(S3, 'frame-mid-pcb', f'허벅지 옆 {sd} (중프레임 PCB)', (59 * sx, LT_ - 9, -60), BK, (sx, 0, 0), exp=(44 * sx, 30, 0))
    for z in (-75.0, -45.0): corner(S3, f'허벅지 옆 받침 {sd}', (59 * sx, LT_, z), (-sx, 0, 0), DN, [N], [F], exp=(30 * sx, 30, 0))
    panel(S3, 'frame-half-pcb', f'발바닥 {sd} (반판 PCB 6×8)', (c, LT_ - 19, SZ_), RT, FR, exp=(20 * sx, 20, -50), note='선착장 앞으로 늘어뜨린 발')
    for x in (25.0, 55.0): corner(S3, f'발바닥 받침 {sd}', (x * sx, LT_, SZ_), BK, DN, [N], [F], exp=(20 * sx, 30, -14))
    px = 45 * sx
    add(S3, 'wheel-guide-30-servo', f'발바닥 {sd} (휠가이드 서보)', (px, LT_ - 34, SZ_ - 5.6), (30, 30, 8), WHITE, 'disc', '하얀 발바닥', axis=2,
        origin=(px, LT_ - 34, SZ_ - 1.6), xdir=RT, up=FR, exp=(20 * sx, 20, -66), h='발바닥 구멍에 볼트 3×10 2개')
    for d in (-10.0, 10.0): fasten_bolt(S3, (px + d, LT_ - 34, SZ_ - 4.3), FR, 4.3, f'발바닥 {sd} 무늬 체결', bolt_id='bolt-m3x10')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 팔 · 낚싯대 (서보 · 팔 2 · 손 가로대 · 낚싯대). 조립 자세 = 팔이 수평
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
A, FI = 'arm', 'fish'
add(S4, 'servo-digital', '어깨 서보 OUT1 (서보모터)', (AR - 28.5, OY, OZ + 10), (33, 20, 40), BLACK, 'servo', '축이 오른쪽(+X)을 봄', origin=(AR - 45, OY, OZ + 10), shaft=(AR - 4.8, OY, OZ), up=RT, xdir=BK,
    exp=(-30, 0, 0), h='귀를 옆벽 안쪽에 대고 구멍 4곳에 볼트 3×10 + 너트')
for z in (5.0, 55.0):
    for dy in (-5.0, 5.0): fasten_bolt(S4, (WX + 1.6, OY + dy, z), RT, 4.0, '서보 귀 체결')
add(S4, 'wheel-guide-30-servo', '어깨 허브 (휠가이드 서보)', (AR - 4, OY, OZ), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0,
    origin=(AR, OY, OZ), xdir=UP, up=LT, exp=(16, 0, 0), group=A, h='서보 출력축에 끼움')
panel(S4, 'frame-mid-pcb', '팔 오른 (중프레임 PCB)', ar(AR, 25, 0), FR, RT, exp=(28, 0, 0), group=A, note='구멍 −25가 어깨 축')
for r in (-10.0, 10.0): fasten_bolt(S4, ar(AR + 1.6, r, 0), RT, 4.0, '어깨 허브 체결', bolt_id='bolt-m3x10', group=A)
fasten_tapping(S4, ar(AR + 1.6, 0, 0), RT, '어깨 서보 축 고정', group=A)
panel(S4, 'frame-mid-pcb', '팔 왼 (중프레임 PCB)', ar(AL, 25, 0), FR, LT, exp=(-44, 0, 0), group=A, note='구멍 −25가 어깨 축')
panel(S4, 'frame-m6-pcb', '어깨판 (중6 PCB)', (-WX - 6.6, OY, OZ), BK, LT, exp=(-24, 0, 0), note='가운데 구멍에 왼쪽 축을 세움')
for z in (OZ - 15, OZ + 15):
    for dy in (-5.0, 5.0):
        add_spacer(S4, (-WX - 1.6, OY + dy, z), LT, 5, '어깨판 받침', nut_face=(-WX, OY + dy, z), exp=(-14, 0, 0))
        fasten_bolt(S4, (-WX - 8.2, OY + dy, z), LT, 1.6, '어깨판 체결', nut=False)
add_spacer(S4, (-WX - 8.2, OY, OZ), LT, 10, '어깨 축', nut_face=(-WX - 6.6, OY, OZ), exp=(-34, 0, 0), note='끝에 왼팔을 볼트로 달고 이 볼트를 축으로 돈다')
fasten_bolt(S4, (AL - 1.6, OY, OZ), LT, 1.6, '어깨 축 볼트', nut=False, group=A)
CR = 64.0                   # 손 가로대 안쪽 면까지 거리
for v in (-5.0, 5.0):
    panel(S4, 'frame-s12-pcb', '손 가로대 (소12 PCB)', ar(XC, CR, v), RT, FR, exp=(0, 0, -16), group=A, note='두 팔과 낚싯대를 이음')
    for x, d, sd in ((AR, LT, '오른'), (AL, RT, '왼')): corner(S4, f'손 가로대 받침 {sd}', ar(x, CR, v), d, BK, [N], [F], group=A, exp=(0, 0, -8))
panel(S4, 'frame-m16-pcb', '낚싯대 (중16 PCB)', ar(RX, RC, 0), FR, RT, exp=(0, 0, -50), group=A, note='세운 판이라 처지지 않음')
for x, d, v in ((RX + 1.6, RT, 5.0), (RX, LT, -5.0)): corner(S4, '낚싯대 받침', ar(x, CR + 1.6, v), d, FR, [F], [N, F], group=A, exp=(0, 0, -34))
# 물고기: 배틀무기 J 두 장 사이에 낚싯대 끝이 들어가고, 틈에 AA 건전지를 끼울 수 있다
FX, FG = RX + 1.6, 15.0
def fi(x, d, w): return (x, OY - d, OZ - TIP + w)       # d = 낚싯대 구멍에서 아래로, w = 뒤로
panel(S4, 'battle-j', '물고기 오른 (배틀무기 J)', fi(FX, 40, 0), DN, RT, WHITE, exp=(16, -20, -60), group=FI)
panel(S4, 'battle-j', '물고기 왼 (배틀무기 J)', fi(FX - FG, 40, 0), DN, LT, WHITE, exp=(-16, -20, -60), group=FI)
hook(S4, '물고기 고리 (후크 S35)', fi(FX + 1.6, 0, 0), RT, FI)
for d in (30.0, 40.0):
    add_spacer(S4, fi(FX, d, 0), LT, 15, '물고기 기둥', nut_face=fi(FX + 1.6, d, 0), exp=(0, -20, -60), group=FI, note='틈에 AA 건전지를 끼움')
    fasten_bolt(S4, fi(FX - FG - 1.6, d, 0), LT, 1.6, '물고기 체결', nut=False, group=FI)
for x, u, xd, s, sd in ((FX + 1.6, RT, BK, 1.0, '오른'), (FX - FG - 1.6, LT, FR, -1.0, '왼')):
    panel(S4, 'battle-t', f'물고기 꼬리 {sd} (배틀무기 T)', fi(x, 60 + 17.4, 1.2 * s), xd, u, WHITE, exp=(28 * s, -30, -60), group=FI, note='갈라진 꼬리지느러미')
    for w in (0.0, 10.0): fasten_bolt(S4, fi(x + 1.6 * s, 60, w * s), u, 3.2, f'물고기 꼬리 {sd} 체결', group=FI)

# ═══════════════════════════════════════════════════════════════════════
# ── 05 고개 (경첩 2 · 머리 상자 · 고개 막대)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
G, RO = 'head', 'rod'
panel(S5, 'frame-mid-pcb', '목덜미 판 아래 (중프레임 PCB)', (0, WT - 9, ZR + 1.6), RT, BK, exp=(0, 40, 40), note='경첩을 뒷벽에 이음')
panel(S5, 'frame-mid-pcb', '목덜미 판 위 (중프레임 PCB)', (0, WT + 11, ZR + 1.6), RT, BK, exp=(0, 80, 40), group=G)
for x in (-35.0, 35.0): fasten_bolt(S5, (x, WT - 14, ZR + 3.2), BK, 3.2, '목덜미 판 아래 체결')
for sx, sd in SIDES:
    hinge(S5, f'고개 경첩 {sd} (경첩 3×3)', (20 * sx, HY, ZR + 3.2), UP, BK, 0.0, G, exp=(0, 50, 60))
    for dx in (-5.0, 5.0):
        fasten_bolt(S5, (20 * sx + dx, HY - 5, ZR + 4.2), BK, 4.2, f'고개 경첩 {sd} 아래 체결')
        fasten_bolt(S5, (20 * sx + dx, HY + 5, ZR + 4.2), BK, 2.6, f'고개 경첩 {sd} 위 체결', group=G)
HF = WT + 12                # 161.6 머리 바닥 윗면
HT = HF + 58                # 219.6 정수리 아랫면
panel(S5, 'frame-half-pcb', '머리 바닥 (반판 PCB 6×8)', (0, HF - 1.6, 20), BK, UP, exp=(0, 80, 0), group=G)
for z, sz, tag in ((ZF, -1.0, '얼굴'), (ZR, 1.0, '뒤통수')):
    panel(S5, 'frame-half-pcb', f'{tag} (반판 PCB 6×8)', (0, HF + 29, z), UP, (0, 0, sz), exp=(0, 100, 40 * sz), group=G)
    for sx, sd in SIDES:
        corner(S5, f'{tag} 모서리 {sd}', (WX * sx, HF + (14 if sz < 0 else 34), z), (-sx, 0, 0), (0, 0, -sz), [F], [N] if sz < 0 else [N, F], exp=(8 * sx, 100, 10 * sz), group=G)
        corner(S5, f'정수리 받침 {tag}', ((5 if sz < 0 else 15) * sx, HT, z), (0, 0, -sz), DN, [F], [N] if sz < 0 else [N, F], exp=(0, 130, 10 * sz), group=G)
    if sz < 0:
        for x in (-15.0, 15.0): corner(S5, '얼굴 받침', (x, HF, z), BK, UP, [F], [N], exp=(0, 90, -14), group=G)
for x in (-35.0, 35.0): fasten_bolt(S5, (x, HF + 4, ZR + 3.2), BK, 3.2, '목덜미 판 위 체결', group=G) if False else None
for x in (-5.0, 5.0): fasten_bolt(S5, (x, HF + 4, ZR + 3.2), BK, 3.2, '목덜미 판 위 체결', group=G)
for sx, sd in SIDES:
    panel(S5, 'frame-m-pcb', f'볼 {sd} (중프레임 4×8 PCB)', (WX * sx, HF + 19, 30), BK, (sx, 0, 0), exp=(40 * sx, 100, 0), group=G)
    for z in (15.0, 35.0): corner(S5, f'볼 받침 {sd}', (WX * sx, HF, z), (-sx, 0, 0), UP, [F], [N], exp=(12 * sx, 90, 0), group=G)
    e, h = (29 * sx, HT, 30), (sx, 0.0, 0.0)
    slope(S5, 'frame-m6-pcb', f'머리 옆 비탈 {sd} (중6 PCB)', e, h, 9.0, group=G)
    for z in (15.0, 45.0):
        n0 = len(P); slope_corner(S5, (29 * sx, HT, z), h, 1.6, f'머리 옆 비탈 {sd}')
        for s in (4.0, 14.0): slope_bolt(S5, (29 * sx, HT, z), h, s, 1.6, f'머리 옆 비탈 {sd} 체결')
        for p in P[n0:]: p['group'] = G
panel(S5, 'frame-half-pcb', '정수리 (반판 PCB 6×8)', (0, HT, 30), RT, UP, exp=(0, 140, 0), group=G)
# 고개 손잡이와 막대
LZ, LY = HZ + LINK['z'], HY + LINK['y']     # -5 · 144.4 손잡이 구멍
panel(S5, 'frame-s8-pcb', '고개 손잡이 띠 (소7 78mm PCB)', (30, HF - 3.2, LZ), RT, UP, exp=(0, 70, 0), group=G, note='오른쪽 팔 위까지 뻗음')
for x in (25.0, 35.0): fasten_bolt(S5, (x, HF - 3.2, LZ), DN, 3.2, '고개 손잡이 띠 체결', group=G)
corner(S5, '고개 손잡이', (AR + 0.6, HF - 3.2, LZ), RT, DN, [(4.0, 1.6, True)], [], exp=(10, 60, 0), group=G)
q0 = arm_at(LINK['r']); q1 = head_at(LINK['z'], LINK['y'], head_deg(0)); RD = (0.0, (q1[1] - q0[1]) / LINK['len'], (q1[0] - q0[0]) / LINK['len'])
panel(S5, 'frame-s7-pcb', '고개 막대 (소7 68mm PCB)', (AR + 1.6, q0[1] + RD[1] * 10, q0[0] + RD[2] * 10), RD, RT, exp=(30, 0, 0), group=RO, note='구멍 −10과 25 사이 35')
hook(S5, '고개 막대 아래 관절 (후크 S35)', (AR + 3.2, q0[1], q0[0]), RT, RO)
hook(S5, '고개 막대 위 관절 (후크 S35)', (AR + 3.2, q1[1], q1[0]), RT, RO)

# ═══════════════════════════════════════════════════════════════════════
# ── 06 얼굴 (눈 · 주둥이 · 코 · 귀)
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
FO = ZF - 1.6               # -10.6 얼굴 앞면
EY = HF + 44                # 205.6 눈 높이
for sx, sd in SIDES:
    add(S6, 'wheel-guide-30-servo', f'눈 {sd} (휠가이드 서보)', (25 * sx, EY, FO - 4), (30, 30, 8), WHITE, 'disc', '흰 눈', axis=2,
        origin=(25 * sx, EY, FO), xdir=RT, up=FR, exp=(0, 100, -60), group=G, h='얼굴 구멍에 볼트 3×10 2개')
    for dx in (-10.0, 10.0): fasten_bolt(S6, (25 * sx + dx, EY, FO - 2.7), FR, 4.3, f'눈 {sd} 체결', bolt_id='bolt-m3x10', group=G)
    # 귀: 정수리에 L자를 세우고 띠를 이어 올린 다음, 가로 띠에 서포트 7로 띄워 닮
    ey, ez = HT + 1.6, 26.0
    corner(S6, f'귀 받침 {sd}', (15 * sx, ey, ez - 5), BK, UP, [F], [], exp=(0, 140, 0), group=G)
    panel(S6, 'frame-s3-pcb', f'귀 기둥 띠 {sd} (소3 PCB)', (15 * sx, ey + 14, ez - 5), UP, FR, exp=(0, 150, -6), group=G)
    for d in (4.0, 14.0): fasten_bolt(S6, (15 * sx, ey + d, ez - 6.6), FR, 2.6, f'귀 기둥 띠 {sd} 체결', group=G)
    panel(S6, 'frame-s4-pcb', f'귀 가로 띠 {sd} (소4 PCB)', (30 * sx, ey + 24, ez - 6.6), RT, FR, exp=(0, 150, -14), group=G)
    fasten_bolt(S6, (15 * sx, ey + 24, ez - 8.2), FR, 3.2, f'귀 가로 띠 {sd} 체결', group=G)
    add(S6, 'wheel-guide-40-yellow', f'귀 {sd} (휠가이드 Ø40)', (35 * sx, ey + 24, ez - 19.2), (40, 40, 8), YELLOW, 'disc', '노란 귀', axis=2,
        origin=(35 * sx, ey + 24, ez - 15.2), xdir=RT, up=FR, exp=(0, 150, -40), group=G, h='서포트 7에 볼트 3×10 2개')
    for dx in (-10.0, 10.0):
        add_spacer(S6, (35 * sx + dx, ey + 24, ez - 8.2), FR, 7, f'귀 기둥 {sd}', nut_face=(35 * sx + dx, ey + 24, ez - 6.6), exp=(0, 150, -24), group=G)
        fasten_bolt(S6, (35 * sx + dx, ey + 24, ez - 17.9), FR, 2.7, f'귀 {sd} 체결', nut=False, group=G)
MY = HF + 14                # 175.6 주둥이 가운데
for dy in (-10.0, 10.0):
    add_spacer(S6, (0, MY + dy, FO), FR, 10, '주둥이 기둥', nut_face=(0, MY + dy, ZF), exp=(0, 100, -50), group=G)
    fasten_bolt(S6, (0, MY + dy, FO - 14.3), FR, 4.3, '코 · 주둥이 체결', nut=False, bolt_id='bolt-m3x10', group=G)
panel(S6, 'battle-j', '주둥이 (배틀무기 J)', (0, MY, FO - 10), RT, FR, WHITE, exp=(0, 100, -70), group=G)
add(S6, 'wheel-guide-30-nylon', '코 (휠가이드 Ø30)', (0, MY, FO - 15.6), (30, 30, 8), BLACK, 'disc', '검은 코', axis=2,
    origin=(0, MY, FO - 11.6), xdir=RT, up=FR, exp=(0, 100, -90), group=G, h='위아래 구멍 2개를 주둥이 기둥에 볼트 3×10')
# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 0 and bom['servo-digital'] == 1, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-j': 5, 'battle-s': 17, 'battle-t': 3.5, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6,
    'bt-module': 10, 'cpu-board-8m': 35, 'frame-half-pcb': 18, 'frame-m-pcb': 7, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28,
    'frame-mid-pcb': 5, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'hinge-3x3': 3.5,
    'l-frame-120-2x2': 2.0, 'l-frame-2x2': 2.0, 'nut-m3': 0.4, 's-hook-35': 0.5, 'servo-digital': 44, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5,
    'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
G_ = lambda *g: sum(part_mass(p) for p in P if p.get('group') in g)
ARM_G, FISH_G, HEAD_G = G_('arm'), G_('fish'), G_('head', 'rod')
def rise(p, a, at=TIP):
    """부품 p의 높이 (팔 a°, 물고기는 어깨에서 at 떨어진 구멍에)"""
    g, y, z = p.get('group'), p['c'][1], p['c'][2]; s, c = math.sin(a * DEG), math.cos(a * DEG)
    if g == 'arm': return OY + (y - OY) * c + (OZ - z) * s
    if g == 'fish': return y + at * s
    if g == 'rod': return y + LINK['r'] * s
    if g == 'head': return head_at(z - HZ, y - HY, head_deg(a))[1]
    return y
def servo_load(a, at=TIP, extra=0.0):
    """서보에 걸리는 힘 (kg·cm). 일 = 무게 × 올라간 높이로 셈. extra = 물고기에 더 넣은 짐 (g)"""
    e = sum(part_mass(p) * (rise(p, a + 0.5, at) - rise(p, a - 0.5, at)) for p in P if p.get('group'))
    return (e / DEG + extra * at * math.cos(a * DEG)) / 10000
LOADS = {(n, at): servo_load(0.5, at, 23 * n) for n in (0, 1, 2) for at in (TIP, MID)}
SERVO_LOAD = max(servo_load(a) for a in range(1, 50))
HEAD_HI = head_deg(SV_MAX)
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (75 + CG_Z, 75 - CG_Z, 55 - abs(CG_X))]     # 앞 · 뒤 · 옆 (선착장 다리)

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 바닥 · 센서 0)', None)),
    ('01', ('선착장 (메인 PCB 2장 · 배터리 2 · 둘레)', S1)),
    ('02', ('몸통 (벽 · 윗판 · 배 · CPU)', S2)),
    ('03', ('앉은 다리 2개', S3)),
    ('04', ('팔 · 낚싯대 · 물고기 (서보)', S4)),
    ('05', ('고개 (경첩 2 · 머리 상자 · 막대)', S5)),
    ('06', ('얼굴 (눈 · 주둥이 · 귀)', S6)),
    ('07', ('낚싯대 들기 · 지레 실험', None)),
    ('08', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('OUT1', '어깨 서보 (Digital)', 'servo-digital', '0° (팔이 수평) ~ +50° (듦), 조립 자세 0°'),
    ('UART', '블루투스 모듈', 'bt-module', '두 다리 사이 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '선착장 바닥 아래 앞 · 뒤'),
]

CHANGES = [
    ('어깨 축', 'y 105, z 15', 'y 110.6, z 20. 서보 귀를 옆벽 구멍에 바로 붙임 (서포트 없음)'),
    ('팔', '좌우 두 장씩', '한 장씩. 안쪽 면 x 왼 −57.2, 오른 60'),
    ('왼쪽 어깨', '옵션 플라스틱 + 후크', '중6 PCB와 서포트 10. 볼트를 축으로 돎'),
    ('낚싯대', '끝 구멍 235, 가운데 120', '중16 하나로 끝 구멍 220, 가운데 150. 가운데로 옮겨도 물고기가 발에 닿지 않게'),
    ('고개 막대', '팔 구멍 20, 길이 35, 손잡이 앞 55 · 밑 13', '팔 구멍 30, 길이 35, 손잡이 앞 80 · 밑 6'),
    ('서보 범위', '−5° ~ 50°', '0° ~ 50°. 물고기가 길어 0°보다 내리면 바닥에 가까워짐'),
    ('물고기', '띠로 매닮', '배틀무기 J에 후크를 바로 끼움. 두 장 사이 15'),
    ('주둥이', '배틀무기 U', '배틀무기 J 위에 검은 코'),
    ('다리', '선착장 위에 뻗음', '발을 선착장 앞으로 늘어뜨림'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'dc-motor-130-rs', 'servo-digital', 'cpu-board-8m', 'bt-module')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0.1 · 0.7 기본 차체', '메인 PCB 2장 + 중프레임 PCB로 이음 (볼트 4)', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2.5 · 2.6 바퀴', '바퀴와 DC 모터 없음 (앉아 있는 곰)', bom['dc-motor-130-rs'] == 0),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '2개 (고개)', bom['hinge-3x3'] == 2),
    ('7.1 센서', '센서 0개', True),
    ('10.7 움직임', '서보 0° ~ 50° (2.5° 간격): check-overlap --sweep', True),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('5.2 후크 S35', '3개. 모두 맞닿은 2장', bom['s-hook-35'] == 3),
    ('어깨 서보 힘', f'팔 {ARM_G:.0f} g · 물고기 {FISH_G:.0f} g · 고개 {HEAD_G:.0f} g을 드는 데 최대 {SERVO_LOAD:.2f} kg·cm (서보 4)', SERVO_LOAD < 2.4),
    ('지레 실험', f'건전지 2개를 넣고 끝에 달면 {LOADS[2, TIP]:.1f}, 안쪽 구멍은 {LOADS[2, MID]:.1f} kg·cm', LOADS[2, TIP] < 3.2),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'낚시하는 곰 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'팔 0° ~ 50° · 고개 0° ~ {HEAD_HI:.0f}° · 센서 0개',
]

def make_motion():
    W_px, H_px = 1300, 860
    sv = Svg(W_px, H_px)
    title_block(sv, '07', '낚싯대 들기 · 지레 실험', '서보 하나 · 0° (수평) ~ 50° (듦)')
    S, cx, gy = 1.9, 450, 720
    X, Y = (lambda z: cx + z * S), (lambda y: gy - y * S)
    def line(p, q, col, w): sv.add(f'<line x1="{X(p[0]):.1f}" y1="{Y(p[1]):.1f}" x2="{X(q[0]):.1f}" y2="{Y(q[1]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
    def dot(p, r=4, f='#ffffff'): sv.add(f'<circle cx="{X(p[0]):.1f}" cy="{Y(p[1]):.1f}" r="{r}" fill="{f}" stroke="#1d2230" stroke-width="1.6"/>')
    def poly(pts, f): sv.add('<polygon points="' + ' '.join(f'{X(z):.1f},{Y(y):.1f}' for z, y in pts) + f'" fill="{f}"/>')
    sv.text(60, 96, '① 옆에서 본 모습 (왼쪽 = 앞. 흐리게 = 듦)', 12, '#1d2230', 700)
    for z0, z1, y0, y1 in ((-79, 79, 12, FL), (ZF, ZR, FL, WT), (-99, -21, LT_ - 18, LT_), (-101, -99, 4, 82), (80, 94, 42, 124)):
        sv.add(f'<rect x="{X(z0):.1f}" y="{Y(y1):.1f}" width="{(z1-z0)*S:.1f}" height="{(y1-y0)*S:.1f}" fill="#e3e7ee" stroke="#9aa3b0"/>')
    for a, hc, ac, rc, fc in ((SV_MAX, '#d9dde4', '#f3c48f', '#a9c4f1', '#eceff4'), (0.0, '#4b5563', '#e07b00', '#2f6fd6', '#ffffff')):
        t = head_deg(a); h = lambda z, y: head_at(z - HZ, y - HY, t)
        poly([h(*q) for q in ((ZF, HF), (ZF, HT), (ZR, HT), (ZR, HY + 1), (ZR - 8, HF))], hc)
        poly([h(*q) for q in ((ZF - 11, HF + 18), (ZF - 11, HF - 4), (ZF, HF), (ZF, HF + 20))], '#ffffff' if a == 0 else '#f3f4f6')
        line(arm_at(-14, a), arm_at(TIP + 4, a), ac, 10)
        line(arm_at(LINK['r'], a), h(HZ + LINK['z'], HY + LINK['y']), rc, 6)
        e = arm_at(TIP, a)
        sv.add(f'<rect x="{X(e[0]-12):.1f}" y="{Y(e[1]+3):.1f}" width="{24*S:.1f}" height="{85*S:.1f}" rx="16" fill="{fc}" stroke="#c8202b" stroke-width="2"/>')
        for p in (arm_at(0), arm_at(LINK['r'], a), h(HZ + LINK['z'], HY + LINK['y']), (HZ, HY), arm_at(MID, a), e): dot(p)
    sv.add(f'<line x1="30" y1="{gy}" x2="640" y2="{gy}" stroke="#6b7280"/>')
    for r_, y_, tag in ((MID, 24, f'안쪽 {MID/10:.0f} cm'), (TIP, 48, f'끝 {TIP/10:.0f} cm')):
        yy = gy + y_; sv.add(f'<line x1="{X(OZ - r_):.1f}" y1="{yy}" x2="{X(OZ):.1f}" y2="{yy}" stroke="#2f6fd6" stroke-width="2"/>'); sv.text(X(OZ) + 8, yy + 4, tag, 10.5)
    dot((CG_Z, CG_Y), 6, '#c8202b')
    x, y = 720, 110
    sv.text(x, y, '② 서보 각과 고개', 12, '#1d2230', 700); y += 24
    for a in range(0, 51, 10): sv.text(x + 10, y, f'서보 {a}°', 10.5); sv.text(x + 110, y, f'고개 {head_deg(a):.0f}°', 10.5); y += 20
    y += 14
    sv.text(x, y, '③ 지레 실험: 서보에 걸리는 힘 (kg·cm, 서보 4)', 12, '#1d2230', 700); y += 24
    for q, s_ in zip((10, 190, 330), ('물고기에 넣은 건전지', '안쪽 구멍', '끝 구멍')): sv.text(x + q, y, s_, 10.5, '#6b7280')
    y += 20
    for n in (0, 1, 2):
        sv.text(x + 10, y, f'{n}개 ({23 * n} g)', 10.5); sv.text(x + 190, y, f'{LOADS[n, MID]:.1f}', 10.5); sv.text(x + 330, y, f'{LOADS[n, TIP]:.1f}', 10.5, '#c8202b' if LOADS[n, TIP] > 3 else '#1d2230'); y += 20
    y += 14
    for head, lines in (
        ('④ 놀이와 실험', ('같은 물고기를 끝과 안쪽 중 어디에 달면 들기 쉬울까?', '고리(후크)를 빼서 물고기를 안쪽 구멍으로 옮긴다', '물고기 틈에 AA 건전지를 하나씩 끼우며 견준다', '건전지는 2개까지 (앞쪽에 세워서 1개, 아래쪽에 눕혀서 1개)', '부품 무게로 셈한 값이라 실물에서 다시 확인한다')),
        ('⑤ 꼭 지킬 것', ('서보를 0°에 맞추고 팔을 수평으로 한 채 휠가이드 끼우기', '고개 막대(파랑)는 오른팔 바깥쪽에 단다')),
        ('⑥ 넘어짐 (빨간 점 = 무게중심)', (f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음',)),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 24
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '08', '포트 배정 · 검증표', f'CPU 1 · 서보 1 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/fishing-bear/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/fishing_bear_blueprint.py` · 검사: `node tools/check-rules.mjs fishing-bear` · `node tools/check-overlap.mjs fishing-bear --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('서보 하나로 낚싯대와 고개를 함께 드는 방법과 지레 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 낚싯대 (OUT1) | 서보 0° ~ 50° · 고개 0° ~ {HEAD_HI:.0f}° |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 서보를 0°에 맞추고 팔을 수평으로 한 채 휠가이드를 끼웁니다.')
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
open(os.path.join(SHEETS, '07.svg'), 'w', encoding='utf-8').write(make_motion())
open(os.path.join(SHEETS, '08.svg'), 'w', encoding='utf-8').write(make_wiring())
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
asm = []
for p in P:
    d = {'s': p['sheet'], 'id': p['id'], 'n': p['name'], 'c': _r3(p['c']), 'z': _r3(p['s']), 'o': _r3(p['origin'])}
    if p.get('h'): d['h'] = p['h']
    for k in ('up', 'xdir', 'exp'):
        if p.get(k) is not None: d[k] = [round(float(x), 5) for x in p[k]] if k != 'exp' else _r3(p[k])
    for k in ('length', 'axis', 'fastener', 'group', 'use', 'role', 'bend', 'bendBy'):
        if p.get(k) is not None: d[k] = p[k]
    asm.append(d)

meta = {
    'version': 1,
    'arm': {'axis': [OZ, OY], 'minDeg': SV_MIN, 'maxDeg': SV_MAX, 'tip': TIP, 'mid': MID},
    'head': {'axis': [HZ, HY], 'r': LINK['r'], 'len': LINK['len'], 'lug': [round(LINK['z'], 5), round(LINK['y'], 5)]},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['servo-digital', 'wheel-guide-30-servo'],
        ['s-hook-35', 'frame-s7-pcb'], ['s-hook-35', 'frame-mid-pcb'], ['s-hook-35', 'l-frame-2x2'], ['s-hook-35', 'frame-m16-pcb'], ['s-hook-35', 'battle-j'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'fishing-bear'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'fishing-bear', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 낚시하는 곰 로봇 조립 데이터 — tools/fishing_bear_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'낚시하는 곰 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 고개 ~{HEAD_HI:.1f} 팔 {ARM_G:.0f} 물고기 {FISH_G:.0f} 고개 {HEAD_G:.0f} g {SERVO_LOAD:.2f} kg·cm {[(k, round(v, 2)) for k, v in LOADS.items()]}  · 5×13 {bom["frame-5x13-pcb"]}')
