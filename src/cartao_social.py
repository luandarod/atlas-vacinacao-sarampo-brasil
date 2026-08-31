from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import pandas as pd

from src.pontuacao import calcular_pontuacao_vulnerabilidade


LARGURA = 1080
ALTURA = 1350
ESCALA = 2

PAPEL = "#f8f1e7"
TINTA = "#13232b"
TEXTO = "#40525b"
TEXTO_FRACO = "#7b8b91"
LINHA = "#ddcdb8"
TRILHO = "#eadfce"
VERMELHO = "#df5b4f"
VERMELHO_CLARO = "#f3ded8"
VERDE = "#2f8a82"
AMARELO = "#c99538"
AZUL = "#113642"
AZUL_2 = "#24515c"
BRANCO = "#fffdfa"


def _xy(valor: int | float) -> int:
    return int(round(valor * ESCALA))


def _fonte(arquivo: str, tamanho: int) -> ImageFont.FreeTypeFont:
    caminho = Path("C:/Windows/Fonts") / arquivo
    if not caminho.exists():
        caminho = Path("C:/Windows/Fonts/segoeui.ttf")
    return ImageFont.truetype(str(caminho), tamanho * ESCALA)


def _texto(
    desenho: ImageDraw.ImageDraw,
    x: int,
    y: int,
    texto: str,
    fonte: ImageFont.FreeTypeFont,
    cor: str,
    anchor: str | None = None,
) -> None:
    desenho.text((_xy(x), _xy(y)), texto, font=fonte, fill=cor, anchor=anchor)


def _caixa(
    desenho: ImageDraw.ImageDraw,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    cor: str,
    raio: int,
    contorno: str | None = None,
) -> None:
    desenho.rounded_rectangle(
        (_xy(x0), _xy(y0), _xy(x1), _xy(y1)),
        radius=_xy(raio),
        fill=cor,
        outline=contorno,
        width=_xy(1),
    )


def _texto_em_linhas(
    desenho: ImageDraw.ImageDraw,
    x: int,
    y: int,
    texto: str,
    fonte: ImageFont.FreeTypeFont,
    cor: str,
    largura: int,
    entrelinha: int = 8,
) -> int:
    linhas: list[str] = []
    atual = ""
    for palavra in texto.split():
        candidata = f"{atual} {palavra}".strip()
        if desenho.textlength(candidata, font=fonte) <= _xy(largura):
            atual = candidata
        else:
            if atual:
                linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)

    cursor = y
    altura_linha = (fonte.getbbox("Ag")[3] - fonte.getbbox("Ag")[1]) / ESCALA
    for linha in linhas:
        _texto(desenho, x, int(cursor), linha, fonte, cor)
        cursor += altura_linha + entrelinha
    return int(cursor)


def _cor(valor: float) -> str:
    return VERMELHO if valor >= 20 else VERDE


def _ranking(desenho: ImageDraw.ImageDraw, dados: pd.DataFrame) -> None:
    titulo = _fonte("segoeuib.ttf", 31)
    apoio = _fonte("segoeui.ttf", 18)
    rotulo = _fonte("segoeui.ttf", 19)
    rotulo_bold = _fonte("segoeuib.ttf", 19)
    valor_fonte = _fonte("segoeuib.ttf", 18)
    tick_fonte = _fonte("segoeui.ttf", 15)

    x0 = 78
    y0 = 420
    label_x = 78
    barra_x = 350
    valor_x = 965
    trilho_w = 560
    linha_h = 52
    maximo = 30

    _texto(desenho, x0, y0, "Ranking de prioridade", titulo, TINTA)
    _texto(
        desenho,
        x0,
        y0 + 43,
        "Quanto maior a barra, mais cedo eu revisaria cobertura e dado municipal.",
        apoio,
        TEXTO,
    )

    grade_topo = y0 + 94
    grade_base = grade_topo + linha_h * len(dados) - 22
    for tick in [0, 10, 20, 30]:
        tx = barra_x + int(trilho_w * tick / maximo)
        desenho.line(
            [(_xy(tx), _xy(grade_topo - 20)), (_xy(tx), _xy(grade_base))],
            fill=LINHA,
            width=_xy(1),
        )
        _texto(desenho, tx, grade_base + 18, str(tick), tick_fonte, TEXTO_FRACO, anchor="ma")

    for i, linha in enumerate(dados.itertuples()):
        y = grade_topo + i * linha_h
        valor = float(linha.pontuacao_vulnerabilidade)
        largura = int(trilho_w * valor / maximo)
        cidade = f"{linha.municipio} {linha.uf}"
        fonte_cidade = rotulo_bold if i == 0 else rotulo

        _texto(desenho, label_x, y + 13, cidade, fonte_cidade, TINTA)
        _caixa(desenho, barra_x, y, barra_x + trilho_w, y + 27, TRILHO, 14)
        _caixa(desenho, barra_x, y, barra_x + largura, y + 27, _cor(valor), 14)
        _texto(desenho, valor_x, y + 13, f"{valor:.1f}", valor_fonte, TINTA, anchor="rm")


