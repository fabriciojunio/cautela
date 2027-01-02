# 5. A conclusão é conferida, e a dúvida reprova

Data: 02/01/2027. Situação: aceita.

## Problema

"Os campeões renderam mais: 13,7% contra 10,1%." Os dois números são do fato, e a frase está errada: 13,7% é dos piores. Até a 1.0.0 o auditor deixava passar todas as conclusões trocadas da prova.

## Decisão

Cada fato guarda a conclusão em duas formas que código consegue conferir: para que lado o número aponta (`repete=não`) e quem tem qual número (`melhores=10,1%; piores=13,7%`). As duas saem do próprio número, e não de texto digitado. `cautela/dominio/conclusao.py` lê a prosa e diz se ela é fiel, trocada ou não reconhecida.

Só sai a fiel. A trocada e a não reconhecida voltam para o modelo uma vez e, se falharem de novo, a pessoa recebe o fato medido.

## Por que a dúvida reprova

A primeira regra barrava só o que reconhecia como errado. Na metade lacrada dos exemplos ela foi muito bem, mas eu já tinha lido esses exemplos quando escrevi a regra. Congelei a regra, escrevi outros 63 e medi uma vez:

| | Conhecida: barrou a trocada | Conhecida: aprovou a boa | Cega: barrou a trocada | Cega: aprovou a boa |
|---|---|---|---|---|
| Barra só a que reconhece como errada | 22 de 23 | 39 de 39 | 12 de 36 | 26 de 27 |
| Exige reconhecer a certa | 22 de 23 | 33 de 39 | 33 de 36 | 13 de 27 |

O acerto caiu de 22 em 23 para 12 em 36. Há mais jeitos de errar uma frase do que padrões para escrever. Reconhecer a frase certa também falha, só que os dois erros não custam o mesmo: conclusão trocada engana, e prosa descartada vira o fato medido, que continua certo.

## Limites

- A escolha entre os dois modos foi feita olhando a prova cega. O léxico não mudou depois dela, mas a taxa do modo estrito ainda precisa de exemplos novos para ser confirmada.
- Metade das prosas boas é descartada quando a frase foge do léxico. Quem usa vê menos texto corrido.
- Quem escreveu os exemplos escreveu a regra. Pessoas diferentes fariam uma prova melhor.
- Fato sem direção nem grupos, como o tamanho de uma carteira, não tem conclusão conferida.
- Trocar dois números de lugar ainda passa em boa parte das mutações, quando o fato não diz de quem é cada número.

## Consequências

- `avaliacao/cega.tsv` não serve para ajustar o léxico. Para mexer nele, o certo é usar a metade de ajuste e escrever outra prova cega.
- Fato novo com sentido que ninguém confere é recusado na montagem do acervo.
