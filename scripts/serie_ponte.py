"""Constrói a série que atravessa a quebra de 2022.

Até 2022 a cobertura vem do SI-PNI antigo, agregada, no TabNet. De 2023 em
diante o registro é individual, na RNDS, e a base antiga simplesmente parou.
Emendar as duas séries oficiais produziria uma tendência artificial, porque o
cálculo mudou junto com o sistema.

A saída é recalcular dos dois lados com a mesma conta: doses de primeira dose de
tríplice viral aplicadas em crianças de 1 ano, sobre nascidos vivos do ano
anterior, que é quem faz um ano naquele ano. Antes de 2023 o numerador vem do
TabNet; de 2023 em diante, dos agregados mensais do PNI novo. O denominador é o
mesmo SINASC nos dois lados. Uma série só, um método só.
"""
from __future__ import annotations

import csv
import gzip
import re
import statistics as st
from datetime import date
from pathlib import Path

DOSE_ALVO = "1ª Dose"
IDADE_ALVO = 1


def ler_agregados(pasta: Path) -> tuple[dict[str, dict[str, int]], dict[str, set[str]]]:
    """Soma, por município e ano, as primeiras doses em crianças de 1 ano.

    Devolve também quais meses existem em cada ano, para marcar ano incompleto.
    """
    doses: dict[str, dict[str, int]] = {}
    meses: dict[str, set[str]] = {}
    for arquivo in sorted(pasta.glob("*.csv.gz")):
        m = re.fullmatch(r"(\d{4})-(\d{2})", arquivo.name.removesuffix(".csv.gz"))
        if not m:
            continue
        ano, mes = m.group(1), m.group(2)
        meses.setdefault(ano, set()).add(mes)
        with gzip.open(arquivo, "rt", encoding="utf-8", newline="") as fh:
            for linha in csv.DictReader(fh):
                if linha["dose"] != DOSE_ALVO or int(linha["idade"]) != IDADE_ALVO:
                    continue
                doses.setdefault(linha["municipio"], {}).setdefault(ano, 0)
                doses[linha["municipio"]][ano] += int(linha["doses"])
    return doses, meses


def construir(pasta: Path, nascidos: dict, anos_nv: list[str],
              recalc_antigo: dict[str, dict[str, float]]) -> dict:
    """Junta o lado antigo (já recalculado) com o lado novo, município a município."""
    if not pasta.exists():
        return {}
    doses, meses = ler_agregados(pasta)
    if not doses:
        return {}

    idx_nv = {a: i for i, a in enumerate(anos_nv)}
    anos_novos = sorted({a for d in doses.values() for a in d})

    por_municipio: dict[str, dict[str, float]] = {}
    for municipio, por_ano in doses.items():
        for ano, n in por_ano.items():
            anterior = str(int(ano) - 1)
            if anterior not in idx_nv or municipio not in nascidos:
                continue
            nv = nascidos[municipio]["v"][idx_nv[anterior]]
            if not nv:
                continue
            por_municipio.setdefault(municipio, {})[ano] = round(100 * n / nv, 2)

    serie = {}
    for ano in anos_novos:
        vals = [v[ano] for v in por_municipio.values()
                if ano in v and 0 < v[ano] <= 150]
        if vals:
            # O ano corrente nunca conta como fechado: a RNDS recebe registro
            # com atraso, e o arquivo do mês em curso existe mesmo incompleto.
            completo = len(meses.get(ano, ())) == 12 and int(ano) < date.today().year
            serie[ano] = {"mediana": round(st.median(vals), 2),
                          "abaixo_meta": sum(1 for x in vals if x < 95),
                          "municipios_com_dado": len(vals),
                          "meses_no_ano": len(meses.get(ano, ())),
                          "completo": completo}

    # O lado antigo já foi recalculado com a mesma conta; aqui só juntamos.
    ponte = {}
    for ano, mediana in sorted(recalc_antigo.items()):
        if mediana is not None:
            ponte[ano] = {"mediana": mediana, "origem": "SI-PNI antigo (TabNet)"}
    for ano, dados in sorted(serie.items()):
        ponte[ano] = {"mediana": dados["mediana"], "origem": "PNI novo (RNDS)",
                      "meses_no_ano": dados["meses_no_ano"],
                      "completo": dados["completo"]}

    return {"serie_ponte": ponte, "detalhe_rnds": serie,
            "municipios_rnds": len(por_municipio), "por_municipio": por_municipio}
