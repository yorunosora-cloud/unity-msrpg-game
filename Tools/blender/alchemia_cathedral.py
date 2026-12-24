"""알케미아 원소 주기율표 대성당(외형). 던전 문서 0-bis 기준.
실행: blender -b -P alchemia_cathedral.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
STONE = mat('Stone', '#CFC9BC'); DARK = mat('StoneDark', '#9D978D'); LIGHT = mat('StoneLight', '#E8E3D6')
ROOF = mat('LeadRoof', '#4E5A6B', 0.5, 0.4); GOLD = mat('Gold', '#D4AF45', 0.35, 0.8); SILVER = mat('Silver', '#B9C2CC', 0.3, 0.8)
WOOD = mat('Door', '#4A2E22'); INK = mat('Ink', '#1E1A22')
# 계열 색(앞의 다섯은 설계 문서, 나머지는 초안)
def glass(n, c):
    m = mat(n, c, 0.2)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(c); b.inputs['Emission Strength'].default_value = 0.25
    return m
CAT = {
    'alkali': glass('Alkali', '#E8823C'), 'earth': glass('AlkalineEarth', '#E8C84A'), 'trans': glass('Transition', '#8FA3B8'),
    'halogen': glass('Halogen', '#5FA05A'), 'noble': glass('Noble', '#8E6BB8'), 'post': glass('PostMetal', '#7FB2B0'),
    'metalloid': glass('Metalloid', '#B98E6B'), 'nonmetal': glass('Nonmetal', '#6FA8DC'), 'rare': glass('Rare', '#D77A9A'),
}

SYM = ('H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr '
       'Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu '
       'Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr '
       'Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og').split()
assert len(SYM) == 118

def category(z):
    if z in (3, 11, 19, 37, 55, 87): return 'alkali'
    if z in (4, 12, 20, 38, 56, 88): return 'earth'
    if z in (9, 17, 35, 53, 85, 117): return 'halogen'
    if z in (2, 10, 18, 36, 54, 86, 118): return 'noble'
    if 57 <= z <= 71 or 89 <= z <= 103: return 'rare'
    if z in (5, 14, 32, 33, 51, 52): return 'metalloid'
    if z in (1, 6, 7, 8, 15, 16, 34): return 'nonmetal'
    if z in (13, 31, 49, 50, 81, 82, 83, 84, 113, 114, 115, 116): return 'post'
    return 'trans'

def cell(z):
    """(열 0~17, 행). 행 0~6 = 주기, 7.3·8.3 = 란타넘·악티늄족 줄."""
    if 57 <= z <= 71: return (z - 57 + 2, 7.3)
    if 89 <= z <= 103: return (z - 89 + 2, 8.3)
    starts = [1, 3, 11, 19, 37, 55, 87, 119]
    row = next(i for i in range(7) if starts[i] <= z < starts[i+1])
    i = z - starts[row]
    if row == 0: col = 0 if z == 1 else 17
    elif row in (1, 2): col = i if i < 2 else i + 10
    elif row in (3, 4): col = i
    else: col = i if i < 2 else i - 14          # 란타넘·악티늄족 15개를 뺀 자리
    return (col, row)

def text(s, pos, size, material):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.size = size
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = 2
    cu.materials.append(material)
    o = bpy.data.objects.new('t', cu); bpy.context.collection.objects.link(o)
    o.location = pos; o.rotation_euler = (math.radians(90), 0, 0)
    return o

def prism(name, profile, y0, y1, material):
    """XZ 평면 다각형(반시계)을 y0~y1로 밀어낸 덩어리."""
    n = len(profile)
    v = [(x, y0, z) for x, z in profile] + [(x, y1, z) for x, z in profile]
    f = [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]
    f += [(i, i+n, (i+1) % n + n, (i+1) % n) for i in range(n)]
    return obj(name, v, f, material)

def pointed(cx, z, w, spring, steps=8):
    """뾰족 아치 윤곽(왼쪽 아래 → 오른쪽 → 꼭대기)."""
    r = w
    pts = [(cx - w/2, z), (cx + w/2, z)]
    for i in range(steps + 1):                       # 오른쪽 호(중심은 왼쪽 끝)
        t = math.radians(60) * i / steps
        pts.append((cx - w/2 + r*math.cos(t), z + spring + r*math.sin(t)))
    for i in range(steps - 1, -1, -1):
        t = math.radians(60) * i / steps
        pts.append((cx + w/2 - r*math.cos(t), z + spring + r*math.sin(t)))
    return pts

def gothic_window(cx, y, z, w, spring, material, depth=-1):
    """벽면(y)에 붙는 창: 돌 테두리 + 유리 + 살."""
    prism('frame', pointed(cx, z - 0.12, w + 0.3, spring + 0.1), y + depth*0.14, y, LIGHT)
    prism('glass', pointed(cx, z, w, spring), y + depth*0.17, y + depth*0.10, material)
    tube('mull', [(cx, y + depth*0.19, z), (cx, y + depth*0.19, z + spring + w*0.8)], 0.035, DARK)
    tube('transom', [(cx - w/2, y + depth*0.19, z + spring), (cx + w/2, y + depth*0.19, z + spring)], 0.035, DARK)

# ── 건물: 18족 = 18개의 탑, 원소 한 칸 = 한 층. 란타넘·악티늄족은 아래 2층 회랑. ──
CW, CH, GAP = 4.8, 6.0, 0.35
PH = 5.2                                  # 회랑 한 층 높이
POD = 2*PH + 1.6                          # 회랑(기단) 높이
STEEL = mat('DarkStone', '#8B867F'); NIGHT = mat('Interior', '#2A2530')

def colx(c): return -9*CW + CW*(c + 0.5)

def arch_face(cx, y, z, w, spring, material, frame, fw=0.45):
    prism('aframe', pointed(cx, z - 0.05, w + 2*fw, spring + 0.05, 4), y - 0.45, y, frame)
    prism('aglass', pointed(cx, z, w, spring, 4), y - 0.52, y - 0.30, material)

def pinnacle(x, y, z, r, h, material=GOLD):
    box('pbase', (x, y, z + 0.6), (r*1.9, r*1.9, 1.2), LIGHT)
    lathe('pcone', (x, y, z + 1.2), [(r*1.15, 0), (0.05, h)], material, 4, False)
    lathe('porb', (x, y, z + 1.1 + h), [(0.04, 0), (r*0.45, r*0.45), (0.04, r*0.9)], GOLD, 6)

FRONT = -5.0                              # 주 건물 앞면
occupied = {}
for z in range(1, 119):
    col, row = cell(z)
    if row > 7: continue
    occupied.setdefault(col, []).append((int(row), z))

for col, cells in occupied.items():
    x = colx(col)
    levels = len(cells)
    for row, z in cells:
        base = POD + (6 - row)*CH
        mid = base + CH/2
        box('cell', (x, 0, mid), (CW - GAP, 10.0, CH), STONE)
        box('band', (x, -0.05, base + CH - 0.2), (CW - GAP + 0.3, 10.5, 0.4), LIGHT)
        arch_face(x, FRONT, base + 0.45, 2.5, 1.55, CAT[category(z)], LIGHT, 0.35)
        tube('mull', [(x, FRONT - 0.56, base + 0.5), (x, FRONT - 0.56, base + 3.9)], 0.06, DARK)
        box('name', (x, FRONT - 0.2, base + CH - 1.05), (2.6, 0.3, 1.2), LIGHT)
        text(SYM[z-1], (x, FRONT - 0.37, base + CH - 1.07), 1.15, INK)
    top = POD + (6 - min(r for r, _ in cells))*CH + CH
    for s in (-1, 1):                     # 탑 모서리 기둥
        box('pilaster', (x + s*(CW - GAP)/2, FRONT - 0.1, (POD + top)/2), (0.42, 0.8, top - POD), STEEL)
        pinnacle(x + s*(CW/2 - 0.55), FRONT + 0.5, top, 0.42, 2.6)
    obj('roof', [(x - 2.0, FRONT + 0.6, top), (x + 2.0, FRONT + 0.6, top), (x, FRONT + 0.6, top + 3.0),
                 (x - 2.0, 4.8, top), (x + 2.0, 4.8, top), (x, 4.8, top + 3.0)],
        [(0, 1, 2), (5, 4, 3), (0, 2, 5, 3), (2, 1, 4, 5)], ROOF)
    tube('ridge', [(x, FRONT + 0.5, top + 3.05), (x, 4.9, top + 3.05)], 0.14, GOLD)

# 양 끝(1족·18족)과 가운데 문 위의 대첨탑
for col in (0, 17):
    top = POD + 7*CH
    lathe('great_drum', (colx(col), 0, top), [(2.1, 0), (2.1, 5.0), (2.6, 5.4), (2.6, 6.0)], LIGHT, 8, False)
    lathe('great_cone', (colx(col), 0, top + 6.0), [(2.3, 0), (1.1, 6.0), (0.08, 13.0)], ROOF, 8, False)
    lathe('great_orb', (colx(col), 0, top + 18.8), [(0.08, 0), (0.7, 0.7), (0.08, 1.4)], GOLD, 8)

# 회랑(기단): 란타넘족(위)·악티늄족(아래)
PFRONT = -11.0
box('podium', (0, -0.5, POD/2), (18*CW + 1.0, 19.0, POD - 0.6), STEEL)
box('terrace', (0, -0.8, POD - 0.3), (18*CW + 2.4, 20.6, 0.6), LIGHT)
for i in range(-60, 61): box('rail_post', (i*0.72, PFRONT - 0.05, POD + 0.45), (0.22, 0.22, 0.9), LIGHT)
tube('rail', [(-43.6, PFRONT - 0.05, POD + 0.95), (43.6, PFRONT - 0.05, POD + 0.95)], 0.16, GOLD)
for z in range(57, 104):
    col, row = cell(z)
    if row < 7: continue
    x = colx(col)
    base = 0.6 + (PH if row < 8 else 0.0)
    arch_face(x, PFRONT + 0.5, base + 0.1, 2.7, 1.5, NIGHT, LIGHT, 0.3)
    box('lamp', (x, PFRONT - 0.04, base + 1.9), (1.5, 0.1, 1.5), CAT['rare'])
    text(SYM[z-1], (x, PFRONT - 0.11, base + 1.88), 0.95, INK)
for c in range(2, 18):
    lathe('colonnette', (colx(c) - CW/2, PFRONT - 0.2, 0.6), [(0.45, 0), (0.34, 0.5), (0.34, 2*PH - 0.6), (0.55, 2*PH)], LIGHT, 8, False)
box('mid_band', (colx(9), PFRONT + 0.1, 0.6 + PH - 0.15), (15*CW + 0.8, 1.0, 0.35), GOLD)
# 회랑 양옆의 정문
for c, w in ((0.5, 5.4), (17, 2.8)):
    x = colx(c)
    arch_face(x, PFRONT + 0.5, 0.6, w, 4.2 if w > 4 else 3.4, mat('Door', '#4A2E22'), LIGHT, 0.9)
    tube('seam', [(x, PFRONT - 0.06, 0.6), (x, PFRONT - 0.06, 0.6 + (4.2 if w > 4 else 3.4) + w*0.8)], 0.1, GOLD)

# 옆·뒤 버팀벽
for s in (-1, 1):
    for i, y in enumerate((-3.5, 1.0, 5.0)):
        x = s*(9*CW + 2.0)
        box('butt', (x, y, 11.0 - i), (2.0, 1.3, 22.0 - 2*i), STEEL)
        pinnacle(x, y, 22.0 - 2*i, 0.75, 4.0, LIGHT)
        tube('flyer', [(x, y, 21.0 - 2*i), (s*(9*CW + 0.6), y, 27.0), (s*(9*CW - 0.3), y, 29.0)], 0.4, LIGHT)

# 광장, 옥타브 첨탑 8개(7색 뒤 8번째가 첫 색), 결정수
box('plaza', (0, -40, 0.15), (120, 62, 0.3), DARK)
box('way', (0, -40, 0.34), (16, 62, 0.1), LIGHT)
box('way_line', (0, -40, 0.42), (1.2, 62, 0.06), GOLD)
octave = ('alkali', 'earth', 'post', 'halogen', 'nonmetal', 'noble', 'rare', 'alkali')
for i, c in enumerate(octave):
    s = -1 if i < 4 else 1
    y = -18 - 13*(i if i < 4 else 7 - i)
    x = s*49
    box('oct_base', (x, y, 1.5), (5.2, 5.2, 3.0), STEEL)
    lathe('oct_shaft', (x, y, 3.0), [(1.9, 0), (1.55, 11.0), (2.1, 11.5), (2.1, 12.2)], LIGHT, 8, False)
    for k in range(4):
        a = k*math.pi/2; n = Vector((math.cos(a), math.sin(a), 0))
        box('oct_glass', Vector((x, y, 9.0)) + n*1.62, (0.3 + abs(n.y)*0.8, 0.3 + abs(n.x)*0.8, 6.0), CAT[c])
    lathe('oct_cone', (x, y, 15.2), [(2.0, 0), (0.9, 5.0), (0.06, 10.5)], CAT[c], 8, False)
    lathe('oct_orb', (x, y, 25.5), [(0.06, 0), (0.55, 0.55), (0.06, 1.1)], GOLD, 8)

def crystal(p, h, r, material):
    lathe('crystal', p, [(r*0.55, 0), (r, h*0.55), (0.03, h)], material, 6, False)
kinds = ['alkali', 'earth', 'trans', 'halogen', 'noble', 'post', 'nonmetal', 'rare']
for s in (-1, 1):
    for j, y in enumerate((-20, -33, -46, -59)):
        x = s*12.5
        lathe('cbase', (x, y, 0.3), [(1.9, 0), (1.3, 0.8)], STEEL, 8, False)
        lathe('ctrunk', (x, y, 1.1), [(0.5, 0), (0.3, 3.0)], SILVER, 6, False)
        c = CAT[kinds[(j*2 + (s > 0)) % 8]]
        crystal((x, y, 3.6), 4.6, 1.0, c)
        for k in range(4):
            a = k*math.pi/2 + j
            crystal((x + 1.1*math.cos(a), y + 1.1*math.sin(a), 3.0 + 0.4*(k % 2)), 2.2, 0.5, c)

args = sys.argv[sys.argv.index('--')+1:]

export_and_render('AlchemiaCathedral', args[0], args[1], [
    ('quarter', (78, -122, 24), (-3, -6, 25)),
    ('front', (0, -175, 26), (0, 0, 30)),
    ('ground', (13, -76, 2.0), (-4, 0, 25))], lens=42, ground='#7E8872')
