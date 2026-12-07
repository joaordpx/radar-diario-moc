from radar.extracao import numero_edicao, pagina_ilegivel
from radar.extracao.modelos import Linha, Pagina


def _pagina(*textos: tuple[float, str]) -> Pagina:
    return Pagina(1, 794, 1077, [Linha(1, 70, y, 700, y + 10, t) for y, t in textos])


def test_numero_da_edicao_mesmo_em_linha_separada() -> None:
    pagina = _pagina(
        (57, "Sábado, 28 de novembro de 2026 -- DIÁRIO OFICIAL"), (60, "ANO 14 - Nº 3186")
    )
    assert numero_edicao([pagina]) == 3186


def test_numero_fora_do_topo_e_ignorado() -> None:
    assert numero_edicao([_pagina((600, "ANO 14 - Nº 3186"))]) is None


def test_pagina_sem_texto_ou_embaralhada_e_ilegivel() -> None:
    assert pagina_ilegivel(_pagina())
    assert pagina_ilegivel(_pagina((300, "V]^]paVS tê2é¶ó†§ DEFERIDA")))
    assert not pagina_ilegivel(_pagina((300, "Extrato de contrato com a empresa")))
