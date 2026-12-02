import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { operacaoVazia } from '../formato';
import { apiFalsa, ultima } from '../teste/api-falsa';
import classificacoes from '../teste/fixtures/classificacoes-educacao.json';
import type { Pergunta } from '../tipos';
import PerguntaAtual from './PerguntaAtual';

const pergunta = (campo: string, opcoes: Pergunta['opcoes'] = []): Pergunta => ({ campo, texto: `Pergunta ${campo}`, motivo: 'motivo', opcoes });

function montar(p: Pergunta, extra: Partial<Parameters<typeof PerguntaAtual>[0]> = {}) {
  const respostas: [string, string][] = [];
  const aliquotas: unknown[] = [];
  render(
    <PerguntaAtual
      pergunta={p}
      op={operacaoVazia()}
      restantes={0}
      documento={null}
      onResponder={(c, v) => respostas.push([c, v])}
      onAliquotas={(a) => aliquotas.push(a)}
      onMunicipios={() => undefined}
      {...extra}
    />,
  );
  return { respostas, aliquotas };
}

describe('PerguntaAtual', () => {
  it('pergunta com opções vira botões, com o dispositivo legal', async () => {
    apiFalsa();
    const { respostas } = montar(pergunta('situacao_local', [{ valor: 'servico-imovel', rotulo: 'Serviço sobre imóvel', dispositivo: 'art. 11, II' }]));
    expect(screen.getByText('Próxima pergunta · é a última')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /Serviço sobre imóvel/ }));
    expect(screen.getByText('LC 214, art. 11, II')).toBeInTheDocument();
    expect(respostas).toEqual([['situacao_local', 'servico-imovel']]);
  });

  it('NCM aceita só dígitos e exige 8', async () => {
    apiFalsa();
    const { respostas } = montar(pergunta('ncm'));
    const campo = screen.getByLabelText('NCM (8 dígitos)');
    await userEvent.type(campo, '8471.30');
    expect(campo).toHaveValue('847130');
    await userEvent.click(screen.getByRole('button', { name: 'Responder' }));
    expect(screen.getByText('A NCM tem 8 dígitos.')).toBeInTheDocument();
    await userEvent.type(campo, '12');
    await userEvent.click(screen.getByRole('button', { name: 'Responder' }));
    expect(respostas).toEqual([['ncm', '84713012']]);
  });

  it('valor em formato brasileiro', async () => {
    apiFalsa();
    const { respostas } = montar(pergunta('valor'));
    await userEvent.type(screen.getByLabelText('Valor da operação (R$)'), '1.200,50');
    await userEvent.click(screen.getByRole('button', { name: 'Responder' }));
    expect(respostas).toEqual([['valor', '1200.50']]);
  });

  it('UF e município vêm das listas do componente oficial', async () => {
    apiFalsa();
    const uf = montar(pergunta('destino.uf'));
    await userEvent.selectOptions(await screen.findByLabelText('UF'), await screen.findByRole('option', { name: 'GO · GOIÁS' }));
    expect(uf.respostas).toEqual([['destino.uf', 'GO']]);
  });

  it('município da UF já escolhida', async () => {
    const chamadas = apiFalsa();
    const nomes: unknown[] = [];
    const { respostas } = montar(pergunta('destino.municipio'), {
      op: { ...operacaoVazia(), destino: { uf: 'GO', municipio: null } },
      onMunicipios: (l) => nomes.push(l),
    });
    await userEvent.selectOptions(screen.getByLabelText(/Município \(GO\)/), await screen.findByRole('option', { name: 'Anápolis (5201108)' }));
    expect(respostas).toEqual([['destino.municipio', '5201108']]);
    expect(ultima(chamadas, 'GET', '/api/localidades/municipios')!.url.searchParams.get('uf')).toBe('GO');
    expect(nomes).toHaveLength(1);
  });

  it('cClassTrib: busca na lista oficial filtrada pelo documento', async () => {
    const chamadas = apiFalsa({ 'GET /api/classificacoes': () => classificacoes });
    const { respostas } = montar(pergunta('cclasstrib'), { documento: 'nfse', op: { ...operacaoVazia(), data: '2026-12-02' } });
    await userEvent.type(screen.getByLabelText(/Buscar na lista oficial/), 'educa');
    await waitFor(() => expect(ultima(chamadas, 'GET', '/api/classificacoes')!.url.searchParams.get('q')).toBe('educa'));
    const url = ultima(chamadas, 'GET', '/api/classificacoes')!.url;
    expect(url.searchParams.get('documento')).toBe('nfse');
    expect(url.searchParams.get('data')).toBe('2026-12-02');
    expect(await screen.findByText(`${classificacoes.length} classificações válidas para o documento sugerido.`)).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /200028/ }));
    expect(respostas).toEqual([['cclasstrib', '200028']]);
  });

  it('cClassTrib: código digitado que não está na lista pode ser usado mesmo assim', async () => {
    apiFalsa({ 'GET /api/classificacoes': () => [] });
    const { respostas } = montar(pergunta('cclasstrib'));
    await userEvent.type(screen.getByLabelText(/Buscar na lista oficial/), '999999');
    await userEvent.click(await screen.findByRole('button', { name: 'Usar o código 999999 mesmo assim' }));
    expect(respostas).toEqual([['cclasstrib', '999999']]);
  });

  it('alíquotas de 2027 em diante: três campos, entre 0 e 100', async () => {
    apiFalsa();
    const { aliquotas } = montar(pergunta('aliquotas'));
    await userEvent.click(screen.getByRole('button', { name: 'Responder' }));
    expect(screen.getByText('Informe as três alíquotas em %, entre 0 e 100.')).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText('CBS (%)'), '8,8');
    await userEvent.click(screen.getByRole('button', { name: 'Responder' }));
    expect(aliquotas).toEqual([{ cbs: '8.8', ibs_uf: '0.05', ibs_mun: '0.05' }]);
  });

  it('mostra o erro da API ao carregar listas', async () => {
    apiFalsa({ 'GET /api/localidades/ufs': () => new Response(JSON.stringify({ detail: 'Calculadora fora do ar' }), { status: 503 }) });
    montar(pergunta('origem.uf'));
    expect(await screen.findByText('Calculadora fora do ar')).toBeInTheDocument();
  });
});
