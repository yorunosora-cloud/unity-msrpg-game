"""불가능한 퍼즐 요새 (암호화 제국): 숫자가 흐르는 3겹 흑철 성벽, 열쇠 구멍 탑, 두 소수 열쇠 탑. 겉모습만 만든다.
실행: blender -b -P puzzle_fortress.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
rnd = random.Random(3127)

def glow(n, c, k):
    m = mat(n, c, 0.2); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(c); b.inputs['Emission Strength'].default_value = k
    return m
IRON = mat('BlackIron', '#3A4156', 0.45, 0.35); STEEL = mat('BlackSteel', '#545D78', 0.4, 0.4); DARK = mat('Void', '#06070B', 0.6, 0.3); PAVE = mat('Pave', '#14161D', 0.4, 0.3)
BLUE = glow('NeonBlue', '#1E8CFF', 2.4); PINK = glow('NeonPink', '#FF2E9A', 2.4); GOLD = glow('NeonGold', '#FFC247', 1.7); HOLE = glow('NeonKeyhole', '#FFE3A0', 3.5)

def rbox(name, c, size, m, rz=0.0):
    o = box(name, (0, 0, 0), size, m); o.location = c; o.rotation_euler = (0, 0, rz)
    return o
# 숫자는 모델에 새기지 않는다. 자리(위치·방향·크기)와 내용을 PuzzleFortress_numbers.json으로 내보내고,
# Unity에서 글자로 올려 자유롭게 바꾼다. 아래 LABELS는 미리보기 렌더에도 쓴다.
LABELS = []
def number(text, pos, normal_deg, size, group):
    k = sum(1 for l in LABELS if l['group'] == group)
    LABELS.append({'id': '%s_%02d' % (group, k), 'group': group, 'text': str(text), 'pos': [round(float(v), 3) for v in pos], 'facing': normal_deg % 360, 'size': size})
def show_numbers():
    for l in LABELS:
        cu = bpy.data.curves.new('num', 'FONT'); cu.body = l['text']; cu.size = l['size']
        cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = 0.35; cu.resolution_u = 3; cu.materials.append(GOLD)
        o = bpy.data.objects.new(l['id'], cu); bpy.context.scene.collection.objects.link(o)
        o.location = l['pos']; o.rotation_euler = (math.pi/2, 0, math.radians(l['facing'] - 270))

# ═════ 3겹 팔각 성벽: 안쪽일수록 높고 수가 크다 ═════
PRIMES = ([2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53],
          [101, 103, 107, 109, 113, 127, 131, 137, 139, 149, 151, 157, 163, 167, 173, 179],
          [1009, 1013, 1019, 1021, 1031, 1033, 1039, 1049, 1051, 1061, 1063, 1069, 1087, 1091, 1093, 1097])
def ring(ap, h, primes, gate_num, edge, size, per):
    half = ap*math.tan(math.radians(22.5)); k_num = 0
    for f in range(8):
        deg = 270 + 45*f; th = math.radians(deg); n = Vector((math.cos(th), math.sin(th), 0)); t = Vector((-n.y, n.x, 0))
        rz = math.radians(deg - 270)
        def at(u, out, z): return tuple(n*(ap + out) + t*u + Vector((0, 0, z)))
        segs = [(-half, half)] if f else [(-half, -9.0), (9.0, half)]
        for u0, u1 in segs:
            w, c = u1 - u0, (u0 + u1)/2
            rbox('wall', at(c, 0, h/2), (w, 5.0, h), IRON, rz)
            rbox('plinth', at(c, 0.6, 1.2), (w, 6.6, 2.4), STEEL, rz)
            rbox('cap', at(c, 0, h + 0.7), (w, 6.4, 1.4), STEEL, rz)
            for z, m in ((h - 0.2, edge), (3.0, edge)): rbox('line', at(c, 2.75, z), (w, 0.4, 0.45), m, rz)
            u = u0 + 3.0
            while u < u1 - 2.0:                                     # 흉벽
                rbox('merlon', at(u, 0.3, h + 2.6), (3.0, 5.0, 2.4), IRON, rz); u += 6.2
        # 버팀 기둥과 숫자
        cells = [(-half + (i + 0.5)*2*half/per) for i in range(per)]
        for i in range(per + 1):
            u = -half + i*2*half/per
            if f == 0 and abs(u) < 10: continue
            rbox('pilaster', at(u, 2.9, h/2), (1.6, 1.4, h), STEEL, rz)
        for u in cells:
            if f == 0 and abs(u) < 9 + size: continue
            p = primes[k_num % len(primes)]; k_num += 1
            number(p, at(u, 3.0, h*0.55), deg, size, 'wall%d' % gate_num)
        # 모서리 망루: 엇갈려 돌린 큐브 더미
        a = math.radians(deg + 22.5); R = ap/math.cos(math.radians(22.5)); x, y = R*math.cos(a), R*math.sin(a)
        z = 0.0
        for j, s in enumerate((11.0, 9.6, 8.2)):
            hh = (h + 9)/3; rbox('tower', (x, y, z + hh/2), (s, s, hh), IRON if j % 2 == 0 else STEEL, a + (0.4*j))
            rbox('tline', (x, y, z + hh - 0.3), (s + 0.4, s + 0.4, 0.5), edge, a + 0.4*j); z += hh
        lathe('tip', (x, y, z), [(3.0, 0), (0.1, 8.0)], STEEL, 4, False); lathe('gem', (x, y, z + 8.0), [(0.05, 0), (1.1, 1.2), (0.05, 2.4)], edge, 6, False)
    # 성문: 두 소수의 곱
    y = -ap
    for sx in (-1, 1):
        rbox('jamb', (sx*11.0, y, (h + 8)/2), (5.0, 9.0, h + 8), STEEL)
        rbox('jline', (sx*8.6, y - 4.6, (h + 2)/2), (0.6, 0.4, h - 2), edge)
        lathe('jtip', (sx*11.0, y, h + 8), [(3.4, 0), (0.1, 6.0)], IRON, 4, False)
    rbox('lintel', (0, y, h + 2.5), (18.0, 7.0, 8.0), IRON); rbox('lline', (0, y - 3.7, h - 1.3), (17.0, 0.4, 0.5), edge)
    number(gate_num, (0, y - 3.8, h + 2.6), 270, 6.4, 'gate')
    for x in range(-7, 8, 2): rbox('bar', (x, y, (h - 2)*0.82), (0.45, 0.45, (h - 2)*0.36), STEEL)   # 반쯤 올라간 쇠창살
    rbox('barh', (0, y, (h - 2)*0.64 + 0.3), (16, 0.5, 0.5), edge)
ring(118, 17, PRIMES[0], 15, BLUE, 6.4, 6)
ring(82, 29, PRIMES[1], 221, PINK, 6.0, 4)
ring(48, 42, PRIMES[2], 3127, BLUE, 4.2, 3)

# ═════ 중심 탑: 숫자 다이얼을 쌓은 자물쇠, 꼭대기에 열쇠 구멍 창 ═════
lathe('base', (0, 0, 0), [(27, 0), (24, 8), (22, 8)], STEEL, 12, False)
z = 8.0
for d in range(6):
    r = 21.0 - d*0.9; off = d*11 + 7
    lathe('gap', (0, 0, z), [(r - 3, 0), (r - 3, 1.6)], PINK if d % 2 else BLUE, 24, False); z += 1.6
    dial = []
    ap = r*math.cos(math.radians(15))
    v = [(r*math.cos(math.radians(30*i + off + 15)), r*math.sin(math.radians(30*i + off + 15)), z + dz) for dz in (0, 11.0) for i in range(12)]
    obj('dial', v, [(i, (i+1) % 12, 12 + (i+1) % 12, 12 + i) for i in range(12)] + [tuple(range(11, -1, -1)), tuple(range(12, 24))], IRON if d % 2 else STEEL)
    for i in range(12):
        deg = 30*i + off + 30
        number((i*3 + d*7) % 10, ((ap + 0.3)*math.cos(math.radians(deg)), (ap + 0.3)*math.sin(math.radians(deg)), z + 5.5), deg, 7.0, 'dial%d' % d)
    z += 11.0
lathe('collar', (0, 0, z), [(15, 0), (21, 3.5), (21, 5.0)], STEEL, 12, False); z += 5.0
HZ = z
rbox('head', (0, 0, HZ + 22), (34, 16, 44), IRON)
for sx in (-1, 1):
    rbox('hedge', (sx*17.2, -8.1, HZ + 22), (0.8, 0.5, 44), PINK)
    rbox('hbutt', (sx*19.0, 0, HZ + 18), (4.0, 11, 36), STEEL); lathe('hbtip', (sx*19.0, 0, HZ + 36), [(3.0, 0), (0.1, 12)], IRON, 4, False)
rbox('htop', (0, 0, HZ + 45), (38, 19, 2.4), STEEL)
obj('roof', [(-18, -9, HZ + 46), (18, -9, HZ + 46), (18, 9, HZ + 46), (-18, 9, HZ + 46), (0, 0, HZ + 72)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], IRON)
for a, b in (((-18, -9), (0, 0)), ((18, -9), (0, 0))): tube('rline', [(a[0], a[1], HZ + 46.3), (0, 0, HZ + 72)], 0.35, BLUE, 5)
lathe('pin', (0, 0, HZ + 72), [(0.05, 0), (1.8, 2.2), (0.05, 4.4)], HOLE, 8, False)
def keyhole(y, grow, m):
    cz = HZ + 28.0; R = 8.0 + grow; bw = 8.6 + grow; bz = HZ + 6.0 - grow
    hw = 3.6 + grow*0.6; a0 = math.asin(hw/R)
    pts = [(-bw, bz), (bw, bz)]
    a = -math.pi/2 + a0
    while a <= 1.5*math.pi - a0 + 1e-6:
        pts.append((R*math.cos(a), cz + R*math.sin(a))); a += (2*math.pi - 2*a0)/28
    obj('keyhole', [(x, y, z_) for x, z_ in pts], [tuple(range(len(pts)))], m)
for y, s in ((-8.3, -1), (8.3, 1)):
    keyhole(y, 1.8, PINK); keyhole(y + s*0.2, 0.0, HOLE)

# ═════ 두 소수 열쇠 탑 ═════
def key(sx, m, prime, teeth):
    x = sx*34.0
    lathe('kbase', (x, 0, 0), [(8, 0), (6.5, 5), (5, 7)], STEEL, 8, False)
    lathe('shaft', (x, 0, 7), [(4.2, 0), (3.8, 113)], IRON, 16, False)
    for zz in (20, 44, 92, 112): lathe('kband', (x, 0, zz), [(4.9, 0), (4.9, 1.2)], m, 16, False)
    cz = 138.0
    tube('bow', [(x + 15*math.cos(2*math.pi*i/40), 0, cz + 17*math.sin(2*math.pi*i/40)) for i in range(41)], 3.6, IRON, 10)
    for rr, hr in ((11.2, 13.2),): tube('bowline', [(x + rr*math.cos(2*math.pi*i/40), -1.0, cz + hr*math.sin(2*math.pi*i/40)) for i in range(41)], 0.55, m, 6)
    tube('bowout', [(x + 18.4*math.cos(2*math.pi*i/40), -1.0, cz + 20.4*math.sin(2*math.pi*i/40)) for i in range(41)], 0.5, m, 6)
    for dx in (-2.4, 2.4): box('vline', (x + dx, -3.6, 62), (0.5, 0.5, 108), m)
    number(prime, (x, -0.6, cz), 270, 9.0 if prime < 100 else 7.0, 'key')
    for k, L in enumerate(teeth):                              # 이(tooth): 중심 탑 쪽으로
        zz = 52 + 6.4*k
        rbox('tooth', (x - sx*(3.0 + L/2), 0, zz), (L, 4.6, 4.6), STEEL)
        rbox('tline', (x - sx*(3.0 + L), 0, zz), (0.6, 4.8, 4.8), m)
        for dz in (-2.3, 2.3): rbox('tedge', (x - sx*(3.0 + L/2), -2.4, zz + dz), (L, 0.3, 0.3), m)
key(-1, BLUE, 53, (7.0, 3.5, 8.0, 5.0, 2.5))
key(1, PINK, 59, (4.0, 8.0, 3.0, 7.0, 6.0))

# ═════ 땅: 회로 바닥과 진입로 ═════
for ap in (133, 100, 65):
    R = ap/math.cos(math.radians(22.5))
    tube('trace', [(R*math.cos(math.radians(292.5 + 45*i)), R*math.sin(math.radians(292.5 + 45*i)), 0.2) for i in range(9)], 0.45, BLUE if ap != 100 else PINK, 4)
for f in range(1, 8):
    deg = math.radians(270 + 45*f + 11)
    a, b = Vector((133*math.cos(deg), 133*math.sin(deg), 0.2)), Vector((180*math.cos(deg), 180*math.sin(deg), 0.2))
    tube('ray', [tuple(a), tuple(a.lerp(b, 0.5)), tuple(a.lerp(b, 0.5) + Vector((6, 6, 0))), tuple(b + Vector((6, 6, 0)))], 0.4, BLUE if f % 2 else PINK, 4)
    box('node', tuple(b + Vector((6, 6, 0.4))), (3.5, 3.5, 0.8), STEEL)
box('road', (0, -105, 0.15), (15, 190, 0.3), PAVE)
for sx, m in ((-1, BLUE), (1, PINK)):
    box('edge', (sx*7.6, -105, 0.4), (0.45, 190, 0.3), m)
    for y in (-142, -162, -182):
        box('pyl', (sx*13, y, 6), (3.6, 3.6, 12), IRON); box('pylcap', (sx*13, y, 12.4), (4.2, 4.2, 0.8), m)
        number((2, 3, 5)[(-y - 142)//20] if sx < 0 else (7, 11, 13)[(-y - 142)//20], (sx*13, y - 1.9, 7), 270, 3.4, 'pylon')

args = sys.argv[sys.argv.index('--')+1:]
import json
os.makedirs(os.path.dirname(args[0]), exist_ok=True)
with open(args[0][:-4] + '_numbers.json', 'w', encoding='utf-8') as fh:
    json.dump({'note': '좌표는 블렌더 기준(m, Z가 위, 정면 -Y). facing은 글자가 바라보는 방향(도).', 'color': '#FFC247', 'labels': LABELS}, fh, ensure_ascii=False, indent=1)
print('LABELS', len(LABELS))
ONLY = os.environ.get('VIEWS', '').split()
views = [('quarter', (-250, -320, 250), (0, 0, 40), 42),
         ('gate', (-16.0, -345.0, 70.0), (0, 0, 72), 38)]
export_and_render('PuzzleFortress', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground='#0B0D13', night=True, after_export=show_numbers)
