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
