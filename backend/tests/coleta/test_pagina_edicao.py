from pathlib import Path

from radar.coleta.pagina_edicao import extrair_url_pdf


def test_extrai_url_do_pdf_do_script_de_redirecionamento(fixtures: Path) -> None:
    html = (fixtures / "coleta" / "edicao_05122026.html").read_text(encoding="utf-8")
    assert extrair_url_pdf(html) == (
        "https://admin.montesclaros.mg.gov.br/upload/diario-oficial/files/edicoes/"
        "2026/dez-26/DiarioOficialEletronico05-12-26.pdf"
    )


def test_pagina_sem_pdf_devolve_none() -> None:
    assert extrair_url_pdf("<html><a href='/x.html'>x</a></html>") is None
