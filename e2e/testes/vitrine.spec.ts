import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';

// Vitrine estática (site/, publicada no GitHub Pages). Só roda com VITRINE_URL, apontando para a pasta site/ montada com docs/telas.
const VITRINE = process.env.VITRINE_URL;
test.skip(!VITRINE, 'vitrine só com VITRINE_URL');

test('vitrine: fontes, imagens, sem rolagem horizontal e título cabendo', async ({ page }) => {
  await page.goto(VITRINE!);
  await page.evaluate(() => document.fonts.ready);
  const fontes = await page.evaluate(() => [...document.fonts].filter((f) => f.status === 'loaded').map((f) => f.family.replace(/"/g, '')));
  expect(new Set(fontes)).toEqual(new Set(['Archivo', 'JetBrains Mono', 'Instrument Serif']));
  for (const img of await page.locator('img').all()) {
    await img.scrollIntoViewIfNeeded();
    await expect.poll(() => img.evaluate((i: HTMLImageElement) => i.complete && i.naturalWidth > 0)).toBe(true);
  }
  // A janela tem que ficar na largura do aparelho: o WebKit de celular reduz o zoom quando algo estica a página,
  // e aí scrollWidth e innerWidth crescem juntos (o teste de rolagem sozinho não pegava).
  expect(await page.evaluate(() => window.innerWidth)).toBe(page.viewportSize()!.width);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  for (const seletor of ['h1', '.total .grande']) {
    const [usado, cabe] = await page.locator(seletor).evaluate((e) => [e.scrollWidth, e.clientWidth]);
    expect(usado, seletor).toBeLessThanOrEqual(cabe);
  }
});

test('vitrine: WCAG 2.2 AA com contraste, sem violações', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto(VITRINE!);
  await page.evaluate(() => document.fonts.ready);
  // O meio-tom do fundo (pontos a 7%) impede o axe de medir o contraste; tira só durante a medição.
  await page.addStyleTag({ content: 'body { background: #0a0a0a !important; }' });
  const r = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
    .exclude('.hero-ilustracao')
    .analyze();
  expect(r.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)).toEqual([]);
});

test('vitrine: links para o repositório e para o guia', async ({ page }) => {
  await page.goto(VITRINE!);
  const repo = 'https://github.com/felipeccguimaraes003-png/trilha-fiscal';
  await expect(page.getByRole('link', { name: 'Ver no GitHub' })).toHaveAttribute('href', repo);
  await expect(page.getByRole('link', { name: /Abrir o guia passo a passo/ })).toHaveAttribute('href', `${repo}#3-instalar-e-rodar-passo-a-passo`);
  await page.getByRole('link', { name: /Usar no meu computador/ }).click();
  await expect(page.getByRole('heading', { name: 'Três comandos e um navegador.' })).toBeInViewport();
});
