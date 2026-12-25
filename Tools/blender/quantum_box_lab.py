"""슈뢰딩거의 상자 연구소 (양자혁명군): 무너진 궁정 마당의 거대한 나무 상자, 그 안의 상자 속 상자 네 겹.
정문 -> 무너진 주랑 마당 -> 상자1(플랑크 발표장) -> 상자2(드브로이 X선 실험실) -> 상자3(하이젠베르크 헬골란트 방) -> 상자4(고양이 상자).
안이 넓은 것은 게임용 표현이다. 실행: blender -b -P quantum_box_lab.py -- <fbx> <미리보기 폴더>"""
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

# ═════ 상자: (반폭 hw, 앞 y0, 뒤 y1, 높이 h, 문 폭 dw, 문 높이 dh, 뚜껑 각도) ═════
F = 1.2                                               # 상자 바닥 높이
BOXES = [(36.0, 0.0, 84.0, 36.0, 16.0, 22.0, 62), (27.0, 26.0, 80.0, 27.0, 12.0, 16.0, 40), (19.0, 46.0, 76.0, 19.0, 9.0, 11.5, 40), (11.0, 60.0, 73.0, 12.0, 6.0, 7.5, 40)]

def planks(a, b, z0, z1, place, mats, door=None, pw=2.6):
    """a..b 를 세로 널빤지로 채운다. place(u, z, 폭, 높이, 두께 보정, 재질). door = (반폭, 높이)."""
    n = max(1, round((b - a)/pw)); w = (b - a)/n
    for i in range(n):
        u0, u1 = a + w*i, a + w*(i + 1); m = mats[i % len(mats)]
        cuts = [(u0, u1, z0)]
        if door:
            d, dh = door
            cuts = []
            if u0 < -d: cuts.append((u0, min(u1, -d), z0))
            if u1 > d: cuts.append((max(u0, d), u1, z0))
            if u1 > -d and u0 < d: cuts.append((max(u0, -d), min(u1, d), z0 + dh))
        for c0, c1, zz in cuts:
            if c1 - c0 > 0.05: place((c0 + c1)/2, (zz + z1)/2, c1 - c0 - 0.08, z1 - zz, random.uniform(-0.06, 0.06), m)

def rivets(p0, p1, step=3.0, r=0.32):
    v = Vector(p1) - Vector(p0); n = max(1, int(v.length/step))
    for i in range(n + 1):
        p = Vector(p0) + v*(i/n); ball(p.x, p.y, p.z, r, BRASS, 6)

