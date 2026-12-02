# ADR 0002: Sem PostgreSQL no MVP; regras em pacote JSON versionado

- Status: aceita (02/12/2026)

## Contexto

A especificação previa PostgreSQL "se necessário". O MVP precisa guardar regras, fontes, vigências e documentos, mas não precisa guardar operações de usuários. Por privacidade, nada é guardado.

## Decisão

- As regras vivem em `dados/*.json`, validadas por JSON Schema e seladas num `manifesto.json` com sha256 por arquivo.
- As simulações não são gravadas. Quem quiser guardar baixa o recibo (`.json`).
- O pacote é carregado na subida da API. Checksum errado, esquema inválido ou referência quebrada (uma fonte citada que não existe, por exemplo) impedem a API de subir.

## Consequências

- As mudanças de regra passam por revisão de código (diff legível no Git), e cada pacote tem versão e hash.
- Não há banco para operar, migrar ou proteger.
- Não há histórico no servidor nem multiusuário. Se isso virar requisito (contas, trilhas salvas), um banco entra numa fase futura, com novo ADR.
