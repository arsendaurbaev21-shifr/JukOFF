"""Interactive native isometric 3D city with recognizable Astana landmarks."""
import math
from PySide6.QtCore import Qt,QPointF,QRectF,Signal
from PySide6.QtGui import QPainter,QPainterPath,QPolygonF,QPen,QColor,QFont,QLinearGradient,QFontMetrics
from PySide6.QtWidgets import QWidget,QPushButton,QVBoxLayout,QStyle
from .geography import LANDMARKS,DISTRICTS
from .city_scene import CityScene,color,from_plan,to_plan
from .i18n import tr,place_name

class MapView(QWidget):
    locationSelected=Signal(int)
    listToggleRequested=Signal()
    def __init__(self,parent=None,network_enabled=None):
        super().__init__(parent);self.setMinimumSize(440,360);self.setAccessibleName('Астана · 3D карта')
        self.night=False;self.language='kk';self.selected=1;self.visible_ids=set();self.locations=[]
        self.scene=CityScene(LANDMARKS);self.places={p['id']:p for p in LANDMARKS}
        self.model_points={lid:set(vertex for face,_,_ in faces for vertex in face) for lid,faces in self.scene.landmark_faces.items()}
        self.draw_ids=set(self.places)
        self.zoom=1.12;self.angle=-.23;self.center=QPointF(700,800);self.pan=QPointF();self.last_point=None;self.district=None
        self.fit_ids=[4,14,3,1,2,7];self.view_title='Қала орталығы'
        self.pin_buttons={};self.cluster_buttons=[];self.labels=[]
        self.controls=QWidget(self);v=QVBoxLayout(self.controls);v.setContentsMargins(0,0,0,0);v.setSpacing(6)
        for title,tip,action in [('‹','Тізімді жасыру',self.listToggleRequested.emit),('+','Картаны үлкейту',lambda:self.zoom_by(1.25)),('−','Картаны кішірейту',lambda:self.zoom_by(.8)),('↶','Солға бұру',lambda:self.rotate(-.24)),('↷','Оңға бұру',lambda:self.rotate(.24)),('','Бастапқы көрініс',self.reset_view),('▦','Барлық орындар',self.fit_all)]:
            b=QPushButton(title);b.setFixedSize(40,40);b.setToolTip(tip);b.setAccessibleName(tip);b.clicked.connect(action)
            if title=='‹':self.list_button=b
            if not title:b.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserReload))
            if title=='▦':b.setText('');b.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_TitleBarMaxButton))
            if title in ('↶','↷'):
                b.setText('');b.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowBack if title=='↶' else QStyle.StandardPixmap.SP_ArrowForward))
            b.setStyleSheet('QPushButton{background:#FFFFFF;color:#253745;border:1px solid #9BA8AB;border-radius:10px;font:22px "Noto Sans";padding:0;min-height:0;}');v.addWidget(b)
        self.controls.setFixedSize(40,270);self.setMouseTracking(True)
    @property
    def scale(self):return min(self.width()/1150,self.height()/700)*self.zoom
    def rotated(self,x,y):
        x-=self.center.x();y-=self.center.y();c=math.cos(self.angle);s=math.sin(self.angle)
        return x*c-y*s,x*s+y*c
    def project(self,x,y,z=0):
        a,b=self.rotated(x,y);return QPointF(self.width()/2+self.pan.x()+a*self.scale,self.height()/2+self.pan.y()+(b*.57-z)*self.scale)
    def depth(self,points):return sum(self.rotated(x,y)[1]*.82+z*.57 for x,y,z in points)/len(points)
    def set_locations(self,rows):
        previous=self.visible_ids;self.locations=rows;self.visible_ids={p['id'] for p in rows}
        for p in rows:
            lid=p['id']
            if lid not in self.pin_buttons:
                b=QPushButton(self);b.setCursor(Qt.CursorShape.PointingHandCursor)
                b.clicked.connect(lambda checked=False,k=lid:self.locationSelected.emit(k));self.pin_buttons[lid]=b
            b=self.pin_buttons[lid];b.setText(str(p['free']));b.setAccessibleName(place_name(p['name'],self.language)+' · '+tr('Бос: {free} / {capacity}',self.language,**p));b.setToolTip(b.accessibleName())
        if previous and previous!=self.visible_ids and self.fit_ids is not None:
            self.fit_ids=list(self.visible_ids or self.places);self.fit_view()
        self.changed()
    def focus_location(self,lid):
        self.fit_ids=[lid];self.view_title=self.places[lid]['name'];self.fit_view();self.changed()
    def set_district(self,name):
        self.district=name if name in DISTRICTS else None
        self.reset_view()
    def reset_view(self):
        self.angle=-.23
        self.fit_ids=[p['id'] for p in LANDMARKS if p['district']==self.district] if self.district else [4,14,3,1,2,7]
        self.view_title=self.district or 'Қала орталығы';self.fit_view();self.changed()
    def fit_all(self):
        self.fit_ids=list(self.visible_ids or self.places);self.view_title='Барлық орындар';self.fit_view();self.changed()
    def plot_rect(self):
        # The footer belongs to JukAI; it is never part of the map's content area.
        return QRectF(70,18,max(100,self.width()-90),max(100,self.height()-108))
    def label_size(self,text):
        font=QFont('Noto Sans');font.setPixelSize(12);fm=QFontMetrics(font)
        width=min(150,max(64,fm.horizontalAdvance(text)+16))
        bounds=fm.boundingRect(QRectF(0,0,width-16,100).toRect(),Qt.TextFlag.TextWordWrap,text)
        return width,max(26,bounds.height()+10)
    def fit_view(self):
        if not self.fit_ids:return
        places=[self.places[k] for k in self.fit_ids];self.center=QPointF(sum(p['x'] for p in places)/len(places),sum(p['y'] for p in places)/len(places))
        self.pan=QPointF();points=[];pins=[]
        for lid in self.fit_ids:
            for face,_,_ in self.scene.landmark_faces[lid]:
                for x,y,z in face:
                    u,v=self.rotated(x,y);points.append((u,v*.57-z))
            p=self.places[lid];u,v=self.rotated(p['x']+82,p['y']+40)
            w,h=self.label_size(place_name(p['name'],self.language));pins.append((u,v*.57-5,w,h))
        area=self.plot_rect().adjusted(10,8,-10,-8)
        base=min(self.width()/1150,self.height()/700);scale=min(base*2.2,area.width()/max(1,max(x for x,y in points)-min(x for x,y in points)))
        def bounds(scale):
            left=min(x*scale for x,y in points);right=max(x*scale for x,y in points)
            top=min(y*scale for x,y in points);bottom=max(y*scale for x,y in points)
            for x,y,w,h in pins:
                left=min(left,x*scale-w/2);right=max(right,x*scale+w/2)
                top=min(top,y*scale-18);bottom=max(bottom,y*scale+22+h)
            return left,top,right,bottom
        # Label and marker sizes are pixels, not world units. Refit with that fixed padding.
        for _ in range(12):
            left,top,right,bottom=bounds(scale)
            ratio=min(1,area.width()/max(1,right-left),area.height()/max(1,bottom-top))
            if ratio>.999:break
            scale*=ratio*.995
        self.zoom=scale/base;left,top,right,bottom=bounds(scale)
        self.pan=area.center()-QPointF(self.width()/2,self.height()/2)-QPointF((left+right)/2,(top+bottom)/2)
    def rotate(self,delta):self.angle+=delta;self.fit_view();self.changed()
    def zoom_by(self,factor,anchor=None):self.fit_ids=None;self.zoom=max(.2,min(3.5,self.zoom*factor));self.changed()
    def changed(self):self.layout_pins();self.update()
    def layout_pins(self):
        for b in self.pin_buttons.values():b.hide()
        for b in self.cluster_buttons:b.hide();b.deleteLater()
        self.cluster_buttons=[];self.labels=[];groups=[];area=self.plot_rect()
        canvas=QRectF(0,0,self.width(),self.height()-78);self.draw_ids=set()
        for lid,vertices in self.model_points.items():
            points=[self.project(*v) for v in vertices]
            box=QRectF(min(q.x() for q in points),min(q.y() for q in points),max(q.x() for q in points)-min(q.x() for q in points),max(q.y() for q in points)-min(q.y() for q in points))
            if canvas.contains(box):self.draw_ids.add(lid)
        for row in self.locations:
            if row['id'] not in self.draw_ids:continue
            p=self.places[row['id']];point=self.project(p['x']+82,p['y']+40,5)
            if not area.contains(QRectF(point.x()-17,point.y()-17,34,34)):continue
            group=next((g for g in groups if math.hypot(g[0].x()-point.x(),g[0].y()-point.y())<42),None)
            if group:group[1].append(row)
            else:groups.append([point,[row]])
        marker_rects=[QRectF(q.x()-18,q.y()-18,36,36) for q,rows in groups];used=[]
        for point,rows in sorted(groups,key=lambda g:not any(p['id']==self.selected for p in g[1])):
            x,y=int(point.x()),int(point.y())
            if len(rows)>1:
                b=QPushButton(tr('{count} орын',self.language,count=len(rows)),self);b.setGeometry(x-30,y-18,60,36)
                b.setStyleSheet('QPushButton{background:#B32B43;color:white;border:3px solid #F3BBC5;border-radius:18px;min-height:0;padding:0;font:11px "Noto Sans";}')
                lid=rows[0]['id'];b.clicked.connect(lambda checked=False,k=lid:self.focus_location(k));b.show();self.cluster_buttons.append(b);continue
            row=rows[0];b=self.pin_buttons[row['id']];b.setGeometry(x-16,y-16,32,32)
            border='#B7A0E3' if row['id']==self.selected else '#FFFFFF'
            b.setStyleSheet('QPushButton{background:#D93D52;color:white;border:2px solid '+border+';border-radius:16px;padding:0;min-height:0;font-weight:600;} QPushButton:focus{border:3px solid #5A3B8C;}');b.setFixedSize(32,32);b.show()
            text=place_name(row['name'],self.language);width,height=self.label_size(text)
            candidates=[QRectF(x-width/2,y+23,width,height),QRectF(x+23,y-height/2,width,height),QRectF(x-23-width,y-height/2,width,height),QRectF(x-width/2,y-23-height,width,height)]
            for rect in candidates:
                if area.contains(rect) and not any(r.adjusted(-3,-3,3,3).intersects(rect) for r in used+marker_rects):
                    self.labels.append((rect,text));used.append(rect);break
        size=36 if self.height()>=440 else 32;self.controls.layout().setSpacing(4)
        for b in self.controls.findChildren(QPushButton):b.setFixedSize(size,size)
        self.controls.setFixedSize(size,7*size+24);self.controls.move(12,18);self.controls.raise_()
    def ground_polygon(self,p,points,fill):
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(fill));p.drawPolygon(QPolygonF([self.project(x,y) for x,y in points]))
    def paint_ground(self,p):
        def q(u,v):return self.project(*from_plan(u,v))
        # Street blocks and sidewalks surround buildings instead of connecting their centres.
        for place in self.places.values():
            u,v=to_plan(place['x'],place['y'])
            corners=[q(u-250,v-310),q(u+250,v-310),q(u+250,v+310),q(u-250,v+310)]
            p.setPen(QPen(QColor('#3C5364' if self.night else '#C4D2DB'),1))
            p.setBrush(QColor('#263F50' if self.night else '#E5ECEF'));p.drawPolygon(QPolygonF(corners))
            p.setPen(QPen(QColor('#435A68' if self.night else '#D5DFE3'),max(2,16*self.scale)))
            p.drawLine(q(u-200,v+155),q(u+200,v+155))
        river=QPainterPath();river.moveTo(q(-550,390));river.cubicTo(q(400,280),q(1000,520),q(1700,390));river.cubicTo(q(2100,320),q(2400,460),q(2900,390))
        p.setBrush(Qt.BrushStyle.NoBrush);p.setPen(QPen(QColor('#325E78' if self.night else '#ACD0E1'),max(20,160*self.scale),Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap));p.drawPath(river)
        roads=[(q(-330,v),q(2730,v)) for v in (-390,1170,1950,2730)]
        roads += [(q(u,-390),q(u,2730)) for u in (-330,300,900,1500,2100,2730)]
        for a,b in roads:
            p.setPen(QPen(QColor('#506777' if self.night else '#CCD7DE'),max(5,74*self.scale),Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap));p.drawLine(a,b)
            p.setPen(QPen(QColor('#1A2F40' if self.night else '#F9FBFC'),max(3,48*self.scale),Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap));p.drawLine(a,b)
            p.setPen(QPen(QColor('#738593' if self.night else '#C4CED5'),max(.7,2*self.scale),Qt.PenStyle.DashLine));p.drawLine(a,b)

    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        bg=QLinearGradient(0,0,0,self.height());bg.setColorAt(0,QColor('#152D40' if self.night else '#DCE6ED'));bg.setColorAt(1,QColor('#345064' if self.night else '#F0F3F5'));p.fillRect(self.rect(),bg)
        p.save();p.setClipRect(QRectF(0,0,self.width(),self.height()-78))
        self.paint_ground(p)
        # Soft ground shadows make the height and contact of every block readable.
        for x,y,w,d,h in self.scene.footprints:
            shadow=[self.project(x-w/2,y-d/2),self.project(x+w/2+h*.35,y-d/2+h*.3),self.project(x+w/2+h*.35,y+d/2+h*.3),self.project(x-w/2,y+d/2)]
            p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(5,22,35,50 if self.night else 28));p.drawPolygon(QPolygonF(shadow))
        faces=self.scene.context_faces+[f for lid in self.draw_ids for f in self.scene.landmark_faces[lid]]
        for points,material,shade in sorted(faces,key=lambda f:self.depth(f[0])):
            poly=QPolygonF([self.project(*point) for point in points])
            if not self.rect().intersects(poly.boundingRect().toRect()):continue
            fill=color(material,shade,self.night);p.setBrush(fill);p.setPen(QPen(fill.darker(116),.55));p.drawPolygon(poly)
        font=QFont('Noto Sans');font.setPixelSize(12);p.setFont(font)
        for rect,text in self.labels:
            p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor('#11212D' if self.night else '#FFFFFF'));p.drawRoundedRect(rect,6,6)
            p.setPen(QColor('#E2EAF0' if self.night else '#253745'));p.drawText(rect.adjusted(6,3,-6,-3),Qt.AlignmentFlag.AlignCenter|Qt.TextFlag.TextWordWrap,text)
        p.restore()
        footer=QRectF(0,self.height()-78,self.width(),78)
        p.fillRect(footer,QColor('#11212D' if self.night else '#FFFFFF'))
        p.setPen(QPen(QColor('#4A5C6A' if self.night else '#D5DFE5'),1));p.drawLine(0,self.height()-78,self.width(),self.height()-78)
        p.setPen(QColor('#E2EAF0' if self.night else '#253745'))
        text='3D · '+place_name(tr(self.view_title,self.language),self.language)
        p.drawText(QRectF(18,self.height()-68,max(150,self.width()-330),26),Qt.AlignmentFlag.AlignVCenter,text)
        p.setPen(QColor('#9BA8AB' if self.night else '#5D6B6B'))
        p.drawText(QRectF(18,self.height()-40,max(150,self.width()-330),24),Qt.AlignmentFlag.AlignVCenter,tr('Қызыл белгі — бос ұяшық саны',self.language))
        p.end()
    def resizeEvent(self,event):super().resizeEvent(event);self.fit_view();self.changed()
    def showEvent(self,event):super().showEvent(event);self.fit_view();self.changed()
    def wheelEvent(self,event):self.zoom_by(1.15 if event.angleDelta().y()>0 else 1/1.15);event.accept()
    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:self.last_point=event.position();self.setCursor(Qt.CursorShape.ClosedHandCursor)
    def mouseMoveEvent(self,event):
        if self.last_point is not None:self.fit_ids=None;self.pan+=event.position()-self.last_point;self.last_point=event.position();self.changed()
    def mouseReleaseEvent(self,event):self.last_point=None;self.unsetCursor()
