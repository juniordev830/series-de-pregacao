"""Build a deterministic local source archive of explicitly selected files."""
import argparse
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    ".github/workflows/testes.yml", "README.md", "CHANGELOG.md", "VERSION",
    "app.py", "exportar-agenda.mjs", "relatorio_csv.py", "exemplo.json",
    "docs/ENGENHARIA_REVERSA.md", "docs/specs/bloqueios-avulsos.md",
    "docs/specs/eventos-repetidos-na-exportacao.md", "test_app.py",
    "test_bloqueios_avulsos.py", "test_bloqueios_periodos.py",
    "test_calendar_limits.py", "test_exportacao.py", "test_exportacao_integridade.py",
    "test_janela_agenda.py", "test_json_size_limit.py", "test_periodos_arquivo.py",
    "test_saida_csv.py", "test_stdin.py", "test_texto_unicode.py", "test_validation.py",
    "tools/package_source.py", "tools/verify_source.py", "tools/benchmark.py",
)


def build(output):
    assets = []
    for name in sorted(FILES):
        path = ROOT / name
        if not path.is_file() or path.resolve() != path:
            raise ValueError(f"expected a regular source file: {name}")
        assets.append((name, path.read_bytes()))
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "x", compression=ZIP_STORED) as archive:
        for name, data in assets:
            info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)


if __name__ == "__main__":
    version = (ROOT / "VERSION").read_text().strip()
    if version != "0.1.1":
        raise ValueError("unsupported source version")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / f"series-de-pregacao-{version}-source.zip")
    build(parser.parse_args().output)
