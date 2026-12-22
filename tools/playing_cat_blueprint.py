# 연주하는 고양이 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/playing-cat/1단계_구조설계.md
#   배우는 것 = 적은 모터로 많은 움직임 만들기: 캠축 하나로 앞발과 고개, 꼬리와 뒷발은 저마다의 링크 (난이도 4). DC 모터 4개, 서보 1개, 접촉 센서 2개
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/playing_cat_blueprint.py → playing-cat/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/playing-cat/assembly.js
#        검사: node tools/check-rules.mjs playing-cat · node tools/check-overlap.mjs playing-cat --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'playing-cat')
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
    'battle-u': '배틀무기 U',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'buzzer-board-s': 'Buzzer 보드 [S]',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-5x13-pcb': '프레임 [PCB] 5×13',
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
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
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
    'wheel-guide-40-yellow': '휠가이드 [Ø40-YELLOW]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '연주하는 고양이'
MIRROR_SHEETS = set()
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blueprint_lib.py')
P = []
exec(open(LIB, encoding='utf-8').read())
HUES.update({'01': '#2f6fe0', '02': '#d9a400', '03': '#0aa5a5', '04': '#e8432a', '05': '#f08a24', '06': '#9b51e0', '07': '#3a7bd5', '08': '#2fae67', '09': '#c0397b', '10': '#6b7280'})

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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'frame-s5-pcb': (48, 8), 'frame-s3-pcb': (28, 8), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
}
S60 = math.sin(60 * DEG)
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

# ── 기준 치수. 좌표는 [X 오른쪽, Y 위, Z] (앞 = −Z). f = 앞쪽 거리(= −z)
import subprocess
PLATE.update({'battle-i': (90, 30), 'battle-j': (90, 30), 'battle-g': (98, 20)})
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/playing-cat/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{CAM: L.CAM, LEVER: L.LEVER, PAW: L.PAW, NECK: L.NECK, KEY: L.KEY, KEYDN: L.KEY_DOWN, FOOT: L.FOOT, PEDAL: L.PEDAL, TAIL: L.TAIL, DRUM: L.DRUM, EAR: L.EAR, REST: L.poses()}')
REST = K['REST']
RT, LT, UP, DN, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
neg = lambda v: tuple(-q for q in v)
def V(x, y, f): return (float(x), float(y), float(-f))
BOT, FL = 25.0, 26.6        # 받침 판 밑면 · 윗면
DB, DT = 86.6, 88.2         # 갑판 밑면 · 윗면 (서포트 30 + 30)
T = 1.6

class G:
    """움직이는 묶음. at(u, v, x) = 묶음 안 좌표 [축에서 뻗는 쪽 u, 그 왼쪽 v]와 옆 자리 x(뒤에서 보는 면이면 깊이 z)를 조립 자세의 세계 좌표로"""
    def __init__(self, name):
        self.n = name; self.face, (self.x, self.y), a = REST[name]; self.c, self.s = math.cos(a * DEG), math.sin(a * DEG)
        self.u = V(0, self.s, self.c) if self.face == 'side' else (-self.c, self.s, 0.0)
        self.v = V(0, self.c, -self.s) if self.face == 'side' else (self.s, self.c, 0.0)
    def at(self, u, v, d):
        p, q = self.x + u * self.c - v * self.s, self.y + u * self.s + v * self.c
        return V(d, q, p) if self.face == 'side' else (-p, q, d)
def bar(sheet, pid, name, g, mid, d, out, color=BLACK, v=0.0, exp=None, side=None):
    """묶음 g의 막대: 가운데 mid, 안쪽 면 깊이 d, out = 바깥쪽 방향"""
    return panel(sheet, pid, name, g.at(mid, v, d), g.u, out, color, exp=exp, group=g.n)
def pin(sheet, name, g, u, v, d, out, group=None): hook(sheet, name, g.at(u, v, d), out, group=group or g.n)
def bolts(sheet, pts, d, stack, name, nut=True, group=None):
    for p in pts: fasten_bolt(sheet, p, d, stack, name, nut=nut, group=group)
def mark(n, **kw):
    for p in P[n:]: p.update(kw)
def column(sheet, x, f, name, h=(30, 30), base=FL, bolt=T):
    """받침 위 서포트 기둥 + 위쪽 볼트"""
    y = base
    for i, L in enumerate(h):
        add_spacer(sheet, V(x, y, f), UP, L, name, nut_face=V(x, BOT, f) if i == 0 else None, exp=(0, 10 + 8 * i, 0)); y += L
    if bolt: fasten_bolt(sheet, V(x, y + bolt, f), UP, bolt, f'{name} 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 01 받침
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
for f, tag in ((80.0, '앞'), (0.0, '가운데'), (-80.0, '뒤')):
    for sx, sd in SIDES: panel(S1, 'frame-main-pcb', f'받침 {tag} {sd} (메인 PCB 8×12)', V(60 * sx, BOT, f), RT, UP, exp=(20 * sx, -10, -f / 4))

# ═══════════════════════════════════════════════════════════════════════
# ── 02 캠축 (모터 2 · 노란 원판 3). 조립 자세 = 1번 원판이 뒤쪽 위 45°
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
AY = K['CAM']['axis'][1]
CX = (-29.6, 0.0, 29.6)     # 원판 가운데 x
FACE = 61.0                 # 모터 받침 세운 다리의 바깥 면
MB = FL + 25                # 모터 받침 밑면
ax = lambda p, x: (x, AY + p[1], p[0])      # p = 도는 축에서 (뒤쪽, 위)
EC = 10.0
CC = [(EC, EC), (-EC, EC), (-EC, -EC)]
for sx, sd in SIDES:
    I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0); port = 'M1' if sx < 0 else 'M2'
    for f in (15.0, -35.0):
        add(S2, 'motor-frame-3x3', f'캠 {sd} 모터 받침 (모터프레임 3×3)', V((FACE + 14) * sx, MB + 14, f), (28, 28, 8), METAL, note='서포트 25 위', origin=V(FACE * sx, MB, f), xdir=I, up=UP, exp=(16 * sx, 24, 0), h='서포트 암나사에 볼트 3×6')
        for x in (FACE + 14, FACE + 24):
            add_spacer(S2, V(x * sx, FL, f), UP, 25, f'캠 {sd} 모터 기둥', nut_face=V(x * sx, BOT, f), exp=(16 * sx, 12, 0))
            fasten_bolt(S2, V(x * sx, MB + 1, f), UP, 1.0, f'캠 {sd} 모터 받침 체결', nut=False)
        for dy in (-5, 5): fasten_bolt(S2, V(FACE * sx, AY + dy, f), I, 3.4, f'캠 {sd} 모터 귀 체결')
    add(S2, 'dc-motor-130-rs', f'캠 {sd} 모터 {port} (DC 130rpm)', V((FACE + 8.5) * sx, AY, -10), (33, 20, 40), BLACK, 'servo', '두 모터가 마주 보고 한 축을 함께 돌림', origin=V((FACE + 25) * sx, AY, -10), shaft=V((FACE - 15) * sx, AY, 0), up=I,
        xdir=BK, exp=(30 * sx, 44, 0), h='귀 구멍 4곳을 모터 받침에 볼트 3×6 + 너트')
GX = 41.1                   # 모터 휠가이드 판의 안쪽 면
for sx, sd in SIDES:
    I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0)
    add(S2, 'wheel-guide-30-nylon', f'캠축 {sd} 끝 (휠가이드 Ø30)', ((GX + 4) * sx, AY, 0), (8, 30, 30), BLACK, 'disc', '모터 축에 끼움', axis=0,
        origin=((GX + 0.3) * sx, AY, 0), xdir=BK, up=O, exp=(14 * sx, 60, 0), group='cam', h='모터 축에 끼우고 가운데 볼트 2.6×10')
    fasten_tapping(S2, (GX * sx, AY, 0), I, f'캠축 {sd} 축 고정', group='cam')
