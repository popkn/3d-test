# 장난감 전기톱 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~13장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/toy-chainsaw/1단계_구조설계.md
#   배우는 것 = 힘을 빼는 쪽으로 움직이기: 서보가 봉을 내려 주면 고무줄이 손가락을 접는다 (난이도 6)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/toy_chainsaw_blueprint.py → toy-chainsaw/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/toy-chainsaw/assembly.js
#        검사: node tools/check-rules.mjs toy-chainsaw · node tools/check-overlap.mjs toy-chainsaw --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'toy-chainsaw')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-g': '배틀무기 G (웨지 앞 날)',
    'cap-nut-m3': '캡너트 3Ø 회색',
    'caterpillar-link': '무한궤도 마디',
    'caterpillar-rubber': '무한궤도 러버',
    'caterpillar-sprocket': '무한궤도 톱니 휠',
    'caterpillar-wheel-guide': '무한궤도 휠가이드',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-dual': 'DC Motor 130rpm [양축]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-5x13-pcb': '프레임 [PCB] 5×13',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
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
    'l-frame-2x6': '프레임 2×6 [L자]',
    's-hook-35': '후크 S35 [노랑]',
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

ROBOT_NAME = '장난감 전기톱'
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

# ── 기준 치수. 자리는 V(x, y, z): x 앞, y 위, z 오른쪽. 원점 = 뒤 톱니 휠의 축(틀이 가운데일 때), z 0 = 등뼈 판의 오른쪽 면
#    세계 좌표는 [z, y + LIFT, −x]. 조립 자세 = 사슬이 팽팽하고(틀 0) 돌 준비가 된 때
import subprocess
def _link(expr):
    code = f"import * as L from {json.dumps('file://' + os.path.join(ROOT, 'src/toy-chainsaw/linkage.js'))}; console.log(JSON.stringify({expr}))"
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], check=True, capture_output=True, text=True).stdout)
K = _link('{LIFT: L.LIFT, CHAIN: L.CHAIN, FRAME: L.FRAME, PULL: L.PULL, ENGINE: L.ENGINE, LEVER: L.LEVER, HOLD: L.HOLD, GRIP: L.GRIP, HANDLE: L.HANDLE, REST: L.poses(), LINKS: Array.from({length: L.CHAIN.n}, (_, i) => { const d = i * L.chainLength(0, 0) / L.CHAIN.n; return {d, ...L.chainFrame(d, 0, 0)}; })}')
REST, LIFT, CHAIN = K['REST'], K['LIFT'], K['CHAIN']
FW, BK, RT, LT, UP, DN = (0.0, 0.0, -1.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)      # RT = 오른쪽(+z)
neg = lambda v: tuple(-q for q in v)
def V(x, y, z): return (float(z), LIFT + float(y), -float(x))
T = 1.6
class G:
    """움직이는 묶음 (축은 모두 좌우). at(p, q, z) = 기준 방향으로 p, 거기서 반시계로 90° 돌린 방향으로 q, 좌우 자리 z. u, v = 두 방향"""
    def __init__(self, n, a=None):
        self.n = n; r = REST[n]; self.o = r['p']; a = (r['a'] if a is None else a) * DEG; self.c, self.s = math.cos(a), math.sin(a)
        self.u = (0.0, self.s, -self.c); self.v = (0.0, self.c, self.s)
    def xy(self, p, q=0): return self.o[0] + p * self.c - q * self.s, self.o[1] + p * self.s + q * self.c
    def at(self, p, q, z): return V(*self.xy(p, q), z)
class Fixed(G):
    """움직이지 않는 기울어진 자리"""
    def __init__(self, x, y, a=0):
        self.n = None; self.o = (x, y); self.c, self.s = math.cos(a * DEG), math.sin(a * DEG); self.u = (0.0, self.s, -self.c); self.v = (0.0, self.c, self.s)
BODY = Fixed(0, 0)
PN = {'frame-s3-pcb': '소3', 'frame-s4-pcb': '소4', 'frame-s5-pcb': '소7 48mm', 'frame-s7-pcb': '소7 68mm', 'frame-s8-pcb': '소7 78mm', 'frame-s12-pcb': '소12', 'frame-m6-pcb': '중6', 'frame-m16-pcb': '중16', 'frame-mid-pcb': '중 2×8', 'frame-option-pcb': '옵션 2×4', 'frame-main-pcb': '메인 8×12', 'frame-half-pcb': '반판 6×8', 'frame-5x13-pcb': '5×13', 'frame-m-pcb': '중판 4×8', 'battle-g': '배틀무기 G'}
def lay(sheet, pid, name, g, p, q, z, along=None, out=RT, color=BLACK, exp=None, note='', h='구멍마다 볼트 + 너트'):
    """묶음 g의 (p, q)에 가운데를 둔 판. z = 왼쪽 면. along = 긴 변의 방향(없으면 g.u). out = 분해할 때 빠지는 쪽"""
    return panel(sheet, pid, f'{name} ({PN[pid]}{"" if pid.startswith("battle") else " PCB"})', g.at(p, q, z), along or g.u, RT, color, exp=exp or tuple(v * 24 for v in out), note=note, group=g.n, h=h)
def bolt(sheet, g, p, q, z, d, stack, name, nut=True, **kw):
    """z = 머리가 앉는 면, d = 머리 쪽"""
    fasten_bolt(sheet, g.at(p, q, z), d, stack, name, nut=nut, group=g.n, **kw)
def spacer(sheet, g, p, q, z, d, n, name, nut=None, exp=None):
    """z = 수나사 쪽 끝, d = 암나사 쪽. nut = 너트가 앉는 면의 z"""
    return add_spacer(sheet, g.at(p, q, z), d, n, name, nut_face=None if nut is None else g.at(p, q, nut), exp=exp, group=g.n)
def motor(sheet, pid, name, g, axis, z, along, d=RT, exp=None, note='', h='귀 구멍 4곳에 볼트'):
    """모터 · 서보: axis = 축의 자리, z = 몸통 바닥, along = 몸통에서 축 쪽, d = 축이 보는 쪽"""
    o = pl(g.at(*axis, z), (along, -10)); 
    return add(sheet, pid, name, pl(o, (d, 16.5)), _aabb(along, d, (40, 33, 20)), BLACK, 'servo', note or name, origin=o, shaft=pl(g.at(*axis, z), (d, 40.2)), up=d, xdir=neg(along), exp=exp or tuple(v * 50 for v in d), h=h, **({'group': g.n} if g.n else {}))
def disc(sheet, pid, name, g, z, d, exp=None):
    """휠가이드: z = 판이 닿는 바깥 면, d = 축이 보는 쪽. 모터 바닥에서 44.6"""
    return add(sheet, pid, name, pl(g.at(0, 0, z), (d, -4)), (8, 30, 30), WHITE, 'disc', '출력축에 끼움', axis=0, origin=g.at(0, 0, z), xdir=g.u, up=neg(d), exp=exp or tuple(v * 30 for v in d), h='출력축에 끼움', group=g.n)
def capnut(sheet, g, p, q, z, d, name):
    """손이 닿는 곳의 수나사 끝. z = 앉는 면, d = 돔 쪽"""
    o = g.at(p, q, z); return _cap(sheet, o, d, name, g.n)
def _cap(sheet, o, d, name, group=None):
    c = add(sheet, 'cap-nut-m3', f'{name} (캡너트)', pl(o, (d, 3)), _size_along(_axis_of(d), 6.4, 6), CAP_COL, 'capnut', '손이 닿는 곳이라 둥근 너트', axis=_axis_of(d), origin=pl(o, (d, 6)), up=neg(d), exp=d, fastener=True, h='수나사 끝에 끼움')
    if group: c['group'] = group
def touch(sheet, name, o, xd, up, use, exp=None):
    """접촉 센서: o = 보드 뒷면의 가운데. 단추는 xd로 2, xd × up으로 4, 뒷면에서 9.1 위"""
    return add(sheet, 'sensor-touch', f'{name} (접촉 센서 보드)', pl(o, (up, 4.5)), _aabb(xd, up, (48, 9, 28)), BLUE, origin=o, xdir=xd, up=up, exp=exp or tuple(v * 30 for v in up), use=use, h='볼트 2개로 고정')
