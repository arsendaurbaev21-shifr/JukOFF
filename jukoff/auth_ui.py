"""Native login/register screens and account management."""
from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PySide6.QtWidgets import (QWidget, QFrame, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QComboBox, QCheckBox, QDialog, QLabel, QGraphicsOpacityEffect, QTabWidget)
from .widgets import label, button, Mascot
from .i18n import LANGUAGES, PROFILE, translate_tree


def secret_field(placeholder):
    field = QLineEdit()
    field.setPlaceholderText(placeholder)
    field.setAccessibleName(placeholder)
    field.setEchoMode(QLineEdit.EchoMode.Password)
    field.setMaxLength(128)
    return field


class AuthPage(QWidget):
    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        self.registering = False
        self.setObjectName('Root')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 24, 40, 28)
        layout.setSpacing(20)
        header = QHBoxLayout()
        header.addWidget(label('JukOFF', 'title'))
        header.addStretch()
        self.language = QComboBox()
        self.language.setAccessibleName('Тіл')
        for code, name in LANGUAGES.items(): self.language.addItem(name, code)
        self.language.setCurrentIndex(self.language.findData(owner.language))
        self.language.setFixedWidth(148)
        self.language.currentIndexChanged.connect(self.choose_language)
        header.addWidget(self.language)
        self.theme_button = button('', owner.toggle_theme, 'theme', 190)
        header.addWidget(self.theme_button)
        layout.addLayout(header)

        middle = QHBoxLayout(); middle.setSpacing(44)
        hero = QFrame(); hero.setObjectName('AuthHero')
        hero.setStyleSheet('QFrame#AuthHero{background:#2A1E4D;border-radius:28px;} '
                          'QFrame#AuthHero QLabel{color:#F1F7F7;}')
        intro = QVBoxLayout(hero); intro.setContentsMargins(38,40,38,40); intro.setSpacing(22)
        intro.addStretch()
        mascot = Mascot(86); mascot.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        mascot.setAccessibleName('JukAI'); mascot.setToolTip('JukAI')
        mascot.setCursor(Qt.CursorShape.ArrowCursor)
        intro.addWidget(mascot,0,Qt.AlignmentFlag.AlignLeft)
        headline = label('Затыңыз қауіпсіз.\nУақытыңыз өзіңізде.', 'title', True)
        headline.setStyleSheet('font-size:34px;font-weight:600;')
        intro.addWidget(headline)
        intro.addWidget(label('Астанада сақтау орнын табыңыз,\nбронь жасаңыз және еркін серуендеңіз.', None, True))
        intro.addSpacing(12)
        for number,text in (('01','Өзіңізге ыңғайлы орынды таңдаңыз'),
                            ('02','Броньдарыңыз бір аккаунтта'),
                            ('03','JukAI әр қадамда көмектеседі')):
            row=QHBoxLayout();row.setSpacing(10)
            badge=label(number);badge.setFixedWidth(24)
            row.addWidget(badge);row.addWidget(label(text,None,True),1);intro.addLayout(row)
        intro.addStretch()
        middle.addWidget(hero, 1)

        self.card = QFrame(); self.card.setObjectName('AuthForm'); self.card.setFixedWidth(460)
        form = QVBoxLayout(self.card); form.setContentsMargins(28,24,28,24); form.setSpacing(9)
        tabs = QHBoxLayout(); tabs.setSpacing(10)
        self.login_tab = button('Кіру', lambda: self.set_mode(False), 'nav')
        self.register_tab = button('Тіркелу', lambda: self.set_mode(True), 'nav')
        for tab in (self.login_tab, self.register_tab): tab.setCheckable(True); tabs.addWidget(tab)
        form.addLayout(tabs)
        self.heading = label('', 'title'); self.heading.setStyleSheet('font-size:24px;font-weight:600;'); form.addWidget(self.heading)
        self.subtitle = label('', 'muted', True); form.addWidget(self.subtitle)
        self.name = QLineEdit(); self.name.setPlaceholderText('Атыңызды енгізіңіз'); self.name.setMaxLength(60)
        self.name.setAccessibleName('Атыңыз')
        form.addWidget(self.name)
        self.kind = QComboBox()
        self.kind.addItem('Email', 'email'); self.kind.addItem('Телефон', 'phone')
        self.kind.setAccessibleName('Кіру тәсілі')
        self.kind.currentIndexChanged.connect(self.contact_changed)
        contact = QHBoxLayout(); contact.setSpacing(10); self.kind.setFixedWidth(110); contact.addWidget(self.kind)
        self.identity = QLineEdit(); self.identity.setMaxLength(254)
        contact.addWidget(self.identity, 1); form.addLayout(contact)
        self.password = secret_field('Құпиясөз'); form.addWidget(self.password)
        self.confirm = secret_field('Құпиясөзді қайталаңыз'); form.addWidget(self.confirm)
        self.password_hint = label('Құпиясөз: кемінде 8 таңба.', 'muted'); form.addWidget(self.password_hint)
        self.show_password = QCheckBox('Құпиясөзді көрсету')
        self.show_password.toggled.connect(self.toggle_password); form.addWidget(self.show_password)
        self.error = label('', 'muted', True); self.error.setMinimumHeight(32); form.addWidget(self.error)
        self.submit_button = button('', self.submit, 'primary')
        self.submit_button.setObjectName('AuthSubmit')
        self.submit_button.setStyleSheet('QPushButton{background:#5A3B8C;color:white;} QPushButton:hover{background:#6A4B9C;}')
        form.addWidget(self.submit_button)
        self.note = label('Аккаунтыңыз осы қосымшада сақталады.', 'muted', True); form.addWidget(self.note)
        middle.addWidget(self.card, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(middle, 1)
        layout.addWidget(label('JukOFF · Астана', 'muted'))
        self.password.returnPressed.connect(self.submit); self.confirm.returnPressed.connect(self.submit)

        self.toast = QLabel(self); self.toast.setWordWrap(True); self.toast.setFixedWidth(420)
        self.toast.setStyleSheet('background:#5A3B8C;color:white;border-radius:14px;padding:16px;font-weight:500;')
        self.toast_effect = QGraphicsOpacityEffect(self.toast); self.toast.setGraphicsEffect(self.toast_effect)
        self.toast_animation = QPropertyAnimation(self.toast_effect, b'opacity', self)
        self.toast_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.toast_animation.finished.connect(lambda: self.toast.hide() if self.toast_effect.opacity() <= 0 else None)
        self.toast_timer = QTimer(self); self.toast_timer.setSingleShot(True); self.toast_timer.timeout.connect(self.fade_toast)
        self.toast.hide()
        self.set_mode(False)

    def choose_language(self):
        self.owner.language_combo.setCurrentIndex(self.owner.language_combo.findData(self.language.currentData()))

    def retranslate(self):
        translate_tree(self, self.owner.language)
        self.language.blockSignals(True)
        self.language.setCurrentIndex(self.language.findData(self.owner.language)); self.language.blockSignals(False)
        self.heading.setText(self.owner.t('Аккаунт ашу' if self.registering else 'Қайта қош келдіңіз!'))
        self.subtitle.setText(self.owner.t('Телефон немесе email арқылы тіркеліңіз.' if self.registering else 'Аккаунтыңызға кіріп, жалғастырыңыз.'))
        self.submit_button.setText(self.owner.t('Аккаунт ашу' if self.registering else 'Жүйеге кіру'))
        self.theme_button.setText(self.owner.theme_button.text())
        self.contact_changed(clear=False)

    def contact_changed(self, *args, clear=True):
        if clear: self.identity.clear(); self.error.clear()
        phone = self.kind.currentData() == 'phone'
        self.identity.setPlaceholderText('+7 701 123 45 67' if phone else 'name@example.com')
        self.identity.setAccessibleName(self.owner.t('Телефон' if phone else 'Email'))

    def set_mode(self, registering):
        self.registering = registering
        self.login_tab.setChecked(not registering); self.register_tab.setChecked(registering)
        for widget in (self.name, self.confirm, self.password_hint): widget.setVisible(registering)
        self.name.clear(); self.identity.clear(); self.password.clear(); self.confirm.clear(); self.error.clear()
        self.show_password.setChecked(False)
        self.retranslate()
        (self.name if registering else self.identity).setFocus()

    def toggle_password(self, visible):
        mode = QLineEdit.EchoMode.Normal if visible else QLineEdit.EchoMode.Password
        self.password.setEchoMode(mode); self.confirm.setEchoMode(mode)

    def submit(self):
        if not self.submit_button.isEnabled(): return
        self.error.clear(); self.submit_button.setEnabled(False)
        try:
            if self.registering:
                if self.password.text() != self.confirm.text():
                    raise ValueError('Құпиясөздер сәйкес келмейді.')
                self.owner.store.register(self.name.text(), self.identity.text(), self.password.text(), self.kind.currentData())
                self.set_mode(False)
                self.show_toast(self.owner.t('Тіркелдіңіз! Енді аккаунтыңызға кіріңіз.'))
            else:
                self.owner.store.login(self.identity.text(), self.password.text(), self.kind.currentData())
                self.password.clear(); self.confirm.clear()
                self.owner.signed_in()
        except ValueError as error:
            self.error.setText(self.owner.t(str(error)))
        finally:
            self.submit_button.setEnabled(True)

    def show_toast(self, text):
        self.toast_timer.stop(); self.toast_animation.stop()
        self.toast.setText(text); self.toast.adjustSize(); self.position_toast()
        self.toast.show(); self.toast.raise_()
        self.toast_animation.setDuration(220); self.toast_animation.setStartValue(0.0); self.toast_animation.setEndValue(1.0)
        self.toast_animation.start(); self.toast_timer.start(4200)

    def fade_toast(self):
        self.toast_animation.stop(); self.toast_animation.setDuration(350)
        self.toast_animation.setStartValue(1.0); self.toast_animation.setEndValue(0.0); self.toast_animation.start()

    def position_toast(self):
        self.toast.move(max(20, self.width()-self.toast.width()-40), 88)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'toast'): self.position_toast()


