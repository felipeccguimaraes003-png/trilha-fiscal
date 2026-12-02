# ADR 0004: React + TypeScript construído e servido pela própria API

- Status: aceita (02/12/2026)

## Decisão

- A interface é React 18 com TypeScript e Vite. O build vai para `/app/interface` na imagem da API, e o FastAPI serve os arquivos estáticos com fallback para `index.html`.
- Um único endereço (`http://localhost:8080`) serve a interface e a API: não há CORS a configurar nem segundo servidor para subir.
- A leitura de XML acontece no navegador (`DOMParser` e `FileReader`). O arquivo só vai ao componente oficial local se a pessoa pedir a validação.

## Consequências

- `docker compose up` entrega tudo. Para desenvolver a interface, `npm run dev` com proxy para a API.
- Os testes de interface (Vitest, Testing Library e axe-core) rodam sem a API, com fetch falso alimentado por respostas gravadas da API real.
