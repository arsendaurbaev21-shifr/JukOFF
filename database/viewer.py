"""Read-only native developer viewer. Never displays password hashes, PINs or tokens."""
import argparse,sys,sqlite3
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QTabWidget,QTableWidget,QTableWidgetItem,QAbstractItemView,QHeaderView
from jukoff.app import load_fonts
from jukoff.theme import DAY,stylesheet
from database.manage import DEFAULT_DB,connect_readonly,overview
from jukoff.persistence import database_config

REPORTS=[
('Пайдаланушылар',('ID','Аты','Тіркелу түрі','Тіркелген уақыты'),"SELECT id,name,login_kind,created FROM users ORDER BY id"),
('Орындар',('ID','Сақтау орны','Аудан','Барлығы','Бос','Бос емес'),"""SELECT l.id,l.name,l.district,count(s.number),sum(CASE WHEN b.id IS NULL THEN 1 ELSE 0 END),sum(CASE WHEN b.id IS NULL THEN 0 ELSE 1 END) FROM locations l JOIN locker_slots s ON s.location_id=l.id LEFT JOIN bookings b ON b.location_id=s.location_id AND b.slot=s.number AND b.state='active' GROUP BY l.id,l.name,l.district ORDER BY l.id"""),
('Ұяшықтар',('Орын','№','Өлшем','Ені, см','Биіктігі, см','Тереңдігі, см','₸/сағ','Күйі'),"""SELECT l.name,s.number,s.size,s.width_cm,s.height_cm,s.depth_cm,s.rate,CASE WHEN EXISTS(SELECT 1 FROM bookings b WHERE b.location_id=s.location_id AND b.slot=s.number AND b.state='active') THEN 'occupied' ELSE 'free' END FROM locker_slots s JOIN locations l ON l.id=s.location_id ORDER BY s.location_id,s.number"""),
('Броньдар',('Бронь','Пайдаланушы ID','Орын','Ұяшық','Өлшем','Сағат','Бронь, ₸','Күйі','Аяқталуы','Аяқталғандағы кешігу, ₸','Қорытынды, ₸'),"""SELECT b.id,b.user_id,l.name,b.slot,b.size,b.hours,b.total,b.state,b.ends,CASE WHEN b.state='completed' THEN b.overtime_fee END,b.final_total FROM bookings b JOIN locations l ON l.id=b.location_id ORDER BY b.created DESC"""),
('Ұзартулар',('ID','Бронь','Қосылған сағат','Бұрынғы аяқталуы','Жаңа аяқталуы','Ұзартылған сәт','Бұрынғы кешігу, сек'),"SELECT id,booking_id,added_hours,previous_ends,new_ends,created,overdue_seconds FROM booking_extensions ORDER BY id DESC"),
('Ескертулер',('Бронь','Мерзім','Кезең','Көрсетілген сәт'),"SELECT booking_id,deadline,kind,announced_at FROM booking_notifications ORDER BY announced_at DESC")]

class DatabaseViewer(QMainWindow):
    def __init__(self,path=DEFAULT_DB):
        super().__init__();self.path=Path(path);self.setWindowTitle('JukOFF · Дерекқорды қарау');self.resize(1180,740);self.setMinimumSize(960,600)
        self.config=database_config(self.path.parent);self.sqlserver=self.config['backend']=='sqlserver'
        self.setStyleSheet(stylesheet(DAY)+'''QTableWidget{background:white;alternate-background-color:#F1F7F7;gridline-color:#DDD3D3;selection-background-color:#C9C2E3;selection-color:#06141B;} QHeaderView::section{background:#D5E5E5;color:#344747;padding:10px;border:0;border-right:1px solid white;} QTabBar::tab{padding:12px 14px;}''')
        root=QWidget();self.setCentralWidget(root);v=QVBoxLayout(root);v.setContentsMargins(24,24,24,24);v.setSpacing(14)
        top=QHBoxLayout();title=QLabel('JukOFF · '+('SQL Server' if self.sqlserver else 'SQLite')+' дерекқоры');title.setProperty('role','title');top.addWidget(title);top.addStretch();refresh=QPushButton('Жаңарту');refresh.clicked.connect(self.refresh);top.addWidget(refresh);v.addLayout(top)
        description=QLabel('Негізгі қосымшамен бір база · тек қарау режимі. Құпиясөздер мен QR/PIN кодтары көрсетілмейді.');description.setWordWrap(True);v.addWidget(description)
        self.status=QLabel();v.addWidget(self.status);self.tabs=QTabWidget();v.addWidget(self.tabs,1);self.tables=[]
        for title,headers,_ in REPORTS:
            table=QTableWidget(0,len(headers));table.setHorizontalHeaderLabels(headers);table.setAlternatingRowColors(True)
            table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers);table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
            table.verticalHeader().hide();table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
            table.horizontalHeader().setStretchLastSection(True);table.horizontalHeader().setSortIndicator(0,Qt.SortOrder.AscendingOrder);table.setSortingEnabled(True);self.tabs.addTab(table,title);self.tables.append(table)
        path_label=QLabel(self.config.get('server','localhost')+' / '+self.config.get('database','JukOFF') if self.sqlserver else str(self.path));path_label.setProperty('role','muted');path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);v.addWidget(path_label);self.refresh()
        self.refresh_timer=QTimer(self);self.refresh_timer.setInterval(5000);self.refresh_timer.timeout.connect(self.refresh);self.refresh_timer.start()
    def refresh(self):
        try:
            if self.sqlserver:
                from jukoff.sqlserver import Connection
                db=Connection(self.config)
            else:db=connect_readonly(self.path)
            try:
                if self.sqlserver:
                    from database.migrate_sqlserver import TABLES
                    info={'tables':{t:db.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in TABLES},'integrity':'SQL Server · қосылған','foreign_key_errors':0}
                else:info=overview(db)
                for report_index,(table,(_,_,query)) in enumerate(zip(self.tables,REPORTS)):
                    rows=db.execute(query).fetchall();table.setSortingEnabled(False);table.setRowCount(len(rows))
                    for r,row in enumerate(rows):
                        for c,value in enumerate(row):
                            if report_index in (2,3) and c==7:
                                value={'active':'Белсенді','completed':'Аяқталған','free':'Бос','occupied':'Бос емес'}.get(value,value)
                            item=QTableWidgetItem();item.setData(Qt.ItemDataRole.DisplayRole,'—' if value is None else value);item.setFlags(item.flags()&~Qt.ItemFlag.ItemIsEditable);table.setItem(r,c,item)
                    table.setSortingEnabled(True)
                count=info['tables'];self.status.setText(f"{len(count)} кесте · {count['users']} пайдаланушы · {count['locations']} орын · {count['locker_slots']} ұяшық · {count['bookings']} бронь · Тұтастығы: {info['integrity']} · Байланыс қатесі: {info['foreign_key_errors']}")
            finally:db.close()
        except (OSError,sqlite3.Error,ValueError) as error:self.status.setText('Дерекқорды ашу мүмкін болмады: '+str(error))

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--db',type=Path,default=DEFAULT_DB);parser.add_argument('--snapshot',type=Path);args=parser.parse_args()
    app=QApplication(sys.argv);app.setStyle('Fusion');load_fonts(app);w=DatabaseViewer(args.db);w.show()
    if args.snapshot:QTimer.singleShot(1500,lambda:w.grab().save(str(args.snapshot)))
    return app.exec()

if __name__=='__main__':raise SystemExit(main())