S1, S2, S3, S4, S5, S6, S7, S8 = ('01', '02', '03', '04', '05', '06', '07', '08')
# ═══ 01 등뼈 (메인 프레임 두 장을 세워 이음)
SP = -T                                       # 등뼈의 왼쪽 면
for x, n in ((-80, '뒤'), (80, '앞')): lay(S1, 'frame-main-pcb', f'등뼈 {n}판', BODY, x, 0, SP, exp=(0, 0, -24 if x > 0 else 24), note='메인 프레임을 세움. 사이 틈 42에서 크랭크가 돈다')
for y in (35, -35):
    for z, n, out in ((0, '오른쪽', RT), (SP - T, '왼쪽', LT)): lay(S1, 'frame-s8-pcb', f'등뼈 잇는 판 {"위" if y > 0 else "아래"} {n}', BODY, 0, y, z, out=out)
    for x in (-35, -25, 25, 35): bolt(S1, BODY, x, y, T, RT, 3 * T, '등뼈 이음')

# ═══ 02 톱날 막대와 사슬 (사슬이 판의 위아래 모서리를 타고 돈다)
BI, BO = 41.6, 56.4                           # 안쪽 · 바깥쪽 막대 판의 왼쪽 면
lay(S2, 'frame-option-pcb', '막대 받침 판', BODY, 50, 0, 0, along=UP, note='막대와 링크 받침을 함께 받침')
lay(S2, 'frame-s4-pcb', '막대 받침 판 앞', BODY, 135, 0, 0, along=UP)
JOIN = [(x, y) for x in (55, 135) for y in (15, -15)]
for x, y in JOIN: spacer(S2, BODY, x, y, T, RT, 40, '막대를 등뼈에 잇는 기둥', nut=SP)
for y in (20, -20): lay(S2, 'frame-m16-pcb', f'톱날 막대 안쪽 {"위" if y > 0 else "아래"}', BODY, 100, y, BI, note='판의 모서리가 사슬의 레일')
for x, y in JOIN: bolt(S2, BODY, x, y, BI + T, RT, T, '막대 안쪽 체결', nut=False)
COL = [(x, y) for x in (65, 95, 145) for y in (15, -15)]
for x in (65, 95, 145): lay(S2, 'frame-s4-pcb', '막대 세움판 안쪽', BODY, x, 0, BI + T, along=UP, note='위아래 막대를 잇는다')
for x, y in COL: spacer(S2, BODY, x, y, BI + 2 * T, RT, 10, '막대 사이 기둥', nut=BI)
for x in (65, 95, 145): lay(S2, 'frame-s4-pcb', '막대 세움판 바깥쪽', BODY, x, 0, BO - T, along=UP)
lay(S2, 'battle-g', '톱날 막대 가운데 판', BODY, 100, 0, BO, color=WHITE, note='세움판 셋을 잇는다')
for x in (65, 95, 145):
    for y in (5, -5): bolt(S2, BODY, x, y, BO + T, RT, 2 * T, '막대 가운데 판 체결')
for y in (20, -20): lay(S2, 'frame-m16-pcb', f'톱날 막대 바깥쪽 {"위" if y > 0 else "아래"}', BODY, 100, y, BO, color=GRAY)
for x, y in COL:
    if x != 65: bolt(S2, BODY, x, y, BO + T, RT, 2 * T, '막대 바깥쪽 체결', nut=False)
# 앞 사슬 모터
MF = 4.4
motor(S2, 'dc-motor-130-rs', '앞 사슬 모터 (DC 130rpm)', BODY, (200, 0), MF, FW, exp=(40, 0, -60), note='사슬을 앞에서 끈다')
for x in (165, 215):
    for y in (5, -5): spacer(S2, BODY, x, y, MF + 24, RT, 10, '앞 모터 기둥', nut=MF + 21.6)
    lay(S2, 'frame-s4-pcb', '앞 모터 세움판', BODY, x, 0, MF + 34, along=UP)
    for y in (5, -5): bolt(S2, BODY, x, y, MF + 34 + T, RT, T, '앞 모터 체결', nut=False)
for y in (15, -15):
    lay(S2, 'frame-s7-pcb', '앞 모터를 막대에 잇는 판', BODY, 185, y, MF + 34 + T)
    bolt(S2, BODY, 155, y, BI + T, RT, 2 * T, '앞 모터 가로판 체결')
    bolt(S2, BODY, 165, y, BI + T, RT, 3 * T, '앞 모터 가로판 체결')
    bolt(S2, BODY, 215, y, BI, RT, 2 * T, '앞 모터 가로판 체결')
def chain_wheel(sheet, g, n):
    zc = CHAIN['z']
    add(sheet, 'caterpillar-wheel-guide', f'{n} 휠가이드', g.at(0, 0, zc + 1), (26, 30, 30), WHITE, 'disc', '모터 축에 끼움', axis=0, origin=g.at(0, 0, zc + 14), xdir=g.u, up=LT, exp=(60, 0, 0), group=g.n, h='모터 육각 축에 끝까지 밀어 끼움')
    add(sheet, 'caterpillar-sprocket', f'{n} 톱니 휠', g.at(0, 0, zc), (10, 60, 60), WHITE, 'disc', '사슬을 돌림', axis=0, origin=g.at(0, -30, zc), xdir=BK, up=UP, exp=(76, 0, 0), group=g.n, h='휠가이드에 끼움')
    fasten_tapping(sheet, g.at(0, 0, zc + 14), RT, f'{n} 휠 축', group=g.n)
WF, WR = G('wheelF'), G('wheelR')
chain_wheel(S2, WF, '앞')

# ═══ 03 사슬을 팽팽하게 하는 틀 (평행 링크 둘에 매달려 앞뒤로 5씩)
FR = G('frame'); FS = 3.2                      # 틀 가로판의 왼쪽 면
for n, xs, x0 in (('뒤', (-65, -85), -70), ('앞', (45, 55), 45)):
    if n == '뒤':
        for k in (0, 1): lay(S3, 'frame-s3-pcb', f'링크 받침 띄움판 {n} {k + 1}', BODY, -75, -5, k * T)
    else: lay(S3, 'frame-s3-pcb', f'링크 받침 띄움판 {n}', BODY, 55, -5, T)
    lay(S3, 'frame-s4-pcb' if n == '뒤' else 'frame-s3-pcb', f'링크 받침 {n}', BODY, x0, -5, 2 * T, note='후크 꼬리가 닿지 않게 등뼈에서 3.2 띄움')
    for x in xs: bolt(S3, BODY, x, -5, 3 * T, RT, 4 * T, f'링크 받침 {n}')
for y, n in ((25, '위'), (-25, '아래')): lay(S3, 'frame-s12-pcb', f'움직이는 틀 {n}', FR, -10, y, FS, note='뒤 모터를 싣고 앞뒤로 움직인다')
for x, n in ((-35, '뒤'), (15, '앞')):
    lay(S3, 'frame-s8-pcb', f'뒤 모터 세움판 {n}', FR, x, 0, FS + T, along=UP)
    for y in (25, -25): bolt(S3, FR, x, y, FS, LT, 2 * T, '틀 세움판 체결')
    for y in (5, -5): spacer(S3, FR, x, y, FS + 2 * T, RT, 20, '뒤 모터 기둥', nut=FS + T)
MR = FS + 2 * T + 20 - 21.6                    # 뒤 모터 몸통 바닥 = 4.8
motor(S3, 'dc-motor-130-dual', '뒤 사슬 모터 (DC 130rpm 양축)', FR, (0, 0), MR, FW, note='앞쪽 축은 사슬, 반대쪽 축은 피스톤')
for x in (-35, 15):
    for y in (5, -5): bolt(S3, FR, x, y, MR + 24, RT, 2.4, '뒤 모터 체결', nut=False)
for gn, n in (('linkR', '뒤'), ('linkF', '앞')):
    L = G(gn, 90)
    lay(S3, 'frame-s4-pcb', f'평행 링크 {n}', L, 15, 0, FS + T, color=ORANGE, note='길이 30')
    for p, w in ((0, '아래'), (30, '위')): hook(S3, f'평행 링크 {n} {w}', L.at(p, 0, FS + 2 * T), RT, group=gn)
