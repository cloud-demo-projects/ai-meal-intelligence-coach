# demo-ai-meal-intelligence-coach
AI meal intelligence coach to do-
- Cognitive Offloading
- Intelligent Engine

AI → Data → Memory → Pattern → Personal Intelligence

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






sequenceDiagram
    participant U as User
    participant API as Azure Function
    participant AI as Azure OpenAI
    participant DB as Cosmos DB
    participant MEM as Memory Engine

    U->>API: Log meal
    API->>AI: Analyze meal
    AI-->>API: Meal JSON

    API->>DB: Fetch user memory
    API->>MEM: Combine memory + meal
    MEM-->>API: Personalized insights

    API->>DB: Save meal + update memory
    API-->>U: Personalized response
    E --> F
    F --> A

    B --> I
