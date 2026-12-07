"""UI translations. Conversation language is independent of this preference."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QPushButton, QAbstractButton, QLineEdit, QComboBox, QSpinBox, QWidget

LANGUAGES = {'kk': 'Қазақша', 'ru': 'Русский', 'en': 'English'}
# Kazakh is the source language; placeholders are formatted after translation.
_ROWS = '''
3D · Сызбалық көрініс|||3D · Схематичный вид|||3D · Illustrative view
3D карта · демо орындар мен тарифтер|||3D карта · демо места и тарифы|||3D map · demo locations and rates
Жасыл JukOFF сақтау шкафы|||Зелёный шкаф хранения JukOFF|||Green JukOFF storage cabinet
Сақтау ұяшықтары|||Ячейки хранения|||Storage lockers
Бос ұяшықты таңдаңыз. Сұр ұяшықтар бос емес.|||Выберите свободную ячейку. Серые ячейки заняты.|||Choose an available locker. Grey lockers are occupied.
Көрнекі демо. Нақты шкафқа қосылмаған.|||Наглядная демонстрация. К реальному шкафу не подключено.|||Visual demo. Not connected to a physical cabinet.
Жабу|||Закрыть|||Close
Осы ұяшықты таңдау|||Выбрать эту ячейку|||Choose this locker
Таңдалған ұяшық: №{slot}|||Выбрана ячейка №{slot}|||Selected locker: #{slot}
№{slot} · бос|||№{slot} · свободна|||#{slot} · available
№{slot} · бос емес|||№{slot} · занята|||#{slot} · occupied
Таңдалған ұяшық бос емес. Басқасын таңдаңыз.|||Выбранная ячейка занята. Выберите другую.|||The selected locker is occupied. Choose another one.
JukOFF — Астана · Заттарды уақытша сақтау|||JukOFF — Астана · Хранение вещей|||JukOFF — Astana · Luggage storage
JukOFF · Броньді растау|||JukOFF · Подтверждение брони|||JukOFF · Confirm booking
Астана|||Астана|||Astana
Карта|||Карта|||Map
Броньдарым|||Мои брони|||My bookings
Күндізгі режим|||Светлая тема|||Light mode
Түнгі режим|||Тёмная тема|||Dark mode
Тіл|||Язык|||Language
Профиль|||Профиль|||Profile
Затыңызды қалдырыңыз. Қаланы аралаңыз.|||Оставьте вещи. Гуляйте по городу.|||Leave your bags. Explore the city.
Астанадан ыңғайлы сақтау орнын табыңыз.|||Найдите удобное место хранения в Астане.|||Find a convenient storage location in Astana.
Бәйтерек маңы|||Рядом с Байтереком|||Near Baiterek
Сақтау орнын іздеу|||Поиск места хранения|||Search storage locations
Сөмке · S|||Сумка · S|||Small bag · S
Рюкзак · M|||Рюкзак · M|||Backpack · M
Чемодан · L|||Чемодан · L|||Suitcase · L
S · Сөмке|||S · Сумка|||S · Small bag
M · Рюкзак|||M · Рюкзак|||M · Backpack
L · Чемодан|||L · Чемодан|||L · Suitcase
{hours} сағат|||{hours} ч|||{hours} h
 сағат||| ч||| h
Орын табу|||Найти место|||Find storage
Барлығы|||Все|||All
Бос ұяшықтар|||Свободные ячейки|||Available lockers
Тәулік бойы|||Круглосуточно|||Open 24/7
Сүзгі|||Фильтры|||Filters
Сызбалық карта · демо тарифтер|||Схематичная карта · демо тарифы|||Schematic map · demo rates
Тариф бойынша сүзу|||Фильтр по тарифу|||Filter by rate
Ең жоғары тариф (₸/сағ):|||Максимальный тариф (₸/ч):|||Maximum rate (₸/h):
Сүзгіні тазарту|||Сбросить фильтры|||Clear filters
Сақтау орны табылмады.|||Место хранения не найдено.|||No storage locations found.
Іздеу немесе сүзгі шартын өзгертіңіз.|||Измените запрос или фильтры.|||Try another search or change the filters.
{walk} мин жаяу · {distance} м|||{walk} мин пешком · {distance} м|||{walk} min walk · {distance} m
{free} бос ұяшық|||Свободных ячеек: {free}|||{free} lockers available
{distance} м · {free} бос ұяшық|||{distance} м · свободных ячеек: {free}|||{distance} m · {free} lockers available
{rate} ₸/сағ|||{rate} ₸/ч|||{rate} ₸/h
{rate} ₸ / сағат|||{rate} ₸ / час|||{rate} ₸ / hour
Таңдау|||Выбрать|||Select
Ұяшықты таңдау|||Выбрать ячейку|||Select locker
Ұяшық өлшемі|||Размер ячейки|||Locker size
Сақтау мерзімі|||Срок хранения|||Storage duration
Тариф|||Тариф|||Hourly rate
Жалпы баға|||Итого|||Total
Бұл — демо бронь. Ақша алынбайды.|||Это демо бронь. Деньги не списываются.|||This is a demo booking. No payment is taken.
Бас тарту|||Отмена|||Cancel
Өзгерісті сақтау|||Сохранить|||Save changes
Броньді растау|||Подтвердить бронь|||Confirm booking
Сақтау мерзімін және бронь күйін осы жерден басқарыңыз.|||Управляйте сроком хранения и статусом брони.|||Manage storage durations and booking status here.
Бронь нөмірі немесе сақтау орны|||Номер брони или место хранения|||Booking number or location
Белсенді|||Активна|||Active
Аяқталған|||Завершена|||Completed
Әзірге бронь жоқ. Картадан сақтау орнын таңдаңыз.|||Броней пока нет. Выберите место на карте.|||No bookings yet. Choose a location on the map.
Іздеуге сай бронь табылмады.|||Броней по запросу не найдено.|||No bookings match your search.
Картаға өту|||Открыть карту|||Go to map
{size} · №{slot} ұяшық · {hours} сағат · {total} · {end} дейін|||{size} · ячейка №{slot} · {hours} ч · {total} · до {end}|||{size} · locker #{slot} · {hours} h · {total} · until {end}
Толық мәлімет|||Подробнее|||Details
Өзгерту|||Изменить|||Edit
Жою|||Удалить|||Delete
Бронь мәліметі|||Детали брони|||Booking details
Өлшемі|||Размер|||Size
Мерзімі|||Длительность|||Duration
Бағасы|||Стоимость|||Price
Басталуы|||Начало|||Start
Аяқталуы|||Окончание|||End
Күйі|||Статус|||Status
Броньды жою|||Удаление брони|||Delete booking
Аяқталған броньды тізімнен жою керек пе?|||Удалить завершённую бронь из списка?|||Remove this completed booking from the list?
Затыңызды алу үшін белсенді бронь кодын пайдаланыңыз.|||Используйте код активной брони, чтобы забрать вещи.|||Use your active booking code to collect your bags.
Белсенді бронь жоқ.|||Нет активных броней.|||No active bookings.
Сақтау орнын таңдау|||Выбрать место хранения|||Choose a location
{name} · №{slot} ұяшық|||{name} · ячейка №{slot}|||{name} · locker #{slot}
Демо тексеру: кодты енгізіп, сақтауды аяқтаңыз.|||Демо проверка: введите код и завершите хранение.|||Demo check: enter the code to end storage.
PIN немесе QR мәтіні|||PIN или текст QR|||PIN or QR text
Кодты тексеру және аяқтау|||Проверить и завершить|||Verify and finish
Сақтау аяқталды|||Хранение завершено|||Storage completed
Код расталды. Ұяшық босатылды.|||Код подтверждён. Ячейка освобождена.|||Code verified. The locker is now available.
Код қатесі|||Ошибка кода|||Invalid code
Сақтау уақыты 1–72 сағат болуы керек.|||Срок хранения должен быть от 1 до 72 часов.|||Storage duration must be between 1 and 72 hours.
Ұяшық өлшемін таңдаңыз.|||Выберите размер ячейки.|||Choose a locker size.
Бұл жерде бос ұяшық қалмады.|||Здесь больше нет свободных ячеек.|||No lockers are available at this location.
Аяқталған бронь өзгертілмейді.|||Завершённую бронь нельзя изменить.|||Completed bookings cannot be edited.
Таңдалған мерзім өтіп кетті.|||Выбранный срок уже истёк.|||The selected duration has already elapsed.
Сақтау бұрын аяқталған.|||Хранение уже завершено.|||Storage has already been completed.
QR немесе PIN коды дұрыс емес.|||Неверный QR или PIN-код.|||Incorrect QR or PIN code.
Тек аяқталған броньды жоюға болады.|||Можно удалять только завершённые брони.|||Only completed bookings can be deleted.
Астананың сызбалық картасы|||Схематичная карта Астаны|||Schematic map of Astana
Картаны үлкейту|||Приблизить карту|||Zoom in
Картаны кішірейту|||Отдалить карту|||Zoom out
Картаны бастапқы орнына қайтару|||Сбросить вид карты|||Reset map view
Астана · Есіл ауданы|||Астана · район Есиль|||Astana · Esil district
4 мин · 300 м|||4 мин · 300 м|||4 min · 300 m
100 м|||100 м|||100 m
JukAI · Көмек керек пе?|||JukAI · Нужна помощь?|||JukAI · Need help?
JukAI көмекшісін ашу|||Открыть JukAI|||Open JukAI
JukAI көмекшісі|||Помощник JukAI|||JukAI assistant
ЖИ баптауы|||Настройки ИИ|||AI settings
Жаңа чат|||Новый чат|||New chat
Сұранысты тоқтату|||Остановить ответ|||Stop response
JukAI-ға жазыңыз…|||Напишите JukAI…|||Message JukAI…
JukAI хабарламасы|||Сообщение JukAI|||JukAI message
Хабарламаны жіберу|||Отправить сообщение|||Send message
Чатты жабу|||Закрыть чат|||Close chat
Gemini · қосылған|||Gemini · подключён|||Gemini · connected
Gemini · қосылмаған|||Gemini · не подключён|||Gemini · not connected
Gemini · жауап күтілуде|||Gemini · ожидаем ответ|||Gemini · thinking
Gemini · жауап алынды|||Gemini · ответ получен|||Gemini · connected
Gemini · сұраныс орындалмады|||Gemini · ошибка запроса|||Gemini · request failed
Gemini · байланыс тексерілді|||Gemini · связь проверена|||Gemini · verified
Сәлем! Мен JukAI-мын. Сұрағыңызды жазыңыз — сөйлесейік немесе бірге сақтау орнын табайық.|||Привет! Я JukAI. Задайте вопрос — пообщаемся или подберём место для хранения вещей.|||Hi! I’m JukAI. Ask me a question — let’s chat or find a place for your bags.
Сұраныс үлгісін қолдану|||Пример запроса|||Try an example
Рюкзак, Бәйтерек маңы, 3 сағат, 1000 теңгеге дейін|||Рюкзак, рядом с Байтереком, 3 часа, до 1000 тенге|||Backpack, near Baiterek, 3 hours, up to 1000 tenge
Нақты ЖИ-мен сөйлесу үшін «ЖИ баптауы» арқылы Gemini-ді қосыңыз.|||Подключите Gemini в настройках ИИ, чтобы начать разговор.|||Connect Gemini in AI settings to start chatting.
Чат осы сеанста сақталады. Соңғы хабарламалар Gemini-ге жіберіледі.|||Чат хранится в этом сеансе. Последние сообщения отправляются в Gemini.|||Chat stays in this session. Recent messages are sent to Gemini.
JukAI ойланып жатыр…|||JukAI думает…|||JukAI is thinking…
Сұраныс тоқтатылды. Қайта жазуға болады.|||Запрос остановлен. Можно отправить новый.|||Response stopped. You can send another message.
Броньды қарау|||Посмотреть бронь|||Review booking
Демо тариф. Бронь тек сіз растағаннан кейін жасалады.|||Демо тариф. Бронь создаётся только после вашего подтверждения.|||Demo rate. A booking is created only after you confirm.
Қолжетімділік өзгерді. Қайта іздеу жіберіңіз.|||Доступность изменилась. Повторите поиск.|||Availability has changed. Please search again.
{name} · {size} ұяшығы|||{name} · ячейка {size}|||{name} · {size} locker
{walk} минут жаяу · {free} бос ұяшық.|||{walk} мин пешком · свободных ячеек: {free}.|||{walk} min walk · {free} lockers available.
Шарттарға сай ең арзан нұсқа.|||Самый доступный вариант по вашим условиям.|||The lowest price matching your criteria.
Шарттарға сай жаяу баруға ең жақын нұсқа.|||Ближайший пешком вариант по вашим условиям.|||The nearest walking option matching your criteria.
Бюджеттен аспайды.|||В пределах бюджета.|||Within your budget.
Тәулік бойы жұмыс істейді.|||Открыто круглосуточно.|||Open around the clock.
Нақтылайық: қандай затты және неше сағатқа сақтайсыз?|||Уточните, что и на сколько часов вы хотите оставить?|||What will you store and for how many hours?
Бұл орын біздің базада жоқ.|||Такого места нет в нашей базе.|||This location is not in our database.
Осы орын, мерзім және бюджетке сай бос ұяшық табылмады. Шарттардың бірін өзгертіп көріңіз.|||Свободных ячеек по этим условиям не найдено. Попробуйте изменить место, срок или бюджет.|||No lockers match this location, duration and budget. Try changing a condition.
Бюджетті 0–10 000 000 теңге аралығында көрсетіңіз.|||Укажите бюджет от 0 до 10 000 000 тенге.|||Enter a budget between 0 and 10,000,000 tenge.
JukAI · Gemini қосу|||JukAI · Подключение Gemini|||JukAI · Connect Gemini
JukAI-ды қосу|||Подключить JukAI|||Connect JukAI
Google Gemini сұрақтарға жауап беріп, сақтау орнын табуға көмектеседі.|||Google Gemini отвечает на вопросы и помогает найти место хранения.|||Google Gemini answers questions and helps find storage.
Google AI Studio API кілті|||API-ключ Google AI Studio|||Google AI Studio API key
Gemini API кілті|||API-ключ Gemini|||Gemini API key
API кілті|||API-ключ|||API key
Модель|||Модель|||Model
Кілт осы Windows пайдаланушысына шифрланып сақталады. Жобаға және OneDrive-қа жазылмайды.|||Ключ шифруется для этого пользователя Windows. Он не записывается в проект или OneDrive.|||The key is encrypted for this Windows user. It is not saved in the project or OneDrive.
Чат хабарламалары мен локер деректері Google Gemini-ге жіберіледі. Броньдардың QR/PIN кодтары жіберілмейді.|||Сообщения чата и данные о ячейках отправляются в Google Gemini. QR/PIN-коды броней не отправляются.|||Chat messages and locker data are sent to Google Gemini. Booking QR/PIN codes are not sent.
Google AI Studio ашу|||Открыть Google AI Studio|||Open Google AI Studio
Қосылым қысқа сынақ сұранысымен тексеріледі.|||Соединение проверяется коротким тестовым запросом.|||A short test request will check the connection.
Тексеру және сақтау|||Проверить и сохранить|||Test and save
Gemini-ге сынақ сұранысы жіберілуде…|||Отправляем тестовый запрос в Gemini…|||Sending a test request to Gemini…
Қосылым бар, бірақ сынақ сұранысы дұрыс түсінілмеді. Қайта тексеріңіз.|||Подключение есть, но тестовый запрос не распознан. Повторите проверку.|||Connected, but the test request was not understood. Try again.
Кілтті жергілікті сақтау мүмкін болмады.|||Не удалось сохранить ключ локально.|||Could not save the key locally.
Кілтті сақтау Windows жүйесінде қолжетімді.|||Сохранение ключа доступно в Windows.|||Key storage is available on Windows.
Windows кілтті қорғай алмады. Кілтті қайта енгізіңіз.|||Windows не удалось защитить ключ. Введите его заново.|||Windows could not protect the key. Enter it again.
Сақталған API кілтін оқу мүмкін болмады. Қайта қосыңыз.|||Не удалось прочитать сохранённый ключ. Подключитесь заново.|||Could not read the saved API key. Reconnect.
Google AI Studio-дағы API кілтін толық енгізіңіз.|||Введите полный API-ключ из Google AI Studio.|||Enter the complete API key from Google AI Studio.
Gemini моделінің атауы дұрыс емес.|||Неверное название модели Gemini.|||Invalid Gemini model name.
ЖИ жауабы тексеруден өтпеді. Сұранысты қайта жіберіңіз.|||Ответ ИИ не прошёл проверку. Повторите запрос.|||The AI response could not be validated. Please retry.
ЖИ толық жауап бермеді. Сұранысты қайта жіберіңіз.|||ИИ не завершил ответ. Повторите запрос.|||The AI response was incomplete. Please retry.
ЖИ жауабын оқу мүмкін болмады. Сұранысты қайта жіберіңіз.|||Не удалось прочитать ответ ИИ. Повторите запрос.|||Could not read the AI response. Please retry.
API сұранысы қабылданбады. Кілт пен модельді ЖИ баптауынан тексеріңіз.|||API отклонил запрос. Проверьте ключ и модель в настройках ИИ.|||The API rejected the request. Check the key and model in AI settings.
API кілті жарамсыз. ЖИ баптауынан кілтті жаңартыңыз.|||Недействительный API-ключ. Обновите его в настройках ИИ.|||Invalid API key. Update it in AI settings.
Gemini-ге кіруге рұқсат жоқ. Кілттің жобасы мен API рұқсатын тексеріңіз.|||Нет доступа к Gemini. Проверьте проект ключа и разрешения API.|||Gemini access denied. Check the key’s project and API permissions.
Бұл Gemini моделі қолжетімсіз. ЖИ баптауынан басқа модель таңдаңыз.|||Эта модель Gemini недоступна. Выберите другую в настройках ИИ.|||This Gemini model is unavailable. Choose another in AI settings.
Gemini сұраныс лимитіне жетті. Біраздан кейін қайталаңыз немесе AI Studio квотасын тексеріңіз.|||Достигнут лимит Gemini. Повторите позже или проверьте квоту AI Studio.|||Gemini’s request limit was reached. Retry later or check the AI Studio quota.
Gemini қазір жауап бере алмады. Кейінірек қайта көріңіз.|||Gemini сейчас не отвечает. Попробуйте позже.|||Gemini could not respond. Please try again later.
Интернет байланысын тексеріп, қайта жіберіңіз.|||Проверьте интернет и повторите запрос.|||Check your internet connection and try again.
Жауап күту уақыты аяқталды. Интернетті тексеріп, қайта жіберіңіз.|||Время ожидания истекло. Проверьте интернет и повторите запрос.|||The request timed out. Check your connection and retry.
ЖИ жауабы тым үлкен. Қысқа сұраныс жіберіңіз.|||Ответ ИИ слишком большой. Отправьте короткий запрос.|||The AI response is too large. Try a shorter request.
'''
_ROWS += '''
Кіру|||Вход|||Sign in
Тіркелу|||Регистрация|||Register
Аккаунт ашу|||Создать аккаунт|||Create account
Қайта қош келдіңіз!|||С возвращением!|||Welcome back!
Телефон немесе email арқылы тіркеліңіз.|||Зарегистрируйтесь по телефону или email.|||Register with a phone number or email.
Аккаунтыңызға кіріп, жалғастырыңыз.|||Войдите в аккаунт, чтобы продолжить.|||Sign in to your account to continue.
Атыңыз|||Ваше имя|||Your name
Атыңызды енгізіңіз|||Введите ваше имя|||Enter your name
Телефон|||Телефон|||Phone
Кіру тәсілі|||Способ входа|||Sign-in method
Құпиясөз|||Пароль|||Password
Құпиясөзді қайталаңыз|||Повторите пароль|||Repeat password
Құпиясөз: кемінде 8 таңба.|||Пароль: минимум 8 символов.|||Password: at least 8 characters.
Құпиясөзді көрсету|||Показать пароль|||Show password
Жүйеге кіру|||Войти|||Sign in
Аккаунтыңыз осы қосымшада сақталады.|||Ваш аккаунт сохраняется в этом приложении.|||Your account is saved in this app.
Тіркелдіңіз! Енді аккаунтыңызға кіріңіз.|||Вы зарегистрированы! Теперь войдите в аккаунт.|||Registered! Now sign in to your account.
Құпиясөздер сәйкес келмейді.|||Пароли не совпадают.|||Passwords do not match.
Құпиясөз 8–128 таңбадан тұруы керек.|||Пароль должен содержать 8–128 символов.|||Your password must contain 8–128 characters.
Атыңызды 2–60 таңбамен енгізіңіз.|||Введите имя из 2–60 символов.|||Enter a name containing 2–60 characters.
Email мекенжайын дұрыс енгізіңіз.|||Введите корректный email.|||Enter a valid email address.
Телефон немесе email таңдаңыз.|||Выберите телефон или email.|||Choose phone or email.
Телефонды ел кодымен енгізіңіз: +7 701 123 45 67.|||Введите телефон с кодом страны: +7 701 123 45 67.|||Include the country code: +7 701 123 45 67.
Алдымен аккаунтқа кіріңіз.|||Сначала войдите в аккаунт.|||Please sign in first.
Бұл телефон немесе email тіркелген. Аккаунтқа кіріңіз.|||Этот телефон или email уже зарегистрирован. Войдите в аккаунт.|||This phone or email is already registered. Please sign in.
Телефон, email немесе құпиясөз дұрыс емес.|||Неверный телефон, email или пароль.|||Incorrect phone, email or password.
Кіру әрекеті тым көп. 30 секундтан кейін қайталаңыз.|||Слишком много попыток. Повторите через 30 секунд.|||Too many attempts. Try again in 30 seconds.
Қазіргі құпиясөз дұрыс емес.|||Неверный текущий пароль.|||Incorrect current password.
Бронь нөмірі немесе коды дұрыс емес.|||Неверный номер или код брони.|||Incorrect booking number or code.
Бронь табылмады немесе қолжетімсіз.|||Бронь не найдена или недоступна.|||Booking not found or unavailable.
Жеке аккаунт|||Личный аккаунт|||Your account
Атымды сақтау|||Сохранить имя|||Save name
Құпиясөзді өзгерту|||Изменить пароль|||Change password
Қазіргі құпиясөз|||Текущий пароль|||Current password
Жаңа құпиясөз|||Новый пароль|||New password
Құпиясөзді жаңарту|||Обновить пароль|||Update password
Ескі бронь|||Прежняя бронь|||Earlier booking
Ескі броньды аккаунтқа қосу|||Добавить прежнюю бронь|||Add an earlier booking
Бұрын жасалған броньды нөмірі және PIN коды арқылы қосыңыз.|||Добавьте прежнюю бронь по её номеру и PIN-коду.|||Add a previous booking using its number and PIN.
Бронь нөмірі|||Номер брони|||Booking number
Броньды қосу|||Добавить бронь|||Add booking
Аккаунттан шығу|||Выйти из аккаунта|||Sign out
Өзгерістер сақталды.|||Изменения сохранены.|||Changes saved.
Құпиясөз жаңартылды.|||Пароль обновлён.|||Password updated.
Бронь аккаунтыңызға қосылды.|||Бронь добавлена в ваш аккаунт.|||The booking was added to your account.
Өзіңізге ыңғайлы орынды таңдаңыз|||Выберите удобное место|||Choose a convenient location
Броньдарыңыз бір аккаунтта|||Все брони в одном аккаунте|||Your bookings in one account
JukAI әр қадамда көмектеседі|||JukAI поможет на каждом шаге|||JukAI helps at every step
'''
_ROWS += '''
Бос: {free} / {capacity}|||Свободно: {free} / {capacity}|||Free: {free} / {capacity}
Бос ұяшық жоқ|||Нет свободных ячеек|||No free lockers
Орын жоқ|||Нет мест|||Full
Бос ұяшық жоқ · 0 / {capacity}|||Нет мест · 0 / {capacity}|||No free lockers · 0 / {capacity}
Өлшем бойынша бос ұяшықтар|||Свободные ячейки по размерам|||Free compartments by size
{rate} ₸/сағ бастап|||От {rate} ₸/ч|||From {rate} ₸/h
Сақтау орнын іздеу: Бәйтерек, Керуен…|||Найти место хранения: Байтерек, Керуен…|||Find a storage location: Baiterek, Keruen…
Орын атауы бойынша карта мен тізімді сүзеді.|||Фильтрует карту и список по названию места.|||Filters the map and list by location name.
Сәлем! Қалай көмектесе аламын?|||Привет! Чем могу помочь?|||Hi! How can I help?
Жауап күтілуде…|||Ожидаем ответ…|||Waiting for a reply…
Қосылмаған|||Не подключён|||Not connected
Сұраныс орындалмады|||Не удалось выполнить запрос|||Request failed
Ұяшық нөмірі|||Номер ячейки|||Compartment number
Ұяшық табылмады.|||Ячейка не найдена.|||Compartment not found.
Бұл өлшемде бос ұяшық жоқ.|||Нет свободных ячеек этого размера.|||No free compartments of this size.
Ұяшықтың өлшемі бекітілген. Сәйкес ұяшықты таңдаңыз.|||Размер ячейки фиксирован. Выберите подходящую ячейку.|||Compartment sizes are fixed. Choose a matching compartment.
Ішкі өлшемі: {width_cm} × {height_cm} × {depth_cm} см (ені × биіктігі × тереңдігі)|||Внутри: {width_cm} × {height_cm} × {depth_cm} см (ширина × высота × глубина)|||Inside: {width_cm} × {height_cm} × {depth_cm} cm (width × height × depth)
Өлшем ұяшыққа бекітілген. Жүк ішкі өлшемдеріне сыйып, есігі жабылуы керек.|||Размер привязан к ячейке. Багаж должен помещаться внутри, а дверь — закрываться.|||Each compartment has a fixed size. Your luggage must fit inside with the door closed.
Ұяшықты таңдасаңыз, оның өлшемі мен тарифі көрсетіледі.|||Выберите ячейку, чтобы увидеть её размеры и тариф.|||Choose a compartment to see its dimensions and hourly rate.
'''

_ROWS += '''
{count} орын|||{count} мест|||{count} places
Солға бұру|||Повернуть влево|||Rotate left
Оңға бұру|||Повернуть вправо|||Rotate right
Бастапқы көрініс|||Исходный вид|||Reset view
Астананың негізгі орындары · 3D сызба · сақтау нүктелері мен тарифтер — демо.|||Главные места Астаны · 3D схема · пункты хранения и тарифы — демо.|||Astana landmarks · 3D illustration · storage points and rates are demos.
Барлық аудандар|||Все районы|||All districts
Аудан|||Район|||District
Алматы|||Алматы|||Almaty
Есіл|||Есиль|||Esil
Нұра|||Нура|||Nura
Сарайшық|||Сарайшык|||Saraishyq
Байқоңыр|||Байконур|||Baikonyr
Сарыарқа|||Сарыарка|||Saryarqa
Бүкіл қала|||Весь город|||Entire city
Демо сақтау орны|||Демо пункт хранения|||Demo storage location
Картаны кеңейту|||Развернуть карту|||Expand map
Тізімді көрсету|||Показать список|||Show list
Нақты карта · сақтау орындары мен тарифтер — демо. Қызыл нүктедегі сан — бос ұяшықтар.|||Реальная карта · пункты и тарифы — демо. Число на красной точке — свободные ячейки.|||Real map · storage locations and rates are demos. Red pins show free compartments.
{count} сақтау орны · үлкейту|||{count} пунктов · приблизить|||{count} locations · zoom in
Карта жүктелуде…|||Карта загружается…|||Loading map…
Карта үшін интернет қажет|||Для карты нужен интернет|||Internet is needed to load the map
Картаны қайта жүктеу|||Загрузить карту снова|||Retry map
Мерзімнен асқан әр басталған сағат: {rate} ₸. Затты алғанша есептеледі.|||Каждый начатый час просрочки: {rate} ₸. Начисляется до получения вещей.|||Each started overdue hour: {rate} ₸. Accrues until collection.
Мерзімі өтті|||Просрочено|||Overdue
Зат алынған уақыт|||Время получения вещей|||Collected at
№{slot} ұяшық босады.|||Ячейка №{slot} освободилась.|||Compartment #{slot} is now free.
Демо есеп. Банктен ақша алынбайды.|||Демо расчёт. Деньги с карты не списываются.|||Demo calculation. No bank payment is taken.
Мерзімі өткен бронь өзгертілмейді. Қосымша уақыт зат алынғанша есептеледі.|||Просроченную бронь нельзя изменить. Доплата начисляется до получения вещей.|||An overdue booking cannot be edited. Extra charges accrue until collection.
{free} бос ұяшық.|||Свободных ячеек: {free}.|||Free compartments: {free}.
Қашықтық есептелмеген. Орынды картадан тексеріңіз.|||Расстояние не рассчитано. Проверьте место на карте.|||Distance is not calculated. Check the location on the map.
'''

_ROWS += '''
Сағат қосу|||Добавить часы|||Add hours
Аяқтау|||Завершить|||Finish
Ұзартуды растау|||Подтвердить продление|||Confirm extension
Қосымша сағат|||Дополнительные часы|||Additional hours
Қосылатын уақыт бастапқы броньға қосылады. Кешіксеңіз, жаңа мерзім қазірден басталады.|||Дополнительные часы добавляются к брони. При просрочке новый срок начинается сейчас.|||Extra hours are added to your booking. If overdue, the new period starts now.
Бұрынғы кешігу ақысы сақталады: {fee}|||Ранее начисленная доплата сохраняется: {fee}|||Previously accrued late fee is retained: {fee}
Броньның жалпы мерзімі 72 сағаттан аспауы керек.|||Общее забронированное время не должно превышать 72 часа.|||Total booked time cannot exceed 72 hours.
Ұзартылған броньға уақытты «Сағат қосу» арқылы қосыңыз.|||Для продлённой брони используйте «Добавить часы».|||Use “Add hours” for an extended booking.
Бронь аяқталуға жақын|||Бронь скоро закончится|||Booking ends soon
Бронь аяқталуға жақын · {time}|||Бронь скоро закончится · {time}|||Booking ends soon · {time}
Бронь уақыты аяқталды|||Время брони истекло|||Booking time has ended
{name} · №{slot} ұяшық · уақытты ұзартыңыз немесе затты алыңыз.|||{name} · ячейка №{slot} · продлите время или заберите вещи.|||{name} · compartment #{slot} · extend your time or collect your items.
{name} · кешігу: {minutes} мин · қосымша: {fee}|||{name} · просрочка: {minutes} мин · доплата: {fee}|||{name} · overdue: {minutes} min · extra: {fee}
«Сағат қосу» немесе «Аяқтау» әрекетін қосымшадан таңдаңыз.|||Выберите «Добавить часы» или «Завершить» в приложении.|||Choose “Add hours” or “Finish” in the app.
Бронь {hours} сағатқа ұзартылды.|||Бронь продлена на {hours} ч.|||Booking extended by {hours} h.
Кешігу минутпен есептеледі: {rate} ₸/сағ ÷ 60. Толмаған минут жоғары, жалпы ақы теңгеге дейін дөңгелектенеді.|||Просрочка поминутно: {rate} ₸/ч ÷ 60. Неполная минута округляется вверх, итог — до ближайшего тенге.|||Late fee per minute: {rate} ₸/h ÷ 60. Partial minutes round up; the total rounds to the nearest tenge.
Қала орталығы|||Центр города|||City centre
Барлық орындар|||Все места|||All locations
'''

_ROWS += '''
Тізімді жасыру|||Скрыть список|||Hide list
Қызыл белгі — бос ұяшық саны|||Число в метке — свободные ячейки|||Marker number — free lockers
'''

TRANSLATIONS = {parts[0]: dict(zip(('kk', 'ru', 'en'), parts))
                for line in _ROWS.splitlines() if line for parts in [line.split('|||')]}
TRANSLATIONS.update({
    'Затыңыз қауіпсіз.\nУақытыңыз өзіңізде.': {'kk':'Затыңыз қауіпсіз.\nУақытыңыз өзіңізде.',
        'ru':'Вещи под защитой.\nВремя для себя.', 'en':'Your bags are safe.\nYour time is yours.'},
    'Астанада сақтау орнын табыңыз,\nбронь жасаңыз және еркін серуендеңіз.': {
        'kk':'Астанада сақтау орнын табыңыз,\nбронь жасаңыз және еркін серуендеңіз.',
        'ru':'Найдите хранение в Астане,\nзабронируйте и гуляйте налегке.',
        'en':'Find storage in Astana,\nbook a locker and explore freely.'},
})

TRANSLATIONS['Бастапқы: {base} · Қосымша: {hours} сағ / {extra}\nЖалпы: {total}'] = {
 'kk':'Бастапқы: {base} · Қосымша: {hours} сағ / {extra}\nЖалпы: {total}',
 'ru':'Бронь: {base} · Доплата: {hours} ч / {extra}\nИтого: {total}',
 'en':'Booking: {base} · Extra: {hours} h / {extra}\nTotal: {total}'}

TRANSLATIONS['Бронь: {base} · Кешігу: {minutes} мин / {extra}\nЖалпы: {total}']={
'kk':'Бронь: {base} · Кешігу: {minutes} мин / {extra}\nЖалпы: {total}',
'ru':'Бронь: {base} · Просрочка: {minutes} мин / {extra}\nИтого: {total}',
'en':'Booking: {base} · Late fee: {minutes} min / {extra}\nTotal: {total}'}
TRANSLATIONS['Қосу: {hours} сағат · {price}\nЖаңа аяқталу уақыты: {end}']={
'kk':'Қосу: {hours} сағат · {price}\nЖаңа аяқталу уақыты: {end}',
'ru':'Добавить: {hours} ч · {price}\nНовое время окончания: {end}',
'en':'Add: {hours} h · {price}\nNew end time: {end}'}

PROFILE = {
    'kk': 'JukOFF — Астана қаласындағы заттарды уақытша сақтау сервисі.\n\nАвторлар: Даурбаев Арсен, Бекжан Жасұлан.\n\nЛокерлер мен тарифтер — демо деректер. JukAI Google Gemini арқылы жұмыс істейді. Нақты локерлер мен төлем әзірге қосылмаған.',
    'ru': 'JukOFF — сервис временного хранения вещей в Астане.\n\nАвторы: Даурбаев Арсен, Бекжан Жасұлан.\n\nЯчейки и тарифы — демо данные. JukAI работает через Google Gemini. Физические ячейки и оплата пока не подключены.',
    'en': 'JukOFF — temporary luggage storage in Astana.\n\nAuthors: Arsen Daurbayev, Zhasulan Bekzhan.\n\nLockers and rates are demo data. JukAI uses Google Gemini. Physical lockers and payments are not connected yet.',
}
PLACES = {'Бәйтерек': ('Байтерек', 'Baiterek'), 'Керуен': ('Керуен', 'Keruen'),
          'Нұржол бульвары': ('Бульвар Нуржол', 'Nurzhol Boulevard'),
          'Қонаев': ('Кунаева', 'Kunayev'), 'Достық': ('Достык', 'Dostyq'),
          'Сығанақ': ('Сыганак', 'Syghanaq'), 'Мәңгілік Ел': ('Мангилик Ел', 'Mangilik El')}


PLACES.update({'Алматы':('Алматы','Almaty'),'Есіл':('Есиль','Esil'),'Нұра':('Нура','Nura'),'Сарайшық':('Сарайшык','Saraishyq'),'Байқоңыр':('Байконур','Baikonyr'),'Сарыарқа':('Сарыарка','Saryarqa')})

PLACES.update({'Хан Шатыр':('Хан Шатыр','Khan Shatyr'),'Астана Арена':('Астана Арена','Astana Arena'),
 'MEGA Silk Way':('MEGA Silk Way','MEGA Silk Way'),'Бейбітшілік сарайы':('Дворец мира','Palace of Peace'),
 'Әзірет Сұлтан мешіті':('Мечеть Хазрет Султан','Hazret Sultan Mosque'),'Қазақ елі':('Казак ели','Kazakh Eli'),
 'Қазақстан спорт сарайы':('Дворец спорта Казахстан','Kazakhstan Sports Palace'),'Көктал саябағы':('Парк Коктал','Koktal Park'),
 'Жастар сарайы':('Дворец Жастар','Youth Palace'),'Астана-1 вокзалы':('Вокзал Астана-1','Astana-1 Station'),
 'Астана Опера':('Астана Опера','Astana Opera'),'Триатлон саябағы':('Триатлон парк','Triathlon Park'),
 'Нұрлы Жол вокзалы':('Вокзал Нурлы Жол','Nurly Zhol Station'),'Ұлттық музей':('Национальный музей','National Museum'),
 'EXPO':('EXPO','EXPO'),'Нұр Әлем':('Нур Алем','Nur Alem')})

def tr(source, language='kk', **values):
    return TRANSLATIONS.get(source, {}).get(language, source).format(**values)


def place_name(name, language='kk'):
    if ' · ' in name:
        area,suffix=name.split(' · ',1);return place_name(area,language)+' · '+place_name(suffix,language)
    return PLACES[name][0 if language == 'ru' else 1] if name in PLACES and language in ('ru', 'en') else name


def translate_tree(root, language):
    """Update static widget strings in place, preserving edits, selections and chat."""
    for widget in [root, *root.findChildren(QWidget)]:
        if widget.property('conversationText'):
            continue
        properties = [('toolTip', 'setToolTip'), ('accessibleName', 'setAccessibleName'),
                      ('windowTitle', 'setWindowTitle')]
        if isinstance(widget, (QLabel, QAbstractButton)):
            properties.append(('text', 'setText'))
        if isinstance(widget, QLineEdit):
            properties.append(('placeholderText', 'setPlaceholderText'))
        if isinstance(widget, QSpinBox):
            properties.append(('suffix', 'setSuffix'))
        for getter, setter in properties:
            current = getattr(widget, getter)()
            prop = '_i18n_' + getter
            source = widget.property(prop)
            last = widget.property(prop + '_last')
            if source is None or current != last:
                source = current
            # Never reinterpret user text or a formatted, already-localized label.
            if source not in TRANSLATIONS:
                continue
            result = tr(source, language)
            getattr(widget, setter)(result)
            widget.setProperty(prop, source); widget.setProperty(prop + '_last', result)
        if isinstance(widget, QComboBox):
            for i in range(widget.count()):
                source = widget.itemData(i, Qt.ItemDataRole.UserRole + 10) or widget.itemText(i)
                if source in TRANSLATIONS:
                    widget.setItemData(i, source, Qt.ItemDataRole.UserRole + 10)
                    widget.setItemText(i, tr(source, language))
