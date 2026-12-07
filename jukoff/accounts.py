"""Local accounts; passwords are salted hashes, sessions stay in memory."""
import hashlib
import hmac
import re
import secrets
import sqlite3
import time
from datetime import datetime

ITERATIONS = 600_000


def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), bytes.fromhex(salt), ITERATIONS)
    return f'pbkdf2_sha256${ITERATIONS}${salt}${digest.hex()}'


def password_matches(password, encoded):
    try:
        algorithm, count, salt, expected = encoded.split('$')
        if algorithm != 'pbkdf2_sha256' or not 600_000 <= int(count) <= 2_000_000:
            return False
        actual = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), bytes.fromhex(salt), int(count))
        return hmac.compare_digest(actual, bytes.fromhex(expected))
    except (ValueError, TypeError):
        return False


def valid_password(password):
    if not isinstance(password, str) or not 8 <= len(password) <= 128 or not password.strip():
        raise ValueError('Құпиясөз 8–128 таңбадан тұруы керек.')


def valid_name(name):
    name = name.strip()
    if not 2 <= len(name) <= 60 or any(ord(c) < 32 for c in name):
        raise ValueError('Атыңызды 2–60 таңбамен енгізіңіз.')
    return name


def normalized_email(email):
    email = email.strip().casefold()
    if len(email) > 254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email):
        raise ValueError('Email мекенжайын дұрыс енгізіңіз.')
    return email


def normalized_login(value, kind='email'):
    if kind == 'email':
        return normalized_email(value)
    if kind != 'phone':
        raise ValueError('Телефон немесе email таңдаңыз.')
    value = re.sub(r'[\s()\-]', '', value)
    if len(value) == 11 and value.startswith('8'):
        value = '+7' + value[1:]
    elif len(value) == 10 and value.startswith('7'):
        value = '+7' + value
    elif len(value) == 11 and value.startswith('7'):
        value = '+' + value
    if not re.fullmatch(r'\+[1-9][0-9]{7,14}', value):
        raise ValueError('Телефонды ел кодымен енгізіңіз: +7 701 123 45 67.')
    return value


class Accounts:
    def init_accounts(self):
        self._user_id = None
        self.db.executescript('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY, name TEXT NOT NULL,
                login TEXT NOT NULL UNIQUE COLLATE NOCASE,
                login_kind TEXT NOT NULL CHECK(login_kind IN ('email','phone')),
                password_hash TEXT NOT NULL, created TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS login_attempts (
                email TEXT PRIMARY KEY, failures INTEGER NOT NULL DEFAULT 0,
                blocked_until REAL NOT NULL DEFAULT 0);
        ''')
        # Keep historical anonymous bookings intact, with no automatic ownership grant.
        columns = {row['name'] for row in self.db.execute('PRAGMA table_info(bookings)')}
        with self.db:
            if 'user_id' not in columns:
                self.db.execute('ALTER TABLE bookings ADD COLUMN user_id INTEGER REFERENCES users(id)')
            self.db.execute('CREATE INDEX IF NOT EXISTS bookings_owner ON bookings(user_id,created)')

    @property
    def user(self):
        if self._user_id is None:
            return None
        row = self.db.execute('SELECT id,name,login,login_kind,created FROM users WHERE id=?', (self._user_id,)).fetchone()
        return dict(row) if row else None

    def require_user(self):
        if self.user is None:
            raise ValueError('Алдымен аккаунтқа кіріңіз.')
        return self._user_id

    def register(self, name, login, password, kind='email'):
        name, login = valid_name(name), normalized_login(login, kind)
        valid_password(password)
        encoded = password_hash(password)
        try:
            with self.db:
                cursor = self.db.execute('INSERT INTO users(name,login,login_kind,password_hash,created) VALUES(?,?,?,?,?)',
                    (name, login, kind, encoded, datetime.now().isoformat(timespec='seconds')))
        except sqlite3.IntegrityError:
            raise ValueError('Бұл телефон немесе email тіркелген. Аккаунтқа кіріңіз.') from None
        # Registration is deliberately not a login; the user enters credentials again.
        return cursor.lastrowid

    def login(self, email, password, kind='email'):
        self._user_id = None
        email = normalized_login(email, kind)
        if not isinstance(password, str) or len(password) > 128:
            raise ValueError('Телефон, email немесе құпиясөз дұрыс емес.')
        now = time.time()
        attempt = self.db.execute('SELECT * FROM login_attempts WHERE email=?', (email,)).fetchone()
        if attempt and attempt['blocked_until'] > now:
            raise ValueError('Кіру әрекеті тым көп. 30 секундтан кейін қайталаңыз.')
        row = self.db.execute('SELECT * FROM users WHERE login=? AND login_kind=?', (email,kind)).fetchone()
        # Equal-cost verification also for an unknown email.
        encoded = row['password_hash'] if row else f'pbkdf2_sha256${ITERATIONS}$' + '00' * 16 + '$' + '00' * 32
        verified = password_matches(password, encoded)
        if not row or not verified:
            failures = (attempt['failures'] if attempt and not attempt['blocked_until'] else 0) + 1
            with self.db:
                self.db.execute('DELETE FROM login_attempts WHERE email=?', (email,))
                self.db.execute('INSERT INTO login_attempts VALUES(?,?,?)',
                    (email, failures, now + 30 if failures >= 5 else 0))
            raise ValueError('Телефон, email немесе құпиясөз дұрыс емес.')
        with self.db:
            self.db.execute('DELETE FROM login_attempts WHERE email=?', (email,))
        self._user_id = row['id']
        return self.user

    def logout(self):
        self._user_id = None

    def update_name(self, name):
        uid, name = self.require_user(), valid_name(name)
        with self.db:
            self.db.execute('UPDATE users SET name=? WHERE id=?', (name, uid))

    def change_password(self, current, new):
        uid = self.require_user()
        valid_password(new)
        encoded = self.db.execute('SELECT password_hash FROM users WHERE id=?', (uid,)).fetchone()[0]
        if len(current) > 128 or not password_matches(current, encoded):
            raise ValueError('Қазіргі құпиясөз дұрыс емес.')
        with self.db:
            self.db.execute('UPDATE users SET password_hash=? WHERE id=?', (password_hash(new), uid))

    def claim_legacy_booking(self, bid, code):
        uid = self.require_user()
        row = self.db.execute('SELECT * FROM bookings WHERE id=? AND user_id IS NULL', (bid.strip().upper(),)).fetchone()
        if not row or not (secrets.compare_digest(str(code), row['pin']) or
                           secrets.compare_digest(str(code), 'jukoff://' + row['token'])):
            raise ValueError('Бронь нөмірі немесе коды дұрыс емес.')
        with self.db:
            changed = self.db.execute('UPDATE bookings SET user_id=? WHERE id=? AND user_id IS NULL', (uid, row['id']))
            if changed.rowcount != 1:
                raise ValueError('Бронь нөмірі немесе коды дұрыс емес.')
        return row['id']
