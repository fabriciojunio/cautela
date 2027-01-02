# Cautela

*[Read this in English](README.en.md)*

Agente que responde sobre crédito, fundos e processos judiciais só com número medido, e que diz "não sei" quando não tem o número. Cautela é o certificado que representa um lote de ações.

**[Ver a página de resultados](https://fabriciojunio.github.io/cautela/)**

```
$ cautela "fundo de ações que foi bem ano passado vai bem de novo?"

Medido: razão de chances de ficar do mesmo lado da mediana: 0,94, com intervalo de 95% entre 0,89 e 1,00.
O intervalo inclui 1, que é independência: nesta classe o ano passado não diz nada sobre o seguinte.

Fonte: cotas diárias da CVM, 3.333 fundos e 15.453 pares de anos seguidos.
Limitação: só entra o fundo presente nos dois períodos; o que fechou no meio sai, e é justamente o que
foi mal, então a persistência está superestimada.
```

## O que foi medido

Metade das perguntas e das respostas rotuladas ficou fora do ajuste. Nela:

| | Primeira versão | Agora |
|---|---|---|
| Respondeu outra coisa | 21 de 52 | **1 de 52** |
| Disse "não sei" na hora certa | 3 de 26 | **22 de 26** |
| Achou o fato certo | 30 de 52 | **42 de 52** |
| Barrou número inventado | 10 de 14 | **14 de 14** |
| Barrou conselho de investimento | 4 de 12 | **11 de 12** |
| Deixou passar a resposta boa | 33 de 39 | **38 de 39** |
| Barrou conclusão trocada | 0 de 23 | **0 de 23** |

A última linha é o limite do projeto. O auditor confere número e conselho, e não entende a frase. Se o modelo usar o número certo e concluir o contrário, passa. Por isso a resposta sempre traz o resultado como foi medido, ao lado da prosa.

Os exemplos foram escritos por mim, e nenhum modelo de linguagem foi avaliado. Detalhes em [docs/adr/0004](docs/adr/0004-prova-lacrada.md).

## Como funciona

```mermaid
flowchart LR
  P[pergunta] --> B{buscar}
  B -- não achou --> N[não sei]
  B -- achou --> R[redigir]
  R --> A{auditar}
  A -- aprovada --> E[prosa + medido + fonte + limite]
  A -- número inventado --> R
  A -- conselho, ou inventou de novo --> T[medido + fonte + limite]
```

- **O modelo nunca é dono do número.** Ele escreve em volta do fato. Número com valor ou unidade que não estava no fato derruba a prosa, inclusive por extenso, como "o dobro" ([ADR 1](docs/adr/0001-o-numero-nunca-e-do-modelo.md)).
- **Não aconselha.** Recomendar investimento é atividade regulada pela CVM. O reconhecimento é por frase, e "não recomendo" não é confundido com recomendação.
- **Fonte e limite não dependem de ninguém lembrar.** O tipo da resposta não existe sem os dois.
- **O acervo é versionado.** São 35 fatos lidos do resultado de cinco projetos meus, com o SHA-256 de cada arquivo ([ADR 2](docs/adr/0002-acervo-versionado.md)).
- **Dado pessoal não sai.** CPF, CNPJ, e-mail, cartão e telefone são mascarados antes do modelo e do rastro.

## Usar

```
pip install .
cautela "qual a inadimplência do cartão de crédito?"
cautela acervo
```

Sem chave nenhuma ele responde com o fato. Com `pip install ".[modelo]"` e `GEMINI_API_KEY`, o Gemini escreve a prosa em volta. As outras variáveis estão em [.env.example](.env.example).

Para usar o acervo de dentro de outro agente, por MCP:

```
pip install ".[mcp]"
python -m cautela.interface.servidor_mcp
```

São três ferramentas, todas só de leitura: `perguntar`, `listar_fatos` e `ler_fato`.

## Observabilidade

`CAUTELA_RASTRO=execucoes.jsonl` grava uma linha por execução, com cada etapa, o motivo de cada recusa e o tempo. Com as chaves deles, o mesmo rastro vai para o Langfuse e para o Datadog. Destino que falha sai da lista e avisa no log, sem derrubar a resposta.

A primeira versão engolia esse erro, e um método que mudou de nome no Langfuse deixou o painel vazio sem ninguém perceber. `scripts/conferir_rastro.py` lê de volta o que chegou.

## Desenvolver

```
python -m venv .venv && . .venv/bin/activate
pip install --require-hashes -r requisitos/dev.txt && pip install --no-deps -e .
pytest --cov                            # 207 testes, 98% de cobertura
python -m avaliacao.medir               # refaz resultados/avaliacao.json
python -m avaliacao.pagina              # refaz os dados da página
cautela acervo conferir --raiz ../      # compara com os experimentos
```

| Pasta | O que tem |
|---|---|
| `cautela/dominio` | fato, medida, conselho, busca, auditoria e resposta, sem dependência externa |
| `cautela/aplicacao` | o grafo, em LangGraph |
| `cautela/adaptadores` | artefatos, retrato, modelo e rastro |
| `cautela/interface` | linha de comando e MCP |
| `avaliacao` | exemplos rotulados, mutações e a primeira versão congelada |
| `pagina` | a página de resultados, sem dependência |

Branches em [AMBIENTES.md](AMBIENTES.md). Falha de segurança em [SECURITY.md](SECURITY.md). Licença [MIT](LICENSE).
