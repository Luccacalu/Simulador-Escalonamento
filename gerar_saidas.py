"""Gera os Gantt, logs e comparações de todos os algoritmos (rode na raiz: python gerar_saidas.py).

Para cada caso da lista CASOS roda os 7 algoritmos e grava em out/:
    <caso>_<ALG>.png   Gantt          <caso>_<ALG>.log   log + tabela + resumo
    <caso>_comparacao.txt             tabela comparativa (modo ALL)
"""
import contextlib
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from cli import main

CASOS = ["caso1", "caso_ociosidade", "caso_professor"]


def main_saidas():
    (ROOT / "out").mkdir(exist_ok=True)
    for caso in CASOS:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["--alg", "ALL", "--input", str(ROOT / "casos" / f"{caso}.json"),
                       "--gantt", str(ROOT / "out" / f"{caso}.png"),
                       "--log", str(ROOT / "out" / f"{caso}.log")])
        assert rc == 0, caso
        comparacao = buf.getvalue().split("=== COMPARAÇÃO ===\n")[1]
        (ROOT / "out" / f"{caso}_comparacao.txt").write_text(comparacao, encoding="utf-8")
    print("Saídas geradas em out/")


if __name__ == "__main__":
    main_saidas()