# Relatório de testes

Executado em 02/12/2026, numa máquina local (Windows 11 + Docker Desktop). Só aparecem aqui números de execuções reais. **O CI do GitHub ainda não rodou**: o repositório não tem remoto.

## Python: núcleo, API e contratos

| Suíte | Comando | Resultado |
|---|---|---|
| Unidade, propriedade e contrato | `cd api && python -m pytest --cov=trilha_fiscal --cov-branch` | **211 passaram**, 9 não selecionados (os ao vivo) |
| Cobertura | mesma execução | **100% de linhas (800/800) e de ramos (196/196)** em todos os módulos, sem `pragma: no cover` |
| Ao vivo, contra a calculadora oficial | `python -m pytest -m oficial` (compose no ar) | **9 passaram**; a suíte completa com eles teve **218 passando** e 100% de cobertura (rodada antes dos 2 últimos testes de unidade) |

Os testes ao vivo incluem: regressão de 6 contratos de cálculo gravados da versão 1.7.3, o teste diferencial (40 exemplos Hypothesis com bases e classificações aleatórias contra o componente real, todos passando na conferência independente) e o grupo XML da NF-e e da NFC-e validado no esquema oficial.

**Achado:** na 1.7.3, a lista `errors` do HTTP 422 vem em ordem diferente a cada chamada. A regressão ordena por (pointer, code) antes de comparar.

## Interface

| Suíte | Comando | Resultado |
|---|---|---|
| Tipos | `npx tsc --noEmit` | sem erros |
| Vitest + Testing Library + axe-core | `npm run test:cobertura` | **52 passaram** em 7 arquivos |
| Cobertura (informativa, sem meta) | mesma execução | 94,17% de linhas, 83,64% de ramos |
| Build | `npm run build` | 190 kB de JS (60 kB gzip) |

O axe roda com a regra de contraste desligada, porque o jsdom não calcula estilos. O contraste não foi medido de forma automática.

## Ponta a ponta

`docker compose up --build`: a calculadora oficial ficou saudável, e a API subiu servindo a interface em `http://localhost:8080`. No navegador, conferido à mão:

- o exemplo do notebook deu "R$ 10,00 de IBS e CBS sobre R$ 1.000,00";
- o grupo XML gerado ficou "Válido no esquema oficial (NT v1.36)";
- a matriz de Goiânia mostra "pendente de fonte" na NFS-e;
- no fluxo do zero, responder "Simples Nacional" mostra o impedimento com a fonte;
- o console ficou sem erros.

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

## O que não foi testado

- Navegadores reais além do painel do app (não houve teste em Firefox, Safari ou celular).
- Contraste de cores e leitor de tela real.
- Carga e desempenho.
- XML de notas reais (só grupos gerados pelo componente e XML sintético).
- O workflow de CI no GitHub.
