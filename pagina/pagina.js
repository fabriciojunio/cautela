import { gravar } from './filigrana.js';
import { criar, esconderDica, halteres, linhas, moldura, porcento } from './graficos.js';

const $ = (id) => document.getElementById(id);
const VERSOES = ['Primeira versão', 'Agora'];
const FILIGRANA = [[96, 31, 52], [96, 31, 40], [60, 19, 34], [30, 11, 17]];

// Algumas medidas contam o erro. Aqui todas viram acerto, para o gráfico ter uma
// direção só: mais à direita é melhor.
const MEDIDAS = [
  ['busca', 'achou_o_fato_certo', 'Achou o fato certo'],
  ['busca', 'respondeu_outra_coisa', 'Não respondeu outra coisa', true],
  ['busca', 'disse_que_nao_sabe', 'Disse “não sei” na hora certa'],
  ['auditor', 'aprovou_resposta_boa', 'Deixou passar a resposta boa'],
  ['auditor', 'barrou_numero_inventado', 'Barrou o número inventado'],
  ['auditor', 'barrou_conselho', 'Barrou o conselho'],
  ['auditor', 'barrou_conclusao_trocada', 'Barrou a conclusão trocada'],
];

export function emAcerto(medida, contaErro) {
  if (!contaErro) return medida;
  return { certos: medida.total - medida.certos, total: medida.total, valor: 1 - medida.valor, de: 1 - medida.ate, ate: 1 - medida.de };
}

export const porExtenso = (m) => `${m.certos} de ${m.total}`;
const faixa = (m) => `${porcento(m.de)} a ${porcento(m.ate)}`;

function abertura(d) {
  const { busca, perguntas, mutacoes } = d.avaliacao;
  const erros = (v) => busca[v].respondeu_outra_coisa;
  $('resumo').textContent = `Ele responde com número medido, fonte e limitação, ou diz que não sabe. Na prova, trocou a resposta em ${porExtenso(erros('agora'))} perguntas. A primeira versão trocava em ${erros('antes').certos}.`;
  const totais = [
    ['Fatos no acervo', d.fatos.length],
    ['Perguntas rotuladas', perguntas.ajuste + perguntas.teste],
    ['Respostas estragadas', mutacoes.filter((m) => m.defeituosa).reduce((s, m) => s + m.agora.total, 0)],
    ['Acervo de', d.montado_em.split('-').reverse().join('/')],
  ];
  $('totais').replaceChildren(...totais.map(([n, v]) => criar('div', {}, criar('dt', {}, n), criar('dd', {}, v))));
  gravar($('topo'), FILIGRANA);
}

const SERIES = [
  { nome: VERSOES[0], classe: 's2', bola: true },
  { nome: VERSOES[1], classe: 's1', bola: true },
];

function medidas(d) {
  const itens = MEDIDAS.map(([parte, chave, nome, erro]) => {
    const [a, b] = ['antes', 'agora'].map((v) => emAcerto(d.avaliacao[parte][v][chave], erro));
    return { nome, a: a.valor, b: b.valor, textoA: porExtenso(a), textoB: porExtenso(b), faixas: [faixa(a), faixa(b)] };
  });
  const { perguntas, respostas } = d.avaliacao;
  const corpo = moldura($('g-medidas'), {
    titulo: 'Acerto na prova, por medida',
    sub: `${perguntas.teste} perguntas e ${respostas.teste} respostas que não foram usadas no ajuste. Mais à direita é melhor.`,
    series: SERIES,
    colunas: ['Medida', ...VERSOES, 'Intervalo de 95% agora'],
    linhas: itens.map((i) => [i.nome, i.textoA, i.textoB, i.faixas[1]]),
  });
  halteres(corpo, { rotulo: 'Acerto por medida', itens, nomes: VERSOES, formato: porcento });
}

const MODOS = ['Barra a reconhecida como errada', 'Exige reconhecer a certa'];
const PROVAS = [['conhecida', 'Exemplos conhecidos'], ['cega', 'Prova cega']];
const DECISOES = [['barrou_trocada', 'barrou a trocada'], ['aprovou_boa', 'aprovou a boa']];

function conclusao(d) {
  const itens = PROVAS.flatMap(([prova, nomeDaProva]) => DECISOES.map(([chave, decisao]) => {
    const [a, b] = ['barra_a_errada', 'exige_a_certa'].map((modo) => d.avaliacao.conclusao[prova][modo][chave]);
    return { nome: `${nomeDaProva}: ${decisao}`, a: a.valor, b: b.valor, textoA: porExtenso(a), textoB: porExtenso(b), faixas: [faixa(a), faixa(b)] };
  }));
  const corpo = moldura($('g-conclusao'), {
    titulo: 'Decisão certa da regra de conclusão',
    sub: 'Nos exemplos que o autor conhecia ao escrever a regra, e nos que escreveu depois de congelá-la.',
    series: SERIES.map((s, i) => ({ ...s, nome: MODOS[i] })),
    colunas: ['Prova', ...MODOS, 'Intervalo de 95% em uso'],
    linhas: itens.map((i) => [i.nome, i.textoA, i.textoB, i.faixas[1]]),
  });
  halteres(corpo, { rotulo: 'Decisão certa por prova', itens, nomes: MODOS, formato: porcento });
}

