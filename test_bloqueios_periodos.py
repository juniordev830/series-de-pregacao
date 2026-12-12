import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest


APP = Path(__file__).with_name("app.py")
DADOS = {
    "inicio": "2030-01-06",
    "intervalo_semanas": 2,
    "bloqueios": ["2030-02-03"],
    "mensagens": [
        {"titulo": "Tema fictício A", "referencia": "Caderno A"},
        {"titulo": "Tema fictício B", "referencia": "Caderno B"},
    ],
}


class BloqueioDePeriodoTest(unittest.TestCase):
    def executar(self, *args):
        return subprocess.run(
            [sys.executable, str(APP), "-", *args],
            input=json.dumps(DADOS).encode("ascii"),
            capture_output=True,
            timeout=10,
        )

    def test_soma_periodos_inclusivos_e_datas_avulsas_e_preserva_cadencia(self):
        resultado = self.executar(
            "--bloquear-periodo", "2030-01-06", "2030-01-20",
            "--bloquear-periodo", "2030-01-15", "2030-01-27",
            "--bloquear", "2030-02-17",
        )
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        agenda = json.loads(resultado.stdout)
        self.assertEqual([item["data"] for item in agenda["agenda"]], ["2030-03-03", "2030-03-17"])
        self.assertEqual(agenda["ultima_data"], "2030-03-17")

    def test_aceita_um_so_dia_e_aplica_recorte_depois_do_calculo(self):
        resultado = self.executar(
            "--bloquear-periodo", "2030-01-06", "2030-01-06",
            "--desde", "2030-02-01", "--ate", "2030-02-17", "--csv",
        )
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        linhas = list(csv.reader(io.StringIO(resultado.stdout.decode()), delimiter=";"))
        self.assertEqual(linhas[1:], [["2030-02-17", "Tema fictício B", "Caderno B"]])

    def test_rejeita_extremos_invertidos_ou_inexistentes_sem_saida(self):
        for inicio, fim, mensagem in [
            ("2030-01-20", "2030-01-06", b"anterior ou igual"),
            ("2030-01-06", "2030-02-30", b"data inexistente"),
        ]:
            with self.subTest(inicio=inicio, fim=fim):
                resultado = self.executar("--bloquear-periodo", inicio, fim)
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, b"")
                self.assertIn(mensagem, resultado.stderr)
