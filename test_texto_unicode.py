"""Verifica os dois formatos de saída com registros fictícios."""
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest


APP = Path(__file__).with_name("app.py")
MENSAGEM = {"titulo": "Esperança 🚪", "referencia": "Marcos 1:1–3"}


class TextoUnicodeCliTest(unittest.TestCase):
    def executar(self, mensagens, *opcoes):
        return subprocess.run(
            [sys.executable, str(APP), "-", *opcoes],
            input=json.dumps({
                "inicio": "2030-01-06",
                "intervalo_semanas": 1,
                "bloqueios": [],
                "mensagens": mensagens,
            }).encode("ascii"),
            capture_output=True,
            timeout=5,
        )

    def test_texto_incompleto_informa_campo_sem_imprimir_relatorio(self):
        for campo in ("titulo", "referencia"):
            for opcoes in ((), ("--csv",)):
                with self.subTest(campo=campo, opcoes=opcoes):
                    incompleta = {**MENSAGEM, campo: "Texto fictício " + chr(0xD800)}
                    resultado = self.executar([MENSAGEM, incompleta], *opcoes)
                    self.assertEqual(resultado.returncode, 2, resultado.stderr)
                    self.assertEqual(resultado.stdout, b"")
                    self.assertIn(f"mensagens[2].{campo}".encode(), resultado.stderr)
                    self.assertIn(b"UTF-8", resultado.stderr)
                    self.assertNotIn(b"Traceback", resultado.stderr)

    def test_preserva_acentos_e_caracteres_unicode_completos(self):
        resultado = self.executar([MENSAGEM])
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(json.loads(resultado.stdout)["agenda"], [
            {"data": "2030-01-06", **MENSAGEM},
        ])

        resultado = self.executar([MENSAGEM], "--csv")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        linhas = list(csv.DictReader(io.StringIO(resultado.stdout.decode("utf-8")), delimiter=";"))
        self.assertEqual(linhas, [{"data": "2030-01-06", **MENSAGEM}])
