# Project: LLM Gateway (lgtw)

## 1. Objetivo do Projeto

Criar um gateway de LLM pessoal e simples, com o objetivo de centralizar chamadas para diferentes provedores de modelos, registrar o uso e otimizar custos com cache. O projeto deve ser leve o suficiente para rodar em ambientes com recursos limitados (como VMs de tier gratuito).

## 2. Arquitetura Principal

- **Backend:** FastAPI
- **Banco de Dados:** PostgreSQL para registrar o histórico de interações.
- **Cache:** Redis (usando o tier gratuito da Upstash) para cache semântico.
- **Lógica Principal:** Framework **LangChain** para gerenciar as interações com os LLMs, o cache e futuras funcionalidades de RAG.

## 3. Histórico do Projeto e Decisões Chave

### Passo 1: Configuração Inicial e Suporte a Múltiplos Provedores
- O projeto foi iniciado com uma estrutura FastAPI básica e uma interface web simples.
- Encontramos um erro de `insufficient_quota` na API da OpenAI.
- **Decisão:** Integrar os **GitHub Models** como um segundo provedor de LLM.
- **Implementação:** O backend foi modificado para escolher dinamicamente o provedor (OpenAI ou GitHub) com base no nome do modelo enviado pelo frontend. A integração foi um sucesso.

### Passo 2: Planejamento da Implementação do Cache
- **Objetivo:** Implementar um cache semântico para evitar chamadas repetidas à API para prompts semanticamente similares, reduzindo custos e latência.
- **Ideia Inicial:** Construir uma solução de cache do zero.
- **Decisão:** Mudar a estratégia para usar o **LangChain**, pois ele já oferece soluções robustas de cache e facilitará enormemente a implementação futura de RAG, evitando a necessidade de "reinventar a roda".

### Passo 3: Integração com LangChain e Cache Semântico
- **Cache:** Utilizaremos o `RedisSemanticCache` do LangChain.
- **Embeddings:** A máquina do usuário não possui recursos para rodar modelos de embedding locais (como `sentence-transformers`).
- **Decisão:** Criaremos uma **classe de Embeddings customizada** para o LangChain que, em vez de processamento local, fará uma chamada à API de embeddings do GitHub. Isso mantém o uso de recursos da máquina local baixo.
- **Configuração:**
  - Uma instância gratuita do Redis foi criada na **Upstash**.
  - As variáveis de ambiente (`.env`) e os arquivos de configuração (`app/core/config.py`) foram atualizados para incluir as credenciais do Redis (`REDIS_URL`).
  - As dependências necessárias (`langchain`, `langchain-community`, `redis`, etc.) foram adicionadas ao `requirements.txt` e instaladas.

### Passo 4: Implementação e Depuração do Cache
- **Desafio:** O cache semântico (`RedisSemanticCache`) do LangChain não é compatível com o plano gratuito da Upstash, pois requer módulos Redis (como RedisSearch) que não estão disponíveis.
- **Decisão 1:** Mudar a estratégia para um cache de correspondência exata (`UpstashRedisCache`), que é compatível e atende ao objetivo principal de reduzir chamadas repetidas.
- **Implementação:** Adicionamos as dependências `langchain-upstash` e `upstash-redis` e refatoramos a inicialização do cache.
- **Desafio 2:** O `UpstashRedisCache` se mostrou incompatível com a saída dos `ChatModels` do LangChain, gerando avisos e não funcionando como esperado.
- **Decisão 2:** Remover completamente a funcionalidade de cache para simplificar o projeto e focar na funcionalidade principal do gateway. A complexidade não justificava o benefício no estágio atual.

### Passo 5: Arquitetura Dinâmica de Provedores e Credenciais
- **Problema:** A lógica de provedores e chaves de API estava "hardcoded" no código e em variáveis de ambiente, o que não é escalável.
- **Decisão:** Criar uma arquitetura totalmente gerenciada pelo banco de dados.
- **Implementação:**
  - **Tabela `providers`:** Criada para armazenar dinamicamente os provedores, suas URLs de API e outros metadados.
  - **Tabela `credentials`:** Criada para armazenar as chaves de API de forma segura (criptografadas), com uma relação de chave estrangeira para a tabela `providers`.
  - **APIs CRUD:** Endpoints completos para criar, ler, atualizar e deletar provedores e credenciais foram implementados.

