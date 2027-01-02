# 바퀴 넷 달린 작은 차의 공용 도구 (몬스터 버기카 · 아이스크림 트럭 생성기가 exec로 불러 쓴다)
# - 부품을 놓고 조이는 도우미 (포뮬러 레이싱카 생성기에서 가져옴)
# - chassis(): 메인 PCB 두 장 + 모터 넷 + 바퀴. 모터를 받침의 먼 구멍(14 · 24)에 달아 차대와 모터 사이에 9의 틈을 두므로 띄움판이 필요 없다
# - finish(): 조립 차례, 검증, 도면 · 문서 · assembly.js
# 필요한 전역: ROOT, RID(로봇 id), ROBOT_NAME, NAMES, SHEET_INFO
import os, math, json
from collections import OrderedDict, Counter
OUT = os.path.join(ROOT, RID); SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'
MIRROR_SHEETS = set(); P = []
exec(open(os.path.join(ROOT, 'tools', 'blueprint_lib.py'), encoding='utf-8').read())
HUES.update({'01': '#2f6fe0', '02': '#0aa5a5', '03': '#e8432a', '04': '#f08a24', '05': '#2fae67', '06': '#9b51e0'})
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
PLATE = {
    'pc-frame-45x60': (45, 60),   # 길이(xdir) × 폭
    'battle-v': (45.4, 79.6), 'frame-s8-plastic': (80, 8), 'frame-s5-plastic': (50, 8), 'frame-m16-pcb': (158, 18), 'frame-option-pcb': (38, 18), 'frame-s3-pcb': (28, 8), 'frame-s4-pcb': (38, 8), 'frame-s5-pcb': (48, 8), 'frame-s8-pcb': (78, 8), 'battle-g': (98, 20), 'battle-i': (90, 30), 'battle-j': (90, 30), 'battle-u-set': (69, 46),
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
def l21(sheet, name, fold, base_dir, up, tb, tw, exp=None, group=None, far=False):
    """L자 2×1 + 볼트. 긴 다리 = 바닥(base_dir), 짧은 다리 = 벽(up). tb · tw = 바닥 · 벽 쪽 판 두께"""
    bd, u = _vnorm(base_dir), _vnorm(up)
    bracket(sheet, 'l-frame-2x1', f'{name} (L자 2×1)', fold, bd, u, exp=exp, group=group)
    fasten_bolt(sheet, pl(fold, (bd, 14 if far else 4), (u, -tb)), neg(u), tb + 1, f'{name} 바닥 체결', group=group); fasten_bolt(sheet, pl(fold, (u, 4), (bd, -tw)), neg(bd), tw + 1, f'{name} 벽 체결', group=group)


def disc30(sheet, name, o, out, xdir, group, exp):
    """휠가이드 Ø30: o = 판의 바깥 면 가운데, out = 판이 보는 쪽 (허브는 반대쪽)"""
    return add(sheet, 'wheel-guide-30-nylon', f'{name} (휠가이드 Ø30)', pl(o, (out, -4)), _aabb((1, 0, 0) if abs(out[0]) < .5 else (0, 0, 1), out, (30, 8, 30)), BLACK, 'disc', '모터 축에 끼움', axis=_axis_of(out), origin=pl(o, (out, -.3)), xdir=xdir, up=neg(out), exp=exp, group=group, h='모터 축에 끼우고 가운데 볼트 2.6×10')


NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4', 'battle-g': '배틀무기 G', 'battle-i': '배틀무기 I', 'battle-j': '배틀무기 J', 'battle-s': '배틀무기 S', 'battle-u': '배틀무기 U', 'battle-v': '배틀무기 V',
    'bt-module': '무선 통신보드 (블루투스 모듈)', 'cpu-board-8m': 'CPU Board 8M [12V/S]', 'motor-drive-set': '모터 드라이브 확장 세트 (연결 보드 + A3)', 'dc-motor-130-rs': 'DC Motor 130rpm [RS]', 'dc-motor-400-rs': 'DC Motor 400rpm [RS]', 'servo-digital': 'Servo Motor [Digital]',
    'frame-5x13-pcb': '프레임 5×13 [PCB]', 'frame-big-main': '프레임 Big Main PCB', 'frame-half-pcb': '프레임 Half PCB 6×8', 'frame-m-pcb': '프레임 ㅁ자 [PCB]', 'frame-m16-pcb': '프레임 중16 [PCB]', 'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12', 'frame-mid-pcb': '프레임 중 [PCB] 2×8', 'frame-option-pcb': '프레임 옵션 [PCB] 2×4', 'frame-s12-pcb': '프레임 소12 [PCB]', 'frame-s3-pcb': '프레임 소3 [PCB]', 'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]', 'frame-s7-pcb': '프레임 소7 68mm [PCB]', 'frame-s8-pcb': '프레임 소7 78mm [PCB]', 'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]', 'l-frame-2x1': '프레임 2x1 [L자]', 'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]', 'motor-frame-3x3': '모터프레임 [3×3]', 'pc-frame-45x60': 'PC프레임 [45×60]', 'support-spacer': '서포트', 'wheel-50-set': '바퀴 Ø50 세트 (휠 + 타이어)', 'wheel-80-buggy-set': '바퀴 Ø80 버기 세트 (휠 + 인너 + 타이어)',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론/검정]', 'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]', 'wheel-guide-40-yellow': '휠가이드 [Ø40-YELLOW]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이', 'bolt-m3x10': '볼트 M3×10', 'bolt-m3x6': '볼트 3×6', 'nut-m3': 'M3 너트',
}

