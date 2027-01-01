"""Leitura de número em português: valor e unidade, nunca só os dígitos."""

from __future__ import annotations

from decimal import Decimal

import pytest

from cautela.dominio.medida import Medida, medidas, sem_lastro
from cautela.dominio.texto import frases, palavras, radical, sem_acento


@pytest.mark.parametrize(
    ("texto", "valor", "unidade"),
    [
        ("a razão foi 0,94", "0.94", None),
        ("a razão foi 0.94", "0.94", None),
        ("são 4.118 processos", "4118", "processos"),
        ("são 4118 processos", "4118", "processos"),
        ("subiu 12,5%", "12.5", "%"),
        ("subiu 12,5 por cento", "12.5", "%"),
        ("moveu 1,45x", "1.45", "vezes"),
        ("rende 3 vezes mais", "3", "vezes"),
        ("rende três vezes mais", "3", "vezes"),
        ("rende o dobro", "2", "vezes"),
        ("caiu pela metade", "0.5", "vezes"),
        ("28,3 milhões de linhas", "28300000", None),
        ("dois mil fundos", "2000", "fundos"),
        ("1,5 ponto percentual", "1.5", "pontos"),
    ],
)
def test_le_valor_e_unidade(texto: str, valor: str, unidade: str | None) -> None:
    (medida,) = medidas(texto)
    assert medida.valor == Decimal(valor)
    assert medida.unidade == unidade


@pytest.mark.parametrize(
    "texto",
    ["os dois grupos", "nos dois casos", "um fundo", "sem número nenhum", "1. primeiro item"],
)
def test_jeito_de_falar_nao_e_medida(texto: str) -> None:
    assert medidas(texto) == []


def test_ordem_e_a_do_texto() -> None:
    achadas = medidas("o dobro em 955 dias, ou três por cento")
    assert [m.unidade for m in achadas] == ["vezes", "dias", "%"]


def test_mesmo_digito_com_outra_unidade_nao_tem_lastro() -> None:
    assert [m.escrito for m in sem_lastro("rendeu 1.100%", "foram 1.100 fundos")] == ["1.100%"]


def test_unidade_omitida_nao_contradiz() -> None:
    assert sem_lastro("entre 5,5 e 6,6%", "de 5,5% a 6,6%") == []


def test_ano_nao_tem_passe_livre() -> None:
    assert sem_lastro("em 2019 foi assim", "sem ano nenhum")
    assert sem_lastro("em 2019 foi assim", "coleta de 2019") == []


def test_separador_de_milhar_nao_muda_o_valor() -> None:
    assert sem_lastro("4118 processos", "4.118 processos") == []


def test_virgula_deslocada_e_outro_numero() -> None:
    assert sem_lastro("a razão foi 9,4", "a razão foi 0,94")


def test_combina_exige_o_mesmo_valor() -> None:
    assert not Medida("1", Decimal(1)).combina_com(Medida("2", Decimal(2)))


def test_acento_nao_muda_a_comparacao() -> None:
    assert sem_acento("Você não É") == "voce nao e"


def test_numero_com_ponto_nao_parte_a_frase() -> None:
    assert frases("São 4.118 processos. Fim.") == ["São 4.118 processos.", "Fim."]


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("ação", "ações"),
        ("provisão", "provisões"),
        ("fundo", "fundos"),
        ("judicial", "judiciais"),
        ("provisão", "provisionar"),
    ],
)
def test_singular_e_plural_tem_o_mesmo_radical(a: str, b: str) -> None:
    (x,), (y,) = palavras(a), palavras(b)
    assert radical(x) == radical(y)
