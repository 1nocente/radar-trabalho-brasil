"""Coleta das séries da PNAD Contínua (IBGE) via API SIDRA.

Cada série é salva em data/staging/pnad_<nome>.json com o retorno bruto
da API, e um registro de coleta é gravado em ingestao_log.jsonl.

Séries usadas (todas Brasil, trimestre móvel, pessoas de 14 anos ou mais):
  taxa_desocupacao      t=6381 v=4099   %
  nivel_desocupacao     t=6380 v=4098   %
  participacao          t=5944 v=4096   %
  rendimento_real       t=6387 v=5935   R$ (a preços do trimestre corrente)
  rendimento_nominal    t=6387 v=5931   R$ nominais
  informalidade         t=8513 v=12466  %
  subutilizacao         t=6441 v=4118   %
  subocupacao_horas     t=6439 v=4114   %
  forca_trabalho_pot    t=6440 v=4116   %
  pessoas_ocupadas      t=8501 v=4090   mil pessoas
  populacao_14mais      t=6438 v=1641   mil pessoas
"""
from __future__ import annotations

import json
from pathlib import Path

from src.config import STAGING
from src.ingestion.http import fetch, log_ingest

SIDRA = "https://apisidra.ibge.gov.br/values/t/{tabela}/n1/all/v/{variavel}/p/all"

SERIES = {
    "taxa_desocupacao": (6381, 4099),
    "nivel_desocupacao": (6380, 4098),
    "participacao": (5944, 4096),
    "rendimento_real": (6387, 5935),
    "rendimento_nominal": (6387, 5931),
    "informalidade": (8513, 12466),
    "subutilizacao": (6441, 4118),
    "subocupacao_horas": (6439, 4114),
    "forca_trabalho_potencial": (6440, 4116),
    "pessoas_ocupadas": (8501, 4090),
    "populacao_14mais": (6438, 1641),
}


def baixar_serie(nome: str, tabela: int, variavel: int, *, force: bool = False) -> Path:
    dest = STAGING / f"pnad_{nome}.json"
    url = SIDRA.format(tabela=tabela, variavel=variavel)
    if dest.exists() and not force:
        return dest
    try:
        txt = fetch(url, as_bytes=False)
        data = json.loads(txt)
        dest.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        log_ingest("IBGE/PNAD Contínua (SIDRA)", url, dest, "ok")
    except Exception as e:
        log_ingest("IBGE/PNAD Contínua (SIDRA)", url, dest, "erro", str(e)[:300])
        raise
    return dest


def baixar_todas(force: bool = False) -> dict[str, Path]:
    out = {}
    for nome, (t, v) in SERIES.items():
        out[nome] = baixar_serie(nome, t, v, force=force)
    return out


def carregar(nome: str) -> list[dict]:
    p = STAGING / f"pnad_{nome}.json"
    return json.loads(p.read_text(encoding="utf-8"))


if __name__ == "__main__":
    baixar_todas()
