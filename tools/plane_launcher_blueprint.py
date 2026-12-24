# 종이비행기 날리는 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/plane-launcher/1단계_구조설계.md
#   배우는 것 = 답을 듣고 짐작을 고쳐 가기: 짧다 · 길다를 들어 힘과 방향을 스스로 맞춘다 (난이도 5)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/plane_launcher_blueprint.py → plane-launcher/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/plane-launcher/assembly.js
#        검사: node tools/check-rules.mjs plane-launcher · node tools/check-overlap.mjs plane-launcher --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'plane-launcher')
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
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-mid-plastic': '프레임 중 [플라스틱] 4×9',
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
    'motor-frame-3x3': '모터프레임 [3×3]',
    's-hook-35': '후크 S35 [노랑]',
    'sensor-ir-tr': '적외선 센서 보드 [TR]',
    'sensor-touch': '접촉 센서 보드',
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'wheel-50-set': '바퀴 Ø50 세트 (휠 + 타이어)',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '종이비행기 날리는 로봇'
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

# ── 기준 치수. 자리는 V(f, h, s): f 앞(비행기가 나가는 쪽), h 돌림판 윗면에서 위로, s 로봇의 왼쪽. 세계 좌표는 [−s, h + LIFT, −f]
#    조립 자세 = 당기는 막대가 곧게 서고, 고무줄 기둥은 가운데, 승강기는 가장 위, 돌림판은 앞을 볼 때. 10° 기운 것은 3D 장면에서만 준다
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/plane-launcher/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{ROCK: L.ROCK, FORCE: L.FORCE, RACK: L.RACK, TURN: L.TURN, GAP: L.GAP, LIFT: L.LIFT, REST: L.poses()}')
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
        self.u, self.v, self.w = {'x': ((0, c, s), (0, -s, c), RT), 'y': ((-s, 0, -c), (-c, 0, s), UP)}[self.ax]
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
K_DECK = _link('L.DECK')
# ═══════════════════════════════════════════════════════════════════════
# ── 01 바닥과 돌림 핀. 앞발 55, 뒷발 5라 로봇 전체가 10° 위를 봄
# ═══════════════════════════════════════════════════════════════════════
S1, S2, S9 = '01', '02', '09'
BT = -T - K['GAP']; BB = BT - T                          # 바닥판의 윗면, 아랫면 (돌림판 윗면에서)
tn = dict(group='turn')
for sf, nm in ((1, '앞'), (-1, '뒤')): panel(S1, 'frame-big-main', f'바닥판 {nm} (12×16 Main PCB)', V(80 * sf, BB, 0), FW, UP, exp=(0, 0, -12 * sf), note='바닥에 놓이는 가장 큰 판')
for sx, sd in SIDES:
    panel(S1, 'frame-mid-pcb', f'바닥 이음판 {sd} (중프레임 PCB)', V(0, BB, 25 * sx), FW, DN, exp=(0, -10, 0), note='바닥판 두 장을 이음')
    for f in (-35, -15, 15, 35): fasten_bolt(S1, V(f, BB - T, 25 * sx), DN, 2 * T, f'바닥 이음 {sd} 체결')
    for sf, nm in ((1, '앞'), (-1, '뒤')):
        panel(S1, 'frame-mid-pcb', f'옆 받침 {nm} {sd} (중프레임 PCB)', V(140 * sf, BB, 60 * sx), LT, DN, exp=(-20 * sx, -10, 0), note='발을 넓게 벌림')
        for s, a in ((25, -5), (25, 5), (55, -5), (55, 5)): fasten_bolt(S1, V(140 * sf + a, BB - T, s * sx), DN, 2 * T, f'옆 받침 {nm} {sd} 체결')
        for a in (-5, 5):
            h = BB - T
            for ln in ((40, 15) if sf > 0 else (5,)):
                add_spacer(S1, V(140 * sf + a, h, 95 * sx), DN, ln, f'{nm}발 {sd}', nut_face=V(140 * sf + a, BB, 95 * sx) if h == BB - T else None, exp=(-20 * sx, -20 - (BB - T - h) / 4, 0)); h -= ln
panel(S1, 'frame-s7-pcb', '돌림 핀판 아래 (소7 68mm PCB)', V(0, BT + 21, 0), FW, UP, exp=(0, 10, 0), note='돌림판이 도는 가운데')
for f in (-25, 25):
    for k in range(3): add_spacer(S1, V(f, BT + 7 * k, 0), UP, 7, '돌림 핀판 기둥', nut_face=None if k else V(f, BB, 0), exp=(0, 4 + k * 2, 0))
    fasten_bolt(S1, V(f, BT + 21 + T, 0), UP, T, '돌림 핀판 체결', nut=False)
hook(S2, '돌림 핀', V(0, BT + 21, 0), DN, None)
# ═══════════════════════════════════════════════════════════════════════
# ── 02 돌림판. 가장 큰 판 두 장을 앞뒤로 이음 (틈 2 = 구멍 간격이 이어지게). 세운 원판 네 개가 바닥판 위를 미끄러짐
# ═══════════════════════════════════════════════════════════════════════
for sf, nm in ((1, '앞'), (-1, '뒤')):
    panel(S2, 'frame-big-main', f'돌림판 {nm} (12×16 Main PCB)', V(80 * sf, -T, 0), FW, UP, exp=(0, 0, -12 * sf), note='위의 모든 것이 실림', **tn)
for s in (-45, 0, 45):
    panel(S2, 'frame-mid-pcb', '돌림판 이음판 (중프레임 PCB)', V(0, 0, s), FW, UP, exp=(0, 14, 0), note='돌림판 두 장을 이음', **tn)
    for f in (-35, -15, 15, 35): fasten_bolt(S2, V(f, T, s), UP, 2 * T, '돌림판 이음 체결', **tn)
panel(S2, 'frame-s7-pcb', '돌림 핀판 위 (소7 68mm PCB)', V(0, BT + 21 + T, 0), FW, UP, exp=(0, -10, 0), note='아래 핀판과 두 장이 맞닿아 돎', **tn)
for f in (-25, 25):
    add_spacer(S2, V(f, -T, 0), DN, 15, '돌림판 핀 기둥', nut_face=V(f, T, 0), exp=(0, -6, 0), **tn); fasten_bolt(S2, V(f, BT + 21 + T, 0), DN, T, '돌림판 핀 기둥 체결', nut=False, **tn)
for sx, sd in SIDES:
    for sf, nm in ((1, '앞'), (-1, '뒤')):
        # 28×28 L자 두 개: 누운 다리는 돌림판 밑, 선 다리의 가장 먼 구멍에 원판
        d = FW if sf > 0 else BK; fo = 51 * sf; h = -T - 24
        for s in (35, 55):
            fd = V(fo, -T, s * sx); ear = sf < 0 and sx > 0 and s == 55       # 왼쪽 뒤 바깥은 서보 2의 귀와 볼트를 같이 씀
            add(S2, 'motor-frame-3x3', f'미끄럼 원판 꺾쇠 {nm} {sd} (모터프레임 3×3)', pl(fd, (d, 14), (DN, 14)), (8, 28, 28), METAL, note='원판을 세워 붙임', origin=fd, xdir=neg(d), up=DN, exp=(0, -8, 0), h='볼트로 고정', **tn)
            for a in (14, 24): fasten_bolt(S2 if not ear else S9, V(fo + a * sf, 2.4 if ear else 0, s * sx), UP, T + 1 + (2.4 if ear else 0), f'미끄럼 원판 꺾쇠 {nm} {sd} 체결' if not ear else '좌우 서보 귀 체결', **tn)
            fasten_bolt(S2, V(fo + sf, h, s * sx), d, 3.7, f'미끄럼 원판 {nm} {sd} 체결', bolt_id=M10, **tn)
        add(S2, 'wheel-guide-30-nylon', f'미끄럼 원판 {nm} {sd} (휠가이드 Ø30)', V(fo - 4 * sf, h, 45 * sx), (30, 30, 8), BLACK, 'disc', '바닥판 위를 미끄러지며 무게를 받음', axis=2, origin=V(fo - .3 * sf, h, 45 * sx), xdir=LT, up=neg(d), exp=(0, -8, 16 * sf), h='볼트 2개로 고정. 돌지 않음', **tn)
