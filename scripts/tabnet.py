"""Cliente mínimo do TabNet/DATASUS, sem dependências externas.

CÓPIA CANÔNICA. Outros projetos que falam com o TabNet mantêm uma cópia
vendorizada deste arquivo e um teste que falha quando as duas divergem.
Corrija aqui primeiro.

O TabNet não tem API. O caminho é o mesmo que um humano faria no navegador: ler
o formulário, montar a consulta e pegar o CSV que ele gera do lado do servidor.
O formulário é lido a cada execução em vez de ter parâmetros fixos no código,
então um ano novo publicado pelo DATASUS entra sozinho.

Dois motores convivem no TabNet e este módulo fala com os dois:

- dhdat   (bases novas, como as de imunização): formulário em dhdat.exe,
          consulta em webtabx.exe, período no campo PAno.
- tabcgi  (TabNet Win32 clássico, como o SINASC): formulário em deftohtm.exe,
          consulta em tabcgi.exe, período no campo Arquivos.

Tudo vai e volta em latin-1, que é o que o servidor entende. Mandar UTF-8 faz o
motor clássico responder "tabela de conversão não encontrada".
"""
from __future__ import annotations

import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

HOST = "tabnet.datasus.gov.br"
# O DATASUS costuma recusar, ou atender mal, conexão HTTPS de faixa de datacenter
# fora do Brasil. O serviço é antigo e responde melhor em HTTP, então é por ele
# que começamos, com o outro como rede de segurança.
ESQUEMAS = ("http", "https")
UA = "atlas-vacinacao-sarampo-brasil/2.0 (+https://github.com/luandarod/atlas-vacinacao-sarampo-brasil)"
# Separar os dois tempos importa: descobrir que o host está bloqueado tem que
# ser rápido, e uma consulta pesada do SINASC pode levar muitos minutos.
TIMEOUT_SONDA = 30
TIMEOUT_CONSULTA = 600

MOTORES = {
    "dhdat": {"formulario": "dhdat.exe", "consulta": "webtabx.exe", "periodo": "PAno"},
    "tabcgi": {"formulario": "deftohtm.exe", "consulta": "tabcgi.exe", "periodo": "Arquivos"},
}


def normalizar(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s).strip().lower()


