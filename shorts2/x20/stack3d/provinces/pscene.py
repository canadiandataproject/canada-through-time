"""X46: which province has the most lakes? Every province and territory rises by its number of 10 ha+ lakes (HydroLAKES).
python3 pscene.py prev 50 8 0,3,5   |   python3 pscene.py full 60 8  (resumes; frames in f/, label positions in track.json)"""
import bpy,json,math,sys,time,os,shapefile,warnings;warnings.filterwarnings('ignore')
from math import radians
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from shapely.geometry import shape,Polygon,box
from shapely.ops import transform
from pyproj import Transformer
from bpy_extras.object_utils import world_to_camera_view as wc
D=os.getcwd();L=json.load(open('prov.json'));R=4.4;H=2.5/L['Nunavut']
T=Transformer.from_crs(4326,"+proj=laea +lat_0=62 +lon_0=-95 +units=km",always_xy=True);K=1/1000
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
def base(n,r):M=bpy.data.materials.new(n);M.use_nodes=True;b=M.node_tree.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=r;return M,b,M.node_tree
def tex(t,n,cs='sRGB'):i=t.nodes.new('ShaderNodeTexImage');i.image=bpy.data.images.load(f'{D}/p/{n}.png',check_existing=True);i.image.colorspace_settings.name=cs;i.extension='EXTEND';return i
def top(n,g,tint=(1,1,1),k=0):
    M,b,t=base(n,.62);i=tex(t,'land');r,o=mixc(t,(0,0,0),tint);r.inputs[0].default_value=k;c=[x for x in r.inputs if x.type=='RGBA'];t.links.new(i.outputs[0],c[0]);t.links.new(o,b.inputs['Base Color'])
    c=tex(t,'cov','Non-Color');m=t.nodes.new('ShaderNodeMath');m.operation='MULTIPLY';m.inputs[1].default_value=g;t.links.new(c.outputs[0],m.inputs[0]);t.links.new(m.outputs[0],b.inputs['Emission Strength']);b.inputs['Emission Color'].default_value=(.01,.30,1,1);return M
def mixc(t,lo,hi):
    r=t.nodes.new('ShaderNodeMix');r.data_type='RGBA';c=[x for x in r.inputs if x.type=='RGBA'];c[0].default_value=(*lo,1);c[1].default_value=(*hi,1);return r,[x for x in r.outputs if x.type=='RGBA'][0]
def water(n,lo,hi,em):
    M,b,t=base(n,.09);l=t.links.new;tc=t.nodes.new('ShaderNodeTexCoord');s=t.nodes.new('ShaderNodeSeparateXYZ');l(tc.outputs['Object'],s.inputs[0]);p=t.nodes.new('ShaderNodeMath');p.operation='POWER';p.inputs[1].default_value=1.6;l(s.outputs[2],p.inputs[0]);r,o=mixc(t,lo,hi);l(p.outputs[0],r.inputs[0])
    g=t.nodes.new('ShaderNodeNewGeometry');mp=t.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(14,14,4);l(g.outputs['Position'],mp.inputs[0]);z=t.nodes.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=2.2;z.inputs['Detail'].default_value=1.5;l(mp.outputs[0],z.inputs['Vector']);bp=t.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.3;bp.inputs['Distance'].default_value=.02;l(z.outputs[0],bp.inputs['Height']);l(bp.outputs[0],b.inputs['Normal'])
    l(o,b.inputs['Base Color']);l(o,b.inputs['Emission Color']);q=t.nodes.new('ShaderNodeMapRange');q.inputs[3].default_value=em*.35;q.inputs[4].default_value=em;l(p.outputs[0],q.inputs[0]);l(q.outputs[0],b.inputs['Emission Strength']);return M
