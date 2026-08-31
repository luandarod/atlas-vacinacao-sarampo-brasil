from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import pandas as pd

from src.pontuacao import calcular_pontuacao_vulnerabilidade


LARGURA = 1080
ALTURA = 1350
ESCALA = 2

PAPEL = "#fbf6ed"
PAPEL_2 = "#f1e7d6"
TINTA = "#17242b"
CINZA = "#66747a"
LINHA = "#d8cab7"
AZUL = "#12333d"
AZUL_2 = "#24515c"
CORAL = "#e35f4f"
VERDE = "#2f8c83"
OURO = "#d7a33f"
BRANCO = "#fffdf8"


def _fonte(arquivo: str, tamanho: int) -> ImageFont.FreeTypeFont:
    caminho = Path("C:/Windows/Fonts") / arquivo
    return ImageFont.truetype(str(caminho), tamanho * ESCALA)


def _xy(valor: int | float) -> int:
    return int(round(valor * ESCALA))


def _caixa(
    desenho: ImageDraw.ImageDraw,
    xy: tuple[int, int, int, int],
    cor: str,
    raio: int = 28,
    contorno: str | None = None,
    largura_contorno: int = 1,
) -> None:
    desenho.rounded_rectangle(
        tuple(_xy(v) for v in xy),
        radius=_xy(raio),
        fill=cor,
        outline=contorno,
        width=_xy(largura_contorno),
    )


def _texto(
    desenho: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    texto: str,
    fonte: ImageFont.FreeTypeFont,
    cor: str,
    anchor: str | None = None,
) -> None:
    desenho.text((_xy(xy[0]), _xy(xy[1])), texto, font=fonte, fill=cor, anchor=anchor)


def _texto_multilinha(
    desenho: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    texto: str,
    fonte: ImageFont.FreeTypeFont,
    cor: str,
    largura: int,
    entrelinha: int = 6,
) -> int:
    linhas: list[str] = []
    linha_atual = ""
    for palavra in texto.split():
        candidata = f"{linha_atual} {palavra}".strip()
        if desenho.textlength(candidata, font=fonte) <= _xy(largura):
            linha_atual = candidata
        else:
            linhas.append(linha_atual)
            linha_atual = palavra
    if linha_atual:
        linhas.append(linha_atual)

    y = xy[1]
    altura_linha = (fonte.getbbox("Ag")[3] - fonte.getbbox("Ag")[1]) / ESCALA
    for linha in linhas:
        _texto(desenho, (xy[0], int(y)), linha, fonte, cor)
        y += altura_linha + entrelinha
    return int(y)


def _cor_por_faixa(pontuacao: float) -> str:
    if pontuacao >= 20:
        return CORAL
    if pontuacao >= 10:
        return OURO
    return VERDE


def _desenhar_ranking(
    desenho: ImageDraw.ImageDraw,
    ranking: pd.DataFrame,
    x: int,
    y: int,
    largura: int,
) -> None:
    fonte_titulo = _fonte("segoeuib.ttf", 30)
    fonte_sub = _fonte("segoeui.ttf", 17)
    fonte_rotulo = _fonte("seguisb.ttf", 18)
    fonte_valor = _fonte("segoeuib.ttf", 17)
    fonte_tick = _fonte("segoeui.ttf", 15)

    maximo = 30
    label_w = 230
    barra_x = x + label_w
    barra_w = largura - label_w - 70
    linha_h = 47
    inicio_y = y + 86

    _texto(desenho, (x, y), "Ranking de prioridade", fonte_titulo, TINTA)
    _texto(
        desenho,
        (x, y + 42),
        "Lacuna até 95%, abandono e queda recente viram uma fila de checagem.",
        fonte_sub,
        CINZA,
    )

    for tick in [0, 10, 20, 30]:
        tx = barra_x + int(barra_w * tick / maximo)
        desenho.line(
            [(_xy(tx), _xy(inicio_y - 14)), (_xy(tx), _xy(inicio_y + linha_h * len(ranking) - 18))],
            fill=LINHA,
            width=_xy(1),
        )
        _texto(desenho, (tx, inicio_y + linha_h * len(ranking) - 4), str(tick), fonte_tick, CINZA, anchor="ma")

    for indice, linha in enumerate(ranking.itertuples()):
        cy = inicio_y + indice * linha_h
        rotulo = f"{linha.municipio} {linha.uf}"
        valor = float(linha.pontuacao_vulnerabilidade)
        comprimento = int(barra_w * valor / maximo)

        _texto(desenho, (barra_x - 16, cy + 13), rotulo, fonte_rotulo, TINTA, anchor="ra")
        _caixa(desenho, (barra_x, cy, barra_x + barra_w, cy + 26), PAPEL_2, raio=13)
        _caixa(desenho, (barra_x, cy, barra_x + comprimento, cy + 26), _cor_por_faixa(valor), raio=13)
        _texto(
            desenho,
            (barra_x + comprimento + 14, cy + 13),
            f"{valor:.1f}",
            fonte_valor,
            TINTA,
            anchor="lm",
        )