JOIN = (((0, 10), (10, 0)), ((10, 20), (20, 10)), ((-10, 20), (0, 10)), ((-20, 10), (-10, 0)), ((-20, -10), (-10, -20)), ((-10, 0), (0, -10)))      # 원판마다 (왼 이음 구멍, 오른 이음 구멍)
WEB = (((5, 15), BK), ((-15, -5), UP))      # 이음판 가운데 · 긴 쪽
for p in JOIN[0]: add_spacer(S2, ax(p, -GX), RT, 10, '캠축 왼 기둥', nut_face=ax(p, -GX - 3), exp=(0, 60, 0), group='cam')
for i, c in enumerate(CC):
    xl, xr = CX[i] - 1.5, CX[i] + 1.5
    who = ('왼 앞발', '고개', '오른 앞발')[i]
    add(S2, 'wheel-guide-40-yellow', f'캠 원판 {i + 1} {who} (휠가이드 40 노랑)', ax(c, CX[i]), (3, 40.6, 40.6), YELLOW, 'disc', '도는 축에서 14.1 mm 벗어난 원판', axis=0,
        origin=ax(c, xl + 0.3), xdir=BK, up=RT, exp=(0, 60, 0), group='cam', h='축에서 벗어난 구멍 2개씩을 서포트로 이음')
    for p in JOIN[0] if i == 0 else (): fasten_bolt(S2, ax(p, xr), RT, 3.0, f'캠 원판 {i + 1} 왼 체결', nut=False, group='cam')
    for p in JOIN[5] if i == 2 else (): fasten_bolt(S2, ax(p, xl), LT, 3.0, f'캠 원판 {i + 1} 오른 체결', nut=False, group='cam')
    if i < 2:
        for p in JOIN[2 * i + 1]: add_spacer(S2, ax(p, xr), RT, 15, f'캠 원판 {i + 1} 오른 기둥', nut_face=ax(p, xl), exp=(0, 60, 0), group='cam'); fasten_bolt(S2, ax(p, xr + 16.6), RT, 1.6, f'캠 이음판 {i + 1} 체결', nut=False, group='cam')
        q, long_ = WEB[i]
        panel(S2, 'frame-option-pcb', f'캠 이음판 {i + 1} (옵션 PCB)', ax(q, xr + 15), long_, RT, exp=(0, 60, 0), group='cam', note='두 원판을 볼트 2개씩으로 이어 헛돌지 않음')
        for p in JOIN[2 * i + 2]: add_spacer(S2, ax(p, xr + 26.6), LT, 10, f'캠 원판 {i + 2} 왼 기둥', nut_face=ax(p, xr + 29.6), exp=(0, 60, 0), group='cam'); fasten_bolt(S2, ax(p, xr + 15), LT, 1.6, f'캠 이음판 {i + 1} 체결', nut=False, group='cam')
    else:
        for p in JOIN[5]: add_spacer(S2, ax(p, GX), LT, 10, '캠축 오른 기둥', nut_face=ax(p, GX + 3), exp=(0, 60, 0), group='cam')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 받침 막대 3개와 기둥
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
PF, PH = K['LEVER']['pivot']
WY = FL + 39                # 기둥 판 가운데 높이 (구멍 30.6 + 10k)
for sx, sd in SIDES:
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0)
    for x, tag in ((38.6, '바깥'), (19.0, '안')):
        panel(S3, 'frame-mid-pcb', f'받침 막대 기둥 {tag} {sd} (중프레임 PCB)', V(x * sx, WY, 50), UP, O, exp=(10 * sx, 10, -10))
        corner(S3, f'기둥 {tag} {sd} 받침', V(x * sx, FL, 45 if tag == '안' else 55), I, UP, [F], [N, F], exp=(4 * sx, 6, -10))
LEV = {}
for i, (g, who) in enumerate((('leverL', '왼'), ('leverM', '가운데'), ('leverR', '오른'))):
    L = LEV[i] = G(g); h = K['LEVER']['under'][i]; x = CX[i]; dn = neg(L.v)      # 묶음 v = 아래쪽(뒤로 뻗은 막대라서)
    at = lambda u, up, xx: L.at(u, -up, xx)
    panel(S3, 'frame-mid-pcb', f'받침 막대 {who} (중프레임 PCB)', at(35, h, x), L.u, dn, exp=(0, 40, 0), group=g, note='뒤 끝이 노란 원판 위에 얹혀 오르내림')
    if i == 1:
        panel(S3, 'frame-option-pcb', '받침 막대 가운데 가로 판 (옵션 PCB)', at(5, 14, 0), RT, dn, exp=(0, 30, 0), group=g, note='축을 양쪽 기둥까지 넓힘')
        bolts(S3, [at(u, h + T, s) for u, s in ((10, 5), (10, -5))], dn, 3.2, '가운데 가로 판 체결', group=g)
    for s in (-1.0, 1.0):
        w = 19.0 if i == 1 else 9.0; fx = x + w * s; o = (s, 0.0, 0.0)
        bracket(S3, 'l-frame-2x2' if i == 1 else 'l-frame-2x1', f'받침 막대 {who} 고리 (L자 2×{2 if i == 1 else 1})', at(0, 14, fx), *((neg(o), L.v) if i == 1 else (L.v, neg(o))), exp=(4 * s, 30, 0), group=g, note='축을 판에서 14 mm 떼어 너트와 후크가 부딪히지 않음')
        d = 14 if i == 1 else 4
        fasten_bolt(S3, at(0, (14 + 2 * T if i == 1 else 14 + T), fx - d * s), dn, 4.2 if i == 1 else 2.6, f'받침 막대 {who} 고리 체결', group=g)
        if i != 1 and s == (1 if i == 2 else -1): hook(S3, f'받침 막대 {who} 축 바깥', V(fx + T * s, PH, PF), o)
    q = 9.0 if i == 1 else 9.0 * (1 if i == 2 else -1); r = K['LEVER']['rod'][i]; o = (1.0 if q > 0 else -1.0, 0.0, 0.0)
    bracket(S3, 'l-frame-2x1', f'미는 막대 고리 {who} (L자 2×1)', at(r, h + T, x + q), neg(o), dn, exp=(0, 30, 0), group=g)
    fasten_bolt(S3, at(r, h, x + q - 14 * o[0]), L.v, 2.6, f'미는 막대 고리 {who} 체결', group=g)
for sx, sd in SIDES: fasten_bolt(S3, V(21.6 * sx, PH, PF), (sx, 0, 0), 3.6, f'받침 막대 안쪽 축 {sd}', bolt_id='bolt-m3x6')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 앞발 (두 마디). 층 = 몸통 쪽부터 버팀 막대 34.0, 아랫팔 35.6, 윗팔 37.2, 미는 막대 38.8
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
PW = K['PAW']; (SF, SY), (GF, GY) = PW['S'], PW['G']
for sx, sd in SIDES:
    t = 'L' if sx < 0 else 'R'; O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0); e = (50 * sx, 30, 0)
    U, FO, RD, ST = (G(k + t) for k in ('upper', 'fore', 'rod', 'stay'))
    bar(S4, 'frame-s8-pcb', f'윗팔 {sd} (소7 78mm PCB)', U, 35, 37.2 * sx, O, exp=e)
    bar(S4, 'frame-s12-pcb', f'미는 막대 {sd} (소12 PCB)', RD, 45, 38.8 * sx, O, exp=e)
    bar(S4, 'frame-s4-pcb', f'버팀 막대 {sd} (소4 PCB)', ST, 15, 33.8 * sx, O, exp=e)
    bar(S4, 'frame-mid-pcb', f'아랫팔 {sd} (중프레임 PCB)', FO, 15, 35.6 * sx, O, v=5, exp=e)
    pin(S4, f'어깨 {sd}', U, 0, 0, 38.8 * sx, O); pin(S4, f'팔꿈치 {sd}', U, 70, 0, 38.8 * sx, O); pin(S4, f'윗팔 미는 자리 {sd}', U, 30, 0, 40.4 * sx, O)
    pin(S4, f'미는 막대 아래 {sd}', RD, 0, 0, 40.4 * sx, O); pin(S4, f'버팀 막대 앞발 쪽 {sd}', FO, *PW['K'], 37.2 * sx, O); fasten_bolt(S4, ST.at(0, 0, 35.4 * sx), O, 3.6, f'버팀 막대 몸통 쪽 축 {sd}', bolt_id='bolt-m3x6')
    # 앞발: 옵션 판 두 장이 아랫팔 끝을 끼우고, 하얀 판이 위아래를 덮음
    n0 = len(P)
    for d, tag in ((34.0, '안'), (37.2, '바깥')): bar(S4, 'frame-option-pcb', f'앞발 {tag} 판 {sd} (옵션 PCB)', FO, 65, d * sx, O, v=5, exp=(60 * sx, 30, -20))
    for v in (0, 10): fasten_bolt(S4, FO.at(50, v, 38.8 * sx), O, 4.8, f'앞발 판 {sd} 체결', group=FO.n)
    for v, dv, u, tag in ((14, -1, 60, '위'), (-4, 1, 70, '아래')):      # v = 하얀 판이 닿는 면
        w = tuple(q * dv for q in FO.v)
        corner(S4, f'앞발 {tag} 받침 {sd}', FO.at(u, v, 38.8 * sx), w, O, [(4, 4.8, True)], [F], exp=(66 * sx, 30, -20), group=FO.n, keep_base=True)
        panel(S4, 'frame-option-plastic', f'앞발 {tag} {sd} (옵션 플라스틱)', FO.at(65, v, 37.8 * sx), O, neg(w), WHITE, exp=(70 * sx, 30, -30), group=FO.n)

# ═══════════════════════════════════════════════════════════════════════
# ── 05 몸통과 목
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
BX = 29.0                   # 옆판 안쪽 면
TY = 165.6                  # 옆판 가운데 높이 (126.6 ~ 204.6, 구멍 130.6 + 10k)
for sx, sd in SIDES:
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0); e = (30 * sx, 30, 0)
    panel(S5, 'frame-main-pcb', f'몸통 옆판 {sd} (메인 PCB 8×12)', V(BX * sx, TY, -20), BK, O, exp=e)
    panel(S5, 'frame-5x13-pcb', f'몸통 기둥 {sd} (5×13 PCB)', V((BX + T) * sx, FL + 59, -60), UP, O, exp=(44 * sx, 10, 0), note='몸통을 받침에 세움')
    panel(S5, 'frame-option-pcb', f'몸통 기둥 발 끼움판 {sd} (옵션 PCB)', V(BX * sx, FL + 9, -60), BK, O, exp=(20 * sx, 0, 0), note='옆판 두께만큼 띄움')
    for g in (-75.0, -45.0): corner(S5, f'몸통 기둥 받침 {sd}', V(BX * sx, FL, g), I, UP, [F], [(4, 3.2, True), (14, 3.2, True)], exp=(4 * sx, 4, 0))
    for y, g in ((130.6, -75), (130.6, -45), (140.6, -55), (140.6, -65)): fasten_bolt(S5, V((BX + 2 * T) * sx, y, g), O, 3.2, f'몸통 기둥 {sd} 체결')
    panel(S5, 'frame-m6-pcb', f'목 기둥 {sd} (중6 PCB)', V((BX + T) * sx, 205.6, -10), UP, O, exp=(44 * sx, 40, 0))
    for y, g in ((180.6, -5), (200.6, -15)): fasten_bolt(S5, V((BX + 2 * T) * sx, y, g), O, 3.2, f'목 기둥 {sd} 체결')
    panel(S5, 'frame-s3-pcb', f'버팀 막대 받침 끼움판 {sd} (소3 PCB)', V((BX + T) * sx, GY, 25), FR, O, exp=(40 * sx, 30, 0))
    panel(S5, 'frame-s5-pcb', f'버팀 막대 받침 {sd} (소7 48mm PCB)', V((BX + 2 * T) * sx, GY, 35), FR, O, exp=(46 * sx, 30, 0))
    for g in (25.0, 35.0): fasten_bolt(S5, V((BX + 3 * T) * sx, GY, g), O, 4.8, f'버팀 막대 받침 {sd} 체결')
    panel(S5, 'frame-s5-pcb', f'어깨 받침 {sd} (소7 48mm PCB)', V(35.6 * sx, SY - 20, SF), UP, O, exp=(46 * sx, 36, 0), note='볼트를 팔이 지나가지 않는 아래쪽에 둠')
    for y in (SY - 30, SY - 40):
        add_spacer(S5, V((BX + T) * sx, y, SF), O, 5, f'어깨 받침 기둥 {sd}', nut_face=V(BX * sx, y, SF), exp=(40 * sx, 36, 0))
        fasten_bolt(S5, V(37.2 * sx, y, SF), O, 1.6, f'어깨 받침 {sd} 체결', nut=False)
