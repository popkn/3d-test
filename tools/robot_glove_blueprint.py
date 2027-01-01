# 손에 끼는 로봇 장갑 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~13장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/robot-glove/1단계_구조설계.md
#   배우는 것 = 힘을 빼는 쪽으로 움직이기: 서보가 봉을 내려 주면 고무줄이 손가락을 접는다 (난이도 6)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/robot_glove_blueprint.py → robot-glove/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/robot-glove/assembly.js
#        검사: node tools/check-rules.mjs robot-glove · node tools/check-overlap.mjs robot-glove --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'robot-glove')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-mid-plastic': '프레임 중 [플라스틱] 4×9',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'hinge-3x3': '경첩 [3×3]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
    's-hook-35': '후크 S35 [노랑]',
    'sensor-touch': '접촉 센서 보드',
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '손에 끼는 로봇 장갑'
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

# ── 기준 치수. 자리는 V(u, v, z): u 앞, v 아래, z 옆(+ = 엄지 쪽). 원점 = 손가락 뿌리 축. 세계 좌표는 [−z, LIFT − v, −u]. 조립 자세 = 손가락을 모두 편 때
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/robot-glove/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{FINGER: L.FINGER, FZ: L.FZ, ARM: L.ARM, THUMB: L.THUMB, DOORS: L.DOORS, LIFT: L.LIFT, REST: L.poses()}')
REST, LIFT, FZ = K['REST'], K['LIFT'], K['FZ']
FW, BK, LT, RT, UP, DN = (0.0, 0.0, -1.0), (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)      # LT = 엄지 쪽(+z)
neg = lambda v: tuple(-q for q in v)
def V(u, v, z): return (-float(z), LIFT - float(v), -float(u))
T = 1.6
class G:
    """움직이는 묶음 (축은 모두 좌우). at(p, q, z) = 묶음의 기준 방향으로 p, 거기서 아래쪽으로 90° 돌린 방향으로 q, 옆 자리 z. u = 기준 방향"""
    def __init__(self, n):
        self.n = n; r = REST[n]; self.o = r['p']; a = r['a'] * DEG; self.c, self.s = math.cos(a), math.sin(a)
        self.u = (0.0, -self.s, -self.c); self.v = (0.0, -self.c, self.s)
    def uv(self, p, q=0): return self.o[0] + p * self.c - q * self.s, self.o[1] + p * self.s + q * self.c
    def at(self, p, q, z): return V(*self.uv(p, q), z)
def side(z): return LT if z > 0 else RT
def nuts(sheet, pt, d, n, name, group=None):
    """pt에서 d 쪽으로 너트 n개를 쌓음 (판과 L자 사이를 2.4씩 띄움)"""
    for i in range(n): fasten_nut(sheet, pl(pt, (d, 2.4 * i)), neg(d), name, group=group)
def chain(sheet, pt, d, lens, name, nut=None, end=None, exp=None, group=None):
    """서포트를 d 쪽으로 이어 세움. nut = 첫 수나사의 너트가 앉는 면까지의 거리, end = 마지막 암나사에 볼트로 묶는 판 두께"""
    s = 0
    for i, n in enumerate(lens):
        p = pl(pt, (d, s)); add_spacer(sheet, p, d, n, name, nut_face=pl(pt, (d, -nut)) if nut is not None and i == 0 else None, exp=exp, group=group); s += n
    if end is not None: fasten_bolt(sheet, pl(pt, (d, s + end)), d, end, f'{name} 체결', nut=False, group=group)
def disc_servo(sheet, name, g, z, d, exp):
    add(sheet, 'wheel-guide-30-servo', f'{name} (휠가이드 서보)', pl(g.at(0, 0, z), (d, -4)), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=g.at(0, 0, z), xdir=g.u, up=neg(d), exp=exp, h='서보 출력축에 끼움', group=g.n)
S1, S2, S3, S4, S5, S6 = ('01', '02', '03', '04', '05', '06')
ROOF, RB = 14.0, 15.6                                    # 손등 판의 윗면 · 밑면 (v)
FN = ('새끼', '약지', '중지', '검지')
def servo(sheet, name, c, d, along, exp):
    """서보: c = 축의 줄이 귀 뒷면과 만나는 점, d = 축이 보는 쪽, along = 몸통에서 축 쪽"""
    return add(sheet, 'servo-digital', name, pl(c, (along, -10), (d, -5.1)), _aabb(along, d, (40, 33, 20)), BLACK, 'servo', '축으로 판을 돌림', origin=pl(c, (along, -10), (d, -21.6)), shaft=pl(c, (d, 18.6)), up=d, xdir=neg(along), exp=exp, h='귀 구멍 4곳에 볼트 + 너트')
# ═══════════════════════════════════════════════════════════════════════
# ── 01 손등과 팔을 덮는 판, 내 손과 팔을 양옆에서 감싸는 갈비. 살에 닿는 쪽은 둥근 볼트 머리, 너트는 바깥
# ═══════════════════════════════════════════════════════════════════════
panel(S1, 'frame-main-pcb', '손등 판 (메인 PCB 8×12)', V(-65, RB, 0), LT, UP, exp=(0, -10, 0), note='손등 위. 손가락과 서보가 섬')
panel(S1, 'frame-main-pcb', '팔 판 (메인 PCB 8×12)', V(-165, RB, 0), FW, UP, exp=(0, -10, 20), note='팔목 위. 배터리와 CPU가 얹힘')
RIB = 'l-frame-2x6'
def rib(u, k, f, name, over, short=False):
    """갈비: 판 밑에서 아래로 내려옴. over = 바닥 볼트 둘(꺾임에서 4, 14)이 더 묶는 두께"""
    d = LT if k > 0 else RT
    bracket(S1, 'l-frame-2x2' if short else RIB, f'{name} (L자 {"2×2" if short else "2×6"})', V(u, RB, f * k), neg(d), DN, exp=(-8 * k, -14, 0))
    for s, o in zip((4, 14), over): fasten_bolt(S1, V(u, RB + T, (f - s) * k), DN, 2 * T + o, f'{name} 바닥 체결', bolt_id=M10 if o else None)
for k, nm in ((1, '엄지 쪽'), (-1, '새끼 쪽')):
    panel(S1, 'frame-option-pcb', f'팔목 이음판 {nm} (옵션 PCB 2×4)', V(-105, ROOF, 40 * k), FW, UP, exp=(0, 14, 0), note='손등 판과 팔 판을 이음')
    fasten_bolt(S1, V(-100, RB, 45 * k), DN, 2 * T, f'팔목 이음판 {nm} 앞 체결')
    for u in (-110, -120): fasten_bolt(S1, V(u, RB, 35 * k), DN, 2 * T, f'팔목 이음판 {nm} 뒤 체결')
    rib(-90, k, 49, f'손목 갈비 {nm}', (T, T), k < 0)
    for u in (-130, -210): rib(u, k, 39, f'팔 갈비 {"앞" if u > -200 else "뒤"} {nm}', (0, 0) if u > -200 else (0,))
    for v in (29.6, 49.6):
        panel(S1, 'frame-s12-pcb', f'팔 옆 띠 {nm} {"위" if v < 40 else "아래"} (소12 PCB)', V(-165, v, 39 * k), FW, LT if k > 0 else RT, exp=(-20 * k, 0, 0), note='앞뒤 갈비를 묶음')
        for u in (-130, -210): fasten_bolt(S1, V(u, v, 37.4 * k), RT if k > 0 else LT, 2 * T, f'팔 옆 띠 {nm} 체결')
