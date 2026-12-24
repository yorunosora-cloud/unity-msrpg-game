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

# ═════ 추가 부품 ═════
def poly_z(name, pts, z0, z1, material, top_pts=None):
    """위에서 본 다각형(pts, 반시계)을 z0~z1로 세운다. top_pts를 주면 위로 좁아진다."""
    t = top_pts or pts; n = len(pts)
    v = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in t]
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2*n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return obj(name, v, f, material)

def rrect(cx, cy, w, d, r, seg=5):
    """모서리가 둥근 사각형."""
    pts = []
    for sx, sy, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        ox, oy = cx + sx*(w/2 - r), cy + sy*(d/2 - r)
        for i in range(seg + 1):
            a = math.radians(a0 + 90*i/seg)
            pts.append((ox + r*math.cos(a), oy + r*math.sin(a)))
    return pts

def hip(cx, cy, z, w, d, h, material, over=0.7, trim=None):
    """우진각 지붕: 긴 쪽을 따라 용마루."""
    trim = trim or GOLD
    hw, hd = w/2 + over, d/2 + over
    rx, ry = (max(0.01, hw - hd), 0.01) if hw >= hd else (0.01, max(0.01, hd - hw))
    v = [(cx - hw, cy - hd, z), (cx + hw, cy - hd, z), (cx + hw, cy + hd, z), (cx - hw, cy + hd, z),
         (cx - rx, cy - ry, z + h), (cx + rx, cy - ry, z + h), (cx + rx, cy + ry, z + h), (cx - rx, cy + ry, z + h)]
    obj('hip', v, [(0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], material)
    for a, b in ((0, 4), (1, 5), (2, 6), (3, 7), (4, 5), (5, 6), (6, 7), (7, 4)): tube('hipline', [v[a], v[b]], 0.12, trim, 5)
    tube('eaves', [v[0], v[1], v[2], v[3], v[0]], 0.1, trim, 5)

def parts_move(before, T):
    """before 이후에 만든 것들을 행렬 T로 옮긴다."""
    for o in snap() - before:
        o.matrix_world = T @ Matrix.LocRotScale(o.location, o.rotation_euler, o.scale)

def pointed_pts(w, z, spring, n=7):
    pts = [(-w/2, z), (w/2, z)]
    for i in range(n + 1):                    # 오른쪽 호(중심은 왼쪽 끝)
        a = math.radians(60*i/n); pts.append((-w/2 + w*math.cos(a), z + spring + w*math.sin(a)))
    for i in range(1, n + 1):
        a = math.radians(120 + 60*i/n); pts.append((w/2 + w*math.cos(a), z + spring + w*math.sin(a)))
    return pts

def pointed(cx, y, z, w, spring, fill, frame, t=0.25, tracery=True):
    def shift(p): return [(x + cx, h) for x, h in p]
    extrude_y('pframe', shift(pointed_pts(w + 2*t, z, spring + t*0.3)), y - 0.14, y + 0.1, frame)
    extrude_y('pfill', shift(pointed_pts(w, z + 0.02, spring)), y - 0.2, y, fill)
    if tracery:
        tube('tr_v', [(cx, y - 0.23, z), (cx, y - 0.23, z + spring + w*0.55)], 0.05, frame, 4)
        for h in (spring*0.5, spring): tube('tr_h', [(cx - w/2, y - 0.23, z + h), (cx + w/2, y - 0.23, z + h)], 0.05, frame, 4)

def ring_pts(cx, z, r, y, n=32, a0=0.0, a1=2*math.pi):
    return [(cx + r*math.cos(a0 + (a1 - a0)*i/n), y, z + r*math.sin(a0 + (a1 - a0)*i/n)) for i in range(n + 1)]

def disc_y(name, cx, z, r, y0, y1, material, n=32):
    extrude_y(name, [(cx + r*math.cos(2*math.pi*i/n), z + r*math.sin(2*math.pi*i/n)) for i in range(n)], y0, y1, material)

def bush(x, y, z, r, material):
    lathe('bush', (x, y, z), [(r*0.25, 0), (r, r*0.55), (r*0.7, r*1.25), (r*0.1, r*1.6)], material, 7, False)

def steps_front(y, z=0.9, w=6.0):
    for i in range(4):
        h = z*(i + 1)/5
        box('step', (0, y - (0.35*(3 - i) + 0.175), h/2), (w, 0.36, h), CREAM, 0.02)

# ═════ 1. 암호 길드: 겹겹이 돌려 맞추는 암호 원판 탑 + 금고문 ═════
def cryptos():
    A = glow('CryptoViolet', '#AA00FF', 1.2); DK = mat('CipherStone', '#4A4260'); DK2 = mat('CipherStone2', '#635A7C'); SLATE = mat('CipherSlate', '#2C2838')
    base(22, 13)
    for sx in (-1, 1):                               # 좌우 금고 날개
        cx = sx*7.6
        box('wing', (cx, 0.5, 5.7), (6.2, 10.0, 9.6), DK, 0.15)
        for k in range(3): box('wing_band', (cx, 0.5, 0.9 + 3.2*k + 0.15), (6.6, 10.4, 0.3), DK2, 0.05)
        box('wing_cap', (cx, 0.5, 10.7), (6.9, 10.7, 0.45), DK2, 0.1)
        bits = ['01001101', '01010011', '01010010'] if sx < 0 else ['01010000', '01000111', '00101011']
        for r, row in enumerate(bits):               # 창이 곧 이진 부호(글자의 비트)
            for c, b in enumerate(row):
                x = cx - 2.45 + 0.7*c; z = 8.0 - 2.7*r
                box('slit_frame', (x, -4.54, z), (0.46, 0.14, 1.7), SLATE)
                box('slit', (x, -4.6, z), (0.26, 0.1, 1.45 if b == '1' else 0.3), A)
        for i in range(8):
            y = -3.9 + 8.8*i/7
            box('merlon', (cx + sx*3.2, y, 11.35), (0.5, 0.65, 0.9), DK2)
        for i in range(6): box('merlon_f', (cx - 2.8 + 5.6*i/5, -4.6, 11.35), (0.6, 0.5, 0.9), DK2)
        for y in (-4.5, 5.5):                        # 모서리 열쇠 첨탑
            x = cx + sx*3.0
            lathe('turret', (x, y, 0.9), [(0.95, 0), (0.85, 11.4), (1.15, 11.8), (1.15, 12.6)], DK2, 8, False)
            lathe('turret_ring', (x, y, 9.4), [(1.0, 0), (1.0, 0.25)], A, 8, False)
            lathe('turret_cone', (x, y, 13.5), [(1.25, 0), (0.05, 3.2)], SLATE, 8, False)
    # 중앙 원판 탑: 어긋나게 돌아간 글자 고리 다섯 겹
    lathe('core', (0, 0, 0.9), [(4.4, 0), (4.4, 15.2)], SLATE, 40)
    letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    for k in range(5):
        z = 6.4 + 2.15*k; r = 5.5 - 0.12*k
        lathe('rotor', (0, 0, z), [(r - 0.2, 0), (r, 0.2), (r, 1.55), (r - 0.2, 1.75)], DK if k % 2 else DK2, 52, False)
        lathe('rotor_line', (0, 0, z + 1.82), [(r - 0.5, 0), (r - 0.5, 0.22)], A, 52, False)
        for i in range(26):
            a = -math.pi/2 + 2*math.pi*(i + 0.31*k)/26
            cu = bpy.data.curves.new('g', 'FONT'); cu.body = letters[(i + 7*k) % 26]; cu.size = 0.95; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = 2; cu.extrude = 0.05
            cu.materials.append(A if (i + 7*k) % 26 == 10 else GOLD)
            o = bpy.data.objects.new('g', cu); bpy.context.collection.objects.link(o)
            o.location = ((r + 0.07)*math.cos(a), (r + 0.07)*math.sin(a), z + 0.87); o.rotation_euler = (math.pi/2, 0, a + math.pi/2)
    lathe('crown', (0, 0, 17.2), [(5.6, 0), (5.6, 0.5), (4.4, 0.9)], DK2, 52, False)
    lathe('cone', (0, 0, 18.1), [(4.8, 0), (2.6, 3.0), (0.9, 5.2), (0.08, 7.6)], SLATE, 16, False)
    for i in range(8):
        a = math.pi*i/4
        tube('cone_rib', [(4.8*math.cos(a), 4.8*math.sin(a), 18.1), (2.6*math.cos(a), 2.6*math.sin(a), 21.1), (0.9*math.cos(a), 0.9*math.sin(a), 23.3), (0, 0, 25.6)], 0.09, A, 4)
    # 원형 금고문(지름 4m)
    box('portal', (0, -5.3, 3.4), (6.6, 1.9, 5.2), DK2, 0.25)
    box('portal_cap', (0, -5.3, 6.15), (7.2, 2.3, 0.4), DK, 0.1)
    z = 2.95
    disc_y('vault_ring', 0, z, 2.35, -6.42, -6.2, GOLD)
    disc_y('vault_gap', 0, z, 2.12, -6.46, -6.3, A)
    disc_y('vault_door', 0, z, 2.0, -6.62, -6.3, mat('VaultSteel', '#8D93A6', 0.3, 0.85))
    tube('vault_inner', ring_pts(0, z, 1.45, -6.66), 0.09, GOLD)
    for i in range(12):
        a = math.pi*i/6
        disc_y('bolt', 1.73*math.cos(a), z + 1.73*math.sin(a), 0.13, -6.74, -6.6, GOLD, 8)
    for i in range(3):
        a = math.pi*i/3 + 0.3
        tube('wheel', [(-0.95*math.cos(a), -6.86, z - 0.95*math.sin(a)), (0.95*math.cos(a), -6.86, z + 0.95*math.sin(a))], 0.09, GOLD)
    tube('wheel_rim', ring_pts(0, z, 0.95, -6.86), 0.1, GOLD)
    disc_y('hub', 0, z, 0.3, -7.0, -6.6, GOLD, 12)
    steps_front(-6.5, 0.9, 5.6)

# ═════ 2. 의료 길드: 약초 정원을 감싼 ㄷ자 병원 + 이중나선 계단 ═════
def medica():
    A = mat('MedicaGreen', '#3DC427', 0.6); TILE = mat('MedicaTile', '#2F7D55', 0.5); LEAF = mat('Herb', '#4E8F35'); BLOOM = mat('Bloom', '#E9879F'); GL = glow('MedicaGlass', '#BFEBDD', 0.2)
    box('plinth', (0, 1.0, 0.45), (26.0, 18.0, 0.9), SAND, 0.1)
    def house(cx, cy, w, d, front=True):
        H = F1 + F2
        box('wall', (cx, cy, 0.9 + H/2), (w, d, H), CREAM, 0.1)
        box('skirt', (cx, cy, 1.2), (w + 0.4, d + 0.4, 0.6), SAND, 0.08)
        box('string', (cx, cy, 0.9 + F1), (w + 0.5, d + 0.5, 0.3), SAND, 0.05)
        dentils(cx, cy, 0.9 + H - 0.15, w + 0.2, d + 0.2, SAND)
        box('eave', (cx, cy, 0.9 + H + 0.12), (w + 0.9, d + 0.9, 0.3), WOOD, 0.05)
    for sx in (-1, 1):                               # 앞으로 뻗은 두 병동
        cx = sx*8.8
        house(cx, -0.5, 6.4, 13.0)
        hip(cx, -0.5, 11.35, 6.4, 13.0, 4.2, TILE, 0.9)
        for x in (cx - 1.5, cx + 1.5):
            window(x, -7.0, 2.5, 1.3, 1.9, A)
            window(x, -7.0, 0.9 + F1 + 1.1, 1.25, 1.8, A, flowers=True)
        for y in (-4.6, -1.2, 2.2):                  # 안뜰 쪽 회랑 아치와 2층 창
            side = -sx
            arch(y, cx + side*3.22, 0.9, 2.3, 2.9, mat('Shade', '#6E6250'), CREAM, 0.25, side, False)
            for h in (2.5, 0.9 + F1 + 1.1): window(y, cx + sx*3.2, h, 1.2, 1.8, A, sx, False)
            window(y, cx + side*3.2, 0.9 + F1 + 1.1, 1.2, 1.8, A, side, False, flowers=True)
        for y in (-6.3, -2.9, 0.5, 3.9):
            lathe('cloister_col', (cx - sx*3.7, y, 0.9), [(0.3, 0), (0.22, 0.3), (0.2, F1 - 0.9), (0.36, F1 - 0.55)], CREAM, 10)
        hip(cx - sx*3.6, -1.2, 0.9 + F1 - 0.4, 1.4, 10.6, 0.8, TILE, 0.3)
    house(0, 6.5, 12.0, 7.0)                         # 안쪽 본관
    hip(0, 6.5, 11.35, 12.4, 7.4, 5.0, TILE, 0.8)
    for x in (-4.2, 4.2):
        window(x, 3.0, 2.5, 1.5, 1.9, A); window(x, 3.0, 0.9 + F1 + 1.1, 1.4, 1.8, A)
    arch(0, 3.0, 0.9, 2.6, 2.7, DOOR, A, 0.4)
    box('seam', (0, 2.76, 2.9), (0.08, 0.06, 4.0), GOLD)
    arch(0, 3.0, 0.9 + F1 + 0.2, 2.2, 2.4, DOOR, A, 0.3)
    # 이중나선 계단: 두 갈래가 유리 기둥을 감고 2층 다리까지 오른다
    cy = -1.6; rise = F1
    lathe('pool', (0, cy, 0.0), [(3.6, 0), (3.6, 1.0), (3.3, 1.0)], SAND, 32, False)
    lathe('axis', (0, cy, 0.9), [(0.7, 0), (0.7, 13.2)], GL, 16)
    for h in (1.0, 4.0, 0.9 + rise, 10.0, 14.0): lathe('axis_ring', (0, cy, h), [(0.85, 0), (0.85, 0.22)], GOLD, 16, False)
    lathe('axis_dome', (0, cy, 14.2), [(1.3, 0), (1.1, 0.9), (0.6, 1.5), (0.1, 1.8), (0.06, 2.8)], A, 16)
    N = 30
    for s, material, trim in ((0, CREAM, GOLD), (1, mat('HelixStep', '#8FD67E'), A)):
        a0 = math.pi/2 + math.pi*s
        rail = []
        for i in range(N + 1):
            k = i/N; a = a0 + 2*math.pi*k; z = 0.9 + rise*k
            p = Vector((math.cos(a), math.sin(a), 0))
            o = box('hstep', (0, 0, 0), (1.9, 0.62, 0.22), material, 0.03); o.location = Vector((0, cy, z)) + p*1.75; o.rotation_euler = (0, 0, a)
            rail.append(tuple(Vector((0, cy, z + 1.1)) + p*2.75))
            if i % 3 == 0: tube('post', [tuple(Vector((0, cy, z)) + p*2.75), rail[-1]], 0.06, trim, 4)
        tube('helix_rail', rail, 0.17, trim, 8)
        tube('helix_keel', [(x*0.99, cy + (y - cy)*0.99, z - 1.35) for x, y, z in rail], 0.2, trim, 8)
    for i in range(1, 12):                           # 염기쌍 가로대
        k = i/12; a = math.pi/2 + 2*math.pi*k; p = Vector((math.cos(a), math.sin(a), 0))
        tube('rung', [tuple(Vector((0, cy, 0.9 + rise*k + 1.1)) + p*2.75), tuple(Vector((0, cy, 0.9 + rise*k + 1.1)) - p*2.75)], 0.05, GOLD, 4)
    box('bridge', (0, 1.0, 0.9 + F1), (2.2, 4.0, 0.3), CREAM, 0.05)
    for sx in (-1.0, 1.0):
        tube('bridge_rail', [(sx, -0.8, 0.9 + F1 + 1.1), (sx, 3.0, 0.9 + F1 + 1.1)], 0.09, GOLD)
        for i in range(8): lathe('b', (sx, -0.6 + 0.5*i, 0.9 + F1 + 0.15), [(0.08, 0), (0.05, 0.95)], CREAM, 6)
    for sx in (-1, 1):                               # 약초 정원
        for j in range(3):
            y = -7.4 + 1.3*j if j < 1 else -7.4 + 1.3*j
            box('bed', (sx*3.6, y, 1.1), (3.0, 0.9, 0.45), WOOD, 0.05)
            for k in range(6): bush(sx*3.6 - 1.25 + 0.5*k, y, 1.3, 0.27, BLOOM if (k + j) % 3 == 0 else LEAF)
        bush(sx*4.6, 1.6, 0.9, 0.9, LEAF)
    steps_front(-8.0, 0.9, 6.0)

# ═════ 3. 연금·촉매 길드: 고딕 공방 + 거대한 화로 정문 + 분별 증류탑 ═════
def alchemi():
    A = glow('AlchemiScarlet', '#FF1744', 0.6); FIRE = glow('Fire', '#FF7A1A', 1.6); BRICK = mat('Brick', '#8E4A3A'); BRICK2 = mat('Brick2', '#6E362C')
    SLATE = mat('Slate', '#3D3A45', 0.6); COPPER = mat('Copper', '#C97A45', 0.3, 0.85)
    base(22, 12)
    box('hall', (-1.0, 0.5, 5.9), (13.0, 10.0, 10.0), BRICK, 0.1)
    for k in range(8): box('course', (-1.0, 0.5, 1.6 + 1.15*k), (13.15, 10.15, 0.12), BRICK2)
    box('string', (-1.0, 0.5, 0.9 + F1), (13.5, 10.5, 0.4), SAND, 0.06)
    # 가파른 뾰족지붕(앞에 박공)
    extrude_y('gable_wall', [(-7.5, 10.9), (5.5, 10.9), (-1.0, 19.2)], -4.5, 5.5, BRICK)
    for s in (-1, 1):
        ex = -1.0 + s*7.4
        v = [(ex, -5.2, 10.5), (-1.0, -5.2, 20.0), (-1.0, 6.2, 20.0), (ex, 6.2, 10.5)]
        obj('slope', v + [(x, y, z + 0.45) for x, y, z in v], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], SLATE)
        tube('verge', [(ex, -5.25, 10.7), (-1.0, -5.25, 20.3)], 0.22, SAND)
    tube('ridge', [(-1.0, -5.2, 20.4), (-1.0, 6.2, 20.4)], 0.2, GOLD)
    lathe('finial', (-1.0, -5.2, 20.4), [(0.35, 0), (0.55, 0.5), (0.12, 0.9), (0.03, 2.4)], A, 8)
    disc_y('rose_frame', -1.0, 13.9, 2.0, -4.68, -4.45, SAND)
    disc_y('rose', -1.0, 13.9, 1.7, -4.74, -4.5, glass(A))
    for i in range(6):                               # 벤젠 고리 모양 창살
        a = math.pi*i/3 + math.pi/6; b = a + math.pi/3
        tube('hex', [(-1.0 + 1.15*math.cos(a), -4.8, 13.9 + 1.15*math.sin(a)), (-1.0 + 1.15*math.cos(b), -4.8, 13.9 + 1.15*math.sin(b))], 0.09, GOLD)
        tube('ray', [(-1.0 + 1.15*math.cos(a), -4.8, 13.9 + 1.15*math.sin(a)), (-1.0 + 1.7*math.cos(a), -4.8, 13.9 + 1.7*math.sin(a))], 0.07, GOLD)
    for x in (-5.4, 3.4):
        pointed(x, -4.55, 2.5, 1.5, 1.9, glass(A), SAND)
        pointed(x, -4.55, 0.9 + F1 + 0.9, 1.5, 1.8, glass(A), SAND)
    for x in (-3.3, 1.3): pointed(x, -4.55, 0.9 + F1 + 0.9, 1.2, 1.8, glass(A), SAND)
    for y in (-2.0, 1.5, 4.5):
        before = snap(); pointed(0, 0, 2.5, 1.4, 1.8, glass(A), SAND); pointed(0, 0, 7.4, 1.4, 1.7, glass(A), SAND)
        parts_move(before, Matrix.Translation((-7.5, y, 0)) @ Matrix.Rotation(-math.pi/2, 4, 'Z'))
    for x in (-7.5, 5.5):                            # 버팀벽과 작은 첨탑
        box('buttress', (x, -4.7, 5.5), (0.9, 1.1, 9.2), SAND, 0.08)
        box('buttress_top', (x, -4.7, 10.8), (0.7, 0.8, 1.6), SAND, 0.05)
        lathe('spire', (x, -4.7, 11.6), [(0.6, 0), (0.04, 2.6)], SLATE, 4, False)
    # 화로 정문: 깊은 벽돌 아치 안에 불빛
    extrude_y('hearth_out', [(x - 1.0, z) for x, z in pointed_pts(6.0, 0.9, 2.6)], -5.6, -4.4, SAND)
    extrude_y('hearth_mid', [(x - 1.0, z) for x, z in pointed_pts(5.0, 0.92, 2.4)], -5.7, -4.5, BRICK2)
    extrude_y('hearth_fire', [(x - 1.0, z) for x, z in pointed_pts(3.9, 0.94, 2.1)], -5.76, -4.6, FIRE)
    extrude_y('hearth_door', [(x - 1.0, z) for x, z in pointed_pts(2.6, 0.96, 2.0)], -5.84, -4.7, DOOR)
    box('seam', (-1.0, -5.87, 2.9), (0.08, 0.05, 3.9), GOLD)
    for s in (-1, 1):
        for h in (1.7, 3.0): box('hinge', (-1.0 + s*0.75, -5.88, h), (1.0, 0.07, 0.14), IRON)
    for i in range(4):
        h = 0.9*(i + 1)/5
        box('step', (-1.0, -5.6 - (0.35*(3 - i) + 0.175), h/2), (6.4, 0.36, h), SAND, 0.02)
    # 분별 증류탑: 단마다 끓는점이 다른 물질이 갈라진다
    X = 10.0
    lathe('boiler', (X, -1.0, 0.9), [(2.2, 0), (2.7, 0.8), (2.7, 2.6), (1.7, 3.6)], COPPER, 24)
    disc_y('firebox', X, 2.0, 0.75, -3.78, -3.4, FIRE, 16)
    fractions = [glow('Frac%d' % i, c, 0.5) for i, c in enumerate(('#7A1F14', '#C2491D', '#F0932B', '#F6D55C'))]
    for k in range(4):
        z = 4.5 + 3.3*k; r = 1.75 - 0.18*k
        lathe('stage', (X, -1.0, z), [(r, 0), (r, 2.9)], COPPER, 20)
        lathe('tray', (X, -1.0, z + 2.9), [(r + 0.5, 0), (r + 0.5, 0.4)], GOLD, 20, False)
        disc_y('sight_frame', X, z + 1.5, 0.72, -1.0 - r - 0.12, -1.0 - r + 0.2, GOLD, 16)
        disc_y('sight', X, z + 1.5, 0.52, -1.0 - r - 0.18, -1.0 - r + 0.2, fractions[k], 16)
        tube('draw', [(X - r, -1.0, z + 2.2), (6.9, -1.0, z + 2.2), (6.0, -2.0, z + 1.6), (5.4, -2.0, z + 1.6)], 0.2, COPPER, 8)
    lathe('head', (X, -1.0, 17.7), [(1.1, 0), (1.25, 0.7), (0.7, 1.4), (0.35, 2.0)], COPPER, 20)
    tube('vapor', [(X, -1.0, 19.6), (X, -1.0, 21.0), (8.0, 2.0, 21.6), (-1.0, 6.6, 21.6), (-10.0, 3.0, 18.0), (-10.0, -1.0, 13.5)], 0.32, COPPER, 8)
    coil = [(-10.0 + 1.25*math.cos(t), -1.0 + 1.25*math.sin(t), 13.5 - 0.215*t) for t in [i*0.35 for i in range(int(12*math.pi/0.35) + 1)]]
    tube('coil', coil, 0.24, COPPER, 8)                # 냉각기
    for a in (0.6, 2.7, 4.8):
        tube('coil_leg', [(-10.0 + 1.55*math.cos(a), -1.0 + 1.55*math.sin(a), 0.9), (-10.0 + 1.55*math.cos(a), -1.0 + 1.55*math.sin(a), 13.6)], 0.12, IRON, 5)
    lathe('vat', (-10.0, -1.0, 0.9), [(1.5, 0), (2.0, 0.5), (2.0, 3.0), (1.8, 3.3)], COPPER, 20)
    lathe('vat_liquid', (-10.0, -1.0, 4.2), [(1.75, 0), (1.75, 0.15)], fractions[3], 20, False)
    for x, y in ((-5.6, 3.6), (3.6, 3.6)):           # 높은 굴뚝
        lathe('chimney', (x, y, 11.0), [(1.05, 0), (0.72, 11.0)], BRICK2, 8, False)
        lathe('chimney_cap', (x, y, 22.0), [(1.05, 0), (1.05, 0.6)], SAND, 8, False)
        lathe('chimney_glow', (x, y, 22.6), [(0.55, 0), (0.55, 0.2)], FIRE, 8, False)

