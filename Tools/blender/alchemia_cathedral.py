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

FY = -0.6                       # 정면 벽의 앞면
CW, CH = 0.92, 0.82
TABLE_W = 18 * CW
BASE = 1.0
TABLE_TOP = BASE + 5.2 + 9.3 * CH

# 기단과 계단
box('plinth', (0, 4.5, 0.35), (TABLE_W + 3.6, 14.5, 0.7), DARK, 0.08)
box('plinth2', (0, 4.5, 0.85), (TABLE_W + 2.6, 13.6, 0.3), STONE, 0.06)
for i in range(5):
    box('step', (0, -2.75 - 0.36*(4-i), 0.1*(i+1)), (8.5, 0.38, 0.2*(i+1)), LIGHT, 0.03)

# 정면 벽
box('facade', (0, 0.1, (BASE + TABLE_TOP)/2), (TABLE_W + 1.0, 1.4, TABLE_TOP - BASE), STONE, 0.05)
for z in (BASE + 4.7, TABLE_TOP):
    box('cornice', (0, FY - 0.1, z), (TABLE_W + 1.4, 0.5, 0.26), LIGHT, 0.04)
    for i in range(-19, 20): box('dentil', (i*0.45, FY - 0.14, z - 0.22), (0.2, 0.34, 0.18), DARK)

# 원소 격자
top_row_z = TABLE_TOP - 0.62
for z in range(1, 119):
    col, row = cell(z)
    x = -TABLE_W/2 + CW*(col + 0.5)
    h = top_row_z - row*CH
    box('slot', (x, FY - 0.04, h), (CW*0.94, 0.1, CH*0.94), LIGHT, 0.015)
    box('tile', (x, FY - 0.10, h), (CW*0.80, 0.08, CH*0.80), CAT[category(z)], 0.02)
    text(SYM[z-1], (x, FY - 0.155, h - 0.02), 0.34, INK)

# 문 3개
for cx, w, spring in ((0, 2.6, 2.2), (-5.4, 1.7, 1.7), (5.4, 1.7, 1.7)):
    for k in range(3):                               # 겹겹이 들어가는 문틀
        prism('portal', pointed(cx, BASE, w + 0.9 - k*0.3, spring + 0.1), FY - 0.62 + k*0.16, FY - 0.48 + k*0.16, (LIGHT, DARK, LIGHT)[k])
    prism('door', pointed(cx, BASE, w, spring), FY - 0.66, FY - 0.30, WOOD)
    tube('seam', [(cx, FY - 0.68, BASE), (cx, FY - 0.68, BASE + spring + w*0.8)], 0.04, GOLD)
    for hz in (0.5, 1.4):
        tube('band', [(cx - w/2 + 0.08, FY - 0.68, BASE + hz), (cx + w/2 - 0.08, FY - 0.68, BASE + hz)], 0.05, SILVER)
for cx in (-7.6, -2.9, 2.9, 7.6):
    gothic_window(cx, FY, BASE + 1.0, 0.8, 1.7, CAT['trans'] if abs(cx) > 5 else CAT['noble'])

# 장미창 박공
GZ = TABLE_TOP + 0.1
prism('gable', [(-3.6, GZ), (3.6, GZ), (0, GZ + 4.6)], FY - 0.05, 0.7, STONE)
for a, b in (((-3.75, GZ), (0, GZ + 4.8)), ((3.75, GZ), (0, GZ + 4.8))):
    tube('coping', [(a[0], FY - 0.1, a[1]), (b[0], FY - 0.1, b[1])], 0.14, GOLD)
RC = (0, FY - 0.12, GZ + 1.75)
def ring(r, th, material, y=RC[1]):
    tube('ring', [(r*math.cos(t*math.pi/16), y, RC[2] + r*math.sin(t*math.pi/16)) for t in range(33)], th, material)
cats = ['alkali', 'earth', 'trans', 'halogen', 'noble', 'post', 'nonmetal', 'rare']
for i, c in enumerate(cats):
    a0, a1 = 2*math.pi*i/8, 2*math.pi*(i+1)/8
    pts = [(0, RC[2])] + [(1.2*math.cos(a0 + (a1-a0)*k/4), RC[2] + 1.2*math.sin(a0 + (a1-a0)*k/4)) for k in range(5)]
    prism('petal', pts, FY - 0.14, FY - 0.06, CAT[c])
    tube('spoke', [(0, FY - 0.17, RC[2]), (1.2*math.cos(a0), FY - 0.17, RC[2] + 1.2*math.sin(a0))], 0.04, DARK)
ring(1.3, 0.13, LIGHT); ring(0.35, 0.09, GOLD, FY - 0.18)

