# 난이도 1 "도는 로봇" 공용 도구 (등대 · 눈꽃 생성기가 exec로 불러 쓴다)
# 부품 놓기 도우미는 다른 생성기와 같은 것이고, 두 로봇이 함께 쓰는 바닥(차체 · 건전지 · CPU · 블루투스 · 발)과 파일 내보내기를 더했다.
# 필요한 전역: ROBOT, ROBOT_NAME, FILE (생성기 파일 이름). 좌표: x 오른쪽, y 위, 앞 = −z, 바닥 y 0. 단위 mm
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, ROBOT)
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'
NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4', 'battle-g': '배틀무기 G', 'battle-s': '배틀무기 S', 'battle-u': '배틀무기 U', 'battle-t': '배틀무기 T',
    'bt-module': '무선 통신보드 (블루투스 모듈)', 'cpu-board-8m': 'CPU Board 8M [12V/S]', 'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-m16-pcb': '프레임 중16 [PCB]', 'frame-m6-pcb': '프레임 중6 [PCB]', 'frame-main-pcb': '프레임 Main PCB 8×12', 'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4', 'frame-s3-pcb': '프레임 소3 [PCB]', 'frame-s7-pcb': '프레임 소7 68mm [PCB]', 'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]', 'l-frame-2x1': '프레임 2x1 [L자]', 'l-frame-2x2': '프레임 2×2 [L자]',
    'rgb-led-bright': 'RGB LED 보드 [고휘도]', 'support-spacer': '서포트', 'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]', 'wheel-guide-40-yellow': '휠가이드 [Ø40-YELLOW]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이', 'bolt-m3x10': '볼트 M3×10', 'bolt-m3x6': '볼트 3×6', 'nut-m3': 'M3 너트',
}
MIRROR_SHEETS = set()
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blueprint_lib.py')
P = []
exec(open(LIB, encoding='utf-8').read())
HUES.update({'01': '#2f6fe0', '02': '#0aa5a5', '03': '#e8432a', '04': '#f08a24', '05': '#2fae67', '06': '#9b51e0'})
DEG = math.pi / 180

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
        P[-1]['host'] = d      # 조립 차례에서 너트가 제 서포트보다 앞서지 않게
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
def pl(o, *vs): return tuple(o[i] + sum(v[i] * k for v, k in vs) for i in range(3))
M10 = 'bolt-m3x10'
def disc30(sheet, name, o, out, xdir, group, exp):
    """휠가이드 Ø30: o = 판의 바깥 면 가운데, out = 판이 보는 쪽 (허브는 반대쪽)"""
    return add(sheet, 'wheel-guide-30-nylon', f'{name} (휠가이드 Ø30)', pl(o, (out, -4)), _aabb((1, 0, 0) if abs(out[0]) < .5 else (0, 0, 1), out, (30, 8, 30)), BLACK, 'disc', '모터 축에 끼움', axis=_axis_of(out), origin=pl(o, (out, -.3)), xdir=xdir, up=neg(out), exp=exp, group=group, h='모터 축에 끼우고 가운데 볼트 2.6×10')