LAND,DIM=top('land',.5),top('dim',0,(.02,.05,.09),.72);W1=water('w',(.0,.03,.16),(.005,.26,.82),.24);WN=water('wn',(.12,.0,.02),(.75,.03,.06),.22)
sea,b,t=base('sea',.28);b.inputs['Base Color'].default_value=(.004,.022,.055,1)
g=t.nodes.new('ShaderNodeNewGeometry');z=t.nodes.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=22;t.links.new(g.outputs['Position'],z.inputs['Vector']);bp=t.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.15;bp.inputs['Distance'].default_value=.01;t.links.new(z.outputs[0],bp.inputs['Height']);t.links.new(bp.outputs[0],b.inputs['Normal'])
OB={}
def add(nm,geo,h,mats,tol,mn):
    vs=[];fs=[];ms=[]
    for p in getattr(geo,'geoms',[geo]):
        q=transform(T.transform,p).simplify(tol).buffer(0)
        for w in getattr(q,'geoms',[q]):
            if w.is_empty or w.area<mn:continue
            rs=[list(w.exterior.coords)[:-1]]+[list(r.coords)[:-1] for r in w.interiors if Polygon(r).area>900];tri=tessellate_polygon([[Vector((x*K,y*K,0)) for x,y in r] for r in rs]);fl=[c for r in rs for c in r];b0=len(vs);m=len(fl)
            vs+=[(x*K,y*K,1) for x,y in fl]+[(x*K,y*K,0) for x,y in fl]
            for t in tri:
                a,b_,c=[vs[b0+i] for i in t];cr=(b_[0]-a[0])*(c[1]-a[1])-(b_[1]-a[1])*(c[0]-a[0]);t=t if cr>0 else t[::-1];fs.append([b0+i for i in t]);ms.append(0)
            o=0
            for r in rs:
                for i in range(len(r)):j=(i+1)%len(r);fs.append((b0+o+i,b0+o+j,b0+m+o+j,b0+m+o+i));ms.append(1)
                o+=len(r)
    me=bpy.data.meshes.new(nm);me.from_pydata(vs,[],fs);[me.materials.append(x) for x in mats];uv=me.uv_layers.new()
    for p,k in zip(me.polygons,ms):
        p.material_index=k
        for li in p.loop_indices:x,y,_=vs[me.loops[li].vertex_index];uv.data[li].uv=((x+R)/(2*R),(y+R)/(2*R))
    ob=bpy.data.objects.new(nm,me);S.collection.objects.link(ob);OB[nm]=(ob,h)
for x in shapefile.Reader('admin_1_states_provinces/ne_10m_admin_1_states_provinces.shp').iterShapeRecords():
    if x.record['admin']=='Canada':n=x.record['name'];add(n,shape(x.shape.__geo_interface__),.02+L[n]*H,(LAND,W1),3,120)
for x in shapefile.Reader('admin_0_countries/ne_10m_admin_0_countries.shp').iterShapeRecords():
    if x.record['ADMIN'] in('United States of America','Greenland'):add(x.record['ADMIN'],shape(x.shape.__geo_interface__).intersection(box(-170,20,-15,84)),.015,(DIM,DIM),6,400)
