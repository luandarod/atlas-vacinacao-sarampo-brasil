from __future__ import annotations

from pathlib import Path

import matplotlib.patheffects as efeitos
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
import pandas as pd

from src.pontuacao import calcular_pontuacao_vulnerabilidade


FUNDO = "#10292f"
FUNDO_2 = "#173942"
PAINEL = "#fff8ea"
TINTA = "#13222a"
TEXTO_CLARO = "#f8f1e4"
TEXTO_APOIO = "#78909b"
TEXTO_APOIO_CLARO = "#bdd0d2"
GRADE = "#d9cdb7"
CORAL = "#e2654d"
VERDE = "#2f8b83"
OURO = "#d6a34d"


def _cor_por_faixa(pontuacao: float) -> str:
    if pontuacao >= 20:
        return CORAL
    if pontuacao >= 10:
        return OURO
    return VERDE


def _caixa(
    figura: plt.Figure,
    x: float,
    y: float,
    largura: float,
    altura: float,
    cor: str,
    raio: float = 0.025,
    alpha: float = 1.0,
) -> None:
    figura.patches.append(
        FancyBboxPatch(
            (x, y),
            largura,
            altura,
            boxstyle=f"round,pad=0.012,rounding_size={raio}",
            transform=figura.transFigure,
            facecolor=cor,
            edgecolor="none",
            alpha=alpha,
            zorder=-1,
        )
    )


def _configurar_eixo(eixo: plt.Axes) -> None:
    eixo.set_facecolor(PAINEL)
    eixo.tick_params(axis="both", length=0)
    for borda in eixo.spines.values():
        borda.set_visible(False)


