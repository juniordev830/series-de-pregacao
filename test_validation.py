import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from app import run

ROOT = Path(__file__).resolve().parent

class InputValidationTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "exemplo.json").read_text(encoding="utf-8"))

    def test_root_must_be_object(self):
        for value in (None, [], "texto", 3, True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                run(value)

    def test_valid_input_is_not_mutated(self):
        original = copy.deepcopy(self.data)
        run(self.data)
        self.assertEqual(self.data, original)

    def test_inicio_and_bloqueios_require_extended_calendar_dates(self):
        for field in ('inicio', 'bloqueios'):
            for date_value in ('20261206', '2026-W49-7', '2026-12-6', '2026-02-29'):
                with self.subTest(field=field, date=date_value), self.assertRaisesRegex(ValueError, field):
                    data = copy.deepcopy(self.data)
                    data[field] = [date_value] if field == 'bloqueios' else date_value
                    run(data)

    def test_bissexto_with_outer_spaces_is_still_accepted(self):
        self.data['inicio'] = ' 2028-02-29 '
        self.assertEqual(run(self.data)['agenda'][0]['data'], '2028-02-29')

    def test_cli_rejects_compact_date_before_creating_json_or_csv(self):
        self.data['inicio'] = '20261206'
        for options in ([], ['--csv']):
            with self.subTest(options=options):
                result = subprocess.run(
                    [sys.executable, str(ROOT / 'app.py'), '-', *options],
                    input=json.dumps(self.data), capture_output=True, text=True, check=False,
                )
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, '')
                self.assertIn('AAAA-MM-DD', result.stderr)

    def test_invalid_json_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "invalid.json"
            path.write_text('{"incompleto":', encoding="utf-8")
            result = subprocess.run([sys.executable, str(ROOT / "app.py"), str(path)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)

    def test_missing_file_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run([sys.executable, str(ROOT / "app.py"), str(Path(tmp) / "missing.json")], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)

    def test_collection_requires_objects(self):
        for value in ({}, None, "", 42, [None], ["texto"], [[]], [True]):
            with self.subTest(value=value):
                data = copy.deepcopy(self.data)
                data['mensagens'] = value
                with self.assertRaises(ValueError):
                    run(data)

    def test_invalid_collection_cli(self):
        self.data['mensagens'] = {}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "invalid.json"
            path.write_text(json.dumps(self.data), encoding="utf-8")
            result = subprocess.run([sys.executable, str(ROOT / "app.py"), str(path)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)
