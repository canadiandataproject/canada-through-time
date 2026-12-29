import bpy,json,math,sys,time,os
from math import radians
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from shapely.geometry import shape,Polygon
from shapely.ops import transform
from pyproj import Transformer
import warnings;warnings.filterwarnings('ignore')
L=json.load(open('/home/claude/lakes/lakes.json'));H=7.5/L['Canada'];REST=sum(L.values())-L['Canada']
G=json.load(open('/home/claude/canada-through-time/data/raw/naturalearth/ne_50m_admin_0_countries.geojson'))['features']
la0,lo0,R=66,-92,11.5
T=Transformer.from_crs(4326,f"+proj=laea +lat_0={la0} +lon_0={lo0} +units=km",always_xy=True);K=1/1000
AL={'Czechia':'Czech Republic','Republic of the Congo':'Republic of Congo','North Macedonia':'Macedonia','Guinea-Bissau':'Guinea Bissau','eSwatini':'Swaziland','Cabo Verde':'Cape Verde'}
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
def base(n,r):
    M=bpy.data.materials.new(n);M.use_nodes=True;b=M.node_tree.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=r;return M,b,M.node_tree

IM=lambda n,cs='sRGB':(lambda i:(setattr(i.colorspace_settings,'name',cs),i)[1])(bpy.data.images.load(f'/home/claude/x39/{n}.png'))
def tex(t,n,cs='sRGB'):i=t.nodes.new('ShaderNodeTexImage');i.image=IM(n,cs);i.extension='EXTEND';return i
def top(n,g):
    M,b,t=base(n,.62);i=tex(t,n);t.links.new(i.outputs[0],b.inputs['Base Color']);c=tex(t,'cov','Non-Color');m=t.nodes.new('ShaderNodeMath');m.operation='MULTIPLY';m.inputs[1].default_value=g;t.links.new(c.outputs[0],m.inputs[0]);t.links.new(m.outputs[0],b.inputs['Emission Strength']);b.inputs['Emission Color'].default_value=(.01,.30,1,1);return M
def mixc(t,lo,hi):
    r=t.nodes.new('ShaderNodeMix');r.data_type='RGBA';c=[x for x in r.inputs if x.type=='RGBA'];c[0].default_value=(*lo,1);c[1].default_value=(*hi,1);return r,[x for x in r.outputs if x.type=='RGBA'][0]
def water(n,lo,hi,em):
    # glassy water wall: deep at the foot, lit near its own surface (object z runs 0..1), faint ripples
    M,b,t=base(n,.09);L_=t.links.new;tc=t.nodes.new('ShaderNodeTexCoord');s_=t.nodes.new('ShaderNodeSeparateXYZ');L_(tc.outputs['Object'],s_.inputs[0])
    p=t.nodes.new('ShaderNodeMath');p.operation='POWER';p.inputs[1].default_value=1.6;L_(s_.outputs[2],p.inputs[0]);r,o=mixc(t,lo,hi);L_(p.outputs[0],r.inputs[0])
    g=t.nodes.new('ShaderNodeNewGeometry');mp=t.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(5,5,1.6);L_(g.outputs['Position'],mp.inputs[0]);nz=t.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=2.2;nz.inputs['Detail'].default_value=1.5;L_(mp.outputs[0],nz.inputs['Vector'])
    bp=t.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.35;bp.inputs['Distance'].default_value=.05;L_(nz.outputs[0],bp.inputs['Height']);L_(bp.outputs[0],b.inputs['Normal'])
    L_(o,b.inputs['Base Color']);L_(o,b.inputs['Emission Color']);mr=t.nodes.new('ShaderNodeMapRange');mr.inputs[1].default_value=.0;mr.inputs[3].default_value=em*.35;mr.inputs[4].default_value=em;L_(p.outputs[0],mr.inputs[0]);L_(mr.outputs[0],b.inputs['Emission Strength']);return M
