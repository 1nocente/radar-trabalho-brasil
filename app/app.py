"""Radar Trabalho Brasil — app Streamlit.

Executar:  streamlit run app/app.py
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
MART = ROOT / "data" / "mart"
QUALITY = ROOT / "data" / "quality"

st.set_page_config(
    page_title="Radar Trabalho Brasil",
    page_icon="📊",
    layout="wide",
)

# ---------------------------------------------------------------- dados
@st.cache_data
def carregar():
    caged = pd.read_parquet(MART / "caged_nacional_mensal.parquet")
    pnad = pd.read_parquet(MART / "pnad_nacional_trimestral_movel.parquet")
    reg = pd.read_parquet(MART / "caged_regional_mensal.parquet")
    setor = pd.read_parquet(MART / "caged_setorial_mensal.parquet")
    rel = json.loads((QUALITY / "relatorio_validacao.json").read_text(encoding="utf-8"))
    return caged, pnad, reg, setor, rel


caged, pnad, reg, setor, rel = carregar()
ULT_CAGED = caged["competencia"].max()
ULT_PNAD = pnad["periodo_fim"].max()

# ---------------------------------------------------------------- cabeçalho
st.title("Radar Trabalho Brasil")
st.caption(
    "Observatório de Emprego, Renda e Oportunidades · dados oficiais: "
    "Novo CAGED (MTE) e PNAD Contínua (IBGE) · coleta em 20/12/2026"
)
st.markdown(
    "**Pergunta central:** o crescimento do emprego brasileiro tem sido "
    "acompanhado por melhora da renda e das condições de trabalho?"
)

aba_visao, aba_regional, aba_metodo = st.tabs(
    ["Visão geral", "Regional e setorial", "Metodologia e dados"]
)

# ================================================================ VISÃO GERAL
with aba_visao:
    st.subheader("Números mais recentes")

    c = caged.iloc[-1]
    p = pnad.iloc[-1]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric(
        "Saldo do emprego formal",
        f"{int(c['saldo']):+,}".replace(",", "."),
        help="Admissões − desligamentos no mês. Fonte: Novo CAGED.",
    )
    col1.caption(f"Competência: {c['competencia']} · Novo CAGED")

    col2.metric(
        "Estoque de vínculos",
        f"{int(c['estoque']):,}".replace(",", ".") if pd.notna(c["estoque"]) else "indisponível",
        help="Total de vínculos celetistas ativos no fim do mês. Fonte: Novo CAGED.",
    )
    col2.caption(f"Competência: {c['competencia']} · Novo CAGED")

    col3.metric(
        "Taxa de desocupação",
        f"{p['taxa_desocupacao_pct']:.1f}%".replace(".", ","),
        help="Desocupados ÷ força de trabalho. Fonte: PNAD Contínua (trimestre móvel).",
    )
    col3.caption(f"Período: {p['periodo_fim']} · PNAD Contínua")

    col4.metric(
        "Rendimento médio real",
        f"R$ {p['rendimento_real_rs']:,.0f}".replace(",", ".") if pd.notna(p["rendimento_real_rs"]) else "indisponível",
        help="Rendimento habitual de todos os trabalhos, a preços do trimestre corrente. Fonte: PNAD Contínua.",
    )
    col4.caption(f"Período: {p['periodo_fim']} · PNAD Contínua")

    st.divider()

    # ---- série do saldo
    st.subheader("Emprego formal mês a mês (Novo CAGED)")
    st.caption(
        "Saldo mensal = admissões − desligamentos. "
        "A linha tracejada marca a emenda metodológica de jan/2024: "
        "2020–2023 vêm da Tabela 5 (sem ajustes) e 2024–2026 dos sumários (com ajustes declarados)."
    )
    fig = px.bar(
        caged,
        x="competencia",
        y="saldo",
        color="regime",
        labels={"competencia": "Competência", "saldo": "Saldo (vínculos)", "regime": "Regime"},
    )
    fig.update_xaxes(tickangle=45, nticks=24)
    fig.add_vline(x="2024-01", line_dash="dash", line_color="gray")
    st.plotly_chart(fig, width="stretch")

    # ---- salário de admissão
    st.subheader("Salário médio de admissão (nominal)")
    st.caption(
        "Reais correntes. Fonte: Novo CAGED. "
        "Este é o salário de admissão — não é o rendimento habitual da PNAD. "
        "Sem deflator coletado, o valor aparece nominal."
    )
    sal = caged.dropna(subset=["salario_admissao"])
    fig2 = px.line(
        sal,
        x="competencia",
        y="salario_admissao",
        markers=True,
        labels={"competencia": "Competência", "salario_admissao": "R$ (nominal)"},
    )
    fig2.update_xaxes(tickangle=45, nticks=20)
    st.plotly_chart(fig2, width="stretch")

    # ---- PNAD
    st.subheader("PNAD Contínua — trimestre móvel")
    st.caption(
        "Estimativas amostrais. Período = trimestre móvel (ex.: ago-set-out/2026). "
        "Não alinhar com o CAGED mensal sem ressalva."
    )
    fig3 = px.line(
        pnad,
        x="periodo_fim",
        y="taxa_desocupacao_pct",
        markers=False,
        labels={"periodo_fim": "Mês final do trimestre móvel", "taxa_desocupacao_pct": "%"},
    )
    st.plotly_chart(fig3, width="stretch")

    col_a, col_b = st.columns(2)
    with col_a:
        fig4 = px.line(
            pnad.dropna(subset=["rendimento_real_rs"]),
            x="periodo_fim",
            y="rendimento_real_rs",
            labels={"periodo_fim": "Período", "rendimento_real_rs": "R$ (real)"},
            title="Rendimento médio mensal real",
        )
        st.plotly_chart(fig4, width="stretch")
    with col_b:
        fig5 = px.line(
            pnad.dropna(subset=["informalidade_pct"]),
            x="periodo_fim",
            y="informalidade_pct",
            labels={"periodo_fim": "Período", "informalidade_pct": "%"},
            title="Taxa de informalidade",
        )
        st.plotly_chart(fig5, width="stretch")

    # ---- hipóteses
    st.divider()
    st.subheader("O que os dados mostram até aqui")
    ind = json.loads((MART / "indicadores_derivados.json").read_text(encoding="utf-8"))
    h1, h2, h3 = ind["h1"], ind["h2"], ind["h3"]
    st.markdown(
        f"""
