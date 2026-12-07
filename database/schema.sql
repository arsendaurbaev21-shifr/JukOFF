-- JukOFF SQLite schema. Contains no user records, passwords or booking codes.
PRAGMA foreign_keys=ON;
BEGIN TRANSACTION;

CREATE TABLE booking_extensions (
                id INTEGER PRIMARY KEY, booking_id TEXT NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
                added_hours INTEGER NOT NULL, previous_ends TEXT NOT NULL, new_ends TEXT NOT NULL,
                created TEXT NOT NULL, overdue_seconds INTEGER NOT NULL);

CREATE TABLE booking_notifications (
                booking_id TEXT NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
                deadline TEXT NOT NULL, kind TEXT NOT NULL, announced_at TEXT NOT NULL,
                PRIMARY KEY(booking_id,deadline,kind));

CREATE TABLE bookings (
              id TEXT PRIMARY KEY, location_id INTEGER NOT NULL REFERENCES locations(id),
              size TEXT NOT NULL, hours INTEGER NOT NULL CHECK(hours BETWEEN 1 AND 72),
              total INTEGER NOT NULL, pin TEXT NOT NULL, token TEXT NOT NULL UNIQUE,
              state TEXT NOT NULL CHECK(state IN ('active','completed')),
              created TEXT NOT NULL, ends TEXT NOT NULL, slot INTEGER NOT NULL, user_id INTEGER REFERENCES users(id), hourly_rate INTEGER, completed_at TEXT, overtime_seconds INTEGER NOT NULL DEFAULT 0, overtime_hours INTEGER NOT NULL DEFAULT 0, overtime_fee INTEGER NOT NULL DEFAULT 0, final_total INTEGER, overtime_minutes INTEGER NOT NULL DEFAULT 0, accrued_overtime_seconds INTEGER NOT NULL DEFAULT 0, billing_policy TEXT NOT NULL DEFAULT 'minute');

CREATE TABLE locations (
              id INTEGER PRIMARY KEY, name TEXT NOT NULL, walk INTEGER NOT NULL,
              distance INTEGER NOT NULL, rate INTEGER NOT NULL CHECK(rate > 0),
              capacity INTEGER NOT NULL, all_day INTEGER NOT NULL, latitude REAL, longitude REAL, district TEXT, demo INTEGER NOT NULL DEFAULT 1);

CREATE TABLE locker_slots (
                location_id INTEGER NOT NULL REFERENCES locations(id),
                number INTEGER NOT NULL CHECK(number>0),
                size TEXT NOT NULL CHECK(size IN ('S','M','L')),
                width_cm INTEGER NOT NULL CHECK(width_cm>0),
                height_cm INTEGER NOT NULL CHECK(height_cm>0),
                depth_cm INTEGER NOT NULL CHECK(depth_cm>0),
                rate INTEGER NOT NULL CHECK(rate>0),
                PRIMARY KEY(location_id,number));

CREATE TABLE login_attempts (
                email TEXT PRIMARY KEY, failures INTEGER NOT NULL DEFAULT 0,
                blocked_until REAL NOT NULL DEFAULT 0);

CREATE TABLE users (
                id INTEGER PRIMARY KEY, name TEXT NOT NULL,
                login TEXT NOT NULL UNIQUE COLLATE NOCASE,
                login_kind TEXT NOT NULL CHECK(login_kind IN ('email','phone')),
                password_hash TEXT NOT NULL, created TEXT NOT NULL);

CREATE INDEX bookings_owner ON bookings(user_id,created);

CREATE UNIQUE INDEX one_active_booking_per_slot
                ON bookings(location_id,slot) WHERE state='active' ;

CREATE TRIGGER booking_compartment_insert
                BEFORE INSERT ON bookings BEGIN
                    SELECT CASE WHEN NOT EXISTS (
                        SELECT 1 FROM locker_slots s WHERE s.location_id=NEW.location_id
                        AND s.number=NEW.slot AND s.size=NEW.size AND s.rate=NEW.hourly_rate
                    ) OR NEW.total != NEW.hourly_rate*NEW.hours
                    THEN RAISE(ABORT,'Invalid compartment or tariff') END;
                END;

CREATE TRIGGER booking_compartment_update
                BEFORE UPDATE OF location_id,slot,size,hourly_rate,hours,total ON bookings
                WHEN NEW.location_id != OLD.location_id OR NEW.slot != OLD.slot
                    OR NEW.size != OLD.size OR NEW.hourly_rate IS NOT OLD.hourly_rate
                    OR NEW.total != NEW.hourly_rate*NEW.hours
                BEGIN SELECT RAISE(ABORT,'Booked compartment and tariff are fixed'); END;

CREATE TRIGGER settled_booking_is_final BEFORE UPDATE ON bookings WHEN OLD.state='completed'
                AND (NEW.state!=OLD.state OR NEW.completed_at IS NOT OLD.completed_at
                    OR NEW.total!=OLD.total OR NEW.hours!=OLD.hours OR NEW.ends!=OLD.ends
                    OR NEW.overtime_seconds!=OLD.overtime_seconds OR NEW.overtime_hours!=OLD.overtime_hours
                    OR NEW.overtime_minutes!=OLD.overtime_minutes OR NEW.accrued_overtime_seconds!=OLD.accrued_overtime_seconds
                    OR NEW.billing_policy!=OLD.billing_policy OR NEW.overtime_fee!=OLD.overtime_fee OR NEW.final_total IS NOT OLD.final_total)
                BEGIN SELECT RAISE(ABORT,'Completed storage settlement is final'); END;

PRAGMA user_version=6;
COMMIT;
