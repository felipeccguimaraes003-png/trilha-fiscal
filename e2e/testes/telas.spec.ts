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

// Achado pelo autor (Felipe) usando a tela: no hover, os cartões de exemplo coloridos ficavam pretos e o texto sumia
// (background: inherit vencia a cor do cartão). Aqui o mouse passa por todo botão habilitado de cada tela e o contraste
// do texto com o fundo é medido com o hover ativo.
const contrasteNoHover = async (page: import('@playwright/test').Page) => {
  const botoes = page.locator('button:visible:not(:disabled)');
  const total = await botoes.count();
  const ruins: string[] = [];
  for (let i = 0; i < total; i++) {
    const botao = botoes.nth(i);
    if (!(await botao.isVisible())) continue;
    await botao.scrollIntoViewIfNeeded();
    await botao.hover();
    const r = await botao.evaluate((el) => {
      const rgb = (c: string) => (c.match(/[\d.]+/g) ?? []).map(Number);
      const lum = ([r, g, b]: number[]) => {
        const f = (v: number) => ((v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
      };
      // Fundo de cada texto: o primeiro fundo opaco subindo a partir dele (um selo pode ter fundo próprio dentro do botão).
      const fundoDe = (no: Element) => {
        for (let n: Element | null = no; n; n = n.parentElement) {
          const c = rgb(getComputedStyle(n).backgroundColor);
          if (c.length >= 3 && (c.length < 4 || c[3] > 0.5)) return c;
        }
        return [10, 10, 10];
      };
      // O texto que importa: o próprio botão e os filhos com texto (título e resumo dos cartões).
      const textos = [el, ...el.querySelectorAll('strong, small, span')].filter((n) => n.textContent?.trim());
      const piores = textos.map((n) => {
        const s = getComputedStyle(n);
        const a = lum(rgb(s.color)), b = lum(fundoDe(n));
        const razao = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
        const grande = parseFloat(s.fontSize) >= 24 || (parseFloat(s.fontSize) >= 18.66 && Number(s.fontWeight) >= 700);
        return { razao, minimo: grande ? 3 : 4.5 };
      });
      const pior = piores.reduce((p, c) => (c.razao / c.minimo < p.razao / p.minimo ? c : p), { razao: 21, minimo: 4.5 });
      return { nome: (el.getAttribute('aria-label') ?? el.textContent ?? '').trim().slice(0, 50), ...pior };
    });
    if (r.razao < r.minimo) ruins.push(`${r.nome}: ${r.razao.toFixed(2)} (mínimo ${r.minimo})`);
  }
  return { total, ruins };
};

test.describe('hover com contraste', () => {
  test.skip(({ isMobile }) => isMobile, 'celular não tem hover');
  test.beforeEach(async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
  });

  test('simular: exemplos, perguntas e abas do resultado', async ({ page }) => {
    await page.goto('/#/simular');
    await expect(page.getByRole('status')).toContainText('no ar');
    // Cada cartão de exemplo mantém a própria cor no hover (o azul tinha texto branco legível, mas ficava preto).
    const cartoes = page.locator('.exemplo');
    for (let i = 0; i < (await cartoes.count()); i++) {
      const cartao = cartoes.nth(i);
      await page.mouse.move(0, 0);
      const antes = await cartao.evaluate((e) => getComputedStyle(e).backgroundColor);
      await cartao.hover();
      const nome = (await cartao.textContent())?.slice(0, 30);
      if (!(await cartao.evaluate((e) => e.classList.contains('exemplo-zero')))) {
        expect(await cartao.evaluate((e) => getComputedStyle(e).backgroundColor), `cor do cartão ${nome}`).toBe(antes);
      }
    }
    let medido = await contrasteNoHover(page);
    expect(medido.ruins).toEqual([]);
    await page.getByRole('button', { name: /Nota autorizada em homologação/ }).click();
    await page.getByRole('button', { name: 'Calcular com o componente oficial' }).click();
    await expect(page.getByRole('heading', { level: 2, name: /de IBS e CBS sobre/ })).toBeVisible();
    medido = await contrasteNoHover(page);
    expect(medido.total).toBeGreaterThan(10);
    expect(medido.ruins).toEqual([]);
  });

  for (const tela of ['cobertura', 'fontes', 'sobre']) {
    test(`${tela}: todos os botões`, async ({ page }) => {
      await page.goto(`/#/${tela}`);
      await expect(page.getByRole('status')).toContainText('no ar');
      if (tela === 'cobertura') await page.getByRole('button', { name: 'Piloto: Goiânia/GO' }).click();
      const medido = await contrasteNoHover(page);
      expect(medido.ruins).toEqual([]);
    });
  }
});
