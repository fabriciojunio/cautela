"""Artefatos em miniatura, com dados simulados, no formato que cada projeto grava."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

MES = "2030-03"


def _produto(nome: str, valor: float) -> dict[str, Any]:
    return {"mes": MES, "produto": nome, "inadimplencia": valor, "carteira_bi": 10.5, "parte": 3.0}


def _diferenca(menor: float, maior: float) -> dict[str, float]:
    return {"gini": (menor + maior) / 2, "menor": menor, "maior": maior}


def _faixa(valor: float) -> dict[str, float]:
    return {"valor": valor, "de": valor - 0.01, "ate": valor + 0.01}


def simulados() -> dict[str, dict[str, Any]]:
    quintil = {"retorno_medio_seguinte": 0.08, "desvio_entre_fundos": 0.2}
    return {
        "prumo/resultados/persistencia.json": {
            "resultados": [
                {
                    "classificacao": "Ações",
                    "n_fundos": 1000,
                    "n_pares": 4000,
                    "razao_de_chances": {"razao": 0.94, "ic_95_da_razao": [0.89, 1.0]},
                    "carteira_por_quantil": [quintil, quintil],
                }
            ]
        },
        "prumo/resultados/taxa.json": {
            "cobertura_da_taxa": 0.2,
            "resultados": [
                {
                    "n": 500,
                    "n_fundos": 100,
                    "coeficientes": [
                        {"variavel": "retorno_do_ano_anterior", "p": 0.0},
                        {"variavel": "taxa_de_administracao", "p": 0.41},
                    ],
                }
            ],
        },
        "anteparo/painel/dados.json": {
            "atualizado_ate": MES,
            "linhas_na_base": 12_300_000,
            "panorama": [
                {"mes": "2030-02", "cliente": "PF", "carteira_bi": 1.0, "inadimplencia": 99.0},
                *(
                    {
                        "mes": MES,
                        "cliente": cliente,
                        "carteira_bi": carteira,
                        "inadimplencia": taxa,
                        "variacao_12m": 0.5,
                    }
                    for cliente, carteira, taxa in (
                        ("PF", 3000.0, 5.0),
                        ("PJ", 2000.0, 3.0),
                        ("Total", 5000.0, 4.2),
                    )
                ),
            ],
            "produtos": [
                _produto("Rural", 7.0),
                _produto("Produto desconhecido", 1.0),
                {**_produto("Rural", 50.0), "mes": "2030-02"},
            ],
            "causas": [
                {"produto": "Rural", "por_pagar_pior": 1.0, "por_crescer": 0.0},
                {"produto": "Veículos", "por_pagar_pior": 1.0, "por_crescer": 2.0},
            ],
        },
        "anteparo/resultados/relatorio.json": {
            "clientes": 900,
            "comparacao": {
                "clientes_lacrados": 300,
                "candidatos": {"escore": {"gini": 0.5}, "árvores": {"gini": 0.55}},
                "diferencas": {"ganho dos dados sensíveis": _diferenca(-0.01, 0.02)},
            },
            "provisao": {
                "estagios": [
                    {"estagio": "estágio 1", "cobertura": 0.01},
                    {"estagio": "total", "cobertura": 0.07},
                ],
                "hipoteses": {"lgd": 0.6},
                "sensibilidade": [
                    {"hipotese": "perda depois da cobrança", "valor": "85%", "variacao": 0.4},
                    {"hipotese": "juros ao ano", "valor": "12%", "variacao": 0.03},
                ],
                "erro_se_usar_um_mes": 1.5,
            },
            "migracao": {"chance_12m": [0.05, 0.2, 1.0]},
            "projecao": {
                "erro_do_modelo": 0.3,
                "erro_do_palpite": 0.5,
                "ganho_menor": -0.1,
                "ganho_maior": 0.4,
                "meses_testados": 60,
            },
        },
        "decurso/resultados/duracao.json": {
            "curva": {"n": 400, "terceiro_quartil": 1500.0, "fracao_censurada": 0.25},
            "comparacao_das_duas_contas": {
                "mediana_kaplan_meier": 900.0,
                "mediana_dos_encerrados": 700.0,
            },
        },
        "verbete/resultados/base_completa.json": {
            "ano_de_teste": 2029,
            "metricas": {
                "tfidf_linear": {"n": 1200, "micro_f1": 0.66},
                "por_palavra_chave": {"micro_f1": 0.3},
            },
            "vazamento_da_indexacao": {"micro_f1": _faixa(0.05)},
        },
        "trato/resultados/cartao_do_dado.json": {
            "n": 2000,
            "efeito_medio": {
                "visit": {"taxa_tratado": 0.2, "taxa_controle": 0.1},
                "conversion": {"taxa_tratado": 0.02, "taxa_controle": 0.01},
            },
        },
    }


def gravar(raiz: Path, artefatos: dict[str, dict[str, Any]]) -> None:
    for nome, conteudo in artefatos.items():
        destino = raiz / nome
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(json.dumps(conteudo, ensure_ascii=False), encoding="utf-8")
