"""
로보로보 7호 60° V6 6기통 400RPM 4행정 엔진 로봇 — "ROBO-V6 400R" (Grounded 4-Bar Rocker-Guided V6)
전문가용 KS/ISO 기계 설계도면(A3 5면) 및 3D 조립 단일 소스 생성기

핵심 메커니즘 아키텍처 (공중 부양 0 · 전 기통 고정 회전축 1-DOF 그라쇼프 4절 링크 펌프):
  1. MOD 01 · 엔진 다이노 테스트 스탠드 · 전원 · 6모터 ECU 제어부:
     - 238×118mm 다이노 베이스 + 서포트 10×6 + 서포트 30×6 + 확장 드라이브(M5~6) + CPU 8M(M1~4) + AA 배터리(M3×10)
  2. MOD 02 · V6 크랭크케이스 데크 · 3열 메인 베어링 벌크헤드 · V-밸리 척추:
     - 3열 횡방향 벌크헤드(z_w=-10.6, +59.4, +129.4, 피치 70mm) + L자 2×6×6 + 상단 L자 2×2×18 + 중앙 V-밸리 척추
  3. MOD 03 · 6기통 400RPM 크랭크샤프트 · 노란 Ø40 카운터웨이트:
     - 6×DC 400RPM + 6×노란 Ø40 크랭크(120° 등간격 0°/120°/240°/360°/480°/600°) + 규칙 5.5 L=5 크랭크핀 저널
  4. MOD 04 · 6기통 고정 회전축(G) 4절 크랭크-로커 펌프 · 3D 스테인리스 피스톤:
     - 모든 피스톤/펌프가 공중에 뜨지 않도록 V-밸리 상단 고정 회전축 G=(±15.0, 173.4) (L자 2×2 + 서포트 5 + 캡너트)에 물리적 직결!
     - 진짜 1-DOF 그라쇼프 4절 링크 (R=10, L=60, L_rock=50, 전달각 μ=82°~114°, 행정 20.2mm)
     - 6×후크 S35 손목핀 (정확히 2장 밀착 3.20mm ≤ 3.40mm, 간극 0.000mm) + 6×L자 6×6 (18×18mm) 3D 피스톤 크라운 + 중앙 돔
  5. MOD 05 · 60° V-뱅크 오픈 실린더 블록 · 밸브커버 · V-밸리 로커 브릿지/인테이크 · 배기 매니폴드 · 점화 LED:
     - 6×120° L자 60° V-뱅크 오픈 실린더 블록 + 듀얼 실린더 헤드/밸브커버(16×캡너트)
     - 6×고정 회전축 페데스탈(G) + 4×점화/운전 LED(OUT1~4) + 후방 ITB 트윈 스택 + 좌/우 3-into-1 배기 헤더
"""
import base64
import json
import math
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, 'engine')
SHEETS_DIR = os.path.join(OUT_DIR, 'sheets')
SRC_DIR = os.path.join(ROOT, 'src', 'engine')
os.makedirs(SHEETS_DIR, exist_ok=True)
os.makedirs(SRC_DIR, exist_ok=True)

DEG = math.pi / 180.0
SQRT3_2 = math.sqrt(3.0) / 2.0

# ═══════════════════════════════════════════════════════════════════════
# ── V6 엔진 기준 좌표계 & 4절 크랭크-로커 기구학 상수 (단위: mm)
# ═══════════════════════════════════════════════════════════════════════
Y_BASE = 10.0
Y_DECK = 41.6
Y_BULK_BOT = 43.2
Y_BULK_MID = 82.2
Y_BULK_TOP = 121.2
Y_PLENUM = Y_BULK_TOP + 1.6 + 35.0   # 157.8 mm (상면 159.4 mm)
Y_CRANK = 92.2
X_CRANK = 30.0
R_CRANK = 10.0
L_ROD = 60.0
# 고정 회전축 G (V-밸리 인테이크 상면 y=159.4 + L자 2×2 세운다리 14mm = 173.4 mm)
X_PIVOT = 15.0
Y_PIVOT = Y_PLENUM + 1.6 + 14.0      # 173.4 mm
L_ROCKER = 50.0                      # frame-s7-pcb: hole -25 (G) .. hole +25 (H)

Z_BAYS = [-10.6, 59.4, 129.4]        # 3열 벌크헤드 전면 Z (70.0 mm 피치)
# 휠가이드 축방향 +0.2mm 안착 → zCrk2 = [-63.6, +6.4, +76.4] = 페데스탈(o.z=-58.6/+11.4/+81.4) - 서포트5(5.0)와 0.0000mm 정합!
Z_WG_OFF = -46.4
Z_CRK1_OFF = -51.4
Z_CRK2_OFF = -53.0

CYLINDERS = [
    {'idx': 1, 'bay': 0, 'side': -1, 'phase': 0.0,   'label': '#1 (앞-좌)'},
    {'idx': 2, 'bay': 0, 'side': +1, 'phase': 120.0, 'label': '#2 (앞-우)'},
    {'idx': 3, 'bay': 1, 'side': -1, 'phase': 240.0, 'label': '#3 (중-좌)'},
    {'idx': 4, 'bay': 1, 'side': +1, 'phase': 360.0, 'label': '#4 (중-우)'},
    {'idx': 5, 'bay': 2, 'side': -1, 'phase': 480.0, 'label': '#5 (뒤-좌)'},
    {'idx': 6, 'bay': 2, 'side': +1, 'phase': 600.0, 'label': '#6 (뒤-우)'},
]

D_OUTER_BASE = (59.0 - X_CRANK) * SQRT3_2 - (Y_BULK_TOP - Y_CRANK) * 0.5   # +10.6147 mm
S_OUTER_BASE = (59.0 - X_CRANK) * 0.5 + (Y_BULK_TOP - Y_CRANK) * SQRT3_2   # +39.6147 mm
S_LOWER_RAIL = S_OUTER_BASE + 9.0
S_PILLAR_MID = S_LOWER_RAIL + 25.0
S_UPPER_RAIL = S_LOWER_RAIL + 50.0
S_HEAD_DECK  = S_UPPER_RAIL + 9.0
D_HEAD_MID   = D_OUTER_BASE - 9.0

ENG = {
    'yBase': Y_BASE,
    'yDeck': Y_DECK,
    'yBulkBot': Y_BULK_BOT,
    'yBulkTop': Y_BULK_TOP,
    'yPlenum': Y_PLENUM,
    'crankY': Y_CRANK,
    'crankX': X_CRANK,
    'crankR': R_CRANK,
    'rodL': L_ROD,
    'pivotX': X_PIVOT,
    'pivotY': Y_PIVOT,
    'rockerL': L_ROCKER,
    'zBays': Z_BAYS,
    'zWgOff': Z_WG_OFF,
    'zCrk1Off': Z_CRK1_OFF,
    'zCrk2Off': Z_CRK2_OFF,
    'dOuterBase': round(D_OUTER_BASE, 4),
    'sOuterBase': round(S_OUTER_BASE, 4),
    'sHeadDeck': round(S_HEAD_DECK, 4),
    'cylinders': CYLINDERS,
}


def bank_uv(side):
    return ((side * 0.5, SQRT3_2), (side * SQRT3_2, -0.5))


def bank_xy(side, s, d):
    u, n = bank_uv(side)
    return (side * X_CRANK + s * u[0] + d * n[0], Y_CRANK + s * u[1] + d * n[1])


def stroke_name(phase_deg):
    p = phase_deg % 720.0
    if p < 180.0: return '폭발'
    if p < 360.0: return '배기'
    if p < 540.0: return '흡입'
    return '압축'


def circle_inter(x1, y1, r1, x2, y2, r2, sgn):
    dx, dy = x2 - x1, y2 - y1
    d = math.hypot(dx, dy)
    if d < 1e-9 or d > r1 + r2 + 1e-5 or d < abs(r1 - r2) - 1e-5:
        raise ValueError(f'circle_inter 불가: d={d:.3f}, r1={r1}, r2={r2}')
    a = (r1 * r1 - r2 * r2 + d * d) / (2.0 * d)
    h = math.sqrt(max(0.0, r1 * r1 - a * a))
    return (x1 + a * dx / d - sgn * h * dy / d, y1 + a * dy / d + sgn * h * dx / d)


def solve_v6(deg720):
    """720° 4행정 크랭크 각도 → 6기통 고정 회전축(G) 그라쇼프 4절 크랭크-로커 해석 (DOF=1)."""
    cyl_states = []
    max_err = 0.0
    min_mu = 180.0
    max_mu = 0.0
    for c in CYLINDERS:
        side = c['side']
        u, n = bank_uv(side)
        p = (deg720 - c['phase']) % 720.0
        phi = p * DEG
        cx, cy = side * X_CRANK, Y_CRANK
        gx, gy = side * X_PIVOT, Y_PIVOT
        ps = R_CRANK * math.cos(phi)
        pd = R_CRANK * math.sin(phi)
        px = cx + ps * u[0] + pd * n[0]
        py = cy + ps * u[1] + pd * n[1]
        # 4절 링크 교점 H: 외측(side 방향 |x| 최대) 브랜치 선택
        h1 = circle_inter(px, py, L_ROD, gx, gy, L_ROCKER, +1)
        h2 = circle_inter(px, py, L_ROD, gx, gy, L_ROCKER, -1)
        H = h1 if (side * h1[0] > side * h2[0]) else h2
        hx, hy = H
        # 로커 단위벡터 (G→H) 및 상향 법선 (실린더 헤드 방향)
        rdx, rdy = (hx - gx) / L_ROCKER, (hy - gy) / L_ROCKER
        rux, ruy = -side * rdy, side * rdx
        # 전달각 μ (커넥팅로드 P→H vs 로커 G→H)
        v1x, v1y = (hx - px) / L_ROD, (hy - py) / L_ROD
        mu = math.degrees(math.acos(max(-1.0, min(1.0, v1x * rdx + v1y * rdy))))
        min_mu = min(min_mu, mu)
        max_mu = max(max_mu, mu)
        sH = (hx - cx) * u[0] + (hy - cy) * u[1]
        dH = (hx - cx) * n[0] + (hy - cy) * n[1]
        err = max(abs(math.hypot(hx - px, hy - py) - L_ROD),
                  abs(math.hypot(hx - gx, hy - gy) - L_ROCKER))
        if err > max_err:
            max_err = err
        spark = 1 if (p < 26.0 or p > 694.0) else 0
        cyl_states.append({
            'idx': c['idx'], 'bay': c['bay'], 'side': side,
            'phase720': p, 'phi': phi,
            'C': (cx, cy), 'P': (px, py), 'G': (gx, gy), 'H': (hx, hy),
            'rDir': (rdx, rdy), 'rUp': (rux, ruy),
            'sH': sH, 'dH': dH, 'mu': mu, 'stroke': stroke_name(p), 'spark': spark,
        })
    return {
        'deg720': deg720,
        'cyls': cyl_states,
        'sparkBay': [
            1 if (cyl_states[0]['spark'] or cyl_states[1]['spark']) else 0,
            1 if (cyl_states[2]['spark'] or cyl_states[3]['spark']) else 0,
            1 if (cyl_states[4]['spark'] or cyl_states[5]['spark']) else 0,
        ],
        'err': max_err, 'minMu': min_mu, 'maxMu': max_mu,
    }


# ═══════════════════════════════════════════════════════════════════════
# ── 정적 조립 데이터 생성
# ═══════════════════════════════════════════════════════════════════════
SHEETS = {
    '01': 'MOD 01 · 엔진 다이노 스탠드 · 전원 · 6모터 ECU',
    '02': 'MOD 02 · V6 크랭크케이스 · 3열 벌크헤드 · V-척추',
    '03': 'MOD 03 · 6기통 400RPM 모터 · 노란 Ø40 크랭크',
    '04': 'MOD 04 · 6기통 고정 회전축(G) 4절 펌프 · 3D 피스톤',
    '05': 'MOD 05 · 60° V-뱅크 실린더 · 헤드 · 로커 브릿지 · 배기',
}

STATIC_PARTS = []


def _r3(v):
    return [round(float(x), 4) for x in v]


def _unit(v):
    m = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) or 1.0
    return (v[0] / m, v[1] / m, v[2] / m)


def add_part(mod, pid, name, o, up=(0, 1, 0), xdir=None, length=None, fastener=False, tag=None, ax=None):
    item = {'mod': mod, 'id': pid, 'n': name, 'o': _r3(o), 'up': _r3(up)}
    if xdir is not None:
        item['xdir'] = _r3(xdir)
    if length is not None:
        item['length'] = length
    if fastener:
        item['fastener'] = True
    if tag is not None:
        item['tag'] = tag
    item['ax'] = _r3(ax if ax is not None else up)
    STATIC_PARTS.append(item)


def add_bolt_vec(mod, name, p_head, dir_in, length=6):
    d = _unit(dir_in)
    up = (-d[0], -d[1], -d[2])
    o = (p_head[0] + d[0] * length, p_head[1] + d[1] * length, p_head[2] + d[2] * length)
    pid = 'bolt-m3x10' if length >= 10 else 'bolt-m3x6'
    add_part(mod, pid, name, o, up=up, fastener=True, ax=up)


def add_nut_vec(mod, name, p_face, dir_out):
    d = _unit(dir_out)
    add_part(mod, 'nut-m3', name, p_face, up=d, fastener=True, ax=d)


