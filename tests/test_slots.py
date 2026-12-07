import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from PySide6.QtCore import Qt, QPointF
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton
from jukoff.app import JukOFFWindow, BookingDialog, load_fonts
from jukoff.ai import AIConfig, resolve_intent
from jukoff.lockers import LockerDialog
from jukoff.store import Store
from jukoff.theme import DAY, NIGHT
from helpers import signed_in
from test_ai import intent


class CompartmentTests(unittest.TestCase):
    def setUp(self):
        self.store=Store(':memory:');signed_in(self.store)

    def tearDown(self):
        self.store.db.close()

    def test_size_price_and_capacity_are_fixed_per_compartment(self):
        rows=self.store.slots(1)
        self.assertEqual([(s['size'],s['height_cm'],s['rate']) for s in rows[:3]],
                         [('S',25,200),('M',50,250),('L',75,400)])
        for size in ('S','M','L'):
            bid=self.store.create(1,size,3)
            booking=self.store.booking(bid);slot=self.store.slot(1,booking['slot'])
            self.assertEqual(slot['size'],size)
            self.assertEqual(booking['total'],slot['rate']*3)
        with self.assertRaises(ValueError):self.store.create(1,'S',3,slot=6)
        with self.assertRaises(ValueError):self.store.price(1,3,'S',slot=6)
        self.store.create(1,'M',1)
        with self.assertRaises(ValueError):self.store.create(1,'M',1)
        self.assertIsNone(resolve_intent(self.store,intent())[0])
        self.assertEqual(self.store.location(1)['free'],2)
        self.assertEqual(self.store.locations(size='M')[0]['free'],0)

    def test_database_rejects_size_or_tariff_spoofing(self):
        bid=self.store.create(1,'S',3,slot=1)
        for sql,params in [
            ('UPDATE bookings SET size=? WHERE id=?',('L',bid)),
            ('UPDATE bookings SET total=? WHERE id=?',(1,bid)),
            ('UPDATE bookings SET slot=? WHERE id=?',(3,bid)),
            ('''INSERT INTO bookings(id,location_id,size,hours,total,pin,token,state,created,ends,slot,user_id,hourly_rate)
               SELECT 'JK-FAKE',location_id,size,hours,total,pin,'fake-token',state,created,ends,3,user_id,hourly_rate
               FROM bookings WHERE id=?''',(bid,)),
        ]:
            with self.assertRaises(sqlite3.IntegrityError), self.store.db:
                self.store.db.execute(sql,params)
        self.assertEqual(len(self.store.bookings()),1)
        self.assertEqual(self.store.booking(bid)['total'],600)

    def test_two_connections_cannot_reserve_the_same_compartment(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'db.sqlite3';first=Store(path);signed_in(first)
            second=Store(path);second.login('tester@example.com','Test-password-2026')
            self.assertTrue(second.slot(1,3)['free'])
            first.create(1,'L',2,slot=3)
            with self.assertRaises(ValueError):second.create(1,'L',2,slot=3)
            self.assertEqual(second.locations(size='L')[0]['free'],1)
            first.db.close();second.db.close()

    def test_migration_preserves_historical_size_tariff_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'old.sqlite3';db=sqlite3.connect(path)
            db.execute('''CREATE TABLE bookings(id TEXT PRIMARY KEY,location_id INTEGER,size TEXT,hours INTEGER,
                total INTEGER,pin TEXT,token TEXT,state TEXT,created TEXT,ends TEXT,slot INTEGER)''')
            now=datetime.now()
            old=('JK-OLD',1,'L',3,750,'314159','old-token','active',now.isoformat(),
                 (now+timedelta(hours=3)).isoformat(),1)
            db.execute('INSERT INTO bookings VALUES(?,?,?,?,?,?,?,?,?,?,?)',old);db.commit();db.close()
            store=Store(path);signed_in(store);store.claim_legacy_booking('JK-OLD','314159')
            self.assertEqual(tuple(store.db.execute('SELECT * FROM bookings').fetchone())[:11],old)
            self.assertEqual(store.slot(1,1)['size'],'L')
            self.assertEqual(store.booking('JK-OLD')['rate'],250)
            with store.db:store.db.execute('UPDATE locker_slots SET rate=900 WHERE location_id=1 AND number=1')
            store.change('JK-OLD',4);self.assertEqual(store.booking('JK-OLD')['total'],1000)
            inventory=store.slots(1);store.db.close()
            reopened=Store(path)
            self.assertEqual(reopened.slots(1),inventory)
            self.assertEqual(reopened.db.execute('PRAGMA user_version').fetchone()[0],6)
            self.assertEqual(reopened.db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
            reopened.db.close()


class CompartmentUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([]);cls.app.setStyle('Fusion');load_fonts(cls.app)

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.w=JukOFFWindow(Path(self.tmp.name),AIConfig())
        signed_in(self.w.store);self.w.signed_in();self.w.resize(1120,800);self.w.show();self.app.processEvents()

    def tearDown(self):
        self.w.close();self.w.deleteLater();self.app.processEvents();self.tmp.cleanup()

    def test_exact_slot_locks_size_and_automatic_selection_uses_matching_inventory(self):
        fixed=BookingDialog(self.w,1,'S',3,slot=3)
        self.assertEqual(fixed.size.currentIndex(),2);self.assertFalse(fixed.size.isEnabled())
        self.assertFalse(fixed.slot_choice.isEnabled());self.assertEqual(fixed.total.text(),'1 200 ₸')
        fixed.size.setCurrentIndex(0);fixed.save() # Even a forced UI change cannot lower the tariff.
        self.assertIsNone(fixed.booking_id);self.assertTrue(fixed.error.text());fixed.close()
        automatic=BookingDialog(self.w,1,'M',3)
        self.assertEqual(automatic.slot_choice.count(),2)
        automatic.size.setCurrentIndex(0);self.assertEqual(automatic.total.text(),'600 ₸')
        self.assertEqual(self.w.store.slot(1,automatic.slot)['size'],'S')
        for _ in range(2):self.w.store.create(1,'M',3)
        automatic.size.setCurrentIndex(1)
        self.assertFalse(automatic.confirm.isEnabled());self.assertEqual(automatic.slot_choice.count(),0)
        automatic.save();self.assertIsNone(automatic.booking_id);automatic.close()

    def test_door_height_ratios_and_click_selection(self):
        d=LockerDialog(self.w,1);d.show();self.app.processEvents()
        rects=d.illustration.door_rects()
        self.assertAlmostEqual(rects[2].height()+4,2*(rects[1].height()+4))
        self.assertAlmostEqual(rects[3].height()+4,3*(rects[1].height()+4))
        scale=min(d.illustration.width()/600,d.illustration.height()/310)
        offset=QPointF((d.illustration.width()-600*scale)/2,(d.illustration.height()-310*scale)/2)
        QTest.mouseClick(d.illustration,Qt.MouseButton.LeftButton,pos=(rects[3].center()*scale+offset).toPoint())
        self.assertEqual(d.selected_slot,3);self.assertIn('400',d.selection.text());self.assertIn('75',d.selection.text())
        d.close()

    def test_home_counts_all_sizes_and_updates_after_booking_and_completion(self):
        bid=self.w.store.create(1,'M',3)
        self.w.refresh_cards();self.app.processEvents()
        card=next(c for c in self.w.cards if c.location['id']==1)
        self.assertEqual(card.location['free'],5)
        self.assertEqual(card.location['free_by_size'],{'S':2,'M':1,'L':2})
        self.assertIn('5 / 6',card.availability.text())
        self.assertIn('5 / 6',self.w.map.pin_buttons[1].accessibleName())
        self.w.store.complete(bid,self.w.store.booking(bid)['pin'])
        self.w.show_page(0);self.app.processEvents()
        self.assertEqual(self.w.cards[0].location['free'],6)
        for slot in self.w.store.slots(2):self.w.store.create(2,slot['size'],3,slot['number'])
        self.w.refresh_cards();self.app.processEvents()
        full=next(c for c in self.w.cards if c.location['id']==2)
        self.assertIn('0 / 4',full.availability.text());self.assertFalse(full.select.isEnabled())
        self.w.free_filter.setChecked(True);self.w.refresh_cards()
        self.assertNotIn(2,self.w.map.visible_ids)

    def test_name_search_filters_map_and_cards_without_hidden_size_filter(self):
        from PySide6.QtWidgets import QComboBox,QFrame
        self.assertEqual(self.w.findChild(QFrame,'Search').findChildren(QComboBox),[])
        self.w.search.setText('Keruen');self.app.processEvents()
        self.assertEqual(self.w.map.visible_ids,{2})
        self.assertEqual(self.w.cards[0].location['free'],4)
        self.w.search.clear();self.app.processEvents()
        self.assertEqual(self.w.map.visible_ids,set(range(1,19)))
        self.assertEqual(len(self.w.cards),18)

    def test_chat_has_no_provider_labels_or_stale_setup_notice(self):
        from PySide6.QtWidgets import QLabel
        for key in ('','test-key-without-network'):
            self.w.ai_config.key=key;self.w.chat.reset()
            for language in ('kk','ru','en'):
                self.w.language_combo.setCurrentIndex(self.w.language_combo.findData(language))
                text=' '.join(w.text() for w in self.w.chat.findChildren(QLabel) if not w.isHidden())
                self.assertNotIn('Gemini',text)
                self.assertEqual(self.w.chat.connection.isHidden(),bool(key))
        self.w.toggle_chat();self.app.processEvents()
        self.w.toggle_chat();self.app.processEvents()
        from PySide6.QtCore import QPoint
        self.assertTrue(self.w.launcher.isVisible())
        footer_top=self.w.map.mapTo(self.w.root,QPoint(0,self.w.map.height()-78)).y()
        self.assertGreaterEqual(self.w.launcher.y(),footer_top)
        self.assertTrue(self.w.root.rect().contains(self.w.launcher.geometry()))

    def test_three_language_layout_and_both_themes(self):
        for language in ('kk','ru','en'):
            self.w.language_combo.setCurrentIndex(self.w.language_combo.findData(language))
            for theme in (DAY,NIGHT):
                self.w.theme=theme;self.w.apply_theme()
                for dialog in (LockerDialog(self.w,1),BookingDialog(self.w,1,'L',3,slot=3)):
                    if isinstance(dialog,LockerDialog):dialog.choose(3)
                    dialog.show();self.app.processEvents()
                    self.assertLessEqual(dialog.height(),750,(language,theme.name,dialog.height()))
                    for control in dialog.findChildren(QPushButton):
                        self.assertGreaterEqual(control.width(),control.fontMetrics().horizontalAdvance(control.text())+18)
                        self.assertTrue(dialog.rect().contains(control.geometry()))
                    dialog.close()


if __name__=='__main__':unittest.main()