# ── 기준. 세계 좌표: x 오른쪽, y 위, 앞 = −z, 바닥 y 0
T = 1.6
FR, BK, LT, RT, UP, DN = (0.0, 0.0, -1.0), (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
neg = lambda v: tuple(-q for q in v)
SIDES = ((-1, '왼'), (1, '오른'))
WHEEL = {   # 반지름, 모터 기준점에서 바퀴 가운데까지, 가운데에서 볼트 머리까지, 폭, 이름
    'wheel-50-set': (25.0, 41.6, 7.0, 14, '바퀴 Ø50 세트'),
    'wheel-80-buggy-set': (40.0, 50.5, -5.0, 33, '버기 바퀴 Ø80'),
}
MX, AZ = 27.4, 60.0                                      # 모터 기준점 x, 앞뒤 바퀴 축 z
PIVOTS = {}                                              # 움직이는 묶음: 이름 → 축의 자리
def chassis(wid, rows):
    """01 차대와 바퀴. rows = {받침의 z: (볼트 x, ...)}. 돌려주는 값 = 차대 밑면, 윗면"""
    R, dx, seat, w, wn = WHEEL[wid]; BOT = R + 19.0; TOP = BOT + T
    for e, nm in ((-1, '앞'), (1, '뒤')): panel('01', 'frame-main-pcb', f'차대 {nm} (메인 PCB 8×12)', (0, BOT, 40 * e), RT, UP, exp=(0, 0, 18 * e), note='긴 쪽이 좌우. 두 장을 앞뒤로 이음')
    panel('01', 'frame-mid-pcb', '차대 이음 (중프레임 PCB)', (0, TOP, 0), RT, UP, exp=(0, 14, 0), note='이음매 위를 덮음 (규칙 0.7 A)')
    for x in (-35, 35):
        for z in (-5, 5): fasten_bolt('01', (x, TOP + T, z), UP, 2 * T, '차대 이음 체결')
    for e, fb in ((-1, '앞'), (1, '뒤')):
        for sx, sd in SIDES:
            nm = f'{sd} {fb}'; g = f'wheel{"F" if e < 0 else "R"}{"L" if sx < 0 else "R"}'; port = 'M1' if sx < 0 else 'M2'; u = (float(sx), 0.0, 0.0)
            for z in (25 * e, 75 * e):
                add('01', 'motor-frame-3x3', f'{nm} 모터 받침 (모터프레임 3×3)', ((MX + 7.6) * sx, BOT - 14, z), (28, 28, 8), METAL, note='가로 다리는 차대 밑, 세운 다리에 모터 귀', origin=((MX + 21.6) * sx, BOT, z), xdir=u, up=DN, exp=(0, -14, 0), h='차대 밑에 볼트로 달고, 세운 다리에 모터 귀를 조임')
                for y in (R - 5, R + 5): fasten_bolt('01', ((MX + 24) * sx, y, z), u, 3.4, f'{nm} 모터 귀 체결')
                for x in rows[z]: fasten_bolt('01', (x * sx, TOP, z), UP, T + 1, f'{nm} 모터 받침 체결')
            m = add('01', 'dc-motor-130-rs', f'{nm} 모터 {port} (DC 130rpm)', ((MX + 16.5) * sx, R, 50 * e), (33, 20, 40), BLACK, 'servo', '누워서 축이 바깥을 봄', origin=(MX * sx, R, 50 * e), shaft=((MX + 40.2) * sx, R, AZ * e), up=u, xdir=(0, 0, -e), exp=(20 * sx, -10, 0), h='귀 구멍 4곳을 모터 받침의 세운 다리에 볼트 3×6 + 너트')
            m['role'] = g; c = (MX + dx) * sx
            add('01', wid, f'{nm} 바퀴 ({wn})', (c, R, AZ * e), (w, 2 * R, 2 * R), BLACK, 'disc', '모터 축에 바로 끼움', axis=0, origin=(c, 0, AZ * e), xdir=(0, 0, -sx), up=UP, exp=((30 + w) * sx, -10, 0), group=g, h='모터 축에 끼우고 가운데 볼트 2.6×10')
            fasten_tapping('01', (c + seat * sx, R, AZ * e), u, f'{nm} 바퀴 축 고정', group=g)
            PIVOTS[g] = [c, R, AZ * e]
    return BOT, TOP
def battery(x, y, z, under, top=0.0, below=None):
    """건전지: 귀 구멍 (±35, ±15). under = 귀 밑으로 함께 조이는 두께, below = {(x, z): 더 꿰는 두께}"""
    add('02', 'battery-case-4aa', '건전지 (배터리케이스 AA 4개)', (x, y + 9.4, z), (74, 18.8, 62), BLACK, note='무거운 것을 바퀴 가까이 낮게', origin=(x, y, z), xdir=RT, up=UP, exp=(0, 40, 0), h='귀 구멍 4곳을 판에 볼트 3×10 + 너트')
    for sx in (-1, 1):
        for dz in (-15, 15): fasten_bolt('02', (x + 35 * sx, y + 2.5, z + dz), UP, 2.5 + under + (below or {}).get((sx, dz), 0), '건전지 체결', bolt_id=M10)
def cpu(y, zc, plate_bot, feet):
    """CPU: y = 판 윗면. feet = [(x, z, 더 꿰는 두께)]. 받침 서포트는 나사 쪽이 위, 밑에서 볼트로 조임"""
    b = y + 5
    for x, z, t in feet:
        fasten_bolt('02', (x, plate_bot - t, z), DN, T + t, 'CPU 받침 체결', nut=False)
        add_spacer('02', (x, b, z), DN, 5, 'CPU 받침', exp=(0, 10, 0), note='나사 쪽이 위. 밑에서 볼트로 조임'); fasten_nut('02', (x, b + T, z), DN, 'CPU 고정')
    add('02', 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (-2.5, b + 6.75, zc), (81, 13.5, 61), GREEN, note='뒤에서 스위치에 손이 닿음', origin=(-2.5, b, zc), xdir=RT, up=UP, exp=(0, 26, 0), h='받침의 나사에 끼우고 너트로 조임')
def bluetooth(BOT, TOP):
    add('02', 'bt-module', '블루투스 (블루투스 모듈)', (0, BOT - 4.75, -6), (48, 9.5, 28), BLUE, note='차대 밑 가운데', origin=(0, BOT, -6), xdir=RT, up=DN, exp=(0, -24, 0), use='조종: 스마트폰 블루투스로 달리기와 움직임', h='구멍 2곳에 볼트 3×10 + 너트')
    for x in (-15, 15): fasten_bolt('02', (x, TOP + T, 5), UP, 2 * T + 2, '블루투스 체결', bolt_id=M10)
def eye(sheet, name, o, out, bolts, group=None, exp=None, xdir=UP, L=7):
    """노란 원판 Ø40을 서포트 7 둘로 띄워 단다 (원판 뒤의 허브가 들어갈 자리). o = 판의 면에서 원판 가운데, bolts = 가운데에서 구멍까지의 벡터 둘"""
    f = pl(o, (out, L)); ex = exp or tuple(v * 30 for v in out)
    for b in bolts:
        add_spacer(sheet, pl(o, (b, 1)), out, L, f'{name} 띄움', nut_face=pl(o, (b, 1), (out, -T)), exp=tuple(v * .5 for v in ex), group=group)
        fasten_bolt(sheet, pl(f, (b, 1), (out, 3)), out, 3, f'{name} 체결', nut=False, group=group)
    d = add(sheet, 'wheel-guide-40-yellow', f'{name} (휠가이드 Ø40 노랑)', pl(f, (out, 1.5)), _aabb(xdir, out, (40.6, 8, 40.6)), YELLOW, 'disc', name, axis=_axis_of(out), origin=pl(f, (out, .3)), xdir=xdir, up=out, exp=ex, h='볼트 2개로 고정')
    if group: d['group'] = group
    return f

MASS = {
    'battle-s': 9, 'battle-u': 3, 'battle-v': 5, 'battle-g': 5, 'battle-i': 6, 'battle-j': 6, 'battery-case-4aa': 125, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'motor-drive-set': 28,
    'dc-motor-130-rs': 42, 'dc-motor-400-rs': 42, 'servo-digital': 44, 'frame-main-pcb': 28, 'frame-big-main': 57, 'frame-5x13-pcb': 14, 'frame-half-pcb': 14, 'frame-m-pcb': 9, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-mid-pcb': 5,
    'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-120-2x2': 2.0, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 5,
    'motor-frame-3x3': 3, 'nut-m3': 0.4, 'pc-frame-45x60': 5, 'wheel-50-set': 14, 'wheel-80-buggy-set': 45, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]

# ── 조립 차례: 도면마다 낮은 것을 먼저, 볼트와 너트는 저마다 조이는 부품 바로 뒤에
def _with_fasteners(parts):
    """볼트와 너트를, 닿아 있는 부품 가운데 가장 나중에 놓이는 것 바로 뒤로 옮긴다. 너트는 제 볼트보다 앞서지 않는다"""
    touch = lambda a, b: all(abs(a['c'][i] - b['c'][i]) < (a['s'][i] + b['s'][i]) / 2 + 0.3 for i in range(3))
    body = [p for p in parts if not p.get('fastener')]; screws = [p for p in parts if p.get('fastener')]
    at = {id(f): max((i for i, p in enumerate(body) if touch(f, p)), default=len(body) - 1) for f in screws}
    for f in screws:
        if f['id'].startswith('nut'): at[id(f)] = max([at[id(f)]] + [at[id(g)] for g in screws if not g['id'].startswith('nut') and touch(f, g)])
    return [q for i, p in enumerate(body) for q in [p] + [f for f in screws if at[id(f)] == i]]

def _order(p):
    if p['sheet'] == '01' and not p['id'].startswith('frame-m'): return ('01', 1000 - p['c'][1] + (200 if p['id'].startswith('wheel') else 100 if p['id'].startswith('dc') else 0))   # 차대를 뒤집어 놓고 단다
    return (p['sheet'], ORDER.get(p['name'].split(' (')[0], ORDER.get(p['name'].split(' ')[0], 0)), p['c'][1] - p['s'][1] / 2)
ORDER = {}        # 높이 차례로 놓으면 안 되는 부품: 이름의 앞부분 → 차례

def _r3(v): return [round(float(x), 3) for x in v]
def _pack(p):
    d = {'s': p['sheet'], 'id': p['id'], 'n': p['name'], 'c': _r3(p['c']), 'z': _r3(p['s']), 'o': _r3(p['origin'])}
    if p.get('h'): d['h'] = p['h']
    for k in ('up', 'xdir', 'exp'):
        if p.get(k) is not None: d[k] = [round(float(x), 5) for x in p[k]] if k != 'exp' else _r3(p[k])
    for k in ('length', 'axis', 'fastener', 'group', 'use', 'role'):
        if p.get(k) is not None: d[k] = p[k]
    return d
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'dc-motor-130-rs', 'dc-motor-400-rs')
def finish(wid, wiring, changes, rules, notes, funcs, meta, draw=True):
    """조립 차례를 매기고, 검증표 · 도면 · 문서 · src/<id>/assembly.js를 쓴다"""
    global STEPS, OVERALL_NOTES, bom, W_, H_, L_, TOTAL_G
    P.sort(key=_order)
    P[:] = [q for sh in dict.fromkeys(p['sheet'] for p in P) for q in _with_fasteners([p for p in P if p['sheet'] == sh])]
    body = [p for p in P if not p.get('fastener')]; screws = len(P) - len(body); frame = sum(p['id'] not in NOT_FRAME for p in body)
    bom = Counter(p['id'] for p in P); spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
    assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['frame-main-pcb'] >= 2
    TOTAL_G = sum(part_mass(p) for p in P); CG = [sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3)]
    W_, H_, L_ = (max(p['c'][a] + p['s'][a] / 2 for p in P) - min(p['c'][a] - p['s'][a] / 2 for p in P) for a in range(3))
    R, dx, seat, w, wn = WHEEL[wid]; track = MX + dx
    tip = [math.atan(d / CG[1]) / DEG for d in (track - abs(CG[0]), AZ + CG[2], AZ - CG[2])]
    scrub = 0.8 * TOTAL_G / 1000 * 2 * AZ / (8 * track) * R / 10
    low = min(p['c'][1] - p['s'][1] / 2 for p in body if not p['id'].startswith('wheel'))
    rules = [
        ('0장 기본 차체', '메인 프레임 2장 + 중프레임 이음 (0.7 A)', True), ('1.1 CPU', 'CPU 보드 1개', True),
        ('2.5 · 2.6 바퀴', '바퀴 넷 모두 DC 모터 축에 바로. 왼쪽 둘과 오른쪽 둘을 한 포트씩', bom[wid] == 4),
        ('2.8 모터와 서보', f'DC {bom["dc-motor-130-rs"] + bom["dc-motor-400-rs"]}개 · 서보 {bom["servo-digital"]}개', bom['dc-motor-130-rs'] + bom['dc-motor-400-rs'] + bom['servo-digital'] <= 6),
        ('3.1 · 3.2', f'5×13 프레임 {bom["frame-5x13-pcb"]}개 · 경첩 {bom["hinge-3x3"]}개', bom['frame-5x13-pcb'] <= 3), ('7.1 센서', '없음 (기능에 필요하지 않음)', True),
        ('제자리에서 도는 힘', f'모터 하나에 {scrub:.2f} kg·cm (마찰 0.8로 계산)', scrub < 1.5),
        ('넘어지지 않기', f'무게중심 높이 {CG[1]:.0f}, 앞뒤 {-CG[2]:+.0f}. 옆 {tip[0]:.0f}°, 앞 {tip[1]:.0f}°, 뒤 {tip[2]:.0f}°까지 안 넘어짐', min(tip) > 30),
        ('바닥과의 틈', f'{low:.1f} (바퀴 빼고 가장 낮은 곳)', low > 5), ('무게', f'{TOTAL_G:.0f} g (건전지 4개 포함)', True),
    ] + rules
    with_d = dict(wheelR=R, halfTrack=track, pivots=PIVOTS, allowedPairs=[['dc-motor-130-rs', wid]] + meta.pop('allowedPairs', []), massG=round(TOTAL_G), cg=[round(v, 1) for v in CG], **meta)
    os.makedirs(os.path.join(ROOT, 'src', RID), exist_ok=True)
    J = lambda v: json.dumps(v, ensure_ascii=False)
    with open(os.path.join(ROOT, 'src', RID, 'assembly.js'), 'w', encoding='utf-8') as f:
        f.write(f'// {ROBOT_NAME} 조립 데이터. tools/{RID.replace("-", "_")}_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
        f.write(f'export const SHEETS = {J({k: v[0] for k, v in SHEET_INFO.items() if v[1]})};\nexport const BOM = {J(dict(bom))};\nexport const BOM_TOTAL = {len(P)};\nexport const TRACK = {J(with_d)};\nexport default {J([_pack(p) for p in P])};\n')
    print(f'{ROBOT_NAME} · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame} + 전자 {len(body) - frame} + 체결 {screws} = {len(P)}개 · {TOTAL_G:.0f} g · 무게중심 {[round(v) for v in CG]}')
    print('실패한 항목:', [r for r, _, ok in rules if not ok])
    if not draw: return
    os.makedirs(SHEETS, exist_ok=True)
    STEPS = [(no, t, f'구조 부품 {sum(1 for p in sheet_parts(g) if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sheet_parts(g) if p.get('fastener')))) for no, (t, g) in SHEET_INFO.items() if g]
    OVERALL_NOTES = [f'뼈대 부품 {frame} (전자 포함 {len(body)}) + 체결 {screws} = {len(P)}개', f'약 {TOTAL_G:.0f} g'] + notes
    items = {}
    open(os.path.join(SHEETS, '00.svg'), 'w', encoding='utf-8').write(make_overall())
    for no, (t, g) in SHEET_INFO.items():
        if g:
            svg, items[no] = make_sheet(no); open(os.path.join(SHEETS, f'{no}.svg'), 'w', encoding='utf-8').write(svg)
    o = []; a = o.append; py = f'tools/{RID.replace("-", "_")}_blueprint.py'
    a(f'# {ROBOT_NAME} 설계도면\n\n난이도 1. 1단계 설계서는 `/mnt/project-files/{RID}/1단계_구조설계.md`, 규칙은 [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md).\n\n다시 만들기: `python3 {py}` · 검사: `node tools/check-rules.mjs {RID}` · `node tools/check-overlap.mjs {RID} --sweep`\n')
    a('단위는 mm. x 오른쪽, y 위, 앞 = −z, 원점은 바닥의 차 가운데.\n')
    a('## 1. 만들면서 정한 값\n\n| 항목 | 값과 까닭 |\n|---|---|'); o += [f'| {k} | {v} |' for k, v in changes]
    a(f'\n## 2. 개요\n\n| 항목 | 값 |\n|---|---|\n| 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |\n| 무게 | {TOTAL_G:.0f} g |\n| 바퀴 | {wn} 넷. 앞뒤 축 사이 {2 * AZ:.0f}, 좌우 가운데 사이 {2 * track:.0f} |\n| 가장 빠를 때 | {130 / 60 * 2 * math.pi * R / 1000:.2f} m/s |\n| 부품 수 | 뼈대 {frame} + 전자 {len(body) - frame} + 체결 {screws} = **{len(P)}개** |')
    a('\n## 3. 장면을 움직이는 함수\n'); o += [f'- {v}' for v in funcs]; a(f'- 움직이는 묶음: {" · ".join("`" + k + "`" for k in PIVOTS)}')
    a('\n## 4. 검증\n\n| 항목 | 결과 | 판정 |\n|---|---|---|'); o += [f'| {r} | {v} | {"✔" if ok else "✘"} |' for r, v, ok in rules]
    a('\n## 5. 도면\n'); o += [f'### 도면 {no} · {t}\n\n![도면 {no}](sheets/{no}.svg)\n' for no, (t, g) in SHEET_INFO.items()]
    a('## 6. 포트\n\n| 포트 | 부품 | 역할 |\n|---|---|---|'); o += [f'| {p} | {n} | {r} |' for p, n, r in wiring]
    a('\n## 7. 부품표 (BOM)\n\n| 부품 id | 이름 | 수량 |\n|---|---|---|')
    for pid, n in sorted(bom.items(), key=lambda kv: (kv[0].startswith(('bolt', 'nut')), kv[0])):
        extra = ' (' + ' · '.join(f'{k} mm × {v}' for k, v in sorted(spacers.items())) + ')' if pid == 'support-spacer' else ''
        a(f'| `{pid}` | {NAMES[pid]}{extra} | {n} |')
    a(f'| | **합계** | **{len(P)}** |\n')
    open(os.path.join(OUT, 'BLUEPRINT.md'), 'w', encoding='utf-8').write('\n'.join(o))
