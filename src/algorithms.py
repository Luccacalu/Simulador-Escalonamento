"""Regras dos 7 algoritmos de escalonamento.

Cada algoritmo responde a duas perguntas:
    1. escolher(): quem da fila de prontos executa agora?
    2. tamanho_da_fatia(): por quantas unidades de tempo ele executa antes de a CPU decidir de novo?

O laço que repete isso (fila, sobrecarga, CPU ociosa) está em simulator.py.

Resumo:
    FCFS      menor chegada; roda até o fim (não preemptivo)
    SJF       menor tempo de execução total; roda até o fim (não preemptivo)
    RR        primeiro da fila; roda um quantum
    PRIORITY  menor número de prioridade (1 = maior); roda um quantum
    EDF       menor deadline; roda um quantum
    CFS       menor vruntime; roda 1 fatia granular (padrão 1 u.t.)
    LOTERIA   sorteio ponderado por bilhetes (autoral); roda um quantum
Em todos, empate = quem chegou primeiro (e, persistindo, quem está antes na fila).
"""

# os 7 algoritmos na ordem usada pelo modo ALL
ALGORITHMS = ["FCFS", "SJF", "RR", "PRIORITY", "EDF", "CFS", "LOTERIA"]
ALIASES = {"FIFO": "FCFS", "AUTORAL": "LOTERIA"}

TICKETS_BASE = 100  # LOTERIA: bilhetes = 100 // prioridade


def resolver_nome(nome: str) -> str:
    """Converte para maiúsculas e troca apelidos (FIFO, AUTORAL) pelo nome oficial."""
    chave = ALIASES.get(nome.upper(), nome.upper())
    if chave not in ALGORITHMS:
        opcoes = ", ".join(ALGORITHMS + list(ALIASES))
        raise ValueError(f"Algoritmo desconhecido: {nome}. Opções: {opcoes} ou ALL")
    return chave


def validar(nome: str, processos: list) -> None:
    """EDF precisa de deadline e PRIORITY precisa de prioridade em todos os processos."""
    for p in processos:
        if nome == "PRIORITY" and p.priority is None:
            raise ValueError(f"Processo {p.id} sem prioridade (obrigatória no algoritmo PRIORITY)")
        if nome == "EDF" and p.deadline is None:
            raise ValueError(f"Processo {p.id} sem deadline (obrigatório no algoritmo EDF)")


def peso_cfs(priority: int | None) -> float:
    """w(prioridade) = 1.25 ** (prioridade - 1). Prioridade 1 pesa 1.0; prioridade 3 pesa 1.5625."""
    return 1.25 ** ((priority if priority is not None else 1) - 1)


def bilhetes(p) -> int:
    """LOTERIA: 100 // prioridade (prio 1 = 100, 2 = 50, 4 = 25...), mínimo 1. Sem prioridade = prio 1."""
    return max(1, TICKETS_BASE // (p.priority or 1))


def escolher(nome: str, prontos: list, rng) -> object:
    """Devolve o processo da fila de prontos que vai executar.

    min() devolve o primeiro mínimo, então um empate é resolvido pela ordem da fila.
    `rng` (random.Random com a semente) só é usado na LOTERIA.
    """
    if nome == "FCFS":
        return min(prontos, key=lambda p: p.arrival_time)
    if nome == "SJF":
        return min(prontos, key=lambda p: (p.burst_time, p.arrival_time))
    if nome == "RR":
        return prontos[0]
    if nome == "PRIORITY":
        return min(prontos, key=lambda p: (p.priority, p.arrival_time))
    if nome == "EDF":
        return min(prontos, key=lambda p: (p.deadline, p.arrival_time))
    if nome == "CFS":
        return min(prontos, key=lambda p: (p.vruntime, p.arrival_time))

    # LOTERIA: sorteia um número entre 0 e (total de bilhetes - 1) e anda pela fila
    # descontando os bilhetes de cada processo até achar o dono do bilhete sorteado.
    sorteado = rng.randrange(sum(bilhetes(p) for p in prontos))
    for p in prontos:
        sorteado -= bilhetes(p)
        if sorteado < 0:
            return p


def tamanho_da_fatia(nome: str, p, quantum: int, granularity: int) -> int:
    """Quantas u.t. o processo escolhido executa antes de a CPU decidir de novo."""
    if nome in ("FCFS", "SJF"):   # não preemptivos: rodam até terminar
        return p.remaining_time
    if nome == "CFS":             # sem quantum fixo: fatia curta, a preempção "emerge" dos vruntimes
        return granularity
    return quantum                # RR, PRIORITY, EDF, LOTERIA
