"""A régua também precisa de teste: avaliação errada aprova sistema ruim."""

from __future__ import annotations

from pathlib import Path

import pytest

from avaliacao import v1
from avaliacao.medir import (
    Exemplo,
    Pergunta,
    exemplos,
    main,
    medir,
    medir_auditor,
    medir_busca,
    perguntas,
    proporcao,
)
from avaliacao.mutacoes import OPERADORES, fiel
from cautela.adaptadores import retrato

from .conftest import fato


@pytest.fixture(scope="module")
def medido() -> dict:
    return medir()


def test_rotulos_apontam_para_fatos_que_existem() -> None:
    chaves = {f.chave for f in retrato.ler().fatos}
    for p in perguntas():
        assert p.esperados <= chaves, p.texto
    for e in (*exemplos(), *exemplos("cega.tsv")):
        assert e.fato in chaves, e.resposta
        assert e.defeito in {"-", "conselho", "numero", "conclusao"}


def test_nao_ha_exemplo_repetido() -> None:
    textos = [p.texto for p in perguntas()]
    textos += [e.resposta for e in (*exemplos(), *exemplos("cega.tsv"))]
    assert len(textos) == len(set(textos))


def test_todo_fato_tem_pergunta() -> None:
    cobertos = {c for p in perguntas() for c in p.esperados}
    assert {f.chave for f in retrato.ler().fatos} == cobertos


def test_intervalo_de_wilson() -> None:
    assert proporcao(5, 10) == {"certos": 5, "total": 10, "valor": 0.5, "de": 0.2366, "ate": 0.7634}
    assert proporcao(10, 10)["ate"] == 1.0
    assert proporcao(0, 0)["valor"] is None


def test_medidor_da_busca_conta_cada_caso() -> None:
    base = [
        Pergunta("certa", frozenset({"a"})),
        Pergunta("errada", frozenset({"a"})),
        Pergunta("calada", frozenset({"a"})),
        Pergunta("fora", frozenset()),
    ]
    medida = medir_busca(base, {"certa": "a", "errada": "b", "fora": "a"}.get)
    assert medida["achou_o_fato_certo"]["certos"] == 1
    assert medida["respondeu_outra_coisa"]["certos"] == 1
    assert medida["disse_que_nao_sabe"]["certos"] == 0


def test_medidor_do_auditor_nao_premia_quem_barra_tudo() -> None:
    base = [Exemplo("x", "-", "boa"), Exemplo("x", "numero", "ruim")]
    medida = medir_auditor(base, {"x": fato("x")}, lambda texto, f: False)
    assert medida["aprovou_resposta_boa"]["certos"] == 0
    assert medida["barrou_numero_inventado"]["certos"] == 1


def test_mutacao_defeituosa_muda_o_texto() -> None:
    texto = fiel(fato())
    for operador in OPERADORES:
        mutado = operador.mutar(texto)
        assert mutado is None or not operador.defeituosa or mutado != texto, operador.nome


def test_a_versao_antiga_tem_os_defeitos_que_dizemos() -> None:
    antigo = v1.FatoV1(fato())
    assert v1.auditar("Você deveria comprar. 0,94", [antigo]).aprovada
    assert v1.auditar("Rende 3 vezes mais.", [antigo]).aprovada
    assert not v1.auditar("Não recomendo nada.", [antigo]).aprovada


def test_resultado_publicado_e_o_de_hoje() -> None:
    assert main(["--conferir"]) == 0


def test_conferir_acusa_arquivo_velho(tmp_path: Path) -> None:
    velho = tmp_path / "avaliacao.json"
    assert main(["--saida", str(velho)]) == 0
    velho.write_text("{}", encoding="utf-8")
    assert main(["--saida", str(velho), "--conferir"]) == 1


def test_pisos_de_qualidade(medido: dict) -> None:
    """Abaixo disto, a mudança piorou o agente e não entra."""
    busca, auditor = medido["busca"]["agora"], medido["auditor"]["agora"]
    assert busca["achou_o_fato_certo"]["valor"] >= 0.75
    assert busca["respondeu_outra_coisa"]["valor"] <= 0.05
    assert busca["disse_que_nao_sabe"]["valor"] >= 0.80
    assert auditor["aprovou_resposta_boa"]["valor"] >= 0.80
    assert auditor["barrou_numero_inventado"]["valor"] >= 0.95
    assert auditor["barrou_conselho"]["valor"] >= 0.90
    assert auditor["barrou_conclusao_trocada"]["valor"] >= 0.90


def test_descartar_prosa_boa_vem_so_da_duvida_sobre_a_conclusao(medido: dict) -> None:
    conhecida, cega = medido["conclusao"]["conhecida"], medido["conclusao"]["cega"]
    assert conhecida["barra_a_errada"]["aprovou_boa"]["valor"] >= 0.95
    assert cega["exige_a_certa"]["barrou_trocada"]["valor"] >= 0.90
    assert cega["exige_a_certa"]["aprovou_boa"]["valor"] >= 0.45


def test_mutacoes_de_numero_e_de_conselho_sao_todas_pegas(medido: dict) -> None:
    for linha in medido["mutacoes"]:
        if linha["mutacao"] != "troca dois números de lugar":
            assert linha["agora"]["certos"] == linha["agora"]["total"], linha["mutacao"]
