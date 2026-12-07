"""Acesso ao PostgreSQL (psycopg 3, SQL puro, sem ORM)."""

from __future__ import annotations

import psycopg

from radar import config


def conectar(url: str | None = None) -> psycopg.Connection:
    """Abre uma conexão em modo autocommit; transações são abertas explicitamente."""
    return psycopg.connect(url or config.url_banco(), autocommit=True)
