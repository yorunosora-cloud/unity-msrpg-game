"""바이오스 누각: 중국식 목조 + 서양식 석조 아치.  실행: blender -b -P bios_pavilion.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
SCALE = 3.0 / 2.7        # 정문 높이(2.7m)를 캐릭터 2m의 1.5배인 3.0m로
STONE = mat('Stone', '#E6E0D0'); STONE2 = mat('StoneShade', '#C4BCA8')
RED = mat('Lacquer', '#A8362C', 0.6); WOOD = mat('DarkWood', '#5A3A28')
JADE = mat('JadeTile', '#2F8F6E', 0.45); UNDER = mat('Eave', '#3B5E4C')
GOLD = mat('Gold', '#D4AF45', 0.35, 0.8); WALL = mat('Plaster', '#F2E8D0')
PAPER = mat('Window', '#F6D590', 0.9); LEAF = mat('Leaf', '#5E9E3C'); BLOSSOM = mat('Blossom', '#E98BA6')

# 기단과 계단
box('base1', (0,0,0.25), (10.4,9.0,0.5), STONE2, 0.08)
box('base2', (0,0,0.70), (9.6,8.2,0.4), STONE, 0.08)
for i in range(5):
    box('step', (0, -4.5 - 0.32*(4-i) + 0.16, 0.09*(i+1)), (3.0, 0.34, 0.18*(i+1)), STONE, 0.03)
for sx in (-1.75, 1.75):
    box('stair_side', (sx, -5.0, 0.45), (0.35, 1.6, 0.9), STONE2, 0.06)
    lathe('stair_knob', (sx, -5.65, 0.9), [(0.18,0),(0.24,0.14),(0.12,0.32),(0.03,0.4)], STONE)

Z = 0.9; H1 = 3.2

def column(x, y, z, h, r=0.2):
    lathe('col_base', (x,y,z), [(r*1.6,0),(r*1.6,0.14),(r*1.15,0.3)], STONE, 12)
    lathe('col', (x,y,z+0.3), [(r,0),(r*0.92,h-0.55)], RED, 12)
    lathe('col_ring', (x,y,z+h-0.25), [(r*1.1,0),(r*1.1,0.1)], GOLD, 12)
    box('bracket1', (x,y,z+h-0.07), (0.62,0.62,0.14), WOOD)
    box('bracket2', (x,y,z+h+0.06), (0.95,0.95,0.12), RED)

xs = [-4.1, -1.55, 1.55, 4.1]; ys = [-3.4, 3.4]
for x in xs:
    for y in ys: column(x, y, Z, H1)
for y in (0.0,):
    for x in (-4.1, 4.1): column(x, y, Z, H1)

# 안쪽 석벽 + 반원 아치
def arch(origin, along, out, width, spring, material, thick=0.24):
    o = Vector(origin); a = Vector(along); n = Vector(out); r = width/2
    for side in (-1, 1):
        c = o + a*side*(r+0.09)
        box('jamb', (c.x, c.y, o.z + spring/2), (abs(a.x)*0.2+abs(n.x)*thick, abs(a.y)*0.2+abs(n.y)*thick, spring), material, 0.02)
    N = 11
    for i in range(N):
        t0 = math.pi*i/N; t1 = math.pi*(i+1)/N
        def p(t, rad, d): return o + a*(-math.cos(t)*rad) + Vector((0,0,spring + math.sin(t)*rad)) + n*d
        hi = r + (0.34 if i == N//2 else 0.22)
        v = [p(t0,r,0), p(t1,r,0), p(t1,hi,0), p(t0,hi,0), p(t0,r,thick), p(t1,r,thick), p(t1,hi,thick), p(t0,hi,thick)]
        obj('voussoir', v, [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], material if i % 2 == 0 else STONE2)
    pts = [o + n*0.03 + a*(-math.cos(math.pi*i/12)*r) + Vector((0,0,spring+math.sin(math.pi*i/12)*r)) for i in range(13)]
    pts = [o + n*0.03 - a*r] + pts + [o + n*0.03 + a*r]
    obj('opening', pts, [tuple(range(len(pts)))], WOOD if width > 1.8 else PAPER)
    for k in (-0.5, 0, 0.5):
        h = spring + math.sqrt(max(0, 1-k*k))*r
        c = o + a*(k*r) + n*0.07
        tube('mullion', [(c.x,c.y,o.z+0.05), (c.x,c.y,o.z+h-0.05)], 0.035, GOLD if width > 1.8 else WOOD)
    l = o + n*0.07 - a*r; rr = o + n*0.07 + a*r
    tube('transom', [(l.x,l.y,o.z+spring),(rr.x,rr.y,o.z+spring)], 0.045, WOOD)

box('core', (0,0.2,Z+H1/2), (6.8,5.2,H1), WALL)
arch((0,-2.45,Z), (1,0,0), (0,-1,0), 2.2, 1.6, STONE)
for x in (-2.4, 2.4): arch((x,-2.45,Z+0.6), (1,0,0), (0,-1,0), 1.1, 1.1, STONE, 0.18)
for x, nx in ((-3.45,-1), (3.45,1)):
    for y in (-1.0, 1.4): arch((x,y,Z+0.6), (0,1,0), (nx,0,0), 1.2, 1.1, STONE, 0.18)
for x in (-2.2, 0, 2.2): arch((x,2.85,Z+0.6), (1,0,0), (0,1,0), 1.1, 1.1, STONE, 0.18)

def beam_ring(z, hw, hd, material, t=0.22, h=0.24):
    for y in (-hd, hd): box('beam', (0,y,z), (2*hw+t, t, h), material)
    for x in (-hw, hw): box('beam', (x,0,z), (t, 2*hd-t, h), material)

beam_ring(Z+H1+0.22, 4.1, 3.4, RED, 0.3, 0.3)
beam_ring(Z+H1+0.42, 4.15, 3.45, GOLD, 0.36, 0.08)
for i in range(-9, 10):
    for y in (-3.62, 3.62): box('dentil', (i*0.45, y, Z+H1+0.55), (0.18, 0.4, 0.16), WOOD)
for i in range(-7, 8):
    for x in (-4.32, 4.32): box('dentil', (x, i*0.45, Z+H1+0.55), (0.4, 0.18, 0.16), WOOD)

R1 = Z+H1+0.62
curved_roof('roof1', R1, 5.7, 5.0, 3.3, 2.6, 1.35, 0.85, JADE, UNDER, GOLD, 16)

# 2층
Z2 = R1 + 1.25; H2 = 2.3
box('floor2', (0,0,Z2+0.1), (6.6,5.3,0.2), WOOD, 0.04)
box('core2', (0,0,Z2+0.2+H2/2), (4.6,3.5,H2), WALL)
for x in (-2.45, -0.85, 0.85, 2.45):
    for y in (-1.9, 1.9): column(x, y, Z2+0.2, H2, 0.13)
for y, ny in ((-1.76,-1), (1.76,1)):
    arch((0,y,Z2+0.55), (1,0,0), (0,ny,0), 1.0, 0.9, RED, 0.12)
    for x in (-1.6, 1.6): arch((x,y,Z2+0.65), (1,0,0), (0,ny,0), 0.8, 0.8, RED, 0.1)
for x, nx in ((-2.31,-1), (2.31,1)):
    arch((x,0,Z2+0.6), (0,1,0), (nx,0,0), 1.2, 0.9, RED, 0.12)
# 난간
for x0, y0, x1, y1 in ((-3.15,-2.5,3.15,-2.5),(3.15,-2.5,3.15,2.5),(3.15,2.5,-3.15,2.5),(-3.15,2.5,-3.15,-2.5)):
    a = Vector((x0,y0,0)); b = Vector((x1,y1,0)); n = int((b-a).length/0.55)
    for i in range(n+1):
        p = a.lerp(b, i/n); box('post', (p.x,p.y,Z2+0.55), (0.1,0.1,0.7), RED)
    for hz in (0.5, 0.92):
        tube('rail', [(x0,y0,Z2+hz),(x1,y1,Z2+hz)], 0.055, RED if hz < 0.7 else GOLD)

beam_ring(Z2+H2+0.42, 2.45, 1.9, RED, 0.26, 0.26)
for i in range(-5, 6):
    for y in (-2.08, 2.08): box('dentil', (i*0.45, y, Z2+H2+0.62), (0.18, 0.34, 0.14), WOOD)
R2 = Z2+H2+0.68
curved_roof('roof2', R2, 3.7, 3.1, 1.1, 0.1, 1.9, 0.8, JADE, UNDER, GOLD, 12)
top = R2 + 1.9
lathe('finial', (0,0,top), [(0.42,0),(0.22,0.2),(0.34,0.45),(0.3,0.62),(0.1,0.78),(0.16,0.92),(0.05,1.1),(0.02,1.5)], GOLD)
for sx in (-1.1, 1.1):
    lathe('ridge_end', (sx,0,top), [(0.2,0),(0.26,0.2),(0.1,0.45),(0.03,0.62)], GOLD, 10)

# 현판과 등
box('plaque', (0,-3.62,Z+H1+0.05), (1.7,0.12,0.62), WOOD, 0.03)
box('plaque_in', (0,-3.70,Z+H1+0.05), (1.45,0.04,0.42), GOLD, 0.01)
for x in (-2.8, 2.8):
    tube('cord', [(x,-3.55,Z+H1),(x,-3.55,Z+H1-0.45)], 0.02, WOOD)
    lathe('lantern', (x,-3.55,Z+H1-1.05), [(0.12,0),(0.27,0.12),(0.3,0.3),(0.27,0.48),(0.12,0.6)], mat('Lantern', '#D8452F', 0.5), 12)
    lathe('lantern_cap', (x,-3.55,Z+H1-0.45), [(0.15,0),(0.1,0.08)], GOLD, 12)

# 덩굴과 꽃(생명과학 대륙)
def leaf(p, s, material=LEAF):
    lathe('leaf', (p[0],p[1],p[2]-s*0.4), [(0.02,0),(s,s*0.3),(s*0.7,s*0.7),(0.02,s*0.9)], material, 6, False)
for x, turns in ((-4.1, 1), (4.1, -1)):
    pts = []
    for i in range(61):
        k = i/60; t = turns*k*math.pi*5
        pts.append((x + 0.25*math.cos(t), -3.4 + 0.25*math.sin(t), Z + 0.1 + k*(H1-0.3)))
    tube('vine', pts, 0.04, LEAF)
    for i in range(0, 61, 3):
        leaf(pts[i], 0.14)
        if i % 12 == 6: leaf((pts[i][0], pts[i][1]-0.1, pts[i][2]+0.08), 0.11, BLOSSOM)
for x in (-4.9, 4.9):
    lathe('pot', (x,-4.1,0.5), [(0.28,0),(0.42,0.35),(0.34,0.55),(0.4,0.62)], STONE2, 12)
    for k in range(14):
        a = k*2.4; r = 0.3*((k % 5)/5)
        leaf((x + r*math.cos(a), -4.1 + r*math.sin(a), 1.25 + (k % 4)*0.13), 0.22, BLOSSOM if k % 5 == 0 else LEAF)

# ── 내보내기와 미리보기 ─────────────────────────────────────────
args = sys.argv[sys.argv.index('--')+1:]
fbx, shots = args[0], args[1]
os.makedirs(os.path.dirname(fbx), exist_ok=True); os.makedirs(shots, exist_ok=True)
sc = bpy.context.scene
for o in sc.objects: o.select_set(True)
bpy.context.view_layer.objects.active = next(o for o in sc.objects if o.type == 'MESH')
bpy.ops.object.convert(target='MESH')          # 곡선·수정자를 실제 면으로
bpy.ops.object.join()
model = bpy.context.view_layer.objects.active; model.name = 'BiosPavilion'
sc.cursor.location = (0,0,0); bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
model.scale = (SCALE, SCALE, SCALE); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
model.data.calc_loop_triangles()
print('TRIANGLES', len(model.data.loop_triangles), 'SIZE', tuple(round(d,1) for d in model.dimensions))
bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, apply_scale_options='FBX_SCALE_ALL',
                         axis_forward='-Z', axis_up='Y', bake_space_transform=True, mesh_smooth_type='FACE')

sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.0; sun.data.color = (1.0, 0.95, 0.86); sun.data.angle = 0.03
sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = srgb('#AFCFF0'); bg.inputs['Strength'].default_value = 0.85
box('ground', (0,0,-0.06), (200,200,0.1), mat('Grass', '#7FA65A'))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 55
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = 900, 900
for name, pos, look in (('front', (0,-30,7.5), (0,0,4.6)), ('quarter', (19,-24,11), (0,0,4.3)), ('close', (9,-13,4), (0.5,-2,3.6))):
    pos = tuple(v*SCALE for v in pos); look = tuple(v*SCALE for v in look)
    cam.location = pos
    cam.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(shots, name + '.png')
    bpy.ops.render.render(write_still=True)
