"""슈뢰딩거의 상자 연구소 (양자혁명군): 무너진 궁정 마당 한가운데의 닫힌 거대한 나무 상자.
겉모습만 만든다(던전 내부는 입장 구조를 따로 설계). 실행: blender -b -P quantum_box_lab.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector, Matrix

bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(1935)

OAK = [mat('Oak%d' % i, c, 0.75) for i, c in enumerate(('#7A5A3A', '#6C4E32', '#876643'))]
INNER = [mat('Inner%d' % i, c, 0.8) for i, c in enumerate(('#A98A62', '#9C7D57', '#B39670'))]
BRONZE = mat('Bronze', '#4A7A6A', 0.4, 0.7); BRASS = mat('Brass', '#B08D57', 0.3, 0.85); IRON = mat('Iron', '#33302C', 0.5, 0.6)
STONE = mat('Stone', '#CFC4AE'); STONE2 = mat('StoneOld', '#AFA48F'); PAVE = mat('Pave', '#8F877A'); PAVE2 = mat('Pave2', '#A39A8A')
DARK = mat('Dark', '#2A2630'); PAPER = mat('Paper', '#EEE8D8'); WOOD = mat('Desk', '#5A3C28'); RED = mat('RedRock', '#A25A45'); CURTAIN = mat('Curtain', '#6E2F3C')
SEA = mat('Sea', '#2F6F8F', 0.1, 0.1); FOAM = mat('Foam', '#E4F0F2'); CATM = mat('Cat', '#3A3540'); EYE = mat('CatEye', '#E8C94A', 0.3)
def glow(name, color, power):
    m = mat(name, color); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(color); b.inputs['Emission Strength'].default_value = power
    return m
def veil(name, color, alpha, power=0.0):
    m = glow(name, color, power); m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = alpha
    return m
LAMP = glow('NeonLamp', '#FFD98A', 6.0); QUANTA = glow('NeonQuanta', '#B9A6E0', 2.5); XRAY = glow('NeonXray', '#8FF0C8', 4.0); POISON = glow('NeonPoison', '#8ED24A', 2.0)
CLOUD = veil('HallCloud', '#B9A6E0', 0.3, 0.35); GHOST = veil('GhostCat', '#B9A6E0', 0.45, 0.8); GLASS = veil('Glass', '#CFE8F0', 0.25)

def mark(): return set(bpy.context.scene.objects)
def transform(before, m):
    for o in set(bpy.context.scene.objects) - before: o.matrix_basis = m @ o.matrix_basis
def rbox(name, c, size, material, rz=0.0, rx=0.0, ry=0.0, bevel=0.0):
    o = box(name, (0, 0, 0), size, material, bevel)
    o.location = c; o.rotation_euler = (rx, ry, rz)
    return o
def ball(x, y, z, r, m, seg=10, sz=1.0):
    lathe('ball', (x, y, z - r*sz), [(r*math.sin(math.pi*i/6) + 0.02, (r - r*math.cos(math.pi*i/6))*sz) for i in range(7)], m, seg)
def circle(x, y, z, r, th, m, seg=32, a0=0.0, a1=2*math.pi):
    tube('ring', [(x + r*math.cos(a0 + (a1 - a0)*i/seg), y + r*math.sin(a0 + (a1 - a0)*i/seg), z) for i in range(seg + 1)], th, m, 5)

# ═════ 닫힌 상자: 반폭 40, 앞 0, 뒤 80, 높이 52. 내부는 던전 입장 때 따로 만든다 ═════
F, HW, Y0, Y1, H = 1.2, 40.0, 0.0, 80.0, 52.0
Z0, Z1, YC = F, F + H, (Y0 + Y1)/2
DW, DH = 18.0, 26.0

def planks(a, b, place, pw=3.4):
    n = max(1, round((b - a)/pw)); w = (b - a)/n
    for i in range(n): place(a + w*(i + 0.5), w - 0.12, random.uniform(-0.08, 0.08), OAK[i % 3])
def rivets(p0, p1, step=3.6, r=0.42):
    v = Vector(p1) - Vector(p0); n = max(1, int(v.length/step))
    for i in range(n + 1):
        p = Vector(p0) + v*(i/n); ball(p.x, p.y, p.z, r, BRASS, 6)

rbox('plinth', (0, YC, 0.6), (2*HW + 10, Y1 - Y0 + 10, 1.2), STONE2)
for i in range(3): rbox('step', (0, -5.9 - 1.6*i, 0.9 - 0.33*i), (26 + 3*i, 1.8, 0.33), STONE)
rbox('core', (0, YC, (Z0 + Z1)/2), (2*HW - 1.8, Y1 - Y0 - 1.8, H - 0.4), DARK)          # 틈으로 뒤가 비치지 않게
for y in (Y0, Y1):
    planks(-HW, HW, lambda u, w, t, m: rbox('wall', (u, y + t, (Z0 + Z1)/2), (w, 1.4, H), m))
for x in (-HW, HW):
    planks(Y0 + 0.7, Y1 - 0.7, lambda u, w, t, m: rbox('wall', (x + t, u, (Z0 + Z1)/2), (1.4, w, H), m))
rbox('seam', (0, YC, Z1 + 0.5), (2*HW - 0.6, Y1 - Y0 - 0.6, 1.0), QUANTA)      # 뚜껑 틈으로 새는 빛
planks(-HW - 1.6, HW + 1.6, lambda u, w, t, m: rbox('lid', (u, YC, Z1 + 4.0 + t), (w, Y1 - Y0 + 3.2, 6.0), m))

for x in (-HW, HW):                                   # 청동 모서리
    for y in (Y0, Y1):
        dx, dy = math.copysign(1.55, x), -1.55 if y == Y0 else 1.55
        rbox('corner', (x, y, (Z0 + Z1)/2), (3.0, 3.0, H), BRONZE, bevel=0.4)
        rivets((x + dx, y, Z0 + 2), (x + dx, y, Z1 - 2)); rivets((x, y + dy, Z0 + 2), (x, y + dy, Z1 - 2))
for z, th in ((Z0 + 1.2, 2.4), (Z0 + 18, 1.3), (Z0 + 35, 1.3), (Z1 - 0.9, 1.8), (Z1 + 1.9, 1.8), (Z1 + 6.6, 1.6)):
    top = z > Z1
    ex, e0, e1 = (HW + 1.6, Y0 - 1.6, Y1 + 1.6) if top else (HW + 0.6, Y0 - 0.6, Y1 + 0.6)
    for x in (-ex, ex):
        rbox('band', (x, YC, z), (0.9, e1 - e0, th), BRONZE); rivets((x + math.copysign(0.5, x), e0 + 3, z), (x + math.copysign(0.5, x), e1 - 3, z), 4.6)
    rbox('band', (0, e1, z), (2*ex, 0.9, th), BRONZE)
    if z + th/2 < Z0 + DH + 2 and not top:            # 앞면: 문 자리는 비운다
        for sx in (-1, 1): rbox('band', (sx*(ex + DW/2 + 1.6)/2, e0, z), (ex - DW/2 - 1.6, 0.9, th), BRONZE); rivets((sx*(DW/2 + 4), e0 - 0.5, z), (sx*(ex - 2), e0 - 0.5, z))
    else:
        rbox('band', (0, e0, z), (2*ex, 0.9, th), BRONZE); rivets((-ex + 2, e0 - 0.5, z), (ex - 2, e0 - 0.5, z))
for sx in (-1, 1):
    for x in (sx*25.0,):                              # 앞뒤 세로 띠
        for y, out in ((Y0 - 0.7, -0.55), (Y1 + 0.7, 0.55)):
            rbox('strap', (x, y, (Z0 + Z1)/2), (1.8, 0.8, H), BRONZE); rivets((x, y + out, Z0 + 3), (x, y + out, Z1 - 3))
        rbox('lidstrap', (x, YC, Z1 + 7.3), (2.4, Y1 - Y0 + 4.4, 0.9), BRONZE); rivets((x, Y0, Z1 + 7.8), (x, Y1, Z1 + 7.8))
        rbox('hasp', (x, Y0 - 2.2, Z1 + 0.5), (4.2, 1.2, 9.0), BRASS, bevel=0.4)       # 뚜껑 걸쇠
        ball(x, Y0 - 3.0, Z1 - 2.4, 1.1, BRONZE, 12)
    for y in (26.0, 54.0):                            # 옆면 세로 띠
        rbox('strap', (sx*(HW + 0.8), y, (Z0 + Z1)/2), (0.8, 1.8, H), BRONZE); rivets((sx*(HW + 1.3), y, Z0 + 3), (sx*(HW + 1.3), y, Z1 - 3))
    for zc, dz in ((Z0 + 2.4, 1), (Z1 - 1.8, -1)):    # 모서리 받침 장식
        obj('brace', [(sx*(HW - 1), Y0 - 1.5, zc), (sx*(HW - 9), Y0 - 1.5, zc), (sx*(HW - 1), Y0 - 1.5, zc + dz*8)], [(0, 1, 2) if sx*dz < 0 else (2, 1, 0)], BRASS)

# 닫힌 정문: 틈으로만 빛이 샌다
rbox('doorlight', (0, Y0 - 0.85, Z0 + DH/2), (DW, 0.3, DH), QUANTA)
for sx in (-1, 1):
    for i in range(3): rbox('leaf', (sx*(0.18 + (i + 0.5)*(DW/2 - 0.3)/3), Y0 - 1.3, Z0 + DH/2 - 0.1), ((DW/2 - 0.3)/3 - 0.1, 0.8, DH - 0.5), OAK[(i + 1) % 3])
    for z in (Z0 + 4.0, Z0 + DH - 4.0):
        rbox('hinge', (sx*DW/4, Y0 - 1.9, z), (DW/2 - 0.8, 0.4, 1.2), BRONZE); rivets((sx*1.6, Y0 - 2.2, z), (sx*(DW/2 - 1.2), Y0 - 2.2, z), 2.4, 0.3)
    rbox('jamb', (sx*(DW/2 + 1.1), Y0 - 1.2, Z0 + DH/2), (2.2, 2.0, DH), BRONZE, bevel=0.3)
    rivets((sx*(DW/2 + 1.1), Y0 - 2.3, Z0 + 1.5), (sx*(DW/2 + 1.1), Y0 - 2.3, Z0 + DH - 1.5), 2.8, 0.36)
    tube('handle', [(sx*1.8 + 0.9*math.cos(i*math.pi/8), Y0 - 2.3, Z0 + 11.5 + 0.9*math.sin(i*math.pi/8)) for i in range(17)], 0.22, BRASS)
rbox('lintel', (0, Y0 - 1.2, Z0 + DH + 1.2), (DW + 6.6, 2.4, 2.4), BRONZE, bevel=0.4)
rivets((-DW/2 - 2, Y0 - 2.5, Z0 + DH + 1.2), (DW/2 + 2, Y0 - 2.5, Z0 + DH + 1.2), 2.8, 0.36)

# ═════ 무너진 궁정: 주랑과 부서진 궁전 벽, 정문, 마당길 ═════
rbox('court', (0, 20, 0.05), (150, 210, 0.1), PAVE)
for j in range(22):                                    # 정문에서 상자까지 마당길
    for i in range(-2, 3):
        rbox('flag', (3.4*i + random.uniform(-0.15, 0.15), -76 + 3.4*j, 0.16), (3.1, 3.1, 0.16), PAVE2 if (i + j) % 2 else STONE, rz=random.uniform(-0.04, 0.04))

def column(x, y, h, broken):
    rbox('pl', (x, y, 0.5), (3.2, 3.2, 1.0), STONE2)
    hh = h*random.uniform(0.25, 0.65) if broken else h
    lathe('shaft', (x, y, 1.0), [(1.25, 0), (1.15, hh*0.4), (1.0, hh)], STONE, 14, False)
    if broken:
        rbox('crack', (x, y, 1.0 + hh), (1.5, 1.5, 0.8), STONE2, rz=random.uniform(0, 3), rx=0.35, ry=0.25)
        for i in range(random.randint(1, 3)):
            b = mark(); lathe('drum', (0, 0, -1.2), [(1.05, 0), (1.05, 2.4)], STONE, 12, False)
            transform(b, Matrix.Translation((x + random.uniform(-6, 6), y + random.uniform(-6, 6), 1.1)) @ Matrix.Rotation(random.uniform(0, 3), 4, 'Z') @ Matrix.Rotation(1.57, 4, 'Y'))
    else:
        rbox('cap', (x, y, h + 1.5), (3.0, 3.0, 1.0), STONE)
def colonnade(p0, p1, n, h, breaks):
    d = Vector(p1) - Vector(p0); ang = math.atan2(d.y, d.x)
    for i in range(n):
        p = Vector(p0) + d*(i/(n - 1))
        column(p.x, p.y, h, i in breaks)
        if i < n - 1 and i not in breaks and i + 1 not in breaks:
            q = Vector(p0) + d*((i + 0.5)/(n - 1)); L = d.length/(n - 1)
            rbox('beam', (q.x, q.y, h + 2.7), (L + 0.2, 2.6, 1.4), STONE, rz=ang)
            rbox('cornice', (q.x, q.y, h + 3.65), (L + 0.6, 3.4, 0.5), STONE2, rz=ang)
for sx in (-1, 1):
    colonnade((sx*58, -70, 0), (sx*58, 92, 0), 18, 17.0, {2, 3, 8, 13, 14} if sx < 0 else {5, 6, 10, 16})
colonnade((-49, 106, 0), (49, 106, 0), 11, 22.0, {2, 7, 8})

def ruin(x, y, rz, bays, floors):
    """부서진 궁전 벽: 아치 창이 뚫린 벽, 위쪽이 들쭉날쭉하게 무너졌다."""
    b = mark()
    for i in range(bays):
        u = (i - (bays - 1)/2)*7.0
        top = max(1, floors - random.choice((0, 0, 1, 2)))
        for f in range(top):
            z = 8.0*f
            for du in (-2.75, 2.75): rbox('pier', (u + du, 0, z + 4), (1.6, 2.0, 8.0), STONE)
            rbox('sill', (u, 0, z + 1.0), (4.0, 2.0, 2.0), STONE2)
            tube('arch', [(u + 2.0*math.cos(math.pi*j/10), -0.2, z + 5.2 + 2.0*math.sin(math.pi*j/10)) for j in range(11)], 0.5, STONE2)
            rbox('head', (u, 0, z + 7.6), (4.0, 1.8, 0.9), STONE)
            rbox('band', (u, 0, z + 8.1), (7.2, 2.8, 0.5), STONE2)
        for j in range(3):
            rbox('jag', (u + random.uniform(-2.5, 2.5), 0, 8.0*top + 0.6 + 0.3*j), (random.uniform(1.2, 2.8), 1.8, random.uniform(0.8, 2.6)), STONE, ry=random.uniform(-0.4, 0.4))
    transform(b, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rz, 4, 'Z'))
ruin(-72, 20, -math.pi/2, 7, 4); ruin(72, 40, math.pi/2, 8, 4); ruin(-30, 122, 0, 5, 5); ruin(32, 122, 0, 5, 4)
for sx, h in ((-1, 26.0), (1, 19.0)):                  # 정문: 한쪽이 부러진 큰 아치
    rbox('gpier', (sx*14, -82, h/2), (7, 7, h), STONE, bevel=0.4)
    rbox('gbase', (sx*14, -82, 1.2), (8.4, 8.4, 2.4), STONE2)
    rbox('gcap', (sx*14, -82, h + 0.6), (8.4, 8.4, 1.2), STONE2)
    for dx in (-2.0, 2.0): lathe('gcol', (sx*14 + dx, -86.3, 2.4), [(0.9, 0), (0.7, h - 3.6), (1.0, h - 3.0)], STONE, 12, False)
    colonnade((sx*24, -82, 0), (sx*52, -82, 0), 5, 14.0, {1} if sx > 0 else {3})
tube('garch', [(-10.5*math.cos(math.pi*i/20), -82, 24 + 10.5*math.sin(math.pi*i/20)) for i in range(14)], 1.6, STONE, 8)
ball(-14, -82, 29.6, 2.0, BRONZE, 14)
b = mark(); tube('fallen', [(-10.5*math.cos(math.pi*i/20), 0, 10.5*math.sin(math.pi*i/20)) for i in range(13, 21)], 1.6, STONE, 8)
transform(b, Matrix.Translation((14, -92, 1.6)) @ Matrix.Rotation(1.35, 4, 'X'))
for i in range(60):                                    # 벽 밑에만 모인 잔해
    x = random.choice((-1, 1))*random.uniform(46, 70); y = random.uniform(-72, 112)
    rbox('rubble', (x, y, random.uniform(0.3, 1.0)), (random.uniform(1, 3), random.uniform(1, 3), random.uniform(0.6, 1.8)), random.choice((STONE, STONE2)), rz=random.uniform(0, 3), rx=random.uniform(-0.4, 0.4))
for x, y, z, r in ((-46, -6, 3, 7), (47, 10, 4, 8), (-44, 66, 5, 9), (46, 78, 3, 7), (-20, 96, 58, 8), (30, 92, 72, 10)):   # 확률 구름
    for i in range(4):
        ball(x + random.uniform(-0.8, 0.8)*r, y + random.uniform(-0.8, 0.8)*r, z + random.uniform(-0.2, 0.3)*r, r*random.uniform(0.45, 0.7), CLOUD, 12, 0.6)

args = sys.argv[sys.argv.index('--')+1:]
ONLY = os.environ.get('VIEWS', '').split()
views = [
    ('quarter', (-150, -185, 135), (0, 24, 24), 44),
    ('gate', (3.0, -122.0, 9.0), (0, 0, 29), 25)]
export_and_render('QuantumBoxLab', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground='#8C9078')
