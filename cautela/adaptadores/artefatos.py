"""Monta os fatos lendo o resultado que cada experimento gravou.

Nenhum número é digitado aqui. O texto em volta é escrito à mão, o número sai do
JSON. Refazer o experimento e rodar `cautela acervo montar` troca a resposta do
agente sem ninguém editar frase, e a diferença aparece na revisão do commit.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cautela.dominio.fato import Fato

Json = dict[str, Any]


class ArtefatoInvalido(ValueError):
    """O arquivo existe, mas não tem o que o leitor esperava."""


def numero(valor: float, casas: int = 2) -> str:
    """Formato brasileiro: ponto no milhar, vírgula no decimal."""
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def porcento(fracao: float, casas: int = 1) -> str:
    return numero(fracao * 100, casas) + "%"


_CLASSES = {
    "Ações": ("acoes", "fundos de ações", "bolsa renda variável papéis"),
    "Renda Fixa": ("renda-fixa", "fundos de renda fixa", "título conservador"),
    "Multimercado": ("multimercado", "fundos multimercado", "hedge macro"),
    "Cambial": ("cambial", "fundos cambiais", "dólar moeda câmbio"),
    "FMP-FGTS": ("fmp-fgts", "fundos FMP-FGTS", "FGTS privatização"),
}
_LIMITE_DA_PERSISTENCIA = (
    "só entra o fundo presente nos dois períodos; o que fechou no meio sai, e é justamente o que "
    "foi mal, então a persistência está superestimada"
)


def _persistencia(dados: Json) -> Iterator[Fato]:
    for bloco in dados["resultados"]:
        if bloco["classificacao"] not in _CLASSES:
            continue
        chave, nome, termos = _CLASSES[bloco["classificacao"]]
        razao = bloco["razao_de_chances"]
        de, ate = razao["ic_95_da_razao"]
        indeciso = de <= 1 <= ate
        fonte = (
            f"cotas diárias da CVM, {numero(bloco['n_fundos'], 0)} fundos e "
            f"{numero(bloco['n_pares'], 0)} pares de anos seguidos"
        )
        yield Fato(
            chave=f"persistencia:{chave}",
            pergunta=f"O desempenho passado de {nome} prediz o desempenho futuro?",
            valor=(
                f"razão de chances de ficar do mesmo lado da mediana: {numero(razao['razao'])}, "
                f"com intervalo de 95% entre {numero(de)} e {numero(ate)}"
            ),
            leitura=(
                "o intervalo inclui 1, que é independência: nesta classe o ano passado não diz nada "
                "sobre o seguinte"
                if indeciso
                else "acima de 1 há persistência: quem ficou acima da mediana num ano tende a ficar "
                "no seguinte, e quanto mais longe de 1, mais forte"
            ),
            fonte=fonte,
            limite=_LIMITE_DA_PERSISTENCIA,
            reproduzir="python experimentos/02_persistencia.py, no projeto Prumo",
            termos=f"rentabilidade histórico repetir persistir continuar retorno anterior {termos}",
            sentido="repete=sim" if de > 1 else "repete=não",
        )
        carteira = bloco["carteira_por_quantil"]
        pior, melhor = carteira[0], carteira[-1]
        yield Fato(
            chave=f"quintil:{chave}",
            pergunta=f"Escolher {nome} que foram bem no ano passado rende mais no ano seguinte?",
            valor=(
                f"o quinto que foi melhor rendeu {porcento(melhor['retorno_medio_seguinte'])} no ano "
                f"seguinte, e o quinto que foi pior, {porcento(pior['retorno_medio_seguinte'])}"
            ),
            leitura=(
                f"dentro do grupo dos melhores, a variação de um fundo para outro foi de "
                f"{porcento(melhor['desvio_entre_fundos'])}, então a média do grupo diz pouco sobre "
                "um fundo sozinho"
            ),
            fonte=fonte,
            limite=_LIMITE_DA_PERSISTENCIA,
            reproduzir="python experimentos/02_persistencia.py, no projeto Prumo",
            termos=f"quintil ranking vencedores campeões topo lista mais rentáveis {termos}",
            grupos=(
                f"melhores={porcento(melhor['retorno_medio_seguinte'])}; "
                f"piores={porcento(pior['retorno_medio_seguinte'])}"
            ),
        )


def _taxa(dados: Json) -> Iterator[Fato]:
    regressao = dados["resultados"][0]
    taxa = next(c for c in regressao["coeficientes"] if c["variavel"] == "taxa_de_administracao")
    yield Fato(
        chave="taxa:cobertura",
        pergunta="Dá para avaliar a taxa de administração dos fundos com dado público?",
        valor=f"a taxa é conhecida em {porcento(dados['cobertura_da_taxa'])} dos fundos da base",
        leitura="qualquer conclusão sobre taxa vale para esse recorte, e não para o mercado",
        fonte="cadastro de fundos da CVM",
        limite=(
            "o campo só existe no cadastro antigo, que virou histórico depois da Resolução CVM 175, "
            "e quem tem taxa informada são os fundos mais velhos"
        ),
        reproduzir="python experimentos/03_taxa.py, no projeto Prumo",
        termos="custo cobrança informada disponível cadastro",
        sentido="alcance=parte",
    )
    yield Fato(
        chave="taxa:efeito",
        pergunta="Fundo com taxa de administração maior rende menos?",
        valor=(
            f"o efeito medido da taxa sobre o retorno não se distingue de zero "
            f"(p de {numero(taxa['p'])})"
        ),
        leitura=(
            "com este dado não dá para afirmar que a taxa derruba o retorno, nem que não derruba"
        ),
        fonte=(
            f"CVM, {numero(regressao['n_fundos'], 0)} fundos e "
            f"{numero(regressao['n'], 0)} observações anuais"
        ),
        limite=(
            f"só {porcento(dados['cobertura_da_taxa'])} dos fundos têm a taxa informada, e a cota já "
            "vem descontada da taxa"
        ),
        reproduzir="python experimentos/03_taxa.py, no projeto Prumo",
        termos="caro barato custo cobra retorno líquido desempenho",
        sentido="efeito=incerto" if taxa["p"] >= 0.05 else "",
    )


_LIMITE_DO_PANORAMA = (
    "o Banco Central publica o dado agrupado, sem contrato nem cliente, e revisa meses passados"
)
_REFAZER_PANORAMA = "anteparo transformar && anteparo painel, no projeto Anteparo"


_MESES = (
    "janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
    "outubro", "novembro", "dezembro",
)  # fmt: skip


def _mes(iso: str) -> str:
    ano, mes = iso.split("-")
    return f"{_MESES[int(mes) - 1]} de {ano}"


def _panorama(dados: Json) -> Iterator[Fato]:
    ultimo = dados["atualizado_ate"]
    quando = _mes(ultimo)
    fonte = f"SCR.data do Banco Central, {quando}"
    por_cliente = {p["cliente"]: p for p in dados["panorama"] if p["mes"] == ultimo}
    for sigla, chave, nome, termos in (
        ("PF", "familias", "das famílias", "pessoa física calote atraso dívida endividamento"),
        ("PJ", "empresas", "das empresas", "pessoa jurídica companhia negócio calote atraso"),
    ):
        linha = por_cliente[sigla]
        subiu = linha["variacao_12m"] > 0
        yield Fato(
            chave=f"inadimplencia:{chave}",
            pergunta=f"Qual é a inadimplência {nome} no Brasil?",
            valor=f"{numero(linha['inadimplencia'])}% da carteira {nome} em {quando}",
            leitura=(
                f"{'subiu' if subiu else 'caiu'} {numero(abs(linha['variacao_12m']))} ponto "
                "percentual em 12 meses; conta o saldo "
                "de contratos com parcela vencida há mais de 90 dias"
            ),
            fonte=fonte,
            limite=_LIMITE_DO_PANORAMA,
            reproduzir=_REFAZER_PANORAMA,
            termos=f"crédito atrasado devendo não pagam {termos}",
            sentido="tendência=alta" if subiu else "tendência=baixa",
        )
    familias, empresas = (
        f"R$ {numero(por_cliente[sigla]['carteira_bi'] / 1000, 1)} trilhões"
        for sigla in ("PF", "PJ")
    )
    yield Fato(
        chave="credito:tamanho",
        pergunta="Qual é o tamanho da carteira de crédito do Brasil?",
        valor=f"R$ {numero(por_cliente['Total']['carteira_bi'] / 1000, 1)} trilhões em {quando}",
        leitura=f"as famílias devem {familias} e as empresas, {empresas}",
        fonte=f"{fonte}, {numero(dados['linhas_na_base'] / 1e6, 1)} milhões de linhas",
        limite=_LIMITE_DO_PANORAMA,
        reproduzir=_REFAZER_PANORAMA,
        termos="total volume saldo empréstimo emprestado sistema financeiro",
        grupos=f"famílias={familias}; empresas={empresas}",
    )

    nomes = {
        "Cartão parcelado e rotativo": ("cartao", "cartão de crédito parcelado e rotativo", "fatura"),
        "Consignado": ("consignado", "crédito consignado", "desconto folha aposentado servidor"),
        "Imobiliário": ("imobiliario", "crédito imobiliário", "casa imóvel habitação apartamento"),
        "Rural": ("rural", "crédito rural", "agro safra produtor agronegócio"),
        "Veículos": ("veiculos", "financiamento de veículos", "carro moto automóvel"),
        "Pessoal sem consignação": ("pessoal", "empréstimo pessoal sem consignação", "crédito pessoal"),
    }  # fmt: skip
    for linha in dados["produtos"]:
        if linha["mes"] != ultimo or linha["produto"] not in nomes:
            continue
        chave, nome, termos = nomes[linha["produto"]]
        yield Fato(
            chave=f"produto:{chave}",
            pergunta=f"Qual é a inadimplência do {nome}?",
            valor=f"{numero(linha['inadimplencia'])}% em {quando}",
            leitura=(
                f"o produto soma R$ {numero(linha['carteira_bi'], 1)} bilhões, "
                f"{numero(linha['parte'], 1)}% do que as famílias devem"
            ),
            fonte=f"{fonte}, pessoas físicas",
            limite=_LIMITE_DO_PANORAMA,
            reproduzir=_REFAZER_PANORAMA,
            termos=f"atraso calote modalidade {termos}",
        )

    alta = sum(c["por_pagar_pior"] + c["por_crescer"] for c in dados["causas"])
    maior = max(dados["causas"], key=lambda c: c["por_pagar_pior"] + c["por_crescer"])
    parte = (maior["por_pagar_pior"] + maior["por_crescer"]) / alta
    yield Fato(
        chave="inadimplencia:causa",
        pergunta="Por que a inadimplência das famílias subiu?",
        valor=(
            f"o crédito {maior['produto'].lower()} explica {porcento(parte, 0)} da alta de "
            f"{numero(alta)} pontos percentuais em dois anos"
        ),
        leitura="a conta separa produto que passou a pagar pior de produto que só cresceu na carteira",
        fonte=fonte,
        limite="a decomposição é contábil: diz onde a alta está, e não o que a provocou",
        reproduzir=_REFAZER_PANORAMA,
        termos="causa motivo culpa aumento alta explica origem",
        sentido="tendência=alta",
    )


def _modelo_de_credito(dados: Json) -> Iterator[Fato]:
    comparacao, provisao = dados["comparacao"], dados["provisao"]
    lacrados = numero(comparacao["clientes_lacrados"], 0)
    fonte = f"base pública de cartão de Taiwan (UCI), {numero(dados['clientes'], 0)} clientes"
    limite = (
        "a base não é brasileira e é de 2005: não existe base pública do Brasil com contrato a "
        "contrato e inadimplência marcada"
    )
    refazer = "anteparo treinar, no projeto Anteparo"
    escore, arvores = (comparacao["candidatos"][n] for n in ("escore", "árvores"))
    yield Fato(
        chave="modelo:gini",
        pergunta="Um escore de crédito simples perde muito para um modelo de árvores?",
        valor=(
            f"Gini de {numero(escore['gini'], 3)} no escore e de {numero(arvores['gini'], 3)} nas "
            f"árvores, em {lacrados} clientes nunca vistos"
        ),
        leitura="a diferença existe e é pequena, e o escore dá para explicar cliente a cliente",
        fonte=fonte,
        limite=limite,
        reproduzir=refazer,
        termos="machine learning regressão logística scorecard boosting discriminação KS acerto",
        grupos=f"escore={numero(escore['gini'], 3)}; árvores={numero(arvores['gini'], 3)}",
    )
    sensiveis = comparacao["diferencas"]["ganho dos dados sensíveis"]
    yield Fato(
        chave="modelo:dados-sensiveis",
        pergunta="Usar sexo, idade e escolaridade melhora o modelo de crédito?",
        valor=(
            f"ganho de {numero(sensiveis['gini'], 4)} de Gini, com intervalo entre "
            f"{numero(sensiveis['menor'], 4)} e {numero(sensiveis['maior'], 4)}"
        ),
        leitura=(
            "o intervalo inclui zero: discriminar por esses dados não compra acerto nenhum"
            if sensiveis["menor"] <= 0 <= sensiveis["maior"]
            else "o intervalo não inclui zero: há diferença, e ela precisa ser justificada"
        ),
        fonte=fonte,
        limite=limite,
        reproduzir=refazer,
        termos="discriminação justiça viés gênero mulher homem LGPD sensíveis",
        sentido="melhora=sim" if sensiveis["menor"] > 0 else "melhora=não",
    )
    total = next(e for e in provisao["estagios"] if e["estagio"] == "total")
    yield Fato(
        chave="provisao:cobertura",
        pergunta="Quanto da carteira vira provisão de perda esperada pelo IFRS 9?",
        valor=f"{porcento(total['cobertura'])} da exposição",
        leitura=(
            "no primeiro estágio a provisão cobre o próximo ano, e nos outros, a vida inteira do "
            "contrato"
        ),
        fonte=fonte,
        limite=(
            f"a perda depois da cobrança, de {porcento(provisao['hipoteses']['lgd'], 0)}, é hipótese "
            "declarada e não estimativa, porque a base não traz recuperação"
        ),
        reproduzir="anteparo provisionar, no projeto Anteparo",
        termos="reserva perda esperada estágio CMN 4.966 banco calote",
    )
    variacoes = {(s["hipotese"], s["valor"]): s["variacao"] for s in provisao["sensibilidade"]}
    pela_perda = porcento(variacoes[("perda depois da cobrança", "85%")])
    pelos_juros = porcento(variacoes[("juros ao ano", "12%")])
    yield Fato(
        chave="provisao:hipotese",
        pergunta="Qual hipótese mais muda o valor da provisão de crédito?",
        valor=f"supor 85% de perda depois da cobrança aumenta a provisão em {pela_perda}",
        leitura=f"trocar os juros de 18% para 12% ao ano muda só {pelos_juros}",
        fonte=fonte,
        limite=limite,
        reproduzir="anteparo provisionar, no projeto Anteparo",
        termos="sensibilidade premissa LGD IFRS 9 move pesa impacto",
        grupos=f"perda={pela_perda}; juros={pelos_juros}",
    )
    yield Fato(
        chave="provisao:um-mes",
        pergunta="Medir o aumento de risco com um mês só muda a provisão?",
        valor=f"a provisão fica {numero(provisao['erro_se_usar_um_mes'])} vezes maior",
        leitura="o risco de um mês não é o risco de um ano, e trocar um pelo outro distorce a conta",
        fonte=fonte,
        limite=limite,
        reproduzir="anteparo treinar, no projeto Anteparo",
        termos="horizonte doze meses erro aumento significativo estágio 2",
        sentido="tamanho=maior" if provisao["erro_se_usar_um_mes"] > 1 else "tamanho=menor",
    )
    em_dia, atrasado = dados["migracao"]["chance_12m"][:2]
    yield Fato(
        chave="migracao:doze-meses",
        pergunta="Qual é a chance de um cliente virar inadimplente em um ano?",
        valor=f"{porcento(em_dia)} para quem está em dia e {porcento(atrasado)} para quem está em atraso",
        leitura=f"estar em atraso multiplica a chance por {numero(atrasado / em_dia, 1)}",
        fonte=fonte,
        limite=limite,
        reproduzir=refazer,
        termos="probabilidade migração rolagem atraso deixar de pagar default",
        sentido="muda=sim",
        grupos=f"em_dia={porcento(em_dia)}; atraso={porcento(atrasado)}",
    )
    projecao = dados["projecao"]
    yield Fato(
        chave="projecao:erro",
        pergunta="Dá para prever a inadimplência dos próximos meses?",
        valor=(
            f"o modelo erra {numero(projecao['erro_do_modelo'])} ponto percentual seis meses à "
            f"frente, e repetir a taxa de hoje erra {numero(projecao['erro_do_palpite'])}"
        ),
        leitura=(
            f"o ganho vai de {porcento(projecao['ganho_menor'])} a {porcento(projecao['ganho_maior'])}, "
            + (
                "e como o intervalo inclui zero, não dá para garantir que o modelo ganhe sempre"
                if projecao["ganho_menor"] <= 0
                else "sempre a favor do modelo"
            )
        ),
        fonte=f"séries do Banco Central e do IBGE, {projecao['meses_testados']} previsões refeitas",
        limite="seis meses são o horizonte testado, e choque que nunca aconteceu não aparece no teste",
        reproduzir=refazer,
        termos="previsão projeção futuro vai subir estimar desemprego juros",
        sentido="certeza=não" if projecao["ganho_menor"] <= 0 else "",
        grupos=(
            f"previsão={numero(projecao['erro_do_modelo'])}; "
            f"repetir={numero(projecao['erro_do_palpite'])}"
        ),
    )


def _duracao(dados: Json) -> Iterator[Fato]:
    conta, curva = dados["comparacao_das_duas_contas"], dados["curva"]
    fonte = (
        f"API pública do CNJ (DataJud), {numero(curva['n'], 0)} processos do TJSP abertos em 2019"
    )
    limite = "a coleta veio incompleta, de um tribunal só e de uma classe de processo só"
    yield Fato(
        chave="judicial:duracao",
        pergunta="Quanto tempo dura um processo judicial?",
        valor=(
            f"metade termina em até {numero(conta['mediana_kaplan_meier'], 0)} dias, e um em cada "
            f"quatro passa de {numero(curva['terceiro_quartil'], 0)} dias"
        ),
        leitura="a conta inclui os processos que ainda não terminaram, que são os mais demorados",
        fonte=fonte,
        limite=limite,
        reproduzir="python experimentos/02_duracao.py, no projeto Decurso",
        termos="justiça ação demora prazo anos tribunal causa contingência",
    )
    yield Fato(
        chave="judicial:conta-errada",
        pergunta="Calcular a duração só com os processos encerrados dá certo?",
        valor=(
            f"dá {numero(conta['mediana_dos_encerrados'], 0)} dias, contra "
            f"{numero(conta['mediana_kaplan_meier'], 0)} dias quando entram os que ainda correm"
        ),
        leitura=f"deixar de fora {porcento(curva['fracao_censurada'])} da base puxa a conta para baixo",
        fonte=fonte,
        limite=limite,
        reproduzir="python experimentos/02_duracao.py, no projeto Decurso",
        termos="planilha média censura sobrevivência Kaplan-Meier viés terminados",
        grupos=(
            f"encerrados={numero(conta['mediana_dos_encerrados'], 0)}; "
            f"todos={numero(conta['mediana_kaplan_meier'], 0)}"
        ),
    )


def _texto_legislativo(dados: Json) -> Iterator[Fato]:
    metricas = dados["metricas"]
    teste = numero(metricas["tfidf_linear"]["n"], 0)
    fonte = f"API da Câmara dos Deputados, {teste} proposições de {dados['ano_de_teste']}"
    limite = "o tema oficial é dado por pessoas, e proposta pode ter mais de um tema"
    yield Fato(
        chave="legislativo:temas",
        pergunta="Um modelo consegue classificar o tema de projetos de lei?",
        valor=(
            f"micro-F1 de {numero(metricas['tfidf_linear']['micro_f1'], 3)}, contra "
            f"{numero(metricas['por_palavra_chave']['micro_f1'], 3)} da busca por palavra"
        ),
        leitura="o modelo foi testado num ano inteiro que ele nunca viu",
        fonte=fonte,
        limite=limite,
        reproduzir="python experimentos/base_completa.py, no projeto Verbete",
        termos="classificador texto câmara proposição assunto regulação NLP",
        grupos=(
            f"modelo={numero(metricas['tfidf_linear']['micro_f1'], 3)}; "
            f"palavra={numero(metricas['por_palavra_chave']['micro_f1'], 3)}"
        ),
    )
    vazou = dados["vazamento_da_indexacao"]["micro_f1"]
    yield Fato(
        chave="legislativo:vazamento",
        pergunta="Quanto um campo contaminado infla o resultado de um modelo de texto?",
        valor=(
            f"{numero(vazou['valor'], 3)} de micro-F1 a mais, com intervalo entre "
            f"{numero(vazou['de'], 3)} e {numero(vazou['ate'], 3)}"
        ),
        leitura="o campo é preenchido por quem dá o tema, e não existe no dia em que o texto chega",
        fonte=fonte,
        limite=limite,
        reproduzir="python experimentos/base_completa.py, no projeto Verbete",
        termos="vazamento leakage indexação engano otimista métrica",
    )


def _contato(dados: Json) -> Iterator[Fato]:
    visita, compra = dados["efeito_medio"]["visit"], dados["efeito_medio"]["conversion"]
    fonte = f"experimento público de Kevin Hillstrom, {numero(dados['n'], 0)} pessoas sorteadas"
    limite = "é e-mail de loja de 2008, usado aqui como análogo; nenhuma dívida foi cobrada"
    yield Fato(
        chave="contato:visita",
        pergunta="Contatar o cliente muda o que ele faz, ou ele já ia agir sozinho?",
        valor=(
            f"{porcento(visita['taxa_tratado'])} de quem recebeu contato agiu, contra "
            f"{porcento(visita['taxa_controle'])} de quem não recebeu"
        ),
        leitura="a maior parte de quem agiu teria agido sem contato, e aí o contato só custa",
        fonte=fonte,
        limite=limite,
        reproduzir="python experimentos/02_uplift.py, no projeto Trato",
        termos="uplift campanha mensagem cobrança efeito incremental ligação e-mail",
        sentido="muda=sim",
        grupos=(
            f"com_contato={porcento(visita['taxa_tratado'])}; "
            f"sem_contato={porcento(visita['taxa_controle'])}"
        ),
    )
    yield Fato(
        chave="contato:compra",
        pergunta="Quanto o contato aumenta a conversão?",
        valor=(
            f"de {porcento(compra['taxa_controle'], 2)} para {porcento(compra['taxa_tratado'], 2)}"
        ),
        leitura="o aumento parece grande em proporção e é de meio ponto percentual no total",
        fonte=fonte,
        limite=limite,
        reproduzir="python experimentos/02_uplift.py, no projeto Trato",
        termos="venda compra pagamento taxa campanha uplift",
        sentido=(
            "tendência=alta"
            if compra["taxa_tratado"] > compra["taxa_controle"]
            else "tendência=baixa"
        ),
    )


@dataclass(frozen=True)
class Leitor:
    projeto: str
    arquivo: str
    ler: Callable[[Json], Iterator[Fato]]


LEITORES = (
    Leitor("prumo", "resultados/persistencia.json", _persistencia),
    Leitor("prumo", "resultados/taxa.json", _taxa),
    Leitor("anteparo", "painel/dados.json", _panorama),
    Leitor("anteparo", "resultados/relatorio.json", _modelo_de_credito),
    Leitor("decurso", "resultados/duracao.json", _duracao),
    Leitor("verbete", "resultados/base_completa.json", _texto_legislativo),
    Leitor("trato", "resultados/cartao_do_dado.json", _contato),
)


def _achar(raizes: list[Path], leitor: Leitor) -> Path | None:
    for raiz in raizes:
        caminho = raiz / leitor.projeto / leitor.arquivo
        if caminho.is_file():
            return caminho
    return None


def montar(raizes: list[Path]) -> tuple[list[Fato], dict[str, str]]:
    """Fatos de todos os artefatos achados e o resumo SHA-256 de cada arquivo lido.

    Artefato ausente é estado previsto: os fatos dele não entram e o agente passa
    a dizer que não sabe. Artefato quebrado não é, e para tudo.
    """
    fatos: list[Fato] = []
    lidos: dict[str, str] = {}
    for leitor in LEITORES:
        caminho = _achar(raizes, leitor)
        if caminho is None:
            continue
        bruto = caminho.read_bytes()
        try:
            fatos.extend(leitor.ler(json.loads(bruto)))
        except (KeyError, IndexError, TypeError, StopIteration, ValueError) as erro:
            raise ArtefatoInvalido(f"{leitor.projeto}/{leitor.arquivo}: {erro!r}") from erro
        lidos[f"{leitor.projeto}/{leitor.arquivo}"] = hashlib.sha256(bruto).hexdigest()
    return sorted(fatos, key=lambda f: f.chave), lidos
