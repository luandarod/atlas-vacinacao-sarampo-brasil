from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw, ImageFont

from src.pontuacao import preparar_triagem_cobertura
from src.social_tokens import DESTAQUE, FUNDO, LINHA, PRIMARIA, TEXTO_APOIO, TINTA


LARGURA = 1080
ALTURA = 1350
ESCALA = 2

MARGEM = 78


def _px(valor: int | float) -> int:
    return round(valor * ESCALA)


def _fonte(nome: str, tamanho: int) -> ImageFont.FreeTypeFont:
    caminho = Path("C:/Windows/Fonts") / nome
    if not caminho.exists():
        caminho = Path("C:/Windows/Fonts/segoeui.ttf")
    return ImageFont.truetype(str(caminho), _px(tamanho))


def _texto(
    desenho: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    texto: str,
    fonte: ImageFont.FreeTypeFont,
    cor: str,
    anchor: str | None = None,
) -> None:
    desenho.text((_px(xy[0]), _px(xy[1])), texto, fill=cor, font=fonte, anchor=anchor)


def _quebrar_linhas(
    desenho: ImageDraw.ImageDraw,
    texto: str,
    fonte: ImageFont.FreeTypeFont,
    largura: int,
) -> list[str]:
    linhas: list[str] = []
    atual = ""
    for palavra in texto.split():
        candidata = f"{atual} {palavra}".strip()
        if desenho.textlength(candidata, font=fonte) <= _px(largura):
            atual = candidata
        else:
            if atual:
                linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas


def _bloco_texto(
    desenho: ImageDraw.ImageDraw,
    x: int,
    y: int,
    texto: str,
    fonte: ImageFont.FreeTypeFont,
    cor: str,
    largura: int,
    entrelinha: int,
) -> int:
    cursor = y
    altura = (fonte.getbbox("Ag")[3] - fonte.getbbox("Ag")[1]) / ESCALA
    for linha in _quebrar_linhas(desenho, texto, fonte, largura):
        _texto(desenho, (x, round(cursor)), linha, fonte, cor)
        cursor += altura + entrelinha
    return round(cursor)


def _marcador(
    desenho: ImageDraw.ImageDraw,
    x: int,
    y: int,
    rotulo: str,
    valor: str,
    alinhamento: str,
) -> None:
    etiqueta = _fonte("CascadiaMono.ttf", 15)
    numero = _fonte("segoeuib.ttf", 56)
    ancora = "la" if alinhamento == "esquerda" else "ra"
    _texto(desenho, (x, y), rotulo, etiqueta, TEXTO_APOIO, ancora)
    _texto(desenho, (x, y + 30), valor, numero, TINTA, ancora)


def _regua_de_cobertura(
    desenho: ImageDraw.ImageDraw,
    cobertura: float,
    meta: float,
    lacuna: float,
    municipio: str,
    uf: str,
) -> None:
    x0 = MARGEM
    x1 = LARGURA - MARGEM
    y = 900
    escala_min, escala_max = 80.0, 100.0
    mapa = lambda valor: x0 + (valor - escala_min) / (escala_max - escala_min) * (x1 - x0)
    x_cobertura = round(mapa(cobertura))
    x_meta = round(mapa(meta))

    legenda = _fonte("CascadiaMono.ttf", 15)
    grande = _fonte("segoeuib.ttf", 66)
    medio = _fonte("segoeuib.ttf", 25)
    corpo = _fonte("segoeui.ttf", 20)

    _texto(desenho, (x0, 668), f"{municipio.upper()}, {uf}  |  MAIOR LACUNA DA AMOSTRA", legenda, PRIMARIA)
    _marcador(desenho, x0, 710, "COBERTURA REGISTRADA", f"{cobertura:.1f}%".replace(".", ","), "esquerda")
    _marcador(desenho, x1, 710, "META DO PNI", f"{meta:.0f}%", "direita")

    desenho.line([(_px(x0), _px(y)), (_px(x1), _px(y))], fill=LINHA, width=_px(3))
    desenho.line([(_px(x_cobertura), _px(y)), (_px(x_meta), _px(y))], fill=DESTAQUE, width=_px(12))
    desenho.ellipse(
        (_px(x_cobertura - 12), _px(y - 12), _px(x_cobertura + 12), _px(y + 12)),
        fill=PRIMARIA,
    )
    desenho.line([(_px(x_meta), _px(y - 42)), (_px(x_meta), _px(y + 42))], fill=TINTA, width=_px(3))

    meio = round((x_cobertura + x_meta) / 2)
    _texto(desenho, (meio, 794), f"{lacuna:.1f} p.p.".replace(".", ","), grande, DESTAQUE, "ma")
    _texto(desenho, (meio, 872), "abaixo da meta", corpo, TEXTO_APOIO, "ma")

    for tick in (80, 85, 90, 95, 100):
        x = round(mapa(tick))
        desenho.line([(_px(x), _px(y + 18)), (_px(x), _px(y + 30))], fill=LINHA, width=_px(2))
        _texto(desenho, (x, y + 52), str(tick), legenda, TEXTO_APOIO, "ma")

    _texto(desenho, (x0, 997), "cobertura da tríplice viral (%)", corpo, TEXTO_APOIO)
    _texto(desenho, (x0, 1050), "A lacuna organiza uma revisão. Não estima risco de surto.", medio, TINTA)


