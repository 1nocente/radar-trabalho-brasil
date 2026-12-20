#!/usr/bin/env bash
# Radar Trabalho Brasil — pipeline completo
# Uso:  bash scripts/run_pipeline.sh
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== 1/9 PNAD (SIDRA) =="
python -m src.ingestion.ingest_pnad

echo "== 2/9 CAGED: planilhas XLSX (2020–2023) =="
python -m src.ingestion.caged_xlsx

echo "== 3/9 CAGED: PDFs dos sumários (2024–2026) =="
python -m src.ingestion.caged_pdf

echo "== 4/9 CAGED: mart nacional =="
python -m src.transformation.caged_series

echo "== 5/9 PNAD: mart =="
python -m src.transformation.pnad_series

echo "== 6/9 CAGED: marts regional e setorial =="
python -m src.transformation.caged_regional

echo "== 7/9 Indicadores derivados =="
python -m src.analysis.indicadores

echo "== 8/9 Validação =="
python -m src.validation.validacao

echo "== 9/9 Testes =="
pytest -q

echo "Pronto. Para abrir o app:  streamlit run app/app.py"
