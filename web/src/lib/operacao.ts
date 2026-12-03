// Como as respostas da trilha viram campos da operação, e como a operação vira uma lista legível.
import { brl, dataBr } from '../formato';
import type { Operacao } from '../tipos';

type Papel = 'origem' | 'destino' | 'prestacao';
const PAPEIS: Papel[] = ['origem', 'destino', 'prestacao'];
const ROTULO_PAPEL: Record<Papel, string> = { origem: 'origem', destino: 'destino', prestacao: 'prestação' };

/** Campos que perdem o sentido quando outro muda. */
const DEPENDENTES: Record<string, (keyof Operacao)[]> = {
  natureza: ['ncm', 'nbs', 'categoria_servico', 'situacao_local', 'presencial', 'destinatario', 'documento', 'tributos_atuais'],
  categoria_servico: ['situacao_local'],
};

function papelDe(campo: string): [Papel, 'uf' | 'municipio'] | null {
  const [papel, parte] = campo.split('.');
  return PAPEIS.includes(papel as Papel) && (parte === 'uf' || parte === 'municipio') ? [papel as Papel, parte] : null;
}

export function aplicar(op: Operacao, campo: string, valor: string): Operacao {
  const local = papelDe(campo);
  if (local) {
    const [papel, parte] = local;
    const atual = op[papel];
    const novo = parte === 'uf' ? { uf: valor, municipio: atual.uf === valor ? atual.municipio : null } : { ...atual, municipio: Number(valor) };
    return { ...op, [papel]: novo };
  }
  if (campo === 'presencial') return { ...op, presencial: valor === 'true' };
  return { ...op, [campo]: valor };
}

export function limpar(op: Operacao, campo: string): Operacao {
  const local = papelDe(campo);
  if (local) {
    const [papel, parte] = local;
    return { ...op, [papel]: parte === 'uf' ? { uf: null, municipio: null } : { ...op[papel], municipio: null } };
  }
  const novo = { ...op, [campo]: null } as Operacao;
  for (const dependente of DEPENDENTES[campo] ?? []) (novo as unknown as Record<string, unknown>)[dependente] = null;
  return novo;
}

const ROTULOS: Partial<Record<keyof Operacao, string>> = {
  data: 'Data da operação',
  regime: 'Regime',
  natureza: 'Natureza',
  descricao: 'Descrição',
  ncm: 'NCM',
  nbs: 'NBS',
  categoria_servico: 'Tipo de serviço',
  situacao_local: 'Situação do serviço',
  destinatario: 'Quem compra',
  presencial: 'Entrega presencial',
  cclasstrib: 'cClassTrib',
  valor: 'Valor',
  documento: 'Documento',
};

const TEXTO_VALOR: Record<string, string> = {
  regular: 'Regime regular',
  'simples-nacional': 'Simples Nacional',
  bem: 'Venda de mercadoria',
  servico: 'Prestação de serviço',
  contribuinte: 'Empresa contribuinte',
  'consumidor-final': 'Consumidor final',
  geral: 'Serviço em geral',
  'transporte-carga': 'Transporte de carga',
  'transporte-passageiros': 'Transporte de passageiros',
  comunicacao: 'Comunicação',
  'energia-eletrica': 'Energia elétrica',
};

const pct = (v: string) => `${Number(v).toLocaleString('pt-BR', { maximumFractionDigits: 4 })}%`;

export interface Resposta {
  campo: string;
  rotulo: string;
  valor: string;
}

export function respostasDadas(op: Operacao, nomesMunicipios: Record<number, string>): Resposta[] {
  const saida: Resposta[] = [];
  for (const [campo, rotulo] of Object.entries(ROTULOS) as [keyof Operacao, string][]) {
    const v = op[campo];
    if (v === null || v === undefined || v === '') continue;
    let texto: string;
    if (campo === 'data') texto = dataBr(v as string);
    else if (campo === 'presencial') texto = v ? 'Sim' : 'Não';
    else if (campo === 'valor') texto = brl(v as string);
    else texto = TEXTO_VALOR[v as string] ?? String(v);
    saida.push({ campo, rotulo, valor: texto });
  }
  for (const papel of PAPEIS) {
    const { uf, municipio } = op[papel];
    if (uf) saida.push({ campo: `${papel}.uf`, rotulo: `UF da ${ROTULO_PAPEL[papel]}`, valor: uf });
    if (municipio) {
      const nome = nomesMunicipios[municipio];
      saida.push({ campo: `${papel}.municipio`, rotulo: `Município da ${ROTULO_PAPEL[papel]}`, valor: nome ? `${nome} (${municipio})` : String(municipio) });
    }
  }
  if (op.aliquotas) {
    const a = op.aliquotas;
    saida.push({
      campo: 'aliquotas',
      rotulo: 'Alíquotas informadas',
      valor: `CBS ${pct(a.cbs)} · IBS UF ${pct(a.ibs_uf)} · IBS Mun ${pct(a.ibs_mun)}`,
    });
  }
  if (op.tributos_atuais) {
    const t = op.tributos_atuais;
    const partes = (op.natureza === 'servico' ? [['ISS', t.iss], ['PIS', t.pis], ['Cofins', t.cofins]] : [['ICMS', t.icms], ['PIS', t.pis], ['Cofins', t.cofins]])
      .filter(([, v]) => Number(v) > 0)
      .map(([nome, v]) => `${nome} ${brl(v)}`);
    saida.push({ campo: 'tributos_atuais', rotulo: 'Tributos atuais destacados', valor: partes.length ? partes.join(' · ') : 'Nenhum' });
  }
  return saida;
}

/** Aceita "1.200,50", "1200.5" e "R$ 3.500,00". Devolve null se não for um valor positivo. */
export function valorDigitado(texto: string): string | null {
  let limpo = texto.replace(/[R$\s]/g, '');
  if ((limpo.match(/,/g) ?? []).length > 1) return null;
  if (limpo.includes(',')) limpo = limpo.replace(/\./g, '').replace(',', '.');
  if (!/^\d+(\.\d+)?$/.test(limpo) || Number(limpo) <= 0) return null;
  return limpo;
}
