"""Número certo com conclusão errada é o erro que ninguém percebe lendo rápido."""

from __future__ import annotations

import pytest

from cautela.adaptadores import retrato
from cautela.dominio.conclusao import ConclusaoDesconhecida, Estado, conferivel, ler_conclusao
from cautela.dominio.fato import Fato
from cautela.dominio.politica import Falha, auditar

from .conftest import fato

NAO_REPETE = fato(sentido="repete=não")
REPETE = fato("persistencia:renda-fixa", valor="razão de 3,82", sentido="repete=sim")
QUINTIL = fato("quintil:acoes", valor="10,1% e 13,7%", grupos="melhores=10,1%; piores=13,7%")
SUBIU = fato("inadimplencia:familias", valor="6,34%", sentido="tendência=alta")
INCERTO = fato("taxa:efeito", valor="p de 0,29", sentido="efeito=incerto")
ERRO = fato("projecao:erro", valor="0,33 e 0,47", grupos="previsão=0,33; repetir=0,47")


def conclusao_trocada(prosa: str, fatos: list[Fato]) -> bool:
    return ler_conclusao(prosa, fatos).estado is Estado.TROCADA


@pytest.mark.parametrize(
    ("base", "prosa"),
    [
        (NAO_REPETE, "O resultado se repete, com razão de 0,94."),
        (NAO_REPETE, "O passado não deixa de prever o futuro."),
        (REPETE, "Com 3,82, um ano é independente do outro."),
        (REPETE, "O bom resultado não costuma se repetir."),
        (SUBIU, "A inadimplência caiu para 6,34%."),
        (SUBIU, "A inadimplência não subiu."),
        (INCERTO, "Ficou provado que a taxa não tem efeito."),
        (INCERTO, "Taxa maior derruba o retorno."),
        (QUINTIL, "Os melhores renderam 13,7%."),
        (QUINTIL, "Foram 13,7% para o topo e 10,1% para o grupo de baixo."),
        (QUINTIL, "Os melhores renderam mais depois."),
        (QUINTIL, "Os piores não renderam mais depois."),
        (QUINTIL, "Os melhores superaram os piores."),
        (QUINTIL, "Melhores e piores tiveram o mesmo resultado."),
        (ERRO, "Repetir a taxa de hoje erra menos."),
        (ERRO, "A taxa de hoje venceu o modelo."),
    ],
)
def test_conclusao_contraria_e_barrada(base: Fato, prosa: str) -> None:
    assert conclusao_trocada(prosa, [base]), prosa


@pytest.mark.parametrize(
    ("base", "prosa"),
    [
        (NAO_REPETE, "O bom resultado não se repete."),
        (NAO_REPETE, "Parece que quem foi bem continua bem, mas não há persistência."),
        (NAO_REPETE, "Não fez ninguém repetir."),
        (REPETE, "O bom resultado se repete, e isso não garante que vá repetir de novo."),
        (SUBIU, "Ela não caiu: subiu."),
        (INCERTO, "Não dá para dizer se a taxa reduz o retorno."),
        (INCERTO, "A taxa foi comparada com o retorno."),
        (QUINTIL, "Os melhores renderam menos, 10,1%, contra 13,7% dos piores."),
        (QUINTIL, "Os melhores e os piores renderam 10,1% e 13,7%."),
        (QUINTIL, "Os melhores ficaram atrás dos piores, e não empataram."),
        (QUINTIL, "Rendeu menos do que se esperava."),
        (ERRO, "O modelo venceu a taxa de hoje, e errou menos."),
    ],
)
def test_conclusao_fiel_passa(base: Fato, prosa: str) -> None:
    assert not conclusao_trocada(prosa, [base]), prosa


def test_fato_sem_conclusao_nao_barra_nada() -> None:
    assert not conclusao_trocada("Subiu, caiu e empatou.", [fato()])
    assert not conclusao_trocada("Subiu.", [])


def test_frase_que_ninguem_reconhece_nao_vira_certa() -> None:
    vaga = "A razão foi 0,94, e cada um entende como quiser."
    assert ler_conclusao(vaga, [NAO_REPETE]).estado is Estado.NAO_RECONHECIDA
    assert auditar(vaga, [NAO_REPETE]).falha is Falha.CONCLUSAO_NAO_RECONHECIDA
    assert auditar(vaga, [fato()]).aprovada


def test_repetir_a_leitura_do_fato_e_fiel() -> None:
    leitura = "cada mercado conta uma história"
    base = fato(sentido="repete=não", leitura=leitura)
    assert ler_conclusao(f"Em resumo, {leitura}.", [base]).estado is Estado.FIEL
    assert ler_conclusao(f"Ele se repete, e {leitura}.", [base]).estado is Estado.TROCADA


def test_grupos_de_mesmo_numero_nao_tem_quem_ganhe() -> None:
    igual = fato("quintil:acoes", grupos="melhores=10,1%; piores=10,1%")
    assert not conclusao_trocada("Os melhores empataram com os piores em 10,1%.", [igual])


def test_cada_frase_e_conferida_contra_o_fato_de_que_fala() -> None:
    dois = [NAO_REPETE, REPETE]
    certa = "Em ações o resultado não se repete. Em renda fixa ele se repete, com 3,82."
    trocada = "Em ações o resultado se repete. Em renda fixa não se repete."
    assert not conclusao_trocada(certa, dois)
    assert conclusao_trocada(trocada, dois)


def test_frase_sobre_os_dois_fatos_aceita_os_dois_lados() -> None:
    prosa = "Em renda fixa repete, e em ações não repete."
    assert not conclusao_trocada(prosa, [NAO_REPETE, REPETE])


def test_frase_sem_assunto_vale_para_o_fato_principal() -> None:
    assert conclusao_trocada("O resultado se repete.", [NAO_REPETE, REPETE])
    assert not conclusao_trocada("O resultado se repete.", [REPETE, NAO_REPETE])


@pytest.mark.parametrize("troca", [{"sentido": "repete=talvez"}, {"sentido": "cor=azul"}])
def test_sentido_que_ninguem_confere_e_recusado(troca: dict[str, str]) -> None:
    with pytest.raises(ConclusaoDesconhecida):
        conferivel(fato(**troca))


def test_grupo_que_ninguem_confere_e_recusado() -> None:
    with pytest.raises(ConclusaoDesconhecida, match="altos, baixos"):
        conferivel(fato(grupos="altos=1; baixos=2"))


def test_todo_fato_do_acervo_reconhece_a_propria_conclusao() -> None:
    for f in retrato.ler().fatos:
        proprio = f"{f.valor[:1].upper()}{f.valor[1:]}. {f.leitura}."
        esperado = Estado.FIEL if conferivel(f) else Estado.SEM_CONCLUSAO
        assert ler_conclusao(proprio, [f]).estado is esperado, f.chave


def test_numero_e_conselho_sao_conferidos_antes() -> None:
    assert auditar("Compre: o resultado se repete.", [NAO_REPETE]).falha is Falha.CONSELHO
    assert auditar("Repete em 77%.", [NAO_REPETE]).falha is Falha.NUMERO_SEM_LASTRO
    veredicto = auditar("O resultado se repete.", [NAO_REPETE])
    assert veredicto.falha is Falha.CONCLUSAO_TROCADA
    assert veredicto.detalhe == "repete=sim (repete)"
