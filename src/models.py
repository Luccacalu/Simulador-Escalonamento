"""Modelos de dados do simulador: Process, Slot e Result."""
from dataclasses import dataclass, field


@dataclass(eq=False)
class Process:
    """Um processo. Os campos de entrada vêm do JSON; o resto é preenchido pela simulação.

    `deadline` é sempre o instante ABSOLUTO limite (o loader converte se o JSON for relativo).
    """
    id: str
    arrival_time: int
    burst_time: int
    deadline: int | None = None
    priority: int | None = None

    # estado da simulação
    remaining_time: int = field(init=False)
    start_time: int | None = field(init=False, default=None)
    completion_time: int | None = field(init=False, default=None)
    vruntime: float = field(init=False, default=0.0)       # usado só pelo CFS

    def __post_init__(self) -> None:
        if self.burst_time <= 0:
            raise ValueError(f"{self.id}: execucao deve ser > 0")
        if self.arrival_time < 0:
            raise ValueError(f"{self.id}: chegada deve ser >= 0")
        self.remaining_time = self.burst_time

    def clone(self) -> "Process":
        """Cópia limpa (sem estado de simulação) para rodar outro algoritmo."""
        return Process(self.id, self.arrival_time, self.burst_time, self.deadline, self.priority)


@dataclass(frozen=True)
class Slot:
    t: int
    kind: str
    pid: str | None
    ready: tuple = ()


@dataclass
class Result:
    """Tudo o que uma simulação produz."""
    timeline: list      # list[Slot], 1 por u.t.
    finished: list      # list[Process], com início/término preenchidos
    switches: int       # preempções = trocas de contexto
