# Histórico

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
