"""Places outside the office, and things people wear for one scene."""
import math
import cairocffi as cairo
import draw as D
W,H=D.W,D.H
def grad(c,y0,y1,stops,x0=0,x1=W):
    g=cairo.LinearGradient(0,y0,0,y1); [g.add_color_stop_rgb(p,*D.rgb(k)) for p,k in stops]; c.rectangle(x0,y0,x1-x0,y1-y0); c.set_source(g); c.fill()
def palm(c,x,y,s,t,lean):
    c.save(); c.translate(x,y); c.scale(s,s)
    c.move_to(-34,0); c.curve_to(-20+lean*.2,-300,lean*.5-26,-600,lean-16,-900); c.line_to(lean+16,-900); c.curve_to(lean*.5+30,-600,34+lean*.2,-300,40,0); c.close_path(); D.fill(c,"#A9713F",9)
    for i in range(1,9): k=i/9; xx=lean*k**1.4; c.move_to(xx-26,-900*k); c.curve_to(xx-8,-900*k+16,xx+12,-900*k+16,xx+28,-900*k); D.stroke(c,6,"#7C4F2A")
    sw=math.sin(t*1.3)*.05
    for a,l in((-2.9,430),(-2.35,400),(-.25,430),(-.8,400),(-1.6,330),(.25,350),(-3.4,350)):
        a+=sw; ex,ey=lean+math.cos(a)*l,-900+math.sin(a)*l*.7+110; mx,my=lean+math.cos(a)*l*.5,-900+math.sin(a)*l*.7-90
        c.move_to(lean,-900); c.curve_to(mx,my-30,mx,my-30,ex,ey); c.curve_to(mx+10,my+80,mx,my+80,lean,-880); c.close_path(); D.fill(c,"#3FA45B" if l>380 else "#2F8A4C",8)
    for dx,dy in((-26,14),(24,20),(0,40)): D.ell(c,lean+dx,-890+dy,26,26); D.fill(c,"#7A4B2B",7)
    c.restore()
def beach(c,cam_x,t):
    """sky, sea, sand; moves a little with the camera"""
    px=max(-160,min(160,cam_x)); hz=880
    grad(c,0,hz,((0,"#4FB6EE"),(.65,"#A9E2F7"),(1,"#FDF1CF")))
    D.ell(c,810+px*.15,250,105,105); D.fill(c,"#FFE27A",0); D.ell(c,810+px*.15,250,150,150); c.set_source_rgba(1,.93,.6,.30); c.fill()
    for i,(x,y,s) in enumerate(((140,330,1.),(560,190,.75),(980,470,.85))):
        xx=(x+t*9*(1+i*.3)+px*.25+200)%1500-200
        for dx,dy,r in((-70,8,46),(-20,-22,62),(44,-10,54),(90,12,38)): D.ell(c,xx+dx*s,y+dy*s,r*s*1.25,r*s); c.set_source_rgba(1,1,1,.92); c.fill()
    D.poly(c,(-60+px*.4,hz),(170+px*.4,hz-125),(330+px*.4,hz-60),(470+px*.4,hz-105),(700+px*.4,hz)); D.fill(c,"#6FAE9B",0)
    grad(c,hz,1290,((0,"#2C9CCB"),(.55,"#43C3D8"),(1,"#9BE8E2")))
    for r in range(7):
        y=hz+24+r*54; 
        for i in range(6): x=(i*230+r*97+t*(16+r*6)+px*.5)%1380-150; c.move_to(x,y); c.curve_to(x+25,y-9-r,x+55,y-9-r,x+82+r*8,y); c.set_source_rgba(1,1,1,.55); c.set_line_width(4+r*.8); c.stroke()
    bx=230+px*.55; by=hz+52+math.sin(t*1.7)*7   # a small banca
    c.move_to(bx-110,by-24); c.curve_to(bx-60,by+26,bx+60,by+26,bx+120,by-30); c.close_path(); D.fill(c,"#E2533F",7); c.move_to(bx,by-24); c.line_to(bx,by-170); D.stroke(c,8); D.poly(c,(bx+8,by-165),(bx+8,by-45),(bx+98,by-45)); D.fill(c,"#FFF6E3",7)
    w=math.sin(t*.9)*22; c.move_to(-20,1262+w)
    for i in range(7): c.curve_to(i*180+40,1230+w,i*180+110,1294+w,(i+1)*180,1262+w)
    c.line_to(W+20,H); c.line_to(-20,H); c.close_path(); c.set_source_rgb(1,1,1); c.fill()
    c.move_to(-20,1286+w)
    for i in range(7): c.curve_to(i*180+40,1254+w,i*180+110,1318+w,(i+1)*180,1286+w)
    c.line_to(W+20,H); c.line_to(-20,H); c.close_path(); g=cairo.LinearGradient(0,1260,0,H); g.add_color_stop_rgb(0,*D.rgb("#E9C98F")); g.add_color_stop_rgb(1,*D.rgb("#F6DFAE")); c.set_source(g); c.fill()
    palm(c,60+px*.9,1500,1.18,t,150); palm(c,1080+px*1.1,1560,.98,t+2,-90)
def deckchair(c,x,y,q):
    """behind a sitting person; x,y = head centre"""
    c.save(); c.translate(x,y); c.scale(q,q); D.rr(c,-215,95,430,900,46); c.save(); c.clip_preserve(); c.set_source_rgb(*D.rgb("#FFF6E3")); c.paint()
    for i in range(5): c.rectangle(-215+i*96,80,48,960); c.set_source_rgb(*D.rgb("#F0544F")); c.fill()
    c.restore(); c.new_path(); D.rr(c,-215,95,430,900,46); D.stroke(c,11,"#8A5A3B"); D.rr(c,-215,95,430,900,46); c.restore(); c.new_path()
