"""Evaluate contact clips against the V5 hand mesh and a physical first crease."""
from moves import NAMES
from pathlib import Path
import json
import numpy as np
from scene import Studio
from PIL import Image

def read(i,code):
    return json.loads(Path(f'out/kit/{i:03}/{code}-{i:03}.json').read_text())

def board(i):
    w,h=read(i,'GP')['stock_mm']
    diamond=i in [1,2,4,5,8,12,13,14,15,16,17,18]
    corners=[[50,10],[90,50],[50,90],[10,50]] if diamond else [[10,10],[90,10],[90,90],[10,90]]
    scale=np.array([w,h])*(2**.5 if diamond else 1)/80
    return np.array(corners,float),scale

def clip(poly,mid,d):
    half=[]
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        u,v=(a-mid)@d,(b-mid)@d
        if u>=-1e-8:half.append(a)
        if u*v<-1e-8:half.append(a+(b-a)*u/(u-v))
    return np.array(half)

def sheet(i,step,target):
    # Local sheet registered at the start of the shot, before lifting.
    corners,scale=board(i)
    a,b=(np.array(step[k]) for k in ['pick','place'])
    mid=(a+b)/2
    n=(b-a)*scale
    length=np.linalg.norm(n)
    n/=length
    c=(target[:2]-mid)*scale@n/(length/2)
    c=np.clip(-c,-1,1)
    for sign in [1,-1]:
        poly=clip(corners,mid,sign*n*scale)
        p=(poly-50)*scale
        z=np.zeros(len(p))
        if sign==-1:
            dist=((poly-mid)*scale)@n
            p+=(c-1)*dist[:,None]*n
            z=-dist*np.sqrt(max(0,1-c*c))+.12
        yield np.c_[p[:,0],-p[:,1],z+.45]

def hand_parts(hand,track,key,scale):
    side=track['side']
    t,x,y,z,grip=key
    for s,(px,py,pz) in ((side,(x,y,z)),(-side,track['brace'])):
        moving=s==side
        pos=np.array([(px-50)*scale[0],(50-py)*scale[1],1.25+pz*scale[2]])
        yield s,hand.pose(s,pos,(53-27*np.clip((35-py)/20,0,1) if scale[1]>3 else 53) if moving else 42,.14+.37*grip if moving else .1,grip=grip if moving else 0,t=t)[0]

def frame(studio,i,phase):
    step=read(i,'GP')['steps'][0]
    seg=read(i,'TY')['segments'][0]
    key=seg['keys'][round(phase*(len(seg['keys'])-1))]
    a,b=map(np.array,(step['pick'],step['place']))
    scale=board(i)[1]
    zscale=np.linalg.norm((a-b)*scale)/np.linalg.norm(a-b)
    v=[];f=[];count=0
    def add(p,faces,n,col,m,digit=0):
        nonlocal count
        r=np.zeros((len(p),13),np.float32)
        r[:,:3],r[:,3:6],r[:,6:9],r[:,9]=p,n,col,m
        if m==1:
            r[:,10:]=studio.hand.skin_coords
            faces=studio.visible_skin
        if m==2:r[:,10]=digit
        v.append(r);f.append(np.array(faces,dtype='i4')+count);count+=len(p)
    color=bytes.fromhex(read(i,'GP')['facets'][0]['color'][1:])
    for j,poly in enumerate(sheet(i,step,np.array(key[1:4]))):
        normal=np.cross(poly[1]-poly[0],poly[2]-poly[0])
        normal/=np.linalg.norm(normal)
        if normal[2]<0:normal=-normal
        add(poly,[(0,k,k+1) for k in range(1,len(poly)-1)],normal,(255,244,220) if not j else list(color),0)
    for s,parts in hand_parts(studio.hand,seg,key,np.r_[scale,zscale]):
        for fabric in studio.sleeve.parts(studio.hand.arm,key[0],s):add(*fabric)
        digit=0
        for p,faces,n,m in parts:
            add(p,faces,n,*studio.materials[m],digit)
            digit+=int(m=='nail')
    vs,fs=np.vstack(v),np.vstack(f)
    img=studio.bg.copy()
    mask=np.empty_like(studio.noise,dtype='u1')
    studio.render(studio.width,studio.height,studio.height/(410 if i==10 else 345),vs.ctypes.data,fs.ctypes.data,len(fs),img.ctypes.data,studio.noise.ctypes.data,mask.ctypes.data)
    return Image.fromarray(img)

if __name__=='__main__':
    studio=Studio(640)
    contact=Image.new('RGB',(1280,900))
    for i in range(1,21):
        img=frame(studio,i,.35 if i==10 else .17 if read(i,'GP')['steps'][0]['op']==NAMES['c'] else .22)
        contact.paste(img.resize((320,180)),((i-1)%4*320,(i-1)//4*180))
    contact.save('out/Grip-01-20.jpg',quality=94)