def _desenhar_dispersao(
    desenho: ImageDraw.ImageDraw,
    base: pd.DataFrame,
    x: int,
    y: int,
    largura: int,
    altura: int,
) -> None:
    fonte_titulo = _fonte("segoeuib.ttf", 25)
    fonte_sub = _fonte("segoeui.ttf", 16)
    fonte_tick = _fonte("segoeui.ttf", 13)
    fonte_label = _fonte("seguisb.ttf", 13)

    _texto(desenho, (x, y), "Cobertura x abandono", fonte_titulo, TINTA)
    _texto(desenho, (x, y + 34), "Cada ponto é um município da amostra.", fonte_sub, CINZA)

    px0, py0 = x + 34, y + 90
    px1, py1 = x + largura - 22, y + altura - 42
    min_x, max_x = 82, 96
    min_y, max_y = 4, 15

    def mapa_x(valor: float) -> int:
        return int(px0 + (valor - min_x) / (max_x - min_x) * (px1 - px0))

    def mapa_y(valor: float) -> int:
        return int(py1 - (valor - min_y) / (max_y - min_y) * (py1 - py0))

    _caixa(desenho, (px0, py0, px1, py1), "#fff3e5", raio=18)
    desenho.rectangle([_xy(px0), _xy(py0), _xy(mapa_x(95)), _xy(py1)], fill="#fae3db")

    for tick in [85, 90, 95]:
        tx = mapa_x(tick)
        desenho.line([(_xy(tx), _xy(py0)), (_xy(tx), _xy(py1))], fill=LINHA, width=_xy(1))
        _texto(desenho, (tx, py1 + 12), str(tick), fonte_tick, CINZA, anchor="ma")
    for tick in [5, 10, 15]:
        ty = mapa_y(tick)
        desenho.line([(_xy(px0), _xy(ty)), (_xy(px1), _xy(ty))], fill=LINHA, width=_xy(1))
        _texto(desenho, (px0 - 10, ty), str(tick), fonte_tick, CINZA, anchor="rm")

    meta_x = mapa_x(95)
    desenho.line([(_xy(meta_x), _xy(py0)), (_xy(meta_x), _xy(py1))], fill=AZUL, width=_xy(3))
    _texto(desenho, (meta_x - 6, py0 - 18), "meta 95%", fonte_label, AZUL, anchor="ra")

    for linha in base.itertuples():
        cx = mapa_x(float(linha.cobertura_pct))
        cy = mapa_y(float(linha.abandono_pct))
        raio = 7 + int(float(linha.pontuacao_vulnerabilidade) / 5)
        desenho.ellipse(
            [_xy(cx - raio), _xy(cy - raio), _xy(cx + raio), _xy(cy + raio)],
            fill=_cor_por_faixa(float(linha.pontuacao_vulnerabilidade)),
            outline=BRANCO,
            width=_xy(3),
        )

    _texto(desenho, (px0, py1 + 34), "cobertura (%)", fonte_tick, CINZA)
    _texto(desenho, (px0, py0 - 22), "abandono (%)", fonte_tick, CINZA)


