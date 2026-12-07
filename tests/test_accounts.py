import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from jukoff.store import Store
from jukoff.accounts import password_hash, password_matches
from jukoff.app import JukOFFWindow, load_fonts
from jukoff.auth_ui import ProfileDialog
from jukoff.ai import AIConfig
from helpers import signed_in


class AccountTests(unittest.TestCase):
    def setUp(self): self.store=Store(':memory:')
    def tearDown(self): self.store.db.close()

    def test_registration_requires_explicit_login_and_normalizes_contacts(self):
        self.store.register('Арсен',' Arsen@Example.COM ','Strong-password-123')
        self.assertIsNone(self.store.user)
        self.assertEqual(self.store.login('arsen@example.com','Strong-password-123')['name'],'Арсен')
        self.store.logout()
        self.store.register('Жасұлан','8 (701) 123-45-67','Other-password-123','phone')
        self.assertIsNone(self.store.user)
        self.assertEqual(self.store.login('+7 701 123 45 67','Other-password-123','phone')['login'],'+77011234567')
        with self.assertRaises(ValueError): self.store.register('Other','+77011234567','Strong-password-123','phone')
        with self.assertRaises(ValueError): self.store.register('Other','ARSEN@example.com','Strong-password-123')

    def test_credentials_are_hashed_and_bad_inputs_do_not_create_accounts(self):
        first=password_hash('Same-password-123');second=password_hash('Same-password-123')
        self.assertNotEqual(first,second);self.assertTrue(password_matches('Same-password-123',first))
        self.assertFalse(password_matches('wrong',first));self.assertNotIn('Same-password',first)
        for login,password,kind in [('bad-email','long-password','email'),('123','long-password','phone'),('ok@ex.com','short','email')]:
            with self.assertRaises(ValueError):self.store.register('User',login,password,kind)
        self.assertEqual(self.store.db.execute('SELECT COUNT(*) FROM users').fetchone()[0],0)

    def test_login_throttle_expires_and_success_resets_failures(self):
        self.store.register('User','one@example.com','Correct-password')
        with patch('jukoff.accounts.time.time',return_value=100):
            for _ in range(5):
                with self.assertRaisesRegex(ValueError,'дұрыс емес'):self.store.login('one@example.com','wrong')
            with self.assertRaisesRegex(ValueError,'30 секунд'):self.store.login('one@example.com','Correct-password')
        with patch('jukoff.accounts.time.time',return_value=131):
            self.store.login('one@example.com','Correct-password')
        self.assertEqual(self.store.db.execute('SELECT COUNT(*) FROM login_attempts').fetchone()[0],0)

    def test_accounts_isolate_every_booking_operation_but_share_capacity(self):
        with self.assertRaises(ValueError):self.store.create(1,'M',3)
        with self.assertRaises(ValueError):self.store.bookings()
        signed_in(self.store,login='a@example.com');bid=self.store.create(1,'M',3)
        record=self.store.booking(bid)
        self.store.logout();signed_in(self.store,login='b@example.com')
        self.assertEqual(self.store.bookings(),[]);self.assertEqual(self.store.location(1)['free'],5)
        for action in (lambda:self.store.booking(bid),lambda:self.store.change(bid,4),
                       lambda:self.store.complete(bid,record['pin']),lambda:self.store.delete(bid),
                       lambda:self.store.claim_legacy_booking(bid,record['pin'])):
            with self.assertRaises(ValueError):action()
        self.store.login('a@example.com','Test-password-2026')
        self.store.complete(bid,record['pin']);self.store.delete(bid)
        self.assertEqual(self.store.bookings(),[])

    def test_password_update_and_reopened_database(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'db.sqlite3';a=Store(path);signed_in(a)
            a.update_name('Арсен');a.change_password('Test-password-2026','New-password-2026');a.db.close()
            b=Store(path)
            self.assertIsNone(b.user)
            with self.assertRaises(ValueError):b.login('tester@example.com','Test-password-2026')
            self.assertEqual(b.login('tester@example.com','New-password-2026')['name'],'Арсен');b.db.close()

    def test_legacy_migration_keeps_booking_and_requires_its_code(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'old.sqlite3'
            db=sqlite3.connect(path)
            db.execute('''CREATE TABLE bookings(id TEXT PRIMARY KEY,location_id INTEGER,size TEXT,hours INTEGER,
                total INTEGER,pin TEXT,token TEXT,state TEXT,created TEXT,ends TEXT,slot INTEGER)''')
            old=('JK-OLD123',1,'M',3,750,'314159','legacy-token','active','2026-11-10T12:00:00','2026-11-10T15:00:00',1)
            db.execute('INSERT INTO bookings VALUES(?,?,?,?,?,?,?,?,?,?,?)',old);db.commit();db.close()
            migrated=Store(path);signed_in(migrated)
            self.assertEqual(tuple(migrated.db.execute('SELECT * FROM bookings').fetchone())[:11],old)
            self.assertEqual(migrated.bookings(),[])
            with self.assertRaises(ValueError):migrated.claim_legacy_booking('JK-OLD123','wrong')
            migrated.claim_legacy_booking('JK-OLD123','314159')
            self.assertEqual(migrated.booking('JK-OLD123')['total'],750)
            self.assertEqual(migrated.db.execute('PRAGMA foreign_key_check').fetchall(),[]);migrated.db.close()


class AccountUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([]);load_fonts(cls.app)
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.w=JukOFFWindow(Path(self.tmp.name),AIConfig())
        self.w.show();self.app.processEvents()
    def tearDown(self):
        self.w.close();self.w.deleteLater();self.app.processEvents();self.tmp.cleanup()

    def test_register_toast_redirect_login_and_logout_clear_private_state(self):
        page=self.w.auth
        self.assertEqual(self.w.shell.currentWidget(),page);self.assertFalse(self.w.launcher.isVisible())
        page.set_mode(True);page.kind.setCurrentIndex(1)
        page.name.setText('Арсен');page.identity.setText('+77011234567')
        page.password.setText('User-password-123');page.confirm.setText('User-password-123');page.submit()
        self.app.processEvents()
        self.assertFalse(page.registering);self.assertIsNone(self.w.store.user)
        self.assertTrue(page.toast.isVisible());self.assertIn('Тіркелдіңіз',page.toast.text())
        self.assertEqual(page.identity.text(),'');self.assertEqual(page.password.text(),'')
        page.identity.setText('87011234567');page.password.setText('wrong');page.submit()
        self.assertEqual(self.w.shell.currentWidget(),page);self.assertTrue(page.error.text())
        page.password.setText('User-password-123');page.submit();self.app.processEvents()
        self.assertEqual(self.w.shell.currentWidget(),self.w.root)
        bid=self.w.store.create(1,'M',3);self.w.open_code(bid)
        self.w.chat.history=[{'user':'private','assistant':'private'}];self.w.sign_out();self.app.processEvents()
        self.assertIsNone(self.w.store.user);self.assertEqual(self.w.chat.history,[])
        self.assertEqual(self.w.code_choice.count(),0);self.assertIsNone(self.w.current_booking)
        self.w.language_combo.setCurrentIndex(1);self.app.processEvents() # No stale deleted code input.
        self.assertEqual(page.login_tab.text(),'Вход')

    def test_form_and_profile_fit_small_window_in_both_themes_and_three_languages(self):
        self.w.resize(1120,800)
        for language in ('kk','ru','en'):
            self.w.language_combo.setCurrentIndex(self.w.language_combo.findData(language))
            for registering in (False,True):
                self.w.auth.set_mode(registering);self.app.processEvents()
                self.assertTrue(self.w.auth.rect().contains(self.w.auth.card.geometry()),(language,registering,self.w.auth.card.geometry()))
                for control in (self.w.auth.submit_button,self.w.auth.login_tab,self.w.auth.register_tab,self.w.auth.theme_button):
                    self.assertGreaterEqual(control.width(),control.fontMetrics().horizontalAdvance(control.text())+18)
            self.w.toggle_theme()
        signed_in(self.w.store);self.w.signed_in();dialog=ProfileDialog(self.w);dialog.show();self.app.processEvents()
        self.assertLess(dialog.height(),740);dialog.close()