def wooden_box(k, hw, y0, y1, h, dw, dh, open_deg):
    T = 1.2; z0, z1 = F, F + h
    mats = OAK if k % 2 == 0 else INNER
    planks(-hw, hw, z0, z1, lambda u, z, w, hh, t, m: rbox('front', (u, y0 + t, z), (w, T, hh), m), mats, (dw/2, dh))
    planks(-hw, hw, z0, z1, lambda u, z, w, hh, t, m: rbox('back', (u, y1 + t, z), (w, T, hh), m), mats)
    for sx in (-1, 1):
        planks(y0 + T/2, y1 - T/2, z0, z1, lambda u, z, w, hh, t, m: rbox('side', (sx*hw + t, u, z), (T, w, hh), m), mats)
    for x in (-hw, hw):                               # 청동 모서리와 테두리
        for y in (y0, y1):
            rbox('corner', (x, y, (z0 + z1)/2), (2.4, 2.4, h + 0.4), BRONZE, bevel=0.3)
            rivets((x + (1.25 if x > 0 else -1.25), y, z0 + 1.5), (x + (1.25 if x > 0 else -1.25), y, z1 - 1.5))
            rivets((x, y + (-1.25 if y == y0 else 1.25), z0 + 1.5), (x, y + (-1.25 if y == y0 else 1.25), z1 - 1.5))
    for z, th in ((z0 + 0.8, 1.6), (z1 - 0.6, 1.2)):
        for x in (-hw, hw): rbox('rim', (x, (y0 + y1)/2, z), (1.8, y1 - y0, th), BRONZE)
        rbox('rim', (0, y1, z), (2*hw, 1.8, th), BRONZE)
        if z > z0 + 2: rbox('rim', (0, y0, z), (2*hw, 1.8, th), BRONZE)
        else:
            for sx in (-1, 1): rbox('rim', (sx*(hw + dw/2)/2, y0, z), (hw - dw/2, 1.8, th), BRONZE)
    for z in (z0 + h*0.36, z0 + h*0.70):              # 겉면을 두르는 청동 띠와 리벳
        for x in (-hw - 0.45, hw + 0.45):
            rbox('hoop', (x, (y0 + y1)/2, z), (0.7, y1 - y0, 1.0), BRONZE); rivets((x + math.copysign(0.4, x), y0 + 3, z), (x + math.copysign(0.4, x), y1 - 3, z), 4.0, 0.3)
        for sx in (-1, 1):
            if z > z0 + dh + 2: break
            rbox('hoop', (sx*(hw + dw/2 + 1)/2, y0 - 0.75, z), (hw - dw/2 - 1, 0.5, 1.0), BRONZE); rivets((sx*(dw/2 + 3), y0 - 1.1, z), (sx*(hw - 2), y0 - 1.1, z), 3.6, 0.3)
        if z > z0 + dh + 2: rbox('hoop', (0, y0 - 0.75, z), (2*hw, 0.5, 1.0), BRONZE); rivets((-hw + 2, y0 - 1.1, z), (hw - 2, y0 - 1.1, z), 3.6, 0.3)
    for sx in (-1, 1):                                # 앞면의 세로 띠와 모서리 장식
        for x in (sx*(dw/2 + (hw - dw/2)*0.5),):
            rbox('strapv', (x, y0 - 0.8, z0 + h/2), (1.4, 0.5, h), BRONZE); rivets((x, y0 - 1.15, z0 + 2), (x, y0 - 1.15, z1 - 2), 2.8, 0.3)
        for zc, dz in ((z0 + 1.6, 1), (z1 - 1.2, -1)):
            obj('brace', [(sx*(hw - 1), y0 - 1.3, zc), (sx*(hw - 7), y0 - 1.3, zc), (sx*(hw - 1), y0 - 1.3, zc + dz*6)], [(0, 1, 2) if sx*dz < 0 else (2, 1, 0)], BRASS)
    for sx in (-1, 1):                                # 문틀과 활짝 열린 문짝
        rbox('jamb', (sx*(dw/2 + 0.6), y0 - 0.5, z0 + dh/2), (1.2, 1.4, dh), BRONZE, bevel=0.2)
        rivets((sx*(dw/2 + 0.6), y0 - 1.25, z0 + 1), (sx*(dw/2 + 0.6), y0 - 1.25, z0 + dh - 1), 2.2, 0.28)
        b = mark()
        for i in range(3): rbox('leaf', (sx*(dw/2 - (i + 0.5)*dw/6), y0 - 0.9, z0 + dh/2), (dw/6 - 0.08, 0.6, dh - 0.3), OAK[i])
        for z in (z0 + 2.0, z0 + dh - 2.0): rbox('strap', (sx*dw/4, y0 - 1.3, z), (dw/2, 0.3, 0.7), BRONZE)
        hinge = Vector((sx*dw/2, y0 - 0.9, 0))
        transform(b, Matrix.Translation(hinge) @ Matrix.Rotation(math.radians(sx*105), 4, 'Z') @ Matrix.Translation(-hinge))
    rbox('lintel', (0, y0 - 0.5, z0 + dh + 0.8), (dw + 3.6, 1.6, 1.6), BRONZE, bevel=0.3)
    for i in range(k + 1):                            # 문 위 빛점: 상자 번호(계단처럼 늘어난다)
        ball(-k*1.0 + 2.0*i, y0 - 1.6, z0 + dh + 2.7, 0.6, QUANTA)
    # 뚜껑: 뒤쪽 경첩으로 열려 있다
    b = mark()
    planks(-hw - 0.8, hw + 0.8, y0 - 0.8, y1 + 0.8, lambda u, y, w, dd, t, m: rbox('lid', (u, y, z1 + 0.8 + t*0.5), (w, dd, 1.0), m), mats)
    for y in (y0 - 0.4, (y0 + y1)/2, y1 + 0.4):
        rbox('lidband', (0, y, z1 + 0.9), (2*hw + 2.4, 1.8, 1.6), BRONZE)
        rivets((-hw, y, z1 + 1.85), (hw, y, z1 + 1.85), 4.0, 0.3)
    for x in (-hw - 0.4, hw + 0.4): rbox('lidedge', (x, (y0 + y1)/2, z1 + 0.9), (1.6, y1 - y0 + 1.6, 1.6), BRONZE)
    hinge = Vector((0, y1 + 0.8, z1 + 0.3))
    transform(b, Matrix.Translation(hinge) @ Matrix.Rotation(math.radians(-open_deg), 4, 'X') @ Matrix.Translation(-hinge))

