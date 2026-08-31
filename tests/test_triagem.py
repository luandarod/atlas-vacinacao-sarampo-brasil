from __future__ import annotations

import unittest

import pandas as pd

from src.pontuacao import preparar_triagem_cobertura


class TriagemCoberturaTest(unittest.TestCase):
    def test_ordena_pela_lacuna_ate_a_meta_sem_escore_composto(self) -> None:
        base = pd.DataFrame(
            {
                "uf": ["SP", "BA"],
                "municipio": ["Cidade A", "Cidade B"],
                "ano": [2026, 2026],
                "vacina": ["Triplice viral", "Triplice viral"],
                "dose_ou_esquema": ["Segunda dose", "Segunda dose"],
                "cobertura_pct": [94.0, 80.0],
                "abandono_pct": [20.0, 0.0],
                "meta_cobertura_pct": [95.0, 95.0],
                "cobertura_caiu_periodo_anterior": [False, False],
            }
        )

        resultado = preparar_triagem_cobertura(base)

        self.assertEqual(resultado.iloc[0]["municipio"], "Cidade B")
        self.assertEqual(resultado.iloc[0]["lacuna_meta_pct"], 15.0)
        self.assertNotIn("pontuacao_vulnerabilidade", resultado.columns)
        self.assertEqual(
            resultado.iloc[0]["conclusao_cobertura"],
            "Abaixo da meta de cobertura",
        )

    def test_rejeita_cobertura_fora_de_faixa(self) -> None:
        base = pd.DataFrame(
            {
                "uf": ["SP"],
                "municipio": ["Cidade A"],
                "ano": [2026],
                "vacina": ["Triplice viral"],
                "dose_ou_esquema": ["Segunda dose"],
                "cobertura_pct": [180.0],
                "meta_cobertura_pct": [95.0],
            }
        )

        with self.assertRaisesRegex(ValueError, "denominador"):
            preparar_triagem_cobertura(base)


if __name__ == "__main__":
    unittest.main()
