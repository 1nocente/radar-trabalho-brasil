# Post de publicação — Radar Trabalho Brasil

## Versão LinkedIn (curta)

**Radar Trabalho Brasil — Observatório de Emprego, Renda e Oportunidades**

Construí uma plataforma que responde com dados oficiais a uma pergunta que
ouço todo mês: *o crescimento do emprego brasileiro tem sido acompanhado por
melhora da renda e das condições de trabalho?*

O que tem por dentro:

- **Novo CAGED (MTE)** — 82 competências mensais, jan/2020 a out/2026.
- **PNAD Contínua (IBGE)** — 176 trimestres móveis, mar/2012 a ago-set-out/2026.
- **Recortes** — 27 UFs, 5 regiões e 5 grupamentos de atividade, mês a mês.
- **Pipeline reprodutível** — coleta, transformação, validação e testes.
- **App em Streamlit** com 3 abas: Visão geral, Regional e setorial,
  Metodologia e dados.

Três coisas que o projeto deixa explícitas:

1. A série do CAGED tem uma emenda em jan/2024 (Tabela 5 sem ajustes vs.
   sumários com ajustes declarados) — marcada em cada linha.
2. Salário de admissão (CAGED, nominal) não é rendimento habitual (PNAD, real).
3. Valor ausente não é zero, e divergência não é corrigida: é registrada
   (2025-09 e 2026-03, exatamente como o MTE publicou).

18 testes em pytest, 15 checagens de qualidade, documentação de decisões,
fontes, metodologia e qualidade.

#cienciadedados #economia #empregobrasil #python #streamlit #dadosabertos

## Versão para o post do site

**Radar Trabalho Brasil** é um observatório de emprego, renda e oportunidades
feito com dados públicos oficiais: Novo CAGED (MTE) e PNAD Contínua (IBGE).

**Pergunta:** o crescimento do emprego brasileiro tem sido acompanhado por
melhora da renda e das condições de trabalho?

**O que os dados mostram (out/2024 → out/2026):**

- Pessoas ocupadas: +2,02%
- Rendimento médio real: +7,05%
- Taxa de desocupação: 6,2% → 5,1%
- Informalidade: 38,9% → 37,5%
- Salário de admissão nominal: +12,42%

**Heterogeneidade (out/2026):** 15 UFs com saldo positivo, 12 negativas.
Melhor UF: São Paulo (+19.168 vínculos); pior: Minas Gerais (−9.843).
Melhor grupamento: Serviços (+28.289); pior: Construção (−15.486).

**Sazonalidade:** dezembro é o único mês com média negativa (−393.802);
fevereiro tem a maior média (+308.572).

**Reprodução:** `pip install -r requirements.txt` e `bash scripts/run_pipeline.sh`.