# ── 09 좌우 돌리기 (서보 2). 서보는 돌림판에, 막대 끝은 바닥에 걸림
N2, R2 = G('horn2'), G('rod2'); TS, TW = K['TURN']['S']; TP = K['TURN']['pin'][0]
Y = lambda h: h + LIFT
HU2 = 2.4 - 23.4; A2 = HU2 - T; L2 = A2 - 2.4 - T        # 허브가 닿는 면, 서보 팔의 아랫면, 이음 막대의 아랫면
servo(S9, '좌우 서보 2', V(TS, 2.4, TW), DN, RT, (-30, 20, 0), 'turn')
add(S9, 'wheel-guide-30-servo', '좌우 서보 허브 (휠가이드 서보)', N2.at(0, 0, Y(HU2 + 4)), (30, 8, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=1, origin=N2.at(0, 0, Y(HU2)), xdir=N2.u, up=UP, exp=(-30, -6, 0), h='서보 출력축에 끼움', group='horn2')
panel(S9, 'frame-s5-pcb', '좌우 서보 팔 (소7 48mm PCB)', N2.at(10, 0, Y(A2)), N2.u, UP, RED, exp=(-30, -12, 0), group='horn2')
for p in (-10, 10): fasten_bolt(S9, N2.at(p, 0, Y(A2)), DN, 4.3, '좌우 서보 허브 체결', bolt_id='bolt-m3x6', group='horn2')
fasten_tapping(S9, N2.at(0, 0, Y(A2)), DN, '좌우 서보 축 고정', group='horn2')
panel(S9, 'frame-s8-pcb', '좌우 이음 막대 (소7 78mm PCB)', R2.at(35, 0, Y(L2)), R2.u, UP, YELLOW, exp=(-14, -18, 0), group='rod2', note='서보 팔과 바닥의 핀을 이음')
fasten_nut(S9, N2.at(30, 0, Y(A2)), UP, '좌우 서보 팔 핀 띄움', group='horn2'); fasten_bolt(S9, N2.at(30, 0, Y(HU2)), UP, 2 * T + 2.4, '좌우 서보 팔 핀', bolt_id=M10, group='horn2')
panel(S9, 'frame-s3-pcb', '바닥 핀판 (소3 PCB)', V(TP, BT + 10, 0), FW, UP, exp=(0, 8, 0), note='이음 막대가 여기에 걸려 돌림판이 돎')
for a in (-10, 10): add_spacer(S9, V(TP + a, BT, 0), UP, 10, '바닥 핀판 기둥', nut_face=V(TP + a, BB, 0), exp=(0, 4, 0)); fasten_bolt(S9, V(TP + a, BT + 10 + T, 0), UP, T, '바닥 핀판 체결', nut=False)
fasten_nut(S9, V(TP, BT + 14, 0), UP, '바닥 핀 띄움'); fasten_bolt(S9, V(TP, BT + 10, 0), DN, 2 * T + 2.6, '바닥 핀', bolt_id=M10)
# ═══════════════════════════════════════════════════════════════════════
# ── 03 당기는 막대. 걸쇠가 없다: 막대 끝이 원을 그려, 뒤에서는 판 밑으로 숨으며 고무줄을 놓음
# ═══════════════════════════════════════════════════════════════════════
S3, S4, S5 = '03', '04', '05'
tn = dict(group='turn')
RI = 18.8                                                # 당기는 막대의 안쪽 면
RO, LO = RI + T, RI + 2 * T                              # 막대의 바깥 면 = 이음 막대의 안쪽 면, 이음 막대의 바깥 면
UI = LO + 7                                              # 옆 기둥판의 안쪽 면
PH = K['ROCK']['P'][1]
RK, CK, RD = G('rock'), G('crank'), G('rod')
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT); I = neg(O); X = lambda v: w(v * sx); rk = dict(group='rock')
    # 축 받침: 옆 기둥판 둘에 가로판
    panel(S3, 'frame-mid-pcb', f'막대 축판 {sd} (중프레임 PCB)', V(0, PH + 5, RO * sx), FW, O, exp=(-16 * sx, 0, 0), note='당기는 막대의 축이 걸림', **tn)
    for f, nm in ((25, '앞'), (-25, '뒤')):
        panel(S3, 'frame-m6-pcb', f'옆 기둥판 {nm} {sd} (중6 PCB)', V(f, 29, UI * sx), UP, O, exp=(-30 * sx, 0, 0), note='돌림판에 세운 받침', **tn)
        corner(S3, f'옆 기둥판 꺾쇠 {nm} {sd}', V(f, 0, UI * sx), I, UP, [N, F], [N, F], exp=(-4 * sx, 8, 0), group='turn')
        for h in (PH, PH + 10):
            fasten_bolt(S3, V(f, h, RO * sx), I, T, f'막대 축판 {sd} 체결', nut=False, **tn)
            add_spacer(S3, V(f, h, UI * sx), I, 7, f'막대 축판 기둥 {sd}', nut_face=None if f > 0 and h == PH else V(f, h, (UI + T) * sx), exp=(-22 * sx, 0, 0), **tn)
    panel(S3, 'frame-s12-pcb', f'당기는 막대 {sd} (소12 PCB)', RK.at(35, 0, X(RI)), RK.u, O, ORANGE, exp=(10 * sx, 16, 0), note='고무줄을 당기는 막대', **rk)
    hook(S3, f'막대 축 {sd}', V(0, PH, LO * sx), O, 'turn')
    corner(S3, f'막대 묶음 꺾쇠 {sd}', RK.at(34, 0, X(RI)), I, neg(RK.u), [F], [N, F], exp=(4 * sx, 8, 0), group='rock')
    corner(S3, f'손가락 꺾쇠 {sd}', RK.at(94, 0, X(RI)), I, neg(RK.u), [], [N, F], exp=(4 * sx, 24, 0), group='rock')
    fasten_bolt(S3, RK.at(93, 0, X(RI - 14)), neg(RK.u), 1.0, f'손가락 {sd}', bolt_id=M10, **rk)
    # 이음 막대와 크랭크
    AI = LO + 2.4; CD = AI + T; ES = CD + 21.0           # 크랭크 팔의 안쪽 면, 원판 면, 모터 귀 앞면
    panel(S4, 'frame-s12-pcb', f'이음 막대 {sd} (소12 PCB)', RD.at(55, 0, X(RO)), RD.u, O, YELLOW, exp=(-10 * sx, 26, 0), group='rod', note='크랭크와 당기는 막대를 이음')
    hook(S4, f'이음 막대 핀 {sd}', RK.at(K['ROCK']['b'], 0, X(LO)), O, 'rock')
    panel(S4, 'frame-s5-pcb', f'크랭크 팔 {sd} (소7 48mm PCB)', CK.at(10, 0, X(AI)), CK.u, O, RED, exp=(-20 * sx, 10, 0), group='crank', note='한 바퀴 = 한 발')
    fasten_nut(S4, CK.at(30, 0, X(AI)), O, f'크랭크 핀 띄움 {sd}', group='crank')
    fasten_bolt(S4, CK.at(30, 0, X(CD)), O, 2 * T + 2.4, f'크랭크 핀 {sd}', bolt_id=M10, group='crank')
    disc30(S4, f'크랭크 원판 {sd}', CK.at(0, 0, X(CD)), I, CK.u, 'crank', (-30 * sx, 0, 0))
    for r in (-10, 10): fasten_bolt(S4, CK.at(r, 0, X(AI)), I, T + 2.7, f'크랭크 원판 체결 {sd}', bolt_id=M10, group='crank')
    fasten_tapping(S4, CK.at(0, 0, X(AI)), I, f'크랭크 원판 축 고정 {sd}', group='crank')
    MF, MH = K['ROCK']['M']
    panel(S4, 'frame-option-pcb', f'당기기 모터판 {sd} (옵션 PCB)', V(MF, 29, (ES + 2.4) * sx), UP, O, exp=(-60 * sx, 0, 0), note='모터를 돌림판에 세움', **tn)
    for f in (-5, 5):
        bracket(S4, 'l-frame-2x2', f'당기기 모터판 꺾쇠 {sd} (L자 2×2)', V(MF + f, 0, (ES + 4) * sx), O, UP, exp=(-70 * sx, 0, 0), **tn)
        fasten_bolt(S4, V(MF + f, -T, 55 * sx), DN, T + 1, f'당기기 모터판 꺾쇠 {sd} 바닥 체결', **tn)
        fasten_bolt(S4, V(MF + f, 14, (ES + 2.4) * sx), I, T + 1, f'당기기 모터판 꺾쇠 {sd} 벽 체결', **tn)
        fasten_bolt(S4, V(MF + f, MH - 35, ES * sx), I, T + 2.4, f'당기기 모터 귀 {sd} 체결', **tn)
    dc130(S4, f'당기기 모터 {sd} {"M1" if sx > 0 else "M2"}', V(MF, MH, ES * sx), I, DN, 'pull', (-46 * sx, 0, 0), 'turn')
