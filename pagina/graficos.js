// Formas de gráfico. Só desenham: não sabem o que é busca ou auditor.
// Todo texto entra por textContent.

const SVG = 'http://www.w3.org/2000/svg';
const numero = new Intl.NumberFormat('pt-BR');
export const inteiro = (v) => numero.format(Math.round(v));
export const decimal = (v, casas = 2) =>
  v.toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas });
export const porcento = (v, casas = 0) => `${decimal(v * 100, casas)}%`;

export function criar(nome, atributos = {}, ...filhos) {
  const e = document.createElement(nome);
  return completar(e, atributos, filhos);
}

function desenhar(nome, atributos = {}, ...filhos) {
  return completar(document.createElementNS(SVG, nome), atributos, filhos);
}

function completar(e, atributos, filhos) {
  for (const [k, v] of Object.entries(atributos)) e.setAttribute(k, v);
  e.append(...filhos.map((f) => (typeof f === 'object' ? f : String(f))));
  return e;
}

export function escala([de, ate], [inicio, fim]) {
  const vao = ate - de || 1;
  return (v) => inicio + ((v - de) / vao) * (fim - inicio);
}

export function marcas(maximo, alvo = 4) {
  if (!(maximo > 0)) return [0, 1];
  const bruto = maximo / alvo;
  const base = 10 ** Math.floor(Math.log10(bruto));
  const passo = [1, 2, 2.5, 5, 10].map((m) => m * base).find((p) => p >= bruto);
  const saida = [];
  for (let i = 0; i * passo < maximo + passo * 0.999; i += 1) saida.push(Number((i * passo).toPrecision(12)));
  return saida;
}

export function moldura(alvo, { titulo, sub, series = [], colunas, linhas }) {
  const corpo = criar('div');
  alvo.replaceChildren(criar('h3', {}, titulo));
  if (sub) alvo.append(criar('p', { class: 'sub' }, sub));
  if (series.length > 1) {
    alvo.append(criar('ul', { class: 'legenda' }, ...series.map((s) =>
      criar('li', {}, criar('span', { class: `chave ${s.bola ? 'bola ' : ''}${s.classe}` }), s.nome))));
  }
  alvo.append(corpo, tabela(titulo, colunas, linhas));
  return corpo;
}

function tabela(titulo, colunas, linhas) {
  const cabeca = criar('tr', {}, ...colunas.map((c) => criar('th', { scope: 'col' }, c)));
  const corpo = linhas.map((l) => criar('tr', {}, ...l.map((c) => criar('td', {}, c ?? 'sem dado'))));
  return criar('details', {},
    criar('summary', {}, 'Ver os números em tabela'),
    criar('div', { class: 'rolagem', tabindex: '0', role: 'region', 'aria-label': `Tabela: ${titulo}` },
      criar('table', {}, criar('thead', {}, cabeca), criar('tbody', {}, ...corpo))));
}

function mostrarDica(x, y, titulo, itens) {
  const dica = document.getElementById('dica');
  dica.replaceChildren(criar('div', { class: 'titulo' }, titulo), ...itens.map((i) =>
    criar('div', {}, ...(i.classe ? [criar('span', { class: `chave ${i.classe}` })] : []), criar('strong', {}, i.valor), i.nome ?? '')));
  dica.hidden = false;
  const { width, height } = dica.getBoundingClientRect();
  dica.style.left = `${Math.max(8, Math.min(x + 14, innerWidth - width - 8))}px`;
  dica.style.top = `${Math.max(8, y - height - 14)}px`;
}

export function esconderDica() {
  document.getElementById('dica').hidden = true;
}

function ligarDica(e, conteudo) {
  const abrir = (x, y) => mostrarDica(x, y, ...conteudo());
  e.addEventListener('pointermove', (ev) => abrir(ev.clientX, ev.clientY));
  e.addEventListener('pointerleave', esconderDica);
  e.addEventListener('focus', () => {
    const r = e.getBoundingClientRect();
    abrir(r.left + r.width / 2, r.top);
  });
  e.addEventListener('blur', esconderDica);
}

const larguraDe = (alvo) => Math.max(280, Math.round(alvo.clientWidth || 600));

