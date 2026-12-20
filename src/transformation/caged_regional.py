"""Extração da Tabela 3 (saldo por nível geográfico) e Tabela 1 (grupamentos)
dos Sumários Executivos do Novo CAGED.

A Tabela 3 ocupa normalmente duas páginas (quebra no meio das UFs) e a
Tabela 1 uma. A leitura é feita com pdfplumber.extract_tables() e depois
deduplicada por território, mantendo a última leitura de cada um.

Regra de ouro: nada é inferido. Linha ausente fica ausente.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import pdfplumber

UF_NOMES = {
    "Rondônia", "Acre", "Amazonas", "Roraima", "Pará", "Amapá", "Tocantins",
    "Maranhão", "Piauí", "Ceará", "Rio Grande do Norte", "Paraíba", "Pernambuco",
    "Alagoas", "Sergipe", "Bahia", "Minas Gerais", "Espírito Santo", "Rio de Janeiro",
    "São Paulo", "Paraná", "Santa Catarina", "Rio Grande do Sul",
    "Mato Grosso do Sul", "Mato Grosso", "Goiás", "Distrito Federal",
}
REGIOES = {"Norte", "Nordeste", "Sudeste", "Sul", "Centro-Oeste"}

GRUPAMENTOS = {
    "Agricultura, pecuária, produção florestal, pesca e aquicultura": "Agropecuária",
    "Indústria geral": "Indústria geral",
    "Construção": "Construção",
    "Comércio; reparação de veículos automotores e motocicletas": "Comércio",
    "Serviços": "Serviços",
}


def _num(s: str | None):
    if s is None:
        return None
    s = str(s).strip().replace(".", "").replace(",", ".")
    if s in ("", "-", "â"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _paginas_tabela(pdf, inicio: int) -> list:
    """Páginas da Tabela 3 a partir de `inicio` (0-based).

    A tabela quebra em duas páginas; a primeira traz o cabeçalho e a segunda
    termina na linha "Total". Para quando a página seguinte já é a de salário.
    """
    out = []
    for idx in range(inicio, len(pdf.pages)):
        page = pdf.pages[idx]
        txt = page.extract_text() or ""
        out.append(page)
        # A Tabela 3 termina na página que traz a linha "Total" com os três
        # números (admitidos, desligados, saldo).
        if re.search(r"\bTotal\b\s+[\d\.]+\s+[\d\.]+\s+-?[\d\.]+", txt):
            break
    return out


def _extrair_geo(path: Path, competencia: str) -> pd.DataFrame:
    linhas = {}
    with pdfplumber.open(path) as pdf:
        # o arquivo anual tem DUAS Tabelas 3 (acumulado e mês); a competência
        # informada decide qual das duas usar
        alvo_acumulado = "anual_acumulado" in competencia
        start = None
        for i, page in enumerate(pdf.pages):
            t = page.extract_text() or ""
            if not ("Tabela 3" in t or "Unidade da Federação Admitidos" in t):
                continue
            eh_acumulado = bool(re.search(r"Período:\s*Janeiro a dezembro", t, re.I))
            if alvo_acumulado and eh_acumulado:
                start = i
                break
            if not alvo_acumulado and not eh_acumulado:
                start = i
                break
        if start is None:
            return pd.DataFrame()
        for page in _paginas_tabela(pdf, start):
            for table in page.extract_tables():
                cab = " ".join((c or "") for c in table[0]).lower() if table else ""
                if "salário" in cab:
                    continue
                for row in table:
                    cells = [(c or "").strip() for c in row]
                    nome = next((c for c in cells if c in UF_NOMES or c in REGIOES), None)
                    if nome is None:
                        # nome quebrado em duas células ("Rio Grande do" / "Norte")
                        junto = " ".join(c for c in cells if c and not re.fullmatch(r"-?[\d\.]+(,\d+)?", c))
                        junto = re.sub(r"\s+", " ", junto).strip()
                        nome = next((u for u in (UF_NOMES | REGIOES) if u == junto), None)
                    if nome is None:
                        continue
                    nums = [_num(c) for c in cells if re.fullmatch(r"-?[\d\.]+(,\d+)?", (c or "").strip())]
                    nums = [n for n in nums if n is not None]
                    if len(nums) < 3:
                        continue
                    linhas[nome] = {
                        "competencia": competencia,
                        "nivel": "regiao" if nome in REGIOES else "uf",
                        "territorio": nome,
                        "admitidos": int(nums[0]),
                        "desligados": int(nums[1]),
                        "saldo": int(nums[2]),
                        "variacao_relativa_pct": nums[3] if len(nums) > 3 else None,
                    }
    return pd.DataFrame(linhas.values())


def _extrair_grupos(path: Path, competencia: str) -> pd.DataFrame:
    """Tabela 1 — Admitidos / Desligados / Saldo por Grupamento de Atividades Econômicas.

    A Tabela 1 tem duas metades na mesma página: a primeira com
    Admitidos/Desligados/Saldo por grupamento e a segunda com o saldo
    por grupamento Ã região (que não tem Admitidos/Desligados). Só a
    primeira é usada; as linhas da segunda têm 1 número e são descartadas
    pelo filtro de 3 números.
    """
    linhas = {}
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            txt = page.extract_text() or ""
            if "Tabela 1" not in txt:
                continue
            eh_acumulado = bool(re.search(r"Período:\s*Janeiro a dezembro", txt, re.I))
            if ("anual_acumulado" in competencia) != eh_acumulado:
                continue
            for table in page.extract_tables():
                cab = " ".join((c or "") for c in table[0]).lower() if table else ""
                if "regi\u00e3o" in cab:
                    continue
                for row in table:
                    cells = [(c or "").strip().replace("\n", " ") for c in row]
                    nome = next((c for c in cells if c in GRUPAMENTOS), None)
                    if nome is None:
                        continue
                    nums = [_num(c) for c in cells if re.fullmatch(r"-?[\d\.]+(,\d+)?", (c or "").strip())]
                    nums = [n for n in nums if n is not None]
                    if len(nums) < 3:
                        continue
                    linhas[GRUPAMENTOS[nome]] = {
                        "competencia": competencia,
                        "grupamento": GRUPAMENTOS[nome],
                        "admitidos": int(nums[0]),
                        "desligados": int(nums[1]),
                        "saldo": int(nums[2]),
                    }
    return pd.DataFrame(linhas.values())


def consolidar(sumarios_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    geo, grp = [], []
    for pdf in sorted(sumarios_dir.glob("202[456]_*.pdf")):
        comp = pdf.stem.replace("_", "-")
        # o sumário anual (dezembro) traz também o acumulado do ano
        comps = [comp]
        if "Tabela 1" in (pdf.read_bytes()[:0].decode() if False else "") or True:
            with pdfplumber.open(pdf) as _pdf:
                tem_acumulado = any(
                    re.search(r"Per\u00edodo:\s*Janeiro a dezembro", (pg.extract_text() or ""), re.I)
                    for pg in _pdf.pages
                )
            if tem_acumulado:
                comps.append(f"{comp}_anual_acumulado")
        for c in comps:
            g = _extrair_geo(pdf, c)
            if not g.empty:
                geo.append(g)
            k = _extrair_grupos(pdf, c)
            if not k.empty:
                grp.append(k)
    df_geo = pd.concat(geo, ignore_index=True) if geo else pd.DataFrame()
    df_grp = pd.concat(grp, ignore_index=True) if grp else pd.DataFrame()
    if not df_geo.empty:
        df_geo = df_geo.sort_values(["competencia", "nivel", "territorio"]).reset_index(drop=True)
    if not df_grp.empty:
        df_grp = df_grp.sort_values(["competencia", "grupamento"]).reset_index(drop=True)
    return df_geo, df_grp


if __name__ == "__main__":
    from src.config import MART, SUMARIOS

    if not any(SUMARIOS.glob("202[456]_*.pdf")):
        raise SystemExit("Sumários do CAGED ausentes. Rode antes: python -m src.ingestion.caged_pdf")
    geo, grp = consolidar(SUMARIOS)
    if geo.empty or grp.empty:
        raise SystemExit("Nenhuma tabela regional/setorial extraída; marts existentes preservados.")
    geo.to_parquet(MART / "caged_regional_mensal.parquet", index=False)
    geo.to_csv(MART / "caged_regional_mensal.csv", index=False)
    grp.to_parquet(MART / "caged_setorial_mensal.parquet", index=False)
    grp.to_csv(MART / "caged_setorial_mensal.csv", index=False)
    print("geo", len(geo), "grp", len(grp))
