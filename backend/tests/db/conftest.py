"""Banco de testes: PostgreSQL real, zerado e migrado a cada teste.

Usa ``RADAR_TEST_DATABASE_URL`` (ambiente ou .env). Sem ela, os testes de banco são pulados —
a não ser que ``RADAR_EXIGIR_BANCO=1`` (o CI define), quando a falta vira erro.
"""

from __future__ import annotations

from collections.abc import Iterator

import psycopg
import pytest

from radar import config
from radar.db import conectar
from radar.db.migracoes import migrar


def _url_teste() -> str:
    url = config.variavel("RADAR_TEST_DATABASE_URL")
    if not url:
        if config.variavel("RADAR_EXIGIR_BANCO") == "1":
            pytest.fail("RADAR_TEST_DATABASE_URL não definida")
        pytest.skip("RADAR_TEST_DATABASE_URL não definida")
    nome = url.rsplit("/", 1)[-1].split("?", 1)[0]
    if not nome.endswith("_test"):
        pytest.fail(f"o banco de testes precisa terminar em _test (é apagado): {nome}")
    return url


@pytest.fixture
def banco() -> Iterator[psycopg.Connection]:
    with conectar(_url_teste()) as conexao:
        conexao.execute("DROP SCHEMA public CASCADE")
        conexao.execute("CREATE SCHEMA public")
        conexao.execute("DROP TEXT SEARCH CONFIGURATION IF EXISTS pt_sem_acento")
        migrar(conexao)
        yield conexao
