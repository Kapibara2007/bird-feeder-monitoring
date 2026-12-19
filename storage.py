import sqlite3
from contextlib import contextmanager
from pathlib import Path
from crypto import encrypt, decrypt, load_cipher

ROOT = Path(__file__).resolve().parent


def add_user(db, name):
    return db.execute('INSERT INTO users(name) VALUES (?)', (name,)).lastrowid


def add_feeder(db, user, place):
    return db.execute('INSERT INTO feeders(user_id,location) VALUES (?,?)',
                      (user, place)).lastrowid


def add_sensor(db, feeder, serial):
    return db.execute('INSERT INTO sensors(feeder_id,serial_no) VALUES (?,?)',
                      (feeder, serial)).lastrowid


def init_db(db):
    db.executescript((ROOT / 'schema.sql').read_text(encoding='utf-8'))
    with db:
        if not db.execute('SELECT 1 FROM users LIMIT 1').fetchone():
            user = add_user(db, 'Пользователь 1')
            feeder = add_feeder(db, user, 'Двор')
            add_sensor(db, feeder, 'WEIGHT-001')


@contextmanager
def connect(folder=ROOT, create=False):
    path = folder / 'data' / 'feeder.db'
    if not create and not path.is_file():
        raise ValueError('Сначала запустите python main.py')
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    try:
        db.execute('PRAGMA foreign_keys = ON')
        if create:
            init_db(db)
        yield db
    finally:
        db.close()


def unpack(cipher, row):
    i, sensor, stamp, token = row
    data = decrypt(cipher, token)
    if data['sensor_id'] != sensor or data['measured_at'] != stamp:
        raise ValueError(f'Нарушена привязка данных в записи {i}')
    return dict(data, id=i)


def writer_cipher(db, folder):
    last = db.execute('SELECT * FROM measurements ORDER BY id DESC LIMIT 1').fetchone()
    cipher = load_cipher(folder, allow_create=last is None)
    if last:
        unpack(cipher, last)
    return cipher


def save_measurement(db, cipher, data):
    with db:
        return db.execute('INSERT INTO measurements(sensor_id,measured_at,encrypted_data) VALUES (?,?,?)',
                          (data['sensor_id'], data['measured_at'], encrypt(cipher, data))).lastrowid


def get_measurements(db, cipher, sensor=1, start=None, end=None, latest=False):
    query = 'SELECT * FROM measurements WHERE sensor_id=?'
    args = [sensor]
    if start:
        query += ' AND measured_at>=?'
        args.append(start)
    if end:
        query += ' AND measured_at<?'
        args.append(end)
    rows = []
    for row in db.execute(query + ' ORDER BY id DESC', args):
        data = unpack(cipher, row)
        if latest and rows and rows[0]['session'] != data['session']:
            break
        rows.append(data)
    return rows[::-1]
