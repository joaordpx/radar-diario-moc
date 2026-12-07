from typing import Any

from radar.extracao.leitor_pdfplumber import agrupar_em_linhas


def _palavra(
    texto: str, x0: float, x1: float, top: float, fonte: str = "AB+Arial"
) -> dict[str, Any]:
    return {
        "text": texto,
        "x0": x0,
        "x1": x1,
        "top": top,
        "bottom": top + 7,
        "fontname": fonte,
        "size": 7.0,
    }


def test_nao_junta_palavras_de_colunas_diferentes_na_mesma_altura() -> None:
    palavras = [
        _palavra("EXTRATO", 104, 130, 124.0, "AB+Arial,Bold"),
        _palavra("264/2026", 131.5, 164, 124.2, "AB+Arial,Bold"),
        _palavra("momento", 397, 425, 124.1),  # coluna 3: depois de uma calha larga
        _palavra("oportuno,", 427, 455, 124.0),
    ]
    linhas = agrupar_em_linhas(2, palavras)
    assert [linha.texto for linha in linhas] == ["EXTRATO 264/2026", "momento oportuno,"]
    assert [linha.negrito for linha in linhas] == [True, False]


def test_fileiras_diferentes_viram_linhas_diferentes() -> None:
    linhas = agrupar_em_linhas(1, [_palavra("b", 10, 20, 108), _palavra("a", 10, 20, 100)])
    assert [linha.texto for linha in linhas] == ["a", "b"]
