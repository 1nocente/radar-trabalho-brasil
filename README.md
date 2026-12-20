# Radar Trabalho Brasil

[![testes](https://github.com/1nocente/radar-trabalho-brasil/actions/workflows/tests.yml/badge.svg)](https://github.com/1nocente/radar-trabalho-brasil/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-1f4e79)
![Streamlit](https://img.shields.io/badge/app-Streamlit-1f4e79)
[![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-1f4e79)](LICENSE)

[![Demonstração](https://img.shields.io/badge/demonstra%C3%A7%C3%A3o-site%20ao%20vivo-2e7d32)](https://brasil-trabalho-radar.lovable.app/)
[![App Streamlit](https://img.shields.io/badge/app-Streamlit%20ao%20vivo-ff4b4b)](https://radar-trabalho-brasil.streamlit.app)

| | Link | O que é |
|---|---|---|
| 🌐 **Demonstração** | [brasil-trabalho-radar.lovable.app](https://brasil-trabalho-radar.lovable.app/) | Vitrine web com os resultados do pipeline, pensada para leitura rápida |
| 📊 **App analítico** | [radar-trabalho-brasil.streamlit.app](https://radar-trabalho-brasil.streamlit.app) | Roda diretamente o código Python deste repositório (`app/app.py`) |

> O app Streamlit é a demonstração canônica, porque lê os marts deste repositório.
> A vitrine no Lovable é um retrato de leitura rápida; em caso de divergência,
> valem os números do app Streamlit e dos arquivos em `data/mart/`.

**Observatório de Emprego, Renda e Oportunidades** — plataforma reprodutível que
responde, com dados públicos oficiais, a uma pergunta simples:

> **O crescimento do emprego brasileiro tem sido acompanhado por melhora da
> renda e das condições de trabalho?**

Autor: **Pedro Henrique Inocente** — estudante de Ciência de Dados (FIAP).

![Visão geral do app](docs/img/visao-geral.png)

---

## O que os dados mostram

**Emprego, renda e condições de trabalho (out/2024 → out/2026, PNAD Contínua e Novo CAGED):**

| Indicador | Out/2024 | Out/2026 | Variação |
|---|---|---|---|
| Pessoas ocupadas (mil) | 101.628 | 103.677 | +2,02% |
| Rendimento médio real habitual | R$ 3.588 | R$ 3.841 | +7,05% |
| Taxa de desocupação | 6,2% | 5,1% | −1,1 p.p. |
| Informalidade | 38,9% | 37,5% | −1,4 p.p. |
| Salário médio de admissão (nominal, CAGED) | R$ 2.153,18 | R$ 2.420,63 | +12,42% |

**Resposta curta:** no período, o emprego cresceu junto com melhora da renda real,
queda da desocupação e queda da informalidade. As séries não são comparáveis em
nível (vínculo × pessoa; nominal × real); a leitura é de **direção**, não de
proporção.

**Heterogeneidade (out/2026):** 15 UFs com saldo positivo e 12 com saldo negativo.
Melhor UF: São Paulo (+19.168 vínculos); pior: Minas Gerais (−9.843).
Melhor grupamento: Serviços (+28.289); pior: Construção (−15.486).

**Sazonalidade (anos completos de 2020–2025, n=6 por mês):** dezembro é o único
mês com saldo médio negativo (−393.802; mediana −430.585); fevereiro tem a maior
média (+317.447; mediana +317.309). O ano corrente incompleto fica fora para não
comparar meses com quantidades diferentes de observações.

Os números acima são gerados por `src/analysis/indicadores.py` e ficam em
`data/mart/indicadores_derivados.json`.

## Três coisas que você precisa saber antes de usar os números

1. **A série do CAGED tem uma emenda em jan/2024.** 2020–2023 vêm da Tabela 5
   oficial (**sem ajustes**); 2024–2026 vêm dos Sumários Executivos (**com
   ajustes declarados até a competência**). A coluna `regime` marca cada linha
   e a emenda aparece tracejada nos gráficos.
2. **Salário de admissão ≠ rendimento habitual.** O CAGED publica o salário
   médio de admissão (nominal); a PNAD publica o rendimento habitual (real).
   São populações, conceitos e deflatores diferentes — nunca são somados nem
   comparados como se fossem a mesma variável.
3. **Valor ausente não é zero.** Estoque indisponível em 5 competências e
   salário indisponível antes de 2024-01 aparecem como "indisponível".

## Arquitetura

| Camada | Conteúdo |
|---|---|
| Fontes | Novo CAGED (MTE) e PNAD Contínua (IBGE) — só dados públicos oficiais |
| Coleta | `src/ingestion/` — HTTP com registro (URL, data/hora, sha256) |
| Transformação | `src/transformation/` — marts em Parquet e CSV |
| Análise | `src/analysis/` — indicadores derivados e sazonalidade |
| Validação | `src/validation/` — 15 registros (OK, divergência e informativos), relatório em JSON/CSV |
| App | `app/app.py` — Streamlit, 3 abas |
| Testes | `tests/test_pipeline.py` — 18 testes em pytest, rodando no GitHub Actions |
| Documentação | `docs/` — decisões, fontes, metodologia, qualidade |

## Como rodar

Requer Python 3.11 ou superior.

```bash
git clone https://github.com/1nocente/radar-trabalho-brasil.git
cd radar-trabalho-brasil
pip install -r requirements.txt
```

**Só abrir o app** (os marts já estão no repositório):

```bash
streamlit run app/app.py
```

**Refazer tudo do zero** (baixa cerca de 110 MB de dados oficiais do IBGE e do MTE,
reconstrói os marts, valida e testa). O resultado é idêntico aos marts versionados:

```bash
bash scripts/run_pipeline.sh
```

<details>
<summary>Etapas do pipeline, uma a uma</summary>

```bash
python -m src.ingestion.ingest_pnad            # baixa 11 séries da PNAD (SIDRA)
python -m src.ingestion.caged_xlsx             # baixa as planilhas do CAGED (Tabela 5, 2020–2023)
python -m src.ingestion.caged_pdf              # baixa os sumários executivos do CAGED (2024–2026)
python -m src.transformation.caged_series      # monta o mart nacional do CAGED
python -m src.transformation.pnad_series       # monta o mart da PNAD
python -m src.transformation.caged_regional    # monta os marts regional e setorial
python -m src.analysis.indicadores             # calcula indicadores e sazonalidade
python -m src.validation.validacao             # roda as checagens de qualidade
pytest -q                                      # roda os testes
```

</details>

## Estrutura

```
app/app.py                    aplicativo Streamlit (3 abas)
src/config.py                 caminhos e dicionários de UF/região
src/ingestion/http.py         download, sha256, log de ingestão
src/ingestion/caged_xlsx.py   download das planilhas oficiais (Tabela 5)
src/ingestion/caged_pdf.py    download e parser dos Sumários Executivos (PDF)
src/ingestion/ingest_pnad.py  coleta da PNAD via SIDRA
src/transformation/caged_series.py    mart nacional do CAGED
src/transformation/caged_regional.py  marts regional (UF/região) e setorial
src/transformation/pnad_series.py     mart da PNAD (trimestre móvel)
src/analysis/indicadores.py   indicadores derivados e sazonalidade
src/validation/validacao.py   checagens e reconciliação
scripts/run_pipeline.sh       pipeline completo em um comando
data/raw/                     brutos (PDF/XLSX fora do Git — ver .gitignore)
data/staging/                 URLs e respostas intermediárias das fontes
data/mart/                    marts em Parquet/CSV (entram no Git)
data/quality/                 relatório de validação
docs/                         decisões, fontes, metodologia, qualidade
tests/                        testes pytest
```

## Dados e cobertura

| Série | Fonte | Início | Fim | Registros |
|---|---|---|---|---|
| CAGED nacional mensal | Tabela 5 (XLSX) + Sumários (PDF) | 2020-01 | 2026-10 | 82 |
| PNAD Contínua (trimestre móvel) | SIDRA / IBGE | 2012-03 | 2026-10 | 176 |
| CAGED regional (27 UF + 5 regiões) | Tabela 3 dos Sumários | 2024-01 | 2026-10 | 1.152 |
| CAGED setorial (5 grupamentos) | Tabela 1 dos Sumários | 2024-01 | 2026-10 | 180 |

**Última competência do CAGED:** outubro/2026 (publicado em 30/11/2026).
**Último trimestre móvel da PNAD:** ago-set-out/2026.

## Recortes regional e setorial

![Saldo por UF no app](docs/img/regional.png)

## Validação

15 registros em `data/quality/relatorio_validacao.json` — **7 checagens OK,
1 divergência registrada** (não corrigida) e **7 registros informativos**
(cobertura e ausências declaradas, que não contam como aprovação). A identidade
`admissões − desligamentos = saldo` não fecha em 2025-09 (+81) e em 2026-03
(−60.000), exatamente como publicado pelo MTE. Ver
[`docs/QUALIDADE.md`](docs/QUALIDADE.md).

## Testes

```bash
pytest -q
```

Cobrem: chave única, cobertura contínua, reconciliação com valores oficiais,
ausentes declarados, regime metodológico, integridade dos marts regional e
setorial.

## Documentação

- [`docs/DECISOES.md`](docs/DECISOES.md) — decisões de projeto e por quê
- [`docs/FONTES.md`](docs/FONTES.md) — de onde vem cada número
- [`docs/METODOLOGIA.md`](docs/METODOLOGIA.md) — conceitos e cálculos
- [`docs/QUALIDADE.md`](docs/QUALIDADE.md) — checagens e divergências

## Licença

Código sob licença [MIT](LICENSE). Os dados são públicos e oficiais (MTE e IBGE)
e seguem os termos de uso das respectivas fontes.
