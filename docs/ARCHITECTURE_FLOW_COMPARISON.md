# Arquitetura e Fluxograma de Requisição

Este documento descreve o fluxo de processamento de uma requisição no LLM Gateway. O sistema é projetado para aceitar chamadas de sua própria interface nativa e de ferramentas externas compatíveis com a API da OpenAI, como o Open WebUI.

```mermaid
graph TD
    subgraph "Clientes"
        A[UI Nativa]
        B[Open WebUI]
    end

    subgraph "Gateway: Endpoints de Entrada"
        C["<b>API Nativa</b><br/>POST /api/v1/chat"]
        D["<b>Adaptador OpenAI</b><br/>POST /api/v1/openai/chat/completions"]
    end

    subgraph "Gateway: Lógica Central"
        E["<b>Tradução de Requisição</b><br/>Divide 'provider/model' em dois campos"]
        F["<b>Chat Service (Core)</b><br/>Ponto de convergência da lógica"]
        G["Busca Provedor e Credencial no DB"]
        H["Instancia Cliente LangChain<br/>(ex: GitHubChat)"]
    end

    subgraph "Serviços Externos"
        J[API Externa do LLM]
    end

    %% Definindo os fluxos
    A --"Envia provider_id e model separados"--> C
    B --"Envia 'provider/model' em um só campo"--> D

    C --> F
    D --> E --> F

    F --> G
    G --> H
    H --"Chama API"--> J
    J --"Retorna resposta"--> H
    H --"Retorna texto"--> F

    F --"Retorna resposta final"--> C --> A
    F --"Retorna resposta final"--> D --> B
```