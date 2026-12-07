"""Teste de ponta a ponta com a edição real nº 3191 (05/12/2026, 4 páginas)."""

from pathlib import Path

import pytest

from radar.extracao import (
    Extracao,
    Leitor,
    eh_titulo_candidato,
    extrair,
    leitor_pdfplumber,
    leitor_pymupdf,
)

PDF = Path(__file__).parents[1] / "fixtures" / "pdf" / "diario-oficial-eletronico-05122026.pdf"


@pytest.fixture(
    scope="module",
    params=[leitor_pymupdf.ler_pdf, leitor_pdfplumber.ler_pdf],
    ids=["pymupdf", "pdfplumber"],
)
def extracao(request: pytest.FixtureRequest) -> Extracao:
    leitor: Leitor = request.param
    return extrair(PDF, leitor)


def _indice(textos: list[str], trecho: str) -> int:
    return next(i for i, t in enumerate(textos) if trecho in t)


def test_quatro_paginas_com_texto(extracao: Extracao) -> None:
    assert len(extracao.paginas) == 4
    assert all(len(p.linhas) > 50 for p in extracao.paginas)


def test_cabecalho_e_rodape_removidos(extracao: Extracao) -> None:
    textos = [linha.texto for linha in extracao.linhas]
    assert not any("DIÁRIO OFICIAL ELETRÔNICO | MONTES CLAROS" in t for t in textos)
    assert not any(
        t.startswith("Documento assinado digitalmente conforme MP") and "autenticidade" in t
        for t in textos
    )


def test_ordem_de_leitura_da_pagina_2(extracao: Extracao) -> None:
    textos = [linha.texto for linha in extracao.paginas[1].linhas]
    # coluna 1 → coluna 2 → caixa larga (colunas 3-4) → coluna 3 → coluna 4
    assert (
        _indice(textos, "EXTRATO DE TERMO ADITIVO")
        < _indice(textos, "Contrato: P0525/25-07")
        < _indice(textos, "atualizado do Contrato na quantia de R$ 64.680,00")
        < _indice(textos, "Tabela 02")
        < _indice(textos, "Decreto Municipal nº 4.539/2023")
        < _indice(textos, "CÂMARA MUNICIPAL DE MONTES CLAROS")
    )


def test_detecta_titulos_em_negrito_e_caixa_alta(extracao: Extracao) -> None:
    titulos = [linha.texto for linha in extracao.linhas if eh_titulo_candidato(linha)]
    assert "EXTRATO DE TERMO ADITIVO" in titulos
    assert "EXTRATO DE DECISÃO Nº 151/2026" in titulos


def test_numero_da_edicao_vem_do_cabecalho(extracao: Extracao) -> None:
    assert extracao.numero == 3191


def test_edicao_sem_paginas_ilegiveis(extracao: Extracao) -> None:
    assert extracao.paginas_ilegiveis == []
