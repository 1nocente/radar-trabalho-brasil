# Metodologia

## 1. Pergunta central

> **O crescimento do emprego brasileiro tem sido acompanhado por melhora da
> renda e das condições de trabalho?**

A pergunta é respondida com dados oficiais, sem afirmar causalidade. As
evidências são descritivas: níveis, variações e correlações no tempo.

## 2. Duas fontes, duas naturezas

| | Novo CAGED | PNAD Contínua |
|---|---|---|
| Natureza | registro administrativo | estimativa amostral |
| Periodicidade | mensal | trimestre móvel |
| Unidade | vínculo celetista | pessoa |
| O que mede | admissões, desligamentos, saldo, estoque, salário de admissão | ocupação, desocupação, rendimento habitual, informalidade |
| Erro | sem erro amostral; sujeito a ajustes declarados | com erro amostral (CV publicado pelo IBGE) |

**Não se somam nem se substituem.** O CAGED conta *vínculos*; a PNAD estima
*pessoas*. Uma pessoa pode ter dois vínculos; um vínculo pode ser de uma
pessoa que a PNAD classificaria como inativa na semana de referência.

## 3. Definições operacionais

- **Saldo** = admissões − desligamentos, no mês (CAGED).
- **Estoque** = total de vínculos celetistas ativos no fim do mês (CAGED).
- **Variação relativa** = saldo ÷ estoque do mês anterior × 100 (CAGED).
- **Salário médio de admissão** = média dos salários de admissão do mês,
  em reais **nominais** (CAGED). Não inclui valores < 0,3 ou > 150 salários
  mínimos nem vínculos intermitentes (conforme nota do MTE).
- **Taxa de desocupação** = desocupados ÷ força de trabalho × 100 (PNAD).
- **Taxa de ocupação (derivada)** = pessoas ocupadas ÷ população de 14 anos
  ou mais × 100. Não é variável publicada; é calculada neste projeto a partir
  de duas séries oficiais (8501 e 6438) e marcada como derivada.
- **Rendimento médio mensal real** = rendimento habitual de todos os
  trabalhos, a preços do trimestre corrente (PNAD, variável 5935).

## 4. Indicadores calculados neste projeto

Todos marcados como **calculados** no app, para separar do observado:

| Indicador | Fórmula | Fonte |
|---|---|---|
| Saldo acumulado em 12 meses | soma móvel de 12 saldos mensais | CAGED |
| Média móvel de 3 meses do saldo | média aritmética de 3 saldos | CAGED |
| Taxa de ocupação | ocupadas ÷ população 14+ × 100 | PNAD (derivada) |
| Variação ano contra ano | valor do mês ÷ valor do mesmo mês do ano anterior − 1 | CAGED/PNAD |
| Índice de saldo por UF | saldo ÷ total do mês × 100 | CAGED (Tabela 3) |

## 5. Sazonalidade

O saldo mensal do CAGED tem padrão sazonal forte (janeiro e fevereiro
positivos, dezembro negativo). Para não confundir sazonalidade com tendência,
o app mostra:

- a série mensal bruta;
- a média e a mediana do saldo por mês do calendário, somente nos anos
  completos (2020–2025 nesta coleta; n=6 observações por mês). O ano corrente
  incompleto fica fora para que todos os meses tenham o mesmo n;
- a média móvel de 12 meses.

Nenhum ajuste sazonal é aplicado aos números publicados.

## 6. Tratamento da emenda metodológica

2020-01 → 2023-12: Tabela 5, **sem ajustes**.
2024-01 → 2026-10: sumários, **com ajustes declarados até a competência**.

As duas partes aparecem com a coluna `regime` e a emenda é marcada nos
gráficos. Não há, no material coletado, uma série oficial única que cubra
todo o período sob o mesmo regime.

## 7. Hipóteses de investigação

- **H1** — o crescimento do emprego formal não é acompanhado, na mesma
  proporção, de aumento do rendimento real habitual.
- **H2** — o dinamismo do emprego formal varia entre regiões e grupamentos
  de atividade.
- **H3** — parte relevante da variação mensal do saldo é sazonal.

O tratamento de cada hipótese está na página "Visão geral" e no relatório
`docs/QUALIDADE.md`.

## 8. O que este projeto não faz

- Não afirma causalidade.
- Não projeta o futuro (a Etapa 4, previsão, não foi iniciada).
- Não usa dados simulados.
- Não combina periodicidades diferentes sem aviso.
- Não trata salário de admissão como rendimento habitual.
