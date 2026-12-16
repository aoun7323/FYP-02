import bpy, bmesh, math, random, os
from mathutils import Vector
ROOT=r'D:\shah jahan quadrangle'; TEX=os.path.join(ROOT,'textures')
S=0.25                       # metres per plan pixel (photo-corrected, option B)
KX=3.15/(15.25*S)            # Diwan bay = 3.15 m
def X(p): return (p-1159.5)*S
def Y(p): return (231-p)*S
T,TS=0.90,0.75; F=T+.38; WH=6.95
COL={}
COLS=('01_Quadrangle_Main','02_Perimeter_Structures','03_Courtyard_Ground','04_Details_Props','99_Scale_Reference')
def setup():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for n in COLS:
        c=bpy.data.collections.get(n)
        if not c: c=bpy.data.collections.new(n); bpy.context.scene.collection.children.link(c)
        COL[n[:2]]=c
    for bl in (bpy.data.meshes,bpy.data.materials,bpy.data.images,bpy.data.cameras,bpy.data.lights):
        for d in list(bl):
            if d.users==0: bl.remove(d)
# name: (texture, tile_u, tile_v, roughness, normal strength, tint)
M={'Marble':('marble_cream',4,3.2,.55,.6),'MarblePlain':('marble_plain',2,2,.5,.6),'MarbleWhite':('marble_white',4,4,.42,.6),
 'Plaster':('plaster_tan',8,WH,.92,1),'PlasterGrey':('plaster_grey',8,WH,.94,1),'PlasterWhite':('plaster_white',8,WH,.9,1),'Ochre':('plaster_ochre',3,3,.92,.8),
 'Brick':('brick_wall',1.6,1.6,.93,1),'PavingHex':('paving_hex',1.15,.996,.95,.9),'Path':('path_brick',2,2,.8,.8),'StarFloor':('floor_star',1.68,1.68,.6,.9),
 'Lawn':('lawn',4,4,1,.6),'Soil':('soil',3,3,1,.7),'Roof':('roof',4,4,.95,.6),'Dome':('dome',3,3.2,.9,.8),
 'JaliIn':('jali_inside',1,1,.7,0),'JaliOut':('jali_outside',1,1,.8,.8),'Inlay':('inlay_band',1.2,.5,.45,0),'Door':('door_wood',1,1,.7,.8),
 'Foliage':('foliage',1,1,.85,0),'Marigold':('marigold',1.2,1.2,.9,0)}
M.update({'MarbleStained':('marble_stained',2,2,.8,.8),'Hedge':('edging',.8,.8,1,.8),'Shrub':('shrub',.9,.9,1,.8),'Tree':('shrub',2.6,2.6,1,.6),'Bead':('bead_band',.6,.09,.55,.9)})
FLAT={'Dark':(.022,.017,.013,.95),'Flower':(.80,.17,.008,.8),'Iron':(.55,.53,.48,.6),'Terracotta':(.36,.13,.065,.9),'Wood':(.20,.13,.075,.9),'Human':(.1,.25,.7,.8)}
def mat(n):
    m=bpy.data.materials.get(n)
    if m: return m
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; b=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'); m.use_backface_culling=True
    if n in FLAT:
        f=FLAT[n]; b.inputs['Base Color'].default_value=(*f[:3],1); b.inputs['Roughness'].default_value=f[3]; m.diffuse_color=(*f[:3],1); return m
    t,_,_,r,ns=M[n]; b.inputs['Roughness'].default_value=r
    i=nt.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(os.path.join(TEX,t+'_albedo.jpg'),check_existing=True); i.location=(-420,200); nt.links.new(i.outputs['Color'],b.inputs['Base Color'])
    if n=='JaliIn': nt.links.new(i.outputs['Color'],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=.75   # daylight glow through the screen
    p=os.path.join(TEX,t+'_normal.jpg')
    if ns and os.path.exists(p):
        j=nt.nodes.new('ShaderNodeTexImage'); j.image=bpy.data.images.load(p,check_existing=True); j.image.colorspace_settings.name='Non-Color'; j.location=(-720,-150)
        k=nt.nodes.new('ShaderNodeNormalMap'); k.inputs['Strength'].default_value=ns; k.location=(-320,-150); nt.links.new(j.outputs['Color'],k.inputs['Color']); nt.links.new(k.outputs['Normal'],b.inputs['Normal'])
    return m
class B:
    def __init__(s,vh=WH): s.v=[];s.f=[];s.m=[];s.u=[];s.vh=vh;s.at()
    def at(s,x=0,y=0,z=0,r=0): s.o=(x,y,z);s.c=math.cos(math.radians(r));s.n=math.sin(math.radians(r));return s
    def p(s,x,y,z): s.v.append((s.o[0]+s.c*x-s.n*y,s.o[1]+s.n*x+s.c*y,s.o[2]+z));return len(s.v)-1
    def poly(s,pts,m,uv=None): s.f.append([s.p(*q) for q in pts]);s.m.append(m);s.u.append(('r',uv) if uv else None)
    def unit(s,pts,m): s.poly(pts,m,[(0,0),(1,0),(1,1),(0,1)])
    def box(s,x0,x1,y0,y1,z0,z1,m,skip='b',top=None):
        a,b,c,d=(x0,y0),(x1,y0),(x1,y1),(x0,y1)
        if 't' not in skip: s.poly([(*q,z1) for q in (a,b,c,d)],top or m)
        if 'b' not in skip: s.poly([(*q,z0) for q in (d,c,b,a)],m)
        for k,q,r in (('s',a,b),('e',b,c),('n',c,d),('w',d,a)):
            if k not in skip: s.poly([(*q,z0),(*r,z0),(*r,z1),(*q,z1)],m)
    def rings(s,L,m,cap=None,inv=False):
        ids=[[s.p(*q) for q in l] for l in L]; n=len(L[0]); pl=m.startswith('Plaster')
        big=max(L,key=lambda l:math.dist(l[0],l[1])); us=[0]
        for k in range(n): us.append(us[-1]+math.dist(big[k],big[(k+1)%n]))
        vs=[L[0][0][2]]
        for A,C in zip(L,L[1:]): vs.append(vs[-1]+math.dist(A[0],C[0]))
        for i in range(len(L)-1):
            A,C=ids[i],ids[i+1]
            for k in range(n):
                j=(k+1)%n; f=[A[k],A[j],C[j],C[k]]; u=[(us[k],vs[i]),(us[k+1],vs[i]),(us[k+1],vs[i+1]),(us[k],vs[i+1])]
                if inv: f.reverse();u.reverse()
                s.f.append(f);s.m.append(m);s.u.append(None if pl else ('m',u))
        if cap: s.f.append(ids[-1][::-1] if inv else ids[-1][:]);s.m.append(cap);s.u.append(None)
    def rect(s,x0,x1,y0,y1,prof,m,cap=None,inv=False):
        s.rings([[(x0-o,y0-o,z),(x1+o,y0-o,z),(x1+o,y1+o,z),(x0-o,y1+o,z)] for o,z in prof],m,cap,inv)
    def lathe(s,prof,n,m,cap=None,ph=.5,fl=None):
        """prof (r,z[,amp]); amp modulates radius: fl(k,n)->0..1 groove"""
        fl=fl or (lambda k,n:k%2); L=[]
        for q in prof:
            a=q[2] if len(q)>2 else 0
            L.append([((q[0]*(1-a*fl(k,n)))*math.cos((k+ph)*2*math.pi/n),(q[0]*(1-a*fl(k,n)))*math.sin((k+ph)*2*math.pi/n),q[1]) for k in range(n)])
        s.rings(L,m,cap)
    def mould(s,x0,x1,prof,m,caps=True,y=0):
        for (o0,z0),(o1,z1) in zip(prof,prof[1:]): s.poly([(x0,y-o0,z0),(x1,y-o0,z0),(x1,y-o1,z1),(x0,y-o1,z1)],m)
        if caps and len(prof)>2:
            s.poly([(x1,y-o,z) for o,z in prof][::-1],m); s.poly([(x0,y-o,z) for o,z in prof],m)
    def panels(s,x0,x1,z0,z1,cols,za,zb,d,m,mp=None,y=0):
        """flat strip facing -y with one row of recessed rectangles"""
        q=lambda a,b,c,e,yy,mm:s.poly([(a,yy,c),(b,yy,c),(b,yy,e),(a,yy,e)],mm)
        q(x0,x1,z0,za,y,m);q(x0,x1,zb,z1,y,m);e=x0
        for a,b in cols:
            q(e,a,za,zb,y,m);q(a,b,za,zb,y+d,mp or m);e=b
            s.poly([(a,y,za),(a,y+d,za),(a,y+d,zb),(a,y,zb)],m);s.poly([(b,y+d,za),(b,y,za),(b,y,zb),(b,y+d,zb)],m)
            s.poly([(a,y,za),(b,y,za),(b,y+d,za),(a,y+d,za)],m);s.poly([(a,y+d,zb),(b,y+d,zb),(b,y,zb),(a,y,zb)],m)
        q(e,x1,za,zb,y,m)
    def curve(s,ow,zs,ap,foils,seg):
        a,b=ow/2,ap-zs; P=[]
        n=foils*seg if foils else seg
        for i in range(n+1):
            th=math.pi*i/n; c,q=-math.cos(th),math.sin(th)
            if foils:
                fr=(i%seg)/seg; k=1-.085*(.30+.70*q)*(1-math.sin(math.pi*fr)**.75) if 0<i<n else .975
                x,z=a*c*k,b*(.84*q+.16*(1-abs(c)))*k
                if foils%2 and abs(i-n/2)<.51: z=b*(1.0 if n%2==0 else .995)
            else: x,z=a*c,b*(.80*q+.20*(1-abs(c)))
            P.append((x,max(z,0)))
        return P
    def arch(s,W,ow,z0,zs,ap,top,t,m,foils=0,seg=4,back=True,inner=None,backp=None,frame=None,lip=0,ld=.04,unit=False,sp=None):
        """bay of wall, front faces local -y. foils>0 = cusped. frame=(side,top z,depth) sunk panel. lip = chamfered edge band"""
        P=s.curve(ow,zs,ap,foils,seg if foils else max(seg,10)); e=P[-1][0]
        if z0<zs-1e-6: P=[(-e,z0-zs)]+P+[(e,z0-zs)]
        n=len(P)-1; fw,fz,fd=frame or (0,top,0); w=W/2-fw; H=fz-zs; pm=sp or m
        sc=lambda p,k:(p[0]*(1+k),p[1]*(1+k) if p[1]>0 else p[1])
        def out(p):
            x,z=p
            if z<=1e-6: return ((w if x>0 else -w),z)
            if abs(x)<1e-6: return (0,H)
            k=min(w/abs(x),H/z); return (x*k,z*k)
        Lp=[sc(p,lip) for p in P]; O=[out(p) for p in Lp]
        for sg in ((1,-1) if back else (1,)):
            yo=-t/2*sg; yp=-(t/2-fd)*sg; yi=-(t/2-fd-(ld if lip else 0))*sg
            f=(lambda L:L) if sg>0 else (lambda L:L[::-1]); Q=lambda p,y:(p[0],y,p[1]+zs)
            for i in range(n):
                s.poly(f([Q(Lp[i],yp),Q(Lp[i+1],yp),Q(O[i+1],yp),Q(O[i],yp)]),pm)
                if lip: s.poly(f([Q(P[i],yi),Q(P[i+1],yi),Q(Lp[i+1],yp),Q(Lp[i],yp)]),m)
                a,b=O[i],O[i+1]; sa,sb=abs(abs(a[0])-w)<1e-6,abs(abs(b[0])-w)<1e-6; ta,tb=abs(a[1]-H)<1e-6,abs(b[1]-H)<1e-6
                if (sa and not ta and tb and not sb) or (ta and not sa and sb and not tb): s.poly(f([Q(a,yp),Q(b,yp),Q((w if a[0]+b[0]>0 else -w,H),yp)]),pm)
            if frame:
                for a,b,c,d in ((-W/2,-w,z0,top),(w,W/2,z0,top),(-w,w,fz,top)): s.poly(f([(a,yo,c),(b,yo,c),(b,yo,d),(a,yo,d)]),m)
                s.poly(f([(-w,yo,z0),(-w,yp,z0),(-w,yp,fz),(-w,yo,fz)]),m);s.poly(f([(w,yp,z0),(w,yo,z0),(w,yo,fz),(w,yp,fz)]),m);s.poly(f([(-w,yp,fz),(w,yp,fz),(w,yo,fz),(-w,yo,fz)]),m)
        y0=-(t/2-fd-(ld if lip else 0)); y1=-y0 if back else t/2; im=inner or m; Q=lambda p,y:(p[0],y,p[1]+zs)
        for i in range(n): s.poly([Q(P[i],y0),Q(P[i],y1),Q(P[i+1],y1),Q(P[i+1],y0)],im)
        if backp:
            xo=Lp[-1][0]; s.poly([(-xo,-(t/2-fd),z0),(xo,-(t/2-fd),z0),(xo,y1,z0),(-xo,y1,z0)],im)
            a=ow/2; L=[(-a,y1,z0),(a,y1,z0),(a,y1,ap),(-a,y1,ap)]
            s.unit(L,backp) if unit else s.poly(L,backp)
    def mullions(s,ow,z0,ap,y,m,xs,zs_,w=.07,d=.06):
        a=ow/2
        for x in xs: s.box(x-w/2,x+w/2,y-d,y,z0,ap,m,'btn')
        for z in zs_: s.box(-a,a,y-d-.01,y,z-w/2,z+w/2,m,'ewn')
    def mesh(s,name,weld=True,ang=35):
        me=bpy.data.meshes.new(name); me.from_pydata(s.v,[],s.f); ms=sorted(set(s.m)); [me.materials.append(mat(q)) for q in ms]
        me.polygons.foreach_set('material_index',[ms.index(q) for q in s.m]); uv=me.uv_layers.new(name='UVMap').data; me.update()
        for p,u,mn in zip(me.polygons,s.u,s.m):
            tu,tv=(M[mn][1],M[mn][2]) if mn in M else (1,1)
            if mn.startswith('Plaster'): tv=s.vh
            if u: 
                for li,c in zip(p.loop_indices,u[1]): uv[li].uv=c if u[0]=='r' else (c[0]/tu,c[1]/tv)
            else:
                n=p.normal; ax=max(range(3),key=lambda i:abs(n[i]))
                for li in p.loop_indices:
                    c=me.vertices[me.loops[li].vertex_index].co; a=((c.y,c.z) if ax==0 else (c.x,c.z) if ax==1 else (c.x,c.y)); uv[li].uv=(a[0]/tu,a[1]/tv)
        bm=bmesh.new();bm.from_mesh(me)
        if weld: bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0005)
        bad=[f for f in bm.faces if f.calc_area()<1e-7]; bmesh.ops.delete(bm,geom=bad,context='FACES')
        bmesh.ops.dissolve_degenerate(bm,dist=.0003,edges=bm.edges);bm.to_mesh(me);bm.free()
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(ang)); me.validate(); me.update(); return me
def put(me,c,loc=(0,0,0),r=0,name=None):
    o=bpy.data.objects.new(name or me.name,me); o.location=loc; o.rotation_euler[2]=math.radians(r); COL[c].objects.link(o); return o

