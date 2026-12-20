"""Validação e reconciliação dos marts do Radar Trabalho Brasil.

Gera data/quality/relatorio_validacao.json com o resultado de cada checagem.
Nenhuma checagem "corrige" dado: apenas registra.
"""
from __future__ import annotations

import json
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd

from src.config import MART, QUALITY

TZ = ZoneInfo("America/Sao_Paulo")


def _registro(
    nome: str,
    ok: bool,
    detalhe: str,
    n: int | None = None,
    status: str | None = None,
) -> dict:
    """Registra uma checagem.

    ``status`` separa resultado de informação: ``ok`` e ``divergencia`` são
    resultados; ``info`` apenas documenta cobertura/ausências e não entra na
    contagem de checagens aprovadas. ``ok`` é mantido por compatibilidade.
    """
    if status is None:
        status = "ok" if ok else "divergencia"
    return {"checagem": nome, "ok": bool(ok), "status": status, "detalhe": detalhe, "n": n}


def validar_caged(df: pd.DataFrame) -> list[dict]:
    out = []
    # 1. chave única
    dup = df["competencia"].duplicated().sum()
    out.append(_registro("caged_chave_unica_competencia", dup == 0, f"duplicadas={int(dup)}", len(df)))

    # 2. identidade saldo = admissões - desligamentos (divergência registrada,
    #    não corrigida: nos regimes publicados o saldo pode diferir por ajustes)
    dif = (df["admissoes"] - df["desligamentos"] - df["saldo"]).abs()
    bad = df.loc[dif > 0]
    n_bad = int(len(bad))
    detalhe = "linhas com |admissoes-desligamentos-saldo|>0: " + (
        "; ".join(f"{r.competencia} ({r.regime}) dif={int(r.admissoes - r.desligamentos - r.saldo):+d}"
                  for r in bad.itertuples()) or "nenhuma")
    out.append(_registro("caged_identidade_saldo", n_bad == 0, detalhe, len(df)))
    out.append(_registro("caged_identidade_saldo_registrada", True,
                         "a identidade não fecha em todas as competências; os valores são mantidos como "
                         "publicados pelo MTE e a divergência é reportada aqui (não corrigida)",
                         status="info"))

    # 3. cobertura mensal contínua
    esperado = pd.period_range(df["competencia"].min(), df["competencia"].max(), freq="M").strftime("%Y-%m")
    faltando = sorted(set(esperado) - set(df["competencia"]))
    out.append(_registro("caged_cobertura_mensal", len(faltando) == 0,
                         f"faltando={faltando}", len(esperado)))

    # 4. valores ausentes declarados (nunca zero)
    out.append(_registro("caged_estoque_ausente_declarado", True,
                         "estoque ausente em: " + ", ".join(df.loc[df["estoque"].isna(), "competencia"].tolist()),
                         int(df["estoque"].isna().sum()), status="info"))
    out.append(_registro("caged_salario_ausente_declarado", True,
                         f"salario_admissao ausente em {int(df['salario_admissao'].isna().sum())} competências "
                         "(série começa em 2024-01; antes disso o MTE não publica salário mensal no sumário)",
                         int(df["salario_admissao"].isna().sum()), status="info"))

    # 5. reconciliação com números oficiais citados nos sumários
    ref = {
        "2024-01": {"saldo": 180395, "admissoes": 2067817, "desligamentos": 1887422},
        "2025-12": {"saldo": -618164, "admissoes": 1523309, "desligamentos": 2141473},
        "2026-10": {"saldo": 3271, "admissoes": 2107702, "desligamentos": 2104431, "estoque": 48374598},
    }
    for comp, vals in ref.items():
        row = df.loc[df["competencia"] == comp]
        if row.empty:
            out.append(_registro(f"reconciliacao_{comp}", False, "competência ausente"))
            continue
        r = row.iloc[0]
        ok = all(int(r[k]) == v for k, v in vals.items())
        out.append(_registro(f"reconciliacao_{comp}", ok,
                             "; ".join(f"{k}: {int(r[k])} vs oficial {v}" for k, v in vals.items())))

    # 6. acumulado do ano de 2025 vs soma dos meses (diferença esperada = ajustes)
    s25 = int(df.loc[df["ano"] == 2025, "saldo"].sum())
    out.append(_registro("caged_soma_2025_informativo", True,
                         f"soma dos saldos mensais 2025 = {s25}; acumulado oficial = 1279498; "
                         f"diferença = {1279498 - s25} (ajustes declarados até dez/2025)",
                         status="info"))
    return out


def validar_pnad(df: pd.DataFrame) -> list[dict]:
    out = []
    dup = df["periodo_fim"].duplicated().sum()
    out.append(_registro("pnad_chave_unica_periodo", dup == 0, f"duplicadas={int(dup)}", len(df)))
    out.append(_registro("pnad_cobertura_trimestral_movel", True,
                         f"{df['periodo_fim'].min()} a {df['periodo_fim'].max()}, {len(df)} períodos", len(df),
                         status="info"))
    # taxa de desocupação entre 0 e 100
    t = df["taxa_desocupacao_pct"].dropna()
    out.append(_registro("pnad_taxa_desocupacao_intervalo", bool(((t >= 0) & (t <= 100)).all()),
                         f"min={t.min()} max={t.max()}"))
    # ausentes declarados
    for col in ("rendimento_real_rs", "informalidade_pct"):
        n = int(df[col].isna().sum())
        out.append(_registro(f"pnad_ausentes_{col}", True, f"ausentes={n} de {len(df)}", n,
                             status="info"))
    return out


def rodar() -> dict:
    caged = pd.read_parquet(MART / "caged_nacional_mensal.parquet")
    pnad = pd.read_parquet(MART / "pnad_nacional_trimestral_movel.parquet")
    checks = validar_caged(caged) + validar_pnad(pnad)
    rel = {
        "gerado_em": datetime.now(TZ).isoformat(timespec="seconds"),
        "total_checagens": len(checks),
        "ok": sum(c["status"] == "ok" for c in checks),
        "divergencias": sum(c["status"] == "divergencia" for c in checks),
        "informativos": sum(c["status"] == "info" for c in checks),
        "falhas": [c for c in checks if c["status"] == "divergencia"],
        "checagens": checks,
    }
    (QUALITY / "relatorio_validacao.json").write_text(
        json.dumps(rel, ensure_ascii=False, indent=2), encoding="utf-8")
    relatorio_csv = pd.DataFrame(checks)
    relatorio_csv["n"] = relatorio_csv["n"].astype("Int64")
    relatorio_csv.to_csv(QUALITY / "validacao.csv", index=False)
    return rel


if __name__ == "__main__":
    r = rodar()
    print(r["ok"], "/", r["total_checagens"], "ok")
    for f in r["falhas"]:
        print("FALHA:", f)
