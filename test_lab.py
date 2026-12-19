import sqlite3
from storage import connect, get_measurements, save_measurement
from crypto import load_cipher, encrypt, decrypt
from cryptography.fernet import Fernet
import unittest
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout
from io import StringIO
from adc import encode, decode, STEP, MAX_CODE
from integrity import checksum
from main import run
from sensor import read_weight, mass
from receiver import Receiver, ticks
from processing import analyse


class LabTests(unittest.TestCase):
    def test_variant(self):
        self.assertAlmostEqual(read_weight(1), 119.4 + 1.75 * 0.5877852522924731)

    def test_events(self):
        self.assertAlmostEqual(read_weight(15) - mass(15), 18)
        self.assertAlmostEqual(mass(45) - mass(44), 29.4)

    def test_buffer(self):
        r = Receiver(lambda x: x)
        for x in [120, 115, 110, 105, 100]:
            r.receive(x)
        self.assertAlmostEqual(analyse(r.buffer)[0], 110, delta=STEP/2)
        r.receive(95)
        self.assertEqual(list(r.buffer), [decode(encode(v)) for v in (115, 110, 105, 100, 95)])
        self.assertAlmostEqual(analyse(r.buffer)[0], 105, delta=STEP/2)

    def test_warmup(self):
        self.assertEqual(analyse([120, 110])[0], 115)

    def test_invalid(self):
        r = Receiver(lambda x: x)
        for x in [None, 'нет', True, float('nan'), float('inf'), -15, 600]:
            self.assertIsNone(r.receive(x))
        self.assertAlmostEqual(r.receive(515)[2], 515, delta=STEP/2)
        self.assertEqual(list(r.buffer), [decode(encode(515))])

    def test_limits(self):
        self.assertEqual(analyse([100]), (100, 20, False))
        self.assertTrue(analyse([99])[2])
        self.assertEqual(analyse([515])[1], 100)
        self.assertEqual(analyse([-1])[1], 0)

    def test_timing(self):
        start = time.monotonic()
        elapsed = [time.monotonic()-start for t in ticks(4)]
        for i, value in enumerate(elapsed):
            self.assertAlmostEqual(value, i, delta=0.25)

    def test_session(self):
        with TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            run(61, False, Path(tmp))
            with connect(Path(tmp)) as db:
                rows = get_measurements(db, load_cipher(Path(tmp)))
            self.assertEqual([x['time_s'] for x in rows], list(range(61)))
            self.assertEqual([x['time_s'] for x in rows if x['low']], list(range(37,45)))


    def test_adc_bounds(self):
        self.assertEqual(encode(-2), 0)
        self.assertEqual(encode(550), 4095)
        for code in (-1, 4096):
            with self.assertRaises(ValueError):
                decode(code)

    def test_all_codes(self):
        for code in range(MAX_CODE + 1):
            self.assertEqual(encode(decode(code)), code)

    def test_quantization_error(self):
        for i in range(6001):
            x = read_weight(i / 100)
            self.assertLessEqual(abs(decode(encode(x)) - x), STEP / 2 + 1e-12)

    def test_crc(self):
        r = Receiver(read_weight)
        code = encode(120)
        crc = checksum(0, code)
        self.assertIsNotNone(r.accept(0, code, crc))
        self.assertIsNone(r.accept(0, code ^ 1, crc))
        self.assertIsNone(r.accept(1, code, crc))
        self.assertIsNone(r.accept(0, code, crc ^ 1))
        self.assertEqual(len(r.buffer), 1)

    def test_quantized_average(self):
        r = Receiver(read_weight)
        for t in range(16):
            r.receive(t)
        expected = sum(decode(encode(read_weight(t))) for t in range(11, 16)) / 5
        self.assertAlmostEqual(analyse(r.buffer)[0], expected)


class StorageTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        with redirect_stdout(StringIO()):
            self.session = run(4, False, self.folder)
        self.cipher = load_cipher(self.folder)

    def test_tables(self):
        with connect(self.folder) as db:
            names = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            self.assertEqual(names, {'users', 'feeders', 'sensors', 'measurements'})
            self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(), [])

    def test_links(self):
        with connect(self.folder) as db, self.assertRaises(sqlite3.IntegrityError):
            save_measurement(db, self.cipher, dict(sensor_id=99, measured_at='2026-01-01'))

    def test_blob(self):
        with connect(self.folder) as db:
            token = db.execute('SELECT encrypted_data FROM measurements').fetchone()[0]
            self.assertIsInstance(token, bytes)
            self.assertNotIn(b'raw_g', token)
            self.assertEqual(decrypt(self.cipher, token)['raw_g'], 120)

    def test_round_trip(self):
        data = dict(raw_g=96.14, mean_g=98.99, low=True)
        self.assertEqual(decrypt(self.cipher, encrypt(self.cipher, data)), data)

    def test_wrong_key(self):
        (self.folder / 'secrets/feeder.key').write_bytes(Fernet.generate_key())
        with self.assertRaises(ValueError):
            run(1, False, self.folder)

    def test_missing_key(self):
        key = self.folder / 'secrets/feeder.key'
        key.unlink()
        with self.assertRaises(ValueError):
            run(1, False, self.folder)
        self.assertFalse(key.exists())

    def test_damaged_token(self):
        with connect(self.folder) as db:
            db.execute("UPDATE measurements SET encrypted_data=? WHERE id=1", (b'damaged',))
            with self.assertRaises(ValueError):
                get_measurements(db, self.cipher)

    def test_metadata(self):
        with connect(self.folder) as db:
            db.execute("UPDATE measurements SET measured_at='2026-01-01' WHERE id=1")
            with self.assertRaises(ValueError):
                get_measurements(db, self.cipher)

    def test_period(self):
        with connect(self.folder) as db:
            times = [x[0] for x in db.execute('SELECT measured_at FROM measurements ORDER BY id')]
            rows = get_measurements(db, self.cipher, 1, times[1], times[3])
            self.assertEqual([r['time_s'] for r in rows], [1, 2])
            self.assertEqual(get_measurements(db, self.cipher, 2), [])

    def test_restart(self):
        with redirect_stdout(StringIO()):
            second = run(2, False, self.folder)
        with connect(self.folder) as db:
            all_rows = get_measurements(db, self.cipher)
            self.assertEqual(len(all_rows), 6)
            self.assertEqual(all_rows[0]['session'], self.session)
            latest = get_measurements(db, self.cipher, latest=True)
            self.assertEqual([x['session'] for x in latest], [second, second])
            self.assertEqual(db.execute('SELECT COUNT(*) FROM sensors').fetchone()[0], 1)


if __name__ == '__main__':
    unittest.main()
