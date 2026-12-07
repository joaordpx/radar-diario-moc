"""Testes do XY-cut com páginas sintéticas (coordenadas parecidas com as do diário)."""

from radar.extracao.colunas import ordenar_leitura
from radar.extracao.modelos import Linha

ALTURA_LINHA = 8.0


def coluna(prefixo: str, x0: float, x1: float, y_inicial: float, n: int) -> list[Linha]:
    return [
        Linha(
            1,
            x0,
            y_inicial + i * ALTURA_LINHA,
            x1,
            y_inicial + i * ALTURA_LINHA + 7,
            f"{prefixo}{i}",
        )
        for i in range(n)
    ]


def textos(linhas: list[Linha]) -> list[str]:
    return [linha.texto for linha in linhas]


# 4 colunas de ~155 pt com calhas de ~12 pt, como nas páginas ímpares do diário
C1, C2, C3, C4 = (71, 228), (240, 396), (411, 568), (580, 737)


def test_quatro_colunas_lidas_da_esquerda_para_a_direita() -> None:
    linhas = coluna("a", *C1, 100, 3) + coluna("b", *C2, 100, 3)
    linhas += coluna("c", *C3, 100, 3) + coluna("d", *C4, 100, 3)
    # ordem de entrada embaralhada de propósito
    ordem = ordenar_leitura(list(reversed(linhas)))
    assert textos(ordem) == ["a0", "a1", "a2", "b0", "b1", "b2", "c0", "c1", "c2", "d0", "d1", "d2"]


def test_caixa_larga_sobre_as_colunas_3_e_4() -> None:
    # Como a página 2 de 05/12/2026: tabela ocupando as colunas 3-4 no topo,
    # e as colunas 3 e 4 continuando por baixo dela.
    caixa = coluna("caixa", C3[0], C4[1], 100, 2)
    linhas = coluna("a", *C1, 100, 6) + coluna("b", *C2, 100, 6)
    linhas += caixa + coluna("c", *C3, 130, 3) + coluna("d", *C4, 130, 3)
    ordem = textos(ordenar_leitura(linhas))
    assert ordem == [
        *[f"a{i}" for i in range(6)],
        *[f"b{i}" for i in range(6)],
        "caixa0",
        "caixa1",
        "c0",
        "c1",
        "c2",
        "d0",
        "d1",
        "d2",
    ]


def test_titulo_largo_no_topo_e_depois_colunas() -> None:
    titulo = [Linha(1, 134, 80, 638, 92, "CADERNO 1")]
    linhas = titulo + coluna("a", *C1, 100, 3) + coluna("b", *C2, 100, 3)
    linhas += coluna("c", *C3, 100, 3) + coluna("d", *C4, 100, 3)
    ordem = textos(ordenar_leitura(linhas))
    assert ordem[0] == "CADERNO 1"
    assert ordem[1:4] == ["a0", "a1", "a2"]
    assert ordem[-1] == "d2"


def test_coluna_unica_com_celulas_na_mesma_altura() -> None:
    linhas = [
        Linha(1, 71, 100, 228, 107, "parágrafo"),
        Linha(1, 150, 110, 228, 117, "valor"),
        Linha(1, 71, 110.5, 140, 117, "item"),
        Linha(1, 71, 120, 228, 127, "fim"),
    ]
    assert textos(ordenar_leitura(linhas)) == ["parágrafo", "item", "valor", "fim"]


def test_entrada_vazia_e_unitaria() -> None:
    assert ordenar_leitura([]) == []
    unica = [Linha(1, 0, 0, 10, 10, "x")]
    assert ordenar_leitura(unica) == unica
