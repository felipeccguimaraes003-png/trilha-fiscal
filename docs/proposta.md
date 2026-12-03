# Trilha Fiscal: da operação à nota

Proposta de produto e arquitetura. Versão 0.1.0, 02/12/2026.

> Ferramenta **educacional**. Não é oficial, não tem vínculo com a Receita Federal nem com outro órgão, e não garante conformidade fiscal. Cada conclusão mostra a fonte, a vigência e os limites.

**Como ler este documento.** Cada afirmação importante traz uma marca:

| Marca | Significa |
|---|---|
| **[fato]** | Conferido numa fonte lida ou executada (ver `dados/fontes.json`) |
| **[hipótese]** | Suposição de produto, ainda não validada com usuários |
| **[estimativa]** | Número aproximado, com a base explicada |
| **[não verificado]** | Encontrado em busca, sem leitura completa da fonte |

---

## 1. Resumo executivo e hipótese de diferenciação

A Reforma Tributária do consumo troca PIS, Cofins, ICMS e ISS por CBS e IBS. Em 2026 começa o período de teste: CBS a 0,9% e IBS a 0,1% (LC 214, arts. 343 e 346) **[fato]**. Quem cumpre as obrigações acessórias fica dispensado de recolher os novos tributos em 2026, mas eles já aparecem na nota (art. 348) **[fato]**.

A Trilha Fiscal leva uma operação comercial, **uma pergunta por vez**, até o IBS e a CBS que vão na nota:

1. Pergunta só o necessário e **não conclui sem dados**.
2. Aplica o local da operação (art. 11) e sugere o documento fiscal, citando o dispositivo.
3. Calcula com o **componente oficial da Receita Federal** rodando localmente, e confere a resposta com um recálculo independente.
4. Explica em duas visões, negócio e técnica, e entrega um **recibo reproduzível** (versões + hash).
5. Mostra uma **matriz de cobertura** por documento × UF × município, com "pendente de fonte" em vez de regra inventada.

**Hipótese de diferenciação [hipótese].** Os simuladores encontrados na pesquisa (seção 2) se dividem em dois grupos. Uns projetam o impacto a partir do faturamento. Outros calculam por operação, dentro de um ERP. Não encontramos nenhum que junte, num produto aberto, um fluxo guiado com fonte em cada passo, o cálculo pelo componente oficial, a conferência independente e um recibo reproduzível. Isso **não** quer dizer que seja "o primeiro" ou "o único": a pesquisa foi curta (seção 2, limites).

---

## 2. Pesquisa competitiva

Pesquisa feita em 02/12/2026 com buscas na web. **Limite:** as páginas de terceiros foram vistas pelo resultado da busca, não lidas nem testadas. Tudo nesta seção sobre produtos de terceiros é **[não verificado]**.

