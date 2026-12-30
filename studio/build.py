"""Compile the registered boards, guide arrows, and pad / pen trajectories."""
from pathlib import Path
from math import sin,cos,pi,radians
import json
import numpy as np
from moves import DC,MOVES,NAMES
from panels import model,AUX,facets
from ink import ENDINGS,strokes
from audio import CONTACTS

ROOT=Path('out/kit')

def write(code,number,obj):
    folder=ROOT/(f'{number:03}' if code!='DC' else 'common')
    folder.mkdir(exist_ok=True,parents=True)
    (folder/(f'DC{number:03}.json' if code=='DC' else f'{code}-{number:03}.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=1)+'\n')

def sample(op,a,b,t):
    """Rigid half-turn on ordinary folds. Special moves describe tip motion only."""
    u=t*t*(3-2*t)
    if op=='c':u=sin(pi*u)**2
    d=b-a
    if op in 'fcvx':
        return np.r_[a+d*(1-cos(pi*u))/2,np.linalg.norm(d)*sin(pi*u)/2*(-1 if op=='v' else 1)]
    if op=='r':
        pivot=np.array([50,50])
        start=a-pivot
        end=b-pivot
        angle=np.arctan2(start[0]*end[1]-start[1]*end[0],start@end)*u
        rot=np.array([[cos(angle),-sin(angle)],[sin(angle),cos(angle)]])
        return np.r_[pivot+rot@start*(1-u+u*np.linalg.norm(end)/np.linalg.norm(start)),sin(pi*u)]
    arch=sin(pi*u)
    z=dict(s=0,p=4,a=18,k=.8,b=12,i=-4,t=3,j=7,h=16,u=7,e=1)[op]*arch
    if op=='t':z-=1.4*u
    if op=='a':z=18*4*u*(1-u)
    return np.r_[a+d*u,z]

def curve(dc,t):
    # A view-independent sample suitable for preview or retargeting.
    op,name,v=DC[dc]
    if dc==15:return v
    if dc==23:
        r=v['radius'];a=v['arc']*t
        return [[r*sin(a*j/12)/a if a else r*j/12,r*(1-cos(a*j/12))/a if a else 0] for j in range(13)]
    if dc==22:
        a=radians(v['angle']*t)
        return [[sign*v['radius']*sin(a),v['radius']*cos(a)] for sign in (-1,1)]
    if dc==24:
        u=max(0,(t-.25)/.75)
        return [1-v['compression']*max(0,1-abs(4*t-1)),v['travel']*u,v['height']*4*u*(1-u)]
    return sample(op,np.array([20,50]),np.array([80,50]),t).round(5).tolist()

def finish(i,u):
    wave=sin(pi*u)
    # dx,dy,rotation,scaleX,scaleY,local effect strength.
    return {1:[0,0,0,1,1,wave**12],3:[-16*u,2*sin(4*pi*u),3*sin(4*pi*u),1,1,sin(4*pi*u)],
    4:[0,2*wave,10*wave,1,1,0],5:[0,0,0,1,1,sin(6*pi*u)*wave],
    6:[-90*u,-14*wave,9*wave,1,1,0],7:[0,-110*u**3,0,1,1,wave],
    8:[13*u,-2*wave,3*wave,1,1,0],9:[0,0,0,1,1,u],
    10:[0,-3*wave,7*sin(2*pi*u),1,1,0],11:[0,0,0,1-.4*sin(2*pi*u)**2,1,0],
    12:[0,-8*wave,-12*wave,1-.28*wave,1,0],13:[0,-7*wave,6*wave,1+.06*wave,1+.06*wave,0],
    16:[17*u,1.2*sin(4*pi*u),3*sin(4*pi*u),1,1,0],18:[-12*u,0,0,1-.28*u,1-.28*u,u],
    20:[0,-curve(24,u)[2]-.5*curve(24,u)[1],0,1,curve(24,u)[0],0]}[i]

def compile_one(script):
    obj=json.loads(script.read_text())
    i=obj['matrix_id']
    dur=obj['duration']
    starts=[a for a,_ in obj['lines']]+[dur]
    def window(j):
        s,e=starts[j-1:j+1]
        return s+.18*(e-s),s+.85*(e-s)
    sheet=DC[15][2]['letter_mm' if i in (6,10) else 'strip_mm' if i==9 else 'square_mm']
    moves=[]; paths=[];guides=[]
    for group in MOVES[i-1].split():
        cue,steps=group.split(':')
        j=int(cue)
        s,e=window(j)
        steps=steps.split(',')
        dt=(e-s)/len(steps)
        for k,step in enumerate(steps):
            op=step[0]
            a,b=np.array([int(v)*10 for v in step[1:]],float).reshape(2,2)
            mid=(a+b)/2
            d=b-a
            tangent=np.array([-d[1],d[0]])/np.linalg.norm(d)
            axis=[np.round(mid+tangent*sign*15,3).tolist() for sign in [-1,1]] if op in 'fvcx' else None
            start=round(s+dt*k,4);stop=round(s+dt*(k+1),4)
            base=dict(cue=j,start=start,stop=stop,op=NAMES[op])
            moves.append(dict(**base,pick=a.tolist(),place=b.tolist(),axis=axis,
                              shared=next((f'DC{dc:03}' for dc,v in DC.items() if v[0]==op),None)))
            guides.append(dict(**base,dash=axis if op!='x' else None,arrow=[a.tolist(),(mid+tangent*7).tolist(),b.tolist()],caption=obj['lines'][j-1][1]))
            side=-1 if a[0]<50 or (a[0]==50 and b[0]<50) else 1
            hold=[50-17*side,63 if a[1]<50 else 37,0]
            if len(moves)==1 and a[1]==50:hold=[50-20*side,55,0]
            if len(moves)==1 and a[0]==10 and a[1]==10:hold=[69,62,0]
            # Below-board folds are shown from the reverse side. Keep pad targets above the mat.
            pts=[]
            for u in np.linspace(0,1,max(7,round((stop-start)*30)+1)):
                xyz=sample(op,a,b,u)
                xyz[2]=abs(xyz[2])
                grip=0 if op=='s' else .82*min(1,5*u,5*(1-u))
                pts.append([round(start+u*(stop-start),5),*xyz.round(4).tolist(),round(grip,4)])
            paths.append(dict(**base,side=side,brace=hold,keys=pts))
    assert set(map(int, CONTACTS[i-1].split())) <= {m['cue'] for m in moves}
    write('GP',i,dict(title=obj['title'],materials=obj['materials'],stock_mm=sheet,steps=moves,facets=model(i)))
    write('TY',i,dict(columns=['seconds','x','y','lift','grip'],segments=paths))
    write('HD',i,dict(guides=guides,wide=[545,130,830],portrait=[75,465,850],duration=dur))
    if i in AUX:write('PM',i,dict(facets=facets(AUX[i]),stock_mm=[150,150] if i==14 else [75,75],z_order='behind'))
    ink=strokes(i)
    if ink:
        for j in set(x['cue'] for x in ink):
            lines=[a for a in ink if a['cue']==j]
            weights=np.array([np.linalg.norm(np.diff(a['points'],axis=0),axis=1).sum()**.65 for a in lines])
            s,e=window(j)
            times=np.r_[s,s+(e-s)*weights.cumsum()/weights.sum()]
            for index,line in enumerate(lines):
                lo,hi=times[index:index+2]
                line.update(start=round(lo,5),stop=round(lo+.91*(hi-lo),5))
        write('VE',i,dict(strokes=ink))
    if i in ENDINGS:
        label,pivot=ENDINGS[i]
        s=starts[-2]+.12
        write('KT',i,dict(effect=label,pivot=pivot,columns=['seconds','dx','dy','degrees','sx','sy','local'],keys=[[round(s+(dur-s)*u,5),*np.round(finish(i,u),5).tolist()] for u in np.linspace(0,1,round((dur-s)*30)+1)]))
if __name__=='__main__':
    for dc,(op,name,params) in DC.items():
        write('DC',dc,dict(name=name,operator=op,parameters=params,reference=[] if dc==15 else [curve(dc,j/30) for j in range(31)]))
    for f in sorted(Path('docs/scripts').glob('*.json')):compile_one(f)
