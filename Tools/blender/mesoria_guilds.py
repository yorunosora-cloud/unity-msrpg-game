"""메조리아 응용 과학 길드 7채. 공통 양식(크림 석재·금 장식·비잔틴 아치, 정문 4m) 위에
각 학문을 건물 형태로 드러낸다.
실행: blender -b -P mesoria_guilds.py -- <FBX 폴더> <미리보기 폴더>"""
import bpy, math, os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector, Matrix

bpy.ops.wm.read_factory_settings(use_empty=True)
SCALE = 1.0              # 정문 4m
F1, F2 = 5.6, 4.6        # 1층·2층 높이
CREAM = mat('Cream', '#E8DCC0'); SAND = mat('SandStone', '#C9B68F'); GOLD = mat('MesoriaGold', '#C8A840', 0.35, 0.7)
DOOR = mat('Door', '#4A2E22'); WOOD = mat('Wood', '#7A5232'); IRON = mat('Iron', '#4D5560', 0.4, 0.7); PAVE = mat('Pave', '#B8AA8C')
def glow(n, c, k=0.6):
    m = mat(n, c, 0.3); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(c); b.inputs['Emission Strength'].default_value = k
    return m

def rbox(name, c, rz, size, material, bevel=0.0, rx=0.0, ry=0.0):
    o = box(name, (0, 0, 0), size, material, bevel) if bevel else box(name, (0, 0, 0), size, material)
    o.location = c; o.rotation_euler = (rx, ry, rz)
    return o