rib(-50, -1, 49, '손 갈비 새끼 쪽', (0, 0))
# ═══════════════════════════════════════════════════════════════════════
# ── 02 로봇 손가락 넷 (모두 같다). 층은 고정 판 밑면 z0에서 잰 값
# ═══════════════════════════════════════════════════════════════════════
def lay(sheet, pid, name, g, p, q, z, along=None, **kw):
    """옆면이 보이게 세운 판: 묶음 g의 (p, q)가 가운데, 밑면이 z"""
    return panel(sheet, pid, name, g.at(p, q, z), along or g.u, LT, group=None if g.n == 'base' else g.n, **kw)
class Fixed(G):
    def __init__(self, o): self.n = 'base'; self.o = o; self.c, self.s = 1.0, 0.0; self.u, self.v = FW, DN
def pair(sheet, g, xs, z, name, out, q=0, gr=True, more=0):
    """마디 · 틈판 둘 · 덧판을 볼트 둘로 묶음. z = 볼트 머리가 앉는 면, out = 머리 쪽"""
    for x in xs: fasten_bolt(sheet, g.at(x, q, z), out, 4 * T + more, name, group=None if g.n == 'base' else g.n)
def gaps(sheet, g, p, z, name, **kw):
    for i in (0, 1): lay(sheet, 'frame-s3-pcb', f'{name} {i + 1} (소3 PCB)', g, p, 0, z + T * i, **kw)
def cover(sheet, g, n, x, xs, z, pad=0):
    """마디의 등을 덮는 판: 꺾쇠의 긴 다리는 마디를 묶는 볼트에 같이 끼고(바깥 면 z), 짧은 다리가 등 쪽에서 새끼 쪽으로 꺾여 덮개를 받침"""
    b = neg(g.v); zh = z - 4; wc = zh + 5
    for k in xs:
        bracket(sheet, 'l-frame-2x1', f'{n} 덮개 꺾쇠 (L자 2×1)', g.at(k, -14, z), g.v, RT, group=g.n, exp=(0, 20, -30))
        if pad: fasten_nut(sheet, g.at(k, -14, zh), g.v, f'{n} 덮개 띄움', group=g.n)
    panel(sheet, 'frame-option-pcb', f'{n} 덮개 (옵션 PCB 2×4)', g.at(x, -14 - pad, wc), g.u, b, color=RED, exp=(0, 40, -30), note='마디의 등을 덮음', group=g.n)
    for k in xs: fasten_bolt(sheet, g.at(k, -14 - pad - T, zh), b, T + 1 + pad, f'{n} 덮개 체결', group=g.n)
    return wc
NUTS = (2, 1, 0, 1)
F0 = Fixed([0, 0])
FU = ((-60, -70), (-50, -70), (-60, -70), (-50, -70))     # 손등 꺾쇠의 자리. 서보 기둥과 받침 판의 꺾쇠를 비킴
def finger(i):
    z0, n, S = FZ[i], FN[i], S2; A, B, C, R1, R2 = (G(f'f{i}{k}') for k in 'abcrs'); x = (-18 if z0 > 0 else 18)
    # 손등에 붙는 쪽
    zf = z0 + T + 2.4 * NUTS[i]
    for u in FU[i]:
        bracket(S, 'l-frame-2x1', f'{n} 꺾쇠 (L자 2×1)', V(u, ROOF, zf), UP, LT, exp=(0, 10, 0))
        if i < 3: fasten_bolt(S, V(u, RB, zf + 4), DN, T + 1, f'{n} 꺾쇠 바닥 체결')      # 검지는 엄지 꺾쇠의 바닥 볼트를 같이 씀
        nuts(S, V(u, 0, z0 + T), LT, NUTS[i], f'{n} 고정 판 띄움')
        fasten_bolt(S, V(u, 0, z0), RT, T + 2.4 * NUTS[i] + 1, f'{n} 고정 판 체결')
    lay(S, 'frame-s8-pcb', f'{n} 고정 판 (소7 78mm PCB)', F0, -35, 0, z0, exp=(0, 30, 0), note='손등에 섬. 앞 끝이 뿌리 축')
    # 마디 셋을 후크로 먼저 잇고(후크 머리가 덧판 밑에 들어감), 그다음 덧판, 마지막에 막대
    lay(S, 'frame-m6-pcb', f'{n} 첫 마디 (중6 PCB)', A, 25, 0, z0 + T, color=BLUE, exp=(0, 10, -30))
    hook(S, f'{n} 뿌리 관절', A.at(0, 0, z0), RT, A.n)
    lay(S, 'frame-s5-pcb', f'{n} 둘째 마디 (소7 48mm PCB)', B, 20, 0, z0, color=BLUE, exp=(0, 0, -60))
    hook(S, f'{n} 둘째 관절', B.at(0, 0, z0), RT, B.n)
    lay(S, 'frame-s4-pcb', f'{n} 끝마디 (소4 PCB)', C, 15, 0, z0 + T, color=BLUE, exp=(0, 0, -90))
    hook(S, f'{n} 셋째 관절', C.at(0, 0, z0), RT, C.n)
    gaps(S, F0, -30, z0 - 2 * T, f'{n} 고정 틈판', exp=(0, 44, 0))
    lay(S, 'frame-m6-pcb', f'{n} 고정 덧판 (중6 PCB)', F0, -15, -5, z0 - 3 * T, exp=(0, 56, 0), note='막대 1이 걸림')
    pair(S, F0, (-30, -40), z0 + T, f'{n} 고정 덧판 체결', LT)
    gaps(S, A, 30, z0 + 2 * T, f'{n} 첫 틈판', exp=(0, 20, -30))
    cover(S, A, f'{n} 첫 마디', 35, (30, 40), z0 + T, 2.4)
    lay(S, 'frame-option-pcb', f'{n} 첫 덧판 (옵션 PCB 2×4)', A, 35, -5, z0 + 4 * T, color=BLUE, exp=(0, 30, -30), note='막대 2가 걸림')
    pair(S, A, (30, 40), z0 + T - 1, f'{n} 첫 마디 체결', RT, more=1)
    lay(S, 'frame-s5-pcb', f'{n} 뿔 (소7 48mm PCB)', A, 10, -15, z0 + 2 * T, along=A.v, color=GREEN, exp=(0, 20, -20), note='당기는 봉이 앞면을 뒤로 당겨 편다')
    lay(S, 'frame-s4-pcb', f'{n} 뿔 덧판 (소4 PCB)', A, 10, -10, z0 + 3 * T, along=A.v, exp=(0, 26, -20))
    lay(S, 'frame-option-pcb', f'{n} 꼬리 (옵션 PCB 2×4)', A, -5, 0, z0 + 4 * T, color=BLUE, exp=(0, 20, 10), note='접는 고무줄이 걸림')
    for q in (-5, 5): fasten_bolt(S, A.at(10, q, z0 + T), RT, 4 * T, f'{n} 뿔과 꼬리 체결', group=A.n)
    fasten_bolt(S, A.at(-10, 5, z0 + 4 * T), RT, T, f'{n} 고무줄 걸이', group=A.n)
    gaps(S, B, 20, z0 - 2 * T, f'{n} 둘째 틈판', exp=(0, 14, -60))
    cover(S, B, f'{n} 둘째 마디', 25, (20, 30), z0 + T + 1)
    lay(S, 'frame-option-pcb', f'{n} 둘째 덧판 (옵션 PCB 2×4)', B, 15, 5, z0 - 3 * T, color=BLUE, exp=(0, 26, -60), note='막대 1이 걸림')
    pair(S, B, (20, 30), z0 + T + 1, f'{n} 둘째 마디 체결', LT, more=1)
    gaps(S, C, 20, z0 + 2 * T, f'{n} 끝 틈판', exp=(0, 14, -90))
    wc = cover(S, C, f'{n} 끝마디', 25, (10, 20), z0 + T)
    for w in (-5, 5):
        bracket(S, 'l-frame-2x2', f'{n} 손끝 마개 (L자 2×2)', C.at(44, -14, wc + w), neg(C.u), C.v, group=C.n, exp=(0, 20, -60), note='손끝의 앞을 막음. 물건에 닿는 면')
        for k in (30, 40): fasten_bolt(S, C.at(k, -14 - T, wc + w), neg(C.v), T + 1, f'{n} 손끝 마개 체결', group=C.n)
    lay(S, 'frame-option-pcb', f'{n} 끝 덧판 (옵션 PCB 2×4)', C, 5, 5, z0 + 4 * T, color=BLUE, exp=(0, 26, -90), note='막대 2가 걸림')
    pair(S, C, (10, 20), z0 + 5 * T, f'{n} 끝마디 체결', LT, more=1)
    lay(S, 'frame-s7-pcb', f'{n} 막대 1 (소7 68mm PCB)', R1, 15, 0, z0 - 4 * T, color=ORANGE, exp=(0, 40, -40), note='고정 덧판에서 둘째 마디로. 첫 마디가 접히면 둘째를 더 접음')
    hook(S, f'{n} 막대 1 뒤', R1.at(0, 0, z0 - 4 * T), RT, R1.n)
    hook(S, f'{n} 막대 1 앞', R1.at(45, 0, z0 - 4 * T), RT, R1.n)
    lay(S, 'frame-s7-pcb', f'{n} 막대 2 (소7 68mm PCB)', R2, 30, 0, z0 + 5 * T, color=ORANGE, exp=(0, 50, -60), note='첫 마디에서 끝마디로')
    hook(S, f'{n} 막대 2 뒤', R2.at(0, 0, z0 + 6 * T), LT, R2.n)
    hook(S, f'{n} 막대 2 앞', R2.at(45, 0, z0 + 6 * T), LT, R2.n)
