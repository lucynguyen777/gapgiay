"""Draw a contact sheet from the compiled deliverables, not from mock data."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
from math import sin,cos,radians
root=Path('out/kit')
titles='Cat|Heart|Fish|Fox|Bunny|Paper plane|Rocket|Swan|Heart bookmark|Paper boat|Butterfly|Corner bookmark|Envelope|Tulip|Mushroom|Duck|Apple tree|Bird|Eight-point star|Jumping frog'.split('|')
def data(i,p):
    path=root/f'{i:03}/{p}-{i:03}.json'
    return json.loads(path.read_text()) if path.exists() else {}
def draw(i,size=500,progress=0):
    img=Image.new('RGB',(size,size),'#e1f3ed')
    d=ImageDraw.Draw(img)
    r=size/100
    a=data(i,'KT')
    dx=dy=angle=local=0
    sx=sy=1
    cx=cy=50
    if a:
        _,dx,dy,angle,sx,sy,local=a['keys'][round(progress*(len(a['keys'])-1))]
        angle=radians(angle)
        cx,cy=a['pivot']
    def point(p):
        x,y=p
        if i==3 and x>72:y+=local*(x-72)*.38
        x=(x-cx)*sx;y=(y-cy)*sy
        return (round((cx+dx+x*cos(angle)-y*sin(angle))*r),round((cy+dy+y*cos(angle)+x*sin(angle))*r))
    def line(pts,col,width):
        d.line([point(p) for p in pts],col,max(1,round(r*width)),joint='curve')
    if i in (9,12,19):
        d.polygon([point(p) for p in ([(12,42),(86,42),(86,94),(12,94)] if i==9 else [(17,17),(94,17),(94,94),(17,94)] if i==12 else [(6,6),(94,6),(94,94),(6,94)])],'#fffcf4')
        if i!=19:
            for j in range(4):line([(25,68+6*j),(79,68+6*j)],'#c6d8dc',1)
    if i==18:
        d.line([(r*6,r*81),(r*95,r*75)],'#925736',round(3*r))
        if local>.1:
            d.ellipse([(r*67,r*(75-22*local)),(r*86,r*75)],'#89b9bb')
    if i in (8,10,16):
        for x,y in [(11,83),(47,89),(72,82)]:d.line([(r*x,r*y),(r*(x+18),r*y)],'#79c2d2',int(1.1*r))
    parts=data(i,'PM').get('facets',[])+data(i,'GP')['facets']
    for layer in parts:d.polygon([(x+1*r,y+2*r) for x,y in map(point,layer['points'])],'#b7d6ce')
    for layer in parts:
        points=list(map(point,layer['points']))
        d.polygon(points,layer['color'])
        d.line(points+[points[0]],'#19364a33'[:7] if layer['color']=='#fffcf0' else '#ffffff',max(1,round(r*.16)))
    for s in data(i,'VE').get('strokes',[]):
        pts=s['points']
        if i==1 and pts[0]==[34,53] and local>.45:
            line([(31,53),(34,54),(37,53)],'#33273c',1.3);continue
        if i==5 and s['color']=='#ff8997':pts=[[x+local*2,y] for x,y in pts]
        line(pts,s['color'],s['width'])
    if i==9 and local:
        d.rectangle((12*r,(94-45*local)*r,86*r,94*r),'#416883')
    return img

def gallery():
    W,H=265,290
    img=Image.new('RGB',(W*5,H*4+84),'#fcf9f0')
    d=ImageDraw.Draw(img)
    d.rectangle((0,0,img.width,76),'#12383f')
    font=lambda n:ImageFont.truetype('.cache/Nunito.ttf',n)
    d.text((20,17),'GẤP GIẤY    /    01 – 20',font=font(31),fill='white')
    d.text((img.width-22,28),'BẢN THIẾT KẾ    •    20 MẪU THÀNH PHẨM',font=font(17),anchor='ra',fill='#baf1d5')
    for i,title in enumerate(titles,1):
        x=(i-1)%5*W+10;y=(i-1)//5*H+90
        img.paste(draw(i,800).resize((245,245),Image.Resampling.LANCZOS),(x,y))
        d.text((x+3,y+251),f'{i:02}    {title}',font=font(19),fill='#12383f')
    img.save('out/GapGiay-20-Mau.jpg',quality=94)
    img.thumbnail((850,850));img.save('out/thumb.jpg',quality=90)
if __name__=='__main__':gallery()