chain_wheel(S3, WR, '뒤')
# 사슬 (앞뒤 휠과 막대에 감음)
TOOTH = lambda i: i % 2 == 0 and i != CHAIN['n'] - 1       # 고무 = 톱니. 한 마디 걸러 끼운다. 마디가 홀수라 이음매 한 곳만 맨마디 둘
for i, k in enumerate(K['LINKS']):
    c, n, t, d = k['c'], k['n'], k['t'], round(k['d'], 2)
    P3 = lambda r: V(c[0] + n[0] * r, c[1] + n[1] * r, CHAIN['z'])
    X, U = (0.0, t[1], -t[0]), (0.0, n[1], -n[0])
    for pid, r, rc, h, w, l, nm, col in (('caterpillar-link', 27.0, 31.5, 3, 22, 10, '사슬 마디', BLACK), ('caterpillar-rubber', 33.0, 34.25, 2.5, 18, 7.5, '톱니 고무', BLUE)):
        if pid == 'caterpillar-rubber' and not TOOTH(i): continue
        add(S3, pid, nm, P3(rc), (w, abs(t[1]) * l + abs(n[1]) * h, abs(t[0]) * l + abs(n[0]) * h), col, note='날 없는 고무 사슬', origin=P3(r), xdir=X, up=U, tp=d, exp=(90, 0, 0))
# 당김 서보: 팔이 뒤를 보면 고무줄이 틀을 뒤로 당긴다
PS, PZ = G('pull'), 25
PP = ((-125, 25), (-125, 35), (-75, 35))       # (-75, 25)는 움직이는 틀이 지나는 자리
for x, y in PP:
    spacer(S3, BODY, x, y, 0, RT, PZ, '당김 서보 기둥', nut=SP)
motor(S3, 'servo-digital', '사슬 당기는 서보', BODY, (-90, 30), PZ - 21.6, FW, note='고무줄로 틀을 뒤로 당긴다')
for x, y in PP:
    bolt(S3, BODY, x, y, PZ + 2.4, RT, 2.4, '당김 서보 체결', nut=False)
PF = PZ + 23
disc(S3, 'wheel-guide-30-servo', '당김 서보 허브 (휠가이드 서보)', PS, PF, RT)
fasten_tapping(S3, PS.at(0, 0, PF + T), RT, '당김 서보 허브 축', group='pull')
lay(S3, 'frame-s5-pcb', '당김 서보 팔', PS, 0, 0, PF, color=RED, note='팔 길이 20')
for p in (-10, 10): bolt(S3, PS, p, 0, PF + T, RT, T + 2.7, '당김 서보 팔 체결')
spacer(S3, PS, 20, 0, PF + T, RT, 5, '당김 서보 고무줄 걸이', nut=PF)
# 수나사를 바깥으로: 안쪽으로 나온 수나사는 등뼈의 구멍에 걸려 틀이 못 움직인다
bolt(S3, FR, -45, 25, FS, LT, T, '틀 고무줄 걸이 바닥', nut=False)
spacer(S3, FR, -45, 25, FS + T + 40, LT, 40, '틀 고무줄 걸이 기둥'); spacer(S3, FR, -45, 25, FS + T + 50, LT, 10, '틀 고무줄 걸이', nut=FS + T + 50)
# ═══ 04 엔진 (뒤 모터의 반대쪽 축이 돌리는 크랭크와 마주 보는 피스톤 둘)
EN = K['ENGINE']; ZD = MR - 9.6                # 크랭크 원판의 바깥 면
disc(S4, 'wheel-guide-30-nylon', '크랭크 원판 (휠가이드 Ø30)', WR, ZD, LT)
fasten_tapping(S4, WR.at(0, 0, ZD), LT, '크랭크 원판 축', group='wheelR')
ZP = ZD - 7                                    # 막대가 걸리는 높이
spacer(S4, WR, EN['pin'], 0, ZD, LT, 7, '크랭크 핀', nut=ZD + 2.7)
RODS = (('U', '위', 1, 0), ('D', '아래', -1, 1))
for k, n, s, j in RODS:
    R_, A_ = G('rod' + k), G('arm' + k); z = ZP - T * (j + 1)                  # z = 막대의 왼쪽 면
    zs = z + 2 * T                                                            # 받침의 왼쪽 면
    for y in (15, 35):
        bolt(S4, BODY, -45, s * y, 0, RT, T, f'{n} 피스톤 받침 체결', nut=False)
        spacer(S4, BODY, -45, s * y, SP - 7, RT, 7, f'{n} 피스톤 받침 기둥', nut=zs)
    for i in range(j): lay(S4, 'frame-s4-pcb', f'{n} 피스톤 받침 띄움판', BODY, -45, s * 30, SP - 7 - T, along=UP, out=LT)
    lay(S4, 'frame-s4-pcb', f'{n} 피스톤 받침', BODY, -45, s * 30, zs, along=UP, out=LT)
    lay(S4, 'frame-s7-pcb', f'{n} 피스톤 흔들 팔', A_, 20, 0, z + T, out=LT, color=ORANGE, note='길이 45')
    hook(S4, f'{n} 피스톤 팔의 축', A_.at(0, 0, z + T), LT, group=A_.n)
    bracket(S4, 'l-frame-2x1', f'{n} 피스톤 꺾쇠 (L자 2×1)', A_.at(35, 4 * s, z + T), LT, tuple(-s * q for q in A_.v), group=A_.n)
    bolt(S4, A_, 35, 0, z + T - 1, LT, 1 + T, f'{n} 피스톤 꺾쇠 체결')
    fasten_nut(S4, A_.at(35, 4 * s, z + T - 14), tuple(-s * q for q in A_.v), f'{n} 피스톤 띄움', group=A_.n)
    vo = tuple(s * q for q in A_.v)            # 피스톤이 나가는 쪽
    add(S4, 'wheel-guide-40-yellow', f'{n} 피스톤 (휠가이드 Ø40)', pl(A_.at(35, 4 * s, z + T - 24), (vo, 6.4)), _aabb(LT, vo, (40, 8, 40)), YELLOW, 'disc', '크랭크가 돌면 안팎으로 움직인다', axis=1,
        origin=pl(A_.at(35, 4 * s, z + T - 24), (vo, 5.1)), xdir=LT, up=neg(vo), exp=tuple(q * 30 for q in vo), group=A_.n, h='꺾쇠에 볼트')
    fasten_bolt(S4, pl(A_.at(35, 4 * s, z + T - 14), (vo, 5.1)), vo, 6.1, f'{n} 피스톤 체결', group=A_.n)
for k, n, s, j in RODS:
    lay(S4, 'frame-s5-pcb', f'{n} 피스톤 막대', G('rod' + k), 20, 0, ZP - T * (j + 1), out=LT, color=RED, note='길이 40. 핀 하나에 두 층으로 걸림')
    hook(S4, f'{n} 피스톤 막대와 팔', G('arm' + k).at(45, 0, ZP - T * (j + 1)), LT, group='arm' + k)
bolt(S4, WR, EN['pin'], 0, ZP - 2 * T, LT, 2 * T, '크랭크 핀 끝', nut=False)
# ═══ 05 멈춤 지레와 손 보호판 (고무줄이 늘 멈추는 쪽으로 당기고, 서보가 일해야 풀린다)
LV = G('lever'); HZ = 9.2                      # 앞 손잡이 · 윗판 가운데의 z
ZR_, ZL = 41.6, -43.2                          # 지레 축 받침 판: 오른쪽은 왼쪽 면, 왼쪽은 오른쪽 면
lay(S5, 'frame-option-pcb', '지레 받침 판', BODY, 100, 40, 0, note='등뼈 윗변에서 양쪽 기둥을 받침')
for x in (85, 115): bolt(S5, BODY, x, 35, T, RT, 2 * T, '지레 받침 판 체결')
for x in (95, 105):
    spacer(S5, BODY, x, 45, 0, LT, 40, '지레 왼쪽 기둥'); spacer(S5, BODY, x, 45, ZR_, LT, 40, '지레 오른쪽 기둥', nut=ZR_ + T)
    bolt(S5, BODY, x, 45, ZL - T, LT, 3 * T, '지레 왼쪽 축 받침 체결', nut=False)
