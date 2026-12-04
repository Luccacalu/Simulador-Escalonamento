"""Entrada (JSON) e saída textual (log, tabela, resumo, passo a passo)."""
import json
import os
from collections import defaultdict
from dataclasses import dataclass

from models import Process, Result
from metrics import IndividualMetric, GlobalMetrics


@dataclass
class Config:
    processes: list[Process]
    quantum: int = 2
    overhead: int = 0
    seed: int = 42          # semente do sorteio do algoritmo LOTERIA
    granularity: int = 1    # CFS: fatia granular, em u.t.


# ----------------------------------------------------------------------------- entrada

def _int(value, name: str, minimum: int | None = None) -> int:
    """Garante que `value` é inteiro (bool não vale) e, se pedido, >= minimum."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} deve ser inteiro")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} deve ser >= {minimum}")
    return value


def check_config(cfg: Config) -> Config:
    """Valida os parâmetros globais (ao ler o JSON e depois das sobrescritas da linha de comando)."""
    _int(cfg.quantum, "quantum", 1)
    _int(cfg.overhead, "sobrecarga_contexto", 0)
    _int(cfg.seed, "seed")
    _int(cfg.granularity, "granularidade_cfs", 1)
    return cfg


def _ler_processo(d, relative: bool) -> Process:
    """Converte um processo do JSON (dicionário) em Process, validando os campos."""
    if not isinstance(d, dict):
        raise ValueError('cada elemento de "processos" deve ser um objeto')
    for campo in ("id", "chegada", "execucao"):
        if campo not in d:
            raise ValueError(f"cada processo deve conter id, chegada e execucao (faltou {campo})")

    pid = d["id"]
    if isinstance(pid, bool) or not isinstance(pid, (int, str)):
        raise ValueError("id do processo deve ser texto ou inteiro")
    pid = str(pid)

    arrival = _int(d["chegada"], f"{pid}: chegada", 0)
    burst = _int(d["execucao"], f"{pid}: execucao", 1)

    deadline = d.get("deadline")
    if deadline is not None:
        deadline = _int(deadline, f"{pid}: deadline", 0)
        if relative:
            deadline += arrival   # relativo: o prazo real é chegada + deadline

    priority = d.get("prioridade")
    if priority is not None:
        priority = _int(priority, f"{pid}: prioridade", 1)

    return Process(pid, arrival, burst, deadline, priority)


def load_input(path: str) -> Config:
    """Lê o JSON no formato do enunciado (chegada, execucao, deadline, prioridade).

    Campos do bônus de memória virtual (`custo_disco`, `num_paginas`) são aceitos e ignorados.

    O `deadline` do JSON é RELATIVO à chegada (padrão da disciplina): o prazo absoluto é
    chegada + deadline, e a conversão é feita aqui. Com `"deadline_relativo": false` o valor do
    JSON já é o instante absoluto e não é alterado.
    """
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("o conteúdo raiz do JSON deve ser um objeto")
    if not isinstance(data.get("processos"), list) or not data["processos"]:
        raise ValueError('o JSON deve conter "processos" como uma lista não vazia')

    relative = data.get("deadline_relativo", True)
    if not isinstance(relative, bool):
        raise ValueError("deadline_relativo deve ser true ou false")

    procs = [_ler_processo(d, relative) for d in data["processos"]]
    if len({p.id for p in procs}) != len(procs):
        raise ValueError("ids de processo duplicados no JSON")

    return check_config(Config(
        processes=procs,
        quantum=data.get("quantum", 2),
        overhead=data.get("sobrecarga_contexto", 0),
        seed=data.get("seed", 42),
        granularity=data.get("granularidade_cfs", 1),
    ))


# ----------------------------------------------------------------------------- saída

def describe_slot(s, with_queue: bool = False) -> str:
    """Uma linha de log para 1 u.t. (com a fila de prontos, no modo passo a passo)."""
    if s.kind == "exec":
        text = f"Tempo {s.t}: CPU com Processo {s.pid}"
    elif s.kind == "overhead":
        text = f"Tempo {s.t}: CPU em sobrecarga de contexto (saindo {s.pid})"
    else:
        text = f"Tempo {s.t}: CPU ociosa"
    if with_queue:
        text += "   | fila: " + (", ".join(s.ready) if s.ready else "-")
    return text


def timeline_lines(result: Result, with_queue: bool = False) -> list[str]:
    """Uma linha por u.t."""
    return [describe_slot(s, with_queue) for s in result.timeline]


def _alinhar(rows: list[list]) -> str:
    """Monta uma tabela de texto com as colunas alinhadas à direita."""
    widths = [max(len(str(r[i])) for r in rows) for i in range(len(rows[0]))]
    return "\n".join("  ".join(str(c).rjust(w) for c, w in zip(r, widths)) for r in rows)


def format_table(table: list[IndividualMetric]) -> str:
    rows = [["id", "chegada", "execucao", "deadline", "prioridade", "inicio", "termino",
             "espera", "turnaround", "deadline_ok?"]]
    for m in table:
        ok = "-" if m.deadline_ok is None else ("sim" if m.deadline_ok else "NAO (estourou)")
        rows.append([m.pid, m.arrival_time, m.burst_time,
                     "-" if m.deadline is None else m.deadline,
                     "-" if m.priority is None else m.priority,
                     m.start_time, m.completion_time, m.waiting_time, m.turnaround_time, ok])
    return _alinhar(rows)


def format_intervals(result: Result) -> str:
    """Intervalos em que cada processo esteve na CPU (os 'inicio(s)' da tabela)."""
    spans = defaultdict(list)   # pid -> lista de [inicio, fim]
    for s in result.timeline:
        if s.kind != "exec":
            continue
        if spans[s.pid] and spans[s.pid][-1][1] == s.t:   # continua o intervalo anterior
            spans[s.pid][-1][1] = s.t + 1
        else:                                             # começa um intervalo novo
            spans[s.pid].append([s.t, s.t + 1])
    ordem = sorted(result.finished, key=lambda p: (p.arrival_time, p.id))
    lines = ["Execuções (inicio-fim):"]
    for p in ordem:
        lines.append(f"  {p.id}: " + ", ".join(f"{a}-{b}" for a, b in spans[p.id]))
    return "\n".join(lines)


def _dots(label: str, value) -> str:
    return (label + " ").ljust(25, ".") + f" {value}"


def format_summary(g: GlobalMetrics) -> str:
    lines = [
        _dots("Turnaround médio", f'{g.average_turnaround_time:.2f}'),
        _dots("Espera média", f"{g.average_waiting_time:.2f}"),
        _dots("Resposta média (inicio)", f"{g.average_response_time:.2f}   (início - chegada)"),
        _dots("Deadlines estourados", g.lost_deadlines),
        _dots("Throughput", f"{g.throughput:.4f} processos/u.t."),
        _dots("CPU ociosa", f"{g.idle_time} u.t. ({g.idle_percent:.1f}%)"),
        _dots("Sobrecarga de contexto", f"{g.overhead_time} u.t. ({g.overhead_percent:.1f}%)"),
        _dots("Ociosa + sobrecarga", f"{g.idle_time + g.overhead_time} u.t. "
                                      f"({g.idle_with_overhead_percent:.1f}%)"),
        _dots("Preempções", g.preemptions),
        _dots("Trocas de contexto", g.preemptions),
        _dots("Tempo total", f"{g.total_time} u.t."),
    ]
    return "\n".join(lines)


def format_comparison(results: list) -> str:
    """Tabela comparativa do modo ALL. `results`: lista de (nome, GlobalMetrics)."""
    rows = [["algoritmo", "turnaround", "espera", "resposta", "estouros", "throughput",
             "ocioso%", "sobrecarga%", "preempcoes"]]
    for name, g in results:
        rows.append([name, f"{g.average_turnaround_time:.2f}", f"{g.average_waiting_time:.2f}",
                     f"{g.average_response_time:.2f}", g.lost_deadlines, f"{g.throughput:.4f}",
                     f"{g.idle_percent:.1f}", f"{g.overhead_percent:.1f}", g.preemptions])
    return _alinhar(rows)


def write_log(path: str, lines: list[str], report: str) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n\n" + report + "\n")
