"""Carga no banco: idempotência, regravação e falhas isoladas."""

from __future__ import annotations

import json
from pathlib import Path

import psycopg
import pytest

from radar.carga import carregar

pytestmark = pytest.mark.banco

EDICAO = """\
=== página 1 ===
## PREFEITURA MUNICIPAL DE
## MONTES CLAROS – MG
## EXTRATO DE CONTRATO
## EXTRATO 1146/2026
Processo nº 300/2026 – Pregão Eletrônico nº 100/2026. Objeto: aquisição de
gêneros alimentícios. Contratada: Empresa Exemplo LTDA. Valor: R$ 1.000,00.
Montes Claros/MG, 03 de dezembro de 2026.
## CÂMARA MUNICIPAL DE MONTES CLAROS
## PORTARIA Nº248/2026
O Presidente da Câmara Municipal resolve nomear Fulano de Tal para o cargo de
assessor parlamentar.
"""


def _preparar(pasta: Path, nome: str, texto: str, numero: int, sha: str) -> dict[str, object]:
    (pasta / "extraido").mkdir(exist_ok=True)
    txt = pasta / "extraido" / f"{nome}.txt"
    txt.write_text(texto, encoding="utf-8")
    meta = {"arquivo_pdf": f"2026/{nome}.pdf", "numero": numero, "paginas": 1}
    txt.with_suffix(".json").write_text(
        json.dumps({**meta, "paginas_ilegiveis": [], "linhas_removidas": 0}), encoding="utf-8"
    )
    return {
        "data": "2026-12-04",
        "extra": False,
        "url_edicao": f"https://exemplo/{nome}",
        "url_pdf": f"https://exemplo/{nome}.pdf",
        "arquivo": f"2026/{nome}.pdf",
        "sha256": sha * 64,
        "bytes": 1,
        "baixado_em": "2026-12-07T01:27:51+00:00",
    }


def _manifesto(pasta: Path, registros: list[dict[str, object]]) -> Path:
    caminho = pasta / "manifesto.jsonl"
    caminho.write_text("".join(json.dumps(r) + "\n" for r in registros), encoding="utf-8")
    return caminho


def test_carga_grava_edicao_e_atos(banco: psycopg.Connection, tmp_path: Path) -> None:
    manifesto = _manifesto(tmp_path, [_preparar(tmp_path, "ed1", EDICAO, 3190, "a")])
    resumo = carregar(banco, tmp_path / "extraido", manifesto)
    assert resumo.carregadas == ["ed1"] and resumo.atos == 2 and not resumo.falhas

    edicao = banco.execute(
        "SELECT data::text, numero, paginas, paginas_ilegiveis, coletada_em IS NOT NULL "
        "FROM edicoes"
    ).fetchone()
    assert edicao == ("2026-12-04", 3190, 1, 0, True)
    atos = banco.execute(
        "SELECT ordem, tipo, numero, ano, orgao, pagina_inicial FROM atos ORDER BY ordem"
    ).fetchall()
    assert atos == [
        (1, "contrato", "1146", 2026, "Prefeitura Municipal", 1),
        (2, "portaria", "248", 2026, "Câmara Municipal", 1),
    ]
    # o tsvector gerado pela coluna permite buscar sem acento
    achados = banco.execute(
        "SELECT ordem FROM atos WHERE texto_tsv @@ websearch_to_tsquery('pt_sem_acento', %s)",
        ("generos alimenticios",),
    ).fetchall()
    assert achados == [(1,)]


def test_segunda_carga_nao_muda_nada(banco: psycopg.Connection, tmp_path: Path) -> None:
    manifesto = _manifesto(tmp_path, [_preparar(tmp_path, "ed1", EDICAO, 3190, "a")])
    carregar(banco, tmp_path / "extraido", manifesto)
    ids = banco.execute("SELECT id FROM atos ORDER BY id").fetchall()

    resumo = carregar(banco, tmp_path / "extraido", manifesto)
    assert resumo.carregadas == [] and resumo.sem_mudanca == ["ed1"] and resumo.atos == 0
    assert banco.execute("SELECT id FROM atos ORDER BY id").fetchall() == ids
    assert banco.execute("SELECT count(*) FROM edicoes").fetchone() == (1,)


def test_texto_mudou_regrava_os_atos(banco: psycopg.Connection, tmp_path: Path) -> None:
    manifesto = _manifesto(tmp_path, [_preparar(tmp_path, "ed1", EDICAO, 3190, "a")])
    carregar(banco, tmp_path / "extraido", manifesto)

    sem_portaria = EDICAO.split("## CÂMARA")[0]
    _preparar(tmp_path, "ed1", sem_portaria, 3190, "a")
    resumo = carregar(banco, tmp_path / "extraido", manifesto)
    assert resumo.carregadas == ["ed1"] and resumo.atos == 1
    assert banco.execute("SELECT count(*) FROM atos").fetchone() == (1,)
    assert banco.execute("SELECT count(*) FROM edicoes").fetchone() == (1,)


def test_edicao_com_problema_nao_derruba_as_outras(
    banco: psycopg.Connection, tmp_path: Path
) -> None:
    boa = _preparar(tmp_path, "ed1", EDICAO, 3190, "a")
    _preparar(tmp_path, "ed2", EDICAO, 3191, "b")  # fica fora do manifesto
    _preparar(tmp_path, "ed3", EDICAO, 3192, "c")
    (tmp_path / "extraido" / "ed3.json").write_text("{quebrado", encoding="utf-8")
    manifesto = _manifesto(tmp_path, [boa])

    resumo = carregar(banco, tmp_path / "extraido", manifesto)
    assert resumo.carregadas == ["ed1"]
    assert [nome for nome, _ in resumo.falhas] == ["ed2", "ed3"]
    assert "manifesto" in resumo.falhas[0][1]
    assert banco.execute("SELECT count(*) FROM edicoes").fetchone() == (1,)


def test_edicao_sem_atos_entra_com_aviso(banco: psycopg.Connection, tmp_path: Path) -> None:
    registro = _preparar(tmp_path, "ed1", "=== página 1 ===\ntexto corrido\n", 3190, "a")
    resumo = carregar(banco, tmp_path / "extraido", _manifesto(tmp_path, [registro]))
    assert resumo.carregadas == ["ed1"] and resumo.sem_atos == ["ed1"]
    assert banco.execute("SELECT count(*) FROM atos").fetchone() == (0,)
