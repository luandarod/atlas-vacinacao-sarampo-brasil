"""Sonda um mês de doses aplicadas do PNI novo (2023 em diante).

Descobre como a tríplice viral aparece nos códigos, quais são os rótulos de
dose e como a idade é registrada, e mede o tempo de download e de leitura.
Serve para dimensionar o agregador. Rodar na mão, pelo workflow de sondagem.
"""
from __future__ import annotations

import collections
import csv
import io
import sys
import time
import urllib.request
import zipfile

BASE = "https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/PNI/csv"
UA = "atlas-vacinacao-sarampo-brasil/2.0"
ALVO = "vacinacao_jan_2024_csv.zip"
PISTA = ("triplice", "tríplice", "viral", "scr", "sarampo", "mmr")


def main() -> int:
    u = f"{BASE}/{ALVO}"
    t0 = time.monotonic()
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}),
                                timeout=900) as r:
        bruto = r.read()
    baixa = time.monotonic() - t0
    print(f"download: {len(bruto) / 1e6:.0f} MB em {baixa:.0f}s "
          f"({len(bruto) / 1e6 / baixa:.1f} MB/s)", flush=True)

    imuno = collections.Counter()
    nomes = collections.Counter()
    doses_tv = collections.Counter()
    idades_tv = collections.Counter()
    municipios_tv = set()
    total = 0

    t1 = time.monotonic()
    with zipfile.ZipFile(io.BytesIO(bruto)) as z:
        nome = z.namelist()[0]
        with z.open(nome) as fh:
            texto = io.TextIOWrapper(fh, encoding="latin-1", newline="")
            leitor = csv.DictReader(texto, delimiter=";")
            for linha in leitor:
                total += 1
                sg = (linha.get("sg_imunobiologico") or "").strip()
                nome_vac = (linha.get("ds_nome") or "").strip()
                imuno[sg] += 1
                alvo = any(p in sg.lower() or p in nome_vac.lower() for p in PISTA)
                if alvo:
                    nomes[f"{sg} | {nome_vac}"] += 1
                    doses_tv[(linha.get("ds_tipo_dose") or "").strip()] += 1
                    idades_tv[(linha.get("nu_idade_paciente") or "").strip()] += 1
                    municipios_tv.add((linha.get("co_municipio_paciente") or "").strip())
    leitura = time.monotonic() - t1

    print(f"leitura: {total:,} linhas em {leitura:.0f}s "
          f"({total / leitura / 1000:.0f} mil linhas/s)", flush=True)
    print(f"\nimunobiológicos mais frequentes: {imuno.most_common(8)}", flush=True)
    print(f"\ncandidatos a tríplice viral: {nomes.most_common(12)}", flush=True)
    print(f"\nrótulos de dose nesses: {doses_tv.most_common(10)}", flush=True)
    print(f"\nidades nesses: {sorted(idades_tv.items(), key=lambda x: -x[1])[:15]}", flush=True)
    print(f"\nmunicípios distintos nesses: {len(municipios_tv)}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
