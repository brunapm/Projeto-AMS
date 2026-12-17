# -*- coding: utf-8 -*-
"""Coloca `src/` e a raiz no caminho de import dos testes."""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ))