class ProfileDialog(QDialog):
    def __init__(self, owner):
        super().__init__(owner)
        self.owner = owner; self.logout_requested = False
        self.setWindowTitle(owner.t('Профиль')); self.setMinimumWidth(520)
        self.setStyleSheet(owner.styleSheet())
        layout = QVBoxLayout(self); layout.setContentsMargins(28,24,28,24); layout.setSpacing(14)
        user = owner.store.user
        layout.addWidget(label('Жеке аккаунт', 'title'))
        contact = label(user['login'], 'muted'); contact.setTextFormat(Qt.TextFormat.PlainText); layout.addWidget(contact)
        tabs = QTabWidget(); layout.addWidget(tabs)
        def section(title):
            page = QWidget(); content = QVBoxLayout(page); content.setContentsMargins(16,20,16,20); content.setSpacing(14)
            tabs.addTab(page,owner.t(title)); return content
        account = section('Профиль')
        self.name = QLineEdit(user['name']); self.name.setMaxLength(60); self.name.setAccessibleName('Атыңыз')
        account.addWidget(self.name); account.addWidget(button('Атымды сақтау', self.save_name))
        about = label(PROFILE[owner.language], 'muted', True); about.setMaximumWidth(440); account.addWidget(about); account.addStretch()
        security = section('Құпиясөз')
        security.addWidget(label('Құпиясөзді өзгерту', 'heading'))
        self.old = secret_field('Қазіргі құпиясөз'); self.new = secret_field('Жаңа құпиясөз')
        self.repeat = secret_field('Құпиясөзді қайталаңыз')
        for field in (self.old,self.new,self.repeat): security.addWidget(field)
        security.addWidget(button('Құпиясөзді жаңарту', self.save_password)); security.addStretch()
        legacy = section('Ескі бронь')
        legacy.addWidget(label('Ескі броньды аккаунтқа қосу', 'heading'))
        legacy.addWidget(label('Бұрын жасалған броньды нөмірі және PIN коды арқылы қосыңыз.', 'muted', True))
        self.legacy_id = QLineEdit(); self.legacy_id.setPlaceholderText('Бронь нөмірі'); self.legacy_id.setMaxLength(32)
        self.legacy_code = secret_field('PIN немесе QR мәтіні'); self.legacy_code.setMaxLength(128)
        legacy.addWidget(self.legacy_id); legacy.addWidget(self.legacy_code)
        legacy.addWidget(button('Броньды қосу', self.claim)); legacy.addStretch()
        self.status = label('', 'muted', True); layout.addWidget(self.status)
        actions = QHBoxLayout()
        actions.addWidget(button('Аккаунттан шығу', self.sign_out)); actions.addWidget(button('Жабу', self.reject, 'primary'))
        layout.addLayout(actions)
        translate_tree(self, owner.language)

    def save_name(self):
        try:
            self.owner.store.update_name(self.name.text()); self.owner.update_avatar()
            self.status.setText(self.owner.t('Өзгерістер сақталды.'))
        except ValueError as error: self.status.setText(self.owner.t(str(error)))

    def save_password(self):
        try:
            if self.new.text() != self.repeat.text(): raise ValueError('Құпиясөздер сәйкес келмейді.')
            self.owner.store.change_password(self.old.text(), self.new.text())
            self.old.clear(); self.new.clear(); self.repeat.clear()
            self.status.setText(self.owner.t('Құпиясөз жаңартылды.'))
        except ValueError as error: self.status.setText(self.owner.t(str(error)))

    def claim(self):
        try:
            self.owner.store.claim_legacy_booking(self.legacy_id.text(), self.legacy_code.text())
            self.legacy_id.clear(); self.legacy_code.clear()
            self.owner.refresh_bookings(); self.owner.refresh_codes()
            self.status.setText(self.owner.t('Бронь аккаунтыңызға қосылды.'))
        except ValueError as error: self.status.setText(self.owner.t(str(error)))

    def sign_out(self):
        self.logout_requested = True; self.accept()
