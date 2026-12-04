"""Métricas individuais (tabela final) e globais (resumo)."""
from dataclasses import dataclass

from models import Process, Result


@dataclass
class IndividualMetric:
    pid: str
    arrival_time: int
    burst_time: int
    deadline: int | None        # instante absoluto
    priority: int | None
    start_time: int             # primeira vez que usou a CPU
    completion_time: int
    response_time: int          # início - chegada
    turnaround_time: int        # término - chegada
    waiting_time: int           # turnaround - execução
    deadline_ok: bool | None    # None se o processo não tem deadline


@dataclass
class GlobalMetrics:
    average_turnaround_time: float
    average_waiting_time: float
    average_response_time: float
    lost_deadlines: int
    throughput: float           # processos concluídos por unidade de tempo
    total_time: int
    idle_time: int              # CPU parada sem ninguém pronto
    overhead_time: int          # tempo gasto em trocas de contexto
    idle_percent: float         # só a CPU realmente ociosa
    overhead_percent: float
    idle_with_overhead_percent: float  # ociosa + sobrecarga (o enunciado trata sobrecarga como CPU ociosa)
    preemptions: int            # vezes em que um processo saiu da CPU sem terminar (= trocas de contexto)


def individual_metrics(finished: list[Process]) -> list[IndividualMetric]:
    """Uma linha da tabela por processo, ordenada por chegada (empate: id)."""
    table = []
    for p in sorted(finished, key=lambda p: (p.arrival_time, p.id)):
        turnaround = p.completion_time - p.arrival_time
        table.append(IndividualMetric(
            pid=p.id,
            arrival_time=p.arrival_time,
            burst_time=p.burst_time,
            deadline=p.deadline,
            priority=p.priority,
            start_time=p.start_time,
            completion_time=p.completion_time,
            response_time=p.start_time - p.arrival_time,
            turnaround_time=turnaround,
            waiting_time=turnaround - p.burst_time,
            deadline_ok=None if p.deadline is None else p.completion_time <= p.deadline,
        ))
    return table


def global_metrics(table: list[IndividualMetric], result: Result) -> GlobalMetrics:
    """Médias, throughput, % de CPU ociosa e sobrecarga, preempções."""
    n = len(table)
    total = len(result.timeline)   # cada Slot é 1 u.t., então o tamanho da lista é o tempo total
    idle = sum(1 for s in result.timeline if s.kind == "idle")
    over = sum(1 for s in result.timeline if s.kind == "overhead")

    def percent(x):
        return 100.0 * x / total if total else 0.0

    return GlobalMetrics(
        average_turnaround_time=sum(m.turnaround_time for m in table) / n,
        average_waiting_time=sum(m.waiting_time for m in table) / n,
        average_response_time=sum(m.response_time for m in table) / n,
        lost_deadlines=sum(1 for m in table if m.deadline_ok is False),
        throughput=n / total if total else 0.0,
        total_time=total,
        idle_time=idle,
        overhead_time=over,
        idle_percent=percent(idle),
        overhead_percent=percent(over),
        idle_with_overhead_percent=percent(idle + over),
        preemptions=result.switches,
    )
