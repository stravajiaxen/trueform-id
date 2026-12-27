"""Blender 5.3 -b -P build.py  (add -- draft for fast previews).
Coordinates in the cage tables are lateral distance, forward depth, height.
Rows flow from scalp to chin. Each row ends at the temple or jaw hinge.
"""
import bpy, bmesh, sys, json, math
from math import sin, cos, pi, sqrt
from pathlib import Path
from mathutils import Vector
import numpy as np
out=Path(__file__).resolve().parent
align=out.parent/'Commanding Alignment'
sys.path.insert(0,str(align))
from optimize_head import camera_frame,PARAM_NAMES,SIZE
run=next((align/'Optimization runs').glob('Surface follow-up 2026-12-26*'))
views=json.loads((run/'Fit input.json').read_text())['views']
fit=json.loads((run/'Best fit.json').read_text())['parameters']
draft='draft' in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
def material(name,color,rough=.65):
 m=bpy.data.materials.new(name)
 m.diffuse_color=(*color,1)
 m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=(*color,1)
 bs.inputs['Roughness'].default_value=rough
 return m
clay=material('Fired stone',(.42,.286,.19))
shadow=material('Recess',(.065,.033,.018))
white=material('Eye',(.36,.27,.15),.28)
iris=material('Ochre',(.32,.105,.015),.32)
black=material('Pupil',(.012,.006,.004),.23)
vs=[]; faces=[]; mats=[]; rows=[]; groups={}
def vertex(x,d,z):
 vs.append((x,-d,z))
 return len(vs)-1
def face(ids,m=0):
 faces.append(tuple(ids)); mats.append(m)
def band(a,b,m=0):
 for i in range(len(a)):
  face((a[i-1],a[i],b[i],b[i-1]),m)
def row(xs,ds,zs):
 assert len(xs)==len(ds)==len(zs)==13
 rows.append(list(zip(xs,ds,zs)))
# Upper dome
X=[0,.055,.115,.18,.25,.335,.43,.53,.64,.74,.84,.92,.96]
for z,w,d in [(4.18,.16,.16),(4.13,.37,.37),(4.01,.61,.59),(3.81,.81,.75),(3.58,.94,.86)]:
 row([x*w for x in X],[d*sqrt(max(0,1-(x/.96)**2))-.06 for x in X],[z]*13)
# Forehead, corrugator and lower brow shelf
row(X,[.89,.88,.90,.90,.89,.87,.83,.78,.71,.60,.47,.28,0],
 [3.37,3.37,3.38,3.39,3.41,3.43,3.44,3.44,3.43,3.40,3.37,3.35,3.34])
row(X,[1.015,.97,1.036,1.035,1.014,.986,.94,.88,.79,.68,.52,.30,0],
 [3.19,3.2,3.22,3.23,3.26,3.29,3.31,3.32,3.32,3.29,3.25,3.22,3.21])
row(X,[1.15,1.095,1.19,1.206,1.19,1.15,1.08,1.00,.91,.78,.57,.31,0],
 [3.065,3.07,3.075,3.09,3.12,3.155,3.19,3.215,3.23,3.21,3.15,3.13,3.12])
row(X,[1.21,1.20,1.26,1.29,1.28,1.235,1.18,1.095,.98,.835,.58,.32,0],
 [3.01,3.01,3.005,3.01,3.025,3.055,3.095,3.14,3.17,3.15,3.10,3.06,3.045])
# Eye perimeter spans rows 9..13, columns 3..9
A=[0,.062,.121,.176,.25,.335,.425,.53,.63,.716,.814,.925,.97]
row(A,[1.19,1.185,1.212,1.23,1.23,1.20,1.145,1.055,.965,.844,.60,.33,0],
 [2.965,2.96,2.95,2.946,2.96,2.99,3.03,3.075,3.1,3.09,3.04,3,2.97])
row(A,[1.205,1.18,1.123,1.074,0,0,0,0,0,.81,.64,.37,0],
 [2.91,2.91,2.90,2.891,0,0,0,0,0,3.005,2.98,2.94,2.89])
row(A,[1.246,1.215,1.125,1.01,0,0,0,0,0,.784,.715,.41,0],
 [2.85,2.85,2.848,2.848,0,0,0,0,0,2.935,2.91,2.87,2.81])
row(A,[1.30,1.268,1.17,1.075,0,0,0,0,0,.85,.78,.49,0],
 [2.79,2.79,2.79,2.79,0,0,0,0,0,2.855,2.84,2.805,2.73])
