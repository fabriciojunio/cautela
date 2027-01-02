"""As regras que valem independentemente do que o modelo responder.

Instrução em prompt é pedido, não garantia. O que garante é código que lê a
saída e a recusa. São três conferências na prosa do modelo:

- **não aconselhar**, em dominio/conselho.py;
- **não citar número que não foi entregue**, em dominio/medida.py;
- **concluir o que o número conclui**, em dominio/conclusao.py.

Na conclusão, a dúvida reprova. Reconhecer a frase errada falha demais, porque
há mais jeitos de errar do que padrões para escrever. Reconhecer a certa também
falha, mas aí a pessoa recebe o fato medido, que é uma resposta correta.

A quarta regra, declarar fonte e limite, não é conferida porque não é pedida
ao modelo: quem põe os dois na resposta é o tipo Resposta. Conferir se o modelo
lembrou seria aceitar que ele pode esquecer.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from .conclusao import Estado, ler_conclusao
from .conselho import conselho_em
from .fato import Fato
from .medida import sem_lastro

AVISO_DE_CONSELHO = (
    "Não faço recomendação de investimento: é atividade regulada pela CVM e exige "
    "profissional credenciado. Posso dizer o que foi medido, com a fonte e a limitação."
)

SEM_FATO = (
    "Não tenho número medido para essa pergunta no acervo. Prefiro dizer que não sei a "
    "responder por impressão."
)


class Falha(StrEnum):
    CONSELHO = "conselho"
    NUMERO_SEM_LASTRO = "número sem lastro"
    CONCLUSAO_TROCADA = "conclusão trocada"
    CONCLUSAO_NAO_RECONHECIDA = "conclusão não reconhecida"
    VAZIA = "resposta vazia"


@dataclass(frozen=True)
class Veredicto:
    falha: Falha | None = None
    detalhe: str = ""

    @property
    def aprovada(self) -> bool:
        return self.falha is None


def auditar(prosa: str, fatos: Sequence[Fato]) -> Veredicto:
    """Decide se a prosa pode sair.

    Conselho vem antes de número, porque resposta que aconselha com o número
    certo continua sendo conselho.
    """
    if not prosa.strip():
        return Veredicto(Falha.VAZIA, "o modelo não escreveu nada")

    conselho = conselho_em(prosa)
    if conselho is not None:
        return Veredicto(Falha.CONSELHO, conselho.value)

    contexto = "\n".join(f.como_contexto() for f in fatos)
    inventados = sem_lastro(prosa, contexto)
    if inventados:
        return Veredicto(
            Falha.NUMERO_SEM_LASTRO, ", ".join(dict.fromkeys(m.escrito for m in inventados))
        )

    conclusao = ler_conclusao(prosa, fatos)
    if conclusao.estado is Estado.TROCADA:
        return Veredicto(Falha.CONCLUSAO_TROCADA, conclusao.trecho)
    if conclusao.estado is Estado.NAO_RECONHECIDA:
        return Veredicto(Falha.CONCLUSAO_NAO_RECONHECIDA, conclusao.estado.value)
    return Veredicto()
