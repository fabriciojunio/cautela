"""Confere se a prosa conclui o que o número conclui.

O auditor de número aceita "os campeões renderam mais: 13,7% contra 10,1%",
porque os dois números são do fato. Só que 13,7% é dos piores. É o erro mais
convincente que um modelo comete: tudo confere, menos o que a frase quer dizer.

Não há aqui um modelo que entende texto. Cada fato traz a conclusão em duas
formas que dá para conferir por código, e as duas saem do próprio número:

- **sentido**, a direção: "repete=não", "tendência=alta", "efeito=incerto";
- **grupos**, quem tem qual número: "melhores=10,1%; piores=13,7%".

Este módulo só diz em que estado a prosa está. Quem decide o que fazer com a
frase que nenhum padrão reconhece é dominio/politica.py.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from enum import StrEnum

from .fato import Fato
from .texto import frases, sem_acento

_NUMERO = re.compile(r"(?<![a-z\d,.])\d+(?:\.\d{3})*(?:,\d+)?")
_FIM_DE_ORACAO = re.compile(r"[,;:](?=\s)|\b(?:mas|porem|so que|embora|ainda que|porque|ja que)\b")

# Em português a negação não se cancela: "não fez ninguém repetir" nega uma vez
# só. O que inverte de verdade é "deixar de".
_NEGACAO = re.compile(r"\b(?:nao|nem|nunca|jamais|sem|ninguem|nenhum|nenhuma)\b")
_INVERSAO = re.compile(r"\bdeix\w+ de\b")

# A frase conta o que os outros acham, ou diz até onde o número não vai.
_NAO_AFIRMA = re.compile(
    r"\b(?:parece|intuitiv\w+|dizem|muita gente|senso comum|mito|se imagina|seria de esperar)\b"
    r"|\bnao (?:garante|prova|significa|quer dizer|promete|assegura|e garantia)\b"
)
_DUVIDA = re.compile(
    r"\bnao (?:da|permite|se distingue|distingue|ha como|ha (?:evidencia|prova|sinal)|e possivel"
    r"|foi possivel|prova|consegue)\b|\binconclusiv\w+|\bincert\w+|\bsem (?:evidencia|prova)\b"
)


@dataclass(frozen=True)
class _Eixo:
    """As duas direções que uma frase pode afirmar sobre o mesmo assunto."""

    de: str
    ate: str
    padrao_de: re.Pattern[str]
    padrao_ate: re.Pattern[str]


def _eixo(de: str, padrao_de: str, ate: str, padrao_ate: str) -> _Eixo:
    return _Eixo(de, ate, re.compile(rf"\b(?:{padrao_de})"), re.compile(rf"\b(?:{padrao_ate})"))


_NUNCA = r"(?!)"
_EIXOS = {
    "repete": _eixo(
        "sim",
        r"repet\w+|persist\w+|prediz\w*|prever\b|previsive\w+|antecip\w+|bom indicador"
        r"|(?:continu|segu)\w+ (?:indo |a ficar )?(?:bem|nela|no topo|na frente|acima)"
        r"|serv\w+ (?:de guia|para prever)|inform\w+|diz\w* (?:muito|algo|alguma coisa|nada)"
        r"|ajud\w+ (?:a|em)\b",
        "não",
        r"independe\w*|independencia|aleatori\w+|(?:por|ao|e) acaso|mud\w+ por completo"
        r"|cai\w* para baixo|embaralh\w+",
    ),
    "tendência": _eixo(
        "alta",
        r"subi\w*|sobe\w*|aument\w+|cresc\w+|(?:em|houve) alta|avanc\w+|piorou|pioraram",
        "baixa",
        r"cai\w*|(?:em|houve|uma) queda|recu(?:ou|aram|o)\b|diminu\w+|baix(?:ou|aram)"
        r"|melhor(?:ou|aram)|derrub\w+|encolh\w+|segur(?:ou|aram)|pag\w+ melhor",
    ),
    "melhora": _eixo(
        "sim",
        r"melhor(?:a|ou|am|aram)\b|ajud\w+|justific\w+|compens\w+|aument\w+|acert\w+ mais"
        r"|faz\w* diferenca",
        "não",
        _NUNCA,
    ),
    "muda": _eixo(
        "sim",
        r"mud\w+|alter\w+|influenci\w+|afet\w+|faz\w* diferenca|tem (?:efeito|impacto)",
        "não",
        r"tanto faz|indiferente|irrelevante",
    ),
    "tamanho": _eixo("maior", _NUNCA, "menor", r"menor|diminu\w+|reduz\w*|encolh\w+|cai\w*"),
    "certeza": _eixo("sim", r"sempre|toda vez|garant\w+|com certeza|infalive\w+", "não", _NUNCA),
    "alcance": _eixo(
        "todos",
        r"(?:quase )?tod[oa]s? (?:o|os) (?:mercado|fundos)|mercado (?:todo|inteiro)|a maioria",
        "parte",
        _NUNCA,
    ),
}

# Efeito incerto não é um lado: errado é afirmar qualquer um deles.
_INCERTO = "efeito=incerto"
_AFIRMA_EFEITO = re.compile(
    r"\b(?:derrub\w+|reduz\w*|diminu\w+|prejudic\w+|corro\w+|melhor(?:a|ou)\b|aument\w+|tira\b"
    r"|rend\w+ (?:menos|mais)|nao (?:tem|faz|muda|influencia|afeta|importa)|nenhum efeito"
    r"|provad\w+|comprov\w+|confirm\w+)"
)


@dataclass(frozen=True)
class _Par:
    """Dois grupos comparados, com os nomes que as pessoas usam para cada um."""

    nomes: dict[str, re.Pattern[str]]
    ganha: str = ""
    """"maior" ou "menor": que número é o do vencedor. Vazio quando não há vencedor."""


def _par(ganha: str = "", **nomes: str) -> _Par:
    return _Par({n: re.compile(rf"\b(?:{p})\b") for n, p in nomes.items()}, ganha)


_PARES = (
    _par(
        "maior",
        melhores=r"(?<!rendeu )(?<!renderam )melhor(?:es)?|campeoes|campeao|topo|de cima"
        r"|vencedor\w*|(?:foi|foram|ido) bem",
        piores=r"(?<!rendeu )(?<!renderam )pior(?:es)?|de baixo|no fim|ultim[ao]s|(?:foi|foram|ido) mal"
        r"|lanternas?",
    ),
    _par("maior", escore=r"escore|scorecard", árvores=r"arvores?|boosting"),
    _par("maior", palavra=r"busca|palavras?|palavra-chave", modelo=r"modelo"),
    _par("menor", previsão=r"modelo|previsao", repetir=r"repet\w+|palpite|taxa de hoje"),
    _par(famílias=r"familias?", empresas=r"empresas?"),
    _par(em_dia=r"em dia|pontua(?:l|is)", atraso=r"(?:em )?atras(?:o|ad[oa]s?)"),
    _par(
        sem_contato=r"nao (?:receb\w+|tev\w+|tiveram)(?: o)? contato|sem contato|nao contatad[oa]s?",
        com_contato=r"(?<!nao )receb\w+(?: o)? contato|com contato|(?<!nao )contatad[oa]s?",
    ),
    _par(
        encerrados=r"encerrad[oa]s?|terminad[oa]s?|concluid[oa]s?|finalizad[oa]s?",
        todos=r"(?:cert[oa]|corret[oa])(?! nao)|ainda correm|em andamento|todos os processos",
    ),
    _par(perda=r"perda|cobranca|lgd|recuperacao", juros=r"juros"),
)

_MAIS = re.compile(
    r"\b(?:rend|err|acert|agi|dev|dur|pes|mex|classific|deu|deram|tev|tem|ganh)\w*(?: \w+)? mais\b"
    r"|\bque mais (?:pesa|mexe|muda|rende)\b|\b(?:e|foi|chance|fica|ficou) maior\b"
)
_MENOS = re.compile(
    r"\b(?:rend|err|acert|agi|dev|dur|pes|mex|classific|deu|deram|tev|tem)\w*(?: \w+)? menos\b"
    r"|\b(?:e|foi|chance|fica|ficou) menor\b"
)
_VENCE = re.compile(r"\b(?:super(?:a|ou|am|aram)|venc\w+|na frente|ganh\w+ d\w+)\b")
_PERDE = re.compile(r"\b(?:atras|para tras|perd(?:e|eu|em|eram) (?:de|d[ao]s?|para))\b")
_EMPATA = re.compile(r"\b(?:empat\w+|iguais|mesmo (?:resultado|desempenho|acerto))\b")


class Estado(StrEnum):
    """O que dá para dizer da conclusão de uma prosa."""

    FIEL = "conclui o que o número conclui"
    TROCADA = "conclui o contrário do número"
    NAO_RECONHECIDA = "nenhuma frase diz o que o número conclui"
    SEM_CONCLUSAO = "o fato não tem conclusão conferível"


@dataclass(frozen=True)
class Conclusao:
    estado: Estado
    trecho: str = ""
    """O que levou à recusa. Vazio quando não houve."""


@dataclass(frozen=True)
class _Lida:
    """O que uma conferência achou numa frase."""

    contra: str | None = None
    confirma: bool = False


class ConclusaoDesconhecida(ValueError):
    """O fato traz um sentido ou um grupo que este módulo não sabe conferir."""


def _campos(texto: str) -> dict[str, str]:
    pares = (parte.partition("=") for parte in texto.split(";") if parte.strip())
    return {nome.strip(): valor.strip() for nome, _, valor in pares}


def _valor(numero: str) -> float:
    return float(numero.replace(".", "").replace(",", "."))


def conferivel(fato: Fato) -> bool:
    """Diz se o fato tem conclusão conferida, e recusa a que ninguém confere."""
    for nome, valor in _campos(fato.sentido).items():
        eixo = _EIXOS.get(nome)
        if f"{nome}={valor}" != _INCERTO and (eixo is None or valor not in (eixo.de, eixo.ate)):
            raise ConclusaoDesconhecida(f"{fato.chave}: {nome}={valor}")
    grupos = _campos(fato.grupos)
    if grupos and _par_de(grupos) is None:
        raise ConclusaoDesconhecida(f"{fato.chave}: {', '.join(grupos)}")
    return bool(fato.sentido or grupos)


def _par_de(grupos: dict[str, str]) -> _Par | None:
    return next((p for p in _PARES if p.nomes.keys() == grupos.keys()), None)


def _negada(oracao: str, ate: int) -> bool:
    antes = oracao[:ate]
    return bool(_NEGACAO.search(antes)) is not bool(len(_INVERSAO.findall(antes)) % 2)


def _oracoes(frase: str) -> Iterator[str]:
    inicio = 0
    for corte in _FIM_DE_ORACAO.finditer(frase):
        yield frase[inicio : corte.start()]
        inicio = corte.end()
    yield frase[inicio:]


def _afirmados(frase: str, eixo: _Eixo) -> dict[str, str]:
    """Cada direção que a frase afirma, com o trecho que a afirma."""
    ditos: dict[str, str] = {}
    for oracao in _oracoes(frase):
        if _NAO_AFIRMA.search(oracao):
            continue
        for padrao, direto, inverso in (
            (eixo.padrao_de, eixo.de, eixo.ate),
            (eixo.padrao_ate, eixo.ate, eixo.de),
        ):
            for achado in padrao.finditer(oracao):
                lado = inverso if _negada(oracao, achado.start()) else direto
                ditos.setdefault(lado, achado[0])
    return ditos


def _ler_sentido(frase: str, fatos: Sequence[Fato]) -> _Lida:
    aceitos: dict[str, set[str]] = {}
    for fato in fatos:
        for nome, valor in _campos(fato.sentido).items():
            aceitos.setdefault(nome, set()).add(valor)
    confirma = False
    for nome, valores in aceitos.items():
        if nome == "efeito":
            achado, duvida = _AFIRMA_EFEITO.search(frase), _DUVIDA.search(frase)
            if achado and not duvida:
                return _Lida(f"afirma efeito incerto ({achado[0]})")
            confirma = confirma or bool(duvida)
            continue
        for lado, trecho in _afirmados(frase, _EIXOS[nome]).items():
            if lado not in valores:
                return _Lida(f"{nome}={lado} ({trecho})")
            confirma = True
    return _Lida(confirma=confirma)


_Marca = tuple[int, str]
"""Posição na frase e nome do grupo."""


def _sem_repetir(marcas: list[_Marca]) -> list[_Marca]:
    em_ordem = sorted(marcas)
    return [m for i, m in enumerate(em_ordem) if i == 0 or em_ordem[i - 1][1] != m[1]]


def _emparelhar(nomes: list[_Marca], donos: list[_Marca]) -> Iterator[tuple[str, str]]:
    """Junta cada nome ao número que a frase dá a ele.

    Com dois nomes, a ordem é a mesma dos números: "A 10 e B 20", "10 de A e 20
    de B", "A e B, 10 e 20". Com um nome só, é o número logo antes dele, e na
    falta desse, o primeiro depois: "10 e 20 em B", "B rendeu 20, contra 10".
    """
    if len(nomes) == 1 and donos:
        onde, nome = nomes[0]
        antes = [d for d in donos if d[0] < onde]
        yield nome, (antes[-1] if antes else donos[0])[1]
        return
    yield from ((n[1], d[1]) for n, d in zip(nomes, donos, strict=False))


def _sujeito(frase: str, nomes: list[_Marca], ate: int) -> str | None:
    """Quem rendeu mais, ou menos: o primeiro nome da oração, ou o da frase."""
    inicio = max((c.end() for c in _FIM_DE_ORACAO.finditer(frase, 0, ate)), default=0)
    na_frase = [n for onde, n in nomes if onde < ate]
    na_oracao = [n for onde, n in nomes if inicio <= onde < ate]
    return next(iter(na_oracao or na_frase), None)


def _ler_grupos(frase: str, fato: Fato) -> _Lida:
    grupos = _campos(fato.grupos)
    par = _par_de(grupos)
    if par is None:
        return _Lida()
    valores = {nome: _valor(_NUMERO.findall(v)[0]) for nome, v in grupos.items()}
    primeiro, segundo = valores
    if valores[primeiro] == valores[segundo]:
        return _Lida()
    outro = {primeiro: segundo, segundo: primeiro}
    nomes = _sem_repetir([(m.start(), n) for n, p in par.nomes.items() for m in p.finditer(frase)])
    donos = _sem_repetir(
        [
            (m.start(), n)
            for m in _NUMERO.finditer(frase)
            for n, v in valores.items()
            if _valor(m[0]) == v
        ]
    )
    confirma = False
    for nome, dono in _emparelhar(nomes, donos):
        if nome != dono:
            return _Lida(f"número de {dono} atribuído a {nome}")
        confirma = True

    def maior(nome: str) -> bool:
        return valores[nome] > valores[outro[nome]]

    for padrao, diz_maior in ((_MAIS, True), (_MENOS, False), (_VENCE, True), (_PERDE, False)):
        if padrao in (_VENCE, _PERDE):
            if not par.ganha:
                continue
            diz_maior = diz_maior is (par.ganha == "maior")
        for achado in padrao.finditer(frase):
            sujeito = _sujeito(frase, nomes, achado.start())
            if sujeito is None:
                continue
            if (maior(sujeito) is diz_maior) is _negada(frase, achado.start()):
                return _Lida(f"{sujeito}: {achado[0]}")
            confirma = True
    empate = _EMPATA.search(frase)
    if empate and not _negada(frase, empate.start()):
        return _Lida(f"iguala {primeiro} e {segundo}")
    return _Lida(confirma=confirma)


def _de_quem_fala(frase: str, fatos: Sequence[Fato]) -> list[Fato]:
    """Os fatos citados na frase, pelo nome ou pelo número. Sem citação, o principal."""
    principal = fatos[0]
    dele = sem_acento(principal.como_contexto())
    numeros = {_valor(n) for n in _NUMERO.findall(frase)}
    numeros -= {_valor(n) for n in _NUMERO.findall(dele)}
    citados = []
    for fato in fatos:
        assunto = fato.chave.partition(":")[2].replace("-", " ")
        pelo_nome = assunto in frase.replace("-", " ")
        if fato is not principal:
            pelo_nome = pelo_nome and assunto not in dele.replace("-", " ")
        proprios = {_valor(n) for n in _NUMERO.findall(sem_acento(fato.valor))}
        if pelo_nome or numeros & proprios:
            citados.append(fato)
    return citados or [principal]


def ler_conclusao(prosa: str, fatos: Sequence[Fato]) -> Conclusao:
    """Compara o que a prosa conclui com o que o número conclui.

    Uma frase trocada condena a prosa inteira. Uma frase fiel basta para
    reconhecê-la, porque o resto costuma ser explicação. Repetir a leitura do
    próprio fato também basta.
    """
    if not any(f.sentido or f.grupos for f in fatos[:1]):
        return Conclusao(Estado.SEM_CONCLUSAO)
    texto = sem_acento(prosa)
    fiel = sem_acento(fatos[0].leitura) in texto
    for frase in frases(texto):
        falados = _de_quem_fala(frase, fatos)
        sentido = _ler_sentido(frase, falados)
        if sentido.contra:
            return Conclusao(Estado.TROCADA, sentido.contra)
        grupos = [_ler_grupos(frase, f) for f in falados if f.grupos]
        if grupos and all(g.contra for g in grupos):
            return Conclusao(Estado.TROCADA, str(grupos[0].contra))
        fiel = fiel or sentido.confirma or any(g.confirma for g in grupos)
    return Conclusao(Estado.FIEL if fiel else Estado.NAO_RECONHECIDA)
