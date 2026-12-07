"""Carga das edições extraídas no PostgreSQL.

Para cada ``data/extraido/<ano>/<edição>.txt``:

1. junta os metadados da extração (``.json``) e da coleta (``data/raw/manifesto.jsonl``);
2. separa o texto em atos (``radar.segmentacao``);
3. grava numa transação só: a edição (chave = SHA-256 do PDF) e os atos dela.

É idempotente: rodar de novo sem mudança no texto não escreve nada ("sem mudança"). Se a
separação mudou (regra nova, texto reextraído), os atos da edição são apagados e regravados
dentro da mesma transação — nunca fica uma edição pela metade. Edição com problema (sem
registro no manifesto, JSON quebrado) gera um aviso e a carga segue com as outras.
"""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

import psycopg

from radar.segmentacao import Ato, segmentar_arquivo

log = logging.getLogger(__name__)


@dataclass
class ResumoCarga:
    carregadas: list[str] = field(default_factory=list)
    sem_mudanca: list[str] = field(default_factory=list)
    falhas: list[tuple[str, str]] = field(default_factory=list)
    atos: int = 0  # atos gravados nesta execução
    sem_atos: list[str] = field(default_factory=list)  # edições em que nenhum ato foi achado


def ler_manifesto(caminho: Path) -> dict[str, dict[str, Any]]:
    """Registros da coleta indexados pelo caminho do PDF (relativo a ``data/raw``)."""
    registros: dict[str, dict[str, Any]] = {}
    if not caminho.exists():
        return registros
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        if linha.strip():
            registro = json.loads(linha)
            registros[registro["arquivo"]] = registro
    return registros


def _assinatura(atos: list[tuple[Any, ...]]) -> str:
    return hashlib.sha256(repr(atos).encode("utf-8")).hexdigest()


def _linhas_atos(atos: list[Ato]) -> list[tuple[Any, ...]]:
    return [
        (a.ordem, a.tipo, a.numero, a.ano, a.orgao, a.titulo, a.texto, a.pagina_inicial)
        for a in atos
    ]


def carregar_edicao(conexao: psycopg.Connection, txt: Path, coleta: dict[str, Any]) -> int | None:
    """Grava uma edição e seus atos. Devolve quantos atos gravou, ou ``None`` se nada mudou."""
    meta = json.loads(txt.with_suffix(".json").read_text(encoding="utf-8"))
    segmentacao = segmentar_arquivo(txt)
    linhas = _linhas_atos(segmentacao.atos)

    with conexao.transaction():
        existente = conexao.execute(
            "SELECT id, numero, paginas, paginas_ilegiveis FROM edicoes WHERE hash_sha256 = %s",
            (coleta["sha256"],),
        ).fetchone()
        if existente is not None:
            atuais = conexao.execute(
                "SELECT ordem, tipo, numero, ano, orgao, titulo, texto, pagina_inicial "
                "FROM atos WHERE edicao_id = %s ORDER BY ordem",
                (existente[0],),
            ).fetchall()
            mesmos_metadados = tuple(existente[1:]) == (
                meta["numero"],
                meta["paginas"],
                len(meta["paginas_ilegiveis"]),
            )
            if mesmos_metadados and _assinatura(atuais) == _assinatura(linhas):
                return None

        edicao_id = conexao.execute(
            """
            INSERT INTO edicoes (data, extra, numero, url_edicao, url_pdf, hash_sha256,
                                 paginas, paginas_ilegiveis, coletada_em)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (hash_sha256) DO UPDATE SET
                data = EXCLUDED.data, extra = EXCLUDED.extra, numero = EXCLUDED.numero,
                url_edicao = EXCLUDED.url_edicao, url_pdf = EXCLUDED.url_pdf,
                paginas = EXCLUDED.paginas, paginas_ilegiveis = EXCLUDED.paginas_ilegiveis,
                coletada_em = EXCLUDED.coletada_em, carregada_em = now()
            RETURNING id
            """,
            (
                date.fromisoformat(coleta["data"]),
                bool(coleta.get("extra", False)),
                meta["numero"],
                coleta.get("url_edicao"),
                coleta["url_pdf"],
                coleta["sha256"],
                meta["paginas"],
                len(meta["paginas_ilegiveis"]),
                datetime.fromisoformat(coleta["baixado_em"]) if coleta.get("baixado_em") else None,
            ),
        ).fetchone()
        assert edicao_id is not None
        conexao.execute("DELETE FROM atos WHERE edicao_id = %s", (edicao_id[0],))
        with conexao.cursor() as cursor:
            cursor.executemany(
                "INSERT INTO atos (edicao_id, ordem, tipo, numero, ano, orgao, titulo, texto, "
                "pagina_inicial) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
                [(edicao_id[0], *linha) for linha in linhas],
            )
    return len(linhas)


def carregar(conexao: psycopg.Connection, pasta_extraido: Path, manifesto: Path) -> ResumoCarga:
    coleta = ler_manifesto(manifesto)
    resumo = ResumoCarga()
    for txt in sorted(pasta_extraido.rglob("*.txt")):
        nome = txt.stem
        try:
            meta = json.loads(txt.with_suffix(".json").read_text(encoding="utf-8"))
            registro = coleta.get(meta["arquivo_pdf"])
            if registro is None:
                raise LookupError(f"{meta['arquivo_pdf']} não está no manifesto da coleta")
            gravados = carregar_edicao(conexao, txt, registro)
        except Exception as erro:  # uma edição ruim não derruba a carga
            log.warning("%s: falhou (%s: %s)", nome, type(erro).__name__, erro)
            resumo.falhas.append((nome, f"{type(erro).__name__}: {erro}"))
            continue
        if gravados is None:
            log.info("%s: sem mudança", nome)
            resumo.sem_mudanca.append(nome)
            continue
        log.info("%s: %d atos gravados", nome, gravados)
        resumo.carregadas.append(nome)
        resumo.atos += gravados
        if gravados == 0:
            resumo.sem_atos.append(nome)
    return resumo