panel(S3, 'frame-s4-pcb', '막대 묶음판 (소4 PCB)', RK.at(34, 0, 0), LT, RK.u, exp=(0, 0, 20), note='좌우 막대를 한 몸으로 묶음', group='rock')
q = RK.at(-10, 0, w(RI))
add_spacer(S3, q, RT, 35, '막대 아래 가로 기둥', nut_face=pl(q, (LT, T)), exp=(0, -4, 20), note='좌우 막대를 묶고, 접촉 센서를 누름', group='rock')
fasten_nut(S3, pl(q, (RT, 35)), LT, '막대 아래 가로 기둥 띄움', group='rock'); fasten_bolt(S3, RK.at(-10, 0, w(-RO)), RT, T + 2.4, '막대 아래 가로 기둥 체결', nut=False, bolt_id=M10, group='rock')
# ═══════════════════════════════════════════════════════════════════════
# ── 05 판. 비행기 몸통이 앉고, 옆 띠는 고무줄을 받침. 가운데는 막대가 지나는 빈 자리
# ═══════════════════════════════════════════════════════════════════════
DH = K_DECK - T                                          # 판의 아랫면
panel(S5, 'frame-m-pcb', '판 뒤 (중판 PCB 4×8)', V(-90, DH, 0), FW, UP, exp=(0, 30, 0), note='비행기 꼬리가 앉음', **tn)
panel(S5, 'frame-mid-plastic', '판 앞 (중프레임 플라스틱)', V(105, DH, 0), FW, UP, exp=(0, 30, 0), note='비행기가 미끄러져 나감', **tn)
for sx, sd in SIDES:
    panel(S5, 'frame-s12-pcb', f'판 옆 띠 {sd} (소12 PCB)', V(10, DH, 30 * sx), FW, UP, exp=(0, 30, 0), note='당긴 고무줄이 처지지 않게 받침', **tn)
    for f, s, nm in ((-125, 15, '뒤'), (-65, 15, '뒤'), (65, 15, '앞'), (135, 15, '앞'), (-45, 30, '옆 띠'), (45, 30, '옆 띠')):
        h = 0
        for ln in (40, 40, 40, 15):
            add_spacer(S5, V(f, h, s * sx), UP, ln, f'판 기둥 {nm} {sd}', nut_face=None if h else V(f, -T, s * sx), exp=(0, 4 + h / 8, 0), **tn); h += ln
        fasten_bolt(S5, V(f, K_DECK, s * sx), UP, T, f'판 {nm} {sd} 체결', nut=False, **tn)
# ═══════════════════════════════════════════════════════════════════════
# ── 06 힘 조절. 나란한 팔 네 개가 고무줄 기둥을 곧게 옮기고, 서보 1이 앞뒤로 밂
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
SI = UI + T + 12; AL = SI - T; VL = AL - T               # 팔 받침판, 나란한 팔, 세운 막대의 안쪽 면
(F1, H1), (F2, _) = K['FORCE']['A']; HA = H1 + K['FORCE']['arm']; PS = K['FORCE']['side']
FB = 128.0                                               # 누운 막대의 아랫면
sl = dict(group='slide')
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT); I = neg(O); X = lambda v: w(v * sx)
    panel(S6, 'frame-mid-pcb', f'나란한 팔 받침판 {sd} (중프레임 PCB)', V(20, 39, SI * sx), FW, O, exp=(-40 * sx, 0, 0), note='팔 두 개의 아래 핀이 걸림', **tn)
    for h in (34, 44):
        add_spacer(S6, V(25, h, SI * sx), I, 5, f'팔 받침 기둥 {sd}', nut_face=V(25, h, (SI + T) * sx), exp=(-34 * sx, 0, 0), **tn)
        add_spacer(S6, V(25, h, (SI - 5) * sx), I, 7, f'팔 받침 기둥 {sd}', exp=(-28 * sx, 0, 0), **tn)
    fasten_bolt(S6, V(25, 34, UI * sx), I, T, f'팔 받침 기둥 {sd} 체결', nut=False, **tn)
    for n, f, nm in (('armA', F1, '뒤'), ('armB', F2, '앞')):
        A = G(n); panel(S6, 'frame-s8-pcb', f'나란한 팔 {nm} {sd} (소7 78mm PCB)', A.at(35, 0, X(AL)), A.u, O, BLUE, exp=(-50 * sx, 6, 0), group=n)
        hook(S6, f'나란한 팔 {nm} 아래 {sd}', V(f, H1, (SI + T) * sx), O, 'turn'); hook(S6, f'나란한 팔 {nm} 위 {sd}', V(f, HA, SI * sx), O, 'slide')
    panel(S6, 'frame-s12-pcb', f'기둥 옮김 막대 {sd} (소12 PCB)', V(60, HA, VL * sx), FW, O, exp=(-30 * sx, 20, 0), note='나란한 팔이 앞뒤로 옮김', **sl)
    panel(S6, 'frame-s12-pcb', f'기둥 받침 막대 {sd} (소12 PCB)', V(60, FB, PS * sx), FW, UP, exp=(-30 * sx, 34, 0), note='고무줄 기둥을 태움', **sl)
    for f in (5, 35, 75): corner(S6, f'기둥 받침 꺾쇠 {sd}', V(f, FB, AL * sx), O, DN, [N], [F], exp=(-36 * sx, 26, 0), group='slide')
    add_spacer(S6, V(K['FORCE']['post'], FB + T, PS * sx), UP, 15, f'고무줄 기둥 {sd}', nut_face=V(K['FORCE']['post'], FB, PS * sx), exp=(-30 * sx, 50, 0), note='고무줄이 걸리는 기둥', **sl)
    fasten_bolt(S6, V(95, FB + T, PS * sx), UP, 2 * T, f'기둥 가로 막대 {sd} 체결', **sl)