green,red=top('land2',.35),top('red2',.55);wat=water('w',(.001,.035,.16),(.005,.24,.74),.20);watC=water('wc',(.0,.025,.17),(.005,.25,.88),.24);watR=water('wr',(.005,.10,.17),(.03,.46,.52),.20)
HZ=(.018,.075,.20)
sea,b,t=base('sea',.30);i=tex(t,'sea2');vm=t.nodes.new('ShaderNodeNewGeometry');mp=t.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1/(2*R),)*3;mp.inputs['Location'].default_value=(.5,.5,0);t.links.new(vm.outputs['Position'],mp.inputs[0]);t.links.new(mp.outputs[0],i.inputs[0]);t.links.new(i.outputs[0],b.inputs['Base Color'])
nz=t.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=9;nz.inputs['Detail'].default_value=1;t.links.new(vm.outputs['Position'],nz.inputs['Vector']);bp=t.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.18;bp.inputs['Distance'].default_value=.03;t.links.new(nz.outputs[0],bp.inputs['Height']);t.links.new(bp.outputs[0],b.inputs['Normal'])
cd=t.nodes.new('ShaderNodeCameraData');mr=t.nodes.new('ShaderNodeMapRange');mr.inputs[1].default_value=18;mr.inputs[2].default_value=70;t.links.new(cd.outputs['View Distance'],mr.inputs[0]);em=t.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(*HZ,1);mx=t.nodes.new('ShaderNodeMixShader');out=t.nodes['Material Output'];t.links.new(mr.outputs[0],mx.inputs[0]);t.links.new(b.outputs[0],mx.inputs[1]);t.links.new(em.outputs[0],mx.inputs[2]);t.links.new(mx.outputs[0],out.inputs[0])
def clip(g):
    for p in getattr(g,'geoms',[g]):
        c=p.representative_point();a,b=radians(la0),radians(c.y)
        if math.acos(max(-1,min(1,math.sin(a)*math.sin(b)+math.cos(a)*math.cos(b)*math.cos(radians(c.x-lo0)))))<radians(88):yield p
OB={}
for f in G:
    nm=f['properties']['ADMIN'];n2=f['properties']['NAME_LONG'];v=L.get(AL.get(nm,nm),L.get(AL.get(n2,n2),0));can=nm=='Canada';vs=[];fs=[];ms=[]
    for p in clip(shape(f['geometry'])):
        q=transform(T.transform,p).simplify(6 if can else 9)
        if q.is_empty or q.area<(200 if can else 500):continue
        q=q.buffer(0)
        for w in getattr(q,'geoms',[q]):
            rs=[list(w.exterior.coords)[:-1]]+[list(r.coords)[:-1] for r in w.interiors if Polygon(r).area>2000];tri=tessellate_polygon([[Vector((x*K,y*K,0)) for x,y in r] for r in rs]);fl=[c for r in rs for c in r];b0=len(vs);m=len(fl)
            vs+=[(x*K,y*K,1) for x,y in fl]+[(x*K,y*K,0) for x,y in fl]
            for t in tri:
                a,b_,c=[vs[b0+i] for i in t];cr=(b_[0]-a[0])*(c[1]-a[1])-(b_[1]-a[1])*(c[0]-a[0]);t=t if cr>0 else t[::-1];fs.append([b0+i for i in t]);ms.append(0)
            o=0
            for r in rs:
                for i in range(len(r)):j=(i+1)%len(r);fs.append((b0+o+i,b0+o+j,b0+m+o+j,b0+m+o+i));ms.append(1)
                o+=len(r)
    if not vs:continue
    me=bpy.data.meshes.new(nm);me.from_pydata(vs,[],fs);me.materials.append(red if can else green);me.materials.append(watC if can else wat);uv=me.uv_layers.new()
    for p,k in zip(me.polygons,ms):
        p.material_index=k
        for li in p.loop_indices:x,y,_=vs[me.loops[li].vertex_index];uv.data[li].uv=((x+R)/(2*R),(y+R)/(2*R))
    ob=bpy.data.objects.new(nm,me);S.collection.objects.link(ob);OB[nm]=(ob,.035+v*H)