def add_capnut_vec(mod, name, p_face, dir_out):
    d = _unit(dir_out)
    up = (-d[0], -d[1], -d[2])
    o = (p_face[0] + d[0] * 6.0, p_face[1] + d[1] * 6.0, p_face[2] + d[2] * 6.0)
    add_part(mod, 'cap-nut-m3', name, o, up=up, fastener=True, ax=d)


def add_bolt_nut_vec(mod, name, p_head, dir_in, grip, length=6):
    d = _unit(dir_in)
    add_bolt_vec(mod, f'{name} (볼트)', p_head, d, length=length)
    p_back = (p_head[0] + d[0] * grip, p_head[1] + d[1] * grip, p_head[2] + d[2] * grip)
    add_nut_vec(mod, f'{name} (너트)', p_back, d)


def add_spacer_vec(mod, name, p_base, dir_up, length, plate_t=1.6, with_base_bolt=True):
    d = _unit(dir_up)
    add_part(mod, 'support-spacer', f'{name} (서포트 {length})', p_base, up=d, length=length, ax=d)
    if with_base_bolt:
        p_head = (p_base[0] - d[0] * plate_t, p_base[1] - d[1] * plate_t, p_base[2] - d[2] * plate_t)
        add_bolt_vec(mod, f'{name} 고정 (볼트)', p_head, d, length=6)