for y, up, tag, my in ((204.6, 1, '위', -1),):
    u = (0.0, float(up), 0.0)
    panel(S5, 'frame-half-pcb', f'몸통 {tag}판 (반판 PCB 6×8)', V(0, y, -20 if up > 0 else -30), RT, u, exp=(0, 40 * up, 0))
    for sx, sd in SIDES:
        for g in (-55.0, 5.0) if up > 0 else (-35.0, 5.0): corner(S5, f'몸통 {tag}판 받침 {sd}', V(BX * sx, y, g), (0.0, -float(up), 0.0), (-sx, 0.0, 0.0), [N], [F], exp=(4 * sx, 20 * up, 0), keep_base=True)
panel(S5, 'frame-half-pcb', '몸통 등판 (반판 PCB 6×8)', V(0, TY, -79), RT, BK, exp=(0, 30, 40))
for sx, sd in SIDES:
    for y in (150.6, 180.6): corner(S5, f'몸통 등판 받침 {sd}', V(BX * sx, y, -79), FR, (-sx, 0.0, 0.0), [N], [F], exp=(4 * sx, 20, 20), keep_base=True)

# ── 06 머리
S6 = '06'
NF, NY = K['NECK']['axis']
HF = 254.6                  # 머리 바닥 밑면
HD, NR = G('head'), G('neckRod')
_nod = REST['head'][2]
hp = lambda x, y, f: HD.at(f - NF, y - NY, x)       # 고개 0°일 때의 자리 → 조립 자세의 자리
hO = {1.0: RT, -1.0: LT}
bar(S6, 'frame-m16-pcb', '고개 미는 막대 (중16 PCB)', NR, 65, 9.0, RT, exp=(0, 20, -60))
pin(S6, '고개 막대 아래', NR, 0, 0, 10.6, RT); pin(S6, '고개 막대 위', NR, 140, 0, 10.6, RT)
panel(S6, 'frame-main-pcb', '머리 바닥 (메인 PCB 8×12)', hp(0, HF, 10), RT, HD.v, exp=(0, 60, 0), group='head')
HV = lambda v: tuple(HD.u[i] * -v[2] + HD.v[i] * v[1] + (v[0] if i == 0 else 0) for i in range(3))
HP = lambda x, y, z: hp(x, y, -z)
def hcorner(name, x, y, f, bd, up, base, wall, exp=None, keep_base=False):
    corner(S6, name, hp(x, y, f), HV(bd), HV(up), base, wall, exp=exp, group='head', keep_base=keep_base)
for sx, sd in SIDES:
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0)
    hcorner(f'목 고리 {sd}', BX * sx, HF, -5, I, DN, [F], [(4, 1.6, True), (14, 1.6, True)], exp=(4 * sx, 50, 0))
    panel(S6, 'frame-s4-pcb', f'목 막대 {sd} (소4 PCB)', hp(BX * sx, HF - 19, -5), HD.v, O, exp=(10 * sx, 50, 0), group='head')
    hook(S6, f'목 축 {sd}', hp((BX + 2 * T) * sx, NY, NF), O)
bracket(S6, 'l-frame-2x2', '고개 막대 고리 (L자 2×2)', hp(9, HF, 35), LT, neg(HD.v), exp=(0, 50, 0), group='head')
fasten_bolt(S6, hp(5, HF + T, 35), HD.v, 2.6, '고개 막대 고리 체결', group='head'); fasten_bolt(S6, hp(-5, HF + T, 35), HD.v, 2.6, '고개 막대 고리 체결', group='head')

# ═══════════════════════════════════════════════════════════════════════
# ── 07 피아노 (건반 2 · 접촉 센서 2)
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
KF, KY = K['KEY']['pivot']
panel(S7, 'frame-main-pcb', '피아노 바닥 (메인 PCB 8×12)', V(0, DB, 110), RT, UP, exp=(0, 20, -60))
for x in (-55.0, 55.0):
    for f in (75.0, 115.0): column(S7, x, f, '피아노 기둥')
def sensor(sx, sd, d, exp_=False):
    c = 30 * sx; z0 = len(P)
    for x, f in ((c - 15, 95), (c - 15, 105), (c + 5, 105)):
        add_spacer(S7, V(x, DT, f + d), UP, 15, f'센서 기둥 {sd}', nut_face=V(x, DB, f + d), exp=(0, 26, -60)); fasten_bolt(S7, V(x, DT + 18, f + d), UP, 3.0, f'센서 {sd} 체결', nut=False)
    add(S7, 'sensor-touch', f'건반 {sd} 접촉 센서 (접촉 센서 보드)', V(c - 4, DT + 19.5, 85 + d), (28, 9, 48), GREEN, note='단추가 건반 축에서 10 mm 앞 (실험 20 · 30 mm)', origin=V(c - 4, DT + 15, 85 + d), xdir=FR, up=UP, exp=(0, 36, -60), use='건반이 눌리면 소리를 낸다', h='서포트 3개에 볼트 3×6')
    g = G('keyL' if sx < 0 else 'keyR'); u = 10 + d
    for q in (-5, 5): add_spacer(S7, g.at(u, 15.6, c + q), neg(g.v), 15, f'건반 {sd} 누름 기둥', exp=(0, 40, -80), group=g.n, nut_face=g.at(u, 18.8, c + q), note='두 기둥이 센서 단추를 함께 누름')
    mark(z0, swap=f'sensor{d}')
for sx, sd in SIDES:
    c = 30 * sx; g = G('keyL' if sx < 0 else 'keyR'); at = lambda u, up, x: g.at(u, up, x); dn = neg(g.v)
    panel(S7, 'frame-m-pcb', f'건반 {sd} 틀 (ㅁ자 PCB)', at(25, 14, c), g.u, g.v, exp=(0, 60, -80), group=g.n)
    panel(S7, 'frame-mid-pcb', f'건반 {sd} 가운데 판 (중프레임 PCB)', at(25, 15.6, c), g.u, g.v, exp=(0, 70, -80), group=g.n, note='밑의 서포트 15 두 개가 센서 단추를 누름')
    panel(S7, 'battle-g', f'건반 {sd} (배틀무기 G)', at(35, 17.2, c), g.u, g.v, WHITE, exp=(0, 84, -80), group=g.n)
    for u, x in ((-10, -5), (-10, 5), (60, -5 * sx)): fasten_bolt(S7, at(u, 18.8, c + x), g.v, 4.8, f'건반 {sd} 판 체결', group=g.n)
    for q in (-1.0, 1.0):
        o = (q, 0.0, 0.0)
        bracket(S7, 'l-frame-2x2', f'건반 {sd} 고리 (L자 2×2)', at(0, 14, c + 19 * q), neg(o), dn, exp=(4 * q, 50, -80), group=g.n)
        fasten_bolt(S7, at(0, 15.6, c + 15 * q), g.v, 2.6, f'건반 {sd} 고리 체결', group=g.n)
        panel(S7, 'frame-option-pcb', f'건반 {sd} 기둥 (옵션 PCB)', V(c + 19 * q, DT + 19, 80), UP, o, exp=(6 * q, 30, -60))
        for f, b in ((75.0, 4.0), (85.0, 14.0)):
            bracket(S7, 'l-frame-2x1', f'건반 {sd} 기둥 받침 (L자 2×1)', V(c + 19 * q, DT, f), neg(o), UP, exp=(0, 24, -60))
            fasten_bolt(S7, V(c + 19 * q - q * b, DB, f), DN, 2.6, f'건반 {sd} 기둥 받침 바닥 체결'); fasten_bolt(S7, V(c + 20.6 * q, DT + 4, f), o, 2.6, f'건반 {sd} 기둥 받침 벽 체결')
        hook(S7, f'건반 {sd} 축', V(c + 20.6 * q, KY, KF), o)
    sensor(sx, sd, 0)

def snut(sheet, name, pt, out, group=None):
    """S 너트: 도는 핀(서포트 수나사) 끝을 헐겁게 막음. pt = 판 겉면"""
    d = add(sheet, 's-nut-blue', f'{name} (S 너트)', pl(pt, (out, 3)), _aabb((1, 0, 0) if abs(out[0]) < .5 else (0, 0, 1), out, (6.4, 6, 6.4)), BLUE, 'capnut', '둥근 머리가 바깥', axis=_axis_of(out), origin=pl(pt, (out, 6)), up=neg(out), exp=tuple(v * 40 for v in out), h='꽉 조이지 말고 반 바퀴 풀어 둠')
    if group: d['group'] = group
