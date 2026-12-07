-- SQL Server inspection copy of the SQLite database. No private records in this file.
CREATE TABLE dbo.users (
 id int PRIMARY KEY, name nvarchar(60) NOT NULL,
 login nvarchar(254) COLLATE Latin1_General_100_CI_AS_SC NOT NULL UNIQUE,
 login_kind nvarchar(10) NOT NULL CHECK(login_kind IN ('email','phone')),
 password_hash nvarchar(512) NOT NULL, created nvarchar(40) NOT NULL
);
CREATE TABLE dbo.locations (
 id int PRIMARY KEY, name nvarchar(200) NOT NULL, walk int NOT NULL,
 distance int NOT NULL, rate int NOT NULL CHECK(rate>0), capacity int NOT NULL,
 all_day int NOT NULL, latitude float NULL, longitude float NULL,
 district nvarchar(100) NULL, demo int NOT NULL DEFAULT 1
);
CREATE TABLE dbo.locker_slots (
 location_id int NOT NULL REFERENCES dbo.locations(id), number int NOT NULL CHECK(number>0),
 size nvarchar(1) NOT NULL CHECK(size IN ('S','M','L')),
 width_cm int NOT NULL CHECK(width_cm>0), height_cm int NOT NULL CHECK(height_cm>0),
 depth_cm int NOT NULL CHECK(depth_cm>0), rate int NOT NULL CHECK(rate>0),
 PRIMARY KEY(location_id,number)
);
CREATE TABLE dbo.bookings (
 id nvarchar(32) PRIMARY KEY, location_id int NOT NULL REFERENCES dbo.locations(id),
 size nvarchar(1) NOT NULL, hours int NOT NULL CHECK(hours BETWEEN 1 AND 72),
 total int NOT NULL, pin nvarchar(16) NOT NULL, token nvarchar(255) NOT NULL UNIQUE,
 state nvarchar(12) NOT NULL CHECK(state IN ('active','completed')),
 created nvarchar(40) NOT NULL, ends nvarchar(40) NOT NULL, slot int NOT NULL,
 user_id int NULL REFERENCES dbo.users(id), hourly_rate int NULL,
 completed_at nvarchar(40) NULL, overtime_seconds bigint NOT NULL DEFAULT 0,
 overtime_hours int NOT NULL DEFAULT 0, overtime_fee bigint NOT NULL DEFAULT 0,
 final_total bigint NULL, overtime_minutes int NOT NULL DEFAULT 0,
 accrued_overtime_seconds bigint NOT NULL DEFAULT 0,
 billing_policy nvarchar(12) NOT NULL DEFAULT 'minute'
);
CREATE TABLE dbo.login_attempts (
 email nvarchar(254) PRIMARY KEY, failures int NOT NULL DEFAULT 0,
 blocked_until float NOT NULL DEFAULT 0
);
CREATE TABLE dbo.booking_extensions (
 id int PRIMARY KEY, booking_id nvarchar(32) NOT NULL REFERENCES dbo.bookings(id) ON DELETE CASCADE,
 added_hours int NOT NULL, previous_ends nvarchar(40) NOT NULL, new_ends nvarchar(40) NOT NULL,
 created nvarchar(40) NOT NULL, overdue_seconds bigint NOT NULL
);
CREATE TABLE dbo.booking_notifications (
 booking_id nvarchar(32) NOT NULL REFERENCES dbo.bookings(id) ON DELETE CASCADE,
 deadline nvarchar(40) NOT NULL, kind nvarchar(16) NOT NULL, announced_at nvarchar(40) NOT NULL,
 PRIMARY KEY(booking_id,deadline,kind)
);
CREATE INDEX bookings_owner ON dbo.bookings(user_id,created);
CREATE UNIQUE INDEX one_active_booking_per_slot ON dbo.bookings(location_id,slot) WHERE state='active';