row(A,[1.36,1.32,1.224,1.125,1.065,1.022,1.005,.98,.94,.903,.815,.52,0],
 [2.73,2.73,2.73,2.73,2.743,2.73,2.72,2.735,2.758,2.78,2.77,2.74,2.65])
# Nasal sidewall, wing, cheek high point
B=[0,.072,.137,.195,.25,.306,.35,.405,.516,.68,.83,.945,.99]
row(B,[1.424,1.398,1.316,1.25,1.227,1.166,1.085,1.034,.982,.921,.816,.54,0],
 [2.655,2.66,2.656,2.683,2.695,2.669,2.624,2.59,2.596,2.645,2.67,2.65,2.56])
row(B,[1.49,1.475,1.421,1.375,1.351,1.274,1.151,1.089,.975,.877,.786,.51,0],
 [2.572,2.58,2.621,2.649,2.646,2.604,2.54,2.493,2.48,2.509,2.548,2.56,2.48])
row(B,[1.505,1.474,1.428,0,0,1.29,1.178,1.132,.998,.824,.73,.49,0],
 [2.52,2.537,2.571,0,0,2.533,2.487,2.429,2.38,2.39,2.417,2.455,2.40])
row(B,[1.447,1.407,1.345,1.293,1.257,1.209,1.214,1.19,1.036,.827,.695,.48,0],
 [2.475,2.48,2.505,2.511,2.5,2.477,2.423,2.36,2.298,2.28,2.30,2.35,2.32])
# Muzzle and nasolabial folds
C=[0,.075,.15,.218,.29,.356,.406,.454,.54,.667,.78,.886,.952]
row(C,[1.34,1.341,1.324,1.31,1.291,1.251,1.224,1.178,1.077,.88,.729,.5,0],
 [2.44,2.445,2.447,2.448,2.43,2.37,2.312,2.275,2.228,2.21,2.21,2.26,2.24])
row(C,[1.317,1.337,1.335,1.322,1.296,1.274,1.246,1.188,1.114,.947,.78,.519,0],
 [2.31,2.312,2.31,2.3,2.275,2.239,2.20,2.174,2.16,2.15,2.14,2.17,2.16])
# Continuous vermilion, compressed lip seam and chin
L=[0,.075,.14,.215,.286,.355,.408,.46,.54,.66,.78,.89,.945]
for j,(z,d,fall) in enumerate([(2.194,1.34,.087),(2.156,1.39,.073),(2.119,1.39,.056),(2.104,1.324,.055),(2.092,1.33,.053),(2.077,1.398,.044),(2.036,1.405,.037),(1.99,1.351,.018),(1.952,1.308,0),(1.89,1.36,-.02),(1.766,1.365,-.036),(1.643,1.26,-.05),(1.565,1.06,-.04),(1.534,.705,-.03),(1.531,.344,-.016)]):
 t=j/14
 w=1-.06*t-.74*t**6
 row([x*w for x in L],
 [d,d+.014*(j<4),d-.002,d-.017,d-.04,d-.07,.45*d+.635-.18*t**3,.24*d+.873-.37*t**3,1.149-.58*t**4,.996-.54*t**4,.821-.49*t**4,.544-.36*t**4,0] if j<12 else [d*sqrt(1-(x/.945)**2) for x in L],
 [z,z+.016*(j<4),z+.006*(j<4),z-fall*.13,z-fall*.34,z-fall*.65,z-fall*.92,z-fall,z-fall+.018,z-fall+.026,2.084-.036*j,2.085-.037*j,2.08-.038*j])
# Sculpt the lateral planes continuously past the mouth corner.
for i,r in enumerate(rows):
 for j,(x,d,z) in enumerate(r):
  if i>=14 and j>=8:
   # ease cheek into masseter without propagating the lip seam
   f=np.interp(i,[14,16,18,20,23,27,30,32,34],[0,.38,.76,1,1,1,.93,.6,0])
   target=[1.048,.88,.71,.458,0][j-8]
   d=d*(1-f)+target*f
   z=z*(1-f)+f*(2.34-(i-17)*.044)
   x=x*(1-f)+f*[.565,.688,.808,.903,.946][j-8]
  if 19<=i<=31 and j==7:
   d-=.061
   z=.64*z+.36*(2.34-(i-17)*.044)
  if i in (12,13,14,15,16,17,18) and 6<=j<=11:
   d+=[-.016,.04,.089,.06,-.01,-.045,-.035][i-12]*[.25,.8,1,1,.84,.48][j-6]
  if i in (14,15,16,17,18,19) and 3<=j<=7:
   d+=[.014,.046,.065,.016,.004,.01][i-14]*[.45,.8,1,-.47,.38][j-3]
  if 5<=i<=9 and j<=9:
   d+=[-.015,-.055,.058,.064,.002][i-5]*[.12,.25,.86,1,1,1,1,.93,.7,.38][j]
  if i<5:z-=.06
  if 10<=i<=13 and j<=2:d-=.05
  if 14<=i<=18 and j<=2:z-=.038*(1-j*.35)
  r[j]=(x,d,z)
