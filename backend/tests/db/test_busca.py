"""Busca textual: acentos, frase, filtros, ranking e trecho."""

from __future__ import annotations

from datetime import date

import psycopg
import pytest

from radar.busca import MARCA_FIM, MARCA_INICIO, buscar, formatar

pytestmark = pytest.mark.banco

ATOS = [
    # (data, tipo, numero, orgao, titulo, texto)
    (
        "2026-11-10",
        "ratificacao",
        "1157",
        "Prefeitura Municipal",
        "Extrato de Ratificação nº. 1157/2026",
        "Torna pública a ratificação do processo nº 492/2026 – dispensa eletrônica "
        "de licitação para aquisição de materiais de construção.",
    ),
    (
        "2026-11-20",
        "portaria",
        "248",
        "Câmara Municipal",
        "PORTARIA Nº248/2026",
        "O Presidente da Câmara resolve: nomeação de assessor parlamentar.",
    ),
    (
        "2026-12-01",
        "termo",
        "60",
        "Prefeitura Municipal",
        "MARCO REGULATÓRIO DA SOCIEDADE CIVIL",
        "Torna público o Termo de Fomento nº 60/2026 celebrado com associação.",
    ),
    (
        "2026-12-02",
        "decisao",
        "132",
        "Prefeitura Municipal",
        "EXTRATO Nº 132/2026 – DECISÃO ADMINISTRATIVA",
        "Processo nº 273/2025. A licitação teve penalidade aplicada; a dispensa "
        "de garantia foi negada. Licitação, licitação, licitação.",
    ),
]


@pytest.fixture
def com_atos(banco: psycopg.Connection) -> psycopg.Connection:
    for i, (data, tipo, numero, orgao, titulo, texto) in enumerate(ATOS, start=1):
        edicao = banco.execute(
            "INSERT INTO edicoes (data, numero, url_pdf, hash_sha256, paginas) "
            "VALUES (%s, %s, %s, %s, 4) RETURNING id",
            (date.fromisoformat(data), 3170 + i, f"https://exemplo/{i}.pdf", str(i) * 64),
        ).fetchone()
        assert edicao is not None
        banco.execute(
            "INSERT INTO atos (edicao_id, ordem, tipo, numero, ano, orgao, titulo, texto, "
            "pagina_inicial) VALUES (%s, 1, %s, %s, 2026, %s, %s, %s, 2)",
            (edicao[0], tipo, numero, orgao, titulo, texto),
        )
    return banco


def _titulos(conexao: psycopg.Connection, termo: str, **filtros: object) -> list[str]:
    return [r.titulo for r in buscar(conexao, termo, **filtros).resultados]  # type: ignore[arg-type]


def test_busca_ignora_acento_e_usa_radical(com_atos: psycopg.Connection) -> None:
    assert _titulos(com_atos, "nomeacao") == ["PORTARIA Nº248/2026"]
    assert _titulos(com_atos, "ratificações") == ["Extrato de Ratificação nº. 1157/2026"]


def test_frase_exata_e_exclusao(com_atos: psycopg.Connection) -> None:
    # as duas têm "dispensa" e "licitação", só a ratificação tem a frase
    assert len(_titulos(com_atos, "dispensa licitação")) == 2
    assert _titulos(com_atos, '"dispensa eletrônica de licitação"') == [
        "Extrato de Ratificação nº. 1157/2026"
    ]
    assert _titulos(com_atos, "dispensa -garantia") == ["Extrato de Ratificação nº. 1157/2026"]


def test_filtros(com_atos: psycopg.Connection) -> None:
    assert _titulos(com_atos, "licitação", tipo="decisao") == [
        "EXTRATO Nº 132/2026 – DECISÃO ADMINISTRATIVA"
    ]
    assert _titulos(com_atos, "nomeação", orgao="camara") == ["PORTARIA Nº248/2026"]
    assert _titulos(com_atos, "nomeação", orgao="mctrans") == []
    assert _titulos(com_atos, "licitação", de=date(2026, 12, 1)) == [
        "EXTRATO Nº 132/2026 – DECISÃO ADMINISTRATIVA"
    ]
    assert _titulos(com_atos, "licitação", ate=date(2026, 11, 30)) == [
        "Extrato de Ratificação nº. 1157/2026"
    ]


def test_ranking_total_e_limite(com_atos: psycopg.Connection) -> None:
    busca = buscar(com_atos, "licitação", limite=1)
    assert busca.total == 2 and len(busca.resultados) == 1
    # "licitação" repetida quatro vezes pesa mais que uma menção só
    assert busca.resultados[0].titulo.startswith("EXTRATO Nº 132/2026")
    # palavra no título (peso A) vale mais que no corpo (peso B)
    assert _titulos(com_atos, "ratificação")[0].startswith("Extrato de Ratificação")


def test_trecho_marca_os_termos(com_atos: psycopg.Connection) -> None:
    (resultado,) = buscar(com_atos, "fomento").resultados
    assert f"{MARCA_INICIO}Fomento{MARCA_FIM}" in resultado.trecho
    assert (resultado.data, resultado.edicao, resultado.pagina) == (date(2026, 12, 1), 3173, 2)
    texto = formatar(buscar(com_atos, "fomento"), "fomento")
    assert texto.startswith('1 ato(s) encontrado(s) para "fomento"')
    assert "2026-12-01 · edição 3173 · p. 2 · termo 60/2026 · Prefeitura Municipal" in texto


def test_sem_resultado(com_atos: psycopg.Connection) -> None:
    busca = buscar(com_atos, "inexistentequalquer")
    assert busca.total == 0 and busca.resultados == []
    assert formatar(busca, "x") == 'nenhum ato encontrado para "x"'
    # só stopwords: a consulta fica vazia e não casa com nada (o PostgreSQL só avisa)
    assert buscar(com_atos, "de para com").resultados == []
