import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';

// axe num navegador de verdade: aqui o contraste de cores é medido (no jsdom ele fica desligado).
// Não substitui teste com leitor de tela real (NVDA, VoiceOver); a árvore de acessibilidade abaixo é o que o leitor recebe.
const NORMAS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

async function semViolacoes(page: Page) {
  const { violations } = await new AxeBuilder({ page }).withTags(NORMAS).exclude('.hero-ilustracao').analyze();
  const resumo = violations.map((v) => ({ regra: v.id, impacto: v.impact, alvos: v.nodes.slice(0, 5).map((n) => n.target.join(' ')) }));
  expect(resumo).toEqual([]);
}

async function abrir(page: Page, tela: string) {
  await page.goto(`/#/${tela}`);
  await expect(page.getByRole('status')).toContainText('no ar');
  await page.evaluate(() => document.fonts.ready);
}

for (const tela of ['simular', 'comparar', 'cobertura', 'fontes', 'sobre']) {
  test(`axe com contraste: tela ${tela}`, async ({ page }) => {
    await abrir(page, tela);
    if (tela === 'cobertura') await page.getByRole('button', { name: 'Piloto: Goiânia/GO' }).click();
    await page.waitForTimeout(400); // animação de entrada (opacidade) terminada antes de medir contraste
    await semViolacoes(page);
  });
}

test('axe com contraste: resultado calculado, nas quatro abas', async ({ page }) => {
  await abrir(page, 'simular');
  await page.getByRole('button', { name: /Mensalidade escolar/ }).click();
  await page.getByRole('button', { name: 'Calcular com o componente oficial' }).click();
  for (const aba of ['Negócio', 'Técnico', 'Documento', 'Recibo']) {
    await page.getByRole('tab', { name: aba }).click();
    await page.waitForTimeout(400);
    await semViolacoes(page);
  }
});

test('teclado: pular para o conteúdo, escolher um exemplo e navegar nas abas com as setas', async ({ page, browserName, isMobile }) => {
  test.skip(isMobile, 'teclado físico não se aplica ao celular');
  test.skip(browserName === 'webkit', 'no WebKit, Tab só passa por links com a opção do sistema ligada; coberto no Chromium e no Firefox');
  await abrir(page, 'simular');
  await page.keyboard.press('Tab');
  await expect(page.getByRole('link', { name: 'Pular para o conteúdo' })).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.locator('#conteudo')).toBeFocused();

  const exemplo = page.getByRole('button', { name: /Mensalidade escolar/ });
  for (let i = 0; i < 12 && !(await exemplo.evaluate((e) => e === document.activeElement)); i++) await page.keyboard.press('Tab');
  await expect(exemplo).toBeFocused();
  await page.keyboard.press('Enter');

  const calcular = page.getByRole('button', { name: 'Calcular com o componente oficial' });
  await expect(calcular).toBeEnabled();
  await calcular.focus();
  await page.keyboard.press('Enter');
  const negocio = page.getByRole('tab', { name: 'Negócio' });
  await negocio.focus();
  await page.keyboard.press('ArrowRight');
  await expect(page.getByRole('tab', { name: 'Técnico' })).toBeFocused();
  await expect(page.getByRole('tab', { name: 'Técnico' })).toHaveAttribute('aria-selected', 'true');
  await page.keyboard.press('ArrowLeft');
  await page.keyboard.press('ArrowLeft');
  await expect(page.getByRole('tab', { name: 'Recibo' })).toBeFocused();
});

test('foco visível: o contorno amarelo aparece em botões e campos', async ({ page, isMobile }) => {
  test.skip(isMobile, 'sem teclado no celular');
  await abrir(page, 'simular');
  const botao = page.getByRole('button', { name: /Começar do zero/ });
  await botao.focus();
  await page.keyboard.press('Shift+Tab');
  await page.keyboard.press('Tab');
  const contorno = await botao.evaluate((e) => getComputedStyle(e).outlineStyle + ' ' + getComputedStyle(e).outlineWidth);
  expect(contorno).toBe('solid 3px');
});

test('árvore de acessibilidade: cabeçalho, navegação e pergunta como o leitor de tela recebe', async ({ page }) => {
  await abrir(page, 'simular');
  await expect(page.getByRole('banner')).toMatchAriaSnapshot(`
    - banner:
      - heading "Trilha Fiscal" [level=1]
      - paragraph: da operação à nota · IBS e CBS explicados
      - status: /Calculadora oficial 1\\.7\\.3 · base V0074 no ar/
  `);
  await expect(page.getByRole('navigation', { name: 'Telas' })).toMatchAriaSnapshot(`
    - navigation "Telas":
      - button "Simular"
      - button "Comparar cenários"
      - button "Cobertura"
      - button "Fontes e limites"
      - button "Sobre"
  `);
  await expect(page.getByRole('region', { name: 'Em que data acontece a operação (fato gerador)?' })).toMatchAriaSnapshot(`
    - region "Em que data acontece a operação (fato gerador)?":
      - paragraph: /Próxima pergunta · depois desta, mais \\d+/
      - heading "Em que data acontece a operação (fato gerador)?" [level=3]
      - paragraph:
        - strong: "Por que a Trilha pergunta:"
        - text: Alíquotas, classificações e prazos dependem da vigência na data da operação.
      - text: Data
      - textbox "Data"
      - button "Responder"
  `);
  // As ilustrações são decorativas e ficam fora da árvore.
  expect(await page.locator('svg[aria-hidden="true"]').count()).toBeGreaterThan(5);
  await expect(page.locator('svg:not([aria-hidden="true"])')).toHaveCount(0);
});