CX=[1159.5+(15.25*i-38.125)*KX for i in range(6)]; CY=[126.5,112.75,101.5,90.5,77.75,65.25]

def beadrun(b,x0,x1,y0,y1,z,h=.09):
    for (cx,cy),L,r in (((( x0+x1)/2,y0),x1-x0,0),((x1,(y0+y1)/2),y1-y0,90),(((x0+x1)/2,y1),x1-x0,180),((x0,(y0+y1)/2),y1-y0,-90)):
        b.at(cx,cy,z,r); n=round(L/.6); b.poly([(-L/2,0,0),(L/2,0,0),(L/2,0,h),(-L/2,0,h)],'Bead',[(0,0),(n,0),(n,1),(0,1)])
    b.at()
# ------------------------------------------------------------------ GROUND
def ground():
    g=B(); h=B()
    for x0,x1,y0,y1 in ((1084,1153,149,225),(1166,1235,149,225),(1084,1153,238,314),(1166,1235,238,314)):
        W=x0<1150; N=y0<200; nx=1136.5 if W else 1182.5; ny=208 if N else 254
        ya,yb=(y0,ny) if N else (ny,y1); yc,yd=(ny,y1) if N else (y0,ny); xa,xb=(x0,nx) if W else (nx,x1)
        g.poly([(X(x0),Y(yb),.02),(X(x1),Y(yb),.02),(X(x1),Y(ya),.02),(X(x0),Y(ya),.02)],'Lawn'); g.poly([(X(xa),Y(yd),.02),(X(xb),Y(yd),.02),(X(xb),Y(yc),.02),(X(xa),Y(yc),.02)],'Lawn')
        # clipped dark edging plants round each lawn
        w=.20; e=lambda a,b,c,d:h.box(a,b,c,d,0,.13,'Hedge')
        L=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
        xi,xo=(x1,x0) if W else (x0,x1); yi,yo=(y1,y0) if N else (y0,y1)
        sx=-1 if W else 1; sy=1 if N else -1     # inward direction signs
        def seg(ax,ay,bx,by,ix,iy):
            a0,a1=sorted((X(ax),X(bx)));b0,b1=sorted((Y(ay),Y(by)))
            if a1-a0<1e-6: a0,a1=(a0,a0+w) if ix>0 else (a0-w,a0)
            else: b0,b1=(b0,b0+w) if iy>0 else (b0-w,b0)
            e(a0,a1,b0,b1)
        iw=1 if W else -1; iN=-1 if N else 1
        seg(xo,yo,xo,yi,iw,0); seg(xo,yo,xi,yo,0,iN); seg(xi,yo,xi,ny,-iw,0); seg(xi,ny,nx,ny,0,-iN); seg(nx,ny,nx,yi,-iw,0); seg(nx,yi,xo,yi,0,-iN)
    put(g.mesh('Lawns'),'03'); put(h.mesh('Lawn_Edging'),'03')
    g=B(); z=.07
    for a in ((1153,1166,136,208),(1153,1166,254,327),(1084,1136.5,225,238),(1182.5,1235,225,238),(1084,1153,136,149),(1166,1235,136,149),(1084,1153,314,327),(1166,1235,314,327)):
        g.box(X(a[0]),X(a[1]),Y(a[3]),Y(a[2]),0,z,'Path')
    yn,yn2,ys2,ys=Y(136),Y(168),Y(295),Y(327)
    for x0,x1 in ((1071,1084),(1235,1249)):
        a,b=X(x0),X(x1)
        for p,q,c,d in ((yn2,yn,z,T),(ys2,yn2,z,z),(ys,ys2,TS,z)): g.poly([(a,p,c),(b,p,c),(b,q,d),(a,q,d)],'Path')
        for p,q,c,d in ((yn2,yn,z,T),(ys2,yn2,z,z),(ys,ys2,TS,z)):
            if x0<1100: g.poly([(b,p,0),(b,q,0),(b,q,d),(b,p,c)],'Brick')
            else: g.poly([(a,q,0),(a,p,0),(a,p,c),(a,q,d)],'Brick')
        # drain kerb beside the walk
        k=b if x0<1100 else a; g.box(k-.12,k+.12,ys2,yn2,z,z+.12,'Brick')
    put(g.mesh('Walkways'),'03')
    g=B(); yN=Y(64); dx0,dx1,dy0=X(CX[0])-.43,X(CX[5])+.43,Y(CY[0])-.43
    P=lambda a,b,c,d,z,m:g.poly([(a,c,z),(b,c,z),(b,d,z),(a,d,z)],m)
    P(X(1035),X(1302),yn+.45,dy0,T,'PavingHex');P(X(1035),dx0,dy0,yN,T,'PavingHex');P(dx1,X(1302),dy0,yN,T,'PavingHex')
    P(X(1071),X(1249),yn,yn+.45,T,'Path'); 
    P(X(1071),X(1249),Y(385),ys-.45,TS,'PavingHex');P(X(1071),X(1249),ys-.45,ys,TS,'Path')
    a,b=X(1084),X(1235)
    g.mould(a,b,[(0,0),(0,T-.14),(.05,T-.10),(.05,T-.02),(0,T)],'Brick',y=yn)
    g.at(0,ys,0,180);g.mould(-b,-a,[(0,0),(0,TS-.14),(.05,TS-.10),(.05,TS-.02),(0,TS)],'Brick');g.at()
    # platform of the lost room in front of the Khwabgah, with its old fountain
    u,v,yp0,yp1=X(1118),X(1201),Y(374.5),Y(341); zp=TS+.35; fx,fy,q=0,Y(359),1.5
    g.box(u,v,yp0,yp1,TS,zp,'Brick','bst'); 
    for r in ((u,v,yp0,fy-q),(u,v,fy+q,yp1),(u,fx-q,fy-q,fy+q),(fx+q,v,fy-q,fy+q)): P(*r,zp,'Path')
    g.rect(fx-q,fx+q,fy-q,fy+q,[(0,zp),(-.02,zp+.03),(-.45,zp+.03),(-.5,zp-.12)],'MarbleWhite',cap='MarbleWhite')
    g.at(fx,fy);g.lathe([(.16,zp-.12),(.14,zp),(.05,zp+.05),(.04,zp+.16),(.0,zp+.2)],10,'MarblePlain');g.at()
    for yy,h_,r in ((yn,T,0),(ys,TS,180)):
        g.at(0,yy,0,r); n=5
        for i in range(n):
            hh=h_*(n-i)/(n+1); x0=.7+.30*i
            for sg in (1,-1):
                a_,b_=(x0,x0+.30) if sg>0 else (-x0-.30,-x0); g.box(a_,b_,-1.0,0,.07,hh,'Brick','bn'+('w' if sg>0 else 'e'),top='Path')
        g.at(0,yy-.5 if r==0 else yy+.5,0,r); g.arch(1.4,.62,.07,.34,.62,h_,1.0,'Brick',seg=8,back=False,backp='Dark'); g.at(0,yy,0,r)
        g.poly([(-.7,-1,h_),(.7,-1,h_),(.7,0,h_),(-.7,0,h_)],'Path')
        for sg in(1,-1):
            q_=[(sg*.7,-1 if sg>0 else 0,.07),(sg*.7,0 if sg>0 else -1,.07),(sg*.7,0 if sg>0 else -1,h_),(sg*.7,-1 if sg>0 else 0,h_)]; g.poly(q_,'Brick')
        g.at()
    put(g.mesh('Terraces'),'03')
    # central marble platform
    g=B(); r=23*S; p=3.05; g.box(-r,r,-r,r,0,.09,'MarbleWhite')
    g.rect(-p,p,-p,p,[(.07,.09),(.07,.16),(.03,.18),(.03,.21),(.0,.24)],'MarblePlain')
    for k in range(4):
        g.at(0,0,0,k*90); sizes=[.72,1.05,.72,.82,.72,1.05,.72]; gap=(2*p-sum(sizes)-.0)/8; x=-p; c=[]
        for w in sizes: x+=gap; c.append((x,x+w)); x+=w
        g.panels(-p,p,.24,.70,c,.31,.62,.025,'MarblePlain','MarblePlain',y=-p)
        for a_,b_ in c:
            u0,u1,v0,v1,l,yy=a_+.05,b_-.05,.355,.575,.011,-p+.023
            for q in ((u0,u1,v0,v0+l),(u0,u1,v1-l,v1),(u0,u0+l,v0,v1),(u1-l,u1,v0,v1)): g.poly([(q[0],yy,q[2]),(q[1],yy,q[2]),(q[1],yy,q[3]),(q[0],yy,q[3])],'Dark')
    g.at(); g.rect(-p,p,-p,p,[(0,.70),(.04,.71),(.04,.80),(.08,.81),(.08,.86),(-.30,.86)],'MarblePlain'); beadrun(g,-p-.046,p+.046,-p-.046,p+.046,.71)
    g.rect(-p,p,-p,p,[(-.30,.86),(-1.30,.86)],'StarFloor'); 
    g.rect(-p,p,-p,p,[(-1.30,.86),(-1.30,.89),(-1.46,.89),(-1.52,.60)],'MarblePlain',cap='MarbleWhite'); g.lathe([(.2,.60),(.16,.68),(.06,.72),(.05,.80),(0,.84)],12,'MarblePlain')
    put(g.mesh('Central_Platform'),'03')
    g=B(); E=75; yS=Y(417); yB=Y(440)
    P=lambda a,b,c,d,z,m:g.poly([(a,c,z),(b,c,z),(b,d,z),(a,d,z)],m)
    P(-E,E,-78,yS,-.02,'Soil');P(-E,X(1072),yS,yN,-.02,'Lawn');P(X(1249),E,yS,yN,-.02,'Lawn');P(-E,E,yN,yN+45,-5,'Lawn')
    g.poly([(E,yN,-5),(-E,yN,-5),(-E,yN,-.02),(E,yN,-.02)],'Brick');g.poly([(X(1302),yN,-.02),(X(1035),yN,-.02),(X(1035),yN,T),(X(1302),yN,T)],'Brick')
    put(g.mesh('Context_Ground'),'03')
