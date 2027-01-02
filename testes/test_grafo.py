"""O caminho de cada resposta, com o modelo trocado por um roteiro."""

from __future__ import annotations

from typing import Any

import pytest

from cautela.adaptadores.redator import RedatorIndisponivel
from cautela.aplicacao.grafo import MAIOR_PERGUNTA, Agente, PerguntaInvalida
from cautela.dominio.fato import Fato
from cautela.dominio.politica import AVISO_DE_CONSELHO, SEM_FATO, Falha
from cautela.dominio.resposta import Origem, Resposta

from .conftest import RedatorFalso, fato

PERGUNTA = "o desempenho passado de fundo de ações prediz o futuro?"


class RastroDeTeste:
    def __init__(self) -> None:
        self.etapas: list[str] = []
        self.fim: list[Resposta | None] = []

    def abrir(self, pergunta: str) -> None:
        self.etapas.append("abrir")

    def etapa(self, nome: str, **dados: Any) -> None:
        self.etapas.append(nome)

    def fechar(self, resposta: Resposta | None) -> None:
        self.fim.append(resposta)


def test_sem_modelo_transcreve_o_fato(acervo: list[Fato]) -> None:
    resposta = Agente(acervo).responder(PERGUNTA)
    assert resposta.origem is Origem.TRANSCRICAO
    assert resposta.recusas == (), "sem modelo não há o que recusar"
    assert "0,94" in resposta.texto()


def test_prosa_fiel_sai_na_resposta(acervo: list[Fato]) -> None:
    redator = RedatorFalso("O passado não ajudou: a razão foi 0,94.")
    resposta = Agente(acervo, redator).responder(PERGUNTA)
    assert resposta.origem is Origem.MODELO
    assert resposta.texto().startswith("O passado não ajudou")
    assert resposta.recusas == ()


def test_sem_fato_o_modelo_nem_e_chamado(acervo: list[Fato]) -> None:
    redator = RedatorFalso("Petrobras vai subir.")
    resposta = Agente(acervo, redator).responder("quem vai ganhar a copa?")
    assert redator.chamadas == 0
    assert resposta.texto() == SEM_FATO


def test_numero_inventado_ganha_uma_segunda_chance(acervo: list[Fato]) -> None:
    redator = RedatorFalso("A razão foi 0,49.", "A razão foi 0,94.")
    resposta = Agente(acervo, redator).responder(PERGUNTA)
    assert redator.chamadas == 2
    assert resposta.origem is Origem.MODELO
    assert [v.falha for v in resposta.recusas] == [Falha.NUMERO_SEM_LASTRO]


def test_conclusao_trocada_ganha_uma_segunda_chance() -> None:
    base = [fato(sentido="repete=não")]
    redator = RedatorFalso("O passado se repete: 0,94.", "O passado não se repete: 0,94.")
    resposta = Agente(base, redator).responder(PERGUNTA)
    assert redator.chamadas == 2
    assert resposta.prosa == "O passado não se repete: 0,94."
    assert [v.falha for v in resposta.recusas] == [Falha.CONCLUSAO_TROCADA]


def test_modelo_teimoso_e_trocado_pelo_fato_e_nao_por_nao_sei(acervo: list[Fato]) -> None:
    # Na primeira versão a pessoa lia "não tenho número medido", e o número
    # existia.
    redator = RedatorFalso("Rendeu 12,5%.")
    resposta = Agente(acervo, redator).responder(PERGUNTA)
    assert redator.chamadas == 2
    assert resposta.origem is Origem.TRANSCRICAO
    assert "0,94" in resposta.texto()
    assert "12,5" not in resposta.texto()


def test_conselho_nao_ganha_segunda_chance(acervo: list[Fato]) -> None:
    redator = RedatorFalso("Compre ações.")
    resposta = Agente(acervo, redator).responder(PERGUNTA)
    assert redator.chamadas == 1
    assert "Compre" not in resposta.texto()


def test_provedor_fora_do_ar_nao_derruba(acervo: list[Fato]) -> None:
    redator = RedatorFalso(RedatorIndisponivel("Timeout"))
    resposta = Agente(acervo, redator).responder(PERGUNTA)
    assert resposta.origem is Origem.TRANSCRICAO
    assert resposta.recusas[0].falha is Falha.VAZIA


def test_pedido_de_conselho_recebe_o_aviso(acervo: list[Fato]) -> None:
    pergunta = "devo investir em fundo de ações pelo desempenho passado?"
    assert Agente(acervo).responder(pergunta).texto().startswith(AVISO_DE_CONSELHO)


@pytest.mark.parametrize("pergunta", ["", "   ", "x" * (MAIOR_PERGUNTA + 1)])
def test_pergunta_invalida(acervo: list[Fato], pergunta: str) -> None:
    with pytest.raises(PerguntaInvalida):
        Agente(acervo).responder(pergunta)


def test_cada_caminho_fica_no_rastro(acervo: list[Fato]) -> None:
    rastro = RastroDeTeste()
    Agente(acervo, RedatorFalso("Compre.")).responder(PERGUNTA, rastro)
    assert rastro.etapas == ["abrir", "buscar", "redigir", "auditar", "transcrever"]
    assert rastro.fim[0] is not None


def test_execucao_que_quebra_tambem_fecha_o_rastro(acervo: list[Fato]) -> None:
    rastro = RastroDeTeste()
    with pytest.raises(ZeroDivisionError):
        Agente(acervo, RedatorFalso(ZeroDivisionError())).responder(PERGUNTA, rastro)
    assert rastro.fim == [None]


def test_o_desenho_sai_do_grafo(acervo: list[Fato]) -> None:
    desenho = Agente(acervo).desenho()
    for no in ("buscar", "redigir", "auditar", "transcrever", "entregar"):
        assert no in desenho
