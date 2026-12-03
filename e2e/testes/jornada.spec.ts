import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { expect, test, type Page } from '@playwright/test';

// XML sintético do repositório (nenhum dado real): um item com vBC 18.78, total do grupo com 21.24.
const XML_DIVERGENTE = readFileSync(resolve(__dirname, '../../web/src/teste/xml/nfe-total-divergente.xml'), 'utf-8');

async function abrir(page: Page, tela = 'simular') {
  await page.goto(`/#/${tela}`);
  await expect(page.getByRole('status')).toContainText('no ar');
}

async function calcularNotaPublica(page: Page) {
  await page.getByRole('button', { name: /Nota autorizada em homologação/ }).click();
  const calcular = page.getByRole('button', { name: 'Calcular com o componente oficial' });
  await expect(calcular).toBeEnabled();
  await calcular.click();
  return page.getByRole('heading', { level: 2, name: /de IBS e CBS sobre/ });
}

test('a calculadora oficial está no ar e a tela inicial explica o caminho', async ({ page }) => {
  await abrir(page);
  await expect(page.getByRole('status')).toHaveText(/Calculadora oficial 1\.7\.3 · base V0074 no ar/);
  await expect(page.getByRole('heading', { level: 2, name: 'Da operação à nota.' })).toBeVisible();
  await expect(page.getByRole('list', { name: 'Como funciona' }).getByRole('listitem')).toHaveCount(3);
  await expect(page.getByRole('group', { name: 'Comece por um exemplo' }).getByRole('button')).toHaveCount(6);
});

test('nota pública de homologação: a Trilha chega aos mesmos valores do item da nota', async ({ page }) => {
  await abrir(page);
  const manchete = await calcularNotaPublica(page);
  await expect(manchete).toHaveText(/R\$\s0,19 de IBS e CBS sobre R\$\s18,78/);
  await expect(page.getByText('CBS: R$ 0,17 (0,90% sobre a base).')).toBeVisible();
  await expect(page.getByText(/A base \(R\$ 18,78\) é menor que o valor \(R\$ 22,90\)/)).toBeVisible();

  await page.getByRole('tab', { name: 'Técnico' }).click();
  await expect(page.getByText(/(\d+) de \1 checagens batem/)).toBeVisible();
  await expect(page.getByRole('row', { name: /^Base de cálculo valor 22\.90 − ICMS 4\.12/ })).toBeVisible();
});

test('XML com total divergente: o leitor aponta, sem enviar o arquivo para lugar nenhum', async ({ page }) => {
  await abrir(page);
  await calcularNotaPublica(page);
  await page.getByRole('tab', { name: 'Documento' }).click();

  const pedidos: string[] = [];
  page.on('request', (r) => r.url().startsWith('http') && pedidos.push(r.url())); // blob: é o próprio navegador lendo o arquivo
  await page.getByLabel(/Arquivo XML/).setInputFiles({ name: 'nota.xml', mimeType: 'text/xml', buffer: Buffer.from(XML_DIVERGENTE) });

  await expect(page.getByRole('alert')).toContainText('O total do grupo IBSCBSTot não é a soma dos itens em vBCIBSCBS, vCBS');
  await expect(page.getByRole('row', { name: /^vBC 18\.78 18\.78 ✓ bate/ })).toBeVisible();
  await expect(page.getByRole('row', { name: /^vCBS 0\.17 0\.17 ✓ bate/ })).toBeVisible();
  await expect(page.getByRole('row', { name: /^vBCIBSCBS 21\.24 18\.78 ✗ diverge/ })).toBeVisible();
  expect(pedidos, 'ler o XML não pode gerar requisição').toEqual([]);
});

