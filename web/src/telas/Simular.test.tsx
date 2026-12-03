import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { apiFalsa, ultima } from '../teste/api-falsa';
import { violacoes } from '../teste/axe';
import avaliacaoEscola from '../teste/fixtures/avaliacao-escola.json';
import avaliacaoInicio from '../teste/fixtures/avaliacao-inicio.json';
import reciboEscola from '../teste/fixtures/recibo-escola.json';
import xmlDivergente from '../teste/xml/nfe-total-divergente.xml?raw';
import Simular from './Simular';

describe('Simular', () => {
  it('mostra uma pergunta por vez, com o motivo, e reavalia ao responder', async () => {
    const chamadas = apiFalsa();
    render(<Simular onRecibo={() => undefined} />);
    expect(await screen.findByRole('heading', { name: avaliacaoInicio.perguntas[0].texto })).toBeInTheDocument();
    expect(screen.getByText(/Por que a Trilha pergunta/)).toBeInTheDocument();
    expect(screen.getByText(`Próxima pergunta · depois desta, mais ${avaliacaoInicio.perguntas.length - 1}`)).toBeInTheDocument();

    await userEvent.type(screen.getByLabelText('Data'), '2026-12-02');
    await userEvent.click(screen.getByRole('button', { name: 'Responder' }));

    await waitFor(() => expect(ultima(chamadas, 'POST', '/api/trilha/avaliar')?.corpo).toMatchObject({ data: '2026-12-02' }));
    expect(screen.getByText('02/12/2026')).toBeInTheDocument();
  });

  it('foco: ao abrir não mexe; depois de responder vai para a próxima pergunta; depois de calcular vai para o resultado', async () => {
    const depois = { ...avaliacaoInicio, perguntas: avaliacaoInicio.perguntas.slice(1) };
    let respondeu = false;
    apiFalsa({ 'POST /api/trilha/avaliar': (c) => ((c.corpo as { data: string | null }).data ? ((respondeu = true), depois) : avaliacaoInicio) });
    render(<Simular onRecibo={() => undefined} />);
    const primeira = await screen.findByRole('heading', { name: avaliacaoInicio.perguntas[0].texto });
    expect(primeira).not.toHaveFocus();
    expect(Element.prototype.scrollIntoView).not.toHaveBeenCalled();

    await userEvent.type(screen.getByLabelText('Data'), '2026-12-02');
    await userEvent.click(screen.getByRole('button', { name: 'Responder' }));
    const segunda = await screen.findByRole('heading', { name: depois.perguntas[0].texto });
    expect(respondeu).toBe(true);
    expect(segunda).toHaveFocus();
    expect(Element.prototype.scrollIntoView).toHaveBeenCalledWith({ block: 'nearest' });
  });

  it('o resultado recebe o foco e a tela ao ser calculado; escolher um exemplo não rouba o foco', async () => {
    apiFalsa({ 'POST /api/trilha/avaliar': () => avaliacaoEscola, 'POST /api/simulacoes': () => reciboEscola });
    render(<Simular onRecibo={() => undefined} />);
    const exemplo = await screen.findByRole('button', { name: /Mensalidade escolar/ });
    await userEvent.click(exemplo);
    expect(exemplo).toHaveFocus();
    await userEvent.click(await screen.findByRole('button', { name: 'Calcular com o componente oficial' }));
    const resultado = await screen.findByRole('region', { name: reciboEscola.explicacao.negocio.manchete });
    expect(resultado).toHaveFocus();
    expect(Element.prototype.scrollIntoView).toHaveBeenLastCalledWith({ block: 'start' });
  });

  it('não deixa calcular enquanto faltam respostas', async () => {
    apiFalsa();
    render(<Simular onRecibo={() => undefined} />);
    const botao = await screen.findByRole('button', { name: 'Calcular com o componente oficial' });
    expect(botao).toBeDisabled();
    expect(screen.getByText(`Faltam ${avaliacaoInicio.perguntas.length} respostas para calcular.`)).toBeInTheDocument();
  });

  it('valida a resposta antes de enviar', async () => {
    const semData = { ...avaliacaoInicio, perguntas: avaliacaoInicio.perguntas.filter((p) => p.campo === 'valor') };
    apiFalsa({ 'POST /api/trilha/avaliar': () => semData });
    render(<Simular onRecibo={() => undefined} />);
    await userEvent.type(await screen.findByLabelText('Valor da operação (R$)'), 'abc');
    await userEvent.click(screen.getByRole('button', { name: 'Responder' }));
    expect(screen.getByText(/Digite um valor maior que zero/)).toBeInTheDocument();
    expect(screen.getByLabelText('Valor da operação (R$)')).toHaveAttribute('aria-invalid', 'true');
  });

  it('mostra o impedimento como alerta e mantém o cálculo bloqueado', async () => {
    const barrada = {
      ...avaliacaoEscola,
      pronta: false,
      impedimentos: [{ codigo: 'simples-nacional', texto: 'Simples Nacional fica fora desta versão.', fontes: ['lc214'] }],
    };
    apiFalsa({ 'POST /api/trilha/avaliar': () => barrada });
    render(<Simular onRecibo={() => undefined} />);
    expect(await screen.findByRole('alert')).toHaveTextContent('Simples Nacional fica fora desta versão.');
    expect(screen.getByRole('button', { name: 'Calcular com o componente oficial' })).toBeDisabled();
  });

  it('exemplo pronto → cálculo → explicação de negócio, técnica e recibo', async () => {
    const recebidos: unknown[] = [];
    const chamadas = apiFalsa({
      'POST /api/trilha/avaliar': (c) => ((c.corpo as { nbs?: string }).nbs ? avaliacaoEscola : avaliacaoInicio),
      'POST /api/simulacoes': () => reciboEscola,
    });
    render(<Simular onRecibo={(r) => recebidos.push(r)} />);
    await userEvent.click(await screen.findByRole('button', { name: /Mensalidade escolar em Goiânia/ }));

    const calcular = await screen.findByRole('button', { name: 'Calcular com o componente oficial' });
    await waitFor(() => expect(calcular).toBeEnabled());
    expect(screen.getByText(/Serviço prestado fisicamente sobre a pessoa/)).toBeInTheDocument();
    expect(await screen.findAllByText('Goiânia (5208707)')).toHaveLength(2); // origem e prestação
    await userEvent.click(calcular);

    expect(await screen.findByRole('heading', { name: 'R$ 4,80 de IBS e CBS sobre R$ 1.200,00' })).toBeInTheDocument();
    expect(ultima(chamadas, 'POST', '/api/simulacoes')?.corpo).toMatchObject({ nbs: '122011200', cclasstrib: '200028' });
    expect(recebidos).toHaveLength(1);
    expect(screen.getByText('Cálculo do componente oficial')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('tab', { name: 'Técnico' }));
    const total = reciboEscola.conferencia.checagens.length;
    expect(screen.getByText(`${total} de ${total} checagens batem`)).toBeInTheDocument();

    await userEvent.click(screen.getByRole('tab', { name: 'Recibo' }));
    expect(screen.getByText(reciboEscola.hash)).toBeInTheDocument();
    expect(screen.getByText(reciboEscola.versoes.pacote.versao, { exact: false })).toBeInTheDocument();
  });

  it('as abas do resultado respondem às setas do teclado', async () => {
    apiFalsa({ 'POST /api/trilha/avaliar': () => avaliacaoEscola, 'POST /api/simulacoes': () => reciboEscola });
    render(<Simular onRecibo={() => undefined} />);
    await userEvent.click(await screen.findByRole('button', { name: 'Calcular com o componente oficial' }));
    const negocio = await screen.findByRole('tab', { name: 'Negócio' });
    negocio.focus();
    await userEvent.keyboard('{ArrowRight}');
    expect(screen.getByRole('tab', { name: 'Técnico' })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByRole('tab', { name: 'Técnico' })).toHaveFocus();
    await userEvent.keyboard('{ArrowLeft}{ArrowLeft}');
    expect(screen.getByRole('tab', { name: 'Recibo' })).toHaveAttribute('aria-selected', 'true');
  });

  it('confere um XML lido no navegador contra o resultado, sem enviá-lo', async () => {
    const chamadas = apiFalsa({ 'POST /api/trilha/avaliar': () => avaliacaoEscola, 'POST /api/simulacoes': () => reciboEscola });
    render(<Simular onRecibo={() => undefined} />);
    await userEvent.click(await screen.findByRole('button', { name: 'Calcular com o componente oficial' }));
    await userEvent.click(await screen.findByRole('tab', { name: 'Documento' }));

    const xml = `<DPS><infDPS><IBSCBS><CST>200</CST><cClassTrib>200028</cClassTrib><gIBSCBS><vBC>1200.00</vBC>
      <gIBSUF><pIBSUF>0.10</pIBSUF><vIBSUF>0.48</vIBSUF></gIBSUF><gIBSMun><pIBSMun>0.00</pIBSMun><vIBSMun>0.00</vIBSMun></gIBSMun>
      <gCBS><pCBS>0.90</pCBS><vCBS>4.31</vCBS></gCBS></gIBSCBS></IBSCBS></infDPS></DPS>`;
    const antes = chamadas.length;
    await userEvent.upload(screen.getByLabelText(/Arquivo XML/), new File([xml], 'teste.xml', { type: 'text/xml' }));

    expect(await screen.findByText('8 de 9 campos batem')).toBeInTheDocument();
    const linha = screen.getByRole('row', { name: /^vCBS / });
    expect(within(linha).getByText('4.31')).toBeInTheDocument();
    expect(within(linha).getByText('✗ diverge')).toBeInTheDocument();
    expect(chamadas.length).toBe(antes);
  });

  it('avisa quando o total do grupo IBSCBSTot não é a soma dos itens (padrão visto numa nota de homologação)', async () => {
    apiFalsa({ 'POST /api/trilha/avaliar': () => avaliacaoEscola, 'POST /api/simulacoes': () => reciboEscola });
    render(<Simular onRecibo={() => undefined} />);
    await userEvent.click(await screen.findByRole('button', { name: 'Calcular com o componente oficial' }));
    await userEvent.click(await screen.findByRole('tab', { name: 'Documento' }));
    await userEvent.upload(screen.getByLabelText(/Arquivo XML/), new File([xmlDivergente], 'nota.xml', { type: 'text/xml' }));

    expect(await screen.findByText(/O total do grupo IBSCBSTot não é a soma dos itens/)).toBeInTheDocument();
    expect(screen.getByRole('alert')).toHaveTextContent('vBCIBSCBS, vCBS');
    const linha = screen.getByRole('row', { name: /^vBCIBSCBS / });
    expect(within(linha).getByText('21.24')).toBeInTheDocument();
    expect(within(linha).getByText('18.78')).toBeInTheDocument();
    expect(within(screen.getByRole('row', { name: /^vIBSUF 0.02 0.02/ })).getByText('✓ bate')).toBeInTheDocument();
  });

  it('não tem violações de acessibilidade detectáveis pelo axe', async () => {
    apiFalsa({ 'POST /api/trilha/avaliar': () => avaliacaoEscola, 'POST /api/simulacoes': () => reciboEscola });
    const { container } = render(<Simular onRecibo={() => undefined} />);
    await userEvent.click(await screen.findByRole('button', { name: 'Calcular com o componente oficial' }));
    await screen.findByRole('tab', { name: 'Negócio' });
    expect(await violacoes(container)).toEqual([]);
  });
});