for i in range(4): finger(i)
# ═══════════════════════════════════════════════════════════════════════
# ── 03 당기는 팔과 서보: 서보가 봉을 뒤로 당겨 손가락을 편다. 봉을 놓아 주면 고무줄이 접는다
# ═══════════════════════════════════════════════════════════════════════
CZ, AZ, MZ = 58.4, 56.8, 23.2                            # 바깥 받침 판 · 팔의 안쪽 면 |z|, 가운데 팔의 안쪽 면 z
def arm_plate(tag, name, pid, pname, p0, z, out):
    """당기는 팔: 밑면 z, out = 받침 판이 있는 쪽. p0 = 뿌리 축에서 판 가운데까지"""
    g = G(f'arm{tag}'); lay(S3, pid, f'{name} ({pname})', g, p0, 0, z, color=GREEN, exp=(0, 30, -20), note='뿌리 축에서 돌며 봉을 당김')
    hook(S3, f'{name} 축', g.at(0, 0, z if out == LT else z + T), neg(out), g.n); return g
def servo_set(tag, name, out, no):
    """서보 하나: 손등에 선 띠 둘이 귀를 잡고, 짧은 팔과 막대가 당기는 팔을 돌림"""
    k = 1 if out == LT else -1; su, sv = K['ARM']['S']; H, R, A = G(f'horn{tag}'), G(f'rod{tag}'), G(f'arm{tag}'); L = lambda z: k * z if k > 0 else k * z - T
    for u in (-50, -100):
        m = '앞' if u == -50 else '뒤'
        bracket(S3, 'l-frame-2x1', f'{name} {m} 꺾쇠 (L자 2×1)', V(u, ROOF, 29 * k), UP, neg(out), exp=(0, 10, 0))
        fasten_bolt(S3, V(u, RB, 25 * k), DN, T + 1, f'{name} {m} 꺾쇠 바닥 체결'); fasten_bolt(S3, V(u, 0, (29 + T) * k), out, T + 1, f'{name} {m} 꺾쇠 벽 체결')
        panel(S3, 'frame-s5-pcb', f'{name} 기둥 {m} (소7 48mm PCB)', V(u, -20, L(29)), UP, LT, exp=(0, 20, 0), note='서보의 귀가 붙음')
        for v in (-30, -40): fasten_bolt(S3, V(u, v, 29 * k), neg(out), 2.4 + T, f'{name} 귀 체결')
    servo(S3, f'{name} (Servo Digital)', V(su, sv, (29 + T) * k), out, FW, (0, 50, 0))
    disc_servo(S3, f'{name} 허브', H, (AZ - 2 * T) * k, out, (-26 * k, 50, 0))
    for j in (0, 1): lay(S3, 'frame-s3-pcb', f'{name} 팔 띄움판 {j + 1} (소3 PCB)', H, 0, 0, L(AZ - 2 * T + j * T), exp=(-(30 + 4 * j) * k, 50, 0))
    lay(S3, 'frame-s4-pcb', f'{name} 팔 (소4 PCB)', H, 5, 0, L(AZ), color=RED, exp=(-42 * k, 50, 0), note='길이 20')
    for p in (-10, 10): fasten_bolt(S3, H.at(p, 0, CZ * k), out, 3 * T + 2.7, f'{name} 허브 체결', bolt_id=M10, group=H.n)
    fasten_tapping(S3, H.at(0, 0, CZ * k), out, f'{name} 축 고정', group=H.n)
    lay(S3, 'frame-s12-pcb', f'{name} 막대 (소12 PCB)', R, 50 + 5 * RODK, 0, L(CZ), color=YELLOW, exp=(-50 * k, 50, 0), note='길이 100. 서보 팔과 당기는 팔을 이음')
    hook(S3, f'{name} 팔 핀', H.at(20, 0, (CZ + T) * k), out, H.n); hook(S3, f'{name} 막대 앞 핀', A.at(*K['ARM']['pin'], (CZ + T) * k), out, A.n)
RODK = 1
for nm, z, f, us, d in (('새끼 쪽', -CZ - T, -49, (-60, -40), LT), ('엄지 쪽', CZ, 49, (-60, -40), RT)):
    lay(S3, 'frame-s8-pcb', f'{nm} 받침 판 (소7 78mm PCB)', F0, -35, 0, z, exp=(0, 34, 0), note='앞 끝이 손가락 뿌리 축')
    k = 1 if f > 0 else -1
    for u in us:
        bracket(S3, 'l-frame-2x1', f'{nm} 받침 꺾쇠 (L자 2×1)', V(u, ROOF, f), UP, d, exp=(0, 10, 0))
        sh = k > 0 and u == -40      # 단추 받침의 바닥과 볼트를 같이 씀
        fasten_bolt(S3, V(u, RB + (T if sh else 0), f - 4 * k), DN, 3 * T if sh else T + 1, f'{nm} 받침 꺾쇠 바닥 체결', bolt_id=M10 if sh else None)
        fasten_nut(S3, V(u, 0, 49 * k), d, f'{nm} 받침 띄움')
        add_spacer(S3, V(u, 0, 51.4 * k), neg(d), 7, f'{nm} 받침 서포트', nut_face=V(u, 0, 48 * k), exp=(-6 * k, 20, 0))
        if u != -40: fasten_bolt(S3, V(u, 0, (CZ + T) * k), neg(d), T, f'{nm} 받침 판 체결', nut=False)
