# Guia de uso do Simulador de Escalonamento

Este guia explica como instalar e rodar o simulador, o que faz cada opção da linha de comando, como
criar seus próprios processos em JSON e como funciona cada algoritmo de escalonamento.

## Índice

1. [Preparação](#1-preparação)
2. [O comando básico](#2-o-comando-básico)
3. [Todas as opções, uma por uma](#3-todas-as-opções-uma-por-uma)
4. [Como ler os resultados](#4-como-ler-os-resultados)
5. [Criando seus próprios processos (JSON)](#5-criando-seus-próprios-processos-json)
6. [Como a simulação funciona](#6-como-a-simulação-funciona)
7. [Os algoritmos, explicados](#7-os-algoritmos-explicados)
8. [Gerando todos os resultados de uma vez](#8-gerando-todos-os-resultados-de-uma-vez)
9. [Testes](#9-testes)
10. [Problemas comuns](#10-problemas-comuns)

---

## 1. Preparação

Você precisa de Python 3.10 ou superior. Abra o terminal **na pasta raiz do projeto** (a que tem o
`main.py`) e instale as dependências:

```
pip install -r requirements.txt
```

Isso instala o `matplotlib` (desenha o Gantt) e o `pytest` (testes). No Windows, se `python` ou `pip` não
forem reconhecidos, use `py` no lugar de `python` e `py -m pip` no lugar de `pip`.

Todos os exemplos abaixo supõem que você está na raiz do projeto.

---

## 2. O comando básico

```
python main.py --alg ALGORITMO --input ARQUIVO.json [opções]
```

Só `--alg` e `--input` são obrigatórios. Exemplo mínimo:

```
python main.py --alg RR --input casos/caso1.json
```

Isso imprime no terminal a tabela de processos, as execuções de cada processo e o resumo de métricas.
Nada é gravado em arquivo a menos que você peça (`--gantt`, `--log`).

O comando completo sugerido no enunciado do trabalho:

```
python main.py --alg LOTERIA --input casos/caso1.json --gantt out/caso1.png --log out/caso1.log --seed 42 --delay 150
```

---

## 3. Todas as opções, uma por uma

### `--alg`: qual algoritmo rodar

| Valor | Algoritmo |
|---|---|
| `FCFS` (ou `FIFO`) | First Come, First Served |
| `SJF` | Shortest Job First |
| `RR` | Round-Robin |
| `PRIORITY` | Prioridades preemptivo |
| `EDF` | Earliest Deadline First |
| `CFS` | CFS-Sim (versão simplificada do Completely Fair Scheduler) |
| `LOTERIA` (ou `AUTORAL`) | algoritmo autoral: escalonamento por loteria (sorteio ponderado pela prioridade) |
| `ALL` | roda os 7 e mostra uma tabela comparativa no final |

Maiúsculas ou minúsculas tanto faz (`rr` funciona).

Com `ALL`, se algum algoritmo exigir um dado que o seu JSON não tem (por exemplo EDF sem `deadline`), ele
é pulado com um aviso e os outros seguem. Rodando um algoritmo sozinho, isso vira um erro.

### `--input`: o arquivo com os processos

Caminho de um arquivo JSON (ver [seção 5](#5-criando-seus-próprios-processos-json)). Exemplos prontos na pasta
`casos/`:

| Arquivo | O que é |
|---|---|
| `caso1.json` | caso base do enunciado (3 processos) |
| `caso_ociosidade.json` | processos que chegam espaçados: a CPU fica parada entre eles |
| `caso_prova.json` | a questão da prova (A, B, C, D) |
| `caso_fcfs_5.json` | 5 processos, sem sobrecarga e sem deadline (bom para FCFS) |

Se o caminho tiver espaços, use aspas: `--input "C:\minha pasta\caso.json"`.

### `--gantt`: salvar o gráfico de Gantt

```
python main.py --alg RR --input casos/caso1.json --gantt out/caso1.png
```

Grava uma imagem PNG (a pasta `out/` é criada se não existir). O título da imagem mostra o algoritmo, os
parâmetros e o **turnaround médio**. Com `--alg ALL`, o nome do algoritmo é colocado antes da extensão e
você recebe uma imagem por algoritmo:

```
python main.py --alg ALL --input casos/caso1.json --gantt out/caso1.png
→ out/caso1_FCFS.png, out/caso1_SJF.png, out/caso1_RR.png, out/caso1_PRIORITY.png,
  out/caso1_EDF.png, out/caso1_CFS.png, out/caso1_LOTERIA.png
```

### `--log`: salvar o log em arquivo

```
python main.py --alg RR --input casos/caso1.json --log out/caso1.log
```

O arquivo tem uma linha por unidade de tempo, seguida da tabela e do resumo. Também ganha o sufixo do
algoritmo no modo `ALL`. Exemplo do começo de um log:

```
Tempo 0: CPU com Processo P1
Tempo 1: CPU com Processo P1
Tempo 2: CPU em sobrecarga de contexto (saindo P1)
Tempo 3: CPU com Processo P2
```

### `--delay`: modo passo a passo

```
python main.py --alg RR --input casos/caso1.json --delay 300
```

Imprime cada unidade de tempo, uma de cada vez, esperando 300 milissegundos entre elas, e mostra a fila de
prontos naquele instante:

```
Tempo 3: CPU com Processo P2   | fila: P3, P1
```

Serve para demonstrar a execução ao vivo. Sem `--delay` (ou com `0`) o modo fica desligado.

### `--quantum` e `--overhead`: trocar parâmetros sem editar o JSON

| Opção | Sobrescreve | Exemplo |
|---|---|---|
| `--quantum N` | `quantum` do JSON (tamanho da fatia, em u.t.) | `--quantum 4` |
| `--overhead N` | `sobrecarga_contexto` do JSON (custo de cada troca, em u.t.) | `--overhead 0` |

```
python main.py --alg ALL --input casos/caso_prova.json --quantum 3 --overhead 2
```

O arquivo JSON não é alterado; o valor vale só para essa execução. `--quantum` precisa ser maior que 0 e
`--overhead` não pode ser negativo. FCFS e SJF ignoram o quantum (rodam até o fim).

### `--granularidade`: fatia do CFS

```
python main.py --alg CFS --input casos/caso1.json --granularidade 2
```

O CFS-Sim reavalia quem deve executar a cada "fatia granular". O padrão é 1 u.t. Aumentar reduz a
quantidade de trocas (e de sobrecarga). Também pode ser definida no JSON com `granularidade_cfs`.

### `--seed`

```
python main.py --alg LOTERIA --input casos/caso1.json --seed 7
```

Semente do sorteio do algoritmo `LOTERIA`. Os outros 6 algoritmos são determinísticos e ignoram a semente.

- **Mesma semente, mesmo resultado**, sempre. Semente diferente, sorteios diferentes.
- Sem `--seed`, vale o campo `seed` do JSON (ou 42 se ele não existir). A opção da linha de comando
  sobrescreve o JSON.
- Com `--alg ALL`, a semente só afeta a LOTERIA.
- A semente usada aparece no cabeçalho do relatório (`seed=7`) e no título do Gantt da LOTERIA.

Para ver o efeito: rode `--alg LOTERIA --seed 1` e `--seed 2` no mesmo arquivo e compare as linhas do tempo.

### Resumo das opções

| Opção | Obrigatória | Tipo | Padrão |
|---|---|---|---|
| `--alg` | sim | texto | |
| `--input` | sim | caminho | |
| `--gantt` | não | caminho `.png` | não grava |
| `--log` | não | caminho | não grava |
| `--delay` | não | milissegundos | 0 (desligado) |
| `--quantum` | não | inteiro > 0 | valor do JSON (2) |
| `--overhead` | não | inteiro >= 0 | valor do JSON (0) |
| `--granularidade` | não | inteiro > 0 | valor do JSON (1) |
| `--seed` | não | inteiro | 42 |

`python main.py --help` lista tudo isso no terminal.

---

## 4. Como ler os resultados

### A tabela

```
id  chegada  execucao  deadline  prioridade  inicio  termino  espera  turnaround    deadline_ok?
P1        0         5         8           2       0       14       9          14  NAO (estourou)
```

| Coluna | Significado |
|---|---|
| `chegada` | instante em que o processo chega ao sistema |
| `execucao` | tempo total de CPU que ele precisa |
| `deadline` | instante máximo desejado para terminar (sempre **absoluto**, já somado à chegada; `-` se não tiver) |
| `prioridade` | 1 = mais prioritário (`-` se não tiver) |
| `inicio` | primeiro instante em que ele usou a CPU |
| `termino` | instante em que ele terminou |
| `espera` | `turnaround - execucao`: tempo total esperando a CPU |
| `turnaround` | `termino - chegada`: tempo total no sistema |
| `deadline_ok?` | `sim` se `termino <= deadline`; `NAO (estourou)` se passou; `-` sem deadline |

Logo abaixo vem **Execuções (inicio-fim)**, que lista todos os intervalos em que cada processo esteve na
CPU. `P1: 0-2, 8-10, 13-14` quer dizer que P1 executou de 0 a 2, de 8 a 10 e de 13 a 14.

### O resumo

| Linha | Significado |
|---|---|
| Turnaround médio | média dos turnarounds. É o "tempo médio de resposta" das resoluções de sala |
| Espera média | média das esperas |
| Resposta média (inicio) | média de `inicio - chegada`: quanto demora para o processo ser atendido pela primeira vez |
| Deadlines estourados | quantos processos terminaram depois do deadline |
| Throughput | processos concluídos por unidade de tempo (`processos / tempo total`) |
| CPU ociosa | tempo (e %) em que não havia nenhum processo pronto |
| Sobrecarga de contexto | tempo (e %) gasto em trocas de contexto |
| Ociosa + sobrecarga | soma das duas: o enunciado trata a sobrecarga como CPU ociosa |
| Preempções / Trocas de contexto | vezes em que um processo saiu da CPU sem terminar (é o mesmo contador) |
| Tempo total | quando o último processo terminou |

### O Gantt

Uma linha por processo, tempo no eixo horizontal (1 quadradinho = 1 u.t.):

| Cor | Significado |
|---|---|
| Verde | processo executando |
| Vermelho | sobrecarga de troca de contexto (na linha do processo que saiu da CPU) |
| Cinza | execução que aconteceu **depois** do deadline |
| Amarelo | processo já chegou e está pronto, esperando a CPU |
| Faixa azul clara no fundo | CPU ociosa (ninguém pronto) |
| Linha vertical preta | deadline absoluto do processo |

O título mostra o algoritmo, os parâmetros e o turnaround médio.

---

## 5. Criando seus próprios processos (JSON)

Para testar processos diferentes, crie um arquivo `.json` (por exemplo `casos/meu_caso.json`) e passe no
`--input`. Nenhuma alteração no código é necessária.

### Exemplo completo

```json
{
  "quantum": 2,
  "sobrecarga_contexto": 1,
  "seed": 42,
  "processos": [
    {"id": "P1", "chegada": 0, "execucao": 5, "deadline": 8,  "prioridade": 2},
    {"id": "P2", "chegada": 1, "execucao": 4, "deadline": 12, "prioridade": 1},
    {"id": "P3", "chegada": 3, "execucao": 2, "deadline": 20, "prioridade": 3}
  ]
}
```

Para rodar:

```
python main.py --alg ALL --input casos/meu_caso.json --gantt out/meu.png
```

### Campos globais (todos opcionais)

| Campo | Padrão | Significado |
|---|---|---|
| `quantum` | 2 | tamanho da fatia dos algoritmos preemptivos (inteiro > 0) |
| `sobrecarga_contexto` | 0 | custo em u.t. de cada troca de contexto (inteiro >= 0) |
| `deadline_relativo` | `true` | `true`: deadline contado a partir da chegada; `false`: instante absoluto (ver abaixo) |
| `granularidade_cfs` | 1 | fatia do CFS-Sim |
| `seed` | 42 | semente do sorteio da LOTERIA (inteiro) |
| `custo_disco` | | do bônus de memória virtual: aceito e ignorado |

### Campos de cada processo

| Campo | Obrigatório | Significado |
|---|---|---|
| `id` | sim | nome único do processo (texto ou número) |
| `chegada` | sim | instante de chegada (inteiro >= 0) |
| `execucao` | sim | tempo total de CPU (inteiro >= 1) |
| `deadline` | só para EDF | prazo para terminar, contado a partir da chegada (ou instante absoluto com `deadline_relativo: false`) |
| `prioridade` | só para PRIORITY | inteiro >= 1; **1 é a maior prioridade** (e também influencia o CFS) |
| `num_paginas` | não | do bônus de memória virtual: aceito e ignorado |

Todos os tempos são **números inteiros** (unidades de tempo, "u.t.").

### Deadline relativo (padrão) ou absoluto

Por padrão o `deadline` do JSON é **relativo à chegada**, como na disciplina: o prazo real do processo é
`chegada + deadline`.

```json
{"id": "P1", "chegada": 2, "execucao": 4, "deadline": 10}
```

Esse processo tem prazo até o instante `2 + 10 = 12`. A tabela e o Gantt sempre mostram o deadline
**absoluto** já somado (12 neste exemplo).

Se você quiser informar o instante absoluto direto, coloque `"deadline_relativo": false` no topo do
arquivo:

```json
{
  "deadline_relativo": false,
  "processos": [
    {"id": "P1", "chegada": 2, "execucao": 4, "deadline": 10}
  ]
}
```

Agora o prazo é o instante 10, sem somar nada. Todos os casos da pasta `casos/` usam o modo relativo.

### Receitas

**Só FCFS/SJF/RR/CFS/LOTERIA** (não precisam de prioridade nem deadline; na LOTERIA, sem prioridade, todos têm os mesmos bilhetes):

```json
{
  "processos": [
    {"id": "A", "chegada": 0, "execucao": 6},
    {"id": "B", "chegada": 1, "execucao": 3},
    {"id": "C", "chegada": 2, "execucao": 4}
  ]
}
```

**Testar a ociosidade da CPU:** deixe um intervalo entre o fim de um processo e a chegada do próximo.

```json
{
  "sobrecarga_contexto": 1,
  "processos": [
    {"id": "A", "chegada": 0,  "execucao": 3},
    {"id": "B", "chegada": 10, "execucao": 2}
  ]
}
```

Entre o fim do A e o instante 10 o Gantt mostra a faixa azul e o resumo mostra a CPU ociosa.

**Forçar um estouro de deadline:** dê um prazo menor do que o tempo mínimo possível.

```json
{
  "processos": [
    {"id": "A", "chegada": 0, "execucao": 5, "deadline": 3, "prioridade": 1}
  ]
}
```

Como a chegada é 0, o prazo é o instante 3. O processo termina em 5, depois do prazo: aparece `NAO (estourou)` e a execução depois do instante 3 fica cinza.

### Erros de entrada

O programa para com uma mensagem `Erro: ...` quando a entrada é inválida:

| Problema | Exemplo de mensagem |
|---|---|
| `execucao` zero ou negativa | `A: execucao deve ser >= 1` |
| `quantum` 0 | `quantum deve ser >= 1` |
| id repetido | `ids de processo duplicados no JSON` |
| campo obrigatório faltando | `cada processo deve conter id, chegada e execucao (faltou execucao)` |
| EDF sem deadline | `Processo A sem deadline (obrigatório no algoritmo EDF)` |
| PRIORITY sem prioridade | `Processo A sem prioridade (obrigatória no algoritmo PRIORITY)` |
| JSON mal formado | erro de sintaxe do JSON (vírgula sobrando, aspas simples...) |


---

## 6. Como a simulação funciona

A CPU tem um núcleo e o tempo anda de **1 em 1 unidade**. A cada instante a CPU está em um de três
estados: executando um processo, em sobrecarga de troca de contexto, ou ociosa.

O simulador repete este ciclo até todos os processos terminarem:

1. **Chegadas**: quem chegou até agora entra na *fila de prontos*.
2. **Fila vazia?** A CPU fica ociosa e o tempo avança até alguém chegar.
3. **Escolha**: o algoritmo olha a fila de prontos e escolhe quem executa.
4. **Execução**: o escolhido executa por uma *fatia* (o quantum, ou até terminar nos não preemptivos).
5. **Terminou?** Se sim, anota o término e volta ao passo 1 (sem sobrecarga).
6. **Não terminou:** o processo foi preemptado. Paga-se a *sobrecarga de contexto* (a CPU gasta
   `sobrecarga_contexto` u.t. sem executar nenhum processo) e o processo volta para o fim da fila.

Regras importantes:

- **Sobrecarga**: FCFS e SJF nunca pagam (rodam até o fim). RR, PRIORITY, EDF e LOTERIA pagam ao fim de
  **todo** quantum em que o processo não termina, até se ele for continuar executando logo em seguida. O
  CFS só paga quando o processo que executa **muda**. O primeiro processo a executar e o término de um
  processo não pagam.
- **Ordem na fila**: processos que chegam enquanto outro executa, ou durante a sobrecarga (inclusive no
  instante em que ela termina), entram na fila **antes** do processo preemptado, que vai para o fim.
- **Preempção** (RR, PRIORITY, EDF, LOTERIA) acontece só nas fronteiras de quantum: um processo
  prioritário que chega no meio de um quantum espera o quantum acabar.
- **Estouro de deadline**: `termino > deadline`. O processo continua executando normalmente; só é marcado.

---

## 7. Os algoritmos, explicados

Todos os exemplos abaixo usam **os mesmos três processos**, com `quantum = 2` e `sobrecarga = 0` (para o
desenho ficar limpo). Os deadlines são relativos à chegada, como no JSON (prazos absolutos: A = 14, B = 7,
C = 6):

| Processo | Chegada | Execução | Deadline | Prioridade |
|---|---|---|---|---|
| A | 0 | 5 | 14 | 2 |
| B | 1 | 3 | 6 | 1 |
| C | 2 | 1 | 4 | 3 |

Você pode rodar esse exemplo copiando a tabela para um JSON (ver seção 5). Nos desenhos, uma letra é um
processo executando por 1 u.t.

### FCFS (First Come, First Served): "quem chegou primeiro, passa primeiro"

Como uma fila de padaria. O processo que chegou antes recebe a CPU e só a larga quando termina. Não
preemptivo, sem sobrecarga.

- **Simples e justo na ordem de chegada**, mas um processo longo na frente faz todos os curtos esperarem
  (efeito comboio).
- No exemplo: `AAAAABBBC`. O C, que só precisa de 1 u.t., espera até o instante 8. Turnaround médio 6,33.

### SJF (Shortest Job First): "o menor trabalho primeiro"

Quando a CPU fica livre, escolhe, entre os processos prontos, o de **menor tempo de execução total**.
Não preemptivo.

- **Minimiza a espera média** dos não preemptivos, mas processos longos podem esperar muito (se sempre
  chegarem curtos).
- No exemplo: `AAAAACBBB`. O A já estava rodando e não é interrompido; quando termina, C (1 u.t.) passa na
  frente de B (3 u.t.). Turnaround médio 5,67.

### RR (Round-Robin): "cada um tem a sua vez"

Fila circular. O primeiro da fila executa **um quantum** e, se não terminou, vai para o fim da fila. Todo
mundo é atendido com frequência.

- **Boa resposta** (ninguém espera muito para começar), mas as trocas custam sobrecarga. Quantum
  pequeno = muitas trocas; quantum enorme = vira FCFS.
- No exemplo: `AABBCAABA`. A roda 2, B roda 2, C roda 1 (e termina), A roda 2, B roda o 1 que sobrou, A
  termina. Turnaround médio 6,33.

### PRIORITY (Prioridades): "o mais importante primeiro"

A cada quantum, executa o processo pronto de **menor número de prioridade** (1 é a maior). Empate: quem
chegou antes. É preemptivo: um processo mais prioritário que chega toma a CPU no fim do quantum atual.

- **Bom para o que é importante**, mas processos de prioridade baixa podem ficar esperando muito
  (inanição).
- No exemplo: `AABBBAAAC`. O A (prio 2) começa sozinho; quando B (prio 1) chega, ele passa na frente e
  só sai quando termina; depois A (prio 2) vence C (prio 3). Turnaround médio 6,33.

### EDF (Earliest Deadline First): "quem vence o prazo mais cedo"

A cada quantum, executa o processo pronto de **menor deadline**. Preemptivo. Em sistemas de
tempo real, é o algoritmo que consegue cumprir todos os prazos sempre que isso é possível.

- Exige `deadline` em todos os processos.
- No exemplo: `AACBBBAAA`. No instante 2, C (prazo 6) passa na frente de B (7) e de A (14); depois B
  e, por último, A. Nenhum deadline estoura. Turnaround médio 5,00.

### CFS-Sim (Completely Fair Scheduler simplificado): "dividir a CPU de forma justa"

Inspirado no escalonador do Linux. Cada processo tem um **tempo virtual** (`vruntime`), que mede quanto de
CPU ele já recebeu, ponderado pela prioridade. A regra é simples: **executa sempre quem tem o menor
`vruntime`**, ou seja, quem foi mais prejudicado até agora.

- Quando o processo chega, `vruntime` = tempo atual (não começa "devendo" nem "adiantado").
- A cada u.t. executada, `vruntime += 1 × 1,25^(prioridade - 1)`. Prioridade 1 acumula 1,00 por u.t.;
  prioridade 3 acumula 1,5625. Quem tem número de prioridade maior "gasta" o vruntime mais rápido e
  recebe menos CPU.
- Não há quantum fixo: a cada fatia granular (1 u.t. por padrão) o simulador escolhe de novo o menor
  `vruntime`. Se outro processo passou a ter `vruntime` menor, ele assume e o atual é preemptado. A
  duração das "fatias" emerge desse equilíbrio.
- Só paga sobrecarga quando o processo que executa muda.
- Os processos aparecem intercalados em execuções curtas e frequentes no Gantt.
- No exemplo: `ABABCABAA`. Com granularidade 1, as trocas são frequentes: com sobrecarga 1, o CFS pagaria
  uma troca quase a cada u.t. Aumentar a `--granularidade` reduz esse custo.

### LOTERIA (autoral): "sorteio ponderado, quem tem mais bilhetes ganha mais"

Algoritmo autoral. É o único dos 7 que **sorteia**, e por isso é o único que usa a semente (`--seed`).

1. Cada processo recebe **bilhetes** conforme a prioridade: `bilhetes = 100 ÷ prioridade` (inteiro, mínimo 1).
   Prioridade 1 tem 100 bilhetes, prioridade 2 tem 50, prioridade 4 tem 25, prioridade 10 tem 10.
   Processo sem prioridade conta como prioridade 1 (todos ficam com os mesmos bilhetes).
2. A cada quantum, o simulador sorteia **um bilhete** entre todos os bilhetes dos processos prontos. O dono
   do bilhete executa um quantum. Se não terminar, volta para a fila e paga a sobrecarga (como no RR).
3. Quem tem mais bilhetes vence com mais frequência, mas **todo processo pronto tem alguma chance**: não
   existe inanição, nem que a prioridade seja baixíssima.

A semente deixa o sorteio **reprodutível**: a mesma semente sempre gera a mesma linha do tempo, e
sementes diferentes geram sorteios diferentes. Isso permite repetir um resultado numa demonstração e também comparar várias execuções (`--seed 1`, `--seed 2`, ...).

- No exemplo (semente 42, bilhetes A = 50, B = 100, C = 33): `AABBCBAAA`.
  - No instante 2, estão prontos B, C e A (183 bilhetes). O sorteio cai em B, que roda 2 u.t.
  - No instante 4, os prontos são C, A e B (B voltou para o fim da fila). Sai C, que roda 1 u.t. e termina,
    no prazo (deadline absoluto 6).
  - Depois B tem 100 dos 150 bilhetes e vence de novo (roda o 1 u.t. que faltava) e, por último, roda A.
  - Turnaround médio 5,67, sem deadline estourado.
- Com outra semente o resultado muda: a semente 3, por exemplo, sorteia `AAAAABBBC`, com turnaround
  médio 6,33 e 2 deadlines estourados.
- Por ser sorteio, a Loteria **não garante** bom desempenho em um caso específico (nem pior que os outros):
  na média, favorece as prioridades altas e dá algum atendimento a todos.

### Comparando no mesmo exemplo

| Algoritmo | Linha do tempo | Turnaround médio | Deadlines estourados |
|---|---|---|---|
| FCFS | `AAAAABBBC` | 6,33 | 2 |
| SJF | `AAAAACBBB` | 5,67 | 1 |
| RR | `AABBCAABA` | 6,33 | 1 |
| PRIORITY | `AABBBAAAC` | 6,33 | 1 |
| EDF | `AACBBBAAA` | 5,00 | 0 |
| CFS | `ABABCABAA` | 6,00 | 0 |
| LOTERIA (semente 42) | `AABBCBAAA` | 5,67 | 0 |

Com `sobrecarga = 1` os algoritmos preemptivos pioram (cada troca custa 1 u.t. de CPU parada), enquanto
FCFS e SJF não mudam. Para comparação faça: `python main.py --alg ALL --input seu_arquivo.json --overhead 1`.

---

## 8. Gerando todos os resultados de uma vez

```
python gerar_saidas.py
```

Roda os 7 algoritmos em cada caso da pasta `casos/` (`caso1`, `caso_ociosidade`, `caso_prova`) e cria:

- `out/<caso>_<ALG>.png`: Gantt de cada algoritmo;
- `out/<caso>_<ALG>.log`: log, tabela e resumo de cada algoritmo;
- `out/<caso>_comparacao.txt`: tabela comparativa dos 7 algoritmos;
- `docs/RESULTADOS.md`: tabelas comparativas em Markdown, com os destaques de cada caso e uma análise de
  como o quantum (no RR) e a granularidade (no CFS) mudam as métricas.

---

## 9. Testes

```
python -m pytest
```

---

## 10. Problemas comuns

| Sintoma | Causa e solução |
|---|---|
| `ModuleNotFoundError: matplotlib` | rode `pip install -r requirements.txt` |
| `Erro: [Errno 2] ... No such file` | o caminho do `--input` está errado ou você não está na raiz do projeto |
| `Erro: ... sem deadline (obrigatório no algoritmo EDF)` | coloque `deadline` em todos os processos ou use outro algoritmo |
| `Aviso: EDF ignorado` no modo `ALL` | mesmo motivo; os demais algoritmos rodaram normalmente |
| Gantt com tudo cinza depois de certo ponto | o prazo (`chegada + deadline`) já passou; aumente o `deadline` ou confira se não usou `deadline_relativo: false` com valores pequenos |
| Programa trava ao esperar | você usou `--delay` alto; use um valor menor (ex.: 100) |