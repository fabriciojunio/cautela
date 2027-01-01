"""O que o agente pode afirmar.

Um fato não é um texto solto: é um número que saiu de um experimento, com a base
de onde veio, a limitação declarada e o jeito de reproduzir. O modelo de
linguagem nunca cria um fato, só redige em volta do que o acervo entrega.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields


class FatoIncompleto(ValueError):
    """Faltou uma das partes que precisam acompanhar o número."""


@dataclass(frozen=True)
class Fato:
    """Um número medido, com tudo que precisa andar junto dele."""

    chave: str
    """Identificador estável, no formato assunto:detalhe."""

    pergunta: str
    """A pergunta que este fato responde, escrita como alguém perguntaria."""

    valor: str
    """O número já formatado. Texto, e não float, porque a unidade faz parte dele."""

    leitura: str
    """O que o número quer dizer, em uma frase."""

    fonte: str
    """Nome da base e recorte, nunca "estudos mostram"."""

    limite: str
    """A limitação declarada. Fato sem limite não entra no acervo."""

    reproduzir: str
    """Comando que refaz o número."""

    termos: str = ""
    """Outras palavras que as pessoas usam para o mesmo assunto. Só serve à busca."""

    def __post_init__(self) -> None:
        for campo in fields(self):
            if campo.name != "termos" and not str(getattr(self, campo.name)).strip():
                raise FatoIncompleto(f"fato {self.chave or '(sem chave)'} sem {campo.name}")

    def como_contexto(self) -> str:
        """O bloco entregue ao modelo, e a única origem de número que o auditor aceita."""
        return (
            f"PERGUNTA: {self.pergunta}\n"
            f"RESPOSTA MEDIDA: {self.valor}\n"
            f"LEITURA: {self.leitura}\n"
            f"FONTE: {self.fonte}\n"
            f"LIMITAÇÃO: {self.limite}\n"
        )

    def como_registro(self) -> dict[str, str]:
        return asdict(self)
