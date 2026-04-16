# demo-ai-meal-intelligence-coach
AI meal intelligence coach

flowchart TD

    sequenceDiagram
    participant U as User
    participant F as Frontend (Web/App)
    participant A as Azure Functions (API)
    participant DB as Azure Cosmos DB
    participant AI as OpenAI API
    participant IE as Insight Engine

    U->>F: Enter meal (text/photo)
    F->>A: POST /log-meal

    A->>DB: Store raw meal log
    A->>AI: भेज meal (text + image)

    AI-->>A: Nutritional analysis + glucose estimate

    A->>IE: Combine AI output + user history
    IE->>DB: Fetch past meals + glucose trends
    IE-->>A: Personalized insight

    A->>DB: Store insights

    A-->>F: Return feedback
    F-->>U: Show glucose prediction + suggestions

    E --> F
    F --> A

    B --> I
