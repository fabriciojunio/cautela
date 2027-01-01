# 3. Busca por palavra, com léxico, e não por vetor

Data: 01/01/2027. Situação: aceita.

## Problema

A busca precisa achar o fato certo e, principalmente, reconhecer que não achou.

## Decisão

BM25 sobre radicais, com um léxico de trinta grupos de sinônimos. O fato só é aceito quando cobre 45% da pergunta, pesando cada termo pela raridade dele.

## O que foi medido

Nas 78 perguntas da prova:

| | Primeira versão | Agora |
|---|---|---|
| Achou o fato certo | 30 de 52 | 42 de 52 |
| Respondeu outra coisa | 21 de 52 | 1 de 52 |
| Disse "não sei" na hora certa | 3 de 26 | 22 de 26 |

## Por que não embedding

São 35 fatos. Vetor pediria um modelo ou uma chamada externa antes de qualquer resposta, e a nota dele não diz por que um fato foi escolhido. Com mais de algumas centenas de fatos, ou perguntas em outro idioma, vale medir de novo com o mesmo conjunto.

## Consequências

- Palavra que não está no acervo nem no léxico derruba a cobertura, e o agente cala. É o erro preferido: das 10 perguntas que ele não acertou, 9 viraram "não sei".
- O léxico é específico deste assunto e precisa crescer com o acervo.