bpy.ops.mesh.primitive_plane_add(size=300);bpy.context.object.data.materials.append(sea)
W=bpy.data.worlds.new('w');S.world=W;W.use_nodes=True;bg=W.node_tree.nodes['Background'];bg.inputs[0].default_value=(.0032,.0205,.055,1);bg.inputs[1].default_value=1
bpy.ops.object.light_add(type='SUN',rotation=(radians(46),radians(-24),radians(18)));o=bpy.context.object;o.data.energy=4.4;o.data.color=(1,.93,.82);o.data.angle=.04
bpy.ops.object.light_add(type='AREA',location=(-3.5,-5,2.6));o=bpy.context.object;o.data.energy=120;o.data.size=3;o.data.color=(.6,.82,1);o.rotation_euler=(Vector((0,0,1))-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.lens=40;cam.data.clip_start=.02;S.camera=cam
ss=lambda x:(lambda x:x*x*x*(x*(6*x-15)+10))(max(0,min(1,x)))
XY=lambda lo,la:(lambda q:(q[0]*K,q[1]*K))(T.transform(lo,la))
# when each one rises (start, seconds, start height share)
RISE={'Québec':(7.0,1.5,0),'Nunavut':(9.5,2.1,0),'Northwest Territories':(9.7,1.9,0)}
KF=[(0,(.55,-6.9,2.7),(.15,-.3,.5)),(1.9,(.1,-6.3,2.6),(.0,-.35,.4)),(3.0,(-1.25,-2.75,1.25),(-1.3,-.72,.02)),(4.0,(-1.15,-2.7,1.2),(-1.25,-.72,.03)),(4.7,(-.35,-2.9,1.35),(-.3,-.75,.2)),(5.5,(-.2,-2.85,1.35),(-.15,-.75,.22)),(6.7,(.9,-3.9,1.9),(.75,-1.0,.35)),(7.3,(1.0,-4.2,2.0),(.95,-.9,.5)),(8.9,(1.15,-5.2,2.7),(.95,-.5,.85)),(9.6,(.7,-6.2,3.4),(.35,-.3,1.0)),(11.6,(.1,-7.9,4.7),(.05,0,1.2)),(12.6,(.0,-8.5,5.2),(.05,0,1.15)),(15,(-.25,-8.4,5.1),(.05,0,1.15))]
def camera(t):
    for (a,p,q),(b,r,s) in zip(KF,KF[1:]):
        if t<=b:break
    u=ss((t-a)/(b-a));return Vector(p).lerp(Vector(r),u),Vector(q).lerp(Vector(s),u)
AN={'Alberta':(-114.6,54.6),'British Columbia':(-124.2,54.6),'Saskatchewan':(-106,54.4),'Manitoba':(-97.5,54.6),'Ontario':(-86.5,50.6),'Québec':(-72.5,52.8),'Nunavut':(-97,65),'Northwest Territories':(-120,64.5)}
def setf(t):
    d={}
    for n,(o,h) in OB.items():
        if n in RISE:a,w,_=RISE[n];r=ss((t-a)/w);z=.02+(h-.02)*r;d['r_'+n]=r
        elif h<.016:z=h
        else:z=h*(.6+.4*ss(t/1.5+.15))
        o.scale.z=z
    l,q=camera(t);cam.location=l;cam.rotation_euler=(q-l).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update()
    for k,(lo,la) in AN.items():x,y=XY(lo,la);p=wc(S,cam,Vector((x,y,OB[k][0].scale.z)));d[k]=[p.x,1-p.y,p.z]
    return d
S.render.engine='CYCLES';S.cycles.use_denoising=True;S.cycles.max_bounces=2;S.cycles.diffuse_bounces=1;S.cycles.glossy_bounces=2;S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.06;S.cycles.use_light_tree=False;S.cycles.denoising_prefilter='FAST';S.render.use_persistent_data=True
S.render.resolution_x,S.render.resolution_y=1080,1920;S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.view_settings.exposure=.25;S.render.image_settings.file_format='JPEG';S.render.image_settings.quality=95
FPS,DUR=30,15.0
mode,pct,sm=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);S.render.resolution_percentage=pct;S.cycles.samples=sm
if mode=='prev':
    for t in map(float,sys.argv[4].split(',')):setf(t);S.render.filepath=f'{D}/{os.environ.get("PV","pv")}/{t:05.2f}.jpg';q=time.time();bpy.ops.render.render(write_still=True);print('SECS',t,round(time.time()-q,1),flush=True)
elif mode=='track':json.dump([setf(i/FPS) for i in range(int(FPS*DUR))],open('track.json','w'))
else:
    for i in range(int(FPS*DUR)):
        p=f'{D}/f/{i:04d}.jpg'
        if os.path.exists(p):continue
        setf(i/FPS);S.render.filepath=p;bpy.ops.render.render(write_still=True)
