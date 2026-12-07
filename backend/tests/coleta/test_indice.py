from datetime import date
from pathlib import Path

import pytest

from radar.coleta.indice import EdicaoIndice, interpretar_texto, ler_indice


@pytest.fixture
def edicoes(fixtures: Path) -> list[EdicaoIndice]:
    html = (fixtures / "coleta" / "indice_trecho.html").read_text(encoding="utf-8")
    return ler_indice(html)


def test_ignora_links_que_nao_sao_edicoes_e_repetidos(edicoes: list[EdicaoIndice]) -> None:
    assert len(edicoes) == 8
    assert all("anexo" not in e.url for e in edicoes)


def test_ordena_da_mais_recente_para_a_mais_antiga(edicoes: list[EdicaoIndice]) -> None:
    datas = [e.data for e in edicoes]
    assert datas == sorted(datas, reverse=True)
    assert edicoes[0].data == date(2026, 12, 5)


def test_data_vem_do_texto_e_nao_da_url(edicoes: list[EdicaoIndice]) -> None:
    # URL diz 16/11/2023, texto diz 16/10/2024: vale o texto.
    e = next(e for e in edicoes if e.url.endswith("-16112023"))
    assert e.data == date(2024, 10, 16)


def test_detecta_edicao_extra_mesmo_com_url_sem_sufixo(edicoes: list[EdicaoIndice]) -> None:
    e = next(e for e in edicoes if e.url.endswith("-03072026"))
    assert e.extra is True
    assert e.data == date(2026, 7, 2)


def test_aceita_formato_antigo_com_ano_de_dois_digitos(edicoes: list[EdicaoIndice]) -> None:
    e = next(e for e in edicoes if "edicaoextra" in e.url)
    assert e.data == date(2022, 10, 25)
    assert e.extra is True


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("Diário Oficial Eletrônico 05/12/2026", (date(2026, 12, 5), False)),
        ("Diário Oficial Eletrônico 22/12/2025  - EDIÇÃO EXTRA", (date(2025, 12, 22), True)),
        ("Diário Oficial Eletrônico 31/02/2026", None),  # data impossível
        ("ANEXO I - Lei 5.400-2021", None),
        ("Diário Oficial", None),
    ],
)
def test_interpretar_texto(texto: str, esperado: tuple[date, bool] | None) -> None:
    assert interpretar_texto(texto) == esperado
