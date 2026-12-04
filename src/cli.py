"""Linha de comando.

Exemplo:
  python main.py --alg LOTERIA --input casos/caso1.json --gantt out/caso1.png --log out/caso1.log --seed 42 --delay 150
  python main.py --alg ALL --input casos/caso1.json --gantt out/caso1.png      (roda todos e compara)
"""
import argparse
import os
import sys
import time

from algorithms import ALGORITHMS, make_algorithm
from simulator import simulate
from metrics import individual_metrics, global_metrics
from io_utils import (load_input, check_config, format_table, format_intervals, format_summary,
                      format_comparison, timeline_lines, write_log)
from gantt import draw_gantt


def _with_suffix(path: str, alg: str) -> str:
    base, ext = os.path.splitext(path)
    return f"{base}_{alg}{ext}"


def _ensure_dir(path: str) -> None:
    if os.path.dirname(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)


def run_one(cfg, alg_name, gantt, log, delay_ms, many):
    """Simula um algoritmo, imprime o relatório e grava Gantt/log. Devolve (nome, métricas globais)."""
    alg = make_algorithm(alg_name, cfg.quantum, cfg.granularity, cfg.seed)
    result = simulate(cfg.processes, alg, cfg.overhead)
    table = individual_metrics(result.finished)
    summary = global_metrics(table, result)

    params = [f"quantum={cfg.quantum}", f"sobrecarga={cfg.overhead}"]
    if alg.name == "CFS":
        params.append(f"granularidade={cfg.granularity}")
    if alg.name == "LOTERIA":
        params.append(f"seed={cfg.seed}")
    header = "  ".join(params)
    report = "\n\n".join([f"=== {alg.name} ===\n{header}", format_table(table),
                          format_intervals(result), format_summary(summary)])

    if delay_ms:  # modo passo a passo: mostra cada evento com atraso, depois o relatório
        print(f"\n=== {alg.name} (passo a passo) ===")
        for line in timeline_lines(result, with_queue=True):
            print(line, flush=True)
            time.sleep(delay_ms / 1000)
    print("\n" + report + "\n")

    if gantt:
        out = _with_suffix(gantt, alg.name) if many else gantt
        _ensure_dir(out)
        draw_gantt(result, f"Gantt - {alg.name} ({header.replace('  ', ', ')})", out)
        print(f"Gantt salvo em {out}")
    if log:
        out = _with_suffix(log, alg.name) if many else log
        write_log(out, timeline_lines(result), report)
        print(f"Log salvo em {out}")
    return alg.name, summary


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="simso", description="Simulador de escalonamento de processos")
    ap.add_argument("--alg", required=True,
                    help=" | ".join(ALGORITHMS) + " | ALL   (FIFO = FCFS, AUTORAL = LOTERIA)")
    ap.add_argument("--input", required=True, help="arquivo JSON de entrada")
    ap.add_argument("--gantt", help="caminho do PNG do Gantt (com ALL vira caso_ALG.png)")
    ap.add_argument("--log", help="caminho do arquivo de log (com ALL vira caso_ALG.log)")
    ap.add_argument("--seed", type=int, help="semente do sorteio da LOTERIA (sobrescreve o JSON; padrão 42)")
    ap.add_argument("--quantum", type=int, help="sobrescreve o quantum do JSON")
    ap.add_argument("--overhead", type=int, help="sobrescreve sobrecarga_contexto do JSON")
    ap.add_argument("--granularidade", type=int, help="sobrescreve a fatia granular do CFS (padrão 1)")
    ap.add_argument("--delay", type=int, default=0,
                    help="modo passo a passo: atraso em ms entre eventos (ex.: 150)")
    return ap


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)

    try:
        cfg = load_input(args.input)
        for attr, value in (("quantum", args.quantum), ("overhead", args.overhead),
                            ("granularity", args.granularidade), ("seed", args.seed)):
            if value is not None:
                setattr(cfg, attr, value)
        check_config(cfg)
    except (OSError, ValueError, KeyError, TypeError) as e:  # JSON inválido também é ValueError
        print(f"Erro: {e}", file=sys.stderr)
        return 1

    names = list(ALGORITHMS) if args.alg.upper() == "ALL" else [args.alg.upper()]
    many = len(names) > 1
    results = []
    for n in names:
        try:
            results.append(run_one(cfg, n, args.gantt, args.log, args.delay, many))
        except (OSError, ValueError) as e:
            if not many:
                print(f"Erro: {e}", file=sys.stderr)
                return 1
            print(f"Aviso: {n} ignorado ({e})", file=sys.stderr)  # ALL segue com os demais

    if not results:
        return 1
    if many:
        print("=== COMPARAÇÃO ===\n" + format_comparison(results))
    return 0