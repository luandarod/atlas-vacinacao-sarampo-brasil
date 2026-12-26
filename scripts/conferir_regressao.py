"""Compara o resumo recém-construído com o da execução anterior.

A conferência estrutural pega tabela vazia e contagem que não bate. O que ela
não pega é deriva: um número que continua existindo e muda para um valor
implausível. Cobertura mediana que sobe quinze pontos de um mês para o outro
não é boa notícia, é defeito de leitura.

Uso, dentro do workflow, depois de construir e antes de publicar:
    git show HEAD:outputs/resumo_nacional.json > /tmp/anterior.json
    python scripts/conferir_regressao.py --anterior /tmp/anterior.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

TOLERANCIA_PP = 12.0        # pontos percentuais, para medianas de cobertura
QUEDA_MAXIMA = 0.05         # 5%, para contagens que só deviam crescer


def comparar(antes: dict, agora: dict) -> list[str]:
    problemas: list[str] = []

    for campo in ("municipios", "regioes_de_saude"):
        a, b = antes.get(campo), agora.get(campo)
        if isinstance(a, int) and isinstance(b, int) and a and b < a * (1 - QUEDA_MAXIMA):
            problemas.append(f"{campo} caiu de {a:,} para {b:,}")

    for serie in ("serie_d1", "serie_d2"):
        va, vb = antes.get(serie, {}), agora.get(serie, {})
        for ano in set(va) & set(vb):
            ma, mb = va[ano].get("mediana"), vb[ano].get("mediana")
            if ma is None or mb is None:
                continue
            if abs(mb - ma) > TOLERANCIA_PP:
                problemas.append(f"{serie} {ano}: mediana saltou de {ma}% para {mb}%")
        sumidos = set(va) - set(vb)
        if sumidos:
            problemas.append(f"{serie}: anos que sumiram {sorted(sumidos)}")

    pa = (antes.get("recalculo") or {}).get("pares_comparaveis")
    pb = (agora.get("recalculo") or {}).get("pares_comparaveis")
    if isinstance(pa, int) and isinstance(pb, int) and pa and pb < pa * (1 - QUEDA_MAXIMA):
        problemas.append(f"pares comparáveis do recálculo caíram de {pa:,} para {pb:,}")

    ponte_a = (antes.get("ponte") or {}).get("serie_ponte", {})
    ponte_b = (agora.get("ponte") or {}).get("serie_ponte", {})
    for ano in set(ponte_a) & set(ponte_b):
        ma, mb = ponte_a[ano].get("mediana"), ponte_b[ano].get("mediana")
        if ma is not None and mb is not None and abs(mb - ma) > TOLERANCIA_PP:
            problemas.append(f"série ponte {ano}: mediana saltou de {ma}% para {mb}%")
    if ponte_a and not ponte_b:
        problemas.append("a série ponte desapareceu")

    return problemas


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--anterior", required=True)
    p.add_argument("--atual", default="outputs/resumo_nacional.json")
    args = p.parse_args()

    anterior = Path(args.anterior)
    if not anterior.exists() or not anterior.stat().st_size:
        print("sem execução anterior para comparar; seguindo")
        return 0

    problemas = comparar(json.loads(anterior.read_text(encoding="utf-8")),
                         json.loads(Path(args.atual).read_text(encoding="utf-8")))
    if problemas:
        print("a saída mudou de um jeito implausível:", file=sys.stderr)
        for p_ in problemas:
            print(f"  - {p_}", file=sys.stderr)
        print("\nSe a mudança for real, confira na fonte e ajuste a tolerância.",
              file=sys.stderr)
        return 1
    print("variação dentro do esperado")
    return 0


if __name__ == "__main__":
    sys.exit(main())
