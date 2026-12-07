-- Read-only examples for the JukOFF developer. Never expose hashes, PINs or tokens.
PRAGMA query_only=ON;
PRAGMA integrity_check;
PRAGMA foreign_key_check;

-- Accounts (credentials intentionally excluded).
SELECT id,name,login_kind,created FROM users ORDER BY id;

-- Actual occupied/free compartments, including overdue uncollected bookings.
SELECT l.id,l.name,l.district,count(s.number) AS total_slots,
       sum(NOT EXISTS(SELECT 1 FROM bookings b
           WHERE b.location_id=s.location_id AND b.slot=s.number AND b.state='active')) AS free_slots
FROM locations l JOIN locker_slots s ON s.location_id=l.id GROUP BY l.id ORDER BY l.id;

-- Historical settled receipts; active surcharges are calculated live in billing.py.
SELECT id,user_id,location_id,slot,size,hours,total AS booking_amount,
       completed_at,overtime_minutes,overtime_fee,final_total
FROM bookings WHERE state='completed' ORDER BY completed_at DESC;

-- Booking extensions and reminder history.
SELECT * FROM booking_extensions ORDER BY id DESC;
SELECT * FROM booking_notifications ORDER BY announced_at DESC;
