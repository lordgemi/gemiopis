"""A real 3D office (metres), drawn cartoon-style. x right, y up, z away from the default camera."""
import math, random
import numpy as np, cv2
import cairocffi as cairo
import draw as D, act, views, props as P
from draw import INK, rgb, mix
W,H=D.W,D.H
def norm(v): l=math.sqrt(sum(a*a for a in v)) or 1; return tuple(a/l for a in v)
class Cam:
    def __init__(s,pos,at,fov=38,roll=0.,focus=None,near=False):
        s.p,s.at,s.fov,s.roll,s.near=pos,at,fov,roll,near; s.fw=norm(tuple(b-a for a,b in zip(pos,at))); s.rt=norm((s.fw[2],0,-s.fw[0]))
        f,r=s.fw,s.rt; s.up=(f[1]*r[2]-f[2]*r[1],f[2]*r[0]-f[0]*r[2],f[0]*r[1]-f[1]*r[0]); s.f=H/2/math.tan(math.radians(fov)/2); s.focus=focus or math.dist(pos,at); s.cr,s.sr=math.cos(roll),math.sin(roll); s.pitch=math.asin(max(-1,min(1,f[1])))
    def v(s,q):
        d=(q[0]-s.p[0],q[1]-s.p[1],q[2]-s.p[2]); return (d[0]*s.rt[0]+d[1]*s.rt[1]+d[2]*s.rt[2],d[0]*s.up[0]+d[1]*s.up[1]+d[2]*s.up[2],d[0]*s.fw[0]+d[1]*s.fw[1]+d[2]*s.fw[2])
    def scr(s,v):
        x,y=v[0]/v[2]*s.f,-v[1]/v[2]*s.f; return (W/2+x*s.cr-y*s.sr,H/2+x*s.sr+y*s.cr)