lay(S3, 'frame-s8-pcb', '가운데 받침 판 (소7 78mm PCB)', F0, -35, 0, MZ + T, exp=(0, 34, 0), note='앞 끝이 손가락 뿌리 축')
for u in (-70, -60):
    bracket(S3, 'l-frame-2x1', '가운데 받침 꺾쇠 (L자 2×1)', V(u, ROOF, 31.2), UP, LT, exp=(0, 10, 0))
    fasten_bolt(S3, V(u, RB, 35), DN, T + 1, '가운데 받침 꺾쇠 바닥 체결')
    nuts(S3, V(u, 0, MZ + 2 * T), LT, 2, '가운데 받침 판 띄움'); fasten_bolt(S3, V(u, 0, MZ + T), RT, T + 5.8, '가운데 받침 판 체결')
AL = arm_plate('A', '새끼 쪽 당기는 팔', 'frame-mid-pcb', '중 PCB 2×8', 15, -CZ, RT)
AR = arm_plate('A', '가운데 당기는 팔', 'frame-s7-pcb', '소7 68mm PCB', 20, MZ, LT)
AI = arm_plate('I', '검지 당기는 팔', 'frame-mid-pcb', '중 PCB 2×8', 15, AZ, LT)
chain(S3, AL.at(40, 0, -AZ), LT, (40, 40), '당기는 봉', nut=T, end=T, exp=(0, 20, -30), group='armA')
chain(S3, AI.at(40, 0, AZ), RT, (25,), '검지 당기는 봉', nut=T, exp=(0, 20, -30), group='armI')
servo_set('A', '세 손가락 서보 2', RT, 2); servo_set('I', '검지 서보 1', LT, 1)
# ═══════════════════════════════════════════════════════════════════════
# ── 04 접는 고무줄의 걸이 봉과 로봇 엄지. 엄지는 내 엄지가 지나는 z 83보다 모두 바깥에 있고 가로 끝만 안으로 들어온다
# ═══════════════════════════════════════════════════════════════════════
PZ = 62.5
for k, nm in ((-1, '새끼 쪽'), (1, '엄지 쪽')):
    d = LT if k > 0 else RT
    panel(S4, 'frame-mid-pcb', f'걸이 기둥 {nm} (중 PCB 2×8)', V(-35, -35, PZ * k), UP, d, exp=(-24 * k, 16, 0), note='접는 고무줄의 봉을 받침')
    for u in (-30, -40):      # -40은 받침 판의 서포트에 바로 조임
        fasten_nut(S4, V(u, 0, (CZ + T) * k), neg(d), f'걸이 기둥 {nm} 띄움'); fasten_bolt(S4, V(u, 0, (PZ + T) * k), d, 2 * T + 2.5, f'걸이 기둥 {nm} 체결', nut=u == -30, bolt_id=M10)
chain(S4, V(-30, -60, -PZ), LT, (40, 40, 40, 5), '고무줄 걸이 봉', nut=T, end=T, exp=(0, 30, 0))
R0 = K['THUMB']['R']; FX = Fixed(R0); TA, TB, TC = G('ta'), G('tb'), G('tr'); ZF = 89.0
for u in (-50, -70):
    bracket(S4, 'l-frame-2x1', '엄지 꺾쇠 (L자 2×1)', V(u, RB, 59), RT, DN, exp=(-10, -10, 0))
    fasten_bolt(S4, V(u, RB + 1, 45), DN, T + 2, '엄지 꺾쇠와 검지 꺾쇠 바닥 체결')
    chain(S4, V(u, R0[1], 59), LT, (20, 10), '엄지 받침 기둥', nut=T, end=T, exp=(-16, 0, 0))
lay(S4, 'frame-s5-pcb', '엄지 고정 띠 (소7 48mm PCB)', FX, -10, 0, ZF, exp=(-26, 0, 0), note='앞쪽 두 구멍에 엄지의 뿌리 축과 막대가 걸림')
lay(S4, 'frame-s7-pcb', '엄지 첫 마디 (소7 68mm PCB)', TA, 20, 0, ZF + T, color=BLUE, exp=(-36, -10, 0))
hook(S4, '엄지 뿌리 관절', TA.at(0, 0, ZF), RT, 'ta')
lay(S4, 'frame-m6-pcb', '엄지 끝마디 (중6 PCB)', TB, 25, 5, ZF, color=BLUE, exp=(-30, -24, 0))
hook(S4, '엄지 둘째 관절', TB.at(0, 0, ZF), RT, 'tb')
lay(S4, 'frame-s4-pcb', '엄지 지렛대 띄움판 (소4 PCB)', TA, 25, 0, ZF + 2 * T, exp=(-44, 0, 0))
lay(S4, 'frame-option-pcb', '엄지 지렛대 (옵션 PCB 2×4)', TA, 15, -15, ZF + 3 * T, along=TA.v, color=GREEN, exp=(-52, 0, 0), note='첫 마디에 직각. 검지 팔의 핀이 뒷변을 밂')
for p in (10, 20): fasten_bolt(S4, TA.at(p, 0, ZF + T), RT, 3 * T, '엄지 지렛대 체결', bolt_id=M10, group='ta')
add_spacer(S4, TA.at(20, -30, ZF + 3 * T), RT, 5, '엄지 고무줄 걸이', nut_face=TA.at(20, -30, ZF + 4 * T), exp=(-46, 10, 0), group='ta')
lay(S4, 'frame-s7-pcb', '엄지 막대 (소7 68mm PCB)', TC, 30, 0, ZF - T, color=ORANGE, exp=(-20, -14, 0), note='첫 마디가 올라오면 끝마디를 더 접음')
for p, n in ((0, '뒤'), (50, '앞')): hook(S4, f'엄지 막대 {n}', TC.at(p, 0, ZF - T), RT, 'tr')
bracket(S4, 'l-frame-2x2', '엄지 끝 꺾쇠 (L자 2×2)', TB.at(50, -4, ZF), RT, TB.v, exp=(-24, -30, 0), group='tb')
fasten_bolt(S4, TB.at(50, 10, ZF - 1), RT, T + 1, '엄지 끝 꺾쇠 체결', group='tb')
panel(S4, 'frame-s5-pcb', '엄지 끝 가로 판 (소7 48mm PCB)', TB.at(50, -4 - T, 65), LT, TB.v, color=BLUE, exp=(-10, -34, 0), group='tb', note='검지 끝과 만나 집음')
for z in (85, 75): fasten_bolt(S4, TB.at(50, -4 - T, z), neg(TB.v), T + 1, '엄지 끝 가로 판 체결', group='tb')
add_spacer(S4, AI.at(-20, 0, AZ + T), LT, 40, '엄지 미는 핀', nut_face=AI.at(-20, 0, AZ), exp=(-20, 10, 0), group='armI')
# 엄지 마디의 바깥을 덮는 판
for g, n, xc, z, pad, st in ((TA, '엄지 첫 마디', 25, ZF + 3 * T, 2.4, 2), (TB, '엄지 끝마디', 35, ZF + T, 0, 1)):
    for p in (30, 40):
        bracket(S4, 'l-frame-2x1', f'{n} 덮개 꺾쇠 (L자 2×1)', g.at(p, 14, z), neg(g.v), LT, group=g.n, exp=(-20, -20, 0))
        fasten_bolt(S4, g.at(p, 0, z - st * T), RT, st * T + 1, f'{n} 덮개 꺾쇠 체결', group=g.n)
        if pad: fasten_nut(S4, g.at(p, 14, z + 4), neg(g.v), f'{n} 덮개 띄움', group=g.n)
        fasten_bolt(S4, g.at(p, 14 + pad + T, z + 4), g.v, T + 1 + pad, f'{n} 덮개 체결', group=g.n)
    panel(S4, 'frame-option-pcb', f'{n} 덮개 (옵션 PCB 2×4)', g.at(xc, 14 + pad, z - 1), g.u, g.v, color=RED, group=g.n, exp=(-20, -40, 0), note='엄지의 바깥을 덮음')
