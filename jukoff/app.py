from __future__ import annotations

from datetime import datetime
from pathlib import Path
import qrcode
from PySide6.QtCore import Qt, QSettings, QSize, QTimer, Signal, QPoint
from PySide6.QtGui import QFontDatabase, QFont, QIcon, QImage, QPixmap, QColor
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QFrame, QVBoxLayout,
    QHBoxLayout, QStackedWidget, QScrollArea, QComboBox, QLineEdit, QSpinBox, QDialog,
    QFormLayout, QMessageBox, QInputDialog, QSizePolicy, QGraphicsDropShadowEffect, QStyle)
from .persistence import open_store
from .theme import DAY, NIGHT, stylesheet
from .widgets import ASSETS, label, button, svg_icon, LocationCard, Mascot, SlidingPanel
from .map_view import MapView
from .ai import AIConfig
from .chat import ChatPanel
from .i18n import LANGUAGES, PROFILE, tr, translate_tree, place_name
from .lockers import LockerDialog
from .auth_ui import AuthPage, ProfileDialog
from .billing import settlement
from .geography import DISTRICTS
from .reminders import ReminderPanel,DesktopNotice,ExtensionDialog


def clear_layout(layout):
    while layout.count():
        item = layout.takeAt(0)
        if item.widget():
            item.widget().hide()
            item.widget().deleteLater()
        elif item.layout():
            clear_layout(item.layout())


def money(value):
    return f'{value:,}'.replace(',', ' ') + ' ₸'


class BookingDialog(QDialog):
    def __init__(self, owner, location_id, size, hours, existing=None, slot=None):
        super().__init__(owner)
        self.owner = owner
        self.location_id = location_id
        self.existing = existing
        self.slot=slot
        self.reservation=owner.store.booking(existing) if existing else None
        if self.reservation:
            self.slot=self.reservation['slot'];size=self.reservation['size']
        elif slot is not None:
            size=owner.store.slot(location_id,slot)['size']
        self.fixed_slot=self.slot
        self.booking_id = None
        self.setWindowTitle('JukOFF · Броньді растау')
        self.setMinimumWidth(560)
        self.setModal(True)
        self.setStyleSheet(owner.styleSheet())
        v = QVBoxLayout(self);v.setContentsMargins(28,28,28,28);v.setSpacing(18)
        loc = owner.store.location(location_id)
        v.addWidget(label(place_name(loc['name'], owner.language), 'title'))
        v.addWidget(label(place_name(loc['district'],owner.language)+' · '+owner.t('Демо сақтау орны'), 'muted'))
        f = QFormLayout();f.setSpacing(18)
        self.size = QComboBox();self.size.addItems(['S · Сөмке','M · Рюкзак','L · Чемодан'])
        self.size.setCurrentIndex(['S','M','L'].index(size));self.size.setEnabled(self.fixed_slot is None)
        self.slot_choice=QComboBox();self.slot_choice.setEnabled(self.fixed_slot is None)
        self.hours = QSpinBox();self.hours.setRange(1,72);self.hours.setSuffix(' сағат');self.hours.setValue(hours)
        self.total = label('', 'heading')
        self.tariff=label('');self.dimensions=label('','muted',True)
        self.overtime_policy=label('','muted',True)
        f.addRow('Ұяшық өлшемі', self.size);f.addRow('Сақтау мерзімі', self.hours)
        f.addRow('Ұяшық нөмірі',self.slot_choice)
        f.addRow('Тариф', self.tariff);f.addRow('Жалпы баға', self.total)
        v.addLayout(f);v.addWidget(self.dimensions)
        v.addWidget(label('Өлшем ұяшыққа бекітілген. Жүк ішкі өлшемдеріне сыйып, есігі жабылуы керек.','muted',True))
        v.addWidget(self.overtime_policy)
        v.addWidget(label('Бұл — демо бронь. Ақша алынбайды.', 'muted'))
        self.error = label('', 'muted', True);v.addWidget(self.error)
        actions = QHBoxLayout();actions.addWidget(button('Бас тарту',self.reject))
        self.confirm = button('Өзгерісті сақтау' if existing else 'Броньді растау',self.save,'primary')
        actions.addWidget(self.confirm);v.addLayout(actions)
        self.hours.valueChanged.connect(self.update_price)
        self.size.currentIndexChanged.connect(self.refresh_slots)
        self.slot_choice.currentIndexChanged.connect(self.update_price)
        self.refresh_slots()
        translate_tree(self, owner.language)

    def refresh_slots(self):
        size=['S','M','L'][self.size.currentIndex()]
        rows=([self.owner.store.slot(self.location_id,self.fixed_slot)] if self.fixed_slot is not None
              else self.owner.store.slots(self.location_id,size,available=True))
        rows=sorted(rows,key=lambda s:(s['rate'],s['number']))
        self.slot_choice.blockSignals(True);self.slot_choice.clear()
        for s in rows:self.slot_choice.addItem(f"№{s['number']:02} · {s['size']}",s['number'])
        self.slot_choice.blockSignals(False);self.update_price()

    def update_price(self):
        self.slot=self.slot_choice.currentData()
        self.confirm.setEnabled(self.slot is not None)
        if self.slot is None:
            self.tariff.setText('—');self.total.setText('—')
            self.dimensions.setText(self.owner.t('Бұл өлшемде бос ұяшық жоқ.'));return
        s=self.owner.store.slot(self.location_id,self.slot)
        rate=self.reservation['rate'] if self.reservation else s['rate']
        self.tariff.setText(self.owner.t('{rate} ₸ / сағат',rate=rate))
        self.total.setText(money(rate*self.hours.value()))
        self.overtime_policy.setText(self.owner.t('Кешігу минутпен есептеледі: {rate} ₸/сағ ÷ 60. Толмаған минут жоғары, жалпы ақы теңгеге дейін дөңгелектенеді.',rate=rate))
        self.dimensions.setText(self.owner.t('Ішкі өлшемі: {width_cm} × {height_cm} × {depth_cm} см (ені × биіктігі × тереңдігі)',**s))

    def save(self):
        if self.slot is None:return
        try:
            if self.existing:
                self.owner.store.change(self.existing,self.hours.value());self.booking_id=self.existing
            else:
                self.booking_id=self.owner.store.create(self.location_id,['S','M','L'][self.size.currentIndex()],self.hours.value(),self.slot)
            self.accept()
        except ValueError as e:
            self.error.setText(self.owner.t(str(e)))


