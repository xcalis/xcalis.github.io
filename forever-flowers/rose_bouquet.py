#!/usr/bin/env python3
"""ASCII rose bouquet generator. Requires numpy, Pillow and ffmpeg."""
import argparse, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
THEMES={
"pink":((8,3,6),(255,45,130),(245,105,175),(255,175,215),(255,230,244)),
"red":((10,2,4),(200,15,40),(240,50,75),(255,120,135),(255,210,215)),
"white":((6,8,12),(165,185,218),(210,222,242),(238,244,255),(255,255,255))}
CHARS=" .:-=+*#%@"
def ease(x):
    return 1-(1-max(0,min(1,x)))**3
def font(n):
    try: return ImageFont.truetype("DejaVuSansMono.ttf",n)
    except OSError: return ImageFont.load_default()
def main():
    p=argparse.ArgumentParser()
    for k,v in [("recipient","for you"),("opening","Real flowers die. These don't."),("closing","Yours, forever. ♥"),("output","output.mp4")]:
        p.add_argument("--"+k,default=v)
    p.add_argument("--theme",choices=THEMES,default="pink")
    for k,v in [("width",1080),("height",1920),("fps",30),("duration",15)]:
        p.add_argument("--"+k,type=int,default=v)
    a=p.parse_args()
    w,h=a.width,a.height
    bg,core,mid,outer,rim=THEMES[a.theme]
    f=font(max(6,int(w/90))); txt=font(max(14,int(w*.037))); tag=font(max(10,int(w*.023)))
    rng=np.random.default_rng(42)
    u=rng.uniform(0,1,2200); v=rng.uniform(0,1,2200)
    theta=u*10*np.pi
    rad=np.sqrt(u)*(.72+.28*np.sin(5*theta+v*1.4))
    x=rad*np.cos(theta); z=rad*np.sin(theta)
    y=-(1-np.sqrt(u))*.52+(u**.85)*np.cos(v*np.pi*.65)*.36
    tone=np.clip(np.sqrt(u)*.85+.15*np.sin(theta*3),0,1)
    centers=[(0,-.34,.22,.72,0),(-.52,-.18,.1,.56,.1),(.54,-.16,.08,.58,.14),(-.28,.1,.26,.54,.22),(.32,.12,.24,.55,.26),(-.68,.06,-.08,.48,.30),(.68,.05,-.06,.48,.34),(.02,-.04,.34,.62,.18)]
    rng=np.random.default_rng(7)
    wh=rng.random((2200,3)); petals=rng.random((36,3))
    proc=subprocess.Popen(["ffmpeg","-y","-f","rawvideo","-vcodec","rawvideo","-s",f"{w}x{h}","-pix_fmt","rgb24","-r",str(a.fps),"-i","-","-c:v","libx264","-pix_fmt","yuv420p","-crf","18","-movflags","+faststart",a.output],stdin=subprocess.PIPE)
    try:
        for frame in range(a.fps*a.duration):
            t=frame/max(1,a.fps*a.duration-1)
            cam=2.4+3*ease(t/.38); focal=w*1.407
            yaw=math.sin(t*2*math.pi)*.28
            co,si=math.cos(yaw),math.sin(yaw)
            def proj(x,y,z):
                xr=x*co-z*si; zr=x*si+z*co
                d=np.maximum(.4,cam+zr)
                return w*.5+xr*focal/d,h*.44+y*focal/d,zr
            im=Image.new("RGB",(w,h),bg); d=ImageDraw.Draw(im)
            glow=Image.new("RGB",(w,h)); g=ImageDraw.Draw(glow)
            if t>.03:
                for u1,u2,u3 in wh:
                    hh=u1; ang=(u2-.5)*5.8
                    r=(.26+hh*1.15)*(1+.07*math.sin(ang*9))
                    px,py,_=proj(r*math.sin(ang)*.92,.95-hh*1.55,-abs(r*math.cos(ang))*.55-.18)
                    col=(205,207,219) if u3>.45 else (95,98,112)
                    d.text((px,py),CHARS[3+int(u3*6)],fill=col,font=f)
            pts=[]
            for idx,(cx,cy,cz,sc,start) in enumerate(centers):
                if t<start: continue
                b=ease((t-start)/.30); sc*=.45+.55*b
                tx,ty,_=proj(cx,cy,cz)
                d.line([(w*.5,h*.71),(float(tx),float(ty))],fill=(58,125,86),width=max(2,w//216))
                px,py,zr=proj(cx+x*sc,cy+y*sc,cz+z*sc)
                for i in range(0,len(x),2):
                    v=float(tone[i]); col=core if v<.28 else mid if v<.60 else outer if v<.85 else rim
                    pts.append((zr[i],px[i],py[i],CHARS[max(1,min(9,int(v*9)))],col,v>.72))
            for _,px,py,ch,col,bright in sorted(pts,key=lambda q:q[0]):
                if 0<=px<w and 0<=py<h:
                    d.text((px,py),ch,font=f,fill=col)
                    if bright: g.text((px,py),ch,font=f,fill=mid)
            if t>.1:
                cx,cy=w*.5,h*.655; k=w/1080*ease((t-.1)/.25)
                for side in (-1,1):
                    d.polygon([(cx,cy),(cx+side*90*k,cy-35*k),(cx+side*110*k,cy),(cx+side*90*k,cy+26*k)],fill=(225,228,235))
                    d.polygon([(cx,cy),(cx+side*48*k,cy+125*k),(cx+side*12*k,cy+105*k)],fill=(205,208,218))
                d.rounded_rectangle((cx-24*k,cy-18*k,cx+24*k,cy+18*k),radius=max(1,int(8*k)),fill=rim)
                d.line([(cx+15*k,cy),(cx+88*k,cy+90*k)],fill=rim,width=2)
                d.rectangle((cx+30*k,cy+90*k,cx+146*k,cy+135*k),fill=bg,outline=rim,width=2)
                d.text((cx+88*k,cy+112*k),a.recipient,font=tag,fill=rim,anchor="mm")
            for j,(v1,v2,v3) in enumerate(petals):
                px=(v1*w+math.sin(t*7+j)*w*.05)%w; py=(v2*h+t*h*(.5+v3))%h
                r=w*.005
                d.ellipse((px-r,py-r*.6,px+r,py+r*.6),fill=mid)
            im=Image.fromarray(np.clip(np.asarray(im,dtype=np.int16)+np.asarray(glow.filter(ImageFilter.GaussianBlur(max(2,w//120))),dtype=np.int16)//2,0,255).astype(np.uint8))
            d=ImageDraw.Draw(im)
            if t<.52: d.text((w*.5,h*.11),a.opening[:int(ease(t/.36)*len(a.opening))],font=txt,fill=rim,anchor="mm")
            if t>.62: d.text((w*.5,h*.87),a.closing[:int(ease((t-.62)/.30)*len(a.closing))],font=txt,fill=rim,anchor="mm")
            proc.stdin.write(im.tobytes())
    finally:
        proc.stdin.close()
        code=proc.wait()
    if code: raise RuntimeError("ffmpeg failed")
if __name__=="__main__": main()