for k, spec in enumerate(BOXES): wooden_box(k, *spec)
for k, (hw, y0, y1, h, dw, dh, _) in enumerate(BOXES):   # 바닥
    top = F - 0.3 + 0.08*k
    rbox('floor', (0, (y0 + y1)/2, top - 0.25), (2*hw, y1 - y0, 0.5), (WOOD, INNER[1], PAVE2, DARK)[k])
rbox('plinth', (0, 42, 0.3), (78, 90, 0.6), STONE2)
for i in range(3): rbox('step', (0, -2.2 - 1.6*i, 0.75 - 0.3*i), (22 + 3*i, 1.8, 0.3 + 0.0*i), STONE)

def sconce(x, y, z):
    tube('arm', [(x, y, z - 1), (x - math.copysign(0.9, x), y, z - 0.2)], 0.14, BRASS)
    ball(x - math.copysign(0.9, x), y, z + 0.4, 0.6, LAMP)
for (hw, y0, y1, h, dw, dh, _) in BOXES[:3]:
    for x in (-hw + 1.0, hw - 1.0):
        for y in (y0 + 5, y0 + 13): sconce(x, y, F + min(9, h*0.5))

# ═════ 1번 방: 플랑크의 학회 발표장 — 계단식 좌석과 칠판, 계단처럼 끊긴 에너지 기둥 ═════
for sx in (-1, 1):
    for i in range(4):                                # 계단식 좌석(덩어리로 끊긴 높이)
        x = sx*(13.0 + 4.6*i); hz = 1.1*(i + 1)
        rbox('tier', (x, 14.0, F + hz/2 - 0.2), (4.4, 19.0, hz), INNER[i % 3], bevel=0.15)
        rbox('bench', (x - sx*0.6, 14.0, F + hz + 0.45), (1.2, 18.0, 0.35), WOOD)
        rbox('back', (x + sx*0.5, 14.0, F + hz + 1.15), (0.35, 18.0, 1.5), WOOD)
    for i in range(5):                                # 에너지 계단 기둥
        rbox('level', (sx*(6.6 + 1.5*i), 24.0, F + 0.9*(i + 1)), (1.4, 1.4, 1.8*(i + 1)), BRONZE, bevel=0.2)
        ball(sx*(6.6 + 1.5*i), 24.0, F + 1.8*(i + 1) + 0.8, 0.55, QUANTA)
rbox('carpet', (0, 13, F - 0.02), (7, 26, 0.12), CURTAIN)
rbox('podium', (0, 21.5, F + 0.3), (11, 6, 0.6), WOOD, bevel=0.2)
rbox('lectern', (-8.2, 20.0, F + 1.6), (1.8, 1.3, 3.2), WOOD, bevel=0.15); rbox('notes', (-8.2, 19.9, F + 3.3), (1.5, 1.0, 0.1), PAPER, rx=0.25)
for x in (-9.0, 9.0): rbox('board', (x, 25.2, F + 14), (6.0, 0.4, 7.0), DARK); tube('bf', [(x - 3, 24.9, F + 10.5), (x + 3, 24.9, F + 10.5), (x + 3, 24.9, F + 17.5), (x - 3, 24.9, F + 17.5), (x - 3, 24.9, F + 10.5)], 0.25, BRASS)
for x in (-9.0, 9.0):                                 # 칠판의 계단 모양 선
    pts = []
    for i in range(5): pts += [(x - 2.4 + i*0.95, 24.9, F + 11.5 + i*1.1), (x - 2.4 + (i + 1)*0.95, 24.9, F + 11.5 + i*1.1)]
    tube('graph', pts, 0.12, PAPER)
