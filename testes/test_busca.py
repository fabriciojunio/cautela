"""Achar o fato certo e, mais importante, saber que não achou."""

from __future__ import annotations

import pytest

from cautela.dominio.busca import Busca, termos
from cautela.dominio.fato import Fato


def _primeiro(acervo: list[Fato], pergunta: str) -> str | None:
    achados = Busca(acervo).procurar(pergunta)
    return achados[0].fato.chave if achados else None


@pytest.mark.parametrize(
    "pergunta",
    [
        "o desempenho passado de fundos de ações prediz o futuro?",
        "O DESEMPENHO PASSADO DE FUNDOS DE ACOES PREDIZ O FUTURO",
        "rentabilidade anterior de fundo de ação diz algo do futuro?",
    ],
)
def test_acento_caixa_e_sinonimo_nao_atrapalham(acervo: list[Fato], pergunta: str) -> None:
    assert _primeiro(acervo, pergunta) == "persistencia:acoes"


@pytest.mark.parametrize("pergunta", ["quem ganha a copa?", "???", "o que é isso?", "123"])
def test_nao_acha_o_que_nao_tem(acervo: list[Fato], pergunta: str) -> None:
    assert _primeiro(acervo, pergunta) is None


def test_uma_palavra_em_comum_nao_basta(acervo: list[Fato]) -> None:
    assert _primeiro(acervo, "qual valor do aluguel em Bauru com garagem?") is None


def test_acervo_vazio() -> None:
    assert Busca([]).procurar("qualquer coisa") == []


def test_corte_zero_aceita_o_mais_parecido(acervo: list[Fato]) -> None:
    pergunta = "qual valor do aluguel em Bauru com garagem?"
    assert Busca(acervo).procurar(pergunta, cobertura_minima=0)


def test_ordem_e_estavel(acervo: list[Fato]) -> None:
    pergunta = "provisão de crédito e desempenho de fundos"
    a = [x.fato.chave for x in Busca(acervo).procurar(pergunta, cobertura_minima=0)]
    b = [x.fato.chave for x in Busca(acervo[::-1]).procurar(pergunta, cobertura_minima=0)]
    assert a == b


def test_palavra_vazia_e_numero_nao_contam() -> None:
    assert termos("qual é o de 2026?") == []