def _dispersao(desenho: ImageDraw.ImageDraw, dados: pd.DataFrame) -> None:
    titulo = _fonte("segoeuib.ttf", 25)
    apoio = _fonte("segoeui.ttf", 16)
    miuda = _fonte("segoeui.ttf", 13)
    miuda_bold = _fonte("segoeuib.ttf", 13)

    x0 = 78
    y0 = 930
    w = 455
    h = 240
    px0 = x0 + 42
    py0 = y0 + 78
    px1 = x0 + w - 34
    py1 = y0 + h - 48

    _caixa(desenho, x0 - 8, y0 - 20, x0 + w, y0 + h + 20, BRANCO, 28, "#eadcc9")
    _texto(desenho, x0 + 24, y0 + 18, "Cobertura x abandono", titulo, TINTA)
    _texto(desenho, x0 + 24, y0 + 52, "Pontos sem rótulo para não embolar.", apoio, TEXTO)

    desenho.rectangle((_xy(px0), _xy(py0), _xy(px1), _xy(py1)), fill="#fff2e9")
    min_x, max_x = 82, 96
    min_y, max_y = 4, 15

    def mapa_x(valor: float) -> int:
        return int(px0 + (valor - min_x) / (max_x - min_x) * (px1 - px0))

    def mapa_y(valor: float) -> int:
        return int(py1 - (valor - min_y) / (max_y - min_y) * (py1 - py0))

    meta = mapa_x(95)
    desenho.rectangle((_xy(px0), _xy(py0), _xy(meta), _xy(py1)), fill=VERMELHO_CLARO)
    for tick in [85, 90, 95]:
        tx = mapa_x(tick)
        desenho.line([(_xy(tx), _xy(py0)), (_xy(tx), _xy(py1))], fill=LINHA, width=_xy(1))
        _texto(desenho, tx, py1 + 14, str(tick), miuda, TEXTO_FRACO, anchor="ma")
    for tick in [5, 10, 15]:
        ty = mapa_y(tick)
        desenho.line([(_xy(px0), _xy(ty)), (_xy(px1), _xy(ty))], fill=LINHA, width=_xy(1))
        _texto(desenho, px0 - 9, ty, str(tick), miuda, TEXTO_FRACO, anchor="rm")

    desenho.line([(_xy(meta), _xy(py0)), (_xy(meta), _xy(py1))], fill=AZUL, width=_xy(3))
    _texto(desenho, meta - 7, py0 - 20, "meta 95%", miuda_bold, AZUL, anchor="ra")

    for linha in dados.itertuples():
        valor = float(linha.pontuacao_vulnerabilidade)
        cx = mapa_x(float(linha.cobertura_pct))
        cy = mapa_y(float(linha.abandono_pct))
        raio = 7 + int(valor / 5)
        desenho.ellipse(
            (_xy(cx - raio), _xy(cy - raio), _xy(cx + raio), _xy(cy + raio)),
            fill=_cor(valor),
            outline=BRANCO,
            width=_xy(3),
        )

    _texto(desenho, px0, py1 + 43, "cobertura (%)", miuda, TEXTO_FRACO)


