"""Ordem de leitura de uma página em colunas (XY-cut recursivo adaptado).

O problema: o PyMuPDF devolve as linhas na ordem em que foram escritas no PDF, que não é
necessariamente a ordem de leitura. Precisamos ler coluna 1 de cima a baixo, depois coluna 2
etc., respeitando caixas que ocupam mais de uma coluna (tabelas, avisos largos).

Algoritmo (para um conjunto de linhas, a "região"):

1. **Corte vertical.** Projeta todas as linhas no eixo x. Se houver uma faixa vertical sem
   nenhuma linha (largura ≥ ``VAO_MINIMO_X``), corta ali e resolve cada lado, da esquerda
   para a direita. É o caso comum: 4 colunas separadas por calhas (gutters).
2. **Calhas atravessadas.** Se não há corte limpo, alguma linha larga atravessa a calha.
   Procuramos *vales* na cobertura: faixas x cobertas por menos de ``FRACAO_VALE`` do pico
   de cobertura à esquerda e do pico à direita. Linhas que cruzam o centro de uma calha são
   "largas" (caixas de 2+ colunas).
3. **Faixas horizontais.** Percorremos as linhas de cima para baixo e agrupamos em sequências
   de largas e de estreitas. Grupos de largas são lidos linha a linha; grupos de estreitas
   voltam ao passo 1 (recursão), e então se dividem em colunas.
4. **Folha.** Sem calhas: uma coluna só. Ordena por y, juntando linhas na mesma altura
   (células de tabela) e ordenando essas por x.

Por que não só "ordenar por x da coluna e depois por y"? Porque quebra nas caixas largas, e
as colunas mudam de posição entre páginas pares e ímpares (margens espelhadas).

Limitação conhecida: se uma caixa larga ocupa só parte das colunas da região enquanto outra
coluna segue ao lado dela, as linhas laterais podem ser intercaladas. Medimos no Marco 0.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from radar.extracao.modelos import Linha

VAO_MINIMO_X = 5.0  # pt — calhas reais do diário têm ~12-15 pt
FRACAO_VALE = 0.5
TOLERANCIA_MESMA_LINHA = 2.0  # pt


@dataclass(frozen=True, slots=True)
class Intervalo:
    inicio: float
    fim: float

    @property
    def centro(self) -> float:
        return (self.inicio + self.fim) / 2


def _cobertura_x(linhas: Sequence[Linha]) -> tuple[int, list[int]]:
    """Histograma de 1 pt: quantas linhas cobrem cada x. Devolve (x inicial, contagens)."""
    inicio = int(min(linha.x0 for linha in linhas))
    fim = int(max(linha.x1 for linha in linhas)) + 1
    contagem = [0] * (fim - inicio + 1)
    for linha in linhas:
        for x in range(int(linha.x0) - inicio, int(linha.x1) - inicio + 1):
            contagem[x] += 1
    return inicio, contagem


def _intervalos(marcados: list[bool], inicio: int) -> list[Intervalo]:
    """Sequências de x marcados com largura >= VAO_MINIMO_X."""
    intervalos: list[Intervalo] = []
    abertura: int | None = None
    for i, marcado in enumerate([*marcados, False]):
        if marcado and abertura is None:
            abertura = i
        elif not marcado and abertura is not None:
            if i - abertura >= VAO_MINIMO_X:
                intervalos.append(Intervalo(inicio + abertura, inicio + i))
            abertura = None
    return intervalos


def _cortes_limpos(linhas: Sequence[Linha]) -> list[Intervalo]:
    """Faixas x sem nenhuma linha (a cobertura nas pontas é sempre > 0)."""
    inicio, contagem = _cobertura_x(linhas)
    return _intervalos([c == 0 for c in contagem], inicio)


def _calhas(linhas: Sequence[Linha]) -> list[Intervalo]:
    """Vales da cobertura: x com cobertura < FRACAO_VALE do pico à esquerda E à direita.

    Uma calha atravessada por uma caixa larga não fica vazia, mas fica bem mais "baixa"
    que as colunas dos dois lados. Nas pontas da região o próprio x é o pico de um dos
    lados, então um vale é sempre interno.
    """
    inicio, contagem = _cobertura_x(linhas)
    pico_esq: list[int] = []
    maximo = 0
    for c in contagem:
        maximo = max(maximo, c)
        pico_esq.append(maximo)
    pico_dir: list[int] = []
    maximo = 0
    for c in reversed(contagem):
        maximo = max(maximo, c)
        pico_dir.append(maximo)
    pico_dir.reverse()
    marcados = [
        c < FRACAO_VALE * min(e, d) for c, e, d in zip(contagem, pico_esq, pico_dir, strict=True)
    ]
    return _intervalos(marcados, inicio)


def _dividir_em(linhas: Sequence[Linha], cortes: list[Intervalo]) -> list[list[Linha]]:
    partes: list[list[Linha]] = [[] for _ in range(len(cortes) + 1)]
    for linha in linhas:
        centro_x = (linha.x0 + linha.x1) / 2
        indice = sum(1 for c in cortes if centro_x > c.centro)
        partes[indice].append(linha)
    return [p for p in partes if p]


def _ordem_simples(linhas: Sequence[Linha]) -> list[Linha]:
    """Uma coluna: de cima para baixo; linhas na mesma altura, da esquerda para a direita."""
    ordenadas = sorted(linhas, key=lambda linha: (linha.y0, linha.x0))
    resultado: list[Linha] = []
    fileira: list[Linha] = []
    for linha in ordenadas:
        if fileira and abs(linha.y0 - fileira[0].y0) > TOLERANCIA_MESMA_LINHA:
            resultado.extend(sorted(fileira, key=lambda item: item.x0))
            fileira = []
        fileira.append(linha)
    resultado.extend(sorted(fileira, key=lambda item: item.x0))
    return resultado


def ordenar_leitura(linhas: Sequence[Linha]) -> list[Linha]:
    if len(linhas) <= 1:
        return list(linhas)

    # 1. corte vertical limpo
    cortes = _cortes_limpos(linhas)
    if cortes:
        partes = _dividir_em(linhas, cortes)
        if len(partes) > 1:
            return [linha for parte in partes for linha in ordenar_leitura(parte)]

    # 2. calhas atravessadas por caixas largas (vales da cobertura)
    calhas = _calhas(linhas)
    if not calhas:
        return _ordem_simples(linhas)

    def larga(linha: Linha) -> bool:
        return any(linha.x0 < c.centro < linha.x1 for c in calhas)

    # 3. grupos alternados de largas/estreitas, de cima para baixo
    grupos: list[tuple[bool, list[Linha]]] = []
    for linha in sorted(linhas, key=lambda item: (item.centro_y, item.x0)):
        eh_larga = larga(linha)
        if grupos and grupos[-1][0] == eh_larga:
            grupos[-1][1].append(linha)
        else:
            grupos.append((eh_larga, [linha]))

    if len(grupos) == 1:
        # Nenhuma linha larga (as calhas são só ruído) ou só largas: divide pelas calhas,
        # se isso separar algo; senão, uma coluna só.
        partes = _dividir_em(linhas, calhas)
        if len(partes) > 1 and not grupos[0][0]:
            return [linha for parte in partes for linha in ordenar_leitura(parte)]
        return _ordem_simples(linhas)

    resultado: list[Linha] = []
    for eh_larga, grupo in grupos:
        resultado.extend(_ordem_simples(grupo) if eh_larga else ordenar_leitura(grupo))
    return resultado
