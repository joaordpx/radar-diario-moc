"""Acesso ao PostgreSQL (psycopg 3, SQL puro, sem ORM)."""

from __future__ import annotations

import psycopg

from radar import config


def conectar(url: str | None = None) -> psycopg.Connection:
    """Abre uma conexão em modo autocommit; transações são abertas explicitamente."""
    return psycopg.connect(url or config.url_banco(), autocommit=True)


def locale_ok(conexao: psycopg.Connection) -> bool:
    """O banco converte maiúsculas acentuadas? Com locale ``C`` não converte, e a busca perde
    os títulos em caixa alta ("LICITAÇÃO" vira 'licitaÇÃ' em vez de 'licit')."""
    linha = conexao.execute(
        "SELECT lower('ÇÃO') = 'ção' AND to_tsvector('portuguese', 'LICITAÇÕES') = 'licit:1'"
    ).fetchone()
    return bool(linha and linha[0])