class LeitorDeFormulario(HTMLParser):
    """Coleta selects (nome -> [(value, texto)]) e inputs hidden.

    O TabNet não fecha as tags <option>, então a opção só termina quando a
    próxima tag aparece. Fechar na mão é o que faz este parser funcionar.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.selects: dict[str, list[tuple[str, str]]] = {}
        self.hidden: dict[str, str] = {}
        self._select: str | None = None
        self._valor: str | None = None
        self._texto: list[str] = []

    def _fechar_opcao(self) -> None:
        if self._select and self._valor is not None:
            texto = "".join(self._texto).strip()
            if texto:
                self.selects[self._select].append((self._valor, texto))
        self._valor, self._texto = None, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("option", "select"):
            self._fechar_opcao()
        if tag == "select" and a.get("name"):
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


class ErroDoTabnet(RuntimeError):
    pass


def _abrir(url: str, corpo: bytes | None, timeout: int) -> bytes:
    req = urllib.request.Request(url, data=corpo, headers={"User-Agent": UA})
    if corpo is not None:
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def descobrir_esquema() -> str:
    """Decide uma vez por execução qual esquema o TabNet aceita daqui.

    Sem isso, cada consulta que falha tenta os dois esquemas com o timeout
    longo e a execução inteira fica presa em reconexão.
    """
    erros = []
    for esquema in ESQUEMAS:
        try:
            _abrir(f"{esquema}://{HOST}/cgi/dhdat.exe?bd_pni/cpnibr.def", None, TIMEOUT_SONDA)
            return esquema
        except Exception as e:  # noqa: BLE001 - queremos o motivo de cada esquema
            erros.append(f"{esquema}: {e}")
    raise ErroDoTabnet(
        "não consegui falar com o TabNet: " + "; ".join(erros) +
        ". O DATASUS costuma bloquear faixas de datacenter fora do Brasil."
    )


class Consulta:
    """Um arquivo DEF do TabNet, pronto para ser consultado."""

    def __init__(self, motor: str, definicao: str, esquema: str) -> None:
        if motor not in MOTORES:
            raise ValueError(f"motor desconhecido: {motor}")
        self.motor = MOTORES[motor]
        self.definicao = definicao
        self.esquema = esquema
        self.form = LeitorDeFormulario()
        bruto = self._buscar(f"{self.motor['formulario']}?{definicao}", timeout=TIMEOUT_SONDA)
        self.form.feed(bruto.decode("iso-8859-1", "replace"))
        self.form.close()
        if "Linha" not in self.form.selects:
            raise ErroDoTabnet(f"não consegui ler o formulário de {definicao}")

    def _buscar(self, caminho: str, corpo: bytes | None = None,
                timeout: int = TIMEOUT_CONSULTA) -> bytes:
        # O motor novo devolve o link do CSV relativo a /cgi/; o clássico às
        # vezes devolve caminho absoluto. Aceitamos os dois.
        prefixo = "" if caminho.startswith("/") else "/cgi/"
        erros = []
        # A sonda escolhe um esquema, mas o TabNet oscila: uma requisição que
        # falha tenta o outro uma vez, e se der certo a execução troca para ele.
        for esquema in (self.esquema, *[e for e in ESQUEMAS if e != self.esquema]):
            try:
                dados = _abrir(f"{esquema}://{HOST}{prefixo}{caminho}", corpo, timeout)
                if esquema != self.esquema:
                    print(f"    (troquei para {esquema})", flush=True)
                    self.esquema = esquema
                return dados
            except urllib.error.HTTPError as e:
                erros.append(f"{esquema}: HTTP {e.code}")
            except Exception as e:  # noqa: BLE001
                erros.append(f"{esquema}: {e}")
        raise ErroDoTabnet(f"{caminho} falhou ({'; '.join(erros)})")

    def _opcao(self, campo: str, alvo: str) -> str:
        if campo not in self.form.selects:
            raise ErroDoTabnet(
                f"{self.definicao} não tem o campo '{campo}'. "
                f"Tem: {', '.join(sorted(self.form.selects))}"
            )
        procurado = normalizar(alvo)
        for valor, texto in self.form.selects[campo]:
            if normalizar(texto) == procurado:
                return valor
        disponiveis = ", ".join(sorted({t for _, t in self.form.selects[campo]})[:15])
        raise ErroDoTabnet(f"'{alvo}' não existe em {campo}. Há: {disponiveis}")

    @property
    def campo_periodo(self) -> str:
        """Acha o campo de período pelo conteúdo, não pelo nome.

        O nome muda de base para base: PAno nas de imunização, Arquivos no
        motor clássico, "PAno do diagnóstico" no Painel-Oncologia. O que não
        muda é que as opções trazem um ano de quatro dígitos, seja sozinho
        ("2024") ou dentro de uma competência mensal ("Nov/2024", no CNES).
        """
        preferido = self.motor["periodo"]
        tem_ano = lambda t: bool(re.search(r"(?:^|\D)(19|20)\d{2}(?:\D|$)", t.strip()))
        candidatos = [
            campo for campo, opcoes in self.form.selects.items()
            if sum(1 for _, t in opcoes if tem_ano(t)) >= 2
        ]
        if not candidatos:
            raise ErroDoTabnet(f"{self.definicao} não tem campo de período com anos")
        for campo in candidatos:
            if campo == preferido:
                return campo
        # Entre vários, o que começa pelo nome esperado vem primeiro.
        candidatos.sort(key=lambda c: (not c.startswith(preferido), len(c)))
        return candidatos[0]

    def anos_disponiveis(self) -> list[str]:
        """Os anos cobertos, mesmo quando o período vem como competência mensal."""
        anos = set()
        for _, texto in self.form.selects[self.campo_periodo]:
            m = re.search(r"(?:^|\D)((?:19|20)\d{2})(?:\D|$)", texto.strip())
            if m:
                anos.add(m.group(1))
        return sorted(anos, reverse=True)

    def periodos_disponiveis(self) -> list[tuple[str, str]]:
        """(valor, rótulo) de cada período, na ordem em que o TabNet os lista."""
        return [(v, t.strip()) for v, t in self.form.selects[self.campo_periodo]
                if re.search(r"(?:19|20)\d{2}", t)]

    def rodar(self, linha: str, coluna: str, incremento: str,
              ano_inicial: int | None = None, ano_final: int | None = None,
              selecoes: dict[str, str] | None = None,
              periodos_fixos: list[str] | None = None) -> str:
        """Devolve o CSV cru que o TabNet gera para essa consulta.

        Com periodos_fixos, usa exatamente esses valores de período em vez de
        filtrar por ano. É o que o CNES exige: lá o período é a competência
        mensal ("Nov/2026"), e normalmente se quer uma só, a mais recente.
        """
        selecoes = selecoes or {}
        campos: list[tuple[str, str]] = [
            ("Linha", self._opcao("Linha", linha)),
            ("Coluna", self._opcao("Coluna", coluna)),
            ("Incremento", self._opcao("Incremento", incremento)),
        ]

        campo_periodo = self.campo_periodo
        if periodos_fixos is not None:
            if not periodos_fixos:
                raise ErroDoTabnet("periodos_fixos veio vazio")
            campos += [(campo_periodo, v) for v in periodos_fixos]
        else:
            periodos = [(v, t) for v, t in self.form.selects[campo_periodo]
                        if t.strip().isdigit()
                        and int(t) >= ano_inicial
                        and (ano_final is None or int(t) <= ano_final)]
            if not periodos:
                raise ErroDoTabnet(f"{self.definicao} não tem anos a partir de {ano_inicial}")
            campos += [(campo_periodo, v) for v, _ in periodos]

        # Toda seleção fica em "todas as categorias", menos as que o chamador fixa.
        for campo in self.form.selects:
            if not campo.startswith("S") or campo.startswith("Sel") or campo == campo_periodo:
                continue
            rotulo = campo[1:].replace("_", " ")
            escolhido = next((v for k, v in selecoes.items()
                              if normalizar(k) == normalizar(rotulo)), None)
            campos.append((campo, self._opcao(campo, escolhido) if escolhido
                           else "TODAS_AS_CATEGORIAS__"))

        nao_usadas = [k for k in selecoes
                      if not any(normalizar(k) == normalizar(c[1:].replace("_", " "))
                                 for c in self.form.selects if c.startswith("S"))]
        if nao_usadas:
            raise ErroDoTabnet(f"seleção sem campo correspondente: {nao_usadas}")

        campos += list(self.form.hidden.items())
        campos += [("formato", "table"), ("mostre", "Mostra")]

        corpo = urllib.parse.urlencode(campos, encoding="latin-1", errors="replace").encode()
        inicio = time.monotonic()
        html = self._buscar(f"{self.motor['consulta']}?{self.definicao}", corpo).decode("iso-8859-1", "replace")
        print(f"    consulta respondeu em {time.monotonic() - inicio:.0f}s", flush=True)
        m = re.search(r'href=["\']?([^"\'>\s]+\.csv)', html, re.I)
        if not m:
            texto = re.sub(r"<[^>]+>", " ", html)
            texto = re.sub(r"\s+", " ", texto).strip()[:300]
            raise ErroDoTabnet(f"o TabNet respondeu sem CSV. Disse: {texto}")
        return self._buscar(m.group(1)).decode("iso-8859-1")


def linhas_de(csv_cru: str) -> int:
    return sum(1 for l in csv_cru.splitlines() if re.match(r'^"\d{4,6} ', l))
