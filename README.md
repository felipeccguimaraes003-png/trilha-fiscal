# Trilha Fiscal: da operação à nota

[![CI](https://github.com/felipeccguimaraes003-png/trilha-fiscal/actions/workflows/ci.yml/badge.svg)](https://github.com/felipeccguimaraes003-png/trilha-fiscal/actions/workflows/ci.yml)

**Responda algumas perguntas sobre uma venda ou um serviço e veja, explicado passo a passo, quanto de IBS e CBS vai na nota fiscal, por quê, e de onde veio cada regra.**

O cálculo é feito pela **calculadora oficial da Receita Federal**, que roda dentro do seu computador. Nada do que você digita sai da sua máquina.

**Quer só dar uma olhada antes de instalar?** Veja a vitrine: **https://felipeccguimaraes003-png.github.io/trilha-fiscal/** (uma página com as telas e o passo a passo; a simulação em si roda no seu computador).

> [!IMPORTANT]
> Ferramenta **educacional e não oficial**. Não tem vínculo com a Receita Federal, o Comitê Gestor do IBS, estados ou municípios, e não garante conformidade fiscal. Use para aprender e conferir, não como parecer.

<p>
  <img src="docs/telas/inicio-desktop.png" alt="Tela inicial: fundo preto, título grande 'Da operação à nota.' e ilustração em losango amarelo com serra verde e ondas azuis" width="64%">
  <img src="docs/telas/resultado-celular.png" alt="Resultado no celular: R$ 0,19 de IBS e CBS sobre R$ 18,78, em amarelo sobre preto" width="30%">
</p>

---

## Comece aqui

Escolha o caminho que combina com você:

| Você quer… | Vá para |
|---|---|
| Entender o que a Trilha faz, sem instalar nada | [1. O que é](#1-o-que-é) e [2. Como funciona por dentro](#2-como-funciona-por-dentro) |
| Instalar e usar no seu computador | [3. Instalar e rodar, passo a passo](#3-instalar-e-rodar-passo-a-passo) |
| Fazer a primeira simulação depois de instalar | [4. Sua primeira simulação](#4-sua-primeira-simulação-5-minutos) |
| Saber o que cada tela faz | [5. As telas, uma por uma](#5-as-telas-uma-por-uma) |
| Resolver um erro | [7. Deu problema?](#7-deu-problema) |
| Entender os termos (NCM, cClassTrib…) | [8. Glossário](#8-glossário) |
| Rodar os testes ou mexer no código | [9. Para quem desenvolve](#9-para-quem-desenvolve) |

**Já tem o Docker instalado e aberto?** Então são três comandos:

```bash
git clone https://github.com/felipeccguimaraes003-png/trilha-fiscal.git
cd trilha-fiscal
docker compose up --build
```

Espere aparecer `Uvicorn running on http://0.0.0.0:8080` e abra **http://localhost:8080** no navegador. A primeira vez demora (veja o [passo 3.4](#34-ligar-a-trilha)).

---

## 1. O que é

### O problema

A Reforma Tributária do consumo (Lei Complementar 214/2025) cria dois tributos novos:

- **CBS**, a Contribuição sobre Bens e Serviços, federal;
- **IBS**, o Imposto sobre Bens e Serviços, de estados e municípios.

A partir de 2026 eles começam a aparecer nas notas fiscais. Para saber o valor, você precisa responder várias perguntas antes de qualquer conta: onde a operação acontece, que documento fiscal usar, qual a classificação do produto, quais tributos antigos saem da base. A lei e os manuais técnicos têm centenas de páginas, e as calculadoras costumam devolver só um número, sem dizer de onde ele veio.

### O que a Trilha faz

1. **Pergunta uma coisa de cada vez**, só o que for necessário, e diz por que está perguntando (com o artigo da lei).
2. **Não chuta.** Enquanto falta uma resposta, não há cálculo. Se a regra de um município ainda não foi publicada, a Trilha diz isso em vez de inventar.
3. **Calcula com a calculadora oficial da Receita Federal** (versão 1.7.3, base V0074), rodando no seu computador.
4. **Confere a conta por fora**: refaz o cálculo de forma independente e mostra se bate.
5. **Explica o resultado de dois jeitos**: em reais e frases simples (visão de negócio) e em códigos, memória de cálculo e campos do XML (visão técnica).
6. **Mostra o trecho do XML** que vai na nota e valida esse trecho no esquema oficial.
7. **Gera um recibo** com todas as versões usadas, para você reproduzir o mesmo cálculo depois.

### Para quem é

- Quem trabalha com faturamento, fiscal ou ERP e quer entender a reforma na prática.
- Quem desenvolve ou testa sistemas emissores de nota e precisa de um exemplo explicado.
- Estudantes de contabilidade e de tecnologia.

### O que ela **não** faz

- Não trata Simples Nacional, Imposto Seletivo, créditos, split payment nem regimes específicos.
- Não emite nota fiscal e não se conecta à SEFAZ nem a nenhum sistema do governo.
- Não guarda nada: quando você fecha a página, o que digitou some (a não ser que baixe o recibo).

A lista completa de limites está na tela **Fontes e limites** e em [docs/proposta.md](docs/proposta.md).

---

## 2. Como funciona por dentro

Tudo roda no seu computador, em duas "caixas" do Docker (contêineres):

```mermaid
flowchart LR
    V["Você, no navegador<br/>http://localhost:8080"] --> T["Trilha Fiscal<br/>(perguntas, regras, explicação)<br/>porta 8080"]
    T --> C["Calculadora oficial da Receita Federal<br/>(cálculo do IBS e da CBS)<br/>porta 8089"]
    C --> T
    T --> V
```

O caminho de uma simulação:

1. **Você responde** às perguntas no navegador.
2. **A Trilha** (o programa deste repositório) decide qual é a próxima pergunta, o local da operação, o documento fiscal e quais regras valem na data. Essas regras ficam na pasta [`dados/`](dados/), cada uma com a fonte oficial e a vigência.
3. Quando não falta nada, **a Trilha envia a operação para a calculadora oficial**, que devolve a base de cálculo, as alíquotas e os valores de IBS e CBS.
4. **A Trilha refaz a conta sozinha** para conferir, monta a explicação e o trecho do XML, e mostra tudo na tela.

A calculadora oficial é um programa público da Receita Federal ([repositório](https://github.com/ReceitaFederal/calculadora-rtc-regime-regular), licença MIT). O Docker baixa o código dela na versão exata 1.7.3 e compila na sua máquina. Ela roda **sem internet** depois de pronta: não consulta nenhum servidor do governo.

---

## 3. Instalar e rodar, passo a passo

### 3.1 O que você precisa

| Item | Detalhe |
|---|---|
| Sistema | Windows 10 ou 11 (64 bits), macOS (Intel ou Apple Silicon) ou Linux |
| Memória | 8 GB de RAM recomendados (a calculadora oficial é Java e usa perto de 1 GB) |
| Espaço em disco | cerca de 4 GB livres para as imagens do Docker |
| Internet | só na primeira vez, para baixar as imagens e o código da calculadora oficial |
| Programa | **Docker Desktop** (Windows e macOS) ou **Docker Engine com Compose** (Linux) |

Você **não** precisa instalar Java, Python nem Node.js. O Docker cuida de tudo.

### 3.2 Instalar o Docker

<details>
<summary><strong>Windows</strong> (clique para abrir)</summary>

1. Baixe o **Docker Desktop** no site oficial: https://docs.docker.com/desktop/setup/install/windows-install/
2. Execute o instalador. Quando ele perguntar, deixe marcada a opção **Use WSL 2 instead of Hyper-V** (recomendada).
3. Reinicie o computador se o instalador pedir.
4. Abra o **Docker Desktop** pelo menu Iniciar. Na primeira vez ele pede para aceitar os termos de uso; aceite se concordar.
5. Espere o ícone da baleia, ao lado do relógio, parar de se mexer. No canto inferior esquerdo do Docker Desktop deve aparecer **Engine running**.
6. Se aparecer um aviso sobre **WSL** desatualizado, abra o PowerShell e rode `wsl --update`. Depois feche e abra o Docker Desktop de novo.

</details>

<details>
<summary><strong>macOS</strong> (clique para abrir)</summary>

1. Baixe o **Docker Desktop** no site oficial, escolhendo o seu tipo de Mac (chip Apple ou Intel; para saber, abra o menu da maçã → Sobre Este Mac): https://docs.docker.com/desktop/setup/install/mac-install/
2. Abra o arquivo `.dmg` e arraste a baleia para a pasta **Aplicativos**.
3. Abra o **Docker** em Aplicativos e aceite os termos se concordar.
4. Espere aparecer **Engine running** no canto inferior esquerdo da janela do Docker.

</details>

<details>
<summary><strong>Linux</strong> (clique para abrir)</summary>

1. Instale o Docker Engine e o plugin Compose seguindo o guia da sua distribuição: https://docs.docker.com/engine/install/
2. Para não precisar de `sudo` em todo comando, siga também: https://docs.docker.com/engine/install/linux-postinstall/
3. Saia da sessão e entre de novo para o grupo `docker` valer.

</details>

**Confira se deu certo.** Abra um terminal (veja o [passo 3.3](#33-baixar-a-trilha-fiscal) se não souber como) e rode os dois comandos abaixo, um de cada vez:

```bash
docker --version
```

```bash
docker compose version
```

Os dois devem responder com um número de versão (por exemplo `Docker Compose version v2.x`). Se aparecer "comando não encontrado" ou "not recognized", o Docker não foi instalado ou o terminal foi aberto antes da instalação: feche o terminal e abra de novo.

### 3.3 Baixar a Trilha Fiscal

Escolha **um** dos dois jeitos.

**Jeito A: sem Git (mais simples)**

1. No topo desta página do GitHub, clique no botão verde **Code** e depois em **Download ZIP**.
2. Extraia o arquivo `trilha-fiscal-main.zip` onde preferir (por exemplo, em Documentos).
3. Você terá uma pasta `trilha-fiscal-main`. É ela que você vai abrir no terminal.

**Jeito B: com Git**

```bash
git clone https://github.com/felipeccguimaraes003-png/trilha-fiscal.git
```

Isso cria a pasta `trilha-fiscal` no lugar onde o terminal estava.

**Abrir o terminal dentro da pasta**

- **Windows:** abra a pasta no Explorador de Arquivos, clique com o botão direito num espaço vazio e escolha **Abrir no Terminal**. (No Windows 10, digite `powershell` na barra de endereço da pasta e aperte Enter.)
- **macOS:** abra o app **Terminal**, digite `cd ` (com um espaço no final), arraste a pasta para dentro da janela e aperte Enter.
- **Linux:** clique com o botão direito dentro da pasta e escolha **Abrir no terminal**, ou use `cd caminho/da/pasta`.

Para confirmar que está no lugar certo, rode `ls` (ou `dir` no Windows). A lista deve mostrar `docker-compose.yml`, `README.md`, `api`, `web` e `dados`.

### 3.4 Ligar a Trilha

Com o Docker aberto (Engine running) e o terminal dentro da pasta, rode:

```bash
docker compose up --build
```

O que vai acontecer:

1. **Na primeira vez**, o Docker baixa as imagens base, baixa o código da calculadora oficial da Receita Federal e compila tudo. São cerca de 400 MB de imagens base, mais as bibliotecas Java, Python e JavaScript. Como referência: num servidor do GitHub Actions, sem nada em cache, baixar, compilar e ligar tudo levou **87 segundos**. No seu computador o tempo depende principalmente da internet; conte com alguns minutos e não se assuste se passar de dez. O terminal vai mostrar muitas linhas passando; é normal.
2. Depois a calculadora oficial liga e carrega a base de dados dela (na máquina de teste, 27 segundos até tudo ficar pronto).
3. Por fim a Trilha liga. Está pronto quando aparecer uma linha como esta:

   ```text
   api-1  | INFO:     Uvicorn running on http://0.0.0.0:8080 (Press CTRL+C to quit)
   ```

**Deixe esse terminal aberto.** Ele é o "motor" da Trilha: se você fechar a janela, a Trilha para.

Nas próximas vezes, o mesmo comando liga tudo em segundos, porque o Docker guarda o que já foi compilado.

> [!TIP]
> Prefere não ocupar o terminal? Use `docker compose up --build -d` (o `-d` liga em segundo plano). Para ver as mensagens depois: `docker compose logs -f` (Ctrl+C sai da visualização sem desligar nada).

### 3.5 Abrir no navegador

Abra **http://localhost:8080** em qualquer navegador (Chrome, Edge, Firefox ou Safari).

No canto superior direito deve aparecer, com uma bolinha piscando:

> **Calculadora oficial 1.7.3 · base V0074 no ar**

Pronto. Siga para a [primeira simulação](#4-sua-primeira-simulação-5-minutos).

Se aparecer **"Verificando a calculadora…"** por mais de alguns segundos, ou **"fora do ar"**, veja [Deu problema?](#7-deu-problema).

### 3.6 Desligar, religar, atualizar e remover

| Para… | Faça |
|---|---|
| **Desligar** | No terminal onde a Trilha está rodando, aperte **Ctrl+C** e espere. Depois rode `docker compose down` para liberar as portas. |
| **Religar** outro dia | Abra o Docker Desktop, abra o terminal na pasta e rode `docker compose up` (sem `--build` também funciona). |
| **Atualizar** para uma versão nova | Com Git: `git pull` e depois `docker compose up --build`. Sem Git: baixe o ZIP de novo e repita o passo 3.4 na pasta nova. |
| **Remover tudo** | Na pasta, rode `docker compose down --rmi all` (apaga as imagens da Trilha). Depois apague a pasta. Para liberar também o cache de compilação: `docker builder prune`. |

O Docker Desktop **não** precisa ficar aberto quando você não estiver usando a Trilha.

---

## 4. Sua primeira simulação (5 minutos)

Vamos usar um exemplo pronto, baseado nos números de uma NF-e de homologação divulgada publicamente (emitente e destinatário fictícios): uma venda de R$ 22,90 com R$ 4,12 de ICMS destacado.

1. Na tela **Simular**, desça até **Comece por um exemplo**.
2. Clique no cartão **Nota autorizada em homologação**. A Trilha preenche todas as respostas. Elas aparecem no cartão verde **Suas respostas**, e cada uma tem um botão **alterar**.
3. Olhe o painel ao lado (ou abaixo, no celular). Ele mostra:
   - **Local da operação:** onde o IBS é devido e por quê, com o artigo da lei;
   - **Documento fiscal:** o sugerido pela Trilha (aqui, NF-e), que você pode trocar na lista;
   - **Cobertura:** o quanto a Trilha conhece das regras desse documento e desse lugar;
   - **Regras vigentes** na data escolhida.
4. Clique em **Calcular com o componente oficial**.
5. O resultado abre com o número grande: **R$ 0,19 de IBS e CBS sobre R$ 18,78**.
   - Por que a base é R$ 18,78 e não R$ 22,90? Porque na transição o ICMS destacado (R$ 4,12) sai da base: 22,90 − 4,12 = 18,78.
   - Em 2026 as alíquotas são de teste: 0,9% de CBS e 0,1% de IBS. 0,9% de 18,78 dá R$ 0,17 de CBS; 0,1% dá R$ 0,02 de IBS estadual. Total: R$ 0,19.
6. Passe pelas quatro abas do resultado:
   - **Negócio:** o resultado em frases, sem códigos.
   - **Técnico:** a memória de cálculo, os códigos (CST, cClassTrib) e a **conferência independente**, que mostra se o recálculo bateu com a calculadora oficial.
   - **Documento:** o trecho do XML com o grupo de IBS e CBS, já validado no esquema oficial, com o botão **Baixar o XML**. Aqui você também pode abrir um XML de NF-e seu para conferir (veja a [seção 5](#documento-conferir-um-xml)).
   - **Recibo:** as versões de tudo que foi usado e um código (hash) que identifica o cálculo. O botão **Baixar o recibo (.json)** salva um arquivo para refazer o mesmo cálculo depois.

**Agora mude uma resposta.** No cartão **Suas respostas**, clique em **alterar** ao lado de **Tributos atuais destacados**. A resposta é apagada e a pergunta volta. Clique em **Não há (tudo zero)** e depois em **Calcular com o componente oficial**. Sem o ICMS, a base volta a ser R$ 22,90 e o total passa a R$ 0,23. Na tela **Comparar cenários** você vê os dois cálculos lado a lado.

### Começar do zero

O cartão **Começar do zero** limpa tudo e faz as perguntas uma por vez. Como responder:

- **Perguntas com opções** (botões): clique na opção e a próxima pergunta aparece na hora.
- **Listas** (UF, município): escolha na lista e a Trilha avança sozinha.
- **Campos de texto** (data, NCM, valores): preencha e clique em **Responder** ou aperte **Enter**.

A ordem depende das suas respostas. Para uma venda de mercadoria, testada do começo ao fim, é esta:

| # | Pergunta | O que responder | Onde achar a informação |
|---|---|---|---|
| 1 | Em que data acontece a operação? | A data do fato gerador, normalmente a da venda ou da prestação. A partir de 01/01/2026. | A nota ou o pedido |
| 2 | Qual é o regime de quem emite a nota? | Regime regular (Lucro Real ou Presumido) ou Simples Nacional. O Simples ainda não é calculado: a Trilha avisa e para. | Contador ou cadastro da empresa |
| 3 | Venda de mercadoria ou prestação de serviço? | Uma das duas. Para serviço, as perguntas 4 a 6 viram NBS, tipo de serviço e situação do serviço. | |
| 4 | Qual é a NCM do produto? | 8 dígitos, sem pontos. Ex.: `84713012` (notebook). | Nota de compra do produto, cadastro do ERP |
| 5 | Quem compra? | Empresa contribuinte ou consumidor final. | |
| 6 | A entrega acontece no estabelecimento? | **Sim, no balcão** ou **Não, é entregue em outro lugar**. Isso decide de quem é o IBS. | |
| 7 | Em que UF fica…? | A UF do estabelecimento ou do destino, conforme a resposta anterior (a pergunta diz qual). | |
| 8 | Qual é o município…? | Escolha na lista (é a tabela de municípios da própria calculadora oficial, com o código IBGE entre parênteses). | |
| 9 | Qual é o valor da operação? | Em reais, com vírgula: `1.000,00` ou `1000,00`. | A nota ou o pedido |
| 10 | Qual é a classificação tributária (cClassTrib)? | Busque por código ou por palavra (ex.: "educação") e clique na linha. A lista já vem filtrada para o documento sugerido. Na dúvida, `000001` é a tributação integral. A Trilha não adivinha. | Cadastro fiscal do ERP, contador |
| 11 | Quanto de ICMS (ou ISS), PIS e Cofins vem destacado? | Os valores em reais. Se não houver, clique em **Não há (tudo zero)**. | A própria nota ou o ERP |
| — | Alíquotas (só para datas a partir de 2027) | As alíquotas de CBS e IBS a usar. A calculadora oficial ainda não traz as de 2027 em diante, então o resultado vira uma **simulação**, e a Trilha diz isso. | |

O **documento fiscal** não vira pergunta: a Trilha sugere um (NF-e, NFC-e, NFS-e…) e mostra no painel ao lado. Para trocar, use a lista **Documento fiscal** do painel.

Quando a última pergunta é respondida, aparece o botão **Calcular com o componente oficial**. Exemplo: com as respostas acima, R$ 1.000,00 em Goiânia com cClassTrib `000001` dá **R$ 10,00 de IBS e CBS sobre R$ 1.000,00** (0,9% de CBS + 0,1% de IBS, as alíquotas de teste de 2026).

Embaixo de cada pergunta, em itálico, está o **porquê** dela, com o artigo da lei. Os losangos no topo mostram quantas perguntas você já respondeu.

---

## 5. As telas, uma por uma

O menu no topo tem cinco telas. Trocar de tela não apaga o que você preencheu.

**Simular.** A tela principal: exemplos, perguntas, painel de contexto e resultado (seção 4).

**Comparar cenários.** Cada cálculo feito fica guardado aqui enquanto a página estiver aberta (o número ao lado do nome no menu mostra quantos). Nada vai para o servidor: se você recarregar a página, a lista some.

- Com dois ou mais cálculos, escolha o **Cenário A** e o **Cenário B** e clique em **Comparar**. A Trilha mostra o que mudou na entrada e quanto mudou em cada valor.
- **Reproduzir este recibo agora** manda o mesmo cálculo de novo para a calculadora oficial e confirma que o resultado continua igual.
- **Abrir recibos salvos (.json)** carrega recibos que você baixou antes, para comparar ou reproduzir outro dia.

**Cobertura.** Uma tabela do quanto a Trilha conhece de cada documento fiscal (linhas) em cada aspecto (colunas: cálculo do IBS/CBS, cClassTrib × documento, grupo XML, fluxo guiado e regras locais). Cada célula tem um de quatro selos:

| Selo | Significa |
|---|---|
| ✓ **coberto** | A Trilha trata, com fonte oficial lida. |
| ◐ **parcial** | Trata em parte; a célula diz o que falta. |
| ? **pendente de fonte** | Não há fonte oficial lida, então a Trilha **não inventa** regra. |
| – **fora do escopo** | Não faz parte do projeto (veja Fontes e limites). |

Use os filtros **UF**, **Município** e **Data** para ver um lugar e um dia específicos, e clique numa célula para ler o motivo e a fonte. O botão **Piloto: Goiânia/GO** já filtra o município usado como piloto: lá a NFS-e aparece como **parcial**, porque a FAQ oficial da prefeitura foi lida, mas ainda não diz se nem quando o leiaute municipal recebe o grupo de IBS e CBS.

**Fontes e limites.** A versão e o código de integridade (sha256) do pacote de regras, todas as fontes usadas (leis, notas técnicas, a calculadora oficial) com o órgão, como cada uma foi verificada e a data da consulta, e tudo o que a Trilha não faz.

**Sobre.** O que a ferramenta é, o que não é e como trata seus dados.

### Documento: conferir um XML

Na aba **Documento** do resultado, a área de conferência aceita um arquivo XML de NF-e ou NFC-e:

1. Em **Arquivo XML (nota ou só o grupo IBSCBS)**, clique para escolher o arquivo.
2. O arquivo é lido **só no seu navegador**: nada é enviado para lugar nenhum.
3. A Trilha compara os campos de IBS e CBS do XML com a simulação e diz quantos batem, numa tabela com as colunas *No seu XML*, *Na simulação* e *Situação* (✓ bate ou ✗ diverge). Se a nota tiver vários itens, escolha o item em **Item da nota**.
4. Ela também confere se o **total do grupo IBSCBSTot** é a soma dos itens. (A própria nota de homologação do exemplo tem esse total errado, e a Trilha avisa.)
5. Opcional: o botão **Validar no componente local** manda o XML para a calculadora oficial **que roda no seu computador** (não para a internet), para checar o esquema.

Use XML de teste. Não coloque dados de clientes em lugares públicos.

### Acessibilidade

- Tudo funciona pelo teclado: **Tab** avança, **Enter** escolhe, as **setas** trocam as abas do resultado. O primeiro Tab da página mostra o link **Pular para o conteúdo**.
- Testada com o verificador automático axe (WCAG 2.2 nível AA, incluindo contraste) em Chromium, Firefox, WebKit e dois celulares emulados.
- Quem prefere menos movimento (opção "reduzir movimento" do sistema) não vê as animações.

---

## 6. Privacidade

- A Trilha **não guarda** operações, recibos nem arquivos. O recibo só existe se você baixar.
- As portas ficam presas ao seu computador (`127.0.0.1`): ninguém na sua rede acessa a Trilha.
- O XML que você abre é lido no navegador e só vai para a calculadora local se você pedir a validação.
- As fontes de letra vêm junto com a Trilha; a página não chama nenhum site externo.
- Os exemplos usam dados inventados. O da nota de homologação usa só os valores numéricos de uma NF-e de teste divulgada publicamente (emitente e destinatário fictícios), e o XML dela não está neste repositório.

---

## 7. Deu problema?

| O que aparece | O que fazer |
|---|---|
| `docker: command not found` ou `'docker' não é reconhecido` | O Docker não está instalado, ou o terminal foi aberto antes da instalação. Feche e abra o terminal. Se continuar, refaça o [passo 3.2](#32-instalar-o-docker). |
| `Cannot connect to the Docker daemon` ou `error during connect` / `open //./pipe/dockerDesktopLinuxEngine` | O Docker Desktop está fechado ou ainda ligando. Abra-o e espere **Engine running**, depois rode o comando de novo. |
| `no configuration file provided: not found` | O terminal não está na pasta da Trilha. Volte ao fim do [passo 3.3](#33-baixar-a-trilha-fiscal). |
| `Bind for 127.0.0.1:8080 failed: port is already allocated` (ou 8089) | Outro programa usa a porta. Feche-o, ou rode `docker compose down` se for uma Trilha antiga ainda ligada. Para trocar a porta, abra `docker-compose.yml` num editor de texto, mude `"127.0.0.1:8080:8080"` para `"127.0.0.1:8081:8080"` e abra http://localhost:8081. |
| A compilação para com erro de download (`failed to fetch`, `TLS handshake timeout`, `Could not resolve host`) | Problema de internet ou de proxy da empresa. Confira a conexão e rode `docker compose up --build` de novo: o que já foi baixado não é baixado outra vez. |
| `Commit diferente do esperado: a tag 1.7.3 mudou` | A Receita Federal alterou a versão 1.7.3 no repositório dela. A Trilha se recusa a compilar uma calculadora diferente da testada. Abra uma issue aqui no GitHub. |
| A compilação parece travada | A primeira vez é longa mesmo (o Maven baixa muitas bibliotecas Java sem mostrar progresso). Espere até 30 minutos antes de desistir. |
| `dependency failed to start: container ... is unhealthy` | A calculadora oficial não ligou a tempo. Rode `docker compose logs calculadora-oficial` para ver o motivo. Se for memória, aumente a memória do Docker Desktop em Settings → Resources e rode `docker compose up` de novo. |
| A página http://localhost:8080 não abre | A Trilha ainda está ligando. Espere a linha `Uvicorn running` no terminal. Confira também se digitou `http://` (não `https://`). |
| No topo da página: **API fora do ar** | A Trilha desligou ou não respondeu em 8 segundos. Veja se o terminal ainda está rodando e recarregue a página (F5). |
| No topo da página: **Calculadora oficial fora do ar** | A Trilha está no ar, mas a calculadora não. Rode `docker compose ps`: as duas linhas devem dizer `healthy`. Se não, `docker compose restart calculadora-oficial`. |

Para ver o estado das duas partes a qualquer momento:

```bash
docker compose ps
```

E para ler as últimas mensagens de cada uma:

```bash
docker compose logs --tail 50
```

Se nada disso resolver, abra uma [issue](https://github.com/felipeccguimaraes003-png/trilha-fiscal/issues) com a mensagem de erro e o seu sistema operacional.

---

## 8. Glossário

| Termo | O que é |
|---|---|
| **IBS** | Imposto sobre Bens e Serviços. Substitui o ICMS (estadual) e o ISS (municipal) aos poucos, até 2033. Tem uma parte estadual (IBS UF) e uma municipal (IBS Mun). |
| **CBS** | Contribuição sobre Bens e Serviços. Federal; substitui o PIS e a Cofins a partir de 2027. |
| **LC 214** | Lei Complementar 214/2025, que regulamenta o IBS e a CBS. |
| **Fato gerador** | O momento que faz o tributo ser devido: em geral, a venda ou a prestação do serviço. A data dele define as regras que valem. |
| **Local da operação** | O lugar onde o IBS é devido. Define qual estado e qual município recebem. Regra da LC 214, art. 11. |
| **Base de cálculo** | O valor sobre o qual se aplica a alíquota. Na transição, ICMS, ISS, PIS e Cofins saem da base. |
| **Alíquota de teste (2026)** | Em 2026, 0,9% de CBS e 0,1% de IBS, para empresas e governo testarem o sistema. |
| **NCM** | Nomenclatura Comum do Mercosul: código de 8 dígitos que identifica o produto. |
| **NBS** | Nomenclatura Brasileira de Serviços: código de 9 dígitos que identifica o serviço. |
| **CST** | Código de Situação Tributária do IBS e da CBS: 3 dígitos que dizem se a operação é tributada, isenta, com redução etc. |
| **cClassTrib** | Classificação tributária do item: 6 dígitos, mais detalhada que o CST. `000001` é a tributação integral. |
| **NF-e, NFC-e, NFS-e** | Nota fiscal eletrônica de mercadoria, nota de consumidor (varejo) e nota de serviço. |
| **Grupo IBSCBS** | O trecho do XML da nota onde vão os valores de IBS e CBS de cada item. |
| **IBSCBSTot** | O grupo de totais de IBS e CBS da nota inteira. Deve ser a soma dos itens. |
| **Homologação** | Ambiente de teste da SEFAZ. Notas de homologação não têm valor fiscal. |
| **Componente / calculadora oficial** | O programa da Receita Federal que calcula o IBS e a CBS. A Trilha usa a versão 1.7.3. |
| **Hash do recibo** | Um código que identifica exatamente aquele cálculo. Se qualquer entrada ou versão mudar, o código muda. |

---

## 9. Para quem desenvolve

### O que tem em cada pasta

```text
api/          FastAPI + núcleo puro em Python (trilha, conferência, explicação, simulação, pacote)
web/          React + TypeScript (Vite), servido pela própria API
e2e/          Playwright: jornadas, acessibilidade e telas em 5 perfis de navegador
dados/        pacote de regras versionado: fontes, documentos, regras, cobertura, escopo, esquemas, manifesto sha256
infra/        Dockerfile da calculadora oficial (versão fixada: 1.7.3, commit 3542414, base V0074)
docs/         proposta do produto (docs/proposta.md), decisões de arquitetura (docs/adr/) e capturas (docs/telas/)
relatorios/   relatório de testes e de mutação
tools/        gravar contratos oficiais, gravar fixtures da interface, selar pacote, mutação
```

### A API

Com a Trilha ligada, a documentação interativa da API fica em **http://localhost:8080/docs**. A calculadora oficial responde em `http://localhost:8089/api/calculadora` (aberta só para os testes ao vivo).

### Testes

```bash
# Python (núcleo, API, contratos): 100% de linhas e ramos
python -m venv .venv && .venv/Scripts/pip install -e "api[teste]"      # Linux/macOS: .venv/bin/pip
cd api && python -m pytest --cov=trilha_fiscal --cov-branch

# Contra a calculadora oficial de verdade (com o compose no ar)
python -m pytest -m oficial

# Interface (Node 22)
cd web && npm ci && npm run test:cobertura && npm run build

# Ponta a ponta: Chromium, Firefox, WebKit (motor do Safari) e dois celulares, com axe e contraste (compose no ar)
cd e2e && docker run --rm --ipc=host -e TRILHA_URL=http://host.docker.internal:8080 -v "$PWD/..:/repo" -w /repo/e2e mcr.microsoft.com/playwright:v1.49.1-noble sh -c "npm ci && npx playwright test"

# Regravar as fixtures da interface a partir da API no ar
python tools/gravar_fixtures_web.py

# Mutação do núcleo (Linux, via Docker)
docker run --rm -v "$PWD:/repo" python:3.13-slim sh /repo/tools/mutacao.sh
```

Resultados executados, defeitos encontrados e o que não foi testado: [relatorios/testes.md](relatorios/testes.md).

### Como as decisões foram tomadas

- [Proposta completa](docs/proposta.md): pesquisa competitiva, usuários, escopo, matriz de cobertura, arquitetura, modelo de dados, requisitos com critérios de aceite, estratégia de testes, riscos e roteiro.
- [ADRs](docs/adr/): componente oficial como motor, sem banco no MVP, hash canônico, interface servida pela API, sem marca de órgão público, "pendente de fonte" (Goiânia hoje parcial), identidade neo-brutalista.

## Como este projeto foi feito

A ideia, o escopo e as decisões são meus: o problema a resolver, o que entra e o que fica de fora, o visual e os critérios de qualidade. O código, os testes e a documentação foram escritos com o Claude, uma IA da Anthropic, a partir das minhas instruções; por isso os commits trazem "Co-Authored-By: Claude". Revisei todo o código e os documentos antes de publicar, pedi correções e apontei defeitos, como o dos cartões de exemplo que ficavam pretos ao passar o mouse.

---

## Licença

MIT. A calculadora oficial da Receita Federal também é MIT ([repositório](https://github.com/ReceitaFederal/calculadora-rtc-regime-regular)) e é baixada no build, não redistribuída aqui.
