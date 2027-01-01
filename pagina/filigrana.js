// Filigrana de certificado: a mesma curva de ateliê de gravura, calculada.
// Um ponto preso a um círculo que rola dentro de outro. É enfeite, e por isso
// fica fora da árvore de acessibilidade.

const SVG = 'http://www.w3.org/2000/svg';

// Devolve o caminho fechado de uma hipotrocoide centrada em (0, 0).
export function roseta(fixo, movel, distancia, passos = 720) {
  const voltas = movel / maiorDivisor(fixo, movel);
  const pontos = [];
  for (let i = 0; i <= passos * voltas; i += 1) {
    const t = (i / passos) * 2 * Math.PI;
    const giro = ((fixo - movel) / movel) * t;
    const x = (fixo - movel) * Math.cos(t) + distancia * Math.cos(giro);
    const y = (fixo - movel) * Math.sin(t) - distancia * Math.sin(giro);
    pontos.push(`${x.toFixed(2)} ${y.toFixed(2)}`);
  }
  return `M${pontos.join('L')}Z`;
}

export function maiorDivisor(a, b) {
  return b ? maiorDivisor(b, a % b) : a;
}

export function gravar(alvo, camadas) {
  const svg = document.createElementNS(SVG, 'svg');
  svg.setAttribute('viewBox', '-110 -110 220 220');
  svg.setAttribute('aria-hidden', 'true');
  svg.setAttribute('class', 'filigrana');
  for (const [fixo, movel, distancia] of camadas) {
    const caminho = document.createElementNS(SVG, 'path');
    caminho.setAttribute('d', roseta(fixo, movel, distancia, 240));
    svg.append(caminho);
  }
  alvo.prepend(svg);
}
