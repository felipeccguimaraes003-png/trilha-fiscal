import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { apiFalsa, ultima } from '../teste/api-falsa';
import comparacao from '../teste/fixtures/comparacao.json';
import reciboEscola from '../teste/fixtures/recibo-escola.json';
import type { Recibo } from '../tipos';
import Comparar from './Comparar';

const escola = reciboEscola as unknown as Recibo;
const maisCara = { ...escola, entrada: { ...escola.entrada, valor: '1500.00' } } as Recibo;

describe('Comparar', () => {
  it('compara dois cenários da sessão e mostra a diferença B − A', async () => {
    const chamadas = apiFalsa({ 'POST /api/simulacoes/comparar': () => ({ a: escola, b: maisCara, diferencas: comparacao }) });
    render(<Comparar historico={[escola, maisCara]} onAbrir={() => undefined} />);
    await userEvent.click(screen.getByRole('button', { name: 'Comparar' }));
    const total = await screen.findByRole('row', { name: /Total/ });
    expect(within(total).getByText(/\+R\$\s1,20/)).toBeInTheDocument();
    expect(ultima(chamadas, 'POST', '/api/simulacoes/comparar')?.corpo).toMatchObject({ a: { valor: '1200.00' }, b: { valor: '1500.00' } });
  });

  it('abre recibo salvo e recusa arquivo que não é recibo', async () => {
    apiFalsa();
    const abertos: Recibo[] = [];
    render(<Comparar historico={[]} onAbrir={(r) => abertos.push(r)} />);
    const campo = screen.getByLabelText('Abrir recibos salvos (.json)');
    await userEvent.upload(campo, [
      new File([JSON.stringify(escola)], 'recibo.json', { type: 'application/json' }),
      new File(['{"qualquer": 1}'], 'outro.json', { type: 'application/json' }),
    ]);
    expect(await screen.findByRole('alert')).toHaveTextContent('outro.json não é um recibo da Trilha Fiscal.');
    expect(abertos.map((r) => r.hash)).toEqual([escola.hash]);
  });

  it('reproduz um recibo e diz se o resultado bateu', async () => {
    apiFalsa({
      'POST /api/simulacoes/reproduzir': () => ({ mesmas_versoes: true, mesmo_resultado: true, aviso: null, hash_original: escola.hash, hash_novo: escola.hash }),
    });
    render(<Comparar historico={[escola]} onAbrir={() => undefined} />);
    await userEvent.click(screen.getByRole('button', { name: 'Reproduzir este recibo agora' }));
    expect(await screen.findByText(/Mesmo resultado:/)).toHaveTextContent('Mesmas versões: sim · Mesmo resultado: sim');
  });
});