**H1 — emprego × renda.** De out/2024 a out/2026 (mesmo mês-base):
pessoas ocupadas **{h1['var_pessoas_ocupadas_pct']:+.2f}%** ·
rendimento médio real **{h1['var_rendimento_real_pct']:+.2f}%** ·
taxa de desocupação {h1['taxa_desocupacao_base']:.1f}% → {h1['taxa_desocupacao_atual']:.1f}% ·
informalidade {h1['informalidade_base']:.1f}% → {h1['informalidade_atual']:.1f}%.
Salário de admissão (nominal) {h1['var_salario_admissao_nominal_pct']:+.2f}%.
As séries não são comparáveis em nível (vínculo × pessoa; nominal × real); a
comparação é de direção e mostra movimentos distintos, sem proporcionalidade automática.

**H2 — heterogeneidade.** Em {h2['competencia']}: {h2['ufs_positivas']} UFs com saldo
positivo e {h2['ufs_negativas']} negativas (de {h2['ufs_total']}). Melhor UF:
{h2['uf_melhor'][0]['territorio']} ({h2['uf_melhor'][0]['saldo']:+,} vínculos); pior:
{h2['uf_pior'][0]['territorio']} ({h2['uf_pior'][0]['saldo']:+,}). Melhor grupamento:
{h2['grupamento_melhor'][0]['grupamento']} ({h2['grupamento_melhor'][0]['saldo']:+,});
pior: {h2['grupamento_pior'][0]['grupamento']} ({h2['grupamento_pior'][0]['saldo']:+,}).

