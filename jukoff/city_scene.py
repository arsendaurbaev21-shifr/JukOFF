"""Small native 3D scene: real geometry, painter-sorted faces, stylized landmarks."""
import math
from PySide6.QtGui import QColor

# A deliberately schematic city plan. Latitude/longitude remain separate in the catalog.
PLAN_ANGLE=-.23
def from_plan(u,v):
    c=math.cos(PLAN_ANGLE);s=math.sin(PLAN_ANGLE)
    return u*c+v*s,-u*s+v*c

def to_plan(x,y):
    c=math.cos(PLAN_ANGLE);s=math.sin(PLAN_ANGLE)
    return x*c-y*s,x*s+y*c

class CityScene:
    def __init__(self,landmarks):
        self.faces=[];self.footprints=[];self.landmark_faces={};self.landmark_footprints={}
        for p in landmarks:
            first=len(self.faces);start=len(self.footprints);self.landmark(p)
            self.landmark_faces[p['id']]=self.faces[first:]
            self.landmark_footprints[p['id']]=self.footprints[start:]
        self.context_faces=[]
        first=len(self.faces)
        # Low street blocks add depth without competing with the landmark silhouettes.
        for p in landmarks:
            u,v=to_plan(p['x'],p['y'])
            for dx,dy,w,d,h in [(-180,-180,60,75,30),(180,-170,75,65,42)]:
                x,y=from_plan(u+dx,v+dy);self.box(x,y,w,d,h,'tower',windows=True)
        self.context_faces=self.faces[first:]
    def face(self,points,material='stone',shade=1):self.faces.append((points,material,shade))
    def box(self,x,y,w,d,h,material='stone',base=0,windows=False):
        a=(x-w/2,y-d/2,base);b=(x+w/2,y-d/2,base);c=(x+w/2,y+d/2,base);e=(x-w/2,y+d/2,base)
        top=lambda p:(p[0],p[1],base+h)
        self.face([a,b,top(b),top(a)],material,.68);self.face([b,c,top(c),top(b)],material,.77)
        self.face([c,e,top(e),top(c)],material,.92);self.face([e,a,top(a),top(e)],material,.63)
        self.face([top(a),top(b),top(c),top(e)],material,1.15)
        if base==0:self.footprints.append((x,y,w,d,h))
        if windows:
            for z in range(14,int(h)-7,20):
                self.face([(x-w/2+5,y+d/2+.5,base+z),(x+w/2-5,y+d/2+.5,base+z),(x+w/2-5,y+d/2+.5,base+z+8),(x-w/2+5,y+d/2+.5,base+z+8)],'glass',.95)
                self.face([(x+w/2+.5,y-d/2+5,base+z),(x+w/2+.5,y+d/2-5,base+z),(x+w/2+.5,y+d/2-5,base+z+8),(x+w/2+.5,y-d/2+5,base+z+8)],'glass',.68)
    def cylinder(self,x,y,rx,ry,h,material='stone',base=0,n=16):
        ring=[(x+rx*math.cos(i*2*math.pi/n),y+ry*math.sin(i*2*math.pi/n),base) for i in range(n)]
        top=[(a,b,base+h) for a,b,_ in ring]
        for i in range(n):self.face([ring[i],ring[(i+1)%n],top[(i+1)%n],top[i]],material,.75+.2*math.sin(i*2*math.pi/n))
        self.face(top,material,1.1)
    def sphere(self,x,y,z,r,material='glass',half=False):
        n=16;m=6 if half else 10;lower=0 if half else -math.pi/2
        points=[]
        for j in range(m+1):
            phi=lower+(math.pi/2-lower)*j/m
            points.append([(x+r*math.cos(phi)*math.cos(i*2*math.pi/n),y+r*math.cos(phi)*math.sin(i*2*math.pi/n),z+r*math.sin(phi)) for i in range(n)])
        for j in range(m):
            for i in range(n):
                shade=.65+.35*math.sin(i*2*math.pi/n)+.35*j/m
                self.face([points[j][i],points[j][(i+1)%n],points[j+1][(i+1)%n],points[j+1][i]],material,shade)
    def pyramid(self,x,y,w,d,h,material='glass',base=0):
        ring=[(x-w/2,y-d/2,base),(x+w/2,y-d/2,base),(x+w/2,y+d/2,base),(x-w/2,y+d/2,base)]
        for i in range(4):self.face([ring[i],ring[(i+1)%4],(x,y,base+h)],material,[.65,.8,1.12,.72][i])
    def landmark(self,p):
        x,y,k=p['x'],p['y'],p['kind']
        self.box(x,y,150,118,7,'plaza')
        if k=='baiterek':
            self.cylinder(x,y,35,35,14,'stone');self.cylinder(x,y,7,7,170,'stone',base=14)
            for i in range(8):
                a=i*math.pi/4;bx=x+8*math.cos(a);by=y+8*math.sin(a);tx=x+28*math.cos(a);ty=y+28*math.sin(a)
                self.face([(bx-2,by,20),(bx+2,by,20),(tx+2,ty,176),(tx-2,ty,176)],'stone',1)
            self.sphere(x,y,193,34,'gold')
        elif k=='tent':
            self.cylinder(x,y,90,65,13,'glass');n=20
            for i in range(n):
                a=i*2*math.pi/n;b=(i+1)*2*math.pi/n
                self.face([(x+90*math.cos(a),y+65*math.sin(a),13),(x+90*math.cos(b),y+65*math.sin(b),13),(x+25,y-15,168)],'canvas',.7+.3*math.sin(a))
        elif k=='sphere':
            self.box(x,y,142,128,18,'stone');self.sphere(x,y,84,65,'sphere')
            self.cylinder(x,y,7,7,14,'gold',base=146)
        elif k=='pyramid':self.pyramid(x,y,130,130,152,'sphere',base=7)
        elif k=='mosque':
            self.box(x,y,120,88,54,'stone');self.sphere(x,y,58,36,'dome',half=True)
            for dx,dy in [(-62,-45),(62,-45),(-62,45),(62,45)]:
                self.cylinder(x+dx,y+dy,6,6,115,'stone');self.sphere(x+dx,y+dy,115,8,'gold',half=True)
        elif k=='stadium':
            self.cylinder(x,y,104,70,42,'stone');self.cylinder(x,y,91,57,6,'glass',base=43)
            self.cylinder(x,y,61,35,1,'field',base=50)
        elif k=='opera':
            self.box(x,y-12,125,65,60,'stone');self.box(x,y+28,132,33,8,'stone')
            for dx in [-48,-24,0,24,48]:self.cylinder(x+dx,y+37,5,5,48,'stone',base=8)
            self.pyramid(x,y+20,142,72,28,'gold',base=60)
        elif k=='monument':
            self.box(x,y,64,64,14,'stone');self.box(x,y,16,16,135,'stone',base=14);self.sphere(x,y,159,10,'gold')
        elif k=='museum':
            self.box(x-35,y,78,110,60,'stone',windows=True);self.box(x+40,y-20,90,80,100,'glass',windows=True);self.box(x+20,y+40,100,45,38,'stone')
        elif k=='station':
            self.box(x,y,180,85,54,'glass',windows=True);self.box(x,y,195,100,8,'stone',base=54)
            for dx in [-55,0,55]:self.box(x+dx,y-22,18,85,26,'stone',base=60)
        elif k in ('park','boulevard'):
            self.box(x,y,100,12,1,'stone',base=8)
            for dx,dy in [(-48,-24),(-18,22),(25,-23),(52,22)]:
                self.cylinder(x+dx,y+dy,3,3,18,'wood',base=7);self.sphere(x+dx,y+dy,33,16,'tree')
        else:
            self.box(x,y,135,90,48,'glass',windows=True);self.box(x,y,144,98,9,'stone',base=48)
            if k=='hall':self.box(x-25,y-10,55,55,35,'stone',base=57)

PALETTES={
 False:{'stone':'#E3EAF0','tower':'#A9BAC8','glass':'#749BAF','sphere':'#477E9E','gold':'#CEB16A','canvas':'#D5E7EE','dome':'#ADD0DB','plaza':'#D6DDE1','field':'#54788A','tree':'#8FA8AB','wood':'#7F8990'},
 True:{'stone':'#ADC1CE','tower':'#526C80','glass':'#ADC9D8','sphere':'#4E8EAC','gold':'#D8BF79','canvas':'#A3BECF','dome':'#7EADC1','plaza':'#2D4354','field':'#2A516A','tree':'#425F6B','wood':'#4A5964'}}
def color(material,shade,night):
    c=QColor(PALETTES[night][material]);return QColor(min(255,int(c.red()*shade)),min(255,int(c.green()*shade)),min(255,int(c.blue()*shade)))
