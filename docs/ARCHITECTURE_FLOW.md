# Arquitetura e Fluxo de Requisição

Este documento descreve o fluxo de uma requisição de chat no LLM Gateway, desde a interface do usuário até a resposta do modelo de linguagem.

```mermaid
sequenceDiagram
    participant User
    participant Frontend as UI (index.html)
    participant API as API Endpoint (/api/v1/chat)
    participant Service as Chat Service
    participant DB_Services as Provider & Credential Services
    participant DB as Database (PostgreSQL)
    participant LLM as LangChain Client
    participant ExternalAPI as External LLM API

    User->>+Frontend: 1. Interage e clica em "Send"
    Frontend->>+API: 2. POST /api/v1/chat com JSON (provider_id, model, messages)
    
    API->>+Service: 3. Chama run_chat_completion(request)
    
    Service->>+DB_Services: 4. get_provider(provider_id)
    DB_Services->>+DB: 5. SELECT * FROM providers
    DB-->>-DB_Services: Retorna detalhes do provedor (URL, etc.)
    
    Service->>+DB_Services: 6. get_credential(provider_id)
    DB_Services->>+DB: 7. SELECT * FROM credentials
    DB-->>-DB_Services: Retorna chave de API criptografada
    DB_Services-->>-Service: 8. Retorna chave descriptografada
    
    Service->>+LLM: 9. Instancia o cliente correto (ex: GitHubChat) com dados do DB
    Service->>+LLM: 10. llm.invoke(messages)
    LLM->>+ExternalAPI: 11. Faz a chamada HTTP para a API externa
    ExternalAPI-->>-LLM: 12. Retorna a resposta do modelo
    LLM-->>-Service: 13. Retorna o texto da resposta
    
    Service-->>-API: 14. Retorna (provider_id, response_text)
    
    API->>+DB: 15. INSERT INTO logs (request, response, latency)
    DB-->>-API: Commit OK
    API-->>-Frontend: 16. Retorna 200 OK com JSON (content)
    Frontend-->>-User: 17. Exibe a resposta na tela
```