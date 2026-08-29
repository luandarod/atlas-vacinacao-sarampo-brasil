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


def _cor_por_faixa(pontuacao: float) -> str:
    if pontuacao >= 20:
        return CORAL
    if pontuacao >= 10:
        return OURO
    return VERDE


def plotar_ranking_prioridade(base: pd.DataFrame, caminho_saida: Path) -> plt.Figure:
    aplicar_tema()

    ranking = base.head(10).sort_values("pontuacao_vulnerabilidade", ascending=True)
    rotulos = ranking["municipio"] + "  " + ranking["uf"]
    cores = [_cor_por_faixa(valor) for valor in ranking["pontuacao_vulnerabilidade"]]

    figura, eixo = plt.subplots(figsize=(10.8, 6.2))
    barras = eixo.barh(
        rotulos,
        ranking["pontuacao_vulnerabilidade"],
        color=cores,
        height=0.7,
    )

    eixo.set_title("Prioridade de revisão vacinal para sarampo", loc="left", pad=24)
    eixo.text(
        0,
        1.02,
        "Pontuação inicial: lacuna até 95% + abandono + queda recente",
        transform=eixo.transAxes,
        color=TEXTO_APOIO,
        fontsize=10,
    )
    eixo.set_xlabel("Pontuação de vulnerabilidade")
    eixo.set_ylabel("")
    eixo.set_xlim(0, max(30, ranking["pontuacao_vulnerabilidade"].max() + 3))
    eixo.grid(axis="x")
    eixo.grid(axis="y", visible=False)

    for barra, valor in zip(barras, ranking["pontuacao_vulnerabilidade"]):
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
        "Dados de amostra para validar o fluxo. Trocar por cobertura municipal oficial antes de publicar achados.",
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

    tamanhos = 90 + base["pontuacao_vulnerabilidade"] * 11
    cores = [_cor_por_faixa(valor) for valor in base["pontuacao_vulnerabilidade"]]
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
        "O tamanho da bolha acompanha a mesma pontuação do ranking",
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
        "A área em vermelho marca cobertura abaixo da meta. Isto é priorização de revisão, não previsão de surto.",
        transform=eixo.transAxes,
        color=TEXTO_APOIO,
        fontsize=9,
    )

    for borda in ["top", "right"]:
        eixo.spines[borda].set_visible(False)

    figura.tight_layout()
    _salvar(figura, caminho_saida)
    return figura
