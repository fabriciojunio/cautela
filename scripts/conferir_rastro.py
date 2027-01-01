"""Confere se o rastro chegou ao Langfuse, lendo de volta pela API.

Telemetria falha em silêncio: o SDK aceita a chamada, o processo termina, e
ninguém descobre que nada foi enviado até precisar do dado. A única prova de que
funciona é ler de volta.

    python scripts/conferir_rastro.py

O cliente lê as credenciais do ambiente; este script não toca no valor delas.
"""

from __future__ import annotations

import sys
from datetime import UTC, datetime, timedelta

# A ingestão atrasa alguns minutos, e vazio logo depois de rodar não prova nada.
JANELA = timedelta(days=1)


def main() -> int:
    from langfuse import Langfuse

    cliente = Langfuse()
    if not cliente.auth_check():
        print("O Langfuse recusou a autenticação. Confira as chaves no ambiente.")
        return 1

    # A API devolve grupos de campos, e o padrão é só nome, tipo e horário. O que
    # não é pedido vem ausente, e parece que o agente não registrou.
    agora = datetime.now(UTC)
    pagina = cliente.api.observations.get_many(
        fields="core,basic,io",
        from_start_time=agora - JANELA,
        to_start_time=agora + timedelta(hours=1),
        limit=50,
    )
    observacoes = getattr(pagina, "data", [])
    if not observacoes:
        print("Autenticou, e nada chegou nas últimas 24 horas. Se acabou de rodar, espere.")
        return 1

    print(f"{len(observacoes)} observações nas últimas 24 horas:\n")
    for o in observacoes:
        conteudo = "com conteúdo" if getattr(o, "input", None) or getattr(o, "output", None) else ""
        print(f"  {o.start_time}  {o.name}  ({o.type})  {conteudo}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