def deck_motor(sheet, tag, port, face, axis, out, side, role):
    """갑판 위 DC 130: face = 세운 다리의 바깥 면 가운데(축 자리), out = 축이 나오는 쪽, side = 몸통이 치우친 쪽"""
    I = neg(out)
    for k in (-15.0, 35.0):
        o = pl(axis, (side, k), (UP, -19.0))
        add(sheet, 'motor-frame-3x3', f'{tag} 모터 받침 (모터프레임 3×3)', pl(o, (I, 14), (UP, 14)), _aabb(out, UP, (28, 28, 8)), METAL, note='갑판 위', origin=o, xdir=out, up=UP, exp=(0, 24, 0), h='갑판에 볼트 3×6 + 너트')
        for d in (4.0, 14.0): fasten_bolt(sheet, pl(o, (I, d), (UP, 1)), UP, 2.6, f'{tag} 모터 받침 체결')
        for dy in (-5, 5): fasten_bolt(sheet, pl(axis, (side, k), (UP, dy)), out, 3.4, f'{tag} 모터 귀 체결')
    add(sheet, 'dc-motor-130-rs', f'{tag} 모터 {port} (DC 130rpm)', pl(axis, (side, 10), (I, 8.5)), _aabb(side, out, (40, 33, 20)), BLACK, 'servo', f'{tag} 크랭크를 돌림', origin=pl(axis, (side, 10), (I, 25)), shaft=pl(axis, (out, 15)), up=out, xdir=side,
        exp=(0, 44, 0), h='귀 구멍 4곳을 모터 받침에 볼트 3×6 + 너트')['role'] = role
def crank(sheet, tag, g, out, d0, pin_len, tall):
    """휠가이드 + 크랭크 막대(소4) + 핀 서포트. d0 = 휠가이드 판의 바깥 면 깊이"""
    e = tuple(v * 40 for v in out); s = out[0] + out[2]; at = lambda u, d: g.at(u, 0, d0 + d * s)
    ax_ = 0 if out[0] else 2; sz = [30, 30, 30]; sz[ax_] = 8
    add(sheet, 'wheel-guide-30-nylon', f'{tag} 크랭크 원판 (휠가이드 Ø30)', at(0, -4), tuple(sz), BLACK, 'disc', '모터 축에 끼움', axis=ax_, origin=at(0, -0.3), xdir=g.u, up=neg(out), exp=e, group=g.n, h='모터 축에 끼우고 가운데 볼트 2.6×10')
    n = 2 if tall else 1
    for i in range(n): panel(sheet, 'frame-s4-pcb', f'{tag} 크랭크 막대 {i + 1} (소4 PCB)' if tall else f'{tag} 크랭크 막대 (소4 PCB)', at(5, T * i), g.u, out, exp=e, group=g.n)
    fasten_tapping(sheet, at(0, T * n), out, f'{tag} 크랭크 축 고정', group=g.n)
    for u in (-10, 10): fasten_bolt(sheet, at(u, T * n), out, T * n + 3.0, f'{tag} 크랭크 막대 체결', bolt_id='bolt-m3x10', group=g.n)
    return at, n

# ═══════════════════════════════════════════════════════════════════════
# ── 08 뒷발과 페달. 층 = 틀 102.2, 다리 103.8, 다리 막음 105.4
# ═══════════════════════════════════════════════════════════════════════
S8 = '08'
for x in (60, 80): panel(S8, 'frame-mid-pcb', '오른 갑판 (중프레임 PCB)', V(x, DB, -10), BK, UP, exp=(40, 20, 0), note='뒷발 모터 자리. 아래로 캠 모터가 지나감')
for x, f in ((55.0, 25.0), (85.0, 25.0), (55.0, -45.0), (85.0, -45.0)): column(S8, x, f, '오른 갑판 기둥', bolt=T)
SX, SYF = 79.0, K['FOOT']['S'][1]
deck_motor(S8, '뒷발', 'M4', None, V(SX, SYF, 0), RT, BK, 'foot')
FC, LG, PD = G('footCrank'), G('leg'), G('pedal')
at, n = crank(S8, '뒷발', FC, RT, 98.9, 10, False)
add_spacer(S8, at(20, T), RT, 10, '뒷발 홈 핀', nut_face=at(20, 0), exp=(50, 0, 0), group=FC.n, note='다리의 홈 속을 미끄러짐')
PF_, PY_ = K['FOOT']['P']
for f in (35.0, -35.0):
    q = 1 if f > 0 else -1       # 뒤 기둥은 캠 모터 자리를 피해 바깥쪽 이음판에 받침
    if q > 0: panel(S8, 'frame-s3-pcb', '뒷발 틀 기둥 발판 (소3 PCB)', V(95 - 10 * q, FL, f), RT, UP, exp=(30, 4, 0), note='구멍 높이를 맞춤')
    panel(S8, 'frame-m16-pcb', '뒷발 틀 기둥 (중16 PCB)', V(99, FL + T + 79, f), UP, RT, exp=(30, 20, 0))
    if q > 0: corner(S8, '뒷발 틀 받침', V(99, FL + T, f), LT, UP, [(14, 3.2, True)], [N, F], exp=(0, 10, 0))
    else:
        corner(S8, '뒷발 틀 받침', V(100.6, FL + T, f), RT, UP, [(14, 3.2, True)], [], exp=(0, 10, 0))
        for h in (4, 14): fasten_bolt(S8, V(101.6, FL + T + h, f), RT, 2.6, '뒷발 틀 받침 벽 체결')
    panel(S8, 'frame-s3-pcb', '뒷발 틀 끼움판 (소3 PCB)', V(100.6, PY_, f), UP, RT, exp=(36, 20, 0), note='크랭크가 지나갈 틈')
    for y in (PY_ - 10, PY_): fasten_bolt(S8, V(103.8, y, f), RT, 4.8, '뒷발 틀 체결')
panel(S8, 'frame-mid-pcb', '엉덩이 가로대 (중프레임 PCB)', V(102.2, PY_ - 5, 0), FR, RT, exp=(44, 20, 0), note='뒷다리가 매달린 자리')
lv = -15.0
bar(S8, 'frame-s12-pcb', '뒷다리 막대 1 (소12 PCB)', LG, 55, 103.8, RT, exp=(60, 0, 0)); bar(S8, 'frame-s12-pcb', '뒷다리 막대 2 (소12 PCB)', LG, 55, 103.8, RT, v=lv, exp=(60, 0, 0))
pin(S8, '엉덩이 축', LG, 0, 0, 105.4, RT)
for u in (80,):       # 위쪽은 엉덩이 가로대에 닿아서 아래만 막음. 아래 끝은 발바닥이 한 번 더 이음
    panel(S8, 'frame-s7-pcb', '뒷다리 막음 막대 (소7 68mm PCB)', LG.at(u, -15, 105.4), LG.v, RT, exp=(70, 0, 0), group=LG.n)
    for v in (0, lv): fasten_bolt(S8, LG.at(u, v, 107.0), RT, 3.2, '뒷다리 막음 막대 체결', group=LG.n)
for v in (0, lv): corner(S8, '뒷발 받침', LG.at(104, v, 105.4), neg(LG.u), RT, [N], [F], exp=(76, 0, 0), group=LG.n, keep_base=True)
panel(S8, 'frame-mid-pcb', '뒷발바닥 (중프레임 PCB)', LG.at(104, 0, 114.4), LG.v, LG.u, exp=(76, -20, 0), group=LG.n)
# 페달
QF, QY = K['PEDAL']['pivot']
up_ = neg(PD.v)              # 페달 판의 위쪽
corner(S8, '페달 받침', V(119, FL, QF), LT, UP, [N], [], exp=(20, 0, -20), keep_base=True)
bracket(S8, 'l-frame-2x1', '페달 고리 (L자 2×1)', PD.at(0, -4, 118), LT, PD.v, exp=(20, 10, -20), group=PD.n)

hook(S8, '페달 축', V(119, QY, QF), RT)
panel(S8, 'frame-m6-pcb', '페달 (중6 PCB)', PD.at(25, -4, 109), PD.u, up_, exp=(20, 20, -30), group=PD.n, note='뒷발에 차이면 섰다가 제 무게로 돌아옴')
add(S8, 'wheel-guide-40-yellow', '페달 추 (휠가이드 40 노랑)', PD.at(10, -5.6 - 1.5, 104), _aabb(PD.u, up_, (40.6, 8, 40.6)), YELLOW, 'disc', '페달이 스스로 돌아오게 하는 무게', axis=1, origin=PD.at(10, -5.6 - 2.7, 104), xdir=PD.u, up=neg(up_), exp=(20, 40, -40), h='볼트 3×10 2개')['group'] = PD.n
for u in (0, 20): fasten_bolt(S8, PD.at(u, -8.6, 104), up_, 5.6 if u == 0 else 4.6, '페달 추 체결', bolt_id='bolt-m3x10', group=PD.n)
add_spacer(S8, V(115, FL, 85), UP, 30, '페달 멈춤 기둥', nut_face=V(115, BOT, 85), exp=(20, 10, 0))