def chandelier(x, y, z, r):
    tube('chain', [(x, y, z), (x, y, z + 7)], 0.12, BRASS)
    circle(x, y, z, r, 0.25, BRASS)
    for i in range(8): a = math.pi*i/4; ball(x + r*math.cos(a), y + r*math.sin(a), z + 0.6, 0.42, LAMP, 8)
chandelier(0, 13, F + 27, 4.0)

# ═════ 2번 방: 드브로이의 X선 실험실 — 바닥과 벽의 물결, 유도 코일, X선관, 결정, 사진 건판 ═════
for i in range(1, 8):                                  # 결정에서 퍼지는 물결(반원)
    circle(0, 46.0, F + 0.05, 2.6*i, 0.16, QUANTA if i % 2 else BRONZE, 40, math.pi, 2*math.pi)
for sx in (-1, 1):
    for j in range(3): tube('wave', [(sx*26.2, 28 + 0.45*i, F + 8 + 4.5*j + 1.3*math.sin(i*0.55 + j)) for i in range(37)], 0.2, BRONZE)
def bench(x, y):
    rbox('top', (x, y, F + 3.0), (7.0, 3.6, 0.4), WOOD, bevel=0.1)
    for dx in (-3.1, 3.1):
        for dy in (-1.4, 1.4): rbox('leg', (x + dx, y + dy, F + 1.4), (0.4, 0.4, 2.8), WOOD)
bench(-15, 36); bench(15, 36)
lathe('coil', (-16.5, 36, F + 3.2), [(1.1, 0), (1.1, 0.5), (0.8, 0.6), (0.8, 3.2), (1.1, 3.3), (1.1, 3.8)], IRON, 14)
tube('winding', [(-16.5 + 0.9*math.cos(i*0.9), 36 + 0.9*math.sin(i*0.9), F + 3.8 + i*0.035) for i in range(70)], 0.09, BRASS)
ball(-13.2, 36, F + 5.4, 1.2, GLASS, 14)                # X선관
tube('neck', [(-15.0, 36, F + 5.4), (-11.0, 36, F + 5.4)], 0.35, GLASS)
rbox('target', (-13.2, 36, F + 5.4), (0.2, 0.9, 0.9), BRASS, ry=0.8)
tube('stand', [(-13.2, 36, F + 3.2), (-13.2, 36, F + 4.3)], 0.18, BRASS)
for y in (35.4, 36.6): tube('wire', [(-16.5, y, F + 7.0), (-13.8, y, F + 7.2), (-12.4, 36, F + 6.0)], 0.07, IRON)
tube('beam', [(-12.0, 36, F + 5.4), (0, 37.5, F + 5.4), (13.5, 36, F + 5.4)], 0.09, XRAY)
lathe('table', (0, 37.5, F), [(2.0, 0), (0.6, 0.6), (0.45, 3.6), (1.8, 4.0), (1.8, 4.3)], BRASS, 16)
lathe('crystal', (0, 37.5, F + 4.4), [(0.1, 0), (0.8, 0.9), (0.1, 1.9)], GLASS, 6, False)
rbox('plate', (14.6, 36, F + 5.6), (0.3, 3.2, 3.8), DARK)
tube('pframe', [(14.4, 34.3, F + 3.6), (14.4, 37.7, F + 3.6), (14.4, 37.7, F + 7.6), (14.4, 34.3, F + 7.6), (14.4, 34.3, F + 3.6)], 0.2, BRASS)
for rr in (0.5, 1.0, 1.5):
    for i in range(10): a = 2*math.pi*i/10; ball(14.35, 36 + rr*math.cos(a), F + 5.6 + rr*math.sin(a), 0.14, XRAY, 6)
