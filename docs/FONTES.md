# Fontes de dados

Todas as fontes são públicas e oficiais. Ao rodar a coleta, cada download é
registrado localmente em `data/staging/ingestao_log.jsonl` (URL, data/hora,
tamanho e sha256). Esse log e os arquivos brutos ficam fora do Git; portanto,
ele comprova a coleta na máquina de quem executou o pipeline, mas não acompanha
um clone novo do repositório.

---

## 1. Novo CAGED — Ministério do Trabalho e Emprego (MTE)

**O que é.** Registro administrativo das movimentações de vínculos celetistas
(admissões, desligamentos, saldo) e do estoque de vínculos ativos. Desde
janeiro/2020 é alimentado pelo eSocial, com complemento de Caged e Empregador
Web (ver Nota Técnica do Novo Caged, 11/2021).

**Página oficial.** `https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/estatisticas-trabalho`

### 1.1 Tabela 5 do XLSX (2020-01 → 2023-12)

- Arquivos: `novo_caged_tabelas_2023_10.xlsx`, `..._2023_11.xlsx`, `..._2023_12.xlsx`
- Aba: **Tabela 5** — "Evolução de estoque, admissões, desligamentos e saldos
  por mês — **SEM AJUSTES**"
- Colunas: Mês | Estoque | Admissões | Desligamentos | Saldos | Variação Relativa (%)
- Cobertura: jan/2020 em diante; os três arquivos juntos dão 48 competências
  (2020-01 a 2023-12).

### 1.2 Sumários Executivos (PDF), 2024-01 → 2026-10

- Arquivos: `data/raw/pdf/sumarios/{ano}_{mm}.pdf` (34 arquivos)
- Conteúdo usado: "Principais Resultados" (saldo, admissões, desligamentos),
  "estoque" (quando divulgado), "acumulado do ano", "últimos 12 meses",
  "salário médio de admissão" (nominal), Tabela 1 (grupamentos) e
  Tabela 3 (UF e Grande Região).
- O sumário de dezembro é anual: a primeira metade traz o acumulado
  janeiro–dezembro e a segunda o mês de dezembro isolado.

### 1.3 Nota Técnica do Novo Caged

- `data/raw/pdf/nota_tecnica_novo_caged_11-2021.pdf` — descreve a transição
  Caged → eSocial, movimentações fora do prazo, exclusões e ajustes.

---

## 2. PNAD Contínua — IBGE

**O que é.** Pesquisa por amostra de domicílios; produz estimativas de
ocupação, desocupação, rendimento e informalidade. Divulgação em **trimestre
móvel** (ex.: ago-set-out/2026).

**Acesso.** API SIDRA:
`https://apisidra.ibge.gov.br/values/t/{tabela}/n1/all/v/{variavel}/p/all`

| Série | Tabela | Variável | Unidade |
|---|---|---|---|
| Taxa de desocupação | 6381 | 4099 | % |
| Nível de desocupação | 6380 | 4098 | % |
| Participação na força de trabalho | 5944 | 4096 | % |
| Rendimento médio mensal real | 6387 | 5935 | R$ |
| Rendimento médio mensal nominal | 6387 | 5931 | R$ |
| Informalidade | 8513 | 12466 | % |
| Subutilização | 6441 | 4118 | % |
| Subocupação por horas | 6439 | 4114 | % |
| Força de trabalho potencial | 6440 | 4116 | % |
| Pessoas ocupadas | 8501 | 4090 | mil pessoas |
| População de 14 anos ou mais | 6438 | 1641 | mil pessoas |

**Competência mais recente coletada:** ago-set-out/2026 (taxa de desocupação
5,1%).

---

## 3. O que não foi usado e por quê

- **Microdados do CAGED/PNAD** — não são necessários para responder à pergunta
  central; a agregação oficial já cobre o Brasil, as UFs e os grupamentos.
- **API v3 do IBGE** (`servicodados.ibge.gov.br`) — retornou 404/500 nos
  endpoints testados; o SIDRA foi usado em seu lugar.
- **Banco Central (SGS 433, IPCA)** — retornou HTML de erro; nenhuma série de
  deflator foi coletada, por isso o salário de admissão aparece nominal.
- **Google Drive (tabelas Excel de 2024–2026)** — hospedagem fora do domínio
  gov.br; os PDFs oficiais foram usados no lugar.
