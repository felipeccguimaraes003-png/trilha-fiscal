# Relatório de testes

Última execução em 03/12/2026, numa máquina local (Windows 11 + Docker Desktop). Só aparecem aqui números de execuções reais.

**CI do GitHub:** a primeira execução ([run 47100230908](https://github.com/felipeccguimaraes003-png/trilha-fiscal/actions/runs/47100230908), 03/12/2026) passou nos três jobs: núcleo e API com 100% de cobertura, interface (tipos, testes, build) e testes ao vivo contra a calculadora oficial compilada do zero no runner (87 s para compilar e subir a pilha). O E2E com Playwright não está no CI; roda local, como descrito abaixo.

## Python: núcleo, API e contratos

| Suíte | Comando | Resultado |
|---|---|---|
| Unidade, propriedade e contrato | `cd api && python -m pytest --cov=trilha_fiscal --cov-branch` | **268 passaram**, 11 não selecionados (os ao vivo) |
| Cobertura | mesma execução | **100% de linhas (898/898) e de ramos (230/230)**, sem `pragma: no cover` |
| Ao vivo, contra a calculadora oficial | `python -m pytest -m oficial` (compose no ar) | **11 passaram** |

Os testes ao vivo incluem a regressão dos contratos gravados da versão 1.7.3, o grupo XML da NF-e e da NFC-e validado no esquema oficial, e dois testes novos:

- **Diferencial com tributos atuais:** 40 exemplos Hypothesis sorteiam valor, classificação e ICMS (ou ISS), PIS e Cofins de 0% a 30% do valor cada. Quando a soma passa do valor, a Trilha barra antes de chamar o componente; nos outros, a base devolvida pelo componente é exatamente o valor menos os três, e a conferência independente passa.
- **Nota pública de homologação, de ponta a ponta:** NF-e autorizada em homologação (cStat 100, partes fictícias), divulgada como exemplo: R$ 22,90 com R$ 4,12 de ICMS. A Trilha chega a vBC 18,78, vCBS 0,17, vIBSUF 0,02 e vIBSMun 0,00, os mesmos valores do item da nota. O XML não foi copiado para o repositório; só os números estão no teste.

### Fuzzing da API (Schemathesis 4.34.4)

Gerado a partir do OpenAPI da própria API, com a pilha no ar: **2.304 casos gerados, 2.304 passaram** na rodada final. As rodadas anteriores acharam 500 em entradas inválidas; todos viraram 400, 413 ou 422 com mensagem (ver "Defeitos encontrados").

## Interface

| Suíte | Comando | Resultado |
|---|---|---|
| Tipos | `npx tsc --noEmit` | sem erros |
| Vitest + Testing Library + axe-core | `npm run test:cobertura` | **67 passaram** em 8 arquivos |
| Cobertura (informativa, sem meta) | mesma execução | 95,13% de linhas, 85,04% de ramos |
| Build | `npm run build` | 203 kB de JS (64 kB gzip), 29 kB de CSS; fontes woff2 servidas pela própria API |

No jsdom o axe roda sem a regra de contraste (o jsdom não calcula estilos). O contraste é medido no E2E, abaixo.

## Ponta a ponta (Playwright 1.49.1)

Contêiner oficial `mcr.microsoft.com/playwright:v1.49.1-noble` contra a pilha do `docker compose` (`e2e/`). Cinco perfis:

| Perfil | Motor | Observação |
|---|---|---|
| chromium | Chromium (desktop) | |
| firefox | Firefox (desktop) | |
| webkit | WebKit (desktop) | É o motor do Safari, não o Safari da Apple |
| celular-android | Chromium, Pixel 7 | Emulação de tela, toque e user agent |
| celular-iphone | WebKit, iPhone 14 | Emulação; não é um iPhone físico |

**Resultado final: 110 testes por rodada × 3 rodadas seguidas (`--repeat-each=3`) = 330 passaram, 0 falharam.**

**Depois das correções 11 e 12 (03/12, tarde):** 140 testes por rodada (122 executados, 18 pulados). Quatro rodadas completas: 119/122, 122/122 e 244/244 (`--repeat-each=2`). As 3 falhas da primeira rodada foram jornadas no WebKit desktop, com a suíte inteira em paralelo; isoladas passaram, e não voltaram nas 366 execuções seguintes. A mensagem de erro não foi guardada (o relatório resumido cortou), então a causa fica em aberto, como a instabilidade de carga do WebKit já vista na rodada da manhã. 10 por rodada são pulados de propósito: teclado físico nos dois celulares e no WebKit (no WebKit, Tab só passa por links com a opção do sistema ligada), foco visível nos celulares e as capturas de tela, que só rodam sob demanda.

O que cobre:

- **Jornadas:** exemplo da nota pública até R$ 0,19 sobre R$ 18,78, com a conferência independente batendo; leitura do XML sintético com total divergente, sem nenhuma requisição HTTP; a pergunta de tributos atuais mudando a base; tributos que somam o valor barrando o cálculo; "Começar do zero" e "alterar"; cobertura de Goiânia como parcial, com o texto da FAQ.
- **Acessibilidade:** axe com WCAG 2.0, 2.1 e 2.2 nível AA, **incluindo contraste de cores**, nas cinco telas e nas quatro abas do resultado, em todos os perfis: **sem violações**. Teclado: pular para o conteúdo, escolher exemplo, calcular e trocar de aba com as setas. Foco visível com contorno de 3 px.
- **Leitor de tela (aproximação):** snapshot da árvore de acessibilidade (o que o leitor recebe) do cabeçalho, da navegação e da pergunta; as ilustrações ficam fora da árvore. **Não houve teste com leitor de tela real** (NVDA, VoiceOver, TalkBack).
- **Layout:** nenhuma tela cria rolagem horizontal em nenhum perfil; o título do hero cabe na coluna; as três fontes carregam; os campos de valor têm altura de campo.

### Vitrine (GitHub Pages)

`e2e/testes/vitrine.spec.ts` roda contra a página estática de `site/` (com `VITRINE_URL`), nos mesmos cinco perfis: fontes, imagens, sem rolagem horizontal, janela na largura do aparelho, títulos cabendo, axe WCAG 2.2 AA com contraste e os links para o repositório e o guia. **45 passaram em 3 rodadas (15 × 3)**, depois de três correções achadas pelo perfil do iPhone emulado:

- Com `grid-template-columns: 1fr` no celular, a linha longa do `git clone` esticava a coluna e o WebKit reduzia o zoom da página inteira (cada quadro levava cerca de 500 ms; num iPhone a página provavelmente abriria afastada). Agora `minmax(0, 1fr)`, e o teste exige que a janela fique na largura do aparelho.
- Com `container-type` na página, a aba do WebKit em emulação de iPhone caía. Os títulos grandes passaram a usar unidades de tela.
- A cor herdada só do `:root` às vezes saía preta no WebKit em modo iPhone (26 de 80 amostras); com a cor também no `body`, 0 de 80. **O app tem o mesmo padrão: 4 de 80 amostras pretas no mesmo perfil.** Fica como pendência.

## Defeitos encontrados nesta rodada

| # | Onde | Defeito | Como foi achado | Correção |
|---|---|---|---|---|
| 1 | Núcleo | A base do IBS/CBS era o valor da operação inteiro: ICMS, ISS, PIS e Cofins destacados não saíam dela | Comparação com a nota pública de homologação | Nova pergunta; a base vem do componente oficial (base de cálculo unificada). Commits vermelho/verde |
| 2 | API | XML fora de UTF-8 dava 500; sem limite de tamanho; DOCTYPE repassado ao componente | Teste exploratório | 400 para codificação e DOCTYPE, 413 acima de 1 MiB |
| 3 | API | Recibo malformado em "reproduzir" dava 500; valor `1e999999` aceito | Teste exploratório | Recibo malformado vira 400 com mensagem; valor fora do formato da NF-e (15 dígitos, 2 casas) vira 422 |
| 4 | API | Documento desconhecido e cClassTrib fora do formato davam 500 (cClassTrib entrava no caminho da URL do componente) | Schemathesis | 400; CST com 3 dígitos e cClassTrib com 6, por padrão no esquema |
| 5 | Componente oficial | O OpenAPI da base da NFS-e declara `opSimpNac` de um jeito e o serviço aceita de outro | Validação dos corpos contra o OpenAPI gravado | Documentado no teste; a Trilha envia o que o serviço aceita |
| 6 | Nota pública | O total do grupo IBSCBSTot (vBCIBSCBS 21,24, vCBS 0,19) não é a soma do único item (18,78 e 0,17) | Leitura da nota | O leitor de XML confere totais × itens e avisa |
| 7 | Interface | Tabelas com rolagem horizontal não eram alcançáveis pelo teclado (WCAG 2.1.1) | axe no celular | Caixa de rolagem focável e rotulada |
| 8 | Interface | Clique "fugia": com rolagem suave e animação de entrada, o clique em "Responder" caía no cartão de exemplo e desfazia a resposta (1 em 48 no Firefox) | Repetição do E2E + trace | Sem rolagem suave; foco e tela vão para a nova pergunta e para o resultado |
| 9 | Interface | Consulta travada deixava o status em "Verificando a calculadora…" para sempre | E2E no WebKit do celular (1 em 239) | Tempo limite de 8 s e uma nova tentativa só em leitura (GET) |
| 10 | Interface | Campos de ICMS, PIS, Cofins e alíquotas com 12rem de altura | Captura de tela | Seletor de flex corrigido; teste E2E de altura |
| 11 | Interface | No hover, os cartões de exemplo coloridos ficavam pretos e o texto sumia (`background: inherit` vencia a cor do cartão) | Achado pelo autor (Felipe), usando a tela depois da publicação | Cor por variável CSS; E2E passa o mouse em todo botão e mede o contraste (falhou antes da correção: 1,00 em três cartões) |
| 12 | API | O `index.html` saía sem `Cache-Control`: depois de atualizar, o navegador seguia com a interface antiga | Ao conferir a correção 11 no navegador | `no-cache` no index, cache imutável nos assets com hash. Vermelho e depois verde |

O desempenho da API foi medido de passagem, no próprio Windows: `/api/simulacoes` com 20 pedidos em paralelo teve p50 de 0,21 s e máximo de 0,39 s; `/api/saude` com 16 em paralelo, p99 de 0,09 s. Não é teste de carga. Observação: chamando `localhost` pelo Python no Windows, cada pedido levava 2 s a mais por causa da tentativa em IPv6; com `127.0.0.1` some. Não afeta o navegador.

Honestidade sobre a ordem: os testes de foco, do tempo limite e da altura dos campos foram escritos junto com a correção, não antes. Os defeitos 1 a 4 seguiram vermelho e depois verde, em commits separados.

## O que não foi testado

- Safari da Apple, iPhone ou Android físicos: o E2E usa WebKit e emulação de celular.
- Leitor de tela real (NVDA, VoiceOver, TalkBack): só a árvore de acessibilidade.
- Carga e desempenho de verdade (só a medição de passagem acima).
- XML de nota real de produção. Foi usada uma NF-e de homologação pública (partes fictícias) e XML sintético.
- Regras municipais de Goiânia além do que a FAQ oficial diz: se e quando o leiaute do SGISS recebe o grupo IBS/CBS continua em aberto.
- O E2E (Playwright) no CI: roda só localmente.
- A mutação não foi refeita depois da mudança da base de cálculo; os números abaixo são de 02/12.

## Mutação (núcleo)

Ferramenta: mutmut 3.10.0, num container `python:3.13-slim` (`tools/mutacao.sh`). Alvo: só `api/src/trilha_fiscal/nucleo/`, com as suítes de unidade e de propriedade. Os arquivos brutos estão em [relatorios/mutacao/](mutacao/).

| Rodada | Mortos | Sobreviventes | Taxa |
|---|---|---|---|
| 1ª, antes de mirar as lacunas | 1872 | 540 | 77,6% |
| 2ª, depois dos testes de borda, textos e conferência | 2066 | 346 | 85,7% |
| **3ª, final** (02/12/2026 23:17 UTC) | **2130** | **282** | **88,3%** de 2412 |

Os testes acrescentados entre as rodadas passaram de primeira: não acharam defeito, só fecharam asserções que faltavam (datas de fronteira, alíquota 0 e 100, textos das perguntas e impedimentos, nObj na conferência, formato canônico do hash, números da visão técnica).

### Os 282 sobreviventes, classificados

`tools/classificar_mutantes.py` separa o mutante que só troca o conteúdo de uma string (`"XXtextoXX"`, maiúsculas) do que muda lógica. Resultado em [classificacao.txt](mutacao/classificacao.txt):

| Módulo | Só texto | Texto → None | Lógica |
|---|---|---|---|
| trilha | 109 | 2 | 2 |
| explicacao | 83 | 0 | 0 |
| simulacao | 28 | 0 | 3 |
| conferencia | 18 | 0 | 5 |
| pacote | 16 | 2 | 14 |
| **Total** | **254** | **4** | **24** |

**Texto (258):** frases de explicação e de motivo. Os testes fixam os textos que importam (dispositivo legal, fonte, nome do campo XML, mensagens de impedimento), mas não cada palavra. Fixar todas seria teste artificial, que a estratégia proíbe.

**Lógica (24), revisados um a um:**

- *Equivalentes (não há teste que os mate):*
  - `rounding=ROUND_HALF_EVEN` retirado ou trocado por `None` (4 em conferencia). O contexto padrão do `Decimal` já arredonda HALF_EVEN.
  - `ensure_ascii=None` no lugar de `False` (pacote e simulacao). `None` é falso, então o efeito é o mesmo.
  - Formatação do `manifesto.json` (indent, ensure_ascii, encoding; 7 em pacote). O hash é calculado sobre o JSON canônico, não sobre o arquivo formatado. Com `encoding=None`, o resultado só mudaria num sistema sem UTF-8 por padrão, e o container é Linux.
  - `sum(...)` sem `Decimal(0)` como início: a soma só roda com a lista não vazia, então o resultado é igual.
  - `faltando = None` no lugar de `False` em trilha, e `[]` → `None` em `_situacao_servico`: os dois são falsos no ponto em que são lidos.
- *Sobreviventes reais, de baixo risco:*
  - `sorted(..., key=str)` dos erros de esquema: só muda a ordem quando há mais de um erro, e nenhum teste usa um pacote com dois erros.
  - `legenda_status = None` no núcleo: a legenda só é usada pela API, que não entra nesta rodada.
  - A mensagem do `KeyError` de regra de local desconhecida.
  - Cobertura "geral" com `and` → `or`: só se distingue com uma linha malformada (`uf="*"` com município definido), que o esquema não impede.
  - `interpretar` com o nome do tributo trocado por `None` no objeto intermediário: a saída usa a chave do dicionário, não esse campo.

Esses cinco ficam documentados aqui. Matá-los pede um teste de pacote malformado ou de API dentro da rodada de mutação, o que fica para o roteiro.