### Passo 6: Refatoração do Core e da UI
- **Objetivo:** Fazer a aplicação usar a nova arquitetura dinâmica.
- **Refatoração do `chat_service`:** A lógica foi alterada para buscar as configurações do provedor e as credenciais diretamente do banco de dados, eliminando a dependência de `if/else` e do `.env` para a inferência.
- **Unificação da Interface LLM:** A classe customizada `GitHubChat` foi refatorada para herdar de `BaseChatModel` e implementar o método `_generate`, tornando-a 100% compatível com a interface padrão do LangChain. Isso simplificou drasticamente o `chat_service`, que agora usa um `.invoke()` genérico para todos os provedores.
- **Refatoração da API de Chat:** O endpoint `POST /api/v1/chat` foi modificado para receber `provider_id` e `model` como campos explícitos, tornando a API mais robusta.
- **Refatoração da UI:** A página `index.html` foi atualizada para ter um seletor de provedores populado pelo banco de dados e um campo de modelo separado.

### Passo 7: Simplificação e Foco em Streaming
- **Problema:** A implementação de logging atual, embora funcional, adicionaria complexidade desnecessária à futura implementação de respostas via *stream*. A coleta de métricas como latência e o conteúdo completo da resposta se tornaria mais difícil.
- **Decisão:** Remover completamente a funcionalidade de logging (modelo, lógica nos endpoints e exibição na UI). A observabilidade será reintroduzida futuramente de uma maneira mais robusta, possivelmente com ferramentas como **OpenTelemetry**, que são mais adequadas para sistemas assíncronos e com *streaming*.
- **Implementação:**
  - O modelo `Log` (`src/app/models/log.py`) foi excluído.
  - A lógica de persistência e cálculo de latência foi removida dos endpoints de chat.
  - A tabela de logs foi removida da interface (`index.html`).

### Passo 8: Implementação de Logging Estruturado e Configurável
- **Problema:** O uso de `print()` para depuração não é uma prática robusta. Faltava controle sobre a verbosidade e o formato dos logs, e os erros não capturavam o traceback completo.
- **Decisão:** Adotar o módulo `logging` padrão do Python e a biblioteca `rich` para uma experiência de desenvolvimento aprimorada.
- **Implementação:**
  - **Substituição de `print()`:** Todos os `print()` foram substituídos por chamadas ao `logging` (e.g., `logger.info`, `logger.exception`). O uso de `logger.exception` garante que o traceback completo de erros seja registrado automaticamente.
  - **Configuração Centralizada:** Uma configuração de logging foi adicionada ao `main.py`.
  - **Nível de Log Configurável:** A variável `LOG_LEVEL` foi adicionada ao `.env` e à classe `Settings`, permitindo que a verbosidade do log seja controlada externamente.
  - **Logs Coloridos com `rich`:** A biblioteca `rich` foi integrada para fornecer logs coloridos e formatados, melhorando a legibilidade no terminal.
  - **Depuração Aprimorada:** O arquivo `launch.json` do VS Code foi atualizado para definir `LOG_LEVEL="DEBUG"` durante as sessões de depuração, sobrescrevendo a configuração do `.env` e facilitando a investigação de problemas.

### Passo 9: Inicialização do Controle de Versão com Git
- **Problema:** O projeto atingiu um nível de maturidade e complexidade onde o controle de versão manual não é mais suficiente. A próxima funcionalidade (streaming) requer experimentação segura.
- **Decisão:** Oficializar o uso do Git para controle de versão.
- **Implementação:**
  - Um arquivo `.gitignore` abrangente foi criado para excluir arquivos de ambiente (`.env`), cache do Python (`__pycache__`) e configurações de editor (`.vscode/`).
  - O repositório foi inicializado e todos os arquivos do projeto foram adicionados em um *commit* inicial, estabelecendo um baseline estável.

