"""Testes: JSON, validação de entrada, linha de comando, Gantt e log."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from algorithms import ALGORITHMS
from cli import main
from io_utils import load_input

ROOT = Path(__file__).resolve().parents[1]
CASOS = ROOT / "casos"


def write_json(tmp_path, data, name="x.json"):
    f = tmp_path / name
    f.write_text(json.dumps(data), encoding="utf-8")
    return str(f)


def um_processo(**extra):
    return {"id": "A", "chegada": 0, "execucao": 2, **extra}


# -------- JSON de entrada

def test_deadline_relativo_por_padrao_e_absoluto_com_flag(tmp_path):
    cfg = load_input(str(CASOS / "caso1.json"))
    assert [p.deadline for p in cfg.processes] == [8, 13, 23]          # relativo: chegada (0, 1, 3) + deadline
    cfg = load_input(str(CASOS / "caso_prova.json"))
    assert [p.deadline for p in cfg.processes] == [35, 19, 28, 37]     # relativo: chegada + deadline
    base = {"processos": [um_processo(chegada=5, deadline=10)]}
    assert load_input(write_json(tmp_path, base)).processes[0].deadline == 15            # padrão: relativo
    assert load_input(write_json(tmp_path, {"deadline_relativo": True, **base})).processes[0].deadline == 15
    absoluto = {"deadline_relativo": False, **base}
    assert load_input(write_json(tmp_path, absoluto)).processes[0].deadline == 10        # absoluto só com false


def test_valores_padrao(tmp_path):
    cfg = load_input(write_json(tmp_path, {"processos": [um_processo()]}))
    assert (cfg.quantum, cfg.overhead, cfg.seed) == (2, 0, 42)
    p = cfg.processes[0]
    assert p.deadline is None and p.priority is None


def test_campos_do_bonus_de_memoria_sao_aceitos_e_ignorados(tmp_path):
    # JSON do exemplo do enunciado (com num_paginas e custo_disco): roda normalmente
    dados = {"quantum": 2, "sobrecarga_contexto": 1, "custo_disco": 3, "seed": 42,
             "processos": [um_processo(deadline=8, prioridade=2, num_paginas=6)]}
    assert main(["--alg", "RR", "--input", write_json(tmp_path, dados)]) == 0


def test_ids_inteiros_viram_texto(tmp_path):
    cfg = load_input(write_json(tmp_path, {"processos": [{"id": 7, "chegada": 0, "execucao": 1}]}))
    assert cfg.processes[0].id == "7"


@pytest.mark.parametrize("raiz, trecho", [
    ([], "objeto"),
    ({}, "processos"),
    ({"processos": []}, "processos"),
    ({"processos": None}, "processos"),
    ({"processos": [None]}, "objeto"),
    ({"processos": [{"id": "A", "chegada": 0}]}, "execucao"),
    ({"processos": [um_processo(execucao=0)]}, "execucao"),
    ({"processos": [um_processo(chegada=-1)]}, "chegada"),
    ({"processos": [um_processo(chegada=True)]}, "chegada"),
    ({"processos": [um_processo(chegada=1.5)]}, "chegada"),
    ({"processos": [um_processo(deadline=-3)]}, "deadline"),
    ({"processos": [um_processo(prioridade=0)]}, "prioridade"),
    ({"processos": [um_processo(), um_processo()]}, "duplicados"),
    ({"deadline_relativo": "sim", "processos": [um_processo()]}, "deadline_relativo"),
    ({"quantum": 0, "processos": [um_processo()]}, "quantum"),
    ({"quantum": "2", "processos": [um_processo()]}, "quantum"),
    ({"sobrecarga_contexto": -1, "processos": [um_processo()]}, "sobrecarga_contexto"),
    ({"sobrecarga_contexto": "1", "processos": [um_processo()]}, "sobrecarga_contexto"),
    ({"seed": "42", "processos": [um_processo()]}, "seed"),
])
def test_json_invalido_e_rejeitado(tmp_path, raiz, trecho):
    with pytest.raises(ValueError, match=trecho):
        load_input(write_json(tmp_path, raiz))


# --- linha de comando

def test_gera_gantt_e_log_para_um_algoritmo(tmp_path, capsys):
    png, log = tmp_path / "g.png", tmp_path / "sub" / "l.log"
    rc = main(["--alg", "RR", "--input", str(CASOS / "caso1.json"), "--gantt", str(png),
               "--log", str(log), "--seed", "42"])
    assert rc == 0 and png.stat().st_size > 1000
    texto = log.read_text(encoding="utf-8")
    assert "Tempo 0: CPU com Processo P1" in texto and "sobrecarga de contexto" in texto
    assert "Turnaround médio" in texto and "deadline_ok?" in texto
    assert "=== RR ===" in capsys.readouterr().out


def test_all_compara_todos_e_gera_arquivos_com_sufixo(tmp_path, capsys):
    rc = main(["--alg", "ALL", "--input", str(CASOS / "caso_prova.json"),
               "--gantt", str(tmp_path / "g.png"), "--log", str(tmp_path / "l.log")])
    out = capsys.readouterr().out
    assert rc == 0 and "=== COMPARAÇÃO ===" in out
    for nome in ALGORITHMS:
        assert (tmp_path / f"g_{nome}.png").is_file() and (tmp_path / f"l_{nome}.log").is_file()
        assert f"=== {nome} ===" in out


def test_all_ignora_algoritmo_sem_atributos_exigidos(capsys):
    rc = main(["--alg", "ALL", "--input", str(CASOS / "caso_fcfs_5.json")])  # sem deadline
    cap = capsys.readouterr()
    assert rc == 0 and "EDF ignorado" in cap.err
    comparacao = cap.out.split("=== COMPARAÇÃO ===")[1]
    assert "EDF" not in comparacao and "CFS" in comparacao


def test_algoritmo_unico_sem_atributo_da_erro(capsys):
    assert main(["--alg", "EDF", "--input", str(CASOS / "caso_fcfs_5.json")]) == 1
    assert "deadline" in capsys.readouterr().err


def test_apelidos_fifo_e_autoral(capsys):
    assert main(["--alg", "fifo", "--input", str(CASOS / "caso1.json")]) == 0
    assert "=== FCFS ===" in capsys.readouterr().out
    assert main(["--alg", "autoral", "--input", str(CASOS / "caso1.json")]) == 0
    assert "=== LOTERIA ===" in capsys.readouterr().out


def test_seed_controla_so_a_loteria(capsys):
    def saida(alg, seed):
        assert main(["--alg", alg, "--input", str(CASOS / "caso_prova.json"), "--seed", str(seed)]) == 0
        return capsys.readouterr().out
    assert saida("LOTERIA", 7) == saida("LOTERIA", 7)                    # mesma semente, mesma saída
    assert "seed=7" in saida("LOTERIA", 7)                               # cabeçalho mostra a semente
    assert len({saida("LOTERIA", s) for s in range(1, 8)}) > 1           # sementes diferentes, saídas diferentes
    assert saida("RR", 1) == saida("RR", 2)                              # os outros ignoram a semente


def test_sobrescrever_quantum_e_overhead(capsys):
    def trocas(*extra):
        main(["--alg", "RR", "--input", str(CASOS / "caso_prova.json"), *extra])
        out = capsys.readouterr().out
        return out.split("Sobrecarga de contexto ..")[1].split("u.t.")[0].strip(), out
    assert trocas()[0] == "7"
    assert trocas("--overhead", "0")[0] == "0"
    assert trocas("--overhead", "2")[0] == "14"
    assert trocas("--quantum", "100")[0] == "0"


@pytest.mark.parametrize("args, trecho", [
    (["--alg", "NOPE", "--input", "casos/caso1.json"], "Algoritmo desconhecido"),
    (["--alg", "RR", "--input", "casos/caso1.json", "--quantum", "0"], "quantum"),
    (["--alg", "RR", "--input", "casos/caso1.json", "--overhead", "-1"], "sobrecarga_contexto"),
    (["--alg", "CFS", "--input", "casos/caso1.json", "--granularidade", "0"], "granularidade"),
    (["--alg", "RR", "--input", "casos/nao_existe.json"], "nao_existe"),
])
def test_argumentos_invalidos(args, trecho, capsys, monkeypatch):
    monkeypatch.chdir(ROOT)
    assert main(args) == 1
    assert trecho in capsys.readouterr().err


def test_json_malformado(tmp_path, capsys):
    f = tmp_path / "ruim.json"
    f.write_text("{ 'processos': [ }", encoding="utf-8")
    assert main(["--alg", "FCFS", "--input", str(f)]) == 1
    assert "Erro" in capsys.readouterr().err


def test_modo_passo_a_passo(capsys):
    assert main(["--alg", "RR", "--input", str(CASOS / "caso1.json"), "--delay", "1"]) == 0
    out = capsys.readouterr().out
    assert "passo a passo" in out and "| fila:" in out and "Tempo 0: CPU com Processo P1" in out


def test_relatorio_tem_tudo_que_o_enunciado_pede(capsys):
    main(["--alg", "EDF", "--input", str(CASOS / "caso1.json")])
    out = capsys.readouterr().out
    for coluna in ["chegada", "execucao", "deadline", "prioridade", "inicio", "termino", "espera",
                   "turnaround", "deadline_ok?"]:
        assert coluna in out
    for item in ["Turnaround médio", "Espera média", "Throughput", "CPU ociosa", "Preempções",
                 "Trocas de contexto", "Deadlines estourados", "Execuções (inicio-fim)"]:
        assert item in out


def test_executa_como_script(tmp_path):
    comando = [sys.executable, str(ROOT / "main.py"), "--alg", "ALL", "--input", str(CASOS / "caso1.json"),
               "--gantt", str(tmp_path / "c.png"), "--log", str(tmp_path / "c.log"),
               "--seed", "42", "--delay", "1"]
    r = subprocess.run(comando, cwd=ROOT, text=True, capture_output=True)
    assert r.returncode == 0, r.stderr
    assert "=== COMPARAÇÃO ===" in r.stdout
    assert len(list(tmp_path.glob("c_*.png"))) == len(ALGORITHMS)


def test_help_lista_todas_as_opcoes():
    r = subprocess.run([sys.executable, str(ROOT / "main.py"), "--help"], cwd=ROOT, text=True,
                       capture_output=True)
    assert r.returncode == 0
    for opcao in ["--alg", "--input", "--gantt", "--log", "--seed", "--quantum", "--overhead",
                  "--granularidade", "--delay"]:
        assert opcao in r.stdout
