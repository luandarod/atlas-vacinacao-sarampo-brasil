"""Monta a triagem de lacuna vacinal a partir dos CSVs crus do TabNet.

Triagem de lacuna de cobertura, não previsão de surto e não escore de risco.
A fila é lexicográfica, sem somar pesos: déficit acumulado, depois a lacuna do
último ano, depois a desistência entre a primeira e a segunda dose.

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

META = 95.0
FONTE = "TabNet/DATASUS — Imunizações, Cobertura (SI-PNI/CGPNI/DEIDT/SVS/MS)"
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
    if cru in ("-", "", "...", "..") :
        return None
    try:
        return float(cru.replace(".", "").replace(",", "."))
    except ValueError:
        return None


def ler(caminho: Path) -> tuple[list[str], dict[str, dict]]:
    linhas = caminho.read_text(encoding="utf-8").splitlines()
    leitor = list(csv.reader(linhas, delimiter=";"))
    cabecalho = [c.strip() for c in leitor[0]]
    anos = [c for c in cabecalho[1:] if c.isdigit()]
    dados: dict[str, dict] = {}
    for linha in leitor[1:]:
        if not linha or not re.match(r"^\d{6} ", linha[0]):
            continue
        cod = linha[0][:6]
        nome = consertar(linha[0][7:].strip().replace("\\'", "'"))
        dados[cod] = {"municipio": nome, "v": [numero(c) for c in linha[1:1 + len(anos)]]}
    return anos, dados


def alerta(v: float | None) -> str | None:
    """O que o próprio DATASUS avisa estar em revisão, visto no município."""
    if v is None:
        return "sem registro"
    if v == 0:
        return "zero registrado"
    if v > 150:
        return "acima de 150%"
    return None


def construir(entrada: Path, saida: Path) -> dict:
    anos, d1 = ler(entrada / "cobertura_triplice_viral_d1.csv")
    anos2, d2 = ler(entrada / "cobertura_triplice_viral_d2.csv")
    if anos != anos2:
        raise SystemExit(f"D1 e D2 cobrem períodos diferentes: {anos} vs {anos2}")
    ultimo = len(anos) - 1
    base_fim = min(5, len(anos))          # os cinco primeiros anos servem de linha de base

    linhas = []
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

        linhas.append({
            "cod_ibge": cod,
            "municipio": reg["municipio"],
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

    linhas.sort(key=lambda r: (-(r["deficit_acumulado_pp"] or -1),
                               -(r["lacuna_meta_pp"] or -1),
                               -(r["desistencia_d1_d2_pp"] or -1)))
    for i, r in enumerate(linhas, 1):
        r["ordem_revisao"] = i

    saida.mkdir(parents=True, exist_ok=True)
    with (saida / "triagem_cobertura_municipal.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)

    def nacional(dados: dict, i: int) -> dict:
        limpos = [r["v"][i] for r in dados.values()
                  if r["v"][i] is not None and 0 < r["v"][i] <= 150]
        return {"mediana": round(st.median(limpos), 2),
                "abaixo_meta": sum(1 for v in limpos if v < META),
                "municipios_com_dado": len(limpos)}

    chave_d1, chave_d2 = f"d1_{anos[ultimo]}", f"d2_{anos[ultimo]}"
    resumo = {
        "fonte": FONTE,
        "extraido_em": date.today().isoformat(),
        "periodo": f"{anos[0]}-{anos[ultimo]}",
        "ano_mais_recente": anos[ultimo],
        "municipios": len(linhas),
        "serie_d1": {ano: nacional(d1, i) for i, ano in enumerate(anos)},
        "serie_d2": {ano: nacional(d2, i) for i, ano in enumerate(anos)},
        "com_alerta_de_qualidade": sum(1 for r in linhas if r["qualidade_do_dado"] != "sem alerta"),
        "abaixo_meta_ultimo_ano": sum(1 for r in linhas if r["abaixo_da_meta"]),
        "todos_os_anos_abaixo": sum(1 for r in linhas if r["anos_abaixo_da_meta"] == len(anos)),
        "nunca_abaixo": sum(1 for r in linhas if r["anos_abaixo_da_meta"] == 0),
    }

    por_uf: dict[str, dict] = {}
    for r in linhas:
        if not r["uf"]:
            continue
        g = por_uf.setdefault(r["uf"], {"uf": r["uf"], "municipios": 0, "abaixo_d1": 0,
                                        "abaixo_d2": 0, "_d": []})
        g["municipios"] += 1
        g["abaixo_d1"] += bool(r["abaixo_da_meta"])
        g["abaixo_d2"] += bool(r[chave_d2] is not None and r[chave_d2] < META)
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
    return resumo


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--entrada", default="data/bruto")
    p.add_argument("--saida", default="outputs")
    args = p.parse_args()
    r = construir(Path(args.entrada), Path(args.saida))
    ano = r["ano_mais_recente"]
    print(f"{r['municipios']} municípios, {r['periodo']}")
    print(f"  D1 {ano}: mediana {r['serie_d1'][ano]['mediana']}%, "
          f"{r['serie_d1'][ano]['abaixo_meta']} abaixo da meta")
    print(f"  D2 {ano}: mediana {r['serie_d2'][ano]['mediana']}%, "
          f"{r['serie_d2'][ano]['abaixo_meta']} abaixo da meta")
    print(f"  {r['com_alerta_de_qualidade']} com alerta de qualidade, "
          f"{r['nunca_abaixo']} nunca abaixo da meta")
    return 0


if __name__ == "__main__":
    sys.exit(main())
