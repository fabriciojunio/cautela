"""Observabilidade do agente: arquivo local, Langfuse e Datadog, pela mesma porta.

A unidade que interessa num agente não é a linha de log, é a execução inteira:
uma pergunta aciona busca, redação e auditoria, e o que explica um resultado ruim
é a sequência.

- **Arquivo** (JSONL) funciona sem conta nenhuma e serve para medir em lote.
- **Langfuse** abre uma execução e mostra por que ela saiu assim.
- **Datadog** dá a visão de conjunto e dispara alerta quando a recusa muda.

Falha de telemetria nunca derruba a resposta, e também não some: a primeira
versão engolia o erro, e um método que mudou de nome no SDK deixou o painel vazio
sem ninguém saber. Agora o destino que falha sai da lista e avisa no log.
"""

from __future__ import annotations

import json
import logging
import os
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter
from typing import Any, Protocol

from cautela.dominio.privacidade import mascarar
from cautela.dominio.resposta import Resposta

_log = logging.getLogger("cautela.rastro")


class Rastro(Protocol):
    def abrir(self, pergunta: str) -> None: ...
    def etapa(self, nome: str, **dados: Any) -> None: ...
    def fechar(self, resposta: Resposta | None) -> None: ...


def resumo(resposta: Resposta | None) -> dict[str, Any]:
    """O que vale registrar de uma resposta. Vazio quer dizer que a execução quebrou."""
    if resposta is None:
        return {"quebrou": True}
    return {
        "sabe": resposta.sabe,
        "fatos": [f.chave for f in resposta.fatos],
        "origem": resposta.origem.value,
        "avisa_conselho": resposta.avisa_conselho,
        "recusas": [v.falha.value for v in resposta.recusas if v.falha],
    }


class RastroNulo:
    """Usado quando nenhum destino está configurado."""

    def abrir(self, pergunta: str) -> None: ...
    def etapa(self, nome: str, **dados: Any) -> None: ...
    def fechar(self, resposta: Resposta | None) -> None: ...


class RastroEmArquivo:
    """Uma linha JSON por execução."""

    def __init__(self, destino: Path) -> None:
        self._destino = destino
        self._linha: dict[str, Any] = {}
        self._inicio = 0.0

    def abrir(self, pergunta: str) -> None:
        self._inicio = perf_counter()
        self._linha = {
            "em": datetime.now(UTC).isoformat(timespec="milliseconds"),
            "pergunta": mascarar(pergunta),
            "etapas": [],
        }

    def etapa(self, nome: str, **dados: Any) -> None:
        self._linha["etapas"].append({"etapa": nome, **dados})

    def fechar(self, resposta: Resposta | None) -> None:
        self._linha |= resumo(resposta)
        self._linha["milissegundos"] = round((perf_counter() - self._inicio) * 1000, 2)
        self._destino.parent.mkdir(parents=True, exist_ok=True)
        with self._destino.open("a", encoding="utf-8", newline="\n") as arquivo:
            arquivo.write(json.dumps(self._linha, ensure_ascii=False) + "\n")


class RastroLangfuse:
    """Uma observação por etapa, dentro de uma observação de execução."""

    def __init__(self) -> None:
        from langfuse import Langfuse

        # Sem argumento: o cliente lê as próprias variáveis de ambiente.
        self._cliente = Langfuse()
        self._execucao: Any = None

    def abrir(self, pergunta: str) -> None:
        self._execucao = self._cliente.start_observation(
            name="cautela.responder", as_type="agent", input={"pergunta": mascarar(pergunta)}
        )

    def etapa(self, nome: str, **dados: Any) -> None:
        self._execucao.start_observation(name=nome, as_type="span", output=dados).end()

    def fechar(self, resposta: Resposta | None) -> None:
        self._execucao.update(output=resumo(resposta))
        self._execucao.end()
        # Em processo curto o envio em segundo plano não tem tempo de sair.
        self._cliente.flush()


class RastroDatadog:
    """Fluxo de trabalho no módulo de LLM Observability."""

    def __init__(self, aplicacao: str = "cautela") -> None:
        from ddtrace.llmobs import LLMObs

        self._llmobs: Any = LLMObs
        # Sem agente local: em linha de comando e no CI, o SDK fala direto com a API.
        LLMObs.enable(ml_app=aplicacao, agentless_enabled=True)
        self._contexto: Any = None
        self._execucao: Any = None

    def abrir(self, pergunta: str) -> None:
        self._contexto = self._llmobs.workflow(name="cautela.responder")
        self._execucao = self._contexto.__enter__()
        self._llmobs.annotate(span=self._execucao, input_data=mascarar(pergunta))

    def etapa(self, nome: str, **dados: Any) -> None:
        with self._llmobs.task(name=nome) as filho:
            self._llmobs.annotate(span=filho, metadata={k: str(v) for k, v in dados.items()})

    def fechar(self, resposta: Resposta | None) -> None:
        self._llmobs.annotate(span=self._execucao, output_data=json.dumps(resumo(resposta)))
        self._contexto.__exit__(None, None, None)
        self._llmobs.flush()


class RastroComposto:
    """Encaminha para todos os destinos e tira da lista o que falhar."""

    def __init__(self, destinos: Sequence[Rastro]) -> None:
        self._destinos = list(destinos)

    def _em_cada(self, acao: Callable[[Rastro], None]) -> None:
        for destino in tuple(self._destinos):
            try:
                acao(destino)
            except Exception as erro:
                self._destinos.remove(destino)
                _log.warning("%s parou: %r", type(destino).__name__, erro)

    def abrir(self, pergunta: str) -> None:
        self._em_cada(lambda d: d.abrir(pergunta))

    def etapa(self, nome: str, **dados: Any) -> None:
        self._em_cada(lambda d: d.etapa(nome, **dados))

    def fechar(self, resposta: Resposta | None) -> None:
        self._em_cada(lambda d: d.fechar(resposta))


def do_ambiente(ambiente: Mapping[str, str] = os.environ) -> Rastro:
    """Liga só os destinos configurados por inteiro.

    A chave do Datadog sozinha não basta: ela costuma estar na máquina corporativa
    toda, e telemetria ligada por acidente manda dado para um painel sem dono.
    """
    fabricas: list[Callable[[], Rastro]] = []
    if arquivo := ambiente.get("CAUTELA_RASTRO"):
        fabricas.append(lambda: RastroEmArquivo(Path(arquivo)))
    if ambiente.get("LANGFUSE_PUBLIC_KEY") and ambiente.get("LANGFUSE_SECRET_KEY"):
        fabricas.append(RastroLangfuse)
    if ambiente.get("DD_API_KEY") and ambiente.get("DD_LLMOBS_ENABLED") == "1":
        fabricas.append(lambda: RastroDatadog(ambiente.get("DD_LLMOBS_ML_APP", "cautela")))

    destinos: list[Rastro] = []
    for fabrica in fabricas:
        try:
            destinos.append(fabrica())
        except Exception as erro:
            _log.warning("destino de rastro não abriu: %r", erro)
    return RastroComposto(destinos) if destinos else RastroNulo()
