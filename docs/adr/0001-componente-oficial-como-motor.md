# ADR 0001: O componente oficial da Receita Federal é o motor de cálculo

- Status: aceita (02/12/2026)

## Contexto

O cálculo de IBS e CBS depende de alíquotas vigentes, da tabela de classificação tributária (cClassTrib), de reduções e de regras de arredondamento. A Receita Federal publicou a Calculadora de Tributos do regime geral como código aberto (licença MIT), com uma base de dados versionada.

Reescrever esse cálculo criaria uma segunda fonte de verdade, que diverge em silêncio a cada atualização da base.

## Decisão

- A Trilha não calcula o tributo. Ela chama o componente oficial (versão 1.7.3, commit `3542414`, base V0074), que roda localmente em Docker no perfil offline.
- O componente fica atrás de um adaptador (`adaptadores/oficial.py`). O núcleo só conhece a interface `PortaCalculadora`.
- A Trilha refaz as contas de forma independente (`nucleo/conferencia.py`) para conferir cada resposta. Uma divergência aparece na tela; ela não é corrigida nem escondida.

## Consequências

- Os resultados têm a mesma base de cálculo e o mesmo arredondamento do componente oficial, sem reimplementação.
- A imagem da calculadora (cerca de 670 MB) e a subida da JVM pesam no `docker compose up`.
- O que o componente não cobre (MDF-e, Simples Nacional) fica fora do escopo, de forma explícita.
- Uma troca de versão do componente é detectada pelos testes de regressão dos contratos gravados (`pytest -m oficial`).
