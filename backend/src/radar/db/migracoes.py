"""Executor de migrações em SQL puro.

Cada arquivo ``migrations/NNN_nome.sql`` roda uma única vez, dentro de uma transação, na ordem
do prefixo numérico. As migrações aplicadas ficam na tabela ``schema_migracoes``; rodar de novo
não faz nada. Se uma migração falhar, a transação é desfeita e as seguintes não rodam.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path

import psycopg

from radar.config import RAIZ_REPO

log = logging.getLogger(__name__)

PASTA_MIGRACOES = RAIZ_REPO / "migrations"
_NOME = re.compile(r"^(?P<versao>\d{3})_[\w-]+\.sql$")

_CRIAR_CONTROLE = """
CREATE TABLE IF NOT EXISTS schema_migracoes (
    versao      text PRIMARY KEY,
    arquivo     text NOT NULL,
    aplicada_em timestamptz NOT NULL DEFAULT now()
)
"""


@dataclass(frozen=True, slots=True)
class Migracao:
    versao: str
    caminho: Path


def listar(pasta: Path = PASTA_MIGRACOES) -> list[Migracao]:
    migracoes: list[Migracao] = []
    for caminho in sorted(pasta.glob("*.sql")):
        m = _NOME.match(caminho.name)
        if m is None:
            raise ValueError(f"nome de migração fora do padrão NNN_nome.sql: {caminho.name}")
        migracoes.append(Migracao(m["versao"], caminho))
    versoes = [m.versao for m in migracoes]
    if len(versoes) != len(set(versoes)):
        raise ValueError(f"versões de migração repetidas: {versoes}")
    return migracoes


def aplicadas(conexao: psycopg.Connection) -> set[str]:
    with conexao.transaction():
        conexao.execute(_CRIAR_CONTROLE)
    linhas = conexao.execute("SELECT versao FROM schema_migracoes").fetchall()
    return {str(linha[0]) for linha in linhas}


def migrar(conexao: psycopg.Connection, pasta: Path = PASTA_MIGRACOES) -> list[str]:
    """Aplica as migrações pendentes. Devolve as versões aplicadas agora."""
    feitas = aplicadas(conexao)
    novas: list[str] = []
    for migracao in listar(pasta):
        if migracao.versao in feitas:
            continue
        sql = migracao.caminho.read_text(encoding="utf-8")
        with conexao.transaction():
            conexao.execute(sql.encode("utf-8"))
            conexao.execute(
                "INSERT INTO schema_migracoes (versao, arquivo) VALUES (%s, %s)",
                (migracao.versao, migracao.caminho.name),
            )
        log.info("migração aplicada: %s", migracao.caminho.name)
        novas.append(migracao.versao)
    return novas
