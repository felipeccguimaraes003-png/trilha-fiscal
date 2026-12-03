import { afterEach, vi } from 'vitest';
import { api, definirTempoLimite, limparCache } from './api';

// Achado no E2E (WebKit no celular): uma consulta que não respondia deixava o status em "Verificando…" para sempre.
function fetchQueTrava(respostas: (() => Response | null)[]) {
  const chamadas: string[] = [];
  vi.stubGlobal(
    'fetch',
    vi.fn((_url: string, init?: RequestInit) => {
      chamadas.push(init?.method ?? 'GET');
      const proxima = respostas.shift();
      const resposta = proxima?.() ?? null;
      if (resposta) return Promise.resolve(resposta);
      return new Promise((_, rejeitar) => init?.signal?.addEventListener('abort', () => rejeitar(new DOMException('abortado', 'AbortError'))));
    }),
  );
  return chamadas;
}
const ok = (corpo: unknown) => () => new Response(JSON.stringify(corpo), { status: 200 });
const trava = () => null;

describe('api: tempo limite', () => {
  afterEach(() => {
    definirTempoLimite(8000);
    limparCache();
    vi.unstubAllGlobals();
  });

  it('consulta que trava é repetida uma vez e a segunda resposta vale', async () => {
    definirTempoLimite(30);
    const chamadas = fetchQueTrava([trava, ok({ trilha: '0.2.0' })]);
    await expect(api.saude()).resolves.toEqual({ trilha: '0.2.0' });
    expect(chamadas).toEqual(['GET', 'GET']);
  });

  it('se as duas tentativas travam, a mensagem diz o que fazer', async () => {
    definirTempoLimite(30);
    fetchQueTrava([trava, trava]);
    await expect(api.saude()).rejects.toThrow('A API não respondeu em 0 s. Confira se o docker compose está no ar e recarregue a página.');
  });

  it('envio (POST) não é repetido: poderia duplicar a ação', async () => {
    definirTempoLimite(30);
    const chamadas = fetchQueTrava([trava, ok({})]);
    await expect(api.simular({} as never)).rejects.toThrow('A API não respondeu');
    expect(chamadas).toEqual(['POST']);
  });

  it('erro de rede que não é tempo limite passa direto', async () => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.reject(new TypeError('Failed to fetch'))));
    await expect(api.saude()).rejects.toThrow('Failed to fetch');
  });
});
