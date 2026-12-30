"""Ink paths in the same work coordinates as the display facets."""
from math import sin,cos,pi
from panels import COLORS

def stroke(cue,points,width=1,color='k'):
    return dict(cue=cue,points=points,width=width,color='#'+COLORS[color])

def dot(cue,x,y,r=2,color='k'):
    # Outward spiral for filled dots.
    return stroke(cue,[[round(x+r*j/100*cos(j*.28),3),round(y+r*j/100*sin(j*.28),3)] for j in range(101)],max(.65,.36*r),color)

def arc(cue,x,y,r):
    return stroke(cue,[[x-r,y],[x-r/2,y+1.6],[x,y+2],[x+r/2,y+1.6],[x+r,y]],1.2)

def strokes(i):
    if i==1:
        return [dot(12,34,53),dot(12,66,53),stroke(12,[[47,62],[53,62],[50,65],[47,62]],2.2)]+[stroke(13,[[50+s*13,63+y],[50+s*31,63+2*y]],.76) for s in [-1,1] for y in [-3,0,3]]
    if i==3:
        return [dot(12,28,46),arc(13,23,54,5)]+[stroke(13,[[x+r*cos(j*pi/12),y+r*sin(j*pi/12)] for j in range(25)],.9,'b') for x,y,r in [(12,40,2),(19,31,3),(11,20,4)]]
    if i==4:
        return [stroke(11,[[34+j,66+j*1.28],[66-j,66+j*1.28]],2,'w') for j in range(16)]+[dot(12,50,81,3),arc(13,35,54,5),arc(13,65,54,5)]
    if i==5:return [dot(13,37,58),dot(13,63,58),dot(13,50,66,3,'p')]
    if i==7:return [dot(11,50,45,7,'b'),dot(11,48,43,2,'s'),stroke(12,[[41,74],[46,85],[49,81],[51,92],[59,74]],3,'o')]
    if i==15:return [dot(12,50,32,6,'w')]+[dot(13,x,y,3,'w') for x,y in [(26,45),(37,30),(61,45),(68,32)]]
    if i==16:return [stroke(11,[[76,33],[78,37],[76,39]],5,'o'),dot(12,65,31),arc(13,32,83,12),arc(13,59,87,15)]
    if i==17:return [dot(12 if y<40 else 13,x,y,4,'r') for x,y in [(30,32),(50,23),(70,33),(40,51),(60,52)]]
    if i==18:return [dot(12,31,40)]+[stroke(13,[[x,65],[x,77],[x-5,77]],1.3,'m') for x in (40,49)]
    if i==20:return [dot(12,x,33,4,'w') for x in (36,64)]+[dot(12,x,33) for x in (36,64)]
    return []

# Key tracks with explicit display landmarks, in percent of the work board.
ENDINGS={
1:('wink',[34,53]),3:('swim',[72,50]),4:('nod',[50,55]),5:('wiggle',[50,66]),
6:('glide',[50,50]),7:('launch',[50,72]),8:('drift',[50,72]),9:('close-book',[50,65]),
10:('rock',[50,70]),11:('wings',[50,49]),12:('page-turn',[17,17]),13:('lift',[50,55]),
16:('drift',[50,75]),18:('companion',[50,75]),20:('spring',[50,73])}
