import { operacaoVazia } from './formato';
import type { Operacao } from './tipos';

const GOIANIA = { uf: 'GO', municipio: 5208707 };
const ANAPOLIS = { uf: 'GO', municipio: 5201108 };

/** Cenários de demonstração. Dados inventados para teste; nenhum é de cliente real. */
export const EXEMPLOS: { id: string; titulo: string; resumo: string; operacao: Operacao }[] = [
  {
    id: 'notebook-b2b',
    titulo: 'Notebook vendido a uma empresa de Anápolis',
    resumo: 'Mercadoria, entrega fora do estabelecimento, tributação integral, NF-e.',
    operacao: {
      ...operacaoVazia(),
      data: '2026-12-02',
      regime: 'regular',
      natureza: 'bem',
      descricao: 'Notebook',
      ncm: '84713012',
      destinatario: 'contribuinte',
      presencial: false,
      origem: GOIANIA,
      destino: ANAPOLIS,
      cclasstrib: '000001',
      valor: '1000.00',
    },
  },
  {
    id: 'mensalidade-escolar',
    titulo: 'Mensalidade escolar em Goiânia',
    resumo: 'Serviço de educação com redução de 60% (Anexo II), NFS-e.',
    operacao: {
      ...operacaoVazia(),
      data: '2026-12-02',
      regime: 'regular',
      natureza: 'servico',
      categoria_servico: 'geral',
      situacao_local: 'servico-pessoa-presencial',
      descricao: 'Mensalidade escolar',
      nbs: '122011200',
      destinatario: 'consumidor-final',
      origem: GOIANIA,
      prestacao: GOIANIA,
      cclasstrib: '200028',
      valor: '1200.00',
    },
  },
  {
    id: 'balcao-consumidor',
    titulo: 'Venda no balcão a consumidor final',
    resumo: 'Entrega presencial: o local é o do estabelecimento; NFC-e.',
    operacao: {
      ...operacaoVazia(),
      data: '2026-12-02',
      regime: 'regular',
      natureza: 'bem',
      descricao: 'Notebook no balcão',
      ncm: '84713012',
      destinatario: 'consumidor-final',
      presencial: true,
      origem: GOIANIA,
      cclasstrib: '000001',
      valor: '3500.00',
    },
  },
  {
    id: 'simulacao-2027',
    titulo: '2027 com alíquotas informadas',
    resumo: 'Sem alíquota oficial publicada no componente: o resultado é estimativa.',
    operacao: {
      ...operacaoVazia(),
      data: '2027-03-10',
      regime: 'regular',
      natureza: 'bem',
      descricao: 'Notebook em 2027',
      ncm: '84713012',
      destinatario: 'contribuinte',
      presencial: false,
      origem: GOIANIA,
      destino: ANAPOLIS,
      cclasstrib: '000001',
      valor: '1000.00',
      aliquotas: { cbs: '8.8', ibs_uf: '0.05', ibs_mun: '0.05' },
    },
  },
];