for x in (-22.0, 22.0):                                # 기구 선반
    rbox('shelf', (x, 45, F + 5), (6, 1.4, 10), WOOD)
    for j in range(3):
        for i in range(4): lathe('jar', (x - 2.1 + 1.4*i, 44.0, F + 2.2 + 2.9*j), [(0.45, 0), (0.45, 1.1), (0.18, 1.5), (0.18, 1.9)], GLASS, 8)
chandelier(0, 33, F + 19, 3.0)

# ═════ 3번 방: 헬골란트 섬의 바닷가 숙소 — 붉은 바위, 바다가 보이는 창, 책상. 윤곽이 번져 있다 ═════
for i in range(26):
    x = random.choice((-1, 1))*random.uniform(8.0, 17.0); y = random.uniform(50, 58.5)
    lathe('rock', (x, y, F), [(random.uniform(1.0, 2.4), 0), (random.uniform(0.9, 1.9), random.uniform(1.0, 2.5)), (random.uniform(0.3, 0.9), random.uniform(3.0, 5.5))], RED, 7, False)
for sx in (-1, 1):
    x = sx*14.8
    rbox('sky', (x, 59.2, F + 9), (6.6, 0.3, 8.0), mat('SkyPane', '#A9C8E8', 0.3)); rbox('sea', (x, 58.95, F + 7), (6.6, 0.2, 4.0), SEA)
    ball(x + 1.5, 58.9, F + 11.4, 0.8, LAMP, 10)
    for j in range(3): tube('surf', [(x - 3.2 + 0.4*i, 58.8, F + 6.0 + 1.2*j + 0.25*math.sin(i*1.3 + j)) for i in range(17)], 0.09, FOAM)
    tube('wframe', [(x - 3.4, 58.8, F + 4.8), (x + 3.4, 58.8, F + 4.8), (x + 3.4, 58.8, F + 13.2), (x - 3.4, 58.8, F + 13.2), (x - 3.4, 58.8, F + 4.8)], 0.35, PAPER)
    tube('mull', [(x, 58.7, F + 4.8), (x, 58.7, F + 13.2)], 0.18, PAPER)
def desk(x, y, m1, m2):
    rbox('dtop', (x, y, F + 2.7), (5.0, 2.8, 0.35), m1)
    for dx in (-2.2, 2.2):
        for dy in (-1.1, 1.1): rbox('dleg', (x + dx, y + dy, F + 1.3), (0.35, 0.35, 2.6), m1)
    for i in range(5): rbox('sheet', (x - 1.4 + 0.7*i, y + random.uniform(-0.7, 0.7), F + 2.92 + 0.02*i), (1.0, 1.3, 0.03), m2, rz=random.uniform(-0.6, 0.6))
    rbox('chair', (x, y - 2.6, F + 1.6), (1.8, 1.6, 0.3), m1); rbox('chairback', (x, y - 3.3, F + 3.0), (1.8, 0.25, 2.6), m1)
desk(-9.0, 53, WOOD, PAPER)
for dx, dz in ((1.1, 0.4), (-1.0, 0.8)):              # 번져 보이는 겹침
    b = mark(); desk(-9.0, 53, GHOST, GHOST); transform(b, Matrix.Translation((dx, 0, dz)))
tube('lpole', [(-10.8, 53.6, F + 2.9), (-10.8, 53.6, F + 4.4)], 0.12, BRASS); ball(-10.8, 53.6, F + 4.8, 0.55, LAMP)

