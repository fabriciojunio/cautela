"""O acervo como ferramenta para outros agentes, por MCP.

    python -m cautela.interface.servidor_mcp

Aqui não há modelo redigindo. Quem chama já é um modelo, e o que falta a ele é o
número com fonte e limite. Por isso a resposta é o fato estruturado, e não prosa.
As ferramentas só leem: não gravam, não acessam rede e não recebem caminho.
"""

from __future__ import annotations

from typing import Any

from cautela.adaptadores import retrato
from cautela.aplicacao.grafo import Agente, PerguntaInvalida
from cautela.dominio.politica import AVISO_DE_CONSELHO, SEM_FATO

INSTRUCOES = (
    "Números medidos sobre crédito, fundos e processos judiciais no Brasil. Ao usar um número, "
    "mantenha a fonte e a limitação que vieram com ele. Não transforme o resultado em "
    "recomendação de investimento."
)


class Ferramentas:
    """O que o servidor expõe, separado do protocolo para dar para testar direto."""

    def __init__(self) -> None:
        self._retrato = retrato.ler()
        self._agente = Agente(self._retrato.fatos)

    def perguntar(self, pergunta: str) -> dict[str, Any]:
        """Responde com o fato medido mais próximo, ou diz que não sabe."""
        try:
            resposta = self._agente.responder(pergunta)
        except PerguntaInvalida as erro:
            return {"sabe": False, "motivo": str(erro)}
        aviso = {"aviso": AVISO_DE_CONSELHO} if resposta.avisa_conselho else {}
        if not resposta.fatos:
            return {"sabe": False, "motivo": SEM_FATO, **aviso}
        return {"sabe": True, **resposta.fatos[0].como_registro(), **aviso}

    def listar_fatos(self) -> list[dict[str, str]]:
        """Todas as perguntas que o acervo responde, com a chave de cada uma."""
        return [{"chave": f.chave, "pergunta": f.pergunta} for f in self._retrato.fatos]

    def ler_fato(self, chave: str) -> dict[str, Any]:
        """Um fato inteiro, pela chave: valor, leitura, fonte, limite e como refazer."""
        fato = self._retrato.fato(chave)
        return fato.como_registro() if fato else {"erro": "chave desconhecida"}


def montar() -> Any:
    from mcp.server.mcpserver import MCPServer

    ferramentas = Ferramentas()
    servidor = MCPServer("cautela", instructions=INSTRUCOES)
    for funcao in (ferramentas.perguntar, ferramentas.listar_fatos, ferramentas.ler_fato):
        servidor.tool()(funcao)
    return servidor


if __name__ == "__main__":
    montar().run()
