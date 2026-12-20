"""Transformação das séries PNAD Contínua (SIDRA) para Parquet."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

from src.config import STAGING

MESES_ABREV = {
    "jan": 1, "fev": 2, "mar": 3, "abr": 4, "mai": 5, "jun": 6,
    "jul": 7, "ago": 8, "set": 9, "out": 10, "nov": 11, "dez": 12,
}

# nome da série -> (coluna final, unidade)
MAP = {
    "taxa_desocupacao": ("taxa_desocupacao_pct", "%"),
    "nivel_desocupacao": ("nivel_desocupacao_pct", "%"),
    "participacao": ("participacao_pct", "%"),
    "rendimento_real": ("rendimento_real_rs", "R$"),
    "rendimento_nominal": ("rendimento_nominal_rs", "R$"),
    "informalidade": ("informalidade_pct", "%"),
    "subutilizacao": ("subutilizacao_pct", "%"),
    "subocupacao_horas": ("subocupacao_horas_pct", "%"),
    "forca_trabalho_potencial": ("forca_trabalho_potencial_pct", "%"),
    "pessoas_ocupadas": ("pessoas_ocupadas_mil", "mil pessoas"),
    "populacao_14mais": ("populacao_14mais_mil", "mil pessoas"),
}


def _periodo_fim(d3n: str) -> tuple[str, int]:
    """'ago-set-out 2026' -> ('2026-10', 202610)."""
    m = re.match(r"([a-z]{3})[a-z]*-([a-z]{3})[a-z]*-([a-z]{3})[a-z]*\s+(\d{4})", d3n.strip().lower())
    if not m:
        raise ValueError(f"período não reconhecido: {d3n!r}")
    mes = MESES_ABREV[m.group(3)]
    ano = int(m.group(4))
    return f"{ano}-{mes:02d}", ano * 100 + mes


def _serie(nome: str) -> pd.DataFrame:
    path = STAGING / f"pnad_{nome}.json"
    if not path.exists():
        return pd.DataFrame()
    data = json.loads(path.read_text(encoding="utf-8"))
    linhas = []
    for r in data[1:]:
        v = r.get("V", "")
        if v in ("", "...", "X", None):
            valor = None
        else:
            try:
                valor = float(str(v).replace(",", "."))
            except ValueError:
                valor = None
        periodo, _ = _periodo_fim(r["D3N"])
        linhas.append({"periodo_fim": periodo, "valor": valor, "trimestre_movel": r["D3N"],
                       "variavel_ibge": r.get("D2N"), "unidade_ibge": r.get("MN")})
    df = pd.DataFrame(linhas).sort_values("periodo_fim").reset_index(drop=True)
    return df


def construir_mart(out_path: Path | None = None) -> pd.DataFrame:
    """Monta data/mart/pnad_nacional_trimestral_movel.parquet (uma coluna por série)."""
    base = None
    for nome, (col, _un) in MAP.items():
        s = _serie(nome)
        if s.empty:
            continue
        s = s[["periodo_fim", "valor"]].rename(columns={"valor": col})
        base = s if base is None else base.merge(s, on="periodo_fim", how="outer")
    if base is None:
        return pd.DataFrame()
    base = base.sort_values("periodo_fim").reset_index(drop=True)
    base["ano"] = base["periodo_fim"].str[:4].astype(int)
    base["mes"] = base["periodo_fim"].str[5:7].astype(int)
    if out_path is None:
        from src.config import MART
        out_path = MART / "pnad_nacional_trimestral_movel.parquet"
    base.to_parquet(out_path, index=False)
    base.to_csv(out_path.with_suffix(".csv"), index=False)
    return base


if __name__ == "__main__":
    df = construir_mart()
    print(df.tail(3).to_string())
    print("linhas", len(df))