| Ferramenta | O que diz fazer (segundo a busca) | Fonte |
|---|---|---|
| Calculadora de Tributos da Receita Federal, regime geral | API que calcula CBS, IBS e IS por operação; código aberto (MIT) | [GitHub](https://github.com/ReceitaFederal/calculadora-rtc-regime-regular) **[fato: executada localmente]** |
| Calculadora da Receita Federal, versão online | Mesma calculadora pelo navegador | [piloto-cbs.tributos.gov.br](https://piloto-cbs.tributos.gov.br/servico/calculadora-consumo/) |
| Publicação dos códigos da Receita no GitHub | Três repositórios: regime regular, Simples Nacional e gerador de DANFSe | [Agência Gov, nov/2026](https://agenciagov.ebc.com.br/noticias/202611/receita-federal-publica-primeiro-codigo-fonte-aberto-no-github-e-amplia-transparencia-da-reforma-tributaria-1) |
| Omie, simulador | Simula o impacto de IBS e CBS a partir de dados da empresa | [omie.com.br](https://www.omie.com.br/reforma-tributaria/simulador/) |
| Senior, calculadora e simulador no ERP | Alíquotas padrão ou personalizadas, detalhe por operação e item | [documentação Senior](https://documentacao.senior.com.br/seniorxplatform/manual-do-usuario/erp/inteligencia-tributaria/simulador-reforma.htm) |
| TOTVS, Inteligência Tributária | Preparação do ERP para a reforma | [totvs.com](https://www.totvs.com/carta-da-reforma-tributaria/) |
| Debit, calculadora | Calculadora de IBS e CBS (cita 0,9% e 0,1% em 2026) | [debit.com.br](https://debit.com.br/reforma-tributaria) |
| Contábeis, InfinitePay, Conta Azul | Simuladores de impacto, alguns projetando 2026 a 2033 | [contabeis.com.br](https://www.contabeis.com.br/ferramentas/reforma-tributaria), [infinitepay.io](https://www.infinitepay.io/materiais/calculadora-reforma-tributaria), [contaazul.com](https://contaazul.com/blog/simulador-reforma-tributaria/) |
| rfbcalc (PyPI) | Cliente Python de terceiros que repassa chamadas à calculadora oficial | [pypi.org/project/rfbcalc](https://pypi.org/project/rfbcalc/) |

**Leitura [hipótese]:** a calculadora oficial é o motor de referência, mas entrega números sem um fluxo didático. Os ERPs calculam dentro do próprio sistema, para clientes. Os simuladores de mercado trabalham com faturamento e alíquotas de referência. O espaço da Trilha é **educação e conferência**: explicar o porquê de cada número, mostrar a fonte e deixar claro o que não está coberto.

**Limites desta pesquisa:** sem testes práticos das ferramentas, sem pesquisa em lojas de aplicativos nem no GitHub além do repositório oficial, e sem entrevistas.

---

## 3. Usuários, problemas e fluxo principal

| Pessoa | Problema | O que a Trilha oferece |
|---|---|---|
| Analista fiscal ou de sistemas que adapta um ERP | Entender que campos e valores vão no grupo IBSCBS e por quê | Visão técnica: CST, cClassTrib, memória de cálculo, campos do XML, conferência |
| Dono de pequeno negócio ou gestor | "Quanto vai aparecer na nota e o que muda para mim?" | Visão de negócio: valor em reais, frases curtas, o que mudaria o resultado |
| Estudante ou profissional em transição | Aprender a reforma com casos concretos | Exemplos prontos, fonte e dispositivo em cada passo |
| QA ou desenvolvedor | Ter um oráculo para testar a própria implementação | Recibo com versões e hash, conferência de XML local, API aberta |

Todas as linhas acima são **[hipótese]**: nenhuma pessoa foi entrevistada.

### Fluxo principal

```mermaid
flowchart LR
    A[Escolher exemplo ou começar do zero] --> B{Trilha avalia a operação}
    B -- faltam dados --> C[Mostra UMA pergunta e o motivo]
    C --> B
    B -- impedimento --> D[Explica por que não calcula e cita a fonte]
    B -- pronta --> E[Calcular]
    E --> F[Componente oficial local]
    F --> G[Conferência independente]
    G --> H[Resultado: negócio · técnico · documento · recibo]
    H --> I[Baixar recibo / reproduzir / comparar cenários]
    H --> J[Conferir XML próprio no navegador]
```

**Visão de negócio:** "R$ 4,80 de IBS e CBS sobre R$ 1.200,00", em frases curtas, com a regra de 2026 e o que mudaria o resultado.
**Visão técnica:** códigos (CST, cClassTrib, documento), as etapas com fórmula e fonte, as checagens da conferência e os campos do XML.

Regras do fluxo:
- Sem data, natureza, valor, classificação ou local, não há cálculo: o botão fica bloqueado e o painel diz quantas respostas faltam.
- Os impedimentos (Simples Nacional, data anterior a 2026, CST incompatível, classificação inválida para o documento, alíquota informada em 2026) aparecem como alerta com fonte.
- A partir de 2027 o resultado é rotulado **estimativa**, porque o componente 1.7.3 exige alíquotas informadas (REG-037) **[fato]**.

---

## 4. Escopo do MVP e depois

**No MVP (entregue nesta versão):**
- Regime regular, de 2026 em diante; bens (NCM) e serviços (NBS).
- Local da operação para os incisos I, II, III, IV, V, VI, VII, IX e X do art. 11, com a pessoa escolhendo a situação no caso de serviço.
- Sugestão de documento e conferência da cClassTrib × documento pela tabela oficial.
- Cálculo, conferência, explicação, recibo, reprodução e comparação de cenários.
- Grupo XML gerado e validado no esquema oficial para NF-e e NFC-e.
- Leitura de XML no navegador, com validação opcional no componente local.
- Matriz de cobertura com o piloto de Goiânia.

**Fora do MVP** (está em `dados/escopo.json` e aparece na tela "Fontes e limites"): Simples Nacional, Imposto Seletivo, cálculo dos tributos atuais (PIS, Cofins, ICMS, ISS; os valores destacados entram só para sair da base do IBS e da CBS, calculada pelo componente oficial), créditos, split payment, cashback, regimes específicos, geração da nota inteira, importação em lote (CSV) e MDF-e.

---

## 5. Matriz de cobertura

A matriz é gerada do pacote `2026.12.03-1` pela mesma função que serve a tela "Cobertura". Os status possíveis são: **coberto**, **parcial**, **pendente de fonte** e **fora do escopo**. A busca de regra vai do município para a UF e daí para a regra geral. Uma combinação sem regra no pacote fica "pendente de fonte".

#### Regra geral (todo o país), em 03/12/2026

| Documento | calculo | classificacao | leiaute-xml | trilha | regras-locais |
|---|---|---|---|---|---|
| NF-e | ✅ coberto | ✅ coberto | ✅ coberto | ✅ coberto | – fora do escopo |
| NFC-e | ✅ coberto | ✅ coberto | ✅ coberto | ✅ coberto | – fora do escopo |
| NFS-e | ✅ coberto | ✅ coberto | ◐ parcial | ◐ parcial | ❔ pendente de fonte |
| CT-e | ✅ coberto | ✅ coberto | ◐ parcial | ◐ parcial | ❔ pendente de fonte |
| CT-e OS | ✅ coberto | ✅ coberto | ❔ pendente de fonte | ◐ parcial | ❔ pendente de fonte |
| MDF-e | – fora do escopo | ❔ pendente de fonte | – fora do escopo | ❔ pendente de fonte | ❔ pendente de fonte |
| BP-e | ✅ coberto | ✅ coberto | ◐ parcial | ◐ parcial | ❔ pendente de fonte |
| NF3e | ✅ coberto | ✅ coberto | ◐ parcial | ◐ parcial | ❔ pendente de fonte |
| NFCom | ✅ coberto | ✅ coberto | ❔ pendente de fonte | ◐ parcial | ❔ pendente de fonte |

#### Piloto Goiânia/GO (IBGE 5208707), em 03/12/2026

| Documento | calculo | classificacao | leiaute-xml | trilha | regras-locais |
|---|---|---|---|---|---|
| NF-e | ✅ coberto | ✅ coberto | ✅ coberto | ✅ coberto | – fora do escopo |
| NFC-e | ✅ coberto | ✅ coberto | ✅ coberto | ✅ coberto | – fora do escopo |
| NFS-e | ✅ coberto | ✅ coberto | ◐ parcial | ◐ parcial | ◐ parcial |
| CT-e | ✅ coberto | ✅ coberto | ◐ parcial | ◐ parcial | ❔ pendente de fonte |
| CT-e OS | ✅ coberto | ✅ coberto | ❔ pendente de fonte | ◐ parcial | ❔ pendente de fonte |
| MDF-e | – fora do escopo | ❔ pendente de fonte | – fora do escopo | ❔ pendente de fonte | ❔ pendente de fonte |
| BP-e | ✅ coberto | ✅ coberto | ◐ parcial | ◐ parcial | ❔ pendente de fonte |
| NF3e | ✅ coberto | ✅ coberto | ◐ parcial | ◐ parcial | ❔ pendente de fonte |
| NFCom | ✅ coberto | ✅ coberto | ❔ pendente de fonte | ◐ parcial | ❔ pendente de fonte |

#### O que não está coberto no piloto Goiânia, e por quê

- **NF-e · regras-locais** (fora-escopo, regra geral): ICMS, ICMS-ST e benefícios estaduais não entram no MVP.
- **NFC-e · regras-locais** (fora-escopo, regra geral): Regras estaduais da NFC-e não entram no MVP.
- **NFS-e · leiaute-xml** (parcial, regra geral): O componente oficial 1.7.3 valida o XML da NFS-e, mas não gera o grupo.
- **NFS-e · trilha** (parcial, regra geral): Para serviço, a pessoa escolhe qual inciso do art. 11 descreve a situação; a Trilha não deduz sozinha.
- **NFS-e · regras-locais** (parcial, regra municipio): Piloto Goiânia. Confirmado na FAQ oficial: a NFS-e segue o leiaute ABRASF 2.04, é emitida em emissor de mercado (a prefeitura não tem emissor próprio) e o XML vai para o SGISS. Falta: a FAQ não diz se nem quando o leiaute municipal recebe o grupo IBS/CBS. O grupo que a Trilha mostra segue o padrão nacional e serve de referência, não como o XML aceito pelo SGISS.
- **CT-e · leiaute-xml** (parcial, regra geral): O componente oficial gera e valida o grupo; a Trilha ainda não mostra esse XML.
- **CT-e · trilha** (parcial, regra geral): A Trilha sugere o documento e aplica o art. 11, VII; campos próprios do CT-e ficam para depois.
- **CT-e · regras-locais** (pendente-fonte, regra nenhuma): Nenhuma fonte oficial confirmada no pacote para esta combinação.
- **CT-e OS · leiaute-xml** (pendente-fonte, regra geral): O componente oficial 1.7.3 não gera nem valida o grupo do CT-e OS.
- **CT-e OS · trilha** (parcial, regra geral): A Trilha sugere o documento e aplica o art. 11, VI; campos próprios ficam para depois.
- **CT-e OS · regras-locais** (pendente-fonte, regra nenhuma): Nenhuma fonte oficial confirmada no pacote para esta combinação.
- **MDF-e · calculo** (fora-escopo, regra geral): O MDF-e não está na lista de documentos do componente oficial 1.7.3. A Trilha não conclui nada sobre IBS/CBS nele.
- **MDF-e · classificacao** (pendente-fonte, regra nenhuma): Nenhuma fonte oficial confirmada no pacote para esta combinação.
- **MDF-e · leiaute-xml** (fora-escopo, regra geral): Sem grupo de tributação no componente oficial 1.7.3; consulte o portal do MDF-e.
- **MDF-e · trilha** (pendente-fonte, regra nenhuma): Nenhuma fonte oficial confirmada no pacote para esta combinação.
- **MDF-e · regras-locais** (pendente-fonte, regra nenhuma): Nenhuma fonte oficial confirmada no pacote para esta combinação.
- **BP-e · leiaute-xml** (parcial, regra geral): O componente oficial gera e valida o grupo; a Trilha ainda não mostra esse XML.
- **BP-e · trilha** (parcial, regra geral): A Trilha sugere o documento e aplica o art. 11, VI.
- **BP-e · regras-locais** (pendente-fonte, regra nenhuma): Nenhuma fonte oficial confirmada no pacote para esta combinação.
- **NF3e · leiaute-xml** (parcial, regra geral): O componente oficial gera e valida o grupo; a Trilha ainda não mostra esse XML.
- **NF3e · trilha** (parcial, regra geral): A Trilha sugere o documento, mas o local da operação de energia não está modelado no MVP.
- **NF3e · regras-locais** (pendente-fonte, regra nenhuma): Nenhuma fonte oficial confirmada no pacote para esta combinação.
- **NFCom · leiaute-xml** (pendente-fonte, regra geral): O componente oficial 1.7.3 não gera nem valida o grupo da NFCom.
- **NFCom · trilha** (parcial, regra geral): A Trilha sugere o documento e aplica o art. 11, IX quando a pessoa confirma que é serviço por meio físico.
- **NFCom · regras-locais** (pendente-fonte, regra nenhuma): Nenhuma fonte oficial confirmada no pacote para esta combinação.

A NFS-e de Goiânia passou de "pendente de fonte" a **parcial** em 03/12/2026, depois da leitura da FAQ oficial da prefeitura: o que ela confirma e o que ela não diz estão no motivo acima. Os outros municípios de Goiás continuam "pendente de fonte". Ver [ADR 0006](adr/0006-goiania-pendente-de-fonte.md).

---

## 6. Arquitetura

```mermaid
flowchart TB
    subgraph Navegador
        UI[React + TypeScript<br/>fluxo guiado, resultado, cobertura]
        XML[Leitor de XML local<br/>DOMParser]
    end
    subgraph "Container api (Python 3.13)"
        WEB[FastAPI<br/>web/app.py]
        subgraph "Núcleo puro (sem I/O)"
            TR[trilha.py<br/>perguntas, impedimentos, art. 11]
            CF[conferencia.py<br/>recálculo independente]
            EX[explicacao.py<br/>negócio e técnico]
            SI[simulacao.py<br/>recibo + hash]
            PC[pacote.py<br/>regras versionadas]
        end
        AD[adaptadores/oficial.py<br/>httpx]
    end
    subgraph "Container calculadora-oficial (Java 25)"
        RFB[Calculadora de Tributos RFB 1.7.3<br/>perfil offline, base V0074]
    end
    DADOS[(dados/*.json<br/>manifesto sha256)]
    UI -->|/api| WEB
    XML -. só se a pessoa pedir .-> WEB
    WEB --> TR & SI
    SI --> CF & EX
    TR --> PC
    PC --> DADOS
    SI -->|PortaCalculadora| AD
    AD -->|HTTP local| RFB
```

Decisões registradas em `docs/adr/`:

| ADR | Decisão |
|---|---|
| [0001](adr/0001-componente-oficial-como-motor.md) | O componente oficial é o motor; a Trilha confere e explica |
| [0002](adr/0002-sem-banco-de-dados-no-mvp.md) | Sem PostgreSQL no MVP; regras em JSON versionado |
| [0003](adr/0003-hash-canonico.md) | Hash sobre JSON canônico |
| [0004](adr/0004-interface-servida-pela-api.md) | Interface construída e servida pela API |
| [0005](adr/0005-visual-sobrio.md) | Sem identidade de órgão público (a parte visual foi substituída pela 0007) |
| [0006](adr/0006-goiania-pendente-de-fonte.md) | Regra local sem fonte lida fica "pendente de fonte" (Goiânia virou parcial em 03/12) |
| [0007](adr/0007-identidade-neo-brutalista.md) | Identidade neo-brutalista sobre preto |

---

## 7. Modelo de dados

O pacote é imutável depois de selado. Para mudar uma regra, gera-se um novo pacote com nova versão.

| Arquivo | Conteúdo | Chave |
|---|---|---|
| `fontes.json` | Título, órgão, URL, data da consulta, `verificacao` (lida, executada ou localizada), observação | `id` |
| `documentos.json` | NF-e, NFC-e, NFS-e, CT-e, CT-e OS, MDF-e, BP-e, NF3e e NFCom: modelo, código no componente oficial, sigla da tabela cClassTrib | `id` |
| `regras.json` | Marcos de vigência (início, fim, dispositivo), base de cálculo, regras de local da operação (art. 11), regras de sugestão de documento | `id` |
| `cobertura.json` | Legenda, aspectos e linhas (documento × aspecto × UF × município → status, motivo, fontes) | composta |
| `escopo.json` | O que fica fora do MVP, com motivo, fase e fontes | `id` |
| `esquemas/*.schema.json` | JSON Schema de cada arquivo | |
| `manifesto.json` | Versão, data de geração, sha256 canônico de cada arquivo e o sha256 do pacote | |

**Integridade:** checksum por arquivo, validação de esquema e integridade referencial (cada fonte e documento citado tem de existir). Qualquer falha impede a API de subir.

**Recibo de simulação** (não é guardado no servidor):

```text
status, criado_em
entrada                 operação descrita (JSON canônico)
avaliacao               perguntas, impedimentos, local, documento, marcos, hipóteses
requisicao_oficial      exatamente o que foi enviado ao componente
resposta_oficial        exatamente o que ele devolveu
resultado               tributos por esfera, total, erros
conferencia             checagens {id, esperado, obtido, ok}
explicacao              negócio, técnico, sensibilidade
versoes                 calculadora {versaoApp, versaoDb, imagem}, pacote {versao, sha256}, trilha
hipoteses, limites, aviso_legal
hash                    sha256(entrada + versoes + resposta_oficial)
```

**Reprodutibilidade:** `POST /api/simulacoes/reproduzir` refaz o cálculo com a entrada do recibo e diz se as versões e o resultado são os mesmos. Quando as versões diferem, a resposta diz qual imagem e qual pacote subir para reproduzir exatamente.

---

## 8. Requisitos funcionais e critérios de aceite

Cada critério aponta para o teste que o verifica.

| # | Requisito | Critério de aceite | Teste |
|---|---|---|---|
| RF01 | Fluxo guiado | Com dados faltando, a trilha devolve perguntas com motivo, e o cálculo fica bloqueado | `test_trilha.py`, `Simular.test.tsx` |
| RF02 | Nunca concluir sem dados | Sem data não se afirma cobertura; antes de 2026 o cálculo é barrado | `test_trilha.py` |
| RF03 | Local da operação | Cada regra do art. 11 modelada devolve o papel (origem, destino ou prestação) e o dispositivo | `test_trilha.py` |
| RF04 | Classificação × documento | cClassTrib inválida para o documento vira impedimento, com a lista oficial de documentos válidos | `test_trilha.py` |
| RF05 | CST × cClassTrib | O CST é o prefixo de 3 dígitos da cClassTrib, provado contra a tabela oficial inteira | `test_trilha.py` |
| RF06 | Cálculo oficial | 2026: alíquotas do componente; 2027+: alíquotas informadas e rótulo de estimativa | `test_simulacao.py`, `test_oficial_ao_vivo.py` |
| RF07 | Conferência independente | Alíquota efetiva com 4 casas e valores com 2 casas, arredondando para o par (HALF_EVEN), item a item e no total | `test_conferencia.py`, `test_propriedades_conferencia.py` |
| RF08 | Explicação | Manchete, frases, sensibilidade e etapas com fonte | `test_simulacao.py`, `Simular.test.tsx` |
| RF09 | Recibo reproduzível | Mesma entrada e mesmas versões dão o mesmo hash; versão diferente gera aviso | `test_simulacao.py`, `test_api.py` |
| RF10 | Cobertura | Município > UF > geral; sem regra, "pendente de fonte" | `test_pacote.py`, `Cobertura.test.tsx` |
| RF11 | Integridade do pacote | Checksum, esquema ou referência inválida impedem o carregamento | `test_pacote.py` |
| RF12 | XML local | O XML é lido no navegador sem chamada de rede e conferido campo a campo | `xml.test.ts`, `Simular.test.tsx` |
| RF13 | Grupo XML oficial | O grupo da NF-e e da NFC-e gerado pelo componente passa no esquema oficial | `test_oficial_ao_vivo.py` |
| RF14 | Comparação | A diferença B − A aparece por tributo e no total | `Comparar.test.tsx`, `test_simulacao.py` |
| RF15 | Erros claros | Componente fora do ar → 503 com instrução; entrada recusada → 502 com os erros oficiais | `test_api.py` |
| RF16 | Acessibilidade | Sem violações do axe (WCAG 2.2 AA, com contraste) em Chromium, Firefox, WebKit e celular; abas navegáveis por teclado; tabelas largas roláveis pelo teclado; status com texto além da cor | `App.test.tsx`, `Simular.test.tsx`, `e2e/testes/acessibilidade.spec.ts` |
| RF17 | Tributos atuais fora da base | Para NF-e, NFC-e e NFS-e, a Trilha pergunta ICMS (ou ISS), PIS e Cofins destacados e pede a base ao componente oficial (base de cálculo unificada); soma maior ou igual ao valor barra o cálculo; a nota pública de homologação (R$ 22,90 com R$ 4,12 de ICMS) dá vBC 18,78 e vCBS 0,17, como na nota | `test_trilha.py`, `test_simulacao.py`, `test_oficial_ao_vivo.py`, `e2e/testes/jornada.spec.ts` |
| RF18 | Totais do XML | O leitor confere o grupo IBSCBSTot com a soma dos itens, em centavos, e avisa a divergência | `xml.test.ts`, `Simular.test.tsx`, `e2e/testes/jornada.spec.ts` |

---

## 9. Estratégia de testes

Os números estão em `relatorios/testes.md`, só com o que foi executado.

| Camada | Ferramenta | O que garante |
|---|---|---|
| Unidade (núcleo) | pytest | Regras da trilha, conferência, explicação, pacote e simulação, com 100% de linhas e ramos no núcleo **sem `pragma: no cover`** |
| Propriedade | Hypothesis | A conferência aceita qualquer resposta coerente e rejeita valores adulterados |
| Contrato | respx + OpenAPI oficial | As requisições da Trilha validam contra o esquema `OperacaoInput` do componente; respostas gravadas da versão 1.7.3 |
| Integração ao vivo | pytest `-m oficial` + compose | Regressão dos contratos gravados, teste diferencial (Hypothesis contra o componente real) e grupo XML válido no esquema |
| Mutação | mutmut 3 | Mede se os testes percebem mudanças no núcleo; os sobreviventes são listados e explicados |
| Interface | Vitest + Testing Library + axe-core | Fluxo guiado, validação, resultado em abas, leitura de XML local, cobertura, comparação e acessibilidade |

**TDD.** O histórico do Git mostra pares `test(...) [vermelho]` → `feat(...) [verde]` para o pacote, a trilha, a simulação, a API e o leitor de XML. Quando o teste não chegou a falhar antes da implementação, a mensagem do commit diz isso, e os testes de interface constam como escritos junto com os componentes.

**Os 100% são uma consequência, não a meta.** Não há teste só para cobrir linha. Ramos difíceis foram cobertos com comportamento real (por exemplo: sem data, nenhuma afirmação de cobertura).

**Achado documentado.** Na versão 1.7.3, a lista `errors` do HTTP 422 vem em ordem diferente a cada chamada. A regressão compara após ordenar por (pointer, code).

**XML.** A validação usa o esquema oficial embarcado no componente, só para o grupo IBSCBS (NF-e e NFC-e). A nota inteira está fora do escopo.

---

## 10. Riscos

| Tipo | Risco | Mitigação |
|---|---|---|
| Jurídico | Alguém usar a simulação como orientação fiscal | Aviso em todas as telas e no recibo; linguagem "simulação"; fontes e limites visíveis |
| Jurídico | Parecer serviço oficial | Sem marca de órgão ([ADR 0005](adr/0005-visual-sobrio.md)); "não oficial" no topo da proposta e no rodapé |
| Técnico | O componente oficial muda de versão e de comportamento | Versão fixada por tag e commit; regressão dos contratos quebra e mostra a diferença |
| Técnico | Imagem grande e JVM lenta para subir | Healthcheck e `depends_on: service_healthy`; mensagem clara quando estiver fora do ar |
| Dados | Regra local inventada ou desatualizada | "Pendente de fonte" por padrão; fonte com data de consulta e tipo de verificação |
| Dados | Dados reais de cliente no repositório | Exemplos inventados; API sem persistência; XML lido no navegador; aviso na tela |
| Atualização | Leis complementares e notas técnicas mudam | Pacote versionado com data; roteiro de revisão (seção 11); recibo guarda a versão usada |
| Atualização | Alíquotas a partir de 2027 ainda não publicadas no componente | Resultado rotulado "estimativa", com as alíquotas digitadas pela pessoa |

---

## 11. Roteiro incremental

| Fase | Entrega | Critério para concluir |
|---|---|---|
| 0 (feita) | MVP desta versão | `docker compose up` e as suítes verdes |
| 1 | Goiânia: confirmar em fonte oficial se e quando o leiaute ABRASF do SGISS recebe o grupo IBS/CBS (a FAQ lida em 03/12 não diz); mostrar o grupo XML de CT-e, BP-e e NF3e | A NFS-e de Goiânia passa de "parcial" a "coberto" com fonte lida; testes ao vivo para os novos tipos |
| 2 | Importação de CSV no navegador (várias operações) e relatório de conferência em lote | Nada sai do navegador; teste com arquivo sintético |
| 3 | Simples Nacional pelo componente oficial próprio | Contratos gravados e regressão, como no regime geral |
| 4 | Alerta de nova versão do componente ou da base; rotina para regravar os contratos | Diferença entre versões revisada antes de atualizar |
| 5 | Mais municípios piloto, com a mesma regra de fonte lida | Cada município com fonte registrada |

---

## 12. Posicionamento: currículo, README, GitHub e entrevista

**O que o projeto demonstra** (sem métricas inventadas):
- Regra de negócio real e complexa, transformada em código testável com fonte rastreável.
- TDD com histórico verificável, 100% de linhas e ramos no núcleo sem exclusões, testes de propriedade, de contrato e de mutação.
- Integração com um componente oficial de terceiros: contrato gravado, regressão por versão e teste diferencial.
- Produto: escopo explícito, matriz de cobertura honesta, privacidade por padrão e acessibilidade testada.

**Bullet de currículo (condicional).** Use só depois de publicar o repositório e ver o CI verde:

> Construí a Trilha Fiscal, ferramenta educacional de IBS/CBS (React + TypeScript, FastAPI) que usa a calculadora oficial da Receita Federal como motor, com TDD, 100% de cobertura de linhas e ramos no núcleo, testes de propriedade, contrato e mutação, e recibo de simulação reproduzível por versão e hash.

Se o CI não estiver publicado, troque "com" por "desenvolvida com" e não cite números.

**README e GitHub:** README com GIF do fluxo, "como rodar em 1 comando", matriz de cobertura, link para esta proposta e para os ADRs, e o badge do CI só depois de existir. Tópicos sugeridos: `reforma-tributaria`, `ibs`, `cbs`, `tdd`, `fastapi`, `react`, `mutation-testing`.

**Roteiro de entrevista (3 minutos):**
1. O problema: a reforma muda a nota a partir de 2026, e ninguém explica o porquê do número.
2. A decisão mais importante: usar o componente oficial em vez de reimplementar o cálculo, e conferir a resposta dele de forma independente ([ADR 0001](adr/0001-componente-oficial-como-motor.md)).
3. A prova: os testes ao vivo pegaram a ordem não determinística dos erros 422 do componente.
4. A honestidade de produto: Goiânia ficou "pendente de fonte" até a fonte ser lida; lida a FAQ, virou "parcial", com o que falta escrito.
5. O próximo passo: a fase 1 do roteiro.

**Cuidados:** não se apresentar como advogado, contador ou especialista certificado; falar em "simulação educacional". Sem dados pessoais, de clientes ou confidenciais no repositório.
