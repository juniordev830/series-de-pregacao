"""Regression tests for damaged or excessive standalone calendar reports."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parent


@unittest.skipUnless(shutil.which("node"), "requer Node.js")
class CalendarIntegrityTest(unittest.TestCase):
    def export(self, payload):
        return subprocess.run(["node", ROOT / "exportar-agenda.mjs"],
                              input=payload, capture_output=True, timeout=10)

    def test_invalid_utf8_surrogates_and_year_zero_are_rejected(self):
        for field, value in (("titulo", "\ud800"), ("referencia", "\udc00"),
                             ("data", "0000-01-01"), ("titulo", "fictício\u009b")):
            event = {"data": "2026-12-25", "titulo": "Fictício", "referencia": "A"}
            event[field] = value
            with self.subTest(field=field, value=value):
                result = self.export(json.dumps({"agenda": [event]}).encode())
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
        result = self.export(b'{"agenda":[{"data":"2026-12-25","titulo":"\xff","referencia":"A"}]}')
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b"")

    def test_report_size_boundary_and_private_syntax_error(self):
        limit = 8 * 1024 * 1024
        base = b'{"agenda":[]}'
        for size in (limit - 1, limit, limit + 1):
            with self.subTest(size=size):
                result = self.export(base + b" " * (size - len(base)))
                self.assertEqual(result.returncode, 0 if size <= limit else 2)
                if size > limit:
                    self.assertEqual(result.stdout, b"")
                    self.assertIn(b"8 MiB", result.stderr)
        bad = self.export(b'PRIVATE_FIXTURE_MARKER')
        self.assertEqual(bad.returncode, 2)
        self.assertNotIn(b"PRIVATE_FIXTURE_MARKER", bad.stderr)

    def test_python_calendar_uses_same_control_validation(self):
        import sys
        for field in ("titulo", "referencia"):
            event = {"titulo": "Fictício", "referencia": "A"}
            event[field] = "Fictício\u009b"
            source = {"inicio": "2026-12-25", "intervalo_semanas": 1,
                      "bloqueios": [], "mensagens": [event]}
            result = subprocess.run([sys.executable, ROOT / "app.py", "-"],
                                    input=json.dumps(source).encode(),
                                    capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")

    def test_csv_bom_and_whitespace_formula(self):
        from relatorio_csv import celula
        for value in ("\ufeff =A1", " \ufeff＝A1", "\ufeff\ttexto"):
            self.assertEqual(celula(value), "'" + value)
