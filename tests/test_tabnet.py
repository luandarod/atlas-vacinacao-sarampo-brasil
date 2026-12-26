"""Testes do cliente do TabNet, sobre amostras reais do que o servidor devolve.

Cada teste aqui corresponde a um defeito que custou uma execução do GitHub
Actions para aparecer, porque o DATASUS não é alcançável do ambiente de
desenvolvimento. Com a amostra guardada, o mesmo defeito aparece em menos de
um segundo.
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))

from construir_triagem import alerta, ler, numero, triar  # noqa: E402
from tabnet import MOTORES, Consulta, LeitorDeFormulario, normalizar  # noqa: E402

AMOSTRAS = Path(__file__).parent / "amostras"
LINK_CSV = re.compile(r'href=["\']?([^"\'>\s]+\.csv)', re.I)


def ler_formulario() -> LeitorDeFormulario:
    f = LeitorDeFormulario()
    f.feed((AMOSTRAS / "formulario_tabnet.html").read_text(encoding="utf-8"))
    f.close()
    return f


class TestLeitorDeFormulario(unittest.TestCase):
    """O TabNet não fecha <option> e escreve atributo sem aspas, em maiúsculas."""

    def setUp(self):
        self.form = ler_formulario()

    def test_acha_todas_as_opcoes_sem_tag_de_fechamento(self):
        self.assertEqual(len(self.form.selects["Linha"]), 2)
        self.assertEqual(len(self.form.selects["Incremento"]), 2)
        self.assertEqual(len(self.form.selects["PAno do diagnóstico"]), 3)

    def test_separa_valor_de_texto(self):
        valor, texto = self.form.selects["Linha"][0]
        self.assertTrue(valor.startswith("Município|"))
        self.assertEqual(texto, "Município")

    def test_le_input_hidden(self):
        self.assertEqual(self.form.hidden["nomedef"], "bd_pni/cpnibr.def")

    def test_nao_inventa_opcao_vazia(self):
        for opcoes in self.form.selects.values():
            for _, texto in opcoes:
                self.assertTrue(texto.strip())


class TestCampoDePeriodo(unittest.TestCase):
    """O nome do campo muda de base para base; o conteúdo não."""

    def test_acha_campo_com_nome_inesperado(self):
        consulta = Consulta.__new__(Consulta)
        consulta.motor = MOTORES["dhdat"]
        consulta.definicao = "amostra"
        consulta.form = ler_formulario()
        self.assertEqual(consulta.campo_periodo, "PAno do diagnóstico")

    def test_lista_anos_em_ordem_decrescente(self):
        consulta = Consulta.__new__(Consulta)
        consulta.motor = MOTORES["dhdat"]
        consulta.definicao = "amostra"
        consulta.form = ler_formulario()
        self.assertEqual(consulta.anos_disponiveis(), ["2024", "2023", "2022"])


class TestLinkDoCsv(unittest.TestCase):
    """Motor novo devolve caminho relativo; o clássico, absoluto."""

    def test_relativo(self):
        html = (AMOSTRAS / "resultado_link_relativo.html").read_text(encoding="utf-8")
        self.assertEqual(LINK_CSV.search(html).group(1), "csv/cpnibr17981290281.csv")

    def test_absoluto(self):
        html = (AMOSTRAS / "resultado_link_absoluto.html").read_text(encoding="utf-8")
        self.assertEqual(LINK_CSV.search(html).group(1), "/csv/nvbr5566.csv")


class TestLeituraDeTabela(unittest.TestCase):
    def test_motor_novo_comeca_no_cabecalho(self):
        anos, dados = ler(AMOSTRAS / "tabela_motor_novo.csv")
        self.assertEqual(anos, ["2021", "2022"])
        self.assertIn("110001", dados)
        self.assertEqual(dados["110001"]["nome"], "ALTA FLORESTA D'OESTE")

    def test_motor_classico_tem_titulo_antes_do_cabecalho(self):
        anos, dados = ler(AMOSTRAS / "tabela_motor_classico.csv")
        self.assertEqual(anos, ["2021", "2022"])
        self.assertEqual(dados["110002"]["v"], [1540.0, 1502.0])

    def test_descarta_linha_sem_codigo_e_o_total(self):
        _, dados = ler(AMOSTRAS / "tabela_motor_novo.csv")
        self.assertEqual(set(dados), {"110001", "110002"})

    def test_traco_vira_ausencia_e_nao_zero(self):
        _, dados = ler(AMOSTRAS / "tabela_motor_novo.csv")
        self.assertIsNone(dados["110002"]["v"][1])


class TestNumeroEAlerta(unittest.TestCase):
    def test_separador_brasileiro(self):
        self.assertEqual(numero("1.540"), 1540.0)
        self.assertEqual(numero("99,18"), 99.18)

    def test_ausencia(self):
        for cru in ("-", "", "...", ".."):
            self.assertIsNone(numero(cru))

    def test_alerta_distingue_ausencia_de_zero(self):
        self.assertEqual(alerta(None), "sem registro")
        self.assertEqual(alerta(0), "zero registrado")
        self.assertEqual(alerta(151), "acima de 150%")
        self.assertIsNone(alerta(92.5))


class TestNormalizacao(unittest.TestCase):
    def test_ignora_acento_caixa_e_espaco_duplo(self):
        self.assertEqual(normalizar("Tríplice Viral  D1"), "triplice viral d1")
        self.assertEqual(normalizar(" MUNICÍPIO "), "municipio")


class TestTriagem(unittest.TestCase):
    """A fila publicada: ordenação lexicográfica e sinalização de registro."""

    ANOS = ["2021", "2022"]

    def montar(self, series):
        d1 = {c: {"nome": c, "v": v[0]} for c, v in series.items()}
        d2 = {c: {"nome": c, "v": v[1]} for c, v in series.items()}
        return triar(self.ANOS, d1, d2, "municipio")

    def test_ordena_por_deficit_acumulado(self):
        fila = self.montar({
            "110001": ([99.0, 98.0], [90.0, 90.0]),     # quase na meta
            "110002": ([40.0, 35.0], [30.0, 25.0]),     # déficit grande
            "110003": ([80.0, 85.0], [70.0, 70.0]),     # déficit médio
        })
        self.assertEqual([r["codigo"] for r in fila], ["110002", "110003", "110001"])
        self.assertEqual([r["ordem_revisao"] for r in fila], [1, 2, 3])

    def test_conta_anos_abaixo_da_meta(self):
        fila = self.montar({"110001": ([99.0, 90.0], [99.0, 99.0])})
        self.assertEqual(fila[0]["anos_abaixo_da_meta"], 1)

    def test_sinaliza_registro_implausivel_sem_excluir_da_fila(self):
        fila = self.montar({
            "110001": ([0.0, 90.0], [80.0, 80.0]),
            "110002": ([96.0, 97.0], [96.0, 96.0]),
        })
        marcado = next(r for r in fila if r["codigo"] == "110001")
        self.assertIn("zero registrado", marcado["qualidade_do_dado"])
        self.assertIn("revisar o registro", marcado["motivos_revisao"])
        self.assertEqual(len(fila), 2)

    def test_valor_implausivel_nao_entra_no_deficit(self):
        # 200% é denominador ruim, não cobertura: não pode virar superávit.
        fila = self.montar({"110001": ([200.0, 80.0], [80.0, 80.0])})
        self.assertEqual(fila[0]["deficit_acumulado_pp"], 15.0)

    def test_desistencia_entre_doses(self):
        fila = self.montar({"110001": ([90.0, 90.0], [60.0, 60.0])})
        self.assertEqual(fila[0]["desistencia_d1_d2_pp"], 30.0)

    def test_ano_sem_dado_nao_vira_zero(self):
        fila = self.montar({"110001": ([None, 96.0], [None, 96.0])})
        self.assertEqual(fila[0]["anos_com_dado"], 1)
        self.assertEqual(fila[0]["anos_abaixo_da_meta"], 0)


if __name__ == "__main__":
    unittest.main()


class TestConferirRegressao(unittest.TestCase):
    def setUp(self):
        from conferir_regressao import comparar
        self.comparar = comparar
        self.antes = {
            "municipios": 5570,
            "serie_d1": {"2022": {"mediana": 91.66}},
            "recalculo": {"pares_comparaveis": 44560},
            "ponte": {"serie_ponte": {"2025": {"mediana": 91.36}}},
        }

    def test_aceita_variacao_normal(self):
        agora = {
            "municipios": 5570,
            "serie_d1": {"2022": {"mediana": 92.4}},
            "recalculo": {"pares_comparaveis": 44700},
            "ponte": {"serie_ponte": {"2025": {"mediana": 92.0}}},
        }
        self.assertEqual(self.comparar(self.antes, agora), [])

    def test_pega_salto_de_mediana(self):
        agora = dict(self.antes, serie_d1={"2022": {"mediana": 10.0}})
        self.assertTrue(any("saltou" in p for p in self.comparar(self.antes, agora)))

    def test_pega_ano_que_sumiu(self):
        agora = dict(self.antes, serie_d1={})
        self.assertTrue(any("sumiram" in p for p in self.comparar(self.antes, agora)))

    def test_pega_ponte_que_desapareceu(self):
        agora = dict(self.antes, ponte=None)
        self.assertTrue(any("ponte desapareceu" in p for p in self.comparar(self.antes, agora)))
