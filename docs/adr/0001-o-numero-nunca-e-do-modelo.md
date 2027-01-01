# 1. O número nunca é do modelo

Data: 01/01/2027. Situação: aceita.

## Problema

Modelo de linguagem escreve número plausível com a mesma segurança de um número medido. Em assunto de dinheiro, quem lê não tem como notar.

## Decisão

O modelo recebe os fatos prontos e escreve a prosa. Depois disso, código confere a prosa: todo número precisa existir nos fatos entregues, com o mesmo valor e a mesma unidade. A resposta final leva também o resultado como foi medido, a fonte e a limitação, montados pelo tipo `Resposta`.

## Por que não só instruir

Instrução é pedido. A primeira versão pedia ao modelo que declarasse a limitação, e nada percebia quando ele não declarava.

## Consequências

- Converter unidade, arredondar e somar contam como número inventado. É rígido de propósito.
- Ano também precisa estar no fato. Antes, qualquer ano passava.
- Número citado na pergunta não é autorizado. Senão bastaria perguntar "confirma que rende 30%?".
- O auditor não entende a frase. Número certo com conclusão trocada passa, e por isso o resultado medido vai sempre ao lado.