# Wrap each section around the back of the head. Mirror with shared midline.
holes=[(9,13,3,9),(15,17,2,5)]
grid={}
for i,r in enumerate(rows):
 for j,p in enumerate(r):
  if any(a<i<b and c<j<e for a,b,c,e in holes): continue
  grid[i,j]=vertex(*p)
 w,d,z=r[-1]
 back=np.interp(z,[1.54,1.73,1.97,2.3,2.7,3.32,3.58,3.81,4.01,4.13,4.18],[.20,.5,.74,.96,1.08,1.09,1.02,.92,.73,.5,.22])
 for j in range(1,11):
  th=j*pi/20
  grid[i,12+j]=vertex(w*cos(th),-back*sin(th),z)
# Taper jaw and fair the rear guide curves, protecting the central features.
for (i,j),k in grid.items():
 if i>=17 and j>=7:
  x,y,z=vs[k]
  t=min(1,(j-6)/5)
  lift=np.interp(i,[17,23,28,31,34],[0,.035,.115,.125,0])
  vs[k]=(x*(1-t*lift),y,z+t*lift)
for step in range(10):
 old=np.array(vs)
 for (i,j),k in grid.items():
  if not 1<=i<len(rows)-1 or j<7:continue
  if i<=13 and j<=10:continue
  if i<17 and j<9:continue
  amt=min(.47,(j-6)*.091)
  a,b=grid.get((i-1,j)),grid.get((i+1,j))
  if a is None or b is None: continue
  vs[k]=tuple((1-amt)*old[k]+amt*.5*(old[a]+old[b]))
for i in range(len(rows)-1):
 for j in range(22):
  if any(a<=i<b and c<=j<e for a,b,c,e in holes): continue
  face([grid[i,j],grid[i,j+1],grid[i+1,j+1],grid[i+1,j]],int(i==23 and j<6))
def perimeter(h):
 a,b,c,e=h
 return [grid[i,j] for i,j in ([(a,j) for j in range(c,e)]+[(i,e) for i in range(a,b)]+[(b,j) for j in range(e,c,-1)]+[(i,c) for i in range(b,a,-1)])]
def coord(v):
 x,y,z=vs[v];return np.array([x,-y,z])
# Eyelid margin wraps the globe, followed by rim and socket rings.
eye=perimeter(holes[0])
globe=(.423,.761,2.914)
rad=.241
rings=[[] for _ in range(5)]
for k,id in enumerate(eye):
 a=(k-3)*pi/10
 u,h=sin(a),cos(a)
 x=.43+.171*u
 z=2.914+.034*u+h*(.026 if h>0 else .046)
 def globe_depth(x,z):
  return globe[1]+sqrt(max(.0001,rad**2-(x-globe[0])**2-(z-globe[2])**2))
 d=globe_depth(x,z)
 points=[(x,d-.028,z),(x,d+.009,z)]
 for pad,extra in [(.015,.028),(.039,.028),(.062,.004)]:
  xx=x+pad*u;zz=z+pad*h*(.68 if h>0 else 1)
  dd=globe_depth(xx,zz)+extra
  mix=pad/.062
  dd=max(dd,(1-mix*.67)*d+mix*.67*coord(id)[1]+extra)
  points.append((xx,dd,zz))
 for r,p in zip(rings,points):r.append(vertex(*p))
for r in reversed(rings):
 band(eye,r);eye=r
groups['Orbital rim and eyelids']=sum(rings,[])
# Recessed nostril with an alar rim and blind cavity
nose=perimeter(holes[1])
groups['Alar rim']=[]
for scale,depth in [(1.15,.022),(.96,.021),(.84,-.008),(.71,-.092),(.38,-.125)]:
 ring=[]
 for k,id in enumerate(nose):
  a=(k-1.5)*pi/5
  u,h=sin(a)*scale,cos(a)*scale
  ring.append(vertex(.216+.062*u,1.37-.047*u+.037*h+depth,2.553-.009*u+.031*h-depth*.48))
 band(nose,ring,int(depth<-.03));nose=ring
 groups['Alar rim']+=ring