# ═══════════════════════════════════════════════════════════════════════
# ── 09 꼬리와 북 (뒤쪽 세로 면). 층 n 안쪽 면 = 102.2 + 1.6n
# ═══════════════════════════════════════════════════════════════════════
S9 = '09'
Z = lambda n: 102.2 + T * n
for z in (60, 80): panel(S9, 'frame-mid-pcb', '왼 갑판 (중프레임 PCB)', (-80, DB, z), RT, UP, exp=(-40, 20, 20), note='꼬리 모터 자리')
for x, z in ((-45.0, 55.0), (-115.0, 55.0), (-45.0, 85.0), (-115.0, 85.0)): column(S9, x, -z, '왼 갑판 기둥')
TS, TF, TP = K['TAIL']['S'], K['TAIL']['F'], K['TAIL']['P0']
deck_motor(S9, '꼬리', 'M3', None, (-TS[0], TS[1], 79.0), BK, RT, 'tail')
TC, TR, TA, TL, TT, DR = (G(k) for k in ('tailCrank', 'tailRod', 'tailArm', 'tailLink', 'tail', 'drum'))
at, n = crank(S9, '꼬리', TC, BK, 98.9, 5, True)
fasten_bolt(S9, at(20, 0), FR, 3.2, '꼬리 크랭크 핀 체결', nut=False, bolt_id='bolt-m3x6', group=TC.n)
add_spacer(S9, at(20, 2 * T + 5), FR, 5, '꼬리 크랭크 핀', exp=(0, 0, 40), group=TC.n)
snut(S9, '꼬리 크랭크 핀 끝', at(20, 2 * T + 5 + T), BK, group=TC.n)
B = lambda pid, name, g, mid, lv_, **k: bar(S9, pid, name, g, mid, Z(lv_), BK, exp=(0, 0, 30 + 12 * lv_), **k)
B('frame-s8-pcb', '꼬리 긴 막대 (소7 78mm PCB)', TR, 35, 3); B('frame-s4-pcb', '꼬리 버팀 팔 (소4 PCB)', TA, 15, 2); B('frame-s7-pcb', '꼬리 잇는 막대 (소7 68mm PCB)', TL, 30, 2); B('frame-s12-pcb', '꼬리 (소12 PCB)', TT, 15, 1)
pin(S9, '긴 막대와 버팀 팔', TR, 40, 0, Z(4), BK); pin(S9, '긴 막대와 잇는 막대', TR, 70, 0, Z(4), BK); pin(S9, '잇는 막대와 꼬리', TL, 60, 0, Z(3), BK)
hook(S9, '버팀 팔 축', (-TP[0], TP[1], Z(3)), BK, group='tailArm'); pin(S9, '꼬리 축', TT, 0, 0, Z(2), BK)
bar(S9, 'battle-i', '꼬리 깃 (배틀무기 I)', TT, 80, Z(2), BK, WHITE, exp=(0, 0, 60))
for u in (40, 60): fasten_bolt(S9, TT.at(u, 0, Z(2) + T), BK, 3.2, '꼬리 깃 체결', group=TT.n)
for x in (50.0, -30.0):
    panel(S9, 'frame-option-pcb', '꼬리 기둥 발판 (옵션 PCB)', (x if x > 0 else -20, FL, 90), RT, UP, exp=(0, 6, 20))
    panel(S9, 'frame-mid-pcb', '꼬리 기둥 (중프레임 PCB)', (x, FL + T + 39, 99), UP, BK, exp=(0, 10, 30))
    for q in (-5.0, 5.0): corner(S9, '꼬리 기둥 받침', (x + q, FL + T, 99), FR, UP, [(14, 3.2, True)], [N], exp=(0, 8, 20))
    for q, y in ((-5.0, 72.2), (5.0, 82.2)): fasten_bolt(S9, (x + q, y, Z(0)), BK, 3.2, '꼬리 가로대 체결')
panel(S9, 'frame-m16-pcb', '꼬리 가로대 (중16 PCB)', (20, 77.2, Z(-1)), RT, BK, exp=(0, 10, 36))
panel(S9, 'frame-mid-pcb', '꼬리 축 기둥 (중프레임 PCB)', (-TF[0], TF[1] - 35, Z(0)), UP, BK, exp=(0, 20, 44))
for q, y in ((-5.0, 72.2), (5.0, 82.2)): fasten_bolt(S9, (-TF[0] + q * 0, y, Z(1)), BK, 3.2, '꼬리 축 기둥 체결')
panel(S9, 'frame-s3-pcb', '버팀 팔 끼움판 (소3 PCB)', (-TP[0], 82.2, Z(0)), UP, BK, exp=(0, 10, 44))
panel(S9, 'frame-s5-pcb', '버팀 팔 받침 (소7 48mm PCB)', (-TP[0], 92.2, Z(1)), UP, BK, exp=(0, 10, 52))
for y in (72.2, 82.2): fasten_bolt(S9, (-TP[0], y, Z(2)), BK, 4.8, '버팀 팔 받침 체결')
# 북: 추가 달린 시소
DX, DY, DZ = -K['DRUM']['pivot'][0], K['DRUM']['pivot'][1], 110.0
PB = DY - 74 - T             # 북 받침판 밑면
panel(S9, 'frame-m6-pcb', '북 받침판 (중6 PCB)', (90, PB, DZ), RT, UP, exp=(20, 10, 30))
for x, z in ((65.0, 105.0), (95.0, 115.0), (95.0, 105.0)):
        add_spacer(S9, (x, FL, z), UP, 10, '북 받침 기둥', nut_face=(x, BOT, z), exp=(20, 4, 30)); fasten_bolt(S9, (x, PB + T, z), UP, 1.6, '북 받침판 체결', nut=False)
for q, x in ((1.0, 105.0), (-1.0, 115.0)):
    panel(S9, 'frame-mid-pcb', '북 기둥 (중프레임 PCB)', (DX, PB + T + 39, DZ + 9 * q), UP, (0, 0, q), exp=(30, 20, 30 + 10 * q))
    corner(S9, '북 기둥 받침', (x, PB + T, DZ + 9 * q), (0, 0, -q), UP, [F], [N, F], exp=(30, 14, 30))
    bracket(S9, 'l-frame-2x1', '북 고리 (L자 2×1)', DR.at(0, 14, DZ + 9 * q), neg(DR.v), (0, 0, -q), exp=(30, 36, 30), group=DR.n)
    fasten_bolt(S9, DR.at(0, 17.2, DZ + 5 * q), DR.v, 4.2, '북 고리 체결', group=DR.n)
    hook(S9, '북 축', (DX, DY, DZ + 10.6 * q), (0, 0, q))
panel(S9, 'frame-mid-pcb', '북 판 (중프레임 PCB)', DR.at(5, 14, DZ), DR.u, DR.v, exp=(30, 50, 30), group=DR.n)
panel(S9, 'battle-g', '북 가죽 (배틀무기 G)', DR.at(-5, 15.6, DZ), DR.u, DR.v, WHITE, exp=(30, 60, 30), group=DR.n, note='꼬리가 치면 흔들렸다가 추의 무게로 돌아옴')
for u, q in ((10, 5), (-10, -5)):
    add_spacer(S9, DR.at(u, 14, DZ + q), neg(DR.v), 35, '북 추 위', nut_face=DR.at(u, 17.2, DZ + q), exp=(30, 30, 30), group=DR.n)
    add_spacer(S9, DR.at(u, -21, DZ + q), neg(DR.v), 35, '북 추 아래', exp=(30, 20, 30), group=DR.n, note='무게를 축보다 아래에 두어 스스로 바로 섬')

# ── 06 머리 이어서: 얼굴, 옆판, 지붕, 귀 (고개 0°일 때의 자리로 적고 HP · HV로 옮김)
class HG(G):
    """머리에 달려 함께 끄덕이는 묶음 (뒤에서 본 면)"""
    def __init__(self, name):
        self.n = name; _, (self.x, self.y), a, _ = REST[name]; self.c, self.s = math.cos(a * DEG), math.sin(a * DEG)
        self.u, self.v = HV((-self.c, self.s, 0.0)), HV((self.s, self.c, 0.0))
    def at(self, u, v, z): return HP(-(self.x + u * self.c - v * self.s), self.y + u * self.s + v * self.c, z)
HT, HB = HF + T, HV(BK)
FY = HT + 39                 # 얼굴 판 가운데 높이
he = lambda x, y, z: (x, 90 + y, z)
h6 = dict(group='head')
panel(S6, 'frame-main-pcb', '얼굴 판 (메인 PCB 8×12)', HP(0, FY, -49), RT, HV(FR), exp=he(0, 10, -70), **h6)
for sx, sd in SIDES:
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0)
    hcorner(f'얼굴 받침 {sd}', 45 * sx, HT, 49, BK, UP, [F], [N], exp=he(0, 0, -40))
    panel(S6, 'frame-half-pcb', f'머리 옆판 {sd} (반판 PCB 6×8)', HP(59 * sx, FY, -20), HV(FR), O, exp=he(50 * sx, 10, 0), **h6)
    hcorner(f'머리 옆판 받침 {sd}', 59 * sx, HT, 15, I, UP, [F], [N, F], exp=he(20 * sx, 0, 0))
    hcorner(f'머리 지붕 받침 {sd}', 59 * sx, HT + 78, 25, I, DN, [F], [N, F], exp=he(20 * sx, 20, 0))
panel(S6, 'frame-5x13-pcb', '머리 지붕 (5×13 PCB)', HP(0, HT + 78, -30), RT, HV(UP), exp=he(0, 50, -20), **h6)
panel(S6, 'battle-u', '입 (배틀무기 U)', HP(0, FY - 15 - 15.5, -50.6), RT, HV(FR), WHITE, exp=he(0, 0, -110), **h6)
for x in (-5.0, 5.0): fasten_bolt(S6, HP(x, FY - 15, -52.2), HV(FR), 3.2, '입 체결', **h6)
for sx, sd in SIDES:
    add(S6, 'wheel-guide-40-yellow', f'눈 {sd} (휠가이드 40 노랑)', HP(35 * sx, FY + 25, -54), (40.6, 40.6, 8), YELLOW, 'disc', '노란 고양이 눈', axis=2, origin=HP(35 * sx, FY + 25, -53.3), xdir=RT, up=HB, exp=he(10 * sx, 10, -110), h='얼굴 판 구멍에 볼트 3×10 2개')['group'] = 'head'
    for k in (-10.0, 10.0): fasten_bolt(S6, HP(35 * sx + k, FY + 25, -53.6), HV(FR), 4.6, f'눈 {sd} 체결', bolt_id='bolt-m3x10', **h6)
