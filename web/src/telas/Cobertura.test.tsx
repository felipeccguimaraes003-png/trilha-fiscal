import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PacoteContexto } from '../componentes/comum';
import { apiFalsa, ultima } from '../teste/api-falsa';
import { violacoes } from '../teste/axe';
import pacote from '../teste/fixtures/pacote.json';
import type { DadosPacote } from '../tipos';
import Cobertura from './Cobertura';

const comPacote = (ui: React.ReactNode) => <PacoteContexto.Provider value={pacote as DadosPacote}>{ui}</PacoteContexto.Provider>;

describe('Cobertura', () => {
  it('o piloto de Goiânia filtra por UF e município e mostra o que a FAQ oficial confirmou e o que falta', async () => {
    const chamadas = apiFalsa();
    render(comPacote(<Cobertura />));
    await userEvent.click(await screen.findByRole('button', { name: 'Piloto: Goiânia/GO' }));
    await waitFor(() => {
      const url = ultima(chamadas, 'GET', '/api/cobertura')!.url;
      expect(url.searchParams.get('uf')).toBe('GO');
      expect(url.searchParams.get('municipio')).toBe('5208707');
    });
    const celula = await screen.findByRole('button', { name: /NFS-e, Regras locais: parcial/ });
    await userEvent.click(celula);
    expect(celula).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByText(/leiaute ABRASF 2.04/)).toBeInTheDocument();
    expect(screen.getByText(/não diz se nem quando o leiaute municipal recebe o grupo IBS\/CBS/)).toBeInTheDocument();
    expect(screen.getByText('Origem: regra do município.')).toBeInTheDocument();
  });

  it('mostra a legenda do pacote e não tem violações no axe', async () => {
    apiFalsa();
    const { container } = render(comPacote(<Cobertura />));
    await screen.findByRole('table');
    expect(screen.getByText(pacote.legenda_status['pendente-fonte'])).toBeInTheDocument();
    expect(await violacoes(container)).toEqual([]);
  });
});
