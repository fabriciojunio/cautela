import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { maiorDivisor, roseta } from './filigrana.js';
import { escala, marcas, semSobrepor } from './graficos.js';
import { emAcerto, porExtenso } from './pagina.js';

const dados = JSON.parse(readFileSync(new URL('dados.json', import.meta.url), 'utf8'));
const html = readFileSync(new URL('index.html', import.meta.url), 'utf8');
const script = readFileSync(new URL('pagina.js', import.meta.url), 'utf8');

test('medida que conta erro vira acerto, com o intervalo virado também', () => {
  const erro = { certos: 1, total: 4, valor: 0.25, de: 0.1, ate: 0.6 };
  assert.deepEqual(emAcerto(erro, true), { certos: 3, total: 4, valor: 0.75, de: 0.4, ate: 0.9 });
  assert.equal(emAcerto(erro), erro);
  assert.equal(porExtenso(erro), '1 de 4');
});

test('a roseta fecha no ponto em que começou', () => {
  const pontos = roseta(96, 31, 40, 60).slice(1, -1).split('L');
  assert.equal(pontos[0], pontos.at(-1).replace('-0.00', '0.00'));
  assert.equal(maiorDivisor(96, 36), 12);
});

test('escala, marcas e rótulos', () => {
  assert.equal(escala([0, 1], [10, 20])(0.5), 15);
  assert.deepEqual(marcas(1), [0, 0.25, 0.5, 0.75, 1]);
  assert.deepEqual(semSobrepor([0, 1, 2], (i) => i * 20, 38), [0, 2]);
});

test('todo elemento que o script procura existe na página', () => {
  const procurados = [...script.matchAll(/\$\('([\w-]+)'\)/g)].map((m) => m[1]);
  for (const id of new Set(procurados)) assert.match(html, new RegExp(`id="${id}"`), id);
});

test('a página não carrega nada de fora e não tem código solto', () => {
  assert.doesNotMatch(html, /(?:src|href)="https?:(?!\/\/github\.com\/fabriciojunio)/);
  assert.doesNotMatch(html, /<script(?![^>]*src=)|style="|\son\w+="/);
  assert.doesNotMatch(script, /innerHTML|outerHTML|insertAdjacentHTML/);
});

test('o fato aberto por padrão existe, e todo fato está completo', () => {
  const padrao = script.match(/campo\.value = '([^']+)'/)[1];
  assert.ok(dados.fatos.some((f) => f.chave === padrao));
  for (const f of dados.fatos) assert.ok(f.valor && f.fonte && f.limite && f.reproduzir, f.chave);
});

test('a lista de respostas e o resumo contam a mesma história', () => {
  for (const [defeito, chave] of [['conselho', 'barrou_conselho'], ['numero', 'barrou_numero_inventado'], ['conclusao', 'barrou_conclusao_trocada']]) {
    const daLista = dados.respostas.filter((r) => r.defeito === defeito);
    assert.equal(daLista.filter((r) => !r.agora).length, dados.avaliacao.auditor.agora[chave].certos);
    assert.equal(daLista.filter((r) => !r.antes).length, dados.avaliacao.auditor.antes[chave].certos);
  }
});
