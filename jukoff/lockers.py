"""A green JukOFF parcel-locker preview and live SQLite slot selection."""
import math
from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import QPainter, QColor, QPen, QPolygonF, QFont, QLinearGradient
from PySide6.QtWidgets import QWidget, QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QFrame
from .widgets import label, button
from .i18n import place_name, translate_tree


class LockerIllustration(QWidget):
    slotClicked=Signal(int)

    def __init__(self,slots,occupied,selected=None,parent=None):
        super().__init__(parent)
        self.slots=slots;self.occupied=occupied;self.selected=selected
        self.setMinimumHeight(270)
        self.setAccessibleName('Жасыл JukOFF сақтау шкафы')
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self,event):
        if event.button()!=Qt.MouseButton.LeftButton:return
        scale=min(self.width()/600,self.height()/310)
        point=(event.position()-QPointF((self.width()-600*scale)/2,(self.height()-310*scale)/2))/scale
        for number,rect in self.door_rects().items():
            if rect.contains(point) and number not in self.occupied:
                self.slotClicked.emit(number);return

    def door_rects(self):
        """A single scale across both columns preserves actual height ratios."""
        split=math.ceil(len(self.slots)/2)
        columns=[self.slots[:split],self.slots[split:]]
        height=max(sum(s['height_cm'] for s in col) for col in columns)
        result={}
        for col,slots in enumerate(columns):
            y=53
            for slot in slots:
                step=224*slot['height_cm']/height
                result[slot['number']]=QRectF(144+col*201,y,89,step-4)
                y+=step
        return result

    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        # Artwork is rendered at any resolution; no web view or remote map is used.
        s=min(self.width()/600,self.height()/310)
        p.translate((self.width()-600*s)/2,(self.height()-310*s)/2);p.scale(s,s)
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor('#E9EEEC'));p.drawRoundedRect(QRectF(4,4,592,300),18,18)
        p.setBrush(QColor('#CDD7D1'));p.drawEllipse(QRectF(130,274,350,23))
        p.setBrush(QColor('#1E583C'));p.drawPolygon(QPolygonF([QPointF(442,45),QPointF(470,31),QPointF(470,269),QPointF(442,286)]))
        p.setBrush(QColor('#74AE7F'));p.drawPolygon(QPolygonF([QPointF(136,45),QPointF(164,31),QPointF(470,31),QPointF(442,45)]))
        gradient=QLinearGradient(136,45,442,286);gradient.setColorAt(0,QColor('#479963'));gradient.setColorAt(1,QColor('#2D7950'))
        p.setBrush(gradient);p.setPen(QPen(QColor('#20563B'),1));p.drawRoundedRect(QRectF(136,45,306,241),4,4)
        # The brand is centred on the cabinet, as on a parcel-locker kiosk.
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor('#286A46'));p.drawRoundedRect(QRectF(235,48,107,235),3,3)
        f=QFont('Noto Sans');f.setPixelSize(21);f.setWeight(QFont.Weight.DemiBold);p.setFont(f);p.setPen(QColor('white'))
        p.drawText(QRectF(238,111,101,30),Qt.AlignmentFlag.AlignCenter,'JukOFF')
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor('#143B2A'));p.drawRoundedRect(QRectF(260,152,58,42),5,5)
        p.setBrush(QColor('#DCEAE0'));p.drawRoundedRect(QRectF(267,159,44,24),2,2)
        p.setBrush(QColor('#74AE7F'));p.drawRect(QRectF(273,166,30,3));p.drawRect(QRectF(273,173,20,3))
        p.setBrush(QColor('#102C20'));p.drawRoundedRect(QRectF(278,201,22,10),2,2)
        rects=self.door_rects()
        for compartment in self.slots:
            slot=compartment['number'];rect=rects[slot]
            x=rect.x();y=rect.y();h=rect.height()
            busy=slot in self.occupied; selected=slot==self.selected
            p.setBrush(QColor('#69766F' if busy else '#56A36C'))
            p.setPen(QPen(QColor('#E2D4FF' if selected else '#27603F'),3 if selected else 1))
            p.drawRoundedRect(rect,3,3)
            p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor('#1E593C'));p.drawRoundedRect(QRectF(x+71,y+h/2-6,4,12),2,2)
            f.setPixelSize(min(12,max(9,int(h-3))));f.setWeight(QFont.Weight.Medium);p.setFont(f);p.setPen(QColor('#F4FFF5'))
            p.drawText(QRectF(x+7,y+1,60,min(22,h-2)),Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter,f"{slot:02} · {compartment['size']}")
            p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor('#D6AB93' if busy else '#E3F2D8'));p.drawEllipse(QPointF(x+77,y+12),3,3)
        p.end()