def build_static_parts():
    STATIC_PARTS.clear()

    # ─────────────────────────────────────────────────────────────────
    # MOD 01: 엔진 다이노 테스트 스탠드 · 전원 · 6모터 ECU 제어부
    # ─────────────────────────────────────────────────────────────────
    stand_pts = [(-55, -75), (55, -75), (-55, 45), (55, 45), (-55, 155), (55, 155)]
    for x, z in stand_pts:
        add_part('01', 'support-spacer', '다이노 스탠드 방진 다리 (서포트 10)', (x, 0.0, z),
                 up=(0, 1, 0), length=10, ax=(0, -1, 0))

    add_part('01', 'frame-big-main', '다이노 베이스 전방판 (빅 메인 PCB)', (0.0, Y_BASE, 0.0),
             up=(0, 1, 0), xdir=(0, 0, 1))
    add_part('01', 'frame-main-pcb', '다이노 베이스 후방판 (메인 PCB)', (0.0, Y_BASE, 120.0),
             up=(0, 1, 0), xdir=(1, 0, 0))
    for sx in (-50.0, 50.0):
        add_part('01', 'frame-m16-pcb', '다이노 베이스 하부 보강 스플라이스 (중16)', (sx, Y_BASE - 1.6, 80.0),
                 up=(0, 1, 0), xdir=(0, 0, 1), ax=(0, -1, 0))
        for bx in (sx - 5.0, sx + 5.0):
            for bz in (65.0, 75.0, 95.0, 135.0):
                add_bolt_nut_vec('01', '베이스 스플라이스 체결', (bx, Y_BASE - 1.6, bz), (0, 1, 0), 3.2, 6)

    add_part('01', 'motor-drive-set', '6모터 확장 드라이브 보드 (Motor Drive Set)', (-22.5, Y_BASE + 1.6, -47.5),
             up=(0, 1, 0), xdir=(1, 0, 0))
    for bx, bz in ((-45.0, -65.0), (0.0, -65.0), (-45.0, -25.0), (0.0, -25.0)):
        add_bolt_nut_vec('01', '확장 드라이브 보드 체결', (bx, Y_BASE + 3.2, bz), (0, -1, 0), 3.2, 6)

    add_part('01', 'cpu-board-8m', '엔진 ECU 제어기 (CPU Board 8M)', (-2.5, Y_BASE + 1.6, 27.5),
             up=(0, 1, 0), xdir=(1, 0, 0))
    for bx, bz in ((-35.0, 0.0), (35.0, 0.0), (-35.0, 55.0), (35.0, 55.0)):
        add_bolt_nut_vec('01', '엔진 ECU 체결', (bx, Y_BASE + 3.2, bz), (0, -1, 0), 3.2, 6)

    add_part('01', 'battery-case-4aa', '엔진 전원부 (AA 4구 배터리팩)', (0.0, Y_BASE + 1.6, 125.0),
             up=(0, 1, 0), xdir=(1, 0, 0))
    for bx in (-35.0, 35.0):
        for bz in (105.0, 145.0):
            add_bolt_nut_vec('01', '배터리팩 체결', (bx, Y_BASE + 1.6 + 2.5, bz), (0, -1, 0), 4.1, 10)

    for x, z in stand_pts:
        add_part('01', 'support-spacer', '엔진 마운트 기둥 (서포트 30)', (x, Y_BASE + 1.6, z),
                 up=(0, 1, 0), length=30, ax=(0, 1, 0))

    # ─────────────────────────────────────────────────────────────────
    # MOD 02: V6 크랭크케이스 데크 · 3열 메인 베어링 벌크헤드 · V-밸리 척추
    # ─────────────────────────────────────────────────────────────────
    add_part('02', 'frame-big-main', '크랭크케이스 전방 데크 (빅 메인 PCB)', (0.0, Y_DECK, 0.0),
             up=(0, 1, 0), xdir=(0, 0, 1))
    add_part('02', 'frame-main-pcb', '크랭크케이스 후방 데크 (메인 PCB)', (0.0, Y_DECK, 120.0),
             up=(0, 1, 0), xdir=(1, 0, 0))
    for x, z in stand_pts:
        add_nut_vec('02', '크랭크케이스 마운트 너트', (x, Y_DECK + 1.6, z), (0, 1, 0))
    for sx in (-50.0, 50.0):
        add_part('02', 'frame-m16-pcb', '크랭크케이스 하부 스플라이스 (중16)', (sx, Y_DECK - 1.6, 80.0),
                 up=(0, 1, 0), xdir=(0, 0, 1), ax=(0, -1, 0))
        for bx in (sx - 5.0, sx + 5.0):
            for bz in (65.0, 75.0, 95.0, 135.0):
                add_bolt_nut_vec('02', '크랭크케이스 스플라이스 체결', (bx, Y_DECK - 1.6, bz), (0, 1, 0), 3.2, 6)

    for b_idx, zw in enumerate(Z_BAYS):
        zb = zw + 1.6
        add_part('02', 'frame-main-pcb', f'메인 베어링 벌크헤드 #{b_idx + 1} (메인 PCB)',
                 (0.0, Y_BULK_MID, zw), up=(0, 0, 1), xdir=(1, 0, 0), ax=(0, 1, 0))
        for sx in (-55.0, 55.0):
            add_part('02', 'l-frame-2x6', f'벌크헤드 #{b_idx + 1} 보강 리브 (L자 2×6)',
                     (sx, Y_BULK_BOT, zb), up=(0, 1, 0), xdir=(0, 0, -1), ax=(0, 0, 1))
            for dz in (4.0, 14.0):
                add_bolt_nut_vec('02', f'벌크헤드 #{b_idx + 1} 리브 바닥 체결',
                                 (sx, Y_BULK_BOT + 1.0, zb + dz), (0, -1, 0), 2.6, 6)
            for yw in (57.2, 67.2, 77.2, 87.2, 97.2):
                add_bolt_nut_vec('02', f'벌크헤드 #{b_idx + 1} 리브 벽면 체결',
                                 (sx, yw, zb + 1.0), (0, 0, -1), 2.6, 6)

        for ax_x in (-55.0, -45.0, -15.0, 15.0, 45.0, 55.0):
            add_part('02', 'l-frame-2x2', f'벌크헤드 #{b_idx + 1} 상단 앵커 (L자 2×2)',
                     (ax_x, Y_BULK_TOP, zw), up=(0, -1, 0), xdir=(0, 0, 1), ax=(0, 0, -1))
            for yw in (107.2, 117.2):
                add_bolt_nut_vec('02', f'벌크헤드 #{b_idx + 1} 상단 앵커 체결',
                                 (ax_x, yw, zw - 1.0), (0, 0, 1), 2.6, 6)

    add_part('02', 'frame-5x13-pcb', 'V-밸리 크랭크케이스 전방 척추 (5×13 PCB)',
             (0.0, Y_BULK_TOP, -19.6), up=(0, 1, 0), xdir=(0, 0, 1))
    add_part('02', 'frame-5x13-pcb', 'V-밸리 크랭크케이스 후방 척추 (5×13 PCB)',
             (0.0, Y_BULK_TOP, 100.4), up=(0, 1, 0), xdir=(0, 0, 1))
    for b_idx, zw in enumerate(Z_BAYS):
        for sx in (-15.0, 15.0):
            add_bolt_nut_vec('02', f'V-밸리 척추 #{b_idx + 1} 체결',
                             (sx, Y_BULK_TOP - 1.0, zw - 14.0), (0, 1, 0), 2.6, 6)
    for sx in (-5.0, 5.0):
        add_part('02', 'frame-s4-pcb', 'V-밸리 척추 스플라이스 (소4)',
                 (sx, Y_BULK_TOP - 1.6, 40.4), up=(0, 1, 0), xdir=(0, 0, 1), ax=(0, -1, 0))
        for bz in (25.4, 35.4, 45.4, 55.4):
            add_bolt_nut_vec('02', 'V-밸리 척추 스플라이스 체결',
                             (sx, Y_BULK_TOP - 1.6, bz), (0, 1, 0), 3.2, 6)

    # ─────────────────────────────────────────────────────────────────
    # MOD 03: 6기통 400RPM DC 모터
    # ─────────────────────────────────────────────────────────────────
    for c in CYLINDERS:
        zw = Z_BAYS[c['bay']]
        mx = c['side'] * X_CRANK
        tag = f"#{c['idx']} ({'좌' if c['side'] < 0 else '우'})"
        for dx in (-5.0, 5.0):
            for dy in (-25.0, 25.0):
                hx, hy = mx + dx, Y_BULK_MID + dy
                add_spacer_vec('03', f'실린더 {tag} 모터 기둥', (hx, hy, zw), (0, 0, -1), 25, 1.6, True)
                add_nut_vec('03', f'실린더 {tag} 모터 전면 너트', (hx, hy, zw - 27.4), (0, 0, -1))
        add_part('03', 'dc-motor-400-rs', f'400RPM 크랭크 모터 {tag} (DC 400rpm)',
                 (mx, Y_BULK_MID, zw - 3.4), up=(0, 0, -1), xdir=(0, -1, 0), ax=(0, 0, -1))

    # ─────────────────────────────────────────────────────────────────
    # MOD 05: 60° V-뱅크 실린더 블록 · 헤드/밸브커버 · V-밸리 고정 회전축 브릿지 · 배기 · LED
    # ─────────────────────────────────────────────────────────────────
    for side in (-1, +1):
        bname = '좌' if side < 0 else '우'
        u, n = bank_uv(side)
        u3 = (u[0], u[1], 0.0)
        n3 = (n[0], n[1], 0.0)
        nu3 = (-u[0], -u[1], 0.0)
        nn3 = (-n[0], -n[1], 0.0)

        for b_idx, zw in enumerate(Z_BAYS):
            za = zw - 14.0
            add_part('05', 'l-frame-120-2x2', f'{bname} 뱅크 60° 브래킷 #{b_idx + 1} (120° L자)',
                     (side * 59.0, Y_BULK_TOP, za), up=(0, 1, 0), xdir=(side, 0, 0), ax=(0, 1, 0))
            for bx in (side * 45.0, side * 55.0):
                add_bolt_vec('05', f'{bname} 60° 브래킷 바닥 체결 (볼트)',
                             (bx, Y_BULK_TOP - 1.0, za), (0, 1, 0), 6)

        px, py = bank_xy(side, S_LOWER_RAIL, D_OUTER_BASE)
        add_part('05', 'frame-m16-pcb', f'{bname} 실린더 블록 하단 전방 레일 (중16)',
                 (px, py, 10.4), up=n3, xdir=(0, 0, 1), ax=n3)
        add_part('05', 'frame-m6-pcb', f'{bname} 실린더 블록 하단 후방 레일 (중6)',
                 (px, py, 120.4), up=n3, xdir=(0, 0, 1), ax=n3)
        for zw in Z_BAYS:
            za = zw - 14.0
            for s_h in (S_OUTER_BASE + 4.0, S_OUTER_BASE + 14.0):
                hx, hy = bank_xy(side, s_h, D_OUTER_BASE + 1.6)
                add_bolt_vec('05', f'{bname} 하단 레일 120° L자 탭 체결 (볼트)', (hx, hy, za), nn3, 6)
        spx, spy = bank_xy(side, S_LOWER_RAIL, D_OUTER_BASE + 1.6)
        add_part('05', 'frame-s3-pcb', f'{bname} 하단 레일 스플라이스 (소3)',
                 (spx, spy, 85.4), up=n3, xdir=(0, 0, 1), ax=n3)
        for bz in (85.4, 95.4):
            hx, hy = bank_xy(side, S_LOWER_RAIL, D_OUTER_BASE + 3.2)
            add_bolt_nut_vec('05', f'{bname} 하단 스플라이스 체결', (hx, hy, bz), nn3, 3.2, 6)

        ux, uy = bank_xy(side, S_UPPER_RAIL, D_OUTER_BASE)
        add_part('05', 'frame-m16-pcb', f'{bname} 실린더 블록 상단 전방 레일 (중16)',
                 (ux, uy, 10.4), up=n3, xdir=(0, 0, 1), ax=n3)
        add_part('05', 'frame-m6-pcb', f'{bname} 실린더 블록 상단 후방 레일 (중6)',
                 (ux, uy, 120.4), up=n3, xdir=(0, 0, 1), ax=n3)
        usx, usy = bank_xy(side, S_UPPER_RAIL, D_OUTER_BASE + 1.6)
        add_part('05', 'frame-s3-pcb', f'{bname} 상단 레일 스플라이스 (소3)',
                 (usx, usy, 85.4), up=n3, xdir=(0, 0, 1), ax=n3)
        for bz in (85.4, 95.4):
            hx, hy = bank_xy(side, S_UPPER_RAIL, D_OUTER_BASE + 3.2)
            add_bolt_nut_vec('05', f'{bname} 상단 스플라이스 체결', (hx, hy, bz), nn3, 3.2, 6)

        pillar_zs = (-34.6, -4.6, 35.4, 65.4, 105.4, 135.4)
        pmx, pmy = bank_xy(side, S_PILLAR_MID, D_OUTER_BASE + 1.6)
        for pz in pillar_zs:
            add_part('05', 'frame-s7-pcb', f'{bname} 실린더 윈도우 기둥 (소7 68mm)',
                     (pmx, pmy, pz), up=n3, xdir=u3, ax=n3)
            for s_h in (S_LOWER_RAIL - 5.0, S_LOWER_RAIL + 5.0, S_UPPER_RAIL - 5.0, S_UPPER_RAIL + 5.0):
                hx, hy = bank_xy(side, s_h, D_OUTER_BASE + 3.2)
                add_bolt_nut_vec('05', f'{bname} 실린더 기둥 체결', (hx, hy, pz), nn3, 3.2, 6)

        head_l_zs = (-24.6, 45.4, 115.4, 145.4)
        hlx, hly = bank_xy(side, S_HEAD_DECK, D_OUTER_BASE)
        for hz in head_l_zs:
            add_part('05', 'l-frame-2x2', f'{bname} 실린더 헤드 브래킷 (L자 2×2)',
                     (hlx, hly, hz), up=nu3, xdir=n3, ax=nn3)
            for s_h in (S_UPPER_RAIL - 5.0, S_UPPER_RAIL + 5.0):
                hx, hy = bank_xy(side, s_h, D_OUTER_BASE - 1.0)
                add_bolt_nut_vec('05', f'{bname} 헤드 브래킷 벽 체결', (hx, hy, hz), n3, 2.6, 6)

        hdx, hdy = bank_xy(side, S_HEAD_DECK, D_HEAD_MID)
        add_part('05', 'frame-m16-pcb', f'{bname} 실린더 헤드 전방 데크 (중16)',
                 (hdx, hdy, 10.4), up=u3, xdir=(0, 0, 1), ax=u3)
        add_part('05', 'frame-m6-pcb', f'{bname} 실린더 헤드 후방 데크 (중6)',
                 (hdx, hdy, 120.4), up=u3, xdir=(0, 0, 1), ax=u3)
        for hz in head_l_zs:
            d_h = D_HEAD_MID - 5.0
            hx, hy = bank_xy(side, S_HEAD_DECK - 1.0, d_h)
            add_bolt_nut_vec('05', f'{bname} 실린더 헤드 데크 체결', (hx, hy, hz), u3, 2.6, 6)
        hsx, hsy = bank_xy(side, S_HEAD_DECK + 1.6, D_HEAD_MID)
        add_part('05', 'frame-s3-pcb', f'{bname} 실린더 헤드 스플라이스 (소3)',
                 (hsx, hsy, 85.4), up=u3, xdir=(0, 0, 1), ax=u3)
        for bz in (85.4, 95.4):
            hx, hy = bank_xy(side, S_HEAD_DECK + 3.2, D_HEAD_MID)
            add_bolt_nut_vec('05', f'{bname} 헤드 스플라이스 체결', (hx, hy, bz), nu3, 3.2, 6)

        vc_zs = (-54.6, 5.4, 55.4, 125.4)
        for vz in vc_zs:
            for d_h in (D_HEAD_MID - 5.0, D_HEAD_MID + 5.0):
                bx, by = bank_xy(side, S_HEAD_DECK + 1.6, d_h)
                add_spacer_vec('05', f'{bname} 밸브커버 스터드', (bx, by, vz), u3, 10, 1.6, True)
                tx, ty = bank_xy(side, S_HEAD_DECK + 13.2, d_h)
                add_capnut_vec('05', f'{bname} 밸브커버 캡너트', (tx, ty, vz), u3)
        vcx, vcy = bank_xy(side, S_HEAD_DECK + 11.6, D_HEAD_MID)
        add_part('05', 'frame-m16-pcb', f'{bname} 밸브 커버 전방 캡 (중16)',
                 (vcx, vcy, 10.4), up=u3, xdir=(0, 0, 1), ax=u3)
        add_part('05', 'frame-m6-pcb', f'{bname} 밸브 커버 후방 캡 (중6)',
                 (vcx, vcy, 120.4), up=u3, xdir=(0, 0, 1), ax=u3)
        vcsx, vcsy = bank_xy(side, S_HEAD_DECK + 10.0, D_HEAD_MID)
        add_part('05', 'frame-s3-pcb', f'{bname} 밸브 커버 스플라이스 (소3)',
                 (vcsx, vcsy, 85.4), up=u3, xdir=(0, 0, 1), ax=nu3)
        for bz in (85.4, 95.4):
            hx, hy = bank_xy(side, S_HEAD_DECK + 13.2, D_HEAD_MID)
            add_bolt_nut_vec('05', f'{bname} 밸브 커버 스플라이스 체결', (hx, hy, bz), nu3, 3.2, 6)

        exh_zs = (-34.6, 35.4, 105.4)
        for ez in exh_zs:
            bx, by = bank_xy(side, S_PILLAR_MID, D_OUTER_BASE + 3.2)
            add_spacer_vec('05', f'{bname} 배기 헤더 런너', (bx, by, ez), n3, 15, 1.6, True)
            tx, ty = bank_xy(side, S_PILLAR_MID, D_OUTER_BASE + 3.2 + 15.0 + 1.6)
            add_capnut_vec('05', f'{bname} 배기 매니폴드 플랜지 캡너트', (tx, ty, ez), n3)
        exx, exy = bank_xy(side, S_PILLAR_MID, D_OUTER_BASE + 3.2 + 15.0)
        add_part('05', 'frame-m16-pcb', f'{bname} 3-into-1 배기 콜렉터 (중16)',
                 (exx, exy, 30.4), up=n3, xdir=(0, 0, 1), ax=n3)

    # 9) 중앙 V-밸리 로커 피벗 브릿지 · 인테이크 플레넘 · 6×고정 회전축(G) 페데스탈 · 4×점화/운전 LED
    #    8×서포트 35 인테이크 런너 기둥 (z=-64.6, +5.4, +75.4, +145.4 — 벌크헤드/페데스탈 완전 이격!)
    for iz in (-64.6, 5.4, 75.4, 145.4):
        for sx in (-15.0, 15.0):
            add_spacer_vec('05', 'V-밸리 인테이크 런너 기둥', (sx, Y_BULK_TOP + 1.6, iz), (0, 1, 0), 35, 1.6, True)
            add_nut_vec('05', '인테이크 플레넘 고정 너트', (sx, Y_PLENUM + 1.6, iz), (0, 1, 0))
    add_part('05', 'frame-5x13-pcb', 'V-밸리 로커 브릿지 전방 (5×13 PCB)',
             (0.0, Y_PLENUM, -19.6), up=(0, 1, 0), xdir=(0, 0, 1))
    add_part('05', 'frame-5x13-pcb', 'V-밸리 로커 브릿지 후방 (5×13 PCB)',
             (0.0, Y_PLENUM, 100.4), up=(0, 1, 0), xdir=(0, 0, 1))
    for sx in (-15.0, 15.0):
        add_part('05', 'frame-s3-pcb', '로커 브릿지 스플라이스 (소3)',
                 (sx, Y_PLENUM - 1.6, 45.4), up=(0, 1, 0), xdir=(0, 0, 1), ax=(0, -1, 0))
        for bz in (35.4, 45.4, 55.4):
            add_bolt_nut_vec('05', '로커 브릿지 스플라이스 체결', (sx, Y_PLENUM - 1.6, bz), (0, 1, 0), 3.2, 6)

    # ★ 6×고정 회전축(G) 피벗 페데스탈 (MOD 04 펌프 로커가 공중 부양 없이 회전축에 물리적 직결!)
    #   z_ped = z_crk2 + 5.0 = [-58.6, +11.4, +81.4]
    #   l-frame-2x2 바닥 구멍 z_ped+4, z_ped+14 = [-54.6/-44.6], [+15.4/+25.4], [+85.4/+95.4] 0.000mm 정합!
    #   세운다리 y=173.4(+14mm) 구멍에 서포트 5(-Z) + 후면 M3×6 + 전면 캡너트(로커 장착 후 체결)!
    for c in CYLINDERS:
        zw = Z_BAYS[c['bay']]
        z_crk2 = zw + Z_CRK2_OFF         # -63.6, +6.4, +76.4
        z_ped = z_crk2 + 5.0             # -58.6, +11.4, +81.4
        gx = c['side'] * X_PIVOT
        tag = f"#{c['idx']} ({'좌' if c['side'] < 0 else '우'})"
        add_part('04', 'l-frame-2x2', f'실린더 {tag} 펌프 고정 회전축 페데스탈 (L자 2×2)',
                 (gx, Y_PLENUM + 1.6, z_ped), up=(0, 1, 0), xdir=(0, 0, -1), ax=(0, 1, 0))
        for dz in (4.0, 14.0):
            # 볼트 머리를 상단 안쪽(160.4, R=2.65<3.0)에 두고 너트를 아래(157.8)에 체결 → 모서리 간섭 0!
            add_bolt_nut_vec('04', f'펌프 페데스탈 {tag} 바닥 체결',
                             (gx, Y_PLENUM + 2.6, z_ped + dz), (0, -1, 0), 2.6, 6)
        # 고정 회전축 G 베어링 저널 (서포트 5, z_ped → z_crk2) + 후면 M3×6 + 전면 캡너트(로커 L2 전면 z_crk2-1.6)
        add_spacer_vec('04', f'실린더 {tag} 펌프 고정 회전축 G', (gx, Y_PIVOT, z_ped), (0, 0, -1), 5, 1.0, True)
        add_capnut_vec('04', f'실린더 {tag} 펌프 고정 회전축 캡너트', (gx, Y_PIVOT, z_crk2 - 1.6), (0, 0, -1))

    # 후방 트윈 ITB 흡기 스택 (x=±15, z=135.4 — 페데스탈과 36mm 이격!)
    for sx in (-15.0, 15.0):
        add_spacer_vec('05', '후방 ITB 흡기 스택', (sx, Y_PLENUM + 1.6, 135.4), (0, 1, 0), 15, 1.6, True)
        add_capnut_vec('05', '후방 ITB 흡기 스택 캡너트', (sx, Y_PLENUM + 1.6 + 15.0, 135.4), (0, 1, 0))

    # 4×LED 보드 (CPU OUT1~4 ≤ 5, 페데스탈/로커와 Z 완전 분리!)
    led_specs = [
        ('led-board-green-s',  '엔진 운전 상태 LED (초록 · OUT4)',          -74.6, -11.8, (1, 0, 0),  'status'),
        ('led-board-red-s',    'Bay 1 (#1/#2) 점화 플러그 LED (빨강 · OUT1)', -34.6, +11.8, (-1, 0, 0), 'sparkBay0'),
        ('led-board-orange-s', 'Bay 2 (#3/#4) 점화 플러그 LED (주황 · OUT2)',  35.4, +11.8, (-1, 0, 0), 'sparkBay1'),
        ('led-board-red-s',    'Bay 3 (#5/#6) 점화 플러그 LED (빨강 · OUT3)', 105.4, +11.8, (-1, 0, 0), 'sparkBay2'),
    ]
    for pid, name, zh, zoff, xdir, tag in led_specs:
        add_spacer_vec('05', f'{name} 스탠드오프', (0.0, Y_PLENUM + 1.6, zh), (0, 1, 0), 10, 1.6, True)
        add_part('05', pid, name, (0.0, Y_PLENUM + 11.6, zh + zoff), up=(0, 1, 0), xdir=xdir, tag=tag, ax=(0, 1, 0))
        add_nut_vec('05', f'{name} 고정 너트', (0.0, Y_PLENUM + 13.2, zh), (0, 1, 0))


