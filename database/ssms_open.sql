USE [JukOFF];
GO
-- JukOFF: қосымшаның негізгі SQL Server базасы.
-- Жаңа пайдаланушылар мен броньдар осында бірден сақталады. Соңғы нәтижелер үшін F5.
-- Құпиясөз хэштері, QR/PIN және токендер бұл сұраныстарда көрсетілмейді.

SELECT t.name AS [Кесте], SUM(p.rows) AS [Жазба саны]
FROM sys.tables t JOIN sys.partitions p ON p.object_id=t.object_id AND p.index_id IN (0,1)
GROUP BY t.name ORDER BY t.name;

SELECT l.id AS [ID], l.name AS [Сақтау орны], l.district AS [Аудан],
       COUNT(s.number) AS [Барлығы], SUM(CASE WHEN b.id IS NULL THEN 1 ELSE 0 END) AS [Бос ұяшық]
FROM dbo.locations l JOIN dbo.locker_slots s ON s.location_id=l.id
LEFT JOIN dbo.bookings b ON b.location_id=s.location_id AND b.slot=s.number AND b.state='active'
GROUP BY l.id,l.name,l.district ORDER BY l.id;

SELECT b.id AS [Бронь],b.user_id AS [Пайдаланушы ID],l.name AS [Орын],b.slot AS [Ұяшық],
       b.size AS [Өлшем],b.hours AS [Сағат],b.total AS [Бронь сомасы],b.state AS [Күйі],
       b.ends AS [Аяқталуы],b.final_total AS [Аяқталғандағы қорытынды]
FROM dbo.bookings b JOIN dbo.locations l ON l.id=b.location_id ORDER BY b.created DESC;