# ═════ 4번 방: 고양이 사고실험 — 방사성 원소, 가이거 계수기, 망치, 독약병, 살아 있으면서 쓰러진 고양이 ═════
def cat(x, y, z, m, lying):
    if not lying:
        ball(x, y, z + 1.0, 0.95, m, 12, 1.15); ball(x, y - 0.35, z + 2.5, 0.68, m, 12)
        for dx in (-0.4, 0.4):
            lathe('ear', (x + dx, y - 0.35, z + 2.95), [(0.26, 0), (0.02, 0.6)], m, 6, False)
            if m is CATM: ball(x + dx*0.65, y - 0.98, z + 2.62, 0.13, EYE, 8)
        tube('tail', [(x + 0.6, y + 0.5, z + 0.3), (x + 1.6, y + 0.3, z + 0.4), (x + 1.7, y - 0.3, z + 1.4)], 0.17, m)
    else:
        ball(x, y, z + 0.55, 1.2, m, 12, 0.5); ball(x - 1.45, y - 0.2, z + 0.5, 0.62, m, 12)
        for dy in (-0.25, 0.3): lathe('ear', (x - 1.8, y - 0.2 + dy, z + 0.85), [(0.22, 0), (0.02, 0.45)], m, 6, False)
        tube('tail', [(x + 1.0, y, z + 0.4), (x + 2.1, y - 0.3, z + 0.2)], 0.17, m)
lathe('cushion', (-3.4, 68.0, F + 0.1), [(2.6, 0), (2.7, 0.4), (2.2, 0.6)], CURTAIN, 20)
cat(-3.6, 68.4, F + 0.7, CATM, False); cat(-0.9, 66.0, F + 0.15, GHOST, True)        # 살아 있는 상태와 쓰러진 상태
rbox('table', (3.8, 68.5, F + 1.9), (6.4, 3.0, 0.3), WOOD)
for dx in (-2.9, 2.9):
    for dy in (-1.2, 1.2): rbox('tleg', (3.8 + dx, 68.5 + dy, F + 0.9), (0.3, 0.3, 1.8), WOOD)
rbox('source', (1.3, 68.5, F + 2.45), (0.9, 0.9, 0.8), IRON, bevel=0.1); ball(1.3, 68.5, F + 3.05, 0.22, XRAY)
tube('geiger', [(2.3, 68.5, F + 2.5), (3.8, 68.5, F + 2.5)], 0.4, BRASS, 10)
rbox('counter', (3.9, 69.5, F + 2.55), (1.4, 0.8, 1.0), IRON, bevel=0.1)
tube('post', [(5.0, 68.5, F + 2.0), (5.0, 68.5, F + 4.6)], 0.14, IRON)
tube('handle', [(5.0, 68.5, F + 4.5), (6.3, 68.5, F + 4.2)], 0.12, WOOD)
rbox('head', (6.35, 68.5, F + 4.15), (0.5, 0.6, 1.0), IRON, ry=-0.22)
lathe('flask', (6.4, 68.5, F + 2.05), [(0.7, 0), (0.75, 0.5), (0.2, 1.1), (0.18, 1.6)], GLASS, 12)
lathe('poison', (6.4, 68.5, F + 2.1), [(0.6, 0), (0.62, 0.35)], POISON, 12)
tube('cable', [(3.9, 69.5, F + 3.1), (4.5, 69.3, F + 4.4), (5.0, 68.5, F + 4.6)], 0.06, IRON)
for x in (-9.6, 9.6):
    for y in (63, 70): sconce(x, y, F + 6.5)
for x in (-5.0, 5.0):                                  # 방 안을 밝히는 큰 등
    ball(x, 64.0, F + 10.0, 0.9, LAMP); tube('hang', [(x, 64.0, F + 10.8), (x, 64.0, F + 12.0)], 0.1, BRASS)
for y in (61.5, 72.0): tube('glowline', [(-10.3, y, F + 0.15), (10.3, y, F + 0.15)], 0.1, QUANTA)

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
    ('quarter', (-150, -190, 185), (0, 24, 24), 44),
    ('gate', (3.0, -112.0, 9.0), (0, 0, 27), 24),
    ('hall', (0.0, 2.0, 13.0), (0, 30, 8), 17),
    ('matter', (0.0, 28.4, 13.0), (0, 40, 4), 16),
    ('helgoland', (0.0, 48.4, 10.0), (-4, 56, 3.5), 15),
    ('cat', (0.0, 61.6, 9.0), (0.4, 69, 2.6), 19)]
export_and_render('QuantumBoxLab', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground='#8C9078')