def lerp_cam(a,b,e): return Cam(tuple(x+(y-x)*e for x,y in zip(a.p,b.p)),tuple(x+(y-x)*e for x,y in zip(a.at,b.at)),a.fov+(b.fov-a.fov)*e,a.roll+(b.roll-a.roll)*e,a.focus+(b.focus-a.focus)*e,b.near)
LIGHT=norm((-.45,.8,-.4))
class Scene:
    """collects things, sorts them by distance, draws with light, haze and depth of field"""
    def __init__(s,cam,light,lit=False): s.cam,s.light,s.items,s.lit=cam,light,[],lit; s.dim={"day":0,"dusk":.03,"night":.55}[light] if not lit else .13; s.haze=rgb({"day":"#DDEBF0","dusk":"#F3BFA0","night":"#141B3C"}[light])
    def tone(s,col,n,z):
        col=rgb(col) if isinstance(col,str) else col; k=sum(a*b for a,b in zip(n,LIGHT)); col=mix(col,(1,1,1),.16*k) if k>0 else mix(col,rgb("#2A2350"),-.34*k)
        if s.light=="dusk": col=mix(col,rgb("#FF9A55"),.07)
        if s.dim: col=mix(col,rgb("#121A44"),s.dim)
        return mix(col,s.haze,min(.30,max(0,(z-2.6)*.034)))
    def poly(s,c,pts,col,n=(0,1,0),lw=2.2,cull=True,alpha=1,tone=True):
        cm=s.cam
        if cull and sum((cm.p[i]-pts[0][i])*n[i] for i in range(3))<=0: return False
        V=[cm.v(p) for p in pts]; N=.14
        if all(v[2]<N for v in V): return False
        if any(v[2]<N for v in V):
            o=[]
            for i,a in enumerate(V):
                b=V[(i+1)%len(V)]
                if a[2]>=N: o.append(a)
                if (a[2]>=N)!=(b[2]>=N): k=(N-a[2])/(b[2]-a[2]); o.append(tuple(a[j]+(b[j]-a[j])*k for j in range(3)))
            V=o
            if len(V)<3: return False
        S=[cm.scr(v) for v in V]
        if max(p[0] for p in S)<-40 or min(p[0] for p in S)>W+40 or max(p[1] for p in S)<-40 or min(p[1] for p in S)>H+40: return False
        z=sum(v[2] for v in V)/len(V); cl=s.tone(col,n,z) if tone else (rgb(col) if isinstance(col,str) else col); c.move_to(*S[0]); [c.line_to(*p) for p in S[1:]]; c.close_path(); c.set_source_rgba(*cl,alpha)
        if lw: c.fill_preserve(); c.set_source_rgba(*mix(INK,s.haze,min(.5,max(0,(z-2)*.06))),1 if alpha>.9 else .5); c.set_line_width(max(.8,min(8,lw*3.4/z))); c.stroke()
        else: c.fill()
        return True
    def box(s,c,x,y,z,w,h,d,col,lw=2.2,front=None):
        """x,z centre; y bottom"""
        a,b,e,f=x-w/2,x+w/2,z-d/2,z+d/2; t=y+h
        s.poly(c,[(a,y,f),(b,y,f),(b,t,f),(a,t,f)],col,(0,0,1),lw); s.poly(c,[(a,y,e),(a,y,f),(a,t,f),(a,t,e)],col,(-1,0,0),lw); s.poly(c,[(b,y,e),(b,y,f),(b,t,f),(b,t,e)],col,(1,0,0),lw)
        s.poly(c,[(a,y,e),(b,y,e),(b,t,e),(a,t,e)],front or col,(0,0,-1),lw); s.poly(c,[(a,t,e),(b,t,e),(b,t,f),(a,t,f)],col,(0,1,0),lw)
        if y>1.5: s.poly(c,[(a,y,e),(b,y,e),(b,y,f),(a,y,f)],col,(0,-1,0),lw)
    def label(s,c,o,ux,uy,n,w,h,fn):
        """draw a flat picture on a surface: o = its centre, ux / uy = right and up, w x h metres, fn draws in a 1000-wide box"""
        cm=s.cam
        if sum((cm.p[i]-o[i])*n[i] for i in range(3))<=.02: return
        P=lambda a,b: cm.v(tuple(o[i]+ux[i]*a+uy[i]*b for i in range(3))); q0,qx,qy=P(0,0),P(w/2,0),P(0,h/2)
        if min(q0[2],qx[2],qy[2],P(-w/2,0)[2])<.5 or max(qx[2],P(-w/2,0)[2])/max(.1,min(qx[2],P(-w/2,0)[2]))>2.3: return
        S0=cm.scr(q0); A=cm.scr(P(-w/2,0)); B=cm.scr(qx); T=cm.scr(P(0,-h/2)); U=cm.scr(qy); k=1000; hh=k*h/w
        c.save(); c.transform(cairo.Matrix((B[0]-A[0])/k,(B[1]-A[1])/k,(T[0]-U[0])/hh,(T[1]-U[1])/hh,S0[0],S0[1])); fn(c); c.restore()
    def add(s,pos,fn,bias=0.,tag=None):
        v=s.cam.v(pos)
        if v[2]>-.6: s.items.append((v[2]-bias,fn,tag,v))
    def shadow(s,c,x,z,rx,rz,a=.22):
        pts=[(x+math.cos(i/9*math.pi)*rx,.004,z+math.sin(i/9*math.pi)*rz) for i in range(18)]; V=[s.cam.v(p) for p in pts]
        if min(v[2] for v in V)<.2: return
        S=[s.cam.scr(v) for v in V]; c.move_to(*S[0]); [c.line_to(*p) for p in S[1:]]; c.close_path(); c.set_source_rgba(.08,.06,.2,a); c.fill()
    def render(s,c,shell):
        cm=s.cam; s.items.sort(key=lambda i:-i[0]); f0=cm.focus; far=f0+.75+f0*.18; nr=f0-.55
        def soft(fn,div,sig,clear):
            im=cairo.ImageSurface(cairo.FORMAT_ARGB32,W//div,H//div); cc=cairo.Context(im); cc.set_line_join(cairo.LINE_JOIN_ROUND); cc.set_line_cap(cairo.LINE_CAP_ROUND); cc.scale(1/div,1/div); fn(cc); im.flush()
            a=np.frombuffer(im.get_data(),np.uint8).reshape(H//div,W//div,4); a=cv2.GaussianBlur(a,(0,0),sig); a=np.ascontiguousarray(cv2.resize(a,(W,H),interpolation=cv2.INTER_LINEAR)); return a
        def paint(a): im=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H,data=bytearray(a.tobytes()),stride=W*4); c.set_source_surface(im); c.paint()
        fars=[i for i in s.items if i[0]>far]; mids=[i for i in s.items if nr<=i[0]<=far]; nears=[i for i in s.items if i[0]<nr]
        amt=max(0,min(1,(4.4-f0)/2.6))
        if amt>.05: paint(soft(lambda q:(shell(q),[i[1](q) for i in fars]),3,.5+2.0*amt,False))
        else: shell(c); [i[1](c) for i in fars]
        [i[1](c) for i in mids]
        if nears:
            if f0<3.4: paint(soft(lambda q:[i[1](q) for i in nears],4,3.2,True))
            else: [i[1](c) for i in nears]
# ------------------------------------------------------------------ the building
SEAT={"migs":(-.78,0.),"bea":(.78,0.),"jopay":(-1.75,2.35),"dan":(.05,2.35),"rico":(1.95,2.35)}
EXTRA=[(-2.75,4.7),(-1.1,4.7),(.55,4.7),(2.2,4.7),(3.6,4.7),(-3.4,2.35),(3.55,2.35),(-2.5,0.),(2.5,0.),(-3.9,0.),(3.8,0.)]
HEADY=1.24; STANDY=1.68
def buildings(S,c):
    r=random.Random(7); col={"day":"#8FB3CE","dusk":"#9A4F6B","night":"#0E1436"}[S.light]
    def tower(x,z,w,h,d,q):
        S.box(c,x,-14,z,w,h+14,d,mix(rgb(col),(1,1,1),q),1)
        for i in range(int(h/1.3)+7):
            for j in range(int(w/1.1)):
                if r.random()<(.55 if S.light!="day" else .35): a,b=x-w/2+.35+j*1.1,-7+i*1.3; S.poly(c,[(a,b,z-d/2-.01),(a+.5,b,z-d/2-.01),(a+.5,b+.7,z-d/2-.01),(a,b+.7,z-d/2-.01)],"#FFE08A" if S.light!="day" else "#D8EEF9",(0,0,-1),0,tone=False)
    for i in range(9): tower(-17+i*4.3,30,3.4,r.uniform(1,10),3,.12)
    for i in range(6): tower(-13+i*5.2,20,3.0,r.uniform(-1,6),3,0)
    for i in range(6):
        z=-6+i*4; hh=r.uniform(0,7); x=-20; S.box(c,x,-14,z,3,hh+14,3,mix(rgb(col),(1,1,1),.06),1)
def sky(S,c):
    a,b={"day":("#7CC6EE","#EAF7FD"),"dusk":("#E8604F","#FFD793"),"night":("#0B1130","#2E3A6E")}[S.light]; g=cairo.LinearGradient(0,0,0,H*.62); g.add_color_stop_rgb(0,*rgb(a)); g.add_color_stop_rgb(1,*rgb(b)); c.set_source(g); c.paint()
def wall_windows(S,c,axis,at,lo,hi,n,wins,col,top=2.9,sill=.95,head=2.45):
    P=(lambda u,y:(u,y,at)) if axis=="z" else (lambda u,y:(at,y,u)); Q=lambda a,b,y0,y1,cc,lw=2: S.poly(c,[P(a,y0),P(b,y0),P(b,y1),P(a,y1)],cc,n,lw)
    Q(lo,hi,0,sill,col); Q(lo,hi,head,top,col); u=lo
    for a,b in wins+[(hi,hi)]:
        if a>u: Q(u,a,sill,head,col,0)
        u=b
    for a,b in wins:
        m=(a+b)/2
        for p,q in((a-.05,a+.03),(m-.025,m+.025),(b-.03,b+.05)): Q(p,q,sill,head,"#F4F1E8",1.6)
        Q(a-.1,b+.1,sill-.06,sill+.03,"#F4F1E8",1.8); Q(a-.05,b+.05,head-.03,head+.05,"#F4F1E8",1.6)
        S.poly(c,[P(a+.1,sill+.05),P(a+.45,sill+.05),P(a+.9,head-.05),P(a+.55,head-.05)],"#ffffff",n,0,alpha=.16,tone=False)
def office_shell(S,c):
    sky(S,c); buildings(S,c); getattr(S,"show",None) is not None and __import__("places").fireworks(S,c,S.show); X0,X1,Z0,Z1,T=-5.2,4.55,-6.2,6.6,2.9
    S.poly(c,[(X0,0,-13),(9,0,-13),(9,0,Z1),(X0,0,Z1)],"#A5A3B5",(0,1,0),0)
    for i in range(14): x=X0+i*1.0; S.poly(c,[(x,.001,Z0),(x+.02,.001,Z0),(x+.02,.001,Z1),(x,.001,Z1)],"#8D8BA0",(0,1,0),0)
    for i in range(13): z=Z0+i*1.0; S.poly(c,[(X0,.001,z),(9,.001,z),(9,.001,z+.02),(X0,.001,z+.02)],"#8D8BA0",(0,1,0),0)
    if S.light!="night":
        for i in range(4): x=-4.2+i*2.3; S.poly(c,[(x,.002,6.4),(x+1.5,.002,6.4),(x+.4,.002,2.6),(x-1.1,.002,2.6)],"#FFE9B0" if S.light=="day" else "#FFB070",(0,1,0),0,alpha=.28,tone=False)
    S.poly(c,[(X0,T,-13),(X1,T,-13),(X1,T,Z1),(X0,T,Z1)],"#E6E9E6",(0,-1,0),0)
    for zz in(-3.2,-.9,1.4,3.7,5.6):
        for i in range(4): x=-3.9+i*2.2; S.poly(c,[(x,T-.01,zz),(x+1.4,T-.01,zz),(x+1.4,T-.01,zz+.35),(x,T-.01,zz+.35)],"#FFFDF0" if S.light!="night" else "#5A6690",(0,-1,0),1.6,tone=S.light=="night")
    wall_windows(S,c,"z",Z1,X0,X1,(0,0,-1),[(-4.6,-2.7),(-2.2,-.3),(.2,2.1),(2.6,4.2)],"#BFD8D2"); wall_windows(S,c,"x",X0,Z0,Z1,(1,0,0),[(-5,-3),(-2,0),(1,3),(4,6)],"#A9C8C1")
    # wall opposite the windows, behind the default camera
    S.poly(c,[(X0,0,Z0),(X1+4.4,0,Z0),(X1+4.4,T,Z0),(X0,T,Z0)],"#E9C9A0",(0,0,1),2); 
    for i,q in enumerate(("#F0544F","#1FA39A","#F2B632")): S.poly(c,[(-3.6+i*1.5,1.2,Z0+.01),(-2.5+i*1.5,1.2,Z0+.01),(-2.5+i*1.5,2.2,Z0+.01),(-3.6+i*1.5,2.2,Z0+.01)],q,(0,0,1),2.2)
    glass_wall(S,c,X1,-1.3,4.4); S.poly(c,[(X1,0,Z0),(X1,0,-1.3),(X1,T,-1.3),(X1,T,Z0)],"#D7DFE8",(-1,0,0),2); S.poly(c,[(X1,0,4.4),(X1,0,Z1),(X1,T,Z1),(X1,T,4.4)],"#D7DFE8",(-1,0,0),2)
def glass_wall(S,c,x,z0,z1):
    if S.cam.p[0]<x:   # look into the war room
        S.poly(c,[(8.6,0,z0),(8.6,0,z1),(8.6,2.9,z1),(8.6,2.9,z0)],"#C9D2EA",(-1,0,0),2); S.poly(c,[(x,0,z1),(8.6,0,z1),(8.6,2.9,z1),(x,2.9,z1)],"#BAC5E2",(0,0,-1),2)
        S.box(c,6.55,.70,1.4,1.3,.06,2.9,"#8A5A3B")
        [S.box(c,xx,.3,zz,.45,.75,.12,"#5B6478") for xx in(5.6,7.5) for zz in(.4,1.4,2.4)]
    S.poly(c,[(x,0,z0),(x,0,z1),(x,2.9,z1),(x,2.9,z0)],"#CFE6F2",(-1,0,0),0,cull=False,alpha=.20,tone=False)
    for z in(z0,z0+1.43,z0+2.85,z0+4.28,z1): S.poly(c,[(x,0,z-.03),(x,0,z+.03),(x,2.9,z+.03),(x,2.9,z-.03)],"#5B6478",(-1,0,0),1.4,cull=False)
    for y in(.04,1.0,2.35): S.poly(c,[(x,y-.02,z0),(x,y-.02,z1),(x,y+.02,z1),(x,y+.02,z0)],"#5B6478",(-1,0,0),1,cull=False)
def signs(S):
    def board(c):
        def f(q): D.rr(q,-500,-320,1000,640,30); D.fill(q,"#ffffff" if S.light!="night" else "#8791B8",16); D.text(q,"DAYS WITHOUT DUMP",0,-190,82,"#33303D"); D.text(q,"0",0,240,480,"#D63F3C")
        S.label(c,(2.35-.0,1.72,6.56),(1,0,0),(0,1,0),(0,0,-1),.0001,.0001,lambda q:0); S.label(c,(-.02,1.9,6.5),(1,0,0),(0,1,0),(0,0,-1),0.0001,.0001,lambda q:0); S.label(c,(4.52,1.8,5.5),(0,0,-1),(0,1,0),(-1,0,0),1.5,.96,f)
    S.add((4.5,1.8,5.5),board)
    def hang(c):
        for x in(-1.1,1.1): S.box(c,x,2.5,3.5,.02,.4,.02,"#5B6478",1)
        S.box(c,0,2.14,3.5,2.7,.38,.05,"#24406F"); f=lambda q: D.text(q,"PROJECT BUKAS NA",0,34,98); S.label(c,(0,2.33,3.47),(1,0,0),(0,1,0),(0,0,-1),2.6,.36,f); S.label(c,(0,2.33,3.53),(-1,0,0),(0,1,0),(0,0,1),2.6,.36,f)
    S.add((0,2.3,3.5),hang)
    t=getattr(S,"t",0); item=lambda pos,fn: S.add((pos[0],.8,pos[2]),lambda c: sprite(S,c,pos,fn))
    item((-4.75,0,4.3),lambda g: P.printer(g,t)); item((-4.6,0,3.3),P.bin_); item((4.05,0,5.7),P.dispenser); item((-1.95,0,.55),P.bin_)
    for k,z in(("team",.5),("hang",2.55)): S.add((-5.1,1.9,z),lambda c,k=k,z=z: S.label(c,(-5.17,1.75,z),(0,0,1),(0,1,0),(1,0,0),.62,.8,P.poster(k)))
    for k,x in(("asap",-2.45),("fam",2.35)): S.add((x,1.9,6.5),lambda c,k=k,x=x: S.label(c,(x,1.68,6.56),(1,0,0),(0,1,0),(0,0,-1),.40,.52,P.poster(k)))
    if P.XMAS:
        item((-1.25,1.62,6.3),lambda g: P.parol(g,t)); item((3.4,1.62,6.3),lambda g: P.parol(g,t+.5))
        def lights(c):
            for i in range(44):
                x=-5+i*.215; yy=2.70-.12*abs(math.sin(i*math.pi/6)); v=S.cam.v((x,yy,6.5))
                if v[2]>.3: px,py=S.cam.scr(v); D.ell(c,px,py,.034*S.cam.f/v[2],.044*S.cam.f/v[2]); D.fill(c,("#FFD84D","#F0544F","#5BE0A0","#8FD3F4")[(i+int(t*2.5))%4],2)
        S.add((0,2.6,6.5),lights)
def sprite(S,c,pos,fn):
    v=S.cam.v(pos)
    if v[2]<.2: return
    x,y=S.cam.scr(v); k=S.cam.f/v[2]/1000; c.save(); c.translate(x,y); c.rotate(S.cam.roll); c.scale(k,k); fn(c); c.restore()
def cup(c,col): D.rr(c,-38,-92,76,92,12); D.fill(c,col,8); c.new_sub_path(); c.arc(44,-46,20,-1.5,1.5); D.stroke(c,9)
def plant(c,big=1):
    c.scale(big,big)
    for a in range(-3,4):
        for lw,q in((30,INK),(17,rgb("#3E8E5A"))): c.move_to(0,-100); c.curve_to(a*20,-230,a*46,-270,a*58,-280+abs(a)*34); D.stroke(c,lw,q)
    D.poly(c,(-62,-110),(62,-110),(46,0),(-46,0)); D.fill(c,"#B5653B",8)
def desk(S,c,x,z,who=None,i=0,stand=False):
    """person sits at (x,z) facing -z; desk in front of them"""
    y=.72 if not stand else 1.05; dz=z-.56; S.shadow(c,x,dz-.05,.95,.5)
    S.box(c,x-.66,0,dz,.05,y,.6,"#C9CEDA"); S.box(c,x+.66,0,dz,.05,y,.6,"#C9CEDA"); S.box(c,x,.12,dz-.24,1.30,y-.12,.03,"#9DB4CF" if i%2==0 else "#8FB5AE"); S.box(c,x,y,dz,1.5,.045,.68,"#D29A62")
    if S.cam.p[1]>y+.1: [S.poly(c,[(x-.74+a*.21,y+.046,dz-.33+b),(x-.42+a*.19,y+.046,dz-.33+b),(x-.42+a*.19,y+.046,dz-.322+b),(x-.74+a*.21,y+.046,dz-.322+b)],"#B47F4C",(0,1,0),0) for a,b in((0,.08),(3,.05),(5,.13),(1,.22),(4,.27),(2,.36),(5,.42),(0,.48),(3,.55),(1,.62))]
    if who: S.label(c,(x,y-.26,dz-.262),(1,0,0),(0,1,0),(0,0,-1),.5,.13,lambda q:(D.rr(q,-500,-130,1000,260,40),D.fill(q,"#ffffff" if S.light!="night" else "#A9B3D6",18),D.text(q,{"dan":"KUYA DAN","rico":"SIR RICO"}.get(who,who.upper()),0,62,175,"#33303D")))
def deskstuff(S,c,x,z,who=None,i=0,stand=False):
    y=.765 if not stand else 1.095; dz=z-.56; glow=S.light=="night" and who
    if who is None and i%3==0:
        S.box(c,x,y,dz-.12,.22,.02,.16,"#3A3F52"); S.box(c,x,y,dz-.12,.05,.2,.03,"#3A3F52"); S.box(c,x,y+.16,dz-.12,.62,.36,.03,"#3A3F52"); S.poly(c,[(x-.28,y+.19,dz-.10),(x+.28,y+.19,dz-.10),(x+.28,y+.49,dz-.10),(x-.28,y+.49,dz-.10)],"#BFE3F5",(0,0,1),1,tone=False)
    else:
        S.box(c,x,y,dz+.06,.36,.018,.24,"#8C93A6",1.6); a,b=dz-.06,dz-.15; t=y+.235; L=x-.18; R=x+.18
        S.poly(c,[(L,y+.01,a),(R,y+.01,a),(R,t,b),(L,t,b)],"#9AA1B5",(0,-.3,-1),2.2); S.poly(c,[(L,y+.01,a+.006),(R,y+.01,a+.006),(R,t,b+.006),(L,t,b+.006)],"#33384A",(0,.3,1),2.2); S.poly(c,[(L+.02,y+.035,a+.004),(R-.02,y+.035,a+.004),(R-.02,t-.015,b+.012),(L+.02,t-.015,b+.012)],"#CDEBFA" if not glow else "#E8F7FF",(0,.3,1),0,tone=False)
        S.label(c,(x,y+.125,dz-.112),(1,0,0),(0,1,0),(0,-.3,-1),.1,.1,lambda q:(D.ell(q,0,0,300,300),D.fill(q,"#E9EEF4",60)))
    q=lambda dx,dz_,fn,*k: sprite(S,c,(x+dx,y,dz+dz_),lambda g: fn(g,*k))
    def monitor(dx,rot,fn):   # second screen, seen from both sides
        if math.dist((x+dx,dz),(S.cam.p[0],S.cam.p[2]))<1.45: return   # never in front of the lens
        S.box(c,x+dx,y,dz+.05,.16,.015,.12,"#3A3F52",1.4); S.box(c,x+dx,y,dz+.05,.03,.12,.02,"#3A3F52",1.2); S.box(c,x+dx,y+.10,dz+.05,.42,.27,.025,"#3A3F52",1.8); S.label(c,(x+dx,y+.235,dz+.066),(-1,0,0),(0,1,0),(0,0,1),.39,.24,fn)
    code=lambda g:(D.rr(g,-500,-310,1000,620,10),D.fill(g,"#1B2236",0),[(D.rr(g,-440+(i*70%180),-260+i*62,(260+(i*137)%420),26,13),D.fill(g,("#5BE0A0","#FFD84D","#F27F9A","#8FD3F4")[i%4],0)) for i in range(9)])
    sheet=lambda g:(D.rr(g,-500,-310,1000,620,10),D.fill(g,"#F7FAF7",0),D.rr(g,-500,-310,1000,70,0.1),D.fill(g,"#1FA05A",0),[(D.rr(g,-460+(i%5)*190,-200+(i//5)*85,170,60,4),D.fill(g,"#DDEBE1" if i%3 else "#F9B4A8",0)) for i in range(25)])
    if who=="migs":
        monitor(-.46,0,code); q(-.30,.20,P.noodles); q(.36,.12,P.can); q(.47,.02,P.can,"#F0544F","GISING"); q(.60,.13,P.robot); q(.56,-.2,P.papers,4)
        S.label(c,(x-.11,y+.155,dz-.118),(1,0,0),(0,1,0),(0,-.3,-1),.09,.09,lambda g:(D.rr(g,-500,-500,1000,1000,20),D.fill(g,"#FFF1A8",50),D.text(g,"TODO",0,120,360,"#22192B")))
    elif who=="bea":
        monitor(.46,0,sheet); q(-.36,.1,P.milktea); q(-.50,-.05,P.pens); q(-.60,.12,P.frame,"cat"); sprite(S,c,(x+.62,y,dz-.18),lambda g:plant(g,.5)); q(-.42,-.22,P.papers,3)
    elif who=="jopay":
        q(-.44,.1,P.bear); q(-.58,-.02,P.balloon,getattr(S,"t",0)); q(.40,.05,P.pens); q(.54,.0,P.bottle,"#F7A8C0"); sprite(S,c,(x+.4,y,dz-.2),lambda g:(D.rr(g,-48,-90,96,90,8),D.fill(g,"#FFF1A8",7),D.text(g,"DAY 5",0,-34,28,"#22192B")))
    elif who=="dan":
        [S.box(c,x-.54+j*.01,y+j*.045,dz,.2,.045,.26,("#8E3B46","#24406F","#5B7F5E","#8A5A3B")[j],1.6) for j in range(4)]; q(.42,.05,P.fan,getattr(S,"t",0)); q(.58,-.1,P.mug,"OKAY NA LEAD"); q(-.34,.12,P.frame); q(-.52,.16,P.tissue)
    elif who=="rico":
        q(-.48,.02,P.trophy); q(-.60,.1,P.trophy,"QUICK CALL KING"); q(.42,.08,P.mug,"BOSS","#22192B"); q(.55,-.1,P.papers,7); q(.40,-.18,P.milktea)
    else:
        for n,(dx,dz_) in enumerate(((.48,.05),(-.5,.0),(.60,-.18))):
            f=((P.mug,"HI"),(P.papers,8),(P.can,"#8FD3F4","TUBIG"),(P.frame,),(P.milktea,),(P.pens,),(P.bottle,),(P.tissue,),(P.noodles,),(P.bear,))[(i*3+n*4)%10]; q(dx,dz_,f[0],*f[1:])
def chair(S,c,x,z,col="#4A5166"): S.shadow(c,x,z,.36,.3,.28); S.box(c,x,.06,z,.07,.36,.07,"#33384A",1.4); S.box(c,x,.42,z,.48,.07,.46,col)
def chairback(S,c,x,z,yaw=0,col="#4A5166"):
    a,b=math.cos(yaw)*.25,math.sin(yaw)*.25; ox,oz=-math.sin(yaw)*.27,math.cos(yaw)*.27; cx,cz=x+ox,z+oz; n=(-math.sin(yaw),0,math.cos(yaw)); P=lambda u,y,k=0:(cx+a*u+n[0]*k,y,cz+b*u+n[2]*k)
    S.poly(c,[P(-1,.5),P(1,.5),P(1,1.02),P(.86,1.08),P(-.86,1.08),P(-1,1.02)],col,n,2.6,cull=False); S.poly(c,[P(-.72,.6,.004),P(.72,.6,.004),P(.72,.96,.004),P(-.72,.96,.004)],mix(rgb(col),(1,1,1),.12),n,1.6)
def warroom(S,c):
    sky(S,c); X0,X1,Z0,Z1,T=4.55,8.6,-1.3,4.4,2.9
    S.poly(c,[(X0,0,-5),(X1,0,-5),(X1,0,Z1),(X0,0,Z1)],"#8F93AD",(0,1,0),0); S.poly(c,[(X0,T,-5),(X1,T,-5),(X1,T,Z1),(X0,T,Z1)],"#E6E9F2",(0,-1,0),0)
    for z in(0,2.4): S.poly(c,[(5.9,T-.01,z),(7.2,T-.01,z),(7.2,T-.01,z+.35),(5.9,T-.01,z+.35)],"#FFFDF0",(0,-1,0),1.6,tone=S.light=="night" and False)
    S.poly(c,[(X0,0,Z1),(X1,0,Z1),(X1,T,Z1),(X0,T,Z1)],"#BAC5E2",(0,0,-1),2.4); S.poly(c,[(X1,0,-5),(X1,0,Z1),(X1,T,Z1),(X1,T,-5)],"#A8B5DA",(-1,0,0),2.4); S.poly(c,[(X0,0,Z0),(X1,0,Z0),(X1,T,Z0),(X0,T,Z0)],"#BAC5E2",(0,0,1),2.4)
    def tv(q):
        D.rr(q,-500,-290,1000,580,24); D.fill(q,"#22263B",12); D.rr(q,-465,-258,930,516,8); D.fill(q,"#F7F8FC",0); D.text(q,"PROJECT STATUS",0,-170,66,"#24406F"); D.text(q,"on track*",0,-108,46,"#1FA39A"); D.poly(q,(-390,-60),(-240,-40),(-90,-52),(60,50),(200,110),(380,200),close=False); D.stroke(q,18,"#D63F3C"); q.move_to(-410,-90); q.line_to(-410,220); q.line_to(410,220); D.stroke(q,8); D.text(q,"*hindi",-300,190,38,"#8b90a0")
    S.label(c,(6.55,1.78,4.36),(1,0,0),(0,1,0),(0,0,-1),2.1,1.22,tv)
    def wb(q):
        D.rr(q,-500,-300,1000,600,14); D.fill(q,"#ffffff",12); D.text(q,"ACTION ITEMS",0,-190,74,"#24406F"); [D.text(q,x,-400,-90+i*90,56,"#33303D",anchor="l") for i,x in enumerate(("1. Mag-set ng call","2. Call about the call","3. TBD"))]
    S.label(c,(8.57,1.65,1.7),(0,0,-1),(0,1,0),(-1,0,0),2.0,1.2,wb)
def pantry(S,c):
    """own little room at x = -20"""
    sky(S,c); X0,X1,Z0,Z1,T=-22.4,-17.6,-2.6,1.9,2.7
    S.poly(c,[(X0,0,Z0),(X1,0,Z0),(X1,0,Z1),(X0,0,Z1)],"#C9B49A",(0,1,0),0)
    for i in range(6):
        for j in range(6):
            if (i+j)%2: x,z=X0+i*.8,Z0+j*.75; S.poly(c,[(x,.001,z),(x+.8,.001,z),(x+.8,.001,z+.75),(x,.001,z+.75)],"#B89F82",(0,1,0),0)
    S.poly(c,[(X0,0,Z1),(X1,0,Z1),(X1,T,Z1),(X0,T,Z1)],"#F3D3AE",(0,0,-1),2.4); S.poly(c,[(X0,0,Z0),(X0,0,Z1),(X0,T,Z1),(X0,T,Z0)],"#E5BE93",(1,0,0),2.4); S.poly(c,[(X1,0,Z0),(X1,0,Z1),(X1,T,Z1),(X1,T,Z0)],"#E0B88C",(-1,0,0),2.4); S.poly(c,[(X0,T,Z0),(X1,T,Z0),(X1,T,Z1),(X0,T,Z1)],"#F7EBDD",(0,-1,0),0)
    S.box(c,-20.6,0,1.62,2.6,.88,.5,"#7FA39B"); S.box(c,-20.6,.88,1.6,2.7,.05,.56,"#F4EFE6"); r=random.Random(3)
    for y in(1.45,1.9): 
        S.box(c,-20.8,y,1.76,2.1,.035,.24,"#A8703F")
        for i in range(8): S.box(c,-21.65+i*.24,y+.035,1.76,.12,.15,.12,r.choice(["#F0544F","#1FA39A","#F2B632","#3FA7D6","#ffffff"]),1.6)
    S.box(c,-18.6,0,1.5,.85,1.95,.72,"#DCE4EC"); S.poly(c,[(-19.02,1.28,1.135),(-18.18,1.28,1.135),(-18.18,1.30,1.135),(-19.02,1.30,1.135)],INK,(0,0,-1),0); S.box(c,-18.92,.75,1.11,.03,.4,.03,"#7b8496",1.4); S.box(c,-18.92,1.42,1.11,.03,.3,.03,"#7b8496",1.4)
    S.label(c,(-18.52,1.58,1.13),(1,0,0),(0,1,0),(0,0,-1),.42,.3,lambda q:(D.rr(q,-500,-350,1000,700,20),D.fill(q,"#FFF1A8",20),D.text(q,"HUWAG",0,-50,230,"#33303D"),D.text(q,"NAKAWIN",0,190,200,"#33303D")))
    S.box(c,-21.4,.93,1.6,.34,.42,.34,"#33303D"); S.box(c,-21.4,1.0,1.42,.2,.18,.02,"#6C7286",1.4)
def island(S,c):
    S.shadow(c,-20,-.75,1.4,.6); S.box(c,-20,0,-.75,2.3,.9,.62,"#E9E1D3",front="#7FA39B"); S.box(c,-20,.9,-.75,2.5,.05,.74,"#FBF7EF")
