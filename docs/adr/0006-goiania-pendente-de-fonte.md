# ADR 0006: Regra local sem fonte oficial lida fica "pendente de fonte"

- Status: aceita (02/12/2026)

## Contexto

No piloto de Goiânia, as fontes secundárias divergem sobre o emissor de NFS-e municipal em 2026. A FAQ da prefeitura (março de 2026) foi localizada, mas não lida e confirmada.

## Decisão

- A cobertura procura a regra primeiro no município, depois na UF, depois na regra geral. Uma combinação sem linha no pacote é "pendente de fonte".
- Nenhuma regra local é inferida. NFS-e × regras locais × Goiânia fica "pendente de fonte", com o motivo na tela.
- Para virar "coberto", a fonte precisa estar em `fontes.json` com `verificacao: "lida"`, e o trecho usado precisa ser citado.

## Consequências

- A matriz mostra mais lacunas do que uma ferramenta que "chuta" regras locais. É de propósito.
- Fechar uma lacuna é um processo reproduzível: ler a fonte, registrar, selar um novo pacote e abrir a revisão.
