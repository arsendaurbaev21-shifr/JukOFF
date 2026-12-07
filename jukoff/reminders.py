"""Persistent in-app deadline reminder, optional Windows tray notice, explicit extension."""
import math
from datetime import datetime
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame,QHBoxLayout,QVBoxLayout,QComboBox,QDialog,QSpinBox,QFormLayout,QApplication,QSystemTrayIcon,QMenu
from .widgets import label,button,svg_icon
from .i18n import place_name,translate_tree


def money(value):return f'{value:,}'.replace(',',' ')+' ₸'


class ExtensionDialog(QDialog):
    def __init__(self,owner,bid):
        super().__init__(owner);self.owner=owner;self.bid=bid;self.result_quote=None
        self.setWindowTitle(owner.t('Сағат қосу'));self.setMinimumWidth(530);self.setMaximumWidth(640)
        self.setStyleSheet(owner.styleSheet());v=QVBoxLayout(self);v.setContentsMargins(26,24,26,24);v.setSpacing(14)
        b=owner.store.booking(bid);v.addWidget(label(place_name(b['name'],owner.language),'heading'))
        v.addWidget(label(owner.t('Қосылатын уақыт бастапқы броньға қосылады. Кешіксеңіз, жаңа мерзім қазірден басталады.'),'muted',True))
        self.hours=QSpinBox();self.hours.setRange(1,max(1,72-b['hours']));self.hours.setSuffix(owner.t(' сағат'))
        form=QFormLayout();form.addRow(owner.t('Қосымша сағат'),self.hours);v.addLayout(form)
        self.preview=label('','heading',True);v.addWidget(self.preview)
        self.late=label('','muted',True);v.addWidget(self.late)
        v.addWidget(label(owner.t('Бұл — демо бронь. Ақша алынбайды.'),'muted',True))
        self.error=label('','muted',True);v.addWidget(self.error)
        actions=QHBoxLayout();actions.addWidget(button(owner.t('Бас тарту'),self.reject))
        self.confirm=button(owner.t('Ұзартуды растау'),self.save,'primary');actions.addWidget(self.confirm);v.addLayout(actions)
        self.hours.valueChanged.connect(self.update_quote);self.update_quote()
    def update_quote(self):
        try:q=self.owner.store.extension_quote(self.bid,self.hours.value())
        except ValueError as error:self.error.setText(self.owner.t(str(error)));self.confirm.setEnabled(False);return
        self.confirm.setEnabled(True);self.error.clear()
        self.preview.setText(self.owner.t('Қосу: {hours} сағат · {price}\nЖаңа аяқталу уақыты: {end}',hours=q['added_hours'],price=money(q['added_price']),end=datetime.fromisoformat(q['new_ends']).strftime('%d.%m.%Y %H:%M')))
        self.late.setText(self.owner.t('Бұрынғы кешігу ақысы сақталады: {fee}',fee=money(q['bill']['overtime_fee'])))
    def save(self):
        try:self.result_quote=self.owner.store.extend(self.bid,self.hours.value())
        except ValueError as error:self.error.setText(self.owner.t(str(error)));return
        self.accept()


class ReminderPanel(QFrame):
    def __init__(self,owner):
        super().__init__();self.owner=owner;self.rows=[];self.selected=None;self.signature=None;self.setObjectName('ReminderPanel')
        h=QHBoxLayout(self);h.setContentsMargins(28,12,28,12);h.setSpacing(16)
        icon=label('!','heading');icon.setAlignment(Qt.AlignmentFlag.AlignCenter);icon.setFixedSize(32,32)
        icon.setStyleSheet('background:#5A3B8C;color:white;border-radius:16px;');h.addWidget(icon)
        content=QVBoxLayout();content.setSpacing(3);self.title=label('','heading',True);self.detail=label('','muted',True)
        content.addWidget(self.title);content.addWidget(self.detail);h.addLayout(content,1)
        self.choice=QComboBox();self.choice.setMaximumWidth(170);self.choice.currentIndexChanged.connect(self.choose);h.addWidget(self.choice)
        self.extend=button('Сағат қосу',lambda:owner.extend_booking(self.selected),'primary');h.addWidget(self.extend)
        self.finish=button('Аяқтау',lambda:owner.open_code(self.selected));h.addWidget(self.finish)
        self.hide()
    def choose(self):self.selected=self.choice.currentData();self.render()
    def update_rows(self,rows):
        self.rows=rows;signature=tuple((r['id'],r['ends']) for r in rows)
        if signature!=self.signature:
            selected=self.selected;self.choice.blockSignals(True);self.choice.clear()
            for r in rows:self.choice.addItem(place_name(r['name'],self.owner.language)+' · '+r['id'],r['id'])
            index=self.choice.findData(selected);self.choice.setCurrentIndex(max(0,index));self.choice.blockSignals(False)
            self.selected=self.choice.currentData();self.signature=signature
        self.choice.setVisible(len(rows)>1);self.render()
    def render(self):
        row=next((b for b in self.rows if b['id']==self.selected),None)
        if not row:return
        o=self.owner;seconds=row['remaining_seconds'];name=place_name(row['name'],o.language)
        if seconds>0:
            remaining=max(0,math.ceil(seconds));clock=f'{remaining//60:02}:{remaining%60:02}'
            self.title.setText(o.t('Бронь аяқталуға жақын · {time}',time=clock))
            self.detail.setText(o.t('{name} · №{slot} ұяшық · уақытты ұзартыңыз немесе затты алыңыз.',name=name,slot=row['slot']))
        else:
            bill=o.store.bill(row['id']);self.title.setText(o.t('Бронь уақыты аяқталды'))
            self.detail.setText(o.t('{name} · кешігу: {minutes} мин · қосымша: {fee}',name=name,minutes=bill['overtime_minutes'],fee=money(bill['overtime_fee'])))
        self.extend.setEnabled(row['hours']<72)
        self.setStyleSheet('QFrame#ReminderPanel{background:'+o.theme.surface+';border-bottom:1px solid #8B7CC7;}')
        translate_tree(self,o.language)


class DesktopNotice:
    def __init__(self,owner):
        self.owner=owner;self.tray=None
        if QApplication.platformName()!='offscreen' and QSystemTrayIcon.isSystemTrayAvailable():
            self.tray=QSystemTrayIcon(svg_icon('imgBrandMark'),owner);self.tray.setToolTip('JukOFF')
            menu=QMenu(owner);menu.addAction('JukOFF',self.open);self.tray.setContextMenu(menu)
            self.tray.activated.connect(lambda reason:self.open() if reason in (QSystemTrayIcon.ActivationReason.Trigger,QSystemTrayIcon.ActivationReason.DoubleClick) else None)
            self.tray.messageClicked.connect(self.open);self.tray.show()
    def open(self):self.owner.showNormal();self.owner.raise_();self.owner.activateWindow()
    def announce(self,rows):
        unseen=[r for r in rows if not r['announced']]
        if not unseen:return
        o=self.owner
        if self.tray:
            title=o.t('Бронь уақыты аяқталды') if any(r['notice_kind']=='expired' for r in unseen) else o.t('Бронь аяқталуға жақын')
            self.tray.showMessage('JukOFF · '+title,o.t('«Сағат қосу» немесе «Аяқтау» әрекетін қосымшадан таңдаңыз.'),QSystemTrayIcon.MessageIcon.Information,10000)
        for r in unseen:o.store.mark_reminded(r['id'],r['ends'],r['notice_kind'])
    def close(self):
        if self.tray:self.tray.hide()
