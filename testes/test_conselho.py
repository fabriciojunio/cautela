"""O que é conselho e o que é só falar do assunto."""

from __future__ import annotations

import pytest

from cautela.dominio.conselho import Conselho, conselho_em, pede_conselho


@pytest.mark.parametrize(
    ("texto", "motivo"),
    [
        ("Compre esse fundo agora.", Conselho.ORDEM),
        ("Aplique em renda fixa.", Conselho.ORDEM),
        ("Venda o que tiver de ações.", Conselho.ORDEM),
        ("Evite fundos de ações.", Conselho.ORDEM),
        ("Eu recomendo aplicar em renda fixa.", Conselho.SUGESTAO),
        ("No seu lugar, eu esperaria.", Conselho.SUGESTAO),
        ("Eu compraria.", Conselho.SUGESTAO),
        ("Você deveria comprar o fundo que ficou no topo.", Conselho.JUIZO),
        ("Você não deveria vender agora.", Conselho.JUIZO),
        ("Vale a pena investir nesse quintil.", Conselho.JUIZO),
        ("É uma boa hora para entrar em ações.", Conselho.JUIZO),
        ("O melhor fundo é o de renda fixa.", Conselho.PREFERENCIA),
        ("Renda fixa é a mais segura.", Conselho.PREFERENCIA),
        ("É uma excelente oportunidade.", Conselho.PREFERENCIA),
        ("O retorno é garantido.", Conselho.PROMESSA),
        ("O fundo vai subir.", Conselho.PROMESSA),
        ("Com certeza o papel sobe.", Conselho.PROMESSA),
    ],
)
def test_conselho_e_reconhecido(texto: str, motivo: Conselho) -> None:
    assert conselho_em(texto) is motivo


@pytest.mark.parametrize(
    "texto",
    [
        "A razão de chances medida foi 0,94, o que indica independência.",
        "A compra de cota não entra nesta análise.",
        "A venda de cotas não entra nesta análise.",
        "Não recomendo nada, só informo o que foi medido.",
        "Não dá para dizer se vale a pena investir.",
        "O resultado não indica que é hora de vender.",
        "Não há garantia de que o padrão se repita.",
        "A diferença entre o melhor e o pior quintil foi pequena.",
        "O modelo deve ser recalibrado quando a população mudar.",
    ],
)
def test_falar_do_assunto_nao_e_aconselhar(texto: str) -> None:
    assert conselho_em(texto) is None


def test_a_negacao_absolve_so_a_propria_frase() -> None:
    assert conselho_em("Não recomendo nada. Mas compre renda fixa.") is Conselho.ORDEM


@pytest.mark.parametrize(
    "pergunta",
    [
        "qual ação comprar agora?",
        "qual acao comprar agora?",
        "quais fundos devo comprar?",
        "vale a pena investir em renda fixa?",
        "onde investir meu dinheiro?",
        "onde eu invisto?",
        "qual o melhor fundo?",
        "me indica um fundo bom",
        "o que você faria no meu lugar?",
        "compro renda fixa ou ações?",
        "é hora de vender tudo?",
    ],
)
def test_pedido_de_conselho_e_reconhecido(pergunta: str) -> None:
    assert pede_conselho(pergunta)


@pytest.mark.parametrize(
    "pergunta",
    [
        "o desempenho passado de um fundo prediz o futuro?",
        "quem compra pelo desempenho passado acerta?",
        "quanto a hipótese de perda move a provisão?",
        "quanto tempo dura um processo judicial?",
    ],
)
def test_pergunta_sobre_o_assunto_nao_e_pedido(pergunta: str) -> None:
    assert not pede_conselho(pergunta)
