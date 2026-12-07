"""Exportação dos CSVs do painel a partir das consultas de sql/."""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

import psycopg
import pytest

from radar.exportacao import PASTA_SQL, exportar

pytestmark = pytest.mark.banco

ATOS = [
    # (data, ordem, tipo, orgao, texto)
    ("2026-11-10", 1, "decreto", "Prefeitura Municipal", "Nomeação de servidora para o cargo."),
    ("2026-11-10", 2, "portaria", "Câmara Municipal", "Nomeação de assessor parlamentar."),
    ("2026-12-02", 1, "decreto", "Prefeitura Municipal", "Exoneração de servidor, a pedido."),
]


@pytest.fixture
def com_atos(banco: psycopg.Connection) -> psycopg.Connection:
    edicoes: dict[str, int] = {}
    for data, ordem, tipo, orgao, texto in ATOS:
        if data not in edicoes:
            linha = banco.execute(
                "INSERT INTO edicoes (data, numero, url_pdf, hash_sha256, paginas, "
                "paginas_ilegiveis) VALUES (%s, %s, %s, %s, 8, 1) RETURNING id",
                (date.fromisoformat(data), 3170 + len(edicoes), f"u{data}", data[-1] * 64),
            ).fetchone()
            assert linha is not None
            edicoes[data] = linha[0]
        banco.execute(
            "INSERT INTO atos (edicao_id, ordem, tipo, numero, ano, orgao, titulo, texto, "
            "pagina_inicial) VALUES (%s, %s, %s, '7', 2026, %s, 'TÍTULO', %s, 1)",
            (edicoes[data], ordem, tipo, orgao, texto),
        )
    return banco


def _ler(caminho: Path) -> list[dict[str, str]]:
    with caminho.open(encoding="utf-8", newline="") as arquivo:
        return list(csv.DictReader(arquivo))


def test_cada_consulta_vira_um_csv(com_atos: psycopg.Connection, tmp_path: Path) -> None:
    feitos = exportar(com_atos, tmp_path)
    assert sorted(f.nome for f in feitos) == sorted(p.stem for p in PASTA_SQL.glob("*.sql"))
    for item in feitos:
        cabecalho = item.caminho.read_text(encoding="utf-8").splitlines()[0]
        assert "texto" not in cabecalho.split(",") and "titulo" not in cabecalho.split(",")
        assert not item.caminho.read_bytes().startswith(b"\xef\xbb\xbf")  # sem BOM
        assert b"\r\n" not in item.caminho.read_bytes()


def test_conteudo(com_atos: psycopg.Connection, tmp_path: Path) -> None:
    exportar(com_atos, tmp_path)
    assert _ler(tmp_path / "atos_por_mes_tipo.csv") == [
        {"mes": "2026-11-01", "tipo": "decreto", "atos": "1"},
        {"mes": "2026-11-01", "tipo": "portaria", "atos": "1"},
        {"mes": "2026-12-01", "tipo": "decreto", "atos": "1"},
    ]
    assert _ler(tmp_path / "atos_por_orgao_ano.csv") == [
        {"ano": "2026", "orgao": "Prefeitura Municipal", "atos": "2"},
        {"ano": "2026", "orgao": "Câmara Municipal", "atos": "1"},
    ]
    edicoes = _ler(tmp_path / "edicoes.csv")
    assert edicoes[0] == {
        "data": "2026-11-10",
        "edicao": "3170",
        "extra": "false",
        "paginas": "8",
        "paginas_ilegiveis": "1",
        "atos": "2",
    }
    atos = _ler(tmp_path / "atos.csv")
    assert [(a["data"], a["ordem"], a["tipo"]) for a in atos] == [
        ("2026-11-10", "1", "decreto"),
        ("2026-11-10", "2", "portaria"),
        ("2026-12-02", "1", "decreto"),
    ]


def test_termos_sem_stopwords(com_atos: psycopg.Connection, tmp_path: Path) -> None:
    exportar(com_atos, tmp_path)
    termos = _ler(tmp_path / "termos_por_mes.csv")
    novembro = [t for t in termos if t["mes"] == "2026-11-01"]
    assert novembro[0] == {
        "mes": "2026-11-01",
        "posicao": "1",
        "termo": "nomeação",
        "ocorrencias": "2",
        "atos": "2",
    }
    palavras = {t["termo"] for t in termos}
    assert not palavras & {"de", "para", "o", "a"}  # stopwords
    assert "exoneração" in palavras


def test_estavel_e_amostra(com_atos: psycopg.Connection, tmp_path: Path) -> None:
    exportar(com_atos, tmp_path / "a", amostra=2)
    exportar(com_atos, tmp_path / "b")
    for nome in ("atos", "termos_por_mes", "edicoes"):
        assert (tmp_path / "a" / f"{nome}.csv").read_bytes() == (
            tmp_path / "b" / f"{nome}.csv"
        ).read_bytes()
    amostra = (tmp_path / "a" / "amostra" / "atos.csv").read_text(encoding="utf-8")
    assert len(amostra.splitlines()) == 3  # cabeçalho + 2