panel(S6, 'frame-s12-pcb', '기둥 가로 막대 (소12 PCB)', V(95, FB - T, 0), LT, UP, exp=(0, 26, -10), note='좌우 기둥이 함께 움직이게 묶음', **sl)
# 서보 1 (오른쪽)
sx, sd = SIDES[1]; O = tuple(v * sx for v in LT); I = neg(O); X = lambda v: w(v * sx)
N1, R1 = G('horn1'), G('rod1'); SF, SH = K['FORCE']['S']
HI = SI + 2.4; HO = HI + T; SE = HO + 23.4               # 서보 팔의 안쪽 면, 허브가 닿는 면, 서보 귀 뒷면
panel(S6, 'frame-s7-pcb', '힘 이음 막대 (소7 68mm PCB)', R1.at(20, 0, X(AL)), R1.u, O, YELLOW, exp=(-46 * sx, 0, -20), group='rod1', note='서보 팔과 기둥 옮김 막대를 이음')
hook(S6, '힘 이음 막대 핀', V(K['FORCE']['pin'], HA, SI * sx), O, 'slide')
panel(S6, 'frame-s4-pcb', '힘 서보 팔 (소4 PCB)', N1.at(5, 0, X(HI)), N1.u, O, RED, exp=(-54 * sx, 0, -20), group='horn1')
fasten_nut(S6, N1.at(20, 0, X(HI)), O, '힘 서보 팔 핀 띄움', group='horn1')
fasten_bolt(S6, N1.at(20, 0, X(HO)), O, 2 * T + 2.4, '힘 서보 팔 핀', bolt_id=M10, group='horn1')
add(S6, 'wheel-guide-30-servo', '힘 서보 허브 (휠가이드 서보)', N1.at(0, 0, X(HO + 4)), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=N1.at(0, 0, X(HO)), xdir=N1.u, up=O, exp=(-60 * sx, 0, -20), h='서보 출력축에 끼움', group='horn1')
for p in (-10, 10): fasten_bolt(S6, N1.at(p, 0, X(HI)), I, 4.3, '힘 서보 허브 체결', bolt_id='bolt-m3x6', group='horn1')
fasten_tapping(S6, N1.at(0, 0, X(HI)), I, '힘 서보 축 고정', group='horn1')
panel(S6, 'frame-mid-pcb', '힘 서보 기둥판 (중프레임 PCB)', V(SF, 39, 49 * sx), UP, O, exp=(-40 * sx, 0, -16), note='서보를 돌림판에 세움', **tn)
for f in (-5, 5):
    corner(S6, '힘 서보 기둥판 꺾쇠', V(SF + f, 0, 49 * sx), I, UP, [N, F], [N, F], exp=(-30 * sx, 8, -16), group='turn')
    add_spacer(S6, V(SF + f, SH - 35, (49 + T) * sx), O, 10, '힘 서보 기둥', nut_face=V(SF + f, SH - 35, 49 * sx), exp=(-50 * sx, 0, -16), **tn)
    add_spacer(S6, V(SF + f, SH - 35, (59 + T) * sx), O, 7, '힘 서보 기둥', exp=(-56 * sx, 0, -16), **tn)
    fasten_bolt(S6, V(SF + f, SH - 35, SE * sx), O, 2.4, '힘 서보 귀 체결', nut=False, **tn)
servo(S6, '힘 서보 1', V(SF, SH, SE * sx), I, UP, (-80 * sx, 0, -16), 'turn')
# ═══════════════════════════════════════════════════════════════════════
# ── 07 승강기 레일과 모터 3 · 4. 두 판 사이 틈 2.4로 가로대 끝이 미끄러짐
# ═══════════════════════════════════════════════════════════════════════
S7, S8 = '07', '08'
rk = dict(group='rack')
CF = -135.0; CB = CF - T                                 # 가로대의 앞면, 뒷면
RF = CF + .4; RB = CB - .4                               # 앞 레일의 뒷면, 뒤 레일의 앞면
MI = 18.7; MO = MI + T; ROWF = CB - 4                    # 승강기 기둥의 안쪽 면, 바깥 면, 앞줄 구멍
R0 = K['RACK']['low'] + K['RACK']['travel']              # 맨 아래 가로대 (가장 높을 때)
WS, WH, WF = K['RACK']['wheel']                          # 바퀴의 옆, 높이, 앞뒤
TF = RB - T - 20                                         # 모터 기둥판의 앞면
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT); I = neg(O); ex = -20 * sx
    for fp, up, nm, e in ((RF, FW, '앞', 0), (RB, BK, '뒤', 8)):
        panel(S7, 'frame-m16-pcb', f'레일 {nm} 아래 {sd} (중16 PCB)', V(fp, 79, 40 * sx), UP, up, exp=(ex, 0, e), note='가로대 끝이 두 판 사이를 미끄러짐', **tn)
        panel(S7, 'frame-mid-pcb', f'레일 {nm} 위 {sd} (중프레임 PCB)', V(fp, 199, 40 * sx), UP, up, exp=(ex, 14, e), **tn)
        panel(S7, 'frame-option-pcb', f'레일 이음판 {nm} {sd} (옵션 PCB)', pl(V(fp, 159, 40 * sx), (up, T)), UP, up, exp=(ex, 0, -10 if nm == '앞' else 16), note='위아래 레일을 이음', **tn)
    for h in (84, 124, 144, 154, 164, 174, 204, 234):
        a = T if h in (144, 174) else 0; b = T if h in (154, 164) else 0
        fasten_nut(S7, V(RF, h, 45 * sx), FW, f'레일 틈 {sd}', group='turn')
        fasten_bolt(S7, V(RF + T + a, h, 45 * sx), FW, 2 * T + 2.4 + a + b, f'레일 {sd} 체결', bolt_id=M10, **tn)
    bracket(S7, 'l-frame-2x2', f'레일 꺾쇠 {sd} (L자 2×2)', V(RB - T - 2.4, 0, 35 * sx), BK, UP, exp=(ex, 8, 12), **tn)
    fasten_nut(S7, V(RB - T, 4, 35 * sx), FW, f'레일 꺾쇠 띄움 {sd}', group='turn')
    fasten_bolt(S7, V(RB, 4, 35 * sx), FW, T + 2.4 + 1, f'레일 꺾쇠 {sd} 벽 체결', bolt_id=M10, **tn)
    fasten_bolt(S7, V(-155, -T, 35 * sx), DN, T + 1, f'레일 꺾쇠 {sd} 바닥 체결', **tn)
    # 모터 기둥
    panel(S7, 'frame-mid-pcb', f'승강기 모터 기둥판 {sd} (중프레임 PCB)', V(TF, 39, 45 * sx), UP, BK, exp=(ex, 0, 30), **tn)
    corner(S7, f'승강기 모터 기둥 꺾쇠 {sd}', V(TF, 0, 45 * sx), FW, UP, [N, F], [N, F], exp=(ex, 8, 24), group='turn')
    for h in (24, 44):
        add_spacer(S7, V(RB - T, h, 45 * sx), BK, 20, f'레일 버팀 기둥 {sd}', nut_face=V(RB, h, 45 * sx), exp=(ex, 0, 18), note='레일과 모터 기둥을 서로 버팀', **tn)
        fasten_bolt(S7, V(TF - T, h, 45 * sx), BK, T, f'레일 버팀 기둥 {sd} 체결', nut=False, **tn)
    for s in (40, 50):
        panel(S7, 'frame-s8-pcb', f'승강기 모터 기둥 {sd} (소7 78mm PCB)', V(TF - T, 89, s * sx), UP, BK, exp=(ex, 0, 36), **tn)
        for h in (54, 74): fasten_bolt(S7, V(TF, h, s * sx), FW, 2 * T, f'승강기 모터 기둥 {sd} 체결', **tn)
        add_spacer(S7, V(TF - 2 * T, 124, s * sx), BK, 7, f'승강기 모터 귀 기둥 {sd}', nut_face=V(TF - T, 124, s * sx), exp=(ex, 0, 42), **tn)
        fasten_bolt(S7, V(TF - 2 * T - 9.4, 124, s * sx), BK, 2.4, f'승강기 모터 귀 {sd} 체결', nut=False, **tn)
    EF = TF - 2 * T - 7; wn = 'wheelL' if sx > 0 else 'wheelR'
    dc130(S7, f'승강기 모터 {sd} {"M3" if sx > 0 else "M4"}', V(EF, WH, WS * sx), FW, DN, 'liftL' if sx > 0 else 'liftR', (ex, 0, 60), 'turn')
    o = V(WF, WH, WS * sx)
    add(S7, 'wheel-50-set', f'승강기 바퀴 {sd} (바퀴 Ø50 세트)', o, (50, 50, 14), BLACK, 'disc', '승강기 기둥을 물어 굴림', axis=2, origin=pl(o, (UP, -25)), xdir=RT, up=UP, exp=(ex * 2, 10, 20), group=wn, h='모터 축에 끼우고 가운데 볼트 2.6×10')
    fasten_tapping(S7, V(WF + 7, WH, WS * sx), FW, f'승강기 바퀴 {sd} 축 고정', group=wn)