def criar_cartao_post(raiz_projeto: Path) -> Path:
    caminho_dados = (
        raiz_projeto / "data" / "amostra" / "amostra_lacuna_vacinal_municipal.csv"
    )
    caminho_saida = raiz_projeto / "outputs" / "figuras" / "03_card_post.png"

    base = pd.read_csv(caminho_dados)
    pontuacao = calcular_pontuacao_vulnerabilidade(base)
    ranking = pontuacao.head(7).sort_values("pontuacao_vulnerabilidade")
    maior_pontuacao = pontuacao["pontuacao_vulnerabilidade"].max()
    maior_lacuna = pontuacao.loc[pontuacao["pontuacao_vulnerabilidade"].idxmax()]

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "figure.facecolor": FUNDO,
            "axes.facecolor": PAINEL,
            "savefig.facecolor": FUNDO,
            "axes.unicode_minus": False,
        }
    )

    figura = plt.figure(figsize=(9, 11.25), dpi=120, facecolor=FUNDO)
    figura.patches.append(
        Rectangle((0, 0), 1, 1, transform=figura.transFigure, color=FUNDO, zorder=-10)
    )
    figura.patches.append(
        Rectangle(
            (0, 0.86),
            1,
            0.14,
            transform=figura.transFigure,
            color=FUNDO_2,
            zorder=-9,
        )
    )
    figura.patches.append(
        Rectangle(
            (0.055, 0.09),
            0.012,
            0.82,
            transform=figura.transFigure,
            color=CORAL,
            zorder=-8,
        )
    )

    figura.text(
        0.09,
        0.925,
        "SARAMPO | COBERTURA VACINAL",
        color=OURO,
        fontsize=10,
        fontweight="bold",
    )
    figura.text(
        0.09,
        0.845,
        "Onde revisar\nprimeiro?",
        color=TEXTO_CLARO,
        fontsize=40,
        fontweight="bold",
        linespacing=0.95,
        path_effects=[efeitos.withStroke(linewidth=1.2, foreground=FUNDO)],
    )
    figura.text(
        0.09,
        0.785,
        "Um atlas em Python para enxergar lacunas municipais.\nCobertura baixa não é previsão de surto.",
        color=TEXTO_APOIO_CLARO,
        fontsize=12.5,
        linespacing=1.15,
    )

    _caixa(figura, 0.68, 0.805, 0.22, 0.115, "#234852", raio=0.018)
    figura.text(0.705, 0.875, "95%", color=TEXTO_CLARO, fontsize=31, fontweight="bold")
    figura.text(
        0.705,
        0.838,
        "meta de cobertura\nusada na triagem",
        color=TEXTO_APOIO_CLARO,
        fontsize=9.5,
        linespacing=1.1,
    )

    _caixa(figura, 0.09, 0.405, 0.82, 0.335, PAINEL, raio=0.028)
    figura.text(
        0.125,
        0.705,
        "Municípios que a pontuação colocaria na fila de revisão",
        color=TINTA,
        fontsize=15,
        fontweight="bold",
    )
    figura.text(
        0.125,
        0.682,
        "Amostra para testar o fluxo. A leitura real depende da base oficial municipal.",
        color=TEXTO_APOIO,
        fontsize=9.8,
    )

    eixo_ranking = figura.add_axes([0.125, 0.445, 0.735, 0.205])
    _configurar_eixo(eixo_ranking)
    rotulos = ranking["municipio"] + "  " + ranking["uf"]
    eixo_ranking.barh(
        range(len(ranking)),
        ranking["pontuacao_vulnerabilidade"],
        color=[_cor_por_faixa(valor) for valor in ranking["pontuacao_vulnerabilidade"]],
        height=0.58,
    )
    eixo_ranking.set_xlim(-7.8, max(30, maior_pontuacao + 3))
    eixo_ranking.set_ylim(-0.65, len(ranking) - 0.35)
    eixo_ranking.set_xticks([0, 10, 20, 30])
    eixo_ranking.set_yticks([])
    eixo_ranking.grid(axis="x", color=GRADE, linewidth=0.8)
    eixo_ranking.grid(axis="y", visible=False)
    eixo_ranking.tick_params(axis="x", colors=TEXTO_APOIO, labelsize=9)
    for indice, (rotulo, valor) in enumerate(
        zip(rotulos, ranking["pontuacao_vulnerabilidade"])
    ):
        eixo_ranking.text(
            -0.25,
            indice,
            rotulo,
            ha="right",
            va="center",
            fontsize=9.6,
            color=TINTA,
        )
        eixo_ranking.text(
            valor + 0.35,
            indice,
            f"{valor:.1f}",
            ha="left",
            va="center",
            fontsize=9,
            fontweight="bold",
            color=TINTA,
        )

    _caixa(figura, 0.09, 0.16, 0.49, 0.195, PAINEL, raio=0.028)
    figura.text(
        0.125,
        0.322,
        "Cobertura x abandono",
        color=TINTA,
        fontsize=14,
        fontweight="bold",
    )

    eixo_dispersao = figura.add_axes([0.125, 0.195, 0.405, 0.105])
    _configurar_eixo(eixo_dispersao)
    eixo_dispersao.axvspan(0, 95, color=CORAL, alpha=0.09, lw=0)
    eixo_dispersao.axvline(95, color=TINTA, linestyle=(0, (4, 3)), linewidth=1)
    tamanhos = 40 + pontuacao["pontuacao_vulnerabilidade"] * 7
    eixo_dispersao.scatter(
        pontuacao["cobertura_pct"],
        pontuacao["abandono_pct"],
        s=tamanhos,
        c=[_cor_por_faixa(valor) for valor in pontuacao["pontuacao_vulnerabilidade"]],
        alpha=0.9,
        edgecolor=PAINEL,
        linewidth=1,
    )
    eixo_dispersao.set_xlim(pontuacao["cobertura_pct"].min() - 0.8, 96.4)
    eixo_dispersao.set_ylim(
        pontuacao["abandono_pct"].min() - 0.6,
        pontuacao["abandono_pct"].max() + 0.8,
    )
    eixo_dispersao.grid(True, color=GRADE, linewidth=0.7)
    eixo_dispersao.set_xlabel("cobertura (%)", fontsize=8.5, color=TEXTO_APOIO)
    eixo_dispersao.set_ylabel("abandono (%)", fontsize=8.5, color=TEXTO_APOIO)
    eixo_dispersao.tick_params(labelsize=8, colors=TEXTO_APOIO)

    _caixa(figura, 0.62, 0.16, 0.29, 0.195, "#234852", raio=0.028)
    figura.text(
        0.655,
        0.315,
        "Leitura rápida",
        color=TEXTO_CLARO,
        fontsize=13.5,
        fontweight="bold",
    )
    figura.text(
        0.655,
        0.274,
        f"{maior_lacuna['municipio']} aparece no topo da amostra,\ncom {maior_pontuacao:.1f} pontos.",
        color=TEXTO_APOIO_CLARO,
        fontsize=10.5,
        linespacing=1.18,
    )
    figura.text(
        0.655,
        0.221,
        "A pontuação combina lacuna até 95%,\nabandono e queda recente.",
        color=TEXTO_APOIO_CLARO,
        fontsize=10.5,
        linespacing=1.18,
    )
    figura.text(
        0.655,
        0.183,
        "Triagem, não alerta de surto.",
        color=OURO,
        fontsize=10.2,
        fontweight="bold",
    )

    figura.text(
        0.09,
        0.105,
        "Dados de amostra. Trocar pela cobertura municipal oficial antes de publicar achados.",
        color=TEXTO_APOIO_CLARO,
        fontsize=9.4,
    )
    figura.text(
        0.09,
        0.075,
        "Projeto: atlas-vacinacao-sarampo-brasil",
        color=TEXTO_CLARO,
        fontsize=10.5,
        fontweight="bold",
    )

    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(caminho_saida, dpi=120)
    plt.close(figura)
    return caminho_saida


if __name__ == "__main__":
    print(criar_cartao_post(Path.cwd()))
