"""Gera os resultados do trabalho (rode na raiz do projeto: python gerar_saidas.py).

Para cada caso público roda os 7 algoritmos e grava em out/:
    <caso>_<ALG>.png   Gantt          <caso>_<ALG>.log   log + tabela + resumo
    <caso>_comparacao.txt             tabela comparativa (modo ALL)
e escreve docs/RESULTADOS.md (tabelas por caso).
"""
import contextlib
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from algorithms import ALGORITHMS, make_algorithm 
from cli import main
from io_utils import load_input
from metrics import individual_metrics, global_metrics
from simulator import simulate

CASOS = [
    ("caso1", "Caso base do enunciado (sem memória virtual)"),
    ("caso_ociosidade", "Caso com ociosidade: processos chegam espaçados"),
    ("caso_prova", "Questão da prova: 4 processos, deadlines relativos"),
]


def metricas(cfg, nome):
    alg = make_algorithm(nome, cfg.quantum, cfg.granularity)
    result = simulate(cfg.processes, alg, cfg.overhead)
    return global_metrics(individual_metrics(result.finished), result)


def tabela_md(linhas, cabecalho):
    out = ["| " + " | ".join(cabecalho) + " |", "|" + "|".join("---" for _ in cabecalho) + "|"]
    out += ["| " + " | ".join(str(c) for c in l) + " |" for l in linhas]
    return "\n".join(out)


def destaques(res):
    menor = lambda f: min(res, key=lambda r: f(r[1]))
    t, e = menor(lambda g: g.average_turnaround_time), menor(lambda g: g.average_waiting_time)
    sem = [n for n, g in res if g.lost_deadlines == 0]
    pior = max(res, key=lambda r: r[1].overhead_percent)
    return [f"- Menor turnaround médio: **{t[0]}** ({t[1].average_turnaround_time:.2f}); "
            f"menor espera média: **{e[0]}** ({e[1].average_waiting_time:.2f}).",
            "- Sem nenhum deadline estourado: " + (", ".join(sem) if sem else "nenhum algoritmo") + ".",
            f"- Maior sobrecarga de contexto: **{pior[0]}** ({pior[1].overhead_percent:.1f}% do tempo total)."]


def sensibilidade(caso):
    """RR x quantum e CFS x granularidade: mostra o compromisso fatia curta x sobrecarga."""
    cfg = load_input(str(ROOT / "casos" / f"{caso}.json"))
    linhas = []
    for nome, atributo, valores in (("RR", "quantum", (1, 2, 3, 5)), ("CFS", "granularity", (1, 2, 3, 5))):
        for v in valores:
            setattr(cfg, atributo, v)
            g = metricas(cfg, nome)
            linhas.append([nome, f"{atributo}={v}", f"{g.average_turnaround_time:.2f}",
                           f"{g.average_response_time:.2f}", g.lost_deadlines,
                           f"{g.overhead_percent:.1f}", g.preemptions])
    return tabela_md(linhas, ["algoritmo", "parâmetro", "turnaround", "resposta", "estouros",
                              "sobrecarga%", "preempções"])


def main_saidas():
    (ROOT / "out").mkdir(exist_ok=True)
    (ROOT / "docs").mkdir(exist_ok=True)
    md = ["# Resultados dos casos públicos\n",
          "Gerado por `python gerar_saidas.py`. Gantt e logs completos de cada algoritmo estão em `out/`.\n",
          "Legenda das colunas: turnaround = término - chegada; "
          "espera = turnaround - execução; resposta = início - chegada; ocioso% = CPU parada sem "
          "ninguém pronto; sobrecarga% = tempo em troca de contexto; preempções = trocas de contexto.\n"]
    for caso, titulo in CASOS:
        entrada = ROOT / "casos" / f"{caso}.json"
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["--alg", "ALL", "--input", str(entrada), "--gantt", str(ROOT / "out" / f"{caso}.png"),
                       "--log", str(ROOT / "out" / f"{caso}.log")])
        assert rc == 0, caso
        comparacao = buf.getvalue().split("=== COMPARAÇÃO ===\n")[1]
        (ROOT / "out" / f"{caso}_comparacao.txt").write_text(comparacao, encoding="utf-8")

        cfg = load_input(str(entrada))
        res = [(n, metricas(cfg, n)) for n in ALGORITHMS]
        md += [f"## {titulo}\n", f"Arquivo: `casos/{caso}.json` - quantum={cfg.quantum}, "
               f"sobrecarga={cfg.overhead}\n"]
        md.append(tabela_md([[p.id, p.arrival_time, p.burst_time,
                              "-" if p.deadline is None else p.deadline,
                              "-" if p.priority is None else p.priority] for p in cfg.processes],
                            ["id", "chegada", "execucao", "deadline (abs.)", "prioridade"]))
        md.append("")
        cab = ["algoritmo", "turnaround", "espera", "resposta", "estouros", "throughput", "ocioso%",
               "sobrecarga%", "preempções"]
        md.append(tabela_md([[n, f"{g.average_turnaround_time:.2f}", f"{g.average_waiting_time:.2f}",
                              f"{g.average_response_time:.2f}", g.lost_deadlines, f"{g.throughput:.4f}",
                              f"{g.idle_percent:.1f}", f"{g.overhead_percent:.1f}", g.preemptions]
                             for n, g in res], cab))
        md += ["", *destaques(res), ""]
        if caso in ("caso1", "caso_prova"):
            md += ["**Sensibilidade** (efeito do quantum no RR e da fatia granular no CFS):\n",
                   sensibilidade(caso), ""]
        md.append("Gantt: " + ", ".join(f"[{n}](../out/{caso}_{n}.png)" for n in ALGORITHMS) + "\n")
        if caso == "caso1":
            md += [f"![Gantt RR](../out/{caso}_RR.png)\n", f"![Gantt CFS](../out/{caso}_CFS.png)\n"]
    (ROOT / "docs" / "RESULTADOS.md").write_text("\n".join(md), encoding="utf-8")
    print("Saídas geradas em out/ e docs/RESULTADOS.md")


if __name__ == "__main__":
    main_saidas()
