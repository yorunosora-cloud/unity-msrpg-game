"""만유인력의 왕궁: 2단 기단 위의 조지 왕조풍 궁전.
앞 = 현관 홀이 있는 대저택, 그 뒤 = 사과나무 뿌리를 중심으로 한 반구 유리 돔 정원, 뒤 = 반사망원경 천문 탑, 앞 = 타원 궤도 정원(초점에 황금 태양),
서쪽 = 빗면 회랑(갈릴레이, 교각 간격 1·3·5·7), 동쪽 = 몸통이 용수철인 탑(훅).
실행: blender -b -P gravity_palace.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
BRICK = mat('Brick', '#B87850'); STONE = mat('WhiteStone', '#EDEAE0'); SHADE = mat('StoneShade', '#C9C4B4'); SLATE = mat('Slate', '#5A6270', 0.6)
COPPER = mat('CopperPatina', '#4A9C8C', 0.45, 0.4); BRASS = mat('Brass', '#B08D57', 0.3, 0.85); GLASS = mat('Glass', '#33465C', 0.15, 0.3)
DOOR = mat('Door', '#4A2E22'); GOLD = mat('Gilt', '#E8BC55', 0.22, 0.95); WATER = mat('Water', '#5FB6D8', 0.1, 0.1)
CRYSTAL = mat('CrystalGlass', '#CDEFF2', 0.04); CRYSTAL.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.11
LEAF2 = mat('LeafLight', '#74B247'); APPLEG = mat('GoldApple', '#FFC43D', 0.25, 0.7); HEDGE = mat('Hedge', '#3E6A40'); LAWN = mat('Lawn', '#6E9A4E'); PATH = mat('Gravel', '#D8CDB0')
BARK = mat('Bark', '#6B4A2F'); LEAF = mat('Leaf', '#4F8A3A'); APPLE = mat('Apple', '#C0392B', 0.4); DARK = mat('Dark', '#23262C')

def rbox(name, c, rz, size, material, bevel=0.0):
    o = box(name, (0, 0, 0), size, material, bevel) if bevel else box(name, (0, 0, 0), size, material)
    o.location = c; o.rotation_euler = (0, 0, rz)
    return o

def sash(c, rz, w, h, arched=False):
    """조지 왕조풍 오르내리창. c = 벽면 위의 창 아래 중심, rz = 벽의 회전(0이면 -Y를 본다)."""
    n = Vector((math.sin(rz), -math.cos(rz), 0)); u = Vector((math.cos(rz), math.sin(rz), 0)); c = Vector(c)
    def q(du, dz, d, su, sz, sd, m): rbox('w', c + u*du + n*d + Vector((0, 0, dz)), rz, (su, sd, sz), m)
    q(0, h/2, 0.06, w + 0.5, h + 0.5, 0.18, STONE)
    q(0, h/2, 0.18, w, h, 0.1, GLASS)
    for du in (-w/6, w/6): q(du, h/2, 0.25, 0.08, h, 0.04, STONE)
    for k in (0.25, 0.5, 0.75): q(0, h*k, 0.25, w, 0.08 if k != 0.5 else 0.16, 0.04, STONE)
    q(0, -0.35, 0.3, w + 0.9, 0.25, 0.55, STONE)
    if arched:
        q(0, h + 0.55, 0.3, w + 1.0, 0.35, 0.55, STONE)
        obj('tri', [tuple(c + u*a + n*0.3 + Vector((0, 0, b))) for a, b in ((-w/2 - 0.5, h + 0.72), (w/2 + 0.5, h + 0.72), (0, h + 1.65))], [(0, 1, 2)], STONE)
    else:
        q(0, h + 0.45, 0.28, 0.5, 0.65, 0.35, STONE)

def column(x, y, z, h, r, material=STONE):
    rbox('plinth', (x, y, z + r*0.35), 0, (r*2.7, r*2.7, r*0.7), material)
    lathe('col_base', (x, y, z + r*0.7), [(r*1.25, 0), (r*1.05, r*0.5)], material, 14)
    lathe('shaft', (x, y, z + r*1.2), [(r, 0), (r*0.97, h*0.35), (r*0.82, h - r*2.9)], material, 14)
    lathe('capital', (x, y, z + h - r*1.7), [(r*0.85, 0), (r*1.3, r*1.0)], material, 14)
    rbox('abacus', (x, y, z + h - r*0.35), 0, (r*2.8, r*2.8, r*0.7), material)

def balustrade(p, q_, z, step=1.0):
    p, q_ = Vector((*p, z)), Vector((*q_, z)); d = q_ - p; n = max(1, int(d.length/step))
    for i in range(n + 1):
        a = p + d*(i/n)
        lathe('bal', (a.x, a.y, z), [(0.2, 0), (0.3, 0.45), (0.12, 1.1), (0.22, 1.4)], STONE, 6)
    tube('rail', [tuple(p + Vector((0, 0, 1.55))), tuple(q_ + Vector((0, 0, 1.55)))], 0.25, STONE, 6)

# ═════ 본관 ═════
F = 6.0                                            # 층높이
def wing(cx, cy, w, d, floors, bays, sides=True, front=True):
    H = F*floors
    rbox('plinth', (cx, cy, 1.0), 0, (w + 1.6, d + 1.6, 2.0), SHADE, 0.15)
    rbox('body', (cx, cy, 2 + H/2), 0, (w, d, H), BRICK, 0.05)
    for k in range(int(F/0.75)):                   # 1층 거친 돌쌓기
        rbox('rustic', (cx, cy, 2.3 + 0.75*k), 0, (w + 0.35, d + 0.35, 0.55), STONE, 0.08)
    for f in range(1, floors): rbox('string', (cx, cy, 2 + F*f), 0, (w + 0.7, d + 0.7, 0.4), STONE, 0.08)
    rbox('cornice', (cx, cy, 2 + H + 0.35), 0, (w + 1.8, d + 1.8, 0.7), STONE, 0.15)
    for i in range(int((w + 1.0)/1.1)):
        for s in (-1, 1): rbox('dentil', (cx - w/2 + 0.2 + 1.1*i, cy + s*(d/2 + 0.55), 2 + H - 0.2), 0, (0.5, 0.6, 0.45), STONE)
    z = 2 + H + 0.7
    for a, b in (((-1, -1), (1, -1)), ((-1, 1), (1, 1)), ((-1, -1), (-1, 1)), ((1, -1), (1, 1))):
        balustrade((cx + a[0]*(w/2 + 0.4), cy + a[1]*(d/2 + 0.4)), (cx + b[0]*(w/2 + 0.4), cy + b[1]*(d/2 + 0.4)), z, 1.1)
    hw, hd = w/2 - 1.0, d/2 - 1.0                  # 슬레이트 지붕
    v = [(cx - hw, cy - hd, z), (cx + hw, cy - hd, z), (cx + hw, cy + hd, z), (cx - hw, cy + hd, z),
         (cx - max(0.1, hw - 5), cy, z + 4.2), (cx + max(0.1, hw - 5), cy, z + 4.2)]
    obj('roof', v, [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)], SLATE)
    for i in range(bays):
        x = cx - w/2 + w*(i + 0.5)/bays
        for f in range(floors):
            zz = 2 + F*f + 1.3; hh = 3.6 if f < floors - 1 else 3.0
            if front: sash((x, cy - d/2 - 0.1, zz), 0, 2.1, hh, f == 1)
            sash((x, cy + d/2 + 0.1, zz), math.pi, 2.1, hh, f == 1)
    if sides:
        for j in range(max(2, int(d/6))):
            y = cy - d/2 + d*(j + 0.5)/max(2, int(d/6))
            for f in range(floors):
                zz = 2 + F*f + 1.3
                sash((cx + w/2 + 0.1, y, zz), math.pi/2, 1.9, 3.3); sash((cx - w/2 - 0.1, y, zz), -math.pi/2, 1.9, 3.3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for k in range(int(H/1.0)):
                L = 1.8 if k % 2 == 0 else 1.2
                rbox('quoin', (cx + sx*(w/2 - L/2 + 0.2), cy + sy*(d/2 - 0.4 + 0.2), 2.5 + k), 0, (L, 0.9, 0.85), STONE, 0.08)


def mark(): return set(bpy.context.scene.objects)
def lift(before, dz=0.0, dx=0.0, dy=0.0):
    for o in set(bpy.context.scene.objects) - before: o.location = o.location + Vector((dx, dy, dz))

def ball(x, y, z, r, m, seg=12):
    lathe('ball', (x, y, z - r), [(r*math.sin(math.pi*i/7) + 0.02, r - r*math.cos(math.pi*i/7)) for i in range(8)], m, seg, False)

def pinnacle(x, y, z, k=1.0):
    lathe('urn', (x, y, z), [(0.5*k, 0), (0.3*k, 0.4*k), (0.9*k, 1.2*k), (0.7*k, 1.8*k), (0.2*k, 2.1*k)], GOLD, 8)
    lathe('spike', (x, y, z + 2.0*k), [(0.25*k, 0), (0.45*k, 0.5*k), (0.04, 2.6*k)], GOLD, 8)

def circle(x, y, z, r, th, m, seg=64):
    tube('circle', [(x + r*math.cos(2*math.pi*i/seg), y + r*math.sin(2*math.pi*i/seg), z) for i in range(seg + 1)], th, m, 6)

PROFILE = [(1.0, 0.0), (0.97, 0.25), (0.88, 0.48), (0.72, 0.69), (0.50, 0.866), (0.26, 0.966), (0.07, 0.998)]
def cupola(x, y, z, R, m, ribs, th, seg=32):
    lathe('cupola', (x, y, z), [(R*a, R*b) for a, b in PROFILE], m, seg)
    for i in range(ribs):
        a = 2*math.pi*i/ribs
        tube('crib', [(x + (R*q + 0.1)*math.cos(a), y + (R*q + 0.1)*math.sin(a), z + R*h) for q, h in PROFILE], th, GOLD, 5)
    pinnacle(x, y, z + R - 0.2, max(1.0, R*0.14))

def pavilion_tower(x, y, r, h):
    lathe('ptower', (x, y, 0), [(r, 0), (r, h)], BRICK, 8, False)
    for z in (2.0, 8.0, h*0.55, h - 1.0): lathe('pband', (x, y, z), [(r + 0.6, 0), (r + 0.6, 0.9)], STONE, 8, False)
    lathe('pgild', (x, y, h - 0.1), [(r + 0.9, 0), (r + 0.9, 0.35)], GOLD, 8, False)
    for i in range(8):
        a = math.pi*i/4 + math.pi/8; d = r*math.cos(math.pi/8) + 0.1
        for z in (10.0, h*0.55 + 3.0):
            sash((x + d*math.cos(a), y + d*math.sin(a), z), a + math.pi/2, 2.0, 4.4, True)
        pinnacle(x + (r + 0.4)*math.cos(a - math.pi/8), y + (r + 0.4)*math.sin(a - math.pi/8), h, 0.8)
    for i in range(8): column(x + (r - 1.6)*math.cos(math.pi*i/4), y + (r - 1.6)*math.sin(math.pi*i/4), h, 7.0, 0.55)
    lathe('pentab', (x, y, h + 7.0), [(r - 0.6, 0), (r - 0.4, 1.4)], STONE, 24, False)
    cupola(x, y, h + 8.4, r - 0.9, COPPER, 12, 0.2)

H0 = 8.0                                            # 기단 높이
CY, RR = 52.0, 40.0                                 # 반구 유리 돔의 중심(=나무 뿌리)과 반지름
from mathutils import Matrix
def transform(before, m):
    for o in set(bpy.context.scene.objects) - before: o.matrix_basis = m @ o.matrix_basis

# ═════ 대저택: 앞 날개 + 돔 정원을 감싸는 옆 날개 + 모서리 탑 ═════
before = mark()
for sx in (-1, 1):
    wing(sx*43, 1, 42, 22, 3, 8)
    for i in range(7):
        x = sx*(25 + 6*i); pinnacle(x, -10.4, 21.3, 0.9)
    tube('gold_line', [(sx*23, -10.9, 20.4), (sx*63, -10.9, 20.4)], 0.25, GOLD, 5)
    pavilion_tower(sx*73, 2, 9.0, 30.0)
    b = mark()
    wing(0, 0, 66, 18, 3, 10)                       # 뒤로 뻗는 날개(만든 뒤 90° 돌린다)
    for i in range(10): pinnacle(-29 + 6.4*i, -sx*0 - 8.4, 21.3, 0.9)
    transform(b, Matrix.Translation((sx*57, 45, 0)) @ Matrix.Rotation(sx*math.pi/2, 4, 'Z'))
    pavilion_tower(sx*62, 84, 8.0, 26.0)
lift(before, H0)

# ═════ 반구 유리 돔: 뿌리를 중심으로 바닥에서 바로 솟는다 ═════
before = mark()
def in_door(x, y, z): return y < CY and abs(x) < 9.5 and z < 17.0      # 저택에서 들어오는 입구는 비운다
lathe('r_floor', (0, CY, 0), [(RR + 1.5, 0), (RR + 1.5, 1.6), (RR + 0.6, 2.0)], SHADE, 96, False)
lathe('r_lawn', (0, CY, 2.0), [(RR - 2.0, 0), (RR - 2.0, 0.12)], LAWN, 64, False)
NU, NV = 96, 20
def hp(i, j, r=RR):
    a = 2*math.pi*i/NU; e = math.pi/2*j/NV*0.955
    return (r*math.cos(e)*math.cos(a), CY + r*math.cos(e)*math.sin(a), 2.0 + r*math.sin(e))
faces = []
for j in range(NV):
    for i in range(NU):
        c = hp(i + 0.5, j + 0.5)
        if not in_door(*c): faces.append((j*(NU+1)+i, j*(NU+1)+i+1, (j+1)*(NU+1)+i+1, (j+1)*(NU+1)+i))
obj('crystal_dome', [hp(i, j) for j in range(NV + 1) for i in range(NU + 1)], faces, CRYSTAL, True)
def pieces(name, pts, th, m):
    for a, b in zip(pts, pts[1:]):
        if not in_door(*((Vector(a) + Vector(b))/2)): tube(name, [a, b], th, m, 6)
for i in range(0, NU, 3): pieces('grib', [hp(i + 1.5, j, RR + 0.1) for j in range(NV + 1)], 0.3, GOLD)
for j in range(4, NV + 1, 4): pieces('gring', [hp(i, j, RR + 0.1) for i in range(NU + 1)], 0.2, GOLD)
pieces('gbase', [hp(i, 0, RR + 0.3) for i in range(NU + 1)], 0.9, STONE)
pieces('gbase2', [(x, y, z + 1.1) for x, y, z in (hp(i, 0, RR + 0.2) for i in range(NU + 1))], 0.3, GOLD)
top = 2.0 + RR*math.sin(math.pi/2*0.955)
rt = RR*math.cos(math.pi/2*0.955)
circle(0, CY, top + 0.2, rt + 0.3, 0.6, GOLD)
for i in range(8): column(2.8*math.cos(math.pi*i/4), CY + 2.8*math.sin(math.pi*i/4), top, 5.0, 0.35, GOLD)
cupola(0, CY, top + 5.0, 3.8, GOLD, 8, 0.15)

# 돔 안의 홀: 둥근 회랑(2층 발코니), 정문에서 나무까지의 긴 길
RG = 31.0
for i in range(32):
    a = 2*math.pi*(i + 0.5)/32
    x, y = RG*math.cos(a), CY + RG*math.sin(a)
    if y < CY and abs(x) < 11: continue
    column(x, y, 2.0, 11.0, 0.6)
    pinnacle(x, y, 14.6, 0.6)
def inner_band(z, r0, r1, h, m):
    n = 128
    v = [(r*math.cos(2*math.pi*i/n), CY + r*math.sin(2*math.pi*i/n), zz) for r, zz in ((r0, z), (r1, z), (r1, z + h), (r0, z + h)) for i in range(n)]
    fs_ = []
    for j in range(4):
        for i in range(n):
            a = 2*math.pi*(i + 0.5)/n
            if math.sin(a) < 0 and abs(RG*math.cos(a)) < 11: continue
            fs_.append((j*n + i, j*n + (i+1) % n, ((j+1) % 4)*n + (i+1) % n, ((j+1) % 4)*n + i))
    obj('gallery', v, fs_, m)
inner_band(13.0, RG - 1.6, RG + 2.6, 1.0, STONE)
inner_band(14.0, RG - 1.8, RG - 1.4, 0.25, GOLD)
rbox('walk', (0, (12.0 + CY)/2, 2.2), 0, (8.0, CY - 12.0, 0.2), PATH)
rbox('walk_red', (0, (12.0 + CY)/2, 2.33), 0, (3.6, CY - 12.0, 0.08), APPLE)
lathe('ring_path', (0, CY, 2.1), [(19.0, 0), (19.0, 0.18)], PATH, 72, False)
lathe('ring_lawn', (0, CY, 2.15), [(15.0, 0), (15.0, 0.22)], LAWN, 72, False)
circle(0, CY, 2.6, 15.0, 0.45, STONE)
for y in range(17, 33, 5):
    for x in (-5.4, 5.4):
        tube('lpost', [(x, y, 2.0), (x, y, 6.0)], 0.16, BRASS, 6); ball(x, y, 6.4, 0.55, GOLD, 10)
for i in range(16):
    a = 2*math.pi*(i + 0.5)/16
    x, y = 24.5*math.cos(a), CY + 24.5*math.sin(a)
    if y < CY and abs(x) < 9: continue
    lathe('planter', (x, y, 2.0), [(1.2, 0), (1.7, 1.2)], STONE, 10)
    ball(x, y, 4.2, 1.5, HEDGE, 10)

# 사과나무 (위 좌표로 만든 뒤 0.55배)
tree_start = mark()
def limb(pts, r0, r1):
    for i in range(len(pts) - 1):
        r = r0 + (r1 - r0)*i/max(1, len(pts) - 2)
        tube('limb', [pts[i], pts[i+1]], r, BARK, 10)
        ball(*pts[i+1], r*0.95, BARK, 8)
limb([(0, CY, 2), (1.4, CY + 0.5, 11), (-1.2, CY - 0.4, 20), (0.6, CY, 28), (0, CY, 40)], 6.6, 3.0)
for k, a in enumerate((3.4, 6.0, 4.7, 1.6)):     # 아래에서 크게 갈라지는 굵은 가지
    limb([(0, CY, 20 + k*2.5), (7*math.cos(a), CY + 7*math.sin(a), 29 + k), (15*math.cos(a), CY + 15*math.sin(a), 36 + k*0.8)], 2.8, 1.3)
for i in range(9):                                  # 뿌리
    a = 2*math.pi*i/9 + 0.3
    limb([(2.0*math.cos(a), CY + 2.0*math.sin(a), 8.0), (6.5*math.cos(a), CY + 6.5*math.sin(a), 3.4), (13*math.cos(a + 0.18), CY + 13*math.sin(a + 0.18), 2.4)], 2.4, 0.7)
clumps = [(0, 0, 49, 9.0)]
for i in range(7):
    a = 2*math.pi*i/7
    clumps.append((15.5*math.cos(a), 15.5*math.sin(a), 41.0 + (i % 2)*2.5, 6.9))
for i in range(5):
    a = 2*math.pi*i/5 + 0.5
    clumps.append((8.5*math.cos(a), 8.5*math.sin(a), 47.0 + (i % 2)*2.0, 6.8))
for n, (dx, dy, z, r) in enumerate(clumps):
    limb([(0, CY, 24 + (n % 4)*4.0), (dx*0.45, CY + dy*0.45, z - 9.0 + (0 if dx or dy else 4)), (dx*0.85, CY + dy*0.85, z - 3.0)], 1.5, 0.7)
    ball(dx, CY + dy, z, r*0.82, LEAF, 14)
    for k in range(16):                             # 잎뭉치로 윤곽을 풍성하게
        t = k*2.399; h = -0.8 + 1.75*(k/15.0); q = math.sqrt(max(0, 1 - h*h))
        ball(dx + r*0.78*q*math.cos(t), CY + dy + r*0.78*q*math.sin(t), z + r*0.78*h, r*0.34, LEAF if k % 3 else LEAF2, 8)
    for k in range(13):
        t = k*2.399 + n; h = -0.85 + 1.5*((k*5) % 13)/13; q = math.sqrt(1 - h*h)
        ball(dx + r*1.08*q*math.cos(t), CY + dy + r*1.08*q*math.sin(t), z + r*1.08*h, 0.9, APPLEG if k % 6 == 0 else APPLE, 10)
for k in range(9):                                  # 떨어지는 사과
    t = k*2.399
    ball(12*math.cos(t)*(0.5 + (k % 3)*0.3), CY + 12*math.sin(t)*(0.5 + (k % 3)*0.3), 3.1 if k < 5 else 10.0 + 3*(k - 5), 0.9, APPLE, 10)
transform(tree_start, Matrix.Translation((0, CY, 2.0)) @ Matrix.Scale(0.55, 4) @ Matrix.Translation((0, -CY, -2.0)))
lift(before, H0)

# ═════ 뒤쪽 천문 탑 + 반사망원경 ═════
TY = 112.0
lathe('obs_base', (0, TY, 0), [(19, 0), (19, 9), (17.5, 10)], STONE, 12, False)
lathe('obs_shaft', (0, TY, 10), [(14, 0), (12.5, 52)], BRICK, 24)
for z in (24, 40, 56): lathe('obs_band', (0, TY, z), [(14.6 - (z - 10)*0.029, 0), (14.6 - (z - 10)*0.029, 1.2)], STONE, 24, False)
for z in (28.0, 44.0):
    for i in range(12):
        a = 2*math.pi*(i + 0.5)/12; d = 14.05 - (z - 10)*0.029
        sash((d*math.cos(a), TY + d*math.sin(a), z), a + math.pi/2, 2.4, 6.0, True)
lathe('obs_deck', (0, TY, 62), [(14.0, 0), (17.5, 2.0), (17.5, 3.4)], STONE, 48, False)
circle(0, TY, 65.6, 17.0, 0.5, GOLD)
for i in range(24):
    a = 2*math.pi*(i + 0.5)/24
    column(15.0*math.cos(a), TY + 15.0*math.sin(a), 65.4, 9.0, 0.55)
    tube('obs_post', [(17*math.cos(a), TY + 17*math.sin(a), 65.4), (17*math.cos(a), TY + 17*math.sin(a), 65.6)], 0.4, STONE, 6)
lathe('obs_core', (0, TY, 65.4), [(12.6, 0), (12.6, 9.0)], BRICK, 24)
lathe('obs_cornice', (0, TY, 74.4), [(16.2, 0), (16.6, 0.8), (14.6, 1.6), (14.4, 2.4)], STONE, 48, False)
R, Z, CY_ = 14.4, 76.8, TY
NU, NV = 48, 14
slit = math.radians(13)
def dp(u, v, r=R):
    a = -math.pi/2 + slit + (2*math.pi - 2*slit)*u
    e = math.pi/2*v*0.97
    return (r*math.cos(e)*math.cos(a), TY + r*math.cos(e)*math.sin(a), Z + r*math.sin(e))
obj('dome', [dp(i/NU, j/NV) for j in range(NV + 1) for i in range(NU + 1)], [(j*(NU+1)+i, j*(NU+1)+i+1, (j+1)*(NU+1)+i+1, (j+1)*(NU+1)+i) for j in range(NV) for i in range(NU)], COPPER, True)
obj('dome_in', [dp(i/NU, j/NV, R - 0.4) for j in range(NV + 1) for i in range(NU + 1)], [(j*(NU+1)+i, (j+1)*(NU+1)+i, (j+1)*(NU+1)+i+1, j*(NU+1)+i+1) for j in range(NV) for i in range(NU)], DARK)
for k in range(17): tube('rib', [dp(k/16, j/NV, R + 0.1) for j in range(NV + 1)], 0.45 if k in (0, 16) else 0.28, GOLD, 6)
pinnacle(0, TY, Z + R*0.99, 2.2)
before = mark()
p0 = Vector((0, 0 + 3.0, 41.5)); d = Vector((0, -math.cos(math.radians(42)), math.sin(math.radians(42))))
e1 = Vector((1, 0, 0)); e2 = d.cross(e1).normalized()
def ring(t, r, th, m): tube('tring', [tuple(p0 + d*t + e1*r*math.cos(2*math.pi*i/32) + e2*r*math.sin(2*math.pi*i/32)) for i in range(33)], th, m, 6)
def cyl(t0, t1, r, m):
    n = 28
    v = [tuple(p0 + d*t + e1*r*math.cos(2*math.pi*i/n) + e2*r*math.sin(2*math.pi*i/n)) for t in (t0, t1) for i in range(n)]
    obj('tube', v, [(i, (i+1) % n, (i+1) % n + n, i + n) for i in range(n)] + [tuple(range(n-1, -1, -1)), tuple(range(n, 2*n))], m, False)
cyl(-7.0, 3.0, 3.4, BRASS)
for t in (-7.0, -2.0, 3.0): ring(t, 3.55, 0.3, DARK)
for i in range(8):
    a = math.pi*i/4; b = a + math.pi/4
    off = lambda an, t: tuple(p0 + d*t + e1*3.1*math.cos(an) + e2*3.1*math.sin(an))
    tube('truss', [off(a, 3.0), off(b, 13.0), off(a, 23.0)], 0.18, BRASS, 5)
ring(13.0, 3.1, 0.22, BRASS)
cyl(23.0, 27.0, 3.4, BRASS)
for t in (23.0, 27.0): ring(t, 3.55, 0.3, DARK)
tube('eyepiece', [tuple(p0 + d*24.5 + e1*3.2), tuple(p0 + d*24.5 + e1*5.4)], 0.6, DARK, 10)
tube('secondary', [tuple(p0 + d*24.5 - e1*3.3), tuple(p0 + d*24.5 + e1*3.3)], 0.12, DARK, 4)
for s in (-4.2, 4.2):
    obj('mount', [(s, 0 - 1, 37.4), (s, 0 + 6, 37.4), (s, 0 + 1.2, 44.0)], [(0, 1, 2)], DARK)
    tube('mount_edge', [(s, 0 - 1, 37.4), (s, 0 + 1.2, 44.0), (s, 0 + 6, 37.4)], 0.45, BRASS, 6)

lift(before, 39.2, 0.0, TY)

# ═════ 2단 기단 + 대계단 ═════
def terrace(z0, z1, hx, y0, y1):
    rbox('terrace', (0, (y0 + y1)/2, (z0 + z1)/2), 0, (hx*2, y1 - y0, z1 - z0), SHADE, 0.2)
    rbox('terrace_cap', (0, (y0 + y1)/2, z1 - 0.13), 0, (hx*2 + 1.6, y1 - y0 + 1.6, 0.5), STONE, 0.1)
    for sx in (-1, 1):
        balustrade((sx*19, y0), (sx*hx, y0), z1, 1.6); balustrade((sx*hx, y0), (sx*hx, y1), z1, 1.6)
        for i in range(int((hx - 19)/9) + 1):
            x = sx*(19 + 9*i)
            rbox('t_pil', (x, y0 - 0.5, (z0 + z1)/2), 0, (1.6, 1.0, z1 - z0), STONE, 0.1)
            pinnacle(x, y0, z1 + 1.8, 0.8)
    for i in range(int((z1 - z0)/0.4)):
        h = 0.4*(i + 1)
        rbox('stair', (0, y0 - (z1 - z0)*2 + i*0.8 + 0.5, z0 + h/2), 0, (36 - 0.3*i, 1.0, h), STONE)
terrace(0.0, 4.0, 92.0, -36.0, 134.0)
terrace(4.0, 8.0, 87.0, -27.0, 130.0)

# ═════ 앞 정원: 황금 태양을 초점으로 한 타원 궤도 + 분수 ═════
rbox('lawn', (0, -82, 0.1), 0, (150, 76, 0.2), LAWN)
rbox('axis_path', (0, -82, 0.25), 0, (12, 76, 0.1), PATH)
FX, FY = 0.0, -78.0
def orbit(a, e, z, angle):
    b = a*math.sqrt(1 - e*e); cx = FX + a*e
    pts = lambda da: [(cx + (a + da)*math.cos(2*math.pi*i/96), FY + (b + da)*math.sin(2*math.pi*i/96), z) for i in range(96)]
    o, i_ = pts(1.2), pts(-1.2)
    obj('orbit', o + i_, [(k, (k+1) % 96, (k+1) % 96 + 96, k + 96) for k in range(96)], PATH)
    for da in (1.45, -1.45):
        p = pts(da); tube('hedge', p + [p[0]], 0.35, HEDGE, 6)
    t = math.radians(angle); px, py = cx + a*math.cos(t), FY + b*math.sin(t)
    lathe('pedestal', (px, py, 0.2), [(1.3, 0), (0.9, 0.6), (0.6, 2.4), (1.0, 2.8)], STONE, 12)
    r = 0.9 + a*0.045
    ball(px, py, 3.0 + r, r, BRASS, 18)
    circle(px, py, 3.0 + r, r*1.55, 0.14, GOLD, 32)
def fountain(x, y, k):
    lathe('basin', (x, y, 0.2), [(7.0*k, 0), (7.4*k, 1.2), (6.6*k, 1.3)], STONE, 32, False)
    lathe('water', (x, y, 1.4), [(6.5*k, 0), (6.5*k, 0.15)], WATER, 32, False)
    lathe('stem', (x, y, 1.4), [(1.2*k, 0), (0.6*k, 2.6*k), (2.8*k, 3.4*k), (3.0*k, 3.8*k)], STONE, 20)
    lathe('water2', (x, y, 1.4 + 3.8*k), [(2.8*k, 0), (2.8*k, 0.1)], WATER, 20, False)
    for i in range(10):
        a = 2*math.pi*i/10
        tube('jet', [(x + math.cos(a)*q*k, y + math.sin(a)*q*k, 1.5 + z*k) for q, z in ((0.3, 4.0), (1.8, 7.0), (3.4, 6.8), (5.0, 1.2))], 0.1, WATER, 5)
fountain(FX, FY, 0.9)
ball(FX, FY, 11.0, 2.6, GOLD, 24)
for i in range(16):
    a = 2*math.pi*i/16; L = 5.2 if i % 2 == 0 else 3.9
    tube('ray', [(FX + 2.6*math.cos(a), FY, 11.0 + 2.6*math.sin(a)), (FX + L*math.cos(a), FY, 11.0 + L*math.sin(a))], 0.22, GOLD, 5)
tube('sun_post', [(FX, FY, 5.0), (FX, FY, 9.0)], 0.5, GOLD, 8)
for a, e, z, ang in ((11.0, 0.15, 0.34, 140), (18.0, 0.17, 0.38, 325), (25.0, 0.18, 0.42, 200), (32.0, 0.19, 0.46, 25)):
    orbit(a, e, z, ang)
for sx in (-1, 1):
    fountain(sx*56, -60, 1.3); fountain(sx*56, -104, 1.0)
    for y in (-46, -82, -118):                       # 오벨리스크
        x = sx*70
        rbox('ob_base', (x, y, 1.6), 0, (5, 5, 3.2), STONE, 0.2)
        obj('obelisk', [(x + a*w, y + b*w, z) for w, z in ((1.6, 3.2), (0.9, 24.0)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
            [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], STONE)
        obj('ob_tip', [(x - 0.9, y - 0.9, 24), (x + 0.9, y - 0.9, 24), (x + 0.9, y + 0.9, 24), (x - 0.9, y + 0.9, 24), (x, y, 27.5)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], GOLD)

# 정원을 감싸는 곡선 열주
def arm(sx):
    pts = []
    for i in range(17):
        t = math.radians(56 - 112*i/16)
        pts.append((sx*(74 + 16*math.cos(t) - 6), -82 + 40*math.sin(t)))
    for x, y in pts: column(x, y, 0.2, 13.0, 0.85)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy); c = ((x0 + x1)/2, (y0 + y1)/2)
        rbox('arch_beam', (*c, 14.1), math.atan2(dy, dx), (L + 0.8, 3.2, 1.8), STONE, 0.1)
        rbox('arch_gold', (*c, 15.2), math.atan2(dy, dx), (L + 0.9, 3.4, 0.4), GOLD)
        rbox('arch_cap', (*c, 15.7), math.atan2(dy, dx), (L + 1.0, 4.0, 0.6), SHADE)
    for x, y in pts[::2]: pinnacle(x, y, 16.0, 1.1)
arm(-1); arm(1)

# ═════ 현관 저택: 주랑 현관 → 현관 홀 → 돔 정원 ═════
before = mark()
def wall(x0, x1, y, z0, z1, m=BRICK): rbox('hwall', ((x0 + x1)/2, y, (z0 + z1)/2), 0, (x1 - x0, 1.0, z1 - z0), m, 0.05)
rbox('h_floor', (0, -1.0, 1.0), 0, (45, 27, 2.0), SHADE, 0.1)
for ix in range(10):
    for iy in range(6): rbox('tile', (-18.0 + 4.0*ix, -11.0 + 4.0*iy, 2.05), 0, (3.9, 3.9, 0.1), STONE if (ix + iy) % 2 else SHADE)
GLOW = mat('HallLight', '#FFE2A8'); gb = GLOW.node_tree.nodes['Principled BSDF']
gb.inputs['Emission Color'].default_value = srgb('#FFD99A'); gb.inputs['Emission Strength'].default_value = 6.0
for y in (-9.0, -1.0, 7.0):
    for x in (-7.0, 7.0):
        ball(x, y, 15.2, 0.8, GLOW, 10); circle(x, y, 15.2, 1.3, 0.12, GOLD, 24)
        tube('chain', [(x, y, 16.0), (x, y, 18.0)], 0.08, GOLD, 4)
rbox('h_carpet', (0, -1.0, 2.15), 0, (3.6, 26, 0.08), APPLE)
for y, gap, gh in ((-14.0, 4.5, 14.0), (12.0, 9.0, 17.0)):
    for sx in (-1, 1): wall(*sorted((sx*gap, sx*22)), y, 2.0, 18.0)
    wall(-gap, gap, y, gh, 18.0)
for x in (-18, -12, 12, 18): sash((x, -14.55, 4.0), 0, 2.6, 4.8); sash((x, -14.55, 11.6), 0, 2.6, 4.0, True)
for sx in (-1, 1):
    rbox('hside', (sx*21.7, -1.0, 10.0), 0, (1.0, 26, 16.0), BRICK, 0.05)
    for y in (-8, -2, 4): column(sx*11.0, y, 2.0, 15.0, 0.85)
    rbox('hbeam', (sx*11.0, -1.0, 17.4), 0, (1.8, 26, 0.8), GOLD, 0.05)
    # 활짝 열린 현관문
    rbox('leaf', (sx*4.3, -11.6, 7.6), 0, (0.4, 4.6, 11.2), DOOR, 0.08)
    for z in (4.5, 7.6, 10.7): rbox('leaf_band', (sx*4.06, -11.6, z), 0, (0.12, 4.2, 0.25), GOLD)
    tube('dframe', [(sx*4.6, -14.6, 2.0), (sx*4.6, -14.6, 14.0)], 0.4, STONE, 8)
tube('dhead', [(-4.6, -14.6, 14.0), (4.6, -14.6, 14.0)], 0.5, STONE, 8)
tube('dhead_g', [(-4.6, -14.8, 14.6), (4.6, -14.8, 14.6)], 0.2, GOLD, 6)
rbox('h_roof', (0, -1.0, 18.4), 0, (46, 28, 0.8), STONE, 0.15)
for sx in (-1, 1): balustrade((sx*16, -14.6), (sx*22.6, -14.6), 18.8, 1.2)
for x in (-22.5, 22.5):
    for y in (-14.5, 12.5): pinnacle(x, y, 18.8, 1.3)
# 주랑 현관과 박공
for i in range(6): column((-15.0, -10.5, -6.0, 6.0, 10.5, 15.0)[i], -19.0, 2.0, 15.0, 0.95)
rbox('p_floor', (0, -17.5, 1.0), 0, (34, 6.0, 2.0), SHADE, 0.1)
rbox('entab', (0, -17.0, 17.6), 0, (34, 6.0, 1.2), STONE, 0.1)
rbox('frieze', (0, -17.0, 18.5), 0, (33, 5.4, 0.6), GOLD)
rbox('entab2', (0, -17.0, 19.1), 0, (36, 6.6, 0.6), STONE, 0.1)
obj('pediment', [(-18, -20.3, 19.4), (18, -20.3, 19.4), (0, -20.3, 26.0), (-18, -13.7, 19.4), (18, -13.7, 19.4), (0, -13.7, 26.0)],
    [(0, 1, 2), (5, 4, 3), (0, 2, 5, 3), (2, 1, 4, 5), (1, 0, 3, 4)], STONE)
tube('ped_edge', [(-18.4, -20.6, 19.4), (0, -20.6, 26.4), (18.4, -20.6, 19.4)], 0.5, GOLD, 6)
for x, z in ((-18, 19.6), (18, 19.6), (0, 26.4)): pinnacle(x, -20.0, z, 1.3)
for i in range(5): rbox('pstep', (0, -23.4 + 0.6*i, 0.2*(i + 1)), 0, (32, 0.7, 0.4*(i + 1)), STONE)
lift(before, H0)

# ═════ 서쪽: 빗면 회랑(갈릴레이) — 교각 간격이 1·3·5·7 ═════
X0, X1, IY = -96.0, -200.0, 6.0
def top_z(x): return 42.0 - 40.0*(X0 - x)/(X0 - X1)          # 일정한 기울기
unit = (X0 - X1)/16.0
xs = [X0 - unit*k*k for k in range(5)]                          # 0,1,4,9,16
rbox('g_link', (-88.0, IY - 1.0, 9.0), 0, (14, 9, 18.0), BRICK, 0.1)
rbox('g_link_cap', (-88.0, IY - 1.0, 18.4), 0, (14.6, 10, 0.9), STONE, 0.1)
lathe('gtower', (X0, IY, 0), [(8.0, 0), (7.2, 46.0)], BRICK, 8, False)
for h in (2.0, 20.0, 42.0, 46.0): lathe('gtower_band', (X0, IY, h), [(8.4, 0), (8.4, 1.0)], STONE, 8, False)
cupola(X0, IY, 47.0, 7.8, COPPER, 8, 0.25, 24)
for h in (10.0, 27.0): sash((X0, IY - 7.45, h), 0, 2.8, 6.0, True)
n = 60
for i in range(n):
    a = X0 - (X0 - X1)*i/n; b = X0 - (X0 - X1)*(i + 1)/n
    za, zb = top_z(a), top_z(b)
    v = [(a, IY - 3.5, za - 1.2), (b, IY - 3.5, zb - 1.2), (b, IY + 3.5, zb - 1.2), (a, IY + 3.5, za - 1.2),
         (a, IY - 3.5, za), (b, IY - 3.5, zb), (b, IY + 3.5, zb), (a, IY + 3.5, za)]
    obj('ramp', v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], STONE)
for s in (-3.2, 3.2):
    tube('ramp_rail', [(X0, IY + s, top_z(X0) + 1.6), (X1, IY + s, top_z(X1) + 1.6)], 0.22, BRASS, 6)
    for i in range(41):
        x = X0 - (X0 - X1)*i/40
        tube('ramp_post', [(x, IY + s, top_z(x)), (x, IY + s, top_z(x) + 1.6)], 0.14, BRASS, 4)
tube('groove', [(X0, IY, top_z(X0) + 0.05), (X1, IY, top_z(X1) + 0.05)], 0.35, BRASS, 6)
for k, x in enumerate(xs[1:], 1):
    h = top_z(x) - 1.2
    rbox('pier', (x, IY, h/2), 0, (2.4, 6.4, h), BRICK, 0.1)
    rbox('pier_cap', (x, IY, h - 0.5), 0, (3.2, 7.4, 0.8), STONE, 0.1)
    rbox('pier_base', (x, IY, 0.6), 0, (3.6, 7.6, 1.2), SHADE, 0.1)
    lathe('lamp', (x, IY - 3.6, top_z(x)), [(0.5, 0), (0.35, 3.0), (0.8, 3.4), (0.5, 4.4), (0.05, 5.0)], BRASS, 10)
for k in range(4):                                             # 교각 사이 아치
    a, b = xs[k], xs[k + 1]; m = (a + b)/2; r = (a - b)/2 - 1.2
    hz = top_z(b) - 2.0
    rise = min(r, hz*0.8)
    for s in (-3.0, 3.0):
        tube('arc', [(m + r*math.cos(math.pi*i/20), IY + s, max(0.3, hz - rise + rise*math.sin(math.pi*i/20))) for i in range(21)], 0.45, GOLD, 6)
ball(X1 - 1.5, IY, 2.6, 1.3, BRASS, 16)                      # 굴러 내려온 구
rbox('end', (X1 - 2.0, IY, 0.6), 0, (7, 9, 1.2), SHADE, 0.2)

# ═════ 동쪽: 용수철 탑(훅) ═════
SX, SY = 108.0, 6.0
rbox('passage', (90.0, SY, 9.0), 0, (14, 10, 18.0), BRICK, 0.1)
rbox('passage_cap', (90.0, SY, 18.4), 0, (14.6, 11, 0.9), STONE, 0.1)
for x in (86.0, 90.0, 94.0): sash((x, SY - 5.1, 8.0), 0, 2.0, 5.0)
before = mark()
lathe('s_base', (SX, SY, 0), [(11.5, 0), (11.5, 2.0), (10.5, 2.4), (10.5, 9.0), (11.5, 9.6), (11.5, 10.6)], STONE, 16, False)
for i in range(8):
    a = 2*math.pi*i/8 + math.pi/8
    sash((SX + 10.55*math.cos(a), SY + 10.55*math.sin(a), 3.4), a + math.pi/2, 1.9, 4.0, True)
lathe('s_core', (SX, SY, 10.6), [(3.2, 0), (3.2, 34.0)], BRICK, 16)
for k in range(8): sash((SX, SY - 3.25, 13.0 + 4.0*k), 0, 1.1, 2.0)
turns, H = 6.0, 34.0
coil = [(SX + 8.0*math.cos(2*math.pi*turns*i/240), SY + 8.0*math.sin(2*math.pi*turns*i/240), 11.8 + H*i/240 - (0 if 0 < i < 240 else 0)) for i in range(241)]
tube('spring', coil, 1.35, STONE, 12)                         # 탑 몸통인 용수철
tube('spring_line', [(SX + 9.3*math.cos(2*math.pi*turns*i/240), SY + 9.3*math.sin(2*math.pi*turns*i/240), 11.8 + H*i/240) for i in range(241)], 0.35, GOLD, 6)
for i in range(10, 240, 12):
    x, y, z = coil[i]
    tube('spoke', [(SX + 3.0*(x - SX)/8.0, SY + 3.0*(y - SY)/8.0, z - 0.8), (x, y, z)], 0.3, BRASS, 5)
lathe('s_top', (SX, SY, 45.8), [(9.6, 0), (10.6, 1.0), (10.6, 2.0)], STONE, 32, False)
for i in range(8):
    a = 2*math.pi*i/8
    column(SX + 8.2*math.cos(a), SY + 8.2*math.sin(a), 47.8, 8.0, 0.65)
lathe('s_entab', (SX, SY, 55.8), [(9.4, 0), (9.8, 0.8), (9.8, 1.4)], STONE, 32, False)
lathe('s_dome', (SX, SY, 57.2), [(8.8, 0), (8.0, 3.4), (5.6, 5.8), (2.4, 7.2), (0.6, 7.6), (0.3, 11.0)], COPPER, 32)

for o in set(bpy.context.scene.objects) - before:    # 용수철 탑은 전체를 1.3배로
    shift = Vector((SX, SY, 0))*(1 - 1.3) + Vector((3.0, 0, 0))     # (p - 탑)*1.3 + 탑
    o.location = o.location*1.3 + shift
    if o.type == 'MESH':
        for q in o.data.vertices: q.co = q.co*1.3
    else:
        o.data.bevel_depth *= 1.3
        for sp in o.data.splines:
            for q in sp.points: q.co = (q.co.x*1.3, q.co.y*1.3, q.co.z*1.3, 1)
pinnacle(SX + 3.0, SY, 87.5, 1.6)

args = sys.argv[sys.argv.index('--')+1:]
export_and_render('GravityPalace', args[0], args[1], [
    ('quarter', (270, -440, 280), (-22, 6, 20)),
    ('front', (-25, -600, 120), (-25, 0, 34)),
    ('ground', (30, -185, 16), (0, 10, 34)),
    ('entrance', (0.0, -12.6, 14.5), (0, 52, 20), 19),
    ('inside', (26.0, 24.0, 27.0), (-5, 58, 15), 20)], lens=55, ground='#7E9A5A')
