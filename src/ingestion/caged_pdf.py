"""Parser dos Sumários Executivos do Novo CAGED (PDF oficial do MTE).

Cada sumário traz, no início, o resultado do mês de referência:
  - saldo do mês, admissões e desligamentos do mês
  - estoque de vínculos celetistas ativos no fim do mês (quando divulgado)
  - acumulado do ano (saldo, admissões, desligamentos)
  - últimos 12 meses
  - salário médio de admissão (nominal)

O sumário de dezembro (arquivo anual) tem 16 páginas: a primeira metade é
o acumulado janeiro–dezembro e a segunda metade o mês de dezembro isolado.
A referência aparece na capa ("REFERÊNCIA: ...") e cada bloco traz
"Período: <mês> de <ano>".

Observação metodológica (ver docs/DECISOES.md): os valores mensais dos
sumários refletem os ajustes declarados até a competência mais recente
(revisão). Registramos o arquivo e a data de coleta de cada competência.
"""
from __future__ import annotations

import re
from pathlib import Path

import pdfplumber

NUM = r"[\d\.]+"
SALDO = r"[+\-]?[\d\.]+"

MESES = {
    "janeiro": 1, "fevereiro": 2, "março": 3, "marco": 3, "abril": 4, "maio": 5,
    "junho": 6, "julho": 7, "agosto": 8, "setembro": 9, "outubro": 10,
    "novembro": 11, "dezembro": 12,
}


def _to_int(s: str | None) -> int | None:
    if not s:
        return None
    s = s.replace(".", "").replace("+", "").strip()
    try:
        return int(s)
    except ValueError:
        return None


def _to_float(s: str | None) -> float | None:
    if not s:
        return None
    s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def _pages(path: Path) -> list[str]:
    with pdfplumber.open(path) as pdf:
        return [(p.extract_text() or "") for p in pdf.pages]


def _limpar(t: str) -> str:
    """Corrige quebras de linha e espaços que o extrator insere no meio de números."""
    t = t.replace("\u00ad", "")
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"(\d)\. (\d{3})", r"\1.\2", t)  # "2. 134.343" -> "2.134.343"
    return t


def _bloco_mensal(t: str) -> dict:
    """Extrai os campos do bloco 'Principais Resultados' de um período."""
    t = _limpar(t)
    out: dict = {}
    m = re.search(r"saldo de (" + SALDO + r") postos", t)
    out["saldo"] = _to_int(m.group(1)) if m else None
    m = re.search(r"de (" + NUM + r") admissões e de (" + NUM + r") desligamentos", t)
    out["admissoes"] = _to_int(m.group(1)) if m else None
    out["desligamentos"] = _to_int(m.group(2)) if m else None
    m = re.search(r"contabilizou (" + NUM + r") vínculos", t)
    out["estoque"] = _to_int(m.group(1)) if m else None
    m = re.search(r"acumulado do ano[^)]*?saldo foi de (" + SALDO + r") empregos, resultado de (" + NUM + r")\s*admissões e (" + NUM + r")\s*desligamentos", t)
    if m:
        out["acum_saldo"] = _to_int(m.group(1))
        out["acum_admissoes"] = _to_int(m.group(2))
        out["acum_desligamentos"] = _to_int(m.group(3))
    m = re.search(r"12 meses[^)]*\)[^.]*?saldo foi de (" + SALDO + r") empregos, resultado de (" + NUM + r")\s*admissões e (" + NUM + r")\s*desligamentos", t)
    if m:
        out["m12_saldo"] = _to_int(m.group(1))
        out["m12_admissoes"] = _to_int(m.group(2))
        out["m12_desligamentos"] = _to_int(m.group(3))
    m = re.search(r"salário médio de admissão em \w+/\d{4} foi de R\$ (" + NUM + r",\d{2})", t)
    out["salario_admissao"] = _to_float(m.group(1)) if m else None
    if out.get("salario_admissao") is None:
        m = re.search(r"salário médio de admissão de \w+ a \w+ de \d{4} foi de R\$ (" + NUM + r",\d{2})", t)
        if m:
            out["salario_admissao"] = _to_float(m.group(1))
    return out


def _bloco_de(periodo_txt: str, pages: list[str], *, start: int = 0) -> tuple[dict | None, int]:
    """Procura o bloco 'Período: <periodo_txt>' a partir da página `start`."""
    alvo = _limpar(periodo_txt).lower()
    for i in range(start, len(pages)):
        p = _limpar(pages[i])
        pos = p.lower().find("período: " + alvo)
        if pos >= 0:
            txt = p
            if i > 0:
                txt = _limpar(pages[i - 1]) + "\n" + txt
            for j in range(i + 1, min(i + 3, len(pages))):
                if "Tabela 1" in pages[j] or "Tabela 3" in pages[j]:
                    break
                txt += "\n" + pages[j]
            bloco = _bloco_mensal(txt)
            if bloco.get("salario_admissao") is None:
                # a frase de salário costuma abrir a página seguinte
                for j in (i + 1, i + 2, i + 3):
                    if j < len(pages):
                        alt = _bloco_mensal(_limpar(pages[j]))
                        if alt.get("salario_admissao") is not None:
                            bloco["salario_admissao"] = alt["salario_admissao"]
                            break
            if bloco.get("saldo") is None:
                # o bloco de "Principais Resultados" pode estar na página anterior
                prev = _bloco_mensal(_limpar(pages[i - 1]) if i > 0 else "")
                for k, v in prev.items():
                    bloco.setdefault(k, v)
                    if bloco.get(k) is None:
                        bloco[k] = v
            return bloco, i
    return None, -1


