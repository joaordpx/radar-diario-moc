"""Configuração lida de variáveis de ambiente (ver .env.example).

Se existir um arquivo ``.env`` na raiz do repositório, ele é lido uma vez, sem sobrescrever
variáveis que já estejam definidas no ambiente (o ambiente sempre ganha).
"""

from __future__ import annotations

import os
from pathlib import Path

URL_REPOSITORIO = "https://github.com/joaordpx/radar-diario-moc"
URL_INDICE = "https://diariooficial.montesclaros.mg.gov.br/"

# backend/src/radar/config.py → raiz do repositório
RAIZ_REPO = Path(__file__).resolve().parents[3]

_env_carregado = False


def ler_env(caminho: Path) -> dict[str, str]:
    """Lê um arquivo no formato ``CHAVE=valor`` (linhas vazias e ``#`` são ignoradas)."""
    valores: dict[str, str] = {}
    if not caminho.exists():
        return valores
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, valor = linha.split("=", 1)
        valores[chave.strip()] = valor.strip().strip('"').strip("'")
    return valores


def _carregar_env() -> None:
    global _env_carregado
    if _env_carregado:
        return
    _env_carregado = True
    for chave, valor in ler_env(RAIZ_REPO / ".env").items():
        os.environ.setdefault(chave, valor)


def variavel(nome: str, padrao: str = "") -> str:
    _carregar_env()
    return os.environ.get(nome, padrao)


def diretorio_dados() -> Path:
    """Pasta de dados. Caminhos relativos são resolvidos a partir da raiz do repositório."""
    valor = variavel("RADAR_DATA_DIR")
    if not valor:
        return RAIZ_REPO / "data"
    caminho = Path(valor)
    return caminho if caminho.is_absolute() else RAIZ_REPO / caminho


def pausa_segundos() -> float:
    return float(variavel("RADAR_PAUSA_SEGUNDOS", "5"))


def contato() -> str:
    return variavel("RADAR_CONTATO", URL_REPOSITORIO)


def url_banco() -> str:
    url = variavel("DATABASE_URL")
    if not url:
        raise RuntimeError("defina DATABASE_URL no ambiente ou no .env (veja .env.example)")
    return url
