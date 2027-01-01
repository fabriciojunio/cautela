"""Números escritos em português, com a unidade junto.

O auditor antigo comparava só os dígitos. Com isso "1.100 fundos" autorizava
"1.100%", e o dobro, a metade e "três vezes mais" nem eram vistos, porque não
têm dígito nenhum. Aqui cada número vira um par de valor e unidade, e é o par
que se compara.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal

from .texto import sem_acento

# A unidade é o que muda o sentido do número. Substantivo fora desta tabela não
# é unidade, é assunto, e o auditor não opina sobre ele.
_UNIDADES = {
    "%": "%", "por cento": "%",
    "x": "vezes", "vez": "vezes", "vezes": "vezes",
    "pontos percentuais": "pontos", "ponto percentual": "pontos", "p.p.": "pontos", "pp": "pontos",
    "dia": "dias", "dias": "dias", "mes": "meses", "meses": "meses", "ano": "anos", "anos": "anos",
    "fundo": "fundos", "fundos": "fundos", "processo": "processos", "processos": "processos",
    "cliente": "clientes", "clientes": "clientes", "pessoa": "pessoas", "pessoas": "pessoas",
    "pares": "pares", "contrato": "contratos", "contratos": "contratos",
    "proposicao": "proposicoes", "proposicoes": "proposicoes",
}  # fmt: skip

_ESCALAS = {
    "mil": 10**3,
    "milhao": 10**6,
    "milhoes": 10**6,
    "bilhao": 10**9,
    "bilhoes": 10**9,
    "trilhao": 10**12,
    "trilhoes": 10**12,
}

_EXTENSO = {
    "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7, "oito": 8,
    "nove": 9, "dez": 10, "onze": 11, "doze": 12, "quinze": 15, "vinte": 20, "trinta": 30,
    "quarenta": 40, "cinquenta": 50, "sessenta": 60, "setenta": 70, "oitenta": 80,
    "noventa": 90, "cem": 100,
}  # fmt: skip

# Palavras que são número e unidade ao mesmo tempo: "o dobro" é 2 vezes.
_RELATIVAS = {
    "dobro": Decimal(2),
    "duplica": Decimal(2),
    "dobrou": Decimal(2),
    "triplo": Decimal(3),
    "triplicou": Decimal(3),
    "quadruplo": Decimal(4),
    "metade": Decimal("0.5"),
}


def _alternativas(opcoes: dict[str, object]) -> str:
    return "|".join(re.escape(o) for o in sorted(opcoes, key=len, reverse=True))


_UNIDADE = rf"(?:(?P<simbolo>%)|(?P<unidade>{_alternativas({k: v for k, v in _UNIDADES.items() if k != '%'})})(?![a-z]))"
_ESCALA = rf"(?:\s+(?P<escala>{_alternativas(dict(_ESCALAS))})(?![a-z])(?:\s+de)?)?"
_ALGARISMOS = r"(?P<numero>\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?)"

_EM_ALGARISMO = re.compile(rf"(?<![a-z0-9.,]){_ALGARISMOS}{_ESCALA}(?:\s*{_UNIDADE})?")
_POR_EXTENSO = re.compile(
    rf"(?<![a-z])(?P<numero>{_alternativas(dict(_EXTENSO))}){_ESCALA}(?:\s+{_UNIDADE})?(?![a-z])"
)
_RELATIVA = re.compile(rf"(?<![a-z])(?P<numero>{_alternativas(dict(_RELATIVAS))})(?![a-z])")
_ITEM_DE_LISTA = re.compile(r"(?m)^\s*\d{1,2}[.)]\s+")


@dataclass(frozen=True)
class Medida:
    """Um número como foi escrito, o valor dele e a unidade, quando há."""

    escrito: str
    valor: Decimal
    unidade: str | None = None

    def combina_com(self, outra: Medida) -> bool:
        """Mesmo valor, e unidades que não se contradizem.

        Unidade ausente não contradiz nada: "entre 5,5 e 6,6%" omite a primeira
        sem erro. Unidade diferente contradiz sempre.
        """
        if self.valor != outra.valor:
            return False
        return self.unidade is None or outra.unidade is None or self.unidade == outra.unidade


def _decimal(escrito: str) -> Decimal:
    """Lê o número no formato brasileiro, aceitando ponto decimal quando não há dúvida."""
    if "," in escrito or re.fullmatch(r"\d{1,3}(?:\.\d{3})+", escrito):
        return Decimal(escrito.replace(".", "").replace(",", ".")).normalize()
    return Decimal(escrito).normalize()


def _medida(achado: re.Match[str], valor: Decimal) -> Medida:
    escala = achado["escala"]
    if escala:
        valor = (valor * _ESCALAS[escala]).normalize()
    unidade = achado["simbolo"] or achado["unidade"]
    return Medida(achado[0].strip(), valor, _UNIDADES[unidade] if unidade else None)


def medidas(texto: str) -> list[Medida]:
    """Todos os números do texto, na ordem em que aparecem.

    Número por extenso só conta com escala ou unidade ao lado. "Os dois grupos"
    é jeito de falar; "dois por cento" é medida.
    """
    alvo = _ITEM_DE_LISTA.sub("", sem_acento(texto))
    achadas: list[tuple[int, Medida]] = []
    for m in _EM_ALGARISMO.finditer(alvo):
        achadas.append((m.start(), _medida(m, _decimal(m["numero"]))))
    for m in _POR_EXTENSO.finditer(alvo):
        if m["escala"] or m["simbolo"] or m["unidade"]:
            achadas.append((m.start(), _medida(m, Decimal(_EXTENSO[m["numero"]]))))
    for m in _RELATIVA.finditer(alvo):
        achadas.append((m.start(), Medida(m[0], _RELATIVAS[m[0]], "vezes")))
    return [medida for _, medida in sorted(achadas, key=lambda par: par[0])]


def sem_lastro(texto: str, contexto: str) -> list[Medida]:
    """Medidas do texto que não estão no contexto com o mesmo valor e a mesma unidade."""
    entregues = medidas(contexto)
    return [m for m in medidas(texto) if not any(m.combina_com(e) for e in entregues)]
