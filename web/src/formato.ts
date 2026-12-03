import type { Operacao, Status } from './tipos';

export const brl = (valor: string | number) =>
  Number(valor).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });

export const percentual = (valor: string | number) =>
  `${Number(valor).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 4 })}%`;

export const dataBr = (iso: string) => iso.slice(0, 10).split('-').reverse().join('/');

export const ROTULO_STATUS: Record<Status, string> = {
  coberto: 'Coberto',
  parcial: 'Parcial',
  'pendente-fonte': 'Pendente de fonte',
  'fora-escopo': 'Fora do escopo',
};

export const ROTULO_ASPECTO: Record<string, string> = {
  calculo: 'Cálculo IBS/CBS',
  classificacao: 'cClassTrib × documento',
  'leiaute-xml': 'Grupo XML',
  trilha: 'Fluxo guiado',
  'regras-locais': 'Regras locais',
};

export const operacaoVazia = (): Operacao => ({
  data: null,
  regime: null,
  natureza: null,
  categoria_servico: null,
  situacao_local: null,
  presencial: null,
  destinatario: null,
  descricao: null,
  ncm: null,
  nbs: null,
  cst: null,
  cclasstrib: null,
  valor: null,
  origem: { uf: null, municipio: null },
  destino: { uf: null, municipio: null },
  prestacao: { uf: null, municipio: null },
  documento: null,
  aliquotas: null,
  tributos_atuais: null,
});

/** Só os dígitos, até o tamanho pedido (NCM 8, NBS 9, cClassTrib 6). */
export const digitos = (texto: string, max: number) => texto.replace(/\D/g, '').slice(0, max);
