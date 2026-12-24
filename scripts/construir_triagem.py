"""Monta a triagem de lacuna vacinal a partir dos CSVs crus do TabNet.

Triagem de lacuna de cobertura, não previsão de surto e não escore de risco.
A fila é lexicográfica, sem somar pesos: déficit acumulado, depois a lacuna do
último ano, depois a desistência entre a primeira e a segunda dose.

Três saídas:

  triagem_cobertura_municipal.csv   a fila por município
  triagem_regiao_saude.csv          a mesma fila por região de saúde (CIR),
                                    onde o ruído de residência contra ocorrência
                                    some e o número fica confiável
  cobertura_recalculada.csv         cobertura oficial ao lado da recalculada com
                                    nascidos vivos do SINASC no denominador

Uso:
    python scripts/construir_triagem.py [--entrada data/bruto] [--saida outputs]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import statistics as st
import sys
from datetime import date
from pathlib import Path

import serie_ponte

META = 95.0
FONTE = "TabNet/DATASUS — Imunizações (SI-PNI/CGPNI/DEIDT/SVS/MS) e SINASC"
UF = {11: "RO", 12: "AC", 13: "AM", 14: "RR", 15: "PA", 16: "AP", 17: "TO", 21: "MA",
      22: "PI", 23: "CE", 24: "RN", 25: "PB", 26: "PE", 27: "AL", 28: "SE", 29: "BA",
      31: "MG", 32: "ES", 33: "RJ", 35: "SP", 41: "PR", 42: "SC", 43: "RS", 50: "MS",
      51: "MT", 52: "GO", 53: "DF"}


def consertar(s: str) -> str:
    """Desfaz dupla codificação, quando houver. Texto limpo passa intacto."""
    if "Ã" not in s and "Â" not in s:
        return s
    try:
        return s.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return s


def numero(cru: str) -> float | None:
    cru = cru.strip()
    if cru in ("-", "", "...", ".."):
        return None
    try:
        return float(cru.replace(".", "").replace(",", "."))
    except ValueError:
        return None


def ler(caminho: Path) -> tuple[list[str], dict[str, dict]]:
    """Lê um CSV do TabNet com uma geografia na linha e anos nas colunas."""
    linhas = caminho.read_text(encoding="utf-8").splitlines()
    leitor = list(csv.reader(linhas, delimiter=";"))

    # O motor novo começa pelo cabeçalho; o clássico põe uma linha de título
    # antes. Achamos o cabeçalho pelo que ele é: a primeira linha com dois ou
    # mais anos de quatro dígitos.
    cabecalho, inicio = None, 0
    for i, linha in enumerate(leitor[:8]):
        celulas = [c.strip() for c in linha]
        if sum(1 for c in celulas[1:] if re.fullmatch(r"\d{4}", c)) >= 2:
            cabecalho, inicio = celulas, i + 1
            break
    if cabecalho is None:
        raise SystemExit(f"{caminho} não tem uma linha de cabeçalho com anos")
    anos = [c for c in cabecalho[1:] if re.fullmatch(r"\d{4}", c)]
    dados: dict[str, dict] = {}
    for linha in leitor[inicio:]:
        if not linha or not re.match(r"^\d{4,6} ", linha[0]):
            continue
        rotulo = linha[0]
        corte = rotulo.index(" ")
        cod = rotulo[:corte]
        nome = consertar(rotulo[corte + 1:].strip().replace("\\'", "'"))
        dados[cod] = {"nome": nome, "v": [numero(c) for c in linha[1:1 + len(anos)]]}
    if not dados:
        raise SystemExit(f"{caminho} não trouxe nenhuma linha reconhecível")
    return anos, dados


def alerta(v: float | None) -> str | None:
    """O que o próprio DATASUS avisa estar em revisão, visto de perto."""
    if v is None:
        return "sem registro"
    if v == 0:
        return "zero registrado"
    if v > 150:
        return "acima de 150%"
    return None


def triar(anos: list[str], d1: dict, d2: dict, rotulo_geo: str) -> list[dict]:
    ultimo = len(anos) - 1
    base_fim = min(5, len(anos))
    fila = []
    for cod, reg in d1.items():
        a = reg["v"]
        b = d2.get(cod, {}).get("v", [None] * len(anos))
        a_fim, b_fim = a[ultimo], b[ultimo]
        base = [x for x in a[:base_fim] if x is not None]
        flags = [f"D1 {ano}: {m}" for ano, x in zip(anos, a) if (m := alerta(x))]
        flags += [f"D2 {ano}: {m}" for ano, x in zip(anos, b) if (m := alerta(x))]
        validos = [x for x in a if x is not None and 0 < x <= 150]

        lacuna = round(max(0.0, META - a_fim), 2) if a_fim is not None else None
        deficit = round(sum(max(0.0, META - x) for x in validos) / len(validos), 2) if validos else None
        queda = round(a_fim - st.mean(base), 2) if (a_fim is not None and base) else None
        desistencia = round(a_fim - b_fim, 2) if (a_fim is not None and b_fim is not None) else None

        motivos = []
        if lacuna:
            motivos.append(f"lacuna de {lacuna:.1f} p.p. ate a meta em {anos[ultimo]}")
        if b_fim is not None and b_fim < META:
            motivos.append("segunda dose abaixo da meta")
        if queda is not None and queda < 0:
            motivos.append(f"queda de {abs(queda):.1f} p.p. ante {anos[0]}-{anos[base_fim - 1]}")
        if flags:
            motivos.append("valor implausivel: revisar o registro antes de concluir")

        fila.append({
            "codigo": cod,
            rotulo_geo: reg["nome"],
            "uf": UF.get(int(cod[:2]), ""),
            f"d1_{anos[ultimo]}": a_fim,
            f"d2_{anos[ultimo]}": b_fim,
            "lacuna_meta_pp": lacuna,
            "deficit_acumulado_pp": deficit,
            "queda_vs_base_pp": queda,
            "desistencia_d1_d2_pp": desistencia,
            "abaixo_da_meta": None if a_fim is None else a_fim < META,
            "anos_abaixo_da_meta": sum(1 for x in a if x is not None and x < META),
            "anos_com_dado": sum(1 for x in a if x is not None),
            "qualidade_do_dado": "; ".join(flags) if flags else "sem alerta",
            "motivos_revisao": "; ".join(motivos) if motivos else "dentro da meta",
        })

    fila.sort(key=lambda r: (-(r["deficit_acumulado_pp"] or -1),
                             -(r["lacuna_meta_pp"] or -1),
                             -(r["desistencia_d1_d2_pp"] or -1)))
    for i, r in enumerate(fila, 1):
        r["ordem_revisao"] = i
    return fila


def escrever(caminho: Path, linhas: list[dict]) -> None:
    with caminho.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)


def serie(dados: dict, i: int) -> dict:
    limpos = [r["v"][i] for r in dados.values()
              if r["v"][i] is not None and 0 < r["v"][i] <= 150]
    return {"mediana": round(st.median(limpos), 2),
            "abaixo_meta": sum(1 for v in limpos if v < META),
            "municipios_com_dado": len(limpos)}


def recalcular(entrada: Path, saida: Path, anos: list[str], cobertura: dict,
               anos_nv: list[str], nascidos: dict) -> dict:
    """Cobertura oficial ao lado da recalculada com nascidos vivos no denominador.

    Duas convenções, porque elas discordam e a diferença importa:
      mesmo ano  - doses do ano Y sobre nascidos vivos de Y, que é a convenção da
                   base oficial;
      coorte     - doses de Y sobre nascidos vivos de Y-1, que é quem de fato faz
                   um ano em Y e deveria tomar a dose.
    """
    anos_doses, doses = ler(entrada / "doses_d1_1ano.csv")
    idx_doses = {a: i for i, a in enumerate(anos_doses)}
    idx_nv = {a: i for i, a in enumerate(anos_nv)}
    print(f"  doses: {len(doses)} linhas, anos {anos_doses}", flush=True)
    print(f"  nascidos: {len(nascidos)} linhas, anos {anos_nv}", flush=True)
    print(f"  chaves em comum com a cobertura: doses "
          f"{len(set(doses) & set(cobertura))}, nascidos {len(set(nascidos) & set(cobertura))}",
          flush=True)
    exemplo = next(iter(cobertura)), next(iter(doses)), next(iter(nascidos))
    print(f"  exemplos de chave: cobertura {exemplo[0]}, doses {exemplo[1]}, nascidos {exemplo[2]}",
          flush=True)

    linhas, divergencias = [], []
    for cod, reg in cobertura.items():
        for i, ano in enumerate(anos):
            oficial = reg["v"][i]
            n_doses = doses.get(cod, {}).get("v", [None] * len(anos_doses))[idx_doses[ano]] \
                if ano in idx_doses and cod in doses else None
            nv_mesmo = nascidos.get(cod, {}).get("v", [None] * len(anos_nv))[idx_nv[ano]] \
                if ano in idx_nv and cod in nascidos else None
            anterior = str(int(ano) - 1)
            nv_coorte = nascidos.get(cod, {}).get("v", [None] * len(anos_nv))[idx_nv[anterior]] \
                if anterior in idx_nv and cod in nascidos else None

            rec_mesmo = round(100 * n_doses / nv_mesmo, 2) if (n_doses is not None and nv_mesmo) else None
            rec_coorte = round(100 * n_doses / nv_coorte, 2) if (n_doses is not None and nv_coorte) else None
            div = round(oficial - rec_coorte, 2) if (oficial is not None and rec_coorte is not None) else None
            if div is not None:
                divergencias.append(div)

            linhas.append({
                "codigo": cod, "municipio": reg["nome"],
                "uf": UF.get(int(cod[:2]), ""), "ano": ano,
                "doses_d1_1ano": n_doses,
                "nascidos_vivos_mesmo_ano": nv_mesmo,
                "nascidos_vivos_ano_anterior": nv_coorte,
                "cobertura_oficial": oficial,
                "cobertura_recalc_mesmo_ano": rec_mesmo,
                "cobertura_recalc_coorte": rec_coorte,
                "divergencia_oficial_menos_coorte_pp": div,
            })

    escrever(saida / "cobertura_recalculada.csv", linhas)

    def mediana_de(campo: str, ano: str) -> float | None:
        vals = [r[campo] for r in linhas
                if r["ano"] == ano and r[campo] is not None and 0 < r[campo] <= 150]
        return round(st.median(vals), 2) if vals else None

    return {
        "serie_recalculada_coorte": {a: mediana_de("cobertura_recalc_coorte", a) for a in anos},
        "serie_recalculada_mesmo_ano": {a: mediana_de("cobertura_recalc_mesmo_ano", a) for a in anos},
        "divergencia_mediana_pp": round(st.median(divergencias), 2) if divergencias else None,
        "divergencia_acima_de_10pp": sum(1 for d in divergencias if abs(d) > 10),
        "pares_comparaveis": len(divergencias),
    }


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--entrada", default="data/bruto")
    p.add_argument("--saida", default="outputs")
    args = p.parse_args()
    entrada, saida = Path(args.entrada), Path(args.saida)
    saida.mkdir(parents=True, exist_ok=True)

    anos, d1 = ler(entrada / "cobertura_triplice_viral_d1.csv")
    anos2, d2 = ler(entrada / "cobertura_triplice_viral_d2.csv")
    if anos != anos2:
        raise SystemExit(f"D1 e D2 cobrem períodos diferentes: {anos} vs {anos2}")
    ultimo = anos[-1]

    municipal = triar(anos, d1, d2, "municipio")
    escrever(saida / "triagem_cobertura_municipal.csv", municipal)

    anos_r, r1 = ler(entrada / "cobertura_regiao_saude_d1.csv")
    _, r2 = ler(entrada / "cobertura_regiao_saude_d2.csv")
    regional = triar(anos_r, r1, r2, "regiao_saude")
    escrever(saida / "triagem_regiao_saude.csv", regional)

    anos_nv, nascidos = ler(entrada / "nascidos_vivos.csv")
    recalculo = recalcular(entrada, saida, anos, d1, anos_nv, nascidos)

    # A ponte sobre a quebra de 2022: mesma conta dos dois lados.
    ponte = serie_ponte.construir(Path("data/pni_mensal"), nascidos, anos_nv,
                                  recalculo["serie_recalculada_coorte"])
    if ponte:
        por_mun = ponte.pop("por_municipio")
        linhas_rnds = [{"codigo": c, "uf": UF.get(int(c[:2]), ""), "ano": a,
                        "cobertura_recalc_coorte": v}
                       for c, anos_m in sorted(por_mun.items())
                       for a, v in sorted(anos_m.items())]
        if linhas_rnds:
            escrever(saida / "cobertura_rnds_municipal.csv", linhas_rnds)

    resumo = {
        "fonte": FONTE,
        "extraido_em": date.today().isoformat(),
        "periodo": f"{anos[0]}-{ultimo}",
        "ano_mais_recente": ultimo,
        "municipios": len(municipal),
        "regioes_de_saude": len(regional),
        "serie_d1": {a: serie(d1, i) for i, a in enumerate(anos)},
        "serie_d2": {a: serie(d2, i) for i, a in enumerate(anos)},
        "com_alerta_de_qualidade": sum(1 for r in municipal if r["qualidade_do_dado"] != "sem alerta"),
        "abaixo_meta_ultimo_ano": sum(1 for r in municipal if r["abaixo_da_meta"]),
        "nunca_abaixo": sum(1 for r in municipal if r["anos_abaixo_da_meta"] == 0),
        "regioes_abaixo_meta": sum(1 for r in regional if r["abaixo_da_meta"]),
        "recalculo": recalculo,
        "ponte": ponte or None,
    }

    por_uf: dict[str, dict] = {}
    for r in municipal:
        if not r["uf"]:
            continue
        g = por_uf.setdefault(r["uf"], {"uf": r["uf"], "municipios": 0,
                                        "abaixo_d1": 0, "abaixo_d2": 0, "_d": []})
        g["municipios"] += 1
        g["abaixo_d1"] += bool(r["abaixo_da_meta"])
        g["abaixo_d2"] += bool(r[f"d2_{ultimo}"] is not None and r[f"d2_{ultimo}"] < META)
        if r["deficit_acumulado_pp"] is not None:
            g["_d"].append(r["deficit_acumulado_pp"])
    for g in por_uf.values():
        g["deficit_mediano_pp"] = round(st.median(g["_d"]), 2) if g["_d"] else None
        g["pct_abaixo_d1"] = round(100 * g["abaixo_d1"] / g["municipios"], 1)
        g["pct_abaixo_d2"] = round(100 * g["abaixo_d2"] / g["municipios"], 1)
        del g["_d"]
    resumo["por_uf"] = sorted(por_uf.values(), key=lambda g: -(g["deficit_mediano_pp"] or 0))

    (saida / "resumo_nacional.json").write_text(
        json.dumps(resumo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"{resumo['municipios']} municípios e {resumo['regioes_de_saude']} regiões, {resumo['periodo']}")
    print(f"  D1 {ultimo}: mediana {resumo['serie_d1'][ultimo]['mediana']}%, "
          f"{resumo['serie_d1'][ultimo]['abaixo_meta']} abaixo da meta")
    print(f"  D2 {ultimo}: mediana {resumo['serie_d2'][ultimo]['mediana']}%, "
          f"{resumo['serie_d2'][ultimo]['abaixo_meta']} abaixo da meta")
    print(f"  recálculo: divergência mediana {recalculo['divergencia_mediana_pp']} p.p., "
          f"{recalculo['divergencia_acima_de_10pp']} pares acima de 10 p.p.")
    if ponte:
        anos_ponte = list(ponte["serie_ponte"])
        print(f"  ponte: {anos_ponte[0]} a {anos_ponte[-1]}, "
              f"{ponte['municipios_rnds']} municípios no lado RNDS")
        for a, d in ponte["serie_ponte"].items():
            if d["origem"].startswith("PNI novo"):
                marca = "" if d.get("completo") else f" (parcial, {d['meses_no_ano']} meses)"
                print(f"    {a}: {d['mediana']}%{marca}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
