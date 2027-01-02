# 4. Metade dos exemplos fica fora do ajuste

Data: 01/01/2027. Situação: aceita.

## Problema

O corte da busca e os padrões de conselho são escolhidos olhando exemplos. Medir nos mesmos exemplos mostraria o que foi decorado.

## Decisão

Cada pergunta e cada resposta rotulada cai em ajuste ou prova pelo primeiro byte do SHA-256 do texto. Ninguém escolhe o lado. Os números publicados vêm só da prova, e a curva de corte, só do ajuste.

As mutações completam: cada fato vira uma resposta fiel, e doze operadores a estragam de um jeito conhecido. Cinco mudanças inofensivas medem o contrário, que é barrar o que está certo.

## Limites

- Os exemplos foram escritos pelo autor do projeto. Pergunta de usuário de verdade é mais bagunçada.
- Com 88 respostas e 78 perguntas, o intervalo é largo. Ele é publicado junto.
- Nenhum modelo de linguagem foi medido. A prova vale para o que o código decide.

## Consequências

- `avaliacao.medir --conferir` roda na esteira e falha se o resultado publicado não for o do código.
- Há pisos em `testes/test_avaliacao.py`. Mudança que derruba o acerto não entra.
- Ajustar olhando a prova estraga a prova. Se acontecer, o certo é escrever exemplos novos. Aconteceu com a regra de conclusão, e o [ADR 5](0005-conclusao-conferida.md) conta o que a prova nova mostrou.