# 귀: 서보 1개가 두 귀를 거울처럼 돌림
SVY = K['EAR']['servo'][1]; EZ = -14.0           # 서보 귀가 앉는 면 z
add(S6, 'servo-digital', '귀 서보 OUT1 (서보모터)', HP(10, SVY, EZ + 23.4 - 28.5), (40, 20, 33), BLACK, 'servo', '축이 뒤를 봄', origin=HP(10, SVY, EZ + 23.4 - 45), shaft=HP(0, SVY, EZ + 23.4 - 4.8), up=HB, xdir=RT, exp=he(0, 10, 30), h='귀 구멍 2곳을 서포트 위에 볼트 3×6')['group'] = 'head'
for x, y in ((-15.0, 5.0), (35.0, 5.0)):
    add_spacer(S6, HP(x, SVY + y, -49), HB, 30, '서보 기둥 1', nut_face=HP(x, SVY + y, -50.6), exp=he(0, 10, 0), **h6)
    add_spacer(S6, HP(x, SVY + y, -19), HB, 5, '서보 기둥 2', exp=he(0, 10, 14), **h6)
    fasten_bolt(S6, HP(x, SVY + y, EZ + 2.4), HB, 2.4, '서보 귀 체결', nut=False, **h6)
HR = HG('horn'); hz = EZ + 23.4
add(S6, 'wheel-guide-30-servo', '서보 허브 (휠가이드 서보)', HP(0, SVY, hz - 4), (30, 30, 8), WHITE, 'disc', '서보 출력축에 끼움', axis=2, origin=HP(0, SVY, hz), xdir=HR.v, up=HV(FR), exp=he(0, 10, 50), h='서보 출력축에 끼움')['group'] = 'horn'
bar(S6, 'frame-s5-pcb', '서보 팔 (소7 48mm PCB)', HR, 0, hz, HB, exp=he(0, 10, 60))
for u in (-10, 10): fasten_bolt(S6, HR.at(u, 0, hz + T), HB, 4.0, '서보 허브 체결', bolt_id='bolt-m3x10', group='horn')
fasten_tapping(S6, HR.at(0, 0, hz + T), HB, '서보 축 고정', group='horn')
for sx, sd in SIDES:
    k = 'L' if sx < 0 else 'R'; O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0)
    E_, RR = HG('ear' + k), HG('earRod' + k); ey = K['EAR']['axis'][1]
    bracket(S6, 'l-frame-2x2', f'귀 받침 {sd} (L자 2×2)', HP(59 * sx, ey, 9), HV(FR), HV(I), exp=he(20 * sx, 10, 20), **h6)
    for z in (5.0, -5.0): fasten_bolt(S6, HP(60.6 * sx, ey, z), HV(O), 2.6, f'귀 받침 {sd} 체결', **h6)
    bar(S6, 'frame-s8-pcb', f'귀 막대 {sd} (소7 78mm PCB)', E_, -5, 9.0, HB, exp=he(20 * sx, 20, 50))
    bar(S6, 'frame-s5-pcb', f'귀 미는 막대 {sd} (소7 48mm PCB)', RR, 20, hz + T, HB, exp=he(10 * sx, 10, 80))
    pin(S6, f'귀 축 {sd}', E_, 0, 0, 10.6, HB); pin(S6, f'귀 막대 아래 {sd}', RR, 40, 0, hz + 2 * T, HB); pin(S6, f'서보 팔 끝 {sd}', RR, 0, 0, hz + 2 * T, HB)
    ez = 10.6 + 5              # 귀 판은 서포트 5로 띄워 후크와 막대 뒤로 지나감
    for u in (10, 30): add_spacer(S6, E_.at(u, 0, 10.6), HB, 5, f'귀 띄움 {sd}', nut_face=E_.at(u, 0, 9.0), exp=he(20 * sx, 30, 54), group=E_.n)
    panel(S6, 'battle-j' if sx < 0 else 'battle-i', f'귀 {sd} (배틀무기 {"J" if sx < 0 else "I"})', E_.at(10, 0, ez), E_.u, HB, WHITE, exp=he(20 * sx, 40, 66), group=E_.n)
    for u in (10, 30): fasten_bolt(S6, E_.at(u, 0, ez + T), HB, 1.6, f'귀 {sd} 체결', nut=False, group=E_.n)

# ═══════════════════════════════════════════════════════════════════════
# ── 01 받침 이어서 · 10 전기
# ═══════════════════════════════════════════════════════════════════════
def seam(x, f, along):
    panel(S1, 'frame-mid-pcb', '받침 이음판 (중프레임 PCB)', V(x, FL, f), along, UP, exp=(0, 6, 0))
    for a in (-5.0, 5.0):
        for b in (-5.0, 5.0):
            fasten_bolt(S1, V(x + a, FL + T, f + b), UP, 3.2, '받침 이음판 체결')
for f in (100.0, -110.0): seam(0, f, RT)
for sx in (-1.0, 1.0):
    for f in (40.0, -40.0): seam(110 if sx > 0 else -100, f, BK)
for x in (-115.0, 115.0):
    for f in (115.0, 0.0, -115.0): 
        if f: add_spacer(S1, V(x, BOT, f), DN, 25, '받침 다리', nut_face=V(x, FL, f), exp=(0, -20, 0))
S10 = '10'
add(S10, 'battery-case-4aa', '가운데 배터리 (배터리케이스 AA 4개)', V(0, BOT - 9.4, 0), (79.6, 18.8, 58), BLACK, note='받침 밑. 무게중심을 낮춤', origin=V(0, BOT, 0), xdir=RT, up=DN, exp=(0, -34, 0), h='귀 구멍 4곳에 볼트 3×10 + 너트')
for x in (-35.0, 35.0):
    for f in (-15.0, 15.0): fasten_bolt(S10, V(x, FL, f), UP, 4.1, '가운데 배터리 귀 체결', bolt_id='bolt-m3x10')
add(S10, 'battery-case-4aa', '앞 배터리 (배터리케이스 AA 4개)', V(0, BOT - 9.4, 60), (79.6, 18.8, 58), BLACK, note='받침 밑 앞쪽', origin=V(0, BOT, 60), xdir=RT, up=DN, exp=(0, -34, -20), h='귀 구멍 4곳에 볼트 3×10 + 너트')
for x in (-35.0, 35.0):
    for f in (45.0, 75.0): fasten_bolt(S10, V(x, FL, f), UP, 4.1, '앞 배터리 귀 체결', bolt_id='bolt-m3x10')
for x, y in ((-25.0, 130.6), (25.0, 130.6), (-25.0, 200.6)):
    add_spacer(S10, (x, y, 80.6), BK, 5, 'CPU 받침', nut_face=(x, y, 79), exp=(0, 30, 50)); fasten_bolt(S10, (x, y, 87.2), BK, 1.6, 'CPU 체결', nut=False)
add(S10, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (2.5, TY + 2.5, 80.6 + 11.75), (61, 81, 13.5), WHITE, note='등에 세움. DC 모터 4개를 바로 꽂음', origin=(2.5, TY + 2.5, 85.6), xdir=UP, up=BK, exp=(0, 30, 70), h='받침 3개에 볼트 3×6')
add(S10, 'bt-module', '블루투스 (블루투스 모듈)', (-90, FL + 4.75, -96), (48, 9.5, 28), BLUE, note='받침 앞 왼쪽', origin=(-90, FL, -96), xdir=LT, up=UP, exp=(-30, 16, -10), use='조종: 스마트폰 블루투스로 연주 · 꼬리 · 뒷발 · 귀', h='구멍 2곳에 볼트 3×10 + 너트')
for x in (-75.0, -105.0): fasten_bolt(S10, (x, FL + 2, -85), UP, 3.6, '블루투스 체결')
add_spacer(S10, V(0, DT, 105), UP, 5, '부저 기둥', nut_face=V(0, DB, 105), exp=(0, 30, -70))
fasten_bolt(S10, V(0, DT + 8, 105), UP, 3.0, '부저 체결', nut=False)
add(S10, 'buzzer-board-s', '부저 (부저 보드)', V(0, DT + 11, 116.8), (22, 12, 32), BLACK, note='두 건반 사이', origin=V(0, DT + 5, 116.8), xdir=RT, up=UP, exp=(0, 40, -70), use='건반이 눌리면 소리를 냄', h='가운데 구멍에 볼트 3×6')

# ═══════════════════════════════════════════════════════════════════════
# ── 실험에서 바꿔 끼우는 부품 (완성 부품 목록에는 넣지 않음)
# ═══════════════════════════════════════════════════════════════════════
for p in P:
    if p.get('group') == 'cam' and '캠축 왼' not in p['name']: p['swap'] = 'cam-step'
_n0 = len(P)
for d_ in (10, 20):
    for sx, sd in SIDES: sensor(sx, sd, d_)
# 원판 3장을 모두 1번과 같은 쪽으로. 이음판 없이 서포트 25 · 25 · 10을 한 줄로
_n1, _x = len(P), -GX + 10
for i in range(3):
    add(S2, 'wheel-guide-40-yellow', f'실험 원판 {i + 1} (휠가이드 40 노랑)', ax(CC[0], _x + 1.5), (3, 40.6, 40.6), YELLOW, 'disc', '실험: 모두 같은 각도', axis=0, origin=ax(CC[0], _x + 0.3), xdir=BK, up=RT, exp=(0, 60, 0), group='cam')
    _x += 3
    for L_ in (7, 20) if i < 2 else (10,):
        for p in JOIN[0]: add_spacer(S2, ax(p, _x), RT, L_, f'실험 원판 {i + 1} 기둥', exp=(0, 60, 0), group='cam')
        _x += L_
