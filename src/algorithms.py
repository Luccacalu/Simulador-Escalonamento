"""Algoritmos de escalonamento.

Cada algoritmo decide duas coisas:
    - pick(ready, t): qual processo da fila de prontos executa agora (sem efeitos colaterais,
                      exceto na LOTERIA, que consome um sorteio a cada chamada);
    - slice_for(p):   por quantas unidades de tempo ele executa antes de a CPU reavaliar.

Regras de sobrecarga (aplicadas pelo simulador, ver simulator.py):
    - não preemptivos (FCFS, SJF): rodam até o fim, sem sobrecarga;
    - preemptivos com quantum (RR, PRIORITY, EDF, LOTERIA): ao fim de cada quantum, se o processo
      não terminou, paga-se a sobrecarga, mesmo que o mesmo processo continue (charge_same=True);
    - CFS: fatia curta (granularidade); só paga sobrecarga ao trocar de processo (charge_same=False);
    - quando um processo termina, ou no primeiro despacho, não há sobrecarga.
"""
import random

from models import Process


class SchedulingAlgorithm:
    name = "BASE"
    preemptive = False
    charge_same = True  # cobra sobrecarga ao fim do quantum mesmo se o próximo for o mesmo processo

    def __init__(self, quantum: int = 2) -> None:
        self.quantum = quantum

    def validate(self, processes: list[Process]) -> None:
        """Levanta ValueError se faltar algum atributo exigido pelo algoritmo."""

    def pick(self, ready: list[Process], t: int) -> Process:
        raise NotImplementedError

    def slice_for(self, p: Process) -> int:
        return self.quantum if self.preemptive else p.remaining_time

    # chamado quando um processo entra na fila de prontos pela primeira vez (CFS usa)
    def on_arrival(self, p: Process, t: int) -> None:
        pass

    # chamado depois de cada unidade executada (CFS usa)
    def on_run(self, p: Process, units: int) -> None:
        pass


def _first_min(ready: list[Process], key) -> Process:
    # min() devolve o primeiro mínimo: empates são resolvidos pela ordem da fila
    return min(ready, key=key)


class FCFS(SchedulingAlgorithm):
    """FIFO / FCFS não preemptivo: quem chegou primeiro executa até o fim."""
    name = "FCFS"

    def pick(self, ready, t):
        return _first_min(ready, lambda p: p.arrival_time)


class SJF(SchedulingAlgorithm):
    """Não preemptivo: entre os prontos, o menor tempo de execução total."""
    name = "SJF"

    def pick(self, ready, t):
        return _first_min(ready, lambda p: (p.burst_time, p.arrival_time))


class RoundRobin(SchedulingAlgorithm):
    """Fila circular: o primeiro da fila executa um quantum e volta para o fim."""
    name = "RR"
    preemptive = True

    def pick(self, ready, t):
        return ready[0]


class Priority(SchedulingAlgorithm):
    """Prioridade preemptiva (1 = maior prioridade). Reavalia a cada quantum."""
    name = "PRIORITY"
    preemptive = True

    def validate(self, processes):
        for p in processes:
            if p.priority is None:
                raise ValueError(f"Processo {p.id} sem prioridade (obrigatória no algoritmo PRIORITY)")

    def pick(self, ready, t):
        return _first_min(ready, lambda p: (p.priority, p.arrival_time))


class EDF(SchedulingAlgorithm):
    """Earliest Deadline First: menor deadline. Reavalia a cada quantum."""
    name = "EDF"
    preemptive = True

    def validate(self, processes):
        for p in processes:
            if p.deadline is None:
                raise ValueError(f"Processo {p.id} sem deadline (obrigatório no algoritmo EDF)")

    def pick(self, ready, t):
        return _first_min(ready, lambda p: (p.deadline, p.arrival_time))


class CFS(SchedulingAlgorithm):
    """CFS-Sim: menor vruntime executa; vruntime += Δt * 1.25^(prioridade-1).

    - ao chegar: vruntime = tempo atual;
    - sem quantum fixo: a fatia é `granularity` (padrão 1 u.t.) e a preempção acontece assim que
      outro processo tem vruntime menor (a fatia efetiva "emerge" do reequilíbrio dos vruntimes);
    - sobrecarga só quando troca de processo.
    """
    name = "CFS"
    preemptive = True
    charge_same = False

    def __init__(self, quantum: int = 2, granularity: int = 1) -> None:
        super().__init__(quantum)
        self.granularity = granularity

    @staticmethod
    def weight(priority: int | None) -> float:
        return 1.25 ** ((priority if priority is not None else 1) - 1)

    def slice_for(self, p):
        return self.granularity

    def on_arrival(self, p, t):
        p.vruntime = float(t)

    def on_run(self, p, units):
        p.vruntime += units * self.weight(p.priority)

    def pick(self, ready, t):
        return _first_min(ready, lambda p: (p.vruntime, p.arrival_time))


class Lottery(SchedulingAlgorithm):
    """Algoritmo autoral: escalonamento por loteria.

    - cada processo recebe bilhetes: 100 // prioridade (prioridade 1 = 100 bilhetes, 2 = 50,
      4 = 25, ...; mínimo 1). Sem prioridade, conta como prioridade 1;
    - a cada quantum, sorteia-se um bilhete entre todos os da fila de prontos e o dono executa;
    - quem tem mais bilhetes ganha mais vezes, mas todo processo pronto tem chance (sem inanição);
    - o sorteio usa a semente (`--seed` ou `seed` do JSON): mesma semente, mesmo resultado.
    """
    name = "LOTERIA"
    preemptive = True
    TICKETS_BASE = 100

    def __init__(self, quantum: int = 2, seed: int = 42) -> None:
        super().__init__(quantum)
        self.rng = random.Random(seed)

    @classmethod
    def tickets(cls, p: Process) -> int:
        return max(1, cls.TICKETS_BASE // (p.priority or 1))

    def pick(self, ready, t):
        sorteado = self.rng.randrange(sum(self.tickets(p) for p in ready))  # bilhete vencedor
        for p in ready:
            sorteado -= self.tickets(p)
            if sorteado < 0:
                return p


# os 7 algoritmos do trabalho, na ordem usada pelo modo ALL
ALGORITHMS = {
    "FCFS": FCFS,
    "SJF": SJF,
    "RR": RoundRobin,
    "PRIORITY": Priority,
    "EDF": EDF,
    "CFS": CFS,
    "LOTERIA": Lottery,
}
ALIASES = {"FIFO": "FCFS", "AUTORAL": "LOTERIA"}


def make_algorithm(name: str, quantum: int = 2, granularity: int = 1, seed: int = 42) -> SchedulingAlgorithm:
    key = ALIASES.get(name.upper(), name.upper())
    if key not in ALGORITHMS:
        opcoes = ", ".join(list(ALGORITHMS) + list(ALIASES))
        raise ValueError(f"Algoritmo desconhecido: {name}. Opções: {opcoes} ou ALL")
    if key == "CFS":
        return CFS(quantum=quantum, granularity=granularity)
    if key == "LOTERIA":
        return Lottery(quantum=quantum, seed=seed)
    return ALGORITHMS[key](quantum=quantum)