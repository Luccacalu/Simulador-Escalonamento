"""Testes do núcleo: algoritmos e métricas."""
import random
from pathlib import Path

import pytest

from algorithms import ALGORITHMS, CFS, Lottery, make_algorithm
from simulator import simulate
from metrics import individual_metrics, global_metrics
from models import Process
from io_utils import load_input

CASOS = Path(__file__).resolve().parents[1] / "casos"
CASOS_COM_PRIORIDADE_E_DEADLINE = ["caso1.json", "caso_prova.json", "caso_ociosidade.json", "caso_extremo.json"]


def run(caso: str, alg: str, **override):
    """Roda um caso público; `override` troca parâmetros do JSON (ex.: overhead=0, quantum=3)."""
    cfg = load_input(str(CASOS / caso))
    for k, v in override.items():
        setattr(cfg, k, v)
    result = simulate(cfg.processes, make_algorithm(alg, cfg.quantum, cfg.granularity, cfg.seed), cfg.overhead)
    table = individual_metrics(result.finished)
    return result, table, global_metrics(table, result)


def drawing(result) -> str:
    """Linha do tempo em texto: letra = executando, s = sobrecarga, . = ociosa."""
    return "".join(s.pid[-1] if s.kind == "exec" else ("s" if s.kind == "overhead" else ".")
                   for s in result.timeline)


def from_list(spec, **kw):
    """Roda uma lista [(id, chegada, execucao, prioridade, deadline)] sem passar por JSON."""
    procs = [Process(i, a, b, deadline=d, priority=p) for i, a, b, p, d in spec]
    alg = make_algorithm(kw.pop("alg"), kw.pop("quantum", 2), kw.pop("granularity", 1), kw.pop("seed", 42))
    result = simulate(procs, alg, kw.pop("overhead", 0))
    return result, individual_metrics(result.finished)


# --- resolução do caso prova (A,B,C,D chegam em 0,4,8,12; exec 8,4,2,7; q=2; sobrecarga=1)

def test_prova_fifo():
    result, table, g = run("caso_prova.json", "FCFS")
    assert [m.turnaround_time for m in table] == [8, 8, 6, 9]
    assert g.average_turnaround_time == 7.75
    assert g.preemptions == 0 and g.overhead_time == 0  # não preemptivo: sem sobrecarga


def test_prova_sjf():
    _, table, g = run("caso_prova.json", "SJF")
    assert [m.turnaround_time for m in table] == [8, 10, 2, 9]
    assert g.average_turnaround_time == 7.25


def test_prova_edf_todos_cumprem_deadline():
    _, table, g = run("caso_prova.json", "EDF")
    assert [m.turnaround_time for m in table] == [18, 7, 5, 16]
    assert g.average_turnaround_time == 11.5
    assert g.lost_deadlines == 0 and all(m.deadline_ok for m in table)


def test_prova_rr_igual_a_grade_da_folha():
    # s = sobrecarga (na linha de quem saiu). O D vem antes do A depois do B terminar, porque o D
    # chega durante a sobrecarga do A (t=12), antes de o A voltar para a fila.
    result, table, g = run("caso_prova.json", "RR")
    assert drawing(result) == "AAsAAsBBsAAsCCBBDDsAADDsDDsD"
    assert [m.turnaround_time for m in table] == [21, 12, 6, 16]
    assert g.average_turnaround_time == 13.75
    assert g.preemptions == 7 and g.overhead_time == 7


def test_prova_prioridade_menor_numero_vence():
    _, table, _ = run("caso_prova.json", "PRIORITY")
    comp = {m.pid: m.completion_time for m in table}
    # B (prio 1) e C (prio 2) disputam antes de A (prio 3) e D (prio 4)
    assert comp["B"] < comp["A"] and comp["B"] < comp["D"] and comp["C"] < comp["D"]


# --- caso base do enunciado (quantum=2, sobrecarga=1)

def test_caso_base_rr():
    result, table, g = run("caso1.json", "RR")
    assert drawing(result) == "11s22s3311s221"
    assert [m.turnaround_time for m in table] == [14, 12, 5]
    assert round(g.average_turnaround_time, 2) == 10.33


def test_caso_base_edf():
    result, table, g = run("caso1.json", "EDF")
    assert drawing(result) == "11s11s122s2233"
    assert [m.deadline for m in table] == [8, 13, 23]  # relativo: chegada (0, 1, 3) + deadline (8, 12, 20)
    assert g.lost_deadlines == 0


