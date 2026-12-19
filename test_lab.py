import csv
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
            path = run(61, False, Path(tmp))
            with path.open(encoding='utf-8-sig') as f:
                rows = list(csv.DictReader(f, delimiter=';'))
            self.assertEqual([float(x['time_s']) for x in rows], list(range(61)))
            self.assertEqual(rows[40]['low'], '1')
            self.assertEqual(rows[-1]['low'], '0')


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


if __name__ == '__main__':
    unittest.main()
