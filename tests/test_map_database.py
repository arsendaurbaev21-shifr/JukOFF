import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import sqlite3,tempfile,unittest
from pathlib import Path
from PySide6.QtCore import QPoint,Qt
from PySide6.QtTest import QTest,QSignalSpy
from PySide6.QtWidgets import QApplication
from jukoff.store import Store
from jukoff.app import JukOFFWindow,load_fonts
from jukoff.ai import AIConfig
from jukoff.theme import DAY,NIGHT
from database.manage import connect_readonly,overview,backup,export_schema
from database.viewer import DatabaseViewer,REPORTS
from helpers import signed_in

class DatabaseToolsTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'jukoff.sqlite3';self.store=Store(self.path);signed_in(self.store)
    def tearDown(self):self.store.db.close();self.tmp.cleanup()
    def test_actual_inventory_and_bookings_survive_reopen_and_inspector_is_readonly(self):
        bid=self.store.create(1,'M',2);b=self.store.booking(bid)
        db=connect_readonly(self.path);info=overview(db)
        self.assertEqual(info['tables']['bookings'],1);self.assertEqual(info['integrity'],'ok');self.assertEqual(info['foreign_key_errors'],0)
        row=next(r for r in db.execute(REPORTS[1][2]) if r[0]==1);self.assertEqual(row[4],5)
        with self.assertRaises(sqlite3.OperationalError):db.execute('DELETE FROM bookings')
        db.close();self.store.complete(bid,b['pin'])
        db=connect_readonly(self.path);row=next(r for r in db.execute(REPORTS[1][2]) if r[0]==1);self.assertEqual(row[4],6)
        self.assertEqual(db.execute('SELECT state FROM bookings').fetchone()[0],'completed');db.close()
    def test_schema_rebuilds_an_empty_database_without_copying_private_records(self):
        folder=Path(self.tmp.name)/'schema';export_schema(self.store.db,folder);sql=(folder/'schema.sql').read_text(encoding='utf-8')
        self.assertNotIn('tester@example.com',sql);self.assertNotIn('INSERT INTO users',sql)
        empty=Path(self.tmp.name)/'empty.sqlite3';db=sqlite3.connect(empty);db.executescript(sql)
        self.assertEqual(db.execute('SELECT count(*) FROM users').fetchone()[0],0);db.close()
        reopened=Store(empty);signed_in(reopened,'new@example.test');bid=reopened.create(1,'M',1)
        self.assertEqual(reopened.booking(bid)['total'],250);reopened.db.close()
    def test_consistent_backup_preserves_records_and_never_overwrites(self):
        self.store.create(2,'L',2);target=Path(self.tmp.name)/'saved.sqlite3';backup(self.path,target)
        copy=connect_readonly(target)
        for table in ('users','locations','locker_slots','bookings'):
            self.assertEqual(copy.execute('SELECT * FROM '+table).fetchall(),[tuple(r) for r in self.store.db.execute('SELECT * FROM '+table)])
        copy.close()
        with self.assertRaises(FileExistsError):backup(self.path,target)

class MapAndDatabaseUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([]);cls.app.setStyle('Fusion');load_fonts(cls.app)
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.w=JukOFFWindow(Path(self.tmp.name),AIConfig());signed_in(self.w.store);self.w.signed_in();self.w.resize(1120,800);self.w.show();self.app.processEvents()
    def tearDown(self):self.w.close();self.w.deleteLater();self.app.processEvents();self.tmp.cleanup()
    def finish_slide(self):
        spy=QSignalSpy(self.w.list_panel.settled);self.assertTrue(spy.wait(5000));self.app.processEvents()
    def test_sidebar_slides_and_map_takes_its_space_without_losing_selection(self):
        w=self.w;before=w.map.width();x=w.map.mapTo(w.root,QPoint()).x();selected=w.selected
        w.toggle_map_width();w.list_panel.animation.setCurrentTime(130);self.app.processEvents()
        self.assertGreater(w.list_panel.width(),0);self.assertLess(w.list_panel.width(),w.list_panel.full_width+w.list_panel.gap)
        self.finish_slide()
        self.assertTrue(w.card_scroll.isHidden());self.assertGreater(w.map.width(),before+250)
        self.assertLess(w.map.mapTo(w.root,QPoint()).x(),x);self.assertEqual(w.selected,selected)
        w.toggle_map_width();w.list_panel.animation.setCurrentTime(130);w.toggle_map_width();self.finish_slide();self.assertFalse(w.list_panel.expanded);self.assertTrue(w.card_scroll.isHidden())
        w.toggle_map_width();self.finish_slide();self.assertEqual(w.map.width(),before);self.assertFalse(w.card_scroll.isHidden())
    def test_fit_all_keeps_landmarks_markers_and_labels_above_assistant_footer(self):
        w=self.w;w.toggle_map_width();self.finish_slide()
        for lang in ('kk','ru','en'):
            w.language_combo.setCurrentIndex(w.language_combo.findData(lang))
            for theme in (DAY,NIGHT):
                w.theme=theme;w.apply_theme();w.map.fit_all();w.position_floating();self.app.processEvents()
                self.assertEqual(w.map.draw_ids,set(w.map.places))
                self.assertEqual(sum(not b.isHidden() for b in w.map.pin_buttons.values()),18)
                self.assertTrue(all(b.width()==32 and b.height()==32 for b in w.map.pin_buttons.values()))
                for i,(rect,_) in enumerate(w.map.labels):
                    self.assertTrue(w.map.plot_rect().contains(rect))
                    self.assertFalse(any(rect.intersects(other) for other,_ in w.map.labels[i+1:]))
                footer_y=w.map.mapTo(w.root,QPoint(0,w.map.height()-78)).y()
                self.assertGreaterEqual(w.launcher.y(),footer_y)
                self.assertLessEqual(w.launcher.geometry().bottom(),w.map.mapTo(w.root,QPoint(0,w.map.height())).y())
    def test_database_viewer_refreshes_live_data_and_hides_secrets(self):
        d=DatabaseViewer(Path(self.tmp.name)/'jukoff.sqlite3');d.show();self.app.processEvents()
        bid=self.w.store.create(2,'M',2);b=self.w.store.booking(bid);d.refresh()
        self.assertEqual(d.tables[3].rowCount(),1)
        values=[table.item(r,c).text() for table in d.tables for r in range(table.rowCount()) for c in range(table.columnCount())]
        self.assertNotIn(b['pin'],values);self.assertNotIn(b['token'],values)
        self.assertFalse(any('pbkdf2_sha256$' in text for text in values))
        self.assertFalse(d.tables[3].item(0,0).flags()&Qt.ItemFlag.ItemIsEditable)
        d.close()

if __name__=='__main__':unittest.main()