# ------------------------------------------------------------------ DIWAN-I-KHAS
FL=24
def column(name,r,cl=False):
    b=B(); q=.30 if not cl else .42; n=FL if not cl else 24; k=1.0 if not cl else 1.86
    b.rings([[(sx*w,sy*w,z) for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1))] for w,z in ((q,0),(q,.07),(q-.015,.085))],'MarblePlain','MarblePlain')
    fl=(lambda i,n:i%2) if not cl else (lambda i,n:.5-.5*math.cos(4*2*math.pi*(i+.5)/n))
    a=.075 if not cl else .19
    R=lambda x:x*k*(1.0 if not cl else .86)
    bs=1 if not cl else .76
    prof=[(R(.285)*bs,.085,a),(R(.275)*bs,.16,a),(R(.225)*(bs+1)/2,.34,a),(R(.185),.50,a),(R(.180),.54,0 if not cl else a),(R(.200),.57,.0 if not cl else a),(R(.200),.60,0 if not cl else a),(R(.168),.64,a),(R(.158),1.66,a),(R(.180),1.69,0 if not cl else a),(R(.180),1.73,0 if not cl else a),(R(.160),1.76,a*1.2),(R(.205),1.86,a*1.8),(R(.235),1.91,a*2.2),(R(.205),1.925,a),(R(.245),1.97,0 if not cl else a),(R(.245),2.05,0 if not cl else a)]
    b.lathe(prof,n,'MarblePlain','MarblePlain',fl=fl); return b.mesh(name)
def bracket():
    b=B(); w=.065; bot=[(0,-.95),(.07,-.94),(.12,-.80),(.25,-.75),(.33,-.61),(.49,-.58),(.57,-.48),(.76,-.46),(.84,-.37),(.95,-.35)]
    tp=lambda o:.03-.374*o
    for (a,za),(c,zc) in zip(bot,bot[1:]):
        b.poly([(-w,-c,zc),(-w,-a,za),(-w,-a,tp(a)),(-w,-c,tp(c))][::-1],'MarbleStained'); b.poly([(w,-a,za),(w,-c,zc),(w,-c,tp(c)),(w,-a,tp(a))][::-1],'MarbleStained')
        b.poly([(-w,-a,za),(w,-a,za),(w,-c,zc),(-w,-c,zc)],'MarbleStained')
    o,z=bot[-1]; b.poly([(-w,-o,z),(w,-o,z),(w,-o,tp(o)),(-w,-o,tp(o))],'MarbleStained'); return b.mesh('DK_Bracket')