function tela(alvo, altura, rotulo) {
  const largura = larguraDe(alvo);
  const svg = desenhar('svg', { viewBox: `0 0 ${largura} ${altura}`, role: 'group', 'aria-label': rotulo });
  alvo.replaceChildren(svg);
  return { svg, largura };
}

// Tira marcas do eixo quando a tela é estreita demais para todas.
export function semSobrepor(indices, posicao, minimo = 38) {
  let ultima = -Infinity;
  return indices.filter((i) => {
    if (posicao(i) - ultima < minimo) return false;
    ultima = posicao(i);
    return true;
  });
}

// Linhas com nome no fim, leitura por posição e uma marca vertical opcional.
export function linhas(alvo, { rotulo, x, series, formato, formatoX = String, teto, base = 0, altura = 260, margemFim = 92, marcasX, corte }) {
  const { svg, largura } = tela(alvo, altura, rotulo);
  const m = { cima: 12, baixo: 28, lado: 48 };
  const maximo = teto ?? Math.max(...series.flatMap((s) => (s.alto ?? s.valores).filter((v) => v !== null)));
  const ys = marcas(maximo - base).map((v) => v + base);
  const ey = escala([base, ys.at(-1)], [altura - m.baixo, m.cima]);
  const ex = escala([0, x.length - 1], [m.lado, largura - margemFim]);
  for (const v of ys) {
    svg.append(
      desenhar('line', { class: 'grade', x1: m.lado, x2: largura - margemFim, y1: ey(v), y2: ey(v) }),
      desenhar('text', { class: 'eixo', x: m.lado - 8, y: ey(v) + 4, 'text-anchor': 'end' }, formato(v)));
  }
  for (const i of semSobrepor(marcasX ?? x.map((_, k) => k), ex)) {
    svg.append(desenhar('text', { class: 'eixo', x: ex(i), y: altura - 8, 'text-anchor': 'middle' }, formatoX(x[i])));
  }
  if (corte) {
    svg.append(
      desenhar('line', { class: 'referencia', x1: ex(corte.i), x2: ex(corte.i), y1: m.cima, y2: altura - m.baixo }),
      desenhar('text', { x: ex(corte.i) + 6, y: (m.cima + altura - m.baixo) / 2 }, corte.nome));
  }
  const fins = [];
  for (const s of series) {
    let caminho = '';
    s.valores.forEach((v, i) => {
      if (v === null) return;
      caminho += `${caminho && s.valores[i - 1] !== null ? 'L' : 'M'}${ex(i).toFixed(1)} ${ey(v).toFixed(1)}`;
    });
    svg.append(desenhar('path', { class: `linha ${s.classe}`, d: caminho }));
    const ultimo = s.valores.findLastIndex((v) => v !== null);
    if (s.nomeNoFim) fins.push({ s, i: ultimo, y: ey(s.valores[ultimo]) });
    svg.append(desenhar('circle', { class: `ponto ${s.classe}`, cx: ex(ultimo), cy: ey(s.valores[ultimo]), r: 4.5 }));
  }
  fins.sort((a, b) => a.y - b.y);
  fins.forEach((f, k) => {
    const y = k ? Math.max(f.y, fins[k - 1].usado + 15) : f.y;
    f.usado = y;
    svg.append(desenhar('text', { class: 'forte', x: ex(f.i) + 10, y: y + 4 }, f.s.nomeNoFim));
  });
  leituraPorPosicao(svg, { x, series, formato, formatoX, ex, ey, topo: m.cima, base: altura - m.baixo, inicio: m.lado, fim: largura - margemFim, rotulo });
}