class LockerDialog(QDialog):
    def __init__(self,owner,location_id):
        super().__init__(owner)
        self.owner=owner;self.location_id=location_id;self.selected_slot=None
        self.setWindowTitle(owner.t('Сақтау ұяшықтары'));self.setMinimumWidth(700)
        self.setStyleSheet(owner.styleSheet())
        v=QVBoxLayout(self);v.setContentsMargins(26,22,26,22);v.setSpacing(10)
        self.location=owner.store.location(location_id)
        self.occupied=owner.store.occupied_slots(location_id)
        self.inventory=owner.store.slots(location_id)
        v.addWidget(label(place_name(self.location['name'],owner.language),'title'))
        v.addWidget(label(place_name(self.location['district'],owner.language)+' · '+owner.t('Демо сақтау орны'),'muted'))
        self.illustration=LockerIllustration(self.inventory,self.occupied)
        if len(self.inventory)>8:self.illustration.setMinimumHeight(240);v.setSpacing(8)
        self.illustration.slotClicked.connect(self.choose)
        v.addWidget(self.illustration)
        h=QHBoxLayout();h.addWidget(label(owner.t('Бос: {free} / {capacity}' if self.location['free'] else 'Бос ұяшық жоқ · 0 / {capacity}',**self.location),'heading'));h.addStretch()
        h.addWidget(label('S · M · L','muted'));v.addLayout(h)
        v.addWidget(label('Бос ұяшықты таңдаңыз. Сұр ұяшықтар бос емес.','muted',True))
        grid=QGridLayout();grid.setSpacing(8);self.slots={}
        for compartment in self.inventory:
            slot=compartment['number']
            b=button(f"№{slot:02} · {compartment['size']}",lambda checked=False,k=slot:self.choose(k),'filter')
            b.setToolTip(owner.t('Ішкі өлшемі: {width_cm} × {height_cm} × {depth_cm} см (ені × биіктігі × тереңдігі)',**compartment))
            b.setCheckable(True);b.setEnabled(slot not in self.occupied)
            if slot in self.occupied:
                b.setStyleSheet('QPushButton:disabled{background:#DCE1E3;color:#7B858B;border:1px solid #C7D0D4;}')
            b.setAccessibleName(owner.t('№{slot} · бос емес' if slot in self.occupied else '№{slot} · бос',slot=slot))
            self.slots[slot]=b;grid.addWidget(b,(slot-1)//4,(slot-1)%4)
        v.addLayout(grid)
        self.selection=label(owner.t('Ұяшықты таңдасаңыз, оның өлшемі мен тарифі көрсетіледі.'),'muted',True)
        self.selection.setMinimumHeight(50);v.addWidget(self.selection)
        v.addWidget(label('Көрнекі демо. Нақты шкафқа қосылмаған.','muted'))
        self.error=label('','muted',True);v.addWidget(self.error)
        actions=QHBoxLayout();actions.addWidget(button('Жабу',self.reject))
        self.proceed=button('Осы ұяшықты таңдау',self.confirm,'primary');self.proceed.setEnabled(False)
        actions.addWidget(self.proceed);v.addLayout(actions)
        translate_tree(self,owner.language)

    def choose(self,slot):
        if slot not in self.slots or not self.slots[slot].isEnabled():return
        self.selected_slot=slot
        for key,b in self.slots.items():b.setChecked(key==slot)
        self.illustration.selected=slot;self.illustration.update();self.proceed.setEnabled(True)
        s=self.owner.store.slot(self.location_id,slot)
        self.selection.setText(f"№{slot:02} · {s['size']} · "+self.owner.t('{rate} ₸ / сағат',**s)+'\n'+
            self.owner.t('Ішкі өлшемі: {width_cm} × {height_cm} × {depth_cm} см (ені × биіктігі × тереңдігі)',**s))

    def confirm(self):
        # Check again here; Store.create also checks atomically on final confirmation.
        if self.selected_slot in self.owner.store.occupied_slots(self.location_id):
            self.error.setText(self.owner.t('Таңдалған ұяшық бос емес. Басқасын таңдаңыз.'))
            self.slots[self.selected_slot].setEnabled(False)
            self.slots[self.selected_slot].setStyleSheet('QPushButton:disabled{background:#DCE1E3;color:#7B858B;border:1px solid #C7D0D4;}')
            self.illustration.occupied=self.owner.store.occupied_slots(self.location_id);self.illustration.update()
            self.proceed.setEnabled(False);return
        if self.selected_slot is not None:self.accept()
