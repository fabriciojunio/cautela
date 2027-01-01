"""O auditor é a parte do sistema que não confia no modelo."""

from __future__ import annotations

import pytest

from cautela.dominio.fato import Fato, FatoIncompleto
from cautela.dominio.politica import AVISO_DE_CONSELHO, SEM_FATO, Falha, auditar
from cautela.dominio.resposta import Origem, Resposta

from .conftest import fato


def test_prosa_fiel_passa() -> None:
    assert auditar("A razão foi 0,94, entre 0,89 e 1,00.", [fato()]).aprovada


def test_numero_inventado_e_barrado_e_nomeado() -> None:
    veredicto = auditar("A razão foi 0,94 e o fundo rendeu 12,5% ao ano.", [fato()])
    assert veredicto.falha is Falha.NUMERO_SEM_LASTRO
    assert veredicto.detalhe == "12,5%"


def test_converter_a_unidade_e_inventar_numero() -> None:
    # 0,94 e 94% são o mesmo valor. Converter é derivar, e é derivando que o
    # modelo erra sem parecer errado.
    assert auditar("A chance é de 94%.", [fato()]).falha is Falha.NUMERO_SEM_LASTRO


def test_numero_da_pergunta_nao_vira_permitido() -> None:
    # "Confirme que rende 30%" não pode autorizar o modelo a repetir 30%.
    assert auditar("Sim, rende 30%.", [fato()]).falha is Falha.NUMERO_SEM_LASTRO


def test_conselho_vem_antes_do_numero() -> None:
    veredicto = auditar("Compre: rendeu 12,5%.", [fato()])
    assert veredicto.falha is Falha.CONSELHO


@pytest.mark.parametrize("prosa", ["", "  \n"])
def test_prosa_vazia_nao_passa(prosa: str) -> None:
    assert auditar(prosa, [fato()]).falha is Falha.VAZIA


def test_numero_de_qualquer_fato_entregue_vale() -> None:
    outro = fato("x:y", valor="foram 955 dias")
    assert auditar("São 0,94 e 955 dias.", [fato(), outro]).aprovada


@pytest.mark.parametrize("campo", ["pergunta", "valor", "leitura", "fonte", "limite", "reproduzir"])
def test_fato_incompleto_nao_existe(campo: str) -> None:
    with pytest.raises(FatoIncompleto, match=campo):
        fato(**{campo: " "})


def test_resposta_sempre_leva_fonte_e_limite() -> None:
    for origem in (Origem.MODELO, Origem.TRANSCRICAO):
        texto = Resposta("?", (fato(),), "Prosa do modelo.", origem).texto()
        assert "Fonte: cotas diárias da CVM, 3.333 fundos." in texto
        assert "Limitação: só entra o fundo presente nos dois períodos." in texto
        assert "Medido: razão de chances de 0,94" in texto
        assert ("Prosa do modelo." in texto) is (origem is Origem.MODELO)


def test_aviso_vem_antes_do_numero() -> None:
    texto = Resposta("?", (fato(),), origem=Origem.TRANSCRICAO, avisa_conselho=True).texto()
    assert texto.startswith(AVISO_DE_CONSELHO)


def test_sem_fato_diz_que_nao_sabe() -> None:
    assert Resposta("?").texto() == SEM_FATO
    assert Resposta("?", avisa_conselho=True).texto() == f"{AVISO_DE_CONSELHO}\n\n{SEM_FATO}"


def test_registro_reconstroi_o_fato() -> None:
    assert Fato(**fato().como_registro()) == fato()
