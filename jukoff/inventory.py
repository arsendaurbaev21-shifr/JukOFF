"""Fixed physical compartments and demo tariffs, owned by SQLite, not the AI."""

# Inner dimensions in centimetres. All three doors share a width and depth;
# their heights differ, as shown by the native cabinet illustration.
SIZES = {'S': (40, 25, 60), 'M': (40, 50, 60), 'L': (40, 75, 60)}
RATE_ADJUSTMENT = {'S': -50, 'M': 0, 'L': 150}


class Inventory:
    def init_inventory(self):
        with self.db:
            self.db.execute('''CREATE TABLE IF NOT EXISTS locker_slots (
                location_id INTEGER NOT NULL REFERENCES locations(id),
                number INTEGER NOT NULL CHECK(number>0),
                size TEXT NOT NULL CHECK(size IN ('S','M','L')),
                width_cm INTEGER NOT NULL CHECK(width_cm>0),
                height_cm INTEGER NOT NULL CHECK(height_cm>0),
                depth_cm INTEGER NOT NULL CHECK(depth_cm>0),
                rate INTEGER NOT NULL CHECK(rate>0),
                PRIMARY KEY(location_id,number))''')
            columns = {r['name'] for r in self.db.execute('PRAGMA table_info(bookings)')}
            if 'hourly_rate' not in columns:
                self.db.execute('ALTER TABLE bookings ADD COLUMN hourly_rate INTEGER')
                self.db.execute('UPDATE bookings SET hourly_rate=total/hours')
            for location in self.db.execute('SELECT id,capacity,rate FROM locations').fetchall():
                # Existing active reservations keep their exact compartment and size.
                active = {r['slot']: r['size'] for r in self.db.execute(
                    "SELECT slot,size FROM bookings WHERE location_id=? AND state='active'",
                    (location['id'],))}
                for number in range(1, location['capacity'] + 1):
                    size = active.get(number, ('S', 'M', 'L')[(number - 1) % 3])
                    width, height, depth = SIZES[size]
                    self.db.execute('''INSERT OR IGNORE INTO locker_slots
                        VALUES (?,?,?,?,?,?,?)''', (location['id'], number, size,
                        width, height, depth, location['rate'] + RATE_ADJUSTMENT[size]))
            self.db.execute('''CREATE UNIQUE INDEX IF NOT EXISTS one_active_booking_per_slot
                ON bookings(location_id,slot) WHERE state='active' ''')
            self.db.execute('''CREATE TRIGGER IF NOT EXISTS booking_compartment_insert
                BEFORE INSERT ON bookings BEGIN
                    SELECT CASE WHEN NOT EXISTS (
                        SELECT 1 FROM locker_slots s WHERE s.location_id=NEW.location_id
                        AND s.number=NEW.slot AND s.size=NEW.size AND s.rate=NEW.hourly_rate
                    ) OR NEW.total != NEW.hourly_rate*NEW.hours
                    THEN RAISE(ABORT,'Invalid compartment or tariff') END;
                END''')
            # Reservations retain their size, number and historical hourly price.
            self.db.execute('''CREATE TRIGGER IF NOT EXISTS booking_compartment_update
                BEFORE UPDATE OF location_id,slot,size,hourly_rate,hours,total ON bookings
                WHEN NEW.location_id != OLD.location_id OR NEW.slot != OLD.slot
                    OR NEW.size != OLD.size OR NEW.hourly_rate IS NOT OLD.hourly_rate
                    OR NEW.total != NEW.hourly_rate*NEW.hours
                BEGIN SELECT RAISE(ABORT,'Booked compartment and tariff are fixed'); END''')
            self.db.execute('PRAGMA user_version=3')

    def slots(self, location_id, size=None, available=False):
        if size is not None and size not in SIZES:
            raise ValueError('Ұяшық өлшемін таңдаңыз.')
        rows = self.db.execute('''SELECT s.*, CASE WHEN NOT EXISTS (
            SELECT 1 FROM bookings b WHERE b.location_id=s.location_id
            AND b.slot=s.number AND b.state='active') THEN 1 ELSE 0 END AS free
            FROM locker_slots s WHERE s.location_id=? ORDER BY s.number''', (location_id,))
        return [dict(r) for r in rows if (size is None or r['size'] == size)
                and (not available or r['free'])]

    def slot(self, location_id, number):
        if type(number) is int:
            row = next((s for s in self.slots(location_id) if s['number'] == number), None)
            if row is not None:
                return row
        raise ValueError('Ұяшық табылмады.')

    def rate(self, location_id, size, slot=None):
        if slot is not None:
            row = self.slot(location_id, slot)
            if row['size'] != size:
                raise ValueError('Ұяшықтың өлшемі бекітілген. Сәйкес ұяшықты таңдаңыз.')
            return row['rate']
        rows = self.slots(location_id, size)
        if not rows:
            raise ValueError('Бұл өлшемде бос ұяшық жоқ.')
        return min(s['rate'] for s in rows if s['free']) if any(s['free'] for s in rows) else min(s['rate'] for s in rows)

    def price(self, location_id, hours, size, slot=None):
        self.valid_hours(hours)
        return self.rate(location_id, size, slot) * hours
