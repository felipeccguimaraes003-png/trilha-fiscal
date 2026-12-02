// fetch falso para os testes de interface. As respostas são as fixtures gravadas da API real.
import { vi } from 'vitest';
import { limparCache } from '../api';
import avaliacaoInicio from './fixtures/avaliacao-inicio.json';
import cobertura from './fixtures/cobertura-goiania.json';
import municipiosGo from './fixtures/municipios-go.json';
import pacote from './fixtures/pacote.json';
import saude from './fixtures/saude.json';
import ufs from './fixtures/ufs.json';

export interface Chamada {
  metodo: string;
  caminho: string;
  url: URL;
  corpo: unknown;
}

type Rota = (c: Chamada) => unknown;

const DOCUMENTOS = [
  { id: 'nfe', nome: 'NF-e', titulo: 'Nota Fiscal Eletrônica', modelo: '55', codigo_oficial: 'NFE' },
  { id: 'nfse', nome: 'NFS-e', titulo: 'Nota Fiscal de Serviço Eletrônica (padrão nacional)', modelo: '91', codigo_oficial: 'NFSE' },
];

export const ROTAS_PADRAO: Record<string, Rota> = {
  'GET /api/saude': () => saude,
  'GET /api/pacote': () => pacote,
  'GET /api/documentos': () => DOCUMENTOS,
  'GET /api/localidades/ufs': () => ufs,
  'GET /api/localidades/municipios': () => municipiosGo,
  'GET /api/cobertura': () => cobertura,
  'POST /api/trilha/avaliar': () => avaliacaoInicio,
};

export function apiFalsa(rotas: Record<string, Rota> = {}): Chamada[] {
  limparCache();
  const todas = { ...ROTAS_PADRAO, ...rotas };
  const chamadas: Chamada[] = [];
  vi.stubGlobal(
    'fetch',
    vi.fn(async (entrada: string, init?: RequestInit) => {
      const url = new URL(entrada, 'http://localhost');
      const metodo = init?.method ?? 'GET';
      const bruto = init?.body;
      const corpo = typeof bruto === 'string' && bruto.trim().startsWith('{') ? JSON.parse(bruto) : bruto;
      const chamada = { metodo, caminho: url.pathname, url, corpo };
      chamadas.push(chamada);
      const rota = todas[`${metodo} ${url.pathname}`];
      if (!rota) return new Response(JSON.stringify({ detail: `sem rota falsa para ${metodo} ${url.pathname}` }), { status: 404 });
      const resposta = rota(chamada);
      if (resposta instanceof Response) return resposta;
      return new Response(JSON.stringify(resposta), { status: 200, headers: { 'Content-Type': 'application/json' } });
    }),
  );
  return chamadas;
}

export const ultima = (chamadas: Chamada[], metodo: string, caminho: string) =>
  [...chamadas].reverse().find((c) => c.metodo === metodo && c.caminho === caminho);
