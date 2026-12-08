import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent
DADOS = {
    "inicio": "2030-01-06",
    "intervalo_semanas": 1,
    "bloqueios": ["2030-01-13"],
    "mensagens": [
        {"titulo": "Encontro à sombra da figueira", "referencia": "Caderno inventado, A"},
        {"titulo": "Trilha de papel", "referencia": "Caderno inventado, B"},
    ],
}
ENTRADA = json.dumps(DADOS, ensure_ascii=False).encode()


class BloqueiosAvulsosTest(unittest.TestCase):
    def executar(self, origem, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "app.py"), origem, *args],
            input=ENTRADA if origem == "-" else b"",
            capture_output=True,
            timeout=10,
        )

    def test_soma_datas_avulsas_aos_bloqueios_sem_editar_o_arquivo(self):
        with tempfile.TemporaryDirectory() as pasta:
            origem = Path(pasta) / "serie-ficticia.json"
            origem.write_bytes(ENTRADA)
            resultado = self.executar(
                str(origem), "--bloquear", "2030-01-06", "--bloquear", "2030-01-20",
                "--bloquear", "2030-01-20",
            )
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            self.assertEqual(
                [item["data"] for item in json.loads(resultado.stdout)["agenda"]],
                ["2030-01-27", "2030-02-03"],
            )
            self.assertEqual(origem.read_bytes(), ENTRADA)
            normal = self.executar(str(origem))
            self.assertEqual(normal.returncode, 0, normal.stderr)
            self.assertEqual(json.loads(normal.stdout)["ultima_data"], "2030-01-20")

    def test_aplica_janela_depois_do_bloqueio_da_entrada_padrao_em_csv(self):
        resultado = self.executar(
            "-", "--bloquear", "2030-01-06", "--desde", "2030-01-27",
            "--ate", "2030-01-27", "--csv",
        )
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        linhas = list(csv.reader(io.StringIO(resultado.stdout.decode()), delimiter=";"))
        self.assertEqual(linhas[1:], [["2030-01-27", "Trilha de papel", "Caderno inventado, B"]])

    def test_data_avulsa_invalida_nao_emite_agenda(self):
        resultado = self.executar("-", "--bloquear", "2030-02-30")
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(resultado.stdout, b"")
        self.assertIn(b"--bloquear: data inexistente", resultado.stderr)
