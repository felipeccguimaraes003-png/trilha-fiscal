import { expect, test } from '@playwright/test';

// Gera as imagens de docs/telas/ (README e portfólio). Só roda com CAPTURAR=1, no Chromium desktop e no celular Android.
test.skip(!process.env.CAPTURAR, 'capturas só sob demanda: CAPTURAR=1');

test('capturas da identidade visual', async ({ page }, info) => {
  test.skip(!['chromium', 'celular-android'].includes(info.project.name), 'um desktop e um celular bastam');
  const sufixo = info.project.name === 'chromium' ? 'desktop' : 'celular';
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/#/simular');
  await expect(page.getByRole('status')).toContainText('no ar');
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: `../docs/telas/inicio-${sufixo}.png` });

  await page.getByRole('button', { name: /Nota autorizada em homologação/ }).click();
  await page.getByRole('button', { name: 'Alterar Tributos atuais destacados' }).click();
  const pergunta = page.getByRole('region', { name: /Quanto de ICMS, PIS e Cofins/ });
  await pergunta.scrollIntoViewIfNeeded();
  await page.screenshot({ path: `../docs/telas/pergunta-${sufixo}.png` });

  await page.getByRole('button', { name: 'Não há (tudo zero)' }).click();
  await page.getByRole('button', { name: 'Alterar Tributos atuais destacados' }).click();
  await page.getByLabel('ICMS (R$)').fill('4,12');
  await page.getByRole('button', { name: 'Responder' }).click();
  await page.getByRole('button', { name: 'Calcular com o componente oficial' }).click();
  const manchete = page.getByRole('heading', { level: 2, name: /de IBS e CBS sobre/ });
  await manchete.scrollIntoViewIfNeeded();
  await page.evaluate(() => window.scrollBy(0, -40));
  await page.screenshot({ path: `../docs/telas/resultado-${sufixo}.png` });

  await page.goto('/#/cobertura');
  await page.getByRole('button', { name: 'Piloto: Goiânia/GO' }).click();
  await page.getByRole('button', { name: /NFS-e, Regras locais: parcial/ }).click();
  await page.screenshot({ path: `../docs/telas/cobertura-${sufixo}.png` });
});
