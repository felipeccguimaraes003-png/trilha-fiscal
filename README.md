# Trilha Fiscal: da operação à nota

Simulação **explicada** de IBS e CBS (Reforma Tributária do consumo). A Trilha leva uma operação, uma pergunta por vez, até os valores que vão na nota. Ela calcula com o **componente oficial da Receita Federal** rodando na sua máquina e mostra a fonte, a vigência e os limites de cada conclusão.

> Ferramenta **educacional e não oficial**. Não tem vínculo com a Receita Federal, o Comitê Gestor do IBS, estados ou municípios, e não garante conformidade fiscal.

## Rodar

Pré-requisito: Docker com Compose.

```bash
docker compose up --build
```

Abra **http://localhost:8080**. A primeira subida compila a calculadora oficial (Java) e leva alguns minutos; as seguintes usam o cache.

Para testar:

1. **Simular** → escolha um exemplo (notebook, mensalidade escolar, venda no balcão, 2027) ou "Começar do zero".
2. Responda às perguntas; o painel à direita mostra o local da operação, o documento sugerido, a cobertura e as regras vigentes.
3. **Calcular** → veja as abas Negócio, Técnico (com a conferência independente), Documento (grupo XML validado no esquema oficial, conferência de um XML seu) e Recibo.
4. **Comparar cenários**, **Cobertura** (botão "Piloto: Goiânia/GO") e **Fontes e limites**.

Para parar: `docker compose down`.

## O que tem dentro

```text
api/          FastAPI + núcleo puro em Python (trilha, conferência, explicação, simulação, pacote)
web/          React + TypeScript (Vite), servido pela própria API
dados/        pacote de regras versionado: fontes, documentos, regras, cobertura, escopo, esquemas, manifesto sha256
infra/        Dockerfile da calculadora oficial (versão fixada: 1.7.3, commit 3542414, base V0074)
docs/         proposta do produto (docs/proposta.md) e decisões de arquitetura (docs/adr/)
relatorios/   relatório de testes e de mutação
tools/        gravar contratos oficiais, selar pacote, mutação
```

## Testes

```bash
# Python (núcleo, API, contratos): 100% de linhas e ramos
python -m venv .venv && .venv/Scripts/pip install -e "api[teste]"      # Linux/macOS: .venv/bin/pip
cd api && python -m pytest --cov=trilha_fiscal --cov-branch

# Contra a calculadora oficial de verdade (com o compose no ar)
python -m pytest -m oficial

# Interface (Node 22)
cd web && npm ci && npm run test:cobertura && npm run build

# Mutação do núcleo (Linux, via Docker)
docker run --rm -v "$PWD:/repo" python:3.13-slim sh /repo/tools/mutacao.sh
```

Resultados executados e limites: [relatorios/testes.md](relatorios/testes.md).

## Como as decisões foram tomadas

- [Proposta completa](docs/proposta.md): pesquisa competitiva, usuários, escopo, matriz de cobertura, arquitetura, modelo de dados, requisitos com critérios de aceite, estratégia de testes, riscos e roteiro.
- [ADRs](docs/adr/): componente oficial como motor, sem banco no MVP, hash canônico, interface servida pela API, visual sóbrio, "pendente de fonte".

## Privacidade

A API não guarda operações, recibos nem arquivos. O XML que você abre é lido no navegador e só vai ao componente local se você pedir a validação. Os exemplos usam dados inventados.

## Licença

MIT. A calculadora oficial da Receita Federal também é MIT ([repositório](https://github.com/ReceitaFederal/calculadora-rtc-regime-regular)) e é baixada no build, não redistribuída aqui.