def cap(r,m=0):
 center=vertex(*np.mean([coord(i) for i in r],axis=0))
 for k in range(0,len(r),2):face([center,r[k-1],r[k],r[(k+1)%len(r)]],m)
cap(nose,1)
for name,lo,hi,l,r in [('Brow',6,9,0,10),('Cheek',13,19,6,11),('Bridge and tip',9,18,0,2),('Muzzle',18,20,0,7),('Lip seam',21,27,0,7)]:
 groups[name]=[v for (i,j),v in grid.items() if lo<=i<=hi and l<=j<=r]
mirror={i:(i if abs(x)<1e-6 else vertex(-x,-y,z)) for i,(x,y,z) in enumerate(vs.copy())}
for f,m in zip(faces.copy(),mats.copy()):face([mirror[v] for v in reversed(f)],m)
for i in [0,len(rows)-1]:
 r=[grid[i,j] for j in range(23)]
 cap(r+[mirror[v] for v in r[-2:0:-1]])
mesh=bpy.data.meshes.new('Anatomical cage')
mesh.from_pydata(vs,[],faces);mesh.update()
head=bpy.data.objects.new('Zoth | Continuous face',mesh)
scene.collection.objects.link(head)
mesh.materials.append(clay);mesh.materials.append(shadow)
for f,m in zip(mesh.polygons,mats): f.material_index=m;f.use_smooth=True
bm=bmesh.new();bm.from_mesh(mesh)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
print('CAGE',len(vs),len(faces),'open edges',sum(not e.is_manifold for e in bm.edges),'non-quads',sum(len(f.verts)!=4 for f in bm.faces))
from mathutils.bvhtree import BVHTree
def check(b):
 b.faces.ensure_lookup_table()
 tree=BVHTree.FromBMesh(b)
 cross=[(a,c) for a,c in tree.overlap(tree) if a<c and not set(b.faces[a].verts).intersection(b.faces[c].verts)]
 print('Crossings',len(cross),[(a,c,tuple(round(t,3) for t in b.faces[a].calc_center_median())) for a,c in cross[:5]])
check(bm)
bm.to_mesh(mesh);bm.free()
for name,indices in groups.items():
 head.vertex_groups.new(name=name).add(indices+[mirror[i] for i in indices],1,'REPLACE')
head.data.use_mirror_x=True
sub=head.modifiers.new('Facial subdivision','SUBSURF')
# One refinement level supports narrower creases without altering the eyelid loops.
bpy.context.view_layer.objects.active=head
head.select_set(True)
sub.levels=1
bpy.ops.object.modifier_apply(modifier=sub.name)
head.shape_key_add(name='Base with narrowed lids')
def gauss(v,w):
 return math.exp(-.5*(v/w)**2)
def smooth(t):
 t=max(0,min(1,t));return t*t*(3-2*t)
def sculpt(region,fn):
 key=head.shape_key_add(name=region,from_mix=False)
 for p in key.data:
  x,y,z=p.co
  dx,dd,dz=fn(abs(x),-y,z)
  p.co=(x+math.copysign(1,x)*dx,y-dd,z+dz)
 key.value=1
def forehead(x,d,z):
 mask=smooth((d-.25)/.55)
 # Soften the leading edge, thicken above the ridge, pinch the inner corners.
 brow=3.01+.30*x
 dd=.083*gauss(z-brow-.15,.115)*gauss(x,.56)-.083*gauss(z-brow,.068)*gauss(x,.34)
 dd+=.035*gauss(z-3.48,.21)*gauss(x,.58)
 dd+=gauss(z-3.135,.133)*(.041*gauss(x-.125,.042)+.029*gauss(x-.056,.034)-.022*gauss(x,.021))
 dd-=.046*gauss(z-brow+.003,.032)*gauss(x-.50,.21)
 return 0,mask*dd,-.035*mask*gauss(z-brow,.077)*gauss(x-.31,.30)
def nose(x,d,z):
 m=smooth((d-.93)/.25)*gauss(z-2.56,.155)
 wing=gauss(x-.259,.089)
 return .16*x*m*gauss(x,.333),m*(.002*wing+.023*gauss(x,.122)+.028*gauss(x,.104)*gauss(z-2.578,.061)),m*(-.050*gauss(x,.134)-.014*wing)
