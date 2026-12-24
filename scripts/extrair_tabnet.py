"""Baixa do TabNet tudo que o atlas precisa.

São seis consultas:

  cobertura oficial de tríplice viral D1 e D2, por município
  as mesmas duas, por região de saúde (CIR), onde o ruído de residência some
  doses aplicadas de D1 em crianças de 1 ano, por município
  nascidos vivos por residência da mãe, por município (SINASC)

As duas últimas são o numerador e o denominador para recalcular a cobertura sem
depender da estimativa populacional embutida na base oficial.

Uso:
    python scripts/extrair_tabnet.py [--ano-inicial 2015] [--saida data/bruto]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from tabnet import Consulta, ErroDoTabnet, descobrir_esquema, linhas_de

PNI_COBERTURA = ("dhdat", "bd_pni/cpnibr.def")
PNI_DOSES = ("dhdat", "bd_pni/dpnibr.def")
SINASC = ("tabcgi", "sinasc/cnv/nvbr.def")

# Mínimo de linhas que cada consulta precisa devolver para ser levada a sério.
MINIMO_MUNICIPIO = 5000
MINIMO_REGIAO = 400


def salvar(destino: Path, nome: str, csv_cru: str, minimo: int) -> int:
    n = linhas_de(csv_cru)
    if n < minimo:
        raise ErroDoTabnet(f"{nome} voltou com {n} linhas; esperado ao menos {minimo}")
    (destino / f"{nome}.csv").write_text(csv_cru, encoding="utf-8")
    print(f"  {nome}: {n} linhas", flush=True)
    return n


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ano-inicial", type=int, default=2015)
    p.add_argument("--saida", default="data/bruto")
    args = p.parse_args()

    destino = Path(args.saida)
    destino.mkdir(parents=True, exist_ok=True)
    ano0 = args.ano_inicial

    esquema = descobrir_esquema()
    print(f"falando com o TabNet por {esquema}", flush=True)

    print("cobertura oficial, por município e por região de saúde", flush=True)
    cobertura = Consulta(*PNI_COBERTURA, esquema)
    anos = cobertura.anos_disponiveis()
    print(f"  TabNet oferece {anos[-1]} a {anos[0]}")
    for dose in ("D1", "D2"):
        salvar(destino, f"cobertura_triplice_viral_{dose.lower()}",
               cobertura.rodar("Município", "Ano", f"Tríplice Viral {dose}", ano0),
               MINIMO_MUNICIPIO)
        salvar(destino, f"cobertura_regiao_saude_{dose.lower()}",
               cobertura.rodar("Região de Saúde (CIR)", "Ano", f"Tríplice Viral {dose}", ano0),
               MINIMO_REGIAO)

    print("doses aplicadas de D1 em crianças de 1 ano", flush=True)
    doses = Consulta(*PNI_DOSES, esquema)
    salvar(destino, "doses_d1_1ano",
           doses.rodar("Município", "Ano", "Doses_aplicadas", ano0,
                       selecoes={"Imunobiológicos": "Tríplice Viral (SCR)",
                                 "Dose": "1ª dose",
                                 "Faixa Etária": "1 ano"}),
           MINIMO_MUNICIPIO)

    # Um ano a mais para trás: a criança vacinada aos 12 meses no ano Y nasceu em
    # Y-1, e queremos comparar as duas convenções de denominador.
    print("nascidos vivos por residência da mãe", flush=True)
    nascidos = Consulta(*SINASC, esquema)
    salvar(destino, "nascidos_vivos",
           nascidos.rodar("Município", "Ano do nascimento", "Nascim p/resid.mãe", ano0 - 1),
           MINIMO_MUNICIPIO)

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ErroDoTabnet as e:
        print(f"erro: {e}", file=sys.stderr)
        sys.exit(1)
