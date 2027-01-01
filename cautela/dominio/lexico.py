"""Palavras diferentes para a mesma coisa, no assunto deste acervo.

Ninguém pergunta "qual a inadimplência das pessoas físicas". Perguntam quem está
dando calote. Um dicionário curto resolve isso sem depender de modelo externo, e
dá para ler inteiro e discordar de uma linha.

Cada grupo vira a primeira palavra dele, na pergunta e no fato.
"""

from __future__ import annotations

from .texto import palavras, radical

_GRUPOS = (
    "inadimplencia inadimplente calote atraso atrasado atrasar devendo devedor default",
    "familias pessoas brasileiros cidadaos fisica",
    "empresas companhias negocios juridica firma",
    "emprestimo financiamento financiar emprestado emprestar",
    "imovel imobiliario casa apartamento habitacao prestacao",
    "veiculo carro moto automovel",
    "rural agro agronegocio agricola safra produtor",
    "consignado folha aposentado pensionista",
    "alta subir subiu aumento aumentar aumentou crescer piorar piora",
    "causa motivo culpa explica razao puxou provocou",
    "mexer mover mudar muda impacto influencia pesar pesa afeta altera",
    "hipotese premissa suposicao lgd",
    "provisao provisionar reserva",
    "prever previsao projecao adivinhar antecipar estimar",
    "contato contatar mensagem ligar ligacao aviso",
    "converter conversao venda compra",
    "duracao durar dura demora demorar tempo prazo",
    "justica judicial tribunal acao-judicial causa-civel tjsp",
    "encerrado terminado concluido finalizado",
    "passado anterior historico",
    "repetir persistir continuar manter",
    "rentabilidade retorno rendimento render rende rendeu desempenho",
    "melhor campeao vencedor topo ranking",
    "caro barato custo taxa tarifa",
    "chance probabilidade risco",
    "genero sexo mulher homem",
    "escore scorecard pontuacao score",
    "arvore boosting floresta",
    "tamanho volume saldo total",
    "classificar classificador classificacao categorizar",
)

_CANONICO = {
    radical(palavra): radical(grupo.split()[0]) for grupo in _GRUPOS for palavra in palavras(grupo)
}


def canonico(raiz: str) -> str:
    return _CANONICO.get(raiz, raiz)
