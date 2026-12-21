import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parent


class JanelaAgendaTest(unittest.TestCase):
    def executar(self, *args):
        return subprocess.run(
            [sys.executable, ROOT / "app.py", ROOT / "exemplo.json", *args],
            capture_output=True, encoding="utf-8",
        )

    def test_janela_inclusiva_sem_recalcular_datas(self):
        relatorio = self.executar("--desde", "2026-12-13", "--ate", "2026-12-20")
        self.assertEqual(relatorio.returncode, 0, relatorio.stderr)
        dados = json.loads(relatorio.stdout)
        self.assertEqual([item["data"] for item in dados["agenda"]], ["2026-12-20"])
        self.assertEqual(dados["ultima_data"], "2026-12-20")
        ate = self.executar("--ate", "2026-12-06")
        self.assertEqual(ate.returncode, 0, ate.stderr)
        self.assertEqual(json.loads(ate.stdout)["ultima_data"], "2026-12-06")

    def test_csv_restringe_datas_e_json_vazio_nao_tem_ultima_data(self):
        csv_saida = self.executar("--desde", "2026-12-20", "--csv")
        self.assertEqual(csv_saida.returncode, 0, csv_saida.stderr)
        registros = list(csv.DictReader(io.StringIO(csv_saida.stdout), delimiter=";"))
        self.assertEqual(len(registros), 1)
        self.assertIn("2026-12-20", registros[0].values())
        vazio = self.executar("--desde", "2026-12-21")
        self.assertEqual(vazio.returncode, 0, vazio.stderr)
        self.assertEqual(json.loads(vazio.stdout), {"agenda": [], "ultima_data": None})

    def test_datas_inexistentes_e_intervalo_invertido(self):
        for args, msg in [
            (("--ate", "2026-02-30"), "--ate"),
            (("--desde", "2026-12-20", "--ate", "2026-12-19"), "anterior"),
        ]:
            with self.subTest(args=args):
                resultado = self.executar(*args)
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, "")
                self.assertIn(msg, resultado.stderr)

    def test_so_datas_preserva_bloqueios_e_recorte_sem_expor_conteudo(self):
        resultado = self.executar("--so-datas", "--bloquear", "2026-12-06", "--ate", "2026-12-20")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(json.loads(resultado.stdout), {
            "agenda": [{"data": "2026-12-20"}], "ultima_data": "2026-12-20",
        })
        vazio = self.executar("--so-datas", "--desde", "2026-12-21")
        self.assertEqual(vazio.returncode, 0, vazio.stderr)
        self.assertEqual(json.loads(vazio.stdout), {"agenda": [], "ultima_data": None})

    def test_so_datas_e_csv_sao_incompativeis(self):
        resultado = self.executar("--so-datas", "--csv")
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(resultado.stdout, "")
        self.assertIn("not allowed with argument", resultado.stderr)
