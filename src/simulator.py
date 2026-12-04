"""Laço de simulação de eventos discretos (CPU single-core, 1 passo = 1 unidade de tempo)."""
from models import Process, Slot, Result
from algorithms import SchedulingAlgorithm


def simulate(inputs: list[Process], alg: SchedulingAlgorithm, overhead: int = 0) -> Result:
    """Roda a simulação e devolve um `Result` (linha do tempo, processos finalizados, trocas).

    Os processos recebidos não são modificados (a simulação trabalha em cópias).
    Ordem de entrada na fila de pronto:
      1) ao fim do quantum, chegadas até esse instante entram na fila;
      2) o processo preemptado paga a sobrecarga FORA da fila;
      3) chegadas durante a sobrecarga (inclusive no instante em que ela termina) entram na fila;
      4) só então o processo preemptado volta, para o fim da fila.
    """
    procs = [p.clone() for p in inputs]
    alg.validate(procs)

    pending = sorted(procs, key=lambda p: p.arrival_time)  # sort estável: respeita a ordem do arquivo
    ready: list[Process] = []
    timeline: list[Slot] = []
    finished: list[Process] = []
    t = 0
    switches = 0

    def admit(now: int) -> None:
        """Move para a fila de prontos quem chegou até `now`."""
        while pending and pending[0].arrival_time <= now:
            p = pending.pop(0)
            alg.on_arrival(p, now)
            ready.append(p)

    def waiting(now: int) -> tuple:
        """Ids na fila de prontos em `now` (inclui quem acabou de chegar durante a fatia)."""
        return tuple(q.id for q in ready) + tuple(q.id for q in pending if q.arrival_time <= now)

    admit(t)
    while len(finished) < len(procs):
        if not ready:  # CPU ociosa: o tempo avança até a próxima chegada
            timeline.append(Slot(t, "idle", None))
            t += 1
            admit(t)
            continue

        p = alg.pick(ready, t)
        ready.remove(p)
        for _ in range(min(alg.slice_for(p), p.remaining_time)):
            if p.start_time is None:
                p.start_time = t
            timeline.append(Slot(t, "exec", p.id, waiting(t)))
            p.remaining_time -= 1
            alg.on_run(p, 1)
            t += 1
        admit(t)

        if p.remaining_time == 0:
            p.completion_time = t
            finished.append(p)
            continue

        # o processo não terminou: há troca de contexto?
        if alg.charge_same:        # RR, PRIORITY, EDF, LOTERIA: paga ao fim de todo quantum (sem "pré-sorteio")
            troca = True
        else:                      # CFS: só paga se o próximo for outro processo
            ready.append(p)
            troca = alg.pick(ready, t) is not p
            ready.remove(p)
        if troca:
            switches += 1
            for _ in range(overhead):
                timeline.append(Slot(t, "overhead", p.id, waiting(t)))
                t += 1
                admit(t)                         # chegadas durante (e no fim da) sobrecarga entram antes de p
        ready.append(p)

    return Result(timeline, finished, switches)