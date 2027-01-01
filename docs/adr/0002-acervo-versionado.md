# 2. O acervo é um arquivo versionado

Data: 01/01/2027. Situação: aceita.

## Problema

O acervo era lido na hora, das pastas dos projetos vizinhos. Só funcionava numa máquina. Quem clonava recebia zero fatos, e quando dois projetos mudaram o formato do resultado os fatos deles sumiram sem aviso.

## Decisão

`cautela acervo montar` lê os resultados e grava `cautela/dados/acervo.json`, com o SHA-256 de cada arquivo lido e dos próprios fatos. O agente só lê esse arquivo.

`cautela acervo conferir` mostra o que mudou nos experimentos desde o último retrato.

## Consequências

- O número muda por commit, e a diferença aparece na revisão.
- Artefato quebrado para a montagem. Projeto faltando também, a não ser com `--parcial`.
- O retrato envelhece. A data aparece na listagem, e conferir é tarefa de quem mantém.
- O resumo pega edição manual por engano. Não é proteção contra quem quer fraudar.
