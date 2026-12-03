# ADR 0007: Identidade neo-brutalista sobre preto

- Status: aceita (03/12/2026). Substitui a parte visual da [ADR 0005](0005-visual-sobrio.md); as regras de não parecer órgão público continuam valendo.

## Contexto

O visual sóbrio da primeira versão funcionava, mas não tinha personalidade e não dizia "Brasil" sem recorrer a símbolos oficiais. O pedido foi uma identidade diferenciada: fundo preto, cores vivas que lembrem o Brasil, tipografia de cartaz com contraste forte de tamanhos, e tudo a serviço de entender o fluxo com facilidade. As referências (cartazes em gravura dentro de losangos, interface neo-brutalista) serviram de linguagem, não de material: nenhuma imagem delas foi usada.

## Decisão

- **Fundo e superfícies.** Fundo preto com meio-tom discreto. O conteúdo de leitura fica em cartões cor de papel (#f4efe1) com borda preta de 3 px e sombra dura deslocada, colorida (amarelo para a pergunta, verde para o painel e para as respostas, azul para tabelas soltas).
- **Cores.** Amarelo #ffd400, verde #00b35f, azul #2346ff, sempre chapadas. Cada ilustração usa uma cor só, em hachura, como gravura. Texto preto sobre amarelo e verde; texto branco sobre azul; azul nunca vira texto sobre preto. Vermelho #ff5a36 só para erro, com texto preto.
- **Tipografia (todas OFL, empacotadas no build, sem CDN).** Archivo expandida (125%, peso 900, maiúsculas) para títulos e para o total do resultado; Archivo normal para o texto; JetBrains Mono para rótulos, códigos e números; Instrument Serif itálica para o "porquê" de cada pergunta e as anotações. O contraste é de tamanho: título de cartaz, apoio pequeno em mono.
- **Forma.** O losango é a forma da marca, dos marcos de progresso e dos pictogramas, sem reproduzir a bandeira (sem círculo, faixa, estrelas ou lema), sem brasão e sem nome de órgão.
- **UX.** A tela inicial diz o caminho em três passos (responda, confira a base, leve para a nota) e oferece exemplos como cartões coloridos com pictograma. A pergunta mostra o progresso em losangos e o motivo em destaque. O resultado abre com o total em tamanho de cartaz e a base logo abaixo.
- **Movimento.** Entradas curtas, pulso do "no ar", losango da marca que gira no hover. Tudo some com `prefers-reduced-motion`.

## Consequências

- Contraste medido de verdade: axe com as regras WCAG 2.2 AA, incluindo `color-contrast`, em Chromium, Firefox, WebKit e dois celulares, sem violações (ver [relatório](../../relatorios/testes.md)).
- Fontes empacotadas aumentam o build (arquivos woff2 servidos pela própria API), em troca de não depender de CDN nem vazar acesso para terceiros.
- O título do hero usa unidade de contêiner (`cqi`) para caber na coluna; os testes E2E conferem que ele não transborda em nenhum dos cinco perfis.