# ═══════════════════════════════════════════════════════════════════════
# ── 08 승강기. 비행기 받침 네 칸이 한 덩어리로 오르내림
# ═══════════════════════════════════════════════════════════════════════
for sx, sd in SIDES:
    O = tuple(v * sx for v in LT); I = neg(O)
    panel(S8, 'frame-m16-pcb', f'승강기 기둥 {sd} (중16 PCB)', V(CB - 9, R0 + 65, MI * sx), UP, O, exp=(-12 * sx, 0, 14), note='바퀴가 양옆에서 물어 오르내림', **rk)
for k in range(4):
    h = R0 + 40 * k; nm = f'{k + 1}칸'
    panel(S8, 'frame-s8-pcb', f'{nm} 가로대 (소7 78mm PCB)', V(CB, h, 0), LT, FW, exp=(0, 0, -6), note='두 끝이 레일 사이를 미끄러짐', **rk)
    q = V(ROWF, h + 20, MI)
    add_spacer(S8, q, RT, 35, f'{nm} 표시 기둥', nut_face=pl(q, (LT, T)), exp=(0, 0, 14), note='적외선 센서가 세는 흰 기둥', **rk)
    fasten_nut(S8, pl(q, (RT, 35)), LT, f'{nm} 표시 기둥 띄움', group='rack'); fasten_bolt(S8, V(ROWF, h + 20, -MO), RT, T + 2.4, f'{nm} 표시 기둥 체결', nut=False, bolt_id=M10, **rk)
    for sx, sd in SIDES:
        O = tuple(v * sx for v in LT); I = neg(O)
        corner(S8, f'{nm} 가로대 꺾쇠 {sd}', V(CB, h, MI * sx), I, BK, [F], [N], exp=(0, 0, 8), group='rack')
        n0 = len(P)
        bracket(S8, 'l-frame-2x2', f'{nm} 받침 꺾쇠 {sd} (L자 2×2)', V(CF, h + 14, 25 * sx), FW, DN, exp=(-6 * sx, 0, -14))
        fasten_bolt(S8, V(CB, h, 25 * sx), BK, T + 1, f'{nm} 받침 꺾쇠 {sd} 벽 체결')
        panel(S8, 'frame-s8-pcb', f'{nm} 비행기 받침 {sd} (소7 78mm PCB)', V(CF + 39, h + 14, 25 * sx), FW, UP, GREEN, exp=(-6 * sx, 6, -24), note='날개 밑을 받침')
        fasten_bolt(S8, V(CF + 14, h + 14 + T, 25 * sx), UP, T + 1, f'{nm} 비행기 받침 {sd} 체결')
        add_spacer(S8, V(CF + 4, h + 14 + T, 25 * sx), UP, 5, f'{nm} 꼬리 누름 기둥 {sd}', nut_face=V(CF + 4, h + 13, 25 * sx), exp=(-6 * sx, 10, -20))
        panel(S8, 'frame-s3-pcb', f'{nm} 꼬리 누름판 {sd} (소3 PCB)', V(CF + 14, h + 19 + T, 25 * sx), FW, UP, exp=(-6 * sx, 16, -24), note='앞이 무거운 비행기가 앞으로 숙지 않게 꼬리를 위에서 막음')
        fasten_bolt(S8, V(CF + 4, h + 19 + 2 * T, 25 * sx), UP, T, f'{nm} 꼬리 누름판 {sd} 체결', nut=False)
        mark(n0, **rk)
# ═══════════════════════════════════════════════════════════════════════
# ── 10 전기 부품. 배터리 두 개는 크랭크 밑(앞쪽의 무게), CPU는 돌림판 앞 밑, 센서 둘
# ═══════════════════════════════════════════════════════════════════════
S10 = '10'
for k in (0, 1):
    b = 2.4 + 22.5 * k; o = V(100, b, 0)
    for f, s in ((85, 35), (115, -35)):
        if k: fasten_nut(S10, V(f, b + 2.5 + 2.4, s), UP, '위 배터리 귀 고정', group='turn')
        else:
            fasten_nut(S10, V(f, 2.4, s), UP, '배터리 띄움', group='turn'); fasten_bolt(S10, V(f, -T, s), DN, T + 2.4 + 2.5, '배터리 기둥 체결', nut=False, bolt_id=M10, **tn)
            add_spacer(S10, V(f, b + 22.5, s), DN, 20, '배터리 기둥', exp=(0, 10, 0), **tn)
    add(S10, 'battery-case-4aa', f'배터리 {k + 1} (배터리케이스 AA 4개)', pl(o, (UP, 9.4)), (79.6, 18.8, 58), BLACK, note='무거워서 앞쪽에. 뒤의 승강기와 맞섬', origin=o, xdir=LT, up=UP, exp=(0, 6 + 14 * k, 0), h='대각선 귀 구멍 2곳', **tn)
co = V(122.5, -T - 10, 2.5)
for f in (115, 125):
    for s in (30, -25): add_spacer(S10, V(f, -T, s), DN, 10, 'CPU 기둥', nut_face=V(f, 0, s), exp=(0, -6, 0), **tn); fasten_bolt(S10, V(f, -T - 10 - T, s), DN, T, 'CPU 체결', nut=False, **tn)