# ═══════════════════════════════════════════════════════════════════════
# ── BOM 집계 (정적 + 동적 1:1 완전 일치)
# ═══════════════════════════════════════════════════════════════════════
PART_LABELS = {
    'frame-big-main':         ('빅 메인 프레임 (12×16 PCB)',     '158×118×1.6 mm · FR-4'),
    'frame-main-pcb':         ('메인 프레임 (8×12 PCB)',         '118×78×1.6 mm · FR-4'),
    'frame-5x13-pcb':         ('5×13 프레임 (PCB)',              '118×38×1.6 mm · FR-4'),
    'frame-m16-pcb':          ('중16 프레임 (2×16 PCB)',         '158×18×1.6 mm · FR-4'),
    'frame-m6-pcb':           ('중6 프레임 (2×6 PCB)',           '58×18×1.6 mm · FR-4'),
    'frame-s7-pcb':           ('소7 68mm 프레임 (1×7 PCB)',           '68×8×1.6 mm · 로드/로커 펌프/실린더 기둥'),
    'frame-s4-pcb':           ('소4 프레임 (1×4 PCB)',           '38×8×1.6 mm · 척추/브릿지 스플라이스'),
    'frame-s3-pcb':           ('소3 프레임 (1×3 PCB)',           '28×8×1.6 mm · 실린더/헤드 스플라이스'),
    'l-frame-2x6':            ('L자 프레임 2×6',                 '18×58×1.0 mm · SUS 304'),
    'l-frame-2x2':            ('L자 프레임 2×2',                 '18×18×1.0 mm · 앵커/헤드/펌프 회전축 페데스탈'),
    'l-frame-6x6':            ('L자 프레임 6×6 (3D 피스톤 크라운)', '18×18×18 mm · SUS 304'),
    'l-frame-120-2x2':        ('120° L자 프레임 2×2 (M3 탭)',    '120° 절곡 · 60° V-뱅크 앵커 · SUS 304'),
    'dc-motor-400-rs':        ('DC 모터 400rpm',                 '60×40×20 mm · 6기통 고회전 구동'),
    'wheel-guide-40-yellow':  ('Ø40 노란 휠가이드',              'Ø40×8 mm · 크랭크 카운터웨이트'),
    'cpu-board-8m':           ('CPU 보드 8M (엔진 ECU)',         '83×61×14 mm · M1~M4 + OUT1~4'),
    'motor-drive-set':        ('DC 드라이브 보드 (확장)',        '50×50×17 mm · M5~M6 6모터 확장'),
    'battery-case-4aa':       ('AA 4구 배터리케이스 (6V)',       '74×62×18 mm · 전원부'),
    'led-board-red-s':        ('LED 보드 [S] 빨강',              'Bay 1/3 점화 플러그 LED'),
    'led-board-orange-s':     ('LED 보드 [S] 주황',              'Bay 2 점화 플러그 LED'),
    'led-board-green-s':      ('LED 보드 [S] 초록',              '엔진 운전 상태 LED'),
    's-hook-35':              ('후크 S35 (손목핀)',              '유효축 3.4 mm · 정확히 2장 밀착(3.2 mm)'),
    'bolt-m26x10':            ('M2.6×10 허브 볼트',              '크랭크축 중심 고정'),
    'bolt-m3x6':              ('M3×6 볼트',                      '표준 구조/서포트 체결'),
    'bolt-m3x10':             ('M3×10 볼트',                     '배터리팩 귀(2.5T) 전용'),
    'nut-m3':                 ('M3 육각 너트',                   'AF 5.5 · H 2.4 mm'),
    'cap-nut-m3':             ('M3 캡너트 (돔)',                 '크랭크핀 · 회전축 G · 피스톤 돔 · 밸브커버 · 배기'),
    'support-spacer:5':       ('서포트 5 mm (크랭크핀 · 회전축 G)', 'M3 암/수 · 회전 베어링 저널'),
    'support-spacer:10':      ('서포트 10 mm',                   '방진 다리 · 밸브커버 · LED 스탠드오프'),
    'support-spacer:15':      ('서포트 15 mm',                   '배기 헤더 런너 · 후방 ITB 스택'),
    'support-spacer:25':      ('서포트 25 mm',                   '400RPM 모터 마운트 기둥'),
    'support-spacer:30':      ('서포트 30 mm',                   '엔진 다이노 마운트 기둥'),
    'support-spacer:35':      ('서포트 35 mm',                   'V-밸리 로커 브릿지 기둥'),
}


def compute_bom():
    cnt = Counter()
    for p in STATIC_PARTS:
        key = f"support-spacer:{p['length']}" if p['id'] == 'support-spacer' else p['id']
        cnt[key] += 1
    # 동적부 (assemble.js 1:1 정확 집계):
    # MOD 03 × 6기통: wheel-guide-40-yellow(1) + bolt-m26x10(1) + support-spacer:5(1) + bolt-m3x6(1) + cap-nut-m3(1)
    cnt['wheel-guide-40-yellow'] += 6
    cnt['bolt-m26x10'] += 6
    cnt['support-spacer:5'] += 6
    cnt['bolt-m3x6'] += 6
    cnt['cap-nut-m3'] += 6
    # MOD 04 × 6기통: frame-s7-pcb(커넥팅로드 1) + frame-s7-pcb(고정 회전축 로커 펌프 1) + s-hook-35(1)
    #   + l-frame-6x6(3D 피스톤 크라운 1) + (bolt-m3x6 + nut-m3)×2 + bolt-m3x6(1) + cap-nut-m3(1)
    cnt['frame-s7-pcb'] += 12
    cnt['s-hook-35'] += 6
    cnt['l-frame-6x6'] += 6
    cnt['bolt-m3x6'] += 18
    cnt['nut-m3'] += 12
    cnt['cap-nut-m3'] += 6
    return cnt


def write_assembly_js(bom):
    ids = sorted({k.split(':')[0] for k in bom.keys()})
    js = [
        '// 자동 생성: python3 tools/engine_blueprint.py',
        '// 로보로보 7호 60° V6 6기통 400RPM 4행정 엔진 로봇 (ROBO-V6 400R · Grounded 4-Bar Rocker)',
        f'export const SHEETS = {json.dumps(SHEETS, ensure_ascii=False, indent=2)};',
        f'export const ENG = {json.dumps(ENG, ensure_ascii=False, indent=2)};',
        f'export const ENGINE_PART_IDS = {json.dumps(ids, ensure_ascii=False)};',
        f'export const STATIC_PARTS = {json.dumps(STATIC_PARTS, ensure_ascii=False)};',
        'export default STATIC_PARTS;',
        '',
    ]
    out_path = os.path.join(SRC_DIR, 'assembly.js')
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(js))
    return out_path, ids


# ═══════════════════════════════════════════════════════════════════════
# ── KS B 0001 / ISO 128 A3 (1600×1131 px) 전문가용 설계도면 5면 생성
# ═══════════════════════════════════════════════════════════════════════
W, H = 1600, 1131


def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def svg_defs():
    return '''<defs>
  <pattern id="gridFine" width="20" height="20" patternUnits="userSpaceOnUse">
    <path d="M 20 0 L 0 0 0 20" fill="none" stroke="#e2e8f0" stroke-width="0.45"/>
  </pattern>
  <marker id="arr" viewBox="0 0 10 6" refX="10" refY="3" markerWidth="8" markerHeight="5" orient="auto-start-reverse">
    <path d="M0,0 L10,3 L0,6 Z" fill="#1e3a8a"/>
  </marker>
  <marker id="dot" viewBox="0 0 6 6" refX="3" refY="3" markerWidth="5" markerHeight="5">
    <circle cx="3" cy="3" r="2.2" fill="#0f172a"/>
  </marker>
</defs>'''


def iso_sheet_frame(sheet_no, total_sheets, dwg_no, title_kr, title_en, scale_str, subtitle):
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Noto Sans KR, Pretendard, DejaVu Sans, sans-serif">',
        svg_defs(),
        f'<rect width="{W}" height="{H}" fill="#fcfcfd"/>',
        f'<rect x="18" y="18" width="{W-36}" height="{H-36}" fill="none" stroke="#0f172a" stroke-width="2.2"/>',
        f'<rect x="40" y="40" width="{W-80}" height="{H-80}" fill="none" stroke="#0f172a" stroke-width="1.3"/>',
    ]
    cw, rh = (W - 80) / 8, (H - 80) / 6
    for i in range(8):
        cx = 40 + (i + 0.5) * cw
        out.append(f'<text x="{cx:.1f}" y="33" text-anchor="middle" font-size="11" font-weight="700" fill="#334155">{i+1}</text>')
        out.append(f'<text x="{cx:.1f}" y="{H-25}" text-anchor="middle" font-size="11" font-weight="700" fill="#334155">{i+1}</text>')
        if i > 0:
            x = 40 + i * cw
            out.append(f'<line x1="{x:.1f}" y1="18" x2="{x:.1f}" y2="40" stroke="#0f172a" stroke-width="0.9"/>')
            out.append(f'<line x1="{x:.1f}" y1="{H-40}" x2="{x:.1f}" y2="{H-18}" stroke="#0f172a" stroke-width="0.9"/>')
    for j, ch in enumerate('ABCDEF'):
        cy = 40 + (j + 0.5) * rh + 4
        out.append(f'<text x="29" y="{cy:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="#334155">{ch}</text>')
        out.append(f'<text x="{W-29}" y="{cy:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="#334155">{ch}</text>')
        if j > 0:
            y = 40 + j * rh
            out.append(f'<line x1="18" y1="{y:.1f}" x2="40" y2="{y:.1f}" stroke="#0f172a" stroke-width="0.9"/>')
            out.append(f'<line x1="{W-40}" y1="{y:.1f}" x2="{W-18}" y2="{y:.1f}" stroke="#0f172a" stroke-width="0.9"/>')

    out.append(f'<rect x="40" y="40" width="{W-80}" height="34" fill="#0f172a"/>')
    out.append(f'<text x="54" y="62" font-size="14" font-weight="800" fill="#f8fafc">ROBO-V6 400R  |  {esc(title_kr)}</text>')
    out.append(f'<text x="{W-54}" y="61" text-anchor="end" font-size="11" fill="#93c5fd">{esc(subtitle)}</text>')

    tx, ty, tw, th = W - 540, H - 166, 500, 126
    out.append(f'<rect x="{tx}" y="{ty}" width="{tw}" height="{th}" fill="#ffffff" stroke="#0f172a" stroke-width="1.8"/>')
    for dy in (34, 68, 98):
        out.append(f'<line x1="{tx}" y1="{ty+dy}" x2="{tx+tw}" y2="{ty+dy}" stroke="#0f172a" stroke-width="1.1"/>')
    for dx in (145, 285, 400):
        out.append(f'<line x1="{tx+dx}" y1="{ty+68}" x2="{tx+dx}" y2="{ty+th}" stroke="#0f172a" stroke-width="1.0"/>')
    out.append(f'<text x="{tx+10}" y="{ty+13}" font-size="8.2" fill="#64748b">PROJECT / ASSEMBLY SYSTEM</text>')
    out.append(f'<text x="{tx+10}" y="{ty+28}" font-size="12" font-weight="800" fill="#0f172a">ROBOROBO KIT 7 · 60° V6 6기통 400RPM (고정 회전축 4절 펌프)</text>')
    out.append(f'<text x="{tx+10}" y="{ty+46}" font-size="8.2" fill="#64748b">DRAWING TITLE</text>')
    out.append(f'<text x="{tx+10}" y="{ty+61}" font-size="9.5" font-weight="800" fill="#1e3a8a">{esc(title_en)} — {esc(title_kr.split("(")[0].strip())}</text>')
    out.append(f'<text x="{tx+8}" y="{ty+79}" font-size="7.8" fill="#64748b">DWG NO.</text>')
    out.append(f'<text x="{tx+8}" y="{ty+93}" font-size="10.8" font-weight="700" fill="#0f172a">{dwg_no}</text>')
    out.append(f'<text x="{tx+153}" y="{ty+79}" font-size="7.8" fill="#64748b">SCALE / UNITS</text>')
    out.append(f'<text x="{tx+153}" y="{ty+93}" font-size="10.5" font-weight="700" fill="#0f172a">{scale_str} (mm)</text>')
    out.append(f'<text x="{tx+292}" y="{ty+79}" font-size="7.8" fill="#64748b">3RD ANGLE</text>')
    px0, py0 = tx + 322, ty + 87
    out.append(f'<circle cx="{px0}" cy="{py0}" r="6.8" fill="none" stroke="#0f172a" stroke-width="1.1"/>')
    out.append(f'<circle cx="{px0}" cy="{py0}" r="3.4" fill="none" stroke="#0f172a" stroke-width="1.0"/>')
    out.append(f'<line x1="{px0-10}" y1="{py0}" x2="{px0+38}" y2="{py0}" stroke="#dc2626" stroke-width="0.6" stroke-dasharray="5,2,1,2"/>')
    out.append(f'<polygon points="{px0+13},{py0-4} {px0+31},{py0-7} {px0+31},{py0+7} {px0+13},{py0+4}" fill="none" stroke="#0f172a" stroke-width="1.1"/>')
    out.append(f'<text x="{tx+408}" y="{ty+79}" font-size="7.8" fill="#64748b">SHEET</text>')
    out.append(f'<text x="{tx+408}" y="{ty+93}" font-size="11.2" font-weight="800" fill="#0f172a">{sheet_no} / {total_sheets}</text>')
    out.append(f'<text x="{tx+8}" y="{ty+109}" font-size="7.8" fill="#64748b">KINEMATIC DOF</text>')
    out.append(f'<text x="{tx+8}" y="{ty+121}" font-size="8.8" font-weight="700" fill="#15803d">1-DOF 4-BAR · μ=82~114°</text>')
    out.append(f'<text x="{tx+153}" y="{ty+109}" font-size="7.8" fill="#64748b">7-DISCIPLINE CDR</text>')
    out.append(f'<text x="{tx+153}" y="{ty+121}" font-size="8.5" font-weight="800" fill="#15803d">6×400RPM · 0 COL · 6×2T</text>')
    out.append(f'<text x="{tx+292}" y="{ty+109}" font-size="7.8" fill="#64748b">STANDARD</text>')
    out.append(f'<text x="{tx+292}" y="{ty+121}" font-size="8.8" font-weight="700" fill="#0f172a">KS B 0001 / ISO 128</text>')
    out.append(f'<text x="{tx+408}" y="{ty+109}" font-size="7.8" fill="#64748b">REV / SIZE</text>')
    out.append(f'<text x="{tx+408}" y="{ty+121}" font-size="9.5" font-weight="800" fill="#1e3a8a">REV C · A3</text>')
    return out


