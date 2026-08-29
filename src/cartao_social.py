from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from src.graficos import CORAL, GRADE, OURO, PAINEL, PAPEL, TEXTO_APOIO, TINTA, VERDE
from src.pontuacao import calcular_pontuacao_vulnerabilidade


def _cor_por_faixa(pontuacao: float) -> str:
    if pontuacao >= 20:
        return CORAL
    if pontuacao >= 10:
        return OURO
    return VERDE


def criar_cartao_post(raiz_projeto: Path) -> Path:
    caminho_dados = (
        raiz_projeto / "data" / "amostra" / "amostra_lacuna_vacinal_municipal.csv"
    )
    caminho_saida = raiz_projeto / "outputs" / "figuras" / "03_card_post.png"

    base = pd.read_csv(caminho_dados)
    pontuacao = calcular_pontuacao_vulnerabilidade(base)
    ranking = pontuacao.head(8).sort_values("pontuacao_vulnerabilidade")

    plt.rcParams.update(
        {
            "figure.facecolor": PAPEL,
            "axes.facecolor": PAINEL,
            "font.family": "DejaVu Sans",
            "axes.titleweight": "bold",
            "axes.edgecolor": GRADE,
            "xtick.color": TEXTO_APOIO,
            "ytick.color": TINTA,
            "axes.labelcolor": TINTA,
        }
    )

    figura = plt.figure(figsize=(9, 11.25), facecolor=PAPEL)
    grade = figura.add_gridspec(
        3,
        1,
        height_ratios=[0.65, 1.45, 1.55],
        hspace=0.38,
        top=0.94,
        bottom=0.08,
        left=0.14,
        right=0.94,
    )

    cabecalho = figura.add_subplot(grade[0])
    cabecalho.axis("off")
    cabecalho.text(
        0,
        0.72,
        "Lacunas vacinais para sarampo no Brasil",
        fontsize=24,
        fontweight="bold",
        color=TINTA,
        va="center",
    )
    cabecalho.text(
        0,
        0.33,
        "Um notebook para priorizar revisão de cobertura municipal, sem tratar lacuna como previsão de surto.",
        fontsize=11.5,
        color=TEXTO_APOIO,
        va="center",
        wrap=True,
    )

    eixo_ranking = figura.add_subplot(grade[1])
    rotulos = ranking["municipio"] + "  " + ranking["uf"]
    cores = [_cor_por_faixa(valor) for valor in ranking["pontuacao_vulnerabilidade"]]
    barras = eixo_ranking.barh(
        rotulos,
        ranking["pontuacao_vulnerabilidade"],
        color=cores,
        height=0.68,
    )
    eixo_ranking.set_title("Por onde começar a revisão?", loc="left", fontsize=15, pad=12)
    eixo_ranking.set_xlabel("Pontuação de vulnerabilidade", fontsize=9)
    eixo_ranking.set_xlim(0, max(30, ranking["pontuacao_vulnerabilidade"].max() + 3))
    eixo_ranking.grid(axis="x", color=GRADE, linewidth=0.8)
    eixo_ranking.grid(axis="y", visible=False)
    for barra, valor in zip(barras, ranking["pontuacao_vulnerabilidade"]):
        eixo_ranking.text(
            valor + 0.45,
            barra.get_y() + barra.get_height() / 2,
            f"{valor:.1f}",
            ha="left",
            va="center",
            fontsize=8.5,
            fontweight="bold",
            color=TINTA,
        )
    for borda in ["top", "right", "left"]:
        eixo_ranking.spines[borda].set_visible(False)

    eixo_dispersao = figura.add_subplot(grade[2])
    eixo_dispersao.axvspan(0, 95, color=CORAL, alpha=0.08, lw=0)
    eixo_dispersao.axvline(95, color=TINTA, linestyle=(0, (4, 3)), linewidth=1)
    eixo_dispersao.text(
        95.15,
        pontuacao["abandono_pct"].max() + 0.15,
        "meta 95%",
        fontsize=8.5,
        color=TINTA,
    )
    tamanhos = 75 + pontuacao["pontuacao_vulnerabilidade"] * 9
    cores = [_cor_por_faixa(valor) for valor in pontuacao["pontuacao_vulnerabilidade"]]
    eixo_dispersao.scatter(
        pontuacao["cobertura_pct"],
        pontuacao["abandono_pct"],
        s=tamanhos,
        c=cores,
        alpha=0.9,
        edgecolor=PAINEL,
        linewidth=1.4,
    )
    for _, linha in pontuacao.iterrows():
        eixo_dispersao.text(
            linha["cobertura_pct"] + 0.13,
            linha["abandono_pct"] + 0.08,
            linha["municipio"],
            fontsize=7.5,
            color=TINTA,
        )
    eixo_dispersao.set_title("Cobertura baixa ou abandono?", loc="left", fontsize=15, pad=12)
    eixo_dispersao.set_xlabel("Cobertura da tríplice viral (%)", fontsize=9)
    eixo_dispersao.set_ylabel("Abandono ou esquema incompleto (%)", fontsize=9)
    eixo_dispersao.set_xlim(pontuacao["cobertura_pct"].min() - 1, 97)
    eixo_dispersao.set_ylim(
        pontuacao["abandono_pct"].min() - 0.8,
        pontuacao["abandono_pct"].max() + 1.2,
    )
    eixo_dispersao.grid(True, color=GRADE, linewidth=0.8)
    for borda in ["top", "right"]:
        eixo_dispersao.spines[borda].set_visible(False)

    figura.text(
        0.14,
        0.035,
        "Dados de amostra. Trocar por cobertura municipal oficial antes de publicar achados.",
        fontsize=8.5,
        color=TEXTO_APOIO,
    )

    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(caminho_saida, bbox_inches="tight", facecolor=PAPEL, dpi=180)
    plt.close(figura)
    return caminho_saida


if __name__ == "__main__":
    print(criar_cartao_post(Path.cwd()))
