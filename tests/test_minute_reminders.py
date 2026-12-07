import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import unittest,tempfile,sqlite3
from pathlib import Path
from datetime import datetime,timedelta
from unittest.mock import patch
from PySide6.QtWidgets import QApplication,QPushButton
from jukoff.store import Store
from jukoff.billing import settlement
from jukoff.app import JukOFFWindow,load_fonts
from jukoff.reminders import ExtensionDialog
from jukoff.ai import AIConfig
from jukoff.theme import DAY,NIGHT
from helpers import signed_in

class MinuteExtensionTests(unittest.TestCase):
    def setUp(self):
        self.s=Store(':memory:');signed_in(self.s);self.bid=self.s.create(2,'M',3);self.b=self.s.booking(self.bid);self.end=datetime.fromisoformat(self.b['ends'])
    def tearDown(self):self.s.db.close()
    def test_fractional_minute_rate_rounded_only_on_total(self):
        b=self.b|{'rate':250}
        self.assertEqual(settlement(b,self.end+timedelta(minutes=20))['overtime_fee'],83)
        self.assertEqual(settlement(b,self.end+timedelta(minutes=60))['overtime_fee'],250)
    def test_extension_before_end_adds_hours_to_deadline_and_preserves_occupancy(self):
        self.s.extend(self.bid,2,at=self.end-timedelta(minutes=5));b=self.s.booking(self.bid)
        self.assertEqual(datetime.fromisoformat(b['ends']),self.end+timedelta(hours=2));self.assertEqual(b['total'],1500)
        self.assertEqual(self.s.location(2)['free'],3)
        self.assertEqual(self.s.bill(self.bid,at=self.end+timedelta(hours=1))['overtime_fee'],0)
        with self.assertRaises(ValueError):self.s.change(self.bid,2)
    def test_extension_after_expiry_never_erases_accrued_minutes(self):
        at=self.end+timedelta(minutes=20);self.s.extend(self.bid,1,at=at);b=self.s.booking(self.bid)
        self.assertEqual(datetime.fromisoformat(b['ends']),at+timedelta(hours=1));self.assertEqual(b['accrued_overtime_seconds'],1200)
        self.assertEqual(self.s.bill(self.bid,at=at+timedelta(minutes=10))['final_total'],1300)
        late=at+timedelta(hours=1,minutes=10);self.assertEqual(self.s.bill(self.bid,at=late)['overtime_fee'],150)
        self.s.extend(self.bid,1,at=late);self.assertEqual(self.s.bill(self.bid,at=late)['overtime_minutes'],30)
        self.assertEqual(self.s.db.execute('SELECT count(*) FROM booking_extensions').fetchone()[0],2)
        with patch('jukoff.store.datetime') as clock:
            clock.now.return_value=late;receipt=self.s.complete(self.bid,self.b['pin'])
        self.assertEqual(receipt['final_total'],1650);self.assertEqual(self.s.location(2)['free'],4)
    def test_limit_owner_and_completed_guards(self):
        with self.assertRaises(ValueError):self.s.extend(self.bid,70)
        with self.assertRaises(ValueError):self.s.extend(self.bid,True)
        self.s.register('Other','other@example.test','Test-password-2026','email');self.s.login('other@example.test','Test-password-2026')
        with self.assertRaises(ValueError):self.s.extend(self.bid,1)
        self.s.login('tester@example.com','Test-password-2026');self.s.complete(self.bid,self.b['pin'])
        with self.assertRaises(ValueError):self.s.extend(self.bid,1)
    def test_reminders_threshold_deduplication_deadline_and_account_scope(self):
        self.assertEqual(self.s.reminders(at=self.end-timedelta(seconds=601)),[])
        r=self.s.reminders(at=self.end-timedelta(seconds=600))[0];self.assertEqual(r['notice_kind'],'expiring');self.assertFalse(r['announced'])
        self.assertTrue(self.s.mark_reminded(self.bid,self.b['ends'],'expiring'))
        self.assertFalse(self.s.mark_reminded(self.bid,self.b['ends'],'expiring'))
        self.assertTrue(self.s.reminders(at=self.end-timedelta(seconds=300))[0]['announced'])
        expired=self.s.reminders(at=self.end)[0];self.assertEqual(expired['notice_kind'],'expired');self.assertFalse(expired['announced'])
        self.s.extend(self.bid,1,at=self.end);self.assertEqual(self.s.reminders(at=self.end),[])
        self.assertFalse(self.s.mark_reminded(self.bid,self.b['ends'],'expired'))
        self.assertFalse(self.s.reminders(at=self.end+timedelta(minutes=55))[0]['announced'])
        signed_in(self.s,'other@example.test');self.assertEqual(self.s.reminders(at=self.end+timedelta(days=1)),[])
    def test_completed_hourly_receipt_is_preserved_and_announcements_survive_restart(self):
        self.s.db.execute("UPDATE bookings SET billing_policy='hour' WHERE id=?",(self.bid,));self.s.db.commit()
        with patch('jukoff.store.datetime') as clock:
            clock.now.return_value=self.end+timedelta(minutes=20);self.s.complete(self.bid,self.b['pin'])
        self.assertEqual(self.s.bill(self.bid)['final_total'],1200)
        bid2=self.s.create(1,'S',1);b2=self.s.booking(bid2);self.s.mark_reminded(bid2,b2['ends'],'expiring')
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'db.sqlite3';target=sqlite3.connect(p);self.s.db.backup(target);target.close()
            reopened=Store(p);reopened.login('tester@example.com','Test-password-2026')
            self.assertEqual(reopened.bill(self.bid)['final_total'],1200);self.assertEqual(reopened.bill(self.bid)['billing_policy'],'hour')
            self.assertTrue(reopened.reminders(at=datetime.fromisoformat(b2['ends'])-timedelta(minutes=2))[0]['announced']);reopened.db.close()

class ReminderUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([]);cls.app.setStyle('Fusion');load_fonts(cls.app)
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.w=JukOFFWindow(Path(self.tmp.name),AIConfig());signed_in(self.w.store);self.w.signed_in();self.w.resize(1120,800);self.w.show()
        self.bid=self.w.store.create(1,'M',1);self.w.store.db.execute('UPDATE bookings SET ends=? WHERE id=?',((datetime.now()+timedelta(minutes=8)).isoformat(),self.bid));self.w.store.db.commit()
        self.w.refresh_reminders();self.app.processEvents()
    def tearDown(self):self.w.close();self.w.deleteLater();self.app.processEvents();self.tmp.cleanup()
    def test_reminder_actions_require_confirmation_and_extension_clears_panel(self):
        self.assertTrue(self.w.reminder.isVisible());self.assertEqual(self.w.reminder.selected,self.bid)
        self.w.reminder.finish.click();self.app.processEvents()
        self.assertEqual(self.w.current_booking,self.bid);self.assertEqual(self.w.pages.currentIndex(),2)
        self.assertEqual(self.w.store.booking(self.bid)['state'],'active');self.assertFalse(self.w.reminder.isVisible())
        self.w.show_page(0);d=ExtensionDialog(self.w,self.bid);d.hours.setValue(2);d.save()
        self.assertEqual(self.w.store.booking(self.bid)['hours'],3);self.w.refresh_reminders();self.assertFalse(self.w.reminder.isVisible())
    def test_banner_and_dialog_fit_both_themes_three_languages(self):
        for lang in ('kk','ru','en'):
            self.w.language_combo.setCurrentIndex(self.w.language_combo.findData(lang))
            for theme in (DAY,NIGHT):
                self.w.theme=theme;self.w.apply_theme();self.w.refresh_reminders(announce=False);self.app.processEvents()
                self.assertLess(self.w.reminder.height(),160)
                for b in (self.w.reminder.extend,self.w.reminder.finish):self.assertGreaterEqual(b.width(),b.fontMetrics().horizontalAdvance(b.text())+16)
                d=ExtensionDialog(self.w,self.bid);d.show();self.app.processEvents()
                self.assertLess(d.height(),700)
                for b in d.findChildren(QPushButton):self.assertGreaterEqual(b.width(),b.fontMetrics().horizontalAdvance(b.text())+16)
                d.close()
    def test_two_bookings_are_selectable_and_notifications_are_not_repeated(self):
        other=self.w.store.create(2,'M',1);self.w.store.db.execute('UPDATE bookings SET ends=? WHERE id=?',((datetime.now()-timedelta(minutes=2)).isoformat(),other));self.w.store.db.commit()
        self.w.refresh_reminders();self.app.processEvents();self.assertEqual(self.w.reminder.choice.count(),2)
        self.w.reminder.choice.setCurrentIndex(self.w.reminder.choice.findData(other));self.assertEqual(self.w.reminder.selected,other)
        self.assertIn('аяқталды',self.w.reminder.title.text());self.w.tick_billing()
        self.assertEqual(self.w.store.db.execute('SELECT count(*) FROM booking_notifications').fetchone()[0],2)
        self.w.sign_out();self.assertFalse(self.w.reminder.isVisible())

if __name__=='__main__':unittest.main()
