"""Laço de simulação (CPU de um núcleo, cada passo = 1 unidade de tempo)."""
import random

from models import Slot, Result
from algorithms import resolver_nome, validar, escolher, tamanho_da_fatia, peso_cfs


def simulate(inputs, nome, quantum=2, overhead=0, granularity=1, seed=42) -> Result:
    """Simula o algoritmo `nome` e devolve um Result (linha do tempo, processos finalizados, trocas).

    Os processos recebidos não são modificados (a simulação trabalha em cópias).

    Regras de sobrecarga de contexto:
      - quando um processo termina, ou no primeiro despacho, não há sobrecarga;
      - FCFS e SJF rodam até o fim, então nunca pagam;
      - RR, PRIORITY, EDF e LOTERIA pagam ao fim de TODO quantum em que o processo não terminou,
        mesmo que ele continue executando logo em seguida;
      - CFS só paga quando o processo que vai executar é diferente do atual.

    Ordem de entrada na fila de prontos (quando um processo não termina o quantum):
      1) chegadas até o fim do quantum entram na fila;
      2) o processo preemptado paga a sobrecarga FORA da fila;
      3) chegadas durante a sobrecarga (inclusive no instante em que ela termina) entram na fila;
      4) só então o processo preemptado volta, para o fim da fila.
    """
    nome = resolver_nome(nome)
    procs = [p.clone() for p in inputs]
    validar(nome, procs)
    rng = random.Random(seed)   # só a LOTERIA sorteia; mesma semente = mesmo resultado

    pending = sorted(procs, key=lambda p: p.arrival_time)  # ainda não chegaram (sort estável: mantém a ordem do arquivo)
    ready = []       # fila de prontos
    finished = []
    timeline = []
    t = 0
    switches = 0

    def admit(now):
        """Move para a fila de prontos quem chegou até `now`."""
        while pending and pending[0].arrival_time <= now:
            p = pending.pop(0)
            if nome == "CFS":
                p.vruntime = float(now)   # regra do CFS: ao chegar, vruntime = tempo atual
            ready.append(p)

    def waiting(now):
        """Ids que estão esperando em `now` (a fila + quem acabou de chegar durante a fatia)."""
        return tuple(q.id for q in ready) + tuple(q.id for q in pending if q.arrival_time <= now)

    admit(t)
    while len(finished) < len(procs):
        # 1) Fila vazia: CPU ociosa, o tempo avança 1 u.t.
        if not ready:
            timeline.append(Slot(t, "idle", None))
            t += 1
            admit(t)
            continue

        # 2) O algoritmo escolhe quem executa
        p = escolher(nome, ready, rng)
        ready.remove(p)

        # 3) Executa a fatia (ou até terminar), 1 u.t. por vez
        fatia = min(tamanho_da_fatia(nome, p, quantum, granularity), p.remaining_time)
        for _ in range(fatia):
            if p.start_time is None:
                p.start_time = t
            timeline.append(Slot(t, "exec", p.id, waiting(t)))
            p.remaining_time -= 1
            if nome == "CFS":
                p.vruntime += peso_cfs(p.priority)   # vruntime += Δt * w(prioridade), com Δt = 1
            t += 1
        admit(t)

        # 4) Terminou: anota o término e segue (sem sobrecarga)
        if p.remaining_time == 0:
            p.completion_time = t
            finished.append(p)
            continue

        # 5) Não terminou: há troca de contexto?
        if nome == "CFS":
            # só troca se outro processo tem vruntime menor (testa com p de volta na fila)
            ready.append(p)
            troca = escolher(nome, ready, rng) is not p
            ready.remove(p)
        else:
            troca = True

        if troca:
            switches += 1
            for _ in range(overhead):
                timeline.append(Slot(t, "overhead", p.id, waiting(t)))
                t += 1
                admit(t)   # chegadas durante (e no fim da) sobrecarga entram antes de p
        ready.append(p)

    return Result(timeline, finished, switches)
