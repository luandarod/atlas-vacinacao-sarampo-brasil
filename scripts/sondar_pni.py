"""Sonda os arquivos de doses aplicadas do PNI novo (2023 em diante).

Mede o tamanho de cada mês e lê o cabeçalho de um deles, para dimensionar o
agregador antes de escrevê-lo. Rodar na mão, pelo workflow de sondagem.
"""
from __future__ import annotations

import io
import sys
import urllib.request
import zipfile

BASE = "https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/PNI/csv"
MESES = ["jan", "fev", "mar", "abr", "mai", "jun",
         "jul", "ago", "set", "out", "nov", "dez"]
UA = "atlas-vacinacao-sarampo-brasil/2.0"


def url(mes: str, ano: int) -> str:
    return f"{BASE}/vacinacao_{mes}_{ano}_csv.zip"


def tamanho(u: str) -> int | None:
    req = urllib.request.Request(u, method="HEAD", headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return int(r.headers.get("Content-Length", 0))
    except Exception as e:  # noqa: BLE001
        print(f"    {u.split('/')[-1]}: {e}", flush=True)
        return None


def main() -> int:
    total = 0
    for ano in (2023, 2024, 2025, 2026):
        tamanhos = []
        for mes in MESES:
            t = tamanho(url(mes, ano))
            if t:
                tamanhos.append(t)
        soma = sum(tamanhos)
        total += soma
        print(f"{ano}: {len(tamanhos)} meses, {soma / 1e9:.2f} GB comprimidos", flush=True)
    print(f"total: {total / 1e9:.2f} GB comprimidos", flush=True)

    alvo = url("jan", 2024)
    print(f"\nlendo o cabeçalho de {alvo.split('/')[-1]}", flush=True)
    req = urllib.request.Request(alvo, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=600) as r:
        bruto = r.read()
    print(f"  baixado: {len(bruto) / 1e6:.0f} MB", flush=True)

    with zipfile.ZipFile(io.BytesIO(bruto)) as z:
        nomes = z.namelist()
        print(f"  dentro do zip: {nomes}", flush=True)
        with z.open(nomes[0]) as fh:
            envelope = io.TextIOWrapper(fh, encoding="latin-1", newline="")
            cabecalho = envelope.readline().rstrip("\n")
            print(f"  colunas: {cabecalho}", flush=True)
            for i in range(2):
                print(f"  linha {i + 1}: {envelope.readline().rstrip()[:400]}", flush=True)
            n = 2
            for _ in envelope:
                n += 1
            print(f"  linhas no mês: {n:,}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
