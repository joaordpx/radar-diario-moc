"""Configuração lida de variáveis de ambiente (ver .env.example)."""

from __future__ import annotations

import os
from pathlib import Path

URL_REPOSITORIO = "https://github.com/joaordpx/radar-diario-moc"
URL_INDICE = "https://diariooficial.montesclaros.mg.gov.br/"

# backend/src/radar/config.py → raiz do repositório
_RAIZ_REPO = Path(__file__).resolve().parents[3]


def diretorio_dados() -> Path:
    valor = os.environ.get("RADAR_DATA_DIR")
    return Path(valor).resolve() if valor else _RAIZ_REPO / "data"


def pausa_segundos() -> float:
    return float(os.environ.get("RADAR_PAUSA_SEGUNDOS", "5"))


def contato() -> str:
    return os.environ.get("RADAR_CONTATO", URL_REPOSITORIO)
