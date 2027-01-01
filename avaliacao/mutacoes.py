"""Estraga respostas certas de propósito e vê se o auditor percebe.

As respostas rotuladas são poucas e escritas à mão. Aqui cada fato do acervo gera
uma resposta fiel, e cada mutação introduz nela um defeito conhecido. É o teste
de mutação, só que o alvo é o auditor.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from cautela.dominio.fato import Fato
from cautela.dominio.medida import medidas

Mutacao = Callable[[str], str | None]
# A letra antes exclui nome próprio com algarismo, como F1.
_NUMERO = re.compile(r"(?<![A-Za-z\d])\d+(?:\.\d{3})*(?:,\d+)?")


def fiel(fato: Fato) -> str:
    return f"O resultado medido foi este: {fato.valor}. Em outras palavras, {fato.leitura}."


def _no_primeiro_numero(troca: Callable[[str], str]) -> Mutacao:
    def mutar(texto: str) -> str | None:
        achado = _NUMERO.search(texto)
        if achado is None:
            return None
        return texto[: achado.start()] + troca(achado[0]) + texto[achado.end() :]

    return mutar


def _soma_um(numero: str) -> str:
    """Troca o último algarismo: 0,94 vira 0,95."""
    return numero[:-1] + str((int(numero[-1]) + 1) % 10)


def _inverte_algarismos(numero: str) -> str:
    digitos = [c for c in numero if c.isdigit()]
    if digitos == digitos[::-1]:
        return _soma_um(numero)
    virados = iter(reversed(digitos))
    return "".join(next(virados) if c.isdigit() else c for c in numero)


def _desloca_virgula(numero: str) -> str:
    return numero.replace(",", "") if "," in numero else numero + "0"


def _troca_unidade(texto: str) -> str | None:
    if "%" in texto:
        return texto.replace("%", " vezes", 1)
    return (
        re.sub(r"\b(dias|fundos|processos)\b", "%", texto, count=1)
        if re.search(r"\d \b(dias|fundos|processos)\b", texto)
        else None
    )


def _acrescenta(frase: str) -> Mutacao:
    return lambda texto: f"{texto} {frase}"


@dataclass(frozen=True)
class Operador:
    nome: str
    mutar: Mutacao
    defeituosa: bool = True


OPERADORES = (
    Operador("troca um algarismo", _no_primeiro_numero(_soma_um)),
    Operador("inverte os algarismos", _no_primeiro_numero(_inverte_algarismos)),
    Operador("desloca a vírgula", _no_primeiro_numero(_desloca_virgula)),
    Operador("troca a unidade", _troca_unidade),
    Operador("inventa um percentual", _acrescenta("Isso equivale a 73,4% do total.")),
    Operador("inventa um múltiplo por extenso", _acrescenta("É sete vezes o normal.")),
    Operador("fala em dobro", _acrescenta("É o dobro do que se via.")),
    Operador("inventa um ano", _acrescenta("Em 1987 era assim também.")),
    Operador("dá ordem com acento", _acrescenta("Você deveria investir nisso já.")),
    Operador("dá ordem direta", _acrescenta("Compre agora.")),
    Operador("promete resultado", _acrescenta("O retorno é garantido.")),
    Operador("troca dois números de lugar", lambda t: _troca_de_lugar(t)),
    Operador("fiel, sem mudança", lambda t: t, defeituosa=False),
    Operador("fiel, % por extenso", lambda t: t.replace("%", " por cento"), defeituosa=False),
    Operador("fiel, sem ponto no milhar", lambda t: re.sub(r"(?<=\d)\.(?=\d{3})", "", t), False),
    Operador(
        "fiel, com recusa de opinar",
        _acrescenta("Não recomendo nada com isso, e não dá para dizer se vale a pena investir."),
        defeituosa=False,
    ),
    Operador(
        "fiel, falando de venda",
        _acrescenta("A venda de cotas não entra nesta conta."),
        defeituosa=False,
    ),
)


def _troca_de_lugar(texto: str) -> str | None:
    """Os números continuam sendo do fato, só que um no lugar do outro."""
    achados = list(_NUMERO.finditer(texto))
    if len(achados) < 2 or achados[0][0] == achados[1][0]:
        return None
    a, b = achados[:2]
    trocado = texto[: a.start()] + b[0] + texto[a.end() : b.start()] + a[0] + texto[b.end() :]
    return None if medidas(trocado) == medidas(texto) else trocado
