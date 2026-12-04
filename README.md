# Simulador de Escalonamento (Sistemas Operacionais)

Simulador de escalonamento de processos para CPU de um único núcleo. Executa 7 algoritmos (FCFS, SJF,
Round-Robin, Prioridades, EDF, CFS-Sim e a Loteria, que é o autoral), desenha o Gráfico de Gantt e
calcula as métricas de cada processo e do sistema. Guia de uso completo em [instructions.md](instructions.md).

## Integrantes

| Nome | Usuário GitHub |
| --- | --- |
| Lucca Giovanni Lobo Gonçalves | [Luccacalu](https://github.com/Luccacalu) |
| Gabriel Silva Carvalho | [gbrcarvalho](https://github.com/gbrcarvalho) |
| Davi Antoniassi | [daantoniassi](https://github.com/daantoniassi) |
| Rafael Souza Franco | [RafaelSF-br](https://github.com/RafaelSF-br) |

## Arquivos

| Arquivo | Para que serve |
|---|---|
| `main.py` | ponto de entrada: chama a linha de comando |
| `src/cli.py` | lê os argumentos, roda os algoritmos e imprime/grava os resultados |
| `src/io_utils.py` | lê e valida o JSON; monta a tabela, o resumo e o log |
| `src/models.py` | estruturas de dados: processo, unidade de tempo da linha do tempo e resultado |
| `src/algorithms.py` | as regras dos 7 algoritmos: quem executa (`escolher`) e por quanto tempo (`tamanho_da_fatia`) |
| `src/simulator.py` | o laço da simulação (igual para todos os algoritmos): fila de prontos, sobrecarga de contexto e CPU ociosa |
| `src/metrics.py` | cálculo das métricas individuais e globais |
| `src/gantt.py` | desenho do Gráfico de Gantt (com o turnaround médio no título) |
| `casos/` | exemplos de entrada em JSON |
| `tests/` | testes automatizados |
| `gerar_saidas.py` | gera de uma vez Gantt, logs e tabelas comparativas de todos os casos |

## Como rodar

Requer Python 3.10 ou superior.

```
pip install -r requirements.txt

python main.py --alg RR --input casos/caso1.json
python main.py --alg LOTERIA --input casos/caso1.json --gantt out/caso1.png --log out/caso1.log --seed 42 --delay 150
python main.py --alg ALL --input casos/caso_prova.json --gantt out/prova.png

python -m pytest
python gerar_saidas.py
```

`--alg` aceita `FCFS`, `SJF`, `RR`, `PRIORITY`, `EDF`, `CFS`, `LOTERIA` (ou `AUTORAL`) ou `ALL` (roda todos e compara).
A `--seed` controla o sorteio da Loteria.
