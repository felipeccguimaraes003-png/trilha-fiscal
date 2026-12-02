import axe from 'axe-core';

/** Roda o axe no container. Contraste de cor fica de fora: o jsdom não calcula estilos. */
export async function violacoes(container: Element) {
  const resultado = await axe.run(container, { rules: { 'color-contrast': { enabled: false } } });
  return resultado.violations.map((v) => `${v.id}: ${v.help} (${v.nodes.length})`);
}