def _nota(desenho: ImageDraw.ImageDraw, maior: pd.Series) -> None:
    titulo = _fonte("segoeuib.ttf", 28)
    corpo = _fonte("segoeui.ttf", 22)
    destaque = _fonte("segoeuib.ttf", 20)

    x0 = 612
    y0 = 910
    _caixa(desenho, x0, y0, 1002, 1190, AZUL, 30)
    _texto(desenho, x0 + 42, y0 + 48, "Leitura rápida", titulo, BRANCO)
    _texto_em_linhas(
        desenho,
        x0 + 42,
        y0 + 96,
        f"{maior['municipio']} lidera a amostra com {maior['pontuacao_vulnerabilidade']:.1f} pontos.",
        corpo,
        "#d9e8e6",
        290,
        8,
    )
    _texto_em_linhas(
        desenho,
        x0 + 42,
        y0 + 178,
        "Não é alerta de surto. É fila de checagem.",
        corpo,
        "#d9e8e6",
        290,
        8,
    )
    _texto(desenho, x0 + 42, y0 + 238, "dado de amostra", destaque, AMARELO)


def criar_cartao_post(raiz_projeto: Path) -> Path:
    caminho_dados = raiz_projeto / "data" / "amostra" / "amostra_lacuna_vacinal_municipal.csv"
    caminho_saida = raiz_projeto / "outputs" / "figuras" / "03_card_post.png"

    dados = pd.read_csv(caminho_dados)
    pontuacao = calcular_pontuacao_vulnerabilidade(dados)
    ranking = pontuacao.head(7)
    maior = pontuacao.iloc[0]

    imagem = Image.new("RGB", (_xy(LARGURA), _xy(ALTURA)), PAPEL)
    desenho = ImageDraw.Draw(imagem)

    tag = _fonte("segoeuib.ttf", 18)
    titulo = _fonte("segoeuib.ttf", 65)
    subtitulo = _fonte("segoeui.ttf", 23)
    numero = _fonte("segoeuib.ttf", 42)
    numero_texto = _fonte("segoeui.ttf", 18)
    rodape = _fonte("segoeui.ttf", 17)
    link = _fonte("segoeuib.ttf", 19)

    desenho.rectangle((0, 0, _xy(LARGURA), _xy(330)), fill=AZUL)
    desenho.rectangle((0, _xy(330), _xy(LARGURA), _xy(343)), fill=VERMELHO)
    desenho.line([(_xy(78), _xy(78)), (_xy(190), _xy(78))], fill=AMARELO, width=_xy(5))

    _texto(desenho, 78, 100, "SARAMPO NO BRASIL", tag, AMARELO)
    _texto(desenho, 78, 145, "Onde revisar primeiro?", titulo, BRANCO)
    _texto(
        desenho,
        78,
        240,
        "Um estudo em Python para organizar lacunas municipais sem vender previsão de surto.",
        subtitulo,
        "#d7e6e3",
    )

    _caixa(desenho, 790, 94, 1002, 220, AZUL_2, 28)
    _texto(desenho, 828, 120, "95%", numero, BRANCO)
    _texto(desenho, 830, 174, "meta usada\nna triagem", numero_texto, "#cfe0dd")

    _ranking(desenho, ranking)
    _dispersao(desenho, pontuacao)
    _nota(desenho, maior)

    _texto(
        desenho,
        78,
        1258,
        "Dados de amostra. Trocar pela base municipal oficial antes de publicar achados.",
        rodape,
        TEXTO_FRACO,
    )
    _texto(
        desenho,
        78,
        1296,
        "github.com/luandarod/atlas-vacinacao-sarampo-brasil",
        link,
        TINTA,
    )

    imagem = imagem.resize((LARGURA, ALTURA), Image.Resampling.LANCZOS)
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    imagem.save(caminho_saida, quality=96)
    return caminho_saida


if __name__ == "__main__":
    print(criar_cartao_post(Path.cwd()))
