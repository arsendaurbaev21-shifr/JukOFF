import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import tempfile,unittest,sqlite3
from datetime import datetime,timedelta
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QObject,Signal
from PySide6.QtGui import QPixmap,QColor
import json,time
from jukoff.store import Store
from jukoff.billing import settlement
from jukoff.map_view import MapView
from jukoff.geography import CITY,DISTRICTS,contains
from jukoff.app import JukOFFWindow,load_fonts
from jukoff.ai import AIConfig
from helpers import signed_in

class BillingTests(unittest.TestCase):
    def setUp(self):
        self.s=Store(':memory:');signed_in(self.s)
        self.bid=self.s.create(2,'M',3);self.b=self.s.booking(self.bid)
    def tearDown(self):self.s.db.close()
    def test_started_minute_boundaries_and_no_early_refund(self):
        end=datetime.fromisoformat(self.b['ends'])
        for seconds,minutes in [(-3600,0),(0,0),(.001,1),(60,1),(60.001,2),(1200,20),(3600,60),(3600.001,61),(4200,70),(86401,1441)]:
            with self.subTest(seconds=seconds):
                bill=settlement(self.b,end+timedelta(seconds=seconds))
                self.assertEqual(bill['overtime_minutes'],minutes)
                self.assertEqual(bill['final_total'],900+minutes*5)
    def overdue(self):
        end=datetime.now()-timedelta(minutes=20)+timedelta(seconds=1)
        self.s.db.execute('UPDATE bookings SET created=?,ends=? WHERE id=?',((end-timedelta(hours=3)).isoformat(),end.isoformat(),self.bid));self.s.db.commit()
    def test_overdue_stays_occupied_wrong_pin_cannot_release_edit_cannot_erase_fee(self):
        self.overdue();self.assertEqual(self.s.location(2)['free'],3)
        with self.assertRaises(ValueError):self.s.change(self.bid,4)
        with self.assertRaises(ValueError):self.s.complete(self.bid,'wrong')
        self.assertEqual(self.s.booking(self.bid)['state'],'active');self.assertIsNone(self.s.booking(self.bid)['final_total'])
        bill=self.s.complete(self.bid,self.b['pin'])
        self.assertEqual((bill['overtime_hours'],bill['overtime_fee'],bill['final_total']),(1,100,1000))
        self.assertEqual(self.s.location(2)['free'],4)
        self.assertEqual(self.s.bill(self.bid,datetime.now()+timedelta(days=10))['final_total'],1000)
        with self.assertRaises(ValueError):self.s.complete(self.bid,self.b['pin'])
        with self.assertRaises(sqlite3.IntegrityError):
            self.s.db.execute('UPDATE bookings SET final_total=0 WHERE id=?',(self.bid,))
        self.s.db.rollback()
    def test_receipt_survives_reopen_and_legacy_completed_has_no_invented_time(self):
        self.overdue();self.s.complete(self.bid,self.b['pin'])
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'db.sqlite3';target=sqlite3.connect(path);self.s.db.backup(target);target.close()
            reopened=Store(path);reopened.login('tester@example.com','Test-password-2026')
            self.assertEqual(reopened.bill(self.bid)['final_total'],1000)
            self.assertIsNotNone(reopened.bill(self.bid)['completed_at']);reopened.db.close()
    def test_other_account_cannot_collect(self):
        signed_in(self.s,'other@example.com')
        with self.assertRaises(ValueError):self.s.complete(self.bid,self.b['pin'])
        self.assertEqual(self.s.location(2)['free'],3)

class MapAndReceiptUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([]);cls.app.setStyle('Fusion');load_fonts(cls.app)
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.w=JukOFFWindow(Path(self.tmp.name),AIConfig());signed_in(self.w.store);self.w.signed_in();self.w.show();self.app.processEvents()
    def tearDown(self):self.w.close();self.w.deleteLater();self.app.processEvents();self.tmp.cleanup()
    def test_real_geographic_points_inside_six_districts_and_filters(self):
        self.assertEqual(len(DISTRICTS),6);self.assertEqual(len(self.w.store.locations()),18)
        for row in self.w.store.locations():
            self.assertTrue(row['demo']);self.assertTrue(contains(DISTRICTS[row['district']],row['longitude'],row['latitude']))
        for district in DISTRICTS:
            self.w.district_combo.setCurrentIndex(self.w.district_combo.findData(district));self.app.processEvents()
            self.assertEqual(len(self.w.cards),len(self.w.store.locations(district=district)));self.assertGreater(len(self.w.cards),0);self.assertEqual(self.w.map.district,district)
            self.assertTrue(all(c.location['district']==district for c in self.w.cards))
        self.w.reset_filters();self.assertEqual(len(self.w.cards),18)
        from PySide6.QtTest import QSignalSpy
        spy=QSignalSpy(self.w.list_panel.settled);self.w.toggle_map_width();self.assertTrue(spy.wait(5000));self.app.processEvents();self.assertTrue(self.w.card_scroll.isHidden())
        spy=QSignalSpy(self.w.list_panel.settled);self.w.toggle_map_width();self.assertTrue(spy.wait(5000));self.app.processEvents();self.assertFalse(self.w.card_scroll.isHidden())
    def test_3d_geometry_rotation_zoom_and_landmarks(self):
        m=self.w.map
        self.assertEqual(len(m.places),18)
        self.assertIn('sphere',{p['kind'] for p in m.places.values()})
        self.assertIn('baiterek',{p['kind'] for p in m.places.values()})
        self.assertGreater(max(v[2] for f in m.scene.faces for v in f[0]),200)
        base=m.project(730,690,0);top=m.project(730,690,150)
        self.assertLess(top.y(),base.y())
        before=m.project(900,600,50);m.rotate(.3);after=m.project(900,600,50)
        self.assertNotEqual(before,after)
        z=m.zoom;m.zoom_by(1.25);self.assertGreater(m.zoom,z)
        m.focus_location(18);self.assertEqual(m.center.x(),m.places[18]['x'])
        self.assertFalse(any('WebEngine' in type(c).__name__ for c in m.findChildren(object)))
    def test_confirmation_updates_counts_before_notice_and_preserves_pin_during_tick(self):
        bid=self.w.store.create(2,'M',3);b=self.w.store.booking(bid)
        end=datetime.now()-timedelta(minutes=20)+timedelta(seconds=1)
        self.w.store.db.execute('UPDATE bookings SET ends=? WHERE id=?',(end.isoformat(),bid));self.w.store.db.commit()
        self.w.open_code(bid);self.w.code_input.setText(b['pin']);self.w.tick_billing()
        self.assertEqual(self.w.code_input.text(),b['pin']);self.assertIn('1 000',self.w.code_bill.text())
        self.w.finish_storage();self.app.processEvents()
        self.assertEqual(self.w.pages.currentIndex(),0)
        self.assertEqual(next(c for c in self.w.cards if c.location['id']==2).location['free'],4)
        self.assertIn('4 / 4',self.w.map.pin_buttons[2].accessibleName())
        self.assertIn('босады',self.w.receipt_toast.text());self.assertIn('1 000',self.w.receipt_toast.text())
        self.assertFalse(self.w.store.bookings(state='active'))


if __name__=='__main__':unittest.main()
