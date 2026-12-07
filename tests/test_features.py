import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QDialog
from jukoff.ai import AIConfig, request_body, validated_explanation, search_facts
from jukoff.app import JukOFFWindow, BookingDialog, load_fonts
from jukoff.i18n import LANGUAGES, TRANSLATIONS
from jukoff.lockers import LockerDialog
from test_ai import FakeManager, intent
from helpers import signed_in


class FeatureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([]);load_fonts(cls.app)

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.w=JukOFFWindow(Path(self.tmp.name),AIConfig('test-key-with-no-network'))
        signed_in(self.w.store);self.w.signed_in()
        self.w.show();self.app.processEvents()

    def tearDown(self):
        self.w.close();self.w.deleteLater();self.app.processEvents();self.tmp.cleanup()

    def test_language_switch_preserves_data_drafts_filters_and_chat(self):
        bid=self.w.store.create(1,'M',3)
        self.w.search.setText('Keruen');self.w.refresh_cards()
        self.w.chat.history=[{'user':'Менің атым Арсен','assistant':'Сәлем, Арсен!'}]
        self.w.chat.input.setText('My next question')
        self.w.open_code(bid);self.w.code_input.setText('123')
        for language,nav in [('ru','Мои брони'),('en','My bookings'),('kk','Броньдарым')]:
            self.w.language_combo.setCurrentIndex(self.w.language_combo.findData(language));self.app.processEvents()
            self.assertEqual(self.w.nav[1].text(),nav)
            self.assertEqual(self.w.search.text(),'Keruen')
            self.assertEqual(self.w.cards[0].location['id'],2)
            self.assertEqual(self.w.code_input.text(),'123')
            self.assertEqual(self.w.chat.input.text(),'My next question')
            self.assertEqual(len(self.w.chat.history),1)
            self.assertEqual(self.w.store.booking(bid)['total'],750)
        self.w.language_combo.setCurrentIndex(2)
        self.assertEqual(self.w.settings.value('language'),'en')
        second=JukOFFWindow(Path(self.tmp.name),AIConfig())
        self.assertEqual(second.language,'en');self.assertEqual(second.nav[0].text(),'Map');second.close()

    def test_conversation_appends_and_sends_context_and_latest_language(self):
        chat=self.w.chat
        replies=[('Сәлем','Сәлем! Қалың қалай?','kk'),('How are you?','I’m here to help. How is your day going?','en')]
        count=chat.messages.count()
        for question,answer,lang in replies:
            manager=FakeManager(intent(intent='chat',reply=answer,language=lang))
            chat.client.manager=manager;chat.respond(question);manager.reply.finished.emit();self.app.processEvents()
            self.assertEqual(chat.answer.text(),answer)
            self.assertGreater(chat.messages.count(),count);count=chat.messages.count()
        body=json.loads(manager.body)
        self.assertEqual([v['role'] for v in body['contents']],['user','model','user'])
        self.assertEqual(body['contents'][0]['parts'][0]['text'],'Сәлем')
        self.assertIn('LATEST user message',body['systemInstruction']['parts'][0]['text'])
        self.w.language_combo.setCurrentIndex(1)
        self.assertEqual(chat.answer.text(),replies[-1][1])
        self.assertEqual(len(chat.history),2)
        chat.reset();self.assertEqual(chat.history,[]);self.assertIsNone(chat.intent)

    def test_request_history_is_bounded_and_failure_does_not_enter_memory(self):
        history=[{'user':str(i),'assistant':'answer'} for i in range(30)]
        body=request_body('latest',self.w.store.locations(),history=history,language='en')
        self.assertEqual(len(body['contents']),25)
        self.assertEqual(body['contents'][0]['parts'][0]['text'],'18')
        chat=self.w.chat;manager=FakeManager(intent(),429);chat.client.manager=manager
        chat.respond('test');manager.reply.finished.emit();self.app.processEvents()
        self.assertEqual(chat.history,[]);self.assertEqual(chat.input.text(),'test')

    def test_ai_cannot_supply_prices_or_unsupported_fact_tokens(self):
        result,facts=search_facts(self.w.store,intent())
        self.assertEqual(validated_explanation({'reply':'[[place]]: [[total]].'},facts['tokens'])['reply'],'Бәйтерек: 750 ₸.')
        for text in ['Total: 1 ₸.','[[fake_place]] is available.','[[total]] and 50 extra.']:
            with self.assertRaises(ValueError):validated_explanation({'reply':text},facts['tokens'])
        self.assertEqual(self.w.store.bookings(),[])

    def test_red_marker_opens_preview_and_selected_slot_requires_confirmation(self):
        self.w.store.create(1,'M',3,slot=2)
        d=LockerDialog(self.w,1)
        self.assertFalse(d.slots[2].isEnabled());self.assertTrue(d.slots[4].isEnabled())
        d.choose(4);d.confirm();self.assertEqual(d.result(),QDialog.DialogCode.Accepted)
        self.assertEqual(len(self.w.store.bookings()),1)
        booking=BookingDialog(self.w,1,'M',3,slot=d.selected_slot);booking.save()
        self.assertEqual(self.w.store.booking(booking.booking_id)['slot'],4)
        # An old preview cannot book a slot acquired by a different confirmation.
        stale=BookingDialog(self.w,1,'M',3,slot=4);stale.save()
        self.assertIsNone(stale.booking_id);self.assertTrue(stale.error.text())
        with patch.object(LockerDialog,'exec',return_value=QDialog.DialogCode.Rejected) as opened:
            self.w.map.pin_buttons[3].click();self.assertTrue(opened.called);self.assertEqual(self.w.selected,3)
        self.assertEqual(len(self.w.store.bookings()),2)

    def test_controls_fit_minimum_window_in_all_languages(self):
        self.w.resize(1120,800)
        for language in LANGUAGES:
            self.w.language_combo.setCurrentIndex(self.w.language_combo.findData(language));self.app.processEvents()
            self.assertEqual(self.w.width(),1120)
            self.assertGreaterEqual(self.w.map.width(),440)
            for b in [*self.w.nav,self.w.theme_button,self.w.cards[0].select,self.w.chat.settings_btn,self.w.chat.reset_btn]:
                self.assertGreaterEqual(b.width(),b.fontMetrics().horizontalAdvance(b.text())+18,(language,b.text(),b.width()))
            d=BookingDialog(self.w,1,'M',3,slot=1);d.show();self.app.processEvents()
            for b in d.findChildren(QPushButton):
                self.assertGreaterEqual(b.width(),b.fontMetrics().horizontalAdvance(b.text())+18)
            d.close()


if __name__=='__main__':unittest.main()
