import { expect, test } from '@playwright/test';

// Em todo navegador e tamanho: nenhuma tela cria rolagem horizontal (as tabelas rolam dentro da própria caixa).
for (const tela of ['simular', 'comparar', 'cobertura', 'fontes', 'sobre']) {
  test(`sem rolagem horizontal: ${tela}`, async ({ page }) => {
    await page.goto(`/#/${tela}`);
    await expect(page.getByRole('status')).toContainText('no ar');
    await page.evaluate(() => document.fonts.ready);
    const sobra = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(sobra).toBeLessThanOrEqual(0);
  });
}

// Achado na captura de tela: um seletor de flex fazia os campos de valor crescerem para 12rem de altura.
test('campos de tributos e de alíquotas têm altura de campo, não de caixa', async ({ page }) => {
  await page.goto('/#/simular');
  await page.getByRole('button', { name: /Nota autorizada em homologação/ }).click();
  await page.getByRole('button', { name: 'Alterar Tributos atuais destacados' }).click();
  const altura = await page.getByLabel('ICMS (R$)').evaluate((e) => e.getBoundingClientRect().height);
  expect(altura).toBeLessThan(70);
  const botao = await page.getByRole('button', { name: 'Responder' }).evaluate((e) => e.getBoundingClientRect().height);
  expect(botao).toBeLessThan(70);
});
