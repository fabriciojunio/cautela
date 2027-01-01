"""Junta o que a página de resultados mostra num JSON só.

    python -m avaliacao.pagina             escreve pagina/dados.json
    python -m avaliacao.pagina --conferir  falha se o arquivo estiver desatualizado

A página não calcula nada. Número que aparece nela saiu daqui.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from avaliacao import v1
from avaliacao.medir import SAIDA as AVALIACAO
from avaliacao.medir import exemplos, lacrado
from cautela.adaptadores import retrato
from cautela.dominio.politica import auditar

SAIDA = AVALIACAO.parents[1] / "pagina" / "dados.json"


def montar() -> dict[str, Any]:
    guardado = retrato.ler()
    respostas = []
    for e in exemplos():
        if not lacrado(e.resposta):
            continue
        fato = guardado.fato(e.fato)
        if fato is None:
            raise ValueError(f"resposta rotulada com fato que não existe: {e.fato}")
        antes, agora = v1.auditar(e.resposta, [v1.FatoV1(fato)]), auditar(e.resposta, [fato])
        respostas.append(
            {
                "fato": e.fato,
                "defeito": e.defeito,
                "resposta": e.resposta,
                "antes": antes.aprovada,
                "agora": agora.aprovada,
                "motivo": f"{agora.falha}: {agora.detalhe}" if agora.falha else "",
            }
        )
    return {
        "montado_em": guardado.montado_em,
        "avaliacao": json.loads(AVALIACAO.read_text(encoding="utf-8")),
        "fatos": [f.como_registro() for f in guardado.fatos],
        "respostas": respostas,
    }


def main(argumentos: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--conferir", action="store_true")
    ap.add_argument("--saida", type=Path, default=SAIDA)
    args = ap.parse_args(argumentos)
    texto = json.dumps(montar(), ensure_ascii=False, separators=(",", ":")) + "\n"
    if args.conferir:
        if args.saida.read_text(encoding="utf-8") == texto:
            return 0
        print("pagina/dados.json está desatualizado", file=sys.stderr)
        return 1
    args.saida.write_text(texto, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