def _manifesto(caminho_saida: Path, maior: pd.Series) -> None:
    manifesto = {
        "artifact": "single-frame",
        "dimensions": {"width": LARGURA, "height": ALTURA},
        "topic": "triagem de cobertura vacinal contra sarampo",
        "data_status": "amostra sintética; não representa achado municipal real",
        "primary_finding": {
            "municipio": maior["municipio"],
            "uf": maior["uf"],
            "coverage_pct": float(maior["cobertura_pct"]),
            "target_pct": float(maior["meta_cobertura_pct"]),
            "gap_percentage_points": float(maior["lacuna_meta_pct"]),
        },
        "method_note": "Triagem de cobertura sem escore composto e sem inferência de risco.",
    }
    caminho_saida.with_suffix(".manifest.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def criar_cartao_post(raiz_projeto: Path) -> Path:
    caminho_dados = raiz_projeto / "data" / "amostra" / "amostra_lacuna_vacinal_municipal.csv"
    maior = preparar_triagem_cobertura(pd.read_csv(caminho_dados)).iloc[0]
    caminho_saida = raiz_projeto / "outputs" / "figuras" / "03_card_post.png"

    imagem = Image.new("RGB", (_px(LARGURA), _px(ALTURA)), FUNDO)
    desenho = ImageDraw.Draw(imagem)
    etiqueta = _fonte("CascadiaMono.ttf", 16)
    titulo = _fonte("segoeuib.ttf", 78)
    subtitulo = _fonte("segoeui.ttf", 29)
    nota = _fonte("segoeui.ttf", 18)

    desenho.rectangle((0, 0, _px(LARGURA), _px(18)), fill=PRIMARIA)
    _texto(desenho, (MARGEM, 78), "ATLAS DE LACUNAS VACINAIS  /  01", etiqueta, PRIMARIA)
    desenho.line([(_px(MARGEM), _px(118)), (_px(LARGURA - MARGEM), _px(118))], fill=LINHA, width=_px(1))

    y_titulo = _bloco_texto(
        desenho,
        MARGEM,
        184,
        "95% não é só uma meta.",
        titulo,
        TINTA,
        820,
        4,
    )
    _bloco_texto(
        desenho,
        MARGEM,
        y_titulo + 30,
        "É o limite que transforma uma cobertura registrada em uma pergunta de revisão.",
        subtitulo,
        TEXTO_APOIO,
        760,
        10,
    )

    desenho.line([(_px(MARGEM), _px(570)), (_px(LARGURA - MARGEM), _px(570))], fill=TINTA, width=_px(2))
    _regua_de_cobertura(
        desenho,
        cobertura=float(maior["cobertura_pct"]),
        meta=float(maior["meta_cobertura_pct"]),
        lacuna=float(maior["lacuna_meta_pct"]),
        municipio=str(maior["municipio"]),
        uf=str(maior["uf"]),
    )

    desenho.line([(_px(MARGEM), _px(1143)), (_px(LARGURA - MARGEM), _px(1143))], fill=LINHA, width=_px(1))
    _texto(desenho, (MARGEM, 1181), "DADOS DE AMOSTRA  /  NÃO INFERE RISCO  /  FONTES NO REPOSITÓRIO", etiqueta, PRIMARIA)
    _texto(desenho, (MARGEM, 1244), "github.com/luandarod/atlas-vacinacao-sarampo-brasil", nota, TEXTO_APOIO)

    imagem.resize((LARGURA, ALTURA), Image.Resampling.LANCZOS).save(caminho_saida, quality=96)
    _manifesto(caminho_saida, maior)
    return caminho_saida


if __name__ == "__main__":
    print(criar_cartao_post(Path.cwd()))
