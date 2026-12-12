# demo-ai-meal-intelligence-coach
AI meal intelligence coach to do-
- Cognitive Offloading
- Intelligent Engine

AI → Data → Memory → Pattern → Personal Intelligence


Unit Test
--------------
cd C:\MyData\GithubProjects\demo-ai-meal-intelligence-coach\src

.\.venv\Scripts\Activate.ps1

python -m unittest discover -s tests -v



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
    IE->>DB: Fetch past meals and food estimates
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





# Project Review — AI Meal Intelligence Coach

## 1. Executive summary

This project is an AI-powered metabolic health coaching backend designed to turn natural-language meal descriptions into nutritional analysis, historical patterns, and personalized recommendations.

The core vision is compelling:

**AI → Data → Memory → Patterns → Personal Intelligence**

The project is currently at the **early MVP stage**. The foundational architecture and core business logic are in place, and the full meal workflow still needs live verification.

## 2. Technology stack

| Component | Technology |
|---|---|
| Backend | Python |
| API hosting | Azure Functions |
| AI engine | Azure OpenAI |
| Database | Supabase / PostgreSQL |
| Data validation | Pydantic |
| Architecture | Layered architecture |
| Frontend | Separate project |

## 3. How it works

```mermaid
flowchart TD
    A[User logs a meal] --> B[Azure Functions API]
    B --> C[Validate payload]
    C --> D[Save meal to Supabase]
    D --> E[Azure OpenAI analysis]
    E -->|Unavailable| L[Return saved meal without analysis]
    E -->|Valid| G[Store nutritional analysis]
    G --> H[Retrieve current and prior meals]
    H --> I[Compute user patterns]
    I --> F[Read prior food estimates and update patterns]
    F --> J[Generate personalized insights]
    J --> K[Return coaching response]
```

For example, a user could submit:

```json
{
  "userId": "user-123",
  "mealText": "Rice with chicken and vegetables",
  "mealType": "lunch"
}
```

The intended response includes:

- Estimated macronutrients
- Estimated glycemic impact
- Predicted glucose spike
- Dietary suggestions
- Historical meal patterns
- Personalized coaching insights

## 4. Feature completeness

| Feature | Status | Current behavior |
|---|---|---|
| User registration | Implemented | POST /api/users creates a user record and handles duplicate emails. |
| Retrieve users | Implemented | GET /api/users defaults to 20 results. Supports limit, offset and all=true. |
| Meal logging | Implemented | POST /api/meals saves the meal first. Check status for completed, analysis_unavailable or processing_incomplete. |
| AI nutritional analysis | Implemented | Azure OpenAI estimates macros and glycemic impact from meal text. |
| Persistent meal history | Implemented | GET /api/users/{userId}/meals restores saved meals and available analysis, food estimates and coaching. |
| Historical pattern analysis | Implemented | Computes average impact, high-impact count, a three-meal average and meal-type averages from recent history. |
| Food-level tracking | Implemented | Tracks separate estimates for explicitly named foods. |
| Personalized coaching | Implemented | Provides a next step, comparison baseline and recent trend based on estimated impact. |
| Glucose measurements | Implemented | Manual mg/dL and mmol/L entries, meal links and paginated reading history. |
| Long-term user intelligence | Planned | No persistent coaching profile yet. |
| Automated testing | Implemented | Tests cover user and meal endpoints with mocked cloud services. |
| Frontend | Separate project | This repository contains the backend API. |

**Verification** — User and meal history retrieval were verified against live Supabase. Registration and the full meal write workflow still need live end-to-end verification.

### Upload a meal photo

Select a profile, then choose **Tools → Upload Meal Photo** or **Overview → Log a meal → Upload Meal Photo**. Select one still JPEG, PNG or WebP up to 8 MB and 25 megapixels, then choose **Analyze Photo**.

The frontend posts a multipart field named `file` to `POST /api/analyze_photo`. The backend checks the image, corrects orientation, strips metadata and sends a resized JPEG to the configured vision-capable Azure OpenAI deployment. The response includes `mealText` and an estimated `analysis`. The app does not store the image or write a meal during preview.

