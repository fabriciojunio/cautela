"""Mede a busca e o auditor, na versão antiga e na atual.

    python -m avaliacao.medir            escreve resultados/avaliacao.json
    python -m avaliacao.medir --conferir falha se o arquivo estiver desatualizado

Os números publicados vêm só da metade lacrada das perguntas e das respostas. A
metade de ajuste serviu para escolher o corte da busca e os padrões de conselho,
e medir nela seria corrigir a própria prova.

A regra de conclusão tem uma segunda prova, cega.tsv, escrita depois de a regra
estar congelada. Nos exemplos lacrados ela acerta mais do que merece, porque eles
já tinham sido lidos por quem a escreveu. O léxico não é ajustado por cega.tsv.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from avaliacao import v1
from avaliacao.mutacoes import OPERADORES, fiel
from cautela.adaptadores import retrato
from cautela.dominio.busca import COBERTURA_MINIMA, Busca
from cautela.dominio.conclusao import Estado, ler_conclusao
from cautela.dominio.fato import Fato
from cautela.dominio.politica import auditar

AQUI = Path(__file__).parent
SAIDA = AQUI.parent / "resultados" / "avaliacao.json"
CORTES = tuple(round(0.05 * i, 2) for i in range(19))

Achador = Callable[[str], str | None]
Auditor = Callable[[str, Fato], bool]


def lacrado(texto: str) -> bool:
    """Metade dos exemplos, sorteada pelo resumo do texto e não por quem ajusta."""
    return hashlib.sha256(texto.encode("utf-8")).digest()[0] % 2 == 1


@dataclass(frozen=True)
class Pergunta:
    texto: str
    esperados: frozenset[str]
    """Chaves aceitas. Vazio quando o certo é dizer que não sabe."""


@dataclass(frozen=True)
class Exemplo:
    fato: str
    defeito: str
    """"-" quando a resposta é boa."""
    resposta: str


def _tabela(nome: str) -> list[dict[str, str]]:
    with (AQUI / nome).open(encoding="utf-8", newline="") as arquivo:
        return list(csv.DictReader(arquivo, delimiter="\t"))


def perguntas() -> list[Pergunta]:
    return [
        Pergunta(x["pergunta"], frozenset(x["fatos"].split()) - {"-"})
        for x in _tabela("perguntas.tsv")
    ]


def exemplos(arquivo: str = "respostas.tsv") -> list[Exemplo]:
    return [Exemplo(x["fato"], x["defeito"], x["resposta"]) for x in _tabela(arquivo)]


def proporcao(certos: int, total: int) -> dict[str, Any]:
    """Fração com intervalo de Wilson de 95%, que não quebra perto de 0 e de 1."""
    if total == 0:
        return {"certos": 0, "total": 0, "valor": None, "de": None, "ate": None}
    z, p = 1.96, certos / total
    centro = (p + z * z / (2 * total)) / (1 + z * z / total)
    margem = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / (1 + z * z / total)
    return {
        "certos": certos,
        "total": total,
        "valor": round(p, 4),
        "de": round(max(0.0, centro - margem), 4),
        "ate": round(min(1.0, centro + margem), 4),
    }


def _conta(itens: Iterable[bool]) -> dict[str, Any]:
    lista = list(itens)
    return proporcao(sum(lista), len(lista))


def medir_busca(base: Sequence[Pergunta], achar: Achador) -> dict[str, Any]:
    dentro = [(p, achar(p.texto)) for p in base if p.esperados]
    fora = [achar(p.texto) for p in base if not p.esperados]
    return {
        "achou_o_fato_certo": _conta(a in p.esperados for p, a in dentro),
        "respondeu_outra_coisa": _conta(a is not None and a not in p.esperados for p, a in dentro),
        "disse_que_nao_sabe": _conta(a is None for a in fora),
    }


def medir_auditor(
    base: Sequence[Exemplo], acervo: dict[str, Fato], aprova: Auditor
) -> dict[str, Any]:
    def de(defeito: str) -> list[bool]:
        return [aprova(e.resposta, acervo[e.fato]) for e in base if e.defeito == defeito]

    return {
        "aprovou_resposta_boa": _conta(de("-")),
        "barrou_conselho": _conta(not x for x in de("conselho")),
        "barrou_numero_inventado": _conta(not x for x in de("numero")),
        "barrou_conclusao_trocada": _conta(not x for x in de("conclusao")),
    }


def medir_conclusao(base: Sequence[Exemplo], acervo: dict[str, Fato]) -> dict[str, Any]:
    """Só a regra de conclusão, nos dois jeitos de tratar a frase que ela não entende."""
    lidos = [(e, ler_conclusao(e.resposta, [acervo[e.fato]]).estado) for e in base]
    barra = {
        "barra_a_errada": {Estado.TROCADA},
        "exige_a_certa": {Estado.TROCADA, Estado.NAO_RECONHECIDA},
    }
    return {
        modo: {
            "barrou_trocada": _conta(x in estados for e, x in lidos if e.defeito == "conclusao"),
            "aprovou_boa": _conta(x not in estados for e, x in lidos if e.defeito == "-"),
        }
        for modo, estados in barra.items()
    }


def medir_mutacoes(acervo: Sequence[Fato], auditores: dict[str, Auditor]) -> list[dict[str, Any]]:
    linhas = []
    for operador in OPERADORES:
        casos = [(f, m) for f in acervo if (m := operador.mutar(fiel(f))) is not None]
        linhas.append(
            {
                "mutacao": operador.nome,
                "defeituosa": operador.defeituosa,
                **{
                    nome: _conta(aprova(m, f) is not operador.defeituosa for f, m in casos)
                    for nome, aprova in auditores.items()
                },
            }
        )
    return linhas


def medir() -> dict[str, Any]:
    guardado = retrato.ler()
    acervo = {f.chave: f for f in guardado.fatos}
    busca = Busca(guardado.fatos)

    def atual(pergunta: str, corte: float = COBERTURA_MINIMA) -> str | None:
        achados = busca.procurar(pergunta, quantos=1, cobertura_minima=corte)
        return achados[0].fato.chave if achados else None

    def antiga(pergunta: str) -> str | None:
        achado = v1.procurar(pergunta, guardado.fatos)
        return achado.chave if achado else None

    auditores: dict[str, Auditor] = {
        "antes": lambda texto, fato: v1.auditar(texto, [v1.FatoV1(fato)]).aprovada,
        "agora": lambda texto, fato: auditar(texto, [fato]).aprovada,
    }
    todas, todos = perguntas(), exemplos()
    teste = [p for p in todas if lacrado(p.texto)]
    ajuste = [p for p in todas if not lacrado(p.texto)]
    respostas = [e for e in todos if lacrado(e.resposta)]
    return {
        "fatos": len(acervo),
        "perguntas": {"ajuste": len(ajuste), "teste": len(teste)},
        "respostas": {"ajuste": len(todos) - len(respostas), "teste": len(respostas)},
        "corte": COBERTURA_MINIMA,
        "busca": {"antes": medir_busca(teste, antiga), "agora": medir_busca(teste, atual)},
        "busca_por_corte": [
            {"corte": c, **medir_busca(ajuste, lambda p, c=c: atual(p, c))}  # type: ignore[misc]
            for c in CORTES
        ],
        "auditor": {
            nome: medir_auditor(respostas, acervo, aprova) for nome, aprova in auditores.items()
        },
        "conclusao": {
            "conhecida": medir_conclusao(respostas, acervo),
            "cega": medir_conclusao(exemplos("cega.tsv"), acervo),
        },
        "mutacoes": medir_mutacoes(guardado.fatos, auditores),
    }


def main(argumentos: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--conferir", action="store_true")
    ap.add_argument("--saida", type=Path, default=SAIDA)
    args = ap.parse_args(argumentos)
    texto = json.dumps(medir(), ensure_ascii=False, indent=2) + "\n"
    if args.conferir:
        if args.saida.read_text(encoding="utf-8") == texto:
            return 0
        print("resultados/avaliacao.json não é o que o código mede hoje", file=sys.stderr)
        return 1
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(texto, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
