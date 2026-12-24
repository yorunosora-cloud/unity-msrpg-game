"""이중나선 황궁: 자금성풍 기단 위에서 서로 감고 오르는 두 회랑 탑 + 염기쌍 다리.
DNA 구조를 따른다: 오른손 나선, 두 가닥 간격 150도(큰 홈·작은 홈), 한 바퀴 염기쌍 10개, A-T 2결합·G-C 3결합.
실행: blender -b -P helix_palace.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
STONE = mat('Stone', '#E8E4D8'); SHADE = mat('StoneShade', '#BDB7A8'); RED = mat('Lacquer', '#A03030', 0.55)
GOLD = mat('GoldTile', '#D8A23A', 0.35, 0.6); GOLDM = mat('GoldTrim', '#F0C45A', 0.3, 0.8); UNDER = mat('Eave', '#7C4A28')
METAL = mat('Steel', '#C9D2D8', 0.3, 0.8); DOOR = mat('Door', '#4A2420')
def glow(n, c, k, rough=0.2):
    m = mat(n, c, rough); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(c); b.inputs['Emission Strength'].default_value = k
    return m
GLASS = glow('Glass', '#7FD3CF', 0.12); HELIX = glow('HelixLight', '#4FD6C8', 1.1); WIN = glow('Window', '#F6D590', 0.5)
BASE_COL = {'A': glow('A', '#E0574B', 0.25), 'T': glow('T', '#EFC23E', 0.25), 'G': glow('G', '#55A85A', 0.25), 'C': glow('C', '#4A86D8', 0.25)}
INK = mat('Ink', '#2A2228')

R = 21.0                 # 나선 반지름
PITCH = 62.0             # 한 바퀴 높이
TURNS = 2.0
Z0 = 9.0                 # 기단 윗면
HEIGHT = PITCH*TURNS
PHASE = (math.radians(-165), math.radians(-165 + 150))

def ang(z, s): return PHASE[s] + 2*math.pi*(z - Z0)/PITCH      # z가 오를수록 반시계 = 오른손 나선
def pos(z, s, dr=0.0, dz=0.0):
    a = ang(z, s); r = R + dr
    return Vector((r*math.cos(a), r*math.sin(a), z + dz))

def sweep(name, s, profile, material, steps=150, z_from=Z0, z_to=Z0 + HEIGHT):
    """단면 profile=[(바깥 방향 거리, 높이)]를 나선을 따라 밀어 만든다."""
    n = len(profile); v = []; f = []
    for i in range(steps + 1):
        z = z_from + (z_to - z_from)*i/steps
        v += [tuple(pos(z, s, dr, dz)) for dr, dz in profile]
    for i in range(steps):
        for j in range(n):
            a = i*n + j; b = i*n + (j + 1) % n
            f.append((a, b, b + n, a + n))
    f.append(tuple(range(n - 1, -1, -1))); f.append(tuple(range(steps*n, steps*n + n)))
    return obj(name, v, f, material)

def line(name, s, dr, dz, radius, material, steps=150):
    tube(name, [pos(Z0 + HEIGHT*i/steps, s, dr, dz) for i in range(steps + 1)], radius, material)

def radial_box(name, center, a, size, material):
    """size = (바깥 방향, 접선 방향, 높이)."""
    o = box(name, (0, 0, 0), size, material)
    o.location = center; o.rotation_euler = (0, 0, a)
    return o

# ── 두 회랑 탑 ──
for s in (0, 1):
    sweep('deck', s, [(-3.6, -2.6), (3.6, -2.6), (3.9, -1.9), (-3.9, -1.9)], STONE)          # 바닥
    sweep('hall', s, [(-2.5, -1.9), (2.5, -1.9), (2.5, 1.9), (-2.5, 1.9)], GLASS)            # 유리 전각
    sweep('lintel', s, [(-3.4, 1.9), (3.4, 1.9), (3.4, 2.5), (-3.4, 2.5)], RED)
    sweep('roof', s, [(-5.0, 2.9), (-3.4, 2.5), (0, 2.5), (3.4, 2.5), (5.0, 2.9), (3.2, 3.1), (0, 4.7), (-3.2, 3.1)], GOLD)
    line('ridge', s, 0, 4.75, 0.32, GOLDM)
    for dr in (-5.0, 5.0): line('eave', s, dr, 2.95, 0.2, GOLDM)
    line('dna', s, 4.05, -2.2, 0.42, HELIX)
    for dr in (-3.6, 3.6):
        line('rail', s, dr, -0.8, 0.14, RED)
    for i in range(0, 125):                       # 밑면: 붉은 보 + 금색 까치발
        z = Z0 + 1.0 + (HEIGHT - 1.0)*i/124; a = ang(z, s)
        radial_box('joist', pos(z, s, 0, -2.85), a, (7.4, 0.55, 0.5), RED if i % 4 else GOLDM)
    for dr in (-2.4, 2.4): line('keel', s, dr, -2.95, 0.28, UNDER)
    N = 62
    for i in range(N + 1):
        z = Z0 + HEIGHT*i/N; a = ang(z, s)
        for dr in (-3.2, 3.2):
            radial_box('column', pos(z, s, dr, 0.0), a, (0.6, 0.6, 4.0), RED)
        radial_box('post', pos(z, s, 3.6, -1.4), a, (0.18, 0.18, 1.2), RED)
        if i % 3 == 1:
            for t in (-1, 1):                                                                  # 처마 끝 장식
                p = pos(z, s, t*5.0, 2.95)
                lathe('finial', p, [(0.3, 0), (0.12, 0.7), (0.02, 1.2)], GOLDM, 5, False)

# ── 염기쌍 다리: 한 바퀴에 10개 ──
seq = 'ATGCGTACGATGCATCGAGT'
pair = {'A': 'T', 'T': 'A', 'G': 'C', 'C': 'G'}
for i in range(int(TURNS*10)):
    z = Z0 + PITCH*(i + 0.6)/10
    p0, p1 = pos(z, 0, 0, -1.6), pos(z, 1, 0, -1.6)
    d = p1 - p0; u = d.normalized(); a = math.atan2(u.y, u.x); L = d.length
    first = seq[i]; second = pair[first]
    bonds = 2 if first in 'AT' else 3
    for start, end, base in ((2.4, L/2 - 0.7, first), (L/2 + 0.7, L - 2.4, second)):
        mid = p0 + u*(start + end)/2
        radial_box('half', mid, a, (end - start, 2.6, 0.9), BASE_COL[base])
        radial_box('half_trim', mid + Vector((0, 0, 0.55)), a, (end - start, 2.9, 0.2), GOLDM)
        o = radial_box('letter_bg', mid + Vector((0, 0, 0.72)), a, (2.0, 2.0, 0.12), STONE)
        cu = bpy.data.curves.new('t', 'FONT'); cu.body = base; cu.size = 1.7; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = 2
        cu.materials.append(INK)
        t = bpy.data.objects.new('t', cu); bpy.context.collection.objects.link(t); t.location = mid + Vector((0, 0, 0.8))
    mid = p0 + u*(L/2); side = Vector((-u.y, u.x, 0))
    for k in range(bonds):                                                                    # 수소 결합
        off = side*((k - (bonds - 1)/2)*0.85)
        tube('hbond', [mid - u*0.75 + off, mid + u*0.75 + off], 0.2, HELIX)

# ── 기단 3단 + 계단 ──
tiers = [(96, 82, 0.0, 3.2), (82, 70, 3.2, 3.0), (68, 58, 6.2, 2.8)]
for w, d, z, h in tiers:
    box('tier', (0, 0, z + h/2), (w, d, h), STONE, 0.25)
    box('tier_lip', (0, 0, z + h - 0.15), (w + 1.2, d + 1.2, 0.4), SHADE, 0.08)
    for sx, sy, n, L in ((0, -1, int(w/3), w), (0, 1, int(w/3), w), (-1, 0, int(d/3), d), (1, 0, int(d/3), d)):
        for i in range(n + 1):
            k = -L/2 + L*i/n
            if sy == -1 and abs(k) < 9: continue
            x, y = (k, sy*d/2) if sy else (sx*w/2, k)
            box('baluster', (x, y, z + h + 0.55), (0.35, 0.35, 1.1), STONE)
        a = (-L/2, sy*d/2) if sy else (sx*w/2, -L/2); b = (L/2, sy*d/2) if sy else (sx*w/2, L/2)
        if sy != -1: tube('handrail', [(*a, z + h + 1.15), (*b, z + h + 1.15)], 0.16, STONE)
N = 36
for i in range(N):
    y0 = -58 + (58 - 29)*i/N; h = Z0*(i + 1)/N
    box('stair', (0, y0 + 0.45, h/2), (16, 0.85, h), STONE)
box('carpet_ramp', (0, -60, 0.05), (16, 6, 0.1), RED)
for sx in (-9.2, 9.2):
    for i in range(6):
        y = -57 + i*5.4; z = Z0*min(1, (i*5.4 + 1)/29)
        box('lantern_post', (sx, y, z/2 + 1.2), (1.1, 1.1, z + 2.4), SHADE, 0.1)
        box('lantern', (sx, y, z + 2.9), (0.9, 0.9, 1.0), WIN)
        lathe('lantern_cap', (sx, y, z + 3.4), [(1.0, 0), (0.05, 0.8)], GOLD, 4, False)

# ── 전각 ──
def hall(cx, cy, z, w, d, h, double=False):
    box('hall_core', (cx, cy, z + h/2), (w - 2.4, d - 2.4, h), WIN if double else mat('Wall', '#F1E4CA'))
    n = max(3, int(w//3.6))
    for i in range(n + 1):
        x = cx - w/2 + w*i/n
        for y in (cy - d/2, cy + d/2): lathe('hcol', (x, y, z), [(0.55, 0), (0.45, h)], RED, 8)
    for x in (cx - w/2, cx + w/2):
        lathe('hcol', (x, cy, z), [(0.55, 0), (0.45, h)], RED, 8)
    box('beam', (cx, cy, z + h + 0.3), (w + 0.9, d + 0.9, 0.6), RED, 0.05)
    box('beam_gold', (cx, cy, z + h + 0.68), (w + 1.2, d + 1.2, 0.18), GOLDM)
    box('door', (cx, cy - d/2 + 1.1, z + h*0.42), (3.2, 0.3, h*0.84), DOOR)
    def roof(zr, hw, hd, tw, td, rh, ribs):
        parts = set(bpy.context.scene.collection.all_objects)
        curved_roof('hroof', zr, hw, hd, tw, td, rh, 1.6, GOLD, UNDER, GOLDM, ribs)
        for o in set(bpy.context.scene.collection.all_objects) - parts: o.location.x += cx; o.location.y += cy
    zr = z + h + 0.8
    if double:
        roof(zr, w/2 + 2.6, d/2 + 2.4, w/2 - 1.2, d/2 - 1.2, 2.2, 14)
        box('upper', (cx, cy, zr + 2.9), (w - 3.4, d - 3.4, 2.6), RED)
        roof(zr + 4.3, w/2 + 0.4, d/2 + 0.6, w/4, 0.2, 4.0, 12)
    else:
        roof(zr, w/2 + 2.2, d/2 + 2.0, w/3, 0.2, 3.4, 12)

for sx in (-32, 32):
    hall(sx, -20, 6.2 if abs(sx) < 34 else 3.2, 11, 9, 4.2)
    hall(sx*1.3, 14, 3.2, 10, 14, 4.0)
hall(0, 33, 9.0 - 2.8, 22, 9, 5.0)
hall(0, -26, Z0, 17, 7, 4.6)                  # 정문(두 탑으로 들어가는 문)

# ── 정상: 두 탑이 합류하는 프랭클린 전각 + 사진 51번의 X ──
TOP = Z0 + HEIGHT
lathe('summit_deck', (0, 0, TOP + 1.6), [(R - 1, 0), (R + 4.6, 1.2), (R + 4.6, 2.4), (R + 3.6, 2.6)], STONE, 40, False)
lathe('summit_light', (0, 0, TOP + 2.3), [(R + 4.7, 0), (R + 4.7, 0.5)], HELIX, 40, False)
for i in range(20):
    a = i/20*2*math.pi
    box('summit_post', ((R + 3.6)*math.cos(a), (R + 3.6)*math.sin(a), TOP + 5.0), (0.6, 0.6, 1.8), RED)
tube('summit_rail', [((R + 3.6)*math.cos(i/40*6.2832), (R + 3.6)*math.sin(i/40*6.2832), TOP + 5.9) for i in range(41)], 0.22, GOLDM)
hall(0, 3, TOP + 4.2, 17, 12, 6.0, True)
CY, CZ = -13.5, TOP + 27.0
def ring(r, th, material):
    tube('photo_ring', [(r*math.cos(t/48*6.2832), CY, CZ + r*math.sin(t/48*6.2832)) for t in range(49)], th, material)
lathe_pts = [(9.0*math.cos(t/48*6.2832), CY + 0.35, CZ + 9.0*math.sin(t/48*6.2832)) for t in range(48)]
obj('photo_disc', lathe_pts, [tuple(range(48))], mat('Film', '#1F2A33', 0.5))
ring(9.0, 0.6, GOLDM); ring(9.9, 0.25, HELIX)
for arm in (45, 135, 225, 315):                      # X자 반점 4줄
    a = math.radians(arm)
    for k in range(1, 5):
        rr = 1.5*k; s = 0.45 + 0.13*k
        o = radial_box('spot', (rr*math.cos(a), CY - 0.05, CZ + rr*math.sin(a)), 0, (s*1.9, 0.3, s*0.75), WIN)
for sz in (-1, 1):                                   # 위아래 진한 호
    tube('arc', [(7.4*math.cos(math.radians(90*sz + t)), CY - 0.05, CZ + 7.4*math.sin(math.radians(90*sz + t))) for t in range(-28, 29, 7)], 0.55, WIN)
for sx in (-6, 6): tube('photo_leg', [(sx, CY, TOP + 4.2), (sx*0.8, CY, CZ - 7.0)], 0.4, GOLDM)

# ── 공장 굴뚝(헬릭스 제국의 첨단 산업) ──
for x, y, h in ((-43, 30, 30), (-37, 36, 22), (43, 30, 30), (37, 36, 22)):
    lathe('chimney', (x, y, 0), [(2.2, 0), (1.6, h), (2.0, h + 0.4), (2.0, h + 1.4)], METAL, 12)
    for k in (0.55, 0.75):
        lathe('band', (x, y, h*k), [(1.95, 0), (1.95, 0.9)], RED, 12)

args = sys.argv[sys.argv.index('--')+1:]
export_and_render('HelixPalace', args[0], args[1], [
    ('quarter', (172, -270, 70), (0, -4, 84)),
    ('front', (0, -330, 68), (0, 0, 84)),
    ('ground', (24, -96, 3), (-2, 0, 56))], lens=55, ground='#7FA65A')
