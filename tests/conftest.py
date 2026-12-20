"""Garante que a raiz do repositório esteja no sys.path durante os testes.

Isso permite importar o pacote ``src`` tanto com ``python -m pytest`` quanto
com o executável ``pytest`` usado no GitHub Actions.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
