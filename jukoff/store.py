"""Shared inventory rules. Prices and booking decisions never come from a model."""
from __future__ import annotations

import re
import secrets
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from .i18n import PLACES
from .accounts import Accounts
from .inventory import Inventory
from .billing import Billing,settlement
from .geography import Geography


def matches_place(query, name):
    aliases=[name,*PLACES.get(name,())]
    normalize=lambda s: s.casefold().replace('ә','а').replace('ұ','у').replace('ү','у').replace('і','и').replace('ғ','г').replace('қ','к')
    return not query or any(normalize(query) in normalize(alias) for alias in aliases)


class Store(Accounts, Inventory, Billing, Geography):
    backend = 'sqlite'

    def __init__(self, path: str | Path):
        if str(path) != ':memory:':
            # Never silently write to the retired file after the SQL Server cutover.
            if Path(str(path)+'.migrated').exists():
                raise ValueError('Бұл база SQL Server-ге көшірілді. Қосымшаны main.py арқылы ашыңыз.')
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path))
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA foreign_keys = ON')
        self.db.executescript('''
            CREATE TABLE IF NOT EXISTS locations (
              id INTEGER PRIMARY KEY, name TEXT NOT NULL, walk INTEGER NOT NULL,
              distance INTEGER NOT NULL, rate INTEGER NOT NULL CHECK(rate > 0),
              capacity INTEGER NOT NULL, all_day INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS bookings (
              id TEXT PRIMARY KEY, location_id INTEGER NOT NULL REFERENCES locations(id),
              size TEXT NOT NULL, hours INTEGER NOT NULL CHECK(hours BETWEEN 1 AND 72),
              total INTEGER NOT NULL, pin TEXT NOT NULL, token TEXT NOT NULL UNIQUE,
              state TEXT NOT NULL CHECK(state IN ('active','completed')),
              created TEXT NOT NULL, ends TEXT NOT NULL, slot INTEGER NOT NULL);
            INSERT OR IGNORE INTO locations (id,name,walk,distance,rate,capacity,all_day) VALUES
              (1,'Бәйтерек',4,300,250,6,1),
              (2,'Керуен',8,650,300,4,0),
              (3,'Нұржол бульвары',12,900,200,8,1);
        ''')
        self.init_accounts()
        self.init_geography()
        self.init_inventory()
        self.init_billing()

    def locations(self, query='', available=False, all_day=False, max_rate=10000, size=None, district=None):
        if size is not None and size not in ('S','M','L'):
            raise ValueError('Ұяшық өлшемін таңдаңыз.')
        rows = []
        for location in self.db.execute('SELECT * FROM locations ORDER BY id').fetchall():
            inventory = self.slots(location['id'])
            slots = [s for s in inventory if size is None or s['size']==size]
            if not slots:
                continue
            free = [s for s in slots if s['free']]
            rows.append(dict(location) | {'free': len(free), 'size': size,
                'capacity':len(inventory),
                'free_by_size':{k:sum(s['free'] for s in inventory if s['size']==k) for k in ('S','M','L')},
                'rate': min(s['rate'] for s in (free or slots))})
        q = query.casefold().strip().replace(' маңы', '').replace(' маны', '')
        return [dict(r) for r in rows if (matches_place(q,r['name']) or matches_place(q,r['district'] or ''))
                and (not district or r['district']==district)
                and (not available or r['free'] > 0) and (not all_day or r['all_day'])
                and r['rate'] <= max_rate]

    def location(self, location_id):
        return next(r for r in self.locations() if r['id'] == location_id)

    @staticmethod
    def valid_hours(hours):
        if isinstance(hours, bool) or not isinstance(hours, int) or not 1 <= hours <= 72:
            raise ValueError('Сақтау уақыты 1–72 сағат болуы керек.')

    def occupied_slots(self, location_id):
        return {r[0] for r in self.db.execute("SELECT slot FROM bookings WHERE location_id=? AND state='active'",(location_id,))}

    def create(self, location_id, size, hours, slot=None):
        uid = self.require_user()
        self.valid_hours(hours)
        if size not in ('S', 'M', 'L'):
            raise ValueError('Ұяшық өлшемін таңдаңыз.')
        try:
            self.db.execute('BEGIN IMMEDIATE')
            loc = self.location(location_id)
            if loc['free'] < 1:
                raise ValueError('Бұл жерде бос ұяшық қалмады.')
            if slot is None:
                candidates = self.slots(location_id, size, available=True)
                if not candidates:
                    raise ValueError('Бұл өлшемде бос ұяшық жоқ.')
                compartment = min(candidates, key=lambda s: (s['rate'], s['number']))
                slot = compartment['number']
            else:
                compartment = self.slot(location_id, slot)
            if not compartment['free']:
                raise ValueError('Таңдалған ұяшық бос емес. Басқасын таңдаңыз.')
            if compartment['size'] != size:
                raise ValueError('Ұяшықтың өлшемі бекітілген. Сәйкес ұяшықты таңдаңыз.')
            now = datetime.now().replace(microsecond=0)
            bid = 'JK-' + secrets.token_hex(3).upper()
            self.db.execute('''INSERT INTO bookings
                (id,location_id,size,hours,total,pin,token,state,created,ends,slot,user_id,hourly_rate)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''', (
                bid, location_id, size, hours, compartment['rate'] * hours,
                f'{secrets.randbelow(1000000):06}', secrets.token_urlsafe(24),
                'active', now.isoformat(timespec='seconds'),
                (now + timedelta(hours=hours)).isoformat(timespec='seconds'), slot, uid, compartment['rate']))
            self.db.commit()
            return bid
        except Exception:
            self.db.rollback()
            raise

    def bookings(self, query='', state='all'):
        uid = self.require_user()
        rows = self.db.execute('''SELECT b.*,l.name,b.hourly_rate AS rate FROM bookings b
            JOIN locations l ON l.id=b.location_id WHERE b.user_id=?
            ORDER BY b.created DESC,b.id DESC''', (uid,)).fetchall()
        return [dict(r) for r in rows if (state == 'all' or r['state'] == state)
                and (query.casefold() in r['id'].casefold() or matches_place(query,r['name']))]

    def booking(self, bid):
        booking = next((r for r in self.bookings() if r['id'] == bid), None)
        if booking is None:
            raise ValueError('Бронь табылмады немесе қолжетімсіз.')
        return booking

    def change(self, bid, hours):
        self.valid_hours(hours)
        try:
            self.db.execute('BEGIN IMMEDIATE')
            b=self.booking(bid)
            if b['state']!='active':raise ValueError('Аяқталған бронь өзгертілмейді.')
            if self.db.execute('SELECT 1 FROM booking_extensions WHERE booking_id=?',(bid,)).fetchone():
                raise ValueError('Ұзартылған броньға уақытты «Сағат қосу» арқылы қосыңыз.')
            if datetime.now()>datetime.fromisoformat(b['ends']):
                raise ValueError('Мерзімі өткен бронь өзгертілмейді. Қосымша уақыт зат алынғанша есептеледі.')
            end=datetime.fromisoformat(b['created'])+timedelta(hours=hours)
            if end<=datetime.now():raise ValueError('Таңдалған мерзім өтіп кетті.')
            self.db.execute("UPDATE bookings SET hours=?,total=?,ends=? WHERE id=? AND user_id=? AND state='active'",
                (hours,b['rate']*hours,end.isoformat(timespec='seconds'),bid,self.require_user()))
            self.db.commit()
        except Exception:
            self.db.rollback();raise

    def complete(self, bid, code):
        try:
            self.db.execute('BEGIN IMMEDIATE')
            b=self.booking(bid)
            if b['state']!='active':raise ValueError('Сақтау бұрын аяқталған.')
            if not (secrets.compare_digest(str(code),b['pin']) or
                    secrets.compare_digest(str(code),'jukoff://'+b['token'])):
                raise ValueError('QR немесе PIN коды дұрыс емес.')
            now=datetime.now();bill=settlement(b,now)
            completed_at=now.isoformat(timespec='microseconds')
            self.db.execute('''UPDATE bookings SET state='completed',completed_at=?,
                overtime_seconds=?,overtime_hours=?,overtime_minutes=?,overtime_fee=?,final_total=?
                WHERE id=? AND user_id=? AND state='active' ''',
                (completed_at,bill['overtime_seconds'],bill['overtime_hours'],bill['overtime_minutes'],bill['overtime_fee'],
                 bill['final_total'],bid,self.require_user()))
            self.db.commit()
            return bill | {'completed_at':completed_at,'estimated':False,'slot':b['slot'],'location_id':b['location_id']}
        except Exception:
            self.db.rollback();raise

    def delete(self, bid):
        if self.booking(bid)['state'] != 'completed':
            raise ValueError('Тек аяқталған броньды жоюға болады.')
        with self.db:
            self.db.execute('DELETE FROM bookings WHERE id=? AND user_id=?', (bid,self.require_user()))

    def recommend(self, text):
        """Transparent local parser; NOT an external AI model."""
        q = text.casefold()
        h = re.search(r'(\d+)\s*(?:сағат|сагат|час)', q)
        budget = re.search(r'(\d[\d ]*)\s*(?:₸|теңге|тенге)', q)
        hours = int(h.group(1)) if h else 3
        self.valid_hours(hours)
        limit = int(budget.group(1).replace(' ', '')) if budget else None
        size = 'L' if any(s in q for s in ('чемодан', 'үлкен')) else 'S' if 'сөмке' in q else 'M'
        places = self.locations(available=True, size=size)
        area = next((p['id'] for p in places if p['name'].casefold() in q), None)
        if 'байтерек' in q or 'бәйтерек' in q:
            area = 1
        if area:
            places = [p for p in places if p['id'] == area]
        if limit is not None:
            places = [p for p in places if p['rate'] * hours <= limit]
        if not places:
            return None
        p = min(places, key=lambda r: (r['id'], r['rate']))
        return {'location': p, 'hours': hours, 'size': size, 'total': p['rate'] * hours,
                'reason': f"{p['free']} бос ұяшық. " +
                ('Сұралған бюджеттен аспайды.' if limit is not None else 'Баға бекітілген тарифпен есептелді.')}