def dim_h(out, x1, x2, y, label, y_ref1=None, y_ref2=None, col='#1e3a8a'):
    if y_ref1 is not None:
        out.append(f'<line x1="{x1:.1f}" y1="{y_ref1:.1f}" x2="{x1:.1f}" y2="{y + (6 if y > y_ref1 else -6):.1f}" stroke="{col}" stroke-width="0.7" opacity="0.75"/>')
    if y_ref2 is not None:
        out.append(f'<line x1="{x2:.1f}" y1="{y_ref2:.1f}" x2="{x2:.1f}" y2="{y + (6 if y > y_ref2 else -6):.1f}" stroke="{col}" stroke-width="0.7" opacity="0.75"/>')
    out.append(f'<line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" stroke="{col}" stroke-width="0.9" marker-start="url(#arr)" marker-end="url(#arr)"/>')
    mx = (x1 + x2) / 2.0
    tw = max(44, len(label) * 6.4 + 10)
    out.append(f'<rect x="{mx - tw/2:.1f}" y="{y - 8:.1f}" width="{tw:.1f}" height="15" fill="#fcfcfd"/>')
    out.append(f'<text x="{mx:.1f}" y="{y + 3.5:.1f}" text-anchor="middle" font-size="10" font-weight="700" fill="{col}">{esc(label)}</text>')


def dim_v(out, y1, y2, x, label, x_ref1=None, x_ref2=None, col='#1e3a8a'):
    if x_ref1 is not None:
        out.append(f'<line x1="{x_ref1:.1f}" y1="{y1:.1f}" x2="{x + (6 if x > x_ref1 else -6):.1f}" y2="{y1:.1f}" stroke="{col}" stroke-width="0.7" opacity="0.75"/>')
    if x_ref2 is not None:
        out.append(f'<line x1="{x_ref2:.1f}" y1="{y2:.1f}" x2="{x + (6 if x > x_ref2 else -6):.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="0.7" opacity="0.75"/>')
    out.append(f'<line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="0.9" marker-start="url(#arr)" marker-end="url(#arr)"/>')
    my = (y1 + y2) / 2.0
    out.append(f'<g transform="translate({x - 5:.1f},{my:.1f}) rotate(-90)"><rect x="-32" y="-8" width="64" height="14" fill="#fcfcfd"/><text x="0" y="3" text-anchor="middle" font-size="10" font-weight="700" fill="{col}">{esc(label)}</text></g>')


def balloon(out, num, tx, ty, bx, by, col='#0f172a'):
    out.append(f'<line x1="{tx:.1f}" y1="{ty:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="{col}" stroke-width="0.95" marker-start="url(#dot)"/>')
    out.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="11" fill="#ffffff" stroke="{col}" stroke-width="1.3"/>')
    out.append(f'<text x="{bx:.1f}" y="{by+3.8:.1f}" text-anchor="middle" font-size="10" font-weight="800" fill="{col}">{num}</text>')


def draw_link_bar(out, p1, p2, w_px, fill, stroke='#0f172a', sw=1.4):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    L = math.hypot(dx, dy) or 1.0
    ang = math.degrees(math.atan2(dy, dx))
    r = w_px / 2.0
    out.append(f'<g transform="translate({p1[0]:.1f},{p1[1]:.1f}) rotate({ang:.2f})">'
               f'<rect x="{-r:.1f}" y="{-r:.1f}" width="{L + 2*r:.1f}" height="{w_px:.1f}" rx="{r:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
               f'</g>')