## 4. Status Atual
### Passo 10: Implementação de Respostas via Streaming
- **Objetivo:** Melhorar a experiência do usuário, exibindo a resposta do LLM em tempo real, em vez de aguardar a resposta completa.
- **Implementação:**
  - **Backend:** Uma nova função `stream_chat_completion` foi criada no `chat_service`, utilizando o método `.stream()` do LangChain. Os endpoints da API foram atualizados para usar `StreamingResponse` do FastAPI, retornando um fluxo de texto.
  - **`GitHubChat` Refatorado:** O método `_stream` foi implementado na classe customizada, incluindo um parser para o protocolo Server-Sent Events (SSE) da API do GitHub.
  - **Frontend:** O JavaScript no `index.html` foi modificado para usar a API `ReadableStream` do navegador, consumindo os "chunks" de texto e anexando-os dinamicamente à área de resposta.
  - **Robustez e Qualidade:**
    - A função `run_chat_completion` (não-streaming) foi removida, tornando o código mais enxuto.
    - Foi implementado um **Circuit Breaker** granular (por modelo) para lidar de forma inteligente com erros de `rate limit` (429), seguindo as melhores práticas da API.
    - A lógica de tratamento de erro e preparação de requisição foi refatorada para um método auxiliar, seguindo o princípio **DRY (Don't Repeat Yourself)**.

- **Funcionalidade Principal:** O gateway agora suporta **respostas via streaming**, proporcionando uma experiência de usuário moderna e interativa.
- **Arquitetura:** O sistema está robusto, desacoplado e pronto para ser estendido com novos provedores sem a necessidade de alterar o código do serviço principal.
- **Observabilidade:** A aplicação agora conta com um sistema de logging estruturado, configurável e de fácil leitura.
- **Controle de Versão:** O projeto está sob controle de versão com Git, garantindo segurança e um histórico detalhado das alterações.

### Passo 11: Foco na Compatibilidade com Open WebUI
- **Objetivo Estratégico:** Posicionar o projeto como um backend leve e eficiente para UIs de mercado, como o Open WebUI, servindo como uma alternativa pessoal e de baixo recurso ao LiteLLM.
- **Decisão:** Priorizar a implementação de endpoints de compatibilidade da API OpenAI em vez de aprimorar a UI interna, que serve primariamente como uma ferramenta de teste.
- **Implementação Inicial:**
  - **Padronização da Saída:** O endpoint de chat (`/api/v1/chat`) e o de compatibilidade (`/api/v1/openai/chat/completions`) foram padronizados para retornar um fluxo no formato **Server-Sent Events (SSE)**, que é o padrão esperado por clientes como o Open WebUI.
  - **Frontend Adaptado:** A UI interna foi atualizada para consumir e decodificar corretamente o fluxo SSE.

### Passo 12: Refatoração do Cliente GitHub com Herança Inteligente
- **Objetivo:** Aumentar a robustez e a capacidade do cliente para a API do GitHub, que é o principal provedor *free-tier* do projeto.
- **Descoberta Chave:** Após investigação, foi constatado que a API do GitHub Models é um proxy para a **API de Inferência do Azure AI**.
- **Decisão Arquitetural:** Em vez de manter uma implementação manual (`GitHubChat`), foi decidido criar uma nova classe que herda da classe oficial `AzureAIChatCompletionsModel` do pacote `langchain-azure-ai`.
- **Implementação:**
  - Uma nova classe, `AzureAIProxyChat`, foi criada em paralelo para não interromper a funcionalidade existente.
  - A classe atua como um **Adaptador**, traduzindo os parâmetros genéricos do nosso gateway (`api_url`, `api_key`) para os específicos da classe-mãe (`endpoint`, `credential`).
  - Durante a depuração, foram adicionadas lógicas para ajustar a URL do endpoint e para configurar um `read_timeout`, tornando o cliente resiliente a provedores que demoram a responder.
- **Resultado:** A nova implementação `AzureAIProxyChat` é superior, pois herda gratuitamente funcionalidades avançadas (como `tool_calling`), é mais robusta e tem sua lógica principal mantida pela equipe do LangChain. Ela se tornará a implementação padrão para o provedor do GitHub.

- **Próximos Passos:** Com a fundação do gateway sólida e a capacidade de usar funcionalidades avançadas, o foco agora se volta para a construção de lógicas de conversação mais complexas, explorando o uso de **memória** e o framework **LangGraph** para criar agentes.