# 첨탑 8개: 7색 뒤 8번째가 첫 색(옥타브)
SPIRE = [CAT[c] for c in ('alkali', 'earth', 'post', 'halogen', 'nonmetal', 'noble', 'rare', 'alkali')]
def spire(x, y, base, shaft, r, cone, material):
    box('pier', (x, y, (BASE + base)/2), (r*2.1, r*2.1, base - BASE), STONE, 0.05)
    lathe('drum', (x, y, base), [(r*1.15, 0), (r*1.15, 0.2), (r*0.92, 0.3), (r*0.92, shaft), (r*1.2, shaft + 0.12), (r*1.2, shaft + 0.3)], LIGHT, 8, False)
    for i in range(4):
        a = i*math.pi/2; n = Vector((math.cos(a), math.sin(a), 0))
        c = Vector((x, y, base + shaft*0.55)) + n*(r*0.9)
        box('slit', c, (0.12 + abs(n.y)*0.18, 0.12 + abs(n.x)*0.18, shaft*0.55), INK)
    top = base + shaft + 0.3
    lathe('cone', (x, y, top), [(r*1.05, 0), (r*0.55, cone*0.45), (0.04, cone)], material, 8, False)
    for i in range(4):
        a = i*math.pi/2 + math.pi/4
        lathe('pinnacle', (x + r*1.1*math.cos(a), y + r*1.1*math.sin(a), top - 0.1), [(0.13, 0), (0.02, 0.85)], GOLD, 6, False)
    lathe('orb', (x, y, top + cone - 0.05), [(0.03, 0), (0.17, 0.16), (0.03, 0.34)], GOLD, 8)
    tube('rod', [(x, y, top + cone), (x, y, top + cone + 0.55)], 0.03, GOLD)
xs = [-9.0, -6.6, -4.45, -2.25, 2.25, 4.45, 6.6, 9.0]
heights = [(TABLE_TOP + 1.0, 2.6, 0.72, 4.6), (TABLE_TOP, 1.4, 0.55, 3.2), (TABLE_TOP, 2.0, 0.55, 3.6), (TABLE_TOP + 0.6, 2.8, 0.62, 4.4)]
for i, x in enumerate(xs):
    b, s, r, c = heights[i] if i < 4 else heights[7 - i]
    spire(x, 0.25, b, s, r, c, SPIRE[i])

# 본당(뒤쪽)
NZ = 9.2
box('nave', (0, 6.0, (BASE + NZ)/2), (11.0, 10.6, NZ - BASE), STONE, 0.05)
prism('nave_roof', [(-6.0, NZ), (6.0, NZ), (0, NZ + 4.6)], 0.7, 11.6, ROOF)
tube('ridge', [(0, 0.7, NZ + 4.65), (0, 11.6, NZ + 4.65)], 0.16, GOLD)
for s in (-1, 1):
    box('aisle', (s*6.9, 6.0, BASE + 2.4), (2.8, 10.2, 4.8), STONE, 0.05)
    v = [(s*5.5, 0.9, 7.6), (s*8.6, 0.9, 5.7), (s*8.6, 11.1, 5.7), (s*5.5, 11.1, 7.6)]
    obj('aisle_roof', v, [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)], ROOF)
    for i, y in enumerate((2.4, 4.8, 7.2, 9.6)):
        x = s*8.3
        frame_c = (CAT['alkali'], CAT['halogen'], CAT['noble'], CAT['earth'])[i]
        pts = pointed(y, BASE + 1.0, 1.0, 1.7)
        v = [(x + s*0.04, py, pz) for py, pz in pts]
        obj('side_glass', v, [tuple(range(len(v))) if s > 0 else tuple(range(len(v)-1, -1, -1))], frame_c)
        tube('side_frame', v + [v[0]], 0.09, LIGHT)
        by = y + 1.2
        box('buttress', (s*8.75, by, BASE + 2.2), (0.9, 0.55, 4.4), DARK, 0.05)
        lathe('buttress_cap', (s*8.75, by, BASE + 4.4), [(0.35, 0), (0.02, 1.1)], LIGHT, 4, False)
        tube('flyer', [(s*8.75, by, BASE + 4.4), (s*7.2, by, BASE + 7.0), (s*5.4, by, BASE + 7.6)], 0.17, LIGHT)

# 진입로와 주기율표 결정수
box('path', (0, -9.0, 0.02), (5.0, 11.0, 0.04), LIGHT)
def crystal(p, h, r, material):
    lathe('crystal', p, [(r*0.55, 0), (r, h*0.55), (0.02, h)], material, 6, False)
for s in (-1, 1):
    for j, y in enumerate((-5.6, -8.8, -12.0)):
        x = s*3.7
        lathe('crystal_base', (x, y, 0), [(0.75, 0), (0.55, 0.3)], DARK, 8, False)
        lathe('trunk', (x, y, 0.3), [(0.2, 0), (0.12, 1.3)], SILVER, 6, False)
        c = CAT[cats[(j*2 + (s > 0)) % 8]]
        crystal((x, y, 1.5), 1.9, 0.42, c)
        for k in range(5):
            a = k*2*math.pi/5 + j
            crystal((x + 0.45*math.cos(a), y + 0.45*math.sin(a), 1.25 + 0.2*(k % 2)), 0.9, 0.2, c)

args = sys.argv[sys.argv.index('--')+1:]
export_and_render('AlchemiaCathedral', args[0], args[1], [
    ('quarter', (30, -44, 17), (0, 1, 8.5)),
    ('front', (0, -54, 11), (0, 0, 9)),
    ('close', (3, -23, 8), (-1, 0, 9))], lens=58, ground='#8E9A78')