Review the suggested description and correct the foods and portions. **Save & analyze** submits the reviewed text to the normal meal endpoint for a separate analysis and saves the meal. The final estimates can differ from the preview.

### Manual glucose readings

Use **Glucose** for standalone readings. To link a measurement, choose a saved meal under **Overview**, then **Glucose readings for this meal**. The browser accepts a decimal point or comma. Changing the entry unit clears the field. The display unit changes how existing values are shown.

**Use synthetic test data only.** This demo has a shared profile selector and no user authentication or ownership enforcement for profiles. Meal links are checked against the selected profile. The AI and food scores do not use these readings.

`POST /api/users/{userId}/glucose-readings` saves one reading and returns HTTP 201. Example JSON for a standalone reading follows.

```json
{
  "value": 5.5,
  "unit": "mmol/L",
  "context": "fasting",
  "recordedAt": "2026-01-05T08:30:00+01:00"
}
```

- Send a positive value with up to two decimals, an explicit unit and a timestamp with a time zone. Future times are rejected.
- Contexts are `fasting`, `other`, `pre-meal` and `post-meal`. Only the last two allow an optional `mealId` UUID.
- The database and API return mg/dL. Conversion uses 18 mg/dL per mmol/L, following the [laboratory analysis guidelines](https://pmc.ncbi.nlm.nih.gov/articles/PMC12376302/). The original entry unit is not stored.
- `GET /api/users/{userId}/glucose-readings?limit=20&offset=0` returns `userId`, `readings` and `hasMore`, newest first. Add `mealId` to filter by a linked meal. The maximum page size is 100.

### Meal history API

`GET /api/users/{userId}/meals?limit=20&offset=0` takes a user UUID and returns `{"meals": [...], "hasMore": true}`. Results are sorted by meal time and ID, newest first. The default page size is 20 and the maximum is 100. Advance the offset by the number of rows received. An empty history returns an empty list and `hasMore: false`.

Each entry includes `mealId`, `userId`, `meal`, `mealType`, `timestamp`, `analysis`, `patterns`, `coaching`, `insights` and `status`. On reads, status describes whether stored analysis is available. Meals without analysis still appear. Older reviews may lack per-food estimates and coaching. History reads never call the AI or update food scores.

This demo uses Azure Functions key access. The profile selector does not verify ownership. Add user authentication and enforce ownership before sharing real meal history across users.

### Personalized coaching API

`POST /api/meals` returns a new top-level `coaching` object alongside the existing `insights` array. The request is unchanged. For example, a lunch with a lower estimated impact than the previous two lunches could return this excerpt.

```json
{
  "coaching": {
    "reason": "Estimated impact is 1/3. Your previous 2 lunch entries averaged 2.5/3.",
    "nextStep": "Note what was different about this lunch so you can repeat it if you liked it.",
    "currentScore": 1,
    "baseline": {"mealType": "lunch", "count": 2, "average": 2.5, "comparison": "lower"},
    "trend": null,
    "disclaimer": "AI estimates use a 1–3 scale. No glucose measurements are used."
  }
}
```

- Show `reason`, `nextStep` and `disclaimer` as plain text. Hide the coaching panel when `coaching` is null. A saved meal can have unavailable analysis or incomplete processing.
- The baseline excludes the current meal. It uses matching meal types when at least two are scored among the previous ten entries. Otherwise it uses all scored entries in that window and returns a null `mealType`. With no history, `count` is zero and `average` and `comparison` are null. Otherwise comparisons are `higher`, `lower` or `similar`.
- With six scored prior meals, `trend` contains `recentAverage`, `earlierAverage` and `direction` (`up`, `down` or `steady`). Each average covers three separate meals across all meal types. Hide the trend when null.
- New reviews store the coaching, patterns, food estimates and insights as versioned JSON in the existing `insights.insight_text` column with `insight_type=meal_review_v1`. A failed review write returns `processing_incomplete` with `issue=review_storage`. No database migration is required for the supplied schema.

## 5. Architecture review

The current structure is reasonably well organized.

```text
src/
├── ai/             AI clients and provider abstractions
├── database/       Repositories and database schema
├── helpers/        Pattern and insight engines
├── models/         Pydantic data models
├── routes/         HTTP endpoints
├── services/       Business orchestration
└── function_app.py Application entry point
```

### What is good

- Clear separation between routes, services, and repositories.
- AI output validation using Pydantic.
- Meal persistence before AI processing.
- Database schema designed for future personalization.
- Combination of generative AI and deterministic business rules.
- Initial support for interchangeable AI providers.

### What needs improvement

- Multiple Azure OpenAI client implementations exist.
- Repository abstractions are inconsistently applied.
- The README describes a more advanced architecture than the current implementation.
- Business logic is distributed across helpers, repositories, and services.

## 6. Critical issues identified

| Priority | Issue | Impact |
|---|---|---|
| 🔴 High | No application-level user identity verification | Potential unauthorized access to user data |
| 🟠 High | Raw request bodies and health-related data are logged | Privacy concerns |
| 🟠 High | Meal processing involves multiple independent database writes | Partial records and duplicate submissions are possible |

Registration serialization, empty user lists, insight method binding and pattern field mismatches are covered by the updated implementation.

## 7. AI and personalization maturity

The most interesting part of this project is its progression toward personal intelligence.

| Intelligence level | Capability | Current state |
|---|---|---|
| Level 1 | Understand individual meals | Implemented |
| Level 2 | Remember historical meals | Implemented |
| Level 3 | Identify recurring patterns | Basic |
| Level 4 | Generate personalized recommendations | Implemented using estimated impact |
| Level 5 | Learn from actual physiological responses | Planned |
| Level 6 | Proactive adaptive coaching | Future opportunity |

### Food-level tracking

The **Foods** dashboard calls `GET /api/users/{userId}/food-patterns`. The response contains `userId` and a `foods` array sorted by descending `mealCount`, then by `name`. Each item also includes `averageImpact` on the 1–3 scale and `lastUpdated`, the time the aggregate was updated. Profiles without valid individual estimates return an empty array.

The dashboard searches and sorts this list locally. **Repeated foods only** shows items scored in at least two meals. Counts refer to meals with an individual score for that food, not servings or measured glucose events.

POST /api/meals returns individual estimates in `analysis.foods`. For example, a meal containing brown rice and chicken could include this array.

```json
[
  {"name": "brown rice", "glycemicImpact": "medium"},
  {"name": "chicken", "glycemicImpact": "low"}
]
```

The app matches names against the submitted text, normalizes case and spacing, and counts each food once per meal. Low, medium and high estimates score 1, 2 and 3. Missing, unknown or conflicting ratings add no score. The app shows a historical food average after two prior scored meals containing that food.

The existing `food_patterns` table needs no migration. New rows use stable UUIDs derived from the user ID and normalized food name. Older rows with random IDs remain in the table and are excluded from new estimates. A direct table query can therefore show both versions of a food.

Estimates come from the model. The app has no measured glucose feedback, and different names for the same food can produce separate histories.

## 8. Recommended roadmap

### Phase 1 — Stabilize the MVP

- Add live integration tests for registration and meal processing.
- Improve error handling.
- Implement user authentication and authorization.
- Consolidate AI clients.

### Phase 2 — Strengthen intelligence

- Link alternate food names to the same history.
- Introduce confidence scores.
- Improve historical comparisons.

### Phase 3 — Build the personal coaching experience

- Support importing readings from devices.
- Introduce personalized goals.
- Generate daily and weekly summaries.
- Add conversational coaching.
- Build a mobile or web interface.

## 9. Original assessment before the fixes

| Category | Assessment |
|---|---|
| Product vision | 9/10 |
| Architecture | 7/10 |
| Code organization | 7/10 |
| AI integration | 7/10 |
| Personalization | 4/10 |
| Reliability | 3/10 |
| Security and privacy | 3/10 |
| Testing | 1/10 |
| Production readiness | 3/10 |

*These are qualitative engineering assessments based on the repository review.*

## 10. Final verdict

**A promising AI-powered health coaching prototype with a strong architectural foundation and significant potential for personalization.**

The project's biggest differentiator is its ambition to accumulate personal intelligence over time. I would prioritize making the existing end-to-end workflow reliable before introducing additional AI capabilities.
