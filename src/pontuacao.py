from __future__ import annotations

import pandas as pd


COLUNAS_OBRIGATORIAS = {
    "uf",
    "municipio",
    "ano",
    "vacina",
    "dose_ou_esquema",
    "cobertura_pct",
    "meta_cobertura_pct",
}

META_COBERTURA_PADRAO = 95.0


def validar_colunas(base: pd.DataFrame) -> None:
    colunas_faltantes = COLUNAS_OBRIGATORIAS.difference(base.columns)
    if colunas_faltantes:
        lista_colunas = ", ".join(sorted(colunas_faltantes))
        raise ValueError(f"Colunas obrigatorias ausentes: {lista_colunas}")


def validar_percentuais(base: pd.DataFrame) -> None:
    for coluna in ("cobertura_pct", "meta_cobertura_pct"):
        valores = pd.to_numeric(base[coluna], errors="coerce")
        if valores.isna().any():
            raise ValueError(f"A coluna {coluna} contem valores ausentes ou nao numericos")
        if ((valores < 0) | (valores > 150)).any():
            raise ValueError(
                f"A coluna {coluna} contem percentuais fora de 0 a 150; revise o denominador"
            )


def preparar_triagem_cobertura(base: pd.DataFrame) -> pd.DataFrame:
    """Prepara uma fila de revisao sem estimar risco de surto.

    A meta de 95% vem do PNI para a triplice viral. A ordenacao e
    lexicografica: maior lacuna ate a meta primeiro; depois, quando o campo
    estiver documentado e comparavel, maior sinal de continuidade incompleta;
    por fim, queda recente. Nao ha soma de pesos nem probabilidade implicita.
    """
    validar_colunas(base)
    resultado = base.copy()
    resultado["meta_cobertura_pct"] = resultado["meta_cobertura_pct"].fillna(
        META_COBERTURA_PADRAO
    )
    validar_percentuais(resultado)

    resultado["lacuna_meta_pct"] = (
        resultado["meta_cobertura_pct"] - resultado["cobertura_pct"]
    ).clip(lower=0).round(1)
    resultado["cobertura_abaixo_meta"] = resultado["lacuna_meta_pct"] > 0

    if "abandono_pct" in resultado.columns:
        resultado["abandono_pct"] = pd.to_numeric(
            resultado["abandono_pct"], errors="coerce"
        )
        if resultado["abandono_pct"].isna().any():
            raise ValueError("abandono_pct contem valores ausentes ou nao numericos")
        if ((resultado["abandono_pct"] < -100) | (resultado["abandono_pct"] > 100)).any():
            raise ValueError("abandono_pct contem percentuais fora de -100 a 100")
        resultado["continuidade_esquema_pct"] = resultado["abandono_pct"].clip(lower=0)
        resultado["continuidade_documentada"] = True
    else:
        resultado["continuidade_esquema_pct"] = pd.NA
        resultado["continuidade_documentada"] = False

    if "cobertura_caiu_periodo_anterior" in resultado.columns:
        resultado["queda_cobertura_a_confirmar"] = (
            resultado["cobertura_caiu_periodo_anterior"].fillna(False).astype(bool)
        )
    else:
        resultado["queda_cobertura_a_confirmar"] = False

    resultado["conclusao_cobertura"] = resultado["cobertura_abaixo_meta"].map(
        {
            True: "Abaixo da meta de cobertura",
            False: "Meta de cobertura atingida",
        }
    )
    resultado["motivos_revisao"] = resultado.apply(_montar_motivos_revisao, axis=1)

    # A lista ordena achados de cobertura, nao um risco calculado de surto.
    resultado = resultado.sort_values(
        by=[
            "cobertura_abaixo_meta",
            "lacuna_meta_pct",
            "continuidade_esquema_pct",
            "queda_cobertura_a_confirmar",
        ],
        ascending=[False, False, False, False],
        na_position="last",
    ).reset_index(drop=True)
    resultado["ordem_revisao"] = resultado.index + 1
    return resultado


def _montar_motivos_revisao(linha: pd.Series) -> str:
    motivos: list[str] = []
    if linha["cobertura_abaixo_meta"]:
        motivos.append(f"lacuna de {linha['lacuna_meta_pct']:.1f} p.p. ate a meta")
    if linha["continuidade_documentada"] and linha["continuidade_esquema_pct"] > 0:
        motivos.append("continuidade do esquema a revisar")
    if linha["queda_cobertura_a_confirmar"]:
        motivos.append("queda recente a confirmar")
    return "; ".join(motivos) if motivos else "sem sinal no recorte usado"