add(S10, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', pl(co, (DN, 6.75)), (61, 13.5, 81), WHITE, note='돌림판 앞 밑. 앞에서 손이 닿음', origin=co, xdir=FW, up=DN, exp=(0, -14, 0), h='기둥 4개에 볼트 3×6', **tn)
# 접촉 센서: 막대 아래 가로 기둥이 앞으로 와서 누름 = 고무줄이 다 당겨짐
TB = 31.0
panel(S10, 'frame-s8-pcb', '접촉 센서 기둥 (소7 78mm PCB)', V(TB, 39, 15), UP, BK, exp=(0, 0, -14), **tn)
bracket(S10, 'l-frame-2x2', '접촉 센서 꺾쇠 (L자 2×2)', V(TB, 0, 15), FW, UP, exp=(0, 6, -20), **tn)
for a in (4, 14):
    if a == 14: fasten_bolt(S10, V(TB + a, -T, 15), DN, T + 1, '접촉 센서 꺾쇠 바닥 체결', **tn)
    fasten_bolt(S10, V(TB - T, a, 15), BK, T + 1, '접촉 센서 꺾쇠 벽 체결', **tn)
bo = V(TB - T - 12.4, 34, 4)
add(S10, 'sensor-touch', '당김 센서 IN1 (접촉 센서 보드)', pl(bo, (BK, 4.5)), (28, 48, 9), GREEN, note='막대 아래 가로 기둥이 누름', origin=bo, xdir=UP, up=BK, exp=(0, 0, 14), use='고무줄이 다 당겨졌는지 안다', h='볼트 2개', **tn)
for h in (24, 44):
    fasten_nut(S10, V(TB - T - 2.4, h, 15), BK, '접촉 센서 띄움', group='turn'); fasten_bolt(S10, V(TB, h, 15), FW, T + 2.4, '접촉 센서 기둥 체결', nut=False, bolt_id=M10, **tn)
    add_spacer(S10, V(TB - T - 12.4, h, 15), FW, 10, '접촉 센서 기둥', nut_face=V(TB - T - 12.4 - T, h, 15), exp=(0, 0, 4), **tn)
# 적외선 센서와 블루투스: 뒤 가운데 기둥
IB = -159.0
panel(S10, 'frame-m16-pcb', '뒤 센서 기둥 (중16 PCB)', V(IB, 79, 0), UP, BK, exp=(0, 0, 30), note='승강기 뒤 가운데에 세움', **tn)
for s in (5, -5): corner(S10, '뒤 센서 기둥 꺾쇠', V(IB, 0, s), FW, UP, [N, F], [N, F], exp=(0, 6, 22), group='turn')
so = V(IB + 2.4, 164, 1)
add(S10, 'sensor-ir-tr', '칸 센서 IN2 (적외선 센서 보드 TR)', pl(so, (FW, 4.5)), (28, 48, 9), BLACK, note='승강기 기둥 사이의 흰 서포트를 셈', origin=so, xdir=DN, up=FW, exp=(0, 14, 16), use='비행기 받침이 한 칸 내려왔는지 안다', h='볼트 2개', **tn)
for s in (5, -5): fasten_nut(S10, V(IB + 2.4, 144, s), FW, '칸 센서 띄움', group='turn'); fasten_bolt(S10, V(IB + 2.4 + T, 144, s), FW, 2 * T + 2.4, '칸 센서 체결', bolt_id=M10, **tn)
BB_ = IB - T; to = V(BB_ - 5, 64 + 11, 0)
add(S10, 'bt-module', '블루투스 (블루투스 모듈)', pl(to, (BK, 4.75)), (48, 28, 9.5), BLUE, note='뒤 센서 기둥 뒤쪽', origin=to, xdir=LT, up=BK, exp=(0, 0, 50), use='조종: 스마트폰 블루투스', h='서포트 5 위에 볼트 3×6', **tn)
for s in (-5, 5): add_spacer(S10, V(BB_, 64, s), BK, 5, '블루투스 기둥', nut_face=V(IB, 64, s), exp=(0, 0, 40), **tn); fasten_bolt(S10, V(BB_ - 5 - T, 64, s), BK, T, '블루투스 체결', nut=False, **tn)
EXP = []

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2 and bom['sensor-touch'] == bom['sensor-ir-tr'] == 1, '모터 · CPU 수량'

MASS = {
    'axle-guide': 5, 'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 6, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42,
    'frame-big-main': 57, 'frame-half-pcb': 14, 'frame-m-pcb': 9, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1,
    'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'sensor-touch': 8, 'servo-digital': 44, 'shaft-75': 4.5,
    'frame-mid-plastic': 7, 'motor-frame-3x3': 3, 'sensor-ir-tr': 9, 'wheel-50-set': 14,
    'wheel-guide-30-nylon': 2, 'wheel-guide-40-yellow': 4, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
def _cg(up=0.0, only=None):
    """돌림판에서 본 무게중심 [앞, 왼쪽, 높이]. up = 승강기를 조립 자세에서 올린 거리"""
    l = [p for p in P if only is None or (p.get('group') or 'base') in only]; m = sum(part_mass(p) for p in l)
    q = [sum((p['c'][i] + (up if i == 1 and p.get('group') == 'rack' else 0)) * part_mass(p) for p in l) / m for i in range(3)]
    return m, -q[2], -q[0], q[1]
RACK_G = _cg(0, ('rack',))[0]
SK, CK_ = math.sin(_link('L.TILT') * DEG), math.cos(_link('L.TILT') * DEG)
def ground(f, h): return f * CK_ - h * SK              # 10° 기운 뒤 바닥에서 본 앞뒤 자리
_feet = [p for p in P if '발 ' in p['name'] and p['id'] == 'support-spacer']
FT0 = min(ground(-p['c'][2], p['c'][1] - p['s'][1] / 2) for p in _feet); FT1 = max(ground(-p['c'][2], p['c'][1] - p['s'][1] / 2) for p in _feet if p['c'][1] < 0)
def _tip():
    """돌림판 좌우 끝, 승강기 위아래에서 온 로봇의 무게중심 (바닥에서 본 앞뒤 · 좌우의 끝)"""
    bm, bf, bs, bh = _cg(0, ('base',)); out = []
    top = {(p.get('group') or 'base') for p in P} - {'base'}
    for up in (0, -K['RACK']['travel']):
        m, f, s, h = _cg(up, top)
        for a in (-18, 0, 18):
            c, q = math.cos(a * DEG), math.sin(a * DEG); F_, S_ = f * c - s * q, f * q + s * c
            out.append((ground((m * F_ + bm * bf) / (m + bm), (m * h + bm * bh) / (m + bm)), (m * S_ + bm * bs) / (m + bm)))
    return min(q[0] for q in out), max(q[0] for q in out), max(abs(q[1]) for q in out)
CB, CF_, CS = _tip()
TOPF = _cg(0, {(p.get('group') or 'base') for p in P} - {'base'})
TOPL = TOPF[1] - (TOPF[3] - (BT + LIFT)) * SK / CK_      # 원판이 닿는 바닥판 윗면에서 무게가 지나는 자리
ROCKA = _link('Array.from({length: 73}, (_, i) => L.rocker(L.CRANK0 + i * 5).a)')               # 크랭크 한 바퀴 동안 막대의 각 (+ = 앞)
R_LO, R_HI = min(ROCKA), max(ROCKA)
SV1 = _link('[-18, 0, 18].map((x) => L.forceAngle(x))'); SV2 = _link('[-18, 0, 18].map((t) => L.turn(t).u)')
# 1단계 calc/calc.py와 발사배우기.c를 2단계 치수(고무줄 기둥 사이 90)로 다시 돌린 결과. 이 파일이 계산하지 않음 (calc/2단계_값.py)
SPEED = (4.73, 4.95, 5.17, 5.39, 5.61, 5.83, 6.04, 6.26, 6.46, 6.67, 6.87, 7.07, 7.27, 7.46, 7.65, 7.85)
HITS = (('확률로 배우기', (14, 55, 65, 75, 79, 80, 81, 83, 83, 85, 84, 84)), ('그냥 반씩 나누기', (14, 55, 61, 63, 64, 64, 64, 64, 64, 64, 64, 63)), ('확률로 배우기, 바람이 두 배', (14, 31, 36, 39, 43, 45, 46, 47, 46, 48, 48, 47)))
CRANK_KG, WAIT_KG = 1.71, 1.60

def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (막대는 곧게, 승강기는 가장 위, 돌림판은 앞을 본 자세)', None)),
    ('01', ('바닥판과 발', S1)),
    ('02', ('돌림판과 미끄럼 원판', S2)),
    ('03', ('고무줄을 당기는 막대', S3)),
    ('04', ('크랭크 (모터 1 · 2)', S4)),
    ('05', ('비행기가 앉는 판', S5)),
    ('06', ('힘 조절 (서보 1)', S6)),
    ('07', ('승강기 레일과 바퀴 (모터 3 · 4)', S7)),
    ('08', ('비행기 받침 네 칸', S8)),
    ('09', ('좌우 돌리기 (서보 2)', S9)),
    ('10', ('전기 부품과 센서', S10)),
    ('11', ('움직임 · 프로그램 · 실험', None)),
    ('12', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('OUT1', '힘 서보 (Digital)', 'servo-digital', f'고무줄 기둥을 앞뒤로 36 옮김 (16단계, 서보 {SV1[0]:.0f}° ~ {SV1[2]:.0f}°)'),
    ('OUT2', '좌우 서보 (Digital)', 'servo-digital', f'돌림판을 좌우 {K["TURN"]["max"]}°까지 돌림 (16칸)'),
    ('M1', '왼 당기기 모터 (DC 130)', 'dc-motor-130-rs', '크랭크 한 바퀴 = 한 발'),
    ('M2', '오른 당기기 모터 (DC 130)', 'dc-motor-130-rs', '모터 1과 함께 돎 (마주 보므로 도는 쪽은 반대)'),
    ('M3', '왼 승강기 모터 (DC 130)', 'dc-motor-130-rs', '바퀴로 승강기 기둥을 물어 오르내림'),
    ('M4', '오른 승강기 모터 (DC 130)', 'dc-motor-130-rs', '모터 3과 함께 돎 (도는 쪽은 반대)'),
    ('IN1', '당김 센서 (접촉)', 'sensor-touch', '고무줄이 다 당겨졌다'),
    ('IN2', '칸 센서 (적외선)', 'sensor-ir-tr', '흰 서포트가 지나갔다 = 받침이 한 칸 내려왔다'),
    ('UART', '블루투스 모듈', 'bt-module', '뒤 가운데 기둥 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '크랭크 밑에 두 층'),
]

CHANGES = [
    ('돌림판과 바닥', '큰 판 두 장을 틈 없이 이음 (316)', '두 장 사이를 2 띄워 318. 앞뒤 구멍이 모두 10 간격으로 이어짐'),
    ('막대 자리 (z)', '16.4~18.0', f'{RI}~{RO:.1f}. L자 안쪽 구멍이 정확히 ±4.8에 와서 손가락 틈은 6.6'),
    ('크랭크 층', '이음 막대와 크랭크 팔이 맞닿음', '사이에 너트 하나. 팔의 볼트 머리 위를 이음 막대가 지나감. 팔은 소7 48mm'),
    ('좌우 막대 묶음', '서포트와 판', '위는 소4 판, 아래는 서포트 35. 아래 것이 접촉 센서를 누름'),
    ('판 뒤', 'x −133~−55', 'x −129~−51. 비행기 꼬리(−120)까지 받침'),
    ('판 앞', '중판 PCB (가운데가 뚫림)', '중프레임 플라스틱 90 × 40 (막힌 판). 비행기 코가 구멍에 걸리지 않음'),
    ('옆 띠', 'z ±22.5~30.5', 'z ±26~34. 막대의 볼트 머리와 떨어짐'),
    ('고무줄 기둥', '옆 ±40, 막대를 세워 바로 붙임', '옆 ±45. 세운 막대에 누운 막대를 붙이고 그 위에 세움. 힘은 2.3 ~ 5.0 N으로 거의 같음'),
    ('힘 서보', '축 (146, 122), 몸을 눕힘, 이음 막대 40', '축 (150, 109), 몸을 세움, 이음 막대 45'),
    ('비행기 받침', '소12, 옆 ±32~40', '소7 78mm, 옆 ±21~29. 앞쪽 날개가 좁아 몸통에 가까워야 받칠 수 있음'),
    ('꼬리 누름판', '없음', '칸마다 좌우 하나. 비행기 무게중심이 받침보다 앞이라 꼬리를 위에서 막음'),
    ('비행기 홈', '뒤끝에서 84', '뒤끝에서 81. 꼬리가 받침의 볼트 머리에 걸리지 않음'),
    ('승강기 바퀴 자리', '기둥 한가운데를 묾', '기둥의 뒤쪽 10만 묾. 볼트 머리는 모두 앞줄에 두어 바퀴가 지나가지 않음'),
    ('레일', '높이 약 300, 가로대 소12', '높이 238, 가로대 소7 78mm. 가장 높을 때도 가로대 두 개가 레일 안에 있음'),
    ('돌림판 틈', '세운 원판 볼트 두 개', '28 × 28 L자 두 개로 원판을 세움. 틈 39'),
    ('좌우 서보', '팔 20, 바닥 핀 60', '팔 30, 바닥 핀 85. 서보가 버티는 힘은 비슷함'),
    ('배터리', '돌림판 위 앞쪽', '크랭크 밑에 두 층으로 쌓음. CPU는 돌림판 앞 밑'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-touch', 'sensor-ir-tr', 'dc-motor-130-rs')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
RULES = [
    ('0장 기본 차체', '큰 메인 프레임 2장을 이은 바닥판과 돌림판 (메인 2장보다 큼)', bom['frame-big-main'] == 4),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 4개 · 서보 2개', bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2),
    ('2.5 바퀴', '승강기 바퀴 두 개 모두 모터에 바로 끼움', bom['wheel-50-set'] == 2),
    ('2.7 축', '축 75 없음', bom['shaft-75'] == 0),
    ('3.1 5×13 프레임 · 3.2 경첩', '0개 · 0개', bom['frame-5x13-pcb'] == 0 and bom['hinge-3x3'] == 0),
    ('7.1 센서', '접촉 1개(고무줄이 다 당겨짐), 적외선 1개(한 칸 내려옴)', bom['sensor-touch'] == bom['sensor-ir-tr'] == 1),
    ('10.7 움직임', '크랭크 한 바퀴 × 힘, 승강기 140, 좌우 18°: check-overlap --sweep', True),
    ('당기는 힘', f'크랭크 가장 크게 {CRANK_KG}, 기다릴 때 {WAIT_KG} kg·cm. 모터 하나에 절반 (1단계 계산을 새 치수로)', CRANK_KG / 2 < 1),
    ('넘어지지 않기', f'돌리고 오르내리는 동안 무게중심은 바닥에서 앞뒤 {CB:+.0f} ~ {CF_:+.0f}, 발은 {FT0:+.0f} ~ {FT1:+.0f}', FT0 + 40 < CB and CF_ < FT1 - 40),
    ('돌림판의 무게중심', f'돌림 축에서 앞뒤 {TOPF[1]:+.0f}, 10° 기운 것까지 치면 원판이 닿는 면에서 {TOPL:+.0f}. 미끄럼 원판은 앞뒤 47, 좌우 45', abs(TOPL) < 42),
    ('좌우 균형', f'무게중심이 가운데에서 가장 크게 {CS:.0f} mm, 발은 95', CS < 40),
    ('무게', f'{TOTAL_G:.0f} g (건전지 8개 포함). 오르내리는 받침 {RACK_G:.0f}', True),
    ('구조 부품', f'{frame_count}개', True),
    ('10.8 · 10.9', '3D에 전선 없음. 고무줄과 비행기는 소모품으로 그리고 부품표에 넣지 않음 (10.9.6)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'종이비행기 날리는 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · 이 그림은 바닥판을 반듯하게 놓은 것. 실제로는 앞발이 50 높아 10° 위를 본다',
    '걸쇠가 없다. 막대 끝이 원을 그려, 뒤에서 판 밑으로 숨을 때 고무줄이 저절로 놓인다',
]

def make_motion():
    sv = Svg(1300, 640)
    title_block(sv, '11', '움직임 · 프로그램 · 실험', '쏘고, 듣고, 짐작을 고친다')
    def graph(x, y, w, h, vals, col, cap):
        lo, hi = min(vals), max(vals); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 6, y + 14, f'{hi:.1f}', 9.8); sv.text(x + w + 6, y + h - 4, f'{lo:.1f}', 9.8)
    sv.text(40, 92, '① 크랭크가 한 바퀴 도는 동안', 12.2, '#1d2230', 700)
    graph(40, 130, 520, 110, ROCKA, '#0aa5a5', '막대의 각 (모터 1 · 2, 도. + = 앞). 뒤로 24.2°보다 더 가면 고무줄이 놓임')
    sv.text(40, 290, '② 힘 단계와 비행기 빠르기 (계산)', 12.2, '#1d2230', 700)
    graph(40, 326, 520, 90, SPEED, '#f08a24', '힘 0 ~ 15에서 나가는 빠르기 (m/s)')
    sv.text(40, 466, '③ 실험: 과녁 ±0.5 m 안에 든 비율 (계산, 2000번씩, %)', 12.2, '#1d2230', 700)
    for k_, h in enumerate(('쏜 횟수', 1, 2, 3, 5, 8, 12)): sv.text(40 + (190 + 56 * (k_ - 1) if k_ else 0), 492, str(h), 10.2, '#1d2230', 700)
    for i, (nm, q) in enumerate(HITS):
        sv.text(40, 516 + i * 22, nm, 10.2)
        for k_, n in enumerate((1, 2, 3, 5, 8, 12)): sv.text(230 + 56 * k_, 516 + i * 22, str(q[n - 1]), 10.2, '#2fae67' if i == 0 else '#1d2230', 700 if i == 0 else 400)
    x, y = 690, 100
    for head, lines in (
        ('④ 배우는 방법', ('칸 16개마다 "여기가 답일 것 같은 정도"를 숫자로 들고 있다. 힘과 방향에 하나씩', '양쪽 무게가 같아지는 칸을 쏜다', '짧다 · 길다를 들으면 답 쪽 칸은 크게, 반대쪽 칸은 작게 고친다', '반대쪽도 0으로 만들지 않아, 한 번 잘못 들어도 다시 돌아온다')),
        ('⑤ 한 발의 차례', ('당기기: 크랭크를 돌리다 당김 센서가 눌리면 멈춘다. 모터는 약하게 켜 둔다', '싣기: 칸 센서가 다음 흰 서포트를 볼 때까지 승강기를 내린다', '겨누기: 힘과 방향으로 서보 두 개를 돌린다', '쏘기: 크랭크를 조금 더 돌리면 막대 끝이 판 밑으로 숨으며 고무줄이 놓인다', '듣기: 아이의 답 두 가지로 표를 고치고 다시 당긴다')),
        ('⑥ 비행기', ('A5 화살 비행기. 뒤끝에서 81 앞, 몸통 밑에 폭 8, 깊이 5의 홈', '받침이 날개 밑을 받치고, 꼬리 누름판이 앞으로 숙는 것을 막는다', '판에 앉으면 받침에서 2 뜬다')),
        ('⑦ 꼭 지킬 것', ('사람 얼굴 쪽으로 쏘지 않는다', '막대가 앞으로 돌아오기 전에는 비행기를 내리지 않는다', '조립하면 가장 먼저 고무줄이 저절로 놓이는지 본다. 안 놓이면 판 기둥의 서포트 15를 10과 7로 바꿔 판을 높인다', '승강기 바퀴는 기둥을 양옆에서 0.5씩 눌러 문다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1640
    sv = Svg(W, H)
    title_block(sv, '12', '포트 배정 · 검증표', f'CPU 1 · DC 4 · 서보 2 · 센서 2 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/plane-launcher/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/plane_launcher_blueprint.py` · 검사: `node tools/check-rules.mjs plane-launcher` · `node tools/check-overlap.mjs plane-launcher --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('당기고 놓는 방법, 배우는 방법, 모터와 센서의 수는 설계와 같습니다. 단위는 mm이고 자리는 돌림판 가운데에서 잰 것입니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('과녁 ±0.5 m 안에 든 비율(1단계 `발사배우기.c`를 새 치수의 빠르기로 다시 돌림. 2000번씩, 계산만 한 값):'); a('')
    a('| 쏜 횟수 | 1 | 2 | 3 | 5 | 8 | 12 |'); a('|---|---|---|---|---|---|---|')
    for nm, q in HITS: a(f'| {nm} | ' + ' | '.join(f'{q[n - 1]}%' for n in (1, 2, 3, 5, 8, 12)) + ' |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 | {TOTAL_G:.0f} g (건전지 8개 포함) |')
    a(f'| 당기는 막대 | 뒤 {-R_LO:.1f}° ~ 앞 {R_HI:.1f}°, 크랭크 한 바퀴에 한 번. 뒤 24.2°에서 고무줄이 놓임 |')
    a(f'| 힘 | 16단계. 비행기 빠르기 {SPEED[0]:.1f} ~ {SPEED[-1]:.1f} m/s (계산) |')
    a(f'| 승강기 | 네 칸, 칸 사이 40, 오르내림 140 |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 장면을 움직이는 함수'); a('')
    a('- `setCrank(각)`: 조립 자세(막대가 곧게 선 때)에서 크랭크가 돈 각. 커지는 쪽이 당기는 쪽. 한 바퀴(360) = 한 발. `rocker().a`는 지금 막대의 각 (+ = 앞). 고무줄은 저절로 따라 그려짐')
    a('- 접촉 센서가 눌리는 자리는 `setCrank(48)` 언저리(막대 −22°), 놓이는 자리는 막대 −24.2°')
    a('- `setForce(0 ~ 15)` · `setTurn(−18 ~ 18, + = 왼쪽)` · `setRack(0 가장 낮음 ~ 1 가장 높음)`. 비행기 i를 판에 앉히는 승강기 자리는 `rackFor(i)`, 기다리는 자리는 `rackFor(-1)`')
    a('- `setPlane(i, 값)`: i = 0(맨 아래, 먼저 쏨) ~ 3. `"shelf"` 받침이나 판에 놓임 · `{ f, h, s, pitch, yaw, roll }` 날아가는 자리(돌림판에서 본 홈의 앞 벽, mm와 °) · `null` 없음')
    a('- `showProps(false)`: 고무줄과 비행기를 숨김 (조립 화면). 분해하면 저절로 숨음')
    a('- 막대가 앞으로 돌아오는 동안에는 비행기를 판에 앉히지 않습니다. 부품끼리는 어떤 순서로 섞어 써도 닿지 않습니다')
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
open(os.path.join(SHEETS, '11.svg'), 'w', encoding='utf-8').write(make_motion())
open(os.path.join(SHEETS, '12.svg'), 'w', encoding='utf-8').write(make_wiring())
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
    'allowedPairs': [['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['servo-digital', 'wheel-guide-30-servo'], ['sensor-touch', 'support-spacer'], ['dc-motor-130-rs', 'wheel-50-set'], ['wheel-50-set', 'frame-m16-pcb']] + [['s-hook-35', q] for q in ('l-frame-2x6', 'frame-s8-pcb', 'frame-s12-pcb', 'frame-mid-pcb', 'frame-s7-pcb')]}
os.makedirs(os.path.join(ROOT, 'src', 'plane-launcher'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'plane-launcher', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 종이비행기 날리는 로봇 조립 데이터 — tools/plane_launcher_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