def diwan():
    ax=[X(p) for p in CX]; ay=[Y(p) for p in CY]; cm,cl=column('DK_Column',1),column('DK_Column_Cluster',1,True)
    for i,x in enumerate(ax):
        for j,y in enumerate(ay[:5]):
            if i in (2,3) and j in (2,3): continue
            put(cl if i in(0,5) and j in(0,1) else cm,'01',(x,y,F),name=f'DK_Column_{i}{j}')
    def am(W,nm):
        b=B(); b.arch(W,W-.44,2.05,2.05,3.20,4.30,.40,'Marble',foils=9,seg=SEG,frame=(.15,3.46,.035),lip=.055,ld=.045)
        for r in (0,180): b.at(0,0,0,r); b.mould(-W/2,W/2,[(0,3.52),(.045,3.56),(.045,3.62),(0,3.66)],'MarblePlain',caps=False,y=-.2)
        return b.mesh(nm)
    mx=am(ax[1]-ax[0],'DK_Arch_X')
    for j in (0,1,4):
        for i in range(5): put(mx,'01',((ax[i]+ax[i+1])/2,ay[j],F),0,f'DK_ArchX_{j}{i}')
    my=[am(ay[j+1]-ay[j],f'DK_Arch_Y{j}') for j in range(4)]; e5=ay[5]-ay[4]; my.append(am(e5,'DK_Arch_Y4'))
    for i in (0,1,4,5):
        for j in range(5):
            if i in (0,5) and j==4: continue
            put(my[j],'01',(ax[i],(ay[j]+ay[j+1])/2,F),-90 if i in (0,1) else 90,f'DK_ArchY_{i}{j}')
    pb=B(); w=.27
    for i in (0,5):
        for j in (0,1):
            for q in range(4): pb.at(ax[i],ay[j],F,q*90); pb.panels(-w,w,2.05,3.5,[(-.17,.17)],2.2,3.36,.02,'MarblePlain',y=-w); pb.poly([(-w,-w,3.5),(w,-w,3.5),(w,-w,4.3),(-w,-w,4.3)],'MarblePlain')
    put(pb.mesh('DK_Corner_Piers'),'01')
    W=ax[1]-ax[0]; yb=ay[5]+1.0; x0,x1,y0=ax[0]-.20,ax[5]+.20,ay[0]-.20
    b=B()
    for i in range(5):
        c=(ax[i]+ax[i+1])/2; b.at(c,ay[5]+.30,F)
        b.arch(W,2.25,0,1.60,2.95,4.30,1.0,'Marble',foils=9,seg=SEG,back=False,backp='JaliIn',frame=(.18,3.46,.04),lip=.05,ld=.05,unit=True)
        b.mullions(2.25,0,2.95,.5,'MarblePlain',(-1.08,-.46,.46,1.08),(.06,.62,1.28,1.72,2.14))
        b.mould(-W/2,W/2,[(0,3.52),(.045,3.56),(.045,3.62),(0,3.66)],'MarblePlain',caps=False,y=-.5)
        b.at(c,yb-.06,F,180); b.arch(W,2.25,0,1.60,2.95,4.30,.12,'Marble',seg=12,back=False,backp='JaliOut',lip=.06,ld=.05,unit=True); b.mullions(2.25,0,2.95,.06,'MarblePlain',(-.46,.46),(.06,1.28,2.14))
    b.at(); b.poly([(x1,yb,-5),(x0,yb,-5),(x0,yb,F),(x1,yb,F)],'Brick')
    b.poly([(x0,yb,-5),(x0,Y(64),-5),(x0,Y(64),F),(x0,yb,F)],'Brick'); b.poly([(x1,Y(64),-5),(x1,yb,-5),(x1,yb,F),(x1,Y(64),F)],'Brick')
    # end bays: carved blind arch with an open doorway and jali side lights
    for x,r in ((ax[0],-90),(ax[5],90)):
        L=yb-ay[4]; w=L/2; dw,dh=.48,2.05; yc=(ay[4]+yb)/2; ow=2.5
        b.at(x,yc,F,r)
        for rr in (0,180):
            b.at(x,yc,F,r+rr); P=lambda a,c_,d,e_,yy,m,un=False:(b.unit if un else b.poly)([(a,yy,d),(c_,yy,d),(c_,yy,e_),(a,yy,e_)],m)
            b.at(*(x,yc),F,r+rr); t=.14
            # arch layer stands proud of the door wall
            ca,sa=math.cos(math.radians(r+rr)),math.sin(math.radians(r+rr)); off=-.13
            b.at(x-sa*off,yc+ca*off,F,r+rr); b.arch(L,ow,0,2.05,3.20,4.30,t,'Marble',foils=9,seg=SEG,back=False,frame=(.15,3.46,.03),lip=.05,ld=.03)
            b.at(x,yc,F,r+rr); yy=-.06
            P(-ow/2,-dw,0,dh,yy,'Marble');P(dw,ow/2,0,dh,yy,'Marble');P(-ow/2,ow/2,dh,3.3,yy,'Marble')
            for sg in(-1,1): xa,xb=sorted((sg*(dw+.14),sg*(ow/2-.12))); P(xa,xb,.85,1.95,yy-.008,'JaliOut',True); P(xa,xb,.12,.75,yy-.012,'MarblePlain')
            P(-.95,.95,2.2,2.62,yy-.008,'JaliOut',True)
        b.at(x,yc,F,r); d=.06
        b.poly([(-dw,-d,0),(-dw,d,0),(-dw,d,dh),(-dw,-d,dh)],'MarblePlain');b.poly([(dw,d,0),(dw,-d,0),(dw,-d,dh),(dw,d,dh)],'MarblePlain');b.poly([(-dw,-d,dh),(-dw,d,dh),(dw,d,dh),(dw,-d,dh)],'MarblePlain')
    b.at(); put(b.mesh('DK_North_Wall'),'01')
    # plinth, star-mosaic floor with marble bands, scalloped fountain
    b=B(); b.rect(x0,x1,y0,Y(64),[(.42,T),(.42,T+.10),(.34,T+.14),(.34,T+.19),(.27,T+.22),(.27,T+.29),(.33,T+.32),(.33,F),(0,F)],'MarblePlain')
    bw=.34; beadrun(b,x0-.336,x1+.336,y0-.336,Y(64)+.336,F-.095); xs=[(x0,ax[0]+bw,1),(ax[0]+bw,ax[1]-bw,0),(ax[1]-bw,ax[1]+bw,1),(ax[1]+bw,ax[4]-bw,0),(ax[4]-bw,ax[4]+bw,1),(ax[4]+bw,ax[5]-bw,0),(ax[5]-bw,x1,1)]
    yn=ay[5]-.2; ys=[(y0,ay[0]+bw,1),(ay[0]+bw,ay[1]-bw,0),(ay[1]-bw,ay[1]+bw,1),(ay[1]+bw,ay[4]-bw,0),(ay[4]-bw,ay[4]+bw,1),(ay[4]+bw,yn-.25,0),(yn-.25,yb,1)]
    cx,cy=0,(ay[1]+ay[4])/2; q=1.12
    fl=lambda a,c,d,e,m:b.poly([(a,d,F),(c,d,F),(c,e,F),(a,e,F)],m)
    for i,(a,c,s1) in enumerate(xs):
        for j,(d,e,s2) in enumerate(ys):
            if i==3 and j==3:
                fl(a,c,d,cy-q,'StarFloor');fl(a,c,cy+q,e,'StarFloor');fl(a,cx-q,cy-q,cy+q,'StarFloor');fl(cx+q,c,cy-q,cy+q,'StarFloor')
            else: fl(a,c,d,e,'MarblePlain' if s1 or s2 else 'StarFloor')
    iw=.30
    for k in range(4): # inlaid border
        b.at(cx,cy,F,k*90); b.poly([(-q,-q,.0),(q,-q,.0),(q-iw,-q+iw,.012),(-q+iw,-q+iw,.012)],'Inlay',[(0,0),(1.9,0),(1.65,1),(.25,1)])
    b.at(cx,cy,F); n=48; h=q-iw
    def ring(r,z,sc=0,sq=False):
        o=[]
        for k in range(n):
            t=k*2*math.pi/n; c,s_=math.cos(t),math.sin(t)
            rr=h/max(abs(c),abs(s_)) if sq else r*(1-sc*(1-abs(math.sin(6*t))**.6))
            o.append((rr*c,rr*s_,z))
        return o
    b.rings([ring(0,.012,sq=True),ring(0,-.10,sq=True),ring(.74,-.10,.13),ring(.70,-.15,.14),ring(.55,-.22,.16),ring(.36,-.27,.18),ring(.12,-.29,0)],'MarblePlain','MarblePlain')
    b.lathe([(.09,-.29),(.10,-.22),(.04,-.18),(.035,-.08),(.0,-.04)],10,'MarblePlain')
    b.at(); put(b.mesh('DK_Floor_Fountain',ang=50),'01')
    # roof, chhajja, parapet
    b=B(); z=F; b.poly([(x0,yb,z+4.3),(x1,yb,z+4.3),(x1,y0,z+4.3),(x0,y0,z+4.3)],'Marble')
    for a,c,d,e in ((ax[1],ax[4],ay[1],ay[4]),(ax[0],ax[5],ay[0],ay[1]),(ax[0],ax[5],ay[4],ay[5]),(ax[0],ax[1],ay[1],ay[4]),(ax[4],ax[5],ay[1],ay[4])):
        b.rect(a+.2,c-.2,d+.2,e-.2,[(.0,z+3.80),(-.03,z+3.83),(-.16,z+4.03),(-.36,z+4.19),(-.62,z+4.28)],'Marble',inv=True)
    b.rect(x0,x1,y0,yb,[(0,z+4.3),(0,z+4.48),(1.15,z+4.05),(1.17,z+4.05),(1.17,z+4.11),(.6,z+4.36),(0,z+4.66)],'MarbleStained'); b.rect(x0,x1,y0,yb,[(0,z+4.66),(0,z+5.02),(.10,z+5.08),(.10,z+5.16),(.03,z+5.20),(0,z+5.22),(0,z+5.72),(.05,z+5.75),(.05,z+5.84),(-.32,z+5.84),(-.32,z+5.40)],'MarblePlain',cap='Roof')
    for (a,c),L,r in (((0,y0),x1-x0,0),((x1,(y0+yb)/2),yb-y0,90),((0,yb),x1-x0,180),((x0,(y0+yb)/2),yb-y0,-90)):
        b.at(a if a else (x0+x1)/2,c,z,r); b.poly([(-L/2,-.012,5.24),(L/2,-.012,5.24),(L/2,-.012,5.71),(-L/2,-.012,5.71)],'Inlay',[(0,0),(round(L/1.2),0),(round(L/1.2),1),(0,1)])
    b.at(); put(b.mesh('DK_Roof_Chhajja',ang=28),'01')
    br=bracket(); zb=z+4.45
    b=B(); beadrun(b,x0-.104,x1+.104,y0-.104,yb+.104,z+5.075,.085); put(b.mesh('DK_Bead_Cornice'),'01')
    def row(p,qv,r,n):
        for i in range(n):
            f=(i+.5)/n; put(br,'01',(p[0]+(qv[0]-p[0])*f,p[1]+(qv[1]-p[1])*f,zb),r,'DK_Bracket_i')
    row((x0,y0),(x1,y0),0,20);row((x1,yb),(x0,yb),180,10);row((x1,y0),(x1,yb),90,18);row((x0,yb),(x0,y0),-90,18)
    for (a,c,r) in ((x0,y0,-45),(x1,y0,45),(x1,yb,135),(x0,yb,225)): put(br,'01',(a,c,zb),r,'DK_Bracket_c')