def draw_v6_front(out, ox, oy, sc, deg720=30.0, show_balloons=False):
    """60° V6 정면도 (고정 회전축 G 4절 크랭크-로커 펌프 구조 명시)."""
    st = solve_v6(deg720)
    def P(x, y): return (ox + x * sc, oy - y * sc)

    xL, yB = P(-59, Y_BASE + 1.6)
    out.append(f'<rect x="{xL:.1f}" y="{yB:.1f}" width="{118*sc:.1f}" height="{1.6*sc:.1f}" fill="#1e293b"/>')
    for sx in (-55, 55):
        fx, fy = P(sx - 3, Y_BASE)
        out.append(f'<rect x="{fx:.1f}" y="{fy:.1f}" width="{6*sc:.1f}" height="{10*sc:.1f}" fill="#cbd5e1" stroke="#334155"/>')
        mx, my = P(sx - 3, Y_DECK)
        out.append(f'<rect x="{mx:.1f}" y="{my:.1f}" width="{6*sc:.1f}" height="{30*sc:.1f}" fill="#cbd5e1" stroke="#334155"/>')
    ex, ey = P(-40, Y_BASE + 19.6)
    out.append(f'<rect x="{ex:.1f}" y="{ey:.1f}" width="{80*sc:.1f}" height="{18*sc:.1f}" fill="#dcfce7" stroke="#15803d"/>')
    dx0, dy0 = P(-59, Y_DECK + 1.6)
    out.append(f'<rect x="{dx0:.1f}" y="{dy0:.1f}" width="{118*sc:.1f}" height="{1.6*sc:.1f}" fill="#1e293b"/>')
    bx0, by0 = P(-59, Y_BULK_TOP)
    out.append(f'<rect x="{bx0:.1f}" y="{by0:.1f}" width="{118*sc:.1f}" height="{78*sc:.1f}" fill="#e2e8f0" stroke="#0f172a" stroke-width="1.3"/>')
    # V-밸리 척추 + 로커 브릿지 + 페데스탈(G)
    vx0, vy0 = P(-19, Y_BULK_TOP + 1.6)
    out.append(f'<rect x="{vx0:.1f}" y="{vy0:.1f}" width="{38*sc:.1f}" height="{1.6*sc:.1f}" fill="#1e293b"/>')
    for sx in (-15, 15):
        rx, ry = P(sx - 3, Y_PLENUM)
        out.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{6*sc:.1f}" height="{35*sc:.1f}" fill="#cbd5e1" stroke="#334155"/>')
        # L자 2×2 피벗 페데스탈
        px_p, py_p = P(sx - 4, Y_PLENUM + 19.6)
        out.append(f'<rect x="{px_p:.1f}" y="{py_p:.1f}" width="{8*sc:.1f}" height="{18*sc:.1f}" fill="#94a3b8" stroke="#0f172a" stroke-width="1.2"/>')
    plx, ply = P(-19, Y_PLENUM + 1.6)
    out.append(f'<rect x="{plx:.1f}" y="{ply:.1f}" width="{38*sc:.1f}" height="{1.6*sc:.1f}" fill="#1e293b"/>')
    lx, ly = P(0, Y_PLENUM + 18)
    out.append(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="{4.5*sc:.1f}" fill="#ef4444" stroke="#991b1b" stroke-width="1.2"/>')

    for side in (-1, +1):
        p1 = P(*bank_xy(side, S_OUTER_BASE, D_OUTER_BASE))
        p2 = P(*bank_xy(side, S_HEAD_DECK, D_OUTER_BASE))
        draw_link_bar(out, p1, p2, 3.2 * sc, '#334155', '#0f172a', 1.2)
        h1 = P(*bank_xy(side, S_HEAD_DECK + 0.8, D_HEAD_MID - 9))
        h2 = P(*bank_xy(side, S_HEAD_DECK + 0.8, D_HEAD_MID + 9))
        draw_link_bar(out, h1, h2, 2.8 * sc, '#1e293b', '#0f172a', 1.2)
        v1 = P(*bank_xy(side, S_HEAD_DECK + 12.4, D_HEAD_MID - 9))
        v2 = P(*bank_xy(side, S_HEAD_DECK + 12.4, D_HEAD_MID + 9))
        draw_link_bar(out, v1, v2, 3.2 * sc, '#475569', '#0f172a', 1.3)
        e1 = P(*bank_xy(side, S_PILLAR_MID, D_OUTER_BASE + 3.2))
        e2 = P(*bank_xy(side, S_PILLAR_MID, D_OUTER_BASE + 18.2))
        draw_link_bar(out, e1, e2, 5.5 * sc, '#cbd5e1', '#334155', 1.0)
        ex1 = P(*bank_xy(side, S_PILLAR_MID - 9, D_OUTER_BASE + 19.0))
        ex2 = P(*bank_xy(side, S_PILLAR_MID + 9, D_OUTER_BASE + 19.0))
        draw_link_bar(out, ex1, ex2, 3.0 * sc, '#1e293b', '#0f172a', 1.2)

    # Bay 1 (#1 좌, #2 우) 크랭크 + 커넥팅로드 + 고정 회전축 G 펌프 로커 + 3D 스테인리스 크라운
    for c in st['cyls'][:2]:
        cx, cy = P(*c['C'])
        px, py = P(*c['P'])
        gx, gy = P(*c['G'])
        hx, hy = P(*c['H'])
        rdx, rdy = c['rDir']
        rux, ruy = c['rUp']
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{20*sc:.1f}" fill="#facc15" stroke="#a16207" stroke-width="1.5"/>')
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{4.2*sc:.1f}" fill="#475569" stroke="#0f172a"/>')
        # 커넥팅로드 (P → H)
        draw_link_bar(out, (px, py), (hx, hy), 7.5 * sc, '#3b82f6', '#1e3a8a', 1.3)
        # 고정 회전축 로커 펌프 암 (G → H, L=50mm)
        draw_link_bar(out, (gx, gy), (hx, hy), 7.8 * sc, '#16a34a', '#14532d', 1.3)
        # 3D 스테인리스 피스톤 크라운 (t=30, +14mm rUp)
        mx = c['G'][0] + 30 * rdx
        my = c['G'][1] + 30 * rdy
        cr1 = P(mx - 9 * rdx + 14 * rux, my - 9 * rdy + 14 * ruy)
        cr2 = P(mx + 9 * rdx + 14 * rux, my + 9 * rdy + 14 * ruy)
        draw_link_bar(out, cr1, cr2, 4.2 * sc, '#cbd5e1', '#0f172a', 1.4)
        # 관절 마커 (P 크랭크핀, G 고정 회전축, H 노란 S후크)
        out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{3.6*sc:.1f}" fill="#e2e8f0" stroke="#0f172a" stroke-width="1.2"/>')
        out.append(f'<circle cx="{gx:.1f}" cy="{gy:.1f}" r="{4.2*sc:.1f}" fill="#dc2626" stroke="#7f1d1d" stroke-width="1.3"/>')
        out.append(f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="{3.4*sc:.1f}" fill="#eab308" stroke="#713f12" stroke-width="1.2"/>')

    out.append(f'<text x="{ox:.1f}" y="{oy - 208*sc:.1f}" text-anchor="middle" font-size="11" font-weight="800" fill="#dc2626">60° V6 · 1-DOF GROUNDED 4-BAR ROCKER PUMP (G 고정 회전축)</text>')
    if show_balloons:
        balloon(out, '1', *P(0, Y_BASE), ox - 135, oy - 12)
        balloon(out, '2', *P(-55, Y_BULK_MID), ox - 165, oy - 110)
        balloon(out, '3', *P(-30, Y_CRANK), ox - 165, oy - 175)
        balloon(out, '4', *P(-X_PIVOT, Y_PIVOT), ox - 155, oy - 345, '#dc2626')
        balloon(out, '5', *P(*bank_xy(1, S_HEAD_DECK + 12, 0)), ox + 175, oy - 365)
        balloon(out, '6', *P(0, Y_PLENUM + 18), ox + 145, oy - 395)
        balloon(out, '7', *P(*bank_xy(1, S_PILLAR_MID, D_OUTER_BASE + 19)), ox + 195, oy - 245)


def draw_v6_side(out, ox, oy, sc, deg720=30.0):
    st = solve_v6(deg720)
    def P(z, y): return (ox + z * sc, oy - y * sc)

    x0, y0 = P(-79, Y_BASE + 1.6)
    out.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{238*sc:.1f}" height="{1.6*sc:.1f}" fill="#1e293b"/>')
    x1, y1 = P(-79, Y_DECK + 1.6)
    out.append(f'<rect x="{x1:.1f}" y="{y1:.1f}" width="{238*sc:.1f}" height="{1.6*sc:.1f}" fill="#1e293b"/>')
    for z in (-75, 45, 155):
        fx, fy = P(z - 3, Y_BASE)
        out.append(f'<rect x="{fx:.1f}" y="{fy:.1f}" width="{6*sc:.1f}" height="{10*sc:.1f}" fill="#cbd5e1" stroke="#334155"/>')
        mx, my = P(z - 3, Y_DECK)
        out.append(f'<rect x="{mx:.1f}" y="{my:.1f}" width="{6*sc:.1f}" height="{30*sc:.1f}" fill="#cbd5e1" stroke="#334155"/>')
    for za, zb, col, lbl in ((-72.5, -22.5, '#dbeafe', 'A3 확장'), (-3, 58, '#dcfce7', 'CPU 8M'), (94, 156, '#fef3c7', 'AA×4')):
        rx, ry = P(za, Y_BASE + 18)
        out.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{(zb-za)*sc:.1f}" height="{16.4*sc:.1f}" fill="{col}" stroke="#334155" stroke-width="0.9"/>')
        out.append(f'<text x="{(rx + (zb-za)*sc/2):.1f}" y="{ry + 11*sc:.1f}" text-anchor="middle" font-size="8.5" font-weight="700" fill="#0f172a">{lbl}</text>')

    for b_idx, zw in enumerate(Z_BAYS):
        bx, by = P(zw, Y_BULK_TOP)
        out.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{2.2*sc:.1f}" height="{78*sc:.1f}" fill="#334155"/>')
        mx, my = P(zw - 36.4, 112.2)
        out.append(f'<rect x="{mx:.1f}" y="{my:.1f}" width="{33*sc:.1f}" height="{60*sc:.1f}" rx="3" fill="#475569" stroke="#0f172a"/>')
        out.append(f'<rect x="{mx + 5*sc:.1f}" y="{my + 18*sc:.1f}" width="{22*sc:.1f}" height="{20*sc:.1f}" fill="#22c55e" opacity="0.85"/>')
        out.append(f'<text x="{mx + 16*sc:.1f}" y="{my + 31*sc:.1f}" text-anchor="middle" font-size="7.5" font-weight="800" fill="#052e16">400</text>')
        wx, wy = P(zw + Z_WG_OFF, Y_CRANK + 20)
        out.append(f'<rect x="{wx:.1f}" y="{wy:.1f}" width="{3.5*sc:.1f}" height="{40*sc:.1f}" fill="#facc15" stroke="#a16207"/>')
        c = st['cyls'][b_idx * 2 + 1]
        z_crk2 = zw + Z_CRK2_OFF
        # 고정 회전축 G 마커 (빨강) + 3D 피스톤 크라운
        gx, gy = P(z_crk2, Y_PIVOT)
        out.append(f'<circle cx="{gx:.1f}" cy="{gy:.1f}" r="{4.2*sc:.1f}" fill="#dc2626" stroke="#7f1d1d"/>')
        rdx, rdy = c['rDir']
        rux, ruy = c['rUp']
        cy_top = c['G'][1] + 30 * rdy + 16 * ruy
        px0, py0 = P(z_crk2, cy_top)
        out.append(f'<rect x="{px0:.1f}" y="{py0:.1f}" width="{18*sc:.1f}" height="{20*sc:.1f}" fill="#cbd5e1" stroke="#0f172a" stroke-width="1.2"/>')
        out.append(f'<text x="{px0 + 9*sc:.1f}" y="{py0 - 4:.1f}" text-anchor="middle" font-size="8.5" font-weight="800" fill="#dc2626">#{c["idx"]}</text>')

    _, y_low = bank_xy(1, S_LOWER_RAIL, D_OUTER_BASE)
    _, y_up = bank_xy(1, S_UPPER_RAIL, D_OUTER_BASE)
    _, y_vc = bank_xy(1, S_HEAD_DECK + 12.4, D_HEAD_MID)
    _, y_ex = bank_xy(1, S_PILLAR_MID, D_OUTER_BASE + 19)
    for yv, za, zb, h_mm, fill in (
        (y_low, -68.6, 149.4, 5, '#1e293b'),
        (y_up,  -68.6, 149.4, 5, '#1e293b'),
        (y_vc,  -68.6, 149.4, 7, '#475569'),
        (y_ex,  -48.6, 109.4, 6, '#94a3b8'),
    ):
        rx, ry = P(za, yv + h_mm / 2)
        out.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{(zb-za)*sc:.1f}" height="{h_mm*sc:.1f}" fill="{fill}" stroke="#0f172a" stroke-width="0.9"/>')
    for lz, col in ((-86.4, '#22c55e'), (-22.8, '#ef4444'), (47.2, '#f97316'), (117.2, '#ef4444')):
        lx, ly = P(lz, Y_PLENUM + 20)
        out.append(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="{4.2*sc:.1f}" fill="{col}" stroke="#0f172a"/>')


def build_sheet_01(bom):
    out = iso_sheet_frame(1, 5, 'DWG-V6-001', '전체 조립도 (고정 회전축 4절 펌프 · 정밀 부품표)',
                          'GENERAL ASSEMBLY & BILL OF MATERIALS', '1 : 0.45',
                          '60° V6 6기통 400RPM · 고정 회전축(G) 1-DOF 4절 링크 · 전선 0')
    out.append('<rect x="52" y="84" width="990" height="994" fill="url(#gridFine)" stroke="#cbd5e1"/>')
    out.append('<text x="68" y="106" font-size="12" font-weight="800" fill="#0f172a">FRONT ELEVATION (정면도 — 빨간점 G = 고정 회전축 베어링 · 1-DOF 4절 크랭크-로커)</text>')
    draw_v6_front(out, 320, 560, 1.82, deg720=30.0, show_balloons=True)
    dim_h(out, 320 - 59 * 1.82, 320 + 59 * 1.82, 586, '베이스 폭 118.0', 560, 560)
    dim_v(out, 560 - 200 * 1.82, 560, 108, '전고 202.0', 220, 220)

    out.append('<text x="68" y="636" font-size="12" font-weight="800" fill="#0f172a">RIGHT SIDE ELEVATION (우측면도 — 3열 70mm 피치 · 6×400RPM 모터 · 6×고정 회전축 G)</text>')
    draw_v6_side(out, 450, 1020, 1.72, deg720=30.0)
    dim_h(out, 450 - 79 * 1.72, 450 + 159 * 1.72, 1052, '전장 238.0 (3베이 × 70.0 피치)', 1020, 1020)

    bx, by, bw = 1056, 84, 492
    out.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="868" fill="#ffffff" stroke="#0f172a" stroke-width="1.3"/>')
    out.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="28" fill="#1e3a8a"/>')
    out.append(f'<text x="{bx+10}" y="{by+18}" font-size="11" font-weight="800" fill="#ffffff">BILL OF MATERIALS (실물 3D 부품 1:1 정밀 집계)</text>')
    y = by + 44
    out.append(f'<text x="{bx+8}" y="{y}" font-size="9" font-weight="800" fill="#334155">NO</text>')
    out.append(f'<text x="{bx+34}" y="{y}" font-size="9" font-weight="800" fill="#334155">부품명 (KIT 7)</text>')
    out.append(f'<text x="{bx+260}" y="{y}" font-size="9" font-weight="800" fill="#334155">규격 / 역할</text>')
    out.append(f'<text x="{bx+bw-12}" y="{y}" text-anchor="end" font-size="9" font-weight="800" fill="#334155">수량</text>')
    out.append(f'<line x1="{bx}" y1="{y+5}" x2="{bx+bw}" y2="{y+5}" stroke="#0f172a" stroke-width="1"/>')
    y += 20
    total_qty = sum(bom.values())
    for idx, (k, q) in enumerate(sorted(bom.items(), key=lambda kv: (-kv[1], kv[0])), 1):
        lbl, note = PART_LABELS.get(k, (k, ''))
        if idx % 2 == 0:
            out.append(f'<rect x="{bx+1}" y="{y-12}" width="{bw-2}" height="21" fill="#f8fafc"/>')
        out.append(f'<text x="{bx+10}" y="{y}" font-size="8.6" font-weight="700" fill="#475569">{idx:02d}</text>')
        out.append(f'<text x="{bx+34}" y="{y}" font-size="8.8" font-weight="700" fill="#0f172a">{esc(lbl)}</text>')
        out.append(f'<text x="{bx+260}" y="{y}" font-size="8.0" fill="#475569">{esc(note[:28])}</text>')
        out.append(f'<text x="{bx+bw-12}" y="{y}" text-anchor="end" font-size="9.2" font-weight="800" fill="#1e3a8a">{q}</text>')
        y += 21.5
    out.append(f'<line x1="{bx}" y1="{by+836}" x2="{bx+bw}" y2="{by+836}" stroke="#0f172a" stroke-width="1.2"/>')
    out.append(f'<text x="{bx+12}" y="{by+856}" font-size="10.2" font-weight="800" fill="#0f172a">총 부품 수 (공중 부양 0 · 6×고정 회전축 G · 6×S후크 2T)</text>')
    out.append(f'<text x="{bx+bw-12}" y="{by+856}" text-anchor="end" font-size="11.5" font-weight="800" fill="#dc2626">{total_qty} EA</text>')
    out.append('</svg>')
    return '\n'.join(out)


def build_sheet_02():
    out = iso_sheet_frame(2, 5, 'DWG-V6-002', '60° V6 4절 크랭크-로커 단면도 · Z-축 스택업',
                          '60° V-BANK 4-BAR CROSS-SECTION & STACKUP', '1 : 0.30',
                          '고정 회전축 G=(±15, 173.4) · 1-DOF 그라쇼프 · Z=0.0000mm 공면 정합')
    out.append('<rect x="52" y="84" width="760" height="994" fill="url(#gridFine)" stroke="#cbd5e1"/>')
    out.append('<text x="68" y="108" font-size="12" font-weight="800" fill="#0f172a">SECTION A-A · GROUNDED 4-BAR CRANK-ROCKER PUMP (C-P-H-G 폐루프)</text>')
    draw_v6_front(out, 430, 880, 3.25, deg720=0.0, show_balloons=False)
    out.append('<rect x="830" y="84" width="718" height="430" fill="#ffffff" stroke="#0f172a" stroke-width="1.2"/>')
    out.append('<rect x="830" y="84" width="718" height="28" fill="#0f172a"/>')
    out.append('<text x="844" y="102" font-size="11" font-weight="800" fill="#ffffff">AXIAL Z-STACKUP (1개 베이 = 70.0 mm 피치 · 공면 오차 0.0000 mm)</text>')
    rows = [
        ('벌크헤드 (메인 PCB 1.6T)',      'Z_w .. Z_w+1.6',       'Z_w = -10.6 / +59.4 / +129.4'),
        ('400RPM 모터 + 노란 Ø40 크랭크',  'Z_w-46.4 .. Z_w-3.4',  '전면 평면 Z_wg = -57.0 / +13.0 / +83.0'),
        ('크랭크핀 저널 (서포트 5)',       'Z_w-51.4 .. Z_w-46.4', '중심 허브볼트(1.35mm) 대비 +3.65mm 회피'),
        ('CRANK L1 · 커넥팅로드 (소7 68mm)',    'Z_w-53.0 .. Z_w-51.4', 'L=60.0mm (P→H) · 전면 캡너트 고정'),
        ('CRANK L2 · 로커 펌프 암 (소7 68mm)',  'Z_w-54.6 .. Z_w-53.0', 'L=50.0mm (G→H) · S후크 3.20mm 2장 밀착'),
        ('고정 회전축 G 페데스탈 (L자 2×2)','Z_ped = Z_crk2+5.0',  '바닥구멍 -54.6/+15.4/+85.4 0.000mm 정합'),
        ('고정 회전축 G 베어링 (서포트 5)', 'Z_crk2 .. Z_crk2+5.0', '로커 L2(-25 구멍) 직결 + 전면 캡너트 고정'),
        ('3D 스테인리스 크라운 (L자 6×6)', 'Z_crk2 .. Z_crk2+18.0','로커(0,+10) 2볼트 강결 · 헤드 여유 +19.5mm'),
    ]
    yy = 136
    for lbl, rng, note in rows:
        out.append(f'<text x="844" y="{yy}" font-size="10.2" font-weight="800" fill="#0f172a">{esc(lbl)}</text>')
        out.append(f'<text x="1085" y="{yy}" font-size="9.8" font-weight="700" fill="#1d4ed8">{esc(rng)}</text>')
        out.append(f'<text x="1235" y="{yy}" font-size="9.2" fill="#334155">{esc(note)}</text>')
        out.append(f'<line x1="840" y1="{yy+10}" x2="1538" y2="{yy+10}" stroke="#e2e8f0"/>')
        yy += 46

    out.append('<rect x="830" y="530" width="718" height="390" fill="#ffffff" stroke="#0f172a" stroke-width="1.2"/>')
    out.append('<rect x="830" y="530" width="718" height="28" fill="#15803d"/>')
    out.append('<text x="844" y="548" font-size="11" font-weight="800" fill="#ffffff">1-DOF GRASHOF 4-BAR PHYSICAL GROUNDING VERIFICATION</text>')
    checks = [
        '1. 자유도 검증 (Grübler): F = 3(n-1) - 2j = 3(4-1) - 2(4) = 1 DOF (공중 부양 · 자유 회전 불가!)',
        '2. 그라쇼프 조건: s(10) + l(82.6) = 92.6 < p(50) + q(60) = 110.0 → 360° 연속 크랭크-로커!',
        '3. 전달각(μ) 전 구간 82° ~ 114° (이상적 90° 근접 → 400RPM 고속 운전 시 사점/끼임 0건)',
        '4. 직진성: 행정 20.2mm (s=49.7..69.9) 동안 횡편차 ±0.85mm (d=-5.3..-3.6mm)',
        '5. 3D 피스톤 크라운 여유: 실린더 헤드 +19.5mm · 외벽 +22.9mm · 커넥팅로드 +6.3mm',
        '6. 모든 S후크(s-hook-35) 6개: 로드(1.6T) + 로커(1.6T) = 3.20mm ≤ 3.40mm (간극 0.000mm)',
        '7. 6×400RPM 모터 제어: CPU 8M (M1~4, OUT1~4) + Motor Drive Set (M5~6)',
        '8. 전선 0건 · 헛바퀴 0건 · 144포즈 3D OBB 정적/동적 충돌 0건',
    ]
    yy = 584
    for ch in checks:
        out.append(f'<text x="846" y="{yy}" font-size="10.2" font-weight="700" fill="#0f172a">{esc(ch)}</text>')
        yy += 40
    out.append('</svg>')
    return '\n'.join(out)


def build_sheet_03():
    out = iso_sheet_frame(3, 5, 'DWG-V6-003', '720° 4행정 점화 위상 · 변위 곡선',
                          '6-CYL 720° KINEMATICS & FIRING', 'GRAPH',
                          '점화 순서 1-2-3-4-5-6 · 120° 등간격 · 전달각 μ=82°~114° · 400RPM')
    gx, gy, gw, gh = 90, 110, 1420, 410
    out.append(f'<rect x="{gx}" y="{gy}" width="{gw}" height="{gh}" fill="#ffffff" stroke="#0f172a" stroke-width="1.3"/>')
    out.append(f'<text x="{gx+12}" y="{gy+22}" font-size="11.5" font-weight="800" fill="#0f172a">4-BAR ROCKER PISTON STROKE s_H(θ) — 6기통 120° 위상 파동 (BDC 49.7mm ↔ TDC 69.9mm, 행정 20.2mm)</text>')
    for deg in range(0, 721, 60):
        xx = gx + 55 + (deg / 720.0) * (gw - 90)
        out.append(f'<line x1="{xx:.1f}" y1="{gy+36}" x2="{xx:.1f}" y2="{gy+gh-36}" stroke="#e2e8f0" stroke-width="1"/>')
        out.append(f'<text x="{xx:.1f}" y="{gy+gh-16}" text-anchor="middle" font-size="10" font-weight="700" fill="#334155">{deg}°</text>')
    colors = ['#dc2626', '#2563eb', '#ea580c', '#0891b2', '#7c3aed', '#16a34a']
    for ci_idx, c in enumerate(CYLINDERS):
        pts = []
        for deg in range(0, 721, 6):
            st = solve_v6(deg)['cyls'][ci_idx]
            xx = gx + 55 + (deg / 720.0) * (gw - 90)
            yy = gy + gh - 50 - ((st['sH'] - 49.5) / 21.0) * (gh - 110)
            pts.append(f'{xx:.1f},{yy:.1f}')
        out.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{colors[ci_idx]}" stroke-width="2.2"/>')
        lx = gx + 70 + ci_idx * 220
        out.append(f'<line x1="{lx}" y1="{gy+46}" x2="{lx+24}" y2="{gy+46}" stroke="{colors[ci_idx]}" stroke-width="3"/>')
        out.append(f'<text x="{lx+30}" y="{gy+50}" font-size="10" font-weight="800" fill="{colors[ci_idx]}">{esc(c["label"])} ({int(c["phase"])}°)</text>')

    tx, ty, tw, th = 90, 545, 910, 480
    out.append(f'<rect x="{tx}" y="{ty}" width="{tw}" height="{th}" fill="#ffffff" stroke="#0f172a" stroke-width="1.3"/>')
    out.append(f'<rect x="{tx}" y="{ty}" width="{tw}" height="28" fill="#1e3a8a"/>')
    out.append(f'<text x="{tx+12}" y="{ty+19}" font-size="11" font-weight="800" fill="#ffffff">720° 4-STROKE FIRING CHART (매 120°마다 연속 폭발 토크 발생)</text>')
    scols = {'폭발': ('#fecaca', '#b91c1c'), '배기': ('#fef3c7', '#92400e'), '흡입': ('#dbeafe', '#1d4ed8'), '압축': ('#dcfce7', '#15803d')}
    for ci_idx, c in enumerate(CYLINDERS):
        ry = ty + 54 + ci_idx * 64
        out.append(f'<text x="{tx+16}" y="{ry+24}" font-size="11" font-weight="800" fill="#0f172a">CYL #{c["idx"]}</text>')
        for step in range(4):
            seg_start = (c['phase'] + step * 180.0) % 720.0
            sname = ['폭발', '배기', '흡입', '압축'][step]
            bg, fg = scols[sname]
            segs = [(seg_start, seg_start + 180.0)] if seg_start + 180.0 <= 720.0 else [(seg_start, 720.0), (0.0, seg_start + 180.0 - 720.0)]
            for a, b in segs:
                x1 = tx + 96 + (a / 720.0) * (tw - 120)
                w1 = ((b - a) / 720.0) * (tw - 120)
                out.append(f'<rect x="{x1:.1f}" y="{ry}" width="{w1:.1f}" height="38" fill="{bg}" stroke="{fg}" stroke-width="1"/>')
                if w1 > 44:
                    out.append(f'<text x="{x1 + w1/2:.1f}" y="{ry+23}" text-anchor="middle" font-size="10" font-weight="800" fill="{fg}">{sname}</text>')
        fx = tx + 96 + (c['phase'] / 720.0) * (tw - 120)
        out.append(f'<circle cx="{fx:.1f}" cy="{ry+19}" r="7" fill="#dc2626" stroke="#ffffff" stroke-width="1.5"/>')

    px, py = 1020, 545
    out.append(f'<rect x="{px}" y="{py}" width="490" height="390" fill="#f8fafc" stroke="#0f172a" stroke-width="1.2"/>')
    out.append(f'<rect x="{px}" y="{py}" width="490" height="28" fill="#dc2626"/>')
    out.append(f'<text x="{px+12}" y="{py+19}" font-size="11" font-weight="800" fill="#ffffff">ROBO-V6 400R 4-BAR PERFORMANCE SPEC</text>')
    specs = [
        ('엔진 형식', '60° V6 6기통 고정 회전축(G) 4절 펌프'),
        ('기구학 자유도', '1-DOF 그라쇼프 크랭크-로커 (공중 부양 0)'),
        ('구동 모터', 'DC 400 RPM (dc-motor-400-rs) × 6기'),
        ('최고 회전수', '400 RPM (6.67 rev/s · 초당 20회 폭발)'),
        ('링크 치수', 'R=10 · L=60 · L_rock=50 · d_CG=82.6 mm'),
        ('전달각 범위', 'μ = 82° ~ 114° (사점 없음 · 고속 안정)'),
        ('점화 순서', '1 - 2 - 3 - 4 - 5 - 6 (120° 등간격)'),
        ('제어 아키텍처', 'CPU 8M (M1~4, OUT1~4) + A3 확장 (M5~6)'),
    ]
    yy = py + 58
    for k, v in specs:
        out.append(f'<text x="{px+16}" y="{yy}" font-size="10.2" font-weight="800" fill="#475569">{esc(k)}</text>')
        out.append(f'<text x="{px+145}" y="{yy}" font-size="10.5" font-weight="700" fill="#0f172a">{esc(v)}</text>')
        yy += 40
    out.append('</svg>')
    return '\n'.join(out)


def build_sheet_04():
    out = iso_sheet_frame(4, 5, 'DWG-V6-004', '핵심 메커니즘 확대 상세도 (크랭크핀 · S후크 · 고정 회전축 G)',
                          'MECHANISM DETAIL ZOOM-IN (RULE 10.6)', '2 : 1',
                          '규칙 5.5 크랭크핀 · 규칙 5.2 S후크 2장 밀착 · 고정 회전축 G 베어링')
    panels = [
        (60,  92, 470, 820, 'DETAIL A · 규칙 5.5 크랭크핀 저널 (허브볼트 회피)', '#1e3a8a'),
        (560, 92, 470, 820, 'DETAIL B · 규칙 5.2 S후크 2장 밀착 손목핀 (H)', '#b45309'),
        (1060,92, 480, 820, 'DETAIL C · 고정 회전축 G 베어링 & 3D 크라운', '#15803d'),
    ]
    for x, y, w, h, title, col in panels:
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#ffffff" stroke="#0f172a" stroke-width="1.3"/>')
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="30" fill="{col}"/>')
        out.append(f'<text x="{x+12}" y="{y+20}" font-size="10.8" font-weight="800" fill="#ffffff">{esc(title)}</text>')

    ax, ay = 135, 290
    out.append(f'<rect x="{ax}" y="{ay}" width="32" height="240" fill="#facc15" stroke="#a16207" stroke-width="1.6"/>')
    out.append(f'<text x="{ax+16}" y="{ay-12}" text-anchor="middle" font-size="9.5" font-weight="800" fill="#a16207">Ø40 노란 크랭크</text>')
    out.append(f'<rect x="{ax+32}" y="{ay+112}" width="16" height="24" fill="#64748b" stroke="#0f172a"/>')
    out.append(f'<line x1="{ax+48}" y1="{ay+124}" x2="{ax+162}" y2="{ay+148}" stroke="#475569" stroke-width="0.9"/>')
    out.append(f'<text x="{ax+166}" y="{ay+152}" font-size="9.2" font-weight="700" fill="#475569">허브볼트 M2.6 (1.35mm)</text>')
    out.append(f'<rect x="{ax+32}" y="{ay+24}" width="62" height="28" fill="#cbd5e1" stroke="#0f172a" stroke-width="1.4"/>')
    out.append(f'<text x="{ax+63}" y="{ay+42}" text-anchor="middle" font-size="9" font-weight="800" fill="#0f172a">서포트 5</text>')
    out.append(f'<rect x="{ax+94}" y="{ay+10}" width="22" height="190" fill="#3b82f6" stroke="#1e3a8a" stroke-width="1.5"/>')
    out.append(f'<text x="{ax+105}" y="{ay+220}" text-anchor="middle" font-size="9.5" font-weight="800" fill="#1e3a8a">커넥팅로드 (L1)</text>')
    out.append(f'<path d="M {ax+116},{ay+22} L {ax+152},{ay+22} A 16,16 0 0,1 {ax+152},{ay+54} L {ax+116},{ay+54} Z" fill="#e2e8f0" stroke="#0f172a" stroke-width="1.4"/>')
    out.append(f'<text x="{ax+146}" y="{ay+10}" font-size="9.2" font-weight="800" fill="#0f172a">캡너트 돔</text>')
    dim_h(out, ax + 48, ax + 94, ay + 84, '+3.65 mm 회피', ay + 112, ay + 52, '#dc2626')
    for i, t in enumerate([
        '• 거치부: 노란 Ø40 휠가이드 r=10mm 구멍 + 후면 M3×6 볼트',
        '• 이송부: 서포트 5 (L=5.0mm) 크랭크핀 저널',
        '• 충돌 방지: 중심 M2.6 허브볼트 머리(1.35mm)와 +3.65mm 영구 이격',
        '• 이탈 방지: 전면 M3 캡너트(FEM 내측, 돔 외측)로 축방향 고정',
    ]):
        out.append(f'<text x="76" y="{630 + i*34}" font-size="9.8" font-weight="700" fill="#0f172a">{esc(t)}</text>')

    bx, by = 685, 290
    out.append(f'<rect x="{bx}" y="{by}" width="32" height="220" fill="#3b82f6" stroke="#1e3a8a" stroke-width="1.5"/>')
    out.append(f'<text x="{bx+8}" y="{by-30}" text-anchor="end" font-size="9.5" font-weight="800" fill="#1e3a8a">L1 로드 (1.6T)</text>')
    out.append(f'<line x1="{bx+16}" y1="{by}" x2="{bx+6}" y2="{by-24}" stroke="#1e3a8a" stroke-width="0.9"/>')
    out.append(f'<rect x="{bx+32}" y="{by-20}" width="32" height="240" fill="#16a34a" stroke="#14532d" stroke-width="1.5"/>')
    out.append(f'<text x="{bx+54}" y="{by+242}" text-anchor="middle" font-size="9.5" font-weight="800" fill="#14532d">L2 로커 펌프 (1.6T)</text>')
    out.append(f'<rect x="{bx+64}" y="{by+78}" width="26" height="54" rx="4" fill="#eab308" stroke="#713f12" stroke-width="1.5"/>')
    out.append(f'<rect x="{bx-4}" y="{by+92}" width="68" height="26" fill="#facc15" stroke="#713f12" stroke-width="1.4"/>')
    out.append(f'<polygon points="{bx-4},{by+86} {bx-38},{by+105} {bx-4},{by+124}" fill="#eab308" stroke="#713f12" stroke-width="1.4"/>')
    dim_h(out, bx, bx + 64, by + 166, '합계 3.20 ≤ 3.40 mm', by + 120, by + 120, '#15803d')
    for i, t in enumerate([
        '• 규칙 5.2.1 엄수: S후크 6개 전부 정확히 2장 체결 (3장 적층 0건)',
        '• 규칙 5.2.2 엄수: L1(로드) ↔ L2(로커 펌프) 면 간극 0.000 mm 밀착',
        '• 유효 축 길이: 3.40 mm (체결 두께 1.6 + 1.6 = 3.20 mm, 여유 +0.20 mm)',
        '• 바브 간섭 검증: 노란 Ø40 크랭크 면과 +2.30 mm 여유 확보',
    ]):
        out.append(f'<text x="576" y="{630 + i*34}" font-size="9.8" font-weight="700" fill="#0f172a">{esc(t)}</text>')

    # DETAIL C: 고정 회전축 G (L자 2×2 + 서포트 5 + 로커 L2 + 캡너트)
    cx, cy = 1135, 300
    out.append(f'<rect x="{cx}" y="{cy}" width="24" height="190" fill="#94a3b8" stroke="#0f172a" stroke-width="1.5"/>')
    out.append(f'<text x="{cx+12}" y="{cy-14}" text-anchor="middle" font-size="9.2" font-weight="800" fill="#0f172a">L자 2×2 페데스탈</text>')
    out.append(f'<rect x="{cx+24}" y="{cy+44}" width="62" height="28" fill="#cbd5e1" stroke="#0f172a" stroke-width="1.4"/>')
    out.append(f'<text x="{cx+55}" y="{cy+62}" text-anchor="middle" font-size="9" font-weight="800" fill="#0f172a">서포트 5 (축 G)</text>')
    out.append(f'<rect x="{cx+86}" y="{cy+20}" width="24" height="180" fill="#16a34a" stroke="#14532d" stroke-width="1.5"/>')
    out.append(f'<text x="{cx+98}" y="{cy+220}" text-anchor="middle" font-size="9.5" font-weight="800" fill="#14532d">로커 펌프 (L2)</text>')
    out.append(f'<path d="M {cx+110},{cy+42} L {cx+146},{cy+42} A 16,16 0 0,1 {cx+146},{cy+74} L {cx+110},{cy+74} Z" fill="#e2e8f0" stroke="#0f172a" stroke-width="1.4"/>')
    out.append(f'<text x="{cx+138}" y="{cy+30}" font-size="9.2" font-weight="800" fill="#dc2626">회전축 G 캡너트</text>')
    # 로커 우측 3D 크라운 개략
    out.append(f'<rect x="{cx+180}" y="{cy+95}" width="110" height="26" fill="#cbd5e1" stroke="#0f172a" stroke-width="1.6"/>')
    out.append(f'<path d="M {cx+220},{cy+95} L {cx+220},{cy+74} A 15,15 0 0,1 {cx+250},{cy+74} L {cx+250},{cy+95} Z" fill="#e2e8f0" stroke="#0f172a" stroke-width="1.4"/>')
    out.append(f'<text x="{cx+235}" y="{cy+140}" text-anchor="middle" font-size="9.2" font-weight="800" fill="#15803d">L자 6×6 3D 크라운+돔</text>')
    for i, t in enumerate([
        '• 고정 회전축 G: 인테이크 상단 L자 2×2 + 서포트 5 + 전면 캡너트',
        '• 1-DOF 4절 링크: C(모터축)-P(크랭크핀)-H(S후크)-G(고정축) 완전 폐루프',
        '• 3D 피스톤 크라운: 로커 암(0, +10)에 L자 6×6 2볼트 강결 + 돔 캡너트',
        '• 공중 부양 0: 6개 펌프 전부 양단(G 회전축 · H S후크) 물리 구속 완료',
    ]):
        out.append(f'<text x="1076" y="{630 + i*34}" font-size="9.8" font-weight="700" fill="#0f172a">{esc(t)}</text>')
    out.append('</svg>')
    return '\n'.join(out)


def build_sheet_05():
    out = iso_sheet_frame(5, 5, 'DWG-V6-005', '모듈별 조립 시퀀스 (MOD 01 ~ MOD 05)',
                          'MODULAR ASSEMBLY SEQUENCE & EXPLODED GUIDE', 'SCHEMATIC',
                          '5개 모듈 순차 조립 · 고정 회전축 G 직결 · 전 부품 완전 분해')
    mods = [
        ('MOD 01', '엔진 다이노 스탠드 · 전원 · 6모터 ECU', '#0f172a', [
            '1. 서포트 10 × 6 방진 다리 + 하부 다이노 베이스(빅메인 + 메인) 조립',
            '2. 하부 스플라이스(중16 × 2) M3×6 + 너트 16조 체결',
            '3. 전면 Motor Drive Set(M5~6) · 중앙 CPU 8M(M1~4) · 후면 배터리(M3×10) 장착',
            '4. 서포트 30 × 6 엔진 마운트 기둥을 방진 다리 수나사에 직결',
        ]),
        ('MOD 02', 'V6 크랭크케이스 · 3열 벌크헤드 · V-척추', '#1e3a8a', [
            '1. 크랭크케이스 오일팬 데크(238×118) + 하부 스플라이스 장착',
            '2. 3열 메인 베어링 벌크헤드(z=-10.6, +59.4, +129.4) + L자 2×6 리브 6기 체결',
            '3. 각 벌크헤드 상단 전면 L자 2×2 앵커 18기 체결 (볼트머리 내측)',
            '4. 중앙 V-밸리 척추 데크(5×13 × 2 + 소4 스플라이스) 체결',
        ]),
        ('MOD 03', '6기통 400RPM 모터 · 노란 Ø40 크랭크', '#b45309', [
            '1. 3열 벌크헤드 좌/우(x=±30, y=82.2)에 서포트 25 × 24기 설치',
            '2. 6×DC 400RPM 모터 장착 (전면 너트 24개)',
            '3. 6×노란 Ø40 휠가이드를 120° 등간격 위상(0°~600°)으로 축 결합',
            '4. M2.6×10 허브볼트 + r=10 서포트 5 크랭크핀 저널 + 후면 M3×6 장착',
        ]),
        ('MOD 04', '6기통 고정 회전축(G) 4절 펌프 · 3D 피스톤', '#dc2626', [
            '1. V-밸리 브릿지 상면에 6×L자 2×2 페데스탈 + 서포트 5 고정 회전축 G 설치',
            '2. 6×60mm 커넥팅로드(소7 68mm, L1)를 크랭크핀에 끼우고 전면 캡너트 체결',
            '3. 6×로커 펌프 암(소7 68mm, L2)에 L자 6×6 3D 크라운+돔을 조립 후 축 G에 캡너트 고정',
            '4. 6×후크 S35로 로드(L1)와 로커(L2)를 2장(3.20mm) 직결 → 1-DOF 4절 완성',
        ]),
        ('MOD 05', '60° V-뱅크 실린더 · 헤드 · 로커 브릿지 · 배기', '#15803d', [
            '1. 6×120° L자 브래킷 장착 → 좌/우 60° 오픈 컷어웨이 실린더 블록 프레임 조립',
            '2. 60° 실린더 헤드 데크 + 서포트 10 × 16 + 밸브커버 + 크롬풍 캡너트 × 16 체결',
            '3. 좌/우 외측 3-into-1 실버 배기 헤더 매니폴드 (서포트 15 × 6 + 중16 × 2) 장착',
            '4. V-밸리 로커 브릿지 + 4×점화/운전 LED + 후방 ITB 트윈 스택 장착 완료',
        ]),
    ]
    coords = [(64, 96, 470, 420), (565, 96, 470, 420), (1066, 96, 470, 420),
              (64, 540, 470, 420), (565, 540, 470, 420)]
    for (mno, mtitle, col, steps), (x, y, w, h) in zip(mods, coords):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#ffffff" stroke="{col}" stroke-width="1.8"/>')
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="38" rx="6" fill="{col}"/>')
        out.append(f'<text x="{x+14}" y="{y+24}" font-size="11.5" font-weight="800" fill="#ffffff">{mno} · {esc(mtitle)}</text>')
        yy = y + 72
        for st_line in steps:
            out.append(f'<text x="{x+16}" y="{yy}" font-size="10.2" font-weight="700" fill="#0f172a">{esc(st_line)}</text>')
            yy += 78
    out.append('</svg>')
    return '\n'.join(out)


def write_docs_and_sheets(bom):
    sheets = [
        ('sheet_01.svg', build_sheet_01(bom)),
        ('sheet_02.svg', build_sheet_02()),
        ('sheet_03.svg', build_sheet_03()),
        ('sheet_04.svg', build_sheet_04()),
        ('sheet_05.svg', build_sheet_05()),
    ]
    for fn, content in sheets:
        with open(os.path.join(SHEETS_DIR, fn), 'w', encoding='utf-8') as f:
            f.write(content)

    total_qty = sum(bom.values())
    md = [
        '# ROBO-V6 400R — 60° V6 6기통 400RPM 4행정 엔진 (고정 회전축 4절 펌프)',
        '',
        '로보로보 7호 키트 정품 부품만으로 구현한 **1-DOF 고정 회전축(G) 4절 크랭크-로커 60° V6 400RPM 엔진**입니다.',
        '모든 6개 피스톤/펌프가 공중에 뜨지 않고 V-밸리 상단 **고정 회전축 베어링(`G = (±15, 173.4)`)**에 물리적으로 직결되어 400 RPM에서도 떨림·이탈 없이 실제 작동합니다.',
        '',
        '## 1. 핵심 제원',
        '| 항목 | 사양 |',
        '|---|---|',
        '| 기구학 구조 | 6기통 독립 **1-DOF 그라쇼프 4절 크랭크-로커** (`R=10, L=60, L_rock=50, μ=82°~114°`) |',
        '| 구동 모터 | `dc-motor-400-rs` (400 RPM) × 6기 |',
        '| 제어부 | `cpu-board-8m` (M1~M4, OUT1~4) + `motor-drive-set` (M5~M6) |',
        '| 고정 회전축 (G) | `l-frame-2x2` 페데스탈 + `support-spacer L=5` + `cap-nut-m3` × 6기 (Z 공면 오차 `0.000 mm`) |',
        '| 3D 피스톤 크라운 | 로커 펌프 암(`frame-s7-pcb`) + `l-frame-6x6` (`18×18 mm`) + 중앙 캡너트 돔 × 6기 |',
        '| 점화 순서 | `1 - 2 - 3 - 4 - 5 - 6` (`120°` 등간격 4행정 폭발) |',
        '| S후크 손목핀 | `s-hook-35` × 6 (전량 정확히 2장 `3.20 mm ≤ 3.40 mm`, 간극 `0.000 mm`) |',
        f'| 총 부품 수 | **{total_qty} EA** (공중 부양 `0`건 · 전선 `0`건 · 헛바퀴 `0`건) |',
        '',
        '## 2. KS/ISO A3 설계도면 5면',
        '- [Sheet 01 · 전체 조립도 & 정밀 BOM](sheets/sheet_01.svg)',
        '- [Sheet 02 · 60° V-뱅크 4절 크랭크-로커 단면도 & Z-축 스택업](sheets/sheet_02.svg)',
        '- [Sheet 03 · 720° 4행정 6기통 변위 · 점화 타이밍](sheets/sheet_03.svg)',
        '- [Sheet 04 · 메커니즘 확대 상세도 (크랭크핀 · S후크 · 고정 회전축 G)](sheets/sheet_04.svg)',
        '- [Sheet 05 · 모듈별 조립 시퀀스 (MOD 01~05)](sheets/sheet_05.svg)',
        '',
    ]
    with open(os.path.join(OUT_DIR, 'BLUEPRINT.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(md))

    tabs_html = []
    for i, (fn, content) in enumerate(sheets, 1):
        b64 = base64.b64encode(content.encode('utf-8')).decode('ascii')
        tabs_html.append(f'<section class="sheet"><h2>Sheet 0{i} · {fn}</h2><img src="data:image/svg+xml;base64,{b64}" alt="{fn}"/></section>')
    html = f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>ROBO-V6 400R 설계도면</title>
<style>body{{margin:0;background:#0f172a;color:#f8fafc;font-family:sans-serif;padding:20px}}
.sheet{{max-width:1400px;margin:0 auto 28px;background:#1e293b;padding:14px;border-radius:10px}}
h2{{margin:0 0 10px;font-size:15px}}img{{width:100%;height:auto;border-radius:4px;background:#fff}}</style></head>
<body>{"".join(tabs_html)}</body></html>'''
    with open(os.path.join(OUT_DIR, 'blueprint.html'), 'w', encoding='utf-8') as f:
        f.write(html)


def main():
    build_static_parts()
    max_err, min_mu, max_mu = 0.0, 180.0, 0.0
    for d in range(0, 720, 5):
        r = solve_v6(d)
        max_err = max(max_err, r['err'])
        min_mu = min(min_mu, r['minMu'])
        max_mu = max(max_mu, r['maxMu'])
    assert max_err < 1e-9, f'4-bar kinematics error too high: {max_err}'
    bom = compute_bom()
    asm_path, ids = write_assembly_js(bom)
    write_docs_and_sheets(bom)
    print(f'[OK] ROBO-V6 400R (Grounded 4-Bar) generated: {asm_path}')
    print(f'     Static parts: {len(STATIC_PARTS)} | Dynamic parts: {sum(bom.values()) - len(STATIC_PARTS)} | Total BOM: {sum(bom.values())} EA')
    print(f'     Part types: {len(ids)} | 720° max err: {max_err:.2e} mm | Transmission angle μ: {min_mu:.1f}°..{max_mu:.1f}°')


if __name__ == '__main__':
    main()
