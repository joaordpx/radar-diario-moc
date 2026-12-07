"""Exporta as consultas de ``sql/`` para CSV (insumo do painel).

Cada ``sql/<nome>.sql`` é uma consulta comentada com a pergunta que responde; o resultado vai
para ``exports/<nome>.csv``. Os arquivos são estáveis: UTF-8 sem BOM, separador vírgula,
quebra de linha ``\\n``, datas ISO (AAAA-MM-DD), vazio para nulo e ordem fixa (o ``ORDER BY``
de cada consulta). Nenhuma consulta exporta o texto integral dos atos.

``--amostra N`` grava também ``exports/amostra/<nome>.csv`` com as N primeiras linhas — é o
que fica versionado no git; os CSVs completos são gerados de novo a cada execução.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import psycopg

from radar import config

PASTA_SQL = config.RAIZ_REPO / "sql"
PASTA_EXPORTS = config.RAIZ_REPO / "exports"


@dataclass(frozen=True)
class Exportado:
    nome: str
    linhas: int
    caminho: Path


def _celula(valor: Any) -> str:
    if valor is None:
        return ""
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, datetime):
        return valor.isoformat()
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, Decimal):
        return format(valor, "f")
    return str(valor)


def _gravar(caminho: Path, colunas: list[str], linhas: list[tuple[Any, ...]]) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.writer(arquivo, lineterminator="\n")
        escritor.writerow(colunas)
        escritor.writerows([_celula(v) for v in linha] for linha in linhas)


def exportar(
    conexao: psycopg.Connection,
    destino: Path = PASTA_EXPORTS,
    pasta_sql: Path = PASTA_SQL,
    amostra: int = 0,
) -> list[Exportado]:
    feitos: list[Exportado] = []
    for consulta in sorted(pasta_sql.glob("*.sql")):
        with conexao.cursor() as cursor:
            cursor.execute(consulta.read_text(encoding="utf-8").encode("utf-8"))
            assert cursor.description is not None
            colunas = [c.name for c in cursor.description]
            linhas = cursor.fetchall()
        caminho = destino / f"{consulta.stem}.csv"
        _gravar(caminho, colunas, linhas)
        if amostra:
            _gravar(destino / "amostra" / f"{consulta.stem}.csv", colunas, linhas[:amostra])
        feitos.append(Exportado(consulta.stem, len(linhas), caminho))
    return feitos
