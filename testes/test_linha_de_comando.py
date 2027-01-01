from __future__ import annotations

import json
from pathlib import Path

import pytest

from cautela.adaptadores import artefatos, rastro, redator, retrato
from cautela.adaptadores.retrato import Retrato
from cautela.interface.linha_de_comando import ERRO_DE_USO, main

from .conftest import fato


@pytest.fixture(autouse=True)
def sem_ambiente(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(redator, "do_ambiente", lambda: None)
    monkeypatch.setattr(rastro, "do_ambiente", rastro.RastroNulo)


def test_pergunta(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["quanto", "tempo", "dura", "um", "processo", "judicial?"]) == 0
    saida = capsys.readouterr().out
    assert "955 dias" in saida
    assert "Limitação:" in saida


def test_saida_em_json(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--json", "quanto tempo dura um processo judicial?"]) == 0
    lida = json.loads(capsys.readouterr().out)
    assert lida["sabe"] is True
    assert lida["fato"]["chave"] == "judicial:duracao"


def test_json_de_quem_nao_sabe(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--json", "quem ganha a copa?"]) == 0
    assert json.loads(capsys.readouterr().out)["fato"] is None


def test_pergunta_vazia_e_erro_de_uso(capsys: pytest.CaptureFixture[str]) -> None:
    assert main([" "]) == ERRO_DE_USO
    assert "vazia" in capsys.readouterr().err


def test_lista_o_acervo(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["acervo"]) == 0
    assert "Quanto tempo dura um processo judicial?" in capsys.readouterr().out


def test_montar_com_projeto_faltando(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    saida = tmp_path / "acervo.json"
    comando = ["acervo", "montar", "--raiz", str(tmp_path), "--saida", str(saida)]
    assert main(comando) == 1
    assert "faltam artefatos" in capsys.readouterr().err
    assert not saida.exists()
    assert main([*comando, "--parcial"]) == 0
    assert retrato.ler(saida).fatos == ()


def test_conferir_mostra_o_que_mudou(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    guardado = Retrato((fato("a:sumiu"), fato("b:igual"), fato("c:mudou")), {}, "2027-01-01")
    agora = [fato("b:igual"), fato("c:mudou", valor="razão de 1,20"), fato("d:novo")]
    monkeypatch.setattr(retrato, "ler", lambda: guardado)
    monkeypatch.setattr(artefatos, "montar", lambda _: (agora, {}))
    assert main(["acervo", "conferir", "--raiz", "."]) == 1
    saida = capsys.readouterr().out
    assert "b:igual" not in saida
    assert "razão de 1,20" in saida
    assert "(sumiu)" in saida
    assert "(não tinha)" in saida

    monkeypatch.setattr(artefatos, "montar", lambda _: (list(guardado.fatos), {}))
    assert main(["acervo", "conferir", "--raiz", "."]) == 0