# ------------------------------------------------------------------ KHWABGAH
def khwabgah():
    b=B(); z=TS; yw,yc,yb=Y(379),Y(374.5),Y(418); HW,HC=6.15,5.75
    for x0,x1 in ((1071,1118),(1201,1249)):
        a,c=X(x0),X(x1); L=c-a; pw=.95; W=(L-pw*4)/3
        g=lambda i:a+pw*(i+1)+W*(i+.5)
        for i in range(3):
            b.at(g(i),yw-.35,z,180); b.arch(W,2.35,0,1.85,3.35,4.45,.7,'Plaster',foils=11,seg=4,back=False,lip=.06,ld=.05,frame=(.10,3.75,.05))
        for i in range(4):
            xc=a+pw/2+i*(W+pw); b.at(xc,yw+.03,z,180)
            for za,zb in ((0,1.0),(1.0,2.0),(2.0,3.05),(3.05,4.45)): b.panels(-pw/2,pw/2,za,zb,[(-.28,.28)],za+.14,zb-.12,.035,'Plaster')
            b.poly([(pw/2,0,0),(pw/2,.04,0),(pw/2,.04,4.45),(pw/2,0,4.45)],'Plaster'); b.poly([(-pw/2,.04,0),(-pw/2,0,0),(-pw/2,0,4.45),(-pw/2,.04,4.45)],'Plaster')
        # upper wall, swept cornice
        b.at((a+c)/2,yw+.03,z,180)
        n=6; cols=[(-L/2+L/n*i+.25,-L/2+L/n*(i+1)-.25) for i in range(n)]; b.panels(-L/2,L/2,4.45,5.0,cols,4.55,4.9,.03,'Plaster'); b.poly([(-L/2,.06,4.45),(L/2,.06,4.45),(L/2,0,4.45),(-L/2,0,4.45)],'Plaster')
        cv=[(0,5.0),(.04,5.03)]+[(.55*(1-math.cos(t*math.pi/2)),5.05+.42*math.sin(t*math.pi/2)) for t in (.3,.5,.7,.85,1)]+[(.58,5.5),(.58,5.58),(0,5.66)]
        b.mould(-L/2,L/2,cv,'PlasterWhite'); b.poly([(-L/2,0,5.66),(L/2,0,5.66),(L/2,0,HW),(-L/2,0,HW)],'Plaster')
        # painted recess behind the arcade (closed)
        b.at(); d=yw-2.6; h=3.75; yy=yw-.7; e=.03
        P=lambda p,q,r,s_,m:b.poly([(p[0],p[1],r),(q[0],q[1],r),(q[0],q[1],s_),(p[0],p[1],s_)],m)
        P((c-e,d),(a+e,d),z,z+1.35,'MarbleWhite') if 0 else None
        for zl,zh,m in ((z,z+1.35,'MarbleWhite'),(z+1.35,z+h,'Ochre')):
            P((c,d),(a,d),zl,zh,m); P((c-e,yy),(c-e,d),zl,zh,m); P((a+e,d),(a+e,yy),zl,zh,m)
        for i in range(3): b.at(g(i),d+.05,z,180); b.arch(2.6,1.7,.02,1.9,2.95,3.5,.1,'Ochre',foils=7,seg=3,back=False,backp='Dark',lip=.05,ld=.03)
        b.at(); b.poly([(a,yy,z+h),(c,yy,z+h),(c,d,z+h),(a,d,z+h)],'Ochre'); b.poly([(a,d,z+.01),(c,d,z+.01),(c,yw,z+.01),(a,yw,z+.01)],'Path')
    bd=[1118,1135,1150.5,1168.5,1184,1201]; fz=.35
    for i in range(5):
        W=(bd[i+1]-bd[i])*S; mid=i==2; t=1.8 if mid else 1.0; ow=3.1 if mid else 2.7; ap=4.15 if mid else 3.95; xc=X((bd[i]+bd[i+1])/2)
        b.at(xc,yc-t/2,z,180); b.arch(W,ow,fz,2.35,ap,HC,t,'PlasterGrey',seg=16,back=False,inner='Ochre',lip=.075,ld=.07,backp='JaliIn' if mid else None,unit=mid)
        y=t/2
        if mid: b.mullions(ow,fz,ap,y,'MarblePlain',(-1.0,-.45,.45,1.0),(fz+.06,1.25,2.2,2.75)); b.box(-.45,.45,y-.075,y-.01,fz,2.2,'Dark','bn')
        else:
            b.poly([(-ow/2,y,2.3),(ow/2,y,2.3),(ow/2,y,ap),(-ow/2,y,ap)],'Ochre'); b.poly([(-ow/2,y,fz),(ow/2,y,fz),(ow/2,y,2.3),(-ow/2,y,2.3)],'PlasterGrey')
            b.mould(-ow/2,ow/2,[(0,2.28),(.12,2.33),(.12,2.40),(0,2.44)],'PlasterWhite',caps=False,y=y)
            for q in ((-.66,-.52,fz,2.16),(.52,.66,fz,2.16),(-.52,.52,2.02,2.16)): b.box(q[0],q[1],y-.07,y,q[2],q[3],'PlasterWhite','n')
            b.unit([(-.52,y-.015,fz),(.52,y-.015,fz),(.52,y-.015,2.02),(-.52,y-.015,2.02)],'Door')
            if i in (0,4): b.at(*(xc,yc-t+.05),z,180); b.arch(1.0,.62,2.55,2.95,3.35,3.5,.1,'PlasterWhite',seg=10,back=False,backp='Dark'); 
        b.at(xc,yc-t/2,z,180); b.poly([(-ow/2-.12,-t/2,fz+.004),(ow/2+.12,-t/2,fz+.004),(ow/2+.12,t/2,fz+.004),(-ow/2-.12,t/2,fz+.004)],'Path')
    b.at(X(1159.5),yc,z,180); L=X(1201)-X(1118); b.mould(-L/2,L/2,[(0,4.95),(.07,5.0),(.07,5.08),(0,5.13)],'PlasterGrey'); b.mould(-L/2,L/2,[(0,HC-.16),(.09,HC-.12),(.09,HC),(0,HC)],'PlasterGrey')
    b.at(); a,c=X(1118),X(1201); x0,x1=X(1071),X(1249)
    V=lambda p,q,r,s_,m:b.poly([(*p,r),(*q,r),(*q,s_),(*p,s_)],m)
    V((a,yc),(a,yw),z,z+HC,'PlasterGrey');V((c,yw),(c,yc),z,z+HC,'PlasterGrey');V((x0,yw),(x0,yb),0,z+HW,'Plaster');V((x1,yb),(x1,yw),0,z+HW,'Plaster')
    for p,q,ow in ((1071,1084,0),(1084,1094,1.9),(1094,1138,0),(1138,1150.5,2.3),(1150.5,1168.5,3.2),(1168.5,1181,2.5),(1181,1249,0)):
        u,v=X(p),X(q)
        if not ow: V((u,yb),(v,yb),0,z+HW,'Plaster'); continue
        w=v-u; b.at((u+v)/2,yb+.11,0); lo=z+.10; ap=lo+(3.6 if ow>3 else 3.0 if ow>2 else 2.3)
        b.arch(w,ow,lo,ap-1.15,ap,z+HW,.22,'Plaster',seg=14,back=False,backp='JaliOut',lip=.07,ld=.05,unit=True); b.poly([(-w/2,-.11,0),(w/2,-.11,0),(w/2,-.11,lo),(-w/2,-.11,lo)],'Plaster')
        b.mullions(ow,lo,ap,.11,'MarblePlain',(-ow*.22,ow*.22),(lo+.05,lo+(ap-lo)*.45,lo+(ap-lo)*.68)); 
        if p==1168.5: b.box(-ow*.2,ow*.2,.03,.1,lo,lo+2.0,'Dark','bn')
        b.at()
    b.at((x0+x1)/2,yb); b.mould(x0,x1,[(0,z-.02),(.07,z),(.07,z+.06),(0,z+.08)],'Brick'); b.mould(x0,x1,[(0,z+HW-.5),(.1,z+HW-.44),(.1,z+HW-.36),(0,z+HW-.3)],'Plaster'); b.at()
    xs=X(1174.75)
    for i in range(5): b.box(xs-1.1-.3*(4-i),xs+1.1+.3*(4-i),yb-.34*(5-i),yb-.34*(4-i),0,(z+.08)*(i+1)/5,'Brick','bn',top='Path')
    for p,q,yf,h in ((1071,1118,yw,HW),(1118,1201,yc,HC),(1201,1249,yw,HW)): b.rect(X(p),X(q),yb,yf,[(0,z+h-.01),(.04,z+h),(.04,z+h+.06),(-.32,z+h+.06),(-.32,z+h-.35)],'PlasterGrey',cap='Roof')
    V((a,yb),(a,yw),z+HC,z+HW,'Plaster') if 0 else None
    b.poly([(a,yb,z+HC),(a,yw,z+HC),(a,yw,z+HW),(a,yb,z+HW)][::-1],'Plaster'); b.poly([(c,yw,z+HC),(c,yb,z+HC),(c,yb,z+HW),(c,yw,z+HW)][::-1],'Plaster')
    b.poly([(c,yb+.3,z+HC),(a,yb+.3,z+HC),(a,yb+.3,z+HW),(c,yb+.3,z+HW)],'PlasterGrey')
    put(b.mesh('Khwabgah'),'01')
# ------------------------------------------------------------------ PERIMETER
def wallbays(b,x,y0,y1,top,face,n,white=0):
    r=-90 if face=='w' else 90; sg=-1 if face=='w' else 1; L=(y1-y0)/n; st=1.08; W=L-st
    for i in range(n):
        yc=y0+(i+.5)*L; m='PlasterWhite' if (n-1-i)<white else 'Plaster'; mp='Plaster' if m=='PlasterWhite' else 'PlasterWhite'
        yA=yc+sg*st/2; b.at(x,yA,0,r)      # arch part, then stack of panels beside it
        b.at(x-sg*.07,yA,0,r); b.arch(W,W-.62,1.15,3.25,4.35,4.75,.14,m,seg=12,back=False,backp='PlasterWhite' if i%3 or white else 'Plaster',frame=(.13,4.58,.04),lip=.05,ld=.03)
        b.at(x,yA,0,r); b.panels(-W/2,W/2,4.75,5.62,[(-W/2+.2,W/2-.2)],4.88,5.42,.06,m,mp)
        b.at(x,yc-sg*W/2,0,r)
        for za,zb in ((1.15,1.95),(1.95,2.95),(2.95,3.75),(3.75,4.75),(4.75,5.62)): b.panels(-st/2,st/2,za,zb,[(-.33,.33)],za+.13,zb-.13,.07,m,mp)
        b.at(x,yc,0,r); b.poly([(-L/2,0,0),(L/2,0,0),(L/2,0,1.15),(-L/2,0,1.15)],m)
        b.mould(-L/2,L/2,[(0,5.62),(.10,5.68),(.10,5.76),(.03,5.80),(.03,top)],m,caps=i in(0,n-1)); b.mould(-L/2,L/2,[(.14,0),(.14,1.08),(0,1.15)],m,caps=i in (0,n-1))
    b.at()
