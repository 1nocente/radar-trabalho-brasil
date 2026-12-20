# Radar Trabalho Brasil — status da Etapa 1 (fundação e recorte nacional)

**Autor:** Pedro Henrique Inocente — Ciência de Dados, FIAP
**Data deste relatório:** 20/12/2026 (horário de Brasília)
**Estado:** Etapa 1 concluída no essencial; Etapa 2 (regional e setorial) iniciada.

---

## 1. O que já está feito e verificado

### 1.1 Novo CAGED — série nacional mensal (jan/2020 a out/2026)

| Item | Valor |
|---|---|
| Competências | 82 (2020-01 a 2026-10), sem lacunas |
| Fonte 2020-01 → 2023-12 | XLSX oficial do MTE, **Tabela 5** ("Evolução de estoque, admissões, desligamentos e saldos — SEM AJUSTES"), arquivos 10/2023, 11/2023 e 12/2023 |
| Fonte 2024-01 → 2026-10 | **Sumários Executivos** do MTE (PDF), valores do mês com ajustes declarados até a competência |
| Campos | `estoque`, `admissoes`, `desligamentos`, `saldo`, `variacao_relativa_pct`, `salario_admissao` |
| Arquivo | `data/mart/caged_nacional_mensal.parquet` (e `.csv`) |

Última competência (out/2026): saldo **+3.271**, 2.107.702 admissões, 2.104.431
desligamentos, estoque **48.374.598** vínculos, salário médio de admissão
**R$ 2.420,63** (nominal).

Valores **não preenchidos de propósito** (aparecem como ausentes, nunca zero):
- `estoque` em 2024-01, 2026-01, 2026-05, 2026-08 e 2026-09 — o sumário não
  publica o número naquele mês.
- `salario_admissao` antes de 2024-01 — a série só começa com os sumários.

### 1.2 PNAD Contínua (IBGE) — trimestre móvel, Brasil

Fonte: API SIDRA (`apisidra.ibge.gov.br`), 11 séries coletadas e salvas em
`data/staging/pnad_*.json`, consolidadas em
`data/mart/pnad_nacional_trimestral_movel.parquet` (176 períodos, 2012-03 a 2026-10):

taxa de desocupação, nível de desocupação, participação, rendimento médio real,
rendimento nominal, informalidade, subutilização, subocupação por horas,
força de trabalho potencial, pessoas ocupadas, população 14+.

Última competência (ago-set-out/2026): desocupação **5,1%**, participação
**62,1%**, rendimento real **R$ 3.841**, informalidade **37,5%**,
pessoas ocupadas **103.677 mil**.

### 1.3 Validação

`src/validation/validacao.py` → `data/quality/relatorio_validacao.json`
(15 checagens; 14 OK, 1 divergência registrada e não corrigida):

- chave única por competência: OK
- cobertura mensal contínua 2020-01 → 2026-10: OK (0 lacunas)
- reconciliação com os números oficiais citados nos sumários: OK
  (2024-01, 2025-12, 2026-10 — saldo, admissões, desligamentos e estoque)
- **identidade `admissões − desligamentos = saldo`**: não fecha em 2 competências
  (2025-09, diferença de +81; 2026-03, diferença de −60.000). Os valores são
  mantidos como o MTE publicou e a divergência está reportada.
- soma dos saldos mensais de 2025 (1.256.997) difere do acumulado oficial
  (1.279.498) em 22.501 — o acumulado embute ajustes declarados até dez/2025.
  Registrado como informativo.

### 1.4 Código e estrutura

```
src/config.py                      caminhos e dicionários de UF/região
src/ingestion/http.py              download com retentativa + log de coleta (url, ts, sha256)
src/ingestion/caged_pdf.py         parser dos Sumários Executivos (PDF)
src/ingestion/ingest_pnad.py       coleta SIDRA
src/transformation/caged_series.py consolidação da série nacional do CAGED
src/transformation/pnad_series.py  consolidação da PNAD
src/transformation/caged_regional.py  leitura da Tabela 3 (UF/região) dos sumários
src/validation/validacao.py        checagens e reconciliação
data/raw/pdf/                      PDFs e XLSX oficiais baixados
data/staging/                      JSONs brutos do SIDRA + ingestao_log.jsonl
data/mart/                         parquets e csvs prontos
data/quality/                      relatório de validação
```

## 2. Limitações conhecidas (declaradas)

1. **Emenda metodológica em 2023-12 → 2024-01.** A série 2020-01 a 2023-12 vem
   da Tabela 5, que o MTE publica *sem ajustes*; a partir de 2024-01 vem dos
   sumários, *com ajustes declarados até a competência*. As duas partes são
   adjacentes no tempo, não homogêneas. Cada linha carrega `fonte` e `regime`
   para que isso fique visível. Não há, no material coletado, uma tabela
   oficial que cubra 2020–2023 já com ajustes.
2. **Estoque ausente em 5 competências** de 2024–2026 (o sumário não o divulga).
   Não foi interpolado.
3. **Salário de admissão** só existe de 2024-01 em diante e é **nominal**;
   não é o mesmo conceito que o rendimento habitual da PNAD. Não foram
   misturados nem deflacionados (o deflator do MTE é o INPC, e não há série
   mensal de INPC coletada neste projeto).
4. **Tabela 3 (UF/região)**: o extrator lê 27 UFs e 5 regiões na maioria dos
   meses, mas em vários PDFs a tabela quebra entre páginas e saem menos linhas
   (ex.: 2024-04 com 19 UFs; 2025-07 a 2025-11 com 21; 2026-01 com 20).
   A Tabela 3 ainda **não** foi consolidada em um mart regional — é o próximo
   passo da Etapa 2.
5. **Sumários de 2020–2023** não foram usados: a série histórica veio dos XLSX
   da Tabela 5. Não houve tentativa de baixar sumário para todo mês anterior a 2024.
6. **PNAD**: a taxa de ocupação é derivada (pessoas ocupadas ÷ população 14+),
   não é uma variável publicada; a informalidade só existe a partir de
   out-nov-dez/2015.

## 3. Próxima etapa

- Consolidar a Tabela 3 (UF e Grande Região) de todos os sumários em
  `data/mart/caged_regional_mensal.parquet`, tratando a quebra de página.
- Extrair a Tabela 1 (grupamento de atividades) dos sumários para o mart setorial.
- Montar o app Streamlit com as páginas "Visão geral", "Regional e setorial"
  e "Metodologia e dados".
- Escrever `docs/DECISOES.md`, `docs/FONTES.md`, `docs/METODOLOGIA.md`,
  `docs/QUALIDADE.md`, README e testes pytest.