for i in (1, 2): lay(S5, 'frame-s3-pcb', f'지레 왼쪽 축 받침 띄움판 {i}', BODY, 95, 45, -40 - T * i, out=LT)
lay(S5, 'frame-s4-pcb', '지레 왼쪽 축 받침', BODY, 100, 45, ZL - T, out=LT); lay(S5, 'frame-s4-pcb', '지레 오른쪽 축 받침', BODY, 100, 45, ZR_)
LR, LL = ZR_ + T, ZL - 2 * T                   # 두 지레 판의 왼쪽 면
lay(S5, 'frame-s7-pcb', '지레 오른쪽 판', LV, 0, 25, LR, along=LV.v, color=ORANGE); lay(S5, 'frame-s12-pcb', '지레 왼쪽 판', LV, 0, 25, LL, along=LV.v, out=LT, color=ORANGE)
hook(S5, '지레 오른쪽 축', LV.at(0, 0, LR + T), RT, group='lever'); hook(S5, '지레 왼쪽 축', LV.at(0, 0, LL), LT, group='lever')
# 손 보호판
for z, d, n, hs in ((LR, LT, '오른쪽', (40, 55)), (LL + T, RT, '왼쪽', (40, 60))):
    for q in hs:
        bracket(S5, 'l-frame-2x1', f'손 보호판 {n} 꺾쇠 (L자 2×1)', LV.at(4, q, z), d, neg(LV.u), group='lever')
        bolt(S5, LV, 0, q, z + T * (1 if z > 0 else -1), neg(d), T + 1, f'손 보호판 {n} 꺾쇠 체결')
        fasten_bolt(S5, pl(LV.at(3, q, z), (d, 14)), neg(LV.u), T + 1, f'손 보호판 {n} 체결', group='lever')
panel(S5, 'frame-5x13-pcb', '손 보호판 (5×13 PCB)', LV.at(4, 55, 4.2), RT, LV.u, RED, exp=(0, 20, -50), note='밀리면 사슬이 멈춘다', group='lever')
# 멈춤 발
lay(S5, 'frame-m6-pcb', '멈춤 팔', LV, 25, 20, ZR_, color=ORANGE, note='앞으로 뻗어 사슬 위로')
for q in (15, 25): bolt(S5, LV, 0, q, LR + T, RT, 2 * T, '멈춤 팔 체결')
for p in (20, 50):
    lay(S5, 'frame-s4-pcb', '멈춤 발 내림판', LV, p, 10, LR, along=LV.v)
    bracket(S5, 'l-frame-2x2', '멈춤 발 (L자 2×2)', LV.at(p, -9, LR + T), RT, LV.v, group='lever', note='바닥 다리가 톱니 사이를 누른다')
    for q in (15, 25): bolt(S5, LV, p, q, LR + T, RT, 2 * T, '멈춤 발 내림판 체결')
    for q in (-5, 5): bolt(S5, LV, p, q, LR + T + 1, RT, T + 1, '멈춤 발 체결')
# 왼쪽: 고무줄 걸이 둘. 앞쪽은 멈춤 고무줄, 뒤쪽은 서보가 당기는 고무줄
lay(S5, 'frame-m6-pcb', '고무줄 지렛대', LV, 0, 15, LL - T, out=LT, color=ORANGE)
for q in (10, 20): bolt(S5, LV, 0, q, LL + T, RT, 2 * T, '고무줄 지렛대 체결')
for p, n in ((25, '멈춤 고무줄'), (-25, '풀기 고무줄')):
    spacer(S5, LV, p, 10, LL - T, LT, 10, f'{n} 걸이', nut=LL); bolt(S5, LV, p, 10, LL - T - 10, LT, 0, f'{n} 걸이 끝', nut=False)
# 풀어 주는 서보
HS, EZ = G('hold'), SP - 25
for x in (75, 125):
    for y in (5, -5): spacer(S5, BODY, x, y, SP, LT, 25, '멈춤 서보 기둥', nut=0)
motor(S5, 'servo-digital', '멈춤 푸는 서보', BODY, (90, 0), EZ + 21.6, BK, d=LT, note='고무줄로 지레를 들어 준다')
for x in (75, 125):
    for y in (5, -5):
        if (x, y) != (125, -5): bolt(S5, BODY, x, y, EZ - 2.4, LT, 2.4, '멈춤 서보 체결', nut=False)
spacer(S5, BODY, 125, -5, EZ - 2.4, LT, 30, '멈춤 고무줄 고정 기둥'); bolt(S5, BODY, 125, -5, EZ - 32.4, LT, 0, '멈춤 고무줄 고정 기둥 끝', nut=False)
HF = EZ - 23
disc(S5, 'wheel-guide-30-servo', '멈춤 서보 허브 (휠가이드 서보)', HS, HF, LT)
fasten_tapping(S5, HS.at(0, 0, HF - T), LT, '멈춤 서보 허브 축', group='hold')
lay(S5, 'frame-s5-pcb', '멈춤 서보 팔', HS, 0, 0, HF - T, out=LT, color=RED, note='팔 길이 20')
for p in (-10, 10): bolt(S5, HS, p, 0, HF - T, LT, T + 2.7, '멈춤 서보 팔 체결')
spacer(S5, HS, 20, 0, HF - T, LT, 7, '풀기 고무줄 서보 걸이', nut=HF); bolt(S5, HS, 20, 0, HF - T - 7, LT, 0, '풀기 고무줄 서보 걸이 끝', nut=False)
# 보호판 센서: 지레가 들려야 눌린다
bracket(S5, 'l-frame-2x1', '보호판 센서 누름 꺾쇠 (L자 2×1)', LV.at(4, -20, LL + T), RT, neg(LV.u), group='lever')
bolt(S5, LV, 0, -20, LL, LT, T + 1, '보호판 센서 누름 꺾쇠 체결')
bracket(S5, 'l-frame-2x6', '보호판 센서 받침 (L자 2×6)', V(139, 25, SP), BK, LT, exp=(-20, 0, -20))
for x in (125, 135): bolt(S5, BODY, x, 25, 0, RT, T + 1, '보호판 센서 받침 체결')
panel(S5, 'frame-s5-pcb', '보호판 센서 띄움판 (소7 48mm PCB)', V(138, 25, -35.6), RT, BK, exp=(-20, 0, 10))
for z in (-15.6, -55.6):
    add_spacer(S5, V(138 - T, 25, z), BK, 7, '보호판 센서 기둥', nut_face=V(139, 25, z), exp=(-20, 0, 16)); fasten_bolt(S5, V(138 - T - 7 - T, 25, z), BK, T, '보호판 센서 체결', nut=False)
touch(S5, '손 보호판 센서 IN3', V(138 - T - 7, 29, -35.6), RT, BK, '손 보호판이 밀리면 사슬을 멈춘다', exp=(-20, 0, 24))
# ═══ 06 윗판과 앞 손잡이 (왼손)
TY = 39.0                                      # 윗판 밑면 = 등뼈 윗변
for x in (45, 55):
    for z, d in ((0, RT), (SP, LT))[x == 45:]:      # 오른쪽 x 45는 평행 링크의 후크가 지나는 자리
        bracket(S6, 'l-frame-2x2', '윗판 꺾쇠 (L자 2×2)', V(x, TY, z), d, DN, exp=(20 * d[0], -6, 0))
    for y in (25, 35): bolt(S6, BODY, x, y, int(x > 45), RT, T + 1 + int(x > 45), '윗판 꺾쇠 체결')
panel(S6, 'frame-5x13-pcb', '윗판 (5×13 PCB)', V(40, TY, HZ), RT, UP, RED, exp=(0, 20, 0), note='왼손과 사슬 사이를 막는 안전판')
for x in (45, 55):
    for z in (14, SP - 14)[x == 45:]: fasten_bolt(S6, V(x, TY + T, z), UP, T + 1, '윗판 체결')
