import pytest

from radar.extracao.qualidade import palavra_suspeita, taxa_suspeita


@pytest.mark.parametrize(
    "palavra",
    ["V]^]paVS", "tê2é¶ó†§", "qadtS", "+(cid:25)4(cid:25).,+(cid:2)(cid:1)", "UÜûîüì†"],
)
def test_palavras_mal_decodificadas_sao_suspeitas(palavra: str) -> None:
    assert palavra_suspeita(palavra)


@pytest.mark.parametrize(
    "palavra",
    [
        "DEFERIDA",
        "Contratação",
        "nº18.631.305/",
        "CNPJ/MF",
        "R$",
        "64.680,00,",
        "(doze)",
        "“Festival",
        "Nº",
        "2.200-2",
        "Lei",
    ],
)
def test_palavras_normais_nao_sao_suspeitas(palavra: str) -> None:
    assert not palavra_suspeita(palavra)


def test_taxa_ignora_numeros_e_conta_so_palavras_com_letras() -> None:
    assert taxa_suspeita("123 456 DEFERIDA V]^]paVS") == pytest.approx(0.5)
    assert taxa_suspeita("") == 0.0
