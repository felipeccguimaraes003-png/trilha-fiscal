# ADR 0006: Regra local sem fonte oficial lida fica "pendente de fonte"

- Status: aceita (02/12/2026). Atualizada em 03/12/2026: a célula de Goiânia passou a "parcial" (ver abaixo).

## Contexto

No piloto de Goiânia, as fontes secundárias divergem sobre o emissor de NFS-e municipal em 2026. A FAQ da prefeitura (março de 2026) foi localizada, mas não lida e confirmada.

## Decisão

- A cobertura procura a regra primeiro no município, depois na UF, depois na regra geral. Uma combinação sem linha no pacote é "pendente de fonte".
- Nenhuma regra local é inferida. NFS-e × regras locais × Goiânia fica "pendente de fonte", com o motivo na tela.
- Para virar "coberto", a fonte precisa estar em `fontes.json` com `verificacao: "lida"`, e o trecho usado precisa ser citado.

## Consequências

- A matriz mostra mais lacunas do que uma ferramenta que "chuta" regras locais. É de propósito.
- Fechar uma lacuna é um processo reproduzível: ler a fonte, registrar, selar um novo pacote e abrir a revisão.

## Atualização (03/12/2026)

A FAQ oficial da prefeitura sobre NFS-e foi lida (registro `goiania-faq-nfse` em `dados/fontes.json`, verificação "lida"). Ela confirma o leiaute ABRASF 2.04, a emissão em emissor de mercado (sem emissor próprio da prefeitura) e o envio do XML ao SGISS. Ela não diz se nem quando o leiaute municipal recebe o grupo IBS/CBS.

Com isso, NFS-e × regras locais × Goiânia virou **parcial**: o que a FAQ confirma está no motivo, e o que falta também. O grupo XML que a Trilha mostra segue o padrão nacional e é referência, não o XML aceito pelo SGISS. Os outros municípios de Goiás continuam "pendente de fonte", e um teste impede que qualquer célula coberta ou parcial cite fonte que não esteja "lida" ou "executada".