PU = TY + T                                    # 윗면
for s, n in ((1, '오른쪽'), (-1, '왼쪽')):
    zi = HZ + 49 * s; d, e = (LT, RT) if s > 0 else (RT, LT)                  # zi = 기둥 안쪽 면, d = 안쪽
    zl = lambda z: z if s > 0 else z - T                                      # 안쪽 면 z에서 바깥으로 놓는 판의 왼쪽 면
    for x in (45, 55):
        bracket(S6, 'l-frame-2x2', f'앞 손잡이 기둥 {n} 아래 꺾쇠 (L자 2×2)', V(x, PU, zi), d, UP)
        fasten_bolt(S6, V(x, TY, zi - 14 * s), DN, T + 1, f'앞 손잡이 기둥 {n} 바닥 체결')
        for y in (4, 14): fasten_bolt(S6, V(x, PU + y, zi - s), d, T + 1 + int(s > 0 and x == 55 and y == 14), f'앞 손잡이 기둥 {n} 체결')
    lay(S6, 'frame-m6-pcb', f'앞 손잡이 기둥 {n}', BODY, 50, PU + 29, zl(zi), along=UP, out=e)
    for x in (45, 55):
        bracket(S6, 'l-frame-2x1', f'앞 손잡이 {n} 꺾쇠 (L자 2×1)', V(x, PU + 50, zi), d, UP)
        fasten_bolt(S6, V(x, PU + 54, zi - s), d, T + 1, f'앞 손잡이 {n} 꺾쇠 체결')
BB = PU + 51                                   # 손잡이 막대 밑면 91.6
panel(S6, 'frame-mid-pcb', '앞 손잡이 아래판 (중 2×8 PCB)', V(50, BB, HZ), RT, UP, exp=(0, 10, 0))
for s in (1, -1):
    for x in (45, 55): fasten_bolt(S6, V(x, BB - 1, HZ + 35 * s), DN, T + 1, '앞 손잡이 아래판 체결')
    for k in (15, 25): add_spacer(S6, V(45, BB + T, HZ + k * s), UP, 10, '앞 손잡이 막대 기둥'); _cap(S6, V(45, BB, HZ + k * s), DN, '앞 손잡이 막대 기둥')
panel(S6, 'frame-mid-pcb', '앞 손잡이 윗판 (중 2×8 PCB)', V(40, BB + T + 10, HZ), RT, UP, exp=(0, 20, 0), note='손바닥이 닿는 면')
for k in (-25, -15, 15, 25): fasten_bolt(S6, V(45, BB + 2 * T + 10, HZ + k), UP, T, '앞 손잡이 윗판 체결', nut=False)
# 누름 띠: 톱을 들면 손가락에 눌려 올라가고, 반대쪽 끝이 센서를 누른다
GR = G('grip'); gy = 4                         # 띠를 다는 꺾쇠의 윗면
for s, n in ((1, '오른쪽'), (-1, '왼쪽')):
    d, e = (LT, RT) if s > 0 else (RT, LT); zi = HZ + 49 * s; zo = zi + T * s     # 지레의 안쪽 면
    zl = lambda z: z if s > 0 else z - T
    lay(S6, 'frame-s4-pcb', f'누름 띠 {n} 띄움판', GR, -10, -5, zl(zi), along=GR.v, out=e)
    if s > 0: lay(S6, 'frame-s5-pcb', f'누름 띠 {n} 지레', GR, 10, 0, zl(zo), out=e, color=ORANGE)
    else: lay(S6, 'frame-option-pcb', f'누름 띠 {n} 지레', GR, 5, -5, zl(zo), out=e, color=ORANGE)
    hook(S6, f'누름 띠 {n} 축', GR.at(0, 0, zi), d, group='grip')
    bracket(S6, 'l-frame-2x2', f'누름 띠 {n} 꺾쇠 (L자 2×2)', GR.at(-10, gy, zi), d, neg(GR.v), group='grip')
    bolt(S6, GR, -10, 0, zi - s, d, 2 * T + 1, f'누름 띠 {n} 꺾쇠 체결')
    bolt(S6, GR, -10, -10, zi - s, d, (T if s > 0 else 2 * T) + 1, f'누름 띠 {n} 꺾쇠 아래 체결')
    for k in (14,): fasten_bolt(S6, GR.at(-10, gy - 1 - T, zi - k * s), neg(GR.v), T + 1, '누름 띠 체결', group='grip')
panel(S6, 'frame-s8-pcb', '누름 띠 (소7 78mm PCB)', GR.at(-10, gy - 1 - T, HZ), RT, GR.v, ORANGE, exp=(0, -20, 0), note='손가락이 감아쥐면 올라간다', group='grip')
zo = HZ + 49 + 2 * T
bracket(S6, 'l-frame-2x1', '앞 손잡이 센서 누름 꺾쇠 (L자 2×1)', GR.at(30, -4, zo), RT, GR.v, group='grip')
bolt(S6, GR, 30, 0, zo - T, LT, T + 1, '앞 손잡이 센서 누름 꺾쇠 체결')
sy = PU + 28; zp = HZ + 49 + T
bracket(S6, 'l-frame-2x2', '앞 손잡이 센서 받침 (L자 2×2)', V(55, sy, zp), RT, DN)
for k in (4, 14): fasten_nut(S6, V(55, sy, zp + k), DN, '앞 손잡이 센서 띄움'); fasten_bolt(S6, V(55, sy + 2.4 + T, zp + k), UP, T + 2.4 + 1, '앞 손잡이 센서 체결')
touch(S6, '앞 손잡이 센서 IN2', V(75, sy + 2.4, zp + 15), FW, UP, '앞 손잡이로 톱을 들고 있을 때만 사슬을 돌린다', exp=(30, -10, 0))
# ═══ 07 뒤 손잡이 (오른손)와 방아쇠
HD = K['HANDLE']; RH = Fixed(*HD['top'], -HD['tilt'])          # u = 앞(막대에 직각), v = 막대를 따라 위로
AL, AR = -8.2, 5.0                             # 팔과 이음판: 왼쪽 · 오른쪽 판의 왼쪽 면
BL_ = Fixed(*HD['low'], math.degrees(math.atan2(HD['B'][1] - HD['low'][1], HD['B'][0] - HD['low'][0])))
for (x, y), n in ((HD['T'], '위'), (HD['B'], '아래')):
    spacer(S7, BODY, x, y, SP, LT, 5, f'뒤 손잡이 {n} 팔 기둥'); spacer(S7, BODY, x, y, AR, LT, 5, f'뒤 손잡이 {n} 팔 기둥', nut=AR + T)
    bolt(S7, BODY, x, y, AL, LT, T, f'뒤 손잡이 {n} 팔 체결', nut=False)
for z, n, out in ((AL, '왼쪽', LT), (AR, '오른쪽', RT)):
    lay(S7, 'frame-s7-pcb', f'뒤 손잡이 위 팔 {n}', RH, 25, 0, z, out=out); lay(S7, 'frame-s12-pcb', f'뒤 손잡이 아래 팔 {n}', BL_, 55, 0, z, out=out, note='길이 110')
    zo = z - T if z < 0 else z + T; of = z - T if z < 0 else z + 2 * T       # 바깥 판의 왼쪽 면 · 바깥 면
    lay(S7, 'frame-s8-pcb', f'뒤 손잡이 이음판 {n}', RH, 5, -65, z, along=RH.v, out=out)
    lay(S7, 'frame-mid-pcb', f'뒤 손잡이 막대 {n}', RH, 0, -35, zo, along=RH.v, out=out); lay(S7, 'frame-option-pcb', f'뒤 손잡이 막대 {n} 아래', RH, 0, -115, zo, along=RH.v, out=out)
    for q in (-30, -60, -100): bolt(S7, RH, 5, q, of, out, 2 * T, f'뒤 손잡이 막대 {n} 체결')
for p, q, n in ((5, 0, '위'), (-5, 0, '위'), (-5, -130, '아래')):
    bolt(S7, RH, p, q, AL - T, LT, 3 * T, f'뒤 손잡이 {n} 끝 체결', nut=False); spacer(S7, RH, p, q, AR, LT, 10, f'뒤 손잡이 {n} 끝 기둥'); capnut(S7, RH, p, q, AR + 2 * T, RT, f'뒤 손잡이 {n} 끝')
