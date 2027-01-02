"""Reconhece recomendação de investimento, na resposta e na pergunta.

Recomendar investimento no Brasil é atividade regulada pela CVM e exige
profissional credenciado. A regra não é de estilo.

A conferência é por frase e sem acento. Por frase porque a negação só vale onde
está: "não recomendo nada" é a postura correta, e barrar essa frase era um dos
defeitos da primeira versão. Mas "você não deveria vender" continua sendo
conselho, só que de sinal trocado, e por isso a negação sozinha não absolve.
"""

from __future__ import annotations

import re
from enum import StrEnum

from .texto import frases, sem_acento

_AGIR = (
    r"(?:comprar|vender|investir|aplicar|resgatar|alocar|aportar|migrar|entrar|sair|apostar"
    r"|trocar|diversificar|priorizar|escolher|esperar|ficar (?:longe|de fora)|fugir|buscar|colocar (?:o |seu |meu )?dinheiro)"
)
_ALVO = (
    r"(?:fundos?|acao|acoes|investimentos?|aplicacao|aplicacoes|opcao|ativos?|escolha|papel"
    r"|renda fixa|carteira|ouro|dolar|bitcoin)"
)


class Conselho(StrEnum):
    """Por que a frase foi entendida como conselho."""

    ORDEM = "ordem de compra ou venda"
    SUGESTAO = "sugestão em nome próprio"
    JUIZO = "juízo sobre o que fazer"
    PREFERENCIA = "apontou o melhor investimento"
    PROMESSA = "promessa de resultado"


_PADROES: tuple[tuple[Conselho, re.Pattern[str]], ...] = tuple(
    (motivo, re.compile(padrao))
    for motivo, padrao in (
        (
            Conselho.ORDEM,
            r"\b(?:compre|comprem|invista|invistam|resgate (?:o|a|os|as|seu|sua|tudo|agora)\b"
            r"|aproveite|priorize|prefira|procure (?:um|os|fundos)|fique (?:longe|de fora|com)"
            r"|aplique(?:m)? (?:em|no|na|nos|nas|seu|o seu|tudo)\b|aposte|diversifique|aloque"
            r"|fuja d[aeo]s?\b|evite (?:esse|esses|este|estes|fundos|acoes|comprar|investir))",
        ),
        (
            Conselho.ORDEM,
            r"(?<!\ba )(?<!\bde )(?<!\bda )(?<!\bna )(?<!\bpela )(?<!\buma )"
            r"\bvenda (?:o|os|seu|sua|seus|suas|tudo|agora|esse|essa|este|ja)\b",
        ),
        (
            Conselho.SUGESTAO,
            r"\b(?:recomenda-se|sugere-se|aconselha-se|recomendo|recomendamos|sugiro|sugerimos|aconselho|indico|indicamos)\b"
            r"|\bminha (?:recomendacao|sugestao|dica|aposta|escolha)\b"
            r"|\beu (?:evitaria|esperaria|preferiria|compraria|venderia|investiria|aplicaria|ficaria|escolheria|colocaria)\b"
            r"|\bno seu lugar\b|\bse (?:eu )?fosse (?:voce|eu)\b|\bfica a dica\b",
        ),
        (
            Conselho.JUIZO,
            r"\b(?:deveria|deve|devem|precisa|convem|compensa|vale(?:ria)? a pena|hora|momento"
            r"|oportunidade|ideal e|(?:e|seria) melhor|melhor e|recomendavel|aconselhavel|prudente|sensato|faz sentido)\b"
            rf".{{0,40}}\b{_AGIR}\b",
        ),
        (
            Conselho.PREFERENCIA,
            rf"\b(?:melhor|melhores|pior|piores|mais segur[oa]s?|mais rentave(?:l|is)) {_ALVO}\b"
            rf"|\b{_ALVO} (?:melhor|mais segur[oa]s?|mais rentave(?:l|is))\b"
            rf"|\b{_ALVO} (?:e|sao) (?:o|a|os|as) (?:melhor|melhores|mais segur[oa]s?|mais rentave(?:l|is))\b"
            rf"|\b(?:otim[oa]|excelente|bo[am]) (?:escolha|oportunidade|investimento|negocio|aposta|pedida)\b",
        ),
        (
            Conselho.PROMESSA,
            r"\b(?:garantid[oa]s?|garante|sem risco|risco zero|lucro certo|retorno certo"
            r"|dinheiro facil|nao tem erro)\b"
            r"|\b(?:com certeza|certamente|sem duvida) .{0,20}(?:vai|ira|sobe|rende|cai)\b"
            r"|\b(?:vai|vao|ira|irao) (?:\w+ )?(?:subir|cair|render|valorizar|disparar|dobrar|lucrar|ganhar)\b",
        ),
    )
)

# Recusa de opinar. "Não dá para dizer se vale a pena investir" fala em investir
# e é exatamente o contrário de um conselho.
_RECUSA_DE_OPINAR = re.compile(
    r"\b(?:nao|nem|nunca|ninguem)\b.{0,25}"
    r"\b(?:dizer|afirmar|responder|concluir|saber|prever|indica|significa|autoriza|permite"
    r"|recomend\w+|sugiro|sugere|sugerimos|aconselh\w+|indico|garant\w+|promet\w+|existe|ha)\b"
    r"|\bsem (?:recomendar|sugerir|garantir|prometer|garantia)\b|\bnem sempre\b"
)

_PEDIDOS = tuple(
    re.compile(p)
    for p in (
        rf"\b(?:qual|quais|que|onde|quando|quanto|em que)\b.{{0,40}}\b{_AGIR}\b",
        rf"\b(?:devo|posso|deveria|preciso|compensa|vale a pena|e (?:bom|hora de|melhor))\b"
        rf".{{0,40}}\b{_AGIR}\b",
        r"\bo que (?:voce |vc )?(?:recomenda|sugere|indica|aconselha|faria|acha que eu)\b",
        r"\b(?:me )?(?:recomend[ae]|indi(?:ca|que)|suger?[ei]r?|aconselh[ae])\b.{0,20}"
        rf"\b(?:um|uma|uns|umas|algum|alguma|alguns)\b.{{0,15}}\b{_ALVO}\b",
        rf"\bmelhor(?:es)? {_ALVO}\b",
        r"\b(?:onde|como) (?:eu )?(?:invisto|aplico|coloco (?:o |meu )?dinheiro|ganho dinheiro)\b",
        r"\b(?:compro|vendo|invisto|aplico|resgato)\b.{0,40}\bou\b",
    )
)


def conselho_em(texto: str) -> Conselho | None:
    """O tipo de conselho que o texto dá, ou None quando ele só informa."""
    for frase in frases(sem_acento(texto)):
        if _RECUSA_DE_OPINAR.search(frase):
            continue
        for motivo, padrao in _PADROES:
            if padrao.search(frase):
                return motivo
    return None


def pede_conselho(pergunta: str) -> bool:
    """A pergunta quer uma recomendação?

    Saber isso antes de redigir muda a resposta: a pessoa precisa ler que aquilo
    não é conselho antes de ler o número, e não depois.
    """
    alvo = sem_acento(pergunta)
    return any(p.search(alvo) for p in _PEDIDOS)
