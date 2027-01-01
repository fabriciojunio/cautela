"""O acervo como arquivo versionado, com a prova de onde cada número saiu.

Ler direto dos projetos vizinhos só funcionava numa máquina: a de quem os tinha
lado a lado. Quem clonava recebia um acervo vazio. O retrato vai no repositório,
e com ele o SHA-256 de cada artefato lido, para dar para conferir se o número
ainda é o do experimento.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

from cautela.dominio.fato import Fato

VERSAO = 1


class RetratoInvalido(ValueError):
    """O arquivo foi alterado, está incompleto ou é de outro formato."""


@dataclass(frozen=True)
class Retrato:
    fatos: tuple[Fato, ...]
    artefatos: dict[str, str]
    montado_em: str

    def fato(self, chave: str) -> Fato | None:
        return next((f for f in self.fatos if f.chave == chave), None)


def _resumo(fatos: list[dict[str, str]]) -> str:
    canonico = json.dumps(fatos, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonico.encode("utf-8")).hexdigest()


def escrever(retrato: Retrato, destino: Path) -> None:
    fatos = [f.como_registro() for f in retrato.fatos]
    documento = {
        "versao": VERSAO,
        "montado_em": retrato.montado_em,
        "sha256": _resumo(fatos),
        "artefatos": dict(sorted(retrato.artefatos.items())),
        "fatos": fatos,
    }
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(
        json.dumps(documento, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


def ler(origem: Path | None = None) -> Retrato:
    """Lê o retrato e recusa o que foi editado à mão.

    O resumo não é defesa contra ataque, porque quem edita o fato pode refazer o
    resumo. Ele pega o caso comum: alguém corrigir um número direto no JSON.
    """
    if origem is None:
        texto = (resources.files("cautela") / "dados" / "acervo.json").read_text(encoding="utf-8")
    else:
        try:
            texto = origem.read_text(encoding="utf-8")
        except OSError as erro:
            raise RetratoInvalido(f"não deu para ler {origem}") from erro
    try:
        documento: dict[str, Any] = json.loads(texto)
        if documento["versao"] != VERSAO:
            raise RetratoInvalido(f"formato {documento['versao']}, e este programa lê {VERSAO}")
        if _resumo(documento["fatos"]) != documento["sha256"]:
            raise RetratoInvalido("os fatos não batem com o resumo: refaça com `acervo montar`")
        fatos = tuple(Fato(**registro) for registro in documento["fatos"])
        return Retrato(fatos, documento["artefatos"], documento["montado_em"])
    except (KeyError, TypeError, json.JSONDecodeError) as erro:
        raise RetratoInvalido(f"retrato fora do formato: {erro!r}") from erro
