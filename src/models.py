"""Estruturas de dados do simulador: Process, Slot e Result."""
from dataclasses import dataclass


@dataclass(eq=False)  # eq=False: dois processos só são "iguais" se forem o mesmo objeto (ready.remove(p) usa isso)
class Process:
    """Um processo. Os cinco primeiros campos vêm do JSON; o resto muda durante a simulação.

    `deadline` é sempre o instante ABSOLUTO limite (o leitor do JSON converte se ele for relativo).
    """
    id: str
    arrival_time: int
    burst_time: int
    deadline: int | None = None
    priority: int | None = None

    def __post_init__(self):
        if self.burst_time <= 0:
            raise ValueError(f"{self.id}: execucao deve ser > 0")
        if self.arrival_time < 0:
            raise ValueError(f"{self.id}: chegada deve ser >= 0")
        # estado da simulação
        self.remaining_time = self.burst_time   # quanto ainda falta executar
        self.start_time = None                  # primeira vez que usou a CPU
        self.completion_time = None             # instante em que terminou
        self.vruntime = 0.0                     # tempo virtual (só o CFS usa)

    def clone(self) -> "Process":
        """Cópia limpa (sem estado de simulação), para cada algoritmo começar do zero."""
        return Process(self.id, self.arrival_time, self.burst_time, self.deadline, self.priority)


@dataclass(frozen=True)
class Slot:
    """O que a CPU fez em 1 unidade de tempo.

    kind: "exec" (executando `pid`), "overhead" (troca de contexto, saindo `pid`) ou "idle" (ociosa).
    ready: ids que estavam esperando na fila nesse instante (usado no modo passo a passo).
    """
    t: int
    kind: str
    pid: str | None
    ready: tuple = ()


@dataclass
class Result:
    """Tudo o que uma simulação produz."""
    timeline: list   # lista de Slot, um por unidade de tempo
    finished: list   # lista de Process, já com início e término preenchidos
    switches: int    # quantas vezes um processo saiu da CPU sem terminar (preempções = trocas de contexto)