def test_caso_base_nao_preemptivos():
    _, t_fcfs, _ = run("caso1.json", "FCFS")
    _, t_sjf, _ = run("caso1.json", "SJF")
    assert [m.turnaround_time for m in t_fcfs] == [5, 8, 8]
    assert [m.turnaround_time for m in t_sjf] == [5, 10, 4]  # P3 (curto) passa na frente de P2


# ------- FCFS com 5 processos, sem sobrecarga 

def test_fcfs_cinco_processos():
    _, table, _ = run("caso_fcfs_5.json", "FCFS")
    esperado = {  # pid: (espera, resposta, término, turnaround)
        "P1": (0, 0, 10, 10), "P2": (9, 9, 16, 15), "P3": (14, 14, 18, 16),
        "P4": (15, 15, 22, 19), "P5": (18, 18, 30, 26),
    }
    for m in table:
        assert (m.waiting_time, m.response_time, m.completion_time, m.turnaround_time) == esperado[m.pid]


# ------- ociosidade

def test_ociosidade_fcfs():
    result, table, g = run("caso_ociosidade.json", "FCFS")
    kinds = "".join("i" if s.kind == "idle" else "x" for s in result.timeline)
    assert kinds == "ii" + "xxx" + "i" * 7 + "xx" + "xxxx"   # P1 em 2-5, P2 em 12-14, P3 em 14-18
    assert g.idle_time == 9 and g.total_time == 18
    assert g.idle_percent == 50.0 and g.idle_with_overhead_percent == 50.0


def test_ociosidade_percentual_separa_sobrecarga():
    _, _, g = run("caso_ociosidade.json", "RR")
    assert g.idle_time > 0 and g.overhead_time > 0
    assert g.idle_with_overhead_percent == pytest.approx(g.idle_percent + g.overhead_percent)


# -------- propriedades que valem para TODOS os algoritmos

@pytest.mark.parametrize("alg", list(ALGORITHMS))
@pytest.mark.parametrize("caso", CASOS_COM_PRIORIDADE_E_DEADLINE)
@pytest.mark.parametrize("overhead", [0, 1, 3])
def test_invariantes(alg, caso, overhead):
    result, table, g = run(caso, alg, overhead=overhead)
    assert [s.t for s in result.timeline] == list(range(len(result.timeline)))  # tempo contínuo
    for m in table:
        executado = sum(1 for s in result.timeline if s.kind == "exec" and s.pid == m.pid)
        assert executado == m.burst_time                      # executou exatamente o burst
        assert m.start_time >= m.arrival_time                 # ninguém executa antes de chegar
        assert m.completion_time - m.arrival_time == m.turnaround_time
        assert m.waiting_time == m.turnaround_time - m.burst_time >= 0
    assert g.total_time == len(result.timeline)
    assert sum(m.burst_time for m in table) + g.idle_time + g.overhead_time == g.total_time
    assert g.overhead_time == g.preemptions * overhead        # cada troca custa `overhead` u.t.
    # CPU só fica ociosa se realmente não havia ninguém pronto
    for s in result.timeline:
        if s.kind == "idle":
            assert all(not (m.arrival_time <= s.t < m.completion_time) for m in table)


def test_preempcoes_sao_contadas_mesmo_com_sobrecarga_zero():
    result, _, g = run("caso_prova.json", "RR", overhead=0)
    assert g.overhead_time == 0 and "s" not in drawing(result)
    assert g.preemptions > 0  # preempção existe mesmo sem custo


# ------ regras específicas

def test_quantum_maior_que_burst_nao_preempta():
    _, _, g = run("caso1.json", "RR", quantum=100)
    assert g.preemptions == 0 and g.overhead_time == 0


def test_cfs_peso_e_alternancia():
    assert CFS.weight(1) == 1.0
    assert CFS.weight(3) == pytest.approx(1.25 ** 2)
    # mesma prioridade e chegada: alternam a cada u.t. (fatia emerge do reequilíbrio dos vruntimes)
    result, _ = from_list([("A", 0, 3, 1, None), ("B", 0, 3, 1, None)], alg="CFS")
    assert drawing(result) == "ABABAB"


def test_cfs_prioridade_menor_numero_ganha_mais_cpu():
    # prioridade 1 (peso 1) acumula vruntime mais devagar que prioridade 3 (peso 1,5625)
    result, _ = from_list([("A", 0, 6, 1, None), ("B", 0, 6, 3, None)], alg="CFS")
    primeiras = drawing(result)[:6]
    assert primeiras.count("A") > primeiras.count("B")


def test_cfs_granularidade():
    result, _ = from_list([("A", 0, 4, 1, None), ("B", 0, 4, 1, None)], alg="CFS", granularity=2)
    assert drawing(result) == "AABBAABB"


