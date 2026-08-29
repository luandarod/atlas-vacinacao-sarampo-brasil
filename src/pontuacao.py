from __future__ import annotations

import pandas as pd


COLUNAS_OBRIGATORIAS = {
    "uf",
    "municipio",
    "ano",
    "vacina",
    "dose_ou_esquema",
    "cobertura_pct",
    "abandono_pct",
    "meta_cobertura_pct",
}

META_COBERTURA_PADRAO = 95.0
PESO_COBERTURA = 60.0
PESO_ABANDONO = 25.0
PESO_QUEDA = 15.0


def validar_colunas(base: pd.DataFrame) -> None:
    colunas_faltantes = COLUNAS_OBRIGATORIAS.difference(base.columns)
    if colunas_faltantes:
        lista_colunas = ", ".join(sorted(colunas_faltantes))
        raise ValueError(f"Colunas obrigatorias ausentes: {lista_colunas}")


def calcular_pontuacao_vulnerabilidade(base: pd.DataFrame) -> pd.DataFrame:
    validar_colunas(base)

    resultado = base.copy()
    resultado["meta_cobertura_pct"] = resultado["meta_cobertura_pct"].fillna(
        META_COBERTURA_PADRAO
    )
    resultado["abandono_pct"] = resultado["abandono_pct"].fillna(0)

    resultado["lacuna_cobertura_pct"] = (
        resultado["meta_cobertura_pct"] - resultado["cobertura_pct"]
    ).clip(lower=0)
    resultado["componente_cobertura"] = (
        PESO_COBERTURA
        * resultado["lacuna_cobertura_pct"]
        / resultado["meta_cobertura_pct"]
    )
    resultado["componente_abandono"] = (
        PESO_ABANDONO * resultado["abandono_pct"].clip(lower=0) / 100
    )

    if "cobertura_caiu_periodo_anterior" in resultado.columns:
        houve_queda = resultado["cobertura_caiu_periodo_anterior"].fillna(False)
        houve_queda = houve_queda.astype(bool)
    else:
        houve_queda = False

    resultado["componente_queda"] = PESO_QUEDA * houve_queda
    resultado["pontuacao_vulnerabilidade"] = (
        resultado["componente_cobertura"]
        + resultado["componente_abandono"]
        + resultado["componente_queda"]
    ).round(2)

    return resultado.sort_values("pontuacao_vulnerabilidade", ascending=False)