bpy.ops.mesh.primitive_plane_add(size=160);bpy.context.object.data.materials.append(sea)
EX=(4.35,-2.7);bpy.ops.mesh.primitive_cylinder_add(radius=.95,depth=1,vertices=96,location=(*EX,.5));cy=bpy.context.object;cy.data.materials.append(watR)
for v in cy.data.vertices:v.co.z+=.5
cy.location.z=0;[setattr(p,'use_smooth',abs(p.normal.z)<.5) for p in cy.data.polygons]
W=bpy.data.worlds.new('w');S.world=W;W.use_nodes=True;t=W.node_tree;bg=t.nodes['Background'];g=t.nodes.new('ShaderNodeTexCoord');sp=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(g.outputs['Generated'],sp.inputs[0]);mr=t.nodes.new('ShaderNodeMapRange');mr.inputs[1].default_value=0;mr.inputs[2].default_value=.24;t.links.new(sp.outputs[2],mr.inputs[0]);pw=t.nodes.new('ShaderNodeMath');pw.operation='POWER';pw.inputs[1].default_value=.55;t.links.new(mr.outputs[0],pw.inputs[0]);r,o=mixc(t,HZ,(.001,.003,.016));t.links.new(pw.outputs[0],r.inputs[0]);t.links.new(o,bg.inputs[0]);bg.inputs[1].default_value=1.0
bpy.ops.object.light_add(type='SUN',rotation=(radians(46),radians(-24),radians(18)));bpy.context.object.data.energy=4.6;bpy.context.object.data.color=(1,.93,.82);bpy.context.object.data.angle=.04
bpy.ops.object.light_add(type='AREA',location=(-9,-12,6));a=bpy.context.object;a.data.energy=900;a.data.size=8;a.data.color=(.6,.82,1);a.rotation_euler=(Vector((0,0,3))-a.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.lens=40;cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=.42;S.camera=cam
ss=lambda x:(lambda x:x*x*x*(x*(6*x-15)+10))(max(0,min(1,x)))
def rise(t):   # Canada height 0..1
    return ss((t-10.0)/3.6)
KF=[(0,(1.2,-14.2,8.6),(.35,.2,.35)),(1.9,(1.0,-13.2,8.2),(.4,.4,.35)),(3.0,(4.5,.1,2.9),(2.75,3.25,.05)),(4.7,(4.9,.6,2.5),(2.8,3.35,.05)),(5.8,(2.0,-2.6,3.9),(.8,6.2,.75)),(7.0,(1.2,-2.3,3.7),(.5,6.2,.8)),(8.1,(-.9,-9.0,4.6),(-.55,-2.6,.35)),(9.3,(-.3,-9.4,4.7),(-.3,-2.3,.35)),(10.2,(.9,-10.4,4.4),(.2,-.8,1.0)),(12.3,(1.0,-10.3,4.0),(.2,-.8,1.25)),(14.6,(1.9,-15.6,10.4),(.35,-.3,4.6)),(15.7,(2.6,-18.6,11.8),(1.35,-.4,3.5)),(19.4,(1.0,-19.0,11.2),(1.35,-.4,3.5))]
def camera(t):
    for (a,p,q),(b,r,s) in zip(KF,KF[1:]):
        if t<=b:break
    u=ss((t-a)/(b-a));return Vector(p).lerp(Vector(r),u),Vector(q).lerp(Vector(s),u)
from bpy_extras.object_utils import world_to_camera_view as wc
AN={'Sweden':(15.5,62.5),'Norway':(8.8,61),'Finland':(26.5,63.5),'Russia':(105,63),'USA':(-99,39.5),'Canada':(-100,57)}
KEY={'USA':'United States of America'}
def setf(t):
    g=.3+.7*ss(t/1.7)
    for n,(o,h) in OB.items():o.scale.z=max(.035,h*(g if n!='Canada' else 1)) if n!='Canada' else .05+(h-.05)*rise(t)
    e=ss((t-15.5)/1.4);cy.scale.z=max(.001,REST*H*e);cy.hide_render=e<=0
    l,q=camera(t);cam.location=l;cam.data.dof.focus_distance=max(1.5,(q-l).length*.97);cam.rotation_euler=(q-l).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update()
    d={}
    for k,(lo,la) in AN.items():
        x,y=T.transform(lo,la);z=OB[KEY.get(k,k)][0].scale.z;p=wc(S,cam,Vector((x*K,y*K,z)));d[k]=[p.x,1-p.y,p.z]
        if k=='Canada':m=wc(S,cam,Vector((x*K,-2.2,z*.62)));d['CanadaMid']=[m.x,1-m.y,m.z]
    p=wc(S,cam,Vector((*EX,REST*H*max(e,.01))));d['Rest']=[p.x,1-p.y,p.z];d['rise']=rise(t);d['rest']=e;return d
S.render.engine='CYCLES';S.cycles.use_denoising=True;S.cycles.max_bounces=2;S.cycles.diffuse_bounces=1;S.cycles.glossy_bounces=2;S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.06;S.cycles.use_light_tree=False;S.cycles.denoising_prefilter='FAST';S.render.use_persistent_data=True
S.render.resolution_x,S.render.resolution_y=1080,1920;S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.view_settings.exposure=.25
S.render.image_settings.file_format='JPEG';S.render.image_settings.quality=95
FPS,DUR=30,19.4
if __name__=='__main__':
    mode,pct,sm=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);S.render.resolution_percentage=pct;S.cycles.samples=sm
    if mode=='prev':
        for t in map(float,sys.argv[4].split(',')):
            setf(t);S.render.filepath=f'/home/claude/x39/pv_{t:05.2f}.jpg';q=time.time();bpy.ops.render.render(write_still=True);print('SECS',t,round(time.time()-q,1),flush=True)
    else:
        n=int(FPS*DUR);json.dump([setf(i/FPS) for i in range(n)],open('track.json','w'))
        for i in range(n):
            p=f'/home/claude/x39/f/{i:04d}.jpg'
            if os.path.exists(p):continue
            setf(i/FPS);S.render.filepath=p;bpy.ops.render.render(write_still=True)
            if i%20==0:print('F',i,round(time.time()),flush=True)
