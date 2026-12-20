"""Testes do pipeline do Radar Trabalho Brasil.

Rodar:  pytest -q
"""
from __future__ import annotations

from pathlib import Path

import json

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
MART = ROOT / "data" / "mart"


@pytest.fixture(scope="module")
def caged():
    return pd.read_parquet(MART / "caged_nacional_mensal.parquet")


@pytest.fixture(scope="module")
def pnad():
    return pd.read_parquet(MART / "pnad_nacional_trimestral_movel.parquet")


@pytest.fixture(scope="module")
def geo():
    return pd.read_parquet(MART / "caged_regional_mensal.parquet")


@pytest.fixture(scope="module")
def setor():
    return pd.read_parquet(MART / "caged_setorial_mensal.parquet")


# ----------------------------------------------------------------- CAGED
def test_caged_chave_unica(caged):
    assert not caged["competencia"].duplicated().any()


def test_caged_cobertura_continua(caged):
    assert caged["competencia"].min() == "2020-01"
    assert len(caged) == 82
    # nenhuma lacuna
    idx = pd.PeriodIndex(caged["competencia"], freq="M")
    esperado = pd.period_range(idx.min(), idx.max(), freq="M")
    assert list(idx) == list(esperado)


def test_caged_reconciliacao_2026_10(caged):
    r = caged[caged["competencia"] == "2026-10"].iloc[0]
    assert r["saldo"] == 3271
    assert r["admissoes"] == 2107702
    assert r["desligamentos"] == 2104431
    assert r["estoque"] == 48374598


def test_caged_reconciliacao_2024_01(caged):
    r = caged[caged["competencia"] == "2024-01"].iloc[0]
    assert r["saldo"] == 180395


def test_caged_identidade_saldo_divergencia_registrada(caged):
    """A identidade admissoes - desligamentos = saldo tem duas divergências
    conhecidas (2025-09 e 2026-03). O teste garante que elas continuam
    registradas e não foram silenciosamente corrigidas."""
    d = caged.dropna(subset=["admissoes", "desligamentos", "saldo"]).copy()
    d["dif"] = d["admissoes"] - d["desligamentos"] - d["saldo"]
    divergentes = d[d["dif"].abs() > 0]["competencia"].tolist()
    assert set(divergentes) == {"2025-09", "2026-03"}


def test_caged_ausentes_nao_viram_zero(caged):
    # estoque ausente em 5 competências; deve ser NaN, nunca 0
    ausentes = caged[caged["estoque"].isna()]["competencia"].tolist()
    assert len(ausentes) == 5
    assert (caged["estoque"].dropna() > 0).all()


def test_caged_regime_presente(caged):
    assert set(caged["regime"].unique()) == {
        "sem_ajustes",
        "com_ajustes_ate_competencia",
    }


def test_caged_salario_nominal(caged):
    # salário só existe de 2024-01 em diante
    assert caged[caged["competencia"] < "2024-01"]["salario_admissao"].isna().all()
    assert caged[caged["competencia"] >= "2024-01"]["salario_admissao"].notna().any()


# ----------------------------------------------------------------- PNAD
def test_pnad_chave_unica(pnad):
    assert not pnad["periodo_fim"].duplicated().any()


def test_pnad_cobertura(pnad):
    assert pnad["periodo_fim"].min() == "2012-03"
    assert pnad["periodo_fim"].max() == "2026-10"
    assert len(pnad) == 176


def test_pnad_taxa_desocupacao_intervalo(pnad):
    s = pnad["taxa_desocupacao_pct"].dropna()
    assert s.min() >= 0 and s.max() <= 100
    assert s.iloc[-1] == pytest.approx(5.1, abs=0.05)


def test_pnad_rendimento_sem_ausentes(pnad):
    assert pnad["rendimento_real_rs"].isna().sum() == 0


def test_pnad_informalidade_ausente_declarada(pnad):
    assert pnad["informalidade_pct"].isna().sum() == 45


# ----------------------------------------------------------------- Regional
def test_regional_32_territorios_por_competencia(geo):
    contagem = geo.groupby("competencia")["territorio"].count()
    assert (contagem == 32).all()
    assert (geo[geo["nivel"] == "uf"].groupby("competencia").size() == 27).all()
    assert (geo[geo["nivel"] == "regiao"].groupby("competencia").size() == 5).all()


def test_regional_soma_uf_igual_soma_regiao(geo):
    uf = geo[geo["nivel"] == "uf"].groupby("competencia")["saldo"].sum()
    reg = geo[geo["nivel"] == "regiao"].groupby("competencia")["saldo"].sum()
    assert (uf == reg).all()


def test_regional_sem_duplicata(geo):
    assert not geo.duplicated(subset=["competencia", "nivel", "territorio"]).any()


def test_setorial_cinco_grupamentos(setor):
    assert (setor.groupby("competencia")["grupamento"].count() == 5).all()
    assert set(setor["grupamento"]) == {
        "Agropecuária",
        "Indústria geral",
        "Construção",
        "Comércio",
        "Serviços",
    }


def test_setorial_sem_duplicata(setor):
    assert not setor.duplicated(subset=["competencia", "grupamento"]).any()


# ----------------------------------------------------------------- Correções
def test_sazonalidade_usa_apenas_anos_completos():
    from src.analysis.indicadores import sazonalidade

    linhas = [
        {"ano": 2024, "mes": mes, "saldo": 10 * mes} for mes in range(1, 13)
    ] + [
        # Ano incompleto com valores extremos: não pode contaminar as médias.
        {"ano": 2025, "mes": 1, "saldo": 999_999},
        {"ano": 2025, "mes": 2, "saldo": 999_999},
    ]
    saz = sazonalidade(pd.DataFrame(linhas)).set_index("mes")
    assert saz.loc[2, "n"] == 1
    assert saz.loc[2, "media"] == 20
    assert saz.loc[12, "media"] == 120


def test_validacao_separa_informativos_de_resultados(caged, pnad):
    from src.validation.validacao import validar_caged, validar_pnad

    checks = validar_caged(caged) + validar_pnad(pnad)
    assert {c["status"] for c in checks} == {"ok", "divergencia", "info"}
    assert sum(c["status"] == "ok" for c in checks) == 7
    assert sum(c["status"] == "divergencia" for c in checks) == 1
    assert sum(c["status"] == "info" for c in checks) == 7


def test_relatorio_validacao_tem_esquema_que_o_app_le():
    rel = json.loads(
        (ROOT / "data" / "quality" / "relatorio_validacao.json").read_text(
            encoding="utf-8"
        )
    )
    assert rel["total_checagens"] == len(rel["checagens"])
    assert rel["ok"] == sum(c["status"] == "ok" for c in rel["checagens"])
    assert rel["divergencias"] == sum(
        c["status"] == "divergencia" for c in rel["checagens"]
    )
    assert rel["informativos"] == sum(
        c["status"] == "info" for c in rel["checagens"]
    )
    assert all({"checagem", "ok", "status", "detalhe"} <= c.keys() for c in rel["checagens"])
