"""Native JukAI chat and connection settings; network calls never block Qt."""
from PySide6.QtCore import QTimer, Qt, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices
from PySide6.QtWidgets import (QDialog, QFrame, QGraphicsDropShadowEffect,
    QHBoxLayout, QVBoxLayout, QFormLayout, QLineEdit, QComboBox, QScrollArea, QWidget, QStyle)

from .ai import AIConfig, DEFAULT_MODEL, EXAMPLE, GeminiClient, resolve_intent, search_facts
from .widgets import label, button, Mascot
from .i18n import tr, translate_tree, place_name


def clear_messages(layout):
    while layout.count():
        item = layout.takeAt(0)
        if item.widget():
            item.widget().hide()
            item.widget().deleteLater()


class AISettingsDialog(QDialog):
    def __init__(self, owner):
        super().__init__(owner)
        self.owner = owner
        self.config = owner.ai_config
        self.setWindowTitle('JukAI · Gemini қосу')
        self.setMinimumWidth(540)
        self.setStyleSheet(owner.styleSheet())
        self.client = GeminiClient(self)
        self.client.succeeded.connect(self.connected)
        self.client.failed.connect(self.failed)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)
        layout.addWidget(label('JukAI-ды қосу', 'title'))
        layout.addWidget(label('Google Gemini сұрақтарға жауап беріп, сақтау орнын табуға көмектеседі.', 'muted', True))
        form = QFormLayout(); form.setSpacing(12)
        self.key = QLineEdit()
        self.key.setEchoMode(QLineEdit.EchoMode.Password)
        self.key.setPlaceholderText('Google AI Studio API кілті')
        self.key.setAccessibleName('Gemini API кілті')
        self.key.setMaxLength(4096)
        self.key.setText(self.config.key)
        self.model = QComboBox(); self.model.setEditable(True)
        self.model.addItems([DEFAULT_MODEL, 'gemini-3.8-flash', 'gemini-3.1-flash-lite'])
        self.model.setCurrentText(self.config.model)
        form.addRow('API кілті', self.key); form.addRow('Модель', self.model)
        layout.addLayout(form)
        layout.addWidget(label('Кілт осы Windows пайдаланушысына шифрланып сақталады. Жобаға және OneDrive-қа жазылмайды.', 'muted', True))
        layout.addWidget(label('Чат хабарламалары мен локер деректері Google Gemini-ге жіберіледі. Броньдардың QR/PIN кодтары жіберілмейді.', 'muted', True))
        layout.addWidget(button('Google AI Studio ашу', lambda: QDesktopServices.openUrl(QUrl('https://aistudio.google.com/api-keys'))))
        self.status = label(self.config.error or 'Қосылым қысқа сынақ сұранысымен тексеріледі.', 'muted', True)
        layout.addWidget(self.status)
        actions = QHBoxLayout()
        actions.addWidget(button('Бас тарту', self.reject))
        self.save_button = button('Тексеру және сақтау', self.verify, 'primary')
        actions.addWidget(self.save_button); layout.addLayout(actions)
        translate_tree(self,owner.language)

    def verify(self):
        if self.client.reply is not None:
            return
        self.pending_config = AIConfig(self.key.text().strip(), self.model.currentText().strip())
        try:
            self.pending_config.validate()
            self.status.setText(self.owner.t('Gemini-ге сынақ сұранысы жіберілуде…'))
            self.save_button.setEnabled(False); self.key.setEnabled(False); self.model.setEnabled(False)
            self.client.request(self.pending_config, EXAMPLE, self.owner.store.locations())
        except ValueError as error:
            self.failed(str(error))

    def connected(self, intent):
        try:
            if intent['intent'] != 'search' or intent['hours'] != 3 or intent['size'] != 'M':
                raise ValueError('Қосылым бар, бірақ сынақ сұранысы дұрыс түсінілмеді. Қайта тексеріңіз.')
            self.pending_config.save()
        except (OSError, ValueError) as error:
            self.failed(str(error) if isinstance(error, ValueError) else 'Кілтті жергілікті сақтау мүмкін болмады.')
            return
        self.config = self.pending_config
        self.owner.ai_config = self.config
        self.key.clear()
        self.accept()

    def failed(self, message):
        self.status.setText(self.owner.t(message))
        self.save_button.setEnabled(True); self.key.setEnabled(True); self.model.setEnabled(True)

    def done(self, result):
        self.client.cancel()
        self.key.clear()
        super().done(result)


