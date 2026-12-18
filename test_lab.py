import csv
import unittest
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout
from io import StringIO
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
        self.assertEqual(analyse(r.buffer)[0], 110)
        r.receive(95)
        self.assertEqual(list(r.buffer), [115, 110, 105, 100, 95])
        self.assertEqual(analyse(r.buffer)[0], 105)

    def test_warmup(self):
        self.assertEqual(analyse([120, 110])[0], 115)

    def test_invalid(self):
        r = Receiver(lambda x: x)
        for x in [None, 'нет', True, float('nan'), float('inf'), -15, 600]:
            self.assertIsNone(r.receive(x))
        self.assertEqual(r.receive(515), 515)
        self.assertEqual(list(r.buffer), [515])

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


if __name__ == '__main__':
    unittest.main()
