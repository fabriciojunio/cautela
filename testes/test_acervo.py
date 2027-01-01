"""Dos artefatos ao retrato, e do retrato ao agente."""

from __future__ import annotations

from pathlib import Path

import pytest

from cautela.adaptadores import artefatos, retrato
from cautela.adaptadores.artefatos import ArtefatoInvalido, montar, numero, porcento
from cautela.adaptadores.retrato import Retrato, RetratoInvalido
from cautela.dominio.medida import medidas

from .amostras import gravar, simulados
from .conftest import fato

PERSISTENCIA = "prumo/resultados/persistencia.json"
RELATORIO = "anteparo/resultados/relatorio.json"


def _valores(raiz: Path) -> dict[str, str]:
    return {f.chave: f.valor for f in montar([raiz])[0]}


@pytest.mark.parametrize(
    ("valor", "casas", "escrito"),
    [(0.94, 2, "0,94"), (4118, 0, "4.118"), (1466.6, 1, "1.466,6"), (-0.0027, 4, "-0,0027")],
)
def test_numero_no_formato_brasileiro(valor: float, casas: int, escrito: str) -> None:
    assert numero(valor, casas) == escrito


def test_porcento() -> None:
    assert porcento(0.1739) == "17,4%"


def test_sem_artefato_nao_ha_fato(tmp_path: Path) -> None:
    assert montar([tmp_path]) == ([], {})


def test_le_todos_os_artefatos_e_guarda_o_resumo(tmp_path: Path) -> None:
    gravar(tmp_path, simulados())
    fatos, lidos = montar([tmp_path / "vazia", tmp_path])
    assert set(lidos) == set(simulados())
    assert all(len(resumo) == 64 for resumo in lidos.values())
    chaves = [f.chave for f in fatos]
    assert chaves == sorted(set(chaves))


@pytest.mark.parametrize(
    ("chave", "trecho"),
    [
        ("taxa:efeito", "p de 0,41"),
        ("inadimplencia:familias", "5,00% da carteira das famílias em março de 2030"),
        ("credito:tamanho", "R$ 5,0 trilhões"),
        ("produto:rural", "7,00%"),
        ("inadimplencia:causa", "veículos explica 75% da alta de 4,00"),
        ("modelo:gini", "0,500 no escore e de 0,550"),
        ("migracao:doze-meses", "5,0% para quem está em dia e 20,0%"),
        ("provisao:hipotese", "40,0%"),
        ("judicial:conta-errada", "700 dias, contra 900 dias"),
        ("legislativo:temas", "0,660, contra 0,300"),
        ("contato:compra", "1,00% para 2,00%"),
    ],
)
def test_cada_numero_vem_do_campo_certo(tmp_path: Path, chave: str, trecho: str) -> None:
    gravar(tmp_path, simulados())
    assert trecho in _valores(tmp_path)[chave]


def test_produto_e_classe_desconhecidos_ficam_de_fora(tmp_path: Path) -> None:
    artefatos_simulados = simulados()
    artefatos_simulados[PERSISTENCIA]["resultados"].append({"classificacao": "Classe nova"})
    gravar(tmp_path, artefatos_simulados)
    assert [c for c in _valores(tmp_path) if c.startswith("produto:")] == ["produto:rural"]


def test_a_frase_segue_o_numero(tmp_path: Path) -> None:
    # Se o experimento mudar de resultado, a frase muda junto. Frase fixa
    # continuaria afirmando o achado velho ao lado do número novo.
    antes = simulados()
    depois = simulados()
    depois[PERSISTENCIA]["resultados"][0]["razao_de_chances"] = {
        "razao": 3.8,
        "ic_95_da_razao": [3.6, 4.0],
    }
    relatorio = depois[RELATORIO]
    relatorio["comparacao"]["diferencas"]["ganho dos dados sensíveis"]["menor"] = 0.01
    relatorio["projecao"]["ganho_menor"] = 0.1

    esperado = {
        "persistencia:acoes": ("inclui 1", "há persistência"),
        "modelo:dados-sensiveis": ("inclui zero", "não inclui zero"),
        "projecao:erro": ("inclui zero", "a favor do modelo"),
    }
    for versao, artefatos_simulados in enumerate((antes, depois)):
        raiz = tmp_path / str(versao)
        gravar(raiz, artefatos_simulados)
        leituras = {f.chave: f.leitura for f in montar([raiz])[0]}
        for chave, trechos in esperado.items():
            assert trechos[versao] in leituras[chave]


@pytest.mark.parametrize("conteudo", ["{quebrado", "{}", '{"resultados": [{}]}'])
def test_artefato_quebrado_para_tudo(tmp_path: Path, conteudo: str) -> None:
    destino = tmp_path / PERSISTENCIA
    destino.parent.mkdir(parents=True)
    destino.write_text(conteudo, encoding="utf-8")
    with pytest.raises(ArtefatoInvalido, match="persistencia"):
        montar([tmp_path])


def test_retrato_vai_e_volta(tmp_path: Path) -> None:
    original = Retrato((fato(),), {"a/b.json": "0" * 64}, "2027-01-01")
    retrato.escrever(original, tmp_path / "x" / "acervo.json")
    lido = retrato.ler(tmp_path / "x" / "acervo.json")
    assert lido == original
    assert lido.fato("persistencia:acoes") == fato()
    assert lido.fato("nada") is None


def test_retrato_editado_a_mao_e_recusado(tmp_path: Path) -> None:
    arquivo = tmp_path / "acervo.json"
    retrato.escrever(Retrato((fato(),), {}, "2027-01-01"), arquivo)
    arquivo.write_text(
        arquivo.read_text(encoding="utf-8").replace("0,94", "9,40"), encoding="utf-8"
    )
    with pytest.raises(RetratoInvalido, match="não batem"):
        retrato.ler(arquivo)


@pytest.mark.parametrize("conteudo", ["{", "{}", '{"versao": 99}', "[]"])
def test_retrato_fora_do_formato(tmp_path: Path, conteudo: str) -> None:
    arquivo = tmp_path / "acervo.json"
    arquivo.write_text(conteudo, encoding="utf-8")
    with pytest.raises(RetratoInvalido):
        retrato.ler(arquivo)


def test_retrato_ausente(tmp_path: Path) -> None:
    with pytest.raises(RetratoInvalido, match="não deu para ler"):
        retrato.ler(tmp_path / "nada.json")


def test_o_retrato_publicado_esta_inteiro() -> None:
    publicado = retrato.ler()
    chaves = [f.chave for f in publicado.fatos]
    assert len(chaves) == len(set(chaves)) >= 30
    assert set(publicado.artefatos) == {f"{x.projeto}/{x.arquivo}" for x in artefatos.LEITORES}


def test_todo_fato_publicado_tem_numero() -> None:
    for f in retrato.ler().fatos:
        assert medidas(f.valor), f.chave