class ChatPanel(QFrame):
    closed = Signal()

    def __init__(self, owner):
        super().__init__(owner.root)
        self.owner=owner
        self.suggestion=None; self.intent=None; self.history=[]
        self.last_text=''; self.busy=False; self.phase='chat'
        self.client=GeminiClient(self)
        self.client.succeeded.connect(self.received); self.client.failed.connect(self.failed)
        self.setObjectName('Chat'); self.setFixedWidth(400)
        shadow=QGraphicsDropShadowEffect(self); shadow.setBlurRadius(28)
        shadow.setOffset(0,6); shadow.setColor(QColor(30,30,45,35)); self.setGraphicsEffect(shadow)
        layout=QVBoxLayout(self); layout.setContentsMargins(16,16,16,16); layout.setSpacing(12)
        header=QHBoxLayout(); header.setSpacing(12)
        avatar=Mascot(38); avatar.setEnabled(False); header.addWidget(avatar)
        title=QVBoxLayout(); title.setSpacing(2); title.addWidget(label('JukAI','heading'))
        self.connection=label('','muted'); title.addWidget(self.connection); header.addLayout(title,1)
        close=button('×',self.closed.emit,'close',32); close.setAccessibleName('Чатты жабу'); header.addWidget(close)
        layout.addLayout(header)
        controls=QHBoxLayout(); controls.setSpacing(8)
        self.settings_btn=button('ЖИ баптауы',self.configure,'filter'); controls.addWidget(self.settings_btn)
        self.reset_btn=button('Жаңа чат',self.reset,'filter'); controls.addWidget(self.reset_btn)
        layout.addLayout(controls)
        self.scroll=QScrollArea(); self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body=QWidget(); self.messages=QVBoxLayout(body)
        self.messages.setContentsMargins(0,4,2,4); self.messages.setSpacing(14)
        self.messages.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll.setWidget(body); layout.addWidget(self.scroll,1)
        self.scroll.verticalScrollBar().rangeChanged.connect(lambda low,high:self.scroll.verticalScrollBar().setValue(high))
        self.cancel_btn=button('Сұранысты тоқтату',self.cancel); self.cancel_btn.hide(); layout.addWidget(self.cancel_btn)
        entry=QHBoxLayout(); entry.setSpacing(8)
        self.input=QLineEdit(); self.input.setPlaceholderText('JukAI-ға жазыңыз…'); self.input.setMaxLength(2000)
        self.input.setAccessibleName('JukAI хабарламасы'); self.input.returnPressed.connect(self.send)
        entry.addWidget(self.input,1)
        self.send_btn=button('',self.send,'primary',44)
        self.send_btn.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowUp))
        self.send_btn.setAccessibleName('Хабарламаны жіберу'); entry.addWidget(self.send_btn); layout.addLayout(entry)
        self.reset()

    def retranslate(self):
        translate_tree(self,self.owner.language)
        self.update_connection()
        if self.busy and hasattr(self,'answer'):
            self.answer.setText(self.owner.t('JukAI ойланып жатыр…'))

    def update_connection(self):
        source='Жауап күтілуде…' if self.busy else ('' if self.owner.ai_config.key else 'Қосылмаған')
        self.connection.setText(self.owner.t(source));self.connection.setVisible(bool(source))

    def reset(self):
        self.cancel(silent=True)
        self.intent=None; self.suggestion=None; self.history=[]; self.last_text=''; self.input.clear()
        clear_messages(self.messages); self.update_connection()
        self.messages.addWidget(label('Сәлем! Қалай көмектесе аламын?',None,True))
        self.messages.addWidget(button('Сұраныс үлгісін қолдану',lambda:self.input.setText(self.owner.t(EXAMPLE))))
        self.retranslate()

    def configure(self):
        dialog=AISettingsDialog(self.owner)
        if dialog.exec()==QDialog.DialogCode.Accepted:
            self.update_connection()

    def set_busy(self,busy):
        self.busy=busy
        self.input.setEnabled(not busy); self.send_btn.setEnabled(not busy)
        self.settings_btn.setEnabled(not busy); self.reset_btn.setEnabled(not busy)
        self.cancel_btn.setVisible(busy); self.update_connection()

    def scroll_down(self):
        QTimer.singleShot(0,lambda:self.scroll.verticalScrollBar().setValue(self.scroll.verticalScrollBar().maximum()))

    @staticmethod
    def chat_text(text,role=None):
        widget=label(text,role,True)
        widget.setProperty('conversationText',True)
        widget.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        return widget

    def send(self):
        text=self.input.text().strip()
        if text and not self.busy:self.respond(text)

    def respond(self,text):
        if self.busy or not text.strip():return
        if not self.owner.ai_config.key:
            self.configure(); return
        self.suggestion=None; self.phase='interpret'; self.last_text=text[:2000]
        bubble=QFrame(); bubble.setObjectName('Bubble'); content=QVBoxLayout(bubble)
        content.setContentsMargins(14,12,14,12); content.addWidget(self.chat_text(self.last_text))
        self.messages.addWidget(bubble)
        self.answer=self.chat_text(self.owner.t('JukAI ойланып жатыр…'))
        self.messages.addWidget(self.answer); self.set_busy(True); self.scroll_down()
        try:
            self.client.request(self.owner.ai_config,self.last_text,self.owner.store.locations(),self.intent,self.history,self.owner.language)
            self.input.clear()
        except ValueError as error:self.failed(str(error))

    def received(self,value):
        if self.phase=='explain':
            self.finish_reply(value['reply']); return
        if value['intent']=='chat':
            self.finish_reply(value['reply']); return
        self.intent=value
        self.suggestion,self.facts=search_facts(self.owner.store,value)
        self.phase='explain'
        try:
            self.client.explain(self.owner.ai_config,self.last_text,self.owner.store.locations(),self.history,value,self.facts)
        except ValueError as error:self.failed(str(error))

    def finish_reply(self,text):
        # Inventory may have changed during the second API request.
        if self.suggestion and self.intent:
            current,_=resolve_intent(self.owner.store,self.intent,self.owner.language)
            if not current or current['location']['id']!=self.suggestion['location']['id'] or current['location']['free']!=self.suggestion['location']['free'] or current['total']!=self.suggestion['total']:
                self.failed('Қолжетімділік өзгерді. Қайта іздеу жіберіңіз.'); return
            self.suggestion=current
        self.set_busy(False); self.answer.setText(text)
        if self.suggestion:self.render_suggestion(self.suggestion,self.intent)
        context=text
        if self.suggestion:
            context+='\nVerified application result: '+str({k:self.facts['tokens'][k] for k in ('place','size','hours','total')})
        self.history.append({'user':self.last_text,'assistant':context})
        self.history=self.history[-12:]
        self.scroll_down()

    def render_suggestion(self,result,intent):
        place=result['location']; language=self.owner.language
        card=QFrame(); card.setObjectName('Suggestion'); layout=QVBoxLayout(card)
        layout.setContentsMargins(16,16,16,16); layout.setSpacing(12)
        layout.addWidget(self.chat_text(tr('{name} · {size} ұяшығы',language,name=place_name(place['name'],language),size=result['size']),'heading'))
        layout.addWidget(self.chat_text(f"{result['hours']} × {place['rate']} ₸ = {result['total']:,} ₸".replace(',',' '),'heading'))
        layout.addWidget(self.chat_text(result['reason'],'muted'))
        # Each old card keeps its own criteria, never the latest message's criteria.
        review=button('Броньды қарау',lambda:self.review(result,intent),'primary'); layout.addWidget(review)
        self.messages.addWidget(card)
        self.messages.addWidget(label('Демо тариф. Бронь тек сіз растағаннан кейін жасалады.','muted',True))
        translate_tree(self,self.owner.language)

    def failed(self,message):
        self.set_busy(False); self.suggestion=None; self.input.setText(self.last_text)
        self.connection.setText(self.owner.t('Сұраныс орындалмады'));self.connection.show()
        if hasattr(self,'answer'):self.answer.setText(self.owner.t(message))
        self.scroll_down()

    def cancel(self,silent=False):
        was_busy=self.busy
        self.client.cancel(); self.set_busy(False)
        if was_busy and not silent:
            self.input.setText(self.last_text)
            self.answer.setText(self.owner.t('Сұраныс тоқтатылды. Қайта жазуға болады.'))

    def review(self,result=None,intent=None):
        result=result or self.suggestion; intent=intent or self.intent
        if not result or not intent:return
        try:current,message=resolve_intent(self.owner.store,intent,self.owner.language)
        except ValueError as error:
            self.failed(str(error)); return
        if not current or current['location']['id']!=result['location']['id'] or current['total']!=result['total']:
            self.messages.addWidget(self.chat_text(message or self.owner.t('Қолжетімділік өзгерді. Қайта іздеу жіберіңіз.')))
            self.scroll_down(); return
        self.owner.book(current['location']['id'],current['size'],current['hours'])