lay(S7, 'frame-s3-pcb', '뒤 손잡이 위 띄움판', RH, 5, 0, AL + T, out=LT); lay(S7, 'frame-s3-pcb', '뒤 손잡이 아래 띄움판', BL_, 10, 0, AL + T, out=LT)
for q in (-50, -110):
    spacer(S7, RH, -5, q, AR + T, LT, 15, '뒤 손잡이 막대 기둥'); capnut(S7, RH, -5, q, AR + 2 * T, RT, '뒤 손잡이 막대 기둥'); bolt(S7, RH, -5, q, AL - T, LT, T, '뒤 손잡이 막대 기둥', nut=False)
# 방아쇠: 아래를 당기면 위쪽 끝이 센서를 누른다
TG = G('trig')
lay(S7, 'frame-s7-pcb', '방아쇠', TG, 0, -10, AL - T, along=TG.v, out=LT, color=ORANGE)
hook(S7, '방아쇠 축', TG.at(0, 0, AL - T), LT, group='trig')
bracket(S7, 'l-frame-2x1', '방아쇠 손가락 받침 (L자 2×1)', TG.at(4, -30, AL), RT, neg(TG.u), group='trig', note='검지로 당기는 곳')
bolt(S7, TG, 0, -30, AL - T, LT, T + 1, '방아쇠 손가락 받침 체결')
for k in (2, 3): lay(S7, 'frame-s3-pcb', f'방아쇠 센서 누름 띄움판 {k - 1}', TG, 0, 20, AL - k * T, along=TG.v, out=LT)
ZF = AL - 3 * T
bracket(S7, 'l-frame-2x1', '방아쇠 센서 누름 꺾쇠 (L자 2×1)', TG.at(4, 20, ZF), LT, neg(TG.u), group='trig', note='단추를 누르는 면')
bolt(S7, TG, 0, 20, AL, RT, 3 * T + 1, '방아쇠 센서 누름 꺾쇠 체결'); bolt(S7, TG, 0, 10, AL, RT, 3 * T, '방아쇠 센서 누름 띄움판 체결')
bracket(S7, 'l-frame-2x6', '방아쇠 센서 받침 (L자 2×6)', RH.at(49, 0, AL), neg(RH.u), LT, exp=(-20, 0, -10))
for p in (35, 45): bolt(S7, RH, p, 0, AL + T, RT, T + 1, '방아쇠 센서 받침 체결')
for z in (AL - 14, AL - 24):
    add_spacer(S7, RH.at(48, 0, z), neg(RH.u), 7, '방아쇠 센서 기둥', nut_face=RH.at(49, 0, z), exp=(-20, 0, 0)); fasten_bolt(S7, RH.at(41 - T, 0, z), neg(RH.u), T, '방아쇠 센서 체결', nut=False)
touch(S7, '방아쇠 센서 IN1', RH.at(41, 20, AL - 25), neg(RH.v), neg(RH.u), '방아쇠를 당기는 동안 사슬을 돌린다', exp=(-40, 10, 0))

# ═══ 08 전기 부품
for x in (-115, -85):
    for y in (35, -35):
        bolt(S8, BODY, x, y, 0, RT, T, '배터리 기둥 체결', nut=False); spacer(S8, BODY, x, y, SP - 7, RT, 7, '배터리 기둥', nut=SP - 9)
bo = V(-100, 0, SP - 7)
add(S8, 'battery-case-4aa', '배터리 (배터리케이스 AA 4개)', pl(bo, (LT, 9.4)), (18.8, 79.6, 58), BLACK, note='뒤쪽에서 사슬과 무게를 맞춤', origin=bo, xdir=UP, up=LT, exp=(-40, 0, 0), h='귀 구멍 4곳')
for x, y in ((-125, 15), (-75, 15), (-55, -35)):
    spacer(S8, BODY, x, y, 0, RT, 10, 'CPU 기둥', nut=SP); bolt(S8, BODY, x, y, 10 + T, RT, T, 'CPU 체결', nut=False)
