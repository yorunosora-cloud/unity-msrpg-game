"""멘델의 유전 도서관 (제네시스 왕국): 4×4 퍼네트 사각형 서원 단지, 완두 정원(노랑:초록 = 3:1), 중앙 장서각. 겉모습만 만든다.
실행: blender -b -P mendel_library.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector, Matrix

bpy.ops.wm.read_factory_settings(use_empty=True)
r = random.Random(1865)
TILE = mat('InkTile', '#4A4A42', 0.5); EAVE = mat('Eave', '#34322C'); RIDGE = mat('RidgeInk', '#26251F', 0.6); WHITE = mat('Hanji', '#EDE7D8', 0.9)
WOOD = mat('DarkWood', '#5A4232', 0.7); WOOD2 = mat('Wood', '#7A5A40', 0.7); STONE = mat('Stone', '#CFC9BA'); STONE2 = mat('StoneShade', '#A9A393'); COURT = mat('Court', '#B7AE98', 1.0)
SOIL = mat('Soil', '#6E5640', 1.0); LEAF = mat('PeaLeaf', '#4E8A42'); PINE = mat('Pine', '#2F5E44'); BAMBOO = mat('Bamboo', '#7E9A4A'); ROCK = mat('Rock', '#7C7C74', 1.0)
YELLOW = mat('PeaYellow', '#FFD21F', 0.55); GREEN = mat('PeaGreen', '#5FD83C', 0.55)
for m_, c_, k_ in ((YELLOW, '#FFD21F', 0.45), (GREEN, '#5FD83C', 0.15)):
    n_ = m_.node_tree.nodes['Principled BSDF']; n_.inputs['Emission Color'].default_value = srgb(c_); n_.inputs['Emission Strength'].default_value = k_; WATER = mat('Water', '#5E9AA0', 0.12); GOLD = mat('Gold', '#CDA24A', 0.35, 0.8)
WIN = mat('Window', '#F6D590', 0.9); b_ = WIN.node_tree.nodes['Principled BSDF']; b_.inputs['Emission Color'].default_value = srgb('#F6D590'); b_.inputs['Emission Strength'].default_value = 0.6
BOOKS = [mat('Book%d' % i, c, 0.7) for i, c in enumerate(('#8A3A30', '#2F5E6E', '#B08A40', '#3E5A3A', '#6A4A6E'))]

def mark(): return set(bpy.context.scene.objects)
def transform(before, m):
    for o in set(bpy.context.scene.objects) - before: o.matrix_basis = m @ o.matrix_basis
def roof(cx, cy, z, hw, hd, h, lift, ribs=8, top=None):
    b = mark()
    tw, td = top if top else (max(0.6, hw - hd*0.9), 0.5)
    curved_roof('roof', z, hw, hd, tw, td, h, lift, TILE, EAVE, RIDGE, ribs=ribs)
    if not top: tube('ridge', [(-tw - 0.8, 0, z + h + 0.9), (-tw, 0, z + h + 0.3), (tw, 0, z + h + 0.3), (tw + 0.8, 0, z + h + 0.9)], 0.55, RIDGE, 6)
    transform(b, Matrix.Translation((cx, cy, 0)))
def post(x, y, z, h, rad=0.55): lathe('post', (x, y, z), [(rad*1.4, 0), (rad*1.4, 0.4), (rad, 0.7), (rad*0.92, h)], WOOD, 8)

def hall(cx, cy, w, d, h, ribs=8):
    """목조 서원 건물. 정면은 -y."""
    box('base', (cx, cy, 0.9), (w + 3, d + 3, 1.8), STONE)
    for i in range(3): box('step', (cx, cy - d/2 - 1.8 - 0.8*i, 1.5 - 0.5*i), (w*0.3, 0.9, 0.6), STONE2)
    box('wall', (cx, cy + 0.6, 1.8 + h/2), (w - 1.4, d - 2.6, h), WHITE)
    n = max(3, int(w//6))
    for i in range(n + 1):
        x = cx - w/2 + 0.8 + (w - 1.6)*i/n
        post(x, cy - d/2 + 0.6, 1.8, h); box('pil', (x, cy - d/2 + 1.9, 1.8 + h/2), (0.5, 0.3, h), WOOD)
    for i in range(n):
        x = cx - w/2 + 0.8 + (w - 1.6)*(i + 0.5)/n; ww = (w - 1.6)/n - 1.6; y = cy - d/2 + 1.85
        box('win', (x, y, 1.8 + h*0.5), (ww, 0.25, h*0.56), WIN)
        for k in (-0.25, 0.25): box('mullion', (x + k*ww, y - 0.18, 1.8 + h*0.5), (0.2, 0.12, h*0.56), WOOD)
        box('transom', (x, y - 0.18, 1.8 + h*0.5), (ww, 0.12, 0.2), WOOD)
    box('beam', (cx, cy - d/2 + 0.6, 1.8 + h + 0.3), (w, 0.7, 0.7), WOOD2)
    roof(cx, cy, 1.8 + h + 0.6, w/2 + 2.4, d/2 + 2.4, d*0.36 + 1.0, 1.5, ribs)

def gallery(x0, y0, x1, y1):
    """칸 경계의 목조 회랑."""
    a, b = Vector((x0, y0, 0)), Vector((x1, y1, 0)); L = (b - a).length; d = (b - a)/L; s = Vector((-d.y, d.x, 0))
    c = (a + b)/2; rz = math.atan2(d.y, d.x)
    o = box('gfloor', (0, 0, 0), (L, 4.4, 0.5), STONE2); o.location = (c.x, c.y, 0.45); o.rotation_euler = (0, 0, rz)
    n = max(1, int(L/6))
    for i in range(n + 1):
        p = a.lerp(b, i/n)
        for k in (-1.7, 1.7): post(p.x + s.x*k, p.y + s.y*k, 0.6, 4.2, 0.28)
    z = 4.9
    v = [tuple(p + s*k + Vector((0, 0, zz))) for p in (a, b) for k, zz in ((-3.0, z), (0, z + 2.0), (3.0, z))]
    obj('groof', v, [(0, 1, 4, 3), (1, 2, 5, 4)], TILE)
    tube('gridge', [tuple(a + Vector((0, 0, z + 2.1))), tuple(b + Vector((0, 0, z + 2.1)))], 0.4, RIDGE, 5)
    for k in (-3.0, 3.0): tube('geave', [tuple(a + s*k + Vector((0, 0, z))), tuple(b + s*k + Vector((0, 0, z)))], 0.2, EAVE, 4)

# ═════ 4×4 칸: 배우자(AB, Ab, aB, ab) × 배우자 ═════
CELL, GAP, MID = 56.0, 9.0, 46.0
def centre(i): return (-1 if i < 2 else 1)*(MID/2 + CELL/2 + (CELL + GAP if i in (0, 3) else 0))
GAM = ((1, 1), (1, 0), (0, 1), (0, 0))
BLOOMS = []                                                   # 꽃 자리를 모두 모은 뒤 색을 섞는다
def peas(x, y, w, d):
    box('bed', (x, y, 0.45), (w, d, 0.5), SOIL)
    for px in range(int(w//2.6)):
        qx = x - w/2 + 1.3 + 2.6*px
        for py in range(int(d//3.0)):
            qy = y - d/2 + 1.5 + 3.0*py
            lathe('vine', (qx, qy, 0.6), [(0.8, 0), (0.1, 2.2)], LEAF, 5, False)
            BLOOMS.append((qx + r.uniform(-0.3, 0.3), qy - 0.3, 1.8))
        tube('stake', [(qx, y - d/2, 2.6), (qx, y + d/2, 2.6)], 0.09, WOOD2, 4)
PHENO = [(bool(GAM[i][0] or GAM[j][0]), bool(GAM[i][1] or GAM[j][1])) for i in range(4) for j in range(4)]   # 9:3:3:1
r.shuffle(PHENO)
for row in range(4):
    for col in range(4):
        cx, cy = centre(col), -centre(row)
        yellow, round_ = PHENO[row*4 + col]
        box('court', (cx, cy, 0.15), (CELL, CELL, 0.3), COURT)
        back = cy + CELL/2 - 10
        hall(cx, back, 34, 13, 8.5, 9)
        for sx in (-1, 1):
            b = mark(); hall(0, 0, 20, 9, 6.0, 6)
            transform(b, Matrix.Translation((cx + sx*(CELL/2 - 7), cy - 4, 0)) @ Matrix.Rotation(-sx*math.pi/2, 4, 'Z'))
        colm = YELLOW if yellow else GREEN
        for sx in (-1, 1): peas(cx + sx*10.0, cy - 9.0, 11, 21)
        # 둥근 완두 = 둥근 연못, 주름진 완두 = 주름 연못
        n = 40; pts = [(cx + (4.4 if round_ else 4.4*(1 + 0.3*math.cos(8*2*math.pi*i/n)))*math.cos(2*math.pi*i/n), cy - 9 + (4.4 if round_ else 4.4*(1 + 0.3*math.cos(8*2*math.pi*i/n)))*math.sin(2*math.pi*i/n)) for i in range(n)]
        obj('pond', [(x, y, 0.55) for x, y in pts], [tuple(range(n))], WATER)
        tube('prim', [(x, y, 0.6) for x, y in pts + pts[:1]], 0.5, STONE, 6)
        lathe('peastone', (cx, cy - 9, 0.5), [(0.3, 0), (1.7, 0.9), (1.8, 2.0), (1.2, 3.0), (0.1, 3.4)], colm, 12 if round_ else 6, round_ == 1)

# 완두꽃: 노랑 3 : 초록 1, 자리는 무작위
assert len(BLOOMS) % 4 == 0
colours = [YELLOW]*(len(BLOOMS)*3//4) + [GREEN]*(len(BLOOMS)//4); r.shuffle(colours)
for pos, col_ in zip(BLOOMS, colours): lathe('bloom', pos, [(0.1, 0), (1.15, 0.7), (0.1, 1.4)], col_, 6)
print('PEAS yellow', colours.count(YELLOW), 'green', colours.count(GREEN))

# 회랑: 칸 사이와 가운데 큰길 양쪽
edges = sorted([centre(i) + s*(CELL/2 + 2.6) for i in range(4) for s in (-1, 1)])
HALF = centre(3) + CELL/2 + 4.5
lines = [-(centre(3) - CELL/2 - GAP/2), centre(3) - CELL/2 - GAP/2, -(MID/2 - 3.4), MID/2 - 3.4]
for t in lines:
    for a0, a1 in ((-HALF, -MID/2 + 1), (MID/2 - 1, HALF)):
        gallery(t, a0, t, a1); gallery(a0, t, a1, t)

# ═════ 중앙 장서각 ═════
for hw, z, h in ((25, 0.0, 2.6), (21, 2.6, 2.6)): box('plinth', (0, 0, z + h/2), (hw*2, hw*2, h), STONE if z == 0 else STONE2)
for a in range(4):
    b = mark()
    for i in range(7): box('pstep', (0, -26 - 1.1*(6 - i) + 2, 0.37*(i + 1)), (12, 1.3, 0.74*(i + 1)), STONE)
    transform(b, Matrix.Rotation(math.pi/2*a, 4, 'Z'))
z = 5.2
for t, (hw, h) in enumerate(((16, 14), (13, 12), (10.5, 11), (8, 10), (5.8, 9))):
    box('core', (0, 0, z + h/2), (hw*1.6, hw*1.6, h), WHITE)
    for a in range(4):
        b = mark()
        y = -hw*0.8 - 0.15
        if t == 0:                                            # 열린 서가: 안쪽의 책등이 보인다
            box('shade', (0, y, z + h/2), (hw*1.5, 0.2, h - 2.4), WOOD)
            for row in range(4):
                zz = z + 1.6 + 2.8*row; x = -hw*0.72
                box('shelf', (0, y - 0.4, zz - 0.15), (hw*1.5, 0.8, 0.3), WOOD2)
                while x < hw*0.72:
                    bw = r.uniform(0.45, 0.9); bh = r.uniform(1.5, 2.3)
                    box('book', (x, y - 0.3, zz + bh/2), (bw*0.85, 0.4, bh), r.choice(BOOKS)); x += bw
        else:
            for u in (-0.42, 0, 0.42):
                box('tw', (u*hw*1.4, y, z + h*0.48), (hw*0.36, 0.25, h*0.5), WIN); box('twm', (u*hw*1.4, y - 0.2, z + h*0.48), (0.2, 0.12, h*0.5), WOOD)
        transform(b, Matrix.Rotation(math.pi/2*a, 4, 'Z'))
    for sx in (-1, -0.34, 0.34, 1):
        for sy in (-1, -0.34, 0.34, 1):
            if abs(sx) == 1 or abs(sy) == 1: post(sx*hw, sy*hw, z, h, 0.8)
    box('tbeam', (0, 0, z + h + 0.5), (hw*2.15, hw*2.15, 1.0), WOOD2)
    top = (0.7, 0.7) if t == 4 else (hw*0.66, hw*0.66)
    roof(0, 0, z + h + 1.0, hw*1.55, hw*1.55, hw*0.42 + 1.6, hw*0.17 + 0.9, 11, top)
    z += h + hw*0.42 + 2.2
lathe('finial', (0, 0, z - 0.6), [(2.0, 0), (0.6, 1.4), (1.6, 2.8), (0.4, 4.4), (1.1, 5.8), (0.1, 11)], GOLD, 12)

# ═════ 바깥 담, 정문, 모서리 누각 ═════
W = HALF + 8
def wall(x0, y0, x1, y1):
    c = ((x0 + x1)/2, (y0 + y1)/2); L = math.hypot(x1 - x0, y1 - y0); rz = math.atan2(y1 - y0, x1 - x0)
    for name, zz, size, m in (('wbase', 1.0, (L, 3.2, 2.0), STONE2), ('wbody', 5.5, (L, 2.2, 7.0), WHITE), ('wcap', 9.3, (L, 3.6, 0.6), TILE), ('wtop', 10.0, (L, 2.0, 0.9), TILE), ('wridge', 10.7, (L, 0.8, 0.6), RIDGE)):
        o = box(name, (0, 0, 0), size, m); o.location = (c[0], c[1], zz); o.rotation_euler = (0, 0, rz)
wall(-W, W, W, W); wall(-W, -W, -W, W); wall(W, -W, W, W); wall(-W, -W, -24, -W); wall(24, -W, W, -W)
for sx in (-1, 1):
    for sy in (-1, 1):
        x, y = sx*W, sy*W
        box('tbase', (x, y, 8), (15, 15, 16), STONE2); box('troom', (x, y, 20.5), (10, 10, 9), WHITE)
        for a in range(4):
            b = mark(); box('cw', (0, -5.1, 20.5), (4.5, 0.25, 4.5), WIN); transform(b, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.pi/2*a, 4, 'Z'))
        roof(x, y, 25, 10, 10, 6, 2.4, 9, (0.6, 0.6))
# 2층 정문
for sx in (-1, 1): box('gpier', (sx*17, -W, 8), (14, 14, 16), STONE)
box('glintel', (0, -W, 17.5), (48, 14, 3), WOOD2)
for x in (-9.5, -3.2, 3.2, 9.5): post(x, -W - 6, 0, 16, 0.9)
box('gup', (0, -W, 24), (38, 10, 10), WHITE)
for x in range(-15, 16, 6): box('gwin', (x, -W - 5.1, 24), (3.4, 0.25, 6), WIN); post(x - 3, -W - 5.6, 19, 10, 0.5)
box('gplaque', (0, -W - 7.2, 17.5), (15, 0.5, 2.6), GOLD)
roof(0, -W, 19, 28, 11, 3.6, 2.2, 14, (19.5, 5.5)); roof(0, -W, 29.5, 25, 10, 9, 3.0, 14)
box('road', (0, -W - 34, 0.3), (16, 56, 0.4), STONE2)

# ═════ 둘레의 대숲, 소나무, 바위 ═════
def bamboo(x, y):
    for _ in range(7):
        bx, by = x + r.uniform(-5, 5), y + r.uniform(-5, 5); h = r.uniform(11, 19)
        tube('culm', [(bx, by, 0), (bx + r.uniform(-1, 1), by, h)], 0.35, BAMBOO, 5)
        for k in range(3): lathe('bleaf', (bx, by, h - 3.5*k - 1), [(2.0 - 0.3*k, 0), (0.1, 1.6)], BAMBOO, 5, False)
def pine(x, y, s):
    tube('ptrunk', [(x, y, 0), (x + s, y, 5*s), (x - s, y, 9*s), (x + 0.5*s, y, 13*s)], 0.9*s, WOOD, 6)
    for z, rad in ((7*s, 6*s), (10.5*s, 4.8*s), (13.5*s, 3.4*s)):
        lathe('needles', (x, y, z), [(rad, 0), (rad*0.6, 1.2*s), (0.1, 3.0*s)], PINE, 9, False)
for _ in range(120):
    side = r.randrange(3); d = W + r.uniform(12, 44); t = r.uniform(-W - 20, W + 20)
    x, y = ((-d, t), (d, t), (t, d))[side]
    if r.random() < 0.55: bamboo(x, y)
    else: pine(x, y, r.uniform(0.8, 1.6))
for sx in (-1, 1):
    for x, s in ((36, 1.6), (62, 1.2), (96, 1.5), (132, 1.1)): pine(sx*x, -W - 22, s)
for _ in range(40):
    x = r.choice((-1, 1))*r.uniform(20, 170); y = -W - r.uniform(14, 52); s = r.uniform(1, 3.5)
    lathe('rock', (x, y, -0.4), [(s, 0), (s*0.85, s*0.8), (s*0.3, s*1.5)], ROCK, 7, False)

def land():                                                    # 미리보기 바닥(FBX에는 안 들어감)
    box('ground', (0, 0, -0.1), (1800, 1800, 0.1), mat('Ground', '#8C9A6A'))

args = sys.argv[sys.argv.index('--')+1:]
ONLY = os.environ.get('VIEWS', '').split()
views = [('quarter', (-370, -470, 430), (0, -24, 2), 60),
         ('gate', (-20.0, -540.0, 170.0), (0, -30, 28), 56)]
export_and_render('MendelLibrary', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground=None, after_export=land)