function leituraPorPosicao(svg, o) {
  const guia = desenhar('line', { class: 'guia', y1: o.topo, y2: o.base, visibility: 'hidden' });
  const alvo = desenhar('rect', { class: 'alvo', x: o.inicio, y: o.topo, width: o.fim - o.inicio, height: o.base - o.topo, tabindex: 0, role: 'slider', 'aria-label': `${o.rotulo}. Use as setas para ler os valores`, 'aria-valuemin': 0, 'aria-valuemax': o.x.length - 1 });
  let atual = o.x.length - 1;
  const mostrar = (i, cx, cy) => {
    atual = Math.max(0, Math.min(o.x.length - 1, i));
    guia.setAttribute('x1', o.ex(atual));
    guia.setAttribute('x2', o.ex(atual));
    guia.setAttribute('visibility', 'visible');
    const itens = o.series.filter((s) => s.valores[atual] !== null)
      .map((s) => ({ classe: s.classe, nome: s.nome, valor: o.formato(s.valores[atual], true) }));
    alvo.setAttribute('aria-valuenow', atual);
    alvo.setAttribute('aria-valuetext', `${o.formatoX(o.x[atual])}: ${itens.map((i2) => `${i2.nome} ${i2.valor}`).join(', ')}`);
    mostrarDica(cx, cy, o.formatoX(o.x[atual], true), itens);
  };
  const noCentro = (i) => {
    const r = svg.getBoundingClientRect();
    const zoom = r.width / svg.viewBox.baseVal.width;
    mostrar(i, r.left + o.ex(Math.max(0, Math.min(o.x.length - 1, i))) * zoom, r.top + 40);
  };
  const fechar = () => { guia.setAttribute('visibility', 'hidden'); esconderDica(); };
  alvo.addEventListener('pointermove', (ev) => {
    const r = svg.getBoundingClientRect();
    const px = ((ev.clientX - r.left) / r.width) * svg.viewBox.baseVal.width;
    mostrar(Math.round(((px - o.inicio) / (o.fim - o.inicio)) * (o.x.length - 1)), ev.clientX, ev.clientY);
  });
  alvo.addEventListener('pointerleave', fechar);
  alvo.addEventListener('blur', fechar);
  alvo.addEventListener('focus', () => noCentro(atual));
  alvo.addEventListener('keydown', (ev) => {
    const passo = { ArrowRight: 1, ArrowLeft: -1, PageUp: 12, PageDown: -12 }[ev.key];
    if (!passo) return;
    ev.preventDefault();
    noCentro(atual + passo);
  });
  svg.append(guia, alvo);
}

// Dois momentos do mesmo item, ligados por um traço.
export function halteres(alvo, { rotulo, itens, nomes, formato }) {
  const estreita = larguraDe(alvo) < 560;
  const passo = estreita ? 46 : 32;
  const { svg, largura } = tela(alvo, itens.length * passo + 28, rotulo);
  const inicio = estreita ? 12 : Math.round(largura * 0.4);
  const ex = escala([0, 1], [inicio, largura - 16]);
  const fundo = itens.length * passo + 4;
  for (const v of [0, 0.25, 0.5, 0.75, 1]) {
    svg.append(
      desenhar('line', { class: 'grade', x1: ex(v), x2: ex(v), y1: 0, y2: fundo }),
      desenhar('text', { class: 'eixo', x: ex(v), y: fundo + 18, 'text-anchor': 'middle' }, formato(v)));
  }
  itens.forEach((item, k) => {
    const y = k * passo + (estreita ? 32 : 16);
    const alcance = desenhar('rect', { class: 'alvo', x: 0, y: y - (estreita ? 28 : 14), width: largura, height: passo - 4, tabindex: 0, role: 'img', 'aria-label': `${item.nome}: ${nomes[0]} ${formato(item.a)}, ${nomes[1]} ${formato(item.b)}` });
    ligarDica(alcance, () => [item.nome, [
      { classe: 's2', valor: item.textoA ?? formato(item.a), nome: nomes[0] },
      { classe: 's1', valor: item.textoB ?? formato(item.b), nome: nomes[1] }]]);
    svg.append(
      desenhar('text', { class: 'forte', ...(estreita ? { x: inicio, y: y - 14 } : { x: inicio - 14, y: y + 4, 'text-anchor': 'end' }) }, item.nome),
      desenhar('line', { class: 'traco sq', x1: ex(item.a), x2: ex(item.b), y1: y, y2: y }),
      desenhar('circle', { class: 'ponto s2', cx: ex(item.a), cy: y, r: 6 }),
      desenhar('circle', { class: 'ponto s1', cx: ex(item.b), cy: y, r: 6 }),
      alcance);
  });
}
