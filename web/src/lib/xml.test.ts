import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { conferirXml, lerGrupoIbsCbs } from './xml';

// Grupo IBS/CBS gerado pela calculadora oficial 1.7.3 e gravado como contrato no back-end.
const OFICIAL = readFileSync(resolve(__dirname, '../../../api/tests/contratos/xml-grupo-nfe-2026.xml'), 'utf-8');

describe('lerGrupoIbsCbs', () => {
  it('lê item e totais do grupo gerado pelo componente oficial', () => {
    const lido = lerGrupoIbsCbs(OFICIAL);
    expect(lido.itens).toEqual([
      {
        nItem: '1', CST: '000', cClassTrib: '000001', vBC: '1000.00',
        pIBSUF: '0.10', vIBSUF: '1.00', pIBSMun: '0.00', vIBSMun: '0.00', vIBS: '1.00', pCBS: '0.90', vCBS: '9.00',
      },
    ]);
    expect(lido.totais).toEqual({ vBCIBSCBS: '1000.00', vIBSUF: '1.00', vIBSMun: '0.00', vIBS: '1.00', vCBS: '9.00' });
  });

  it('acha o grupo dentro de uma nota completa, com ou sem namespace', () => {
    const nota = `<nfeProc><NFe><infNFe><det nItem="3"><prod><xProd>Teste</xProd></prod><imposto><IBSCBS>
      <CST>200</CST><cClassTrib>200028</cClassTrib><gIBSCBS><vBC>50.00</vBC>
      <gCBS><pCBS>0.90</pCBS><vCBS>0.18</vCBS></gCBS></gIBSCBS></IBSCBS></imposto></det></infNFe></NFe></nfeProc>`;
    const lido = lerGrupoIbsCbs(nota);
    expect(lido.itens[0]).toMatchObject({ nItem: '3', CST: '200', cClassTrib: '200028', vBC: '50.00', vCBS: '0.18' });
    expect(lido.itens[0].vIBSUF).toBeUndefined();
    expect(lido.totais).toBeNull();
  });

  it('recusa texto que não é XML', () => {
    expect(() => lerGrupoIbsCbs('isto não é xml <')).toThrow(/XML inválido/);
  });

  it('avisa quando não há grupo IBSCBS', () => {
    expect(() => lerGrupoIbsCbs('<NFe><infNFe><det nItem="1"/></infNFe></NFe>')).toThrow(/grupo IBSCBS/);
  });
});

describe('conferirXml', () => {
  const tributos = {
    CBS: { valor: '9.00', aliquota: '0.90' },
    'IBS estadual': { valor: '1.00', aliquota: '0.10' },
    'IBS municipal': { valor: '0.00', aliquota: '0.00' },
  };

  it('bate campo a campo com o resultado da simulação', () => {
    const linhas = conferirXml(lerGrupoIbsCbs(OFICIAL).itens[0], { cst: '000', cclasstrib: '000001', base: '1000.00', tributos });
    expect(linhas.every((l) => l.ok)).toBe(true);
    expect(linhas.map((l) => l.campo)).toEqual(['CST', 'cClassTrib', 'vBC', 'pCBS', 'vCBS', 'pIBSUF', 'vIBSUF', 'pIBSMun', 'vIBSMun']);
  });

  it('compara números como números (1000 = 1000.00) e aponta a diferença', () => {
    const item = { ...lerGrupoIbsCbs(OFICIAL).itens[0], vBC: '1000', vCBS: '9.01' };
    const linhas = conferirXml(item, { cst: '000', cclasstrib: '000001', base: '1000.00', tributos });
    expect(linhas.find((l) => l.campo === 'vBC')!.ok).toBe(true);
    expect(linhas.find((l) => l.campo === 'vCBS')).toMatchObject({ xml: '9.01', esperado: '9.00', ok: false });
  });

  it('campo ausente no XML não passa', () => {
    const item = { ...lerGrupoIbsCbs(OFICIAL).itens[0], pIBSMun: undefined };
    const linha = conferirXml(item, { cst: '000', cclasstrib: '000001', base: '1000.00', tributos }).find((l) => l.campo === 'pIBSMun')!;
    expect(linha).toMatchObject({ xml: null, ok: false });
  });
});
