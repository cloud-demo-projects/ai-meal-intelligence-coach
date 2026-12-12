# Meal Coach · Azure Functions API

This Python API powers the [Meal Coach React frontend](https://github.com/cloud-demo-projects/demo-agentic-ai-frontend#readme). It stores meal journals in Supabase Postgres, requests nutrition estimates from Azure OpenAI and compares each meal with the selected profile's history.

**[Run locally](#run-locally) · [API reference](#api-reference) · [Technical design](#technical-design) · [Tests](#tests) · [Roadmap](#roadmap)**

> **Development demo** — Use an isolated database and synthetic data only. The profile picker allows access to other profiles. The supplied SQL disables row-level security on several tables. Function keys do not establish profile ownership. Keep this environment private.

## Features

- **Meal analysis** — Estimate calories, protein, carbs, fat, fibre and relative glycemic impact for a meal and its named foods. Review coaching and earlier meals by profile.
- **Photo preview** — Validate a still image, remove metadata and return an editable description and estimates. The preview creates no meal record.
- **Food patterns** — Track frequency and average estimated impact per ingredient, with separate totals for each profile.
- **Coaching** — Compare with previous meals, prioritizing the same meal type when there are at least two matching estimates. Generate a next step and save the review.
- **Glucose journal** — Accept mg/dL or mmol/L, normalize to mg/dL and store timestamps in UTC. Linking a reading to a meal is optional.
- **Meal suggestions** — Combine a free-text request with up to 30 recent meals and 20 frequent foods. Return the dish, portions, preparation and rationale without saving a meal.

AI scores and suggestions currently exclude measured glucose. The frontend displays linked readings separately.

## Run locally

### 1. Prepare the development environment

Use Python 3.11, Azure Functions Core Tools 4, a Supabase development project and an Azure OpenAI deployment that accepts chat completions with JSON output. Photo analysis also requires image input on that deployment. The example uses PowerShell and Azurite for local Functions storage.

```powershell
git clone https://github.com/cloud-demo-projects/demo-ai-meal-intelligence-coach.git
Set-Location demo-ai-meal-intelligence-coach/src
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On macOS or Linux, use `python3.11 -m venv .venv` and `source .venv/bin/activate` instead. Run all remaining Python and Functions commands from **`src/`**, which contains [host.json](src/host.json) and [function_app.py](src/function_app.py).

### 2. Initialize the database

Open the SQL editor in a fresh Supabase development project. Review and run [src/database/suprabase.sql](src/database/suprabase.sql). The filename is spelled `suprabase.sql` in this repository. It creates the tables and indexes used by the API.

The script is a development bootstrap. Review its final `disable row level security` statements before running it. Do not apply it to a shared or production database. Existing tables may need separate migrations because `create table if not exists` leaves their columns unchanged.

### 3. Configure local settings

Create `src/local.settings.json` if it does not exist. Replace the placeholders with settings from your own projects. Keep the file out of Git and leave existing credentials intact when updating an installation.

```json
{
  "IsEncrypted": false,
  "Values": {
    "FUNCTIONS_WORKER_RUNTIME": "python",
    "AzureWebJobsStorage": "UseDevelopmentStorage=true",
    "SUPABASE_URL": "https://YOUR_PROJECT.supabase.co",
    "SUPABASE_KEY": "YOUR_SERVER_SIDE_SUPABASE_KEY",
    "AZURE_OPENAI_ENDPOINT": "https://YOUR_RESOURCE.openai.azure.com/",
    "AZURE_OPENAI_API_KEY": "YOUR_AZURE_OPENAI_KEY",
    "AZURE_OPENAI_API_VERSION": "YOUR_SUPPORTED_API_VERSION",
    "AZURE_OPENAI_DEPLOYMENT": "YOUR_DEPLOYMENT_NAME"
  }
}
```

Use the Azure deployment name configured on your resource. The database client and Azure client are initialized when Functions loads the application. Missing settings can prevent route discovery, even for requests that do not use AI.

### 4. Start and verify the API

With `UseDevelopmentStorage=true`, start Azurite in a separate terminal, for example with `npx --yes azurite --location .azurite` from a temporary directory. Alternatively, supply your own development storage connection string.

Start the Functions host in the activated Python terminal.

```powershell
func start
```

In another terminal, confirm the profile endpoint returns HTTP 200 and a JSON array. An empty array is expected for a fresh database.

```powershell
(Invoke-WebRequest -Uri 'http://localhost:7071/api/users?limit=1').Content
```

Then [start the React frontend](https://github.com/cloud-demo-projects/demo-agentic-ai-frontend#run-locally) on port 3000. Its development proxy forwards `/api` to port 7071.

## API reference

Paths below are relative to `http://localhost:7071/api`. Replace `{userId}` with the UUID returned in the profile list. Send JSON unless the endpoint specifies multipart form data.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/users` | List profiles with `limit` and `offset`, or use `?all=true` alone. |
| POST | `/users` | Create a profile with `email` and optional `displayName`. Fetch the list to find its ID. |
| POST | `/meals` | Save `userId`, `mealText` and optional `mealType`, then run analysis and coaching. |
| GET | `/users/{userId}/meals` | Read paginated history, newest first, including analysis and saved reviews. |
| POST | `/analyze_photo` | Send one multipart `file`, JPEG, PNG or WebP, up to 8 MiB and 25 megapixels. |
| GET | `/users/{userId}/food-patterns` | Return food names, meal counts, average impact and update times. |
| GET | `/users/{userId}/glucose-readings` | Page through measurements. Filter by `mealId` to view one meal. |
| POST | `/users/{userId}/glucose-readings` | Save `value`, `unit`, `recordedAt`, `context` and optional `mealId`. |
| POST | `/users/{userId}/meal-suggestions` | Send `request` with 1–500 characters. An empty journal is supported. |

Paged routes default to `limit=20&offset=0` and accept up to 100 records per page. Meal and glucose history include `hasMore`. Glucose timestamps require a timezone and cannot be in the future. Valid contexts are `fasting`, `pre-meal`, `post-meal` and `other`. Only before/after readings can link to a meal belonging to the same profile.

### Try a suggestion

After creating a synthetic profile in the UI, run the following in PowerShell. This makes a live Azure OpenAI request and may incur charges.

```powershell
$base = 'http://localhost:7071/api'
$profiles = Invoke-RestMethod -Uri "$base/users?all=true"
$demo = $profiles | Where-Object { $_.email -eq 'demo@example.com' }
if (-not $demo) { throw 'Create demo@example.com in the UI first.' }
$body = @{ request = 'Suggest a low-carb lunch rich in protein' } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "$base/users/$($demo.id)/meal-suggestions" -ContentType 'application/json' -Body $body
```

## Technical design

```mermaid
sequenceDiagram
    participant UI as React app
    participant API as Azure Functions
    participant DB as Supabase Postgres
    participant AI as Azure OpenAI
    UI->>API: POST /api/meals
    API->>DB: Save the meal first
    API->>AI: Request structured nutrition estimates
    AI-->>API: JSON response
    API->>API: Validate fields and named foods
    alt Valid analysis
        API->>DB: Save analysis and read recent meals
        API->>DB: Update ingredient totals
        API->>API: Compare with previous meals
        API->>DB: Save review snapshot
    else Analysis unavailable
        API-->>UI: Saved meal ID and analysis_unavailable
    end
    opt Analysis available
        API-->>UI: completed or processing_incomplete
    end
```

| Layer | Implementation |
| --- | --- |
| HTTP | [function_app.py](src/function_app.py) registers [route blueprints](src/routes/) for profiles, meals, photos and glucose. Routes declare Function-level authorization. |
| Orchestration | [meal_service.py](src/services/meal_service.py) coordinates persistence, history reconstruction, analysis and suggestion context. |
| Model integration | [azureopenai_client.py](src/ai/azureopenai_client.py) calls Azure OpenAI. [meal_prompt.py](src/ai/meal_prompt.py) defines text and image analysis instructions. |
| Validation | [Pydantic models](src/models/) validate estimates, requests and readings. [utils.py](src/helpers/utils.py) filters ingredient names against the submitted description. |
| Coaching | [pattern_engine.py](src/helpers/pattern_engine.py) summarizes scores. [insight_engine.py](src/helpers/insight_engine.py) compares prior meals and generates coaching. |
| Storage | [Repositories](src/database/) use the Supabase client. Meal descriptions, analyses, review snapshots, ingredient totals and manual glucose readings are stored separately. |

### Scores and historical data

New meal and food estimates use **1–3 low, 4–7 medium and 8–10 high**. The API returns `impactScore` and `glycemicImpact`. The existing `meal_analysis.glycemic_impact` text column stores the numeric score or a legacy label. Older labels contribute their band midpoints (2, 5.5, 9) to comparisons.

The food repository keeps new totals under versioned ingredient IDs. It converts earlier totals and weights both versions by count when reading them. The `insights` review snapshot retains calories, fibre, individual food estimates and coaching. Historical entries can lack these fields.

### Failure handling

A successful meal insert can outlive an AI or database failure. Inspect the response `status` before retrying.

| Status | Meaning |
| --- | --- |
| `completed` | The meal, analysis and review workflow finished. |
| `analysis_unavailable` | The meal was saved, but AI analysis failed or could not be validated. |
| `processing_incomplete` | The meal was saved and analysis was generated. Check `issue` for the failed follow-up step. |

All three statuses represent a saved meal. Reposting can create duplicates. If the response was lost, check history first. For startup failures, confirm the working directory, active virtual environment, local settings and storage configuration. For AI failures, check the deployment name, API version and supported inputs.

## Tests

Run the suite from `src/` in the activated environment.

```powershell
python -m unittest discover -s tests -v
```

The tests use mocked cloud clients. They cover profile handling, meal persistence, coaching, historical scores, photos, glucose validation and meal suggestions. The HTTP check and suggestion example above exercise live dependencies separately.

## Roadmap

Proposed work, in priority order. These features are not included in the current MVP.

1. **Access and privacy** — Authenticate users, authorize each profile operation, enforce row-level policies, remove sensitive request logging and support account deletion.
2. **Data corrections** — Edit and delete meals and readings, recompute affected food patterns and prevent duplicate submissions.
3. **Personalized requests** — Save dietary goals, preferences, allergies and exclusions. Allow opt-in use of relevant linked glucose observations with timing and uncertainty.
4. **Reliability** — Add live integration tests, evaluate scoring consistency and report uncertainty in estimates.
5. **Longer-term coaching** — Generate weekly summaries, collect feedback on suggestions and explore importing device readings.
