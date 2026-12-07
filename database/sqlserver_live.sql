-- Upgrade the inspection schema for use as the primary application database.
-- Execute in the migration transaction after copying all historical rows.
ALTER TABLE dbo.bookings ADD CONSTRAINT FK_booking_compartment
 FOREIGN KEY(location_id,slot) REFERENCES dbo.locker_slots(location_id,number);
ALTER TABLE dbo.bookings ADD CONSTRAINT CK_booking_size CHECK(size IN ('S','M','L'));
GO
CREATE TRIGGER dbo.booking_compartment_insert ON dbo.bookings AFTER INSERT AS
BEGIN
 SET NOCOUNT ON;
 IF EXISTS(SELECT 1 FROM inserted i WHERE NOT EXISTS(
   SELECT 1 FROM dbo.locker_slots s WHERE s.location_id=i.location_id
    AND s.number=i.slot AND s.size=i.size AND s.rate=i.hourly_rate)
   OR i.total<>i.hourly_rate*i.hours)
  THROW 50001,'Invalid compartment or tariff',1;
END;
GO
CREATE TRIGGER dbo.booking_compartment_update ON dbo.bookings AFTER UPDATE AS
BEGIN
 SET NOCOUNT ON;
 IF EXISTS(SELECT 1 FROM inserted i JOIN deleted d ON i.id=d.id
   WHERE EXISTS(SELECT i.location_id,i.slot,i.size,i.hourly_rate
                EXCEPT SELECT d.location_id,d.slot,d.size,d.hourly_rate)
      OR i.total<>i.hourly_rate*i.hours)
  THROW 50002,'Booked compartment and tariff are fixed',1;
 IF EXISTS(SELECT 1 FROM inserted i JOIN deleted d ON i.id=d.id
   WHERE d.state='completed' AND EXISTS(
    SELECT i.state,i.completed_at,i.total,i.hours,i.ends,i.overtime_seconds,
     i.overtime_hours,i.overtime_minutes,i.accrued_overtime_seconds,
     i.billing_policy,i.overtime_fee,i.final_total
    EXCEPT
    SELECT d.state,d.completed_at,d.total,d.hours,d.ends,d.overtime_seconds,
     d.overtime_hours,d.overtime_minutes,d.accrued_overtime_seconds,
     d.billing_policy,d.overtime_fee,d.final_total))
  THROW 50003,'Completed storage settlement is final',1;
END;