def perimeter():
    H=6.35; b=B(); x0,x1=X(1249),X(1295); ya,yb=Y(430),Y(136)
    wallbays(b,x0,Y(379),yb,H,'w',17,white=3)
    V=lambda p,q,r,s_,m:b.poly([(*p,r),(*q,r),(*q,s_),(*p,s_)],m)
    V((x0,Y(418)),(x0,ya),0,H,'Plaster');V((x0,ya),(x1,ya),0,H,'Plaster');V((x1,yb),(x0,yb),0,H,'Plaster')
    for i in range(12): # quiet outer face
        u=ya+(yb-ya)/12*i; v=u+(yb-ya)/12; b.at(x1-.1,(u+v)/2,0,90); b.arch(v-u,2.4,.2,2.4,3.7,H,.2,'Plaster',seg=10,back=False,backp='Plaster')
        b.poly([(-(v-u)/2,-.1,0),((v-u)/2,-.1,0),((v-u)/2,-.1,.2),(-(v-u)/2,-.1,.2)],'Plaster')
    b.at(); b.rect(x0,x1,ya,yb,[(0,H-.01),(.05,H),(.05,H+.07),(-.32,H+.07),(-.32,H-.35)],'PlasterGrey',cap='Roof')
    for p,q,yy,w in ((1262,1282,150,12),(1262,1284,232,14)): b.box(X(p),X(q),Y(yy+w),Y(yy),H-.35,H+.55,'PlasterGrey',top='Roof')
    put(b.mesh('East_Range'),'02')
    b=B(); xw,x0=X(1071),X(1035); y0,y1=Y(205),Y(120); wallbays(b,xw,y0,y1,H,'e',6)
    V((x0,y1),(x0,y0),0,H,'Plaster'); b.at((x0+xw)/2,y0+.1); L=xw-x0
    b.arch(L,2.6,0,2.6,4.0,H,.2,'Plaster',seg=12,back=False,backp='Dark',lip=.05); b.at()
    b.rect(x0,xw,y0,y1,[(0,H-.01),(.05,H),(.05,H+.07),(-.32,H+.07),(-.32,H-.5)],'PlasterGrey',cap='Roof')
    yl=Y(379); b.box(xw-.5,xw,yl,y0,0,TS+1.15,'Plaster','bnt'); b.rect(xw-.5,xw,yl,y0,[(0,TS+1.15),(.07,TS+1.18),(.07,TS+1.28),(-.1,TS+1.36)],'PlasterWhite',cap='PlasterWhite')
    put(b.mesh('West_Range'),'02')
    # Lal Burj
    vh=10.4; b=B(vh); k=1/math.cos(math.pi/8); cx,cy,R=X(1062),Y(59.6),5.75; fw=2*R*math.tan(math.pi/8)
    b.at(cx,cy); b.lathe([(R*k,-5),(R*k,T)],8,'Brick')
    for i in range(8):
        an=i*45; a=math.radians(an); nx,ny=math.sin(a),-math.cos(a); t=.5
        b.at(cx+nx*(R-t/2),cy+ny*(R-t/2),T,an); court=i in (0,1,2)
        b.arch(fw,1.5 if court else 2.6,0,1.35,2.35,3.55,t,'Plaster',seg=12,back=False,backp='Dark' if court else 'Plaster',lip=.05)
        b.arch(fw,2.0,3.55,5.0,6.0,6.9,t,'Plaster',seg=12,back=False,backp='Dark',lip=.05,frame=(.55,6.4,.06))
        b.at(cx+nx*R,cy+ny*R,T,an); b.mould(-fw/2,fw/2,[(0,3.42),(.12,3.48),(.12,3.58),(0,3.64)],'Plaster',caps=False); b.mould(-fw/2,fw/2,[(0,6.9),(.16,6.97),(.16,7.1),(-.30,7.2)],'PlasterGrey',caps=False)
        r2=R-.30; f2=2*r2*math.tan(math.pi/8); b.at(cx+nx*r2,cy+ny*r2,T,an); b.panels(-f2/2,f2/2,7.2,8.9,[(-f2/2+.35,-.12),(.12,f2/2-.35)],7.5,8.5,.07,'Plaster'); b.mould(-f2/2,f2/2,[(0,8.9),(.14,8.97),(.14,9.15),(-.35,9.15),(-.35,8.8)],'PlasterGrey',caps=False)
    r3=R-.65; b.at(cx,cy); b.rings([[(r3*k*math.cos((q+.5)*math.pi/4),r3*k*math.sin((q+.5)*math.pi/4),T+8.8) for q in range(8)],[(2.2*math.cos((q+.5)*math.pi/4),2.2*math.sin((q+.5)*math.pi/4),T+9.0) for q in range(8)]],'Roof','Roof')
    b.at(); xa,xb,yy0,yy1=X(1035),X(1074),Y(120),Y(78)
    b.box(xa,xb-.01,yy0,yy1,0,T+5.5,'Plaster','bnte'); L=(yy1-yy0)/3
    for i in range(3): b.at(xb-.25,yy0+(i+.5)*L,T,90); b.arch(L,1.6,0,1.9,2.8,5.5,.5,'Plaster',seg=12,back=False,backp='Door' if i==1 else 'Plaster',frame=(.25,3.6,.06),lip=.05,unit=True)
    b.at(); b.rect(xa,xb,yy0,yy1,[(0,T+5.49),(.09,T+5.55),(.09,T+5.68),(-.3,T+5.68),(-.3,T+5.3)],'PlasterGrey',cap='Roof')
    put(b.mesh('Lal_Burj'),'02')
    # NE tower with ribbed dome
    vh=9.3; b=B(vh); cx,cy=X(1246),Y(60.5); R=2.4; b.at(cx,cy)
    b.box(-2.6,2.6,-2.6,2.4,-5,T,'Brick','bt'); b.box(-2.6,2.6,-2.6,2.4,T,T+4.3,'Plaster','bt'); b.rect(-2.6,2.6,-2.6,2.4,[(0,T+4.3),(.08,T+4.36),(.08,T+4.48),(-.2,T+4.6)],'Plaster',cap='PlasterGrey')
    fw=2*R*math.tan(math.pi/8); O=lambda p,m,cap=None:b.lathe([(r*k,z) for r,z in p],8,m,cap)
    O([(R+.08,T+4.6),(R+.08,T+5.0),(R,T+5.06)],'Plaster')
    for i in range(8):
        an=i*45; a=math.radians(an); nx,ny=math.sin(a),-math.cos(a); t=.3
        b.at(cx+nx*(R-t/2),cy+ny*(R-t/2),T,an); b.arch(fw,1.1,5.06,6.55,7.15,8.0,t,'Plaster',seg=12,back=False,backp='Dark',lip=.09,ld=.04)
        a2=a+math.pi/8; b.at(cx+math.sin(a2)*R*k,cy-math.cos(a2)*R*k,T); b.lathe([(.16,5.06),(.16,5.2),(.10,5.3),(.095,6.6),(.17,6.8),(.17,6.9)],8,'PlasterWhite','PlasterWhite')
        b.at(cx+math.sin(a2)*R*k,cy-math.cos(a2)*R*k,T,math.degrees(a2)); w=.06
        pr=[(0,6.9),(.12,6.95),(.2,7.2),(.45,7.3),(.6,7.5),(.85,7.55)]
        for (p,q),(p2,q2) in zip(pr,pr[1:]):
            h=lambda o:8.02-.40*o
            b.poly([(-w,-p,q),(w,-p,q),(w,-p2,q2),(-w,-p2,q2)],'PlasterWhite'); b.poly([(w,-p2,q2),(w,-p,q),(w,-p,h(p)),(w,-p2,h(p2))],'PlasterWhite'); b.poly([(-w,-p,q),(-w,-p2,q2),(-w,-p2,h(p2)),(-w,-p,h(p))],'PlasterWhite')
    b.at(cx,cy); O([(R,T+8.0),(3.5,T+7.52),(3.5,T+7.60),(2.9,T+7.92),(R+.05,T+8.28)],'PlasterGrey'); 
    rib=lambda i,n:(i%2)
    n=32; dp=[(2.42,T+8.25,0),(2.46,T+8.5,0),(2.58,T+8.55,0),(2.62,T+8.75,.02),(2.50,T+8.8,.05),(2.60,T+9.1,.05),(2.56,T+9.5,.05),(2.36,T+9.95,.05),(2.02,T+10.35,.055),(1.56,T+10.68,.06),(1.06,T+10.9,.07),(.74,T+11.0,.02),(.78,T+11.08,.14),(.50,T+11.22,.05),(.30,T+11.38,0)]
    b.lathe(dp,n,'Dome',fl=rib)
    b.lathe([(.30,T+11.38),(.14,T+11.5),(.12,T+11.62),(.30,T+11.78),(.30,T+11.88),(.10,T+12.05),(.09,T+12.18),(.22,T+12.32),(.08,T+12.5),(.07,T+12.6),(.15,T+12.7),(.04,T+12.85),(.0,T+13.3)],10,'Dome')
    b.at(cx-2.6,cy,T,-90); b.unit([(-.5,-.02,0),(.5,-.02,0),(.5,-.02,2.1),(-.5,-.02,2.1)],'Door')
    for q in ((-.64,-.5,0,2.25),(.5,.64,0,2.25),(-.5,.5,2.1,2.25)): b.box(q[0],q[1],-.08,0,q[2],q[3],'PlasterWhite','n')
    b.at(); put(b.mesh('NE_Tower',ang=40),'02')
    # NE pavilion
    b=B(); xf=X(1233); H=T+5.75; cm=bpy.data.meshes['DK_Column']; z=T+.22
    bays=((71,83,None),(83,91.5,9),(91.5,100,9),(100,108.5,9),(108.5,122,11))
    for p,q,fo in bays:
        u,v=Y(q),Y(p); W=v-u
        if not fo: b.at(xf+.15,(u+v)/2,T,-90); b.arch(W,2.0,.1,2.1,3.1,4.6,.3,'Plaster',foils=9,seg=3,back=False,backp='PlasterWhite',frame=(.3,3.5,.05),lip=.05,ld=.03); b.poly([(-W/2,-.15,0),(W/2,-.15,0),(W/2,-.15,.1),(-W/2,-.15,.1)],'Plaster')
        else:
            b.at(xf+.2,(u+v)/2,z,-90); b.arch(W,W-.46,2.05,2.05,3.0 if fo==9 else 3.35,T+4.6-z,.4,'Plaster',foils=fo,seg=4,back=False,frame=(.16,3.55,.05),lip=.05)
            put(cm,'02',(xf+.2,u,z),0,'NE_Column')
    put(cm,'02',(xf+.2,Y(83),z),0,'NE_Column')
    u,v=Y(122),Y(83); xr=xf+2.6; hh=T+4.0
    b.at(); b.box(xf-.12,xr,u-.28,v+.28,T,z,'PlasterWhite','be',top='Path')
    b.poly([(xr,v,z),(xr,u,z),(xr,u,hh),(xr,v,hh)],'PlasterWhite'); b.poly([(xf+.4,u,hh),(xf+.4,v,hh),(xr,v,hh),(xr,u,hh)],'PlasterWhite')
    b.poly([(xf,v,z),(xr,v,z),(xr,v,hh),(xf,v,hh)],'PlasterWhite'); b.poly([(xr,u,z),(xf,u,z),(xf,u,hh),(xr,u,hh)],'PlasterWhite')
    for q in (87.3,95.7,104.2,115.2): b.at(xr,Y(q),z,-90); b.unit([(-.5,-.03,0),(.5,-.03,0),(.5,-.03,2.05),(-.5,-.03,2.05)],'Door'); b.box(-.6,.6,-.06,0,2.05,2.17,'Plaster','n')
    b.at(); xe,ys_,yn_=X(1302),Y(126),Y(64)
    V((xf,Y(122)),(xf,ys_),0,T+4.6,'Plaster'); V((xf,yn_),(xf,Y(71)),0,T+4.6,'Plaster')
    b.at(xf,(ys_+yn_)/2,T,-90); L=yn_-ys_; n=9; b.panels(-L/2,L/2,4.6,5.75,[(-L/2+L/n*i+.15,-L/2+L/n*(i+1)-.15) for i in range(n)],4.85,5.3,.05,'Plaster')
    b.mould(-L/2,L/2,[(0,4.5),(.12,4.56),(.12,4.66),(0,4.72)],'Plaster'); b.mould(-L/2,L/2,[(0,5.48),(.14,5.55),(.14,5.66),(0,5.75)],'PlasterGrey')
    for i in range(5): xx=-L/2+L*(i+.5)/5; b.box(xx-.07,xx+.07,-.42,0,5.36,5.44,'Brick','n')
    b.at((xf+xe)/2,ys_,0); L=xe-xf
    for i in range(3): b.at(xf+(i+.5)*L/3,ys_+.15,T); b.arch(L/3,2.2,0,2.2,3.4,5.75,.3,'Plaster',seg=12,back=False,backp='PlasterGrey',lip=.04); b.poly([(-L/6,-.15,-T),(L/6,-.15,-T),(L/6,-.15,0),(-L/6,-.15,0)],'Plaster')
    b.at(); V((xe,ys_),(xe,yn_),0,H,'Plaster'); V((xe,yn_),(X(1256),yn_),0,H,'Plaster'); V((xe,yn_),(X(1256),yn_),-5,0,'Brick')
    b.rect(xf,xe,ys_,yn_,[(0,H-.01),(.05,H),(.05,H+.08),(-.32,H+.08),(-.32,H-.35)],'PlasterGrey',cap='Roof'); put(b.mesh('NE_Pavilion'),'02')
    b=B(); y0,y1=Y(64)-.45,Y(64)
    for a,c in ((X(1084),X(CX[0])-.2),(X(CX[5])+.2,X(1236))):
        b.box(a,c,y0,y1,T,T+1.15,'Plaster','bt'); b.rect(a,c,y0,y1,[(0,T+1.15),(.05,T+1.18),(.05,T+1.27),(-.12,T+1.36)],'PlasterWhite',cap='PlasterWhite')
    b.box(X(1252),X(1252)+.4,Y(136),Y(126),T,T+2.6,'Plaster'); put(b.mesh('Parapets'),'02')
