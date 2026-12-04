"""Gráfico de Gantt (matplotlib): uma linha por processo; o título mostra o turnaround médio.

Cores:
    verde    -> execução
    vermelho -> sobrecarga de contexto
    cinza    -> execução que ocorreu depois do deadline (estouro)
    linha vertical preta -> deadline absoluto do processo
    amarelo  -> processo pronto, esperando a CPU
    faixa azul clara no fundo -> CPU ociosa
"""
import matplotlib

matplotlib.use("Agg")  # desenha direto em arquivo, sem abrir janela
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

from models import Result

GREEN, RED, GRAY, YELLOW = "#2e9e4f", "#d64545", "#8c8c8c", "#f5c518"
IDLE = "#c9d6ea"


def draw_gantt(result: Result, title: str, path: str) -> None:
    order = sorted(result.finished, key=lambda p: (p.arrival_time, p.id))   # ordem das linhas
    row = {p.id: i for i, p in enumerate(order)}                            # id -> número da linha
    by_id = {p.id: p for p in order}
    total = len(result.timeline)
    span = max(total, max((p.deadline or 0) for p in order))                # largura do eixo do tempo

    fig_w = min(26.0, max(8.0, span * 0.32))
    fig_h = 2.0 + 0.6 * len(order)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))

    # 1) um quadradinho por u.t.: CPU ociosa (fundo), execução (verde/cinza) e sobrecarga (vermelho)
    for s in result.timeline:
        if s.kind == "idle":
            ax.axvspan(s.t, s.t + 1, color=IDLE, zorder=0)
            continue
        if s.kind == "overhead":
            color = RED
        else:
            deadline = by_id[s.pid].deadline
            color = GRAY if deadline is not None and s.t >= deadline else GREEN
        ax.barh(row[s.pid], 1, left=s.t, height=0.6, color=color, edgecolor="white",
                linewidth=0.6, zorder=2)

    # 2) espera (amarelo): já chegou, ainda não terminou e não está executando nem em sobrecarga
    busy = {(s.pid, s.t) for s in result.timeline if s.kind in ("exec", "overhead")}
    for p in order:
        for t in range(p.arrival_time, p.completion_time):
            if (p.id, t) not in busy:
                ax.barh(row[p.id], 1, left=t, height=0.6, color=YELLOW, edgecolor="white",
                        linewidth=0.6, zorder=2)

    # 3) linha vertical preta no deadline absoluto
    for p in order:
        if p.deadline is not None:
            y = row[p.id]
            ax.plot([p.deadline, p.deadline], [y - 0.42, y + 0.42], color="black", linewidth=1.8, zorder=3)

    # 4) eixos e título
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([p.id for p in order])
    ax.invert_yaxis()
    ax.set_xlim(0, span + 0.5)
    ax.set_xticks(range(0, span + 1, 1 if span <= 40 else 2 if span <= 80 else 5))
    ax.set_xlabel("tempo (u.t.)")
    avg = sum(p.completion_time - p.arrival_time for p in order) / len(order)
    ax.set_title(f"{title}\nTurnaround médio = {avg:.2f} u.t.")
    ax.grid(axis="x", linestyle=":", alpha=0.4, zorder=1)

    # 5) legenda embaixo (6 itens em 4 colunas = 2 linhas; `bottom` reserva espaço para ela)
    handles = [
        Patch(color=GREEN, label="execução"),
        Patch(color=RED, label="sobrecarga de contexto"),
        Patch(color=GRAY, label="estouro de deadline"),
        Patch(color=YELLOW, label="espera (pronto)"),
        Patch(color=IDLE, label="CPU ociosa"),
        Line2D([0], [0], color="black", linewidth=2, label="deadline (absoluto)"),
    ]
    ncol = 4
    legend_rows = -(-len(handles) // ncol)   # divisão para cima
    bottom = (0.35 * legend_rows + 0.15) / fig_h
    fig.legend(handles=handles, loc="lower center", ncol=ncol, frameon=False)
    fig.tight_layout(rect=(0, bottom, 1, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)
