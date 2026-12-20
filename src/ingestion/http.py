"""Cliente HTTP simples com retentativas limitadas e registro de coleta.

Toda coleta grava um registro em data/staging/ingestao_log.jsonl com
url, data/hora (America/Sao_Paulo), status, tamanho e sha256 do arquivo.
"""
from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from src.config import STAGING

TZ = ZoneInfo("America/Sao_Paulo")
LOG = STAGING / "ingestao_log.jsonl"
UA = "Mozilla/5.0 (compatible; RadarTrabalhoBrasil/1.0; pesquisa academica)"
RETRIES = 3
TIMEOUT = 120


def now_iso() -> str:
    return datetime.now(TZ).isoformat(timespec="seconds")


def fetch(url: str, *, as_bytes: bool = True, retries: int = RETRIES) -> bytes | str:
    """Baixa uma URL com retentativas limitadas (3 tentativas, espera crescente)."""
    last = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                data = r.read()
            return data if as_bytes else data.decode("utf-8", "replace")
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as e:
            last = e
            if attempt < retries:
                time.sleep(2 * attempt)
    raise RuntimeError(f"falha ao baixar {url}: {last}")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def log_ingest(fonte: str, url: str, destino: Path | None, status: str, detalhe: str = "") -> None:
    rec = {
        "ts": now_iso(),
        "fonte": fonte,
        "url": url,
        "destino": str(destino.relative_to(STAGING.parent)) if destino else None,
        "status": status,
        "detalhe": detalhe,
    }
    if destino and destino.exists():
        rec["bytes"] = destino.stat().st_size
        rec["sha256"] = sha256(destino)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def download_if_missing(url: str, dest: Path, fonte: str, *, force: bool = False) -> Path:
    """Preserva o bruto: só baixa se o arquivo não existe (ou force=True)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and not force:
        return dest
    try:
        data = fetch(url, as_bytes=True)
        dest.write_bytes(data)
        log_ingest(fonte, url, dest, "ok")
        return dest
    except Exception as e:  # registra bloqueio e propaga
        log_ingest(fonte, url, dest, "erro", str(e)[:300])
        raise
