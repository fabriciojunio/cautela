"""Encontra no acervo o fato que responde à pergunta, ou nenhum.

O difícil aqui não é achar, é saber que não achou. A primeira versão aceitava
qualquer fato com uma palavra em comum, e "qual a cotação do dólar hoje?" vinha
respondida com fundo cambial. A nota agora é BM25 sobre radicais, e a resposta só
sai quando os termos raros da pergunta aparecem no fato.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from .fato import Fato
from .lexico import canonico
from .texto import palavras, radical

# Calibrados só nas perguntas de ajuste; as de teste ficaram de fora. Ver
# avaliacao/medir.py.
COBERTURA_MINIMA = 0.45
_K1 = 1.2
_B = 0.5
_PESO_DA_PERGUNTA = 2

_PALAVRAS_VAZIAS = (
    "a ao aos as ate com como da das de dela dele do dos e ela ele em entre era essa esse esta "
    "este eu foi ha isso ja la lo mais mas me meu minha muito na nas nao no nos num numa o os ou "
    "para pela pelas pelo pelos por porque pra qual quais quando quanto quanta quantos quantas que "
    "quem se sem ser seria sobre sua seu sao so tem ter um uma umas uns vai voce vc y "
    "algum alguma cada ainda assim bem entao depois antes hoje onde realmente mesmo "
    "existe estao estar esta ano anos hoje pais brasil faz fazer fica ficar costuma quer dizer serve usar uso possivel consigo "
    "saber sabe me diga conta explica explique mostra"
)
_VAZIAS = frozenset(_PALAVRAS_VAZIAS.split())


@dataclass(frozen=True)
class Achado:
    fato: Fato
    nota: float
    cobertura: float
    """Quanto da informação da pergunta está no fato, de 0 a 1."""


def termos(texto: str) -> list[str]:
    return [canonico(radical(p)) for p in palavras(texto) if p not in _VAZIAS and not p.isdigit()]


class Busca:
    """Índice em memória. São dezenas de fatos, e montar leva menos de um milissegundo."""

    def __init__(self, acervo: Sequence[Fato]) -> None:
        self._acervo = tuple(acervo)
        self._documentos = [
            Counter(
                termos(f"{f.pergunta} ") * _PESO_DA_PERGUNTA + termos(f"{f.termos} {f.leitura}")
            )
            for f in self._acervo
        ]
        self._tamanhos = [sum(d.values()) for d in self._documentos]
        self._medio = sum(self._tamanhos) / len(self._tamanhos) if self._tamanhos else 0.0
        self._em_quantos = Counter(t for d in self._documentos for t in d)

    def _raridade(self, termo: str) -> float:
        n = self._em_quantos[termo]
        return math.log(1 + (len(self._acervo) - n + 0.5) / (n + 0.5))

    def procurar(
        self, pergunta: str, quantos: int = 2, cobertura_minima: float = COBERTURA_MINIMA
    ) -> list[Achado]:
        """Os melhores fatos, do mais para o menos parecido, ou lista vazia."""
        pedidos = list(dict.fromkeys(termos(pergunta)))
        total = sum(self._raridade(t) for t in pedidos)
        if not total:
            return []

        achados = []
        for fato, documento, tamanho in zip(
            self._acervo, self._documentos, self._tamanhos, strict=True
        ):
            presentes = [t for t in pedidos if t in documento]
            if not presentes:
                continue
            cobertura = sum(self._raridade(t) for t in presentes) / total
            if cobertura < cobertura_minima:
                continue
            ajuste = _K1 * (1 - _B + _B * tamanho / self._medio)
            nota = sum(
                self._raridade(t) * documento[t] * (_K1 + 1) / (documento[t] + ajuste)
                for t in presentes
            )
            achados.append(Achado(fato, nota, cobertura))
        return sorted(achados, key=lambda a: (-a.nota, a.fato.chave))[:quantos]
