import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from './App';
import { apiFalsa } from './teste/api-falsa';
import { violacoes } from './teste/axe';

describe('App', () => {
  beforeEach(() => window.history.replaceState(null, '', '/'));

  it('mostra se a calculadora oficial está no ar e com qual versão', async () => {
    apiFalsa();
    render(<App />);
    expect(await screen.findByText(/Calculadora oficial 1\.7\.3 · base V0074 no ar/)).toBeInTheDocument();
  });

  it('avisa quando a calculadora oficial está fora do ar', async () => {
    apiFalsa({ 'GET /api/saude': () => ({ trilha: '0.1.0', pacote: {}, calculadora_no_ar: false, mensagem: 'Suba com docker compose up.' }) });
    render(<App />);
    expect(await screen.findByText(/Calculadora oficial fora do ar\. Suba com docker compose up\./)).toBeInTheDocument();
  });

  it.each([
    ['Cobertura', 'Cobertura por documento, UF e município'],
    ['Fontes e limites', 'Fontes e limites'],
    ['Sobre', 'Sobre a Trilha Fiscal'],
    ['Comparar cenários', 'Comparar cenários'],
  ])('navega para %s sem violações no axe', async (botao, titulo) => {
    apiFalsa();
    const { container } = render(<App />);
    await screen.findByText(/no ar/);
    await screen.findByRole('button', { name: 'Calcular com o componente oficial' }); // trilha já avaliada
    await userEvent.click(screen.getByRole('button', { name: botao }));
    expect(screen.getByRole('button', { name: botao })).toHaveAttribute('aria-current', 'page');
    expect(await screen.findByRole('heading', { level: 2, name: titulo })).toBeVisible();
    expect(window.location.hash).toBe(`#/${{ Cobertura: 'cobertura', 'Fontes e limites': 'fontes', Sobre: 'sobre', 'Comparar cenários': 'comparar' }[botao]}`);
    expect(await violacoes(container)).toEqual([]);
  });

  it('abre direto na tela do endereço', async () => {
    window.history.replaceState(null, '', '/#/fontes');
    apiFalsa();
    render(<App />);
    expect(await screen.findByRole('heading', { level: 2, name: 'Fontes e limites' })).toBeVisible();
    expect(screen.getAllByText('Lida (trechos citados conferidos no texto)', { exact: false }).length).toBeGreaterThan(1);
  });
});