def arch(cx, y, z, w, spring, fill, frame=GOLD, t=0.3, ny=-1, along_x=True):
    """반원 아치창/문. (cx, y)=벽면 중심. along_x가 False면 옆벽(x=y값, 중심 cx는 y좌표)."""
    def P(u, h, d): return (cx + u, y + ny*d, h) if along_x else (y + ny*d, cx + u, h)
    def poly(ww, z0, sp, d0, d1, material):
        pts = [(-ww/2, z0), (ww/2, z0)] + [(ww/2*math.cos(math.pi*i/10), z0 + sp + ww/2*math.sin(math.pi*i/10)) for i in range(11)]
        n = len(pts)
        v = [P(u, h, d0) for u, h in pts] + [P(u, h, d1) for u, h in pts]
        f = [tuple(range(n)), tuple(range(2*n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
        obj('arch', v, f, material)
    poly(w + 2*t, z, spring + 0.02, -0.1, 0.12, frame)
    poly(w, z + 0.02, spring, 0.0, 0.2, fill)

def base(w, d):
    box('plinth', (0, 0, 0.45), (w + 2.0, d + 2.0, 0.9), SAND, 0.1)
    box('yard', (0, -d/2 - 2.6, 0.05), (w + 2.0, 3.6, 0.1), PAVE)

def glass(accent):
    name = accent.name + '_Glass'
    c = tuple(accent.diffuse_color[i]*0.5 + (0.03, 0.05, 0.09)[i] for i in range(3)) + (1.0,)    # 유리: 어둡고 차분하게
    if name not in bpy.data.materials:
        m = bpy.data.materials.new(name); m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = c; b.inputs['Roughness'].default_value = 0.2
        b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = 0.08
        m.diffuse_color = c
    return bpy.data.materials[name]

def extrude_y(name, pts, y0, y1, material):
    """XZ 평면의 다각형(pts=[(x,z)], 반시계)을 y0~y1로 두께를 준다."""
    n = len(pts)
    v = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
    f = [tuple(range(n)), tuple(range(2*n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    return obj(name, v, f, material)

def gear(cx, cz, r, teeth, y0, y1, material, hub=True):
    pts = []
    for i in range(teeth):
        for k, rr in ((0.00, r*0.84), (0.22, r*0.84), (0.34, r), (0.66, r), (0.78, r*0.84)):
            a = 2*math.pi*(i + k)/teeth
            pts.append((cx + rr*math.cos(a), cz + rr*math.sin(a)))
    extrude_y('gear', pts, y0, y1, material)
    if hub:
        circ = lambda rr: [(cx + rr*math.cos(2*math.pi*i/32), cz + rr*math.sin(2*math.pi*i/32)) for i in range(32)]
        extrude_y('hub_ring', circ(r*0.62), y0 - 0.12, y0, GOLD)
        extrude_y('hub_in', circ(r*0.5), y0 - 0.2, y0 - 0.1, IRON)
        for k in range(6):
            a = math.pi*k/3
            tube('spoke', [(cx, y0 - 0.25, cz), (cx + r*0.6*math.cos(a), y0 - 0.25, cz + r*0.6*math.sin(a))], r*0.05, GOLD)
        extrude_y('axle', circ(r*0.13), y0 - 0.4, y0 - 0.2, GOLD)

def wbox(name, cx, y, u, h, d, su, sz, sd, material, ny, along_x, bevel=0.0):
    """벽면 좌표(가로 u, 높이 h, 벽에서 나온 거리 d)로 상자를 놓는다."""
    if along_x: box(name, (cx + u, y + ny*d, h), (su, sd, sz), material, bevel)
    else: box(name, (y + ny*d, cx + u, h), (sd, su, sz), material, bevel)

def window(cx, y, z, w, spring, accent, ny=-1, along_x=True, awning=False, flowers=False):
    """아치창: 금테·창살·이맛돌·창턱, 선택으로 차양과 꽃상자."""
    arch(cx, y, z, w, spring, glass(accent), GOLD, 0.16, ny, along_x)
    q = lambda n, u, h, d, su, sz, sd, m, b=0.0: wbox(n, cx, y, u, h, d, su, sz, sd, m, ny, along_x, b)
    q('mull_v', 0, z + (spring + w/2)/2, 0.22, 0.07, spring + w/2 - 0.1, 0.05, GOLD)
    for h in (z + spring*0.5, z + spring): q('mull_h', 0, h, 0.22, w - 0.04, 0.06, 0.05, GOLD)
    q('keystone', 0, z + spring + w/2 + 0.16, 0.16, 0.3, 0.45, 0.22, SAND, 0.03)
    for u in (-w/2 - 0.16, w/2 + 0.16): q('impost', u, z + spring, 0.14, 0.34, 0.18, 0.26, SAND)
    q('sill', 0, z - 0.1, 0.22, w + 0.6, 0.18, 0.44, SAND, 0.03)
    for u in (-w/2, w/2): q('corbel', u, z - 0.3, 0.14, 0.18, 0.24, 0.26, SAND)
    if awning:
        for k in range(5):
            q('awning', (k - 2)*(w + 0.3)/5, z + spring + w/2 + 0.5 - 0.02, 0.45, (w + 0.3)/5, 0.1, 0.8, accent if k % 2 == 0 else CREAM)
    if flowers:
        q('flowerbox', 0, z - 0.02, 0.5, w, 0.22, 0.25, WOOD)
        for k in range(7):
            u = -w/2 + 0.14 + k*(w - 0.28)/6
            q('bloom', u, z + 0.17, 0.5, 0.14, 0.18, 0.14, accent if k % 2 == 0 else mat('Herb', '#4E8F35'))

def lantern(x, y, z, accent):
    tube('arm', [(x, y, z + 0.75), (x, y - 0.5, z + 0.75)], 0.05, IRON)
    box('lamp', (x, y - 0.5, z + 0.3), (0.36, 0.36, 0.55), glass(accent))
    lathe('lamp_cap', (x, y - 0.5, z + 0.57), [(0.34, 0), (0.04, 0.3)], GOLD, 4, False)
    box('lamp_base', (x, y - 0.5, z - 0.01), (0.28, 0.28, 0.08), GOLD)

def door(y, accent, z=0.9, ny=-1, columns=True):
    """정문: 문 높이 4m. 문짝·징·손잡이·양옆 기둥·등."""
    arch(0, y, z, 2.6, 2.7, DOOR, accent, 0.4, ny)
    box('seam', (0, y + ny*0.24, z + 2.0), (0.08, 0.06, 4.0), GOLD)
    for sx in (-1, 1):
        for h in (0.5, 1.4, 2.3):
            box('panel', (sx*0.66, y + ny*0.22, z + h), (0.9, 0.05, 0.7), WOOD, 0.02)
            for u in (-0.33, 0.33): box('stud', (sx*0.66 + u, y + ny*0.26, z + h + 0.24), (0.08, 0.06, 0.08), GOLD)
        lathe('knob', (sx*0.22, y + ny*0.3, z + 1.85), [(0.02, 0), (0.1, 0.08), (0.02, 0.16)], GOLD, 8)
        if columns:
            x = sx*2.25
            lathe('col_base', (x, y + ny*0.55, z), [(0.42, 0), (0.42, 0.25), (0.3, 0.45)], SAND, 12)
            lathe('col', (x, y + ny*0.55, z + 0.45), [(0.27, 0), (0.22, F1 - 1.0)], CREAM, 12)
            for h in (1.2, F1 - 1.2): lathe('col_ring', (x, y + ny*0.55, z + h), [(0.31, 0), (0.31, 0.12)], accent, 12)
            box('capital', (x, y + ny*0.55, z + F1 - 0.4), (0.8, 0.8, 0.35), GOLD, 0.05)
        lantern(sx*3.0, y, z + 2.6, accent)
    for i in range(4):                       # 기단을 0.18m씩 5번에 오른다
        h = z*(i + 1)/5
        box('step', (0, y + ny*(1.0 + 0.35*(3 - i) + 0.175), h/2), (5.0, 0.36, h), CREAM, 0.02)

def balcony(y, z, accent, deck=None, rail=None, ny=-1, width=5.8):
    """2층 발코니와 발코니 문. z = 2층 바닥."""
    deck = deck or SAND; rail = rail or CREAM
    box('bal_deck', (0, y + ny*0.7, z + 0.05), (width, 1.5, 0.3), deck, 0.04)
    box('bal_trim', (0, y + ny*0.7, z - 0.13), (width - 0.3, 1.3, 0.1), accent)
    for x in (-width/2 + 0.5, -1.2, 1.2, width/2 - 0.5):
        tube('bracket', [(x, y, z - 1.0), (x, y + ny*1.1, z - 0.15)], 0.11, deck)
    n = int(width/0.42)
    for i in range(n + 1):
        lathe('baluster', (-width/2 + 0.1 + i*(width - 0.2)/n, y + ny*1.38, z + 0.2), [(0.09, 0), (0.12, 0.25), (0.05, 0.55), (0.08, 0.75)], rail, 6)
    tube('hand', [(-width/2, y, z + 1.0), (-width/2, y + ny*1.38, z + 1.0), (width/2, y + ny*1.38, z + 1.0), (width/2, y, z + 1.0)], 0.09, GOLD)
    arch(0, y, z + 0.2, 1.8, 2.1, DOOR, accent, 0.25, ny)
    box('bal_seam', (0, y + ny*0.22, z + 1.5), (0.06, 0.05, 2.5), GOLD)

def dentils(cx, cy, z, w, d, material):
    for i in range(int(w/0.55) + 1):
        x = cx - w/2 + i*w/int(w/0.55)
        for sy in (-1, 1): box('dentil', (x, cy + sy*d/2, z), (0.26, 0.34, 0.24), material)
    for i in range(int(d/0.55) + 1):
        y = cy - d/2 + i*d/int(d/0.55)
        for sx in (-1, 1): box('dentil', (cx + sx*w/2, y, z), (0.34, 0.26, 0.24), material)

def parapet(cx, cy, z, w, d, accent):
    for i in range(int(w/0.9) + 1):
        x = cx - w/2 + i*w/int(w/0.9)
        for sy in (-1, 1): box('par_post', (x, cy + sy*d/2, z + 0.4), (0.24, 0.24, 0.8), CREAM)
    for i in range(int(d/0.9) + 1):
        y = cy - d/2 + i*d/int(d/0.9)
        for sx in (-1, 1): box('par_post', (cx + sx*w/2, y, z + 0.4), (0.24, 0.24, 0.8), CREAM)
    for sy in (-1, 1): box('par_rail', (cx, cy + sy*d/2, z + 0.88), (w + 0.4, 0.36, 0.18), GOLD)
    for sx in (-1, 1): box('par_rail', (cx + sx*w/2, cy, z + 0.88), (0.36, d + 0.4, 0.18), GOLD)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = (cx + sx*w/2, cy + sy*d/2, z)
            box('pier', (p[0], p[1], z + 0.65), (0.7, 0.7, 1.3), SAND, 0.06)
            lathe('finial', (p[0], p[1], z + 1.3), [(0.26, 0), (0.36, 0.3), (0.12, 0.55), (0.02, 1.2)], accent, 8)

def block(cx, cy, z, w, d, h, wall, accent, windows=4, sides=True, columns=True, bal=True):
    """2층 몸체(h는 쓰지 않고 F1+F2)."""
    H = F1 + F2
    box('wall', (cx, cy, z + H/2), (w, d, H), wall, 0.08)
    front = cy - d/2
    for k in range(1, 6):                    # 1층 돌 줄눈
        box('rustic', (cx, cy, z + k*0.9), (w + 0.12, d + 0.12, 0.07), SAND)
    box('skirt', (cx, cy, z + 0.3), (w + 0.4, d + 0.4, 0.6), SAND, 0.08)
    box('string', (cx, cy, z + F1 - 0.05), (w + 0.55, d + 0.55, 0.34), SAND, 0.05)
    box('string_accent', (cx, cy, z + F1 + 0.2), (w + 0.3, d + 0.3, 0.16), accent)
    dentils(cx, cy, z + F1 - 0.33, w + 0.2, d + 0.2, CREAM)
    box('frieze', (cx, cy, z + H - 0.45), (w + 0.2, d + 0.2, 0.3), accent)
    dentils(cx, cy, z + H - 0.12, w + 0.25, d + 0.25, SAND)
    box('cornice', (cx, cy, z + H + 0.18), (w + 0.9, d + 0.9, 0.36), CREAM, 0.08)
    box('cornice_gold', (cx, cy, z + H + 0.42), (w + 1.0, d + 1.0, 0.12), GOLD)
    box('roof_tile', (cx, cy, z + H + 0.51), (w - 0.2, d - 0.2, 0.08), mat('RoofTile', '#9C6B4F'))
    parapet(cx, cy, z + H + 0.48, w + 0.4, d + 0.4, accent)
    for sx in (-1, 1):
        for sy in (-1, 1):                   # 모서리 돌(키스톤 쌓기)
            for k in range(int(H/0.62)):
                L = 0.9 if k % 2 == 0 else 0.6
                box('quoin', (cx + sx*(w/2 - L/2 + 0.08), cy + sy*(d/2 - 0.3 + 0.08), z + 0.31 + k*0.62), (L, 0.6, 0.54), SAND, 0.04)
    n = max(windows, 4)
    for i in range(n):
        x = cx - w/2 + w*(i + 0.5)/n
        if abs(x) >= 3.9: window(x, front, z + 1.6, 1.35, 1.7, accent, awning=True)
        if not bal or abs(x) >= 3.3: window(x, front, z + F1 + 1.15, 1.25, 1.75, accent, flowers=True)
        window(x, cy + d/2, z + 1.6, 1.3, 1.7, accent, 1)
        window(x, cy + d/2, z + F1 + 1.15, 1.2, 1.75, accent, 1)
    if sides:
        m = max(2, int(d/3.6))
        for j in range(m):
            y = cy - d/2 + d*(j + 0.5)/m
            for sx in (-1, 1):
                window(y, cx + sx*w/2, z + 1.6, 1.3, 1.7, accent, sx, False)
                window(y, cx + sx*w/2, z + F1 + 1.15, 1.2, 1.75, accent, sx, False, flowers=True)
    if bal: balcony(front, z + F1, accent)

def snap(): return set(bpy.context.scene.collection.all_objects)
def lift(before, dz):
    for o in snap() - before: o.location.z += dz

def pyramid_roof(cx, cy, z, w, d, h, material, overhang=0.5):
    hw, hd = w/2 + overhang, d/2 + overhang
    obj('roof', [(cx - hw, cy - hd, z), (cx + hw, cy - hd, z), (cx + hw, cy + hd, z), (cx - hw, cy + hd, z), (cx, cy, z + h)],
        [(0, 3, 2, 1), (0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], material)

# ── 1. 암호 길드: 탑 전체가 자물쇠 ──
def cryptos():
    A = glow('CryptoViolet', '#AA00FF', 1.0); BODY = mat('CryptoStone', '#3E3552')
    base(14, 11)
    block(0, 0, 0.9, 17, 12, 0, CREAM, A, 5)
    door(-6.0, A)
    roof = snap()
    box('lock_body', (0, 0, 12.6), (10.0, 7.0, 10.0), BODY, 1.0)
    for s in (-1, 1):
        box('lock_edge', (0, s*3.56, 8.1), (8.6, 0.12, 0.3), A); box('lock_edge', (0, s*3.56, 17.1), (8.6, 0.12, 0.3), A)
    # 열쇠 구멍(창)
    circ = [(1.3*math.cos(2*math.pi*i/24), 13.8 + 1.3*math.sin(2*math.pi*i/24)) for i in range(24)]
    extrude_y('keyhole_top', circ, -3.68, -3.5, A)
    extrude_y('keyhole_stem', [(-0.95, 10.0), (0.95, 10.0), (0.45, 13.0), (-0.45, 13.0)], -3.69, -3.5, A)
    # 걸쇠(U자 고리)
    pts = [(-3.2, 0, 17.4)] + [(-3.2*math.cos(math.pi*i/16), 0, 20.2 + 3.2*math.sin(math.pi*i/16)) for i in range(17)] + [(3.2, 0, 17.4)]
    tube('shackle', pts, 0.95, GOLD, 10)
    for i in range(10):                       # 암호 고리(돌려 맞추는 숫자륜)
        x = -5.4 + 1.2*i
        lathe('dial', (x, -6.1, 6.1), [(0.3, 0), (0.3, 0.55)], A if i % 3 == 0 else IRON, 10, False)
    lift(roof, 4.2)

# ── 2. 의료 길드: 이중나선 기둥과 약초원 ──
def medica():
    A = mat('MedicaGreen', '#3DC427', 0.6); LEAF = mat('Herb', '#4E8F35'); SOIL = mat('Soil', '#6B4A30'); BLOOM = mat('Bloom', '#E9879F')
    base(16, 11)
    block(0, 1.0, 0.9, 18, 11, 0, CREAM, A, 5, columns=False)
    door(-4.5, A, columns=False)
    roof = snap()
    lathe('drum', (0, 1.0, 8.2), [(4.6, 0), (4.6, 2.4)], CREAM, 24)
    lathe('dome', (0, 1.0, 10.6), [(5.0, 0), (4.7, 1.8), (3.6, 3.4), (1.8, 4.4), (0.2, 4.8)], A, 24)
    lathe('lantern', (0, 1.0, 15.2), [(0.9, 0), (0.9, 1.2), (1.2, 1.4), (0.1, 2.6)], GOLD, 8, False)
    for i in range(8):
        a = math.pi/4*i + math.pi/8
        arch_y = 1.0 + 4.62*math.sin(a)
        rbox('drum_win', (4.62*math.cos(a), arch_y, 9.3), a, (0.15, 1.0, 1.4), glass(A))
        rbox('drum_col', (4.75*math.cos(a + 0.39), 1.0 + 4.75*math.sin(a + 0.39), 9.4), a + 0.39, (0.35, 0.35, 2.4), GOLD)
    lift(roof, 3.2)
    for cx in (-2.3, 2.3):                    # 정문 양옆 이중나선 기둥(발코니를 받친다)
        lathe('helix_base', (cx, -5.3, 0.9), [(0.75, 0), (0.6, 0.35)], SAND, 12)
        for phase, material in ((0, GOLD), (math.pi, A)):
            tube('strand', [(cx + 0.6*math.cos(phase + 6*math.pi*i/48), -5.3 + 0.6*math.sin(phase + 6*math.pi*i/48), 1.2 + 4.8*i/48) for i in range(49)], 0.17, material)
        for i in range(1, 16):
            t = 6*math.pi*(i*3)/48; z = 1.2 + 4.8*(i*3)/48
            tube('rung', [(cx + 0.6*math.cos(t), -5.3 + 0.6*math.sin(t), z), (cx - 0.6*math.cos(t), -5.3 - 0.6*math.sin(t), z)], 0.06, CREAM)
        lathe('helix_cap', (cx, -5.3, 5.8), [(0.6, 0), (0.85, 0.35), (0.85, 0.6)], SAND, 12)
    for sx in (-1, 1):                        # 약초원
        for j in range(3):
            y = -6.7 - 1.0*j
            box('bed', (sx*6.0, y, 0.35), (5.0, 0.75, 0.5), WOOD, 0.05)
            box('soil', (sx*6.0, y, 0.62), (4.7, 0.5, 0.1), SOIL)
            for k in range(9):
                x = sx*6.0 - 2.1 + 0.52*k
                lathe('herb', (x, y, 0.65), [(0.05, 0), (0.26, 0.22), (0.18, 0.45), (0.03, 0.6)], BLOOM if (k + j) % 4 == 0 else LEAF, 6, False)

# ── 3. 연금·촉매 길드: 지붕이 거대한 증류기 ──
def alchemi():
    A = glow('AlchemiScarlet', '#FF1744', 0.5); BRICK = mat('Brick', '#8E4A3A'); COPPER = mat('Copper', '#C97A45', 0.3, 0.85)
    base(17, 11)
    block(-1.5, 0, 0.9, 15, 12, 0, BRICK, A, 5)
    door(-6.0, A)
    roof = snap()
    lathe('furnace', (-3.0, 0, 8.2), [(4.4, 0), (3.8, 1.6), (2.8, 2.2)], SAND, 8, False)
    lathe('flame_ring', (-3.0, 0, 10.4), [(2.9, 0), (2.9, 0.5)], A, 16, False)
    lathe('flask', (-3.0, 0, 10.8), [(2.4, 0), (4.3, 1.7), (4.6, 3.6), (3.9, 5.6), (2.0, 7.0), (1.1, 8.2), (0.9, 9.6)], COPPER, 24)
    lathe('flask_band', (-3.0, 0, 14.2), [(4.7, 0), (4.7, 0.45)], GOLD, 24, False)
    # 증류관: 플라스크 목에서 받는 그릇까지 휘어 내려간다
    pts = [(-3.0, 0, 20.2), (-2.0, 0, 21.4), (0.2, 0, 21.2), (2.6, 0, 19.6), (6.0, 0, 16.8), (8.6, 0, 13.4)]
    tube('neck', pts, 0.75, COPPER, 10)
    lathe('tower_band', (8.6, 0, 8.9), [(2.4, 0), (2.4, 0.4)], GOLD, 8, False)
    lathe('receiver', (8.6, 0, 9.3), [(1.0, 0), (2.6, 1.2), (2.6, 2.6), (1.0, 3.8), (0.7, 4.4)], glass(A), 16)
    lathe('chimney', (-7.2, 3.6, 8.0), [(0.8, 0), (0.65, 8.0), (0.9, 8.2), (0.9, 8.8)], BRICK, 8, False)
    lift(roof, 3.2)
    lathe('tower', (8.6, 0, 0.9), [(2.3, 0), (2.0, 11.2)], CREAM, 8, False)    # 증류액을 받는 탑
    for h in (0.9, F1 + 0.8): lathe('tower_ring', (8.6, 0, h), [(2.55, 0), (2.55, 0.4)], SAND, 8, False)
    for h in (2.3, F1 + 2.0): window(8.6, -2.05, h, 1.0, 1.6, A)

# ── 4. 기계·역학 길드: 맞물린 톱니바퀴 공방 ──
def mechanos():
    A = mat('MechanosBlue', '#2B7FFF', 0.45, 0.4)
    base(18, 11)
    block(0, 0, 0.9, 19, 12, 0, CREAM, A, 5, sides=False)
    door(-6.0, A)
    roof = snap()
    gear(0, 13.2, 6.0, 16, -2.0, 0.2, A)             # 지붕 위 큰 톱니(건물의 상부 구조)
    a = math.radians(33)
    gear(6.0 + 3.4*math.cos(a) - 0.5, 13.2 - 1.3, 3.4, 9, -1.6, -0.2, IRON)
    gear(-7.6, 11.0, 2.9, 8, -1.4, 0.0, IRON)
    for x in (-7.6, 0, 7.3):
        box('bearing', (x, 0.5, 10.3), (1.0, 1.4, 4.0 if x == 0 else 2.2), SAND, 0.1)
    box('roof_slab', (0, 2.4, 9.6), (17.0, 5.6, 1.0), A, 0.15)
    lift(roof, 2.9)
    for sx in (-1, 1):                               # 옆벽 톱니
        for i, (y, r) in enumerate(((-2.0, 2.4), (2.4, 1.8))):
            before = set(bpy.context.scene.collection.all_objects)
            gear(0, 0, r, 10, -0.5, 0.0, IRON)
            T = Matrix.Translation((sx*9.65, y, 6.4 - i*1.6)) @ Matrix.Rotation(sx*math.pi/2, 4, 'Z')
            for o in set(bpy.context.scene.collection.all_objects) - before:
                if o.type == 'MESH': o.data.transform(T @ o.matrix_world); o.matrix_world = Matrix.Identity(4)
                else:
                    for s in o.data.splines:
                        for p in s.points: p.co = T @ p.co
    lathe('pipe', (6.8, 3.6, 11.3), [(0.7, 0), (0.7, 7.0), (1.0, 7.2), (1.0, 7.8)], IRON, 10, False)

# ── 5. 지구 탐험 길드: 지층으로 쌓은 건물 + 전망탑 ──
def terra():
    A = mat('TerraCotta', '#C45C20', 0.7)
    strata = [mat('Strata%d' % i, c) for i, c in enumerate(('#8A5A3C', '#C45C20', '#D89A5B', '#E8CFA0'))]
    base(16, 12)
    w, d, z = 16.0, 12.0, 0.9
    for i in range(15):                              # 층층이 쌓인 지층 벽
        dx = 0.25*math.sin(i*2.1); h = 0.7
        box('layer', (dx, 0, z + h/2), (w - (i % 3)*0.2, d - ((i + 1) % 3)*0.2, h), strata[(i*3 + i//4) % 4], 0.12)
        z += h
    door(-6.15, A)
    for x in (-5.6, 5.6):
        window(x, -6.05, 2.5, 1.5, 1.7, A, awning=True)
        window(x, -6.05, 0.9 + F1 + 1.15, 1.3, 1.7, A, flowers=True)
    for y in (-2.8, 2.8):
        for sx in (-1, 1):
            window(y, sx*8.05, 2.5, 1.3, 1.6, A, sx, False)
            window(y, sx*8.05, 0.9 + F1 + 1.15, 1.2, 1.6, A, sx, False)
    for x in (-4.5, 0, 4.5):
        window(x, 6.05, 2.5, 1.3, 1.6, A, 1); window(x, 6.05, 0.9 + F1 + 1.15, 1.2, 1.6, A, 1)
    balcony(-6.1, 0.9 + F1, A, WOOD, WOOD, width=6.4)
    for k in range(3):
        ww, dd = 15.0 - 4.2*k, 11.0 - 3.0*k
        box('terrace', (0, 0.6*k, z + 0.9*k + 0.45), (ww, dd, 0.9), strata[(k + 2) % 4], 0.15)
    for x in (-7.2, 7.2):                            # 목조 발코니 기둥
        for y in (-5.6, 5.6): lathe('post', (x, y, z), [(0.25, 0), (0.25, 1.6)], WOOD, 8)
    tube('rail', [(-7.2, -5.6, z + 1.5), (7.2, -5.6, z + 1.5)], 0.12, WOOD)
    for sx in (-1, 1):                               # 탐험 전망탑(목조)
        for sy in (-1, 1):
            tube('leg', [(4.6 + sx*2.0, 2.0 + sy*2.0, z), (4.6 + sx*1.3, 2.0 + sy*1.3, z + 9.0)], 0.22, WOOD)
    for k in (3.0, 6.0):
        for s in (-1, 1):
            r = 2.0 - 0.7*k/9.0
            tube('brace', [(4.6 - r, 2.0 + s*r, z + k), (4.6 + r, 2.0 + s*r, z + k)], 0.12, WOOD)
            tube('brace', [(4.6 + s*r, 2.0 - r, z + k), (4.6 + s*r, 2.0 + r, z + k)], 0.12, WOOD)
    box('deck', (4.6, 2.0, z + 9.1), (4.2, 4.2, 0.35), WOOD)
    for sx in (-1, 1):
        for sy in (-1, 1): lathe('deck_post', (4.6 + sx*1.8, 2.0 + sy*1.8, z + 9.2), [(0.14, 0), (0.14, 2.2)], WOOD, 6)
    pyramid_roof(4.6, 2.0, z + 11.4, 4.0, 4.0, 2.6, A, 0.6)
    tube('scope', [(3.4, 0.9, z + 10.0), (1.9, -0.6, z + 10.7)], 0.28, GOLD, 10)

# ── 6. 수리·계산 길드: 시에르핀스키 사면체 지붕 ──
def computa():
    A = mat('ComputaLime', '#C8D200', 0.45, 0.2)
    base(15, 15)
    block(0, 0, 0.9, 16, 15, 0, CREAM, A, 5)
    door(-7.5, A)
    roof = snap()
    def tetra(p, s):
        x, y, z = p; h = s*math.sqrt(2/3); r = s/math.sqrt(3)
        v = [(x + r*math.cos(a), y + r*math.sin(a), z) for a in (-math.pi/2, math.pi/6, 5*math.pi/6)] + [(x, y, z + h)]
        obj('tetra', v, [(0, 2, 1), (0, 1, 3), (1, 2, 3), (2, 0, 3)], A)
        for i, j in ((0, 3), (1, 3), (2, 3), (0, 1)):
            tube('edge', [v[i], v[j]], 0.07, GOLD, 4)
    def sierpinski(p, s, level):
        if level == 0: return tetra(p, s)
        x, y, z = p; half = s/2; r = half/math.sqrt(3)
        for a in (-math.pi/2, math.pi/6, 5*math.pi/6):
            sierpinski((x + r*math.cos(a), y + r*math.sin(a), z), half, level - 1)
        sierpinski((x, y, z + half*math.sqrt(2/3)), half, level - 1)
    box('roof_floor', (0, 0, 7.35), (15.0, 15.0, 0.5), SAND)
    sierpinski((0, 1.0, 7.6), 15.0, 3)
    lift(roof, 4.2)
    for sx in (-1, 1):                               # 모서리의 피보나치 탑(1,1,2,3,5 비율)
        z = 0.9
        for k, s in enumerate((3.6, 2.4, 1.6, 1.0, 0.8)):
            h = s*1.6
            box('fib', (sx*9.4, -7.9, z + h/2), (s, s, h), A if k % 2 else CREAM, 0.05)
            box('fib_cap', (sx*9.4, -7.9, z + h + 0.08), (s + 0.3, s + 0.3, 0.16), GOLD)
            z += h + 0.16

# ── 7. 생태 복원 길드: 유리 온실과 옥상 정원 ──
def ecolore():
    A = mat('EcoGreen', '#4FA83D', 0.7); TC = mat('TerraCotta', '#C45C20', 0.7); LEAF = mat('Herb', '#4E8F35'); LEAF2 = mat('Leaf2', '#7CB342')
    GL = glow('GreenGlass', '#9FDCC0', 0.15)
    base(17, 12)
    block(0, 0, 0.9, 18, 12, 0, CREAM, TC, 5)
    door(-6.0, A)
    roof = snap()
    def vault(cx, z, r, length, n=14):               # 둥근 유리 온실 지붕
        pts = [(cx + r*math.cos(math.pi*i/n), z + r*math.sin(math.pi*i/n)) for i in range(n + 1)]
        extrude_y('vault', pts, -length/2, length/2, GL)
        for y in [-length/2 - 0.06 + i*(length + 0.12)/5 for i in range(6)]:
            tube('rib', [(px, y, pz) for px, pz in pts], 0.14, WOOD)
        for i in (n//4, n//2, 3*n//4):
            tube('long', [(pts[i][0], -length/2, pts[i][1]), (pts[i][0], length/2, pts[i][1])], 0.09, WOOD)
    vault(0, 6.2, 5.2, 11.0)
    vault(-6.4, 6.2, 2.2, 9.0, 10); vault(6.4, 6.2, 2.2, 9.0, 10)
    lathe('trunk', (0, 0, 9.0), [(1.0, 0), (0.6, 5.0), (0.35, 7.0)], WOOD, 8)     # 지붕을 뚫고 자란 큰 나무
    for i, (dx, dy, dz, r) in enumerate(((0, 0, 17.0, 3.6), (-2.6, 0.5, 15.2, 2.4), (2.7, -0.4, 15.6, 2.6), (0.4, 1.8, 14.8, 2.2), (-0.6, -2.0, 15.4, 2.0))):
        lathe('crown', (dx, dy, dz - r), [(0.2, 0), (r*0.85, r*0.45), (r, r), (r*0.75, r*1.6), (0.2, r*1.95)], A if i % 2 == 0 else LEAF2, 10, False)
    lift(roof, 5.2)
    for x in (-8.8, 8.8, -3.7, 3.7):                 # 벽을 타는 덩굴
        sy = -6.2
        pts = [(x + 0.35*math.sin(i*0.9), sy, 0.9 + i*0.22) for i in range(44)]
        tube('vine', pts, 0.07, LEAF)
        for i, p in enumerate(pts[::2]):
            lathe('leaf', (p[0] + (0.25 if i % 2 else -0.25), p[1] - 0.05, p[2]), [(0.03, 0), (0.26, 0.15), (0.16, 0.36), (0.02, 0.5)], LEAF2 if i % 3 else LEAF, 6, False)
    for k in range(26):                              # 지붕 가장자리 정원
        x = -8.2 + 0.66*k
        lathe('bush', (x, -5.6, 6.3), [(0.1, 0), (0.45, 0.3), (0.3, 0.75), (0.05, 0.95)], LEAF if k % 3 else A, 7, False)

GUILDS = [('CryptosGuild', cryptos), ('MedicaGuild', medica), ('AlchemiGuild', alchemi), ('MechanosGuild', mechanos),
          ('TerraGuild', terra), ('ComputaGuild', computa), ('EcoloreGuild', ecolore)]

args = sys.argv[sys.argv.index('--')+1:]
out, shots = args[0], args[1]
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
models = []
for name, build in GUILDS:
    before = set(sc.collection.all_objects)
    build()
    made = [o for o in sc.collection.all_objects if o not in before]
    bpy.ops.object.select_all(action='DESELECT')
    for o in made: o.select_set(True)
    bpy.context.view_layer.objects.active = next(o for o in made if o.type == 'MESH')
    bpy.ops.object.convert(target='MESH')
    bpy.ops.object.join()
    m = bpy.context.view_layer.objects.active; m.name = name
    sc.cursor.location = (0, 0, 0); bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    m.scale = (SCALE, SCALE, SCALE); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    m.data.calc_loop_triangles()
    print('GUILD', name, len(m.data.loop_triangles), tuple(round(d, 1) for d in m.dimensions))
    bpy.ops.export_scene.fbx(filepath=os.path.join(out, name + '.fbx'), use_selection=True, apply_scale_options='FBX_SCALE_ALL',
                             axis_forward='-Z', axis_up='Y', bake_space_transform=True, mesh_smooth_type='FACE')
    m.location.x = 1000 + 100*len(models)          # 다음 건물과 겹치지 않게 잠시 치운다
    models.append(m)

# 미리보기: 앞줄 4채, 뒷줄 3채
for i, m in enumerate(models):
    m.location = ((i - 1.5)*25*SCALE, -12*SCALE, 0) if i < 4 else ((i - 5)*27*SCALE, 24*SCALE, 0)
for m in models:                               # 크기 가늠용 2m 사람(미리보기에만)
    lathe('man', (m.location.x + 3.5, m.location.y - 11.0, 0), [(0.15, 0), (0.45, 0.3), (0.45, 1.6), (0.15, 2.0)], mat('Man', '#E62A1A'), 12)
export_and_render('MesoriaGuilds', os.path.join(shots, 'lineup.fbx'), shots, [
    ('quarter', (90, -130, 74), (-2, 2, 8)),
    ('close', (12, -62, 9), (-1, -8, 9))], lens=62, ground='#8B9A70')
