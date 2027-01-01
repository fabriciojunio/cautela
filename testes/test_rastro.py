"""Telemetria não derruba a resposta, não liga sozinha e não leva dado pessoal."""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from cautela.adaptadores import rastro as modulo
from cautela.adaptadores.rastro import (
    RastroComposto,
    RastroEmArquivo,
    RastroNulo,
    do_ambiente,
    resumo,
)
from cautela.dominio.privacidade import mascarar
from cautela.dominio.resposta import Origem, Resposta

from .conftest import fato


class Bom:
    def __init__(self) -> None:
        self.visto: list[str] = []

    def abrir(self, pergunta: str) -> None:
        self.visto.append("abrir")

    def etapa(self, nome: str, **dados: Any) -> None:
        self.visto.append(nome)

    def fechar(self, resposta: Resposta | None) -> None:
        self.visto.append("fechar")


class Quebrado(Bom):
    def etapa(self, nome: str, **dados: Any) -> None:
        super().etapa(nome)
        raise RuntimeError("rede caiu")


def test_sem_configuracao_nao_liga_nada() -> None:
    assert isinstance(do_ambiente({}), RastroNulo)


@pytest.mark.parametrize("ambiente", [{"LANGFUSE_PUBLIC_KEY": "x"}, {"DD_API_KEY": "x"}])
def test_meia_configuracao_nao_liga(ambiente: dict[str, str]) -> None:
    assert isinstance(do_ambiente(ambiente), RastroNulo)


def test_destino_que_falha_sai_da_lista_e_avisa(caplog: pytest.LogCaptureFixture) -> None:
    bom, ruim = Bom(), Quebrado()
    composto = RastroComposto([ruim, bom])
    with caplog.at_level(logging.WARNING):
        composto.abrir("?")
        composto.etapa("buscar")
        composto.etapa("auditar")
        composto.fechar(None)
    assert bom.visto == ["abrir", "buscar", "auditar", "fechar"]
    assert ruim.visto == ["abrir", "buscar"]
    assert "Quebrado parou" in caplog.text


def test_destino_que_nao_abre_nao_impede_o_outro(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    def sem_rede() -> None:
        raise RuntimeError("sem rede")

    monkeypatch.setattr(modulo, "RastroLangfuse", sem_rede)
    monkeypatch.setattr(modulo, "RastroDatadog", lambda aplicacao: Bom())
    ambiente = {
        "LANGFUSE_PUBLIC_KEY": "x",
        "LANGFUSE_SECRET_KEY": "x",
        "DD_API_KEY": "x",
        "DD_LLMOBS_ENABLED": "1",
    }
    assert isinstance(do_ambiente(ambiente), RastroComposto)
    assert "não abriu" in caplog.text


def test_arquivo_recebe_uma_linha_por_execucao(tmp_path: Path) -> None:
    destino = tmp_path / "rastro" / "execucoes.jsonl"
    rastro = do_ambiente({"CAUTELA_RASTRO": str(destino)})
    for _ in range(2):
        rastro.abrir("meu CPF é 123.456.789-09")
        rastro.etapa("buscar", achados=["a"])
        rastro.fechar(Resposta("?", (fato(),), origem=Origem.TRANSCRICAO))
    linhas = [json.loads(x) for x in destino.read_text(encoding="utf-8").splitlines()]
    assert len(linhas) == 2
    assert linhas[0]["pergunta"] == "meu CPF é [CPF]"
    assert linhas[0]["etapas"] == [{"etapa": "buscar", "achados": ["a"]}]
    assert linhas[0]["fatos"] == ["persistencia:acoes"]
    assert linhas[0]["milissegundos"] >= 0


def test_execucao_quebrada_fica_marcada(tmp_path: Path) -> None:
    rastro = RastroEmArquivo(tmp_path / "r.jsonl")
    rastro.abrir("?")
    rastro.fechar(None)
    assert json.loads((tmp_path / "r.jsonl").read_text(encoding="utf-8"))["quebrou"] is True


def test_nulo_aceita_tudo() -> None:
    nulo = RastroNulo()
    nulo.abrir("?")
    nulo.etapa("x", y=1)
    nulo.fechar(None)


def test_resumo_conta_as_recusas() -> None:
    assert resumo(Resposta("?"))["recusas"] == []


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("sou maria@exemplo.com.br", "sou [e-mail]"),
        ("CPF 12345678909", "CPF [CPF]"),
        ("CNPJ 12.345.678/0001-95", "CNPJ [CNPJ]"),
        ("cartão 4111 1111 1111 1111", "cartão [cartão]"),
        ("ligue (14) 99999-0000", "ligue [telefone]"),
        ("são 4.118 processos de 2019", "são 4.118 processos de 2019"),
    ],
)
def test_dado_pessoal_nao_sai(texto: str, esperado: str) -> None:
    assert mascarar(texto) == esperado


