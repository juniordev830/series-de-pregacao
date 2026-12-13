import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parent


class PeriodosArquivoTest(unittest.TestCase):
    def executar(self, periodos, *args):
        entrada = json.loads((ROOT / "exemplo.json").read_text(encoding="utf-8"))
        entrada["periodos_bloqueados"] = periodos
        return subprocess.run(
            [sys.executable, ROOT / "app.py", "-", *args],
            input=json.dumps(entrada), capture_output=True, encoding="utf-8",
        )

    def test_periodos_do_arquivo_e_da_cli_se_somam(self):
        resultado = self.executar(
            [{"inicio": "2026-12-06", "fim": "2026-12-13"}],
            "--bloquear-periodo", "2026-12-20", "2026-12-20",
            "--desde", "2027-01-01", "--csv",
        )
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        linhas = list(csv.reader(io.StringIO(resultado.stdout), delimiter=";"))
        self.assertEqual([linha[0] for linha in linhas[1:]], ["2027-01-03"])

    def test_periodos_fora_de_ordem_sobrepostos_preservam_a_cadencia(self):
        resultado = self.executar([
            {"inicio": "2026-12-20", "fim": "2026-12-27"},
            {"inicio": "2026-12-06", "fim": "2026-12-20"},
            {"inicio": "2026-12-13", "fim": "2026-12-13"},
        ])
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        dados = json.loads(resultado.stdout)
        self.assertEqual(
            [item["data"] for item in dados["agenda"]], ["2027-01-03", "2027-01-10"]
        )
        self.assertEqual(dados["ultima_data"], "2027-01-10")

    def test_periodos_invalidos_informam_posicao_sem_saida_parcial(self):
        for periodos, mensagem in [
            (None, "periodos_bloqueados"),
            ([{"inicio": "2026-12-20", "fim": "2026-12-06"}],
             "periodos_bloqueados[1]"),
            ([{"inicio": "2026-12-20"}], "periodos_bloqueados[1].fim"),
            ([{"inicio": "2026-02-30", "fim": "2026-12-20"}],
             "periodos_bloqueados[1].inicio"),
            ([[]], "periodos_bloqueados[1]"),
        ]:
            with self.subTest(periodos=periodos):
                resultado = self.executar(periodos)
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, "")
                self.assertIn(mensagem, resultado.stderr)


if __name__ == "__main__":
    unittest.main()