@pytest.mark.parametrize("caso", CASOS_COM_PRIORIDADE_E_DEADLINE)
def test_cfs_so_cobra_sobrecarga_ao_trocar_de_processo(caso):
    result, _, _ = run(caso, "CFS")
    tl = result.timeline
    for i, s in enumerate(tl):
        if s.kind == "overhead" and (i == 0 or tl[i - 1].kind != "overhead"):
            depois = next((x for x in tl[i:] if x.kind == "exec"), None)
            assert depois is None or depois.pid != s.pid   # nunca paga para continuar o mesmo


# --------- LOTERIA (algoritmo autoral)

def test_loteria_bilhetes_por_prioridade():
    def bilhetes(prio):
        return Lottery.tickets(Process("X", 0, 1, priority=prio))
    assert [bilhetes(p) for p in (1, 2, 4, 10)] == [100, 50, 25, 10]
    assert bilhetes(60) == 1 and bilhetes(1000) == 1       # mínimo de 1 bilhete
    assert bilhetes(None) == 100                            # sem prioridade conta como prioridade 1


def test_loteria_exemplo_da_documentacao():
    # exemplo do instructions.md: deadlines relativos 14, 6, 4 -> absolutos 14, 7, 6; q=2, sem sobrecarga
    spec = [("A", 0, 5, 2, 14), ("B", 1, 3, 1, 7), ("C", 2, 1, 3, 6)]
    result, table = from_list(spec, alg="LOTERIA", seed=42)
    assert drawing(result) == "AABBCBAAA"
    assert sum(m.turnaround_time for m in table) / 3 == pytest.approx(17 / 3)
    assert [m.pid for m in table if m.deadline_ok is False] == []
    result, _ = from_list(spec, alg="LOTERIA", seed=3)
    assert drawing(result) == "AAAAABBBC"


def test_loteria_mesma_semente_mesmo_resultado():
    a, _, _ = run("caso_extremo.json", "LOTERIA", seed=7)
    b, _, _ = run("caso_extremo.json", "LOTERIA", seed=7)
    assert drawing(a) == drawing(b)


def test_loteria_semente_muda_o_sorteio():
    desenhos = {drawing(run("caso_prova.json", "LOTERIA", seed=s)[0]) for s in range(1, 11)}
    assert len(desenhos) > 1
    # os demais algoritmos ignoram a semente
    for alg in ("FCFS", "SJF", "RR", "PRIORITY", "EDF", "CFS"):
        assert drawing(run("caso_prova.json", alg, seed=1)[0]) == drawing(run("caso_prova.json", alg, seed=2)[0])


def test_loteria_favorece_quem_tem_mais_bilhetes():
    # A (prioridade 1, 100 bilhetes) contra B (prioridade 100, 1 bilhete): A vence quase todo primeiro sorteio
    spec = [("A", 0, 4, 1, None), ("B", 0, 4, 100, None)]
    primeiros = [drawing(from_list(spec, alg="LOTERIA", seed=s)[0])[0] for s in range(200)]
    assert primeiros.count("A") >= 190


def test_loteria_ninguem_fica_sem_executar():
    # mesmo com 1 bilhete contra 100, B sempre termina e executa exatamente o seu burst
    spec = [("A", 0, 30, 1, None), ("B", 0, 5, 100, None)]
    for seed in range(20):
        result, table = from_list(spec, alg="LOTERIA", seed=seed)
        assert {m.pid: m.burst_time for m in table} == {"A": 30, "B": 5}
        assert drawing(result).count("B") == 5


def test_loteria_sem_prioridade_todos_com_mesmos_bilhetes():
    spec = [("A", 0, 3, None, None), ("B", 0, 3, None, None)]
    result, table = from_list(spec, alg="LOTERIA", seed=1)
    assert sorted(drawing(result)) == sorted("AAABBB") and len(table) == 2


def test_edf_e_prioridade_exigem_atributos():
    procs = [Process("A", 0, 2, priority=None, deadline=None)]
    for nome in ("EDF", "PRIORITY"):
        with pytest.raises(ValueError):
            simulate(procs, make_algorithm(nome, 2), 1)


def test_estouro_de_deadline():
    result, table = from_list([("X", 0, 6, 2, 4), ("Y", 1, 4, 1, 20)], alg="RR", overhead=1)
    por_id = {m.pid: m for m in table}
    assert por_id["X"].deadline_ok is False and por_id["Y"].deadline_ok is True
    assert global_metrics(table, result).lost_deadlines == 1


def test_processo_sem_deadline_nao_estoura():
    _, table = from_list([("X", 0, 3, 1, None)], alg="RR", overhead=1)
    assert table[0].deadline_ok is None


