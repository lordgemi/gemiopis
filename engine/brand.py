"""Profile picture and banners. python engine/brand.py FOLDER"""
import sys, os, math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2, cairocffi as cairo
import draw as D, act
TAU=2*math.pi
def surf(w,h): s=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h); c=cairo.Context(s); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND); return s,c
def arr(s): s.flush(); return np.frombuffer(s.get_data(),np.uint8).reshape(s.get_height(),s.get_width(),4)
def back(c,w,h,cx,cy,a="#FFD84D",b="#FFC52E",n=20,rot=.08):
    c.set_source_rgb(*D.rgb(a)); c.paint(); R=2*max(w,h)
    for i in range(n): p=i*TAU/n+rot; q=(i+.5)*TAU/n+rot; c.move_to(cx,cy); c.line_to(cx+math.cos(p)*R,cy+math.sin(p)*R); c.line_to(cx+math.cos(q)*R,cy+math.sin(q)*R); c.close_path()
    c.set_source_rgb(*D.rgb(b)); c.fill()
def people(c,w,h,L,rim):
    """L: (who, x, y, scale, face, gesture, t, look); drawn as one sticker with a white rim"""
    s,g=surf(w,h)
    for k,x,y,z,f,ges,t,look in L: act.character(g,k,x,y,z,t,act.FACE[f],look=look,props=False,gesture=ges,g=1. if ges else 0.)
    m=arr(s)[:,:,3].copy(); k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*rim+1,2*rim+1)); m=cv2.GaussianBlur(cv2.morphologyEx(cv2.dilate(m,k),cv2.MORPH_CLOSE,np.ones((2*rim+1,2*rim+1),np.uint8)),(0,0),1.2); o=cv2.merge([m,m,m,m]).copy(); sh=cv2.merge([np.zeros_like(m)]*3+[(m*.28).astype(np.uint8)]).copy()
    for b,dx,dy in((sh,rim*.7,rim*.9),(o,0,0)): q=cairo.ImageSurface.create_for_data(bytearray(b.tobytes()),cairo.FORMAT_ARGB32,w,h); c.set_source_surface(q,dx,dy); c.paint()
    c.set_source_surface(s); c.paint()
def logo(c,x,y,z,tag=None):
    c.save(); c.translate(x,y); c.scale(z,z); c.save(); c.rotate(-.03); D.text(c,"OPIS",0,0,190,"#ffffff",outline=44); D.text(c,"NANAMAN",0,172,190,"#F0544F",outline=44); c.restore()
    if tag:
        c.select_font_face("Poppins",cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_BOLD); c.set_font_size(50); w=c.text_extents(tag)[4]; D.rr(c,-w/2-34,226,w+68,80,26); D.fill(c,"#22192B",0); D.text(c,tag,0,283,50,"#FFD84D")
    c.restore()
def profile(f,n=1080):
    s,c=surf(n,n); z=n/1080; c.scale(z,z); back(c,1080,1080,540,560); people(c,1080,1080,[("migs",540,600,2.02,"camera",None,1.3,(0,0))],20); s.write_to_png(f)
def banner(f,w,h,k,cx,cy,desk,sign=False):
    """k = size of the group, (cx,cy) = middle of the part that is always visible"""
    s,c=surf(w,h); back(c,w,h,cx-460*k,cy,n=26); X=cx+318*k; Y=cy-30*k; z=.70*k
    people(c,w,h,[("rico",X-166*k,Y-8*k,z,"excited",None,1,(0,0)),("dan",X+170*k,Y-4*k,z,"deadpan",None,2,(0,0)),("bea",X-318*k,Y+58*k,z*.98,"smug",None,1.6,(.5,0)),("jopay",X+326*k,Y+52*k,z*.96,"happy",None,.4,(-.4,0)),("migs",X,Y+44*k,z*1.08,"camera",None,1.3,(0,0))],int(8*k))
    c.rectangle(-20,desk,w+40,h); D.fill(c,"#E9A35B",int(9*k)); c.rectangle(-20,desk+34*k,w+40,h); D.fill(c,"#C97F3E",int(6*k))
    if sign:   # only seen on a TV
        c.save(); c.translate(w/2,desk+265*k); c.rotate(-.015); D.rr(c,-430*k,-150*k,860*k,290*k,26); D.fill(c,"#ffffff",int(9*k)); D.text(c,"DAYS WITHOUT",-120*k,-32*k,68*k,"#22192B"); D.text(c,"SMALL CHANGE",-120*k,56*k,68*k,"#22192B"); D.text(c,"0",290*k,82*k,250*k,"#F0544F"); c.restore()
    logo(c,cx-458*k,cy-52*k,.60*k,"Para sa lahat ng pagod sa meeting"); s.write_to_png(f)
if __name__=="__main__":
    o=sys.argv[1]; profile(o+"/Profile_picture_all_platforms.png"); banner(o+"/YouTube_banner.png",2560,1440,1.0,1280,720,942,True); banner(o+"/Facebook_cover.png",1640,924,1.0,820,452,676)
