"""Minute-based late fees and immutable receipts. Completed legacy receipts keep their policy."""
import math
from datetime import datetime,timedelta


def late_seconds(booking,at):
    return max(0,math.ceil((at-datetime.fromisoformat(booking['ends'])).total_seconds()))


def settlement(booking,at=None):
    base=booking['total'];policy=booking.get('billing_policy','hour')
    if booking['state']=='completed':
        return {'base_total':base,'overtime_seconds':booking['overtime_seconds'],
                'overtime_hours':booking['overtime_hours'],'overtime_minutes':booking.get('overtime_minutes',(booking['overtime_seconds']+59)//60),
                'overtime_fee':booking['overtime_fee'],'billing_policy':policy,
                'final_total':booking['final_total'] if booking['final_total'] is not None else base,
                'completed_at':booking['completed_at'],'estimated':False}
    seconds=booking.get('accrued_overtime_seconds',0)+late_seconds(booking,at or datetime.now())
    minutes=(seconds+59)//60;hours=(seconds+3599)//3600
    # Round the TOTAL surcharge to the nearest tenge, half up; never round the minute rate first.
    fee=(minutes*booking['rate']+30)//60 if policy=='minute' else hours*booking['rate']
    return {'base_total':base,'overtime_seconds':seconds,'overtime_hours':hours,'overtime_minutes':minutes,
            'overtime_fee':fee,'billing_policy':policy,'final_total':base+fee,'completed_at':None,'estimated':True}


class Billing:
    def init_billing(self):
        columns={r['name'] for r in self.db.execute('PRAGMA table_info(bookings)')}
        with self.db:
            for name,definition in [('completed_at','TEXT'),('overtime_seconds','INTEGER NOT NULL DEFAULT 0'),
                ('overtime_hours','INTEGER NOT NULL DEFAULT 0'),('overtime_fee','INTEGER NOT NULL DEFAULT 0'),('final_total','INTEGER'),
                ('overtime_minutes','INTEGER NOT NULL DEFAULT 0'),('accrued_overtime_seconds','INTEGER NOT NULL DEFAULT 0'),
                ('billing_policy',"TEXT NOT NULL DEFAULT 'minute'")]:
                if name not in columns:self.db.execute(f'ALTER TABLE bookings ADD COLUMN {name} {definition}')
            self.db.execute('DROP TRIGGER IF EXISTS settled_booking_is_final')
            self.db.execute("UPDATE bookings SET final_total=total WHERE state='completed' AND final_total IS NULL")
            if 'billing_policy' not in columns:
                self.db.execute("UPDATE bookings SET billing_policy='hour',overtime_minutes=(overtime_seconds+59)/60 WHERE state='completed'")
            self.db.execute('''CREATE TABLE IF NOT EXISTS booking_extensions (
                id INTEGER PRIMARY KEY, booking_id TEXT NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
                added_hours INTEGER NOT NULL, previous_ends TEXT NOT NULL, new_ends TEXT NOT NULL,
                created TEXT NOT NULL, overdue_seconds INTEGER NOT NULL)''')
            self.db.execute('''CREATE TABLE IF NOT EXISTS booking_notifications (
                booking_id TEXT NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
                deadline TEXT NOT NULL, kind TEXT NOT NULL, announced_at TEXT NOT NULL,
                PRIMARY KEY(booking_id,deadline,kind))''')
            self.db.execute('''CREATE TRIGGER settled_booking_is_final BEFORE UPDATE ON bookings WHEN OLD.state='completed'
                AND (NEW.state!=OLD.state OR NEW.completed_at IS NOT OLD.completed_at
                    OR NEW.total!=OLD.total OR NEW.hours!=OLD.hours OR NEW.ends!=OLD.ends
                    OR NEW.overtime_seconds!=OLD.overtime_seconds OR NEW.overtime_hours!=OLD.overtime_hours
                    OR NEW.overtime_minutes!=OLD.overtime_minutes OR NEW.accrued_overtime_seconds!=OLD.accrued_overtime_seconds
                    OR NEW.billing_policy!=OLD.billing_policy OR NEW.overtime_fee!=OLD.overtime_fee OR NEW.final_total IS NOT OLD.final_total)
                BEGIN SELECT RAISE(ABORT,'Completed storage settlement is final'); END''')
            self.db.execute('PRAGMA user_version=6')

    def bill(self,bid,at=None):return settlement(self.booking(bid),at)

    def extension_quote(self,bid,hours,at=None):
        self.valid_hours(hours);b=self.booking(bid)
        if b['state']!='active':raise ValueError('Аяқталған бронь өзгертілмейді.')
        if b['hours']+hours>72:raise ValueError('Броньның жалпы мерзімі 72 сағаттан аспауы керек.')
        now=at or datetime.now();end=datetime.fromisoformat(b['ends'])
        return {'booking':b,'added_hours':hours,'added_price':hours*b['rate'],
                'new_ends':(max(now,end)+timedelta(hours=hours)).isoformat(timespec='microseconds'),
                'late_seconds':late_seconds(b,now),'bill':settlement(b,now)}

    def extend(self,bid,hours,at=None):
        try:
            self.db.execute('BEGIN IMMEDIATE');now=at or datetime.now();q=self.extension_quote(bid,hours,now);b=q['booking']
            self.db.execute("UPDATE bookings SET hours=hours+?,total=total+?,ends=?,accrued_overtime_seconds=accrued_overtime_seconds+? WHERE id=? AND user_id=? AND state='active'",
                (hours,q['added_price'],q['new_ends'],q['late_seconds'],bid,self.require_user()))
            self.db.execute('INSERT INTO booking_extensions (booking_id,added_hours,previous_ends,new_ends,created,overdue_seconds) VALUES (?,?,?,?,?,?)',
                (bid,hours,b['ends'],q['new_ends'],now.isoformat(timespec='microseconds'),q['late_seconds']))
            self.db.commit();return q
        except Exception:self.db.rollback();raise

    def reminders(self,at=None):
        now=at or datetime.now();rows=[]
        for b in self.bookings(state='active'):
            remaining=(datetime.fromisoformat(b['ends'])-now).total_seconds()
            if remaining<=600:
                kind='expired' if remaining<=0 else 'expiring'
                seen=self.db.execute('SELECT 1 FROM booking_notifications WHERE booking_id=? AND deadline=? AND kind=?',(b['id'],b['ends'],kind)).fetchone()
                rows.append(b|{'remaining_seconds':remaining,'notice_kind':kind,'announced':bool(seen)})
        return sorted(rows,key=lambda b:(b['ends'],b['id']))

    def mark_reminded(self,bid,deadline,kind,at=None):
        b=self.booking(bid)
        if b['state']!='active' or b['ends']!=deadline or kind not in ('expiring','expired'):return False
        with self.db:
            if self.db.execute('SELECT 1 FROM booking_notifications WHERE booking_id=? AND deadline=? AND kind=?',(bid,deadline,kind)).fetchone():return False
            result=self.db.execute('INSERT INTO booking_notifications VALUES (?,?,?,?)',(bid,deadline,kind,(at or datetime.now()).isoformat()))
        return result.rowcount==1