def criar_cartao_post(raiz_projeto: Path) -> Path:
    caminho_dados = raiz_projeto / "data" / "amostra" / "amostra_lacuna_vacinal_municipal.csv"
    caminho_saida = raiz_projeto / "outputs" / "figuras" / "03_card_post.png"

    dados = pd.read_csv(caminho_dados)
    pontuacao = calcular_pontuacao_vulnerabilidade(dados)
    ranking = pontuacao.head(7)
    maior = pontuacao.iloc[0]

    imagem = Image.new("RGB", (LARGURA * ESCALA, ALTURA * ESCALA), PAPEL)
    desenho = ImageDraw.Draw(imagem)

    fonte_tag = _fonte("segoeuib.ttf", 19)
    fonte_titulo = _fonte("segoeuib.ttf", 58)
    fonte_intro = _fonte("segoeui.ttf", 21)
    fonte_numero = _fonte("segoeuib.ttf", 44)
    fonte_card = _fonte("segoeui.ttf", 18)
    fonte_bloco_titulo = _fonte("segoeuib.ttf", 29)
    fonte_bloco = _fonte("segoeui.ttf", 21)
    fonte_bloco_menor = _fonte("segoeui.ttf", 19)
    fonte_bloco_destaque = _fonte("segoeuib.ttf", 20)
    fonte_rodape = _fonte("segoeui.ttf", 17)
    fonte_link = _fonte("segoeuib.ttf", 19)

    desenho.rectangle([0, 0, _xy(LARGURA), _xy(318)], fill=AZUL)
    desenho.rectangle([0, _xy(318), _xy(LARGURA), _xy(332)], fill=CORAL)

    _texto(desenho, (78, 70), "SARAMPO NO BRASIL", fonte_tag, OURO)
    _texto(desenho, (78, 116), "Onde revisar\nprimeiro?", fonte_titulo, BRANCO)
    _texto(
        desenho,
        (78, 258),
        "Um estudo em Python para transformar cobertura municipal em uma lista honesta de checagem.",
        fonte_intro,
        "#d8e8e6",
    )

    _caixa(desenho, (778, 82, 1008, 222), AZUL_2, raio=30)
    _texto(desenho, (815, 112), "95%", fonte_numero, BRANCO)
    _texto(desenho, (817, 168), "meta usada\nna triagem", fonte_card, "#cfe1df")

    _caixa(desenho, (70, 385, 1010, 870), BRANCO, raio=36, contorno="#eadcc9")
    _desenhar_ranking(desenho, ranking, 118, 432, 870)

    _caixa(desenho, (70, 915, 590, 1205), BRANCO, raio=34, contorno="#eadcc9")
    _desenhar_dispersao(desenho, pontuacao, 112, 955, 435, 220)

    _caixa(desenho, (625, 915, 1010, 1205), AZUL, raio=34)
    _texto(desenho, (668, 965), "Leitura rápida", fonte_bloco_titulo, BRANCO)
    _texto_multilinha(
        desenho,
        (668, 1017),
        f"{maior['municipio']} lidera a amostra com {maior['pontuacao_vulnerabilidade']:.1f} pontos.",
        fonte_bloco,
        "#d8e8e6",
        285,
        entrelinha=7,
    )
    _texto_multilinha(
        desenho,
        (668, 1100),
        "A pergunta não é onde há surto. É onde vale conferir dado, cobertura e busca ativa.",
        fonte_bloco_menor,
        "#d8e8e6",
        285,
        entrelinha=7,
    )
    _texto(desenho, (668, 1165), "triagem, não alarme", fonte_bloco_destaque, OURO)

    _texto(
        desenho,
        (78, 1260),
        "Dados de amostra. Trocar por base municipal oficial antes de publicar achados.",
        fonte_rodape,
        CINZA,
    )
    _texto(
        desenho,
        (78, 1295),
        "github.com/luandarod/atlas-vacinacao-sarampo-brasil",
        fonte_link,
        TINTA,
    )

    imagem = imagem.resize((LARGURA, ALTURA), Image.Resampling.LANCZOS)
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    imagem.save(caminho_saida, quality=95)
    return caminho_saida


if __name__ == "__main__":
    print(criar_cartao_post(Path.cwd()))