# ═══════════════════════════════════════════════════════════════════════
# ── 05 단추 둘: 내 엄지 끝이 닿는 검지 옆. 손등 판 앞쪽 끝에 매단 판 하나가 잡는다
# ═══════════════════════════════════════════════════════════════════════
BZ = 49.0                                                # 단추 받침의 바깥 면
bracket(S5, 'l-frame-2x6', '단추 받침 (L자 2×6)', V(-40, RB, BZ), RT, DN, exp=(0, -20, 0), note='손등 판 앞쪽 끝에 매달림')
fasten_bolt(S5, V(-40, RB + T, 35), DN, 2 * T, '단추 받침 바닥 체결')
for v in (29.6, 39.6):
    panel(S5, 'frame-s3-pcb', '집기 단추 받침 띠 (소3 PCB)', V(-30, v, BZ - 2 * T), FW, LT, exp=(0, -10, 0), note='집기 단추를 앞으로 내밈')
    fasten_bolt(S5, V(-40, v, BZ), LT, 2 * T, '집기 단추 받침 띠 체결')
def button(name, u, v, xd, use, holes, zf):
    o = V(u, v, zf + 2.4); c = pl(o, (LT, 4.5)); zd = _vcross(xd, LT)
    add(S5, 'sensor-touch', f'{name} (접촉 센서 보드)', c, _aabb(xd, LT, (48, 9, 28)), BLUE, origin=o, xdir=xd, up=LT, exp=(-24, 0, 0), use=use, h='볼트 2개로 단추가 내 엄지 쪽을 보게')
    for hu, hv in holes: fasten_nut(S5, V(hu, hv, zf), RT, f'{name} 띄움'); fasten_bolt(S5, V(hu, hv, zf + 2.4 + 3), LT, T + 2.4 + 3, f'{name} 체결', bolt_id=M10)
button('집기 단추 IN1', -10, 35.6, BK, '누르는 동안 검지와 엄지로 집는다', ((-30, 29.6), (-30, 39.6)), BZ - T)
button('잡기 단추 IN2', -20, 68.6, FW, '누르는 동안 모든 손가락으로 잡는다', ((-40, 59.6), (-40, 69.6)), BZ)
# ═══════════════════════════════════════════════════════════════════════
# ── 06 전기 부품: 팔 판 위에 배터리, 그 위에 CPU. 앞쪽의 손가락과 무게가 맞선다
# ═══════════════════════════════════════════════════════════════════════
for u, z in ((-190, 35), (-160, -35)):
    fasten_nut(S6, V(u, ROOF - 2.4, z), UP, '배터리 띄움'); fasten_bolt(S6, V(u, RB, z), DN, T + 2.4 + 2.5, '배터리 체결', bolt_id=M10)
bo = V(-175, ROOF - 2.4, 0)
add(S6, 'battery-case-4aa', '배터리 (배터리케이스 AA 4개)', pl(bo, (UP, 9.4)), (79.6, 18.8, 58), BLACK, note='팔목 뒤. 앞쪽 손가락과 맞섬', origin=bo, xdir=LT, up=UP, exp=(0, 30, 20), h='대각선 귀 구멍 2곳')
SV = ROOF - 25; co = V(-172.5, SV, -2.5)
for u, z in ((-210, 25), (-210, -25), (-140, 25)):
    # 암나사를 아래로: 뒤의 둘은 갈비의 바닥 볼트를 같이 씀
    add_spacer(S6, V(u, SV, z), DN, 25, 'CPU 기둥', nut_face=V(u, SV - T, z), exp=(0, 20, 10)); rb = u == -210
    fasten_bolt(S6, V(u, RB + T * rb, z), DN, T + T * rb, 'CPU 기둥 바닥 체결', nut=False)