# ═════ 4. 기계·역학 길드: 톱니가 보이는 시계 정면 + 물레방아 + 톱날 지붕 ═════
def mechanos():
    A = mat('MechanosBlue', '#2B7FFF', 0.45, 0.4); BRASS = mat('Brass', '#B8913A', 0.3, 0.85); DARK = mat('Cavity', '#161A22'); WATER = glow('Water', '#3FA9E0', 0.25)
    base(22, 12)
    H = F1 + F2
    for sx in (-1, 1):                               # 날개: 톱날(북향 채광) 지붕
        cx = sx*6.8
        box('wing', (cx, 0.5, 0.9 + H/2), (6.6, 10.0, H), CREAM, 0.1)
        box('skirt', (cx, 0.5, 1.2), (6.9, 10.3, 0.6), SAND, 0.08)
        box('string', (cx, 0.5, 0.9 + F1), (7.0, 10.4, 0.3), SAND, 0.05)
        box('cornice', (cx, 0.5, 11.2), (7.2, 10.6, 0.45), SAND, 0.08)
        dentils(cx, 0.5, 10.85, 6.8, 10.2, CREAM)
        for i in range(3):
            y0 = -4.6 + 3.4*i
            v = [(cx - 3.4, y0, 11.4), (cx - 3.4, y0 + 3.4, 11.4), (cx - 3.4, y0, 14.0), (cx + 3.4, y0, 11.4), (cx + 3.4, y0 + 3.4, 11.4), (cx + 3.4, y0, 14.0)]
            obj('saw', v, [(0, 1, 2), (3, 5, 4), (1, 4, 5, 2), (0, 3, 4, 1)], A)
            obj('skylight', [v[0], v[2], v[5], v[3]], [(0, 3, 2, 1)], glass(A))
            for k in range(8): tube('glazing', [(cx - 3.4 + 0.971*k, y0 - 0.04, 11.4), (cx - 3.4 + 0.971*k, y0 - 0.04, 14.0)], 0.06, BRASS, 4)
            tube('saw_edge', [(cx - 3.4, y0, 14.05), (cx + 3.4, y0, 14.05)], 0.13, BRASS, 5)
        for x in (cx - 1.6, cx + 1.6):
            window(x, -4.5, 2.5, 1.5, 1.9, A)
            window(x, -4.5, 0.9 + F1 + 1.1, 1.4, 1.9, A)
        for x in (cx - 3.1, cx + 3.1):
            box('pil', (x, -4.6, 0.9 + H/2), (0.55, 0.35, H), SAND, 0.04)
    # 중앙 시계탑
    box('tower', (0, -0.5, 9.4), (7.4, 10.0, 17.0), CREAM, 0.12)
    for h in (1.2, 0.9 + F1, 11.2, 17.9): box('tband', (0, -0.5, h), (7.9, 10.5, 0.45), SAND, 0.08)
    for x in (-3.45, 3.45): box('tpil', (x, -5.55, 9.4), (0.7, 0.4, 17.0), SAND, 0.05)
    z = 14.5
    disc_y('cav', 0, z, 3.0, -5.62, -5.4, DARK, 48)
    for gx, gz, r, n, m in ((-0.9, -0.5, 1.6, 12, BRASS), (1.25, 0.85, 1.05, 9, A), (1.0, -1.45, 0.85, 8, IRON), (-1.35, 1.55, 0.7, 8, A)):
        pts = []
        for i in range(n):
            for k, rr in ((0.0, r*0.8), (0.25, r*0.8), (0.37, r), (0.63, r), (0.75, r*0.8)):
                a = 2*math.pi*(i + k)/n; pts.append((gx + rr*math.cos(a), z + gz + rr*math.sin(a)))
        extrude_y('gear', pts, -5.86, -5.62, m)
        disc_y('gear_hole', gx, z + gz, r*0.45, -5.9, -5.82, DARK, 20)
        for k in range(4):
            a = math.pi*k/2 + 0.4
            tube('spoke', [(gx, -5.93, z + gz), (gx + r*0.55*math.cos(a), -5.93, z + gz + r*0.55*math.sin(a))], 0.09, m, 5)
        disc_y('axle', gx, z + gz, 0.16, -6.02, -5.86, GOLD, 8)
    tube('clock_rim', ring_pts(0, z, 3.05, -5.9, 48), 0.28, BRASS, 8)
    tube('clock_rim2', ring_pts(0, z, 2.55, -6.05, 48), 0.07, GOLD, 6)
    for i in range(12):
        a = math.pi*i/6
        tube('tick', [(2.55*math.cos(a), -6.05, z + 2.55*math.sin(a)), (2.98*math.cos(a), -6.05, z + 2.98*math.sin(a))], 0.1 if i % 3 == 0 else 0.06, GOLD, 4)
    tube('hand_h', [(0, -6.12, z), (-1.2, -6.12, z + 0.9)], 0.12, DARK, 5); tube('hand_m', [(0, -6.16, z), (0.6, -6.16, z + 2.35)], 0.08, DARK, 5)
    extrude_y('pediment', [(-4.0, 18.1), (4.0, 18.1), (0, 20.8)], -5.8, 4.8, SAND)
    tube('ped_edge', [(-4.1, -5.85, 18.2), (0, -5.85, 20.95), (4.1, -5.85, 18.2)], 0.18, BRASS)
    lathe('cup_drum', (0, -0.5, 19.0), [(2.0, 0), (2.0, 3.2)], CREAM, 8, False)
    lathe('cup', (0, -0.5, 22.2), [(2.4, 0), (2.1, 1.0), (1.3, 1.8), (0.2, 2.3), (0.08, 3.8)], A, 16)
    door(-5.5, A)
    window(0, -5.5, 0.9 + F1 + 0.5, 1.6, 1.9, A)
    # 물레방아: 옆 수로의 물이 축을 돌려 공방으로 동력을 보낸다
    X, cz, R = 11.4, 4.6, 4.0
    for x in (X - 0.6, X + 0.6):
        for r in (R, R - 0.7):
            tube('rim', [(x, r*math.cos(2*math.pi*i/40), cz + r*math.sin(2*math.pi*i/40)) for i in range(41)], 0.16, WOOD, 6)
        for k in range(8):
            a = math.pi*k/4
            tube('arm', [(x, 0, cz), (x, R*math.cos(a), cz + R*math.sin(a))], 0.14, WOOD, 5)
    for k in range(16):
        a = math.pi*k/8
        o = box('paddle', (0, 0, 0), (1.5, 0.95, 0.16), WOOD); o.location = (X, (R - 0.1)*math.cos(a), cz + (R - 0.1)*math.sin(a)); o.rotation_euler = (a, 0, 0)
    tube('shaft', [(10.0, 0, cz), (12.5, 0, cz)], 0.35, IRON, 8)
    box('race_bed', (X, 0, 0.15), (2.4, 14.0, 0.3), SAND); box('race_water', (X, 0, 0.55), (1.9, 14.0, 0.5), WATER)
    for s in (-1, 1): box('race_wall', (X + s*1.2, 0, 0.6), (0.45, 14.0, 1.0), SAND, 0.05)
    lathe('pipe', (-8.0, 3.6, 11.2), [(0.7, 0), (0.7, 5.5), (1.0, 5.7), (1.0, 6.3)], IRON, 10, False)