# ------------------------------------------------------------------ PROPS
def cycad(seed):
    R=random.Random(seed); b=B()
    b.lathe([(.17,0,.1),(.15,.15,.14),(.16,.30,.14),(.18,.40,.1),(.08,.50,0)],10,'Wood','Wood')
    for k in range(46):
        t=k*2.39996; tier=k/46; el=1.35-1.15*tier+R.uniform(-.07,.07); L=R.uniform(.95,1.15); n=9; w=.145
        d=(math.cos(t),math.sin(t)); s=(-d[1],d[0]); P=[]
        for i in range(n+1):
            f=i/n; a=el-.85*f*f; 
            if i==0: r,z=.05,.46
            else: r+=L/n*math.cos(a); z+=L/n*math.sin(a)
            P.append((d[0]*r,d[1]*r,z))
        for i in range(n):
            p,q=P[i],P[i+1]; ww=w*math.sin(math.pi*min(1,(i+1.2)/(n+1)))**.6; 
            for sg in (1,-1):
                tip=(q[0]+s[0]*ww*sg+d[0]*.09,q[1]+s[1]*ww*sg+d[1]*.09,q[2]+.05); tri=[p,q,tip] if sg<0 else [q,p,tip]
                u=[(0,f*.5) for f in (0,1,1)]; u=[(.1,.1),(.1,.4),(.8,.5)]
                b.poly(tri,'Foliage',u); b.poly([(x,y,z-.006) for x,y,z in tri[::-1]],'Foliage',u)
    return b.mesh('Cycad',weld=False,ang=60)
def blob(name,sub,r,seed,m,sq=(1,1,1),amp=.1,z=0):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1); R=random.Random(seed)
    b=B()
    for v in bm.verts: k=1+R.uniform(-amp,amp); v.co=Vector((v.co.x*r*sq[0]*k,v.co.y*r*sq[1]*k,v.co.z*r*sq[2]*k+z))
    for f in bm.faces: b.poly([tuple(v.co) for v in f.verts],m)
    bm.free(); return b
def bed(seed):
    """L-shaped marigold bed, corner at origin, arms along +x and +y"""
    R=random.Random(seed); b=B(); A,C,w=5.2,3.6,.95
    def hgt(x,y):
        if x<=w and y<=w: e=min(x,y) if 0 else min(min(x,y),9)
        elif x>w: e=min(y,w-y,A-x)
        else: e=min(x,w-x,C-y)
        return .34*min(1,max(0,e)/.22)**.5
    def patch(x0,x1,y0,y1,nx,ny):
        G=[[None]*(ny+1) for _ in range(nx+1)]
        for i in range(nx+1):
            for j in range(ny+1):
                x,y=x0+(x1-x0)*i/nx,y0+(y1-y0)*j/ny; h=hgt(x,y); G[i][j]=(x,y,h*(R.uniform(.8,1.2) if 0 else 1))
        for i in range(nx):
            for j in range(ny): b.poly([G[i][j],G[i+1][j],G[i+1][j+1],G[i][j+1]],'Marigold')
    patch(0,w,0,w,4,4);patch(w,A,0,w,12,4);patch(0,w,w,C,4,8)
    for _ in range(NFL):
        if R.random()<.62: x,y=R.uniform(.05,A-.05),R.uniform(.06,w-.06)
        else: x,y=R.uniform(.06,w-.06),R.uniform(.05,C-.05)
        h=hgt(x,y)+R.uniform(-.01,.05); r=R.uniform(.030,.046); t0=R.uniform(0,6); L=[(x+r*math.cos(t0+k*math.pi*2/6),y+r*math.sin(t0+k*math.pi*2/6),h) for k in range(6)]
        for k in range(6): b.poly([L[k],L[(k+1)%6],(x,y,h+r*.55)],'Flower')
    for (x,y) in ((-.1,-.1),(A+.1,-.1),(A+.1,w+.1),(w+.1,C+.1),(-.1,C+.1)):
        b.at(x,y,0,R.uniform(0,90)); b.lathe([(.02,0),(.016,1.0)],4,'Wood','Wood')
    b.at(); return b.mesh(f'Marigold_Bed',ang=60)
def fence(L):
    b=B(); n=int(L/.17); h=.95
    for i in range(n+1):
        x=-L/2+L*i/n; b.at(x,0,0); b.box(-.011,.011,-.011,.011,.06,h-.09,'Iron','bt'); b.lathe([(.011,h-.09),(.026,h-.04),(.0,h+.04)],4,'Iron')
    b.at()
    for z in (.14,.48,h-.12): b.box(-L/2,L/2,-.016,.016,z-.014,z+.014,'Iron','')
    for i in range(int(L/1.8)+1): b.at(-L/2+i*1.8+.2); b.box(-.018,.018,-.018,.018,0,h,'Iron','b')
    return b.mesh('Iron_Fence')
def props():
    c=cycad(3); 
    for i,(px,py) in enumerate(((1133,204),(1186,204),(1133,258),(1186,258))): put(c,'04',(X(px),Y(py),.02),i*77,f'Cycad_{i}')
    s=blob('s',3,.34,4,'Shrub',(1,1,1.15),.085,.38).mesh('Topiary',ang=60)
    for i,(px,py) in enumerate(((1150,152),(1169,152),(1087,152),(1232,152),(1087,222),(1087,241),(1232,222),(1232,241),(1087,311),(1232,311),(1150,311),(1169,311))): put(s,'04',(X(px),Y(py),0),i*50,f'Topiary_{i}')
    for i,(px,py,r) in enumerate(((1089,309,0),(1230,309,90),(1230,154,180),(1089,154,270))): put(BED[0] if BED else BED.append(bed(8)) or BED[0],'04',(X(px),Y(py),.02),r,f'Marigold_Bed_{i}')
    f=fence(11.4)
    for i,px in enumerate((1094.5,1225)): put(f,'04',(X(px),Y(379)+.75,TS),0,f'Fence_Khwabgah_{i}')
    p=B(); p.lathe([(.12,0),(.18,.26),(.20,.27),(.20,.32),(.17,.32),(.16,.29)],10,'Terracotta','Soil'); R=random.Random(2)
    for k in range(16):
        t=k*2.4; l=R.uniform(.35,.6); e=R.uniform(.5,1.3); a=(0,0,.3); d=(math.cos(t),math.sin(t)); m=(d[0]*l*.5*math.cos(e),d[1]*l*.5*math.cos(e),.3+l*.7*math.sin(e)); q=(d[0]*l,d[1]*l,.3+l*.75*math.sin(e)); w=.05; s_=(-d[1]*w,d[0]*w)
        A=(m[0]+s_[0],m[1]+s_[1],m[2]);C=(m[0]-s_[0],m[1]-s_[1],m[2])
        for tri in ((a,C,A),(A,C,q)): p.poly(tri,'Foliage',[(.1,.1),(.5,.3),(.8,.5)]); p.poly([(x,y,z-.005) for x,y,z in tri[::-1]],'Foliage',[(.1,.1),(.5,.3),(.8,.5)])
    pm=p.mesh('Potted_Plant',weld=False)
    for i,py in enumerate((84.5,90,93,98.5,101.5,107,110.5,120)): put(pm,'04',(X(1233)+(.75 if i%2 else -.45),Y(py),T+(.22 if i%2 else 0)),i*63,f'Pot_{i}')
    # trees beyond the walls for a believable horizon
    R=random.Random(11); TM=[]
    for v in range(2):
        b=blob('t',2,1,20+v,'Tree',(2.3,2.3,2.0),.16,4.8); 
        for k in range(2):
            o=blob('t',1,1,40+v*3+k,'Tree',(1.5,1.5,1.3),.16,4.0); dx,dy=((1.7,.6),(-1.4,-1.0))[k]
            for f_,m_ in zip(o.f,o.m): b.poly([(o.v[i][0]+dx,o.v[i][1]+dy,o.v[i][2]) for i in f_],m_)
        b.lathe([(.28,-.3),(.18,3.6)],6,'Wood'); TM.append(b.mesh(f'Tree_{v}',ang=80))
    spots=[(-62,62,-5),(-48,70,-5),(-34,60,-5),(-18,72,-5),(-4,67,-5),(12,71,-5),(27,66,-5),(42,70,-5),(58,64,-5),(-44,-20,0),(-52,-4,0),(-40,-38,0),(-56,-52,0),(-20,-66,0),(16,-68,0),(48,-30,0),(54,6,0),(-27,58,-5),(-10,60,-5),(5,59,-5),(20,60,-5),(35,61,-5),(50,60,-5),(-38,12,0),(-36,-12,0),(-37,-30,0)]
    for i,(x,y,z) in enumerate(spots): put(TM[i%2],'04',(x,y,z),R.uniform(0,360),f'Tree_{i}')