test('pergunta de tributos atuais: informar o ICMS muda a base', async ({ page }) => {
  await abrir(page);
  await page.getByRole('button', { name: /Nota autorizada em homologação/ }).click();
  await page.getByRole('button', { name: 'Alterar Tributos atuais destacados' }).click();

  await expect(page.getByRole('heading', { level: 3, name: 'Quanto de ICMS, PIS e Cofins vem destacado nesta operação?' })).toBeVisible();
  await page.getByLabel('ICMS (R$)').fill('2,90');
  await page.getByRole('button', { name: 'Responder' }).click();
  await expect(page.getByRole('definition').filter({ hasText: 'ICMS R$ 2,90' })).toBeVisible();

  await page.getByRole('button', { name: 'Calcular com o componente oficial' }).click();
  await expect(page.getByRole('heading', { level: 2, name: /sobre R\$\s20,00/ })).toBeVisible();
});

test('tributos que somam o valor da operação barram o cálculo, com a fonte', async ({ page }) => {
  await abrir(page);
  await page.getByRole('button', { name: /Nota autorizada em homologação/ }).click();
  await page.getByRole('button', { name: 'Alterar Tributos atuais destacados' }).click();
  await page.getByLabel('ICMS (R$)').fill('22,90');
  await page.getByRole('button', { name: 'Responder' }).click();
  await expect(page.getByText('Não dá para calcular assim.')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Calcular com o componente oficial' })).toBeDisabled();
});

test('começar do zero: uma pergunta por vez, e a resposta pode ser desfeita', async ({ page }) => {
  await abrir(page);
  await page.getByRole('button', { name: /Começar do zero/ }).click();
  await expect(page.getByRole('heading', { level: 3, name: 'Em que data acontece a operação (fato gerador)?' })).toBeVisible();
  await page.getByLabel('Data', { exact: true }).fill('2026-12-02');
  await page.getByRole('button', { name: 'Responder' }).click();
  await expect(page.getByRole('definition').filter({ hasText: '02/12/2026' })).toBeVisible();
  await expect(page.getByRole('heading', { level: 3, name: 'Em que data acontece a operação (fato gerador)?' })).toHaveCount(0);
  await page.getByRole('button', { name: 'Alterar Data da operação' }).click();
  await expect(page.getByRole('heading', { level: 3, name: 'Em que data acontece a operação (fato gerador)?' })).toBeVisible();
});

test('cobertura: o piloto de Goiânia mostra a NFS-e como parcial, citando a FAQ oficial', async ({ page }) => {
  await abrir(page, 'cobertura');
  await page.getByRole('button', { name: 'Piloto: Goiânia/GO' }).click();
  const celula = page.getByRole('button', { name: /NFS-e, Regras locais: parcial/ });
  await celula.click();
  await expect(celula).toHaveAttribute('aria-pressed', 'true');
  await expect(page.getByText(/leiaute ABRASF 2\.04/).first()).toBeVisible();
  await expect(page.getByText(/não diz se nem quando o leiaute municipal recebe o grupo IBS\/CBS/).first()).toBeVisible();
});

test('a identidade visual carrega as fontes e o título cabe na coluna', async ({ page }) => {
  await abrir(page);
  await page.evaluate(() => document.fonts.ready);
  const medidas = await page.evaluate(() => {
    const h2 = document.querySelector('.hero h2') as HTMLElement;
    return {
      archivo: document.fonts.check('900 40px "Archivo Variable"'),
      mono: document.fonts.check('700 12px "JetBrains Mono Variable"'),
      serif: document.fonts.check('italic 400 16px "Instrument Serif"'),
      transborda: h2.scrollWidth - h2.clientWidth,
      pagina: document.documentElement.scrollWidth - window.innerWidth,
    };
  });
  expect(medidas).toEqual({ archivo: true, mono: true, serif: true, transborda: expect.any(Number), pagina: expect.any(Number) });
  expect(medidas.transborda, 'título maior que a coluna').toBeLessThanOrEqual(1);
  expect(medidas.pagina, 'rolagem horizontal na página').toBeLessThanOrEqual(0);
});
