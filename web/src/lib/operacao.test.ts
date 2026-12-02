import { operacaoVazia } from '../formato';
import { aplicar, limpar, respostasDadas, valorDigitado } from './operacao';

describe('aplicar', () => {
  it('converte as respostas da trilha para o tipo do campo', () => {
    let op = aplicar(operacaoVazia(), 'presencial', 'false');
    op = aplicar(op, 'origem.municipio', '5208707');
    op = aplicar(op, 'destino.uf', 'GO');
    op = aplicar(op, 'natureza', 'bem');
    expect(op.presencial).toBe(false);
    expect(op.origem).toEqual({ uf: null, municipio: 5208707 });
    expect(op.destino.uf).toBe('GO');
    expect(op.natureza).toBe('bem');
  });

  it('trocar a UF apaga o município daquele papel', () => {
    const op = aplicar(aplicar(operacaoVazia(), 'origem.municipio', '5208707'), 'origem.uf', 'SP');
    expect(op.origem).toEqual({ uf: 'SP', municipio: null });
  });

  it('não altera o objeto original', () => {
    const original = operacaoVazia();
    aplicar(original, 'origem.uf', 'GO');
    expect(original.origem.uf).toBeNull();
  });
});

describe('limpar', () => {
  it('trocar a natureza apaga o que dependia dela', () => {
    const op = { ...operacaoVazia(), natureza: 'bem' as const, ncm: '84713012', presencial: true, documento: 'nfe', valor: '10' };
    const limpo = limpar(op, 'natureza');
    expect(limpo).toMatchObject({ natureza: null, ncm: null, presencial: null, documento: null, valor: '10' });
  });

  it('trocar a categoria do serviço apaga a situação escolhida', () => {
    const op = { ...operacaoVazia(), categoria_servico: 'geral', situacao_local: 'servico-imovel' };
    expect(limpar(op, 'categoria_servico')).toMatchObject({ categoria_servico: null, situacao_local: null });
  });

  it('limpa campo de local e as alíquotas', () => {
    const op = { ...operacaoVazia(), origem: { uf: 'GO', municipio: 5208707 }, aliquotas: { cbs: '1', ibs_uf: '1', ibs_mun: '1' } };
    expect(limpar(op, 'origem.uf').origem).toEqual({ uf: null, municipio: null });
    expect(limpar(op, 'origem.municipio').origem).toEqual({ uf: 'GO', municipio: null });
    expect(limpar(op, 'aliquotas').aliquotas).toBeNull();
  });
});

describe('respostasDadas', () => {
  it('lista o que já foi respondido, com rótulos legíveis', () => {
    const op = {
      ...operacaoVazia(), data: '2026-12-02', natureza: 'servico' as const, presencial: true, valor: '1200.00',
      prestacao: { uf: 'GO', municipio: 5208707 }, aliquotas: { cbs: '8.8', ibs_uf: '0.05', ibs_mun: '0.05' },
    };
    const nomes = { 5208707: 'Goiânia' };
    const respostas = respostasDadas(op, nomes);
    expect(respostas.map((r) => [r.campo, r.rotulo])).toEqual([
      ['data', 'Data da operação'],
      ['natureza', 'Natureza'],
      ['presencial', 'Entrega presencial'],
      ['valor', 'Valor'],
      ['prestacao.uf', 'UF da prestação'],
      ['prestacao.municipio', 'Município da prestação'],
      ['aliquotas', 'Alíquotas informadas'],
    ]);
    expect(respostas.map((r) => r.valor.replace(/\s/g, ' '))).toEqual([
      '02/12/2026', 'Prestação de serviço', 'Sim', 'R$ 1.200,00', 'GO', 'Goiânia (5208707)', 'CBS 8,8% · IBS UF 0,05% · IBS Mun 0,05%',
    ]);
  });
});

describe('valorDigitado', () => {
  it.each([
    ['1200', '1200'],
    ['1.200,50', '1200.50'],
    ['1200.5', '1200.5'],
    ['R$ 3.500,00', '3500.00'],
  ])('%s vira %s', (digitado, esperado) => {
    expect(valorDigitado(digitado)).toBe(esperado);
  });

  it.each(['', 'abc', '0', '-5', '1,2,3'])('recusa %j', (digitado) => {
    expect(valorDigitado(digitado)).toBeNull();
  });
});
