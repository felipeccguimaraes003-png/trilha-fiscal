import type { Avaliacao, Classificacao, DadosPacote, LinhaMatriz, Operacao, Recibo, Saude } from './tipos';

export class ErroApi extends Error {
  constructor(public status: number, mensagem: string) {
    super(mensagem);
  }
}

async function chamar<T>(caminho: string, init?: RequestInit): Promise<T> {
  const resposta = await fetch(caminho, {
    ...init,
    headers: init?.body ? { 'Content-Type': 'application/json', ...init.headers } : init?.headers,
  });
  if (!resposta.ok) {
    let mensagem = `Erro ${resposta.status}`;
    try {
      const corpo = await resposta.json();
      if (typeof corpo.detail === 'string') mensagem = corpo.detail;
    } catch {
      /* resposta sem JSON */
    }
    throw new ErroApi(resposta.status, mensagem);
  }
  return resposta.json() as Promise<T>;
}

const post = <T>(caminho: string, corpo: unknown) => chamar<T>(caminho, { method: 'POST', body: JSON.stringify(corpo) });

export const api = {
  saude: () => chamar<Saude>('/api/saude'),
  pacote: () => chamar<DadosPacote>('/api/pacote'),
  cobertura: (uf: string, municipio: string, data: string) =>
    chamar<{ data: string; matriz: LinhaMatriz[] }>(
      `/api/cobertura?${new URLSearchParams({ ...(uf && { uf }), ...(municipio && { municipio }), ...(data && { data }) })}`,
    ),
  ufs: () => chamar<{ codigo: number; nome: string; sigla: string }[]>('/api/localidades/ufs'),
  municipios: (uf: string) => chamar<{ codigo: number; nome: string }[]>(`/api/localidades/municipios?uf=${uf}`),
  classificacoes: (data: string, documento: string, q: string) =>
    chamar<Classificacao[]>(
      `/api/classificacoes?${new URLSearchParams({ ...(data && { data }), ...(documento && { documento }), ...(q && { q }) })}`,
    ),
  avaliar: (op: Operacao) => post<Avaliacao>('/api/trilha/avaliar', op),
  simular: (op: Operacao) => post<Recibo>('/api/simulacoes', op),
  reproduzir: (recibo: Recibo) =>
    post<{ mesmas_versoes: boolean; mesmo_resultado: boolean; aviso: string | null; hash_original: string; hash_novo: string }>(
      '/api/simulacoes/reproduzir',
      { recibo },
    ),
  grupoXml: (requisicao_oficial: Record<string, unknown>, tipo: string) =>
    post<{ xml: string; valido: boolean; erro: string | null; versao_nt: string }>('/api/documento/grupo-xml', { requisicao_oficial, tipo }),
  validarXml: async (xml: string, tipo: string, subtipo: 'grupo' | 'nota') =>
    chamar<{ valido: boolean; erro: string | null }>(`/api/documento/validar-xml?tipo=${tipo}&subtipo=${subtipo}`, {
      method: 'POST',
      body: xml,
      headers: { 'Content-Type': 'application/xml' },
    }),
};
