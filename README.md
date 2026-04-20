# demo-ai-meal-intelligence-coach
AI meal intelligence coach to do-
- Cognitive Offloading
- Intelligent Engine

AI → Data → Memory → Pattern → Personal Intelligence


![alt text](<mermaid-diagram (2).png>)

![alt text](<mermaid-diagram (1).png>)

Routes
  ↓
Application Layer (use-cases)
  ↓
Domain Layer (business logic)
  ↓
Infrastructure Layer
   ├── Repositories (DB)
   └── AI Providers


project/
│
├── app.py
│
├── routes/                     # HTTP layer (Azure Functions)
│   └── log_meal.py
│
├── application/                # Use-case layer (orchestration entry)
│   └── process_meal_usecase.py
│
├── orchestrators/              # Flow control (optional but powerful)
│   └── meal_orchestrator.py
│
├── domain/                     # PURE business logic (no infra)
│   ├── models/
│   │   └── meal.py
│   │
│   ├── services/
│   │   ├── pattern_engine.py
│   │   └── insight_engine.py
│   │
│   └── value_objects/
│       └── analysis.py
│
├── services/                   # Thin coordination layer
│   ├── meal_service.py
│   └── food_service.py
│
├── infrastructure/             # External dependencies
│   ├── db/
│   │   ├── client.py
│   │   ├── base_repository.py
│   │   ├── meal_repository.py
│   │   ├── analysis_repository.py
│   │   └── food_repository.py
│   │
│   └── ai/
│       ├── base_ai_client.py
│       ├── client_factory.py
│       └── azure_openai_client.py
│
├── utils/
│   ├── json_parser.py
│   └── scoring.py
│
└── config/
    └── settings.py





routes (Azure Functions)
    ↓
services (business logic)
    ↓        ↓
ai_layer     db_layer



project/
│
├── function_app.py
│
├── routes/
│   └── log_meal.py
│
├── services/
│   ├── meal_service.py          ← main orchestration
│   ├── insight_service.py
│   ├── pattern_service.py
│   └── food_service.py
│
├── ai/
│   └── openai_client.py         ← ONLY AI calls
│
├── db/
│   ├── supabase_client.py
│   ├── meal_repository.py
│   ├── analysis_repository.py
│   └── food_repository.py
│
├── utils/
│   ├── json_parser.py
│   └── scoring.py
│
└── models/
    └── schemas.py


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