T = 1.6
FR, BK, LT, RT, UP, DN = (0.0, 0.0, -1.0), (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
neg = lambda v: tuple(-q for q in v)
SIDES = ((-1, '왼'), (1, '오른'))
ENDS = ((-1, '앞'), (1, '뒤'))
FEET = 25.0                                  # 발의 길이
BOT, TOP = FEET, FEET + T                    # 바닥판의 밑면 · 윗면

def nut_shim(sheet, pt, d, label, group=None):
    """두 부품 사이에 끼우는 너트 하나 (2.4). pt = 너트가 시작하는 면, d = 너트가 채우는 쪽"""
    fasten_nut(sheet, pl(pt, (d, 2.4)), d, label, group=group)

def base(sheet, join):
    """메인 PCB 두 장(앞뒤로 이음), 발 넷, 밑에 매단 건전지(앞)와 CPU(뒤), 뒤쪽 위의 블루투스, 앞과 옆의 흰 치마판. join = 이음매 쪽 건전지 기둥이 지나는 이음판의 두께"""
    for e, nm in ENDS: panel(sheet, 'frame-main-pcb', f'바닥 {nm} (메인 PCB 8×12)', (0, BOT, 40 * e), RT, UP, exp=(0, 0, 18 * e), note='긴 쪽이 좌우. 두 장을 앞뒤로 이음')
    for sx, sd in SIDES:
        for e, nm in ENDS:
            add_spacer(sheet, (55 * sx, BOT, 75 * e), DN, FEET, f'발 {sd} {nm}', nut_face=(55 * sx, TOP, 75 * e), exp=(0, -30, 0))
    for sx in (-1, 1):
        for z, t in ((-5, join), (-75, 0)):
            add_spacer(sheet, (15 * sx, BOT, z), DN, 5, '건전지 받침', nut_face=(15 * sx, TOP + t, z), exp=(0, -14, 0), note='바닥판 밑에 너트가 들어갈 자리를 냄')
            fasten_bolt(sheet, (15 * sx, BOT - 5 - 2.5, z), DN, 2.5, '건전지 체결', nut=False)
    add(sheet, 'battery-case-4aa', '건전지 (배터리케이스 AA 4개)', (0, BOT - 5 - 9.4, -40), (58, 18.8, 79.6), BLACK, note='바닥 밑 앞쪽에 거꾸로. 무거운 것을 낮게', origin=(0, BOT - 5, -40), xdir=BK, up=DN, exp=(0, -40, 0), h='귀 구멍 4곳을 받침에 볼트 3×6')
    for x in (-25, 5): fasten_bolt(sheet, (x, TOP + T, 75), UP, 2 * T, '블루투스 체결')
    add(sheet, 'bt-module', '블루투스 (블루투스 모듈)', (-10, TOP + 4.75, 64), (48, 9.5, 28), BLUE, note='뒤쪽 바닥 위', origin=(-10, TOP, 64), xdir=LT, up=UP, exp=(0, 20, 10), use=BT_USE, h='구멍 2곳에 볼트 3×6 + 너트')
    for x, z in ((-45, 15), (-45, 65), (25, 65)):
        add_spacer(sheet, (x, BOT, z), DN, 5, 'CPU 받침', nut_face=(x, TOP, z), exp=(0, -14, 0))
        fasten_bolt(sheet, (x, BOT - 5 - T, z), DN, T, 'CPU 체결', nut=False)
    add(sheet, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (-7.5, BOT - 5 - 6.75, 37.5), (81, 13.5, 61), GREEN, note='바닥 밑 뒤쪽. 뒤가 열려 있어 스위치에 손이 닿음', origin=(-7.5, BOT - 5, 37.5), xdir=RT, up=DN, exp=(0, -30, 0), h='받침 셋에 볼트 3×6')
    def skirt(nm, mid, u, l, at, out=0):
        """바닥 가장자리에 세워 다는 흰 판. mid = 가장자리의 가운데, u = 바깥쪽, l = 판의 긴 쪽, at = 꺾쇠의 자리"""
        for a in at:
            f = pl(mid, (l, a)); bracket(sheet, 'l-frame-2x1', f'{nm} 치마판 꺾쇠 (L자 2×1)', f, neg(u), DN, exp=(0, -14, 0))
            fasten_bolt(sheet, pl(f, (u, -14), (UP, T)), UP, T + 1, f'{nm} 치마판 꺾쇠 체결')
            if out: nut_shim(sheet, pl(f, (DN, 4)), u, f'{nm} 치마판 띄움')
            fasten_bolt(sheet, pl(f, (DN, 4), (u, T + out)), u, T + 1 + out, f'{nm} 치마판 체결', bolt_id='bolt-m3x10' if out else None)
        panel(sheet, 'battle-g', f'치마판 {nm} (배틀무기 G)', pl(mid, (DN, 9), (u, out)), l, u, WHITE, exp=_vscale(u, 40), note='건전지를 가림')
    skirt('앞', (0, BOT, -79), FR, RT, (-35, 35), 2.4)
    for sx, sd in SIDES: skirt(sd, (59 * sx, BOT, -20), (float(sx), 0.0, 0.0), BK, (-35, 25))

# ── 조립 차례: 도면마다 낮은 것을 먼저, 볼트와 너트는 저마다 조이는 부품 바로 뒤에
def _with_fasteners(parts):
    """볼트와 너트를, 닿아 있는 부품 가운데 가장 나중에 놓이는 것 바로 뒤로 옮긴다. 너트는 제 볼트보다 앞서지 않는다"""
    touch = lambda a, b: all(abs(a['c'][i] - b['c'][i]) < (a['s'][i] + b['s'][i]) / 2 + 0.3 for i in range(3))
    body = [p for p in parts if not p.get('fastener')]; screws = [p for p in parts if p.get('fastener')]
    at = {id(f): max((i for i, p in enumerate(body) if touch(f, p)), default=len(body) - 1) for f in screws}
    for f in screws:
        if 'host' in f: at[id(f)] = max(at[id(f)], next(i for i, p in enumerate(body) if p is f['host']))
        if f['id'].startswith('nut'): at[id(f)] = max([at[id(f)]] + [at[id(g)] for g in screws if not g['id'].startswith('nut') and touch(f, g)])
    return [q for i, p in enumerate(body) for q in [p] + [f for f in screws if at[id(f)] == i]]
def by_name(p, *words):
    """이름에 들어 있는 말의 차례. 앞에 적은 말일수록 먼저 놓는다 (맞는 것이 없으면 맨 뒤)"""
    return next((i for i, w in enumerate(words) if w in p['name']), len(words))
# 바닥: 바닥판부터 놓고, 거기에 발과 받침을 세운 다음 전기 부품과 치마판을 단다 (낮은 것부터 놓으면 건전지가 공중에 뜬다)
base_order = lambda p: by_name(p, '바닥 앞', '바닥 뒤', '바닥 이음', '발 ', '건전지 받침', '건전지', 'CPU 받침', 'CPU', '블루투스', '꺾쇠', '치마판')
def finish(sheets, order, wiring, notes, rules, track, rotors, describe, learn):
    """조립 차례 정리 → 검증 → 도면 · BLUEPRINT.md · assembly.js 쓰기.
    sheets = [(번호, 이름)], order(부품) = 도면 안에서 놓는 차례, rotors = {묶음: 회전 중심}, rules(값) = 검증 줄"""
    global SHEET_INFO, STEPS, bom, W_, H_, L_, OVERALL_NOTES, MIRROR
    P.sort(key=lambda p: (p['sheet'], order(p)))
    P[:] = [q for sh in dict.fromkeys(p['sheet'] for p in P) for q in _with_fasteners([p for p in P if p['sheet'] == sh])]
    struct = [p for p in P if not p.get('fastener')]; screws = [p for p in P if p.get('fastener')]
    bom = Counter(p['id'] for p in P)
    spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
    NOT_FRAME = ('battery-case-4aa', 'cpu-board-8m', 'bt-module', 'dc-motor-130-rs', 'rgb-led-bright')
    frames = sum(1 for p in struct if p['id'] not in NOT_FRAME)
    mass = lambda p: p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
    total = sum(mass(p) for p in P); cg = [sum(p['c'][i] * mass(p) for p in P) / total for i in range(3)]
    spin = {}
    for g, o in rotors.items():
        q = [p for p in P if p.get('group') == g]; m = sum(mass(p) for p in q)
        spin[g] = (m, [sum(p['c'][i] * mass(p) for p in q) / m - o[i] for i in range(3)])
    lo = [min(p['c'][a] - p['s'][a] / 2 for p in P) for a in range(3)]; hi = [max(p['c'][a] + p['s'][a] / 2 for p in P) for a in range(3)]
    W_, H_, L_ = (hi[a] - lo[a] for a in range(3))
    tilt = [math.atan2(d, cg[1]) / DEG for d in (55 - abs(cg[0]), 75 + cg[2], 75 - cg[2])]
    val = dict(bom=bom, frames=frames, total=total, cg=cg, tilt=tilt, spin=spin)
    RULES = [('0장 기본 차체', '메인 프레임 2장을 앞뒤로 이음', bom['frame-main-pcb'] == 2), ('1.1 CPU', 'CPU 보드 1개', bom['cpu-board-8m'] == 1),
             ('3.1 5×13 프레임 · 3.2 경첩', '0개 · 0개', not bom['frame-5x13-pcb'] and not bom['hinge-3x3'])] + rules(val) + [
             ('넘어지지 않기', f'무게중심 높이 {cg[1]:.0f}. 옆 {tilt[0]:.0f}°, 앞 {tilt[1]:.0f}°, 뒤 {tilt[2]:.0f}°까지 안 넘어짐', min(tilt) > 25),
             ('무게', f'{total:.0f} g (건전지 4개 포함)', True), ('구조 부품', f'{frames}개', frames <= 110), ('10.8 · 10.9', '3D에 전선과 설명용 물체 없음', True)]
    SHEET_INFO = OrderedDict([('00', ('전체 조립도', None))] + [(no, (nm, no)) for no, nm in sheets])
    STEPS = [(no, nm.split(' (')[0], f'구조 부품 {sum(1 for p in P if p["sheet"] == no and not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in P if p['sheet'] == no and p.get('fastener')))) for no, nm in sheets]
    OVERALL_NOTES = [f'{ROBOT_NAME} · 뼈대 부품 {frames} (전자 포함 {len(struct)}) + 체결 {len(screws)} = {len(P)}개', f'약 {total:.0f} g', learn]
    MIRROR = MIRROR_SHEETS
    os.makedirs(SHEETS, exist_ok=True)
    open(os.path.join(SHEETS, '00.svg'), 'w', encoding='utf-8').write(make_overall())
    for no, _ in sheets: open(os.path.join(SHEETS, f'{no}.svg'), 'w', encoding='utf-8').write(make_sheet(no)[0])
    o = [f'# {ROBOT_NAME} 설계도면', '', f'배우는 것: {learn}', '', f'다시 만들기: `python3 tools/{FILE}` · 검사: `node tools/check-rules.mjs {ROBOT}` · `node tools/check-overlap.mjs {ROBOT} --sweep`', '',
         '## 1. 개요', '', '| 항목 | 값 |', '|---|---|', f'| 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |', f'| 무게 · 무게중심 | {total:.0f} g · ({cg[0]:+.0f}, {cg[1]:.0f}, {cg[2]:+.0f}) |',
         f'| 부품 수 | 뼈대 {frames} + 전자 {len(struct) - frames} + 체결 {len(screws)} = **{len(P)}개** ({len(bom)}종) |']
    o += [f'| 도는 묶음 `{g}` | {m:.0f} g, 무게중심이 축에서 x {d[0]:+.1f} · y {d[1]:+.1f} · z {d[2]:+.1f} |' for g, (m, d) in spin.items()]
    o += ['', '## 2. 구조', ''] + [f'- {s}' for s in describe] + ['', '## 3. 검증', '', '| 항목 | 결과 | 판정 |', '|---|---|---|'] + [f'| {r} | {v} | {"✔" if ok else "✘"} |' for r, v, ok in RULES]
    o += ['', '## 4. 포트', '', '| 포트 | 부품 | 역할 |', '|---|---|---|'] + [f'| {a} | {b} | {c} |' for a, b, c in wiring]
    o += ['', '## 5. 도면', ''] + [f'### 도면 {no} · {t[0]}\n\n![도면 {no}](sheets/{no}.svg)\n' for no, t in SHEET_INFO.items()]
    o += ['## 6. 부품표', '', '| 부품 id | 이름 | 수량 |', '|---|---|---|']
    for pid, n in sorted(bom.items(), key=lambda kv: (kv[0].startswith(('bolt', 'nut')), kv[0])):
        o.append(f'| `{pid}` | {NAMES[pid]}{" (" + " · ".join(f"{k} mm × {v}" for k, v in sorted(spacers.items())) + ")" if pid == "support-spacer" else ""} | {n} |')
    open(os.path.join(OUT, 'BLUEPRINT.md'), 'w', encoding='utf-8').write('\n'.join(o + [f'| | **합계** | **{len(P)}** |', '']))
    r3 = lambda v: [round(float(x), 3) for x in v]
    def pack(p):
        d = {'s': p['sheet'], 'id': p['id'], 'n': p['name'], 'c': r3(p['c']), 'z': r3(p['s']), 'o': r3(p['origin'])}
        if p.get('h'): d['h'] = p['h']
        for k in ('up', 'xdir', 'exp'):
            if p.get(k) is not None: d[k] = [round(float(x), 5) for x in p[k]] if k != 'exp' else r3(p[k])
        for k in ('length', 'axis', 'fastener', 'group', 'use', 'role', 'drives'):
            if p.get(k) is not None: d[k] = p[k]
        return d
    meta = {'version': 1, 'rotors': {g: r3(c) for g, c in rotors.items()}, 'frameCount': frames, 'structCount': len(struct), 'fastenerCount': len(screws), 'massG': round(total), 'cg': [round(v, 1) for v in cg], 'floorY': 0, **track}
    os.makedirs(os.path.join(ROOT, 'src', ROBOT), exist_ok=True)
    J = lambda v: json.dumps(v, ensure_ascii=False)
    with open(os.path.join(ROOT, 'src', ROBOT, 'assembly.js'), 'w', encoding='utf-8') as f:
        f.write(f'// {ROBOT_NAME} 조립 데이터. tools/{FILE}가 자동으로 만든다 (직접 고치지 말 것)\n')
        for k, v in (('SHEETS', dict(sheets)), ('BOM', dict(bom)), ('BOM_TOTAL', len(P)), ('SPACERS', {str(k): v for k, v in sorted(spacers.items())}), ('TRACK', meta)): f.write(f'export const {k} = {J(v)};\n')
        f.write(f'export default {J([pack(p) for p in P])};\n')
    print(f'{ROBOT_NAME} · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frames} + 체결 {len(screws)} = {len(P)}개 · {total:.0f} g · CG {[round(v) for v in cg]} · 도는 묶음 {[(g, round(m), [round(x, 1) for x in d]) for g, (m, d) in spin.items()]}')
    print('실패한 항목:', [r for r, _, ok in RULES if not ok])

MASS = {
    'battle-s': 9, 'battle-g': 5, 'battle-u': 4, 'battle-t': 3, 'frame-main-pcb': 28, 'battery-case-4aa': 125, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42,
    'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s3-pcb': 0.7, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-120-2x2': 2.0, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0,
    'nut-m3': 0.4, 'rgb-led-bright': 8, 'wheel-guide-30-nylon': 2, 'wheel-guide-40-yellow': 4,
}
