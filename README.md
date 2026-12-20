# Radar Trabalho Brasil

**Observatório de Emprego, Renda e Oportunidades** — plataforma reprodutível que
responde, com dados públicos oficiais, a uma pergunta simples:

> **O crescimento do emprego brasileiro tem sido acompanhado por melhora da
> renda e das condições de trabalho?**

Autor: **Pedro Henrique Inocente** — estudante de Ciência de Dados (FIAP).

---

## O que existe aqui

| Camada | Conteúdo |
|---|---|
| Fontes | Novo CAGED (MTE) e PNAD Contínua (IBGE) — só dados públicos oficiais |
| Coleta | `src/ingestion/` — HTTP com registro (URL, data/hora, sha256) |
| Transformação | `src/transformation/` — marts em Parquet |
| Validação | `src/validation/` — 15 checagens, relatório em JSON/CSV |
| App | `app/app.py` — Streamlit, 3 abas |
| Testes | `tests/test_pipeline.py` — pytest |
| Documentação | `docs/` — DECISOES, FONTES, METODOLOGIA, QUALIDADE |

## Instalação

```bash
pip install -r requirements.txt
```

## Rodar o pipeline do zero

```bash
python -m src.ingestion.ingest_pnad      # baixa 11 séries da PNAD (SIDRA)
python -m src.ingestion.caged_pdf        # baixa e parseia os sumários do CAGED
python -m src.transformation.caged_series   # monta o mart nacional do CAGED
python -m src.transformation.pnad_series    # monta o mart da PNAD
python -m src.transformation.caged_regional # monta os marts regional e setorial
python -m src.validation.validacao          # roda as checagens de qualidade
pytest -q                                   # roda os testes
streamlit run app/app.py                    # abre o app
```

## Estrutura

```
app/app.py                    aplicativo Streamlit (3 abas)
src/config.py                 caminhos e dicionários de UF/região
src/ingestion/http.py         download, sha256, log de ingestão
src/ingestion/caged_pdf.py    parser dos Sumários Executivos (PDF)
src/ingestion/ingest_pnad.py  coleta da PNAD via SIDRA
src/transformation/caged_series.py    mart nacional do CAGED
src/transformation/caged_regional.py  marts regional (UF/região) e setorial
src/transformation/pnad_series.py     mart da PNAD (trimestre móvel)
src/validation/validacao.py   checagens e reconciliação
data/raw/pdf/                 brutos (fora do Git — ver .gitignore)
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

## Validação

15 checagens em `data/quality/relatorio_validacao.json` — 14 OK e **1
divergência registrada** (não corrigida): a identidade
`admissões − desligamentos = saldo` não fecha em 2025-09 (+81) e em 2026-03
(−60.000), exatamente como publicado pelo MTE. Ver `docs/QUALIDADE.md`.

## Testes

```bash
pytest -q
```

Cobrem: chave única, cobertura contínua, reconciliação com valores oficiais,
ausentes declarados, regime metodológico, integridade dos marts regional e
setorial.

## Licença e uso

Dados públicos oficiais (MTE e IBGE). Código disponibilizado para fins
educacionais e de pesquisa.

## Publicar no GitHub

```bash
git init
git add .
git commit -m "Radar Trabalho Brasil: pipeline, marts, app e documentação"
git branch -M main
git remote add origin https://github.com/<seu-usuario>/radar-trabalho-brasil.git
git push -u origin main
```

Os brutos volumosos (`data/raw/`, 112 MB) e os JSON de staging estão no
`.gitignore`: o repositório leva os marts em Parquet/CSV e o pipeline
reconstrói os brutos com os comandos acima.
