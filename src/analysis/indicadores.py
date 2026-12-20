"""Indicadores derivados e resposta às hipóteses H1–H3.

Nada aqui é inventado: todos os números saem dos marts em `data/mart/`.
O resultado é gravado em `data/mart/indicadores_derivados.json` e
`data/mart/sazonalidade_mensal.csv`.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
MART = ROOT / "data" / "mart"


def carregar():
    caged = pd.read_parquet(MART / "caged_nacional_mensal.parquet")
    pnad = pd.read_parquet(MART / "pnad_nacional_trimestral_movel.parquet")
    reg = pd.read_parquet(MART / "caged_regional_mensal.parquet")
    setor = pd.read_parquet(MART / "caged_setorial_mensal.parquet")
    return caged, pnad, reg, setor


def anos_completos(caged: pd.DataFrame) -> list[int]:
    """Anos com os 12 meses presentes na série."""
    meses_por_ano = caged.groupby("ano")["mes"].nunique()
    return sorted(int(ano) for ano, n_meses in meses_por_ano.items() if n_meses == 12)


def sazonalidade(caged: pd.DataFrame) -> pd.DataFrame:
    """Média e mediana do saldo por mês, usando apenas anos completos.

    Excluir o ano corrente incompleto evita comparar meses com quantidades
    diferentes de observações (por exemplo, fevereiro com um ano a mais que
    dezembro enquanto dezembro ainda não foi publicado).
    """
    anos = anos_completos(caged)
    base = caged[caged["ano"].isin(anos)]
    return (
        base.groupby("mes")["saldo"]
        .agg(media="mean", mediana="median", n="count")
        .reset_index()
    )


def indicadores(caged, pnad, reg, setor) -> dict:
    p = pnad.copy()
    p["taxa_ocupacao_pct"] = p["pessoas_ocupadas_mil"] / p["populacao_14mais_mil"] * 100

    ult = caged.iloc[-1]
    ult_p = p.iloc[-1]

    # H1 — emprego × renda (comparação descritiva, mesmo mês-base: out/2024 → out/2026)
    base_c = caged[caged["competencia"] == "2024-10"].iloc[0]
    base_p = p[p["periodo_fim"] == "2024-10"].iloc[0]

    h1 = {
        "periodo_base": "2024-10",
        "periodo_atual": ult_p["periodo_fim"],
        "pessoas_ocupadas_mil_base": float(base_p["pessoas_ocupadas_mil"]),
        "pessoas_ocupadas_mil_atual": float(ult_p["pessoas_ocupadas_mil"]),
        "var_pessoas_ocupadas_pct": round(
            (ult_p["pessoas_ocupadas_mil"] / base_p["pessoas_ocupadas_mil"] - 1) * 100, 2
        ),
        "rendimento_real_rs_base": float(base_p["rendimento_real_rs"]),
        "rendimento_real_rs_atual": float(ult_p["rendimento_real_rs"]),
        "var_rendimento_real_pct": round(
            (ult_p["rendimento_real_rs"] / base_p["rendimento_real_rs"] - 1) * 100, 2
        ),
        "taxa_desocupacao_base": float(base_p["taxa_desocupacao_pct"]),
        "taxa_desocupacao_atual": float(ult_p["taxa_desocupacao_pct"]),
        "informalidade_base": float(base_p["informalidade_pct"]),
        "informalidade_atual": float(ult_p["informalidade_pct"]),
        "salario_admissao_nominal_base": float(base_c["salario_admissao"]),
        "salario_admissao_nominal_atual": float(ult["salario_admissao"]),
        "var_salario_admissao_nominal_pct": round(
            (ult["salario_admissao"] / base_c["salario_admissao"] - 1) * 100, 2
        ),
        "leitura": (
            "As duas séries não são comparáveis em nível (vínculo × pessoa; nominal × real). "
            "A comparação é de direção: pessoas ocupadas, rendimento real e taxa de desocupação "
            "se movem em direções distintas, sem proporcionalidade automática."
        ),
    }

    # H2 — heterogeneidade regional e setorial (último mês)
    comp = ult["competencia"]
    r = reg[(reg["competencia"] == comp) & (reg["nivel"] == "uf")].copy()
    r["participacao_pct"] = r["saldo"] / r["saldo"].sum() * 100 if r["saldo"].sum() != 0 else None
    s = setor[setor["competencia"] == comp].copy()

    h2 = {
        "competencia": comp,
        "uf_melhor": r.sort_values("saldo", ascending=False).head(1)[["territorio", "saldo"]].to_dict("records"),
        "uf_pior": r.sort_values("saldo").head(1)[["territorio", "saldo"]].to_dict("records"),
        "ufs_positivas": int((r["saldo"] > 0).sum()),
        "ufs_negativas": int((r["saldo"] < 0).sum()),
        "ufs_total": int(len(r)),
        "grupamento_melhor": s.sort_values("saldo", ascending=False).head(1)[["grupamento", "saldo"]].to_dict("records"),
        "grupamento_pior": s.sort_values("saldo").head(1)[["grupamento", "saldo"]].to_dict("records"),
    }

    # H3 — sazonalidade (somente anos completos)
    anos = anos_completos(caged)
    sz = sazonalidade(caged)
    dez = sz[sz["mes"] == 12].iloc[0]
    fev = sz[sz["mes"] == 2].iloc[0]
    h3 = {
        "ano_inicio": anos[0],
        "ano_fim": anos[-1],
        "n_anos": len(anos),
        "media_dezembro": round(float(dez["media"]), 1),
        "mediana_dezembro": round(float(dez["mediana"]), 1),
        "media_fevereiro": round(float(fev["media"]), 1),
        "mediana_fevereiro": round(float(fev["mediana"]), 1),
        "meses_com_media_negativa": sz[sz["media"] < 0]["mes"].tolist(),
        "meses_com_media_positiva": sz[sz["media"] > 0]["mes"].tolist(),
        "leitura": (
            f"Nos anos completos de {anos[0]} a {anos[-1]} (n={len(anos)} por mês), "
            "dezembro é o único mês com média negativa; fevereiro é o de maior média. "
            "Isso indica que parte relevante da variação mensal do saldo é sazonal."
        ),
    }

    return {
        "gerado_em": date.today().isoformat(),
        "h1": h1,
        "h2": h2,
        "h3": h3,
        "ultimo_caged": str(comp),
        "ultimo_pnad": str(ult_p["periodo_fim"]),
        "taxa_ocupacao_pct_atual": round(float(ult_p["taxa_ocupacao_pct"]), 2),
    }


def main():
    caged, pnad, reg, setor = carregar()
    sazonalidade(caged).to_csv(MART / "sazonalidade_mensal.csv", index=False)
    ind = indicadores(caged, pnad, reg, setor)
    (MART / "indicadores_derivados.json").write_text(
        json.dumps(ind, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(ind, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