def planes(x,d,z):
 m=smooth((d-.34)/.48)
 bone=gauss(x-.594,.174)
 h=z-(2.64+.35*(x-.44))
 dd=bone*(.068*gauss(h,.086)-.036*gauss(h+.163,.133))
 dd-=.049*gauss(h-.127,.032)*gauss(x-.48,.16)
 # Fold from the wing to the outside of the mouth.
 f=x-(.321+.72*(2.55-z)-.44*(2.55-z)**2)
 dd+=gauss(z-2.30,.181)*(-.067*gauss(f,.046)+.050*gauss(f+.084,.062)+.021*gauss(f-.082,.061))*smooth((x-.25)/.11)
 dd+=.068*gauss(x,.125)*gauss(z-2.733,.109)
 # Indent the fold across the sloping side of the muzzle.
 dx=-.042*gauss(f,.044)*gauss(z-2.286,.153)*smooth((x-.275)/.115)
 return m*dx,m*dd,0
def jaw(x,d,z):
 m=smooth((d-.15)/.72)
 corner=gauss(x-.405,.122)*gauss(z-2.09,.122)
 dd=.098*gauss(x-.42,.19)*gauss(z-1.896,.152)+.06*gauss(x,.39)*gauss(z-1.81,.13)
 dd+=.023*gauss(z-2.16,.041)*gauss(x,.35)-.014*corner
 return -.047*x*gauss(z-1.85,.19),m*dd,m*(.025*gauss(z-2.12,.143)-.028*corner)
for name,fn in [('Brow and furrows',forehead),('Nose width and pitch',nose),('Cheek and muzzle folds',planes),('Lip corners and chin',jaw)]:
 sculpt(name,fn)
sub=head.modifiers.new('Facial subdivision','SUBSURF')
sub.levels=1 if draft else 2;sub.render_levels=sub.levels
test=bmesh.new()
test.from_object(head,bpy.context.evaluated_depsgraph_get())
check(test);test.free()
if 'check' in sys.argv:sys.exit(0)
for side in [-1,1]:
 bpy.ops.mesh.primitive_uv_sphere_add(segments=192,ring_count=128,radius=rad,location=(side*globe[0],-globe[1],globe[2]))
 obj=bpy.context.object;obj.name='Eye L' if side>0 else 'Eye R'
 obj.rotation_euler.x=pi/2
 for mat in [white,iris,black]:obj.data.materials.append(mat)
 for f in obj.data.polygons:
  f.use_smooth=True
  x,z,y=f.center; y=-y
  dist=math.hypot(x+side*.017,z-.004)
  f.material_index=0 if y>0 or dist>.085 else (2 if dist<.044 or dist>.073 else 1)
def light(name,loc,power,size,col):
 data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;data.color=col
 o=bpy.data.objects.new(name,data);scene.collection.objects.link(o)
 o.location=loc;o.rotation_euler=(Vector((0,0,2.65))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
light('Key',(-4,-3,7.5),740,2.6,(1,.91,.78))
light('Fill',(3,-4,3),146,4,(.78,.865,1))
light('Edge',(1,2.5,5),830,3,(1,.86,.69))
scene.world=bpy.data.worlds.new('Slate')
scene.world.color=(.092,.103,.12)
scene.render.engine='CYCLES';scene.cycles.samples=4 if draft else 12
scene.cycles.use_denoising=True;scene.render.film_transparent=True
scene.render.resolution_x,scene.render.resolution_y=SIZE
scene.render.resolution_percentage=100 if draft else 200
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.view_settings.view_transform='AgX'
cams={}
for v,base in views.items():
 params=np.array([fit[('' if v=='commanding' else v+'_')+k] for k in PARAM_NAMES[:5]])
 center,right,up,n,origin,ppu=camera_frame(base,params)
 aim=Vector(center-right*(origin[0]-SIZE[0]/2)/ppu+up*(origin[1]-SIZE[1]/2)/ppu)
 cam=bpy.data.cameras.new(v);cam.type='ORTHO';cam.ortho_scale=max(SIZE)/ppu
 o=bpy.data.objects.new(v,cam);scene.collection.objects.link(o)
 o.location=aim+Vector(n)*14;o.rotation_euler=Vector(-n).to_track_quat('-Z','Y').to_euler()
 cams[v]=o
scene.camera=cams['commanding']
bpy.ops.object.select_all(action='DESELECT')
head.select_set(True);bpy.context.view_layer.objects.active=head
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  sp=area.spaces.active;sp.overlay.show_overlays=False;sp.shading.color_type='MATERIAL'
  sp.region_3d.view_perspective='CAMERA'
scene.render.filepath='//commanding.png'
if not draft:
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(out/'Zoth - Second Study.blend'))
for v,cam in cams.items():
 scene.camera=cam
 scene.render.filepath=str(out/(v+'.png'))
 bpy.ops.render.render(write_still=True)


