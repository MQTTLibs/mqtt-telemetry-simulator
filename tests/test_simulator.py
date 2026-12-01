import contextlib
import io
import json
import unittest

from mqtt_telemetry_simulator import readings
from mqtt_telemetry_simulator.__main__ import main


class SimulatorTests(unittest.TestCase):
    def test_seed_and_bounds(self):
        values = list(readings(2, 3, 11))
        self.assertEqual(values, list(readings(2, 3, 11)))
        self.assertNotEqual(values, list(readings(2, 3, 12)))
        self.assertEqual(len(values), 6)
        self.assertEqual([v['sequence'] for v in values], [0, 0, 1, 1, 2, 2])
        for value in values:
            self.assertTrue(18 <= value['temperature_c'] <= 30)
            self.assertTrue(30 <= value['humidity_pct'] <= 70)

    def test_jsonl_cli(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(main(['--dry-run', '--devices', '2', '--count', '2']), 0)
        rows = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0]['topic'], 'lab/sensors/sensor-001/telemetry')
        self.assertEqual(rows[-1]['payload']['sequence'], 1)

    def test_reject_invalid_cli(self):
        for args in (['--devices', '0'], ['--count', '-1'], ['--interval', 'nan'],
                     ['--interval', '-1'], ['--port', '0'], ['--prefix', 'a/#'],
                     ['--prefix', ''], ['--ca-file', 'ca.pem']):
            with self.subTest(args=args), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as exc:
                    main(['--dry-run'] + args)
                self.assertEqual(exc.exception.code, 1)