def ring(c,t):
    """a swimming ring round the neck, head units"""
    def arc(a,b,w,k): c.save(); c.translate(0,215); c.rotate(math.sin(t*2)*.02); c.scale(1,.42); c.new_path(); c.arc(0,0,190,a,b); c.restore(); c.set_source_rgb(*(D.rgb(k) if isinstance(k,str) else k)); c.set_line_width(w); c.stroke()
    arc(-.12,math.pi+.12,100,D.INK); arc(-.12,math.pi+.12,82,"#FFFFFF"); c.set_line_cap(cairo.LINE_CAP_BUTT)
    for i in range(4): arc(.12+i*.82,.12+i*.82+.42,82,"#F0544F")
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.save(); c.translate(0,196); c.scale(1,.42); c.new_path(); c.arc(0,0,196,.5,1.5); c.restore(); c.set_source_rgba(1,1,1,.55); c.set_line_width(12); c.stroke()

# ---- New Year
BURST=[(.15+i*.52+(.17 if i%3==1 else 0),((i*37)%34-17)*.9,1.6+(i*29)%40*.11,1.7+(i*13)%5*.32,("#FFD84D","#FF6B8A","#5CE1E6","#B78BFF","#7CF29A")[i%5]) for i in range(60)]
def fireworks(S,c,u):
    """far outside the windows; u = seconds since the scene started"""
    cam=S.cam
    def at(x,y,z):
        v=cam.v((x,y,z)); return (cam.scr(v),cam.f/v[2]) if v[2]>1 else None
    for side in (0,1):   # behind both window walls
        for i,(t0,x,y,r,col) in enumerate(BURST):
            a=u-t0
            if not -.45<a<1.7: continue
            W3=(lambda dx,dy: (x+dx,y+dy,26)) if side==0 else (lambda dx,dy: (-26,y+dy,x+dx))
            if a<0:
                p=at(*W3(0,(-6)*(-a/.45))); 
                if p: D.ell(c,p[0][0],p[0][1],5,9); c.set_source_rgba(1,.95,.7,.9); c.fill()
                continue
            g=1-(1-min(1,a/.75))**3; al=max(0,1-a/1.6); q=D.rgb(col); c.set_line_cap(cairo.LINE_CAP_ROUND); m=at(*W3(0,0))
            if m and a<.5: rr=r*1.5*m[1]; gr=cairo.RadialGradient(*m[0],0,*m[0],rr); gr.add_color_stop_rgba(0,*q,.55*(1-a/.5)); gr.add_color_stop_rgba(1,*q,0); c.set_source(gr); c.rectangle(m[0][0]-rr,m[0][1]-rr,2*rr,2*rr); c.fill()
            for k in range(18):
                for f in (1,.55):
                    an=k/18*math.tau+f; d=r*g*f; drop=1.6*a*a*.7; b=at(*W3(math.cos(an)*d,math.sin(an)*d-drop)); e=at(*W3(math.cos(an)*d*.72,math.sin(an)*d*.72-drop*.8))
                    if b and e: c.move_to(*e[0]); c.line_to(*b[0]); c.set_source_rgba(*(q if f==1 else (1,1,.9)),al); c.set_line_width(max(2,.085*b[1])); c.stroke()
HAT={"migs":(-30,-150,"#F0544F","#FFD84D"),"bea":(26,-128,"#7CF29A","#FF6B8A"),"dan":(0,-118,"#5CE1E6","#F0544F"),"rico":(-52,-172,"#FFD84D","#2F5DA8"),"jopay":(0,-112,"#B78BFF","#FFD84D")}
def partyhat(c,k,turn,t):
    x,y,a,b=HAT[k]; c.save(); c.translate(x*math.cos(turn)+34*math.sin(turn),y+10); c.rotate((x/260 or -.10)+math.sin(turn)*.12); c.new_path()
    D.poly(c,(-58,0),(58,0),(0,-158)); c.save(); c.clip_preserve(); c.set_source_rgb(*D.rgb(a)); c.paint(); c.new_path()
    for i,(px,py) in enumerate(((-30,-20),(18,-14),(-6,-58),(26,-50),(2,-100),(-22,-84))): D.ell(c,px,py,11,11); c.set_source_rgb(*D.rgb(b)); c.fill()
    c.restore(); c.new_path(); D.poly(c,(-58,0),(58,0),(0,-158)); D.stroke(c,7)
    for i in range(7): D.ell(c,-54+i*18,2,11,9); D.fill(c,"#ffffff",4)
    for i in range(6): an=i/6*math.tau+math.sin(t*3)*.2; c.move_to(0,-158); c.line_to(math.cos(an)*24,-162+math.sin(an)*24); D.stroke(c,8,b)
    D.ell(c,0,-160,13,13); D.fill(c,b,5); c.restore()
def boom():
    """fireworks heard through the glass, one array for a whole scene of 20 s"""
    import numpy as np
    SR=24000; n=SR*20; x=np.zeros(n); r=np.random.RandomState(3)
    for i,(t0,*_) in enumerate(BURST):
        a=int(t0*SR); m=min(n-a,int(SR*1.1))
        if m<=0: break
        t=np.arange(m)/SR; w=r.randn(m); lo=np.convolve(w,np.ones(60)/60,"same"); x[a:a+m]+=(lo*np.exp(-t*7)*1.0+(r.rand(m)>.997)*w*.10*np.exp(-t*3))*(.8 if i%2 else .55)
    return (x*.5).astype(np.float32)
