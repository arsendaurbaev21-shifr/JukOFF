import json
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtNetwork import QNetworkReply
from PySide6.QtTest import QSignalSpy
from PySide6.QtWidgets import QApplication

from jukoff.ai import (AIConfig, DEFAULT_MODEL, EXAMPLE, GeminiClient,
    parse_response, request_body, resolve_intent, validate_intent, validated_explanation, search_facts)
from jukoff.app import JukOFFWindow, load_fonts
from jukoff.store import Store
from helpers import signed_in


def intent(**changes):
    return dict(intent='search', size='M', hours=3, budget=1000,
                area_status='known', location_ids=[1], all_day=False, sort='nearest',reply='',language='kk') | changes


def response(value):
    return {'candidates': [{'finishReason': 'STOP', 'content': {
        'parts': [{'text': json.dumps(value, ensure_ascii=False)}]}}]}


class GroundingTests(unittest.TestCase):
    def setUp(self):
        self.store = Store(':memory:'); signed_in(self.store)
    def tearDown(self): self.store.db.close()

    def test_price_budget_availability_and_confirmation_boundary(self):
        result, _ = resolve_intent(self.store, intent())
        self.assertEqual(result['total'], 750)
        self.assertEqual(self.store.bookings(), [])
        self.assertIsNone(resolve_intent(self.store, intent(budget=500))[0])
        for _ in range(2): self.store.create(1, 'M', 3)
        self.assertIsNone(resolve_intent(self.store, intent())[0])
        self.assertEqual(len(self.store.bookings()), 2)
        self.assertEqual(self.store.location(1)['free'],4) # Other sizes cannot substitute for M.

    def test_unknown_place_and_missing_information_never_fabricated(self):
        self.assertIsNone(resolve_intent(self.store, intent(area_status='unknown', location_ids=[]))[0])
        result, message = resolve_intent(self.store, intent(hours=None, size=None))
        self.assertIsNone(result); self.assertIn('Нақтылайық', message)
        result, _ = resolve_intent(self.store, intent(area_status='any', location_ids=[], sort='cheapest'))
        self.assertEqual(result['location']['id'], 3)
        self.assertEqual(result['total'], 600)

    def test_malformed_or_injected_model_output_is_rejected(self):
        bad_values = [intent(location_ids=[999]), intent(hours=True), intent(hours=1.5),
                      intent(location_ids=[True]), intent(total=1), intent(command='book'),
                      intent(area_status='any'), intent(all_day='true'), intent(size='XL')]
        for value in bad_values:
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_intent(value, self.store.locations())
        for value in [intent(hours=0), intent(hours=73), intent(budget=-100)]:
            with self.assertRaises(ValueError): resolve_intent(self.store, value)
        with self.assertRaises(ValueError): parse_response({'candidates': []}, self.store.locations())
        with self.assertRaises(ValueError): parse_response({'candidates': [None]}, self.store.locations())
        data = response(intent()); data['candidates'][0]['finishReason'] = 'MAX_TOKENS'
        with self.assertRaises(ValueError): parse_response(data, self.store.locations())

    def test_outbound_context_contains_no_booking_secrets_or_price_authority(self):
        bid = self.store.create(1, 'M', 3); booking = self.store.booking(bid)
        payload = request_body('Енді екі сағат', self.store.locations(), intent())
        encoded = json.dumps(payload)
        for secret in [bid, booking['pin'], booking['token']]: self.assertNotIn(secret, encoded)
        user = json.loads(payload['systemInstruction']['parts'][0]['text'].split('Application context: ')[1])
        self.assertEqual(user['previous_request']['budget'], 1000)
        self.assertEqual(set(user['catalog'][0]), {'id', 'name','district'})

    @unittest.skipUnless(os.name == 'nt', 'Windows DPAPI')
    def test_key_is_encrypted_and_roundtrips_without_project_storage(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {}, clear=True):
            path = Path(folder) / 'ai.json'
            config = AIConfig('test-only-secret-123456789', DEFAULT_MODEL)
            config.save(path)
            self.assertNotIn(config.key, path.read_text())
            self.assertEqual(AIConfig.load(path).key, config.key)
            self.assertNotIn(config.key, repr(config))
            path.write_text('broken')
            self.assertEqual(AIConfig.load(path).key, '')