class JukOFFWindow(QMainWindow):
    def __init__(self, data_dir: Path, ai_config=None):
        super().__init__()
        data_dir.mkdir(parents=True,exist_ok=True)
        self.store=open_store(data_dir)
        self.ai_config=ai_config if ai_config is not None else AIConfig.load()
        self.settings=QSettings(str(data_dir/'preferences.ini'),QSettings.Format.IniFormat)
        saved_language=self.settings.value('language','kk')
        self.language=saved_language if saved_language in LANGUAGES else 'kk'
        self.theme=NIGHT if self.settings.value('theme','day')=='night' else DAY
        self.selected=1;self.max_rate=10000;self.current_booking=None
        self.setWindowTitle('JukOFF — Астана · Заттарды уақытша сақтау')
        self.setWindowIcon(svg_icon('imgBrandMark'));self.resize(1440,960);self.setMinimumSize(1120,800)
        self.shell=QStackedWidget();self.setCentralWidget(self.shell)
        self.root=QWidget();self.root.setObjectName('Root');self.shell.addWidget(self.root)
        self.root.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        layout=QVBoxLayout(self.root);layout.setContentsMargins(0,0,0,0);layout.setSpacing(0)
        layout.addWidget(self.build_header())
        self.reminder=ReminderPanel(self);layout.addWidget(self.reminder)
        self.pages=QStackedWidget();layout.addWidget(self.pages,1)
        self.pages.addWidget(self.build_home());self.pages.addWidget(self.build_bookings());self.pages.addWidget(self.build_codes())
        self.chat=ChatPanel(self);self.chat.closed.connect(self.toggle_chat);self.chat.hide()
        self.launcher=QWidget(self.root);ll=QHBoxLayout(self.launcher);ll.setContentsMargins(0,0,0,0);ll.setSpacing(10)
        self.help_hint=button('JukAI · Көмек керек пе?',self.toggle_chat)
        self.bot=Mascot(64);self.bot.clicked.connect(self.toggle_chat)
        ll.addWidget(self.help_hint);ll.addWidget(self.bot);self.launcher.setFixedSize(290,68)
        self.apply_theme();self.refresh_cards();self.refresh_bookings();self.show_page(0)
        self.auth=AuthPage(self);self.shell.addWidget(self.auth);self.shell.setCurrentWidget(self.auth)
        self.launcher.hide();self.chat.hide()
        self.retranslate()
        self.auth.identity.setFocus()
        self.billing_timer=QTimer(self);self.billing_timer.setInterval(1000)
        self.billing_timer.timeout.connect(self.tick_billing);self.billing_timer.start()
        self.billing_ticks=0
        self.desktop_notice=DesktopNotice(self)

    def t(self, source, **values):
        return tr(source, self.language, **values)

    def change_language(self, index):
        language=self.language_combo.itemData(index)
        if language not in LANGUAGES or language==self.language:return
        self.language=language
        self.settings.setValue('language',language);self.settings.sync()
        self.retranslate()

    def retranslate(self):
        translate_tree(self,self.language)
        self.map.language=self.language;self.map.fit_view();self.map.changed()
        list_title=self.t('Тізімді жасыру' if self.list_panel.expanded else 'Тізімді көрсету')
        self.expand_map.setText(list_title);self.map.list_button.setToolTip(list_title);self.map.list_button.setAccessibleName(list_title)
        self.apply_theme();self.refresh_cards();self.refresh_bookings()
        draft=self.code_input.text() if hasattr(self,'code_input') else ''
        self.refresh_codes()
        if hasattr(self,'code_input') and self.code_choice.currentData():self.code_input.setText(draft)
        self.chat.retranslate()
        if hasattr(self,'auth'):self.auth.retranslate()
        if hasattr(self,'reminder'):
            self.reminder.signature=None;self.refresh_reminders(announce=False)
        self.position_floating()

    def build_header(self):
        header=QWidget();header.setObjectName('Header');header.setFixedHeight(76)
        h=QHBoxLayout(header);h.setContentsMargins(32,12,32,12);h.setSpacing(12)
        brand=button(' JukOFF',lambda:self.show_page(0),'nav',132)
        self.brand=brand
        brand.setIcon(svg_icon('imgBrandMark'));brand.setIconSize(QSize(32,32))
        brand.setStyleSheet('font-size:18px;font-weight:600;text-align:left;padding:0;')
        h.addWidget(brand)
        city=QWidget();cl=QHBoxLayout(city);cl.setContentsMargins(0,0,0,0);cl.setSpacing(8)
        city_pin=label('');city_pin.setPixmap(svg_icon('imgIcon').pixmap(20,20));cl.addWidget(city_pin)
        cl.addWidget(label('Астана'));chev=label('');chev.setPixmap(svg_icon('imgIcon1').pixmap(16,16));cl.addWidget(chev)
        city.setFixedWidth(100);h.addWidget(city)
        self.nav=[]
        for i,title in enumerate(['Карта','Броньдарым','QR / PIN']):
            b=button(title,lambda checked=False,index=i:self.show_page(index),'nav')
            b.setCheckable(True);self.nav.append(b);h.addWidget(b)
        h.addStretch()
        self.language_combo=QComboBox();self.language_combo.setAccessibleName('Тіл');self.language_combo.setToolTip('Тіл')
        for code,name in LANGUAGES.items():self.language_combo.addItem(name,code)
        self.language_combo.setCurrentIndex(self.language_combo.findData(self.language))
        self.language_combo.setFixedWidth(132)
        self.language_combo.currentIndexChanged.connect(self.change_language);h.addWidget(self.language_combo)
        self.theme_button=button('',self.toggle_theme,'theme',176);h.addWidget(self.theme_button)
        avatar=button('А',self.profile,'avatar',40);avatar.setFixedSize(40,40)
        self.avatar=avatar
        avatar.setAccessibleName('Профиль');avatar.setToolTip('Профиль')
        avatar.setStyleSheet('QPushButton{padding:0;min-height:0;border-radius:20px;}');h.addWidget(avatar)
        return header

    def build_home(self):
        page=QWidget();v=QVBoxLayout(page);v.setContentsMargins(28,18,28,18);v.setSpacing(12)
        intro=QVBoxLayout();intro.setSpacing(8)
        intro.addWidget(label('Затыңызды қалдырыңыз. Қаланы аралаңыз.','title'))
        intro.addWidget(label('Астанадан ыңғайлы сақтау орнын табыңыз.','muted'))
        v.addLayout(intro)
        search=QFrame();search.setObjectName('Search');search.setFixedHeight(58)
        s=QHBoxLayout(search);s.setContentsMargins(10,5,6,5);s.setSpacing(10)
        pin=label('');pin.setPixmap(svg_icon('imgIcon').pixmap(20,20));s.addWidget(pin)
        self.search=QLineEdit();self.search.setProperty('role','search');self.search.setPlaceholderText('Сақтау орнын іздеу: Бәйтерек, Керуен…');self.search.setClearButtonEnabled(True)
        self.search.setToolTip('Орын атауы бойынша карта мен тізімді сүзеді.')
        self.search.setAccessibleName('Сақтау орнын іздеу');self.search.returnPressed.connect(self.refresh_cards)
        s.addWidget(self.search,1)
        s.addWidget(button('Орын табу',self.refresh_cards,'primary',160));v.addWidget(search)
        filters=QHBoxLayout();filters.setSpacing(8)
        self.all_filter=button('Барлығы',self.reset_filters,'filter');self.all_filter.setCheckable(True);self.all_filter.setChecked(True)
        self.free_filter=button('Бос ұяшықтар',self.filter_changed,'filter');self.free_filter.setCheckable(True)
        self.day_filter=button('Тәулік бойы',self.filter_changed,'filter');self.day_filter.setCheckable(True)
        for w in [self.all_filter,self.free_filter,self.day_filter]:filters.addWidget(w)
        filter_button=button('Сүзгі',self.more_filters,'filter');filter_button.setIcon(svg_icon('imgIcon4'))
        filters.addWidget(filter_button)
        self.district_combo=QComboBox();self.district_combo.setAccessibleName('Аудан')
        self.district_combo.addItem('Барлық аудандар',None)
        for name in DISTRICTS:self.district_combo.addItem(name,name)
        self.district_combo.setMinimumWidth(170);self.district_combo.currentIndexChanged.connect(self.district_changed)
        filters.addWidget(self.district_combo);filters.addStretch()
        self.expand_map=button('Тізімді жасыру',self.toggle_map_width,'filter');filters.addWidget(self.expand_map);v.addLayout(filters)
        results=QHBoxLayout();results.setSpacing(0)
        self.card_holder=QWidget()
        self.card_layout=QVBoxLayout(self.card_holder);self.card_layout.setContentsMargins(0,0,0,0);self.card_layout.setSpacing(12)
        self.card_scroll=QScrollArea();self.card_scroll.setWidgetResizable(True);self.card_scroll.setFixedWidth(370)
        self.card_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.card_scroll.setWidget(self.card_holder)
        self.list_panel=SlidingPanel(self.card_scroll);self.list_panel.settled.connect(self.position_floating);results.addWidget(self.list_panel)
        self.map=MapView();self.map.locationSelected.connect(self.select_on_map);self.map.listToggleRequested.connect(self.toggle_map_width);results.addWidget(self.map,1)
        v.addLayout(results,1)
        v.addWidget(label('Астананың негізгі орындары · 3D сызба · сақтау нүктелері мен тарифтер — демо.','caption'))
        self.search.textChanged.connect(self.refresh_cards)
        return page

    def filter_changed(self):
        self.all_filter.setChecked(not(self.free_filter.isChecked() or self.day_filter.isChecked()))
        self.refresh_cards()

    def reset_filters(self):
        self.free_filter.setChecked(False);self.day_filter.setChecked(False);self.all_filter.setChecked(True)
        self.search.clear();self.max_rate=10000;self.district_combo.setCurrentIndex(0);self.refresh_cards()

    def district_changed(self):
        self.map.set_district(self.district_combo.currentData());self.refresh_cards()

    def toggle_map_width(self):
        self.list_panel.toggle()
        title=self.t('Тізімді жасыру' if self.list_panel.expanded else 'Тізімді көрсету')
        self.expand_map.setText(title);self.map.list_button.setText('‹' if self.list_panel.expanded else '›')
        self.map.list_button.setToolTip(title);self.map.list_button.setAccessibleName(title)

    def more_filters(self):
        dialog=QInputDialog(self);dialog.setWindowTitle(self.t('Тариф бойынша сүзу'))
        dialog.setLabelText(self.t('Ең жоғары тариф (₸/сағ):'));dialog.setInputMode(QInputDialog.InputMode.IntInput)
        dialog.setIntRange(100,10000);dialog.setIntStep(50);dialog.setIntValue(min(self.max_rate,1000))
        dialog.setOkButtonText(self.t('Таңдау'));dialog.setCancelButtonText(self.t('Бас тарту'))
        if dialog.exec()==QDialog.DialogCode.Accepted:self.max_rate=dialog.intValue();self.refresh_cards()

    def refresh_cards(self):
        clear_layout(self.card_layout)
        rows=self.store.locations(self.search.text(),self.free_filter.isChecked(),self.day_filter.isChecked(),self.max_rate,district=self.district_combo.currentData())
        self.map.set_locations(rows)
        if rows and self.selected not in self.map.visible_ids:self.selected=rows[0]['id']
        self.map.selected=self.selected;self.map.update()
        self.cards=[]
        self.card_holder.setMinimumHeight(max(160, len(rows)*178+max(0,len(rows)-1)*12))
        for row in rows:
            card=LocationCard(row,row['id']==self.selected,self.select_on_map,self.language);self.cards.append(card)
            self.card_layout.addWidget(card,1)
        if not rows:
            self.card_layout.addWidget(label(self.t('Сақтау орны табылмады.')+'\n'+self.t('Іздеу немесе сүзгі шартын өзгертіңіз.'),'muted',True))
            self.card_layout.addWidget(button('Сүзгіні тазарту',self.reset_filters))
        self.card_layout.addStretch(0 if len(rows)==3 else 1)
        translate_tree(self.card_holder,self.language)

    def select_on_map(self,lid):
        self.selected=lid;self.refresh_cards()
        self.map.focus_location(lid)
        preview=LockerDialog(self,lid)
        if preview.exec()==QDialog.DialogCode.Accepted:self.book(lid,slot=preview.selected_slot)

    def book(self,lid,size=None,hours=None,slot=None):
        self.store.require_user()
        if isinstance(size,bool):size=None
        self.selected=lid;self.refresh_cards()
        dialog=BookingDialog(self,lid,size or 'M',hours or 3,slot=slot)
        if dialog.exec()==QDialog.DialogCode.Accepted:
            self.current_booking=dialog.booking_id;self.refresh_cards();self.refresh_bookings();self.show_page(2)

    def build_bookings(self):
        page=QWidget();v=QVBoxLayout(page);v.setContentsMargins(40,30,40,30);v.setSpacing(20)
        v.addWidget(label('Броньдарым','title'))
        v.addWidget(label('Сақтау мерзімін және бронь күйін осы жерден басқарыңыз.','muted'))
        h=QHBoxLayout()
        self.booking_search=QLineEdit();self.booking_search.setPlaceholderText('Бронь нөмірі немесе сақтау орны');self.booking_search.textChanged.connect(self.refresh_bookings)
        self.booking_state=QComboBox()
        for text,data in [('Барлығы','all'),('Белсенді','active'),('Аяқталған','completed')]:self.booking_state.addItem(text,data)
        self.booking_state.currentIndexChanged.connect(self.refresh_bookings)
        h.addWidget(self.booking_search,1);h.addWidget(self.booking_state);v.addLayout(h)
        scroll=QScrollArea();scroll.setWidgetResizable(True);body=QWidget()
        self.booking_layout=QVBoxLayout(body);self.booking_layout.setContentsMargins(0,0,0,0);self.booking_layout.setSpacing(14)
        scroll.setWidget(body);v.addWidget(scroll,1);return page

    def refresh_bookings(self):
        if not hasattr(self,'booking_layout'):return
        clear_layout(self.booking_layout)
        rows=self.store.bookings(self.booking_search.text(),self.booking_state.currentData()) if self.store.user else []
        if not rows:
            empty='Іздеуге сай бронь табылмады.' if self.booking_search.text() or self.booking_state.currentData()!='all' else 'Әзірге бронь жоқ. Картадан сақтау орнын таңдаңыз.'
            self.booking_layout.addWidget(label(empty,'muted'))
            self.booking_layout.addWidget(button('Картаға өту',lambda:self.show_page(0),'primary',180))
        for b in rows:
            card=QFrame();card.setObjectName('Panel');v=QVBoxLayout(card);v.setContentsMargins(24,20,24,20);v.setSpacing(14)
            h=QHBoxLayout();h.addWidget(label(f"{place_name(b['name'],self.language)} · {b['id']}",'heading'));h.addStretch()
            bill=settlement(b)
            expired=b['state']=='active' and datetime.now()>datetime.fromisoformat(b['ends'])
            h.addWidget(label('Мерзімі өтті' if expired else 'Белсенді' if b['state']=='active' else 'Аяқталған','muted'));v.addLayout(h)
            end=datetime.fromisoformat(b['ends']).strftime('%d.%m.%Y %H:%M')
            v.addWidget(label(self.t('{size} · №{slot} ұяшық · {hours} сағат · {total} · {end} дейін',size=b['size'],slot=b['slot'],hours=b['hours'],total=money(b['total']),end=end),'muted'))
            v.addWidget(label(self.bill_text(bill),'muted',True))
            actions=QHBoxLayout();bid=b['id']
            actions.addWidget(button('Толық мәлімет',lambda checked=False,k=bid:self.details(k)))
            if b['state']=='active':
                extended=self.store.db.execute('SELECT 1 FROM booking_extensions WHERE booking_id=?',(bid,)).fetchone()
                edit=button('Өзгерту',lambda checked=False,k=bid:self.edit_booking(k));edit.setEnabled(not expired and not extended);actions.addWidget(edit)
                add=button('Сағат қосу',lambda checked=False,k=bid:self.extend_booking(k));add.setEnabled(b['hours']<72);actions.addWidget(add)
                actions.addWidget(button('QR / PIN',lambda checked=False,k=bid:self.open_code(k),'primary'))
            else:actions.addWidget(button('Жою',lambda checked=False,k=bid:self.delete_booking(k)))
            actions.addStretch();v.addLayout(actions);self.booking_layout.addWidget(card)
        self.booking_layout.addStretch()
        translate_tree(self.booking_layout.parentWidget(),self.language)

    def details(self,bid):
        b=self.store.booking(bid)
        lines=[b['id'],f"{place_name(b['name'],self.language)} · №{b['slot']}"]
        values=[('Өлшемі',b['size']),('Мерзімі',self.t('{hours} сағат',hours=b['hours'])),('Бағасы',money(b['total'])),
                ('Басталуы',b['created'].replace('T',' ')),('Аяқталуы',b['ends'].replace('T',' ')),
                ('Күйі',self.t('Белсенді' if b['state']=='active' else 'Аяқталған'))]
        lines.extend(self.t(key)+': '+value for key,value in values)
        lines.append(self.bill_text(settlement(b)))
        if b['completed_at']:lines.append(self.t('Зат алынған уақыт')+': '+datetime.fromisoformat(b['completed_at']).strftime('%d.%m.%Y %H:%M:%S'))
        QMessageBox.information(self,self.t('Бронь мәліметі'),'\n'.join(lines))

    def edit_booking(self,bid):
        b=self.store.booking(bid);d=BookingDialog(self,b['location_id'],b['size'],b['hours'],bid)
        if d.exec()==QDialog.DialogCode.Accepted:self.refresh_bookings();self.refresh_codes()

    def extend_booking(self,bid):
        if not bid:return
        dialog=ExtensionDialog(self,bid)
        if dialog.exec()==QDialog.DialogCode.Accepted:
            self.refresh_bookings();self.refresh_codes();self.refresh_reminders()
            self.show_toast(self.t('Бронь {hours} сағатқа ұзартылды.',hours=dialog.result_quote['added_hours']))

    def delete_booking(self,bid):
        msg=QMessageBox(self);msg.setWindowTitle(self.t('Броньды жою'));msg.setText(self.t('Аяқталған броньды тізімнен жою керек пе?'))
        yes=msg.addButton(self.t('Жою'),QMessageBox.ButtonRole.AcceptRole);msg.addButton(self.t('Бас тарту'),QMessageBox.ButtonRole.RejectRole);msg.exec()
        if msg.clickedButton()==yes:self.store.delete(bid);self.refresh_bookings();self.refresh_codes()

    def build_codes(self):
        page=QWidget();v=QVBoxLayout(page);v.setContentsMargins(40,30,40,30);v.setSpacing(20)
        v.addWidget(label('QR / PIN','title'));v.addWidget(label('Затыңызды алу үшін белсенді бронь кодын пайдаланыңыз.','muted'))
        self.code_choice=QComboBox();self.code_choice.currentIndexChanged.connect(self.render_code);v.addWidget(self.code_choice)
        self.code_body=QWidget();self.code_layout=QVBoxLayout(self.code_body);self.code_layout.setContentsMargins(0,0,0,0)
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(self.code_body)
        v.addWidget(scroll,1);return page

    def open_code(self,bid):
        self.current_booking=bid;self.show_page(2)

    def refresh_codes(self):
        self.code_choice.blockSignals(True);self.code_choice.clear()
        for b in (self.store.bookings(state='active') if self.store.user else []):
            self.code_choice.addItem(f"{place_name(b['name'],self.language)} · {b['id']}",b['id'])
        idx=self.code_choice.findData(self.current_booking)
        if idx>=0:self.code_choice.setCurrentIndex(idx)
        self.code_choice.blockSignals(False);self.render_code()

    def render_code(self):
        if not hasattr(self,'code_layout'):return
        if hasattr(self,'code_input'):del self.code_input
        if hasattr(self,'code_bill'):del self.code_bill
        clear_layout(self.code_layout)
        bid=self.code_choice.currentData()
        if not bid:
            self.current_booking=None
            self.code_layout.addWidget(label('Белсенді бронь жоқ.','muted'))
            self.code_layout.addWidget(button('Сақтау орнын таңдау',lambda:self.show_page(0),'primary',260));self.code_layout.addStretch()
            translate_tree(self.code_body,self.language);return
        b=self.store.booking(bid);self.current_booking=bid
        card=QFrame();card.setObjectName('Panel');card.setMaximumWidth(600)
        v=QVBoxLayout(card);v.setContentsMargins(24,18,24,18);v.setSpacing(10)
        v.addWidget(label(self.t('{name} · №{slot} ұяшық',name=place_name(b['name'],self.language),slot=b['slot']),'heading'))
        matrix=qrcode.QRCode(box_size=6,border=4);matrix.add_data('jukoff://'+b['token']);matrix.make(fit=True)
        bits=matrix.get_matrix();unit=4;n=len(bits)*unit
        image=QImage(n,n,QImage.Format.Format_RGB32);image.fill(QColor('white'))
        from PySide6.QtGui import QPainter
        p=QPainter(image)
        for y,row in enumerate(bits):
            for x,dark in enumerate(row):
                if dark:p.fillRect(x*unit,y*unit,unit,unit,QColor('#06141B'))
        p.end();qr=label('');qr.setPixmap(QPixmap.fromImage(image));qr.setAlignment(Qt.AlignmentFlag.AlignCenter);v.addWidget(qr)
        pin=label('PIN: '+b['pin'],'title');pin.setAlignment(Qt.AlignmentFlag.AlignCenter);v.addWidget(pin)
        self.code_bill=label(self.bill_text(settlement(b)),'heading',True);v.addWidget(self.code_bill)
        v.addWidget(label(self.t('Кешігу минутпен есептеледі: {rate} ₸/сағ ÷ 60. Толмаған минут жоғары, жалпы ақы теңгеге дейін дөңгелектенеді.',rate=b['rate']),'muted',True))
        v.addWidget(label('Демо тексеру: кодты енгізіп, сақтауды аяқтаңыз.','muted',True))
        self.code_input=QLineEdit();self.code_input.setPlaceholderText('PIN немесе QR мәтіні');v.addWidget(self.code_input)
        self.code_error=label('','muted');v.addWidget(self.code_error)
        v.addWidget(button('Кодты тексеру және аяқтау',self.finish_storage,'primary'))
        self.code_layout.addWidget(card,0,Qt.AlignmentFlag.AlignHCenter);self.code_layout.addStretch()
        translate_tree(self.code_body,self.language)

    def finish_storage(self):
        try:bill=self.store.complete(self.current_booking,self.code_input.text().strip())
        except ValueError as e:self.code_error.setText(self.t(str(e)));return
        self.selected=bill['location_id']
        self.refresh_cards();self.refresh_bookings();self.refresh_codes()
        self.show_page(0)
        self.show_toast(self.t('№{slot} ұяшық босады.',slot=bill['slot'])+'\n'+self.bill_text(bill)+'\n'+self.t('Демо есеп. Банктен ақша алынбайды.'))

    def bill_text(self,bill):
        if bill['billing_policy']=='hour':
            return self.t('Бастапқы: {base} · Қосымша: {hours} сағ / {extra}\nЖалпы: {total}',base=money(bill['base_total']),hours=bill['overtime_hours'],extra=money(bill['overtime_fee']),total=money(bill['final_total']))
        return self.t('Бронь: {base} · Кешігу: {minutes} мин / {extra}\nЖалпы: {total}',base=money(bill['base_total']),minutes=bill['overtime_minutes'],extra=money(bill['overtime_fee']),total=money(bill['final_total']))

    def refresh_reminders(self,announce=True):
        rows=self.store.reminders() if self.store.user else []
        self.reminder.update_rows(rows)
        self.reminder.setVisible(bool(rows) and self.pages.currentIndex()!=2)
        if announce and hasattr(self,'desktop_notice'):self.desktop_notice.announce(rows)

    def tick_billing(self):
        if not self.store.user:return
        self.refresh_reminders()
        if hasattr(self,'code_bill') and self.current_booking:
            try:self.code_bill.setText(self.bill_text(self.store.bill(self.current_booking)))
            except ValueError:pass
        self.billing_ticks+=1
        if self.billing_ticks%30==0:
            if self.pages.currentIndex()==1:self.refresh_bookings()
            elif self.pages.currentIndex()==0:self.refresh_cards()

    def show_toast(self,text):
        if hasattr(self,'receipt_toast'):self.receipt_toast.hide();self.receipt_toast.deleteLater()
        self.receipt_toast=label(text,wrap=True);self.receipt_toast.setParent(self.root)
        self.receipt_toast.setStyleSheet('background:#5A3B8C;color:white;padding:16px;border-radius:14px;font-size:14px;')
        self.receipt_toast.setFixedWidth(min(620,self.root.width()-80));self.receipt_toast.adjustSize()
        self.receipt_toast.move((self.root.width()-self.receipt_toast.width())//2,90)
        self.receipt_toast.show();self.receipt_toast.raise_();QTimer.singleShot(9000,self.receipt_toast.hide)

    def show_page(self,index):
        self.pages.setCurrentIndex(index)
        for i,b in enumerate(self.nav):b.setChecked(i==index)
        if hasattr(self,'chat'):
            if index!=0:self.chat.hide()
            self.launcher.setVisible(bool(self.store.user) and index==0 and not self.chat.isVisible())
        if index==0:self.refresh_cards()
        elif index==1:self.refresh_bookings()
        elif index==2:self.refresh_codes()
        self.refresh_reminders()
        self.position_floating()
        QTimer.singleShot(0,self.position_floating)

    def toggle_theme(self):
        self.theme=NIGHT if self.theme==DAY else DAY
        self.settings.setValue('theme',self.theme.name);self.settings.sync();self.apply_theme()

    def apply_theme(self):
        self.setStyleSheet(stylesheet(self.theme))
        self.theme_button.setText(self.t('Күндізгі режим' if self.theme==NIGHT else 'Түнгі режим'))
        self.map.night=self.theme==NIGHT;self.map.update()
        logo=svg_icon('imgBrandMark')
        if self.theme==NIGHT:
            original=logo.pixmap(32,32)
            gray=QPixmap.fromImage(original.toImage().convertToFormat(QImage.Format.Format_Grayscale8))
            gray.setMask(original.mask());logo=QIcon(gray)
        self.brand.setIcon(logo)
        if hasattr(self,'auth'):self.auth.theme_button.setText(self.theme_button.text())

    def toggle_chat(self):
        if not self.store.user:return
        self.chat.setVisible(not self.chat.isVisible());self.launcher.setVisible(not self.chat.isVisible())
        self.position_floating()
        if self.chat.isVisible():self.chat.input.setFocus()

    def position_floating(self):
        if not hasattr(self,'chat'):return
        self.help_hint.setVisible(self.map.width()>=650)
        self.launcher.setFixedWidth(290 if self.map.width()>=650 else 68)
        corner=self.map.mapTo(self.root,QPoint(self.map.width(),self.map.height()))
        self.launcher.move(corner.x()-12-self.launcher.width(),corner.y()-73)
        height=min(640,self.root.height()-320)
        self.chat.setFixedHeight(height)
        self.chat.move(self.root.width()-440,self.root.height()-40-height)
        self.chat.raise_();self.launcher.raise_()

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'card_scroll'):
            self.list_panel.set_full_width(max(300,min(370,int(self.width()*.257))))
        self.position_floating()
        QTimer.singleShot(0,self.position_floating)

    def profile(self):
        if not self.store.user:return
        dialog=ProfileDialog(self);dialog.exec()
        if dialog.logout_requested:self.sign_out()

    def update_avatar(self):
        user=self.store.user
        self.avatar.setText(user['name'][0].upper() if user else 'А')

    def signed_in(self):
        self.store.require_user()
        self.current_booking=None;self.update_avatar()
        self.shell.setCurrentWidget(self.root)
        self.refresh_cards();self.refresh_bookings();self.refresh_codes();self.show_page(0)
        self.root.setFocus()
        self.refresh_reminders()

    def sign_out(self):
        self.chat.cancel(silent=True);self.chat.reset();self.chat.hide();self.launcher.hide()
        self.store.logout();self.current_booking=None
        self.reminder.hide()
        if hasattr(self,'code_input'):self.code_input.clear()
        self.booking_search.clear();self.booking_state.setCurrentIndex(0)
        self.reset_filters();self.refresh_bookings();self.refresh_codes();self.update_avatar()
        self.auth.set_mode(False);self.shell.setCurrentWidget(self.auth);self.auth.identity.setFocus()

    def closeEvent(self,event):
        self.billing_timer.stop()
        self.desktop_notice.close()
        self.chat.client.cancel();self.settings.sync();self.store.db.close();super().closeEvent(event)


def load_fonts(app):
    for f in (ASSETS/'fonts').glob('*.ttf'):QFontDatabase.addApplicationFont(str(f))
    font=QFont('Noto Sans');font.setPixelSize(14);app.setFont(font)
