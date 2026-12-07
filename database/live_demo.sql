USE [JukOFF];
GO
-- Қосымшадағы register / login / create әрекеттерінен кейінгі нақты SQL Server жазбалары.
-- Бұл файл тек SELECT орындайды; пайдаланушы не бронь жасамайды. Жаңарту: F5.
SELECT COUNT(*) AS [Пайдаланушы саны] FROM dbo.users;
SELECT COUNT(*) AS [Бронь саны] FROM dbo.bookings;

SELECT id AS [ID],name AS [Аты],login AS [Email],login_kind AS [Тіркелу түрі],created AS [Тіркелді]
FROM dbo.users WHERE id=2;

SELECT b.id AS [Бронь],u.name AS [Пайдаланушы],l.name AS [Сақтау орны],
 b.slot AS [Ұяшық],b.size AS [Өлшем],b.hours AS [Сағат],b.total AS [Сома ₸],
 b.state AS [Күйі],b.created AS [Жасалған уақыты],b.ends AS [Аяқталады]
FROM dbo.bookings b JOIN dbo.users u ON u.id=b.user_id
 JOIN dbo.locations l ON l.id=b.location_id WHERE b.id=N'JK-4C6450';
