"""Detecção de texto ilegível (fontes sem mapeamento para Unicode).

Algumas páginas do diário usam fontes embutidas sem tabela ToUnicode (ou com uma errada): o
PDF desenha os glifos certos, mas o texto extraído sai trocado. Exemplos reais (28/11/2026):

- PyMuPDF: ``V]^]paVS`` (= "DEFERIDA", substituição letra a letra), ``tê2é¶ó†§``;
- pdfplumber: ``(cid:25)4(cid:25)``.

Heurística por palavra (token separado por espaço), considerada "suspeita" se:
1. contém ``(cid:``;
2. mistura letras com símbolos que não aparecem dentro de palavras em português
   (ex.: ``]^¶†§``) — pontuação comum como ``.,;:/-()ºª°%$`` é permitida;
3. tem minúscula seguida de maiúscula (``qadtS``), raro em português fora de siglas
   compostas.

A taxa de uma página = palavras suspeitas / palavras com letras. O limiar é escolhido olhando a
distribuição real (ver docs/viabilidade.md), não chutado.
"""

from __future__ import annotations

import re

_PERMITIDOS_NA_PALAVRA = set(".,;:/-()ºª°%$'\"“”‘’!?&+*=<>_–—")
_MINUSCULA_MAIUSCULA = re.compile(r"[a-zà-ÿ][A-ZÀ-Þ]")
_SIMBOLOS_ESTRANHOS = set("]^¶†§•£¢¤¥¦¨©®¯±²³´µ·¸¹»¼½¾¿×÷~`|\\{}")


def palavra_suspeita(palavra: str) -> bool:
    if "(cid:" in palavra:
        return True
    letras = [c for c in palavra if c.isalpha()]
    if not letras:
        return False
    if any(c in _SIMBOLOS_ESTRANHOS for c in palavra):
        return True
    estranhos = [c for c in palavra if not c.isalnum() and c not in _PERMITIDOS_NA_PALAVRA]
    if estranhos:
        return True
    return bool(_MINUSCULA_MAIUSCULA.search(palavra))


def taxa_suspeita(texto: str) -> float:
    """Fração das palavras com letras que parecem texto mal decodificado."""
    palavras = [p for p in texto.split() if any(c.isalpha() for c in p)]
    if not palavras:
        return 0.0
    return sum(1 for p in palavras if palavra_suspeita(p)) / len(palavras)


def main() -> int:
    """Distribuição da taxa de palavras suspeitas por página em ``data/raw`` (PyMuPDF)."""
    from radar import config
    from radar.extracao import extrair

    faixas = [0.0, 0.01, 0.05, 0.10, 0.20, 0.50, 1.01]
    contagem = [0] * (len(faixas) - 1)
    acima: list[tuple[str, int, float]] = []
    total = 0
    for pdf in sorted((config.diretorio_dados() / "raw").rglob("*.pdf"), reverse=True):
        for pagina in extrair(pdf).paginas:
            texto = " ".join(linha.texto for linha in pagina.linhas)
            if not any(c.isalpha() for c in texto):
                continue
            taxa = taxa_suspeita(texto)
            total += 1
            for i in range(len(contagem)):
                if faixas[i] <= taxa < faixas[i + 1]:
                    contagem[i] += 1
            if taxa >= 0.05:
                acima.append((pdf.stem.rsplit("-", 1)[-1], pagina.numero, taxa))
    print(f"páginas com texto: {total}")
    for i, n in enumerate(contagem):
        print(f"  taxa em [{faixas[i]:.0%}, {min(faixas[i + 1], 1):.0%}): {n}")
    print("páginas com taxa >= 5%:")
    for data, numero, taxa in acima:
        print(f"  {data} pág. {numero}: {taxa:.1%}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