BED=[]
def neighbours():
    b=B(10.9); x0,x1,y0,y1=X(1193),X(1237),Y(470),Y(424); h=10.4
    for (cx,cy),L,r in ((((x0+x1)/2,y0),x1-x0,0),((x1,(y0+y1)/2),y1-y0,90),(((x0+x1)/2,y1),x1-x0,180),((x0,(y0+y1)/2),y1-y0,-90)):
        n=max(3,round(L/2.6)); w=L/n; b.at(cx,cy,0,r)
        b.poly([(-L/2,0,0),(L/2,0,0),(L/2,0,7.2),(-L/2,0,7.2)],'Brick'); b.panels(-L/2,L/2,7.2,h,[(-L/2+w*(i+.5)-.5,-L/2+w*(i+.5)+.5) for i in range(n)],8.0,9.4,.15,'Brick','Dark'); b.mould(-L/2,L/2,[(0,h-.5),(.08,h-.46),(.08,h-.36),(0,h-.32)],'Brick',caps=False)
    b.at(); b.rect(x0,x1,y0,y1,[(0,h),(-.3,h),(-.3,h-.4)],'Brick',cap='Roof'); put(b.mesh('Brick_Block'),'02')
    b=B(); x0,x1,y0,y1=X(1012),X(1068),Y(400),Y(335); h=5.2
    for (cx,cy),L,r,n in ((((x0+x1)/2,y0),x1-x0,0,4),((x1,(y0+y1)/2),y1-y0,90,5),(((x0+x1)/2,y1),x1-x0,180,4),((x0,(y0+y1)/2),y1-y0,-90,5)):
        w=L/n
        for i in range(n):
            rr=math.radians(r); lx=-L/2+w*(i+.5); b.at(cx+math.cos(rr)*lx-math.sin(rr)*.15,cy+math.sin(rr)*lx+math.cos(rr)*.15,0,r); b.arch(w,1.9,0,2.4,3.5,h,.3,'Plaster',seg=10,back=False,backp='Dark' if i%2 else 'PlasterGrey',frame=(.3,4.0,.05),lip=.05)
    b.at(); b.rect(x0,x1,y0,y1,[(0,h-.01),(.07,h+.02),(.07,h+.12),(-.3,h+.12),(-.3,h-.3)],'PlasterGrey',cap='Roof'); b.at((x0+x1)/2,(y0+y1)/2); b.lathe([(2.6,h-.3),(2.6,h+.5),(2.4,h+1.2),(1.7,h+1.9),(.8,h+2.25),(.1,h+2.4)],16,'Dome','Dome'); put(b.mesh('West_Hammam'),'02')
def human():
    b=B(); b.lathe([(.07,0),(.09,.1),(.10,.45),(.17,.85),(.16,1.05),(.22,1.38),(.07,1.46),(.065,1.50),(.10,1.56),(.115,1.64),(.07,1.73),(.01,1.75)],10,'Human'); me=b.mesh('Human_1m75')
    for i,l in enumerate(((X(1136),Y(131),T),(X(1153),Y(119),F),(X(1228),Y(98),T))): put(me,'99',l,name=f'Human_1m75_{i}').hide_render=True
def light():
    sc=bpy.context.scene; l=bpy.data.lights.new('Sun_Preview','SUN'); l.energy=4.6; l.color=(1,.86,.66); l.angle=.012
    o=bpy.data.objects.new('Sun_Preview',l); o.rotation_euler=Vector((-.62,-.62,.46)).to_track_quat('Z','Y').to_euler(); o.location=(0,0,30); COL['99'].objects.link(o)
    w=sc.world or bpy.data.worlds.new('World'); sc.world=w; w.use_nodes=True; nt=w.node_tree; nt.nodes.clear()
    N=nt.nodes.new; g,mp,sep,r,bg,out=N('ShaderNodeTexCoord'),None,N('ShaderNodeSeparateXYZ'),N('ShaderNodeValToRGB'),N('ShaderNodeBackground'),N('ShaderNodeOutputWorld')
    nt.links.new(g.outputs['Generated'],sep.inputs[0]); nt.links.new(sep.outputs['Z'],r.inputs[0]); nt.links.new(r.outputs[0],bg.inputs[0]); nt.links.new(bg.outputs[0],out.inputs[0])
    e=r.color_ramp.elements; e[0].position=0; e[0].color=(.70,.73,.76,1); e[1].position=.45; e[1].color=(.16,.33,.66,1); bg.inputs[1].default_value=.8
    sc.view_settings.view_transform='Standard'; sc.view_settings.exposure=0
    sc.render.engine=ENGINE
    for k,v in (('use_raytracing',True),('taa_render_samples',48),('use_shadows',True),('use_fast_gi',True)):
        try: setattr(sc.eevee,k,v)
        except Exception: pass
def probes():
    for n,loc,sc_,res in (('Probe_Court',(X(1160),-3,5.2),(34,50,6.5),(24,34,7)),('Probe_Diwan',(0,(Y(CY[0])+Y(CY[5]))/2+.2,F+2.15),(8.6,8.6,2.25),(22,22,8))):
        l=bpy.data.lightprobes.new(n,'VOLUME'); o=bpy.data.objects.new(n,l); o.location=loc; o.scale=sc_; COL['99'].objects.link(o)
        for k,v in (('resolution_x',res[0]),('resolution_y',res[1]),('resolution_z',res[2]),('bake_samples',512),('surfel_density',12),('capture_distance',8),('dilation_threshold',.5),('dilation_radius',3.0),('intensity',1.15 if n=='Probe_Court' else 1.9)):
            try: setattr(l,k,v)
            except Exception as e: print(n,k,e)
def tris():
    r={};tot=0;per={}
    for c in bpy.data.collections:
        if c.name[:2] in ('01','02','03','04'):
            n=0
            for o in c.objects:
                if o.type=='MESH': q=sum(len(p.vertices)-2 for p in o.data.polygons); n+=q; per[o.data.name]=per.get(o.data.name,0)+q
            r[c.name]=n;tot+=n
    r['TOTAL']=tot;r['per']=per;return r
def cam(name,loc,target,lens,shift=(0,0)):
    c=bpy.data.cameras.get(name) or bpy.data.cameras.new(name); c.lens=lens; c.shift_x,c.shift_y=shift; c.clip_end=500; c.clip_start=.05
    o=bpy.data.objects.get(name) or bpy.data.objects.new(name,c)
    if o.name not in COL['99'].objects: COL['99'].objects.link(o)
    o.location=loc; o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
VIEWS={'photo03':((X(1159.5)-.5,Y(270),1.5),(X(1159.5)-.5,Y(0),1.5),35.1,(.055,-.032)),
 'photo01':((X(1088),Y(333),TS+1.55),(X(1150),Y(245),2.2),30,(0,0)),
 'photo28':((X(1098),Y(129),T+1.6),(X(1155),Y(378),1.7),33,(0,0)),
 'photo24':((X(1091),Y(143),T+1.45),(X(1143),Y(98),3.9),30,(0,0)),
 'photo15':((X(1186),Y(71.5),F+1.5),(X(1120),Y(86),F+1.35),26,(0,0)),
 'photo07':((X(1172),Y(196),1.6),(X(1153),Y(110),3.0),33,(0,0)),
 'photo05':((X(1206),Y(131),T+1.6),(X(1248),Y(86),4.6),26,(0,0)),
 'photo20':((X(1156),Y(72),F+1.6),(X(1163),Y(200),F-.4),26,(0,0)),
 'khwabgah':((X(1178),Y(318),TS+1.5),(X(1150),Y(379),3.0),26,(0,0)),
 'aerial':((X(1159.5),Y(500),44),(X(1159.5),Y(205),0),33,(0,0))}
EXPO={'photo15':.9,'photo20':.7,'khwabgah':.35}
def render(names,tag='v02_',res=(1200,806)):
    sc=bpy.context.scene; sc.render.resolution_x,sc.render.resolution_y=res; sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=90
    for n in names: sc.camera=cam('Cam_'+n,*VIEWS[n]); sc.view_settings.exposure=EXPO.get(n,0); sc.render.filepath=os.path.join(ROOT,'renders',tag+n+'.jpg'); bpy.ops.render.render(write_still=True)
    sc.view_settings.exposure=0
SEG=6; NFL=240; ENGINE='BLENDER_EEVEE'
def build():
    BED.clear(); setup();ground();diwan();khwabgah();perimeter();neighbours();props();human();light();probes()
    sc=bpy.context.scene; sc.unit_settings.system='METRIC'; sc.unit_settings.scale_length=1.0
