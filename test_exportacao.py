from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parent


@unittest.skipUnless(shutil.which("node"), "requer Node.js")
class ExportacaoTest(unittest.TestCase):
    def exportar(self, dados):
        return subprocess.run(
            ["node", ROOT / "exportar-agenda.mjs"], input=dados, capture_output=True,
        )

    def test_agenda_real_com_bloqueio(self):
        dados = subprocess.check_output([sys.executable, ROOT / "app.py", ROOT / "exemplo.json"])
        resultado = self.exportar(dados)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        datas = [linha for linha in resultado.stdout.splitlines()
                 if linha.startswith(b"DTSTART;VALUE=DATE:")]
        self.assertEqual(datas, [b"DTSTART;VALUE=DATE:20261206", b"DTSTART;VALUE=DATE:20261220"])
        def ids(saida):
            return [linha for linha in saida.replace(b"\r\n ", b"").splitlines()
                    if linha.startswith(b"UID:")]
        self.assertEqual(len(set(ids(resultado.stdout))), 2)
        self.assertEqual(ids(resultado.stdout), ids(self.exportar(dados).stdout))

    def test_texto_longo_e_quebras_nao_criam_propriedades(self):
        titulo = "João " * 30 + "A,B;C\\D\r\nEND:VEVENT"
        dados = {"agenda": [{"data": "2028-02-29", "titulo": titulo, "referencia": "João 15"}]}
        resultado = self.exportar(json.dumps(dados).encode())
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        linhas = resultado.stdout.split(b"\r\n")
        self.assertTrue(all(len(linha) <= 75 for linha in linhas))
        texto = resultado.stdout.decode()
        self.assertIn(r"A\,B\;C\\D\nEND:VEVENT", texto.replace("\r\n ", ""))
        self.assertEqual(linhas.count(b"END:VEVENT"), 1)

    def test_agenda_vazia_e_data_invalida(self):
        vazio = self.exportar(b'{"agenda":[]}')
        self.assertEqual(vazio.returncode, 0)
        self.assertNotIn(b"BEGIN:VEVENT", vazio.stdout)
        erro = self.exportar(b'{"agenda":[{"data":"2026-02-30","titulo":"A","referencia":"B"}]}')
        self.assertEqual(erro.returncode, 2)
        self.assertEqual(erro.stdout, b"")

    def test_evento_repetido_nao_produz_calendario_parcial(self):
        original = {
            "data": "2026-12-20", "titulo": "Título fictício A", "referencia": "Referência A",
        }
        other = {**original, "titulo": "Título fictício B"}
        agenda = {"agenda": [original, other, dict(original)]}
        failed = self.exportar(json.dumps(agenda).encode())
        self.assertEqual(failed.returncode, 2, failed.stderr)
        self.assertEqual(failed.stdout, b"")
        self.assertIn("Evento 3: repetido; primeira ocorrência no evento 1.".encode(), failed.stderr)
        self.assertNotIn(b"Traceback", failed.stderr)

        restored = self.exportar(json.dumps({"agenda": [original, other]}).encode())
        self.assertEqual(restored.returncode, 0, restored.stderr)
        unfolded = restored.stdout.replace(b"\r\n ", b"")
        self.assertEqual(unfolded.count(b"BEGIN:VEVENT"), 2)
        self.assertEqual(unfolded.count(b"DTSTART;VALUE=DATE:20261220"), 2)
        ids = [line for line in unfolded.splitlines() if line.startswith(b"UID:")]
        self.assertEqual(len(set(ids)), 2)
        # The UID uses the same UTF-8 JSON representation as the original exporter.
        for line, item in zip(ids, (original, other)):
            payload = json.dumps([item["data"], item["titulo"], item["referencia"]],
                                 ensure_ascii=False, separators=(",", ":")).encode()
            self.assertEqual(line, b"UID:" + sha256(payload).hexdigest().encode() + b"@series-de-pregacao")
