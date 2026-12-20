# Qualidade e reconciliação

Relatório gerado por `python -m src.validation.validacao` →
`data/quality/relatorio_validacao.json` (e `data/quality/validacao.csv`).

**Data de execução:** 20/12/2026
**Total de registros:** 15 · **OK:** 7 · **Divergência registrada:** 1 · **Informativos:** 7

---

Registros com status `info` apenas documentam cobertura e valores ausentes
declarados; eles não são contados como checagens aprovadas. Somente registros
`ok` entram na contagem de OK, e `divergencia` indica uma diferença registrada
sem correção dos valores publicados.

## 1. Novo CAGED — série nacional

| Checagem | Resultado |
|---|---|
| Chave única por competência | OK (0 duplicadas) |
| Cobertura mensal contínua 2020-01 → 2026-10 | OK (82 competências, 0 lacunas) |
| Reconciliação 2024-01 (saldo, admissões, desligamentos) | OK — 180.395 / 2.067.817 / 1.887.422 |
| Reconciliação 2025-12 (saldo, admissões, desligamentos) | OK — −618.164 / 1.523.309 / 2.141.473 |
| Reconciliação 2026-10 (saldo, admissões, desligamentos, estoque) | OK — 3.271 / 2.107.702 / 2.104.431 / 48.374.598 |
| Identidade `admissões − desligamentos = saldo` | **Divergência registrada** (ver abaixo) |
| Estoque ausente declarado | 5 competências (2024-01, 2026-01, 2026-05, 2026-08, 2026-09) |
| Salário de admissão ausente declarado | 48 competências (2020-01 a 2023-12, antes de 2024-01) |
| Soma dos saldos de 2025 vs. acumulado oficial | diferença de 22.501 (ajustes declarados até dez/2025) |

### Divergência da identidade saldo

| Competência | Admissões | Desligamentos | Saldo | Diferença |
|---|---|---|---|---|
| 2025-09 | 2.292.492 | 2.079.409 | 213.002 | +81 |
| 2026-03 | 2.526.660 | 2.298.452 | 288.208 | −60.000 |

Os três números são exatamente os publicados pelo MTE nos respectivos
sumários. A diferença não foi corrigida: o valor publicado foi mantido e a
divergência está registrada. Possível explicação (não verificada): ajustes
declarados em competência posterior alteram admissões/desligamentos sem
alterar o saldo do mês, ou vice-versa.

## 2. PNAD Contínua

| Checagem | Resultado |
|---|---|
| Chave única por período | OK |
| Cobertura 2012-03 → 2026-10 | OK (176 períodos) |
| Taxa de desocupação em [0, 100] | OK (mín. 5,1; máx. 14,9) |
| Rendimento real ausente | 0 de 176 |
| Informalidade ausente | 45 de 176 (a série começa em out-nov-dez/2015) |

## 3. Recortes regionais e setoriais (novo)

Fonte: Tabela 3 (UF e Grande Região) e Tabela 1 (grupamentos) dos 34 sumários
executivos.

- **Cobertura:** 32 territórios por competência (27 UFs + 5 regiões) em
  **todas** as 34 competências mensais, mais 2 linhas anuais acumuladas
  (2024-12 e 2025-12); 5 grupamentos por competência em todas (180 linhas).
  Total: 1.152 linhas regionais e 180 setoriais.
- **Soma das UFs = soma das regiões:** confere em todas as competências.
- **Soma dos grupamentos vs. saldo nacional:** difere em 2024-12 e 2025-12
  porque o arquivo anual traz duas Tabelas 1 (acumulado do ano e mês); a
  leitura agora distingue as duas pelo campo `Período:` e marca a linha
  anual com `competencia` = `YYYY-12_anual_acumulado`.
- Pequenas diferenças (dezenas de vínculos) entre a soma das UFs e o saldo
  nacional em alguns meses decorrem de linhas "Não identificado" e de
  arredondamento; estão registradas e não são corrigidas.

## 4. O que o relatório não cobre

- Erro amostral da PNAD (o IBGE publica o CV; não foi coletado aqui).
- Revisões posteriores do MTE para competências antigas (a série reflete a
  leitura do arquivo coletado em 20/12/2026).
- Comparabilidade plena entre 2020–2023 (sem ajustes) e 2024–2026 (com
  ajustes) — declarada como limitação, não como falha.