add(S6, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', pl(co, (UP, 6.75)), (61, 13.5, 81), WHITE, note='배터리 위', origin=co, xdir=FW, up=UP, exp=(0, 50, 20), h='기둥 3개에 볼트 3×6')
# ═══════════════════════════════════════════════════════════════════════
# ── 07 팔을 밑에서 받치는 문 셋: 새끼 쪽 경첩으로 열고, 엄지 쪽 돌림쇠로 문 밑을 받쳐 잠근다
# ═══════════════════════════════════════════════════════════════════════
def hinge(sheet, name, origin, xdir, up, role):
    """경첩: origin = 축 바로 위의 판 면, xdir = 도는 날개 쪽. role = 따라 도는 문"""
    xd, u = _vnorm(xdir), _vnorm(up)
    d = add(sheet, 'hinge-3x3', name, tuple(origin[i] + u[i] * 3 for i in range(3)), _aabb(xd, u, (23, 6, 18.4)), METAL, origin=tuple(origin), xdir=xd, up=u, exp=(0, -24, 0),
            note='날개마다 볼트 둘, 가운데 핀을 축으로 돈다', h='두 판에 날개를 하나씩 볼트로 고정')
    d['bendBy'] = role; return d
S7 = '07'
for i, D in enumerate(K['DOORS']):
    n, uc, v, zo, w = D['n'], D['u'], D['v'], D['out'], i == 0; gd, gl = f'd{i}', f'l{i}'; zh = zo + 4; zb = D.get('back', zo); hb = zb + 4      # zo = 옆판의 바깥 면, zh = 꺾쇠 날개의 구멍
    for k, nm in ((1, '엄지 쪽'), (-1, '새끼 쪽')):
        d = LT if k > 0 else RT
        zo, zh = (D['out'], D['out'] + 4) if k > 0 else (zb, hb)
        for q in (29.6, 49.6):
            if w and k < 0:      # 짧은 갈비: 밑은 손 갈비로 가는 띠가 잡음. 문의 경첩 볼트가 지날 자리를 비움
                fasten_bolt(S7, V(uc, q, (48 if q < 40 else 49) * k), neg(d), T + (1 if q < 40 else T), f'{n} 옆판 체결'); continue
            if w: fasten_nut(S7, V(uc, q, 49 * k), neg(d), f'{n} 옆판 띄움')
            fasten_bolt(S7, V(uc, q, (47.4 if w else 39) * k), neg(d), 2 * T + (2.4 if w else 0), f'{n} 옆판 체결')
        panel(S7, 'frame-m6-pcb', f'{n} 옆판 {nm} (중6 PCB)', V(uc, v - 29, (zo - T) * k), DN, d, exp=(-24 * k, 0, 0), note='팔의 옆을 막고 문을 매닮')
        for u in (uc - 5, uc + 5):
            bracket(S7, 'l-frame-2x1', f'{n} {"돌림쇠" if k > 0 else "경첩"} 꺾쇠 (L자 2×1)', V(u, v, zo * k), UP, d, exp=(-36 * k, -6, 0))
            fasten_bolt(S7, V(u, v - 14, (zo - T) * k), neg(d), T + 1, f'{n} {"돌림쇠" if k > 0 else "경첩"} 꺾쇠 체결')
            fasten_bolt(S7, V(u, v + T + (0 if k > 0 else 1), zh * k), DN, T + (1 if k > 0 else 2), f'{n} {"돌림쇠" if k > 0 else "경첩"} 받침 체결')
        panel(S7, 'frame-s4-pcb', f'{n} {"돌림쇠" if k > 0 else "경첩"} 받침 (소4 PCB)', V(uc, v + T, zh * k), FW, UP, exp=(-36 * k, -14, 0), note='문과 같은 높이')
    if w:
        panel(S7, 'frame-s5-pcb', '손목과 손 갈비를 잇는 띠 (소7 48mm PCB)', V(-70, 49.6, -zb), FW, RT, exp=(20, 0, 0)); panel(S7, 'frame-s3-pcb', '손목 띠 띄움판 (소3 PCB)', V(-50, 49.6, -49), DN, RT, exp=(16, 0, 0))
        fasten_bolt(S7, V(-50, 49.6, -47.4), LT, 3 * T, '손목 띠 체결', bolt_id=M10)
    zh = D['out'] + 4
    hinge(S7, f'{n} 경첩 (경첩 3×3)', V(uc, v + T, 5 - hb), LT, DN, gd); zc = 10 - hb + (40 if w else 35)
    panel(S7, 'frame-mid-plastic' if w else 'frame-m-pcb', f'{n} 문 ({"중 플라스틱 4×9" if w else "중판 PCB 4×8"})', V(uc, v + T, zc), LT, UP, color=RED, exp=(0, -40, 0), group=gd, note='팔을 밑에서 받침')
    for u in (uc - 5, uc + 5): fasten_bolt(S7, V(u, v, 10 - hb), UP, T + 1, f'{n} 문 경첩 체결', group=gd)
    if w:
        panel(S7, 'frame-option-pcb', f'{n} 안쪽 받침 (옵션 PCB 2×4)', V(uc, v - 15, zc + 5), LT, UP, exp=(0, -30, 0), group=gd, note='손목 밑에 닿음')
        for u, z in ((uc - 5, zc - 10), (uc + 5, zc + 20)):
            add_spacer(S7, V(u, v, z), UP, 15, f'{n} 받침 서포트', nut_face=V(u, v + T, z), exp=(0, -34, 0), group=gd); fasten_bolt(S7, V(u, v - 15 - T, z), UP, T, f'{n} 안쪽 받침 체결', nut=False, group=gd)
    else:
        for z in (zc - 10, zc + 10):
            panel(S7, 'frame-option-pcb', f'{n} 안쪽 받침 (옵션 PCB 2×4)', V(uc, v, z), FW, UP, exp=(0, -30, 0), group=gd, note='팔 밑에 닿음')
            for u, q in ((uc - 15, 5), (uc + 15, -5)): fasten_bolt(S7, V(u, v - T, z + q), UP, 2 * T, f'{n} 안쪽 받침 체결', group=gd)
    panel(S7, 'frame-s4-pcb', f'{n} 돌림쇠 (소4 PCB)', V(D['piv'], v + 2 * T, zh - 15), LT, UP, color=GREEN, exp=(-20, -52, 0), group=gl, note='돌려서 문 밑을 받침')
    hook(S7, f'{n} 돌림쇠 축', V(D['piv'], v + 2 * T, zh), DN, gl)
# ── 조립 차례: 부품은 위에서 적은 차례 그대로(받치는 것 → 그 위의 판), 볼트와 너트는 저마다 꿰는 부품 바로 뒤에
def _with_fasteners(parts):
    """볼트와 너트를, 닿아 있는 부품 가운데 가장 나중에 놓이는 것 바로 뒤로 옮긴다. 너트는 제 볼트보다 앞서지 않는다"""
    touch = lambda a, b: all(abs(a['c'][i] - b['c'][i]) < (a['s'][i] + b['s'][i]) / 2 + 0.3 for i in range(3))
    body = [p for p in parts if not p.get('fastener')]; screws = [p for p in parts if p.get('fastener')]
    solid = [(i, p) for i, p in enumerate(body) if not p['id'].startswith('wheel-set')]      # 큰 바퀴는 상자가 커서 옆의 나사까지 닿는 것으로 보인다
    at = {id(f): max((i for i, p in solid if touch(f, p)), default=len(body) - 1) for f in screws}
    for f in screws:
        if f['id'].startswith('nut'): at[id(f)] = max([at[id(f)]] + [at[id(g)] for g in screws if not g['id'].startswith('nut') and touch(f, g)])
    return [q for i, p in enumerate(body) for q in [p] + [f for f in screws if at[id(f)] == i]]
P[:] = [q for sh in dict.fromkeys(p['sheet'] for p in P) for q in _with_fasteners([p for p in P if p['sheet'] == sh])]
EXP = []

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 0 and bom['servo-digital'] == 2 and bom['sensor-touch'] == 2, '모터 · CPU 수량'

MASS = {
    'axle-guide': 5, 'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 6, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'dc-motor-400-rs': 45, 'wheel-set-130': 80,
    'frame-big-main': 57, 'frame-main-pcb': 28, 'frame-half-pcb': 14, 'frame-m-pcb': 9, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1,
    'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'sensor-touch': 8, 'servo-digital': 44, 'shaft-75': 4.5,
    'hinge-3x3': 3.5, 'frame-mid-plastic': 7, 'motor-frame-3x3': 3, 'sensor-ir-tr': 9, 'wheel-50-set': 14,
    'wheel-guide-30-nylon': 2, 'wheel-guide-40-yellow': 4, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
CG_U = -CG_Z
# 힘: 묶음마다 무게중심을 옮겨 가며 높이 에너지와 고무줄 에너지를 더하고, 서보 각으로 나눈 것이 서보의 힘 (마찰 빼고)
NI, NA = 32, 29                                         # 5°부터 1°씩: 검지 36°까지, 나머지 33°까지
TS = list(range(5, 5 + NI)); PO = _link('Array.from({length: 32}, (_, i) => L.poses({f: Array(4).fill(i + 5), armA: i + 5, armI: i + 5}))'); FIN = _link('Array.from({length: 32}, (_, i) => L.finger(i + 5))')
BK_, BL = .10, 25                                       # 고무줄의 세기 (N/mm), 그냥 길이. 실물로 재서 고를 것
def band(t):
    a = t * DEG; x, y = -10 * math.cos(a) - 5 * math.sin(a), -10 * math.sin(a) + 5 * math.cos(a); dx, dy = -30 - x, -60 - y; n = math.hypot(dx, dy); f = BK_ * max(0, n - BL)
    return n, f * (x * dy - y * dx) / n
def energy(i, gs, bands):
    e = bands * .5 * BK_ * (band(TS[i])[0] - BL) ** 2
    for g in gs:
        a0, a1 = REST[g]['a'] * DEG, PO[i][g]['a'] * DEG; o0, o1 = REST[g]['p'], PO[i][g]['p']; c, s = math.cos(a1 - a0), math.sin(a1 - a0)
        for p in P:
            if p.get('group') == g:
                x, y = -p['c'][2] - o0[0], LIFT - p['c'][1] - o0[1]; e -= part_mass(p) * 9.807e-3 * (o1[1] + x * s + y * c)
    return e
def servo_need(gs, bands, h, n):
    E_ = [energy(i, gs, bands) for i in range(n)]; A_ = [PO[i][h]['a'] * DEG for i in range(n)]
    return max(abs((E_[i + 1] - E_[i]) / (A_[i + 1] - A_[i])) for i in range(n - 1)) / 98.07
SV_A = servo_need([f'f{i}{k}' for i in range(3) for k in 'abcrs'] + ['armA', 'rodA', 'hornA'], 3, 'hornA', NA); SV_I = servo_need([f'f3{k}' for k in 'abcrs'] + ['armI', 'rodI', 'hornI', 'ta', 'tb', 'tr'], 1, 'hornI', NI)
TIPF = [band(t)[1] / math.hypot(*FIN[i]['T']) for i, t in enumerate(TS[:NA])]; BANDL = [band(t)[0] for t in TS[:NA]]
HORN = [PO[i]['hornA']['a'] for i in range(NA)]; TIPA = [f['a'][2] for f in FIN[:NA]]; HORNI = PO[-1]['hornI']['a']
TH = _link('Array.from({length: 32}, (_, i) => L.thumb(i + 5))'); PINCH = _link('L.PINCH')

def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (손가락을 모두 편 자세)', None)),
    ('01', ('손등과 팔을 덮는 판, 갈비', S1)),
    ('02', ('로봇 손가락 넷', S2)),
    ('03', ('당기는 팔과 서보 둘', S3)),
    ('04', ('고무줄 걸이 봉과 엄지', S4)),
    ('05', ('단추 둘', S5)),
    ('06', ('전기 부품', S6)),
    ('07', ('팔을 받치는 문 셋', S7)),
    ('08', ('움직임 · 프로그램', None)),
    ('09', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('OUT1', '검지 서보 1 (Digital)', 'servo-digital', f'검지와 엄지. 봉을 뒤로 당겨 펴고, 놓아 주면 접힘 ({HORN[0]:.0f}° = 폄, {HORN[-1]:.0f}° = 접음)'),
    ('OUT2', '세 손가락 서보 2 (Digital)', 'servo-digital', '중지 · 약지 · 새끼. 각은 서보 1과 같음'),
    ('IN1', '집기 단추 (접촉 센서)', 'sensor-touch', '누르는 동안 검지와 엄지로 집음'),
    ('IN2', '잡기 단추 (접촉 센서)', 'sensor-touch', '누르는 동안 모든 손가락으로 잡음'),
    ('BATT', 'AA 배터리케이스 × 1', 'battery-case-4aa', '팔 판 위 (전압 스위치 6V)'),
]

CHANGES = [      # 3판 설계(1단계 설계서 0장)에서 바뀐 값
    ('첫 마디 덮개의 꺾쇠', 'x 20 · 30, 다리 w 3.2~4.8, 날개는 엄지 쪽', 'x 30 · 40, 마디의 새끼 쪽 면에 붙고 날개도 새끼 쪽. 설계 자리는 날개가 뒤집은 첫 덧판과 겹치고, x 20은 너트가 막대 1에 0.5 닿음'),
    ('둘째 · 끝마디 덮개의 꺾쇠', '틈판 자리에 끼움(틈판 셋을 뺌)', '마디의 바깥 면에 붙이고 틈판은 그대로 둠. L자의 두께가 1.0이라 틈판(1.6) 자리에 넣으면 층이 0.6 어긋남'),
    ('덮개의 자리', '첫 · 끝 w −6.8~11.2, 둘째 −3.2~14.8', '첫 · 끝 −6.4~11.6, 둘째 −5.4~12.6. 셋이 거의 한 줄로 이어짐'),
    ('손끝 마개', '손가락마다 L자 2×2 하나', '둘을 나란히. 덮개 폭만큼 앞이 모두 막힘'),
    ('끝마디의 볼트', '머리가 새끼 쪽', '머리를 막대 2 쪽으로. 너트는 33°에서 막대 2에 0.6 닿았음'),
    ('팔 옆판', '안쪽 면 z ±39', '옆 띠 바깥에 붙여 z ±40.6. 팔 뒤는 u −190으로 옮겨 갈비와 볼트가 비킴'),
    ('손목 옆판', '양쪽 z ±49', '엄지 쪽은 너트 하나 띄워 51.4, 새끼 쪽은 49. 새끼 쪽 갈비는 짧은 2×2로 바꾸고 손 갈비와 띠로 이음(문의 경첩 볼트 자리)'),
    ('경첩', '한 잎은 옆판 바깥 면, 한 잎은 문 밑', '옆판 바깥의 L자 둘과 소4 판을 거쳐, 문과 나란히 편 채로 밑에 붙임. 옆판에 바로 붙이면 구멍 자리가 문과 8 어긋남'),
    ('문의 옆 자리', '가운데', '손목 −4.6, 팔 −1.2. 경첩 구멍에 맞춤'),
    ('팔 문의 안쪽 받침', '판 하나, 너트로 2.4 띄움', '문마다 판 둘, 바로 붙임. 띄우면 팔에 1.3 파고들었음'),
    ('돌림쇠', '고무줄로 저절로 안 돌게', '고무줄 없이 후크의 뻑뻑함으로 버팀. 실물에서 헐거우면 고무줄을 더함. 푸는 각은 손목 72°(단추 판을 비킴), 팔 90°'),
    ('팔 옆 아래 띠', 'v 59.6', 'v 49.6. 돌림쇠와 경첩의 꺾쇠 볼트를 비킴'),
    ('엄지 덮개', '끝마디 y 9, 첫 마디 x 10 · 20', '끝마디 y 14, 첫 마디 x 30 · 40, y 16.4. 지렛대 띄움판을 소4로 늘려 그 위에 얹음'),
    ('나사끼리 부딪히던 15곳', '2판', '0곳. CPU 기둥을 뒤집어 갈비의 볼트를 같이 쓰고, 검지와 엄지의 꺾쇠 볼트를 하나로 모음'),
    ('무게', '약 1,070 g', f'{TOTAL_G:.0f} g. 틈판을 남기고 볼트를 모두 셈'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'sensor-touch')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
hooks = bom['s-hook-35']
HAND = '/mnt/project-files/robot-glove/hand3d'
RULES = [
    ('0장 기본 차체', '메인 프레임 두 장: 손등 판과 팔 판', bom['frame-main-pcb'] == 2),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', '서보 2개 (가진 수 2개까지). DC 모터 없음', bom['servo-digital'] == 2),
    ('2.7 축', '축 75 없음', bom['shaft-75'] == 0),
    ('3.1 5×13 프레임 · 3.2 경첩', f'0개 · 경첩 {bom["hinge-3x3"]}개 (팔 밑의 문마다 하나)', bom['frame-5x13-pcb'] == 0 and bom['hinge-3x3'] == 3),
    ('7.1 센서', '접촉 센서 2개 (집기, 잡기 단추)', bom['sensor-touch'] == 2),
    ('10.7 움직임', '손가락 모두 36단계, 검지와 나머지를 따로, 물건에 닿아 멈춘 때, 문 셋을 함께와 따로: check-overlap --sweep 173자세', True),
    ('바닥에 놓지 않음', '받침대와 다리가 없음. 손등과 팔목에 얹고, 팔 밑의 프레임 문 셋을 닫아 돌림쇠로 잠금. 몸을 감는 고무줄 없음', True),
    ('3D 손에 끼우기', '초등학생 10살 · 12살 손(편 손, 집기, 잡기)에서 10살은 가장 좁은 곳 0.1. 12살은 팔을 새끼 쪽으로 1쯤 옮겨야 엄지 쪽 뒤 볼트에 닿지 않음. 엄지가 누르는 단추만 살에 닿음. 7살 손에는 맞지 않음', True),
    ('손 넣기', '문 셋을 열고 엄지를 손바닥 쪽으로 모아 밑에서 넣음. 10살은 걸리는 곳 없음. 12살은 손목 문과 로봇 엄지 끝 사이가 빠듯해(-1.1) 문을 조금 더 젖혀야 함', True),
    ('문의 경첩', '--joints의 OFF 6개는 문과 함께 도는 경첩 날개의 볼트. 검사는 경첩을 서 있는 부품으로 보아 벗어난다고 적지만, 날개가 같이 돎', True),
    ('검지와 엄지', f'검지 {PINCH["t"]:.1f}°에서 검지 끝과 엄지 가로 판의 틈 {PINCH["gap"]:.1f}', PINCH['gap'] < 1),
    ('손끝 힘', f'{min(TIPF):.2f} ~ {max(TIPF):.2f} N (고무줄 {BK_} N/mm일 때, 손가락 무게와 마찰 빼고). 서보는 물건을 누르지 못함', max(TIPF) < .5),
    ('서보의 힘', f'세 손가락 {SV_A:.1f} kg·cm, 검지와 엄지 {SV_I:.1f} kg·cm (모델의 무게와 고무줄로 계산, 마찰 빼고)', max(SV_A, SV_I) < 2),
    ('무게', f'{TOTAL_G:.0f} g (건전지 4개 포함). 1단계가 정한 1,100 g을 조금 넘음. 문과 덮개의 부품이라 빼지 않음', TOTAL_G <= 1150),
    ('무게중심', f'손가락 뿌리에서 {-CG_U:.0f} 뒤 (손등 위), 옆으로 {abs(CG_X):.0f}', -110 < CG_U < -40 and abs(CG_X) < 15),
    ('구조 부품', f'{frame_count}개, 후크 관절 {hooks}개', True),
    ('10.8 · 10.9', '3D에 전선과 사람 손 없음. 고무줄은 소모품으로 그리고 부품표에 넣지 않음', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'손에 끼는 로봇 장갑 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · 오른손용. 문 셋을 열고 밑에서 팔을 넣은 뒤, 문을 닫고 돌림쇠로 잠근다',
    '엄지로 단추를 누르면 서보가 봉을 놓아 주고, 고무줄이 손가락을 접는다',
]

def make_motion():
    sv = Svg(1300, 480)
    title_block(sv, '08', '움직임 · 프로그램', '당기던 봉을 놓아 준다')
    def graph(x, y, w, h, vals, col, cap):
        lo, hi = min(vals), max(vals); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 6, y + 14, f'{hi:.1f}', 9.8); sv.text(x + w + 6, y + h - 4, f'{lo:.1f}', 9.8)
    sv.text(40, 92, '① 접는 동안 (가로 = 폄에서 접음까지)', 12.2, '#1d2230', 700)
    graph(40, 130, 520, 80, HORN, '#0aa5a5', '서보의 각 (도)')
    graph(40, 246, 520, 80, TIPA, '#2f6fe0', '끝마디의 각 (도)')
    graph(40, 362, 520, 80, TIPF, '#f08a24', '손끝 힘 (N)')
    x, y = 690, 100
    for head, lines in (
        ('② 단추와 움직임', ('집기 단추: 누르는 동안 서보 1이 봉을 놓아 준다. 검지와 엄지가 만난다', '잡기 단추: 누르는 동안 서보 1과 2가 함께 봉을 놓아 준다', '떼면 서보가 봉을 뒤로 당겨 손가락을 편다')),
        ('③ 부드럽게', ('20 ms마다 조금씩, 처음과 끝은 천천히 (가장 빠를 때 130°/s)', '도중에 떼면 그 자리에서 천천히 돌아선다', '물건에 닿은 손가락은 멈추고 봉만 더 앞으로 간다')),
        ('④ 꼭 지킬 것', ('켤 때는 손가락을 모두 편다. 단추가 30초 내내 눌려 있으면 편다', '얼굴 가까이에서 쓰지 않는다', '고무줄은 손끝이 0.5 N을 넘지 않는 것으로 고른다', '문을 열고 밑에서 팔을 넣는다. 벗을 때는 돌림쇠 셋을 돌리면 문이 내려온다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1420
    sv = Svg(W, H)
    title_block(sv, '09', '포트 배정 · 검증표', f'CPU 1 · 서보 2 · 센서 2 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/robot-glove/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~13장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/robot_glove_blueprint.py` · 검사: `node tools/check-rules.mjs robot-glove` · `node tools/check-overlap.mjs robot-glove --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('3판입니다. 마디의 길이와 막대의 길, 문 셋과 덮개를 두는 생각, 서보와 단추의 수는 설계서 0장과 같습니다. w는 손가락의 층(고정 판 밑면이 0)입니다. 단위는 mm이고 자리는 (u 앞, v 아래), 원점은 손가락 뿌리 축입니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 길이 {L_:.0f} × 폭 {W_:.0f} × 높이 {H_:.0f} mm |')
    a(f'| 무게 | {TOTAL_G:.0f} g (건전지 4개 포함) |')
    a(f'| 손가락 | 세 마디. 첫 마디 5° ~ 33°, 끝마디 {TIPA[0]:.0f}° ~ {TIPA[-1]:.0f}°. 집을 때 검지는 {PINCH["t"]:.0f}°. 서보 {HORN[0]:.0f}° ~ {HORN[-1]:.0f}° |')
    a('| 팔을 받치는 문 | 손목, 팔 앞, 팔 뒤. 새끼 쪽 경첩으로 95° 열리고 엄지 쪽 돌림쇠로 잠김 |')
    a(f'| 고무줄 | 손가락마다 하나. 늘인 길이 {max(BANDL):.0f} ~ {min(BANDL):.0f}, 그냥 길이 {BL}, 세기 {BK_} N/mm (실물로 재서 고를 것) |')
    a(f'| 엄지 | 두 마디. 첫 마디 {TH[0]["a"][0]:.0f}° ~ {TH[-1]["a"][0]:.0f}°, 끝마디 {TH[0]["a"][1]:.0f}° ~ {TH[-1]["a"][1]:.0f}° |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 장면을 움직이는 함수'); a('')
    a('- `setIndex(0 폄 ~ 1 접음)`: 검지와 엄지 (서보 1) · `setOthers(0 ~ 1)`: 중지와 약지와 새끼 (서보 2)')
    a('- `setAll({ index, others, stop })`: 여럿을 한꺼번에. `stop` = 물건에 닿아 멈춘 첫 마디의 각 [새끼, 약지, 중지, 검지]. 그 손가락은 거기서 멈추고 봉만 더 앞으로 간다')
    a('- `index` 1 = 검지가 엄지와 만남(집기). `GRAB_AT` = 잡기에서 검지가 서는 `index` 값(다른 손가락과 같은 각)')
    a('- `setDoors(0 잠금 ~ 1 활짝, 문 번호)`: 팔 밑의 문. 앞의 절반은 돌림쇠가 풀리고, 뒤의 절반은 문이 아래로 열린다. 번호를 빼면 셋 모두')
    a('- `showProps(false)`: 고무줄을 숨김 (조립 화면). 분해하면 저절로 숨음')
    a(''); a('## 4. 검증'); a('')
    a('| 항목 | 결과 | 판정 |'); a('|---|---|---|')
    for r, v, ok in RULES: a(f'| {r} | {v} | {"✔" if ok else "✘"} |')
    a(''); a('## 5. 도면'); a('')
    for no, (title, grp) in SHEET_INFO.items():
        a(f'### 도면 {no} · {title}'); a(''); a(f'![도면 {no}](sheets/{no}.svg)'); a('')
    a('## 6. 부품 배치'); a('')
    a('좌표는 부품 중심(mm, 원점 = 손가락 뿌리에서 똑바로 아래, X 새끼 쪽, Y 위, 앞 = −Z).'); a('')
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
open(os.path.join(SHEETS, '08.svg'), 'w', encoding='utf-8').write(make_motion())
open(os.path.join(SHEETS, '09.svg'), 'w', encoding='utf-8').write(make_wiring())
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
    'allowedPairs': [['servo-digital', 'wheel-guide-30-servo']] + [['s-hook-35', q] for q in ('frame-mid-pcb', 'frame-m6-pcb', 'frame-option-pcb', 'frame-s5-pcb', 'frame-s4-pcb', 'frame-s7-pcb', 'frame-s8-pcb', 'frame-s12-pcb')]}
os.makedirs(os.path.join(ROOT, 'src', 'robot-glove'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'robot-glove', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 손에 끼는 로봇 장갑 조립 데이터 — tools/robot_glove_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