def parse_sumario(path: Path) -> dict:
    """Devolve os registros de competência presentes no PDF."""
    pages = _pages(path)
    capa = pages[0] if pages else ""
    ref = re.search(r"REFERÊNCIA:\s*([^\n]+)", capa)
    ref_txt = ref.group(1).strip() if ref else ""

    # --- Caso anual (dezembro): acumulado (primeira metade) + mês isolado (segunda metade)
    m_anual = re.search(r"(\d{4})", ref_txt)
    eh_anual = "A DEZEMBRO DE" in ref_txt.upper() or (
        "DEZEMBRO DE" in ref_txt.upper()
        and any("Principais Resultados de Janeiro a Dezembro" in _limpar(p) for p in pages)
    )
    if eh_anual and m_anual:
        ano = int(m_anual.group(1))
        # página com "Principais Resultados de Janeiro a Dezembro"
        pag_acum = None
        for i, p in enumerate(pages):
            if "Principais Resultados" in p and "Janeiro a Dezembro" in p:
                pag_acum = i
                break
        acum_txt = "\n".join(pages[pag_acum:pag_acum + 2]) if pag_acum is not None else "\n".join(pages[:3])
        acum = _bloco_mensal(acum_txt)
        # bloco de dezembro isolado: segunda metade, a partir da capa "REFERÊNCIA: DEZEMBRO"
        segunda = 0
        for i, p in enumerate(pages):
            if i > 0 and "REFERÊNCIA: DEZEMBRO" in p.upper():
                segunda = i
                break
        dez, _ = _bloco_de(f"dezembro de {ano}", pages, start=segunda)
        registros = [{
            "competencia": f"{ano}-12", "tipo": "anual_acumulado", "ano": ano, "mes": 12,
            "saldo": acum.get("saldo"), "admissoes": acum.get("admissoes"),
            "desligamentos": acum.get("desligamentos"), "estoque": None,
            "salario_admissao": None,
            "acum_saldo": acum.get("saldo"), "acum_admissoes": acum.get("admissoes"),
            "acum_desligamentos": acum.get("desligamentos"),
        }]
        if dez and dez.get("saldo") is not None:
            registros.append({
                "competencia": f"{ano}-12", "tipo": "mensal", "ano": ano, "mes": 12,
                "saldo": dez.get("saldo"), "admissoes": dez.get("admissoes"),
                "desligamentos": dez.get("desligamentos"), "estoque": dez.get("estoque"),
                "salario_admissao": dez.get("salario_admissao"),
            })
        return {"referencia": ref_txt, "competencias": registros}

    # --- Caso mensal
    m = re.search(r"REFERÊNCIA:\s*([A-ZÀ-Ú]+)\s+DE\s+(\d{4})", capa.upper())
    if not m:
        return {"referencia": ref_txt, "competencias": []}
    mes = MESES.get(m.group(1).lower())
    ano = int(m.group(2))
    bloco = _bloco_mensal("\n".join(pages[:8]))
    return {"referencia": ref_txt, "competencias": [{
        "competencia": f"{ano}-{mes:02d}" if mes else None,
        "tipo": "mensal", "ano": ano, "mes": mes,
        **{k: bloco.get(k) for k in ("saldo", "admissoes", "desligamentos", "estoque",
                                      "salario_admissao", "acum_saldo", "acum_admissoes",
                                      "acum_desligamentos", "m12_saldo", "m12_admissoes",
                                      "m12_desligamentos")},
    }]}


# ---------------------------------------------------------------- download
def baixar_sumarios(force: bool = False) -> list[Path]:
    """Baixa os Sumários Executivos listados em data/raw/pdf/sumarios/_index*.json.

    Os índices guardam, para cada competência, a URL oficial do MTE e o caminho
    local do PDF. Só baixa o que ainda não existe (ou tudo, com force=True).
    """
    import json
    import os

    from src.config import ROOT, SUMARIOS
    from src.ingestion.http import download_if_missing

    force = force or os.getenv("RADAR_FORCE_DOWNLOAD") == "1"
    baixados = []
    for indice in sorted(SUMARIOS.glob("_index*.json")):
        for item in json.loads(indice.read_text(encoding="utf-8")).values():
            if not isinstance(item, dict) or not item.get("arquivo"):
                continue  # entradas de navegação do site, sem PDF associado
            destino = ROOT / item["arquivo"]
            download_if_missing(item["url"], destino, "MTE/Novo CAGED — Sumário Executivo", force=force)
            baixados.append(destino)
    return baixados


if __name__ == "__main__":
    pdfs = baixar_sumarios()
    print(f"{len(pdfs)} sumários disponíveis em data/raw/pdf/sumarios/")
