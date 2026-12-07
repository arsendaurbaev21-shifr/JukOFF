"""Opt-in integration tests against disposable JukOFF_Test_* databases only.

JUKOFF_TEST_SQLSERVER=1 python -m unittest discover -s tests -p test_sqlserver.py -v
"""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import json
import sqlite3
import tempfile
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

from jukoff.store import Store
from jukoff.persistence import open_store
from jukoff.sqlserver import SqlServerStore, connect
from database.migrate_sqlserver import DEFAULT_CONFIG,run,create_schema,import_rows,upgrade,compare
from helpers import signed_in


@unittest.skipUnless(os.getenv('JUKOFF_TEST_SQLSERVER')=='1','Set JUKOFF_TEST_SQLSERVER=1 to run isolated SQL Server integration tests')
class SQLServerTests(unittest.TestCase):
    def setUp(self):
        self.name='JukOFF_Test_'+uuid.uuid4().hex
        self.config=DEFAULT_CONFIG|{'database':self.name}
        self.master=connect(DEFAULT_CONFIG|{'database':'master'})
        run(self.master,'CREATE DATABASE ['+self.name+']')
        self.source=Store(':memory:')
        signed_in(self.source)
        self.legacy=self.source.create(1,'M',2)
        db=connect(self.config)
        try:
            run(db,'BEGIN TRANSACTION');create_schema(db);import_rows(self.source.db,db)
            compare(self.source.db,db);upgrade(db);run(db,'COMMIT TRANSACTION')
        finally:db.close()
        self.store=SqlServerStore(self.config)
        self.store.login('tester@example.com','Test-password-2026')
        self.temp=tempfile.TemporaryDirectory()
        (Path(self.temp.name)/'database.json').write_text(json.dumps(self.config),encoding='utf-8')

    def tearDown(self):
        self.store.db.close();self.source.db.close();self.temp.cleanup()
        assert self.name.startswith('JukOFF_Test_') and len(self.name)==44
        run(self.master,'ALTER DATABASE ['+self.name+'] SET SINGLE_USER WITH ROLLBACK IMMEDIATE')
        run(self.master,'DROP DATABASE ['+self.name+']');self.master.close()

    def test_migration_preserves_every_value_and_old_password_and_codes(self):
        observer=connect(self.config)
        try:self.assertEqual(compare(self.source.db,observer)['bookings'],1)
        finally:observer.close()
        self.assertEqual(self.store.booking(self.legacy)['pin'],self.source.booking(self.legacy)['pin'])
        self.assertEqual(self.store.location(1)['free'],5)

    def test_registration_phone_email_duplicate_and_persistence(self):
        self.store.logout()
        uid=self.store.register('Жасұлан','8 (701) 123-45-67','Test-password-2026','phone')
        self.assertIsNone(self.store.user);self.assertGreater(uid,1)
        for value,kind in [('+77011234567','phone'),('TESTER@EXAMPLE.COM','email')]:
            with self.assertRaises(ValueError):self.store.register('Other',value,'Test-password-2026',kind)
        observer=connect(self.config)
        try:self.assertEqual(run(observer,'SELECT name,login_kind FROM users WHERE id=?',(uid,))[0],('Жасұлан','phone'))
        finally:observer.close()
        reopened=open_store(self.temp.name)
        try:
            self.assertEqual(reopened.backend,'sqlserver')
            self.assertEqual(reopened.login('+7 701 123 45 67','Test-password-2026','phone')['id'],uid)
            reopened.change_password('Test-password-2026','New-password-2026')
            reopened.logout();reopened.login('+77011234567','New-password-2026','phone')
            reopened.update_name('Жаңа аты');self.assertEqual(reopened.user['name'],'Жаңа аты')
        finally:reopened.db.close()

    def test_login_attempts_are_persistent_and_throttled(self):
        with patch('jukoff.accounts.time.time',return_value=100):
            for _ in range(5):
                with self.assertRaisesRegex(ValueError,'дұрыс емес'):self.store.login('tester@example.com','wrong')
            with self.assertRaisesRegex(ValueError,'30 секунд'):self.store.login('tester@example.com','Test-password-2026')
        with patch('jukoff.accounts.time.time',return_value=131):self.store.login('tester@example.com','Test-password-2026')
        self.assertEqual(self.store.db.execute('SELECT COUNT(*) FROM login_attempts').fetchone()[0],0)

    def test_booking_change_extend_remind_complete_and_delete_are_live(self):
        bid=self.store.create(2,'M',2);self.store.change(bid,3)
        self.store.extend(bid,1)
        b=self.store.booking(bid)
        self.assertEqual((b['hours'],b['total']),(4,1200))
        self.assertTrue(self.store.mark_reminded(bid,b['ends'],'expiring'))
        self.assertFalse(self.store.mark_reminded(bid,b['ends'],'expiring'))
        with self.assertRaises(ValueError):self.store.complete(bid,'wrong')
        self.assertEqual(self.store.location(2)['free'],3)
        observer=connect(self.config)
        try:
            self.assertEqual(run(observer,'SELECT hours,total FROM bookings WHERE id=?',(bid,))[0],(4,1200))
            self.assertEqual(run(observer,'SELECT COUNT(*) FROM booking_extensions WHERE booking_id=?',(bid,))[0][0],1)
        finally:observer.close()
        self.store.complete(bid,b['pin']);self.assertEqual(self.store.location(2)['free'],4)
        with self.assertRaises(sqlite3.IntegrityError),self.store.db:
            self.store.db.execute('UPDATE bookings SET final_total=0 WHERE id=?',(bid,))
        self.store.delete(bid)
        self.assertFalse(self.store.db.execute('SELECT 1 FROM booking_notifications WHERE booking_id=?',(bid,)).fetchone())

    def test_overtime_uses_minutes_and_fixed_historical_tariff(self):
        bid=self.store.create(2,'M',1)
        end=datetime.now()-timedelta(minutes=20)
        with self.store.db:self.store.db.execute('UPDATE bookings SET ends=? WHERE id=?',(end.isoformat(),bid))
        bill=self.store.bill(bid,at=end+timedelta(minutes=20))
        self.assertEqual(bill['overtime_fee'],100)
        self.store.extend(bid,1,at=end+timedelta(minutes=20))
        self.assertEqual(self.store.booking(bid)['accrued_overtime_seconds'],1200)

    def test_other_users_cannot_read_or_change_booking(self):
        signed_in(self.store,'other@example.test')
        self.assertEqual(self.store.bookings(),[])
        for action in (lambda:self.store.booking(self.legacy),lambda:self.store.change(self.legacy,3),
                       lambda:self.store.complete(self.legacy,'wrong'),lambda:self.store.delete(self.legacy)):
            with self.assertRaises(ValueError):action()

    def test_direct_sql_rejects_spoofed_tariff_and_rolls_back_transaction(self):
        with self.assertRaises(sqlite3.IntegrityError),self.store.db:
            self.store.db.execute('UPDATE bookings SET hourly_rate=1,total=hours WHERE id=?',(self.legacy,))
        self.assertEqual(self.store.booking(self.legacy)['rate'],250)
        with self.assertRaises(RuntimeError):
            with self.store.db:
                self.store.db.execute('UPDATE users SET name=? WHERE id=?',('Should rollback',1))
                raise RuntimeError('Simulated failure')
        self.assertEqual(self.store.user['name'],'Test User')

    def test_concurrent_booking_only_one_wins_same_compartment(self):
        barrier=Barrier(2)
        def reserve():
            s=SqlServerStore(self.config)
            try:
                s.login('tester@example.com','Test-password-2026');barrier.wait(timeout=20)
                try:return s.create(2,'S',1,slot=1)
                except ValueError:return None
            finally:s.db.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(reserve) for _ in range(2)];results=[f.result(timeout=30) for f in futures]
        self.assertEqual(sum(r is not None for r in results),1)
        self.assertEqual(self.store.location(2)['free'],3)

    def test_sql_failure_never_creates_or_writes_fallback_sqlite(self):
        config=self.config|{'database':'JukOFF_Missing_'+uuid.uuid4().hex}
        (Path(self.temp.name)/'database.json').write_text(json.dumps(config))
        with self.assertRaises(ValueError):open_store(self.temp.name)
        self.assertFalse((Path(self.temp.name)/'jukoff.sqlite3').exists())

    def test_native_register_login_booking_and_viewer_use_sqlserver(self):
        from PySide6.QtWidgets import QApplication
        from jukoff.app import JukOFFWindow,BookingDialog
        from jukoff.ai import AIConfig
        from database.viewer import DatabaseViewer
        app=QApplication.instance() or QApplication([])
        window=JukOFFWindow(Path(self.temp.name),AIConfig());viewer=None
        try:
            page=window.auth;page.set_mode(True);page.name.setText('Тест пайдаланушы')
            page.identity.setText('ui@example.test');page.password.setText('Test-password-2026');page.confirm.setText('Test-password-2026')
            page.submit();self.assertFalse(page.registering);self.assertIsNone(window.store.user)
            page.identity.setText('ui@example.test');page.password.setText('Test-password-2026');page.submit()
            self.assertEqual(window.shell.currentWidget(),window.root)
            dialog=BookingDialog(window,2,'M',2);dialog.save();self.assertIsNotNone(dialog.booking_id)
            observer=connect(self.config)
            try:self.assertEqual(run(observer,'SELECT COUNT(*) FROM bookings WHERE id=?',(dialog.booking_id,))[0][0],1)
            finally:observer.close()
            viewer=DatabaseViewer(Path(self.temp.name)/'jukoff.sqlite3');self.assertTrue(viewer.sqlserver)
            self.assertEqual(viewer.tables[3].rowCount(),2);self.assertIn('SQL Server',viewer.status.text())
        finally:
            if viewer:viewer.close()
            window.close();window.deleteLater();app.processEvents()


if __name__=='__main__':unittest.main()
