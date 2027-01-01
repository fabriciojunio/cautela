"""Tira da pergunta o que identifica uma pessoa antes de ela sair do processo.

A pergunta vai para o provedor do modelo e para o painel de observabilidade, e
nenhum dos dois precisa de CPF para explicar inadimplência. A regra pega o
formato comum, não todo dado pessoal: nome e endereço passam.
"""

from __future__ import annotations

import re

_PADROES = (
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[e-mail]"),
    (re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b"), "[CPF]"),
    (re.compile(r"\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b"), "[CNPJ]"),
    (re.compile(r"\b(?:\d{4}[ -]?){3}\d{4}\b"), "[cartão]"),
    (re.compile(r"(?<!\d)(?:\+?55 ?)?\(?\d{2}\)? ?9?\d{4}[- ]?\d{4}(?!\d)"), "[telefone]"),
)


def mascarar(texto: str) -> str:
    for padrao, troca in _PADROES:
        texto = padrao.sub(troca, texto)
    return texto
