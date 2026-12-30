"""Cue:operator+pickXY+placeXY. Digits encode tenths of the work area.
Each row uses its own local, re-centred pose, as in the accompanying script.
"""
MOVES = [
'3:f5159 4:s5515,s5595 5:f1595 6:f9515 7:f1521 9:f9581 10:f5557 11:x8525',
'3:c5159 4:c1595 6:f5155 7:f5953 8:f9751 9:f1751 10:x8525 11:f3234,f7274 12:f1535,f9575 13:x2585',
'2:c1199,c9119 3:x8525,c5258 4:p5553 5:b1545,b9565 6:p5155 8:f9538 10:f1578 11:x8525,r5875',
'3:f5159 4:f1595 5:f9515 7:f1511 9:f9591 10:x8525',
'3:f5951 4:c1595 6:f5957 7:s5727,s5787 8:f1951 9:f9951 10:p4131,p6171 11:x8525,v5957 12:v5456',
'3:c1595 4:f2154,f8154 5:s5124,s5184 6:f2557,f8557 8:v2575 9:r5115 10:f8297 11:x2585,f8297 12:p5552,p5558 13:a7515',
'3:c1595 4:f1155,f9155 6:f1555 7:f9555 9:f5928,f5988 11:x8525',
'3:c1595 4:f1553,f9553 5:x8525 6:f3654,f7654 7:f5951 8:f5153 9:v2575 10:i5162 11:s4757 12:i6273 13:u5663',
'3:f5951 5:c1595 6:f1753 7:f9753 8:x8525 9:f3234,f7274 10:f2334,f4334,f6374,f8374 11:x2585 12:p5658 13:k5954 14:p8525',
'2:f5159 4:c1595 5:f2154,f8154 6:f5957 7:x8525,f5957 8:h1555,h9555 9:b2555 10:f5951 11:x2585,f5951 12:h1555,h9555 13:h5215,h5295 14:p5658',
'2:c1199,c9119 3:x8525,c5258 4:b1545,b9565 5:p5155 6:f1751,f9751 7:x8525,r5159 8:u5951 10:v5153 11:v3575 12:u5523,u5583',
'3:f5951 4:s5929,s5989 5:f1951 6:f9951 7:f5119,f5199 8:f5159 9:p5554 10:f1951 11:t5157 12:f9951,t5157 13:k2976',
'2:f5951 3:f5159 5:f9939 6:f1979 7:f7939 8:p3957 9:b5759 11:t5157 12:f5158 13:t5856',
'2:f5951 3:s4959 4:f1922 5:f9982 7:v1535,v9575 8:c1595 9:f1553,f9553 10:f2575 11:r5951,i5876 12:j2354',
'2:f5951 4:v5153 5:v1939,v9979 8:f1555,f9555 9:v3948,v7968 10:j5954',
'3:c1595 4:f1553,f9553 5:f5951 6:f5153 7:v2575 8:i5163 9:s4757 10:i6374',
'3:f5153 4:f1535,f9575 5:f5956 6:x8525 8:f1555,f9555 9:f2575 10:j5955',
'2:f5159 3:f1557 4:f5952 5:x8525,f5952 6:v2575 8:r5995 9:c1526 10:i1526 11:p5553',
'3:c1199,c9119 4:p5554 5:f1155,f9155,f1955,f9955 6:f5512,f5592,f5518,f5598 8:x8525 9:f1155,f9155,f1955,f9955,f5512,f5592,f5518,f5598 10:j3555 11:j7555 12:r5172',
'2:f1595 3:c3175 4:c7135 5:x8525,c5254 6:x2585,b3545,b7565 7:p5153 8:f3522,f7582 9:f3757,f7757 10:f5955 11:v5559 12:x8525 13:e5758']
NAMES=dict(f='valley',v='mountain',s='press',c='crease-return',p='lift',r='turn',x='turnover',a='glide',k='page',b='collapse',i='reverse',t='tuck',j='assemble',h='open',u='curve',e='spring')
# Reusable controls are exported with the pack, including a sampled prototype.
DC={
14:('x','turnover',dict(axis='vertical',degrees=180)),
15:('sheet','stock',dict(letter_mm=[215.9,279.4],strip_mm=[200,100],square_mm=[150,150])),
16:('a','glide',dict(apex=18,bank_deg=9,release=.22)),
17:('k','page',dict(width=80,height=92,margin=6,clearance=.8)),
18:('b','collapse',dict(peak=12,stack_gap=.18)),
19:('i','reverse',dict(depth=4,turn_deg=180)),
20:('t','tuck',dict(lip=3,depth=1.4)),
21:('j','assemble',dict(lift=7,settle=.8)),
22:('h','open',dict(radius=16,angle=72)),
23:('u','curve',dict(radius=40,arc=1.2)),
24:('e','spring',dict(compression=.24,height=27,travel=32))}
