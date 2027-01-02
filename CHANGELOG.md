# Histórico

## 1.1.0 - 02/01/2027

### Novo

- O auditor confere a conclusão, e não só o número. "Os melhores renderam 13,7%" é barrado quando 13,7% é dos piores.
- Cada fato guarda para que lado o número aponta e quem tem qual número.
- Prova cega, com 63 respostas escritas depois de a regra estar congelada, e o resultado dos dois modos publicado.
- Mais 84 respostas rotuladas, 50 delas com a conclusão trocada.

### Mudou

- Prosa cuja conclusão não é reconhecida é descartada, e o fato medido sai no lugar. Resposta boa com frase fora do léxico também é descartada.
- Conclusão trocada ou não reconhecida ganha uma segunda tentativa, como já acontecia com número inventado.

### Corrigido

- "Nem sempre vai ganhar" era barrado como promessa de resultado.
- A leitura da inadimplência dizia "subiu" mesmo quando o número caía.

## 1.0.0 - 01/01/2027

### Corrigido

- Conselho escrito com acento passava pelo auditor.
- Número por extenso, ano e algarismo de 1 a 5 passavam sem conferência.
- "Não recomendo" e "a venda de cotas" eram barrados como conselho.
- Número inventado fazia o agente dizer que não tinha o dado, quando tinha. Agora ele entrega o fato medido.
- Quem clonava o repositório recebia um acervo vazio.
- Dois projetos lidos mudaram de formato, e os fatos deles tinham sumido sem aviso.
- Falha de telemetria era engolida.

### Novo

- Acervo versionado, com 35 fatos e o SHA-256 de cada artefato lido.
- Busca BM25 com léxico, que diz quando não sabe.
- Fonte e limitação garantidas pelo tipo da resposta.
- Avaliação com prova lacrada e doze mutações, comparada à primeira versão.
- Servidor MCP só de leitura.
- CPF, CNPJ, e-mail, cartão e telefone mascarados antes de sair para o modelo e para o rastro.
- Página de resultados.

### Mudou

- `python -m cautela.interface.cli` virou `cautela`.
- As dependências de modelo, rastro e MCP são opcionais.

## 0.1.0 - 06/10/2026

- Primeira versão: agente em LangGraph com auditor, Langfuse e Datadog.