class FakeReply(QObject):
    finished = Signal()
    def __init__(self, data, status=200):
        super().__init__(); self.data = data; self.status = status; self.aborted = False
    def attribute(self, _): return self.status
    def readAll(self): return json.dumps(self.data).encode()
    def error(self): return QNetworkReply.NetworkError.NoError
    def abort(self): self.aborted = True


class FakeManager:
    def __init__(self, value, status=200):
        self.values=[value,{'reply':'Осы нұсқа сәйкес келеді: [[place]], жалпы [[total]].'}];self.status=status;self.reply=None
    def post(self, request, body):
        self.request, self.body = request, bytes(body)
        self.reply=FakeReply(response(self.values.pop(0)),self.status)
        return self.reply


class AsyncChatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([]); load_fonts(cls.app)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.window = JukOFFWindow(Path(self.temp.name), AIConfig('test-key-not-for-network'))
        signed_in(self.window.store);self.window.signed_in()
        self.window.show(); self.window.toggle_chat(); self.app.processEvents()

    def tearDown(self):
        self.window.close(); self.window.deleteLater(); self.app.processEvents(); self.temp.cleanup()

    def test_async_reply_keeps_ui_responsive_and_does_not_book(self):
        chat = self.window.chat
        manager = FakeManager(intent()); chat.client.manager = manager
        chat.respond(EXAMPLE)
        self.assertTrue(chat.busy)
        self.assertFalse(chat.send_btn.isEnabled())
        self.window.toggle_theme(); self.app.processEvents()
        self.assertTrue(chat.busy)
        self.assertNotIn('test-key', manager.request.url().toString())
        self.assertEqual(manager.request.rawHeader('x-goog-api-key').data(), b'test-key-not-for-network')
        manager.reply.finished.emit(); self.app.processEvents()
        self.assertTrue(chat.busy)
        manager.reply.finished.emit(); self.app.processEvents()
        self.assertFalse(chat.busy)
        self.assertEqual(chat.suggestion['total'], 750)
        self.assertEqual(self.window.store.bookings(), [])
        self.assertEqual(chat.intent['budget'], 1000)

    def test_timeout_cancellation_and_rate_limit_do_not_fake_success(self):
        chat = self.window.chat
        manager = FakeManager(intent()); chat.client.manager = manager
        chat.respond(EXAMPLE); chat.client._timeout(); self.app.processEvents()
        self.assertTrue(manager.reply.aborted); self.assertFalse(chat.busy)
        self.assertIsNone(chat.suggestion)
        self.assertIn('уақыты', chat.answer.text())
        manager = FakeManager(intent(), 429); chat.client.manager = manager
        chat.respond(EXAMPLE); manager.reply.finished.emit(); self.app.processEvents()
        self.assertIn('лимит', chat.answer.text()); self.assertIsNone(chat.suggestion)
        manager = FakeManager(intent()); chat.client.manager = manager
        chat.respond(EXAMPLE); self.window.close()
        self.assertTrue(manager.reply.aborted)

    def test_live_inventory_recheck_before_showing_and_booking(self):
        chat = self.window.chat; manager = FakeManager(intent()); chat.client.manager = manager
        chat.respond(EXAMPLE)
        for _ in range(2): self.window.store.create(1, 'M', 3)
        manager.values=[{'reply':'Осы шарттарға сай бос ұяшық табылмады. Бюджетті немесе орынды өзгертейік пе?'}]
        manager.reply.finished.emit(); self.app.processEvents()
        manager.reply.finished.emit(); self.app.processEvents()
        self.assertIsNone(chat.suggestion)
        self.assertIn('табылмады', chat.answer.text())


if __name__ == '__main__': unittest.main()