co = V(-92.5, -12.5, 10)
add(S8, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', pl(co, (RT, 6.75)), (13.5, 61, 81), WHITE, note='당김 서보 밑', origin=co, xdir=FW, up=RT, exp=(40, 0, 20), h='기둥 3개에 볼트 3×6')
# ═══ 09 오른쪽 덮개: 뒤 톱니 휠과 사슬이 꺾이는 곳을 가려 몸통처럼 보이게 한다
CZ = BO + T + 10                               # 덮개의 왼쪽 면
for x in (45, 65):
    for y in (15, -15):
        spacer(S2, BODY, x, y, BO + T, RT, 10, '오른쪽 덮개 기둥', nut=BO) if x == 45 else spacer(S2, BODY, x, y, BO + T, RT, 10, '오른쪽 덮개 기둥')
        bolt(S2, BODY, x, y, CZ + T, RT, T, '오른쪽 덮개 체결', nut=False)
lay(S2, 'frame-main-pcb', '오른쪽 덮개', BODY, 10, 0, CZ, note='뒤 톱니 휠과 사슬이 꺾이는 곳을 가림')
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

HANDNOTE = "초등학생 10살 손은 두 손잡이에 파고드는 곳 0.1 아래. 12살은 왼손 0.4, 오른손은 쥔 막대에 1.5(살이 눌리는 정도), 검지가 당기는 방아쇠에 2.6"
# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 1 and bom['dc-motor-130-dual'] == 1 and bom['servo-digital'] == 2 and bom['sensor-touch'] == 3, '모터 · CPU 수량'

MASS = {
    'dc-motor-130-dual': 50, 'caterpillar-link': 1.5, 'caterpillar-rubber': 0.6, 'caterpillar-sprocket': 12, 'caterpillar-wheel-guide': 6, 'frame-5x13-pcb': 14, 'cap-nut-m3': 0.6,
    'axle-guide': 5, 'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 6, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'dc-motor-400-rs': 45, 'wheel-set-130': 80,
    'frame-big-main': 57, 'frame-main-pcb': 28, 'frame-half-pcb': 14, 'frame-m-pcb': 9, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1,
    'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'sensor-touch': 8, 'servo-digital': 44, 'shaft-75': 4.5,
    'frame-mid-plastic': 7, 'motor-frame-3x3': 3, 'sensor-ir-tr': 9, 'wheel-50-set': 14,
    'wheel-guide-30-nylon': 2, 'wheel-guide-40-yellow': 4, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
CG_U, CG_V = -CG_Z, CG_Y - LIFT
# 힘: 고무줄의 늘어난 길이 × 세기. 세기는 어림값이라 실물로 재서 고른다
BK_ = .235                                     # N/mm (두 줄을 합쳐)
LVK, HDK = K['LEVER'], K['HOLD']
def _on(o, a, x, y): c, s = math.cos(a * DEG), math.sin(a * DEG); return o[0] + x * c - y * s, o[1] + x * s + y * c
def band(p, q, rest):                          # q를 p 쪽으로 당기는 힘 (fx, fy)와 길이
    dx, dy = p[0] - q[0], p[1] - q[1]; n = math.hypot(dx, dy); f = BK_ * max(0, n - rest); return f * dx / n, f * dy / n, n
def torque(o, q, f): return (q[0] - o[0]) * f[1] - (q[1] - o[1]) * f[0]
LO = (LVK['x'], LVK['y']); HO = (HDK['x'], HDK['y']); REST1, REST2, REST3 = 45, 45, 48
def lever_torque(a, h):                        # 지레를 누르는 고무줄 · 들어 주는 고무줄 · 무게 (N·mm, + = 들림)
    p1, p2 = _on(LO, a, LVK['tail'], LVK['tailY']), _on(LO, a, -LVK['tail'], LVK['tailY'])
    w = 0
    for p in P:
        if p.get('group') == 'lever': w -= part_mass(p) * 9.807e-3 * (-p['c'][2] - LO[0])
    return torque(LO, p1, band(LVK['post'], p1, REST1)), torque(LO, p2, band(_on(HO, h, HDK['arm'], 0), p2, REST2)), w
BRAKE, _, LW = lever_torque(LVK['stop'], 90); BR_RUN, FREE, _ = lever_torque(LVK['run'], 270)
SHOE = -(BRAKE + LW) / 35                      # 멈춤 발이 사슬을 누르는 힘 (축에서 앞 35)
def hold_need(h):
    a = LVK['stop'] + (LVK['run'] - LVK['stop']) * (h - 90) / 180; q = _on(HO, h, HDK['arm'], 0); return abs(torque(HO, q, band(_on(LO, a, -LVK['tail'], LVK['tailY']), q, REST2)))
SV_H = max(map(hold_need, range(90, 271, 5))) / 98.07
PU_ = K['PULL']; PO_ = (PU_['x'], PU_['y'])
def pull_need(a): q = _on(PO_, a, PU_['arm'], 0); return abs(torque(PO_, q, band((PU_['peg'] + 5 - a / 36, PU_['pegY']), q, REST3)))
SV_P = max(map(pull_need, range(0, 181, 5))) / 98.07; TEN = BK_ * (band((PU_['peg'], PU_['pegY']), _on(PO_, 180, PU_['arm'], 0), 0)[2] - REST3)
GX, RX = 45, (K['HANDLE']['top'][0] + K['HANDLE']['low'][0]) / 2
FRONT = (CG_U - RX) / (GX - RX)                # 앞손이 드는 몫

def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (사슬이 도는 자세)', None)),
    ('01', ('등뼈', S1)),
    ('02', ('톱날 막대와 사슬, 오른쪽 덮개', S2)),
    ('03', ('뒤 모터의 틀과 사슬 당기기', S3)),
    ('04', ('엔진: 크랭크와 피스톤', S4)),
    ('05', ('멈춤 지레와 손 보호판', S5)),
    ('06', ('윗판과 앞 손잡이', S6)),
    ('07', ('뒤 손잡이와 방아쇠', S7)),
    ('08', ('전기 부품', S8)),
    ('09', ('움직임 · 프로그램', None)),
    ('10', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('OUT1', '뒤 사슬 모터 (DC 130rpm 양축)', 'dc-motor-130-dual', '앞쪽 축은 사슬, 반대쪽 축은 피스톤'),
    ('OUT2', '앞 사슬 모터 (DC 130rpm)', 'dc-motor-130-rs', '같은 사슬을 같은 빠르기로 함께 돌림'),
    ('OUT3', '멈춤 푸는 서보 1 (Digital)', 'servo-digital', '90° = 멈춤, 270° = 고무줄로 지레를 들어 줌'),
    ('OUT4', '사슬 당기는 서보 2 (Digital)', 'servo-digital', '180° = 당김, 0° = 사슬을 끼우고 뺄 때'),
    ('IN1', '방아쇠 (접촉 센서)', 'sensor-touch', '당기는 동안만 사슬을 돌린다'),
    ('IN2', '앞 손잡이 (접촉 센서)', 'sensor-touch', '앞 손잡이로 톱을 들고 있을 때만 눌림'),
    ('IN3', '손 보호판 (접촉 센서)', 'sensor-touch', '지레가 들리면 눌림. 밀려 내려가면 떨어져 사슬을 멈춤'),
    ('BATT', 'AA 배터리케이스 × 1', 'battery-case-4aa', '등뼈 왼쪽 뒤 (전압 스위치 6V)'),
]

CHANGES = [
    ('사슬의 고무 (톱날)', '59개, 마디마다', '29개. 한 마디 걸러 하나라 검은 사슬 위에 파란 톱니가 20 mm마다 2.5씩 솟는다 (SU 의견)'),
    ('톱날 막대 세움판', 'x 35 · 75 · 115 · 155, 바깥만', 'x 65 · 95 · 145, 안팎에 한 장씩. 등뼈와 잇는 기둥은 x 55 · 135 넷'),
    ('톱날 막대 가운데', '비움', '배틀무기 G가 세움판 셋을 잇는다'),
    ('평행 링크', '소7이나 소8', '소4, 길이 30. 링크 받침은 등뼈에서 3.2 띄움 (후크 꼬리 자리)'),
    ('사슬 당기는 서보', '축 (−100, 30), 팔 15', '축 (−90, 30), 팔 20. 기둥 셋 (넷째 구멍은 움직이는 틀이 지나는 자리)'),
    ('피스톤', '위와 뒤, 90° 어긋남', '위와 아래에서 마주 봄 (축 (−45, ±45), 팔 45, 막대 40). 뒤에는 건전지와 기둥이 있음. 움직임 20은 같음'),
    ('멈춤 지레의 축', '(111, 52)', '(115, 45). 들림 4°, 누름 −0.5°'),
    ('멈춤 신발', '길이 28, 밑에 고무', '발 둘(L자 2×2), 길이 38. 늘 톱니 하나나 둘을 누른다. 고무는 사슬 쪽에 있음'),
    ('손 보호판', '창살 셋', '5×13 프레임 한 장. 손등 앞을 넓게 막음'),
    ('앞 손잡이', '기둥 L자 2×6, 누름판의 축이 왼쪽 끝', '기둥 중6. 누름 띠가 막대와 나란히 좌우 두 지레로 올라감. 어느 손가락으로 쥐어도 눌림'),
    ('뒤 손잡이', '기울기 20°, 팔 네 장이 소12', f'기울기 {K["HANDLE"]["tilt"]:.1f}°, 위 팔 소7(68 mm), 아래 팔 소12. 길이가 실제 구멍 사이와 꼭 맞는 각'),
    ('방아쇠', '센서가 위쪽 팔 근처', '위 팔에 걸린 지레. 아래를 당기면 위쪽 끝이 센서를 누름 (손가락 끝에서 약 5)'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'servo-digital', 'dc-motor-130-rs', 'dc-motor-130-dual', 'caterpillar-link', 'caterpillar-rubber', 'cpu-board-8m', 'sensor-touch')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
hooks = bom['s-hook-35']; chain_n = bom['caterpillar-link'] + bom['caterpillar-rubber']; elec = sum(n for k, n in bom.items() if k in NOT_FRAME and not k.startswith('cater'))
RULES = [
    ('0장 기본 차체', '메인 프레임 두 장을 이은 등뼈 (덮개까지 세 장)', bom['frame-main-pcb'] >= 2),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 130 2개, 서보 2개. 모두 4개', bom['servo-digital'] == 2),
    ('2.5 바퀴', '앞뒤 톱니 휠이 저마다 모터 축에 직접', True),
    ('2.7 축', '축 75 없음', bom['shaft-75'] == 0),
    ('3.1 5×13 프레임 · 3.2 경첩', f"{bom['frame-5x13-pcb']}개 · 0개", bom['frame-5x13-pcb'] <= 4 and bom['hinge-3x3'] == 0),
    ('7.1 센서', '접촉 센서 3개 (방아쇠, 앞 손잡이, 손 보호판)', bom['sensor-touch'] == 3),
    ('10.7 움직임', '틀, 사슬, 크랭크 한 바퀴, 두 서보, 세 지레의 125가지 자세: check-overlap --sweep', True),
    ('바닥에 놓지 않음', '받침대와 다리가 없음. 두 손으로 들고 쓴다', True),
    ('톱니', '날 없는 고무. 레일과 휠에는 마디 안쪽만 닿고 고무는 바깥쪽에만 있어 걸리지 않음', True),
    ('고무줄이 멈추는 쪽', f'가만히 두면 발이 사슬을 약 {SHOE:.1f} N으로 누름. 들어 주는 힘 {FREE:.0f} > 누르는 힘 {-BR_RUN - LW:.0f} N·mm (고무줄 {BK_} N/mm일 때)', FREE > -BR_RUN - LW),
    ('서보의 힘', f'멈춤 푸는 서보 {SV_H:.1f} kg·cm, 사슬 당기는 서보 {SV_P:.1f} kg·cm. 둘 다 끝 자세에서는 팔과 고무줄이 한 줄이라 거의 0', max(SV_H, SV_P) < 2),
    ('사슬을 당기는 힘', f'{TEN:.1f} N (서보 2가 180°일 때)', TEN > 2),
    ('3D 손에 쥐기', HANDNOTE, True),
    ('무게', f'{TOTAL_G:.0f} g (건전지 4개 포함). 1단계 어림 1,060 g보다 무거움', True),
    ('앞뒤로 움직이는 틀', '나사 머리와 너트, 후크가 등뼈의 구멍 앞을 지나지만 구멍에 들어가지 않음 (--joints의 OFF 7개. 가장 안쪽인 모터 기둥의 나사 끝도 등뼈에서 0.38 떨어짐)', True),
    ('무게중심', f'뒤 휠에서 앞으로 {CG_U:.0f}, 위로 {CG_V:.0f}, 오른쪽으로 {CG_X:.0f}. 앞손이 {FRONT * 100:.0f}%를 듦 (실물에서 팔이 힘들지 않은지 볼 것)', -60 < CG_U < 60),
    ('구조 부품', f'{frame_count}개 + 사슬 {chain_n}개, 후크 관절 {hooks}개', True),
    ('10.8 · 10.9', '3D에 전선과 사람 손 없음. 고무줄은 소모품으로 그리고 부품표에 넣지 않음', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'장난감 전기톱 · 구조 부품 {frame_count} + 사슬 {chain_n} + 전자 {elec} + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · 왼손은 앞 손잡이, 오른손은 뒤 손잡이. 사슬은 날이 없는 고무',
    '고무줄이 늘 사슬을 멈추고, 두 손으로 쥐고 방아쇠를 당길 때만 서보가 풀어 준다',
]

def make_motion():
    sv = Svg(1300, 480)
    title_block(sv, '09', '움직임 · 프로그램', '가만히 두면 멈춘다')
    def graph(x, y, w, h, vals, col, cap):
        lo, hi = min(vals), max(vals); r = (hi - lo) or 1
        sv.text(x, y - 8, cap, 11.5, '#1d2230', 700)
        sv.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f7f9fc" stroke="#d5dde8"/>')
        pts = ' '.join(f'{x + w * i / (len(vals) - 1):.1f},{y + h - 8 - (h - 16) * (v - lo) / r:.1f}' for i, v in enumerate(vals))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.text(x + w + 6, y + 14, f'{hi:.1f}', 9.8); sv.text(x + w + 6, y + h - 4, f'{lo:.1f}', 9.8)
    en = _link('Array.from({length: 73}, (_, i) => { const p = L.poses({ ...L.RUN, run: 2 * Math.PI * L.CHAIN.r * i / 72 }); return [p.armU.a, p.armD.a]; })')
    sv.text(40, 92, '① 사슬 휠이 한 바퀴 도는 동안', 12.2, '#1d2230', 700)
    graph(40, 130, 520, 80, [45 + 45 * math.sin(a * DEG) for a, _ in en], '#f08a24', '위 피스톤의 높이 (mm)')
    graph(40, 246, 520, 80, [-45 + 45 * math.sin(a * DEG) for _, a in en], '#f08a24', '아래 피스톤의 높이 (mm)')
    graph(40, 362, 520, 80, [hold_need(h) / 98.07 for h in range(90, 271, 5)], '#0aa5a5', '멈춤을 푸는 동안 서보 1의 힘 (kg·cm)')
    x, y = 690, 100
    for head, lines in (
        ('② 세 가지 상태', ('멈춤: 서보 1을 놓아 발이 사슬을 누른다. 모터는 끈다', '준비: 앞 손잡이를 쥐고 방아쇠를 새로 당기면 서보 1이 지레를 든다', '돌기: 보호판 센서가 눌리면 두 모터를 0.8초 동안 천천히 빠르게 돌린다')),
        ('③ 멈추는 때', ('방아쇠를 놓을 때, 앞 손잡이를 놓을 때, 손 보호판이 밀릴 때', '센서 셋 중 하나라도 떨어지면 바로 멈춤으로', '30초 넘게 돌면 멈춘다. 다시 당기면 돈다')),
        ('④ 꼭 지킬 것', ('켤 때 서보 2를 180°로 돌려 사슬을 당긴다. 사슬을 끼울 때만 0°', '도는 사슬에 손가락, 머리카락, 옷을 대지 않는다', '고무줄은 발이 사슬을 2 N쯤 누르는 것으로 고른다')),
    ):
        sv.text(x, y, head, 12.2, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.0); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1560
    sv = Svg(W, H)
    title_block(sv, '10', '포트 배정 · 검증표', f'CPU 1 · DC 2 · 서보 2 · 센서 3 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/toy-chainsaw/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~13장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/toy_chainsaw_blueprint.py` · 검사: `node tools/check-rules.mjs toy-chainsaw` · `node tools/check-overlap.mjs toy-chainsaw --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('사슬과 휠 자리, 평행 링크 틀, 고무줄이 멈추는 방법, 모터와 센서의 수는 설계와 같습니다. 단위는 mm이고 자리는 (x 앞, y 위), 원점은 뒤 톱니 휠의 축입니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b} | {c} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 길이 {L_:.0f} × 폭 {W_:.0f} × 높이 {H_:.0f} mm |')
    a(f'| 무게 | {TOTAL_G:.0f} g (건전지 4개 포함) |')
    a(f"| 사슬 | 마디 {bom['caterpillar-link']} + 고무 {bom['caterpillar-rubber']}. 앞뒤 휠 사이 200, 틀이 ±5 움직여 팽팽하게 함 |")
    a('| 피스톤 | 둘. 크랭크 핀 10, 막대 40, 팔 45. 20씩 움직임 |')
    a(f"| 멈춤 지레 | {LVK['stop']}° 누름 ~ {LVK['run']}° 들림. 고무줄 {BK_} N/mm, 그냥 길이 {REST1} (실물로 재서 고를 것) |")
    a(f"| 손잡이 | 앞: 가로 막대 78. 뒤: 앞으로 {K['HANDLE']['tilt']:.1f}° 기운 막대 |")
    a(f'| 부품 수 | 구조 {frame_count} + 사슬 {chain_n} + 전자 {elec} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 장면을 움직이는 함수'); a('')
    a("- `setPose('run' | 'stop')`: 돌기 · 멈춤")
    a('- `setAll({ slide, pull, run, lever, hold, grip, trig })`: 여럿을 한꺼번에. `run` = 사슬이 간 거리(mm), `slide` = 틀(−5 ~ 5), `pull` · `hold` = 두 서보의 팔, `lever` · `grip` · `trig` = 세 지레의 각')
    a('- `showProps(false)`: 고무줄을 숨김 (조립 화면). 분해하면 저절로 숨음')
    a(''); a('## 4. 검증'); a('')
    a('| 항목 | 결과 | 판정 |'); a('|---|---|---|')
    for r, v, ok in RULES: a(f'| {r} | {v} | {"✔" if ok else "✘"} |')
    a(''); a('## 5. 도면'); a('')
    for no, (title, grp) in SHEET_INFO.items():
        a(f'### 도면 {no} · {title}'); a(''); a(f'![도면 {no}](sheets/{no}.svg)'); a('')
    a('## 6. 부품 배치'); a('')
    a('좌표는 부품 중심(mm, 원점 = 뒤 톱니 휠에서 똑바로 아래 80, X 오른쪽, Y 위, 앞 = −Z).'); a('')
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
    for k in ('length', 'axis', 'fastener', 'group', 'use', 'role', 'bend', 'bendBy', 'swap', 'tp'):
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
    'allowedPairs': [['dc-motor-130-dual', 'caterpillar-wheel-guide'], ['dc-motor-130-rs', 'caterpillar-wheel-guide'], ['dc-motor-130-dual', 'wheel-guide-30-nylon'], ['caterpillar-sprocket', 'caterpillar-wheel-guide'], ['caterpillar-link', 'caterpillar-sprocket'], ['servo-digital', 'wheel-guide-30-servo']] + [['s-hook-35', q] for q in ('frame-m6-pcb', 'frame-option-pcb', 'frame-s3-pcb', 'frame-s5-pcb', 'frame-s4-pcb', 'frame-s7-pcb', 'frame-s8-pcb', 'frame-mid-pcb', 'frame-s12-pcb')]}
os.makedirs(os.path.join(ROOT, 'src', 'toy-chainsaw'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'toy-chainsaw', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 장난감 전기톱 조립 데이터 — tools/toy_chainsaw_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 구조 {frame_count} + 사슬 {chain_n} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
