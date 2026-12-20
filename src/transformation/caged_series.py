"""Consolidação da série nacional mensal do Novo CAGED.

Fontes:
  A) XLSX oficial do MTE (Tabela 5) — série de jan/2020 a out/2023, SEM ajustes
     (é o que o próprio MTE publica nessa tabela: "SEM AJUSTES").
  B) Sumários Executivos (PDF) de 2024-01 a 2026-10 — valores do mês com
     ajustes declarados até a competência mais recente.

As duas séries NÃO são somadas nem harmonizadas: ficam identificadas pela
coluna `fonte` e `regime` ("sem_ajustes" vs "com_ajustes_ate_competencia").
A emenda 2023-10 -> 2024-01 é apenas adjacência temporal, não continuidade
metodológica (ver docs/DECISOES.md).
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

MESES_PT = {
    "janeiro": 1, "fevereiro": 2, "março": 3, "marco": 3, "abril": 4, "maio": 5,
    "junho": 6, "julho": 7, "agosto": 8, "setembro": 9, "outubro": 10,
    "novembro": 11, "dezembro": 12,
}


def ler_tabela5_xlsx(path: Path, ano_arquivo: int = 2023, mes_arquivo: int = 10) -> pd.DataFrame:
    """Lê a Tabela 5 ('Evolução de estoque, admissões, desligamentos e saldos')."""
    import openpyxl

    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb["Tabela 5"]
    linhas = []
    for row in ws.iter_rows(min_row=6, values_only=True):
        nome = row[1]
        if not isinstance(nome, str) or "/" not in nome:
            continue
        mes_nome, ano_txt = nome.split("/")
        mes = MESES_PT.get(mes_nome.strip().lower())
        if mes is None:
            continue
        linhas.append({
            "competencia": f"{int(ano_txt)}-{mes:02d}",
            "ano": int(ano_txt),
            "mes": mes,
            "estoque": row[2],
            "admissoes": row[3],
            "desligamentos": row[4],
            "saldo": row[5],
            "variacao_relativa_pct": row[6] if isinstance(row[6], (int, float)) else None,
        })
    df = pd.DataFrame(linhas)
    df["fonte"] = f"MTE/Novo CAGED — Tabela 5 (XLSX {mes_arquivo:02d}/{ano_arquivo})"
    df["regime"] = "sem_ajustes"
    df["url_fonte"] = "https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/estatisticas-trabalho"
    return df


def consolidar(sumarios_dir: Path, xlsx_path: Path, ano_xlsx: int = 2023, mes_xlsx: int = 10) -> pd.DataFrame:
    from src.ingestion.caged_pdf import parse_sumario

    hist = ler_tabela5_xlsx(xlsx_path, ano_xlsx, mes_xlsx)
    # os XLSX de nov/2023 e dez/2023 completam a série sem ajustes até 2023-12
    for extra in sorted(xlsx_path.parent.glob("novo_caged_tabelas_2023_1[12].xlsx")):
        ano_e = 2023
        mes_e = 11 if "_11." in extra.name else 12
        hist = pd.concat([hist, ler_tabela5_xlsx(extra, ano_e, mes_e)], ignore_index=True)

    regs = []
    for pdf in sorted(sumarios_dir.glob("202[456]_*.pdf")):
        r = parse_sumario(pdf)
        for c in r["competencias"]:
            if c["tipo"] != "mensal":
                continue
            regs.append({
                "competencia": c["competencia"], "ano": c["ano"], "mes": c["mes"],
                "estoque": c.get("estoque"), "admissoes": c.get("admissoes"),
                "desligamentos": c.get("desligamentos"), "saldo": c.get("saldo"),
                "variacao_relativa_pct": None,
                "salario_admissao": c.get("salario_admissao"),
                "fonte": f"MTE/Novo CAGED — Sumário Executivo ({pdf.name})",
                "regime": "com_ajustes_ate_competencia",
                "url_fonte": "https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/estatisticas-trabalho",
            })
    rec = pd.DataFrame(regs)
    rec["salario_admissao"] = rec["salario_admissao"].astype("Float64")
    hist["salario_admissao"] = pd.Series([None] * len(hist), dtype="Float64")

    df = pd.concat([hist, rec], ignore_index=True)
    df = df.sort_values("competencia").drop_duplicates("competencia", keep="last").reset_index(drop=True)
    return df


if __name__ == "__main__":
    from src.config import MART, RAW_PDF, SUMARIOS

    xlsx = RAW_PDF / "novo_caged_tabelas_2023_10.xlsx"
    if not xlsx.exists() or not any(SUMARIOS.glob("202[456]_*.pdf")):
        raise SystemExit(
            "Brutos do CAGED ausentes. Rode antes: python -m src.ingestion.caged_xlsx "
            "e python -m src.ingestion.caged_pdf"
        )
    df = consolidar(SUMARIOS, xlsx)
    df.to_parquet(MART / "caged_nacional_mensal.parquet", index=False)
    df.to_csv(MART / "caged_nacional_mensal.csv", index=False)
    print(f"caged_nacional_mensal: {len(df)} competências ({df['competencia'].min()} a {df['competencia'].max()})")
