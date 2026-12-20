"""Coleta das planilhas oficiais do Novo CAGED (MTE) usadas na série 2020–2023.

A Tabela 5 ("Evolução de estoque, admissões, desligamentos e saldos — SEM
AJUSTES") dos arquivos de out/2023, nov/2023 e dez/2023 cobre jan/2020 a
dez/2023. Os arquivos ficam em data/raw/pdf/ (fora do Git) e cada download é
registrado em data/staging/ingestao_log.jsonl.
"""
from __future__ import annotations

import os
from pathlib import Path

from src.config import RAW_PDF
from src.ingestion.http import download_if_missing

BASE = (
    "https://www.gov.br/trabalho-e-emprego/pt-br/acesso-a-informacao/acoes-e-programas/"
    "programas-projetos-acoes-obras-e-atividades/estatisticas-trabalho/novo-caged/novo-caged-2023"
)

XLSX = {
    "novo_caged_tabelas_2023_10.xlsx": f"{BASE}/outubro/3-tabelas.xlsx",
    "novo_caged_tabelas_2023_11.xlsx": f"{BASE}/novembro/3-tabelas.xlsx",
    "novo_caged_tabelas_2023_12.xlsx": f"{BASE}/dezembro/3-tabelas_dezembro-de-2023.xlsx",
}


def baixar_xlsx(force: bool = False) -> list[Path]:
    force = force or os.getenv("RADAR_FORCE_DOWNLOAD") == "1"
    return [
        download_if_missing(url, RAW_PDF / nome, "MTE/Novo CAGED — Tabelas (XLSX)", force=force)
        for nome, url in XLSX.items()
    ]


if __name__ == "__main__":
    arquivos = baixar_xlsx()
    print(f"{len(arquivos)} planilhas disponíveis em data/raw/pdf/")
