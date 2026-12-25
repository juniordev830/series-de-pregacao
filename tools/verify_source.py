"""Compare and independently exercise the extracted source bundle."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from package_source import build, FILES

with TemporaryDirectory() as directory:
    root = Path(directory)
    a, b = root / "a.zip", root / "b.zip"
    build(a)
    build(b)
    contents = a.read_bytes()
    if contents != b.read_bytes():
        raise RuntimeError("source archives differ")
    src = root / "source"
    with ZipFile(a) as archive:
        if archive.testzip() is not None or archive.namelist() != sorted(FILES):
            raise RuntimeError("invalid archive")
        archive.extractall(src)
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-v"], cwd=src, check=True)
    agenda = subprocess.check_output([sys.executable, "app.py", "exemplo.json"], cwd=src)
    ics = subprocess.run(["node", "exportar-agenda.mjs"], input=agenda, cwd=src,
                         capture_output=True, check=True).stdout
    if ics.count(b"BEGIN:VEVENT") != 2 or b"DTSTART;VALUE=DATE:20261220" not in ics:
        raise RuntimeError("unexpected calendar")
    print(f"Source ZIP: {len(contents)} bytes SHA-256 {sha256(contents).hexdigest()}")
