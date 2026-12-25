"""Synthetic, local domain benchmark (no private sermons)."""
from pathlib import Path
from statistics import median
from time import perf_counter
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import run

for size in (10, 1000, 5000):
    data = {"inicio": "2026-12-25", "intervalo_semanas": 1, "bloqueios": [],
            "mensagens": [{"titulo": f"Fictícia {n}", "referencia": "A"} for n in range(size)]}
    times = []
    for _ in range(4):
        start = perf_counter()
        result = run(data)
        times.append((perf_counter() - start) * 1000)
        assert len(result["agenda"]) == size
    print(size, f"{median(times[1:]):.3f} ms")