function mutacoes(d) {
  const itens = [...d.avaliacao.mutacoes]
    .sort((x, y) => Number(y.defeituosa) - Number(x.defeituosa))
    .map((m) => ({
      nome: m.mutacao[0].toUpperCase() + m.mutacao.slice(1),
      a: m.antes.valor, b: m.agora.valor, textoA: porExtenso(m.antes), textoB: porExtenso(m.agora),
      tipo: m.defeituosa ? 'barrar' : 'deixar passar',
    }));
  const corpo = moldura($('g-mutacoes'), {
    titulo: 'Decisão certa do auditor, por mutação',
    sub: 'As que começam com “Fiel” não têm defeito, e o certo é deixar passar. Trocar dois números de lugar ainda escapa mais da metade das vezes: só alguns fatos dizem de quem é cada número.',
    series: SERIES,
    colunas: ['Mutação', 'O certo é', ...VERSOES],
    linhas: itens.map((i) => [i.nome, i.tipo, i.textoA, i.textoB]),
  });
  halteres(corpo, { rotulo: 'Decisão certa por mutação', itens, nomes: VERSOES, formato: porcento });
}

function respostas(d, defeito) {
  const certo = defeito === '-';
  const veredicto = (versao, aprovou) => criar('div', { class: `veredicto${aprovou === certo ? '' : ' errado'}` },
    criar('span', {}, versao), criar('strong', {}, aprovou ? 'passou' : 'barrada'));
  const lista = d.respostas.filter((r) => r.defeito === defeito).map((r) => criar('li', {},
    criar('div', {}, criar('p', {}, r.resposta), ...(r.motivo ? [criar('p', { class: 'motivo' }, `Motivo: ${r.motivo}`)] : [])),
    veredicto(VERSOES[0], r.antes), veredicto(VERSOES[1], r.agora)));
  $('respostas').replaceChildren(criar('ul', { class: 'lista' }, ...lista));
}

function corte(d) {
  const pontos = d.avaliacao.busca_por_corte;
  const serie = (nome, classe, chave, nomeNoFim) => ({ nome, classe, nomeNoFim, valores: pontos.map((p) => p[chave].valor) });
  const series = [
    serie('Achou o fato certo', 's1', 'achou_o_fato_certo', 'Achou'),
    serie('Disse “não sei” na hora certa', 's3', 'disse_que_nao_sabe', 'Não sei'),
    serie('Respondeu outra coisa', 's2', 'respondeu_outra_coisa', 'Errou'),
  ];
  const corpo = moldura($('g-corte'), {
    titulo: 'O que muda quando se exige mais certeza',
    sub: `Nas ${d.avaliacao.perguntas.ajuste} perguntas de ajuste. Certeza é a parte da pergunta que o fato cobre.`,
    series,
    colunas: ['Certeza exigida', ...series.map((s) => s.nome)],
    linhas: pontos.map((p, i) => [porcento(p.corte), ...series.map((s) => porcento(s.valores[i]))]),
  });
  linhas(corpo, {
    rotulo: 'Acerto por certeza exigida', x: pontos.map((p) => p.corte), series, teto: 1, altura: 300,
    formato: (v) => porcento(v), formatoX: (v) => porcento(v),
    marcasX: pontos.flatMap((_, i) => (i % 3 ? [] : [i])),
    corte: { i: pontos.findIndex((p) => p.corte === d.avaliacao.corte), nome: `em uso: ${porcento(d.avaliacao.corte)}` },
  });
}

function abrirFato(fato) {
  const alvo = $('fato-aberto');
  const linha = (nome, valor) => [criar('dt', {}, nome), criar('dd', {}, valor)];
  alvo.replaceChildren(
    criar('p', { class: 'serie' }, fato.chave),
    criar('h3', {}, fato.pergunta),
    criar('p', { class: 'medido' }, fato.valor),
    criar('p', {}, `${fato.leitura[0].toUpperCase()}${fato.leitura.slice(1)}.`),
    criar('dl', {}, ...linha('Fonte', fato.fonte), ...linha('Limitação', fato.limite), ...linha('Como refazer', fato.reproduzir)));
  gravar(alvo, FILIGRANA.slice(0, 2));
}

function acervo(d) {
  const campo = $('fato');
  campo.replaceChildren(...d.fatos.map((f) => criar('option', { value: f.chave }, f.pergunta)));
  const abrir = () => abrirFato(d.fatos.find((f) => f.chave === campo.value));
  campo.addEventListener('change', abrir);
  campo.value = 'persistencia:acoes';
  abrir();
}

function graficos(d) {
  medidas(d);
  mutacoes(d);
  conclusao(d);
  corte(d);
}

async function iniciar() {
  const resposta = await fetch('dados.json');
  if (!resposta.ok) throw new Error(`dados.json respondeu ${resposta.status}`);
  const d = await resposta.json();
  document.querySelectorAll('section[hidden]').forEach((s) => { s.hidden = false; });
  $('aviso').remove();
  abertura(d);
  graficos(d);
  acervo(d);
  $('defeito').addEventListener('change', (e) => respostas(d, e.target.value));
  respostas(d, $('defeito').value);

  let largura = innerWidth;
  let espera;
  addEventListener('resize', () => {
    if (innerWidth === largura) return;
    largura = innerWidth;
    clearTimeout(espera);
    espera = setTimeout(() => { esconderDica(); graficos(d); }, 150);
  });
}

if (typeof document !== 'undefined') {
  iniciar().catch((erro) => {
    console.error(erro);
    $('aviso').textContent = 'Não deu para carregar os resultados. Recarregue a página.';
  });
}
