#!/usr/bin/env bash
# Radar Trabalho Brasil — pipeline completo
# Uso:  bash scripts/run_pipeline.sh
set -e
cd "$(dirname "$0")/.."

echo "== 1/7 PNAD (SIDRA) =="
python -m src.ingestion.ingest_pnad

echo "== 2/7 CAGED: PDFs dos sumários =="
python -m src.ingestion.caged_pdf

echo "== 3/7 CAGED: mart nacional =="
python -m src.transformation.caged_series

echo "== 4/7 PNAD: mart =="
python -m src.transformation.pnad_series

echo "== 5/7 CAGED: marts regional e setorial =="
python -m src.transformation.caged_regional

echo "== 6/7 Validação =="
python -m src.validation.validacao

echo "== 7/7 Testes =="
pytest -q

echo "Pronto. Para abrir o app:  streamlit run app/app.py"
