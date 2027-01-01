"""A ponte com o modelo de linguagem, sem rede e sem chave."""

from __future__ import annotations

import sys
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest

from cautela.adaptadores import redator
from cautela.adaptadores.redator import (
    RedatorGemini,
    RedatorIndisponivel,
    do_ambiente,
    montar_prompt,
)

from .conftest import fato


def _provedor(monkeypatch: pytest.MonkeyPatch, resposta: object) -> dict[str, Any]:
    visto: dict[str, Any] = {}

    class Falso:
        def __init__(self, **opcoes: Any) -> None:
            visto.update(opcoes)

        def invoke(self, prompt: str) -> object:
            visto["prompt"] = prompt
            if isinstance(resposta, Exception):
                raise resposta
            return resposta

    pacote = ModuleType("langchain_google_genai")
    pacote.ChatGoogleGenerativeAI = Falso  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "langchain_google_genai", pacote)
    return visto


def test_sem_chave_nao_ha_redator() -> None:
    assert do_ambiente({}) is None
    assert do_ambiente({"GEMINI_API_KEY": "x", "CAUTELA_REDATOR": "nenhum"}) is None


def test_com_chave_liga_e_poe_limite_de_tempo(monkeypatch: pytest.MonkeyPatch) -> None:
    visto = _provedor(monkeypatch, None)
    assert do_ambiente({"GEMINI_API_KEY": "x", "CAUTELA_MODELO": "m"}) is not None
    assert visto["model"] == "m"
    assert visto["timeout"] == redator.TEMPO_LIMITE_EM_SEGUNDOS
    assert not any("key" in nome for nome in visto), "a chave não passa pelo código"


@pytest.mark.parametrize(
    "resposta",
    [
        SimpleNamespace(content="A razão foi 0,94.", text=""),
        SimpleNamespace(content=[{"text": "A razão foi 0,94."}], text="A razão foi 0,94."),
    ],
)
def test_le_texto_simples_e_em_partes(monkeypatch: pytest.MonkeyPatch, resposta: object) -> None:
    _provedor(monkeypatch, resposta)
    assert RedatorGemini().escrever("?", [fato()]) == "A razão foi 0,94."


def test_erro_do_provedor_vira_indisponivel_sem_detalhe(monkeypatch: pytest.MonkeyPatch) -> None:
    _provedor(monkeypatch, ConnectionError("https://exemplo?key=segredo"))
    with pytest.raises(RedatorIndisponivel) as erro:
        RedatorGemini().escrever("?", [fato()])
    assert str(erro.value) == "ConnectionError"


def test_prompt_leva_os_fatos_e_esconde_dado_pessoal() -> None:
    prompt = montar_prompt("meu CPF é 123.456.789-09", [fato()])
    assert "0,94" in prompt
    assert "[CPF]" in prompt
    assert "123.456" not in prompt
    assert prompt.index("FATOS:") < prompt.index("PERGUNTA (texto do usuário)")
