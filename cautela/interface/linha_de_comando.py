"""cautela: pergunta ao agente, mostra o acervo e refaz o retrato.

cautela "o desempenho passado de um fundo prediz o futuro?"
cautela acervo
cautela acervo montar --raiz ../
cautela acervo conferir --raiz ../
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

from cautela.adaptadores import artefatos, rastro, redator, retrato
from cautela.aplicacao.grafo import Agente, PerguntaInvalida
from cautela.dominio.resposta import Resposta

ACERVO = Path(__file__).resolve().parents[1] / "dados" / "acervo.json"
ERRO_DE_USO = 2


def _como_json(resposta: Resposta) -> str:
    principal = resposta.fatos[0] if resposta.fatos else None
    return json.dumps(
        {
            "pergunta": resposta.pergunta,
            "sabe": resposta.sabe,
            "texto": resposta.texto(),
            "fato": principal.como_registro() if principal else None,
            "origem": resposta.origem.value,
            "recusas": [{"falha": v.falha, "detalhe": v.detalhe} for v in resposta.recusas],
        },
        ensure_ascii=False,
        indent=2,
    )


def perguntar(args: argparse.Namespace) -> int:
    agente = Agente(retrato.ler().fatos, redator.do_ambiente())
    resposta = agente.responder(" ".join(args.pergunta), rastro.do_ambiente())
    print(_como_json(resposta) if args.json else resposta.texto())
    return 0


def listar(_: argparse.Namespace) -> int:
    """O que dá para perguntar. Evita concluir que o agente quebrou quando ele não sabe."""
    lido = retrato.ler()
    print(f"{len(lido.fatos)} fatos, montados em {lido.montado_em}:\n")
    for fato in lido.fatos:
        print(f"  {fato.pergunta}\n    {fato.valor}\n")
    return 0


def montar(args: argparse.Namespace) -> int:
    fatos, lidos = artefatos.montar(args.raiz)
    faltam = [
        f"{leitor.projeto}/{leitor.arquivo}"
        for leitor in artefatos.LEITORES
        if f"{leitor.projeto}/{leitor.arquivo}" not in lidos
    ]
    if faltam and not args.parcial:
        # Montar sem um projeto apagaria os fatos dele do retrato em silêncio.
        print(f"faltam artefatos: {', '.join(faltam)}", file=sys.stderr)
        return 1
    hoje = datetime.now(UTC).date().isoformat()
    retrato.escrever(retrato.Retrato(tuple(fatos), lidos, hoje), args.saida)
    print(f"{len(fatos)} fatos de {len(lidos)} artefatos em {args.saida}")
    return 0


def conferir(args: argparse.Namespace) -> int:
    """Diz o que mudou entre o retrato e os experimentos de hoje."""
    guardado = retrato.ler()
    fatos, _ = artefatos.montar(args.raiz)
    agora = {f.chave: f for f in fatos}
    diferencas = [
        f"{chave}\n  retrato: {antes.valor if antes else '(não tinha)'}"
        f"\n  agora:   {depois.valor if depois else '(sumiu)'}"
        for chave in sorted({f.chave for f in guardado.fatos} | agora.keys())
        if (antes := guardado.fato(chave)) != (depois := agora.get(chave))
    ]
    print("\n".join(diferencas) if diferencas else f"{len(fatos)} fatos iguais aos experimentos")
    return 1 if diferencas else 0


def _do_acervo(argumentos: Sequence[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(prog="cautela acervo", description=listar.__doc__)
    ap.set_defaults(funcao=listar)
    comandos = ap.add_subparsers()
    for funcao in (montar, conferir):
        p = comandos.add_parser(funcao.__name__, description=funcao.__doc__)
        p.set_defaults(funcao=funcao)
        p.add_argument("--raiz", type=Path, action="append", required=True)
        if funcao is montar:
            p.add_argument("--saida", type=Path, default=ACERVO)
            p.add_argument("--parcial", action="store_true", help="aceita projeto faltando")
    return ap.parse_args(argumentos)


def _da_pergunta(argumentos: Sequence[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        prog="cautela", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.set_defaults(funcao=perguntar)
    ap.add_argument("pergunta", nargs="+")
    ap.add_argument("--json", action="store_true", help="resposta estruturada")
    return ap.parse_args(argumentos)


def main(argumentos: Sequence[str] | None = None) -> int:
    argumentos = sys.argv[1:] if argumentos is None else argumentos
    args = _do_acervo(argumentos[1:]) if argumentos[:1] == ["acervo"] else _da_pergunta(argumentos)
    try:
        return int(args.funcao(args))
    except (PerguntaInvalida, artefatos.ArtefatoInvalido, retrato.RetratoInvalido) as erro:
        print(f"cautela: {erro}", file=sys.stderr)
        return ERRO_DE_USO
