# 창고 정리하는 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/warehouse-sorter/1단계_구조설계.md
#   배우는 것 = 가장 짧은 길 찾기: 섞인 상자를 가장 적게 옮겨 정리하는 차례를 스스로 찾는다 (난이도 5)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/warehouse_sorter_blueprint.py → warehouse-sorter/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/warehouse-sorter/assembly.js
#        검사: node tools/check-rules.mjs warehouse-sorter · node tools/check-overlap.mjs warehouse-sorter --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'warehouse-sorter')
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
    'frame-big-main': '프레임 Big Main PCB (12×16)',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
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
    'motor-frame-3x3': '모터프레임 [3×3]',
    's-hook-35': '후크 S35 [노랑]',
    'sensor-color': '컬러 센서 보드',
    'sensor-touch': '접촉 센서 보드',
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'tire-50': '타이어 Ø50',
    'wheel-50-v2': '휠 - Ø50[V2]',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'wheel-guide-40-yellow': '휠가이드 [Ø40-YELLOW]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '창고 정리하는 로봇'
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

# ── 기준 치수. 자리는 V(f, h, s): f 통로를 따라 앞, h 바닥판 윗면에서 위로, s 왼쪽. 세계 좌표는 [−s, h + LIFT, −f]
#    조립 자세 = 뒤 멈춤턱에 서서, 포크는 가장 낮게, 왼쪽을 보고, 당긴 자세
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/warehouse-sorter/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{LIFT: L.LIFT, CAR: L.CAR, RAISE: L.RAISE, FORK: L.FORK, SHELF: L.SHELF, CELL: L.cell(0), TOP: L.TOP, REST: L.poses(), CARRY: L.carried(L.REST), AX: L.lift(L.RAISE.low).axis}')
REST, LIFT = K['REST'], K['LIFT']
FW, BK, LT, RT, UP, DN = (0.0, 0.0, -1.0), (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
neg = lambda v: tuple(-q for q in v)
def V(f, h, s): return (-float(s), float(h) + LIFT, -float(f))
X0 = K['CAR']['rear']; T0 = REST['turn']['p'][1]; AX = K['AX']      # 조립 자세: 차체 원점, 포크 받침 바닥의 높이, 포크 축의 f (차체 원점에서)
def VB(f, h, s): return V(f + X0, h, s)                              # 차체에 달린 것
def VL(f, h, s): return V(f + X0 + AX, h + T0, s)                    # 승강 받침에 달린 것 (포크 축, 받침 바닥에서)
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
def dc130(sheet, name, ear, out, side, role, exp):
    """DC 130: ear = 축의 줄이 귀 앞면과 만나는 점, out = 축이 나오는 쪽, side = 몸통이 치우친 쪽 (귀는 축에서 그쪽으로 35, 반대쪽으로 15)"""
    d = add(sheet, 'dc-motor-130-rs', f'{name} (DC 130rpm)', pl(ear, (side, 10), (out, -7.5)), _aabb(side, out, (40, 33, 20)), BLACK, 'servo', '축이 원판을 돌림', origin=pl(ear, (side, 10), (out, -24)), shaft=pl(ear, (out, 16)), up=out, xdir=side, exp=exp, h='귀 구멍 4곳에 볼트 + 너트')
    d['role'] = role
    return d
def servo(sheet, name, c, d, along, exp):
    """서보: c = 축의 줄이 귀 뒷면과 만나는 점, d = 축이 보는 쪽, along = 몸통에서 축 쪽"""
    return add(sheet, 'servo-digital', name, pl(c, (along, -10), (d, -5.1)), _aabb(along, d, (40, 33, 20)), BLACK, 'servo', '축으로 판을 돌림', origin=pl(c, (along, -10), (d, -21.6)), shaft=pl(c, (d, 18.6)), up=d, xdir=neg(along), exp=exp, h='귀 구멍 4곳에 볼트 + 너트')
# ═══════════════════════════════════════════════════════════════════════
# ── 01 창고 바닥: 큰 메인 2장 + 메인 2장. 가운데 길잡이 위로 로봇이 걸터앉아 지나간다
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
FB = -T                       # 바닥판 아랫면
for sx in (-1, 1):
    panel(S1, 'frame-big-main', '창고 바닥 뒤 (큰 메인 프레임)', V(-85, FB, 60 * sx), FW, UP, exp=(0, -30, 24), note='바퀴와 선반이 서는 바닥')
    panel(S1, 'frame-main-pcb', '창고 바닥 앞 (메인 프레임)', V(35, FB, 60 * sx), LT, UP, exp=(0, -30, -24), note='바퀴와 선반이 서는 바닥')
    for s0 in (20, 90):
        panel(S1, 'frame-mid-pcb', '바닥 이음판 (중프레임 PCB)', V(-5, FB - T, s0 * sx), FW, UP, exp=(0, -50, 0))
        for f, d in ((-20, -5), (-10, 5), (0, -5), (10, 5)): fasten_bolt(S1, V(f, 0, (s0 + d) * sx), UP, 3.2, '바닥 이음판 체결')
    for f, s in ((-150, 25), (-150, 105), (-70, 105), (60, 105), (70, 35)): add_spacer(S1, V(f, FB, s * sx), DN, 10, '바닥 발', nut_face=V(f, 0, s * sx), exp=(0, -40, 0)); fasten_bolt(S1, V(f, FB - 10, s * sx), DN, 0, '바닥 발 끝', nut=False)
for pid, c, fs in (('frame-m16-pcb', -85, (-150, -120, -80, -50, -20)), ('frame-mid-pcb', 35, (0, 30, 60))):
    panel(S1, pid, f'가운데 길잡이 ({"중16" if c < 0 else "중프레임"} PCB)', V(c, 5, 0), FW, UP, YELLOW, exp=(0, 14, 0), note='로봇 밑의 L자 사이에 들어와 똑바로 가게 함')
    for i, f in enumerate(fs):
        s = 5 if i % 2 else -5
        add_spacer(S1, V(f, 0, s), UP, 5, '길잡이 기둥', nut_face=V(f, FB, s), exp=(0, 4, 0)); fasten_bolt(S1, V(f, 5 + T, s), UP, T, '길잡이 체결', nut=False)
for sx in (-1, 1):
    corner(S1, '앞 멈춤턱', V(56, 0, 25 * sx), FW, UP, [N, F], [], exp=(0, 10, -30))
    bracket(S1, 'l-frame-2x1', '뒤 멈춤턱 (L자 2×1)', V(-146, 0, 35 * sx), BK, UP, exp=(0, 10, 30)); fasten_bolt(S1, V(-160, FB, 35 * sx), DN, 2.6, '뒤 멈춤턱 바닥 체결')
    add_spacer(S1, V(-146, 4, 35 * sx), FW, 5, '뒤 멈춤턱 끝', nut_face=V(-147, 4, 35 * sx), exp=(0, 10, 10), note='로봇의 뒷발이 닿아 멈춤')

# ═══════════════════════════════════════════════════════════════════════
# ── 02 선반: 왼쪽 두 칸, 오른쪽 한 칸, 두 층
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
LINES = (-65, 5, 75); COLS = (-30, 40); FS, BS = 65, 115     # 기둥 줄의 f, 열의 f, 앞 · 뒤 기둥의 s
HR = [r - T - 7 for r in K['SHELF']['rail']]                 # 선반 꺾쇠의 윗면
def side_l(nm, ln, h, s, dirs, exp):
    """기둥에 붙는 꺾쇠. 벽 다리는 아래로, 바닥 다리는 dirs 쪽으로"""
    for d in dirs: bracket(S2, 'l-frame-2x2', f'{nm} (L자 2×2)', V(ln + .8 * d, h, s), tuple(-v * d for v in BK), DN, exp=exp)
    d = dirs[0]
    for q in (4, 14): fasten_bolt(S2, V(ln - (.8 if len(dirs) == 1 else 1.8) * d, h - q, s), tuple(v * d for v in BK), T + len(dirs), f'{nm} 벽 체결')
for sx, lines, cols in ((1, LINES, COLS), (-1, LINES[:2], COLS[:1])):
    for ln in lines:
        dirs = [d for d in (1, -1) if any(abs(ln + 35 * d - c) < 1 for c in cols)]; d0 = 1 if ln < 70 else -1
        for s0 in (FS, BS):
            s = s0 * sx; ex = (-(20 if s0 == FS else 34) * sx, 0, 0); nm = '앞' if s0 == FS else '뒤'
            panel(S2, 'frame-s8-pcb', f'선반 {nm} 기둥 아래 (소7 78mm PCB)', V(ln - .8, 39, s), UP, FW, exp=ex)
            panel(S2, 'frame-s8-pcb', f'선반 {nm} 기둥 이음 (소7 78mm PCB)', V(ln + (.8 if d0 > 0 else -.8 - T), 89, s), UP, FW, exp=pl(ex, (FW, 8 * d0)))
            panel(S2, 'frame-s12-pcb', f'선반 {nm} 기둥 위 (소12 PCB)', V(ln - .8, 169, s), UP, FW, exp=ex)
            for h in (64, 74, 114, 124): fasten_bolt(S2, V(ln + (.8 + T) * d0, h, s), tuple(v * d0 for v in FW), 3.2, '선반 기둥 이음 체결')
            corner(S2, f'선반 {nm} 기둥 받침', V(ln + .8 * d0, 0, s), tuple(v * d0 for v in FW), UP, [N, F], [F], exp=pl(ex, (FW, 6 * d0)))
            for h in HR: side_l('선반 꺾쇠', ln, h, s, dirs, ex)
            side_l('선반 가로 막대 꺾쇠', ln, 48 if s0 == FS else 198, s, dirs, ex)
    for c in cols:
        for h, fl in zip(HR, (1, 2)):
            for r in (-1, 1):
                f = c + 20.2 * r
                panel(S2, 'frame-s7-pcb', f'선반 레일 {fl}층 (소7 68mm PCB)', V(f, h + 7, 90 * sx), LT, UP, ORANGE, exp=(-26 * sx, 14, 0), note='상자의 발이 얹히는 두 줄. 사이로 포크가 지나감')
                for s in (FS, BS): add_spacer(S2, V(f, h, s * sx), UP, 7, '레일 기둥', nut_face=V(f, h - 1, s * sx), exp=(-24 * sx, 8, 0)); fasten_bolt(S2, V(f, h + 7 + T, s * sx), UP, T, '레일 체결', nut=False)
        for s0, h in ((FS, 48), (BS, 198)):
            panel(S2, 'frame-s7-pcb', f'선반 {"앞" if s0 == FS else "뒤"} 가로 막대 (소7 68mm PCB)', V(c, h, s0 * sx), FW, UP, exp=(-24 * sx, 6, 0))
            for r in (-1, 1): fasten_bolt(S2, V(c + 20.2 * r, h + T, s0 * sx), UP, 2.6, '선반 가로 막대 체결')
# ═══════════════════════════════════════════════════════════════════════
# ── 04 차체와 바퀴 (모터 1 · 2). 메인 프레임 2장을 40 어긋나게 겹쳐 이음
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
cg = dict(group='car'); DK = 14.4; RS = DK + T       # 갑판 윗면, 덧댄 판의 윗면
panel(S4, 'frame-main-pcb', '차체 뒤판 (메인 프레임)', VB(-75, DK - T, 0), FW, UP, exp=(0, 0, 20), note='승강 탑과 모터가 서는 판', **cg)
panel(S4, 'frame-main-pcb', '차체 앞판 (메인 프레임)', VB(-35, DK - 2 * T, 0), FW, UP, exp=(0, -10, -20), note='뒤판 밑에 겹쳐 앞으로 더 나감', **cg)
for s in (-35, 35): fasten_bolt(S4, VB(-90, DK, s), UP, 3.2, '차체 두 판 체결', **cg)
for s in (-35, 35):
    add_spacer(S4, VB(-100, DK - T, s), DN, 10, '뒷발', nut_face=VB(-100, DK, s), exp=(0, -24, 0), note='바닥에서 1.3 뜸. 뒤 멈춤턱에 닿아 섬', **cg); fasten_bolt(S4, VB(-100, DK - T - 10, s), DN, 0, '뒷발 끝', nut=False, **cg)
    add_spacer(S4, VB(10, DK - 2 * T, s), DN, 10, '앞발', nut_face=VB(10, DK - T, s), exp=(0, -24, 0), note='바닥에서 1.2 뜸', **cg)
for f, h in ((-120, DK - T), (10, DK - 2 * T)):
    for sx in (-1, 1):
        O = tuple(v * sx for v in LT)
        bracket(S4, 'l-frame-2x1', '길잡이 L자 (L자 2×1)', VB(f, h, 11 * sx), O, DN, exp=(0, -20, 0), note='가운데 길잡이를 양쪽에서 2씩 떨어져 감쌈', **cg)
        for s in (15, 25): fasten_bolt(S4, VB(f, h + T, s * sx), UP, 2.6, '길잡이 L자 체결', **cg)
AXF, AXH = K['CAR']['axle']
for f in (-85, -25): panel(S4, 'frame-m6-pcb', '모터 받침판 (중6 PCB)', VB(f, DK, 0), LT, UP, exp=(0, 6, 0), **cg)
for sx, no in ((1, 1), (-1, 2)):
    O = tuple(v * sx for v in LT); nm = '왼' if sx > 0 else '오른'
    dc130(S4, f'{nm} 바퀴 모터 M{no}', VB(AXF, AXH, 31.4 * sx), O, FW, 'wheels', (-30 * sx, 0, 0)); P[-1]['group'] = 'car'
    for f in (-80, -30):
        bracket(S4, 'l-frame-2x2', '바퀴 모터 꺾쇠 (L자 2×2)', VB(f, RS, 29 * sx), neg(O), UP, exp=(-10 * sx, 8, 0), **cg)
        for s in (15, 25): fasten_bolt(S4, VB(f, DK - 2 * T, s * sx), DN, 5.8, '바퀴 모터 꺾쇠 바닥 체결', **cg)
        fasten_bolt(S4, VB(f, 30, 31.4 * sx), O, 3.4, '바퀴 모터 귀 체결', **cg)
    c = VB(AXF, AXH, 49.8 * sx)
    add(S4, 'wheel-50-v2', f'{nm} 바퀴 (휠 Ø50)', c, (14, 48, 48), WHITE, 'disc', '모터 축에 바로 끼움', axis=0, origin=pl(c, (UP, -25)), xdir=FW if sx > 0 else BK, up=UP, exp=(-60 * sx, 0, 0), group='wheels', h='모터 D컷 축에 끼움')
    add(S4, 'tire-50', f'{nm} 바퀴 타이어 (타이어 Ø50)', c, (8.5, 50, 50), BLACK, 'disc', '휠의 돌기에 끼움', axis=0, origin=pl(c, (UP, -25)), xdir=FW if sx > 0 else BK, up=UP, exp=(-76 * sx, 0, 0), group='wheels', h='휠에 씌움')

# ═══════════════════════════════════════════════════════════════════════
# ── 05 평행 승강 (서보 1). 뒤 탑에서 뻗은 팔 두 쌍이 포크 받침을 늘 반듯하게 올린다
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
lg = dict(group='lift'); HU = K['RAISE']['R'][1]; RF = K['RAISE']['R'][0]
panel(S5, 'frame-m6-pcb', '승강 탑 받침판 (중6 PCB)', VB(-110, DK, 0), LT, UP, exp=(0, 6, 0), **cg)
for sx in (-1, 1):
    O = tuple(v * sx for v in LT); I = neg(O)
    for f, st in ((-90, 4.8), (-110, 3.2)):
        panel(S5, 'frame-s12-pcb', '승강 탑 기둥 안쪽 (소12 PCB)', VB(f, RS + 59, 19 * sx), UP, O, exp=(-10 * sx, 4, 8), **cg)
        panel(S5, 'frame-s8-pcb', '승강 탑 기둥 바깥쪽 (소7 78mm PCB)', VB(f, 65, (19 + T) * sx), UP, O, exp=(-22 * sx, 4, 8), note='두 겹이라 팔을 매달아도 휘지 않음', **cg)
        corner(S5, '승강 탑 기둥 받침', VB(f, RS, 19 * sx), I, UP, [(4, st, True), (14, st, True)], [(14, T, True)], exp=(0, 6, 8), group='car')
        fasten_bolt(S5, VB(f, 40, (19 + 2 * T) * sx), O, 3.2, '승강 탑 기둥 겹침 체결', **cg)
    for h, st in ((60, 3.2), (130, T)):
        panel(S5, 'frame-s3-pcb', '승강 탑 앞뒤 이음 (소3 PCB)', VB(-100, h, (19 - T) * sx), FW, O, exp=(6 * sx, 4, 8), **cg)
        for f in (-90, -110): fasten_bolt(S5, VB(f, h, (19 + st) * sx), O, st + T, '승강 탑 앞뒤 이음 체결', **cg)
    s1 = 19 + 2 * T; s2 = s1 + 5          # 기둥의 바깥 면, 팔의 안쪽 면
    for g, h, nm in (('armU', HU, '위'), ('armD', HU - K['RAISE']['gap'], '아래')):
        A = G(g); w = -s2 * sx
        add_spacer(S5, VB(RF, h, s1 * sx), O, 5, f'승강 팔 뒤 축 {nm}', nut_face=VB(RF, h, 19 * sx), exp=(-28 * sx, 0, 0), **cg); fasten_bolt(S5, VB(RF, h, (s2 + T) * sx), O, T, f'승강 팔 뒤 축 {nm}', nut=False, **cg)
        panel(S5, 'frame-s12-pcb', f'승강 팔 {nm} (소12 PCB)', A.at(55, 0, w), A.u, O, RED, exp=(-36 * sx, 0, 0), group=g, note='네 팔이 나란해서 포크 받침이 늘 반듯함')
        k = -29 if nm == '위' else -49; f = -K['RAISE']['axis']
        add_spacer(S5, VL(f, k, s1 * sx), O, 5, f'승강 팔 앞 축 {nm}', nut_face=VL(f, k, (19 if nm == '위' else 19 + T) * sx), exp=(-28 * sx, 0, 0), **lg); fasten_bolt(S5, VL(f, k, (s2 + T) * sx), O, T, f'승강 팔 앞 축 {nm}', nut=False, **lg)
    panel(S5, 'frame-m6-pcb', '포크 받침 옆판 (중6 PCB)', VL(10, -34, 19 * sx), FW, O, exp=(-10 * sx, 0, -14), **lg)
    panel(S5, 'frame-s3-pcb', '포크 받침 축판 (소3 PCB)', VL(-5, -39, (19 + T) * sx), UP, O, exp=(-18 * sx, 0, -14), note='위아래 두 팔이 걸림', **lg)
    fasten_bolt(S5, VL(-5, -39, s1 * sx), O, 3.2, '포크 받침 축판 체결', **lg)
    for f in (-15, 35):
        bracket(S5, 'l-frame-2x2', '포크 받침 꺾쇠 (L자 2×2)', VL(f, -25, 19 * sx), I, DN, exp=(-6 * sx, 0, -14), **lg)
        for h in (-29, -39): fasten_bolt(S5, VL(f, h, (19 + T) * sx), O, 2.6, '포크 받침 꺾쇠 벽 체결', **lg)
# 서보 2: 포크 받침을 돌림. 축이 위
ZE2 = -23.4                   # 귀 뒷면 = 가로판 윗면
for f in (-15, 35):
    panel(S5, 'frame-s4-pcb', '포크 받침 가로판 (소4 PCB)', VL(f, ZE2 - T, 0), LT, UP, exp=(0, 0, -14), **lg)
    for s in (-5, 5): fasten_bolt(S5, VL(f, ZE2 + 2.4, s), UP, 5.0, '돌리기 서보 귀 체결', **lg)
servo(S5, '돌리기 서보 2 OUT2 (서보모터)', VL(0, ZE2, 0), UP, BK, (0, -20, -14)); P[-1]['group'] = 'lift'
# 서보 1: 크랭크가 왼쪽 위 팔을 민다
SF, SH = K['RAISE']['S']; SB = -4.4
servo(S5, '승강 서보 1 OUT1 (서보모터)', VB(SF, SH, SB), LT, FW, (0, 10, 6)); P[-1]['group'] = 'car'
for f in (SF + 15, SF - 35):
    panel(S5, 'frame-s7-pcb', '승강 서보 기둥 (소7 68mm PCB)', VB(f, RS + 34, SB - T), UP, LT, exp=(10, 0, 0), **cg)
    for h in (-5, 5): fasten_bolt(S5, VB(f, SH + h, SB + 2.4), LT, 4.0, '승강 서보 귀 체결', **cg)
    bracket(S5, 'l-frame-2x1', '승강 서보 기둥 받침 (L자 2×1)', VB(f, RS, SB), UP, LT, exp=(0, 8, 0), **cg)
    fasten_bolt(S5, VB(f, DK - 2 * T, 0), DN, 5.8, '승강 서보 기둥 받침 바닥 체결', **cg); fasten_bolt(S5, VB(f, 30, SB - T), RT, 2.6, '승강 서보 기둥 받침 벽 체결', **cg)
C1, R1 = G('crank1'), G('rod1'); sC = SB + 23.4
add(S5, 'wheel-guide-30-servo', '승강 서보 허브 (휠가이드 서보)', C1.at(0, 0, -(sC - 4)), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=C1.at(0, 0, -sC), xdir=C1.u, up=RT, exp=(-16, 0, 0), group='crank1', h='서보 출력축에 끼움')
panel(S5, 'frame-s5-pcb', '승강 크랭크 (소7 48mm PCB)', C1.at(0, 0, -sC), C1.u, LT, ORANGE, exp=(-24, 0, 0), group='crank1')
for q in (-10, 10): fasten_bolt(S5, C1.at(q, 0, -sC - T), LT, 4.3, '승강 크랭크 체결', group='crank1')
fasten_tapping(S5, C1.at(0, 0, -sC - T), LT, '승강 서보 축 고정', group='crank1')
add_spacer(S5, C1.at(20, 0, -sC - T), LT, 5, '승강 크랭크 핀', nut_face=C1.at(20, 0, -sC), exp=(-28, 0, 0), group='crank1'); fasten_bolt(S5, C1.at(20, 0, -sC - 5 - 2 * T), LT, T, '승강 크랭크 핀 끝', nut=False, group='crank1')
panel(S5, 'frame-s7-pcb', '승강 막대 (소7 68mm PCB)', R1.at(25, 0, -(s2 - T)), R1.u, LT, WHITE, exp=(-32, 0, 0), group='rod1', note='크랭크와 왼쪽 위 팔을 이음')
hook(S5, '승강 막대', G('armU').at(50, 0, -s2 - T), LT, group='armU')
# ═══════════════════════════════════════════════════════════════════════
# ── 06 포크 받침 (서보 2가 돌림). 자리는 TT(앞으로 v, 옆으로 q, 받침 바닥에서 h)
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
TU = G('turn'); tg = dict(group='turn'); VV, QQ = TU.u, TU.v
def TT(v, q, h): return TU.at(v, q, h + T0)
add(S6, 'wheel-guide-30-servo', '돌리기 서보 허브 (휠가이드 서보)', TT(0, 0, -4), (30, 8, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=1, origin=TT(0, 0, 0), xdir=VV, up=DN, exp=(0, -8, 0), h='서보 출력축에 끼움', **tg)
panel(S6, 'frame-s5-pcb', '받침 가운데 (소7 48mm PCB)', TT(0, 0, 0), QQ, UP, exp=(0, 4, 0), **tg)
for q in (-10, 10): fasten_bolt(S6, TT(0, q, T), UP, 4.3, '받침 허브 체결', **tg)
fasten_tapping(S6, TT(0, 0, T), UP, '돌리기 서보 축 고정', **tg)
for v in (-35, 35): panel(S6, 'frame-s7-pcb', '받침 가로 (소7 68mm PCB)', TT(v, 0, 0), QQ, UP, exp=(0, 4, 0), **tg)
for sx in (-1, 1):
    panel(S6, 'frame-mid-pcb', '받침 옆판 (중프레임 PCB)', TT(0, 25 * sx, T), VV, UP, exp=(0, 10, 0), **tg)
    fasten_bolt(S6, TT(0, 20 * sx, 2 * T), UP, 3.2, '받침 옆판 체결', **tg)
    for v in (-35, 35):
        add_spacer(S6, TT(v, 25 * sx, 2 * T), UP, 20, '받침 기둥 아래', nut_face=TT(v, 25 * sx, 0), exp=(0, 14, 0), **tg)
        h = 2 * T + 20 + (2 if v < 0 else 1) * T
        add_spacer(S6, TT(v, 25 * sx, h), UP, 35, '받침 기둥 위', exp=(0, 34, 0), note='수나사가 모터 받침판을 꿰어 아래 기둥에 들어감', **tg)
EA = 26.4                     # 모터 귀 뒷면
for i in (0, 1): panel(S6, 'frame-s8-pcb', '포크 모터 받침판 뒤 (소7 78mm PCB)', TT(-35, 0, 23.2 + i * T), QQ, UP, exp=(0, 20 + 4 * i, 0), **tg)
panel(S6, 'frame-s8-pcb', '포크 모터 받침판 옆 (소7 78mm PCB)', TT(0, -15, 23.2 - T), VV, UP, exp=(0, 17, 0), note='앞뒤 받침판을 잇고 멈춤턱 둘을 세움', **tg)
panel(S6, 'frame-m6-pcb', '포크 모터 받침판 앞 (중6 PCB)', TT(30, 0, 23.2), QQ, UP, exp=(0, 20, 0), **tg)
for q in (-5, 5):
    panel(S6, 'frame-s3-pcb', '포크 모터 앞 귀판 (소3 PCB)', TT(25, q, 23.2 + T), VV, UP, exp=(0, 26, 0), **tg)
    fasten_bolt(S6, TT(35, q, EA), UP, 3.2, '포크 모터 앞 귀판 체결', **tg)
    fasten_bolt(S6, TT(15, q, EA + 2.4), UP, 4.0, '포크 모터 귀 체결', **tg); fasten_bolt(S6, TT(-35, q, EA + 2.4), UP, 5.6, '포크 모터 귀 체결', **tg)
dc130(S6, '포크 모터 M3', TT(0, 0, EA + 2.4), UP, neg(VV), 'crank3', (0, 40, 0)); P[-1]['group'] = 'turn'
C3, R3 = G('crank3', T0), G('rod3', T0); FC = EA + 2.4 + 21.2
disc30(S6, '포크 크랭크 원판', C3.at(0, 0, FC), UP, C3.u, 'crank3', (0, 48, 0)); fasten_tapping(S6, C3.at(0, 0, FC + T), UP, '포크 크랭크 축 고정', group='crank3')
panel(S6, 'frame-s5-pcb', '포크 크랭크 (소7 48mm PCB)', C3.at(10, 0, FC), C3.u, UP, ORANGE, exp=(0, 54, 0), group='crank3')
for q in (-10, 10): fasten_bolt(S6, C3.at(q, 0, FC + T), UP, 4.3, '포크 크랭크 체결', group='crank3')
add_spacer(S6, C3.at(30, 0, FC + T), UP, 5, '포크 크랭크 핀', nut_face=C3.at(30, 0, FC), exp=(0, 58, 0), group='crank3'); fasten_bolt(S6, C3.at(30, 0, FC + 5 + 2 * T), UP, T, '포크 크랭크 핀 끝', nut=False, group='crank3')
HRD = FC + T + 5              # 막대의 아랫면
panel(S6, 'frame-s7-pcb', '포크 막대 (소7 68mm PCB)', R3.at(25, 0, HRD), R3.u, UP, WHITE, exp=(0, 64, 0), group='rod3', note='크랭크와 포크를 이음')
fasten_bolt(S6, TT(-35, -15, 23.2 + 2 * T), UP, 4.8, '포크 모터 받침판 옆 체결', **tg); fasten_bolt(S6, TT(35, -15, 23.2 + T), UP, 3.2, '포크 모터 받침판 옆 체결', **tg)
for v, h in ((-25, 23.2), (25, 23.2 + T)):
    add_spacer(S6, TT(v, -15, h), UP, 30, '포크 멈춤턱', nut_face=TT(v, -15, 23.2 - T), exp=(0, 40, 0), note='끝까지 당기거나 뻗은 뒤 17° 더 돌아 크랭크가 닿아 멈춤', **tg)
# 레일: 아래 두 줄 위에 가로판이 얹히고, 너트 높이만큼 띄운 위 두 줄이 들리지 않게 잡음
HL = 61.4
for sx in (-1, 1):
    panel(S6, 'frame-s3-pcb', '레일 앞 띄움 (소3 PCB)', TT(25, 25 * sx, HL - T), VV, UP, exp=(0, 70, 0), **tg)
    for i, h in enumerate((HL, HL + T + 2.4)): panel(S6, 'frame-mid-pcb', f'포크 레일 {"위" if i else "아래"} (중프레임 PCB)', TT(0, 20 * sx, h), VV, UP, YELLOW, exp=(0, 74 + 14 * i, 0), note='두 겹 사이로 포크의 가로판이 미끄러짐', **tg)
    for v in (-35, 35):
        fasten_nut(S6, TT(v, 25 * sx, HL + T), DN, '레일 사이 띄움', group='turn')
        back = v < 0
        fasten_bolt(S6, TT(v, 25 * sx, HL + 2 * T + 2.4 + (1 if back else 0)), UP, 5.6 + (1 if back else T), '레일 체결', nut=False, bolt_id=M10, group='turn')

# ═══════════════════════════════════════════════════════════════════════
# ── 07 포크 (모터 3이 뻗고 당김)
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
sg = dict(group='slide'); SHV = REST['slide']['p'][0]; DV = -REST['slide']['p'][0] - 15      # 멈춤턱에 닿은 자리는 끝까지 당긴 자리보다 조금 앞
def SL(v, q, h): return TT(v + DV, q, h)
HS = 63.2; HP = HS + T        # 가로판의 아랫면, 등뼈의 아랫면
for v in (-40, -20):
    panel(S7, 'frame-option-pcb', '포크 가로판 (옵션 PCB)', SL(v, 0, HS), QQ, UP, exp=(0, 82, 0), note='레일의 틈에 끼어 미끄러짐', **sg)
panel(S7, 'frame-mid-pcb', '포크 등뼈 (중프레임 PCB)', SL(-10, 0, HP), VV, UP, exp=(0, 96, 0), **sg)
for v, q in ((-45, -5), (-35, 5), (-25, -5), (-25, 5)): fasten_bolt(S7, SL(v, q, HP + T), UP, 3.2, '포크 가로판 체결', **sg)
panel(S7, 'frame-s3-pcb', '포크 핀 덧판 (소3 PCB)', SL(15, 0, HS), VV, UP, exp=(0, 82, 0), **sg)
add_spacer(S7, SL(15, 0, HS), DN, 5, '포크 핀', nut_face=SL(15, 0, HP + T), exp=(0, 72, 0), note='막대가 여기를 밀고 당김', **sg); fasten_bolt(S7, SL(15, 0, HRD), DN, T, '포크 핀 끝', nut=False, **sg)
for q in (-5, 5): add_spacer(S7, SL(-5, q, HP + T), UP, 5, '포크 기둥', nut_face=SL(-5, q, HP), exp=(0, 104, 0), **sg); fasten_bolt(S7, SL(-5, q, HP + 2 * T + 5), UP, T, '포크 판 체결', nut=False, **sg)
add_spacer(S7, SL(25, 0, HP + T), UP, 5, '포크 기둥 앞', nut_face=SL(25, 0, HS), exp=(0, 104, 0), **sg)
HF = HP + T + 5
panel(S7, 'frame-mid-pcb', '포크 판 (중프레임 PCB)', SL(10, 0, HF), VV, UP, RED, exp=(0, 112, 0), note='상자 밑으로 들어가는 판', **sg)
add_spacer(S7, SL(25, 0, HF + T), UP, 5, '포크 돌기', exp=(0, 122, 0), note='상자 밑의 두 가로대 사이에 들어가 상자를 끎', **sg)
add_spacer(S7, SL(35, 0, HF + T), UP, 5, '포크 돌기', nut_face=SL(35, 0, HF), exp=(0, 122, 0), note='상자 밑의 두 가로대 사이에 들어가 상자를 끎', **sg)
assert abs(HF + T - K['FORK']['seat']) < .01
# ═══════════════════════════════════════════════════════════════════════
# ── 03 상자 다섯 개. 자리는 B(밖으로 v, 옆으로 q, 밑면에서 h). 앞(−v)이 통로를 봄
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
CHEST = (('노랑', 'wheel-guide-40-yellow'), ('노랑', 'wheel-guide-40-yellow'), ('흰색', 'wheel-guide-30-servo'), ('흰색', 'wheel-guide-30-servo'), ('파랑', 'axle-guide'))
def chest(i, col, mark_id):
    B = G(f'b{i}'); h0 = B.p[1]; g = dict(group=B.n); vv, qq = B.u, B.v; fr = neg(vv); nm = f'상자 {i + 1} {col}'
    at = lambda v, q, h: B.at(v, q, h + h0)
    for j, h in ((0, 0), (1, 39.8)):
        for v in (-10, 20): panel(S3, 'frame-s5-pcb', f'{nm} {"위" if j else "밑"} 가로대 (소7 48mm PCB)', at(v, 0, h), qq, UP, exp=(0, 40 if j else -8, 0), **g)
    for j, h in ((0, T), (1, 38.2)):
        for q in (-20, 20): panel(S3, 'frame-s5-pcb', f'{nm} {"위" if j else "밑"} 세로대 (소7 48mm PCB)', at(0, q, h), vv, UP, exp=(0, 32 if j else 0, 0), **g)
    for v in (-10, 20):
        for q in (-20, 20): add_spacer(S3, at(v, q, 2 * T), UP, 35, f'{nm} 기둥', nut_face=at(v, q, 0), exp=(0, 16, 0), note='밑의 너트가 상자의 발', **g); fasten_bolt(S3, at(v, q, 41.4), UP, 3.2, f'{nm} 기둥 체결', nut=False, **g)
    bracket(S3, 'l-frame-2x1', f'{nm} 확인판 (L자 2×1)', at(-24, 20, 38.2), DN, vv, exp=pl((0, 24, 0), (fr, 16)), note='포크에 실리면 접촉 센서의 단추를 누름', **g)
    fasten_bolt(S3, at(-20, 20, 39.8), UP, 2.6, f'{nm} 확인판 체결', **g)
    sh = T if '40' in mark_id else 0       # 큰 표지는 확인판에 안 닿게 조금 낮춤
    o = at(-14, 0, 39.8 - sh)
    add(S3, 'motor-frame-3x3', f'{nm} 색 표지 받침 (모터프레임 3×3)', at(0, 0, 25.8 - sh), _aabb(vv, UP, (28, 28, 8)), METAL, note='색 표지를 앞에 매달음', origin=o, xdir=fr, up=DN, exp=pl((0, 20, 0), (fr, 6)), h='볼트로 고정', **g)
    if sh: panel(S3, 'frame-s3-pcb', f'{nm} 색 표지 띄움 (소3 PCB)', at(-10, 0, 38.2), qq, UP, exp=pl((0, 26, 0), (fr, 6)), **g)
    fasten_bolt(S3, at(-10, 0, 41.4), UP, 2.6 + sh, f'{nm} 색 표지 받침 체결', **g)
    f0 = -14                  # 받침의 앞면
    if col == '파랑':
        for h in (35.8, 25.8):
            panel(S3, 'frame-s3-pcb', f'{nm} 색 표지 덧판 (소3 PCB)', at(f0, 0, h), qq, fr, exp=pl((0, 20, 0), (fr, 14)), **g); fasten_bolt(S3, at(f0 - T, 0, h), fr, 2.6, f'{nm} 색 표지 덧판 체결', **g)
            for q in (-10, 10): fasten_bolt(S3, at(f0 - T - 2.9, q, h), fr, 4.5, f'{nm} 색 표지 체결', **g)
        add(S3, mark_id, f'{nm} 색 표지 (축가이드)', at(f0 - T - 4.75, 0, 30.8), _aabb(qq, fr, (28, 9.5, 18)), BLUE, note='통로를 보는 파란 표지. 색 센서가 읽음', origin=at(f0 - T, 0, 30.8), xdir=qq, up=fr, exp=pl((0, 20, 0), (fr, 24)), h='볼트 4개', **g)
    else:
        y = '40' in mark_id; r = 40 if y else 30
        add(S3, mark_id, f'{nm} 색 표지 ({"휠가이드 Ø40 노랑" if y else "휠가이드 서보"})', at(f0 - 4.1, 0, 25.8 - sh), _aabb(qq, fr, (r, 8.3, r)), YELLOW if y else WHITE, 'disc', '통로를 보는 색 표지. 색 센서가 읽음', axis=_axis_of(fr), origin=at(f0 - (2.7 if y else .3), 0, 25.8 - sh), xdir=qq, up=vv if y else fr, exp=pl((0, 20, 0), (fr, 24)), h='볼트 2개', **g)
        for h in (35.8, 15.8): fasten_bolt(S3, at(f0 - 3, 0, h - sh), fr, 4.0, f'{nm} 색 표지 체결', **g)
for i, (c, m) in enumerate(CHEST): chest(i, c, m)
# ═══════════════════════════════════════════════════════════════════════
# ── 08 센서와 전기 부품
# ═══════════════════════════════════════════════════════════════════════
S8 = '08'
HT = HL + 2 * T + 2.4         # 위 레일의 윗면
RV = neg(VV)
for sx in (-1, 1):
    bracket(S8, 'l-frame-2x2', '센서 기둥 받침 (L자 2×2)', TT(-39, 25 * sx, HT), VV, UP, exp=(0, 100, 0), **tg)
    fasten_bolt(S8, TT(-25, 25 * sx, HT + 1), UP, 2.6, '센서 기둥 받침 바닥 체결', **tg)
    panel(S8, 'frame-s4-pcb', '센서 기둥 (소4 PCB)', TT(-38, 25 * sx, HT + 29), UP, VV, exp=(0, 110, 0), **tg)
    fasten_bolt(S8, TT(-39, 25 * sx, HT + 14), RV, 1 + 2 * T, '센서 기둥 아래 체결', **tg)
    for h in (24, 34): fasten_bolt(S8, TT(-38 - T, 25 * sx, HT + h), RV, 3.2, '색 센서 받침 체결', **tg)
panel(S8, 'frame-s7-pcb', '접촉 센서 받침 (소7 68mm PCB)', TT(-38 + T, 0, HT + 14), QQ, VV, exp=pl((0, 110, 0), (VV, 14)), **tg)
panel(S8, 'frame-m6-pcb', '색 센서 받침 (중6 PCB)', TT(-38, 0, HT + 29), QQ, RV, exp=pl((0, 110, 0), (RV, 14)), **tg)
HC = HT + 24 + 22
add(S8, 'sensor-color', '색 센서 IN2 (컬러 센서 보드)', TT(-38 - T - 4.5, 0, HC), _aabb(QQ, RV, (50, 9, 50)), BLACK, note='포크의 뒤를 봄. 맞은편 칸의 색 표지를 읽음', origin=TT(-38 - T, 0, HC), xdir=QQ, up=RV, exp=pl((0, 110, 0), (RV, 34)), use='칸마다 상자 색과 빈칸을 구별한다', h='볼트 2개', **tg)
assert _vcross(QQ, RV)[1] < -.9 or _vcross(QQ, RV)[1] > .9
ZS = _vcross(QQ, RV)[1]       # 보드의 +z가 위면 1
if ZS < 0: P[-1]['xdir'] = neg(QQ)
for q in (-15, 15): fasten_bolt(S8, TT(-38 - 2 * T, q, HT + 24), RV, 3.2, '색 센서 체결', **tg)
v0 = -38 + 2 * T
for q in (0, 10): add_spacer(S8, TT(v0, q, HT + 14), VV, 25, '접촉 센서 기둥', nut_face=TT(v0 - T, q, HT + 14), exp=pl((0, 110, 0), (VV, 22)), **tg)
for i in (0, 1): panel(S8, 'frame-s3-pcb', '접촉 센서 덧판 (소3 PCB)', TT(v0 + 25 + i * T, 10, HT + 14), QQ, VV, exp=pl((0, 110, 0), (VV, 26 + 3 * i)), **tg)
vb = v0 + 25 + 2 * T
bx = QQ if _vcross(QQ, VV)[1] > 0 else neg(QQ)       # 보드의 +z(단추 쪽)가 위
add(S8, 'sensor-touch', '접촉 센서 IN1 (접촉 센서 보드)', TT(vb + 4.5, 20, HT + 14 + 11), _aabb(QQ, VV, (48, 9, 28)), GREEN, note='상자의 확인판이 단추를 누름', origin=TT(vb, 20, HT + 14 + 11), xdir=bx, up=VV, exp=pl((0, 110, 0), (VV, 36)), use='포크에 상자가 실렸는지 안다', h='볼트 2개', **tg)
for q in (0, 10): fasten_bolt(S8, TT(vb + T, q, HT + 14), VV, 3 * T, '접촉 센서 체결', nut=False, **tg)
for sx, no in ((1, 1), (-1, 2)):
    O = tuple(v * sx for v in LT); I = neg(O); s1 = 19 + 2 * T
    for h in (70, 100): add_spacer(S8, VB(-110, h, s1 * sx), O, 10, '배터리 받침 기둥', nut_face=VB(-110, h, 19 * sx), exp=(-34 * sx, 0, 0), **cg); fasten_bolt(S8, VB(-110, h, (s1 + 10 + T) * sx), O, T, '배터리 받침 체결', nut=False, **cg)
    panel(S8, 'frame-m-pcb', '배터리 받침 (중판 PCB 4×8)', VB(-85, 85, (s1 + 10) * sx), FW, O, exp=(-44 * sx, 0, 0), note='바퀴 가까이에 무게를 실음', **cg)
    panel(S8, 'frame-s3-pcb', '배터리 띄움 (소3 PCB)', VB(-120, 90, (s1 + 10 + T) * sx), UP, O, exp=(-50 * sx, 0, 0), **cg); panel(S8, 'frame-s3-pcb', '배터리 띄움 (소3 PCB)', VB(-60, 70, (s1 + 10 + T) * sx), FW, O, exp=(-50 * sx, 0, 0), **cg)
    s2 = s1 + 10 + 2 * T
    add(S8, 'battery-case-4aa', f'배터리 {no} (배터리케이스 AA 4개)', VB(-85, 85, (s2 + 9.4) * sx), (18.8, 58, 79.6), BLACK, note='무거워서 바퀴 가까이에 둠', origin=VB(-85, 85, s2 * sx), xdir=FW, up=O, exp=(-64 * sx, 0, 0), h='대각선 귀 구멍 2곳', **cg)
    for f, h in ((-120, 100), (-50, 70)): fasten_bolt(S8, VB(f, h, (s1 + 10) * sx), I, 2.5 + 2 * T, '배터리 귀 체결', **cg)
CS = 2.5                      # CPU의 구멍 자리에 맞춘 옆 치우침
for h in (50, 120):
    panel(S8, 'frame-m6-pcb', 'CPU 받침 (중6 PCB)', VB(-114, h, 0), LT, BK, exp=(0, 0, 24), note='승강 탑의 좌우를 잇는 가로대이기도 함', **cg)
    for sx in (-1, 1):
        O = tuple(v * sx for v in LT); st = 3.2 if h < 100 else T
        bracket(S8, 'l-frame-2x2', 'CPU 받침 꺾쇠 (L자 2×2)', VB(-114, h, 19 * sx), FW, neg(O), exp=(0, 0, 14), **cg)
        fasten_bolt(S8, VB(-110, h, (19 + st) * sx), O, st + 1, 'CPU 받침 꺾쇠 기둥 체결', **cg); fasten_bolt(S8, VB(-114 - T, h, 5 * sx), BK, 2.6, 'CPU 받침 꺾쇠 체결', **cg)
for s in (-25, 25):
    for h in (45, 120): add_spacer(S8, VB(-114 - T, h, s), BK, 10, 'CPU 기둥', nut_face=VB(-114, h, s), exp=(0, 0, 32), **cg); fasten_bolt(S8, VB(-114 - T - 10 - T, h, s), BK, T, 'CPU 체결', nut=False, **cg)
add(S8, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', VB(-114 - T - 10 - 6.75, 82.5, CS), (61, 81, 13.5), WHITE, note='승강 탑의 뒤', origin=VB(-114 - T - 10, 82.5, CS), xdir=UP, up=BK, exp=(0, 0, 44), h='기둥 4개에 볼트 3×6', **cg)
HB = DK - T                   # 앞판 윗면
add(S8, 'bt-module', '블루투스 (블루투스 모듈)', VB(6, HB + 9.75, 0), (48, 9.5, 28), BLUE, note='차체 앞쪽', origin=VB(-1, HB + 5, 0), xdir=RT, up=UP, exp=(0, 6, -30), use='조종: 스마트폰 블루투스', h='서포트 5 위에 볼트 3×6', **cg)
for s in (-15, 15): add_spacer(S8, VB(-10, HB, s), UP, 5, '블루투스 기둥', nut_face=VB(-10, HB - T, s), exp=(0, 4, -30), **cg); fasten_bolt(S8, VB(-10, HB + 5 + T, s), UP, T, '블루투스 체결', nut=False, **cg)
EXP=[]

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 3 and bom['servo-digital'] == 2 and bom['sensor-touch'] == 1 and bom['sensor-color'] == 1, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42,
    'frame-half-pcb': 18, 'frame-m-pcb': 12, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-option-plastic': 2.5,
    'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4, 'sensor-color': 8,
    'nut-m3': 0.4, 's-hook-35': 0.5, 's-nut-blue': 0.5, 'sensor-touch': 8, 'servo-digital': 44, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5, 'frame-big-main': 57, 'wheel-guide-40-yellow': 24, 'wheel-50-v2': 7, 'tire-50': 5, 'axle-guide': 4, 'motor-frame-3x3': 2,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
def _of(names): return [p for p in P if p.get('group') in names]
def gsum(names): q = _of(names); g = sum(part_mass(p) for p in q); return g, [sum(p['c'][i] * part_mass(p) for p in q) / g for i in range(3)]
FORK_SET, ARMS = ('turn', 'crank3', 'rod3', 'slide'), ('armU', 'armD', 'rod1', 'crank1')
ROBOT = ('car', 'wheels', 'lift') + ARMS + FORK_SET; BOXES = [f'b{i}' for i in range(5)]
ROBOT_G, BOX_G = gsum(ROBOT)[0], max(gsum([b])[0] for b in BOXES)
_POSE = _link('[0, L.TOP].flatMap((h) => [0, 180].flatMap((turn) => [L.FORK.back, L.FORK.out].map((c) => { const t = L.servoFor(h), s = { ...L.REST, t, turn, c }; return [L.poses(s), L.carried(s)]; })))')
def _cg(G_, box):
    # 이 자세의 로봇 무게중심: (차체 원점에서 앞으로, 왼쪽으로, 높이). 상자는 늘 가장 무거운 것
    g = BOX_G; m = [g * (box[0] - X0), g * box[2], g * (box[1] + 21)]
    for p in _of(ROBOT):
        a, b = REST[p['group']], G_[p['group']]; w = part_mass(p); d = [p['c'][i] - a['p'][i] - (LIFT if i == 1 else 0) for i in range(3)]; t = (b['a'] - a['a']) * DEG; c, s = math.cos(t), math.sin(t)
        d = (c * d[0] + s * d[2], d[1], c * d[2] - s * d[0]) if b['axis'] == 'y' else (d[0], c * d[1] - s * d[2], s * d[1] + c * d[2])
        x, y, z = (d[i] + b['p'][i] for i in range(3)); g += w; m[0] += w * (-z - X0); m[1] += w * -x; m[2] += w * y
    return [v / g for v in m]
CGS = [_cg(*q) for q in _POSE]
CG_F, CG_S, CG_H = ((min(c[i] for c in CGS), max(c[i] for c in CGS)) for i in range(3)); WS = 49.8      # 바퀴 가운데 (s)
# 승강 서보에 드는 힘 (마찰 빼고): 오르는 묶음의 높이가 서보 1°에 얼마나 바뀌는가
LIFT_G = gsum(('lift',) + FORK_SET)[0] + gsum(('armU', 'armD'))[0] / 2 + BOX_G
HT_ = _link('Array.from({length: 179}, (_, i) => L.lift(-90 + i).T)'); T_LIFT = max(b - a for a, b in zip(HT_, HT_[1:])) / DEG * LIFT_G / 10000
# 포크 받침이 도는 동안의 틈: 두 자리 × 네 높이에서, 도는 부품의 가장 먼 모서리와 서 있는 부품의 가장 가까운 곳
def _turn_gap():
    best = (99, '')
    for x, h, axis, t in _link('[L.CAR.rear, L.CAR.front].flatMap((x) => [0, 10, 70, L.TOP].map((h) => { const q = L.lift(L.servoFor(h)); return [x, h, q.axis, q.T]; }))'):
        F0 = X0 + AX; F1 = x + axis; mv = []
        for p in _of(('turn', 'slide', 'b0')):
            load = p['group'] == 'b0'
            if load and h in (0, 70): continue
            dy = h if not load else t + K['FORK']['seat'] - REST['b0']['p'][1]; ds = K['CARRY'][2] - REST['b0']['p'][0] * -1 if load else 0
            f, s = -p['c'][2] - F0, -p['c'][0] + ds
            if load: f = -p['c'][2] - REST['b0']['p'][2] * -1
            y0, y1 = p['c'][1] + dy - p['s'][1] / 2, p['c'][1] + dy + p['s'][1] / 2
            mv.append((math.hypot(abs(f) + p['s'][2] / 2, abs(s) + p['s'][0] / 2), y0, y1, p['name']))
        for p in P:
            g = p.get('group')
            if g and g not in BOXES: continue
            f, s = abs(-p['c'][2] - F1), abs(p['c'][0]); r = math.hypot(max(0, f - p['s'][2] / 2), max(0, s - p['s'][0] / 2)); y0, y1 = p['c'][1] - p['s'][1] / 2, p['c'][1] + p['s'][1] / 2
            for R_, a, b, n in mv:
                if a < y1 and y0 < b and r - R_ < best[0]: best = (r - R_, f"{n} / {p['name']}")
    return best
GAP, GAP_AT = _turn_gap()
AIM = K['CELL'][2] * math.sin(DEG)      # 돌리기 서보가 1° 틀릴 때 상자 자리
FV = _link('Array.from({length: 109}, (_, i) => L.fork(L.FORK.back + i * (L.FORK.out - L.FORK.back) / 108).v)'); STROKE = FV[-1] - FV[0]
FL = _link('L.LEVEL'); SV = _link('[0, 10, 70, L.TOP].map(L.servoFor)'); RAIL = K['SHELF']['rail']

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (창고 뒤에서 왼쪽 칸을 보는 자세)', None)),
    ('01', ('창고 바닥과 멈춤턱', S1)),
    ('02', ('선반', S2)),
    ('03', ('상자 다섯 개', S3)),
    ('04', ('차체와 바퀴 (모터 1 · 2)', S4)),
    ('05', ('평행 승강 (서보 1)', S5)),
    ('06', ('도는 받침 (서보 2)과 포크 모터 (모터 3)', S6)),
    ('07', ('포크', S7)),
    ('08', ('센서와 전기 부품', S8)),
    ('09', ('움직임 · 프로그램 · 실험', None)),
    ('10', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('OUT1', '승강 서보 (Digital)', 'servo-digital', f'{SV[0]:.0f} · {SV[1]:.0f} · {SV[2]:.0f} · {SV[3]:.0f}°에서 높이 0 · 10 · 70 · 80'),
    ('OUT2', '돌리기 서보 (Digital)', 'servo-digital', '0° 왼쪽 선반, 180° 오른쪽 선반. 앞쪽으로 돎'),
    ('M1', '왼 바퀴 모터 (DC 130)', 'dc-motor-130-rs', '멈춤턱에 닿을 때까지 통로를 오감'),
    ('M2', '오른 바퀴 모터 (DC 130)', 'dc-motor-130-rs', '모터 1과 함께 돎'),
    ('M3', '포크 모터 (DC 130)', 'dc-motor-130-rs', f'반 바퀴 조금 더 돌아 포크를 {STROKE:.0f} mm 뻗고, 거꾸로 돌아 당김'),
    ('IN1', '접촉 센서', 'sensor-touch', '포크에 상자가 실렸는지'),
    ('IN2', '색 센서', 'sensor-color', '맞은편 칸의 색 표지나 빈칸을 읽음'),
    ('UART', '블루투스 모듈', 'bt-module', '차체 앞쪽 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '바퀴 위 양옆'),
]

CHANGES = [
    ('선반 높이 (레일 윗면)', '140 · 208', f'{RAIL[0]:.0f} · {RAIL[1]:.0f}. 포크 모터 위에 크랭크, 막대, 레일이 차례로 쌓여 받침이 높아짐'),
    ('포크 높이', '0 · 12 · 68 · 80', f'0 · 10 · 70 · {_link("L.TOP"):.0f}. 한 번 드는 높이 10, 상자 발이 레일에서 2.6 뜸'),
    ('승강 크랭크 · 막대', '24 · 50, 팔의 60 자리', f"{K['RAISE']['r']} · {K['RAISE']['rod']}, 팔의 {K['RAISE']['hole']} 자리. 팔 길이 100은 그대로, 위아래 간격 {K['RAISE']['gap']}"),
    ('포크 크랭크와 행정', '크랭크 35, 막대 45, 행정 70', f"크랭크 {K['FORK']['r']}, 막대 {K['FORK']['rod']}, 행정 {STROKE:.0f}. 상자가 짧아져 이만큼이면 됨"),
    ('포크 멈춤턱', '죽은점', '죽은점을 16° 지난 자리. 상자가 밀어도 모터가 거꾸로 돌지 않음'),
    ('열 자리', '−30 · 30', f"{K['SHELF']['cols'][0]} · {K['SHELF']['cols'][1]}. 앞뒤로 달리는 거리 {K['CAR']['front'] - K['CAR']['rear']}"),
    ('상자', '폭 40 × 길이 58 × 높이 40, 중6 판 네 장', '48 × 48 × 43, 소7 막대 여덟 개와 서포트 35 네 개로 짠 틀. 돌 때 반지름이 비슷하고 더 가벼움'),
    ('상자 놓는 자리', '통로에서 88', f"{K['CELL'][2]:.0f}"),
    ('접촉 센서', '상자 앞면이 단추를 밂', '상자마다 달린 L자 확인판이 단추를 밂. 색 표지와 안 겹치게 옆으로 20'),
    ('차체', '메인 두 장을 잇댐, 배터리는 뒤', '메인 두 장을 40 어긋나게 겹침. 배터리는 바퀴 위 양옆에 세움'),
    ('옆으로 붙잡기', '선반 기둥이 잡아 줌', '바닥 가운데의 길잡이판을 차체 밑 L자 네 개가 양쪽에서 감쌈'),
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
    ('0장 기본 차체', '메인 프레임 2장을 겹쳐 이음. 바닥은 큰 메인 2장 + 메인 2장', bom['frame-main-pcb'] == 4 and bom['frame-big-main'] == 2),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 3개 · 서보 2개', bom['dc-motor-130-rs'] == 3 and bom['servo-digital'] == 2),
    ('2.5 바퀴', '두 개 모두 모터에 바로 끼움. 헛도는 바퀴 없음', bom['wheel-50-v2'] == 2),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '접촉 1개: 상자가 실렸는지. 색 1개: 칸마다 상자 색과 빈칸', bom['sensor-touch'] == 1 and bom['sensor-color'] == 1),
    ('10.7 움직임', '여섯 칸 모두 꺼내고 넣기, 색 읽기, 싣고 돌기 · 빈 채 돌기, 층 바꾸기, 달리기: check-overlap --sweep', True),
    ('10.9.5 선반과 상자', '모두 부품. 도면 01 ~ 03과 부품표에 있음', True),
    ('도는 동안의 틈', f'포크 받침과 선반 · 상자 사이 가장 좁은 곳 {GAP:.1f} mm', GAP > 1.5),
    ('돌리기 서보 1° 오차', f'상자 자리가 {AIM:.1f} mm 어긋남 (포크와 레일 사이 한쪽 7.2)', AIM < 3),
    ('승강 서보에 드는 힘', f'{LIFT_G:.0f} g을 올림: 최대 {T_LIFT:.2f} kg·cm (마찰 빼고)', T_LIFT < 2.5),
    ('무게중심', f'가장 무거운 상자를 실은 여덟 자세에서 옆으로 {CG_S[0]:.0f} ~ {CG_S[1]:.0f} mm (바퀴 ±{WS:.0f}), 바퀴 축보다 앞으로 {CG_F[0] + 65:.0f} ~ {CG_F[1] + 65:.0f} mm (앞발 75, 뒷발 −35)', max(map(abs, CG_S)) < 30 and -30 < CG_F[0] + 65 and CG_F[1] + 65 < 65),
    ('무게', f'로봇 {ROBOT_G:.0f} g, 상자 하나 {gsum(["b2"])[0]:.0f} ~ {BOX_G:.0f} g, 선반까지 모두 {TOTAL_G:.0f} g', ROBOT_G < 1500),
    ('구조 부품', f'{frame_count}개 (로봇 {sum(1 for p in struct_parts if p.get("group") in ROBOT and p["id"] not in NOT_FRAME)}, 상자 {sum(1 for p in struct_parts if p.get("group") in BOXES)}, 선반과 바닥 {sum(1 for p in struct_parts if not p.get("group"))})', True),
    ('10.8 · 10.9', '3D에 전선과 설명용 물체 없음', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'창고 정리하는 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'로봇 {ROBOT_G:.0f} g, 선반과 상자까지 {TOTAL_G:.0f} g',
    '여섯 칸의 색을 읽고, 가장 적게 옮기는 차례를 찾고, 상자를 하나씩 빈칸으로 옮긴다',
]

def make_motion():
    sv = Svg(1300, 1000)
    title_block(sv, '09', '움직임 · 프로그램 · 실험', '읽고, 차례를 찾고, 꺼내고, 넣고, 확인한다')
    def graph(x, y, w, h, sets, cap, unit, fmt='.0f'):
        lo, hi = min(min(v) for v, _ in sets), max(max(v) for v, _ in sets); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        for vals, col in sets:
            pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
            sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 8, y + 14, f'{hi:{fmt}}{unit}', 9.8); sv.text(x + w + 8, y + h - 4, f'{lo:{fmt}}{unit}', 9.8)
    sv.text(40, 92, '① 움직임', 12.2, '#1d2230', 700)
    graph(40, 130, 520, 130, [([v - HT_[0] for v in HT_], '#0aa5a5')], '포크 높이 (승강 서보 −90 ~ 88°, mm). 양 끝은 서보가 조금 틀려도 그대로', '')
    graph(40, 310, 520, 130, [([v - min(FV) for v in FV], '#c0397b')], '포크가 뻗은 거리 (모터 3, 당긴 멈춤턱 ~ 뻗은 멈춤턱, mm)', '')
    sv.text(40, 480, '② 칸 번호 (포크가 보는 쪽 · 서는 멈춤턱 · 낮은 높이 → 든 높이)', 12.2, '#1d2230', 700)
    for i in range(6): sv.text(50, 506 + i * 22, f"칸 {i}: {'1층' if i < 3 else '2층'} {('왼쪽 뒤', '왼쪽 앞', '오른쪽 뒤')[i % 3]} · {180 if i % 3 == 2 else 0}° · {'앞' if i % 3 == 1 else '뒤'} 멈춤턱 · {FL[i // 3][0]:.0f} → {FL[i // 3][1]:.0f}", 10.6)
    sv.text(40, 664, '③ 서보 각', 12.2, '#1d2230', 700)
    sv.text(50, 690, '승강 서보: ' + ' · '.join(f'{v:.0f}°' for v in SV) + ' (높이 0 · 10 · 70 · 80)', 10.6)
    sv.text(50, 712, f'돌리기 서보: 0° 왼쪽, 180° 오른쪽. 1° 틀리면 상자 자리가 {AIM:.1f} mm 어긋남', 10.6)
    x, y = 690, 100
    for head, lines in (
        ('④ 상자 하나를 옮기는 차례', ('멈춤턱까지 달려 칸 앞에 서고, 포크를 칸 쪽으로 돌린다', '낮은 높이에서 뻗고, 10 들어 올리고, 당긴다. 접촉 센서가 눌리면 실린 것', '빈칸 앞에 서고, 든 채 뻗고, 10 내리고, 당긴다', '포크를 반대쪽으로 돌려 그 칸의 색을 읽어 확인한다')),
        ('⑤ 움직이는 순서 규칙', ('돌리기, 달리기, 층 바꾸기는 포크를 끝까지 당겼을 때만 한다', '뻗은 채로는 10 들고 내리기만 한다', f'도는 동안 가장 좁은 틈은 {GAP:.1f} mm. 포크가 덜 당겨지면 선반에 닿는다')),
        ('⑥ 모터가 멈추는 자리', ('바퀴: 양 끝 멈춤턱에 닿은 뒤 0.3초 약하게 더 민다', '포크: 끝까지 간 뒤 16° 더 돌아 크랭크가 멈춤턱에 닿는다. 상자가 밀어도 거꾸로 돌지 않는다')),
        ('⑦ 색 읽기', ('왼쪽 칸은 포크가 오른쪽을 볼 때, 오른쪽 칸은 왼쪽을 볼 때 읽는다', '멈추고 0.2초 뒤에 세 번 읽고 가운데 값을 쓴다. 상자 틀은 검은색이라 표지만 읽힌다')),
        ('⑧ 실험: 차례를 찾는 방법', ('모든 배치에서 가장 짧은 차례를 찾는 방법과 눈앞의 상자부터 옮기는 방법을 견준다', '가장 짧은 차례 (1단계 계산): 배치 180가지, 평균 3.7번, 가장 많아도 6번')),
        ('⑨ 꼭 지킬 것', ('승강 팔, 크랭크 핀, 포크 막대의 볼트와 너트는 부품이 돌 만큼 덜 조인다', '레일 두 겹 사이의 너트를 꽉 조여 틈 2.4를 지킨다. 포크가 뻑뻑하면 볼트를 조금 푼다', '포크가 처지는 양과 색을 읽는 거리는 계산으로 알 수 없다. 실물에서 먼저 확인한다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 16
    return sv.out()

def make_wiring():
    W, H = 1260, 1420
    sv = Svg(W, H)
    title_block(sv, '10', '포트 배정 · 검증표', f'CPU 1 · DC 3 · 서보 2 · 센서 2 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/warehouse-sorter/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/warehouse_sorter_blueprint.py` · 검사: `node tools/check-rules.mjs warehouse-sorter` · `node tools/check-overlap.mjs warehouse-sorter --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('두 멈춤턱에 서기, 통로 양쪽의 여섯 칸, 180° 도는 포크, 모터와 센서의 수는 설계와 같습니다. 자리는 (통로를 따라 앞, 바닥판에서 위, 왼쪽)입니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 | 로봇 {ROBOT_G:.0f} g (건전지 8개 포함), 선반과 상자까지 {TOTAL_G:.0f} g |')
    a(f'| 균형 | 상자를 뻗은 채로도 로봇의 무게중심은 옆으로 {max(map(abs, CG_S)):.0f} mm 안 (바퀴 ±{WS:.0f}) |')
    a(f'| 드는 힘 | 승강 서보 {T_LIFT:.2f} kg·cm (마찰 뺌) |')
    a(f'| 틈 | 도는 동안 가장 좁은 곳 {GAP:.1f} mm ({GAP_AT}). 낮은 포크의 돌기 끝과 상자 밑 사이 2.4 mm |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 장면을 움직이는 함수'); a('')
    a('- `setDrive(0 ~ 1)`: 뒤 멈춤턱 ~ 앞 멈춤턱 · `setLift(0 ~ 80)`: 포크 높이 mm · `setTurn(0 ~ 180)`: 왼쪽 ~ 오른쪽 · `setFork(0 ~ 1)`: 당김 ~ 뻗음')
    a('- `setBox(i, [앞, 높이, 왼쪽, 보는 쪽])`: 상자 하나를 아무 자리에. 0 · 1 노랑, 2 · 3 흰색, 4 파랑')
    a('- `cell(0 ~ 5)`(칸에 놓인 상자의 자리), `held()`(지금 포크가 문 상자의 자리), `stand(칸)`(칸 앞에 서는 `{ x, turn, floor }`), `lookAt(칸)`(그 칸의 색을 읽는 자세), `LEVEL[층][빈 채 0 · 든 채 1]`(높이)')
    a('- 돌리기, 달리기, 층 바꾸기는 `setFork(0)`일 때만 하세요. 뻗은 채로 하면 선반을 뚫고 지나갑니다')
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
'allowedPairs': [['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['dc-motor-130-rs', 'wheel-50-v2'], ['dc-motor-130-rs', 'tire-50'], ['tire-50', 'wheel-50-v2'], ['servo-digital', 'wheel-guide-30-servo'], ['support-spacer', 'wheel-guide-30-nylon']] + [['support-spacer', q] for q in ('frame-s4-pcb', 'frame-s7-pcb', 'frame-mid-pcb', 'frame-m16-pcb', 'frame-s5-pcb', 'frame-s12-pcb')] + [['s-hook-35', q] for q in ('frame-s7-pcb', 'frame-s12-pcb')]}
os.makedirs(os.path.join(ROOT, 'src', 'warehouse-sorter'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'warehouse-sorter', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 창고 정리하는 로봇 조립 데이터 — tools/warehouse_sorter_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG 앞뒤 {-CG_Z:.1f} 옆 {CG_X:.1f} 높이 {CG_Y:.0f}', T_LIFT, 'gap', GAP, GAP_AT, 'cg', CG_F, CG_S, CG_H, ROBOT_G, BOX_G, LIFT_G, STROKE, [n for n, _, ok in RULES if not ok])
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