**H3 — sazonalidade.** Média do saldo por mês do calendário, somente nos anos
completos de {h3['ano_inicio']} a {h3['ano_fim']} (n={h3['n_anos']} por mês):
dezembro {h3['media_dezembro']:+,.0f} (mediana {h3['mediana_dezembro']:+,.0f}; único mês negativo);
fevereiro {h3['media_fevereiro']:+,.0f} (mediana {h3['mediana_fevereiro']:+,.0f}; maior média).
"""
    )

# ================================================================ REGIONAL
with aba_regional:
    st.subheader("Saldo por Unidade da Federação")
    st.caption("Fonte: Tabela 3 dos Sumários Executivos do Novo CAGED. Competência selecionável.")

    comps = sorted(c for c in reg["competencia"].unique() if "anual" not in c)[::-1]
    comp = st.selectbox("Competência", comps, index=0)

    sub = reg[(reg["competencia"] == comp) & (reg["nivel"] == "uf")].sort_values(
        "saldo", ascending=True
    )
    fig = px.bar(
        sub,
        x="saldo",
        y="territorio",
        orientation="h",
        labels={"saldo": "Saldo (vínculos)", "territorio": ""},
        height=700,
    )
    st.plotly_chart(fig, width="stretch")

    st.subheader("Saldo por Grande Região")
    subr = reg[(reg["competencia"] == comp) & (reg["nivel"] == "regiao")].sort_values(
        "saldo", ascending=False
    )
    fig = px.bar(
        subr,
        x="territorio",
        y="saldo",
        labels={"saldo": "Saldo (vínculos)", "territorio": "Região"},
    )
    st.plotly_chart(fig, width="stretch")

    st.subheader("Saldo por grupamento de atividade")
    subs = setor[setor["competencia"] == comp].sort_values("saldo", ascending=False)
    fig = px.bar(
        subs,
        x="grupamento",
        y="saldo",
        labels={"saldo": "Saldo (vínculos)", "grupamento": ""},
    )
    st.plotly_chart(fig, width="stretch")

    st.subheader("Sazonalidade do saldo nacional")
    meses_por_ano = caged.groupby("ano")["mes"].nunique()
    anos_completos = sorted(int(ano) for ano, n in meses_por_ano.items() if n == 12)
    st.caption(
        "Média do saldo por mês do calendário, somente nos anos completos de "
        f"{anos_completos[0]} a {anos_completos[-1]} (n={len(anos_completos)} por mês; "
        "o ano corrente incompleto fica fora). Fonte: Novo CAGED."
    )
    c2 = caged[caged["ano"].isin(anos_completos)].copy()
    saz = (
        c2.groupby("mes", as_index=False)["saldo"]
        .agg(media="mean", mediana="median", n="count")
    )
    fig = px.bar(
        saz,
        x="mes",
        y="media",
        hover_data={"mediana": ":,.0f", "n": True},
        labels={"mes": "Mês", "media": "Saldo médio (vínculos)", "mediana": "Mediana", "n": "Anos"},
    )
    st.plotly_chart(fig, width="stretch")

    st.subheader("Evolução do saldo por grupamento")
    fig = px.line(
        setor,
        x="competencia",
        y="saldo",
        color="grupamento",
        labels={"competencia": "Competência", "saldo": "Saldo", "grupamento": ""},
    )
    fig.update_xaxes(tickangle=45, nticks=20)
    st.plotly_chart(fig, width="stretch")

# ================================================================ METODOLOGIA
with aba_metodo:
    st.subheader("Fontes")
    st.markdown(
        """
- **Novo CAGED (MTE)** — registro administrativo, mensal. 2020-01 a 2023-12:
  Tabela 5 do XLSX oficial (**sem ajustes**). 2024-01 a 2026-10: Sumários
  Executivos em PDF (**com ajustes declarados até a competência**).
- **PNAD Contínua (IBGE)** — estimativa amostral, trimestre móvel, via API SIDRA.
  Série de 2012-03 a 2026-10 (176 períodos).
"""
    )

    st.subheader("Cobertura")
    st.markdown(
        f"""
| Série | Início | Fim | Nº de registros |
|---|---|---|---|
| CAGED nacional mensal | {caged['competencia'].min()} | {caged['competencia'].max()} | {len(caged)} |
| PNAD trimestre móvel | {pnad['periodo_fim'].min()} | {pnad['periodo_fim'].max()} | {len(pnad)} |
| CAGED regional (UF+região) | {reg['competencia'].min()} | {reg['competencia'].max()} | {len(reg)} |
| CAGED setorial (grupamentos) | {setor['competencia'].min()} | {setor['competencia'].max()} | {len(setor)} |
"""
    )

    st.subheader("Qualidade e reconciliação")
    checagens = rel.get("checagens", [])

    def status_checagem(x):
        # Relatórios antigos não tinham "status"; neles, "ok" era o resultado.
        return x.get("status") or ("ok" if x.get("ok") else "divergencia")

    ok = sum(1 for x in checagens if status_checagem(x) == "ok")
    divergencias = [x for x in checagens if status_checagem(x) == "divergencia"]
    informativos = sum(1 for x in checagens if status_checagem(x) == "info")
    st.markdown(
        f"**{ok} checagens OK, {len(divergencias)} divergência registrada e "
        f"{informativos} registros informativos** "
        f"({len(checagens)} registros no total; informativos não contam como aprovação)."
    )
    for f in divergencias:
        st.warning(f"{f.get('checagem')}: {f.get('detalhe')}")
    with st.expander("Ver relatório completo"):
        st.json(rel)

    st.subheader("Limitações declaradas")
    st.markdown(
        """
- 2020–2023 (sem ajustes) e 2024–2026 (com ajustes) **não são homogêneos**;
  a emenda é marcada nos gráficos.
- O **salário de admissão** (CAGED) não é o **rendimento habitual** (PNAD);
  o primeiro é nominal, o segundo real.
- Valores ausentes aparecem como **indisponíveis**, nunca como zero.
- Divergências de identidade são **registradas**, não corrigidas
  (2025-09: +81; 2026-03: −60.000).
- Não há previsão (Etapa 4) nesta versão.
"""
    )

    st.subheader("Como reproduzir")
    st.code(
        "pip install -r requirements.txt\n"
        "bash scripts/run_pipeline.sh\n"
        "streamlit run app/app.py",
        language="bash",
    )