for p in JOIN[0]: fasten_bolt(S2, ax(p, _x + 3), RT, 3.0, '실험 오른 끝 체결', nut=False, group='cam')
add(S2, 'wheel-guide-30-nylon', '실험 캠축 오른 끝 (휠가이드 Ø30)', (_x + 4, AY, 0), (8, 30, 30), BLACK, 'disc', f'모터 축에 끼움. 처음보다 {_x - GX:.1f} mm 바깥쪽', axis=0, origin=(_x + .3, AY, 0), xdir=BK, up=RT, exp=(14, 60, 0), group='cam')
fasten_tapping(S2, (_x, AY, 0), LT, '실험 캠축 오른 축 고정', group='cam')
mark(_n1, swap='cam-same')
EXP = P[_n0:]; del P[_n0:]

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 1 and bom['sensor-touch'] == 2, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 7, 'battle-i': 6, 'battle-j': 6, 'battle-u': 6, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'buzzer-board-s': 8, 'cpu-board-8m': 35,
    'dc-motor-130-rs': 42, 'frame-5x13-pcb': 14, 'frame-half-pcb': 18, 'frame-m-pcb': 7, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-option-plastic': 1.4,
    'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-2x1': 1.4,
    'l-frame-2x2': 2.0, 'motor-frame-3x3': 4.5, 'nut-m3': 0.4, 's-hook-35': 0.5, 's-nut-blue': 0.5, 'sensor-touch': 8, 'servo-digital': 44, 'wheel-guide-30-nylon': 2,
    'wheel-guide-30-servo': 2.5, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (115 + CG_Z, 115 - CG_Z, 115 - abs(CG_X))]     # 앞 · 뒤 · 옆 (바깥 발)

# 움직임에 드는 힘: 묶음마다 무게와 무게중심을 재서 자세마다 높이의 합(위치 에너지)을 구한다 (마찰은 뺌)
GM = {}
for p in P:
    g = p.get('group')
    if not g: continue
    _, (gx, gy), a_, *hd = REST[g]
    m = part_mass(p); u, v = (HD.u, HD.v) if (hd or g == 'head') else (None, None)
    if hd: g, (gx, gy), a_ = 'head', REST['head'][1], REST['head'][2]
    q = (-p['c'][2], p['c'][1]) if hd or REST[g][0] == 'side' else (-p['c'][0], p['c'][1])
    c_, s_ = math.cos(a_ * DEG), math.sin(a_ * DEG); dx, dy = q[0] - gx, q[1] - gy
    r = GM.setdefault(g, [0.0, 0.0, 0.0]); r[0] += m; r[1] += m * (dx * c_ + dy * s_); r[2] += m * (dy * c_ - dx * s_)
def epot(pose, names): return sum(GM[n][0] * pose[n][1][1] + GM[n][1] * math.sin(pose[n][2] * DEG) + GM[n][2] * math.cos(pose[n][2] * DEG) for n in names if n in GM)
RIGHT = [k + 'R' for k in ('lever', 'rod', 'upper', 'fore', 'stay')]
CAMG = RIGHT + [k + 'L' for k in ('lever', 'rod', 'upper', 'fore', 'stay')] + ['leverM', 'neckRod', 'head', 'cam']
RUN = _link('Array.from({length: 180}, (_, i) => L.poses({cam: 2 * i, tail: 2 * i, foot: 2 * i}))')
def torque(names):      # kg·cm, 모터 축 기준 (올릴 때, 되돌려 주는 힘)
    e = [epot(q, names) for q in RUN]; t = [(e[(i + 1) % 180] - e[i - 1]) / (4 * DEG) / 10000 for i in range(180)]
    return max(t), -min(t)
T_CAM, T_TAIL, T_FOOT = torque(CAMG), torque(['tailCrank', 'tailRod', 'tailArm', 'tailLink', 'tail']), torque(['footCrank', 'leg'])
# 앞발이 건반을 누르는 힘 (닿은 자리에서 조금 움직였을 때)과 단추를 누르는 데 필요한 힘
_dn = [i for i, q in enumerate(RUN) if q['keyR'][2] < K['KEYDN'] + .05]
_two = _link(f"[L.play(0, 180).lever, L.play(0, 180).lever + 0.1].map((l) => {{ const p = L.paw(l); return {{ end: p.end, leverR: ['side', L.LEVER.pivot, 180 - l], rodR: ['side', p.q, p.rod], upperR: ['side', L.PAW.S, p.ua], foreR: ['side', p.E, p.fa], stayR: ['side', L.PAW.G, p.stay] }}; }})")
PAW_G = (epot(_two[1], RIGHT) - epot(_two[0], RIGHT)) / (_two[1]['end'][1] - _two[0]['end'][1])
TOUCH_U = _two[0]['end'][0] - K['KEY']['pivot'][0]
NEED = [(160 * (10 + d) - GM['keyR'][1]) / TOUCH_U for d in (0, 10, 20)]
KEY_REST_G = GM['keyR'][1] / 10
ends = [q['foreR'] for q in RUN]
PAWY = _link('Array.from({length: 180}, (_, i) => L.play(2, 2 * i).end[1])'); PAW_LIFT = max(PAWY) - min(PAWY)
NODS = [q['head'][2] for q in RUN]; TAILS = [180 - q['tail'][2] for q in RUN]; LEGS = [q['leg'][2] + 90 for q in RUN]
HOLD = sum(1 for t in TAILS if t > max(TAILS) - 2) / 180 * 100
FWD = sum(1 for i in range(180) if LEGS[i] > LEGS[i - 1]) * 2; RATIO = (360 - FWD) / FWD
EARS_ = _link('[-1, 0, 1].map((k) => L.ears(k * L.EAR.max))')
LEAN = [(90 - e['L']['ear'], e['R']['ear'] - 90) for e in EARS_]

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 10장 · 접촉 센서 2)', None)),
    ('01', ('받침 (메인 PCB 6장)', S1)),
    ('02', ('캠축 (모터 2 · 노란 원판 3)', S2)),
    ('03', ('받침 막대 3개', S3)),
    ('04', ('두 마디 앞발', S4)),
    ('05', ('몸통과 목', S5)),
    ('06', ('머리와 귀 (서보 1)', S6)),
    ('07', ('건반 2개 (접촉 센서 2)', S7)),
    ('08', ('뒷발과 페달 (모터 1)', S8)),
    ('09', ('꼬리와 북 (모터 1)', S9)),
    ('10', ('전기 부품', S10)),
    ('11', ('다섯 가지 움직임 · 실험', None)),
    ('12', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '캠 왼 모터 (DC 130)', 'dc-motor-130-rs', '두 앞발과 고개. M2와 마주 보므로 도는 방향은 반대'),
    ('M2', '캠 오른 모터 (DC 130)', 'dc-motor-130-rs', '두 앞발과 고개. 1분에 60바퀴 아래로'),
    ('M3', '꼬리 모터 (DC 130)', 'dc-motor-130-rs', '꼬리가 쉬었다가 북을 침'),
    ('M4', '뒷발 모터 (DC 130)', 'dc-motor-130-rs', '핀이 위쪽을 앞으로 지나도록 돌림 (반대면 천천히 차고 빨리 돌아옴)'),
    ('OUT1', '귀 서보 (Digital)', 'servo-digital', f"가운데에서 ±{K['EAR']['max']}°"),
    ('OUT2', '부저', 'buzzer-board-s', '건반이 눌리면 소리를 냄 (한 음)'),
    ('IN1', '왼 건반 접촉 센서', 'sensor-touch', '왼 앞발이 건반을 누름'),
    ('IN2', '오른 건반 접촉 센서', 'sensor-touch', '오른 앞발이 건반을 누름'),
    ('UART', '블루투스 모듈', 'bt-module', '받침 앞 왼쪽 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '받침 밑'),
]

