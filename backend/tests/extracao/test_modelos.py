import pytest

from radar.extracao.modelos import Linha


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("EXTRATO DE DECISÃO Nº 151/2026", True),
        ("PORTARIA Nª 3", True),
        ("Extrato de Contrato", False),
        ("Nº 12", False),  # menos de 3 letras
        ("2211-3031", False),
    ],
)
def test_caixa_alta(texto: str, esperado: bool) -> None:
    assert Linha(1, 0, 0, 1, 1, texto).caixa_alta is esperado
