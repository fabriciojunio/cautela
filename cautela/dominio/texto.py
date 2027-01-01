"""Normalização de texto em português, usada pela busca e pelo auditor.

Tudo que compara texto neste projeto passa por aqui. A razão é um defeito que
ficou meses escondido: as regras do auditor foram escritas sem acento, e a
resposta do modelo vem com acento. "voce deveria comprar" era barrada e "você
deveria comprar" passava.
"""

from __future__ import annotations

import re
import unicodedata

_FIM_DE_FRASE = re.compile(r"(?<=[.!?;])\s+(?=\S)|\n+")
_PALAVRA = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")

# O radical é grosseiro de propósito: primeiro o plural vira singular, depois a
# terminação sai. Uma tabela pequena dá para conferir de olho, e é o que basta
# para juntar "provisão", "provisões" e "provisionar".
_PLURAIS = (
    ("oes", "ao"), ("aes", "ao"), ("ais", "al"), ("eis", "el"), ("ois", "ol"),
    ("ns", "m"), ("res", "r"), ("zes", "z"), ("s", ""),
)  # fmt: skip
_TERMINACOES = (
    "amento", "imento", "ionar", "mente", "acao", "icao", "ador", "ante", "ente", "ivo", "iva",
    "ado", "ada", "ido", "ida", "ando", "endo", "indo", "ar", "er", "ir", "ao", "am", "em",
    "a", "e", "o",
)  # fmt: skip
_MENOR_RADICAL = 3


def sem_acento(texto: str) -> str:
    """Minúsculas e sem diacrítico, para a comparação não depender de quem digitou."""
    decomposto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in decomposto if not unicodedata.combining(c)).lower()


def frases(texto: str) -> list[str]:
    """Parte o texto em frases.

    O corte exige espaço depois da pontuação, senão "4.118 processos" viraria
    duas frases e o número se perderia.
    """
    return [parte.strip() for parte in _FIM_DE_FRASE.split(texto) if parte.strip()]


def palavras(texto: str) -> list[str]:
    return _PALAVRA.findall(sem_acento(texto))


def radical(palavra: str) -> str:
    """Singular sem terminação, desde que sobre um radical reconhecível."""
    for plural, singular in _PLURAIS:
        if palavra.endswith(plural) and len(palavra) - len(plural) >= 2:
            palavra = palavra[: -len(plural)] + singular
            break
    for fim in _TERMINACOES:
        if palavra.endswith(fim) and len(palavra) - len(fim) >= _MENOR_RADICAL:
            return palavra[: -len(fim)]
    return palavra
