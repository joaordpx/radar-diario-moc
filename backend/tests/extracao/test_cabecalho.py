from radar.extracao.cabecalho import normalizar, remover_cabecalhos
from radar.extracao.modelos import Linha, Pagina

CABECALHO = "Sábado, 05 de dezembro de 2026 -- DIÁRIO OFICIAL ELETRÔNICO | MONTES CLAROS-MG"


def _pagina(numero: int, *linhas: tuple[float, str]) -> Pagina:
    return Pagina(
        numero,
        794,
        1077,
        [Linha(numero, 70, y, 700, y + 10, texto) for y, texto in linhas],
    )


def test_normalizar_troca_numeros_e_espacos() -> None:
    assert normalizar("Nº  3191 - ANO 14") == normalizar("Nº 3192 - ANO 14")


def test_remove_cabecalho_rodape_e_numero_de_pagina_mas_mantem_corpo() -> None:
    rodape = "Documento assinado digitalmente conforme MP n° 2.200-2"
    paginas = [
        _pagina(
            n,
            (55, str(n)),
            (57, CABECALHO),
            (90 + 40 * n, "PREFEITURA MUNICIPAL DE"),
            (500, f"corpo {n}"),
            (1028, rodape),
        )
        for n in (1, 2, 3)
    ]
    limpas, removidas = remover_cabecalhos(paginas)

    assert removidas == 9  # número + cabeçalho + rodapé, em 3 páginas
    for pagina in limpas:
        assert [linha.texto for linha in pagina.linhas] == [
            "PREFEITURA MUNICIPAL DE",
            f"corpo {pagina.numero}",
        ]


def test_texto_repetido_em_alturas_diferentes_nao_e_cabecalho() -> None:
    paginas = [_pagina(n, (60 + 30 * n, "EXTRATO DE CONTRATO")) for n in (1, 2, 3)]
    _, removidas = remover_cabecalhos(paginas)
    assert removidas == 0


def test_edicao_de_uma_pagina_usa_padrao_conhecido() -> None:
    limpas, removidas = remover_cabecalhos([_pagina(1, (57, CABECALHO), (300, "texto"))])
    assert removidas == 1
    assert [linha.texto for linha in limpas[0].linhas] == ["texto"]