class ClienteFalso:
    """Anota as chamadas que o adaptador faz ao SDK do Langfuse."""

    def __init__(self, diario: list[tuple[str, Any]] | None = None) -> None:
        self.diario = diario if diario is not None else []

    def start_observation(self, **dados: Any) -> ClienteFalso:
        self.diario.append((dados["name"], dados.get("input") or dados.get("output")))
        return self

    def update(self, **dados: Any) -> None:
        self.diario.append(("update", dados["output"]))

    def end(self) -> None:
        self.diario.append(("end", None))

    def flush(self) -> None:
        self.diario.append(("flush", None))


def test_langfuse_recebe_a_execucao_inteira(monkeypatch: pytest.MonkeyPatch) -> None:
    import langfuse

    cliente = ClienteFalso()
    monkeypatch.setattr(langfuse, "Langfuse", lambda: cliente)
    rastro = modulo.RastroLangfuse()
    rastro.abrir("CPF 12345678909")
    rastro.etapa("buscar", achados=[])
    rastro.fechar(None)
    assert cliente.diario == [
        ("cautela.responder", {"pergunta": "CPF [CPF]"}),
        ("buscar", {"achados": []}),
        ("end", None),
        ("update", {"quebrou": True}),
        ("end", None),
        ("flush", None),
    ]


def test_o_metodo_usado_existe_no_sdk_instalado() -> None:
    # O defeito original: o método mudou de nome entre versões, o erro foi
    # engolido e o painel ficou vazio.
    from langfuse import Langfuse

    assert callable(getattr(Langfuse, "start_observation", None))


def test_datadog_recebe_cada_etapa(monkeypatch: pytest.MonkeyPatch) -> None:
    diario: list[tuple[str, Any]] = []

    class Trecho:
        def __init__(self, nome: str) -> None:
            self.nome = nome

        def __enter__(self) -> str:
            return self.nome

        def __exit__(self, *_: object) -> None:
            diario.append((self.nome, "fim"))

    class LLMObs:
        enable = staticmethod(lambda **dados: diario.append(("enable", dados["ml_app"])))
        workflow = staticmethod(lambda name: Trecho(name))
        task = staticmethod(lambda name: Trecho(name))
        flush = staticmethod(lambda: diario.append(("flush", None)))

        @staticmethod
        def annotate(span: str, **dados: Any) -> None:
            diario.append((span, next(iter(dados.values()))))

    pacote = ModuleType("ddtrace.llmobs")
    pacote.LLMObs = LLMObs  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "ddtrace", ModuleType("ddtrace"))
    monkeypatch.setitem(sys.modules, "ddtrace.llmobs", pacote)

    rastro = do_ambiente({"DD_API_KEY": "x", "DD_LLMOBS_ENABLED": "1", "DD_LLMOBS_ML_APP": "app"})
    rastro.abrir("meu e-mail é a@b.com")
    rastro.etapa("buscar", achados=2)
    rastro.fechar(None)
    assert diario == [
        ("enable", "app"),
        ("cautela.responder", "meu e-mail é [e-mail]"),
        ("buscar", {"achados": "2"}),
        ("buscar", "fim"),
        ("cautela.responder", '{"quebrou": true}'),
        ("cautela.responder", "fim"),
        ("flush", None),
    ]
