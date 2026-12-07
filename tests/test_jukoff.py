import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import tempfile
import unittest
from pathlib import Path
from PySide6.QtWidgets import QApplication, QPushButton
from jukoff.store import Store
from jukoff.app import JukOFFWindow, BookingDialog, load_fonts
from jukoff.theme import DAY, NIGHT
from helpers import signed_in


class BookingTests(unittest.TestCase):
    def setUp(self):
        self.store=Store(':memory:')
        signed_in(self.store)

    def tearDown(self):
        self.store.db.close()

    def test_booking_price_code_and_capacity_lifecycle(self):
        bid=self.store.create(1,'M',3)
        self.assertEqual(self.store.booking(bid)['total'],750)
        self.assertEqual(self.store.location(1)['free'],5)
        with self.assertRaises(ValueError):self.store.complete(bid,'wrong')
        with self.assertRaises(ValueError):self.store.delete(bid)
        b=self.store.booking(bid);self.store.complete(bid,'jukoff://'+b['token'])
        self.assertEqual(self.store.location(1)['free'],6)
        with self.assertRaises(ValueError):self.store.complete(bid,b['pin'])
        self.store.delete(bid);self.assertEqual(self.store.bookings(),[])

    def test_inventory_cannot_be_overbooked(self):
        ids=[self.store.create(2,s['size'],3,slot=s['number']) for s in self.store.slots(2)]
        self.assertEqual(len({self.store.booking(i)['slot'] for i in ids}),4)
        with self.assertRaises(ValueError):self.store.create(2,'M',3)
        self.assertFalse(any(p['id']==2 for p in self.store.locations(available=True)))

    def test_recommendation_respects_budget_area_and_never_books(self):
        r=self.store.recommend('Рюкзак, Бәйтерек маңы, 3 сағат, 1000 теңгеге дейін')
        self.assertEqual((r['location']['id'],r['hours'],r['size'],r['total']),(1,3,'M',750))
        self.assertIsNone(self.store.recommend('Бәйтерек маңы, 3 сағат, 500 теңге'))
        self.assertEqual(self.store.bookings(),[])

    def test_edit_and_search(self):
        bid=self.store.create(3,'L',2);self.store.change(bid,4)
        self.assertEqual(self.store.booking(bid)['total'],1400)
        self.assertEqual(len(self.store.bookings('Нұржол','active')),1)
        for hours in [0,73,-1,1.5,True]:
            with self.assertRaises(ValueError):self.store.change(bid,hours)

    def test_sqlite_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'bookings.sqlite3';a=Store(p);signed_in(a);bid=a.create(1,'S',2);a.db.close()
            b=Store(p);b.login('tester@example.com','Test-password-2026');self.assertEqual(b.booking(bid)['total'],400);b.db.close()


class DesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([]);cls.app.setStyle('Fusion');load_fonts(cls.app)

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.w=JukOFFWindow(Path(self.temp.name))
        signed_in(self.w.store);self.w.signed_in();self.w.show();self.app.processEvents()

    def tearDown(self):
        self.w.close();self.w.deleteLater();self.app.processEvents();self.temp.cleanup()

    def test_native_navigation_theme_and_chat_state(self):
        self.w.toggle_chat();self.w.chat.input.setText('Менің сұрағым')
        self.w.toggle_theme();self.assertEqual(self.w.theme,NIGHT)
        self.assertTrue(self.w.chat.isVisible());self.assertEqual(self.w.chat.input.text(),'Менің сұрағым')
        self.w.toggle_theme();self.assertEqual(self.w.theme,DAY)
        self.w.show_page(1);self.assertFalse(self.w.chat.isVisible());self.assertEqual(self.w.pages.currentIndex(),1)
        self.w.show_page(0);self.assertTrue(self.w.launcher.isVisible())
        self.assertFalse(any('WebEngine' in type(c).__name__ for c in self.w.findChildren(object)))

    def test_dialog_requires_confirmation_and_codes_render(self):
        d=BookingDialog(self.w,1,'M',3)
        self.assertEqual(len(self.w.store.bookings()),0)
        self.assertEqual(d.total.text(),'750 ₸')
        d.save();self.assertEqual(len(self.w.store.bookings()),1)
        self.w.open_code(d.booking_id);self.app.processEvents()
        self.assertEqual(self.w.code_choice.currentData(),d.booking_id)
        self.w.show_page(1);self.w.booking_search.setText('no-such-booking');self.app.processEvents()
        self.assertEqual(self.w.store.bookings('no-such-booking'),[])

    def test_search_filters_and_small_window(self):
        self.w.search.setText('Керуен');self.w.refresh_cards();self.app.processEvents()
        self.assertEqual(len(self.w.cards),1)
        self.w.day_filter.setChecked(True);self.w.refresh_cards();self.assertEqual(len(self.w.cards),0)
        self.w.reset_filters();self.assertEqual(len(self.w.cards),18)
        self.w.resize(1120,800);self.app.processEvents()
        self.assertGreaterEqual(self.w.map.width(),440)
        self.w.toggle_chat();self.app.processEvents()
        self.assertTrue(self.w.root.rect().contains(self.w.chat.geometry()))
        for b in [self.w.theme_button,*self.w.nav,self.w.cards[0].select]:
            self.assertGreater(b.width(),b.fontMetrics().horizontalAdvance(b.text())+12)


if __name__=='__main__':unittest.main()
