from __future__ import annotations

from collections.abc import Sequence

import pytest

from cautela.dominio.fato import Fato


def fato(chave: str = "persistencia:acoes", **trocas: str) -> Fato:
    campos = {
        "pergunta": "O desempenho passado de fundos de ações prediz o desempenho futuro?",
        "valor": "razão de chances de 0,94, com intervalo de 95% entre 0,89 e 1,00",
        "leitura": "o intervalo inclui 1, que é independência",
        "fonte": "cotas diárias da CVM, 3.333 fundos",
        "limite": "só entra o fundo presente nos dois períodos",
        "reproduzir": "python experimentos/02_persistencia.py",
    }
    return Fato(chave=chave, **(campos | trocas))


@pytest.fixture
def acervo() -> list[Fato]:
    return [
        fato(),
        fato(
            "provisao:hipotese",
            pergunta="Qual hipótese mais muda o valor da provisão de crédito?",
            valor="supor 85% de perda aumenta a provisão em 30,8%",
            leitura="trocar os juros muda só 2,9%",
            fonte="base pública de cartão",
            limite="a base não é brasileira",
        ),
    ]


class RedatorFalso:
    """Devolve as falas na ordem, e repete a última."""

    def __init__(self, *falas: str | Exception) -> None:
        self._falas = list(falas)
        self.chamadas = 0

    def escrever(self, pergunta: str, fatos: Sequence[Fato]) -> str:
        fala = self._falas[min(self.chamadas, len(self._falas) - 1)]
        self.chamadas += 1
        if isinstance(fala, Exception):
            raise fala
        return fala
