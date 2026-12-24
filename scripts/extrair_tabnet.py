"""Extrai cobertura municipal de tríplice viral direto do TabNet/DATASUS.

Sem dependências externas: só a biblioteca padrão, para rodar em qualquer runner.

O TabNet não tem API. O caminho é o mesmo que um humano faria no navegador:
ler o formulário, montar a consulta e pedir o CSV que ele gera do lado do servidor.
O formulário é lido a cada execução em vez de ter os parâmetros fixos no código,
então anos novos entram sozinhos quando o DATASUS publica.

Uso:
    python scripts/extrair_tabnet.py [--ano-inicial 2015] [--saida data/bruto]
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

# O TabNet costuma recusar conexao de fora do Brasil. Tentamos HTTPS e HTTP
# antes de desistir, porque o bloqueio nem sempre cobre as duas portas.
ESQUEMAS = ("https", "http")
BASE = "https://tabnet.datasus.gov.br/cgi/"
DEF = "bd_pni/cpnibr.def"
FORM = BASE + "dhdat.exe?" + DEF
ACAO = BASE + "webtabx.exe?" + DEF
UA = "atlas-vacinacao-sarampo-brasil/1.0 (+https://github.com/luandarod/atlas-vacinacao-sarampo-brasil)"
TIMEOUT = 180

DOSES = {"d1": "triplice viral d1", "d2": "triplice viral d2"}


def normalizar(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s).strip().lower()


class LeitorDeFormulario(HTMLParser):
    """Coleta selects (nome -> [(value, texto)]) e inputs hidden."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.selects: dict[str, list[tuple[str, str]]] = {}
        self.hidden: dict[str, str] = {}
        self._select: str | None = None
        self._valor: str | None = None
        self._texto: list[str] = []

    def _fechar_opcao(self) -> None:
        """O TabNet nao fecha <option>, entao a opcao so termina na proxima tag."""
        if self._select and self._valor is not None:
            texto = "".join(self._texto).strip()
            if texto:
                self.selects[self._select].append((self._valor, texto))
        self._valor, self._texto = None, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "option":
            self._fechar_opcao()
        if tag == "select" and a.get("name"):
            self._fechar_opcao()
            self._select = a["name"]
            self.selects.setdefault(self._select, [])
        elif tag == "option" and self._select:
            self._valor = a.get("value", "")
            self._texto = []
        elif tag == "input" and a.get("type") == "hidden" and a.get("name"):
            self.hidden[a["name"]] = a.get("value", "")

    def handle_data(self, data):
        if self._valor is not None:
            self._texto.append(data)

    def handle_endtag(self, tag):
        if tag in ("option", "select"):
            self._fechar_opcao()
        if tag == "select":
            self._select = None

    def close(self):
        self._fechar_opcao()
        super().close()


def buscar(url: str, dados: bytes | None = None) -> bytes:
    erros = []
    for esquema in ESQUEMAS:
        tentativa = re.sub(r"^https?", esquema, url)
        req = urllib.request.Request(tentativa, data=dados, headers={"User-Agent": UA})
        if dados is not None:
            req.add_header("Content-Type", "application/x-www-form-urlencoded")
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return r.read()
        except Exception as e:                      # noqa: BLE001 - queremos o motivo de cada esquema
            erros.append(f"{esquema}: {e}")
    raise SystemExit(
        "nao consegui falar com o TabNet (" + "; ".join(erros) + "). "
        "O DATASUS costuma bloquear faixas de datacenter fora do Brasil; "
        "rode a extracao de uma rede brasileira."
    )


def escolher(opcoes: list[tuple[str, str]], alvo: str) -> str:
    alvo = normalizar(alvo)
    for valor, texto in opcoes:
        if normalizar(texto) == alvo:
            return valor
    disponiveis = ", ".join(sorted({t for _, t in opcoes})[:12])
    raise SystemExit(f"opção '{alvo}' não existe no formulário. Há: {disponiveis}")


def consultar(form: LeitorDeFormulario, dose: str, ano_inicial: int) -> tuple[str, list[str]]:
    """Devolve o CSV cru do TabNet e a lista de anos pedidos."""
    campos: list[tuple[str, str]] = [
        ("Linha", escolher(form.selects["Linha"], "Município")),
        ("Coluna", escolher(form.selects["Coluna"], "Ano")),
        ("Incremento", escolher(form.selects["Incremento"], DOSES[dose])),
    ]

    anos = [(v, t) for v, t in form.selects["PAno"] if t.strip().isdigit() and int(t) >= ano_inicial]
    if not anos:
        raise SystemExit(f"nenhum ano >= {ano_inicial} disponível no TabNet")
    campos += [("PAno", v) for v, _ in anos]

    # Sem recorte: toda seleção geográfica ou temática fica em "todas as categorias".
    for nome in form.selects:
        if nome.startswith("S") and nome not in ("SRegiao",):
            campos.append((nome, "TODAS_AS_CATEGORIAS__"))

    campos += list(form.hidden.items())
    campos += [("formato", "table"), ("mostre", "Mostra")]

    corpo = urllib.parse.urlencode(campos, encoding="latin-1", errors="replace").encode()
    html = buscar(ACAO, corpo).decode("iso-8859-1", "replace")
    m = re.search(r"HREF=(csv/[A-Za-z0-9_.-]+\.csv)", html, re.I)
    if not m:
        raise SystemExit("o TabNet respondeu sem link de CSV; o formulário pode ter mudado")
    return buscar(BASE + m.group(1)).decode("iso-8859-1"), [t for _, t in anos]


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ano-inicial", type=int, default=2015)
    p.add_argument("--saida", default="data/bruto")
    args = p.parse_args()

    destino = Path(args.saida)
    destino.mkdir(parents=True, exist_ok=True)

    form = LeitorDeFormulario()
    form.feed(buscar(FORM).decode("iso-8859-1", "replace"))
    form.close()
    if "Incremento" not in form.selects:
        raise SystemExit("não consegui ler o formulário do TabNet")

    for dose in DOSES:
        csv_cru, anos = consultar(form, dose, args.ano_inicial)
        caminho = destino / f"cobertura_triplice_viral_{dose}.csv"
        caminho.write_text(csv_cru, encoding="utf-8")
        linhas = sum(1 for l in csv_cru.splitlines() if re.match(r'^"\d{6} ', l))
        print(f"{dose}: {linhas} municípios, anos {anos[-1]}-{anos[0]} -> {caminho}")
        if linhas < 5000:
            raise SystemExit(f"{dose} voltou com {linhas} municípios; esperado mais de 5000")

    return 0


if __name__ == "__main__":
    sys.exit(main())