def test_nomes_e_apelidos():
    assert make_algorithm("fifo").name == "FCFS"
    assert make_algorithm("autoral").name == "LOTERIA"
    assert make_algorithm("rr").name == "RR"
    with pytest.raises(ValueError, match="desconhecido"):
        make_algorithm("LIFO")


def test_simulacao_nao_altera_a_entrada_e_e_deterministica():
    cfg = load_input(str(CASOS / "caso_prova.json"))
    a = simulate(cfg.processes, make_algorithm("RR", 2), 1)
    b = simulate(cfg.processes, make_algorithm("RR", 2), 1)
    assert a.timeline == b.timeline
    assert all(p.start_time is None and p.remaining_time == p.burst_time for p in cfg.processes)


def test_processo_invalido():
    with pytest.raises(ValueError):
        Process("X", 0, 0)
    with pytest.raises(ValueError):
        Process("X", -1, 2)


# --- propriedades com entradas aleatórias

def test_propriedades_com_entradas_aleatorias():
    rng = random.Random(20261203)
    for _ in range(40):
        procs = [Process(f"P{i}", rng.randint(0, 15), rng.randint(1, 9),
                         deadline=rng.randint(1, 40), priority=rng.randint(1, 5))
                 for i in range(rng.randint(1, 8))]
        quantum, overhead = rng.randint(1, 5), rng.randint(0, 3)
        for nome in ALGORITHMS:
            result = simulate(procs, make_algorithm(nome, quantum), overhead)
            table = individual_metrics(result.finished)
            g = global_metrics(table, result)
            assert len(table) == len(procs)
            assert [s.t for s in result.timeline] == list(range(g.total_time))
            assert sum(m.burst_time for m in table) + g.idle_time + g.overhead_time == g.total_time
            assert g.overhead_time == g.preemptions * overhead
            for m in table:
                assert m.start_time >= m.arrival_time
                assert m.turnaround_time == m.completion_time - m.arrival_time
                assert m.waiting_time == m.turnaround_time - m.burst_time >= 0


# --------- caso extremo com parâmetros extremos

@pytest.mark.parametrize("alg", list(ALGORITHMS))
@pytest.mark.parametrize("quantum,overhead", [(1, 0), (1, 5), (3, 1), (7, 2), (500, 4)])
def test_caso_extremo_parametros_extremos(alg, quantum, overhead):
    result, table, g = run("caso_extremo.json", alg, quantum=quantum, overhead=overhead)
    assert len(table) == 59
    for m in table:
        assert sum(1 for s in result.timeline if s.kind == "exec" and s.pid == m.pid) == m.burst_time
        assert m.start_time >= m.arrival_time
    assert sum(m.burst_time for m in table) + g.idle_time + g.overhead_time == g.total_time
    assert g.overhead_time == g.preemptions * overhead


def test_caso_extremo_cenarios_conhecidos():
    # parâmetros padrão do arquivo (quantum=3, sobrecarga=1)
    _, fcfs, _ = run("caso_extremo.json", "FCFS")
    _, sjf, _ = run("caso_extremo.json", "SJF")
    por = lambda tab: {m.pid: m for m in tab}
    assert por(fcfs)["JUSTO"].deadline_ok is True        # conclui exatamente no deadline
    assert por(fcfs)["IMP"].deadline_ok is False         # deadline = chegada: impossível
    assert por(fcfs)["E1"].start_time == 3               # CPU ociosa até o primeiro processo
    # a Loteria depende da semente
    assert drawing(run("caso_extremo.json", "LOTERIA", seed=1)[0]) != drawing(run("caso_extremo.json", "LOTERIA", seed=2)[0])


def test_tabela_comparativa_da_documentacao():
    # mesma tabela do instructions.md (seção 7): (linha do tempo, deadlines estourados)
    spec = [("A", 0, 5, 2, 14), ("B", 1, 3, 1, 7), ("C", 2, 1, 3, 6)]   # prazos absolutos
    esperado = {"FCFS": ("AAAAABBBC", 2), "SJF": ("AAAAACBBB", 1), "RR": ("AABBCAABA", 1),
                "PRIORITY": ("AABBBAAAC", 1), "EDF": ("AACBBBAAA", 0), "CFS": ("ABABCABAA", 0),
                "LOTERIA": ("AABBCBAAA", 0)}
    for alg, (linha, estouros) in esperado.items():
        result, table = from_list(spec, alg=alg)
        assert drawing(result) == linha, alg
        assert sum(1 for m in table if m.deadline_ok is False) == estouros, alg