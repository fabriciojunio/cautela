"""A resposta entregue a quem perguntou.

O tipo existe para que fonte e limitação não dependam de ninguém lembrar. Na
primeira versão o limite era pedido ao modelo no prompt, e o auditor não via
quando ele faltava. Aqui não há como montar uma resposta com fato e sem limite.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from .fato import Fato
from .politica import AVISO_DE_CONSELHO, SEM_FATO, Veredicto


class Origem(StrEnum):
    """Quem escreveu a prosa em volta do fato."""

    MODELO = "modelo"
    TRANSCRICAO = "transcrição"
    NINGUEM = "sem prosa"


@dataclass(frozen=True)
class Resposta:
    pergunta: str
    fatos: tuple[Fato, ...] = ()
    prosa: str = ""
    origem: Origem = Origem.NINGUEM
    avisa_conselho: bool = False
    recusas: tuple[Veredicto, ...] = field(default=())
    """O que o auditor barrou antes desta versão. Vazio quando passou de primeira."""

    @property
    def sabe(self) -> bool:
        return bool(self.fatos)

    def texto(self) -> str:
        """Aviso, prosa, o número como foi medido, fonte e limite, sempre nesta ordem."""
        partes = [AVISO_DE_CONSELHO] if self.avisa_conselho else []
        if not self.fatos:
            return "\n\n".join([*partes, SEM_FATO])

        principal = self.fatos[0]
        if self.origem is Origem.MODELO:
            partes.append(self.prosa.strip())
        partes.append(f"Medido: {principal.valor}. {_maiuscula(principal.leitura)}")
        partes.append(f"Fonte: {principal.fonte}.\nLimitação: {principal.limite}.")
        return "\n\n".join(partes)


def _maiuscula(frase: str) -> str:
    frase = frase.strip()
    return frase[:1].upper() + frase[1:] + ("" if frase.endswith((".", "!", "?")) else ".")
