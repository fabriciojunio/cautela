"""O agente como grafo, em LangGraph.

    buscar       não achou fato  -> entregar "não sei"
                 achou           -> redigir (sem modelo, transcrever)
    redigir                      -> auditar
    auditar      aprovada        -> entregar
                 número inventado -> redigir, uma vez mais
                 outra falha     -> transcrever
    transcrever                  -> entregar

É grafo, e não função em linha reta, porque cada saída é um caminho com nome. Dá
para olhar o desenho e responder "como este agente pode recusar?" sem ler o
código, que é a pergunta de quem audita.

A primeira versão tinha um defeito aqui: quando o modelo inventava um número, a
pessoa recebia "não tenho número medido para essa pergunta". Era mentira, o
número existia. Agora a prosa reprovada é descartada e o fato sai como foi
medido.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Literal, TypedDict, cast

from langgraph.graph import END, StateGraph

from cautela.adaptadores.rastro import Rastro, RastroNulo
from cautela.adaptadores.redator import Redator, RedatorIndisponivel
from cautela.dominio.busca import Busca
from cautela.dominio.conselho import pede_conselho
from cautela.dominio.fato import Fato
from cautela.dominio.politica import Falha, Veredicto, auditar
from cautela.dominio.resposta import Origem, Resposta

MAIOR_PERGUNTA = 500
TENTATIVAS = 2


class PerguntaInvalida(ValueError):
    """Vazia ou longa demais para ser uma pergunta."""


class Estado(TypedDict, total=False):
    pergunta: str
    fatos: tuple[Fato, ...]
    prosa: str
    origem: Origem
    tentativas: int
    veredicto: Veredicto
    recusas: tuple[Veredicto, ...]
    resposta: Resposta
    rastro: Rastro


class Agente:
    def __init__(self, acervo: Sequence[Fato], redator: Redator | None = None) -> None:
        self._busca = Busca(acervo)
        self._redator = redator
        self._grafo = self._montar()

    def responder(self, pergunta: str, rastro: Rastro | None = None) -> Resposta:
        pergunta = " ".join(pergunta.split())
        if not pergunta:
            raise PerguntaInvalida("a pergunta está vazia")
        if len(pergunta) > MAIOR_PERGUNTA:
            raise PerguntaInvalida(f"a pergunta passa de {MAIOR_PERGUNTA} caracteres")

        rastro = rastro or RastroNulo()
        rastro.abrir(pergunta)
        resposta: Resposta | None = None
        try:
            inicio: Estado = {
                "pergunta": pergunta,
                "tentativas": 0,
                "recusas": (),
                "rastro": rastro,
            }
            final: Estado = self._grafo.invoke(inicio)
            resposta = final["resposta"]
            return resposta
        finally:
            # No finally porque a execução que quebrou no meio é a que mais
            # interessa ter registrada, e nela a resposta fica vazia.
            rastro.fechar(resposta)

    def desenho(self) -> str:
        """O grafo em Mermaid, gerado do código e não desenhado à parte."""
        return str(self._grafo.get_graph().draw_mermaid())

    def _montar(self) -> Any:
        grafo = StateGraph(Estado)
        # Any porque o tipo do LangGraph exige que o parâmetro se chame "state".
        nos: dict[str, Any] = {
            "buscar": self._buscar,
            "redigir": self._redigir,
            "auditar": self._auditar,
            "transcrever": self._transcrever,
            "entregar": self._entregar,
        }
        for nome, no in nos.items():
            grafo.add_node(nome, no)
        grafo.set_entry_point("buscar")
        grafo.add_conditional_edges("buscar", self._depois_da_busca)
        grafo.add_edge("redigir", "auditar")
        grafo.add_conditional_edges("auditar", self._depois_da_auditoria)
        grafo.add_edge("transcrever", "entregar")
        grafo.add_edge("entregar", END)
        return grafo.compile()

    def _buscar(self, estado: Estado) -> Estado:
        achados = self._busca.procurar(estado["pergunta"])
        estado["rastro"].etapa(
            "buscar",
            achados=[
                {"fato": a.fato.chave, "nota": round(a.nota, 3), "cobertura": round(a.cobertura, 3)}
                for a in achados
            ],
        )
        return {"fatos": tuple(a.fato for a in achados)}

    def _depois_da_busca(self, estado: Estado) -> Literal["redigir", "transcrever", "entregar"]:
        if not estado["fatos"]:
            return "entregar"
        return "redigir" if self._redator else "transcrever"

    def _redigir(self, estado: Estado) -> Estado:
        tentativa = estado["tentativas"] + 1
        redator = cast(Redator, self._redator)
        try:
            prosa = redator.escrever(estado["pergunta"], estado["fatos"])
            estado["rastro"].etapa("redigir", tentativa=tentativa, caracteres=len(prosa))
        except RedatorIndisponivel as erro:
            prosa = ""
            estado["rastro"].etapa("redigir", tentativa=tentativa, indisponivel=str(erro))
        return {"prosa": prosa, "tentativas": tentativa}

    def _auditar(self, estado: Estado) -> Estado:
        veredicto = auditar(estado["prosa"], estado["fatos"])
        estado["rastro"].etapa(
            "auditar",
            aprovada=veredicto.aprovada,
            falha=veredicto.falha.value if veredicto.falha else None,
            detalhe=veredicto.detalhe,
        )
        if veredicto.aprovada:
            return {"veredicto": veredicto, "origem": Origem.MODELO}
        return {"veredicto": veredicto, "recusas": (*estado["recusas"], veredicto)}

    def _depois_da_auditoria(self, estado: Estado) -> Literal["entregar", "redigir", "transcrever"]:
        veredicto = estado["veredicto"]
        if veredicto.aprovada:
            return "entregar"
        # Conselho não ganha segunda chance: modelo que aconselhou uma vez com
        # esta pergunta tende a aconselhar de novo, com outras palavras.
        corrigivel = veredicto.falha in (Falha.NUMERO_SEM_LASTRO, Falha.CONCLUSAO_TROCADA)
        if corrigivel and estado["tentativas"] < TENTATIVAS:
            return "redigir"
        return "transcrever"

    def _transcrever(self, estado: Estado) -> Estado:
        estado["rastro"].etapa("transcrever", fato=estado["fatos"][0].chave)
        return {"prosa": "", "origem": Origem.TRANSCRICAO}

    def _entregar(self, estado: Estado) -> Estado:
        return {
            "resposta": Resposta(
                pergunta=estado["pergunta"],
                fatos=estado["fatos"],
                prosa=estado.get("prosa", ""),
                origem=estado.get("origem", Origem.NINGUEM),
                avisa_conselho=pede_conselho(estado["pergunta"]),
                recusas=estado["recusas"],
            )
        }