# ═════ 5. 지구 탐험 길드: 지층이 드러난 협곡 마을 ═════
def terra():
    A = mat('TerraCotta', '#C45C20', 0.7); DARK = mat('Hollow', '#3A2418'); SKY = glass(mat('TerraBlue', '#4F8FB0'))
    strata = [mat('Strata%d' % i, c) for i, c in enumerate(('#8A5A3C', '#B5622F', '#D89A5B', '#E3C28E', '#A4461F'))]
    poly_z('ground_rock', rrect(0, 0, 24, 16, 5), 0.0, 0.9, strata[0])
    def mass(cx, cy, w, d, z0, z1, r, batter, seed):
        n = int((z1 - z0)/0.55 + 0.5); h = (z1 - z0)/n
        for i in range(n):
            k0, k1 = i/n, (i + 1)/n
            jx = 0.14*math.sin(i*2.3 + seed); jw = 0.18*math.sin(i*1.7 + seed*2)
            a = rrect(cx + jx, cy, w - batter*k0 + jw, d - batter*k0 + jw, r)
            b = rrect(cx + jx, cy, w - batter*k1 + jw, d - batter*k1 + jw, r)
            poly_z('layer', a, z0 + h*i, z0 + h*(i + 1), strata[(i*2 + i//3 + seed) % 5], b)
    mass(-1.0, 0.5, 17.0, 11.5, 0.9, 6.5, 2.4, 1.4, 0)
    mass(-3.2, 1.8, 11.0, 8.0, 6.5, 11.1, 2.0, 1.1, 2)
    mass(7.4, -0.4, 6.4, 6.4, 0.9, 13.3, 3.1, 1.8, 4)            # 지층 전망탑
    def vigas(xs, y, z):
        for x in xs:
            tube('viga', [(x, y + 1.0, z), (x, y - 0.55, z)], 0.22, WOOD, 8)
            disc_y('viga_end', x, z, 0.14, y - 0.58, y - 0.5, SAND, 8)
    vigas([-8.2 + 1.45*i for i in range(10)], -4.65, 5.75)
    vigas([-7.4 + 1.45*i for i in range(7)], -1.75, 10.35)
    def band(x0, x1, y, z):                           # 부족의 산(지층) 무늬
        n = int((x1 - x0)/0.8)
        for i in range(n):
            x = x0 + 0.8*i
            extrude_y('tri', [(x, z), (x + 0.8, z), (x + 0.4, z + 0.55)], y - 0.08, y + 0.2, strata[3] if i % 2 else DARK)
    band(-8.2, 4.4, -4.85, 4.7); band(-7.4, 1.0, -2.0, 9.35)
    def thick_window(x, y, z, w, h):
        box('deep', (x, y + 0.15, z + h/2), (w + 0.5, 0.5, h + 0.5), strata[3], 0.18)
        box('hole', (x, y - 0.08, z + h/2), (w, 0.2, h), SKY)
        box('cross_v', (x, y - 0.2, z + h/2), (0.09, 0.08, h), WOOD); box('cross_h', (x, y - 0.2, z + h/2), (w, 0.08, 0.09), WOOD)
        box('lintel', (x, y - 0.25, z + h + 0.3), (w + 0.9, 0.5, 0.28), WOOD, 0.05)
        box('sill', (x, y - 0.25, z - 0.2), (w + 0.6, 0.55, 0.2), A, 0.04)
    for x in (-6.5, 3.0): thick_window(x, -5.0, 2.4, 1.3, 1.5)
    for x in (-5.8, -3.2, -0.6): thick_window(x, -2.05, 7.6, 1.0, 1.3)
    for z in (3.0, 7.4, 10.6): thick_window(7.4, -3.55 + 0.09*z, z, 0.9, 1.2)
    # 둥근 동굴 문(4m)
    arch(-1.6, -5.0, 0.9, 3.4, 2.3, strata[3], strata[4], 0.7)
    arch(-1.6, -5.2, 0.9, 2.6, 2.7, DOOR, WOOD, 0.25)
    box('seam', (-1.6, -5.45, 2.9), (0.08, 0.05, 4.0), GOLD)
    for i in range(4):
        h = 0.9*(i + 1)/5
        box('step', (-1.6, -7.6 - (0.35*(3 - i) + 0.175) + 1.4, h/2), (4.6 + 0.3*(3 - i), 0.36, h), strata[2], 0.04)
    tube('awning_pole_l', [(-4.4, -7.0, 0.9), (-4.4, -7.0, 4.6)], 0.14, WOOD); tube('awning_pole_r', [(1.2, -7.0, 0.9), (1.2, -7.0, 4.6)], 0.14, WOOD)
    for k in range(7):
        x0 = -4.6 + 0.86*k
        obj('cloth', [(x0, -7.2, 4.5), (x0 + 0.86, -7.2, 4.5), (x0 + 0.86, -5.0, 5.4), (x0, -5.0, 5.4)], [(0, 1, 2, 3)], A if k % 2 else strata[3])
    def ladder(x, y, z0, z1, lean):
        for s in (-0.45, 0.45): tube('rail', [(x + s, y - lean, z0), (x + s, y, z1 + 0.9)], 0.11, WOOD)
        n = int((z1 - z0)/0.45)
        for i in range(1, n):
            k = i/n
            tube('rung', [(x - 0.45, y - lean*(1 - k), z0 + (z1 - z0 + 0.9)*k), (x + 0.45, y - lean*(1 - k), z0 + (z1 - z0 + 0.9)*k)], 0.07, WOOD, 5)
    ladder(3.6, -3.9, 6.5, 6.5 + 0.1, 1.0); ladder(1.5, -1.9, 6.5, 11.1, 1.6)
    for x, y, z in ((-8.0, -3.6, 6.5), (4.6, -3.6, 6.5), (-6.8, -1.0, 11.1), (10.6, -5.6, 0.9), (-9.6, -5.6, 0.9)):
        lathe('jar', (x, y, z), [(0.25, 0), (0.6, 0.5), (0.5, 1.0), (0.22, 1.25), (0.3, 1.4)], A, 12)
    for sx in (-1, 1):                               # 탑 꼭대기 천막 관측소
        for sy in (-1, 1): tube('tpost', [(7.4 + sx*1.7, -0.4 + sy*1.7, 13.3), (7.4 + sx*1.5, -0.4 + sy*1.5, 16.0)], 0.18, WOOD)
    lathe('thatch', (7.4, -0.4, 15.8), [(3.0, 0), (1.6, 1.5), (0.2, 3.0), (0.06, 4.0)], strata[3], 12, False)
    lathe('thatch_band', (7.4, -0.4, 16.5), [(2.35, 0), (2.0, 0.45)], A, 12, False)
    tube('scope', [(7.0, -1.6, 14.4), (5.8, -3.2, 15.2)], 0.3, GOLD, 10)
    tube('scope_leg', [(7.0, -1.6, 13.3), (7.0, -1.6, 14.4)], 0.14, WOOD)

# ═════ 6. 수리·계산 길드: 좌우대칭 · 측지 돔 · 되풀이되는 아치 ═════
def computa():
    import bmesh
    A = mat('ComputaLime', '#C8D200', 0.45, 0.2); GL = glow('DomeGlass', '#E6F0A8', 0.15); TILE = mat('ComputaTile', '#6E7438', 0.6)
    base(24, 13)
    H = F1 + F2
    def fractal(cx, y, z, w, spring, depth):
        """큰 아치 안에 작은 아치 둘, 그 안에 다시 둘."""
        r = w/2
        tube('farch', [(cx - r, y, z)] + [(cx - r*math.cos(math.pi*i/16), y, z + spring + r*math.sin(math.pi*i/16)) for i in range(17)] + [(cx + r, y, z)], 0.05 + 0.05*depth, GOLD if depth % 2 else A, 5)
        if depth > 0:
            for s in (-1, 1): fractal(cx + s*w/4, y - 0.05, z, w/2*0.92, spring - w/8, depth - 1)
    for sx in (-1, 1):
        cx = sx*7.6
        box('wing', (cx, 0.5, 0.9 + H/2), (7.4, 10.0, H), CREAM, 0.1)
        box('skirt', (cx, 0.5, 1.2), (7.7, 10.3, 0.6), SAND, 0.08)
        box('string', (cx, 0.5, 0.9 + F1), (7.8, 10.4, 0.3), A, 0.04)
        box('cornice', (cx, 0.5, 11.2), (8.0, 10.6, 0.45), SAND, 0.08)
        dentils(cx, 0.5, 10.85, 7.6, 10.2, CREAM)
        hip(cx, 0.5, 11.45, 7.4, 10.0, 3.4, TILE, 0.4)
        disc_y('bay_back', cx, 7.1, 3.1, -4.56, -4.45, mat('BayShade', '#D8CBA4'), 32)
        box('bay_back2', (cx, -4.5, 4.0), (6.2, 0.11, 6.2), mat('BayShade', '#D8CBA4'))
        fractal(cx, -4.68, 0.9, 6.4, 6.2, 2)
        for x in (cx - 1.55, cx + 1.55):
            window(x, -4.55, 2.4, 1.0, 1.5, A); window(x, -4.55, 0.9 + F1 + 0.7, 0.9, 1.3, A)
        for x in (cx - 3.5, cx + 3.5):
            lathe('pil', (x, -4.7, 0.9), [(0.45, 0), (0.33, 0.5), (0.3, H - 0.8), (0.5, H - 0.3), (0.5, H)], CREAM, 12)
    box('hall', (0, -0.3, 6.9), (8.4, 11.0, 12.0), CREAM, 0.12)
    for h in (1.2, 0.9 + F1, 12.95): box('hband', (0, -0.3, h), (8.9, 11.5, 0.4), SAND, 0.07)
    extrude_y('gable', [(-4.5, 13.1), (4.5, 13.1), (0, 16.6)], -6.0, -4.6, CREAM)
    tube('gable_edge', [(-4.6, -6.05, 13.15), (0, -6.05, 16.75), (4.6, -6.05, 13.15), (-4.6, -6.05, 13.15)], 0.16, GOLD)
    def sier(x, z, s, level):                          # 박공의 시에르핀스키 타일
        h = s*math.sqrt(3)/2
        if level == 0: return extrude_y('stile', [(x - s/2, z), (x + s/2, z), (x, z + h)], -6.14, -5.95, A)
        sier(x - s/4, z, s/2, level - 1); sier(x + s/4, z, s/2, level - 1); sier(x, z + h/2, s/2, level - 1)
    sier(0, 13.4, 3.2, 3)
    lathe('drum', (0, 0.6, 13.1), [(4.6, 0), (4.6, 3.6), (5.0, 3.9), (5.0, 4.4)], CREAM, 16, False)
    for i in range(16):
        a = 2*math.pi*(i + 0.5)/16
        o = box('dwin', (0, 0, 0), (0.2, 1.0, 1.9), glass(A)); o.location = (4.55*math.cos(a), 0.6 + 4.55*math.sin(a), 15.0); o.rotation_euler = (0, 0, a)
        lathe('dcol', (4.85*math.cos(a + math.pi/16), 0.6 + 4.85*math.sin(a + math.pi/16), 13.3), [(0.22, 0), (0.18, 3.6)], GOLD, 8)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=4.8)
    bm.verts.ensure_lookup_table()
    keep = [f for f in bm.faces if f.calc_center_median().z > 0.05]
    idx = {}; verts = []; faces = []; edges = set()
    for f in keep:
        face = []
        for v in f.verts:
            if v.index not in idx: idx[v.index] = len(verts); verts.append((v.co.x, v.co.y + 0.6, max(v.co.z, 0) + 17.5))
            face.append(idx[v.index])
        faces.append(tuple(face))
        for i in range(3): edges.add(tuple(sorted((face[i], face[(i + 1) % 3]))))
    bm.free()
    obj('geo', verts, faces, GL)
    for a, b in edges: tube('strut', [verts[a], verts[b]], 0.07, GOLD, 4)
    lathe('geo_top', (0, 0.6, 22.2), [(0.7, 0), (0.9, 0.5), (0.25, 1.0), (0.05, 2.8)], A, 12)
    disc_y('portal_back', 0, 5.0, 3.5, -5.9, -5.7, mat('BayShade', '#D8CBA4'), 32)
    fractal(0, -5.95, 0.9, 7.0, 4.6, 0); fractal(0, -5.98, 0.9, 5.2, 3.8, 0)
    arch(0, -5.8, 0.9, 2.6, 2.7, DOOR, A, 0.4)
    box('seam', (0, -6.06, 2.9), (0.08, 0.06, 4.0), GOLD)
    for x in (-2.2, 2.2): lantern(x, -5.95, 2.0, A)
    for x in (-1.8, 0, 1.8): window(x, -5.8, 0.9 + F1 + 0.9, 1.0, 2.0, A)
    steps_front(-6.6, 0.9, 7.6)

# ═════ 7. 생태 복원 길드: 언덕처럼 이어지는 풀 지붕 + 살아 있는 나무 정문 ═════
def ecolore():
    A = mat('EcoGreen', '#4FA83D', 0.7); TC = mat('TerraCotta', '#C45C20', 0.7); LEAF = mat('Herb', '#4E8F35'); LEAF2 = mat('Leaf2', '#7CB342')
    GRASS = mat('RoofGrass', '#6C9B3F'); BARK = mat('Bark', '#6B4A2F'); GL = glow('GreenGlass', '#BFEBD6', 0.15); EARTH = mat('Rammed', '#D9B98C'); BLOOM = mat('Bloom', '#E9879F')
    def ell(cx, cy, rx, ry, n=40): return [(cx + rx*math.cos(2*math.pi*i/n), cy + ry*math.sin(2*math.pi*i/n)) for i in range(n)]
    def green_roof(cx, cy, rx, ry, z, h, seed):
        poly_z('fascia', ell(cx, cy, rx + 0.7, ry + 0.7), z, z + 0.45, TC)
        prev = (rx + 0.55, ry + 0.55, z + 0.45)
        for i in range(1, 6):
            t = i/5; nxt = ((rx + 0.55)*math.cos(t*1.35), (ry + 0.55)*math.cos(t*1.35), z + 0.45 + h*math.sin(t*1.35))
            poly_z('hill', ell(cx, cy, prev[0], prev[1]), prev[2], nxt[2], GRASS, ell(cx, cy, nxt[0], nxt[1])); prev = nxt
        for i in range(70):
            a = i*2.399 + seed; t = math.sqrt((i + 0.5)/70)*1.0
            r = math.cos((1 - t)*1.3); x = cx + (rx + 0.4)*t*math.cos(a); y = cy + (ry + 0.4)*t*math.sin(a)
            zz = z + 0.35 + h*math.sin(math.acos(min(1.0, t))/1.0 if t < 1 else 0)*0.62
            bush(x, y, zz, 0.3 + 0.2*((i*7) % 3)/2, BLOOM if i % 13 == 0 else (LEAF if i % 2 else LEAF2))
    def porthole(cx, cy, rx, ry, deg, z, r):
        a = math.radians(deg); p = Vector((cx + rx*math.cos(a), cy + ry*math.sin(a), z))
        nx, ny = math.cos(a)/rx, math.sin(a)/ry; ang = math.atan2(ny, nx)
        before = snap()
        disc_y('pf', 0, 0, r + 0.22, -0.2, 0.2, WOOD, 24); disc_y('pg', 0, 0, r, -0.28, 0.2, glass(A), 24)
        tube('pv', [(0, -0.32, -r), (0, -0.32, r)], 0.07, WOOD, 4); tube('ph', [(-r, -0.32, 0), (r, -0.32, 0)], 0.07, WOOD, 4)
        tube('brow', ring_pts(0, 0, r + 0.4, -0.25, 12, 0.25, math.pi - 0.25), 0.14, TC, 6)
        parts_move(before, Matrix.Translation(p) @ Matrix.Rotation(ang + math.pi/2, 4, 'Z'))
    poly_z('ground_hill', ell(0, 0, 13.0, 9.0), 0.0, 0.9, SAND)
    poly_z('lower', ell(-1.0, 0.5, 9.0, 6.2), 0.9, 6.0, EARTH)
    for k in range(4): poly_z('rammed', ell(-1.0, 0.5, 9.06, 6.26), 1.6 + 1.2*k, 1.75 + 1.2*k, TC if k % 2 else SAND)
    for deg in (205, 232, 308, 335, 20, 70, 110, 160): porthole(-1.0, 0.5, 9.0, 6.2, deg, 3.4, 1.05)
    green_roof(-1.0, 0.5, 9.0, 6.2, 6.0, 2.0, 0.0)
    poly_z('upper', ell(-2.6, 1.4, 5.6, 4.2), 6.4, 11.0, EARTH)
    for deg in (200, 245, 270, 295, 340, 40, 140): porthole(-2.6, 1.4, 5.6, 4.2, deg, 8.9, 0.8)
    green_roof(-2.6, 1.4, 5.6, 4.2, 11.0, 3.0, 1.7)
    # 유리 온실 돔
    cx, cy, R = 8.4, -0.6, 4.4
    poly_z('gh_base', ell(cx, cy, R + 0.2, R + 0.2), 0.9, 2.2, SAND)
    prof = [(R, 0), (R, 2.4), (R*0.92, 4.2), (R*0.68, 5.8), (R*0.34, 6.8), (0.15, 7.1)]
    lathe('gh', (cx, cy, 2.2), prof, GL, 24)
    for i in range(12):
        a = math.pi*i/6
        tube('gh_rib', [(cx + (r + 0.05)*math.cos(a), cy + (r + 0.05)*math.sin(a), 2.2 + h) for r, h in prof], 0.11, WOOD, 5)
    for r, h in prof[1:4]: tube('gh_ring', [(cx + (r + 0.05)*math.cos(2*math.pi*i/32), cy + (r + 0.05)*math.sin(2*math.pi*i/32), 2.2 + h) for i in range(33)], 0.09, WOOD, 5)
    lathe('gh_top', (cx, cy, 9.3), [(0.4, 0), (0.6, 0.5), (0.05, 1.6)], TC, 8)
    # 살아 있는 두 나무가 아치를 이루는 정문
    arch(-1.0, -5.75, 0.9, 2.6, 2.7, DOOR, WOOD, 0.35)
    box('seam', (-1.0, -6.0, 2.9), (0.08, 0.06, 4.0), GOLD)
    for s in (-1, 1):
        path = [(-1.0 + s*3.0, -6.6, 0.9), (-1.0 + s*2.5, -6.5, 2.6), (-1.0 + s*2.25, -6.4, 4.2), (-1.0 + s*1.6, -6.4, 5.4), (-1.0 + s*0.4, -6.4, 6.3), (-1.0 - s*1.2, -6.3, 7.3)]
        for i in range(len(path) - 1): tube('trunk', [path[i], path[i + 1]], 0.5 - 0.07*i, BARK, 9)
        for k in range(3):
            a = -2.4 + 1.2*k
            tube('root', [path[0], (path[0][0] + s*0.9*math.cos(a*0.4), path[0][1] - 0.6 + 0.6*k, 0.9)], 0.2, BARK, 6)
        tube('branch', [path[2], (-1.0 + s*3.6, -6.3, 6.0)], 0.2, BARK, 6)
        for x, z, r in ((s*3.7, 5.7, 1.1), (s*2.4, 7.0, 1.0), (s*0.9, 7.4, 1.2)):
            bush(-1.0 + x, -6.3, z - 0.5, r, LEAF if r > 1.05 else LEAF2)
    for i in range(4):
        h = 0.9*(i + 1)/5
        box('step', (-1.0, -8.0 - (0.35*(3 - i) + 0.175) + 0.9, h/2), (4.6, 0.36, h), SAND, 0.04)
    for x0, y0 in ((-9.6, -2.0), (-7.2, -4.4)):      # 벽을 타는 덩굴
        pts = [(x0 + 0.3*math.sin(i*0.8), y0 - 0.1, 0.9 + 0.24*i) for i in range(22)]
        tube('vine', pts, 0.08, LEAF, 5)
        for i, p in enumerate(pts[::2]): bush(p[0] + (0.25 if i % 2 else -0.25), p[1] - 0.1, p[2], 0.24, LEAF2 if i % 3 else BLOOM)
    for x, y in ((-11.0, -3.0), (-10.2, 3.6), (5.0, 6.0), (11.6, 3.4)):
        tube('tstem', [(x, y, 0.9), (x, y, 3.2)], 0.22, BARK); bush(x, y, 2.6, 1.3, LEAF if x < 0 else LEAF2)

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
    m.data.calc_loop_triangles()
    print('GUILD TRIANGLES', name, len(m.data.loop_triangles), tuple(round(d, 1) for d in m.dimensions))
    bpy.ops.export_scene.fbx(filepath=os.path.join(out, name + '.fbx'), use_selection=True, apply_scale_options='FBX_SCALE_ALL',
                             axis_forward='-Z', axis_up='Y', bake_space_transform=True, mesh_smooth_type='FACE')
    m.location.x = 1000 + 100*len(models)
    models.append(m)

# 미리보기: 서로 멀리 떨어뜨려 한 채씩 찍는다
spots = [(-130, -55), (-44, -55), (44, -55), (130, -55), (-87, 75), (0, 75), (87, 75)]
views = []
for m, (x, y), (name, _) in zip(models, spots, GUILDS):
    m.location = (x, y, 0)
    lathe('man', (x + 4.0, y - 11.5, 0), [(0.15, 0), (0.45, 0.3), (0.45, 1.6), (0.15, 2.0)], mat('Man', '#E62A1A'), 12)
    views.append((name, (x + 27, y - 52, 22), (x, y, 9.5)))
export_and_render('MesoriaGuilds', os.path.join(shots, 'lineup.fbx'), shots, views, lens=62, ground='#8B9A70')
