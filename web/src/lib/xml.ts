// Leitura do grupo IBSCBS de um XML, feita no navegador. O arquivo não sai da máquina.

const CAMPOS_ITEM = ['CST', 'cClassTrib', 'vBC', 'pIBSUF', 'vIBSUF', 'pIBSMun', 'vIBSMun', 'vIBS', 'pCBS', 'vCBS'] as const;

export type ItemXml = { nItem: string } & Partial<Record<(typeof CAMPOS_ITEM)[number], string>>;

export interface Totais {
  vBCIBSCBS?: string;
  vIBSUF?: string;
  vIBSMun?: string;
  vIBS?: string;
  vCBS?: string;
}

export interface GrupoLido {
  itens: ItemXml[];
  totais: Totais | null;
}

/** Primeiro descendente com o nome local pedido, ignorando namespace. */
function filho(raiz: Element, nome: string): Element | undefined {
  return Array.from(raiz.getElementsByTagNameNS('*', nome))[0] ?? Array.from(raiz.getElementsByTagName(nome))[0];
}

function texto(raiz: Element | undefined, ...caminho: string[]): string | undefined {
  let atual = raiz;
  for (const nome of caminho) {
    if (!atual) return undefined;
    atual = filho(atual, nome);
  }
  return atual?.textContent?.trim() || undefined;
}

function todos(raiz: Element | Document, nome: string): Element[] {
  const comNs = Array.from(raiz.getElementsByTagNameNS('*', nome));
  return comNs.length ? comNs : Array.from(raiz.getElementsByTagName(nome));
}

export function lerGrupoIbsCbs(conteudo: string): GrupoLido {
  const doc = new DOMParser().parseFromString(conteudo, 'application/xml');
  if (doc.getElementsByTagName('parsererror').length) {
    throw new Error('XML inválido: o arquivo não pôde ser lido como XML.');
  }
  const grupos = todos(doc, 'IBSCBS');
  if (!grupos.length) {
    throw new Error('O arquivo não tem o grupo IBSCBS (IBS e CBS) em nenhum item.');
  }
  const itens = grupos.map((grupo) => {
    const det = grupo.closest('det');
    const item: ItemXml = { nItem: det?.getAttribute('nItem') ?? '' };
    for (const campo of CAMPOS_ITEM) {
      const valor = texto(grupo, campo);
      if (valor !== undefined) item[campo] = valor;
    }
    return item;
  });

  const tot = todos(doc, 'IBSCBSTot')[0];
  const totais: Totais | null = tot
    ? {
        vBCIBSCBS: texto(tot, 'vBCIBSCBS'),
        vIBSUF: texto(tot, 'gIBS', 'gIBSUF', 'vIBSUF'),
        vIBSMun: texto(tot, 'gIBS', 'gIBSMun', 'vIBSMun'),
        vIBS: texto(tot, 'gIBS', 'vIBS'),
        vCBS: texto(tot, 'gCBS', 'vCBS'),
      }
    : null;
  return { itens, totais };
}

export interface Esperado {
  cst: string | null;
  cclasstrib: string | null;
  base: string;
  tributos: Record<string, { valor: string; aliquota: string }>;
}

export interface LinhaConferencia {
  campo: string;
  xml: string | null;
  esperado: string | null;
  ok: boolean;
}

const iguais = (a: string, b: string) => {
  const na = Number(a);
  const nb = Number(b);
  return Number.isFinite(na) && Number.isFinite(nb) && a.trim() !== '' ? na === nb : a === b;
};

/** Compara um item do XML com o resultado da simulação, campo a campo. */
export function conferirXml(item: ItemXml, esperado: Esperado): LinhaConferencia[] {
  const t = esperado.tributos;
  const pares: [string, string | undefined, string | null | undefined][] = [
    ['CST', item.CST, esperado.cst],
    ['cClassTrib', item.cClassTrib, esperado.cclasstrib],
    ['vBC', item.vBC, esperado.base],
    ['pCBS', item.pCBS, t.CBS?.aliquota],
    ['vCBS', item.vCBS, t.CBS?.valor],
    ['pIBSUF', item.pIBSUF, t['IBS estadual']?.aliquota],
    ['vIBSUF', item.vIBSUF, t['IBS estadual']?.valor],
    ['pIBSMun', item.pIBSMun, t['IBS municipal']?.aliquota],
    ['vIBSMun', item.vIBSMun, t['IBS municipal']?.valor],
  ];
  return pares.map(([campo, xml, esp]) => ({
    campo,
    xml: xml ?? null,
    esperado: esp ?? null,
    ok: xml != null && esp != null && iguais(xml, esp),
  }));
}

export interface LinhaTotal {
  campo: keyof Totais;
  total: string;
  somaItens: string;
  ok: boolean;
}

const TOTAL_DE: [keyof Totais, keyof ItemXml][] = [
  ['vBCIBSCBS', 'vBC'], ['vIBSUF', 'vIBSUF'], ['vIBSMun', 'vIBSMun'], ['vIBS', 'vIBS'], ['vCBS', 'vCBS'],
];
const centavos = (v: string | undefined) => (v ? Math.round(Number(v) * 100) : 0);

/** O total do grupo (IBSCBSTot) tem que ser a soma dos itens. Contas em centavos, sem ponto flutuante. */
export function conferirTotais(lido: GrupoLido): LinhaTotal[] {
  if (!lido.totais) return [];
  const totais = lido.totais;
  return TOTAL_DE.filter(([campo]) => totais[campo] !== undefined).map(([campo, doItem]) => {
    const soma = lido.itens.reduce((acc, item) => acc + centavos(item[doItem]), 0);
    return { campo, total: totais[campo] as string, somaItens: (soma / 100).toFixed(2), ok: centavos(totais[campo]) === soma };
  });
}