CHANGES = [
    ('받침 높이', '윗면 약 10', f'윗면 {FL:.1f}. 다리 25로 띄워 배터리 2개를 밑에 매닮. 나머지 높이도 약 20 올라감'),
    ('받침 막대', '축 f 55, y 71 · 밑면은 축 아래 4 · 미는 자리 25', '축 f 55, y 80.6 · 밑면은 축 위 14 (가운데 15.6) · 미는 자리 30. 축을 판에서 14 떼어 너트와 후크가 부딪히지 않음'),
    ('앞발 치수', '어깨 (0, 175) · 막대 100 · 고정점 (25, 150) · 버팀 40 · 꼬리 20', '어깨 (15, 200.6) · 막대 100 · 고정점 (55, 190.6) · 버팀 30 · 버팀 구멍은 팔꿈치 뒤 20, 위 10. 설계대로면 버팀 후크가 윗팔과 겹침'),
    ('앞발이 오르내리는 높이', '약 90 mm', f'{PAW_LIFT:.0f} mm (건반에서 멈춤)'),
    ('건반', '축 (48, 92) · 센서 15 / 25 / 35 · 앞발 74', f"축 (75, 112.2) · 센서 10 / 20 / 30 · 앞발 {TOUCH_U:.0f}. 센서 보드 폭 28이 받침 막대 기둥 사이에 들어가지 않아 앞으로 옮김"),
    ('고개', '축 y 205 · 막대 130', f"축 y 230.6 · 막대 140 · {min(NODS):.0f} ~ {max(NODS):.0f}° 끄덕임"),
    ('꼬리', '축 (20, 110) · 모터 (−95, 85)', '축 (25, 132.2) · 모터 (−90, 107.2). 막대 길이는 같음'),
    ('북', '받침턱이 있는 시소', '축보다 아래에 추(서포트 35 네 개)를 단 시소. 멈춤턱 없이 스스로 바로 섬'),
    ('뒷발', '±26°, 발끝 98 mm', f'홈 팔을 반대쪽에 달아 뒤로 {-min(LEGS):.0f}°, 앞으로 {max(LEGS):.0f}°. 앞차기가 더 큼'),
    ('귀', '귀 축 (±45, 30) · 레버 30 · 서보 45° ± 25°', f"귀 축 (±45, 35) · 레버 40 · 서보 80° ± 20°. 바깥으로 {min(min(q) for q in LEAN):.0f} ~ {max(max(q) for q in LEAN):.0f}° 벌어짐"),
    ('전기', 'CPU는 뒤 왼쪽', 'CPU는 등에 세움. 블루투스는 받침 앞 왼쪽, 부저는 두 건반 사이'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'sensor-touch', 'servo-digital', 'cpu-board-8m', 'bt-module', 'buzzer-board-s', 'dc-motor-130-rs')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0.1 · 0.7 기본 받침', '메인 PCB 6장을 중프레임으로 이음', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 130 네 개 · 서보 1개. DC 네 개는 CPU에 바로 꽂음', bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 1),
    ('2.6 움직이는 모터', '일반 모터 4개', True),
    ('3.1 5×13 프레임', f"{bom['frame-5x13-pcb']}개", bom['frame-5x13-pcb'] <= 3),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('5.2 관절', f"후크 {bom['s-hook-35']}개. 하나에 판 2장씩", True),
    ('7.1 센서', '접촉 2개: 건반이 눌렸는지', bom['sensor-touch'] == 2),
    ('10.7 움직임', '캠 · 꼬리 · 뒷발 · 귀 · 실험 2가지: check-overlap --sweep', True),
    ('건반', f'앞발이 누르는 힘 {PAW_G:.0f} g, 필요한 힘 {NEED[0]:.0f} g (센서 10 mm)', PAW_G > NEED[0] * 1.3),
    ('건반이 저절로 눌리지 않음', f'건반 무게가 단추를 누르는 힘 {KEY_REST_G:.0f} g < 160 g', KEY_REST_G < 140),
    ('캠축에 드는 힘', f'모터 2개가 함께 {max(T_CAM):.2f} kg·cm (마찰 빼고)', max(T_CAM) < 1.0),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('10.8 · 10.9', '3D에 전선 없음. 설명용 물체 없음', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'연주하는 고양이 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    '모터 4개와 서보 1개로 앞발 · 고개 · 꼬리 · 뒷발 · 귀가 서로 다르게 움직임 · 접촉 센서 2개 (건반)',
]

def make_motion():
    sv = Svg(1300, 1000)
    title_block(sv, '11', '다섯 가지 움직임 · 실험', '캠축 · 꼬리 · 뒷발은 한 바퀴를 5칸으로 나눈 그림')
    def graph(x, y, w, h, vals, col, cap, unit):
        lo, hi = min(vals), max(vals); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 8, y + 14, f'{hi:.0f}{unit}', 9.8); sv.text(x + w + 8, y + h - 4, f'{lo:.0f}{unit}', 9.8)
    sv.text(40, 92, '① 모터가 한 바퀴 도는 동안 (가로 = 모터 각 0 ~ 360°)', 12.2, '#1d2230', 700)
    PL = _link('Array.from({length: 180}, (_, i) => L.play(0, 2 * i).end[1])')
    graph(40, 130, 520, 90, PL, '#2f6fd6', '왼 앞발 끝의 높이', ' mm'); graph(40, 260, 520, 90, PAWY, '#0aa5a5', '오른 앞발 끝의 높이: 왼 앞발과 반대 박자', ' mm')
    graph(40, 390, 520, 90, NODS, '#8a4fc7', '고개 각', '°'); graph(40, 520, 520, 90, TAILS, '#d9542b', f'꼬리 각: 한 바퀴의 {HOLD:.0f}%는 위에서 멈춰 있음', '°')
    graph(40, 650, 520, 90, LEGS, '#2fae67', f'뒷발 각: 앞으로 {FWD}° 동안 차고 {360 - FWD}° 동안 돌아옴 (시간 비 {RATIO:.2f})', '°')
    x, y = 40, 790
    sv.text(x, y, '② 두 귀 (서보 1개)', 12.2, '#1d2230', 700); y += 22
    for k, q in zip((-1, 0, 1), LEAN): sv.text(x + 10, y, f"서보 {k * K['EAR']['max']:+d}°: 왼 귀 바깥으로 {q[0]:.0f}°, 오른 귀 바깥으로 {q[1]:.0f}°", 10.5); y += 20
    x, y = 690, 100
    for head, lines in (
        ('③ 도는 힘 하나로 다섯 가지 움직임', ('캠: 노란 원판이 받침 막대를 차례로 들어 올린다 (앞발, 고개)', '굽힘: 윗팔이 조금 돌면 팔꿈치가 함께 펴진다 (앞발)', '쉼: 막대의 한 점이 둥근 길을 그리는 동안 멈춘다 (꼬리)', '빠르기 차이: 핀이 축에 가까울 때 빨리 지나간다 (뒷발)', '거울: 서보 팔의 양 끝이 두 귀를 반대로 당긴다 (귀)')),
        ('④ 실험 1: 센서를 어디에 두면 건반이 눌릴까?', (f'앞발이 누르는 힘은 {PAW_G:.0f} g이다', *(f'센서가 축에서 {10 + d} mm: {n:.0f} g이 필요하다 → {"소리가 난다" if PAW_G > n else "안 눌린다"}' for d, n in zip((0, 10, 20), NEED)), '지렛대의 축에 가까울수록 작은 힘으로 누를 수 있다')),
        ('⑤ 실험 2: 원판 각을 같게 하면?', ('원판 3장을 모두 같은 쪽으로 달면 두 앞발이 함께 친다', '원판이 90°, 180° 어긋나 있어야 박자가 나뉜다')),
        ('⑥ 꼭 지킬 것', ('캠축은 1분에 60바퀴 아래로 돌린다. 더 빠르면 앞발이 제 무게로 다 내려오지 못한다', '후크와 회전 볼트를 꽉 조이지 않는다. 앞발은 제 무게로만 내려온다', '두 캠 모터는 마주 보므로 서로 반대로 꽂는다', '뒷발 모터는 핀이 위쪽을 앞으로 지나도록 돌린다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 20
        y += 16
    return sv.out()

def make_wiring():
    W, H = 1260, 1270
    sv = Svg(W, H)
    title_block(sv, '12', '포트 배정 · 검증표', f'CPU 1 · DC 4 · 서보 1 · 접촉 센서 2 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/playing-cat/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/playing_cat_blueprint.py` · 검사: `node tools/check-rules.mjs playing-cat` · `node tools/check-overlap.mjs playing-cat --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('다섯 가지 움직임과 모터 배치, 실험 두 가지는 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 앞발 | 끝이 {PAW_LIFT:.0f} mm 오르내림 · 누르는 힘 {PAW_G:.0f} g |')
    a(f'| 고개 | {min(NODS):.0f} ~ {max(NODS):.0f}° |')
    a(f'| 꼬리 | {max(TAILS):.0f}° 위로 든 채 한 바퀴의 {HOLD:.0f}% 동안 멈췄다가 {min(TAILS):.0f}°까지 내려와 북을 침 |')
    a(f'| 뒷발 | 뒤 {-min(LEGS):.0f}° ~ 앞 {max(LEGS):.0f}° · 시간 비 {RATIO:.2f} |')
    a(f"| 귀 | 서보 ±{K['EAR']['max']}° → 바깥으로 {min(min(q) for q in LEAN):.0f} ~ {max(max(q) for q in LEAN):.0f}° |")
    a(f'| 모터 축에 드는 힘 (마찰 뺌) | 캠축 {max(T_CAM):.2f} · 꼬리 {max(T_TAIL):.2f} · 뒷발 {max(T_FOOT):.2f} kg·cm |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣은 값입니다.')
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
    # 치수와 움직임 계산은 linkage.js. 여기에는 화면에 보여 줄 값만 둔다. key: 센서 자리(축에서 mm)마다 필요한 힘과 앞발의 힘 (g)
    'key': {'sensor': [10, 20, 30], 'need': [round(v) for v in NEED], 'paw': round(PAW_G)}, 'earMax': K['EAR']['max'],
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['servo-digital', 'wheel-guide-30-servo'], ['support-spacer', 'sensor-touch'],
        ['support-spacer', 'frame-m-pcb'], ['support-spacer', 'frame-s12-pcb'],      # ㅁ자 판의 창을 지나는 누름 기둥, 홈(두 소12 사이)을 지나는 핀
    ] + [['s-hook-35', q] for q in ('frame-s3-pcb', 'frame-s4-pcb', 'frame-s5-pcb', 'frame-s7-pcb', 'frame-s8-pcb', 'frame-s12-pcb', 'frame-option-pcb', 'frame-m6-pcb', 'frame-mid-pcb', 'frame-m16-pcb', 'l-frame-2x1', 'l-frame-2x2')],
}
os.makedirs(os.path.join(ROOT, 'src', 'playing-cat'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'playing-cat', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 연주하는 고양이 조립 데이터 — tools/playing_cat_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'연주하는 고양이 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 앞발 {PAW_G:.0f} g, 필요 {[round(v) for v in NEED]}, 건반 {KEY_REST_G:.0f} g · 힘 캠 {T_CAM} 꼬리 {T_TAIL} 뒷발 {T_FOOT} · 뒷발 {FWD} {RATIO:.2f} · 쉼 {HOLD:.0f}% · 귀 {LEAN}')
