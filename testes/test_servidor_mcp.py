from __future__ import annotations

import asyncio
from typing import Any

from cautela.interface.servidor_mcp import Ferramentas, montar


def test_pergunta_conhecida_devolve_o_fato_inteiro() -> None:
    resposta = Ferramentas().perguntar("quanto tempo dura um processo judicial?")
    assert resposta["sabe"] is True
    assert resposta["chave"] == "judicial:duracao"
    assert resposta["limite"] and resposta["fonte"] and resposta["reproduzir"]


def test_quem_nao_sabe_diz_o_motivo() -> None:
    assert Ferramentas().perguntar("quem ganha a copa?")["sabe"] is False
    assert "vazia" in Ferramentas().perguntar(" ")["motivo"]


def test_pedido_de_conselho_leva_o_aviso() -> None:
    assert "CVM" in Ferramentas().perguntar("devo investir em ouro?")["aviso"]


def test_ler_fato() -> None:
    ferramentas = Ferramentas()
    chave = ferramentas.listar_fatos()[0]["chave"]
    assert ferramentas.ler_fato(chave)["chave"] == chave
    assert ferramentas.ler_fato("../../etc/passwd") == {"erro": "chave desconhecida"}


def test_o_protocolo_expoe_so_o_que_le() -> None:
    async def conversar() -> tuple[set[str], Any]:
        servidor = montar()
        ferramentas = {f.name for f in await servidor.list_tools()}
        return ferramentas, await servidor.call_tool("listar_fatos", {})

    nomes, resposta = asyncio.run(conversar())
    assert nomes == {"perguntar", "listar_fatos", "ler_fato"}
    assert "judicial:duracao" in str(resposta)
