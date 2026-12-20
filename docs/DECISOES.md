# Decisões, premissas e limitações

Registro das decisões técnicas adotadas no **Radar Trabalho Brasil**.
Cada entrada diz o que foi decidido, por quê e o que isso implica.

---

## D-01 — Começar pelo Brasil e pela série agregada

**Decisão.** A primeira entrega cobre apenas o agregado nacional (Novo CAGED
mensal e PNAD Contínua em trimestre móvel). Recortes por UF, região e
grupamento de atividade vêm depois, com a base nacional já validada.

**Por quê.** É a orientação do plano mestre: validar a base nacional antes de
expandir. Evita propagar um erro de coleta para 27 recortes.

**Implicação.** O app abre na página "Visão geral" com números nacionais; os
recortes regionais/setoriais ficam na página seguinte.

---

## D-02 — Fonte do CAGED histórico: Tabela 5 do XLSX oficial (2020-01 → 2023-12)

**Decisão.** A série nacional de 2020-01 a 2023-12 vem da **Tabela 5** do
arquivo XLSX oficial do MTE ("Evolução de estoque, admissões, desligamentos e
saldos por mês — **SEM AJUSTES**"), arquivos de 10/2023, 11/2023 e 12/2023.

**Por quê.** É a única tabela oficial coletada que cobre toda a série desde
janeiro de 2020 em um só lugar, sem depender de 46 PDFs mensais.

**Limitação declarada.** A Tabela 5 é publicada **sem ajustes**; os sumários
executivos (2024 em diante) são publicados **com ajustes declarados até a
competência**. As duas partes são adjacentes no tempo, **não homogêneas**.
Cada linha do mart carrega `fonte` e `regime` (`sem_ajustes` /
`com_ajustes_ate_competencia`) para que a emenda fique visível.

**Consequência prática.** Não somar 2023 com 2024 como se fossem a mesma
série sem dizer isso; nos gráficos, a emenda é marcada.

---

## D-03 — Fonte do CAGED recente: Sumários Executivos (PDF)

**Decisão.** De 2024-01 a 2026-10 a série vem dos **Sumários Executivos**
oficiais em PDF, extraídos com `pdfplumber` e regex calibrados por arquivo.

**Por quê.** As tabelas Excel dos meses recentes estão hospedadas em Google
Drive (folders públicos), fora do domínio gov.br, e não foram baixadas; os
sumários em PDF são a fonte oficial acessível e trazem saldo, admissões,
desligamentos, estoque e salário médio de admissão.

**Limitação declarada.** O PDF é texto, não tabela: o parser usa padrões de
frase ("saldo de +3.271 postos", "de 2.107.702 admissões e de 2.104.431
desligamentos"). Cada valor extraído é reconciliado contra o próprio texto
oficial (checagens em `data/quality/relatorio_validacao.json`).

---

## D-04 — PNAD Contínua via API SIDRA (não API v3)

**Decisão.** Coletar a PNAD Contínua pela API SIDRA
(`https://apisidra.ibge.gov.br/values/t/{tabela}/n1/all/v/{variavel}/p/all`).

**Por quê.** A API v3 do IBGE (`servicodados.ibge.gov.br/api/v3/agregados/...`)
retornou 404/500 nos endpoints testados; o SIDRA respondeu de forma estável
e devolve os períodos já rotulados ("ago-set-out 2026").

**Limitação declarada.** O SIDRA devolve "trimestre móvel" (não trimestre
calendário) para essas tabelas; o campo `periodo_fim` é o mês final do
trimestre móvel (ex.: `2026-10` = ago-set-out/2026). Não se mistura com o
CAGED mensal sem essa ressalva.

---

## D-05 — Periodicidades não são alinhadas

**Decisão.** CAGED é mensal; PNAD é trimestre móvel. Não há interpolação nem
conversão de uma para a outra.

**Por quê.** Alinhar periodicidades diferentes exige justificativa explícita
e esconderia a diferença de natureza (registro administrativo × estimativa
amostral).

---

## D-06 — Salário de admissão (CAGED) ≠ rendimento habitual (PNAD)

**Decisão.** Nunca tratar as duas variáveis como a mesma coisa; nunca
deflacionar uma com o índice da outra.

**Por quê.** O CAGED publica o salário médio de admissão **nominal** (o MTE
deflaciona pelo INPC para calcular a variação real); a PNAD publica o
rendimento médio mensal **real** (a preços do trimestre corrente). São
conceitos, populações e deflatores distintos.

**Limitação declarada.** Não há série mensal de INPC coletada neste projeto;
por isso o salário de admissão aparece sempre **nominal**, com o aviso.

---

## D-07 — Valores ausentes nunca viram zero

**Decisão.** Competência sem valor publicado fica com célula vazia (`NaN`).

**Casos concretos.**
- `estoque` ausente em 2024-01, 2026-01, 2026-05, 2026-08 e 2026-09 — o
  sumário daquele mês não divulga o número.
- `salario_admissao` ausente antes de 2024-01 — a série começa com os sumários.

**Por quê.** Zero é um valor com significado (não houve vínculo / não houve
admissão). Preencher com zero distorceria médias e gráficos.

---

## D-08 — Divergências são registradas, não corrigidas

**Decisão.** Quando a identidade `admissões − desligamentos = saldo` não
fecha, o valor publicado é mantido e a divergência é registrada no relatório
de validação.

**Ocorrências.** 2025-09 (diferença de +81) e 2026-03 (diferença de −60.000).
Além disso, a soma dos saldos mensais de 2025 (1.256.997) difere do acumulado
oficial (1.279.498) em 22.501 — o acumulado embute ajustes declarados até
dezembro/2025.

**Por quê.** O plano é explícito: não publicar indicador como validado se
houver divergência inexplicada; e não inventar correção. A divergência é
parte do registro de qualidade.

---

## D-09 — Nada de dado simulado

**Decisão.** Nenhum valor de demonstração é usado em lugar algum do app ou
dos marts. O que não existe aparece como indisponível.

**Por quê.** Regra não negociável do plano.

---

## D-10 — Coleta registrada (URL, data/hora, hash)

**Decisão.** Toda coleta grava uma linha em `data/staging/ingestao_log.jsonl`
com URL, data/hora em `America/Sao_Paulo`, status, tamanho e `sha256` do
arquivo.

**Por quê.** Rastreabilidade local da coleta: cada arquivo baixado pode ser
ligado à sua URL, data/hora e hash. O log fica fora do Git, junto dos brutos,
então um clone novo só passa a tê-lo depois de executar a coleta.

---

## D-11 — Stack mínima e reproduzível

**Decisão.** Python + pandas + pyarrow + pdfplumber + openpyxl + plotly +
streamlit + pytest. `urllib` da stdlib para HTTP (não `requests`).

**Por quê.** São as ferramentas disponíveis no ambiente e as mais simples
para o problema. `duckdb` está listado em `requirements.txt` mas não é
necessário para o pipeline atual (os marts são Parquet lidos com pandas).

---

## D-12 — Machine Learning condicional

**Decisão.** A Etapa 4 (previsão) só entra se houver série suficiente,
estável e documentada — e sempre comparada a um baseline (Seasonal Naive)
com validação temporal.

**Estado.** Não iniciada. A série do CAGED tem 82 meses (2020-01 a 2026-10),
o que é curto e inclui a pandemia; qualquer modelo precisa disso declarado.
Se nenhum modelo superar o baseline, esse resultado é publicado como está.
