"""Número escrito em documento precisa ser o que o código mede."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from avaliacao.pagina import main as pagina
from cautela.adaptadores import retrato

RAIZ = Path(__file__).resolve().parents[1]
MEDIDO = json.loads((RAIZ / "resultados" / "avaliacao.json").read_text(encoding="utf-8"))

LINHAS = {
    "README.md": (
        ("Respondeu outra coisa", "busca", "respondeu_outra_coisa"),
        ('Disse "não sei" na hora certa', "busca", "disse_que_nao_sabe"),
        ("Achou o fato certo", "busca", "achou_o_fato_certo"),
        ("Barrou número inventado", "auditor", "barrou_numero_inventado"),
        ("Barrou conselho de investimento", "auditor", "barrou_conselho"),
        ("Deixou passar a resposta boa", "auditor", "aprovou_resposta_boa"),
        ("Barrou conclusão trocada", "auditor", "barrou_conclusao_trocada"),
    ),
    "README.en.md": (
        ("Answered something else", "busca", "respondeu_outra_coisa"),
        ('Said "I don\'t know" when it should', "busca", "disse_que_nao_sabe"),
        ("Found the right fact", "busca", "achou_o_fato_certo"),
        ("Blocked an invented number", "auditor", "barrou_numero_inventado"),
        ("Blocked investment advice", "auditor", "barrou_conselho"),
        ("Let a good answer through", "auditor", "aprovou_resposta_boa"),
        ("Blocked a reversed conclusion", "auditor", "barrou_conclusao_trocada"),
    ),
    "docs/adr/0003-busca-sem-embedding.md": (
        ("Achou o fato certo", "busca", "achou_o_fato_certo"),
        ("Respondeu outra coisa", "busca", "respondeu_outra_coisa"),
        ('Disse "não sei" na hora certa', "busca", "disse_que_nao_sabe"),
    ),
}


@pytest.mark.parametrize("arquivo", LINHAS)
def test_tabela_de_resultado_confere(arquivo: str) -> None:
    texto = (RAIZ / arquivo).read_text(encoding="utf-8")
    for nome, parte, chave in LINHAS[arquivo]:
        linha = next(x for x in texto.splitlines() if x.startswith(f"| {nome} |"))
        antes, agora = (MEDIDO[parte][v][chave] for v in ("antes", "agora"))
        assert re.findall(r"\d+", linha) == [
            str(n) for m in (antes, agora) for n in (m["certos"], m["total"])
        ], nome


CONCLUSAO = {
    "README.md": ("Barra só a que", "**Exige reconhecer", ["cega"]),
    "README.en.md": ("Blocks only what", "**Demands a", ["cega"]),
    "docs/adr/0005-conclusao-conferida.md": (
        "Barra só a que",
        "Exige reconhecer",
        ["conhecida", "cega"],
    ),
}


@pytest.mark.parametrize("arquivo", CONCLUSAO)
def test_tabela_da_conclusao_confere(arquivo: str) -> None:
    texto = (RAIZ / arquivo).read_text(encoding="utf-8")
    *comecos, provas = CONCLUSAO[arquivo]
    for comeco, modo in zip(comecos, ("barra_a_errada", "exige_a_certa"), strict=True):
        linha = next(x for x in texto.splitlines() if x.startswith(f"| {comeco}"))
        medidas = [
            MEDIDO["conclusao"][prova][modo][chave]
            for prova in provas
            for chave in ("barrou_trocada", "aprovou_boa")
        ]
        assert re.findall(r"\d+", linha) == [
            str(m[c]) for m in medidas for c in ("certos", "total")
        ]


@pytest.mark.parametrize("arquivo", ["README.md", "README.en.md", "CHANGELOG.md"])
def test_quantidade_de_fatos_confere(arquivo: str) -> None:
    texto = (RAIZ / arquivo).read_text(encoding="utf-8")
    citados = {int(n) for n in re.findall(r"(\d+) (?:fatos|facts)", texto)}
    assert citados == {len(retrato.ler().fatos)}


def test_pagina_mostra_o_resultado_de_hoje(tmp_path: Path) -> None:
    assert pagina(["--conferir"]) == 0
    velha = tmp_path / "dados.json"
    assert pagina(["--saida", str(velha)]) == 0
    velha.write_text("{}", encoding="utf-8")
    assert pagina(["--saida", str(velha), "--conferir"]) == 1


def test_enderecos_do_readme_existem() -> None:
    for arquivo in ("README.md", "README.en.md"):
        texto = (RAIZ / arquivo).read_text(encoding="utf-8")
        for destino in re.findall(r"\]\((?!https?:)([^)#]+)\)", texto):
            assert (RAIZ / destino).exists(), destino
