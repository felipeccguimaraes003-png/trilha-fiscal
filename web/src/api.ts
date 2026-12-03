import type { Avaliacao, Classificacao, DadosPacote, Diferencas, Documento, LinhaMatriz, Municipio, Operacao, Recibo, Saude } from './tipos';

// Listas que não mudam durante a sessão (UFs e municípios) são buscadas uma vez só.
const cache = new Map<string, Promise<unknown>>();
function memo<T>(chave: string, buscar: () => Promise<T>): Promise<T> {
  if (!cache.has(chave)) cache.set(chave, buscar().catch((erro) => { cache.delete(chave); throw erro; }));
  return cache.get(chave) as Promise<T>;
}
export const limparCache = () => cache.clear();

export class ErroApi extends Error {
  constructor(public status: number, mensagem: string) {
    super(mensagem);
  }
}

// Uma consulta (GET) que não responde não pode deixar a tela em "verificando" para sempre:
// cada tentativa tem tempo limite, e a leitura é repetida uma vez. Envio (POST) não é repetido.
let tempoLimiteMs = 8000;
export const definirTempoLimite = (ms: number) => (tempoLimiteMs = ms);

async function buscar(caminho: string, init: RequestInit | undefined, tentativas: number): Promise<Response> {
  const controle = new AbortController();
  const relogio = setTimeout(() => controle.abort(), tempoLimiteMs);
  try {
    return await fetch(caminho, {
      ...init,
      signal: controle.signal,
      headers: init?.body ? { 'Content-Type': 'application/json', ...init.headers } : init?.headers,
    });
  } catch (erro) {
    if (!controle.signal.aborted) throw erro;
    if (tentativas > 1) return buscar(caminho, init, tentativas - 1);
    throw new ErroApi(0, `A API não respondeu em ${Math.round(tempoLimiteMs / 1000)} s. Confira se o docker compose está no ar e recarregue a página.`);
  } finally {
    clearTimeout(relogio);
  }
}

async function chamar<T>(caminho: string, init?: RequestInit): Promise<T> {
  const resposta = await buscar(caminho, init, init?.method && init.method !== 'GET' ? 1 : 2);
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
  documentos: () => chamar<Documento[]>('/api/documentos'),
  ufs: () => memo('ufs', () => chamar<{ codigo: number; nome: string; sigla: string }[]>('/api/localidades/ufs')),
  municipios: (uf: string) => memo(`mun-${uf}`, () => chamar<Municipio[]>(`/api/localidades/municipios?uf=${encodeURIComponent(uf)}`)),
  classificacoes: (data: string, documento: string, q: string) =>
    chamar<Classificacao[]>(
      `/api/classificacoes?${new URLSearchParams({ ...(data && { data }), ...(documento && { documento }), ...(q && { q }) })}`,
    ),
  avaliar: (op: Operacao) => post<Avaliacao>('/api/trilha/avaliar', op),
  simular: (op: Operacao) => post<Recibo>('/api/simulacoes', op),
  comparar: (a: Operacao, b: Operacao) => post<{ a: Recibo; b: Recibo; diferencas: Diferencas }>('/api/simulacoes/comparar', { a, b }),
  reproduzir: (recibo: Recibo) =>
    post<{ mesmas_versoes: boolean; mesmo_resultado: boolean; aviso: string | null; hash_original: string; hash_novo: string }>(
      '/api/simulacoes/reproduzir',
      { recibo },
    ),
  grupoXml: (requisicao_oficial: Record<string, unknown>, tipo: string) =>
    post<{ xml: string; valido: boolean; erro: string | null; versao_nt: string }>('/api/documento/grupo-xml', { requisicao_oficial, tipo }),
  validarXml: (xml: string, tipo: string, subtipo: 'grupo' | 'nota') =>
    chamar<{ valido: boolean; erro: string | null }>(`/api/documento/validar-xml?${new URLSearchParams({ tipo, subtipo })}`, {
      method: 'POST',
      body: xml,
      headers: { 'Content-Type': 'application/xml' },
    }),
};
