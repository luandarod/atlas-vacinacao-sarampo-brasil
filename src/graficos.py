from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


TINTA = "#16202a"
TEXTO_APOIO = "#64748b"
GRADE = "#d7dee8"
PAPEL = "#f7f4ed"
PAINEL = "#fffdf7"
AZUL = "#315b96"
VERDE = "#2f7f7a"
OURO = "#c8902e"
CORAL = "#c8614a"


def aplicar_tema() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": PAPEL,
            "axes.facecolor": PAINEL,
            "axes.edgecolor": GRADE,
            "axes.labelcolor": TINTA,
            "axes.titlecolor": TINTA,
            "xtick.color": TEXTO_APOIO,
            "ytick.color": TINTA,
            "grid.color": GRADE,
            "grid.linewidth": 0.8,
            "font.family": "DejaVu Sans",
            "axes.titleweight": "bold",
            "axes.titlesize": 17,
            "axes.labelsize": 10,
        }
    )


def _salvar(figura: plt.Figure, caminho_saida: Path) -> None:
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(
        caminho_saida,
        bbox_inches="tight",
        facecolor=figura.get_facecolor(),
    )


def _cor_por_lacuna(lacuna_meta_pct: float) -> str:
    return CORAL if lacuna_meta_pct > 0 else VERDE


def plotar_ranking_prioridade(base: pd.DataFrame, caminho_saida: Path) -> plt.Figure:
    aplicar_tema()

    ranking = base.head(10).sort_values("lacuna_meta_pct", ascending=True)
    rotulos = ranking["municipio"] + "  " + ranking["uf"]
    cores = [_cor_por_lacuna(valor) for valor in ranking["lacuna_meta_pct"]]

    figura, eixo = plt.subplots(figsize=(10.8, 6.2))
    barras = eixo.barh(
        rotulos,
        ranking["lacuna_meta_pct"],
        color=cores,
        height=0.7,
    )

    eixo.set_title("Lacuna até a meta de cobertura", loc="left", pad=24)
    eixo.text(
        0,
        1.02,
        "Ordenação: lacuna até 95%, continuidade documentada e queda a confirmar",
        transform=eixo.transAxes,
        color=TEXTO_APOIO,
        fontsize=10,
    )
    eixo.set_xlabel("Pontos percentuais abaixo da meta")
    eixo.set_ylabel("")
    eixo.set_xlim(0, max(15, ranking["lacuna_meta_pct"].max() + 2))
    eixo.grid(axis="x")
    eixo.grid(axis="y", visible=False)

    for barra, valor in zip(barras, ranking["lacuna_meta_pct"]):
        eixo.text(
            valor + 0.45,
            barra.get_y() + barra.get_height() / 2,
            f"{valor:.1f}",
            va="center",
            ha="left",
            color=TINTA,
            fontsize=9,
            fontweight="bold",
        )

    eixo.text(
        0,
        -0.16,
        "Dados de amostra. A figura descreve lacuna de cobertura, não risco de surto.",
        transform=eixo.transAxes,
        color=TEXTO_APOIO,
        fontsize=9,
    )

    for borda in ["top", "right", "left"]:
        eixo.spines[borda].set_visible(False)

    figura.tight_layout()
    _salvar(figura, caminho_saida)
    return figura


def plotar_cobertura_abandono(base: pd.DataFrame, caminho_saida: Path) -> plt.Figure:
    aplicar_tema()

    figura, eixo = plt.subplots(figsize=(10.2, 6.4))
    eixo.axvspan(0, 95, color=CORAL, alpha=0.08, lw=0)
    eixo.axvline(95, color=TINTA, linestyle=(0, (4, 3)), linewidth=1.1)
    eixo.text(
        95.15,
        base["abandono_pct"].max() + 0.2,
        "meta de 95%",
        color=TINTA,
        fontsize=9,
    )

    tamanhos = 90 + base["lacuna_meta_pct"] * 18
    cores = [_cor_por_lacuna(valor) for valor in base["lacuna_meta_pct"]]
    eixo.scatter(
        base["cobertura_pct"],
        base["abandono_pct"],
        s=tamanhos,
        c=cores,
        alpha=0.88,
        edgecolor=PAINEL,
        linewidth=1.5,
    )

    for _, linha in base.iterrows():
        eixo.text(
            linha["cobertura_pct"] + 0.12,
            linha["abandono_pct"] + 0.08,
            linha["municipio"],
            fontsize=8,
            color=TINTA,
        )

    eixo.set_title("Cobertura vacinal e sinal de abandono", loc="left", pad=24)
    eixo.text(
        0,
        1.02,
        "O tamanho da bolha acompanha a lacuna até a meta de 95%",
        transform=eixo.transAxes,
        color=TEXTO_APOIO,
        fontsize=10,
    )
    eixo.set_xlabel("Cobertura da tríplice viral (%)")
    eixo.set_ylabel("Abandono ou esquema incompleto (%)")
    eixo.set_xlim(base["cobertura_pct"].min() - 1, 97)
    eixo.set_ylim(base["abandono_pct"].min() - 0.8, base["abandono_pct"].max() + 1.2)
    eixo.grid(True)

    eixo.text(
        0.01,
        -0.16,
        "A área em vermelho marca cobertura abaixo da meta. Isto não estima risco de surto.",
        transform=eixo.transAxes,
        color=TEXTO_APOIO,
        fontsize=9,
    )

    for borda in ["top", "right"]:
        eixo.spines[borda].set_visible(False)

    figura.tight_layout()
    _salvar(figura, caminho_saida)
    return figura
