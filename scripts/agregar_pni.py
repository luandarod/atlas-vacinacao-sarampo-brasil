"""Agrega um mês de doses aplicadas do PNI novo (2023 em diante).

Cada arquivo mensal do PNI tem cerca de 12 milhões de linhas e 1,9 GB
comprimidos: 107 GB para o período inteiro. Guardar isso não faz sentido, e
reprocessar todo mês menos ainda. Então cada mês é lido em fluxo, uma linha por
vez, e vira um agregado de poucas centenas de kilobytes:

    municipio ; dose ; idade ; doses

Só tríplice viral (SCR). A tetraviral (SCRV) fica de fora porque tem esquema e
público diferentes. As idades são mantidas separadas em vez de já filtradas por
1 ano, para que a definição de coorte possa mudar depois sem baixar tudo de novo.

Uso:
    python scripts/agregar_pni.py --ano 2024 --mes 1 [--saida data/pni_mensal]
"""
from __future__ import annotations

import argparse
import collections
import csv
import gzip
import io
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

BASE = "https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/PNI/csv"
MESES = ["jan", "fev", "mar", "abr", "mai", "jun",
         "jul", "ago", "set", "out", "nov", "dez"]
UA = "atlas-vacinacao-sarampo-brasil/2.0"
IMUNO = "SCR"
IDADE_MAXIMA = 9          # acima disso não interessa para cobertura infantil
TENTATIVAS = 3


def baixar(u: str) -> bytes:
    erro = None
    for tentativa in range(TENTATIVAS):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=900) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            erro = e
            print(f"  tentativa {tentativa + 1} falhou: {e}", flush=True)
            time.sleep(10 * (tentativa + 1))
    raise SystemExit(f"não consegui baixar {u}: {erro}")


def agregar(bruto: bytes) -> tuple[collections.Counter, int, int]:
    contagem: collections.Counter = collections.Counter()
    total = scr = 0
    with zipfile.ZipFile(io.BytesIO(bruto)) as z:
        with z.open(z.namelist()[0]) as fh:
            texto = io.TextIOWrapper(fh, encoding="latin-1", newline="")
            leitor = csv.DictReader(texto, delimiter=";")
            for linha in leitor:
                total += 1
                if (linha.get("sg_imunobiologico") or "").strip() != IMUNO:
                    continue
                scr += 1
                municipio = (linha.get("co_municipio_paciente") or "").strip()
                if not municipio.isdigit():
                    continue
                dose = (linha.get("ds_tipo_dose") or "").strip()
                idade_cru = (linha.get("nu_idade_paciente") or "").strip()
                if not idade_cru.isdigit():
                    continue
                idade = int(idade_cru)
                if idade > IDADE_MAXIMA:
                    continue
                contagem[(municipio, dose, idade)] += 1
    return contagem, total, scr


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ano", type=int, required=True)
    p.add_argument("--mes", type=int, required=True)
    p.add_argument("--saida", default="data/pni_mensal")
    args = p.parse_args()

    destino = Path(args.saida)
    destino.mkdir(parents=True, exist_ok=True)
    arquivo = f"vacinacao_{MESES[args.mes - 1]}_{args.ano}_csv.zip"

    t0 = time.monotonic()
    bruto = baixar(f"{BASE}/{arquivo}")
    print(f"  baixado: {len(bruto) / 1e6:.0f} MB em {time.monotonic() - t0:.0f}s", flush=True)

    t1 = time.monotonic()
    contagem, total, scr = agregar(bruto)
    print(f"  lidas {total:,} linhas em {time.monotonic() - t1:.0f}s; "
          f"{scr:,} de tríplice viral; {len(contagem):,} combinações", flush=True)

    alvo = destino / f"{args.ano}-{args.mes:02d}.csv.gz"
    with gzip.open(alvo, "wt", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["municipio", "dose", "idade", "doses"])
        for (municipio, dose, idade), n in sorted(contagem.items()):
            w.writerow([municipio, dose, idade, n])
    print(f"  {alvo}: {alvo.stat().st_size / 1e3:.0f} kB", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
